# -*- coding: utf-8 -*-
"""Which files of the game hold text, and reading them."""
from __future__ import annotations

import json
import os
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from src.games.rpgmaker.parser_factory import get_parser
from src.games.rpgmaker.parsers.hendrix_csv_parser import HENDRIX_CSV_FILENAME
from src.games.rpgmaker.parsers.localization_surfaces import (
    discover_external_localization_surfaces, is_external_locale_file, looks_like_json_document,
)
from src.games.rpgmaker.parsers.plain_text_parser import SUPPORTED_TEXT_FILENAMES
from src.games.rpgmaker.parsers.remtairy_js_ui_parser import remtairy_text_manager_filename
from src.games.rpgmaker.parsers.remtairy_loc_parser import is_remtairy_loc_file, resolve_remtairy_language
from src.games.rpgmaker.parsers.ts_adv_scenario_parser import TS_SCENARIO_EXTENSION

# The native JavaScript parser must not run in two threads at once.
_JS_EXTRACTION_LOCK = threading.Lock()


class CollectMixin:
    IGNORED_DATA_FILE_SUFFIXES = (
        "_backup.json",
        ".backup.json",
        ".bak.json",
    )
    TS_DECODE_PLUGIN_NAME = "TS_Decode"
    CUSTOM_SURFACE_KEYS = {
        "hendrix_csv": "Hendrix Localization CSV",
        "ts_adv_scenarios": "TS_ADV scenarios",
        "remtairy_loc": "Remtairy loc JSON",
        "external_locales": "External locale JSON",
    }

    def _find_child_case_insensitive(self, parent_dir: str, target_name: str, must_be_dir: bool) -> Optional[str]:
        """Find a direct child by name, tolerating case differences on case-sensitive filesystems."""
        if not parent_dir or not os.path.isdir(parent_dir):
            return None

        target_lower = target_name.lower()
        try:
            with os.scandir(parent_dir) as entries:
                for entry in entries:
                    if entry.name.lower() != target_lower:
                        continue
                    if must_be_dir and entry.is_dir():
                        return entry.path
                    if not must_be_dir and entry.is_file():
                        return entry.path
        except OSError:
            return None
        return None

    def _find_file_in_subdir_case_insensitive(self, base_dir: str, subdir_name: str, filename: str) -> Optional[str]:
        """Find `base_dir/subdir_name/filename` using case-insensitive matching for both path segments."""
        subdir_path = self._find_child_case_insensitive(base_dir, subdir_name, must_be_dir=True)
        if not subdir_path:
            return None
        return self._find_child_case_insensitive(subdir_path, filename, must_be_dir=False)

    def _find_data_dir(self, project_path: str) -> Optional[str]:
        """Find the Data directory in an RPG Maker project."""
        # MV/MZ web export structure
        candidates = [
            os.path.join(project_path, "www", "data"),
            os.path.join(project_path, "data"),
            os.path.join(project_path, "Data"),  # VX Ace
        ]
        
        for path in candidates:
            if os.path.exists(path) and os.path.isdir(path):
                return path

        # Case-insensitive fallback for Linux/macOS.
        www_dir = self._find_child_case_insensitive(project_path, "www", must_be_dir=True)
        if www_dir:
            www_data = self._find_child_case_insensitive(www_dir, "data", must_be_dir=True)
            if www_data:
                return www_data

        root_data = self._find_child_case_insensitive(project_path, "data", must_be_dir=True)
        if root_data:
            return root_data
        
        return None

    def _collect_files(self, data_dir: str) -> List[str]:
        """Collect translatable files from data directory and other sources."""
        extensions = ('.json', '.rvdata2', '.rxdata', '.rvdata')
        files = []
        
        # Standard Data folder
        with os.scandir(data_dir) as entries:
            for entry in entries:
                if not entry.is_file() or not entry.name.lower().endswith(extensions):
                    continue
                if self._should_skip_data_file(entry.name):
                    self.logger.debug("Skipping backup data file: %s", entry.name)
                    continue
                if entry.name.lower().endswith('.json') and not self._looks_like_json_document(entry.path):
                    self.logger.debug("Skipping non-JSON sidecar: %s", entry.name)
                    continue
                files.append(entry.path)

        # WOLF RPG Editor support (Data/MapData/**/*.mps, Data/BasicData/CommonEvent.dat, Data/BasicData/*.dat)
        wolf_map_dir = self._find_child_case_insensitive(data_dir, "MapData", must_be_dir=True)
        if wolf_map_dir:
            for root, _, filenames in os.walk(wolf_map_dir):
                for fn in sorted(filenames):
                    if fn.lower().endswith(".mps"):
                        files.append(os.path.join(root, fn))

        wolf_basic_dir = self._find_child_case_insensitive(data_dir, "BasicData", must_be_dir=True)
        if wolf_basic_dir:
            for root, _, filenames in os.walk(wolf_basic_dir):
                for fn in sorted(filenames):
                    fn_lower = fn.lower()
                    if fn_lower.endswith(".dat"):
                        if fn_lower in ("game.dat", "sysdatabasebasic.dat"):
                            continue
                        if fn_lower == "commonevent.dat":
                            files.append(os.path.join(root, fn))
                        else:
                            # Database file: only include if companion .project exists
                            proj_fn = os.path.splitext(fn)[0] + ".project"
                            if os.path.isfile(os.path.join(root, proj_fn)):
                                files.append(os.path.join(root, fn))

        # WOLF RPG Editor external scenario texts (Data/Evtext/**/*.txt)
        wolf_evtext_dir = self._find_child_case_insensitive(data_dir, "Evtext", must_be_dir=True)
        if wolf_evtext_dir:
            for root, _, filenames in os.walk(wolf_evtext_dir):
                for fn in sorted(filenames):
                    if fn.lower().endswith(".txt"):
                        files.append(os.path.join(root, fn))

        # Check for direct .mps or .dat files in data_dir (e.g. flat directory layouts)
        with os.scandir(data_dir) as entries:
            for entry in entries:
                if not entry.is_file():
                    continue
                name_lower = entry.name.lower()
                if name_lower.endswith(".mps"):
                    if entry.path not in files:
                        files.append(entry.path)
                elif name_lower.endswith(".dat") and name_lower not in ("game.dat", "sysdatabasebasic.dat"):
                    if name_lower == "commonevent.dat":
                        if entry.path not in files:
                            files.append(entry.path)
                    else:
                        proj_file = os.path.splitext(entry.path)[0] + ".project"
                        if os.path.isfile(proj_file) and entry.path not in files:
                            files.append(entry.path)
        
        # MV Plugin configuration (js/plugins.js)
        # Search relative to data_dir (e.g. data is www/data, so js is ../js)
        project_root = os.path.dirname(data_dir)
        plugin_js = self._find_file_in_subdir_case_insensitive(project_root, "js", "plugins.js")
        if not plugin_js:
            # Try sibling of Data
            plugin_js = self._find_file_in_subdir_case_insensitive(os.path.dirname(project_root), "js", "plugins.js")

        if plugin_js and os.path.exists(plugin_js):
            if self.settings.get("translate_plugins_js", False):
                files.append(plugin_js)
            else:
                self.log_message.emit("info", "Skipping js/plugins.js translation (disabled in settings)")

        discovery = discover_external_localization_surfaces(project_root, plugin_js, self.settings)
        self.settings.update(discovery.settings_updates)
        for level, msg in discovery.logs:
            self.log_message.emit(level, msg)

        if plugin_js and os.path.exists(plugin_js):
            # Plugin JS UI extraction runs after surface discovery so remtairy_language is known.
            self._maybe_collect_plugin_js_ui_files(project_root, files)

        seen_paths = {os.path.normcase(os.path.abspath(p)) for p in files}
        for ext_path in discovery.files:
            norm_ext = os.path.normcase(os.path.abspath(ext_path))
            if norm_ext not in seen_paths:
                seen_paths.add(norm_ext)
                files.append(ext_path)

        files.extend(self._collect_safe_text_files(data_dir))
            
        # Sort files to ensure DB files come first (not strictly necessary but good for logs)
        def _sort_key(f):
            name = os.path.basename(f).lower()
            db_files = ['system.json', 'actors.json', 'classes.json', 'skills.json', 'items.json', 'weapons.json', 'armors.json', 'enemies.json', 'states.json']
            for i, dbf in enumerate(db_files):
                if dbf in name: return i
            return 100
            
        files.sort(key=lambda x: (_sort_key(x), x))
        return files

    def _looks_like_json_document(self, file_path: str) -> bool:
        """Return True when a `.json` file appears to contain a JSON object/array."""
        return looks_like_json_document(file_path)

    def _should_skip_data_file(self, filename: str) -> bool:
        """Return True for obvious backup/duplicate data JSON files."""
        if not isinstance(filename, str):
            return False
        filename_lower = filename.lower()
        if filename_lower.endswith(self.IGNORED_DATA_FILE_SUFFIXES):
            return True
        return bool(re.search(r" - copy(?: \(\d+\))?\.json$", filename_lower))

    def _read_ts_decode_key(self, plugin_entry: Dict[str, Any]) -> int:
        """Read the TS_Decode XOR key from plugin parameters."""
        params = plugin_entry.get("parameters")
        if not isinstance(params, dict):
            return 255
        try:
            return int(params.get("Key", 255))
        except (TypeError, ValueError):
            return 255

    def _get_active_plugin(self, plugin_js_path: str, plugin_name: str) -> Optional[Dict[str, Any]]:
        """Return the active plugin entry from `plugins.js` when present."""
        try:
            with open(plugin_js_path, "r", encoding="utf-8-sig") as handle:
                payload = handle.read()
        except OSError:
            return None

        try:
            start = payload.find("[")
            end = payload.rfind("]")
            if start < 0 or end < 0:
                return None
            plugins = json.loads(payload[start : end + 1])
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            return None

        for plugin in plugins:
            if not isinstance(plugin, dict):
                continue
            if plugin.get("name") == plugin_name and plugin.get("status") is True:
                return plugin
        return None

    def _has_active_plugin(self, plugin_js_path: str, plugin_name: str) -> bool:
        """Return True when `plugins.js` contains an enabled plugin entry."""
        return self._get_active_plugin(plugin_js_path, plugin_name) is not None

    def _emit_custom_surface_summary(self, files: List[str]) -> None:
        """Log detected custom translation surfaces for user visibility."""
        counts = self._custom_surface_counts(files)
        if not counts:
            return

        formatted = ", ".join(
            f"{self.CUSTOM_SURFACE_KEYS.get(key, key)}: {count}"
            for key, count in counts.items()
        )
        self.log_message.emit("info", f"Detected custom translation surfaces -> {formatted}")

    def _custom_surface_counts(self, files: List[str]) -> Dict[str, int]:
        """Count known non-standard translation surfaces in the collected file list."""
        counts: Dict[str, int] = {}
        extra_dirs = self.settings.get("external_locale_dirs")
        for file_path in files:
            basename = os.path.basename(file_path).lower()
            extension = os.path.splitext(file_path)[1].lower()
            if basename == HENDRIX_CSV_FILENAME:
                counts["hendrix_csv"] = counts.get("hendrix_csv", 0) + 1
            elif extension == TS_SCENARIO_EXTENSION:
                counts["ts_adv_scenarios"] = counts.get("ts_adv_scenarios", 0) + 1
            elif is_remtairy_loc_file(file_path):
                counts["remtairy_loc"] = counts.get("remtairy_loc", 0) + 1
            elif is_external_locale_file(file_path, extra_dir_names=extra_dirs):
                counts["external_locales"] = counts.get("external_locales", 0) + 1
        return counts

    def _collect_safe_text_files(self, data_dir: str) -> List[str]:
        """Collect explicitly allowlisted text files from the data directory."""
        safe_files: List[str] = []

        try:
            with os.scandir(data_dir) as entries:
                for entry in entries:
                    if not entry.is_file():
                        continue
                    if entry.name.lower() in SUPPORTED_TEXT_FILENAMES:
                        safe_files.append(entry.path)
        except OSError as error:
            self.logger.warning(f"Failed to scan safe text files in {data_dir}: {error}")

        return safe_files

    def _find_plugin_js_dir(self, project_root: str) -> Optional[str]:
        """Return the `js/plugins` directory path if present under *project_root*."""
        js_dir = self._find_child_case_insensitive(project_root, "js", must_be_dir=True)
        if not js_dir:
            js_dir = self._find_child_case_insensitive(os.path.dirname(project_root), "js", must_be_dir=True)
        if not js_dir:
            return None
        plugin_js_dir = self._find_child_case_insensitive(js_dir, "plugins", must_be_dir=True)
        return plugin_js_dir if plugin_js_dir and os.path.isdir(plugin_js_dir) else None

    def _collect_remtairy_ui_js_files(self, plugin_js_dir: str, files: List[str], seen_paths: set[str]) -> None:
        """Append Remtairy UI JS sources in patch mode for `ui_strings.json` extraction."""
        tm_default = self._find_child_case_insensitive(plugin_js_dir, "RemtairyTextManager.js", must_be_dir=False)
        rem_lang = self.settings.get("remtairy_language")
        if not rem_lang and not tm_default:
            return

        resolved_lang = rem_lang or resolve_remtairy_language(self.settings.get("source_lang", "auto"), None)
        target_names = (remtairy_text_manager_filename(resolved_lang), "RemtairyMisc.js")
        for target_name in target_names:
            found = self._find_child_case_insensitive(plugin_js_dir, target_name, must_be_dir=False)
            if not found:
                continue
            norm = os.path.normcase(os.path.abspath(found))
            if norm not in seen_paths:
                seen_paths.add(norm)
                files.append(found)
                self.log_message.emit("info", f"Added Remtairy UI JS surface for runtime patch ({resolved_lang}): {os.path.basename(found)}")

    def _maybe_collect_plugin_js_ui_files(self, project_root: str, files: List[str]) -> None:
        """Conditionally collect plugin JS files for non-destructive runtime UI extraction."""
        enable_ui_extraction = self.settings.get("plugin_js_ui_extraction", True)
        in_patch_mode = bool(self.settings.get("mv_mz_patch_mode", True))
        if not enable_ui_extraction and not in_patch_mode:
            return

        plugin_js_dir = self._find_plugin_js_dir(project_root)
        if not plugin_js_dir:
            return

        seen_paths = {os.path.normcase(os.path.abspath(p)) for p in files}
        if in_patch_mode:
            self._collect_remtairy_ui_js_files(plugin_js_dir, files, seen_paths)

        if not enable_ui_extraction:
            return

        if self._project_profile:
            should_activate = (
                self._project_profile.has_shop_signals
                or self._project_profile.has_quest_signals
                or self._project_profile.is_ui_heavy
            )
            if not should_activate:
                self.log_message.emit("debug", "Plugin JS UI extraction skipped: no shop/quest/UI-heavy signals")
                return

        try:
            with os.scandir(plugin_js_dir) as entries:
                for entry in entries:
                    if not entry.is_file() or not entry.name.lower().endswith('.js'):
                        continue
                    norm = os.path.normcase(os.path.abspath(entry.path))
                    if norm in seen_paths:
                        continue
                    if self._is_safe_plugin_js_file(entry.name):
                        seen_paths.add(norm)
                        files.append(entry.path)
                        self.log_message.emit("debug", f"Added plugin JS for UI extraction: {entry.name}")
        except OSError as error:
            self.logger.warning(f"Failed to scan plugin JS directory: {error}")

    def _is_safe_plugin_js_file(self, filename: str) -> bool:
        """Check if plugin JS file should be scanned for safe UI strings."""
        filename_lower = filename.lower()
        excluded_exact = {
            "rpgmlocalizer_patch.js",
            "dktools.js",
            "saba_tachie.js",
            "yep_coreengine.js",
            "yep_battleenginecore.js",
            "yep_x_coreupdatesopt.js",
        }
        if filename_lower in excluded_exact or filename_lower.startswith("remtairytextmanager"):
            return False

        safe_patterns = [
            r'shop', r'merchant', r'buy', r'sell', r'trade',
            r'quest', r'mission', r'objective', r'journal',
            r'ui_', r'uielement', r'menu',
        ]
        if self.settings.get("mv_mz_patch_mode", True):
            safe_patterns.extend([r'title', r'hud', r'status', r'tooltip'])

        for pattern in safe_patterns:
            if re.search(pattern, filename_lower):
                return True
        return False

    def _log_engine_profile(self) -> None:
        """Log engine detection profile with confidence score and evidence."""
        if not self._project_profile:
            return
        
        profile = self._project_profile
        ep = profile.engine_profile
        
        confidence_pct = ep.confidence * 100
        evidence_count = len(ep.evidence)
        
        self.log_message.emit("info", (
            f"Engine profile: {ep.engine.value.upper()} "
            f"(confidence: {confidence_pct:.0f}%, level: {ep.confidence_level}, "
            f"evidence: {evidence_count})"
        ))
        
        for evidence in ep.evidence[:5]:
            self.log_message.emit("debug", (
                f"  Evidence: [{evidence.source}] {evidence.description} "
                f"(weight: {evidence.weight})"
            ))
        
        if ep.risk_labels:
            sorted_risks = ", ".join(ep.risk_labels[:5])
            self.log_message.emit("info", f"  Risk signals: {sorted_risks}")
        
        if profile.visu_stella_plugins:
            count = len(profile.visu_stella_plugins)
            self.log_message.emit("info", f"  VisuStella plugins: {count}")
        
        self.log_message.emit("info", (
            f"  Project signals: plugins={profile.plugin_count}, "
            f"active={profile.active_plugin_count}, "
            f"ui_heavy={profile.is_ui_heavy}, "
            f"workers={profile.suggested_worker_count}, "
            f"strategy={profile.suggested_batch_strategy}"
        ))

    def _extract_all_text(
        self,
        files: List[str],
        progress_callback: Optional[Any] = None,
    ) -> Tuple[List[Tuple], Dict, List[Tuple]]:
        """Extract text from all files using parallel processing."""
        all_entries = []  # (file, path_key, text)
        all_listed = []  # (file, path_key, text) — uncertain, exported but not auto-translated
        parsed_files = {}  # file -> (parser, entries)
        
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        # Determine worker count based on project profile
        if self._project_profile:
            max_workers = self._project_profile.suggested_worker_count
        else:
            max_workers = os.cpu_count() or 4
        # Large map JSON files are fully materialized while being parsed. Keep
        # concurrent copies bounded so a busy game cannot exhaust desktop RAM.
        max_workers = max(1, min(max_workers, 4))
        if any(os.path.getsize(path) >= 4 * 1024 * 1024 for path in files):
            max_workers = min(max_workers, 2)
        
        extraction_failures: list[str] = []

        def process_file(file_path):
            if self.should_stop:
                return None
                
            parser = get_parser(file_path, self.settings)
            if not parser:
                return None
            
            filename = os.path.basename(file_path)
            self.logger.debug(f"[extract] start: {filename}")
            t_extract = time.monotonic()
            
            try:
                if file_path.lower().endswith(".js"):
                    # Concurrent plugin parsing triggered a native AST access
                    # violation on Windows. Keep JS files serial within a scan.
                    with _JS_EXTRACTION_LOCK:
                        entries = parser.extract_text(file_path)
                else:
                    entries = parser.extract_text(file_path)
                elapsed = time.monotonic() - t_extract
                if entries:
                    filtered = [
                        (path, text, tag)
                        for path, text, tag in entries
                        if self._should_keep_extracted_text(text)
                    ]
                    listed = getattr(parser, '_listed_entries', None) or []
                    listed = [
                        (path, text, tag)
                        for path, text, tag in listed
                        if self._should_keep_extracted_text(text)
                    ]
                    self.logger.debug(f"[extract] done: {filename} in {elapsed:.2f}s ({len(filtered)} entries, {len(listed)} listed)")
                    return file_path, parser, filtered, listed, getattr(parser, '_last_loaded_data', None)
                self.logger.debug(f"[extract] done (empty): {filename} in {elapsed:.2f}s")
                return None
            except Exception as e:
                elapsed = time.monotonic() - t_extract
                self.logger.error(f"[extract] failed: {filename} in {elapsed:.2f}s — {e}")
                self.log_message.emit("warning", f"Could not parse {filename}: {e}")
                extraction_failures.append(f"{filename} ({e})")
                return None

        self.log_message.emit("info", f"Starting parallel extraction with {max_workers} workers...")

        _EXTRACT_PER_FILE_SEC = 30
        _EXTRACT_TOTAL_SEC = min(_EXTRACT_PER_FILE_SEC * max(len(files), 1), 300)

        _extract_executor = ThreadPoolExecutor(max_workers=max_workers)
        results = []
        completed_count = 0
        total_files = len(files)
        regular_files = [path for path in files if not path.lower().endswith(".js")]
        js_files = [path for path in files if path.lower().endswith(".js")]

        def report_completed(path: str) -> None:
            nonlocal completed_count
            completed_count += 1
            if progress_callback:
                try:
                    progress_callback(
                        completed_count, total_files,
                        f"Parsing: {os.path.basename(path)} ({completed_count}/{total_files})",
                    )
                except Exception:
                    pass

        try:
            _extract_futures = {_extract_executor.submit(process_file, fp): fp for fp in regular_files}
            for fut in as_completed(_extract_futures, timeout=_EXTRACT_TOTAL_SEC):
                fp = _extract_futures[fut]
                report_completed(fp)
                try:
                    results.append(fut.result())
                except Exception as _e:
                    self.logger.error(f"Extraction future error on {fp}: {_e}")
                    results.append(None)
        except TimeoutError:
            self.logger.error(f"Extraction total timeout ({_EXTRACT_TOTAL_SEC}s)")
            self.log_message.emit("warning", f"Extraction timed out after {_EXTRACT_TOTAL_SEC}s.")
        finally:
            _extract_executor.shutdown(wait=True, cancel_futures=True)

        # Native JS AST parsing can crash when it overlaps other extraction
        # workers on Windows. Process plugin scripts only after they finish.
        for fp in js_files:
            if self.should_stop:
                break
            results.append(process_file(fp))
            report_completed(fp)

        for res in results:
            if res:
                f_path, parser, entries, listed, raw_data = res
                norm_path = os.path.normpath(f_path)
                parsed_files[norm_path] = (parser, entries)
                
                # Store raw data for Ruby files to avoid double-loading
                if raw_data is not None:
                    self._parsed_data_cache[norm_path] = raw_data
                
                for path, text, tag in entries:
                    all_entries.append((norm_path, path, text, tag))
                for path, text, tag in listed:
                    all_listed.append((norm_path, path, text, tag))
        
        if extraction_failures:
            shown = ", ".join(extraction_failures[:8]) + (" ..." if len(extraction_failures) > 8 else "")
            self.log_message.emit(
                "warning", f"{len(extraction_failures)} file(s) could not be parsed and were skipped: {shown}"
            )
        self.log_message.emit("info", f"Extraction completed. Found {len(all_entries)} items ({len(all_listed)} listed) across {len(parsed_files)} files.")
        return all_entries, parsed_files, all_listed

    def _should_keep_extracted_text(self, text: str) -> bool:
        """Filter blank entries without dropping valid single-character localized text."""
        stripped = text.strip()
        if not stripped:
            return False
        if len(stripped) > 1:
            return True
        return any(ord(char) > 127 for char in stripped)
