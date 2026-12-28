# -*- coding: utf-8 -*-
"""Source language of scripts that identify (nearly) one language, decided by counting lines.

Kana means Japanese, Hangul means Korean and Han ideographs mean Chinese unless kana lines make up
a real share of the game (many Chinese games also ship a Japanese language file). A statistical model
needs whitespace-separated words to work well, so these scripts are not left to it.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

_MIN_PROSE_LETTERS = 12
_MIN_PROSE_WORDS = 3

MIN_SCRIPT_LINES = 8
MIN_SCRIPT_SHARE = 0.30
MIN_LINE_LETTERS = 2
_LINE_SCRIPT_SHARE = 0.30
# Kanji-only lines count as Japanese when at least this share of all CJK lines has kana.
_JAPANESE_SHARE_OF_CJK = 0.40
# A Chinese line may quote a kana word; in Japanese at least about every tenth CJK letter is kana.
_KANA_SHARE_OF_LINE = 0.10

CHINESE = "zh-CN"
JAPANESE = "ja"

_RANGES: tuple[tuple[str, int, int], ...] = (
    ("kana", 0x3040, 0x30FF), ("kana", 0x31F0, 0x31FF),
    ("hangul", 0xAC00, 0xD7AF), ("hangul", 0x1100, 0x11FF), ("hangul", 0x3130, 0x318F),
    ("han", 0x4E00, 0x9FFF), ("han", 0x3400, 0x4DBF),
    ("thai", 0x0E00, 0x0E7F), ("hebrew", 0x0590, 0x05FF), ("greek", 0x0370, 0x03FF),
)
_SCRIPT_LANGUAGE: dict[str, str] = {
    "hangul": "ko", "han": CHINESE, "thai": "th", "hebrew": "he", "greek": "el",
}


def script_of(char: str) -> str | None:
    """Decisive script name of a character, or None for Latin, Cyrillic, Arabic, etc."""
    code = ord(char)
    return next((name for name, low, high in _RANGES if low <= code <= high), None)


def classify_line(line: str) -> str | None:
    """Language code when one decisive script dominates the line's letters."""
    letters = _letter_count(line)
    if letters < MIN_LINE_LETTERS:
        return None
    if line.isascii():
        return None
    # Letters only: the dot in "艾莉丝・梅尔" lies in the katakana block but separates Chinese names too.
    counts = Counter(s for s in map(script_of, filter(str.isalpha, line)) if s)
    cjk = counts["kana"] + counts["han"]
    if cjk / letters >= _LINE_SCRIPT_SHARE and counts["kana"] > _KANA_SHARE_OF_LINE * cjk:
        return JAPANESE
    for script, language in _SCRIPT_LANGUAGE.items():
        if counts[script] / letters >= _LINE_SCRIPT_SHARE:
            return language
    return None


def _merge_japanese(tally: Counter[str]) -> None:
    """Kanji-only lines are ambiguous; they belong to Japanese when enough lines have kana."""
    cjk = tally[JAPANESE] + tally[CHINESE]
    if tally[JAPANESE] and tally[JAPANESE] >= _JAPANESE_SHARE_OF_CJK * cjk:
        tally[JAPANESE] += tally.pop(CHINESE, 0)


def detect_by_script(lines: Sequence[str]) -> tuple[str, float] | None:
    """(language, share of lines) when a decisive script covers enough of the game.

    More sentences in a Latin (or other undecided) script than lines of the winner leave the decision
    to the statistical detector. Single words do not count: every game carries English code strings.
    """
    considered = [line for line in lines if _letter_count(line) >= MIN_LINE_LETTERS]
    if not considered:
        return None
    tally = Counter(lang for lang in map(classify_line, considered) if lang)
    _merge_japanese(tally)
    if not tally:
        return None
    language, count = tally.most_common(1)[0]
    share = count / len(considered)
    if count < MIN_SCRIPT_LINES or share < MIN_SCRIPT_SHARE:
        return None
    if sum(1 for line in considered if _is_prose(line) and classify_line(line) is None) > count:
        return None
    return language, share


def _letter_count(text: str) -> int:
    """Number of alphabetic characters (CJK ideographs count as letters)."""
    return sum(1 for char in text if char.isalpha())


def _is_prose(line: str) -> bool:
    return _letter_count(line) >= _MIN_PROSE_LETTERS and len(line.split()) >= _MIN_PROSE_WORDS
