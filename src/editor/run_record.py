# -*- coding: utf-8 -*-
"""The lines of a game's last run, kept so the editor can open them.

Ren'Py games hold their translation in readable files. The other engines get a
patch, a package or changed data files, so the runner writes down what it put
there: one JSON file per game and language, in the app's data folder.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from src.games.base import Line, TranslationOutcome
from src.utils.encoding import read_json_safely, save_json_safely

logger = logging.getLogger(__name__)


def _stamp(path: str) -> Optional[List[int]]:
    try:
        stat = os.stat(path)
    except OSError:
        return None
    return [stat.st_mtime_ns, stat.st_size]


@dataclass
class RunRecord:
    path: Path
    outputs: Dict[str, Optional[List[int]]] = field(default_factory=dict)   # written file -> (time, size)

    def read(self) -> List[Dict[str, Any]]:
        """The lines, or [] when there is no usable record."""
        try:
            data = read_json_safely(self.path) if self.path.is_file() else None
        except (OSError, ValueError) as exc:
            logger.warning("The record %s cannot be read: %s", self.path, exc)
            return []
        if not isinstance(data, dict) or not isinstance(data.get("lines"), list):
            return []
        self.outputs = dict(data.get("outputs") or {})
        return [line for line in data["lines"] if isinstance(line, dict) and "id" in line and "text" in line]

    def write(self, lines: Iterable[Line], outcome: TranslationOutcome, outputs: Iterable[str]) -> None:
        self.save([{
            "id": line.id, "text": line.text, "speaker": line.speaker,
            "protect_speaker": line.protect_speaker, "file": line.file, "line": line.line,
            "kind": line.kind, "translation": outcome.translations.get(line.id, line.translation),
            "rejected": outcome.rejected.get(line.id, ""),
        } for line in lines], outputs)

    def save(self, entries: List[Dict[str, Any]], outputs: Iterable[str]) -> None:
        self.outputs = {path: _stamp(path) for path in outputs}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not save_json_safely(self.path, {"version": 1, "outputs": self.outputs, "lines": entries}):
            raise OSError(f"{self.path} could not be written")

    def changed_outputs(self) -> List[str]:
        """Files of the game that something else changed since they were written (after ``read``)."""
        return [path for path, stamp in self.outputs.items() if _stamp(path) != stamp]
