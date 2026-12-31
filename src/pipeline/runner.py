# -*- coding: utf-8 -*-
"""One translation run, the same for every game: extract, translate, write, report."""
from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from src.editor.run_record import RunRecord
from src.games.base import (
    BUSY, Extraction, GameModule, GameSession, Line, RunContext, RunFailed, RunStopped, TranslationOutcome, WriteResult,
)
from src.pipeline.base import PipelineResult, PipelineStage
from src.pipeline.constants import RENPY_TO_API_LANG
from src.pipeline.diagnostics import RunDiagnostics
from src.pipeline.line_translator import LineTranslator, engine_label
from src.pipeline.signals import Signal
from src.pipeline.translating import get_effective_translation_batch_size
from src.translation import TranslationEngine, TranslationManager
from src.translation.exceptions import EngineUnavailableError
from src.utils.encoding import whole_characters
from src.utils.path_manager import run_record_file

logger = logging.getLogger(__name__)

LOG_THROTTLE_SECONDS = 0.08


def _unwritten_files(written: WriteResult) -> List[Dict[str, Any]]:
    """The files that could not be written, together by reason: [{"why": "busy", "files": [names]}]."""
    groups: Dict[str, List[str]] = {}
    for file in written.failed:
        groups.setdefault(written.why.get(file, BUSY), []).append(Path(file).name)
    return [{"why": why, "files": names} for why, names in groups.items()]


class GameRunner:
    """Plain Python, no Qt: listeners are called in the thread that runs it."""

    def __init__(self, config: Any, translation_manager: TranslationManager) -> None:
        self.stage_changed = Signal("stage_changed")        # (stage, message)
        self.progress_updated = Signal("progress_updated")  # (current, total, text)
        self.log_message = Signal("log_message")            # (level, message)
        self.finished = Signal("finished")                  # (PipelineResult)
        self.show_warning = Signal("show_warning")          # (title, message)
        # One freshly translated line per batch, for the live preview:
        # (speaker, original, translation).
        self.line_translated = Signal("line_translated")

        self.config = config
        self.translation_manager = translation_manager
        self.error_log_path = Path("pipeline_debug.log")
        self.should_stop = False
        self.is_running = False
        self.stop_reason = ""
        self.ctx: Optional[RunContext] = None
        self.module: Optional[GameModule] = None
        self._session: Optional[GameSession] = None
        self._last_log_time = 0.0

    def configure(
        self,
        module: GameModule,
        path: Path | str,
        *,
        target_language: str,
        source_language: str = "auto",
        engine: TranslationEngine = TranslationEngine.GOOGLE,
        use_proxy: bool = False,
        from_scratch: bool = False,
        options: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.module = module
        self._session = None
        self.ctx = RunContext(
            path=Path(path),
            source_lang=RENPY_TO_API_LANG.get(source_language, source_language),
            target_lang=RENPY_TO_API_LANG.get(target_language, target_language),
            target_name=target_language, engine=engine, config=self.config, guard=module.guard,
            options=dict(options or {}), from_scratch=from_scratch, use_proxy=use_proxy,
            log=self.log_message.emit, progress=self.progress_updated.emit, line_done=self.line_translated.emit,
            cancelled=lambda: self.should_stop, stage=self._set_stage, warn=self.show_warning.emit,
            log_error=self._log_error, log_progress=self._log_progress, diagnostics=RunDiagnostics(),
        )

    @property
    def session(self) -> GameSession:
        if self._session is None:
            self._session = self.module.open(self.ctx)
        return self._session

    def batch_size(self) -> int:
        return get_effective_translation_batch_size(self.ctx.engine, self.config)

    def stop(self) -> None:
        self.should_stop = True
        self.log_message.emit("warning", self.config.get_ui_text("stop_requested"))

    # ── The run ─────────────────────────────────────────────────────────

    def run(self) -> None:
        self.is_running, self.should_stop, self.stop_reason = True, False, ""
        backup = None
        try:
            if self.ctx.from_scratch:
                backup = self.session.backup()
            result = self._run()
        except RunStopped:
            result = self._stopped()
        except RunFailed as exc:
            result = _failure(str(exc))
        except EngineUnavailableError as exc:
            result = _failure(exc.message)
        except Exception as exc:
            logger.exception("The run failed")
            result = _failure(self.config.get_log_text(
                "pipeline_unexpected_error", "Unexpected error: {error}", error=str(exc)))
        try:
            if backup is not None and not result.success:
                self.session.restore_backup(backup)
        finally:
            self.is_running = False
            self.finished.emit(result)

    def _run(self) -> PipelineResult:
        extraction = self.session.extract()
        self._raise_if_stopped()
        if not extraction.lines:
            written = self.session.write(extraction, TranslationOutcome())
            self._keep_record(extraction, TranslationOutcome(), written)
            return PipelineResult(
                True, self.config.get_ui_text("pipeline_all_already_translated"), PipelineStage.COMPLETED,
                stats=self._stats(extraction, TranslationOutcome(), written), output_path=written.output_path)

        self._set_stage(PipelineStage.TRANSLATING, self.config.get_ui_text("stage_translating"))
        outcome = self.translate(extraction.lines)
        for line in extraction.lines:
            found = outcome.translations.get(line.id)
            if found and found != line.text:
                outcome.translations[line.id] = whole_characters(found)
        if not outcome.translations:
            self._raise_if_stopped()
            if outcome.counts.get("sent", 1):
                raise RunFailed(self.config.get_ui_text("pipeline_translate_failed"))

        # Stopped after some lines were translated: save them instead of
        # discarding the work; the statistics call the run stopped.
        self._set_stage(PipelineStage.SAVING, self.config.get_ui_text("stage_saving"))
        written = self.session.write(extraction, outcome)
        self._keep_record(extraction, outcome, written)
        self._set_stage(PipelineStage.COMPLETED, self.config.get_ui_text("stage_completed"))
        stats = self._stats(extraction, outcome, written)
        message = " | ".join([self._summary(stats), *written.notes])
        return PipelineResult(True, message, PipelineStage.COMPLETED, stats=stats, output_path=written.output_path)

    def _keep_record(self, extraction: Extraction, outcome: TranslationOutcome, written: WriteResult) -> None:
        """Write down the game's lines for the editor, where it cannot read them from the game."""
        lines = [*extraction.lines, *extraction.known]
        if not self.module.keeps_record or not lines:
            return
        if extraction.known:
            lines.sort(key=lambda line: (line.file, line.line))
        record = RunRecord(Path(run_record_file(self.config, str(self.ctx.path), self.ctx.target_name, self.module.id)))
        try:
            record.write(lines, outcome, written.outputs)
        except OSError as exc:
            logger.warning("The editor's record was not written: %s", exc)

    def translate(self, lines: List[Line], context: Sequence[Line] = ()) -> TranslationOutcome:
        """Only the translation, without writing (also used by the editor).

        *context*: every line of the game, when *lines* are only some of them.
        """
        session, ctx = self.session, self.ctx
        translator = LineTranslator(
            self.translation_manager, ctx, session.cache_file,
            keep_line=session.keep_line, protected_names=session.protected_names,
            memory=None if ctx.from_scratch else session.memory(),
            context=context,
        )
        outcome = translator.translate(lines)
        if outcome.stop_reason:
            self.stop_reason = outcome.stop_reason
            self.should_stop = True
        return outcome

    def _raise_if_stopped(self) -> None:
        if self.should_stop:
            raise RunStopped

    def _stopped(self) -> PipelineResult:
        # A run halted by the engine's limit used to be reported as "Stopped by the user".
        if self.stop_reason == "quota":
            return _failure(self.config.get_log_text(
                "error_api_quota", engine=engine_label(self.ctx.engine, self.config.translation_settings)))
        return PipelineResult(False, self.config.get_ui_text("pipeline_user_stopped"), PipelineStage.IDLE)

    # ── Result ──────────────────────────────────────────────────────────

    def _stats(self, extraction: Extraction, outcome: TranslationOutcome, written: WriteResult) -> Dict[str, Any]:
        """Statistics of the game + what happened in this run.

        ``left``     lines that should have been translated but still show the
                     original (engine failure, blocked by the guard, never sent
                     because the run stopped, empty slot)
        ``kept``     lines that repeat the source on purpose (names, sounds)
        ``outcome``  "complete", "stopped" or "partial". Lines the guard blocked
                     do not make a run partial: every line was dealt with, and
                     sending them again rarely helps.
        """
        stats: Dict[str, Any] = dict(written.totals or _line_totals(extraction.lines, outcome))
        counts = outcome.counts
        stats.update({key: value for key, value in counts.items() if key != "stopped"})
        total, empty = stats.get("total", 0), int(stats.get("empty", 0))
        blocked, failed = int(counts.get("guard_blocked", 0)), int(counts.get("engine_failed", 0))
        unwritten = int(stats.get("unwritten", 0))
        unsent = failed + int(counts.get("not_reached", 0)) + unwritten
        untranslated = max(0, total - stats.get("translated", 0))
        left = min(untranslated, max(blocked + unsent, empty))
        percent = round((total - left) / total * 100.0, 1) if total else 100.0
        stopped = outcome.stopped
        stats.update(
            pending=failed + blocked, write_failures=len(written.failed),
            unwritten_files=_unwritten_files(written), syntax_issues=written.problems,
            stopped=stopped, saved_count=written.files_written,
            partial=bool(failed or blocked or written.failed or empty or stopped or written.problems),
            left=left, kept=untranslated - left, playable_count=total - left,
            playable_pct=min(percent, 99.9) if left else percent, stop_reason=self.stop_reason,
            outcome="stopped" if stopped else "partial" if unsent or empty or written.failed else "complete",
        )
        return stats

    def _summary(self, stats: Dict[str, Any]) -> str:
        total, translated = stats.get("total", 0), stats.get("translated", 0)
        text = self.config.get_log_text
        message = text(
            "pipeline_completed_detail",
            "Translated lines: {translated}/{total} ({pct}%). Same as the original: {same} "
            "(names, sounds, symbols or lines without a valid translation). "
            "Failed in this run: {failed} (engine) + {blocked} (blocked by the syntax guard). "
            "Files saved: {saved}.",
            translated=translated, total=total, pct=f"{translated / total * 100.0 if total else 0.0:.1f}",
            same=stats.get("same_as_source", 0), failed=stats.get("engine_failed", 0),
            blocked=stats.get("guard_blocked", 0), saved=stats["saved_count"],
        )
        if stats.get("outcome") != "complete":
            message = text("pipeline_completed_partial_prefix", "Translation finished with pending lines.") + " " + message
        if self.stop_reason == "quota":
            engine = engine_label(self.ctx.engine, self.config.translation_settings)
            message = text("error_api_quota", engine=engine) + " " + message
        return message

    # ── Listeners ───────────────────────────────────────────────────────

    def _set_stage(self, stage: PipelineStage, message: str = "") -> None:
        self.stage_changed.emit(stage.value, message)
        label = self.config.get_log_text(f"stage_{stage.value}", stage.value.upper())
        self.log_message.emit("info", f"[{label}] {message}")

    def _log_progress(self, level: str, message: str) -> None:
        now = time.time()
        if level in ("error", "warning") or now - self._last_log_time > LOG_THROTTLE_SECONDS:
            self.log_message.emit(level, message)
            self._last_log_time = now

    def _log_error(self, message: str) -> None:
        if getattr(self.config, "debug_mode", False):
            try:
                with self.error_log_path.open("a", encoding="utf-8") as file:
                    file.write(message + "\n")
            except OSError as exc:
                logger.debug("The error log could not be written: %s", exc)
        self.ctx.diagnostics.report.mark_skipped("pipeline", f"error:{message}")


def _failure(message: str) -> PipelineResult:
    return PipelineResult(False, message, PipelineStage.ERROR, error=message)


def _line_totals(lines: List[Line], outcome: TranslationOutcome) -> Dict[str, int]:
    changed = sum(1 for line in lines if outcome.translations.get(line.id, line.text) != line.text)
    return {"total": len(lines), "translated": changed, "same_as_source": len(lines) - changed, "empty": 0}
