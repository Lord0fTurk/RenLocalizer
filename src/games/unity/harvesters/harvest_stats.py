# -*- coding: utf-8 -*-
"""Bookkeeping of what a text harvest saw, skipped and could only read roughly.

The numbers drive two things: whether a finished harvest has to be repeated once the
game's language is known (localization tables are picked by language), and the
coverage warnings shown to the user ("some text may be missing").
"""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass, field, fields
from typing import Any

logger = logging.getLogger(__name__)

# A file listed in the report only when it needs attention; clean files are just counted.
_REPORT_FILE_LIMIT = 50


def process_peak_bytes() -> int:
    """Peak memory of this process so far (peak working set on Windows, current RSS elsewhere); 0 if unknown."""
    try:
        import psutil

        info = psutil.Process().memory_info()
        return int(getattr(info, "peak_wset", info.rss))
    except Exception as exc:  # psutil missing or the OS refuses the query: the report just lacks the figure
        logger.debug("Process memory is unknown: %s", exc)
        return 0


@dataclass
class FileStat:
    """What one serialized file contributed."""

    name: str
    # Full path ("" when unknown): tells files with the same name in different folders apart.
    path: str = ""
    strings: int = 0
    failed: bool = False
    # MonoBehaviours read by rough raw scanning because no TypeTree was available.
    raw_scanned: int = 0
    # Objects UnityPy could not read; the rest of the file was still harvested.
    unreadable_objects: int = 0
    # Another source language would have given other text (localization tables, guessed encodings).
    language_sensitive: bool = False
    # Left unread because unpacking it would not fit in the memory that was free (see MemoryGuard).
    skipped_for_memory: bool = False
    disk_bytes: int = 0
    peak_bytes: int = 0
    available_bytes: int = 0
    # Wall-clock time of the scan and the process's peak memory so far (a running maximum: a jump
    # between two files points at the file that caused it); 0 when not measured.
    seconds: float = 0.0
    process_peak_bytes: int = 0


@dataclass
class HarvestStats:
    """Aggregated harvest observations, filled in by the asset harvester."""

    files: list[FileStat] = field(default_factory=list)
    # Unity Localization StringTables whose locale matched / did not match the source language.
    tables_matched: int = 0
    tables_skipped: Counter[str] = field(default_factory=Counter)
    # I2 sources where the source language was not found and the first column was used.
    i2_unmatched: int = 0
    i2_sources: int = 0
    encrypted_code: bool = False
    # Text assets whose encoding had to be guessed / could not be determined.
    texts_guessed: int = 0
    texts_undecoded: list[str] = field(default_factory=list)
    # StringTables of the source language in another region or script (zh-TW for zh-CN), by locale.
    regional_tables: dict[str, list[str]] = field(default_factory=dict)
    # Strings of each file, so that a repeated scan can be limited to the language-sensitive files.
    file_strings: dict[str, list[str]] = field(default_factory=dict)

    def language_marks(self) -> tuple[int, ...]:
        """Changes whenever something language-dependent was read."""
        return (
            self.tables_matched, sum(self.tables_skipped.values()), self.i2_sources, self.texts_guessed,
            sum(map(len, self.regional_tables.values())),
        )

    def take(self) -> HarvestStats:
        """Move everything gathered so far into a new object, leaving this one empty."""
        taken = HarvestStats(**{item.name: getattr(self, item.name) for item in fields(self)})
        for item in fields(self):
            setattr(self, item.name, getattr(HarvestStats(), item.name))
        return taken

    def merge(self, part: HarvestStats) -> None:
        """Add another part of the same scan (``encrypted_code`` belongs to the collector)."""
        self.files.extend(part.files)
        self.texts_undecoded.extend(part.texts_undecoded)
        self.tables_skipped.update(part.tables_skipped)
        self.file_strings.update(part.file_strings)
        for locale, texts in part.regional_tables.items():
            self.regional_tables.setdefault(locale, []).extend(texts)
        for name in ("tables_matched", "i2_unmatched", "i2_sources", "texts_guessed"):
            setattr(self, name, getattr(self, name) + getattr(part, name))

    def replace_files(self, rescanned: HarvestStats) -> None:
        """Swap the language-sensitive files for a new scan of them; only they hold language-dependent counts."""
        rescanned.files.extend(f for f in self.files if not f.language_sensitive)
        kept = {f.path for f in self.files if not f.language_sensitive}
        rescanned.file_strings.update({path: found for path, found in self.file_strings.items() if path in kept})
        rescanned.texts_undecoded.extend(t for t in self.texts_undecoded if t not in rescanned.texts_undecoded)
        for item in fields(self):
            if item.name != "encrypted_code":
                setattr(self, item.name, getattr(rescanned, item.name))

    def asset_strings(self) -> list[str]:
        """Unique strings of all files.

        Tables of another region or script count only when the game has none for the exact locale.
        """
        found = {text for texts in self.file_strings.values() for text in texts}
        if self.regional_tables and not self.tables_matched:
            found.update(max(self.regional_tables.values(), key=len))
        return sorted(found)

    @property
    def sensitive_files(self) -> frozenset[str]:
        return frozenset(f.path for f in self.files if f.language_sensitive and f.path)

    @property
    def files_failed(self) -> list[str]:
        return [f.name for f in self.files if f.failed]

    @property
    def files_skipped_for_memory(self) -> list[FileStat]:
        return [f for f in self.files if f.skipped_for_memory]

    @property
    def raw_scanned_objects(self) -> int:
        return sum(f.raw_scanned for f in self.files)

    @property
    def raw_scanned_files(self) -> list[str]:
        return [f.name for f in self.files if f.raw_scanned]

    @property
    def language_sensitive(self) -> bool:
        """True when the chosen source language changed which text was harvested."""
        return any(self.language_marks())

    def dominant_skipped_locale(self) -> str | None:
        """The locale of the largest StringTables skipped, when none matched the source.

        A game that ships only e.g. Japanese tables loses all of them to an English
        default, so the harvest has to be repeated with the locale that was seen.
        """
        if self.tables_matched or self.regional_tables or not self.tables_skipped:
            return None
        return self.tables_skipped.most_common(1)[0][0]

    def to_report(self) -> dict[str, Any]:
        """JSON-serializable summary for the diagnostics file."""
        interesting = [f for f in self.files if f.failed or f.raw_scanned or f.unreadable_objects or f.skipped_for_memory]
        return {
            "files_scanned": len(self.files),
            "files_failed": self.files_failed,
            "files_skipped_for_memory": [
                {
                    "name": f.name, "size_mb": round(f.disk_bytes / 2**20), "expected_peak_mb": round(f.peak_bytes / 2**20),
                    "free_memory_mb": round(f.available_bytes / 2**20),
                }
                for f in self.files_skipped_for_memory
            ],
            "slowest_files": [
                {"name": f.name, "seconds": round(f.seconds, 2), "process_peak_mb": round(f.process_peak_bytes / 2**20)}
                for f in sorted(self.files, key=lambda f: f.seconds, reverse=True)[:5] if f.seconds
            ],
            "raw_scanned_objects": self.raw_scanned_objects,
            "string_tables_matched": self.tables_matched,
            "string_tables_skipped_by_locale": dict(self.tables_skipped),
            "i2_sources": self.i2_sources,
            "i2_source_language_not_found": self.i2_unmatched,
            "code_strings_unavailable": self.encrypted_code,
            "text_assets_with_guessed_encoding": self.texts_guessed,
            "text_assets_not_decoded": self.texts_undecoded[:_REPORT_FILE_LIMIT],
            "unreadable_objects": sum(f.unreadable_objects for f in self.files),
            "files": [
                {
                    "name": f.name, "strings": f.strings, "failed": f.failed, "raw_scanned_objects": f.raw_scanned,
                    "skipped_for_memory": f.skipped_for_memory, "seconds": round(f.seconds, 2),
                    "process_peak_mb": round(f.process_peak_bytes / 2**20),
                }
                for f in (interesting + [f for f in self.files if f not in interesting])[:_REPORT_FILE_LIMIT]
            ],
        }
