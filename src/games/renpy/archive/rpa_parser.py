"""
Native RPA Archive Parser for Ren'Py games.

The only RPA reader RenLocalizer uses (the third-party ``unrpa`` package was
dropped: it unpickles the index unrestricted and does not contain file names to
the output folder).

Supported: RPA-2.0, RPA-3.0 and any archive with the same 3-field header (RPA-4.0,
HHH-1.0 with its SHA-256 obfuscated index, ...), plus ALT-1.0. Not supported:
RPA-1.0 (separate .rpi index), ZiX and variants that need the game's own loader.

Extraction does not overwrite a file that already exists: Ren'Py reads loose files
in ``game/`` before any archive, so a loose patch file must keep winning. The one
exception is a file an ``ExtractionLedger`` proves RenLocalizer extracted earlier.
"""

import pickle
import zlib
import hashlib
import logging
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Tuple, Optional, BinaryIO

from src.games.renpy.archive.extraction_ledger import ExtractionLedger, file_fingerprint
from src.utils.new_file import new_file


# ============================================================================
# RESTRICTED UNPICKLING (Security hardening)
# ============================================================================
# RPA archive indexes are simple data structures:
#   { filename: [(offset, length, prefix), ...] }
# They only need basic container/primitive types. Using raw pickle.loads on
# untrusted game archives is a code-execution attack surface. We mirror the
# proven allowlist pattern from src/games/renpy/extract/rpyc_reader.py (RenpyUnpickler). There is
# no fallback to an unrestricted pickle: an index that needs more than the
# allowlist is refused.

logger = logging.getLogger(__name__)

# Allowlist of harmless builtins sufficient to reconstruct an RPA index.
_RPA_SAFE_BUILTINS: Dict[Tuple[str, str], type] = {
    ("builtins", "dict"): dict,
    ("builtins", "list"): list,
    ("builtins", "tuple"): tuple,
    ("builtins", "set"): set,
    ("builtins", "frozenset"): frozenset,
    ("builtins", "str"): str,
    ("builtins", "bytes"): bytes,
    ("builtins", "bytearray"): bytearray,
    ("builtins", "int"): int,
    ("builtins", "float"): float,
    ("builtins", "bool"): bool,
    # Python 2 pickled archives (older games)
    ("__builtin__", "dict"): dict,
    ("__builtin__", "list"): list,
    ("__builtin__", "tuple"): tuple,
    ("__builtin__", "set"): set,
    ("__builtin__", "frozenset"): frozenset,
    ("__builtin__", "str"): str,
    ("__builtin__", "unicode"): str,
    ("__builtin__", "bytes"): bytes,
    ("__builtin__", "int"): int,
    ("__builtin__", "long"): int,
    ("__builtin__", "float"): float,
    ("__builtin__", "bool"): bool,
}


def _rpa_latin1_encode(text, encoding="utf-8"):
    """``_codecs.encode`` as Python 3 writes ``bytes`` into protocol-2 pickles.

    Only the latin-1 spelling is accepted; anything else is not an RPA index.
    """
    if not isinstance(text, str) or str(encoding).lower().replace("_", "-") not in (
        "latin1", "latin-1", "iso-8859-1",
    ):
        raise pickle.UnpicklingError("Unsupported _codecs.encode call in RPA index")
    return text.encode("latin-1")


_RPA_SAFE_BUILTINS[("_codecs", "encode")] = _rpa_latin1_encode  # type: ignore[assignment]


class _RestrictedRPAUnpickler(pickle.Unpickler):
    """Unpickler that only resolves safe builtin types for RPA indexes.

    Any attempt to resolve a disallowed global (e.g. os.system) raises
    UnpicklingError, blocking arbitrary code execution during deserialization.
    """

    def find_class(self, module: str, name: str) -> type:
        key = (module, name)
        if key in _RPA_SAFE_BUILTINS:
            return _RPA_SAFE_BUILTINS[key]
        raise pickle.UnpicklingError(f"Disallowed global in RPA index: {module}.{name}")


def _safe_loads_rpa_index(data: bytes):
    """Deserialize an RPA index safely using restricted unpickling.

    Only allowlisted container and primitive types are resolved.
    Any attempt to resolve disallowed globals (e.g. executable callables)
    strictly raises pickle.UnpicklingError without insecure fallback.
    """
    import io
    # encoding="bytes": Python 2 ``str`` names/prefixes may hold non-ASCII bytes;
    # the default ASCII decoding rejected the whole archive.
    return _RestrictedRPAUnpickler(io.BytesIO(data), encoding="bytes").load()


def _archive_index_keystream(key: int, length: int) -> bytes:
    """
    Derives a `length`-byte keystream from `key` using SHA-256 blocks.
    Used by games (e.g. Harem Corruption / HHH-1.0 and similar obfuscated archives)
    to deobfuscate the compressed archive index.
    """
    seed = key.to_bytes(8, "big") if isinstance(key, int) else key
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
        counter += 1
    return bytes(out[:length])


def _archive_index_xor(data: bytes, key: int) -> bytes:
    """XORs data with SHA-256 derived keystream."""
    ks = _archive_index_keystream(key, len(data))
    n = len(data)
    return (int.from_bytes(data, "big") ^ int.from_bytes(ks, "big")).to_bytes(n, "big")


# Real indexes are a few MB even for 100k files. Anything bigger is a wrong
# offset (a header we misread) and would otherwise be read and XOR-ed in full.
MAX_INDEX_BYTES = 64 * 1024 * 1024
_COPY_CHUNK = 4 * 1024 * 1024
# Files written side by side: most of the time goes into the disk creating, closing and renaming each
# file. More than four gained nothing (measured on an NVMe and a USB drive).
_WRITERS = 4
ALT1_KEY_MASK = 0xDABE8DF0


@dataclass
class ExtractResult:
    """What one archive extraction did."""
    extracted: int = 0
    skipped_existing: int = 0
    errors: int = 0
    updated: int = 0
    # Loose files that differ from the archive and were not extracted by us.
    conflicts: List[str] = field(default_factory=list)


def _decode_name(name) -> str:
    if isinstance(name, bytes):
        try:
            return name.decode("utf-8")
        except UnicodeDecodeError:
            return name.decode("latin-1")
    return name


def _is_plain_path(name: str) -> bool:
    """No part of *name* means anything special to the file system.

    ``..`` leaves the folder, and so does ``.. `` on Windows, which drops trailing dots and spaces;
    a colon names a drive or a hidden stream. Such a name is resolved in full before it is trusted.
    """
    return ":" not in name and all(part and part == part.rstrip(" .") for part in name.split("/"))


class _ArchiveCopier:
    """Copies files out of one archive on a few threads, each reading through a handle of its own."""

    def __init__(self, archive: str):
        self._archive = archive
        self._own = threading.local()
        self._handles: List[BinaryIO] = []
        self._pool = ThreadPoolExecutor(max_workers=_WRITERS, thread_name_prefix="rpa")

    def __enter__(self) -> "_ArchiveCopier":
        return self

    def __exit__(self, *_exc) -> None:
        self._pool.shutdown(wait=True, cancel_futures=True)
        for handle in self._handles:  # an open handle would keep Windows from deleting the archive
            handle.close()

    def start(self, out_path: Path, parts: List[Tuple[int, int]], prefix: bytes) -> Future:
        return self._pool.submit(self._copy, out_path, parts, prefix)

    def _copy(self, out_path: Path, parts: List[Tuple[int, int]], prefix: bytes) -> int:
        handle = getattr(self._own, "handle", None)
        if handle is None:
            handle = self._own.handle = open(self._archive, "rb")
            self._handles.append(handle)
        return RPAParser._write_entry(handle, out_path, parts, prefix)


class RPAParser:
    """Native RPA archive parser: RPA-2.0, RPA-3.0 and the 3-field variants, ALT-1.0."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.last_result = ExtractResult()
        self._ledger: Optional[ExtractionLedger] = None
        self._compare = False

    def extract_archive(self, rpa_path: Path, output_dir: Path, overwrite: bool = False,
                        ledger: Optional[ExtractionLedger] = None) -> bool:
        """
        Extract all files from an RPA archive.

        Args:
            rpa_path: Path to the .rpa file
            output_dir: Directory to extract files to (archive names are relative to it)
            overwrite: Replace files that already exist. Off by default because
                Ren'Py uses the loose file over the one in an archive.
            ledger: Record of earlier extractions; files it knows and that are
                unchanged since are replaced by the archive's newer copy.

        Returns:
            bool: True when every entry was extracted or already present (an empty
            archive counts); details are in ``last_result``.
        """
        self.last_result = ExtractResult()
        self.last_names: set = set()  # ledger keys of every file in the archive
        if not rpa_path.exists():
            self.logger.error(f"RPA file not found: {rpa_path}")
            return False

        self._ledger = ledger
        self._compare = ledger is not None and not ledger.seen(rpa_path)
        try:
            with open(rpa_path, 'rb') as f:
                header = f.readline(256)
                return self._extract_from_header(f, header, output_dir, overwrite)

        except Exception as e:
            self.logger.error(f"Error extracting {rpa_path}: {e}")
            import traceback
            self.logger.debug(traceback.format_exc())
            return False

    def _extract_from_header(self, f: BinaryIO, header: bytes, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Parse header and delegate to the appropriate extraction method."""
        parts = header.decode('utf-8', errors='replace').strip().split()

        # ALT-1.0: "ALT-1.0 <KEY ^ 0xDABE8DF0> <OFFSET>" (key and offset swapped vs RPA-3.0)
        if len(parts) >= 3 and parts[0] == "ALT-1.0":
            try:
                key = int(parts[1], 16) ^ ALT1_KEY_MASK
                offset = int(parts[2], 16)
                return self._extract_rpa3_parsed(f, offset, key, output_dir, overwrite)
            except ValueError:
                pass

        # 3-part header: <MAGIC> <OFFSET_HEX> <KEY_HEX>
        # Matches RPA-3.0, RPA-4.0, HHH-1.0 and any custom 3-parameter RPA archive
        if len(parts) >= 3:
            try:
                offset = int(parts[1], 16)
                key = int(parts[2], 16)
                return self._extract_rpa3_parsed(f, offset, key, output_dir, overwrite)
            except ValueError:
                pass

        # 2-part header: <MAGIC> <OFFSET_HEX>
        # Matches RPA-2.0 and 2-parameter RPA archives
        if len(parts) >= 2:
            try:
                offset = int(parts[1], 16)
                return self._extract_rpa2_parsed(f, offset, output_dir, overwrite)
            except ValueError:
                pass

        self.logger.error(f"Unknown RPA format: {header[:20]}")
        return False

    def _read_index_bytes(self, f: BinaryIO, offset: int) -> bytes:
        """Read the raw index, refusing offsets that cannot hold a real one."""
        f.seek(0, os.SEEK_END)
        size = f.tell()
        if offset < 0 or offset >= size:
            raise ValueError(f"Index offset {offset:#x} is outside the archive")
        if size - offset > MAX_INDEX_BYTES:
            raise ValueError(f"Index larger than {MAX_INDEX_BYTES // (1024 * 1024)} MB: not an RPA index")
        f.seek(offset)
        return f.read()

    def _read_index_rpa3(self, f: BinaryIO, offset: int, key: int) -> Optional[Dict]:
        """
        Read index with multi-stage deobfuscation and decompression:
        1. Standard zlib decompressed pickle
        2. SHA-256 keystream XOR deobfuscated + zlib decompressed pickle (HHH-1.0, etc.)
        3. SHA-256 keystream XOR deobfuscated raw pickle
        4. Raw uncompressed pickle fallback
        """
        index_data = self._read_index_bytes(f, offset)

        # Stage 1: Standard zlib decompression
        try:
            return _safe_loads_rpa_index(zlib.decompress(index_data))
        except Exception:
            pass

        # Stage 2: Keystream XOR + zlib (HHH-1.0 and custom obfuscated archives)
        try:
            xored = _archive_index_xor(index_data, key)
            return _safe_loads_rpa_index(zlib.decompress(xored))
        except Exception:
            pass

        # Stage 3: Keystream XOR raw pickle
        try:
            xored = _archive_index_xor(index_data, key)
            return _safe_loads_rpa_index(xored)
        except Exception:
            pass

        # Stage 4: Raw uncompressed pickle fallback
        try:
            return _safe_loads_rpa_index(index_data)
        except Exception:
            pass

        return None

    def _extract_rpa3_parsed(self, f: BinaryIO, offset: int, key: int, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Extract RPA-3.0 or custom 3-part archive using parsed offset and key."""
        try:
            index = self._read_index_rpa3(f, offset, key)
            if index is None:
                self.logger.error(f"Failed to decompress or parse RPA index at offset {offset:#x}")
                return False
            return self._extract_files(f, index, output_dir, key, data_end=offset, overwrite=overwrite)
        except Exception as e:
            self.logger.error(f"RPA-3.0 extraction error: {e}")
            return False

    def _extract_rpa2_parsed(self, f: BinaryIO, offset: int, output_dir: Path,
                             overwrite: bool = False) -> bool:
        """Extract RPA-2.0 or custom 2-part archive using parsed offset."""
        try:
            index_data = self._read_index_bytes(f, offset)
            try:
                index = _safe_loads_rpa_index(zlib.decompress(index_data))
            except Exception:
                index = _safe_loads_rpa_index(index_data)
            return self._extract_files(f, index, output_dir, key=0, data_end=offset, overwrite=overwrite)
        except Exception as e:
            self.logger.error(f"RPA-2.0 extraction error: {e}")
            return False

    def _extract_files(self, f: BinaryIO, index: Dict, output_dir: Path, key: int = 0, *,
                       data_end: int, overwrite: bool = False) -> bool:
        """Extract files from index to output directory.

        What happens to each file is decided here, one after the other; only the copying of
        files that are not there yet is handed to ``_WRITERS`` threads.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        output_dir_resolved = output_dir.resolve()
        result = ExtractResult()
        self.last_result = result

        ledger = self._ledger
        # Sources first: Ren'Py may have rewritten a .rpyc after compiling, so it
        # follows the decision made for the .rpy next to it.
        entries = sorted(index.items(), key=lambda item: _decode_name(item[0]).lower().endswith(('.rpyc', '.rpymc')))
        updated_keys = set()
        self.last_names = set()

        folders: Dict[Path, Path] = {}  # each folder is resolved and created once, not for every file
        made: set = set()
        copies: Dict[str, Tuple[str, str, int, Future]] = {}  # by lower-case path: name, ledger key, length, copy

        def finish_copies() -> None:
            for name, copied_key, size, copy in copies.values():
                try:
                    crc = copy.result()
                except Exception as e:
                    self.logger.warning(f"Failed to extract {name}: {e}")
                    result.errors += 1
                    continue
                result.extracted += 1
                if ledger:
                    ledger.claimed.add(copied_key)
                    ledger.files[copied_key] = [size, crc]
            copies.clear()

        with _ArchiveCopier(f.name) as copier:
            for filename, data_list in entries:
                try:
                    filename = _decode_name(filename)

                    # [(offset, length, prefix)], or several (offset, length) parts that
                    # Ren'Py joins ("Compatibility path" in loader.py).
                    if not data_list or any(len(record) < 2 for record in data_list):
                        raise ValueError("Incomplete file record")
                    prefix = data_list[0][2] if len(data_list[0]) > 2 else b''
                    parts = [(record[0] ^ key, record[1] ^ key) for record in data_list]
                    length = sum(size for _offset, size in parts)

                    # Handle prefix (may be bytes or string)
                    if isinstance(prefix, str):
                        prefix = prefix.encode('latin-1')

                    # Prevent path traversal (Zip Slip vulnerability)
                    clean_filename = Path(filename.replace('\\', '/')).as_posix().lstrip('/')
                    joined = output_dir / clean_filename
                    if not _is_plain_path(clean_filename):
                        out_path = joined.resolve()
                    else:
                        if joined.parent not in folders:
                            folders[joined.parent] = joined.parent.resolve()
                        out_path = folders[joined.parent] / joined.name
                    if not out_path.is_relative_to(output_dir_resolved):
                        self.logger.warning(f"Skipping dangerous path traversal file in RPA: {filename}")
                        result.errors += 1
                        continue

                    # Ren'Py reads the loose file before the archive: keep it.
                    entry_key = ledger.key(out_path.relative_to(output_dir_resolved).as_posix()) if ledger else ""
                    self.last_names.add(entry_key)
                    path_key = str(out_path).lower()
                    if path_key in copies:  # the same name twice: the first one has to be there first
                        finish_copies()
                    exists = out_path.is_file()
                    if exists and not overwrite and (not self._compare or entry_key in ledger.claimed):
                        result.skipped_existing += 1
                        if ledger:
                            ledger.claimed.add(entry_key)
                        continue

                    if out_path.parent not in made:
                        out_path.parent.mkdir(parents=True, exist_ok=True)
                        made.add(out_path.parent)

                    parts[0] = (parts[0][0], parts[0][1] - len(prefix))
                    if parts[0][1] < 0:
                        self.logger.warning(f"Skipping malformed RPA entry (prefix longer than length): {filename}")
                        result.errors += 1
                        continue
                    if any(offset < 0 or size < 0 or offset + size > data_end for offset, size in parts):
                        raise ValueError("File data extends past the archive body")

                    if exists and not overwrite:
                        ledger.claimed.add(entry_key)
                        present = file_fingerprint(out_path)
                        if present == [length, self._entry_crc(f, parts, prefix)]:
                            ledger.files[entry_key] = present
                            result.skipped_existing += 1
                            continue
                        if not (ledger.is_ours(entry_key, present) or entry_key[:-1] in updated_keys):
                            result.skipped_existing += 1
                            result.conflicts.append(out_path.relative_to(output_dir_resolved).as_posix())
                            continue

                    if not exists:
                        copies[path_key] = (filename, entry_key, length, copier.start(out_path, parts, prefix))
                        continue

                    crc = self._write_entry(f, out_path, parts, prefix)
                    result.extracted += 1
                    if ledger:
                        ledger.claimed.add(entry_key)
                        ledger.files[entry_key] = [length, crc]
                    result.updated += 1
                    updated_keys.add(entry_key)

                except Exception as e:
                    self.logger.warning(f"Failed to extract {filename}: {e}")
                    result.errors += 1
            finish_copies()

        self.logger.info(
            f"Extracted {result.extracted} files ({result.updated} updated), "
            f"{result.skipped_existing} already present, {len(result.conflicts)} kept although different, "
            f"{result.errors} errors"
        )
        return result.errors == 0

    @classmethod
    def _write_entry(cls, f: BinaryIO, out_path: Path, parts: List[Tuple[int, int]], prefix: bytes) -> int:
        """Copy one file out of the archive; it appears under its name only when it is complete."""
        descriptor, temporary_name = new_file(out_path.parent)
        temp_path = Path(temporary_name)
        try:
            crc = zlib.crc32(prefix)
            with os.fdopen(descriptor, "wb") as temporary:
                temporary.write(prefix)
                for chunk in cls._read_parts(f, parts):
                    temporary.write(chunk)
                    crc = zlib.crc32(chunk, crc)
            os.replace(temp_path, out_path)
        except BaseException:
            temp_path.unlink(missing_ok=True)
            raise
        return crc

    @staticmethod
    def _read_parts(f: BinaryIO, parts: List[Tuple[int, int]]) -> Iterator[bytes]:
        for offset, remaining in parts:
            f.seek(offset)
            while remaining > 0:
                chunk = f.read(min(_COPY_CHUNK, remaining))
                if not chunk:
                    raise OSError("Unexpected end of archive")
                yield chunk
                remaining -= len(chunk)

    def _entry_crc(self, f: BinaryIO, parts: List[Tuple[int, int]], prefix: bytes) -> int:
        crc = zlib.crc32(prefix)
        for chunk in self._read_parts(f, parts):
            crc = zlib.crc32(chunk, crc)
        return crc


# Convenience function
def extract_rpa(rpa_path: Path, output_dir: Path, overwrite: bool = False) -> bool:
    """Extract an RPA archive using native parser."""
    parser = RPAParser()
    return parser.extract_archive(rpa_path, output_dir, overwrite=overwrite)
