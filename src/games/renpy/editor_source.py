# -*- coding: utf-8 -*-
"""The editor on a Ren'Py game: tl/<language>/*.rpy is the translation."""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.editor.source import EditorSource, SaveOutcome
from src.games.base import GameModule
from src.games.renpy.editor_files import load_language, save_edits, sync_strings_json
from src.games.renpy.folders import game_folder
from src.games.renpy.write.runtime_coverage import load_runtime_miss_log
from src.games.renpy.write.saving import get_diagnostics_dir, list_tl_languages
from src.utils.path_manager import resolve_project_root, translation_cache_file

logger = logging.getLogger(__name__)


class RenPyEditorSource(EditorSource):
    def __init__(self, module: GameModule, path: Path, config: Any) -> None:
        self.module, self.run_path, self.config = module, Path(path), config
        self.guard = module.guard
        self.root = game_folder(str(path)) or ""
        self.name = os.path.basename(os.path.dirname(self.root))
        self._snapshots: Dict[str, Tuple[int, int]] = {}
        self._session = time.strftime("%Y%m%d-%H%M%S")

    def languages(self) -> List[str]:
        return list_tl_languages(self.root) if self.root else []

    def output_dir(self, language: str) -> str:
        return os.path.join(self.root, "tl", language)

    def diagnostics_dir(self, language: str) -> str:
        return str(get_diagnostics_dir(self.output_dir(language), language))

    def missed_texts(self, language: str) -> List[Dict[str, Any]]:
        return load_runtime_miss_log(Path(self.diagnostics_dir(language)) / "runtime_missed_strings.jsonl")

    def cache_file(self, language: str) -> str:
        return translation_cache_file(self.config, resolve_project_root(self.root), str(self.run_path), language)

    def load(self, language: str) -> List[Dict[str, Any]]:
        loaded = load_language(self.root, language)
        self._snapshots = loaded.snapshots
        return loaded.rows

    def save(self, language: str, rows: List[Dict[str, Any]]) -> SaveOutcome:
        by_file: Dict[str, List[Dict[str, Any]]] = {}
        for row in rows:
            by_file.setdefault(row["file_path"], []).append(row)
        folder = self.output_dir(language)
        backup = os.path.join(self.diagnostics_dir(language), "editor_backup", self._session)
        result = save_edits(by_file, self._snapshots, backup, lang_dir=folder)
        saved = set(result.saved_ids)
        try:
            sync_strings_json(folder, {
                row["original"]: row["translated"] for row in rows
                if row["id"] in saved and row["kind"] == "string" and row["status"] == "translated" and not row["problem"]})
        except Exception as exc:  # the tl files are saved; strings.json follows with the next run
            logger.warning("strings.json was not updated: %s", exc)
        return result
