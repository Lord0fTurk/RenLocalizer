"""Remembers which loose files RenLocalizer took out of the game's archives.

A game update often arrives as a new .rpa next to the files extracted from the
old one. Those old files may be replaced; a patch the user installed by hand may
not. The ledger (``game/.renlocalizer_extracted.json``, a dot name Ren'Py does
not load) stores size and CRC of every extracted file, so the two can be told apart.
"""

import json
import logging
import os
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)

LEDGER_NAME = ".renlocalizer_extracted.json"
_CHUNK = 1024 * 1024
_SCRIPT_SUFFIXES = (".rpy", ".rpyc", ".rpym", ".rpymc")


def file_fingerprint(path: Path) -> List[int]:
    crc = 0
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK):
            crc = zlib.crc32(chunk, crc)
    return [path.stat().st_size, crc]


class ExtractionLedger:
    def __init__(self, game_dir: Path):
        self.game_dir = Path(game_dir)
        self.path = self.game_dir / LEDGER_NAME
        self.files: Dict[str, List[int]] = {}
        self.archives: Dict[str, List[int]] = {}
        # Archives that contained each file, by name. An empty list means that a newer
        # copy of its last archive no longer has the file.
        self.origins: Dict[str, List[str]] = {}
        # Names settled by an archive earlier in this run; it wins over later ones.
        self.claimed: Set[str] = set()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.files = dict(data["files"])
            self.archives = dict(data["archives"])
            self.origins = {key: list(names) for key, names in dict(data.get("origins", {})).items()}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as exc:
            logger.warning("Ignoring unreadable extraction record %s: %s", self.path, exc)
            self.files, self.archives, self.origins = {}, {}, {}

    @staticmethod
    def key(name: str) -> str:
        return os.path.normcase(name).replace("\\", "/")

    def _archive_key(self, archive: Path) -> str:
        return self.key(archive.relative_to(self.game_dir).as_posix())

    @staticmethod
    def _signature(archive: Path) -> List[int]:
        stat = archive.stat()
        return [stat.st_size, stat.st_mtime_ns]

    def seen(self, archive: Path) -> bool:
        """The same archive was handled in an earlier run and kept."""
        return self.archives.get(self._archive_key(archive), [])[:2] == self._signature(archive)

    def had_conflicts(self, archive: Path) -> bool:
        entry = self.archives.get(self._archive_key(archive), [])
        return len(entry) > 2 and bool(entry[2])

    def remember(self, archive: Path, conflicts: bool) -> None:
        self.archives[self._archive_key(archive)] = [*self._signature(archive), int(conflicts)]

    def forget(self, archive: Path) -> None:
        self.archives.pop(self._archive_key(archive), None)

    def note_contents(self, archive: Path, names: Set[str]) -> None:
        """Record which files *archive* holds now, dropping those it no longer has."""
        source = self._archive_key(archive)
        for key, sources in self.origins.items():
            if source in sources and key not in names:
                sources.remove(source)
        for key in names:
            if key in self.files:
                sources = self.origins.setdefault(key, [])
                if source not in sources:
                    sources.append(source)

    def remove_dropped_scripts(self) -> List[str]:
        """Delete scripts that an updated archive no longer contains.

        Ren'Py would load the old copy next to the renamed or split new one
        ("label is defined twice"). Only a file that is still exactly what we
        extracted is removed; anything the user changed stays.
        """
        dropped = [key for key, sources in self.origins.items() if not sources]
        removed: List[str] = []
        # Sources first: a .rpyc may have been recompiled from the .rpy next to it.
        for key in sorted(dropped, key=lambda name: name.endswith(("c",))):
            path = self.game_dir / key
            try:
                if key.endswith(_SCRIPT_SUFFIXES) and path.is_file():
                    source_key = key[:-1] if key.endswith("c") else key
                    source_there = source_key != key and (self.game_dir / source_key).is_file()
                    if source_there or not (source_key in removed or self.is_ours(key, file_fingerprint(path))):
                        logger.info("Keeping %s: it was changed after extraction", key)
                    else:
                        path.unlink()
                        removed.append(key)
                        compiled = path.with_name(path.name + "c")
                        if source_key == key and key + "c" not in self.origins and compiled.is_file():
                            compiled.unlink()  # made by Ren'Py from the file just removed
            except OSError as exc:
                logger.warning("Could not remove the outdated file %s: %s", path, exc)
                continue  # tried again on the next run
            self.origins.pop(key, None)
            self.files.pop(key, None)
        return removed

    def is_ours(self, key: str, fingerprint: Optional[List[int]]) -> bool:
        return fingerprint is not None and self.files.get(key) == fingerprint

    def save(self) -> None:
        temporary = self.path.with_name(self.path.name + ".tmp")
        try:
            temporary.write_text(json.dumps({"files": self.files, "archives": self.archives,
                                             "origins": self.origins}), encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError as exc:
            logger.warning("Could not save the extraction record: %s", exc)
            temporary.unlink(missing_ok=True)
