# -*- coding: utf-8 -*-
"""Aggregates every static text channel of a Unity game into one deduplicated pool."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from src.games.unity.engine_profiler import UnityGameProfile
from src.games.unity.harvesters.asset_harvester import AssetHarvester
from src.games.unity.harvesters.assembly_harvester import AssemblyHarvester
from src.games.unity.harvesters.asset_worker import scan_assets_isolated
from src.games.unity.harvesters.harvest_stats import HarvestStats
from src.games.unity.harvesters.memory_guard import MemoryGuard
from src.games.unity.harvesters.metadata_harvester import MetadataHarvester
from src.games.unity.harvesters.typetree_provider import create_typetree_generator
from src.games.unity.parsers.streaming_assets import SUPPORTED_SUFFIXES, StreamingAssetsParser
from src.games.unity.progress import CancelToken, ProgressCallback, checkpoint, emit

logger = logging.getLogger(__name__)


@dataclass
class HarvestResult:
    """Deduplicated strings plus the loose files they came from."""

    strings: list[str] = field(default_factory=list)
    streaming_files: list[Path] = field(default_factory=list)
    per_channel: dict[str, int] = field(default_factory=dict)
    # Strings of each channel, so that a second pass can reuse the ones that do not depend on the language.
    channel_strings: dict[str, list[str]] = field(default_factory=dict)
    # String -> first channel (see ``CHANNELS``) that produced it, for the review editor.
    sources: dict[str, str] = field(default_factory=dict)
    stats: HarvestStats = field(default_factory=HarvestStats)


CHANNELS: tuple[str, ...] = ("assets", "code", "streaming", "localization")


class HarvestCollector:
    """Runs asset, code and StreamingAssets harvesters for a profiled game.

    ``isolated`` scans the assets in a child process (instant Stop, see ``asset_worker``).
    ``skip_channels`` names channels (see ``CHANNELS``) that are not read at all, so none
    of their strings reach translation. A skipped channel reports zero strings.
    """

    def __init__(
        self,
        progress: ProgressCallback | None = None,
        source_lang: str = "en",
        skip_channels: Iterable[str] = (),
        memory_guard: bool = True,
        isolated: bool = False,
    ) -> None:
        self.progress = progress
        self.source_lang = source_lang
        self.skip_channels = frozenset(skip_channels)
        self.memory_guard = memory_guard
        self.isolated = isolated
        unknown = self.skip_channels - set(CHANNELS)
        if unknown:
            raise ValueError(f"Unknown harvest channel(s): {', '.join(sorted(unknown))}")

    def collect(self, profile: UnityGameProfile, cancel: CancelToken | None = None) -> HarvestResult:
        """Harvest all enabled channels and return the merged result (cancellable between channels)."""
        return self._run_channels(profile, cancel, HarvestResult(), {})

    def recollect(
        self, profile: UnityGameProfile, previous: HarvestResult, cancel: CancelToken | None = None
    ) -> HarvestResult:
        """Harvest again for this collector's source language, reading only what depends on it.

        Code strings are kept, and of the asset files only those with localization tables or guessed
        text encodings are scanned again: reading a large game twice takes minutes.
        """
        result = HarvestResult(stats=previous.stats)
        return self._run_channels(profile, cancel, result, previous.channel_strings)

    def _run_channels(
        self, profile: UnityGameProfile, cancel: CancelToken | None, result: HarvestResult,
        known: dict[str, list[str]],
    ) -> HarvestResult:
        """Read every enabled channel into ``result``; ``known`` holds the strings of an earlier pass."""
        pool: dict[str, None] = {}
        channels = (
            ("assets", lambda p: self._assets_again(p, cancel, result.stats, known["assets"]) if "assets" in known
             else self._harvest_assets(p, cancel, result.stats)),
            ("code", lambda p: known["code"] if "code" in known else self._harvest_code(p)),
            ("streaming", lambda p: self._harvest_streaming(p, result)),
            ("localization", self._harvest_localization_dirs),
        )
        for index, (name, harvester) in enumerate(channels, start=1):
            checkpoint(cancel)
            if name in self.skip_channels:
                result.per_channel[name] = 0
                continue
            emit(self.progress, f"pipeline.harvest_{name}", index, len(channels))
            strings = harvester(profile)
            result.per_channel[name] = len(strings)
            result.channel_strings[name] = strings
            pool.update(dict.fromkeys(strings))
            for text in strings:
                result.sources.setdefault(text, name)
        if self.skip_channels:
            logger.info("Harvest channels skipped by the user: %s", ", ".join(sorted(self.skip_channels)))
        result.strings = list(pool)
        result.stats.encrypted_code = (
            "code" not in self.skip_channels and profile.is_il2cpp and profile.metadata_encrypted
        )
        emit(self.progress, "pipeline.harvest_done", len(channels), len(channels), count=len(pool))
        logger.info("Harvest per channel: %s", result.per_channel)
        return result

    def _harvest_assets(
        self, profile: UnityGameProfile, cancel: CancelToken | None, stats: HarvestStats | None = None,
        only: frozenset[str] | None = None,
    ) -> list[str]:
        """Scenes, shared assets, data.unity3d and AssetBundles (per-file progress and cancel)."""
        if not profile.data_dir:
            return []
        if self.isolated:
            return scan_assets_isolated(
                profile, self.source_lang, memory_guard=self.memory_guard, progress=self.progress, cancel=cancel,
                stats=stats, only=only,
            )
        generator = create_typetree_generator(profile)
        return AssetHarvester.harvest_data_dir(
            profile.data_dir, self.source_lang, generator, progress=self.progress, cancel=cancel, stats=stats,
            memory_guard=MemoryGuard(enabled=self.memory_guard), only=only,
        )

    def _assets_again(
        self, profile: UnityGameProfile, cancel: CancelToken | None, stats: HarvestStats, known: list[str]
    ) -> list[str]:
        """Asset strings for the new source language; only the language-sensitive files are read again."""
        if not stats.sensitive_files:
            return known
        fresh = HarvestStats()
        self._harvest_assets(profile, cancel, fresh, only=stats.sensitive_files)
        stats.replace_files(fresh)
        return stats.asset_strings()

    @staticmethod
    def _harvest_code(profile: UnityGameProfile) -> list[str]:
        """C# string literals from Mono assemblies or IL2CPP metadata."""
        if profile.data_dir is None:
            return []
        if not profile.is_il2cpp:
            return AssemblyHarvester.harvest_managed_dir(profile.data_dir / "Managed")
        if profile.metadata_encrypted:
            logger.warning("IL2CPP metadata is encrypted; code strings are left to the runtime route")
            return []
        metadata = profile.data_dir / "il2cpp_data" / "Metadata" / "global-metadata.dat"
        if not metadata.is_file():
            logger.warning("IL2CPP metadata not found at %s", metadata)
            return []
        try:
            return MetadataHarvester.harvest(metadata)
        except ValueError as exc:
            logger.warning("IL2CPP metadata unreadable (likely encrypted): %s", exc)
            return []

    _IGNORED_STREAMING_NAMES = ("lovense", "analytics", "steam", "telemetry", "hardware")
    _IGNORED_ADDRESSABLES_FILES = frozenset({"catalog.json", "settings.json", "link.xml"})

    @classmethod
    def _is_ignored_streaming_file(cls, path: Path, sa_dir: Path) -> bool:
        lower_name = path.name.lower()
        if any(ig in lower_name for ig in cls._IGNORED_STREAMING_NAMES):
            return True
        try:
            rel_parts = [p.lower() for p in path.relative_to(sa_dir).parts]
        except ValueError:
            rel_parts = [lower_name]
        if "aa" in rel_parts or "addressables" in rel_parts:
            return True
        return lower_name in cls._IGNORED_ADDRESSABLES_FILES

    _LOCALIZATION_DIR_HINTS = ("local", "lang", "dialog", "i18n", "translation", "subtitle", "story", "conversation")
    _EXCLUDED_DIRS = frozenset({
        "streamingassets", "managed", "mono", "monobleedingedge", "il2cpp_data", "bepinex", "plugins", "patches",
    })
    _IGNORED_DOC_NAMES = ("readme", "license", "licence", "changelog", "thirdparty", "third-party", "notice")

    @classmethod
    def _is_localization_dir(cls, name: str) -> bool:
        lowered = name.lower()
        if lowered in cls._EXCLUDED_DIRS or "texture" in lowered:
            return False
        return "text" in lowered or any(hint in lowered for hint in cls._LOCALIZATION_DIR_HINTS)

    def _harvest_localization_dirs(self, profile: UnityGameProfile) -> list[str]:
        """Loose text files in localization-looking folders next to the game or in ``<Game>_Data``.

        These are only read: translations reach them through the runtime dictionary, never
        by rewriting the files (unlike StreamingAssets files, which may be patched in place).
        """
        parser = StreamingAssetsParser(source_lang=self.source_lang)
        roots = [profile.game_path] + ([profile.data_dir] if profile.data_dir else [])
        strings: list[str] = []
        for root in roots:
            for folder in sorted(p for p in root.iterdir() if p.is_dir() and self._is_localization_dir(p.name)):
                for path in sorted(folder.rglob("*")):
                    if (
                        path.is_file()
                        and path.suffix.lower() in SUPPORTED_SUFFIXES
                        and not path.name.lower().startswith(self._IGNORED_DOC_NAMES)
                        and not self._is_ignored_streaming_file(path, folder)
                    ):
                        strings.extend(parser.extract_strings(path))
        return strings

    def _harvest_streaming(self, profile: UnityGameProfile, result: HarvestResult) -> list[str]:
        """Loose JSON/CSV/TSV/XML/TXT/Yarn files under StreamingAssets."""
        if profile.data_dir is None:
            return []
        sa_dir = profile.data_dir / "StreamingAssets"
        if not sa_dir.is_dir():
            return []
        parser = StreamingAssetsParser(source_lang=self.source_lang)
        strings: list[str] = []
        for path in sorted(sa_dir.rglob("*")):
            if (
                path.is_file()
                and path.suffix.lower() in SUPPORTED_SUFFIXES
                and not self._is_ignored_streaming_file(path, sa_dir)
            ):
                found = parser.extract_strings(path)
                if found:
                    result.streaming_files.append(path)
                    strings.extend(found)
        return strings
