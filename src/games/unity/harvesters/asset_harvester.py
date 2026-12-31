# -*- coding: utf-8 -*-
"""Read-only Unity assets crawler for TextAssets, TextMeshPro, uGUI, and ScriptableObjects using UnityPy."""

from __future__ import annotations

import contextlib
import gc
import logging
import re
import struct
import time
from collections.abc import Callable, Collection, Iterator
from pathlib import Path
from typing import Any

from src.games.unity.cjk import is_single_cjk
from src.games.unity.harvesters.bundle_header import BundleLayout, read_layout
from src.games.unity.harvesters.bundle_locator import find_serialized_sources
from src.games.unity.harvesters.bundle_unpack import peak_unpack_bytes, unpack_nodes
from src.games.unity.harvesters.harvest_stats import FileStat, HarvestStats, process_peak_bytes
from src.games.unity.harvesters.memory_guard import FileAssessment, MemoryGuard, format_size
from src.games.unity.harvesters.text_filter import looks_technical
from src.games.unity.harvesters.typetree_text import collect_display_strings, has_user_fields
from src.games.unity.parsers.text_encoding import decode_embedded
from src.games.unity.parsers.text_formats import sniff_and_extract
from src.games.unity.progress import CancelToken, ProgressCallback, checkpoint, emit
from src.games.unity.guard import PROTECT_RE
from src.games.unity.native_output import discard_native_stdout

logger = logging.getLogger(__name__)

# Collecting cyclic garbage walks the whole heap (tens of milliseconds with UnityPy's class database
# loaded): only worth it to give memory back after a big file.
_COLLECT_ABOVE = 8 * 2**20

HARVESTED_TYPES = frozenset({"TextAsset", "TextMesh", "MonoBehaviour"})
# Text in any other codec was read with the help of the source language.
_SELF_EVIDENT_CODECS = frozenset({"utf-8", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"})
_SURROGATE_RE = re.compile("[\ud800-\udfff]")
_ALLOWED_FORMAT_CHARS = frozenset("\r\n\t\u00a0\u202f\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u200b\u200c\u200d\u2060\u00ad\ufeff")
# Input System binding paths and IMGUI style names stored in serialized assets.
_ASSET_TECHNICAL_PREFIXES: tuple[str, ...] = (
    "<Keyboard>/", "<Gamepad>/", "<Mouse>/", "<Joystick>/", "<Pen>/", "<Pointer>/", "<Touchscreen>/",
    "GUI/", "GUIStyle",
)
# Numbered scene object names such as "Wall_01" or "Rock_3 left".
_NUMBERED_OBJECT_RE = re.compile(r"^[A-Za-z0-9\s]+_\d+(\s.*)?$")
# Speaker prefix in serialized dialogue templates like "{0}: ..." or "{$way}: ..."
_SPEAKER_PREFIX_RE = re.compile(r"^\{(?:\$?[A-Za-z_]\w*|\d+)\}:\s*(.+)$")


def _first_attr(data: Any, *names: str) -> Any:
    """Return the first non-None attribute among names (UnityPy renamed fields across versions)."""
    for name in names:
        value = getattr(data, name, None)
        if value is not None:
            return value
    return None


# MonoBehaviour header: PPtr m_GameObject (4 + 8 bytes), m_Enabled (1 byte padded to 4), PPtr m_Script (12 bytes);
# the object's own m_Name follows as a length-prefixed string.
_MONOBEHAVIOUR_NAME_OFFSET = 28
_MAX_NAME_BYTES = 1024


def _raw_monobehaviour_name(obj: Any) -> str:
    """``m_Name`` read straight from a MonoBehaviour's bytes; '' when the layout does not fit."""
    try:
        raw = obj.get_raw_data()
    except Exception as exc:  # UnityPy raises heterogeneous errors on unreadable objects
        logger.debug("Cannot read object %s: %s", getattr(obj, "path_id", "?"), exc)
        return ""
    at = _MONOBEHAVIOUR_NAME_OFFSET
    if len(raw) < at + 4:
        return ""
    (length,) = struct.unpack_from("<i", raw, at)
    if not 0 < length <= _MAX_NAME_BYTES or at + 4 + length > len(raw):
        return ""
    return raw[at + 4 : at + 4 + length].decode("utf-8", errors="replace")


def _object_name(obj: Any) -> str:
    """Serialized ``m_Name`` of an object, '' when it cannot be peeked.

    With a TypeTree generator attached, UnityPy's ``peek_name`` fails on stripped MonoBehaviours
    ("failed to dump nodes raw"); their name is then read from the bytes, otherwise the raw scan
    would report every object's own name as text (2,294 such strings in SkerRitual).
    """
    try:
        name = obj.peek_name()
    except Exception as exc:  # UnityPy raises heterogeneous errors on stripped layouts
        logger.debug("Cannot peek name of object %s: %s", getattr(obj, "path_id", "?"), exc)
        name = None
    if isinstance(name, str) and name:
        return name
    return _raw_monobehaviour_name(obj) if getattr(getattr(obj, "type", None), "name", "") == "MonoBehaviour" else ""


class AssetHarvester:
    """Safely extracts translatable text from .assets and scenes in read-only mode."""

    @classmethod
    def is_translatable(cls, text: str) -> bool:
        """Filter out technical tokens, input bindings, asset paths, and engine classes."""
        stripped = text.strip()
        if (len(stripped) < 2 and not is_single_cjk(stripped)) or len(stripped) > 2500 or "\x00" in stripped or _SURROGATE_RE.search(stripped):
            return False
        if not all(c.isprintable() or c.isspace() or c in _ALLOWED_FORMAT_CHARS for c in stripped):
            return False
        visible = PROTECT_RE.sub(" ", stripped)
        if not any(c.isalpha() for c in visible):
            return False
        if stripped.startswith(_ASSET_TECHNICAL_PREFIXES) or looks_technical(stripped):
            return False
        if stripped.startswith("_") and " " not in stripped:
            return False
        # "Rock_3 left" is an object; "Room_12 is locked." is said.
        return not _NUMBERED_OBJECT_RE.match(stripped) or (stripped[-1] in ".!?…" and len(stripped.split()) > 2)

    @classmethod
    def extract_strings_from_object(
        cls, obj: Any, source_lang: str = "en", file_stat: FileStat | None = None, stats: HarvestStats | None = None
    ) -> list[str]:
        """Extract translatable strings from a TextAsset, TextMesh or MonoBehaviour object.

        An object that cannot be read costs only itself, never the rest of its file.
        """
        type_name = obj.type.name
        try:
            if type_name == "TextAsset":
                return cls._from_text_asset(obj, source_lang, stats)
            if type_name == "TextMesh":
                text = _first_attr(obj.read(), "m_Text", "text")
                return [text.strip()] if isinstance(text, str) and cls.is_translatable(text) else []
            if type_name == "MonoBehaviour":
                return cls._from_monobehaviour(obj, source_lang, file_stat, stats)
        except MemoryError:
            raise
        except Exception as exc:  # UnityPy raises heterogeneous errors (struct.error, IndexError, ...) on bad objects
            if file_stat is not None:
                file_stat.unreadable_objects += 1
            logger.debug("Failed extracting strings from object %s: %s", getattr(obj, "path_id", "?"), exc)
        return []

    @classmethod
    def _from_text_asset(cls, obj: Any, source_lang: str = "en", stats: HarvestStats | None = None) -> list[str]:
        """Split a TextAsset into individual strings by sniffing its content format."""
        data = obj.read()
        raw = _first_attr(data, "m_Script", "script")
        if isinstance(raw, str) and ("\x00" in raw or _SURROGATE_RE.search(raw)):
            raw = raw.encode("utf-8", errors="surrogateescape")  # the bytes UnityPy could not read as UTF-8
        if isinstance(raw, bytes):
            raw = cls._decode_text_asset(raw, str(_first_attr(data, "m_Name", "name") or ""), source_lang, stats)
        if not isinstance(raw, str):
            return []
        return [s.strip() for s in sniff_and_extract(raw, source_lang, stats) if cls.is_translatable(s)]

    @staticmethod
    def _decode_text_asset(raw: bytes, name: str, source_lang: str, stats: HarvestStats | None) -> str | None:
        """Text of an asset in whatever encoding it was saved; None for binary payloads."""
        decoded = decode_embedded(raw, source_lang)
        if stats is not None and decoded is None:
            stats.texts_undecoded.append(name)
        if stats is not None and decoded is not None and decoded.encoding.codec not in _SELF_EVIDENT_CODECS:
            stats.texts_guessed += 1
        return decoded.text if decoded is not None else None

    @classmethod
    def _from_monobehaviour(
        cls, obj: Any, source_lang: str, file_stat: FileStat | None = None, stats: HarvestStats | None = None
    ) -> list[str]:
        """Prefer field-aware TypeTree extraction; fall back to raw length-prefixed scanning."""
        tree = cls._read_tree(obj)
        if tree is None:
            if file_stat is not None:
                file_stat.raw_scanned += 1
            # The object's own name (ScriptableObject asset names such as "Item_Sword") is not text.
            name = _object_name(obj)
            return [s for s in cls._scan_length_prefixed(obj.get_raw_data()) if s != name]
        strings = collect_display_strings(tree, source_lang, stats)
        return [s.strip() for s in strings if cls.is_translatable(s)]

    @staticmethod
    def _read_tree(obj: Any) -> dict[str, Any] | None:
        """Deserialize a MonoBehaviour TypeTree; None when only base fields are available."""
        try:
            tree = obj.read_typetree()
        except Exception as exc:  # UnityPy raises TypeTreeError/ValueError/EOFError on stripped layouts
            logger.debug("No usable TypeTree for object %s: %s", getattr(obj, "path_id", "?"), exc)
            return None
        return tree if isinstance(tree, dict) and has_user_fields(tree) else None

    @classmethod
    def _scan_length_prefixed(cls, raw: bytes) -> list[str]:
        """Scan 4-byte aligned little-endian length-prefixed UTF-8 strings."""
        extracted: list[str] = []
        size = len(raw)
        offset = 0
        while offset <= size - 4:
            length = struct.unpack_from("<I", raw, offset)[0]
            pad = (4 - (length % 4)) % 4
            end = offset + 4 + length
            if not (2 <= length <= 2500) or end + pad > size:
                offset += 4
                continue
            if pad and raw[end : end + pad] != b"\x00" * pad:
                offset += 4
                continue
            candidate = raw[offset + 4 : end]
            if b"\x00" in candidate:
                offset += 4
                continue
            try:
                text = candidate.decode("utf-8")
            except UnicodeDecodeError:
                offset += 4
                continue
            if cls.is_translatable(text):
                cleaned = text.strip()
                extracted.append(cleaned)
                if spk_match := _SPEAKER_PREFIX_RE.match(cleaned):
                    body = spk_match.group(1).strip()
                    if cls.is_translatable(body):
                        extracted.append(body)
                offset = end + pad
            else:
                offset += 4
        return extracted

    @staticmethod
    def _environments(path: Path, layout: BundleLayout | None) -> Iterator[tuple[Any, int]]:
        """(UnityPy environment, bytes it holds) to read: the whole file, or one per unpacked file of a readable bundle."""
        import UnityPy

        if layout is None:
            yield UnityPy.load(str(path)), path.stat().st_size
            return
        logger.debug("Reading %s file by file (largest %s of %s unpacked)", path.name,
                     format_size(peak_unpack_bytes(layout)), format_size(layout.unpacked_size))
        for _node, data in unpack_nodes(path, layout):
            yield UnityPy.load(data), len(data)

    @classmethod
    def harvest_asset_file(
        cls,
        asset_path: Path | str,
        source_lang: str = "en",
        typetree_generator: Any | None = None,
        stats: HarvestStats | None = None,
    ) -> list[str]:
        """Extract translatable strings from a single serialized file or bundle.

        A UnityFS bundle whose layout can be read is not opened whole: only the files that can hold
        text are unpacked, one at a time, and the textures and audio streams stay packed.
        """
        path = Path(asset_path)
        if not path.is_file():
            return []
        file_stat = FileStat(path.name, path=str(path))
        marks = stats.language_marks() if stats is not None else ()
        started = time.perf_counter()
        strings: set[str] = set()
        heavy = False
        try:
            for env, size in cls._environments(path, read_layout(path)):
                heavy = heavy or size >= _COLLECT_ABOVE
                if typetree_generator is not None:
                    env.typetree_generator = typetree_generator
                for obj in env.objects:
                    if obj.type.name in HARVESTED_TYPES:
                        strings.update(cls.extract_strings_from_object(obj, source_lang, file_stat, stats))
                env = None  # freed before the next file is unpacked
                if size >= _COLLECT_ABOVE:
                    gc.collect()
        except Exception as exc:  # UnityPy raises heterogeneous errors on unknown layouts
            logger.warning("Failed to harvest from %s: %s", path.name, exc)
            file_stat.failed = True
            if heavy:
                gc.collect()
        file_stat.strings = len(strings)
        file_stat.seconds = time.perf_counter() - started
        file_stat.process_peak_bytes = process_peak_bytes()
        if stats is not None:
            file_stat.language_sensitive = stats.language_marks() != marks
            stats.files.append(file_stat)
        logger.debug("Harvested %d unique strings from %s", len(strings), path.name)
        return sorted(strings)

    @classmethod
    def harvest_data_dir(
        cls,
        data_dir: Path | str,
        source_lang: str = "en",
        typetree_generator: Any | None = None,
        progress: ProgressCallback | None = None,
        cancel: CancelToken | None = None,
        stats: HarvestStats | None = None,
        memory_guard: MemoryGuard | None = None,
        on_file: Callable[[], None] | None = None,
        skip: Collection[str] = (),
        only: Collection[str] | None = None,
    ) -> list[str]:
        """Crawl scenes, shared assets, data.unity3d and bundles; return unique strings.

        Large games ship gigabytes of assets, so progress (with the file's size) is reported
        per file and a cancel request is honoured before each one. A file whose scan would not
        fit in the free memory is skipped and recorded in ``stats`` (``memory_guard`` None means
        the default guard, ``MemoryGuard(enabled=False)`` scans everything). With a TypeTree
        generator, the native library's per-script error lines on standard output are discarded.
        ``on_file`` is called after each file (the worker process then sends on what ``stats`` holds);
        paths in ``skip`` are passed over (a restarted worker leaves out what is already done) and
        ``only`` limits the scan to the given paths.
        """
        files = [p for p in find_serialized_sources(data_dir) if only is None or str(p) in only]
        guard = memory_guard or MemoryGuard()
        stats = stats if stats is not None else HarvestStats()
        quiet = discard_native_stdout() if typetree_generator is not None else contextlib.nullcontext()
        with quiet:
            for index, path in enumerate(files, start=1):
                checkpoint(cancel)
                if str(path) in skip:
                    continue
                cost = guard.assess(path)
                emit(progress, "pipeline.harvest_asset_file", index, len(files), name=path.name,
                     size=format_size(cost.disk_bytes), path=str(path))
                if not cost.fits:
                    cls._record_skipped_for_memory(cost, stats)
                else:
                    stats.file_strings[str(path)] = cls.harvest_asset_file(path, source_lang, typetree_generator, stats)
                if on_file is not None:
                    on_file()
        found = stats.asset_strings()
        logger.info("Deep asset harvest completed: %d unique strings", len(found))
        return found

    @staticmethod
    def _record_skipped_for_memory(cost: FileAssessment, stats: HarvestStats) -> None:
        """Log and record a file left unread because unpacking it would not fit in memory."""
        logger.warning(
            "Skipped %s (%s on disk, about %s of memory needed, %s free): it would not fit in memory",
            cost.path.name, format_size(cost.disk_bytes), format_size(cost.peak_bytes),
            format_size(cost.available_bytes or 0),
        )
        stats.files.append(FileStat(
            cost.path.name, path=str(cost.path), skipped_for_memory=True, disk_bytes=cost.disk_bytes,
            peak_bytes=cost.peak_bytes, available_bytes=cost.available_bytes or 0,
        ))
