# -*- coding: utf-8 -*-
"""Right-to-left text for engines that draw letters as they come.

Some engines (Unity's text renderers, Godot 3) neither join Arabic letters nor
reorder bidirectional text: they draw the characters left to right with
isolated letter forms. Their translation is therefore stored in *visual*
order: every run of text is turned into Arabic presentation forms and
reordered with the Unicode bidi algorithm.

Tags and variables must survive untouched, and a plain reversal would put
``</b>`` before ``<b>``. Lines are split into code and text, the order of the
pieces is reversed, and paired tags swap places so every opening tag still
comes before its closing tag.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

# Right-to-left scripts in the language catalog ('ku' is Kurmanji, written in Latin script).
RTL_LANGUAGES = frozenset({"ar", "fa", "he", "ur", "ps", "ckb", "sd", "ug", "yi", "dv"})

_RTL_CHAR_RE = re.compile("[֐-ࣿיִ-﷿ﹰ-﻿]")
_LINE_BREAK_RE = re.compile(r"(\r\n|\n|\\n)")


@dataclass
class _Segment:
    """One run of a line: a protected token or a span of plain text."""

    text: str
    is_token: bool


def is_rtl_language(code: str) -> bool:
    """True for right-to-left target languages ('ar', 'fa', 'he', 'ur', ...)."""
    return re.split(r"[-_]", code.strip().lower(), maxsplit=1)[0] in RTL_LANGUAGES


def contains_rtl(text: str) -> bool:
    """True when text has Hebrew/Arabic-script characters."""
    return bool(_RTL_CHAR_RE.search(text))


# About the width of a dialogue box; longer lines are usually wrapped by the game.
WRAPPING_LINE_CHARS = 60


class RtlShaper:
    """*code* matches what must not be reordered; *tag_role* tells opening from closing tags."""

    def __init__(self, code: re.Pattern[str], tag_role: Callable[[str], tuple[str, str] | None]) -> None:
        self.code, self.tag_role = code, tag_role

    def shape(self, text: str) -> str:
        """Every line of *text* in visual order; line breaks (real or written) stay in place."""
        if not contains_rtl(text):
            return text
        return "".join(part if _LINE_BREAK_RE.fullmatch(part) else self._line(part) for part in _LINE_BREAK_RE.split(text))

    def has_wrapping_line(self, text: str) -> bool:
        """A right-to-left line so long that the game will probably wrap it."""
        return any(len(self.code.sub("", line)) > WRAPPING_LINE_CHARS
                   for line in _LINE_BREAK_RE.split(text) if contains_rtl(line))

    def _line(self, line: str) -> str:
        if not contains_rtl(line):
            return line
        segments = self._segments(line)
        for first, second in self._pairs(segments):
            segments[first], segments[second] = segments[second], segments[first]
        return "".join(part.text if part.is_token else _shape_run(part.text) for part in reversed(segments))

    def _segments(self, line: str) -> list[_Segment]:
        segments, cursor = [], 0
        for match in self.code.finditer(line):
            if match.start() > cursor:
                segments.append(_Segment(line[cursor:match.start()], False))
            segments.append(_Segment(match.group(0), True))
            cursor = match.end()
        if cursor < len(line):
            segments.append(_Segment(line[cursor:], False))
        return segments

    def _pairs(self, segments: list[_Segment]) -> list[tuple[int, int]]:
        """Opening and closing tags that belong together; others stay where they are."""
        pairs: list[tuple[int, int]] = []
        stack: list[tuple[int, str]] = []
        for index, segment in enumerate(segments):
            role = self.tag_role(segment.text) if segment.is_token else None
            if role is None:
                continue
            kind, name = role
            if kind == "open":
                stack.append((index, name))
                continue
            for depth in range(len(stack) - 1, -1, -1):
                if stack[depth][1] == name:
                    pairs.append((stack[depth][0], index))
                    del stack[depth:]
                    break
        return pairs


def _shape_run(text: str) -> str:
    """Join the letters of one plain run and put it in visual order."""
    import arabic_reshaper
    from bidi import get_display

    return str(get_display(arabic_reshaper.reshape(text), base_dir="R"))
