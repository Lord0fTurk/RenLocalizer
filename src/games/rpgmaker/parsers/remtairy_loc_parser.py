"""Parser for RemtairyTextManager external `www/loc/*.json` localization files."""
from __future__ import annotations

import json
import os
import re
from typing import Any

from src.games.rpgmaker.text_segmenter import SegmentType, segment_text
from src.games.rpgmaker.file_ops import read_text_file

from .base import BaseParser

REMTAIRY_LANGUAGE_BY_ID: dict[str, str] = {
    "0": "JP",
    "1": "EN",
    "2": "TCH",
    "3": "SCH",
    "4": "KR",
    "5": "RU",
    "6": "SP",
}

SOURCE_LANG_TO_REMTAIRY: dict[str, str] = {
    "en": "EN",
    "en-us": "EN",
    "en-gb": "EN",
    "ja": "JP",
    "jp": "JP",
    "ja-jp": "JP",
    "zh-tw": "TCH",
    "zh_tw": "TCH",
    "zh-hant": "TCH",
    "tch": "TCH",
    "zh-cn": "SCH",
    "zh_cn": "SCH",
    "zh-hans": "SCH",
    "zh": "SCH",
    "sch": "SCH",
    "ko": "KR",
    "kr": "KR",
    "ko-kr": "KR",
    "ru": "RU",
    "ru-ru": "RU",
    "es": "SP",
    "sp": "SP",
    "es-es": "SP",
}

_REMTAIRY_TARGET_FILES_BY_LANG: dict[str, tuple[str, ...]] = {
    "EN": ("RemDesc_EN.json", "RemMap_EN.json", "RemLines.json"),
    "JP": ("RemDesc_JP.json", "RemMap_JP.json", "RemLines.json"),
    "TCH": ("RemDesc_TCH.json", "RemMap_TCH.json", "RemLines_CH.json"),
    "SCH": ("RemDesc_SCH.json", "RemMap_SCH.json", "RemLines_CH.json"),
    "KR": ("RemDesc_KR.json", "RemMap_KR.json", "RemLines_KR.json"),
    "RU": ("RemDesc_RU.json", "RemMap_RU.json", "RemLines_RU.json"),
    "SP": ("RemDesc_SP.json", "RemMap_SP.json", "RemLines_SP.json"),
}

_REMTAIRY_LOC_FILENAME_RE = re.compile(
    r"^(?:(?:remdesc|remmap)_(?:en|jp|tch|sch|kr|ru|sp)|remlines(?:_(?:ch|kr|ru|sp))?)\.json$",
    re.IGNORECASE,
)
_TRANSLATABLE_WORD_RE = re.compile(r"[A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\u0400-\u04ff]")


def resolve_remtairy_language(
    source_lang: str = "auto",
    plugin_rem_language: str | int | None = None,
) -> str:
    """Resolve active Remtairy language code from explicit source_lang or plugin config."""
    norm_source = (source_lang or "").strip().lower().replace("_", "-")
    if norm_source and norm_source != "auto":
        mapped = SOURCE_LANG_TO_REMTAIRY.get(norm_source)
        if mapped:
            return mapped
        base_lang = norm_source.split("-", 1)[0]
        if base_lang in SOURCE_LANG_TO_REMTAIRY:
            return SOURCE_LANG_TO_REMTAIRY[base_lang]

    if plugin_rem_language is not None:
        mapped_id = REMTAIRY_LANGUAGE_BY_ID.get(str(plugin_rem_language).strip())
        if mapped_id:
            return mapped_id

    return "EN"


def remtairy_target_filenames(lang_code: str) -> tuple[str, ...]:
    """Return the exact `www/loc` JSON filenames owned by *lang_code*."""
    return _REMTAIRY_TARGET_FILES_BY_LANG.get((lang_code or "").upper(), _REMTAIRY_TARGET_FILES_BY_LANG["EN"])


def is_remtairy_loc_file(file_path: str) -> bool:
    """Return True only for translatable Remtairy loc files inside a `loc` folder."""
    if not file_path:
        return False
    parent_name = os.path.basename(os.path.dirname(os.path.abspath(file_path))).lower()
    if parent_name != "loc":
        return False
    basename = os.path.basename(file_path)
    return bool(_REMTAIRY_LOC_FILENAME_RE.match(basename))


def _is_developer_placeholder_key(key: str) -> bool:
    lowered = key.strip().lower()
    return lowered == "testing" or lowered.startswith("sample copy")


def _has_translatable_prose(text: str) -> bool:
    """Return True when *text* contains non-code alphanumeric or CJK/Cyrillic prose."""
    for segment in segment_text(text):
        if segment.type == SegmentType.TEXT and _TRANSLATABLE_WORD_RE.search(segment.content):
            return True
    return False


class RemtairyLocParser(BaseParser):
    """Round-trip parser for `RemDesc_*`, `RemMap_*`, and `RemLines*` files."""

    PATH_DOT_ESCAPE = "__DOT__"

    def __init__(
        self,
        active_language: str | None = None,
        source_lang: str = "auto",
        regex_blacklist: list[str] | None = None,
    ) -> None:
        super().__init__(regex_blacklist=regex_blacklist)
        self.source_lang = (source_lang or "auto").strip().lower()
        self.active_language = (
            active_language.upper()
            if active_language
            else resolve_remtairy_language(self.source_lang, None)
        )
        self.last_apply_error: str | None = None

    @classmethod
    def _escape_key(cls, key: str) -> str:
        return key.replace(".", cls.PATH_DOT_ESCAPE)

    @classmethod
    def _unescape_key(cls, escaped_key: str) -> str:
        return escaped_key.replace(cls.PATH_DOT_ESCAPE, ".")

    @staticmethod
    def _resolve_target_fields(basename_lower: str, active_lang: str) -> tuple[str, ...]:
        if basename_lower.startswith(("remdesc_", "remmap_")):
            return ("text",)
        if basename_lower == "remlines.json":
            return ("jp",) if active_lang == "JP" else ("en",)
        if basename_lower == "remlines_ch.json":
            return ("tch",) if active_lang == "TCH" else ("sch",)
        if basename_lower == "remlines_kr.json":
            return ("kr",)
        if basename_lower == "remlines_ru.json":
            return ("text",)
        if basename_lower == "remlines_sp.json":
            return ("sp", "text", "en")
        return ()

    @staticmethod
    def _pick_target_field(entry: dict[str, Any], candidates: tuple[str, ...]) -> str | None:
        for candidate in candidates:
            if isinstance(entry.get(candidate), list):
                return candidate
        return None

    @staticmethod
    def _resolve_entry_tag(basename_lower: str) -> str:
        return "description" if basename_lower.startswith("remdesc_") else "message_dialogue"

    def _load_json_dict(self, file_path: str) -> dict[str, Any] | None:
        content, _encoding = read_text_file(file_path)
        if not content or not content.strip():
            return None
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            self.last_apply_error = f"Invalid JSON in {os.path.basename(file_path)}: {exc}"
            return None
        if not isinstance(data, dict):
            self.last_apply_error = f"Expected object root in {os.path.basename(file_path)}"
            return None
        return data

    def extract_text(self, file_path: str) -> list[tuple[str, str, str]]:
        """Extract only the active language entries from a supported Remtairy loc JSON."""
        self.last_apply_error = None
        if not is_remtairy_loc_file(file_path):
            return []

        data = self._load_json_dict(file_path)
        if data is None:
            return []

        basename_lower = os.path.basename(file_path).lower()
        active_lang = resolve_remtairy_language(self.source_lang, None) if not self.active_language else self.active_language
        field_candidates = self._resolve_target_fields(basename_lower, active_lang)
        if not field_candidates:
            return []

        tag = self._resolve_entry_tag(basename_lower)
        extracted: list[tuple[str, str, str]] = []

        for raw_key, entry in data.items():
            if not isinstance(raw_key, str) or not isinstance(entry, dict):
                continue
            if _is_developer_placeholder_key(raw_key):
                continue

            field_name = self._pick_target_field(entry, field_candidates)
            if not field_name:
                continue

            lines = entry[field_name]
            escaped_key = self._escape_key(raw_key)
            for idx, line in enumerate(lines):
                if not isinstance(line, str) or not line.strip():
                    continue
                if self.contains_only_control_codes(line) or not _has_translatable_prose(line):
                    continue
                if self.blacklist_patterns and any(p.search(line) for p in self.blacklist_patterns):
                    continue
                if not self.is_safe_to_translate(line, is_dialogue=True):
                    continue
                extracted.append((f"{escaped_key}.{field_name}.{idx}", line, tag))

        return extracted

    def apply_translation(self, file_path: str, translations: dict[str, str]) -> Any:
        """Apply translations strictly in-place onto active-language array slots."""
        self.last_apply_error = None
        if not is_remtairy_loc_file(file_path):
            return None

        data = self._load_json_dict(file_path)
        if data is None:
            return None

        basename_lower = os.path.basename(file_path).lower()
        active_lang = resolve_remtairy_language(self.source_lang, None) if not self.active_language else self.active_language
        allowed_fields = set(self._resolve_target_fields(basename_lower, active_lang))

        for path, trans_text in translations.items():
            if not isinstance(trans_text, str):
                continue
            parts = path.rsplit(".", 2)
            if len(parts) != 3:
                self.last_apply_error = f"Malformed Remtairy loc path: {path}"
                return None
            escaped_key, field_name, idx_str = parts
            if field_name not in allowed_fields or not idx_str.isdigit():
                self.last_apply_error = f"Disallowed Remtairy loc field/index: {path}"
                return None

            raw_key = self._unescape_key(escaped_key)
            entry = data.get(raw_key)
            if not isinstance(entry, dict):
                self.last_apply_error = f"Missing Remtairy loc key '{raw_key}' in {basename_lower}"
                return None
            target_list = entry.get(field_name)
            idx = int(idx_str)
            if not isinstance(target_list, list) or idx < 0 or idx >= len(target_list):
                self.last_apply_error = f"Out-of-range Remtairy loc slot: {path}"
                return None
            if not isinstance(target_list[idx], str):
                self.last_apply_error = f"Non-string Remtairy loc slot: {path}"
                return None

            target_list[idx] = trans_text

        return data
