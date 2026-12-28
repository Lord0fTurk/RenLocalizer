# -*- coding: utf-8 -*-
"""Patterns of Ren'Py scripts, translation files and visible texts."""
from __future__ import annotations

import re

HOTKEY_SOURCE_RE = re.compile(r"^(?P<label>.+?)\s*/\s*(?P<hotkey>[A-Za-z])$")
HOTKEY_VISIBLE_RE = re.compile(r"^(?P<label>.+?)\s*\[(?P<hotkey>[A-Za-z])\]$")
ANGLE_WRAPPED_SINGLE_RE = re.compile(r"^<(?P<label>[^<>|]+)>$")
VISIBLE_TEXT_APOSTROPHES = ("'", "\u2019", "\u2018", "\u02bc")
VISIBLE_TEXT_DASHES = (" - ", " \u2013 ", " \u2014 ")
VISIBLE_TEXT_SENTENCE_RE = re.compile(r"[^.!?\u2026]+(?:[.!?\u2026]+|$)")
VISIBLE_TEXT_BRIDGE_PREFIXES = ("And", "But", "So", "Or", "Then")
# Shared with the parser/formatter: a bracketed phrase with spaces is display
# text, not a placeholder (see syntax_guard.INTERPOLATION_RE).
PLACEHOLDER_BRACKET_RE = re.compile(r"\[[^\[\]\s]+\]")
RENPY_TAG_RE = re.compile(r"\{/?[^}]+\}")
# v2.8.17: strict grammar for the pure outer color-wrapper normalizer.
# Only a literal safe hex argument is accepted — Ren'Py's four color
# literal forms #rgb, #rgba, #rrggbb, #rrggbbaa. Anything else (named
# colors, gui.* references, expressions, whitespace) fails validation
# and the wrapped value is left untouched. Longest-first alternation so
# an 8-digit literal is never clipped into a shorter partial match.
SAFE_COLOR_HEX_RE = re.compile(
    r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})"
)
OUTER_COLOR_WRAPPER_RE = re.compile(
    r"^\{color=(?P<hex>#[0-9a-fA-F]{3,8})\}(?P<inner>.*)\{/color\}$",
    re.DOTALL,
)
TRANSLATION_ID_KEY_RE = re.compile(r"^id_[0-9a-f]{16,}$")
QUOTED_LITERAL_RE = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\\\']|\\.)*\'')
DEEP_SCAN_VAR_ONLY_RE = re.compile(r"^\[[a-zA-Z_]\w*\]$")
DEEP_SCAN_MARKUP_STRIP_RE = re.compile(r"\{[^}]*\}|\[[^\]]*\]")
LATIN_EXTENDED_CHAR_RE = re.compile(r"[a-zA-Z\u00C0-\u024F]")
STRING_PAIR_BLOCK_RE = re.compile(r'^\s*old\s+"(?P<old>.*?)"\s*\n\s*new\s+"(?P<new>.*?)"\s*$', re.MULTILINE | re.DOTALL)
DIALOGUE_PAIR_BLOCK_RE = re.compile(r'^\s*#\s*(?:\w+\s+)?"(?P<old>.*?)"\s*\n\s*(?:\w+\s+)?"(?P<new>.*?)"\s*$', re.MULTILINE | re.DOTALL)
IMAGE_ONLY_BLOCK_RE = re.compile(r'^\s*(?P<kind>imagebutton|hotspot)\b')
TEXTUAL_UI_HINT_RE = re.compile(
    r'\b(?:tooltip|alt)\b|^\s*(?:text|textbutton|label|caption)\b|\bText\s*\('
)
HELPER_PROPERTY_RE = re.compile(
    r'^\s*(?:idle|hover|selected|selected_idle|selected_hover|background|foreground|add)\b'
)
DYNAMIC_UI_LINE_RE = re.compile(
    r'^\s*(?:text|tooltip|label|caption)\b.*(?:\.format\(|\bf["\'])|\bText\s*\(\s*(?:[fF]["\']|.*\.format\()'
)
COVERAGE_WARNING_UI_KEYS = {
    'image_only_ui': 'coverage_warning_image_only_ui',
    'compiled_only_scripts': 'coverage_warning_compiled_only',
    'dynamic_ui_runtime': 'coverage_warning_dynamic_ui',
    'interpolated_define_values': 'coverage_warning_interpolated_values',
}
COVERAGE_AUDIT_EXCLUDE_DIRS = {
    'tl',
    'cache',
    'saves',
    'renpy',
    'python-packages',
    'lib',
    '__pycache__',
}
