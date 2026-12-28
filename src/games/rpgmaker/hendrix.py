# -*- coding: utf-8 -*-
"""The Hendrix_Localization plugin keeps its languages in a table and in plugins.js."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from src.games.rpgmaker.file_ops import safe_write
from src.games.rpgmaker.parsers.hendrix_csv_parser import HENDRIX_CSV_FILENAME


class HendrixMixin:
    HENDRIX_PLUGIN_NAME = "Hendrix_Localization"

    def _apply_hendrix_target_language_to_plugins(
        self,
        plugins: list[dict[str, Any]],
        target_lang: str,
    ) -> bool:
        """Mutate *plugins* in-memory to register and activate *target_lang* for Hendrix."""
        changed = False
        for plugin in plugins:
            if not isinstance(plugin, dict) or plugin.get("name") != self.HENDRIX_PLUGIN_NAME:
                continue
            params = plugin.get("parameters")
            if not isinstance(params, dict):
                continue

            raw_languages = params.get("Languages", "[]")
            language_entries = self._parse_hendrix_language_entries(raw_languages)
            known_symbols = {entry.get("Symbol", "").strip().lower() for entry in language_entries}
            if target_lang not in known_symbols:
                font_size = "28"
                if language_entries:
                    font_size = str(language_entries[0].get("FontSize", "28") or "28")
                language_entries.append({
                    "Name": self._display_name_for_language(target_lang),
                    "Symbol": target_lang,
                    "Font": "",
                    "FontSize": font_size,
                })
                params["Languages"] = json.dumps(
                    [json.dumps(entry, ensure_ascii=False) for entry in language_entries],
                    ensure_ascii=False,
                )
                changed = True

            if params.get("Default Language") != target_lang:
                params["Default Language"] = target_lang
                changed = True
            break
        return changed

    def _build_hendrix_plugin_param_override(
        self,
        updated_files: Any,
        existing_translated: list[dict[str, Any]] | None = None,
    ) -> tuple[list[dict[str, Any]] | None, list[dict[str, Any]] | None]:
        """Build Hendrix plugin parameter overrides for runtime Patch Mode without mutating `plugins.js`."""
        target_lang = str(self.settings.get("target_lang", "tr") or "tr").strip().lower()
        if not target_lang:
            return None, existing_translated

        csv_files = [
            path for path in updated_files
            if os.path.basename(path).lower() == HENDRIX_CSV_FILENAME
        ]
        if not csv_files:
            return None, existing_translated

        plugin_js_path = self._find_hendrix_plugin_js(csv_files[0])
        if not plugin_js_path or not os.path.exists(plugin_js_path):
            return None, existing_translated

        try:
            with open(plugin_js_path, "r", encoding="utf-8-sig") as handle:
                payload = handle.read()
            start = payload.find("[")
            end = payload.rfind("]")
            if start < 0 or end < 0:
                return None, existing_translated
            orig_plugins = json.loads(payload[start : end + 1])
            if not isinstance(orig_plugins, list):
                return None, existing_translated
        except Exception as error:
            self.logger.warning(f"Failed to read Hendrix plugin config for patch mode: {error}")
            return None, existing_translated

        working = (
            json.loads(json.dumps(existing_translated))
            if existing_translated is not None
            else json.loads(json.dumps(orig_plugins))
        )
        if self._apply_hendrix_target_language_to_plugins(working, target_lang):
            self.log_message.emit(
                "info",
                f"Prepared Hendrix Localization runtime parameter override for '{target_lang}'",
            )
            return orig_plugins, working
        return orig_plugins, existing_translated

    def _ensure_hendrix_target_language(self, updated_files: Any) -> None:
        """Ensure Hendrix Localization knows about the active target language."""
        target_lang = str(self.settings.get("target_lang", "tr") or "tr").strip().lower()
        if not target_lang:
            return

        csv_files = [
            path for path in updated_files
            if os.path.basename(path).lower() == HENDRIX_CSV_FILENAME
        ]
        if not csv_files:
            return

        plugin_js_path = self._find_hendrix_plugin_js(csv_files[0])
        if not plugin_js_path or not os.path.exists(plugin_js_path):
            return

        try:
            with open(plugin_js_path, "r", encoding="utf-8-sig") as handle:
                payload = handle.read()
            start = payload.find("[")
            end = payload.rfind("]")
            if start < 0 or end < 0:
                return

            plugins = json.loads(payload[start : end + 1])
            changed = self._apply_hendrix_target_language_to_plugins(plugins, target_lang)

            if not changed:
                return

            if self.backup_manager:
                self.backup_manager.create_backup(plugin_js_path)

            rewritten = payload[:start] + json.dumps(plugins, ensure_ascii=False, separators=(",", ":")) + payload[end + 1 :]
            with safe_write(plugin_js_path, 'w', encoding='utf-8') as handle:
                handle.write(rewritten)
            self.log_message.emit("info", f"Updated Hendrix Localization language config for '{target_lang}'")
        except Exception as error:
            self.logger.warning(f"Failed to update Hendrix Localization config: {error}")
            self.log_message.emit("warning", f"Failed to update Hendrix Localization config: {error}")

    def _find_hendrix_plugin_js(self, csv_path: str) -> Optional[str]:
        """Find the `plugins.js` paired with a Hendrix CSV file."""
        csv_dir = os.path.dirname(csv_path)
        candidates = [csv_dir, os.path.dirname(csv_dir)]
        for root in candidates:
            plugin_js = self._find_file_in_subdir_case_insensitive(root, "js", "plugins.js")
            if plugin_js:
                return plugin_js
        return None

    def _parse_hendrix_language_entries(self, raw_languages: Any) -> List[Dict[str, Any]]:
        """Parse Hendrix `Languages` plugin parameter payload."""
        if not isinstance(raw_languages, str) or not raw_languages.strip():
            return []
        try:
            payload = json.loads(raw_languages)
        except (json.JSONDecodeError, TypeError, ValueError):
            return []

        parsed_entries: List[Dict[str, Any]] = []
        for entry in payload:
            if not isinstance(entry, str):
                continue
            try:
                value = json.loads(entry)
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
            if isinstance(value, dict):
                parsed_entries.append(value)
        return parsed_entries

    def _display_name_for_language(self, language_symbol: str) -> str:
        """Return a friendly display name for newly added Hendrix languages."""
        names = {
            "tr": "Turkish",
            "en": "English",
            "jp": "Japanese",
            "cn": "Chinese",
            "th": "Thai",
        }
        return names.get(language_symbol.lower(), language_symbol.upper())
