"""Read-only extractor for `RemtairyTextManager*.js` UI localization constants.

All extracted entries are routed exclusively to `rpgmlocalizer_patch/ui_strings.json`
in MV/MZ Runtime Patch Mode; direct mutation of `.js` source files is refused.
"""
from __future__ import annotations

import os
import re
from typing import Any

from src.games.rpgmaker.text_segmenter import SegmentType, segment_text
from src.games.rpgmaker.file_ops import read_text_file

from .base import BaseParser
from .remtairy_loc_parser import resolve_remtairy_language

_REMTAIRY_TM_FILE_BY_LANG: dict[str, str] = {
    "EN": "RemtairyTextManager.js",
    "JP": "RemtairyTextManager.js",
    "SCH": "RemtairyTextManager_CH.js",
    "TCH": "RemtairyTextManager_CH.js",
    "KR": "RemtairyTextManager_KR.js",
    "RU": "RemtairyTextManager_RU.js",
    "SP": "RemtairyTextManager_SP.js",
}

_REMTAIRY_TM_FILENAME_RE = re.compile(
    r"^remtairytextmanager(?:_(?:ch|kr|ru|sp))?\.js$",
    re.IGNORECASE,
)
_DECL_START_RE = re.compile(
    r"(?m)^[ \t]*(?:const|let|var)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=[ \t]*"
)
_TRANSLATABLE_WORD_RE = re.compile(
    r"[A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\u0400-\u04ff]"
)
_JS_ESCAPE_RE = re.compile(
    r"\\(\r\n|\r|\n|u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)"
)
_SIMPLE_JS_ESCAPES: dict[str, str] = {
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "b": "\b",
    "f": "\f",
    "v": "\v",
    "0": "\0",
    "\\": "\\",
    '"': '"',
    "'": "'",
    "/": "/",
}


def remtairy_text_manager_filename(lang_code: str) -> str:
    """Return the `RemtairyTextManager*.js` filename owning *lang_code*."""
    return _REMTAIRY_TM_FILE_BY_LANG.get((lang_code or "").upper(), "RemtairyTextManager.js")


def is_remtairy_text_manager_file(file_path: str) -> bool:
    """Return True only for `RemtairyTextManager*.js` files inside a `plugins` directory."""
    if not file_path:
        return False
    parent_name = os.path.basename(os.path.dirname(os.path.abspath(file_path))).lower()
    if parent_name != "plugins":
        return False
    return bool(_REMTAIRY_TM_FILENAME_RE.match(os.path.basename(file_path)))


def _decode_js_string_literal(raw_body: str) -> str:
    """Decode JavaScript string escape sequences into runtime string characters."""
    if "\\" not in raw_body:
        return raw_body

    def _replace(match: re.Match[str]) -> str:
        esc = match.group(1)
        if esc in ("\r\n", "\r", "\n"):
            return ""
        if esc in _SIMPLE_JS_ESCAPES:
            return _SIMPLE_JS_ESCAPES[esc]
        if esc.startswith("u{") and esc.endswith("}"):
            try:
                return chr(int(esc[2:-1], 16))
            except ValueError:
                return match.group(0)
        if esc.startswith(("u", "x")) and len(esc) > 1:
            try:
                return chr(int(esc[1:], 16))
            except ValueError:
                return match.group(0)
        return esc

    return _JS_ESCAPE_RE.sub(_replace, raw_body)


def _skip_ws_and_comments(source: str, pos: int, *, stop_at_newline: bool = False) -> int:
    """Advance *pos* past whitespace and JS comments."""
    n = len(source)
    while pos < n:
        ch = source[pos]
        if stop_at_newline and ch in ("\r", "\n"):
            break
        if ch in " \t\r\n\f\v":
            pos += 1
        elif source.startswith("//", pos):
            nl = source.find("\n", pos + 2)
            pos = n if nl < 0 else (nl if stop_at_newline else nl + 1)
        elif source.startswith("/*", pos):
            end_c = source.find("*/", pos + 2)
            pos = n if end_c < 0 else end_c + 2
        else:
            break
    return pos


def _read_quoted_literal(source: str, start: int) -> tuple[str | None, int]:
    """Read one single- or double-quoted JS string literal starting at *start*."""
    n = len(source)
    if start >= n or source[start] not in ('"', "'"):
        return None, start
    quote = source[start]
    idx = start + 1
    while idx < n:
        ch = source[idx]
        if ch == "\\":
            idx += 2
            continue
        if ch == quote:
            return _decode_js_string_literal(source[start + 1 : idx]), idx + 1
        if ch in ("\r", "\n"):
            return None, start
        idx += 1
    return None, start


def _read_string_expr(source: str, pos: int) -> tuple[str | None, int]:
    """Read a JS string literal or `+`-joined string literal expression."""
    first, cursor = _read_quoted_literal(source, pos)
    if first is None:
        return None, pos
    parts = [first]
    while True:
        probe = _skip_ws_and_comments(source, cursor, stop_at_newline=False)
        if probe < len(source) and source[probe] == "+":
            rhs_start = _skip_ws_and_comments(source, probe + 1, stop_at_newline=False)
            nxt, nxt_end = _read_quoted_literal(source, rhs_start)
            if nxt is not None:
                parts.append(nxt)
                cursor = nxt_end
                continue
        break
    return "".join(parts), cursor


def _find_matching_delimiter(source: str, open_pos: int, open_ch: str, close_ch: str) -> int:
    """Find the matching closing bracket/paren index while ignoring strings and comments."""
    n = len(source)
    depth = 0
    idx = open_pos
    while idx < n:
        ch = source[idx]
        if ch in ('"', "'"):
            _val, end_pos = _read_quoted_literal(source, idx)
            idx = end_pos if end_pos > idx else idx + 1
            continue
        if source.startswith("//", idx):
            nl = source.find("\n", idx + 2)
            idx = n if nl < 0 else nl + 1
            continue
        if source.startswith("/*", idx):
            end_c = source.find("*/", idx + 2)
            idx = n if end_c < 0 else end_c + 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return idx
        idx += 1
    return -1


def _iter_js_string_literals(array_body: str) -> list[str]:
    """Extract all top-level string literals inside a JS `[...]` initializer."""
    items: list[str] = []
    idx = 0
    n = len(array_body)
    while idx < n:
        idx = _skip_ws_and_comments(array_body, idx)
        if idx >= n:
            break
        if array_body[idx] in ('"', "'"):
            text, end_pos = _read_string_expr(array_body, idx)
            if text is not None:
                items.append(text)
                idx = end_pos
                continue
        idx += 1
    return items


def _has_translatable_prose(text: str) -> bool:
    """Return True when *text* contains non-code alphanumeric or CJK/Cyrillic prose."""
    for seg in segment_text(text):
        if seg.type == SegmentType.TEXT and _TRANSLATABLE_WORD_RE.search(seg.content):
            return True
    return False


class RemtairyTextManagerUiParser(BaseParser):
    """Extract active-language UI constants from `RemtairyTextManager*.js` for patch mode."""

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

    def _matches_active_language_var(self, var_name: str, active_lang: str) -> bool:
        """Return True when *var_name* belongs to *active_lang* and is not metadata."""
        if not var_name.endswith(active_lang):
            return False
        return not var_name.startswith("RemLanguage")

    def _should_keep_ui_text(self, text: str) -> bool:
        """Keep genuine UI strings while rejecting paths, assets, and pure control codes."""
        if not isinstance(text, str) or not text.strip():
            return False
        if self.contains_only_control_codes(text) or not _has_translatable_prose(text):
            return False
        if self.blacklist_patterns and any(p.search(text) for p in self.blacklist_patterns):
            return False
        return self.is_safe_to_translate(text, is_dialogue=True)

    def _extract_array_elements(self, content: str, rhs_pos: int, active_lang: str) -> list[str]:
        """Extract string elements from `[...]` or RU `makeRussianName([...])` initializers."""
        if rhs_pos >= len(content):
            return []
        if content[rhs_pos] == "[":
            close_pos = _find_matching_delimiter(content, rhs_pos, "[", "]")
            if close_pos > rhs_pos:
                return _iter_js_string_literals(content[rhs_pos + 1 : close_pos])
            return []
        if active_lang == "RU" and content.startswith("makeRussianName(", rhs_pos):
            paren_pos = rhs_pos + len("makeRussianName")
            close_paren = _find_matching_delimiter(content, paren_pos, "(", ")")
            if close_paren > paren_pos:
                inner = _skip_ws_and_comments(content, paren_pos + 1)
                if inner < close_paren and content[inner] == "[":
                    close_br = _find_matching_delimiter(content, inner, "[", "]")
                    if inner < close_br < close_paren:
                        return _iter_js_string_literals(content[inner + 1 : close_br])
        return []

    def extract_text(self, file_path: str) -> list[tuple[str, str, str]]:
        """Extract active-language UI constants and arrays from `RemtairyTextManager*.js`."""
        self.last_apply_error = None
        if not is_remtairy_text_manager_file(file_path):
            return []

        content, _enc = read_text_file(file_path)
        if not content:
            return []

        active_lang = (
            self.active_language.upper()
            if self.active_language
            else resolve_remtairy_language(self.source_lang, None)
        )
        extracted: list[tuple[str, str, str]] = []

        for match in _DECL_START_RE.finditer(content):
            var_name = match.group(1)
            if not self._matches_active_language_var(var_name, active_lang):
                continue

            rhs_pos = _skip_ws_and_comments(content, match.end(), stop_at_newline=True)
            if rhs_pos >= len(content):
                continue

            if content[rhs_pos] in ('"', "'"):
                value, _end = _read_string_expr(content, rhs_pos)
                if value is not None and self._should_keep_ui_text(value):
                    extracted.append((f"const.{var_name}", value, "system"))
                continue

            for idx, item in enumerate(self._extract_array_elements(content, rhs_pos, active_lang)):
                if self._should_keep_ui_text(item):
                    extracted.append((f"const.{var_name}.{idx}", item, "system"))

        return extracted

    def apply_translation(self, file_path: str, translations: dict[str, str]) -> Any:
        """Refuse direct `.js` writes; translations are routed via runtime `ui_strings.json`."""
        _ = file_path, translations
        self.last_apply_error = (
            "Direct write disabled for RemtairyTextManager JS "
            "(runtime patch ui_strings.json only)"
        )
        return None
