# -*- coding: utf-8 -*-
"""Reading and writing one Ren'Py game (see src/games/base.py)."""

import os
import logging
from functools import cached_property
import json
import time
from typing import Optional, List, Dict, Any
from pathlib import Path


from src.utils.encoding import save_text_safely
from src.games.renpy.extract.tl_parser import TLParser, TranslationFile, TranslationEntry, get_translation_stats
from src.games.renpy.extract.parser import RenPyParser
from src.games.renpy.extract.output_formatter import RenPyOutputFormatter

from src.games.base import (
    Extraction, GameSession, Line, RunContext, RunFailed, RunStopped, TranslationOutcome, WriteResult,
)
from src.utils.path_manager import probe_directory_writable, translation_cache_file, unwrap_mac_app

from src.pipeline.base import PipelineStage
from src.games.renpy.patterns import (
    DEEP_SCAN_VAR_ONLY_RE,
    DEEP_SCAN_MARKUP_STRIP_RE,
    LATIN_EXTENDED_CHAR_RE,
    STRING_PAIR_BLOCK_RE,
    DIALOGUE_PAIR_BLOCK_RE,
)
from src.pipeline.constants import RENPY_TO_API_LANG, is_rtl_language
from src.games.renpy.extract.validating import (
    find_rpymc_files, has_rpa_files,
    normalize_tl_encodings,
    is_generated_export_file, is_runtime_hook_enabled as _is_hook_enabled,
    emit_scan_progress as _emit_scan,
    has_game_script_files,
)
from src.games.renpy.extract.extraction import (
    run_extraction, generate_all_strings_file, generate_native_tlid_content, merge_tl_content,
    reopen_stale_tl_entries, collect_coverage_warnings,
    drop_shipped_duplicate_strings, shipped_tl_strings, free_tl_path,
)
from src.pipeline.translating import is_aggressive_extraction_mode as _is_aggressive
from src.games.renpy.write.saving import (
    generate_strings_json,
    write_translation_reports,
    emit_coverage_warning_summary,
    manage_runtime_hook,
    create_language_init_file,
    get_diagnostics_dir,
)



class RenPySession(GameSession):
    """One run on a Ren'Py game, or on one tl/<language> folder of it (TL mode).

    Options: ``auto_unren``, ``include_deep_scan``, ``include_rpyc`` (None: the
    setting decides), ``tl_mode``.
    """

    def __init__(self, ctx: RunContext) -> None:
        self.ctx = ctx
        self.config = ctx.config
        self.logger = logging.getLogger(__name__)
        self.tl_parser = TLParser()
        self.diagnostic_report = ctx.diagnostics.report
        self.normalize_count = 0
        self.rpymc_entries: List[TranslationEntry] = []
        self._last_diagnostic_path: Optional[str] = None
        self._deep_scan_completed_in_generating = False
        self._syntax_issues: List[str] = []

        options = ctx.options
        self.is_tl_mode = bool(options.get("tl_mode", False))
        self.auto_unren = bool(options.get("auto_unren", True))
        self.include_deep_scan = bool(options.get("include_deep_scan", False))
        self._rpyc_explicit = options.get("include_rpyc") is not None
        self.include_rpyc = bool(options.get("include_rpyc"))

        self.game_exe_path = unwrap_mac_app(str(ctx.path))  # Game.app -> Contents/Resources/autorun
        self.project_path = self._project_folder(self.game_exe_path)
        by_code = {code.lower(): name for name, code in RENPY_TO_API_LANG.items()}
        self.target_language = by_code.get(ctx.target_name.lower(), ctx.target_name)
        ctx.target_name = self.target_language

        # Set by extract() for write().
        self._files: List[TranslationFile] = []
        self._tl_path = self._lang_dir = self._game_dir = self._output_dir = ""

    @staticmethod
    def _project_folder(path: str) -> str:
        """The folder that holds game/, from the game, its game/ folder or its launcher."""
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        if os.path.basename(folder).lower() == 'game':
            return os.path.dirname(folder)
        parent = os.path.dirname(folder)
        if not os.path.isdir(os.path.join(folder, 'game')) and os.path.isdir(os.path.join(parent, 'game')):
            return parent
        return folder

    # ── GameSession ─────────────────────────────────────────────────────

    @property
    def cache_file(self) -> Path:
        return Path(translation_cache_file(self.config, self.project_path, self.game_exe_path, self.target_language))

    def extract(self) -> Extraction:
        return self._extract_tl_folder() if self.is_tl_mode else self._extract_game()

    def write(self, extraction: Extraction, outcome: TranslationOutcome) -> WriteResult:
        translations = {**outcome.by_text, **outcome.translations}
        saved, failed = self._save_tl_files(self._files, translations)
        files = self._files
        if extraction.lines:
            if not self.is_tl_mode:
                self._remove_stale_rpyc()
            self._remove_old_segments()
            language = os.path.basename(self._lang_dir) if self.is_tl_mode else self.target_language
            files = [file for file in self.tl_parser.parse_directory(self._tl_path, language)
                     if not self._is_generated_export_file(file.file_path)]

        if self._game_dir and os.path.isdir(self._game_dir):
            self._create_language_init_file(self._game_dir)
            if self.is_tl_mode:
                if extraction.lines:
                    self._generate_strings_json(files, self._lang_dir, extra_translations=translations)
                self._manage_runtime_hook()
            else:
                strings = self._generate_strings_json(files, self._lang_dir, extra_translations=translations or None)
                self._manage_runtime_hook()
                self._export_saved_strings(self._game_dir, os.path.basename(self._lang_dir), strings)
                self._drop_shipped_duplicates(self._lang_dir)

        if extraction.lines or not self.is_tl_mode:
            try:
                self._write_translation_reports(self._lang_dir)
                if not self.is_tl_mode:
                    self._emit_coverage_warning_summary()
            except Exception as exc:
                self.logger.debug(f"Failed to write translation reports: {exc}")

        notes = [self.config.get_log_text('log_tl_normalized', count=self.normalize_count)] if self.normalize_count else []
        return WriteResult(saved, failed, self._output_dir, totals=get_translation_stats(files),
                           problems=len(self._syntax_issues), notes=notes)

    def keep_line(self, line: Line) -> bool:
        if line.speaker.strip().lower() == 'style_prefix':  # an identifier, not a speaker
            return False
        # Spoken dialogue (a speaker is present) is never dropped by the code
        # heuristics; the save step already follows that rule, so filtering it
        # here only left such lines untranslated ("Ahhh...(thought)").
        return (not self._formatter.rejects_for_translation(line.text, speaker=line.speaker)
                or line.text in self._get_marked_texts())

    @cached_property
    def _formatter(self) -> RenPyOutputFormatter:
        return RenPyOutputFormatter()

    def _lines(self, entries: List[TranslationEntry]) -> List[Line]:
        return [Line(
            id=entry.translation_id or TLParser.make_translation_id(
                entry.file_path, entry.line_number, entry.original_text, entry.context_path,
                getattr(entry, 'raw_text', None)),
            text=entry.original_text, speaker=entry.character or '', file=entry.file_path,
            line=entry.line_number, kind=entry.entry_type,
        ) for entry in entries]

    def _log_count(self, entries: List[TranslationEntry]) -> None:
        self.ctx.log("info", self.config.get_ui_text("pipeline_entries_to_translate").replace("{count}", str(len(entries))))

    def backup(self) -> Any:
        from src.games.renpy.write.backup import backup_tl_language_dir
        from src.utils.path_manager import get_project_id

        folder = Path(self.game_exe_path) if self.is_tl_mode else Path(self.project_path) / "game" / "tl" / self.target_language
        saved = backup_tl_language_dir(
            folder, Path(self.config.data_dir), get_project_id(self.project_path or str(folder)), self.target_language)
        if saved is None:
            return None
        self.ctx.log("info", self.config.get_log_text(
            "log_from_scratch_backup", "Backed up existing translation to: {path}", path=str(saved)))
        return saved, folder

    def restore_backup(self, token: Any) -> None:
        from src.games.renpy.write.backup import restore_tl_backup

        saved, folder = token
        if restore_tl_backup(saved, folder):
            self.ctx.log("info", self.config.get_log_text(
                "log_from_scratch_restored", "Restored previous playable translation from backup."))
        else:
            self.ctx.log("error", f"Could not finish restoring the translation. Backup available at: {saved}")

    # ── Extraction ──────────────────────────────────────────────────────

    def _extract_game(self) -> Extraction:
        """Archives, templates and every scan: a game folder."""
        self.ctx.stage(PipelineStage.VALIDATING, self.config.get_ui_text("stage_validating"))

        if is_rtl_language(self.target_language):
            self.ctx.log(
                "info",
                "[RTL] Target language is Right-to-Left (RTL). Ensure a compatible font is installed or use Toolbox -> Font Injector if characters appear disconnected.",
            )

        is_file = os.path.isfile(self.game_exe_path)
        is_dir = os.path.isdir(self.game_exe_path)

        if not is_file and not is_dir:
            raise RunFailed(self.config.get_ui_text("pipeline_invalid_exe") + f" (path does not exist: {self.game_exe_path})")

        project_path = self.project_path
        game_dir = os.path.join(project_path, 'game')

        if not os.path.isdir(game_dir):
            raise RunFailed(self.config.get_ui_text("pipeline_game_folder_missing"))

        if not probe_directory_writable(game_dir):
            raise RunFailed(self.config.get_ui_text(
                    "pipeline_game_folder_not_writable",
                    "The game folder is not writable: {path}. Move the game to a user folder "
                    "(e.g. Documents) or run RenLocalizer as administrator.",
                ).replace("{path}", game_dir))

        # Only the game's own scripts count: tl/, the bundled renpy/ engine and
        # our zzz_* files made archive-only games look "ready" (issue #20).
        has_rpy = has_game_script_files(game_dir, ('.rpy',))
        has_rpyc = has_game_script_files(game_dir, ('.rpyc',))
        has_rpa = self._has_rpa_files(game_dir)

        if has_rpa and not has_rpy and not has_rpyc and not self.auto_unren:
            raise RunFailed(self.config.get_ui_text(
                    "pipeline_rpa_extraction_disabled",
                    "The game's scripts are packed in .rpa archives, but archive extraction is "
                    "disabled. Enable automatic extraction (CLI: --extract-rpa) and run again.",
                ))

        should_scan_rpym = getattr(self.config.translation_settings, 'scan_rpym_files', False)

        if should_scan_rpym:
            rpymc_files = self._find_rpymc_files(game_dir)
            if rpymc_files:
                from src.games.renpy.extract.rpyc_reader import extract_texts_from_rpyc
                for rpymc_path in rpymc_files:
                    try:
                        texts = extract_texts_from_rpyc(rpymc_path, config_manager=self.config)
                        for t in texts:
                            text_val = t.get('text') or ""
                            if not text_val:
                                continue
                            ctx_path = t.get('context_path') or []
                            if isinstance(ctx_path, str):
                                ctx_path = [ctx_path]
                            entry = TranslationEntry(
                                original_text=text_val,
                                translated_text="",
                                file_path=str(rpymc_path),
                                line_number=t.get('line_number', 0) or 0,
                                entry_type="rpymc",
                                character=t.get('character'),
                                source_comment=None,
                                block_id=None,
                                context_path=ctx_path,
                                translation_id=TLParser.make_translation_id(
                                    str(rpymc_path), t.get('line_number', 0) or 0, text_val, ctx_path, t.get('raw_text')
                                )
                            )
                            self.rpymc_entries.append(entry)
                    except Exception as e:
                        msg = f".rpymc extraction failed: {rpymc_path} ({e})"
                        self.ctx.log('warning', msg)
                        self.ctx.log_error(msg)
                self.ctx.log('debug', self.config.get_log_text('rpymc_entry_count', count=len(self.rpymc_entries)))
        else:
            self.ctx.log('debug', "Skipping .rpymc scan (scan_rpym_files disabled)")

        if self.ctx.cancelled():
            raise RunStopped

        needs_extraction = has_rpa and self.auto_unren
        needs_decompile = not has_rpy and has_rpyc and self.auto_unren

        if needs_extraction or needs_decompile:
            self.ctx.log("info", self.config.get_log_text('rpa_extraction_needed'))
            self.ctx.stage(PipelineStage.UNRPA, self.config.get_ui_text("stage_unren"))

            success = self._run_extraction(project_path)
            if not success:
                import os as _os
                if _os.name != "nt" and has_rpyc:
                    self.ctx.log("warning", self.config.get_log_text('log_rpa_failed_rpyc_continue'))
                else:
                    raise RunFailed(self.config.get_ui_text("unren_launch_failed").format(error=""))

            has_rpy = has_game_script_files(game_dir, ('.rpy',))
            has_rpyc = has_game_script_files(game_dir, ('.rpyc',))

        if not has_rpy and not has_rpyc:
            # Nothing of the game itself to translate: carrying on would only
            # translate Ren'Py engine strings and report "100% translated".
            raise RunFailed(self.config.get_ui_text(
                    "pipeline_no_game_scripts",
                    "No game scripts (.rpy/.rpyc) were found in the game folder, so there is "
                    "nothing of the game to translate. If the game uses .rpa archives, check "
                    "that they could be extracted.",
                ))

        if not has_rpy and has_rpyc:
            if getattr(self, '_rpyc_explicit', False):
                rpyc_enabled = bool(getattr(self, 'include_rpyc', False))
            else:
                rpyc_enabled = getattr(self.config.translation_settings, 'enable_rpyc_reader', False) or getattr(self, 'include_rpyc', False)
            if rpyc_enabled:
                self.ctx.log("info", self.config.get_ui_text("pipeline_rpyc_only_mode", "RPYC-only mode: No .rpy files found, reading .rpyc files directly."))
            else:
                raise RunFailed(self.config.get_ui_text("pipeline_no_rpy_files") + " " + self.config.get_ui_text("pipeline_enable_rpyc_hint", "(Try enabling RPYC Reader)"))

        if self.ctx.cancelled():
            raise RunStopped

        self.ctx.stage(PipelineStage.GENERATING, self.config.get_ui_text("stage_generating"))
        # The game's own .rpy files are never rewritten: wrapping literals in _()
        # edited dialogue (a 'text' inside a quoted line) and left no backup.

        if self.ctx.cancelled():
            raise RunStopped

        self.ctx.stage(PipelineStage.GENERATING, f"{self.config.get_ui_text('stage_generating')} ({self.target_language})")

        tl_dir = os.path.join(game_dir, 'tl', self.target_language)

        self.ctx.log("info", "Full extraction mode enabled: running translation template generation on every run.")
        success = self._run_translate_command(project_path)

        if not success and not os.path.isdir(tl_dir):
            raise RunFailed(self.config.get_ui_text("pipeline_translate_failed"))

        if self.ctx.cancelled():
            raise RunStopped

        self.ctx.stage(PipelineStage.PARSING, self.config.get_ui_text("stage_parsing"))

        reverse_lang_map = {v.lower(): k for k, v in RENPY_TO_API_LANG.items()}
        renpy_lang = reverse_lang_map.get(self.target_language.lower(), self.target_language)

        tl_path = os.path.join(game_dir, 'tl')
        self._drop_shipped_duplicates(os.path.join(tl_path, renpy_lang))
        tl_files = self.tl_parser.parse_directory(tl_path, renpy_lang)

        target_tl_dir = os.path.normcase(os.path.join(tl_path, renpy_lang))
        filtered_files: List[TranslationFile] = []
        for tl_file in tl_files:
            if self._is_generated_export_file(tl_file.file_path):
                self.ctx.log("debug", f"[ExportFilter] Skipping generated export file: {tl_file.file_path}")
                continue
            fp_norm = os.path.normcase(tl_file.file_path)
            if fp_norm.startswith(target_tl_dir):
                tl_file.entries = [
                    e for e in tl_file.entries
                    if os.path.normcase(e.file_path or tl_file.file_path).startswith(target_tl_dir)
                ]
                filtered_files.append(tl_file)
            else:
                self.ctx.log("info", self.config.get_log_text('other_lang_folder_skipped', path=tl_file.file_path))
        tl_files = filtered_files

        if getattr(self, 'include_deep_scan', False) and not getattr(self, '_deep_scan_completed_in_generating', False):
            self._run_deep_scan(tl_files, game_dir, tl_path, renpy_lang)

        _unrpyc_enabled = getattr(self.config.translation_settings, 'enable_unrpyc_decompile', True)
        if getattr(self, '_rpyc_explicit', False) and not getattr(self, 'include_rpyc', False):
            _unrpyc_enabled = False
        if _unrpyc_enabled and has_rpyc:
            self._run_unrpyc_decompile_scan(has_rpyc, game_dir, tl_path, renpy_lang, tl_files)

        try:
            normalized = self._normalize_tl_encodings(os.path.join(tl_path, renpy_lang))
            if normalized:
                self.ctx.log("info", self.config.get_log_text('log_tl_normalized', count=normalized))
                self.normalize_count = normalized
        except Exception as e:
            msg = self.config.get_log_text('encoding_normalize_failed', path="tl", error=str(e))
            self.ctx.log("warning", msg)
            self.ctx.log_error(msg)

        if not tl_files:
            raise RunFailed(self.config.get_ui_text("pipeline_files_not_found_parse"))

        reopened_counts = self._reopen_stale_tl_entries(tl_files)
        if reopened_counts['reopened']:
            self.ctx.log("info",
                f"Reopened stale TL entries for retranslation: {reopened_counts['reopened']} "
                f"(corrupted={reopened_counts['corrupted']}, unchanged_core_ui={reopened_counts['unchanged_core_ui']})")

        all_entries, _source_copies = self._collect_entries_to_translate(tl_files)
        if _source_copies:
            self.ctx.log("info", self.config.get_log_text(
                'log_tl_source_copies',
                "{count} lines still contain the original text (Ren'Py template) and will be translated.",
                count=_source_copies,
            ))

        use_native = getattr(self.config.translation_settings, 'output_mode', 'strings') in ('native', 'hybrid')
        if use_native:
            existing_texts = {e.original_text for e in all_entries}
            ui_injected = 0
            native_sources = []
            if hasattr(self, '_native_ui_entries') and self._native_ui_entries:
                native_sources.append(('UI', self._native_ui_entries))
            if hasattr(self, '_native_deepscan_entries') and self._native_deepscan_entries:
                native_sources.append(('deep scan', self._native_deepscan_entries))
            for source_name, source_list in native_sources:
                for e_data in source_list:
                    text = e_data.get('text', '')
                    if not text or text in existing_texts:
                        continue
                    entry = TranslationEntry(
                        original_text=text,
                        translated_text="",
                        file_path=e_data.get('file_path', '_native_ui.rpy'),
                        line_number=e_data.get('line_number', 0) or 1,
                        entry_type='string',
                        translation_id=TLParser.make_translation_id(
                            e_data.get('file_path', '_native_ui.rpy'),
                            e_data.get('line_number', 0) or 1,
                            text
                        )
                    )
                    all_entries.append(entry)
                    existing_texts.add(text)
                    ui_injected += 1
            if ui_injected:
                self.ctx.log('info', f"Injected {ui_injected} native UI/deepscan entries into translation pipeline.")

        try:
            self.diagnostic_report.project = os.path.basename(os.path.abspath(game_dir))
            self.diagnostic_report.target_language = self.target_language
            for tl_file in tl_files:
                for e in tl_file.entries:
                    fp = e.file_path or tl_file.file_path
                    self.diagnostic_report.add_extracted(fp, {
                        'text': e.original_text,
                        'line_number': e.line_number,
                        'context_path': getattr(e, 'context_path', [])
                    })
        except Exception:
            self.logger.debug("Failed to extract error attributes (dup)")

        try:
            self._collect_coverage_warnings(game_dir)
        except Exception as exc:
            self.logger.debug(f"Coverage warning collection failed: {exc}")

        self._files, self._tl_path, self._lang_dir = tl_files, str(tl_path), os.path.join(tl_path, renpy_lang)
        self._game_dir, self._output_dir = str(game_dir), tl_dir
        if all_entries:
            self._log_count(all_entries)
            if self.rpymc_entries:
                self.ctx.log('info', self.config.get_log_text('rpymc_adding_entries', count=len(self.rpymc_entries)))
                all_entries.extend(self.rpymc_entries)
        return Extraction(self._lines(all_entries))

    def _extract_tl_folder(self) -> Extraction:
        """TL mode: only what is still missing in an existing tl/<language> folder."""
        reverse_lang_map = {v.lower(): k for k, v in RENPY_TO_API_LANG.items()}
        target_iso = self.ctx.target_name.lower()
        renpy_lang = reverse_lang_map.get(target_iso, target_iso)

        self.target_language = self.ctx.target_name = renpy_lang
        self.project_path = os.path.abspath(Path(self.game_exe_path).parent.parent) 

        self.ctx.stage(PipelineStage.PARSING, self.config.get_ui_text("stage_parsing"))

        if is_rtl_language(renpy_lang) or is_rtl_language(target_iso):
            self.ctx.log(
                "info",
                "[RTL] Target language is Right-to-Left (RTL). Ensure a compatible font is installed or use Toolbox -> Font Injector if characters appear disconnected.",
            )

        p = Path(self.game_exe_path)
        lang_dir: Optional[Path] = None
        tl_path: Optional[Path] = None

        target_dir_names: List[str] = []
        for name in [renpy_lang, target_iso]:
            if name and name not in target_dir_names:
                target_dir_names.append(name)

        def matches_name(path_obj):
            return path_obj.name.lower() in target_dir_names

        if matches_name(p) and p.parent.name.lower() == "tl":
            lang_dir = p
            tl_path = p.parent
        elif p.name.lower() == "tl":
            tl_path = p
            for name in target_dir_names:
                candidate = tl_path / name
                if candidate.exists():
                    lang_dir = candidate
                    break
        if lang_dir is None and (p / "tl").exists():
            tl_path = p / "tl"
            for name in target_dir_names:
                candidate = tl_path / name
                if candidate.exists():
                    lang_dir = candidate
                    break
        if lang_dir is None:
            for name in target_dir_names:
                candidate = p / name
                if candidate.exists():
                    lang_dir = candidate
                    tl_path = p if p.name.lower() == "tl" else p.parent if p.parent.name.lower() == "tl" else p
                    break
        if lang_dir is None and p.is_dir():
            try:
                has_rpy = next(p.rglob("*.rpy"), None) is not None
            except Exception:
                has_rpy = False
            if has_rpy:
                lang_dir = p
                tl_path = p.parent if p.parent else p

        if lang_dir is None:
            raise RunFailed(self.config.get_log_text('tl_dir_not_found', path=f"{p} ({'/'.join(target_dir_names)})"))

        if not lang_dir.exists():
            raise RunFailed(self.config.get_log_text('tl_dir_not_found', path=str(lang_dir)))

        if not probe_directory_writable(str(lang_dir)):
            raise RunFailed(self.config.get_ui_text(
                    "pipeline_game_folder_not_writable",
                    "The game folder is not writable: {path}. Move the game to a user folder "
                    "(e.g. Documents) or run RenLocalizer as administrator.",
                ).replace("{path}", str(lang_dir)))

        self.ctx.log("info", self.config.get_log_text('tl_directory_info', tl_path=str(tl_path), lang_dir=lang_dir.name, input=target_iso))

        game_dir = None
        try:
            if lang_dir.parent.name.lower() == "tl":
                game_dir = lang_dir.parent.parent
            elif tl_path and tl_path.name.lower() == "tl":
                game_dir = tl_path.parent
        except Exception:
            game_dir = None

        self._drop_shipped_duplicates(str(lang_dir))
        tl_files = self.tl_parser.parse_directory(str(tl_path), lang_dir.name)

        target_tl_dir = os.path.normcase(os.path.join(str(tl_path), lang_dir.name))
        filtered_files: List[TranslationFile] = []
        for tl_file in tl_files:
            if self._is_generated_export_file(tl_file.file_path):
                self.ctx.log("debug", f"[ExportFilter] Skipping generated export file: {tl_file.file_path}")
                continue
            fp_norm = os.path.normcase(tl_file.file_path)
            if fp_norm.startswith(target_tl_dir):
                tl_file.entries = [
                    e for e in tl_file.entries
                    if os.path.normcase(e.file_path or tl_file.file_path).startswith(target_tl_dir)
                ]
                filtered_files.append(tl_file)
            else:
                self.ctx.log("info", self.config.get_log_text('log_other_lang_skipped', path=tl_file.file_path))
        tl_files = filtered_files

        try:
            normalized = self._normalize_tl_encodings(str(lang_dir))
            if normalized:
                self.ctx.log("info", self.config.get_log_text('log_tl_normalized', count=normalized))
                self.normalize_count = normalized
        except Exception as e:
            msg = self.config.get_log_text('encoding_normalize_failed', path=str(lang_dir), error=str(e))
            self.ctx.log("warning", msg)
            self.ctx.log_error(msg)

        if not tl_files:
            raise RunFailed(self.config.get_ui_text("pipeline_files_not_found_parse"))

        reopened_counts = self._reopen_stale_tl_entries(tl_files)
        if reopened_counts['reopened']:
            self.ctx.log("info",
                f"Reopened stale TL entries for retranslation: {reopened_counts['reopened']} "
                f"(corrupted={reopened_counts['corrupted']}, unchanged_core_ui={reopened_counts['unchanged_core_ui']})")

        # Ren'Py SDK templates copy the source into the translation slot;
        # treating that as "done" meant TL mode translated nothing on a
        # freshly generated tl/<lang> folder.
        all_entries, source_copies = self._collect_entries_to_translate(tl_files)
        if source_copies:
            self.ctx.log("info", self.config.get_log_text(
                'log_tl_source_copies',
                "{count} lines still contain the original text (Ren'Py template) and will be translated.",
                count=source_copies,
            ))

        try:
            self.diagnostic_report.project = os.path.basename(os.path.abspath(self.game_exe_path))
            self.diagnostic_report.target_language = self.target_language
            for tl_file in tl_files:
                for e in tl_file.entries:
                    fp = e.file_path or tl_file.file_path
                    self.diagnostic_report.add_extracted(fp, {
                        'text': e.original_text,
                        'line_number': e.line_number,
                        'context_path': getattr(e, 'context_path', [])
                    })
        except Exception:
            self.logger.debug("Failed to extract error attributes from translation error")

        self._files, self._tl_path, self._lang_dir = tl_files, str(tl_path), str(lang_dir)
        self._game_dir = str(game_dir) if game_dir and game_dir.exists() else ""
        self._output_dir = str(lang_dir)
        if all_entries:
            self._log_count(all_entries)
        return Extraction(self._lines(all_entries))

    def _emit_scan_progress(self, label, current, total, file_path, step=25):
        _emit_scan(self.ctx.log, label, current, total, file_path, step)


    def _is_aggressive_extraction_mode(self):
        return _is_aggressive(self.config)

    def _get_marked_texts(self):
        """Strings the author marked with _() in this game: from extraction,
        plus a scan of the game's .rpy files (TL mode has no extraction)."""
        marked = getattr(self, '_marked_texts', None)
        if marked is None:
            marked = self._marked_texts = set()
        if not getattr(self, '_marked_texts_scanned', False):
            self._marked_texts_scanned = True
            try:
                from src.games.renpy.extract.marked_strings import collect_from_game_dir
                root = self.project_path or ''
                game_dir = root if os.path.basename(os.path.normpath(root)).lower() == 'game' else os.path.join(root, 'game')
                names = bool(getattr(self.config.translation_settings, 'translate_character_names', False))
                marked.update(collect_from_game_dir(game_dir, names))
            except Exception as exc:
                self.logger.debug(f"Marked-string scan failed: {exc}")
        return marked

    def _is_generated_export_file(self, file_path):
        return is_generated_export_file(file_path)

    def _is_runtime_hook_enabled(self):
        return _is_hook_enabled(self.config)



    def _find_rpymc_files(self, directory):
        return find_rpymc_files(directory)

    def _has_rpa_files(self, directory):
        return has_rpa_files(directory)



    def _collect_entries_to_translate(self, tl_files):
        """Entries whose slot is empty or still a copy of the source.

        Ren'Py's SDK template and RenLocalizer's fallback for failed lines keep
        the source text in the slot, so those lines are retried on every run
        (cache hits make repeats cheap). Only the TL-folder flow did this
        before; the game flow counted them as already translated.
        """
        entries: List[TranslationEntry] = []
        source_copies = 0
        from_scratch = bool(self.ctx.from_scratch)
        for tl_file in tl_files:
            for e in tl_file.entries:
                if from_scratch:
                    e.translated_text = ""
                    entries.append(e)
                elif e.needs_translation():
                    entries.append(e)
                elif e.is_source_copy():
                    e.translated_text = ""
                    entries.append(e)
                    source_copies += 1
        return entries, source_copies

    def _drop_shipped_duplicates(self, lang_dir: str) -> None:
        """Keep the game's own compiled translation: ours must not repeat it."""
        try:
            removed = drop_shipped_duplicate_strings(lang_dir, self.tl_parser._unescape_string)
        except Exception as exc:
            self.logger.warning(f"Shipped translation check failed: {exc}")
            return
        if removed:
            self.ctx.log("info", self.config.get_log_text(
                'log_shipped_tl_skipped',
                "The game already translates {count} of these lines; its own translation is kept.",
                count=removed,
            ))

    def _save_tl_files(self, tl_files, translations):
        """Write translations; also rewrite files that need repair.

        Files with empty slots are rewritten even when no new translation
        arrived, so no ``e ""`` / ``new ""`` (an empty line in game) is left.
        Returns (saved_count, failed_paths).
        """
        saved_count = 0
        failed_paths: List[str] = []
        syntax_issues: List[str] = []
        for tl_file in tl_files:
            file_translations: Dict[str, str] = {}
            for entry in tl_file.entries:
                tid = getattr(entry, 'translation_id', '') or TLParser.make_translation_id(
                    entry.file_path, entry.line_number, entry.original_text
                )
                if tid in translations:
                    file_translations[tid] = translations[tid]
                elif entry.original_text in translations:
                    file_translations[entry.original_text] = translations[entry.original_text]

            needs_rewrite = getattr(tl_file, 'needs_rewrite', False) or any(
                e.needs_translation() for e in tl_file.entries
            )
            if not file_translations and not needs_rewrite:
                continue
            success = self.tl_parser.save_translations(tl_file, file_translations)
            if success:
                saved_count += 1
                try:
                    for tid in file_translations.keys():
                        self.diagnostic_report.mark_written(tl_file.file_path, tid)
                except Exception:
                    self.logger.debug("diagnostic mark_written loop failed")
                syntax_issues.extend(self._quote_balance_issues(tl_file.file_path))
            else:
                failed_paths.append(tl_file.file_path)
        self._syntax_issues = syntax_issues
        if syntax_issues:
            # A file Ren'Py cannot parse stops the whole game at start-up
            # ("is not terminated with a newline"); say so now, with the line.
            sample = "; ".join(syntax_issues[:5])
            self.ctx.log("error", self.config.get_log_text(
                'log_tl_syntax_check_failed',
                "Syntax check: {count} written line(s) have unbalanced quotes and would stop Ren'Py: {sample}",
                count=len(syntax_issues), sample=sample,
            ))
        if failed_paths:
            self.ctx.log("error", self.config.get_log_text(
                'log_tl_save_failed',
                "{count} translation file(s) could not be written; their lines keep the previous content: {sample}",
                count=len(failed_paths), sample=", ".join(os.path.basename(p) for p in failed_paths[:5]),
            ))
        return saved_count, failed_paths

    @staticmethod
    def _quote_balance_issues(file_path):
        """Lines of a written tl file whose quotes do not balance (E050 of the
        bundled linter). Cheap line scan; returns "file:line" strings."""
        try:
            from src.games.renpy.tools.renpy_lint import RenpyTranslationLint
            report = RenpyTranslationLint().lint_file(file_path)
        except Exception:
            return []
        return [f"{os.path.basename(i.file)}:{i.line}" for i in report.issues if getattr(i, 'code', '') == 'E050']

    def _normalize_tl_encodings(self, tl_dir):
        return normalize_tl_encodings(tl_dir, self.ctx.log)

    def _collect_coverage_warnings(self, game_dir):
        return collect_coverage_warnings(
            game_dir, self.config, self.diagnostic_report,
            self._is_runtime_hook_enabled(), getattr(self, 'include_rpyc', False)
        )

    def _emit_coverage_warning_summary(self):
        emit_coverage_warning_summary(
            self.diagnostic_report, self.config, self.ctx.log, self._last_diagnostic_path
        )

    def _reopen_stale_tl_entries(self, tl_files):
        return reopen_stale_tl_entries(
            tl_files, self.config, self.diagnostic_report, self.ctx.diagnostics.record
        )

    def _run_extraction(self, project_path):
        title = self.config.get_ui_text("rpa_conflict_title", "Different files kept")
        return run_extraction(project_path, self.config, self.ctx.log, self.ctx.log_error,
                              warn=lambda message: self.ctx.warn(title, message))

    def _write_translation_reports(self, lang_dir):
        self._last_diagnostic_path = write_translation_reports(
            lang_dir, self.target_language, self.diagnostic_report,
            self.ctx.diagnostics.counts, self.ctx.diagnostics.events,
            self.ctx.diagnostics.SAMPLE_LIMIT,
            self.ctx.log, self.config,
        )

    def _manage_runtime_hook(self):
        manage_runtime_hook(self.project_path, self.target_language, self.config, self.ctx.log)

    def _create_language_init_file(self, game_dir):
        create_language_init_file(game_dir, self.target_language, self.config, self.ctx.log)




    def _run_deep_scan(self, tl_files, game_dir, tl_path, renpy_lang):
        self.ctx.log("info", self.config.get_log_text('deep_scan_running'))
        try:
            parser = RenPyParser(self.config)
            scan_res = parser.extract_combined(
                str(game_dir), include_rpy=True, include_rpyc=True,
                include_deep_scan=True, recursive=True,
                exclude_dirs=['renpy', 'common', 'tl', 'lib', 'python-packages'],
                progress_callback=lambda current, total, file_path: self._emit_scan_progress(
                    "Deep scan progress", current, total, file_path, step=25),
            )

            existing = {e.original_text for t in tl_files for e in t.entries} | getattr(self, '_shipped_strings', set())
            missing = []
            for entries in scan_res.values():
                for e in entries:
                    txt = e.get('text')
                    if not txt or len(txt) <= 1:
                        continue
                    if txt in existing:
                        continue
                    _stripped = txt.strip()
                    if DEEP_SCAN_VAR_ONLY_RE.match(_stripped):
                        continue
                    _core = DEEP_SCAN_MARKUP_STRIP_RE.sub('', _stripped).strip()
                    if _core and not LATIN_EXTENDED_CHAR_RE.search(_core):
                        continue
                    missing.append(e)
                    existing.add(txt)

            if missing:
                self.ctx.log("info", self.config.get_log_text('deep_scan_found', count=len(missing)))
                if not hasattr(self, '_native_deepscan_entries'):
                    self._native_deepscan_entries = []
                for m in missing:
                    m_text = m.get('text', '')
                    if m_text and len(m_text) > 1:
                        self._native_deepscan_entries.append(m)
                self.ctx.log('info', f"Deep scan: {len(missing)} entries reserved for pipeline injection (no separate .rpy file).")
        except Exception as e:
            self.ctx.log("warning", self.config.get_log_text('deep_scan_error', error=str(e)))

    def _run_unrpyc_decompile_scan(self, has_rpyc, game_dir, tl_path, renpy_lang, tl_files):
        self.ctx.log("debug", self.config.get_log_text('unrpyc_decompile_running', default="Starting unrpyc decompile scan..."))
        try:
            from src.games.renpy.archive.unrpyc_adapter import UnrpycAdapter as _UnrpycAdapter
            from pathlib import Path as _Path
            import glob as _glob

            _adapter = _UnrpycAdapter()
            if _adapter.available:
                _rpyc_files = [
                    _Path(p) for p in _glob.glob(
                        os.path.join(game_dir, '**', '*.rpyc'), recursive=True
                    )
                    if not any(
                        skip in p.replace('\\', '/').split('/')
                        for skip in ('tl', 'renpy', 'common', 'cache', '__pycache__')
                    )
                    and not os.path.exists(os.path.splitext(p)[0] + '.rpy')
                ]
                if _rpyc_files:
                    with _adapter.decompile_to_temp(_rpyc_files, _Path(game_dir)) as (_tmp, _decompiled):
                        if _decompiled:
                            self.ctx.log("info", self.config.get_log_text(
                                'unrpyc_decompile_found', default="Unrpyc: {count} file(s) decompiled.", count=len(_decompiled)))
                            _parser_uc = RenPyParser(self.config)
                            _scan_uc = _parser_uc.extract_combined(
                                _tmp, include_rpy=True, include_rpyc=False, include_deep_scan=False,
                                recursive=True, exclude_dirs=['tl', 'cache', '__pycache__'],
                            )
                            _existing_uc = {e.original_text for t in tl_files for e in t.entries} | getattr(self, '_shipped_strings', set())
                            _missing_uc = []
                            for _uc_entries in _scan_uc.values():
                                for _uc_e in _uc_entries:
                                    _txt = _uc_e.get('text')
                                    if _txt and _txt not in _existing_uc and len(_txt) > 1:
                                        _missing_uc.append(_uc_e)
                                        _existing_uc.add(_txt)

                            if _missing_uc:
                                self.ctx.log("info", self.config.get_log_text(
                                    'unrpyc_decompile_new_strings', default="Unrpyc: {count} additional string(s) found.", count=len(_missing_uc)))
                                _uc_out_dir = os.path.join(tl_path, renpy_lang)
                                os.makedirs(_uc_out_dir, exist_ok=True)
                                _uc_file = os.path.join(_uc_out_dir, "strings_unrpyc.rpy")
                                _uc_lines = [
                                    "# Strings found via unrpyc decompile (complementary to RPYC reader)",
                                    f"translate {renpy_lang} strings:\n",
                                ]
                                for _m in _missing_uc:
                                    _o = _m['text'].replace('"', '\\"').replace('\n', '\\n')
                                    if _m.get('context'):
                                        _uc_lines.append(f"    # context: {_m['context']}")
                                    _uc_lines.append(f'    old "{_o}"\n    new ""\n')
                                with open(_uc_file, 'w', encoding='utf-8') as _f:
                                    _f.write('\n'.join(_uc_lines))
                                for _ntf in self.tl_parser.parse_directory(_uc_out_dir, renpy_lang):
                                    if os.path.normcase(_ntf.file_path) == os.path.normcase(_uc_file):
                                        tl_files.append(_ntf)
                                        break
            else:
                tmp_json = Path('tmp') / 'decompile_extract_results.json'
                if tmp_json.is_file():
                    try:
                        with tmp_json.open('r', encoding='utf-8') as _f:
                            _decomp_data = json.load(_f)
                    except Exception as _je:
                        self.ctx.log('warning', self.config.get_log_text(
                            'unrpyc_decompile_error', default="Unrpyc decompile scan failed: {error}", error=str(_je)))
                        _decomp_data = {}

                    if _decomp_data:
                        self.ctx.log('info', self.config.get_log_text(
                            'unrpyc_decompile_found', default="Unrpyc (preview data): using {count} file(s) from tmp.", count=len(_decomp_data)))
                        try:
                            _parser_uc = RenPyParser(self.config)
                            _scan_uc = _decomp_data
                            _existing_uc = {e.original_text for t in tl_files for e in t.entries} | getattr(self, '_shipped_strings', set())
                            _missing_uc = []
                            for _uc_entries in _scan_uc.values():
                                for _uc_e in _uc_entries:
                                    _txt = _uc_e.get('text')
                                    if _txt and _txt not in _existing_uc and len(_txt) > 1:
                                        _missing_uc.append(_uc_e)
                                        _existing_uc.add(_txt)

                            if _missing_uc:
                                self.ctx.log('info', self.config.get_log_text(
                                    'unrpyc_decompile_new_strings', default="Unrpyc (preview): {count} additional string(s) found.", count=len(_missing_uc)))
                                _uc_out_dir = os.path.join(tl_path, renpy_lang)
                                os.makedirs(_uc_out_dir, exist_ok=True)
                                _uc_file = os.path.join(_uc_out_dir, "strings_unrpyc.rpy")
                                _uc_lines = [
                                    "# Strings found via unrpyc decompile (from tmp/decompile_extract_results.json)",
                                    f"translate {renpy_lang} strings:\n",
                                ]
                                for _m in _missing_uc:
                                    _o = (_m.get('text') or '').replace('"', '\\"').replace('\n', '\\n')
                                    if _m.get('context'):
                                        _uc_lines.append(f"    # context: {_m.get('context')}")
                                    _uc_lines.append(f'    old "{_o}"\n    new ""\n')
                                try:
                                    with open(_uc_file, 'w', encoding='utf-8') as _f:
                                        _f.write('\n'.join(_uc_lines))
                                    for _ntf in self.tl_parser.parse_directory(_uc_out_dir, renpy_lang):
                                        if os.path.normcase(_ntf.file_path) == os.path.normcase(_uc_file):
                                            tl_files.append(_ntf)
                                            break
                                except Exception as _w:
                                    self.ctx.log('warning', self.config.get_log_text(
                                        'unrpyc_decompile_error', default="Unrpyc decompile write failed: {error}", error=str(_w)))
                        except Exception:
                            self.ctx.log('debug', 'Unrpyc preview merge failed; skipping.')
                    else:
                        self.ctx.log("debug", "Unrpyc decompile: no decompiler backend available — skipping.")
                else:
                    self.ctx.log("debug", "Unrpyc decompile: no decompiler backend available — skipping.")
        except Exception as _uc_exc:
            self.ctx.log("warning", self.config.get_log_text('unrpyc_decompile_error',
                default="Unrpyc decompile scan failed: {error}", error=str(_uc_exc)))


    def _run_translate_command(self, project_path: str) -> bool:
        """Kaynak dosyaları parse edip tl/ klasörüne çeviri şablonları oluştur"""
        try:
            self.ctx.log("info", self.config.get_log_text('log_translation_files_creating', lang=self.target_language))

            reverse_lang_map = {v.lower(): k for k, v in RENPY_TO_API_LANG.items()}
            renpy_lang = reverse_lang_map.get(self.target_language.lower(), self.target_language)

            game_dir = os.path.join(project_path, 'game')
            tl_dir = os.path.join(game_dir, 'tl', renpy_lang)

            os.makedirs(tl_dir, exist_ok=True)

            from src.games.renpy.extract.parser import RenPyParser
            parser = RenPyParser(self.config)

            use_deep = getattr(self, 'include_deep_scan', False)
            use_rpyc = getattr(self, 'include_rpyc', False)

            if self.config and hasattr(self.config, 'translation_settings'):
                settings = self.config.translation_settings
                if not use_deep:
                    use_deep = getattr(settings, 'enable_deep_scan', getattr(settings, 'use_deep_scan', True))
                if not getattr(self, '_rpyc_explicit', False):
                    use_rpyc = getattr(settings, 'enable_rpyc_reader', True)

            self.ctx.log("info", self.config.get_log_text('log_scanning_source_rpy'))
            parse_results = parser.extract_combined(
                game_dir,
                include_rpy=True,
                include_rpyc=use_rpyc,
                include_deep_scan=use_deep,
                recursive=True,
                exclude_dirs=['tl', 'cache', '__pycache__'],
                progress_callback=lambda current, total, file_path: self._emit_scan_progress(
                    self.config.get_log_text('log_source_scan_progress'), current, total, file_path, step=50),
            )
            try:
                _usage = getattr(parser, 'last_usage_report', None)
                if _usage:
                    self.diagnostic_report.usage_policy = {
                        'note': 'Lone words left out because the project uses them as code (names, keys, labels).',
                        **_usage,
                    }
            except Exception:
                self.logger.debug("Could not record usage policy report")
            source_texts = []
            for i, (file_path, entries) in enumerate(parse_results.items()):
                for entry in entries:
                    entry['file_path'] = str(file_path)
                    source_texts.append(entry)
                if i % 50 == 0:
                    time.sleep(0.001)
            self.ctx.log("info", self.config.get_log_text('log_source_scan_completed', count=len(parse_results)))

            renpy_common_path = os.path.normpath(os.path.abspath(os.path.join(game_dir, 'renpy', 'common')))
            if os.path.isdir(renpy_common_path):
                before_len = len(source_texts)
                def abs_path(p):
                    try:
                        return os.path.normpath(os.path.abspath(str(p)))
                    except Exception:
                        return ''
                source_texts = [e for e in source_texts if not abs_path(e.get('file_path', '')).startswith(renpy_common_path)]
                after_len = len(source_texts)
                if before_len != after_len:
                    self.ctx.log('debug', f'Removed {before_len - after_len} entries from initial game parse that belong to renpy/common to avoid duplicates')

            # Scan renpy/common (strictly filtered to player-facing _() strings). The
            # confirmation, save and date texts are always taken; the rest is opt-in.
            _ENGINE_COMMON_SKIP_STEMS = frozenset({
                '00build', '00updater', '00director', '00console', '00gltest',
                '00iap', '00web', '00sync', '00test', '00lint', '00compat',
                '00library', '00defaults', '00gl2', '00icon',
            })
            _ENGINE_COMMON_ALWAYS_STEMS = frozenset({'00gui', '00action_file'})
            renpy_dir = os.path.join(project_path, 'renpy')
            renpy_common = os.path.join(renpy_dir, 'common')
            scan_engine_common = bool(
                getattr(self.config.translation_settings, 'scan_engine_common', False)
            )
            if os.path.isdir(renpy_common):
                self.ctx.log("info", self.config.get_log_text('log_scanning_renpy_common', path=renpy_common))
                from src.games.renpy.extract.parser import RenPyParser
                from src.utils.config import ConfigManager as LocalConfig
                import copy
                temp_conf = LocalConfig()
                temp_conf.translation_settings = copy.deepcopy(self.config.translation_settings)
                temp_conf.translation_settings.translate_ui = True
                temp_parser = RenPyParser(temp_conf)
                def skipped(stem):
                    if scan_engine_common:
                        return stem in _ENGINE_COMMON_SKIP_STEMS
                    return stem not in _ENGINE_COMMON_ALWAYS_STEMS

                for file_path in sorted(Path(renpy_common).rglob("*.rpy")):
                    if skipped(file_path.stem.lower()):
                        continue
                    try:
                        entries = temp_parser.extract_text_entries(file_path)
                    except Exception:
                        entries = parser.extract_text_entries(file_path)
                    for entry in entries:
                        if not (entry.get('marked') or entry.get('text_type') == 'renpy_func'):
                            continue
                        entry['file_path'] = str(file_path)
                        entry['is_engine_common'] = True
                        source_texts.append(entry)

                if use_rpyc:
                    try:
                        from src.games.renpy.extract.rpyc_reader import extract_texts_from_rpyc_directory
                        rpyc_results = extract_texts_from_rpyc_directory(renpy_common)
                        for file_path, entries in rpyc_results.items():
                            if skipped(os.path.splitext(os.path.basename(str(file_path)))[0].lower()):
                                continue
                            for entry in entries:
                                if not (entry.get('marked') or entry.get('text_type') == 'renpy_func'):
                                    continue
                                patched = dict(entry)
                                patched['file_path'] = str(file_path)
                                patched['is_engine_common'] = True
                                if 'text_type' in patched and 'type' not in patched:
                                    patched['type'] = patched.get('text_type')
                                source_texts.append(patched)
                    except Exception as exc:
                        self.ctx.log("warning", self.config.get_log_text('log_engine_common_scan_failed', error=str(exc)))

            if use_deep:
                self._deep_scan_completed_in_generating = True
            existing_texts = {e.get('text') for e in source_texts if e.get('text')}

            if use_rpyc:
                try:
                    from src.games.renpy.archive.unrpyc_adapter import UnrpycAdapter
                    adapter = UnrpycAdapter()
                    if adapter.available:
                        _skip_dirs = {"tl", "renpy", "common", "cache", "__pycache__"}
                        orphaned_rpyc = []
                        for root, dirs, files in os.walk(game_dir):
                            dirs[:] = [d for d in dirs if d not in _skip_dirs]
                            for f in files:
                                fl = f.lower()
                                if fl.endswith(('.rpyc', '.rpymc')):
                                    base_stem = f[:-5]
                                    src_ext = '.rpym' if fl.endswith('.rpymc') else '.rpy'
                                    src_path = os.path.join(root, base_stem + src_ext)
                                    if not os.path.exists(src_path):
                                        orphaned_rpyc.append(Path(root) / f)

                        if orphaned_rpyc:
                            self.ctx.log('info', self.config.get_log_text('log_orphaned_rpyc_found', count=len(orphaned_rpyc)))
                            with adapter.decompile_to_temp(orphaned_rpyc, Path(game_dir)) as (tmpdir, decompiled):
                                if decompiled:
                                    self.ctx.log('info', self.config.get_log_text('log_decompiled_parsing_extra', count=len(decompiled)))
                                    decomp_results = parser.extract_combined(
                                        tmpdir, include_rpy=True, include_rpyc=False,
                                        include_deep_scan=use_deep, recursive=True,
                                    )
                                    for file_path, entries in decomp_results.items():
                                        for entry in entries:
                                            text = entry.get('text')
                                            if text and text not in existing_texts:
                                                entry['file_path'] = str(file_path)
                                                source_texts.append(entry)
                                                existing_texts.add(text)
                        else:
                            self.ctx.log('debug', self.config.get_log_text('log_unrpyc_redundant_skipped'))
                except Exception as exc:
                    self.ctx.log('warning', self.config.get_log_text('log_decompile_merge_failed', error=str(exc)))

            if not source_texts:
                self.ctx.log("warning", self.config.get_log_text('no_translatable_texts'))
                return False

            self.ctx.log("info", self.config.get_log_text('texts_found_creating', count=len(source_texts)))

            # Strings the game's own compiled translation covers: not sent to the
            # engine and not written to strings.json (the hook would win over them).
            self._shipped_strings = shipped_tl_strings(tl_dir)
            existing_global_strings = set(self._shipped_strings)
            try:
                lang_tl_path = os.path.join(game_dir, 'tl', renpy_lang)
                if os.path.isdir(lang_tl_path):
                    for root, dirs, files in os.walk(lang_tl_path):
                        for filename in files:
                            if not filename.lower().endswith('.rpy'):
                                continue
                            filepath = os.path.join(root, filename)
                            try:
                                with open(filepath, 'r', encoding='utf-8-sig', errors='replace') as f:
                                    content = f.read()
                                for match in STRING_PAIR_BLOCK_RE.finditer(content):
                                    old_text = match.group('old')
                                    if old_text:
                                        old_text = old_text.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')
                                        existing_global_strings.add(old_text)
                                for m2 in DIALOGUE_PAIR_BLOCK_RE.finditer(content):
                                    old_t = m2.group('old')
                                    if old_t:
                                        old_t = old_t.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')
                                        existing_global_strings.add(old_t)
                                self.logger.debug(f"Scanned {filepath}: found existing entries")
                            except Exception as fe:
                                self.logger.debug(f"Failed to scan {filepath}: {fe}")
                    if existing_global_strings:
                        self.ctx.log("info", self.config.get_log_text('log_existing_tl_entries_skipped', count=len(existing_global_strings)))
            except Exception as e:
                self.logger.warning(f"Existing TL scan failed: {e}")

            # Remember what the author marked with _(): the tl lines written
            # below are translated later from the tl files, where that is lost.
            self._marked_texts = getattr(self, '_marked_texts', None) or set()
            self._marked_texts.update(e.get('text', '') for e in source_texts if e.get('marked'))

            seen_map = {}
            for entry in source_texts:
                text = entry.get('text', '')
                if not text:
                    continue
                if text in existing_global_strings:
                    continue
                existing = seen_map.get(text)
                if not existing:
                    seen_map[text] = entry
                else:
                    if not existing.get('is_engine_common') and entry.get('is_engine_common'):
                        seen_map[text] = entry
                    elif not existing.get('is_deep_scan') and entry.get('is_deep_scan'):
                        seen_map[text] = entry

            use_native = getattr(self.config.translation_settings, 'output_mode', 'strings') in ('native', 'hybrid')
            if use_native:
                self._native_ui_entries = [
                    e for e in seen_map.values()
                    if e.get('text_type', '') not in ('dialogue', 'narration', 'extend', 'bubble_dialogue', 'nvl_dialogue')
                ]
                if self._native_ui_entries:
                    self.ctx.log('info', f"Native TLID: {len(self._native_ui_entries)} UI entries reserved for native screen/dialogue translation.")

            file_groups = {}
            game_dir_abs = os.path.normpath(os.path.abspath(game_dir))
            game_dir_key = os.path.normcase(game_dir_abs)
            seen_texts = set(existing_global_strings)
            seen_dialogue_locs = set()

            for entry in source_texts:
                text = entry.get('text', '')
                if not text:
                    continue
                who = (entry.get('character') or '').strip()
                text_type = entry.get('text_type', '')
                is_dialogue = bool(who) or text_type in ('dialogue', 'narration', 'extend', 'bubble_dialogue', 'nvl_dialogue')

                if use_native and is_dialogue:
                    loc_key = (entry.get('file_path', ''), entry.get('line_number', 0), text)
                    if loc_key in seen_dialogue_locs:
                        continue
                    seen_dialogue_locs.add(loc_key)
                else:
                    if text in seen_texts:
                        continue
                    seen_texts.add(text)

                file_path = entry.get('file_path', '')
                try:
                    # Compare normalised paths: "C:/x/game" and "C:\\x\\game\\a.rpy"
                    # are the same folder; a substring test sent every script
                    # to external_libs.rpy when the two spellings differed.
                    abs_file = os.path.normpath(os.path.abspath(file_path)) if file_path else ''
                    if abs_file and os.path.normcase(abs_file).startswith(game_dir_key + os.sep):
                        rel_path = os.path.relpath(abs_file, game_dir_abs)
                    else:
                        if 'renpy' in file_path and 'common' in file_path:
                            rel_path = os.path.join('_engine', 'common', os.path.basename(file_path))
                        else:
                            rel_path = 'external_libs.rpy'
                    rel_path = os.path.splitext(rel_path)[0] + '.rpy'
                    rel_path = rel_path.lstrip('./\\')
                except Exception:
                    rel_path = 'strings.rpy'

                if rel_path not in file_groups:
                    file_groups[rel_path] = []
                file_groups[rel_path].append(entry)

            if not file_groups:
                self.ctx.log("info", "No new strings to generate for translation files.")
                return True

            self.ctx.log("info", f"Generating {len(file_groups)} separate translation files for {renpy_lang}...")
            # Ren'Py keys `old "..."` globally, so one shared set must span every
            # generated file (seeded with what is already on disk). Native mode
            # can demote dialogue into string entries per file, which happens
            # after the dedup above — without this, the same shout line in two
            # scripts crashes the game on startup.
            shared_string_texts = set(existing_global_strings)
            generated_count = 0
            total_entries_count = 0

            for rel_path, entries in file_groups.items():
                if self.ctx.cancelled():
                    return False
                try:
                    use_native2 = getattr(self.config.translation_settings, 'output_mode', 'strings') in ('native', 'hybrid')
                    if use_native2:
                        content = generate_native_tlid_content(
                            entries, game_dir,
                            target_language=self.target_language,
                            source_language=self.ctx.source_lang,
                            engine=self.ctx.engine,
                            translation_manager=None,
                            config=self.config,
                            lang_name=renpy_lang,
                            seen_string_texts=shared_string_texts,
                        )
                    else:
                        content = generate_all_strings_file(
                            entries, game_dir,
                            target_language=self.target_language,
                            source_language=self.ctx.source_lang,
                            engine=self.ctx.engine,
                            translation_manager=None,
                            config=self.config,
                            log_emit=self.ctx.log,
                            lang_name=renpy_lang,
                        )
                    if not content:
                        continue

                    full_path = free_tl_path(os.path.normpath(os.path.join(tl_dir, rel_path)))
                    os.makedirs(os.path.dirname(full_path), exist_ok=True)

                    if os.path.exists(full_path):
                        try:
                            with open(full_path, 'r', encoding='utf-8-sig', errors='replace') as ef:
                                existing_content = ef.read()
                            merged_content = merge_tl_content(existing_content, content, renpy_lang)
                            save_text_safely(Path(full_path), merged_content, encoding='utf-8-sig', newline='\n')
                        except Exception as _merge_err:
                            self.logger.warning(f"Merge failed for {rel_path}: {_merge_err}")
                            save_text_safely(Path(full_path), content, encoding='utf-8-sig', newline='\n')
                    else:
                        save_text_safely(Path(full_path), content, encoding='utf-8-sig', newline='\n')

                    generated_count += 1
                    total_entries_count += len(entries)

                except Exception as fe:
                    self.logger.error(f"Failed to generate {rel_path}: {fe}")
                    continue

            self.ctx.log("success", f"Successfully created {generated_count} translation files ({total_entries_count} unique strings total).")

            try:
                diag_dir = get_diagnostics_dir(tl_dir, renpy_lang)
                sig_path = os.path.join(diag_dir, 'rpyc_extraction_signature.json')
                save_text_safely(
                    Path(sig_path),
                    json.dumps({
                        'signature': 'rpyc_reader_slot12_encoding_fallback_root_filter_v1',
                        'written_at': int(time.time()),
                    }, ensure_ascii=False, indent=2),
                    encoding='utf-8',
                )
            except Exception as sig_err:
                self.logger.debug(f"Failed to write RPYC extraction signature: {sig_err}")

            return True

        except Exception as e:
            self.ctx.log("error", self.config.get_log_text('translation_file_error', error=str(e)))
            return False


    def protected_names(self, lines: List[Line]) -> set:
        """Display names from Character("Rose"): speaker variables ("e", "mc") are
        rarely what players read. Only when names are not meant to be translated."""
        if getattr(self.config.translation_settings, 'translate_character_names', False):
            return set()
        try:
            from src.games.renpy.extract.parser import collect_character_display_names
            root = os.path.join(self.project_path or '', 'game')
            return collect_character_display_names(root if os.path.isdir(root) else self.project_path or '')
        except Exception as exc:
            self.logger.debug(f"Character display-name scan failed: {exc}")
            return set()

    def memory(self) -> Any:
        """The translation memory the user attached, or None."""
        settings = self.config.translation_settings
        if not getattr(settings, 'use_external_tm', False):
            return None
        try:
            sources = json.loads(getattr(settings, 'external_tm_sources', '[]'))
            if not sources:
                return None
            from src.games.renpy.tools.external_tm import ExternalTMStore
            memory = ExternalTMStore(tm_dir=os.path.join(str(self.config.data_dir), "tm"))
            loaded = memory.load_sources(sources)
        except Exception as exc:
            self.logger.warning(f"External TM load failed: {exc}")
            return None
        if not loaded:
            self.ctx.log("warning", "[ExternalTM] No entries loaded — TM lookup disabled")
            return None
        self.ctx.log("info", f"[ExternalTM] {loaded} entry loaded from {memory.loaded_source_count} source(s)")
        return memory

    def _export_saved_strings(self, game_dir: str, language: str, count: int) -> None:
        if not count:
            return
        from src.games.renpy.write.exporter import export_strings_to_rpy

        if not export_strings_to_rpy(str(game_dir), language):
            path = Path(game_dir) / "tl" / language / f"zz_rl_exported_{language}.rpy"
            raise OSError(f"Could not export translation file: {path}")
        self.ctx.log("info", "Auto-exported translation strings to classic .rpy files.")


    def _generate_strings_json(
        self,
        tl_files: List[TranslationFile],
        lang_dir: str,
        extra_translations: Optional[Dict[str, str]] = None,
    ) -> int:
        """Tüm çevirileri strings.json dosyasına aktarır (delegated to saving.generate_strings_json)."""
        return generate_strings_json(
            tl_files=tl_files,
            lang_dir=lang_dir,
            extra_translations=extra_translations,
            is_aggressive=self._is_aggressive_extraction_mode(),
            record_guard_event=self.ctx.diagnostics.record,
            diagnostic_report=self.diagnostic_report,
            log_emit=self.ctx.log,
            config=getattr(self, 'config', None),
            logger_override=getattr(self, 'logger', None),
        )

    def _remove_stale_rpyc(self) -> None:
        """Compiled files next to the ones just written: Ren'Py compiles them again."""
        removed = 0
        try:
            for root, _dirs, names in os.walk(self._output_dir):
                for name in names:
                    if name.lower().endswith('.rpyc') and os.path.exists(os.path.join(root, name[:-1])):
                        os.remove(os.path.join(root, name))
                        removed += 1
        except OSError as exc:
            self.logger.debug(f"Failed to clean .rpyc files: {exc}")
        if removed:
            self.ctx.log('info', f"Removed {removed} stale .rpyc files to force Ren'Py recompile.")

    def _remove_old_segments(self) -> None:
        """_rl_segments.rpy: written by versions before the runtime hook took over."""
        path = os.path.join(self._output_dir, '_rl_segments.rpy')
        if not os.path.exists(path):
            return
        try:
            os.remove(path)
            self.ctx.log_progress("info", "[AtomicSegments] Removed obsolete _rl_segments.rpy")
            if os.path.exists(path + 'c'):
                os.remove(path + 'c')
        except OSError as exc:
            self.logger.debug(f"Failed to remove the old segments file: {exc}")
