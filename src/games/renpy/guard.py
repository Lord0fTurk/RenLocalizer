# -*- coding: utf-8 -*-
"""Ren'Py's text guard: {tags}, [variables], %(format)s and escapes."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from src.games.guard import Mode, SplitPlan
from src.games.renpy import syntax_guard, text_checks

_TAG_NAMES = "i|b|u|s|plain|fast|nw|p|w|cps|color|font|size|alpha|outlinecolor|k|rb|rt"
# DeepL adds spaces inside tags: "{ /i }", "{ color = #fff }", "[ name ]".
# The closing form comes first so its slash is not lost.
_SPACED_CODE = tuple((re.compile(pattern, re.IGNORECASE), replacement) for pattern, replacement in (
    (rf"\{{\s*/\s*({_TAG_NAMES})\s*\}}", lambda m: "{/" + m.group(1).strip() + "}"),
    (rf"\{{\s*({_TAG_NAMES})\s*\}}", lambda m: "{" + m.group(1).strip() + "}"),
    (r"\{\s*(color|size|font|alpha|outlinecolor|cps|k)\s*=\s*([^}]+?)\s*\}",
     lambda m: "{" + m.group(1).strip() + "=" + m.group(2).strip() + "}"),
    (r"\[\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\]", lambda m: "[" + m.group(1).strip() + "]"),
))


class RenPyGuard:
    prompt_context = "a Ren'Py visual novel"
    token_marker = "RLPH"

    def protect(self, text: str, mode: Mode = "token") -> Tuple[str, Dict[str, str]]:
        if mode == "xml":
            return syntax_guard.protect_renpy_syntax_xml(text)
        if mode == "html":
            return syntax_guard.protect_renpy_syntax_html(text), {}
        return syntax_guard.protect_renpy_syntax(text)

    def restore(self, text: str, placeholders: Dict[str, str], mode: Mode = "token") -> str:
        if mode == "xml":
            return syntax_guard.restore_renpy_syntax_xml(text, placeholders)
        if mode == "html":
            return syntax_guard.restore_renpy_syntax_html(text)
        return syntax_guard.restore_renpy_syntax(text, placeholders)

    def missing(self, text: str, placeholders: Dict[str, str]) -> List[str]:
        return syntax_guard.validate_translation_integrity(text, placeholders)

    def inject(self, translated: str, protected: str, placeholders: Dict[str, str], missing: List[str]) -> str:
        return syntax_guard.inject_missing_placeholders(translated, protected, placeholders, missing)

    def tidy(self, text: str) -> str:
        for pattern, replacement in _SPACED_CODE:
            text = pattern.sub(replacement, text)
        return text

    def problem(self, original: str, translated: str) -> Optional[str]:
        return text_checks.classify_translation_corruption(original, translated)

    def repair(self, original: str, translated: str) -> str:
        return text_checks.repair_renpy_tag_order(original, translated)

    def normalize(self, original: str, translated: str) -> str:
        return text_checks.normalize_outer_color_wrapper(original, translated)

    def split(self, text: str) -> Optional[SplitPlan]:
        """<a|b> groups inside a line, or a line that is itself a|b."""
        grouped = syntax_guard.split_angle_pipe_groups(text)
        if grouped is not None:
            template, groups = grouped

            def join_groups(parts: List[str]) -> Optional[str]:
                rest = iter(parts[1:])
                return syntax_guard.rejoin_angle_pipe_groups(parts[0], [[next(rest) for _ in group] for group in groups])

            return SplitPlan([template, *(part.strip() for group in groups for part in group)],
                             join_groups, "MultiGroup", first_text=1)
        delimited = syntax_guard.split_delimited_text(text)
        if delimited is None:
            return None
        parts, delimiter, prefix, suffix = delimited
        return SplitPlan(
            [part.strip() for part in parts],
            lambda done: syntax_guard.rejoin_delimited_text(done, delimiter, prefix, suffix, original_text=text),
            "Delimiter",
        )


RENPY_GUARD = RenPyGuard()
