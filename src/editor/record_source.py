# -*- coding: utf-8 -*-
"""The editor on a game whose translation is kept in a run record."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from src.editor.run_record import RunRecord
from src.editor.source import EditorSource, SaveOutcome
from src.games.base import GameModule, Line, RunFailed, TranslationOutcome
from src.pipeline.runner import GameRunner
from src.utils.path_manager import run_record_file, translation_cache_file


class RecordSource(EditorSource):
    def __init__(self, module: GameModule, path: Path, config: Any) -> None:
        self.module, self.run_path, self.config = module, Path(path), config
        self.guard = module.guard
        self.root = str(self.run_path)
        self.name = (self.run_path if self.run_path.is_dir() else self.run_path.parent).name

    def _record(self, language: str) -> RunRecord:
        return RunRecord(Path(run_record_file(self.config, self.root, language, self.module.id)))

    def languages(self) -> List[str]:
        folder = self._record("x").path.parent
        return sorted(path.stem for path in folder.glob("*.json")) if folder.is_dir() else []

    def cache_file(self, language: str) -> str:
        return translation_cache_file(self.config, self.root, None, language, self.module.id)

    def load(self, language: str) -> List[Dict[str, Any]]:
        return [{
            "file_path": entry.get("file") or "", "file_rel": entry.get("file") or self.name,
            "line": int(entry.get("line") or 0), "block_id": entry["id"], "source_ref": "",
            "kind": "string" if entry.get("kind") == "ui" else entry.get("kind") or "text",
            "speaker": entry.get("speaker") or "", "speaker_name": "",
            "protect_speaker": entry.get("protect_speaker", True),
            "original": entry["text"], "translated": entry.get("translation") or "",
            "rejected": entry.get("rejected") or "",
        } for entry in self._record(language).read()]

    def save(self, language: str, rows: List[Dict[str, Any]]) -> SaveOutcome:
        """Write the whole translation, with the edited lines, the way a run does."""
        record = self._record(language)
        entries = {entry["id"]: dict(entry) for entry in record.read()}
        if not entries:
            raise RunFailed(self.config.get_ui_text("editor_no_languages", "Run a translation first."))
        changed = record.changed_outputs()
        if changed:
            return SaveOutcome(conflicts=changed)

        runner = GameRunner(self.config, None)
        runner.configure(
            self.module, self.run_path, target_language=language,
            source_language=self.config.translation_settings.source_language or "auto",
            options=self.module.run_options(self.config))
        extraction = runner.session.reload([
            Line(id=key, text=entry["text"], file=entry.get("file") or "") for key, entry in entries.items()])
        present = {line.id for line in [*extraction.lines, *extraction.known]}
        result = SaveOutcome()
        for row in rows:
            if row["block_id"] in present and row["block_id"] in entries:
                entries[row["block_id"]].update(translation=row["translated"], rejected="")
                result.saved_ids.append(row["id"])
            else:
                result.failed_ids.append(row["id"])
        if not result.saved_ids:
            return result

        outcome = TranslationOutcome()
        for key, entry in entries.items():
            if key in present and entry.get("translation"):
                outcome.translations[key] = entry["translation"]
                outcome.by_text.setdefault(entry["text"], entry["translation"])
        written = runner.session.write(extraction, outcome)
        if written.failed:
            return SaveOutcome(errors=list(written.failed), failed_ids=result.failed_ids)
        record.save(list(entries.values()), written.outputs)
        result.saved_files = written.outputs or [written.output_path]
        return result
