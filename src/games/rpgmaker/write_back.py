# -*- coding: utf-8 -*-
"""Putting translations into the game: patch files, or the game's own files."""
from __future__ import annotations

import json
import os
import re
import threading
import time
from typing import Any, Dict


from src.games.rpgmaker.engine_profiler import RpgMakerEngine
from src.games.rpgmaker.file_ops import read_text_file, safe_write
from src.games.rpgmaker.parsers.hendrix_csv_parser import HENDRIX_CSV_FILENAME
from src.games.rpgmaker.parsers.ts_adv_scenario_parser import TS_SCENARIO_EXTENSION
from src.games.rpgmaker.patcher import OverlayFileEntry, PatchManager, load_manifest, resolve_mv_mz_web_root
from src.games.rpgmaker.patcher.patch_manifest import compute_file_sha256
from src.games.rpgmaker.validation import Validator
from src.utils.encoding import dumps_json, dumps_json_bytes

# The settings UI ships 50/38; older builds used 54/44. A slider still sitting on one of
# these values counts as "untouched" and is replaced by the resolution/font-aware estimate.
DEFAULT_WRAP_STANDARD = 50
DEFAULT_WRAP_PORTRAIT = 38
UNTOUCHED_WRAP_STANDARD = (50, 54)
UNTOUCHED_WRAP_PORTRAIT = (38, 44)

_COMMAND_PARAM0_PATH_RE = re.compile(r"^(?P<prefix>.+\.list)\.(?P<idx>\d+)\.parameters\.0$")


def _is_continuation_dialogue_path(path: str, tag_lookup: dict[str, str]) -> bool:
    """Return True when *path* follows an earlier Show Text (`401`) command in the same list."""
    match = _COMMAND_PARAM0_PATH_RE.match(path)
    if not match:
        return False
    idx = int(match.group("idx"))
    if idx <= 0:
        return False
    prev_path = f"{match.group('prefix')}.{idx - 1}.parameters.0"
    return tag_lookup.get(prev_path, "").startswith("message_dialogue")


class WriteBackMixin:

    def _resolve_patch_web_root(
        self,
        project_path: str | None = None,
        candidate_files: Any = None,
    ) -> str | None:
        """Return MV/MZ web_root when non-destructive runtime patch mode applies."""
        if not self.settings.get("mv_mz_patch_mode", True):
            return None
        if self._project_profile is not None:
            if self._project_profile.engine_profile.engine not in (RpgMakerEngine.MV, RpgMakerEngine.MZ):
                return None

        explicit = project_path or self.settings.get("project_path")
        if explicit:
            resolved = resolve_mv_mz_web_root(explicit)
            if resolved:
                return resolved

        if candidate_files:
            for fp in candidate_files:
                cur = os.path.dirname(os.path.abspath(fp))
                for _ in range(4):
                    resolved = resolve_mv_mz_web_root(cur)
                    if resolved:
                        return resolved
                    parent = os.path.dirname(cur)
                    if parent == cur:
                        break
                    cur = parent
        return None

    def _stage_patch_font(self, font_path: str) -> None:
        """Measure *font_path* and queue it for runtime patch bundling without modifying CSS."""
        from src.games.rpgmaker.font_manager import measure_font_metrics

        if not os.path.isfile(font_path):
            self.log_message.emit("warning", f"Font file not found for patch bundling: {font_path}")
            return
        self._pending_patch_font_path = font_path
        metrics = measure_font_metrics(font_path)
        if metrics is not None:
            self._pending_patch_font_family = metrics.family_name
            self._recalibrate_wordwrap_from_metrics(metrics)
        self.log_message.emit(
            "info",
            f"Bundling font into runtime patch instead of gamefont.css: {os.path.basename(font_path)}",
        )

    def _install_project_font(self, font_path: str, project_path: str) -> None:
        """Install a replacement font into the project before translation."""
        from src.games.rpgmaker.font_manager import install_font_to_game

        metrics = install_font_to_game(
            font_path,
            project_path,
            log_callback=lambda msg: self.log_message.emit("info", msg),
        )
        if metrics is None:
            self.log_message.emit("warning", f"Failed to install font: {font_path}")
            return

        self._recalibrate_wordwrap_from_metrics(metrics)

    def _recalibrate_wordwrap_from_metrics(self, metrics: Any) -> None:
        """Recalculate automatic word-wrap column limits from measured font metrics."""
        from src.games.rpgmaker.font_manager import calculate_wrap_limits

        self.log_message.emit(
            "info",
            f"Font installed: {metrics.family_name} "
            f"({metrics.avg_char_width_px} px/char @ 28px, weight={metrics.weight})",
        )
        if self._project_profile and self._project_profile.window_width > 0:
            std, portrait = calculate_wrap_limits(
                self._project_profile.window_width, metrics,
            )
            if self.settings.get("wordwrap_limit_standard", DEFAULT_WRAP_STANDARD) in UNTOUCHED_WRAP_STANDARD:
                self.settings["wordwrap_limit_standard"] = std
            if self.settings.get("wordwrap_limit_portrait", DEFAULT_WRAP_PORTRAIT) in UNTOUCHED_WRAP_PORTRAIT:
                self.settings["wordwrap_limit_portrait"] = portrait
            self.log_message.emit(
                "info",
                f"Wrap limits recalibrated: {std} chars standard / {portrait} chars portrait",
            )

    def wrap_limits(self) -> tuple[int, int]:
        """Characters per row of a message box: (alone, beside a face picture)."""
        standard = self.settings.get("wordwrap_limit_standard", DEFAULT_WRAP_STANDARD)
        portrait = self.settings.get("wordwrap_limit_portrait", DEFAULT_WRAP_PORTRAIT)
        # Settings the user never touched give way to an estimate from the game's window.
        if self._project_profile and self._project_profile.window_width > 0:
            if standard in UNTOUCHED_WRAP_STANDARD:
                standard = self._project_profile.estimated_char_limit()
            if portrait in UNTOUCHED_WRAP_PORTRAIT:
                portrait = self._project_profile.estimated_portrait_char_limit()
        return standard, portrait

    def _save_translations(self, parsed_files: Dict, results_map: Dict,
                           laid_out: frozenset = frozenset()) -> dict[str, str]:
        """Apply translations and save files using parallel processing.

        *laid_out*: (file, key) of texts already broken into rows that fit."""
        from concurrent.futures import ThreadPoolExecutor, wait as _cf_wait, FIRST_COMPLETED
        
        file_updates = {}
        for (file_path, path), text in results_map.items():
            if file_path not in file_updates:
                file_updates[file_path] = {}
            file_updates[file_path][path] = text
            
        # Pre-filter: Only files with actual translation changes
        file_updates = {
            fp: changes
            for fp, changes in file_updates.items()
            if changes and fp in parsed_files
        }

        total = len(file_updates)
        if total == 0:
            self.log_message.emit("info", "No files require translation updates.")
            self.progress_updated.emit(1, 1, "Saving completed (0 files).")
            return {}

        def apply_wordwrap(fp, changes, tag_lookup):
            """Apply word-wrap settings to dialogue text in-place."""
            visu_wrap = self.settings.get("visustella_wordwrap", False)
            auto_wrap = self.settings.get("auto_wordwrap", False)
            if not visu_wrap and not auto_wrap:
                return  # nothing to do — skip the entire loop

            wrap_limit_std, wrap_limit_portrait = self.wrap_limits()

            for p, text in list(changes.items()):
                tag = tag_lookup.get(p, "")
                if not (tag.startswith("message_dialogue") or tag.startswith("scroll_text")):
                    continue
                if visu_wrap:
                    if (
                        tag.startswith("message_dialogue")
                        and not _is_continuation_dialogue_path(p, tag_lookup)
                        and not text.startswith("<WordWrap>")
                    ):
                        changes[p] = "<WordWrap>" + text
                elif auto_wrap and "\n" not in text and (fp, p) not in laid_out:
                    width = wrap_limit_portrait if "hasPicture" in tag else wrap_limit_std
                    from src.games.rpgmaker.layout import reflow_text as _reflow_text
                    reflowed = _reflow_text(text, width)
                    if reflowed != text:
                        changes[p] = reflowed

        save_start = time.monotonic()
        PER_FILE_LIMIT_SEC = getattr(self, "SAVE_PER_FILE_LIMIT_SEC", 60)
        TOTAL_LIMIT_SEC = getattr(self, "SAVE_TOTAL_LIMIT_SEC", 300)

        # Determine worker count based on project profile
        if self._project_profile:
            max_workers = max(1, min(self._project_profile.suggested_worker_count, 8))
        else:
            max_workers = max(1, min(os.cpu_count() or 4, 8))

        self.log_message.emit("info", f"Saving {total} files using {max_workers} parallel workers...")

        patch_web_root = self._resolve_patch_web_root(candidate_files=file_updates.keys())
        patch_mgr = PatchManager(patch_web_root) if patch_web_root else None
        review_only = self.settings.get("retry_review_only", False)
        previous_manifest = load_manifest(patch_web_root) if patch_web_root else None
        existing_manifest = previous_manifest if review_only else None
        current_lang = str(self.settings.get("target_lang", "tr") or "tr")
        # A different target language starts a fresh patch generation instead of mixing
        # overlay files, UI strings and plugin parameters of two languages.
        lang_changed = bool(
            previous_manifest is not None and not review_only and previous_manifest.target_lang != current_lang
        )
        patch_lock = threading.Lock()
        patch_overlay_entries: dict[str, OverlayFileEntry] = {}
        patch_ui_strings: dict[str, str] = {}
        patch_translated_plugins: list[dict[str, Any]] | None = None
        patch_original_plugins: list[dict[str, Any]] | None = None

        # Monotonic start time per file, recorded when a worker actually begins it,
        # so the collector loop can skip files that hang mid-write.
        file_starts: dict[str, float] = {}

        def _check_save_deadline(started: float) -> None:
            now = time.monotonic()
            if self.should_stop:
                raise TimeoutError("Stopped by user")
            if now - started >= PER_FILE_LIMIT_SEC or now - save_start >= TOTAL_LIMIT_SEC:
                raise TimeoutError("Save deadline exceeded")

        def _save_single_file(fp: str) -> tuple[str | None, str | None, float]:
            nonlocal patch_translated_plugins, patch_original_plugins
            if self.should_stop:
                return None, "Stopped by user", 0.0
            basename = os.path.basename(fp)
            file_start = time.time()
            started = time.monotonic()
            file_starts[fp] = started

            def check_deadline() -> None:
                _check_save_deadline(started)

            try:
                changes = file_updates.get(fp)
                if not changes or fp not in parsed_files:
                    return None, None, 0.0
                parser, entries = parsed_files[fp]
                file_ext = os.path.splitext(fp)[1].lower()
                tag_lookup = {p: t for p, _t, t in entries}
                apply_wordwrap(fp, changes, tag_lookup)

                if patch_mgr is not None and file_ext == '.js' and basename.lower() != 'plugins.js':
                    ui_batch = {
                        orig_text: changes[path_key]
                        for path_key, orig_text, _tag in entries
                        if path_key in changes
                        and isinstance(orig_text, str)
                        and isinstance(changes[path_key], str)
                        and orig_text
                        and changes[path_key]
                        and orig_text != changes[path_key]
                    }
                    if ui_batch:
                        with patch_lock:
                            _check_save_deadline(started)
                            patch_ui_strings.update(ui_batch)
                    self._parsed_data_cache.pop(fp, None)
                    return basename, None, time.time() - file_start

                cached_data = self._parsed_data_cache.get(fp)
                overlay_path = (
                    patch_mgr.get_overlay_path(fp)
                    if patch_mgr is not None and file_ext != ".js" and review_only
                    else None
                )
                if patch_mgr is not None and overlay_path:
                    rel_url = patch_mgr.to_rel_url(fp)
                    previous_overlay = existing_manifest.overlay.get(rel_url) if existing_manifest and rel_url else None
                    if previous_overlay and previous_overlay.source_sha256 and compute_file_sha256(fp) != previous_overlay.source_sha256:
                        return None, "Original game file changed since the patch was created", time.time() - file_start
                    with patch_mgr.stage_overlay(fp, overlay_path) as staged_path:
                        new_data = parser.apply_translation(staged_path, changes)
                elif patch_mgr is not None and review_only and basename.lower() == "plugins.js":
                    with patch_mgr.stage_plugin_config() as staged_path:
                        new_data = parser.apply_translation(staged_path, changes)
                elif file_ext in ('.rvdata2', '.rxdata', '.rvdata') and cached_data is not None:
                    new_data = parser.apply_translation(fp, changes, original_data=cached_data)
                else:
                    new_data = parser.apply_translation(fp, changes)

                if new_data is None:
                    reason = getattr(parser, "last_apply_error", None)
                    if reason and "write disabled" in reason.lower():
                        return basename, None, time.time() - file_start
                    return None, reason or f"No data returned for {basename}", time.time() - file_start

                serialized_bytes = None
                # Pre-write Invariant Validation & Shadow Dry-Run
                if file_ext == '.json':
                    orig_json = cached_data if cached_data is not None else getattr(parser, "_last_loaded_data", None)
                    if orig_json is None and os.path.isfile(fp):
                        try:
                            with open(fp, "rb") as orig_fh:
                                orig_json = json.loads(orig_fh.read())
                        except Exception:
                            raw_text, _enc = read_text_file(fp)
                            if raw_text:
                                orig_json = json.loads(raw_text)
                    if orig_json is not None:
                        val_res = Validator.validate_json_roundtrip(orig_json, new_data)
                        if not val_res.is_valid:
                            return None, f"Pre-write validation failed for {basename}: {', '.join(val_res.errors)}", time.time() - file_start
                        serialized_bytes = val_res.metadata.get("serialized_bytes")
                elif file_ext == '.js':
                    if isinstance(new_data, str):
                        js_to_validate = new_data
                    else:
                        prefix_str = getattr(parser, '_js_prefix', "var $plugins = \n")
                        suffix_str = getattr(parser, '_js_suffix', ";\n")
                        js_to_validate = f"{prefix_str}{dumps_json(new_data, indent=None)}{suffix_str}"
                    val_res = Validator.validate_js_syntax(js_to_validate)
                    if not val_res.is_valid:
                        return None, f"Pre-write JS validation failed for {basename}: {', '.join(val_res.errors)}", time.time() - file_start
                elif file_ext in ('.rvdata2', '.rxdata', '.rvdata'):
                    val_res = Validator.validate_ruby_roundtrip(new_data)
                    if not val_res.is_valid:
                        return None, f"Pre-write Ruby validation failed for {basename}: {', '.join(val_res.errors)}", time.time() - file_start
                elif file_ext in ('.mps', '.dat'):
                    if not isinstance(new_data, (bytes, bytearray)):
                        return None, f"Expected binary payload for {basename}", time.time() - file_start
                    val_res = Validator.validate_wolf_roundtrip(bytes(new_data), file_ext, fp)
                    if not val_res.is_valid:
                        return None, f"Pre-write WOLF validation failed for {basename}: {', '.join(val_res.errors)}", time.time() - file_start

                rel_url = patch_mgr.to_rel_url(fp) if patch_mgr is not None else None
                if patch_mgr is not None and (rel_url is not None or basename.lower() == 'plugins.js'):
                    _check_save_deadline(started)
                    if file_ext == '.js' and basename.lower() == 'plugins.js':
                        orig_plugins_list: list[dict[str, Any]] | None = None
                        try:
                            raw_plugins_text, _enc = read_text_file(fp)
                            arr_start = raw_plugins_text.find("[")
                            arr_end = raw_plugins_text.rfind("]")
                            if arr_start >= 0 and arr_end > arr_start:
                                parsed_orig = json.loads(raw_plugins_text[arr_start : arr_end + 1])
                                if isinstance(parsed_orig, list):
                                    orig_plugins_list = parsed_orig
                        except Exception:
                            orig_plugins_list = None
                        if isinstance(new_data, list):
                            with patch_lock:
                                _check_save_deadline(started)
                                patch_original_plugins = orig_plugins_list
                                patch_translated_plugins = new_data
                    elif file_ext == '.json':
                        payload_bytes = serialized_bytes if serialized_bytes is not None else dumps_json_bytes(new_data, indent=None)
                        entry = patch_mgr.write_overlay_file(fp, payload_bytes, before_replace=check_deadline)
                        with patch_lock:
                            patch_overlay_entries[rel_url] = entry
                    elif file_ext in ('.txt', '.csv', TS_SCENARIO_EXTENSION):
                        payload_bytes = new_data.encode('utf-8') if isinstance(new_data, str) else bytes(new_data)
                        entry = patch_mgr.write_overlay_file(fp, payload_bytes, before_replace=check_deadline)
                        with patch_lock:
                            patch_overlay_entries[rel_url] = entry
                    else:
                        return None, f"Unsupported extension in patch mode: {file_ext}", time.time() - file_start

                    self._parsed_data_cache.pop(fp, None)
                    if hasattr(parser, "_last_loaded_data"):
                        parser._last_loaded_data = None
                    return basename, None, time.time() - file_start

                _check_save_deadline(started)
                # Create backup before writing
                if self.backup_manager:
                    backup_path = self.backup_manager.create_backup(fp)
                    if not backup_path:
                        return None, f"Backup failed for {basename}", time.time() - file_start

                _check_save_deadline(started)
                # Write directly using safe_write (temp file + atomic replace)
                with safe_write(fp, 'wb', before_replace=check_deadline) as f:
                    if file_ext == '.json':
                        f.write(serialized_bytes if serialized_bytes is not None else dumps_json_bytes(new_data, indent=None))
                    elif file_ext == '.js':
                        if isinstance(new_data, str):
                            f.write(new_data.encode('utf-8'))
                        else:
                            prefix = getattr(parser, '_js_prefix', "var $plugins = \n").encode('utf-8')
                            suffix = getattr(parser, '_js_suffix', ";\n").encode('utf-8')
                            f.write(prefix)
                            f.write(dumps_json_bytes(new_data, indent=None))
                            f.write(suffix)
                    elif file_ext in ('.txt', '.csv', TS_SCENARIO_EXTENSION):
                        f.write(new_data.encode('utf-8') if isinstance(new_data, str) else new_data)
                    elif file_ext in ('.rvdata2', '.rxdata', '.rvdata'):
                        if isinstance(new_data, bytes):
                            f.write(new_data)
                        else:
                            import rubymarshal.writer
                            rubymarshal.writer.write(f, new_data)
                    elif file_ext in ('.mps', '.dat'):
                        if isinstance(new_data, (bytes, bytearray)):
                            f.write(new_data)
                        else:
                            return None, f"Expected binary payload for {basename}", time.time() - file_start
                    else:
                        return None, f"Unsupported extension: {file_ext}", time.time() - file_start
                    _check_save_deadline(started)

                # Release per-file cached data to bound peak memory on large Ruby projects
                self._parsed_data_cache.pop(fp, None)
                if hasattr(parser, "_last_loaded_data"):
                    parser._last_loaded_data = None

                return basename, None, time.time() - file_start
            except Exception as exc:
                return None, str(exc), time.time() - file_start

        # Sort files so .js (e.g. plugins.js) is submitted first
        sorted_files = sorted(
            file_updates.keys(),
            key=lambda p: (0 if p.lower().endswith(".js") else 1),
        )

        saved_filenames: list = []
        last_save_progress_time = 0.0

        # NOTE: no `with` block on purpose. Its __exit__ calls shutdown(wait=True),
        # which would block on a hung worker and defeat every timeout below
        # (including Stop). The collector polls with a short timeout instead.
        executor = ThreadPoolExecutor(max_workers=max_workers)
        futures = {executor.submit(_save_single_file, fp): fp for fp in sorted_files}
        pending = set(futures)
        done_count = 0
        failed_files: dict[str, str] = {}
        skipped_files: list[str] = []

        def _emit_save_progress(force: bool = False) -> None:
            nonlocal last_save_progress_time
            now_ms = time.time() * 1000
            if force or (now_ms - last_save_progress_time >= self._progress_throttle_ms) or (done_count == total):
                last_save_progress_time = now_ms
                self.progress_updated.emit(done_count, total, f"Saving... {done_count}/{total}")

        try:
            while pending:
                if self.should_stop:
                    failed_files.update((futures[future], "Stopped by user") for future in pending)
                    break

                if time.monotonic() - save_start > TOTAL_LIMIT_SEC:
                    self.log_message.emit(
                        "warning",
                        f"Save phase exceeded {TOTAL_LIMIT_SEC}s limit — stopping "
                        f"({len(saved_filenames)}/{total} files saved)",
                    )
                    failed_files.update((futures[f], "Save deadline exceeded") for f in pending)
                    skipped_files.extend(os.path.basename(futures[f]) for f in pending)
                    break

                done, pending = _cf_wait(pending, timeout=1.0, return_when=FIRST_COMPLETED)

                # Skip files whose worker has been running longer than the per-file limit.
                now_mono = time.monotonic()
                for fut in list(pending):
                    fp = futures[fut]
                    started = file_starts.get(fp)
                    if started is not None and (now_mono - started) > PER_FILE_LIMIT_SEC:
                        pending.discard(fut)
                        fut.cancel()
                        basename = os.path.basename(fp)
                        skipped_files.append(basename)
                        failed_files[fp] = "Save deadline exceeded"
                        done_count += 1
                        self.logger.error(f"Save of {basename} exceeded {PER_FILE_LIMIT_SEC}s — skipped")
                        self.log_message.emit(
                            "warning",
                            f"Skipped {basename}: save took longer than {PER_FILE_LIMIT_SEC}s. "
                            "The original file was left untouched unless the write already finished.",
                        )
                        _emit_save_progress()

                for future in done:
                    done_count += 1
                    fp = futures[future]
                    basename = os.path.basename(fp)
                    try:
                        saved_name, err_msg, file_elapsed = future.result()
                        if err_msg:
                            failed_files[fp] = err_msg
                            self.logger.error(f"Error saving {basename}: {err_msg}")
                            self.log_message.emit("warning", f"Failed to save {basename}: {err_msg}")
                        elif saved_name:
                            saved_filenames.append(saved_name)
                        if file_elapsed > PER_FILE_LIMIT_SEC:
                            self.log_message.emit("warning", f"Slow save: {basename} took {file_elapsed:.0f}s")
                    except Exception as exc:
                        failed_files[fp] = str(exc)
                        self.logger.error(f"Save worker error on {basename}: {exc}")
                        self.log_message.emit("warning", f"Failed to save {basename}: {exc}")
                    _emit_save_progress()
        finally:
            # Never wait for stuck workers; cancel anything not yet started.
            executor.shutdown(wait=False, cancel_futures=True)

        if skipped_files:
            self.log_message.emit(
                "warning",
                f"{len(skipped_files)} file(s) were not saved: {', '.join(skipped_files[:10])}"
                + (" ..." if len(skipped_files) > 10 else ""),
            )

        success_count = len(saved_filenames)

        saved_updates = [path for path in file_updates if path not in failed_files]
        has_hendrix_update = any(os.path.basename(path).lower() == HENDRIX_CSV_FILENAME for path in saved_updates)

        if patch_mgr is not None and (
            patch_overlay_entries
            or patch_ui_strings
            or patch_translated_plugins is not None
            or has_hendrix_update
            or self._pending_patch_font_path
        ):
            try:
                if has_hendrix_update:
                    hendrix_orig, hendrix_updated = self._build_hendrix_plugin_param_override(
                        saved_updates,
                        existing_translated=patch_translated_plugins,
                    )
                    if hendrix_updated is not None:
                        patch_translated_plugins = hendrix_updated
                        if patch_original_plugins is None:
                            patch_original_plugins = hendrix_orig

                params_rel = None
                if patch_translated_plugins is not None:
                    params_rel = patch_mgr.write_plugin_params(
                        patch_translated_plugins, patch_original_plugins, replace=lang_changed
                    )
                ui_rel = (
                    patch_mgr.write_ui_strings(patch_ui_strings, replace=lang_changed) if patch_ui_strings else None
                )
                font_rel = patch_mgr.install_font(self._pending_patch_font_path) if self._pending_patch_font_path else None

                patch_mgr.register_runtime_plugin(self.backup_manager)
                engine_code = (
                    self._project_profile.engine_profile.engine.value
                    if self._project_profile is not None
                    else ("mv" if os.path.basename(patch_mgr.web_root).lower() == "www" else "mz")
                )
                patch_mgr.finalize_manifest(
                    patch_overlay_entries,
                    engine=engine_code,
                    target_lang=str(self.settings.get("target_lang", "tr") or "tr"),
                    plugin_params_file=params_rel,
                    ui_strings_file=ui_rel,
                    font_file=font_rel,
                    font_family=self._pending_patch_font_family,
                    merge_existing=True,
                    replace_content=lang_changed,
                )
                if lang_changed:
                    stale = patch_mgr.prune_unreferenced()
                    self.log_message.emit(
                        "info",
                        f"Target language changed ({previous_manifest.target_lang} -> {current_lang}); "
                        f"removed {len(stale)} stale patch file(s).",
                    )
                ui_count_note = f", {len(patch_ui_strings)} UI string(s)" if patch_ui_strings else ""
                self.log_message.emit(
                    "info",
                    f"Non-destructive MV/MZ runtime patch updated ({len(patch_overlay_entries)} overlay file(s){ui_count_note}) — original game files untouched.",
                )
            except (OSError, ValueError) as error:
                reason = f"Runtime patch could not be published: {error}"
                unpublished = [path for path in saved_updates if patch_mgr.to_rel_url(path)]
                failed_files.update((path, reason) for path in unpublished)
                success_count -= len(unpublished)
                self.logger.error(reason)
                self.log_message.emit("warning", reason)

        if patch_mgr is None and has_hendrix_update:
            self._ensure_hendrix_target_language(saved_updates)

        self.log_message.emit("success", f"Successfully saved {success_count} files.")

        if self.backup_manager:
            manifest_path = self.backup_manager.create_session_manifest()
            if manifest_path:
                backup_count = len(self.backup_manager.backup_log)
                manifest_dir = os.path.dirname(manifest_path)
                self.log_message.emit("info", f"Backups created for {backup_count} files in: {manifest_dir}")
                self.log_message.emit("info", f"Session backup manifest created: {os.path.basename(manifest_path)}")

        # Isolate conflicting .wolf archives if WOLF RPG files were updated
        try:
            from src.games.rpgmaker.parsers.wolf_isolation import isolate_conflicting_wolf_archives
            project_path = self.settings.get("project_path") or (os.path.dirname(self._project_profile.project_path) if self._project_profile else None)
            if project_path and any(path.lower().endswith((".mps", ".dat")) for path in saved_updates):
                isolated = isolate_conflicting_wolf_archives(project_path)
                if isolated:
                    self.log_message.emit(
                        "info",
                        f"{len(isolated)} archive(s) were moved to 'Data/_wolf_original/' so the WOLF RPG engine "
                        f"can read the translated files: {', '.join(isolated)}",
                    )
        except Exception as iso_err:
            self.logger.warning("Failed to isolate WOLF archives: %s", iso_err)
        return failed_files
