# -*- coding: utf-8 -*-
"""What the game shows: beside the original, or in the order it can draw right-to-left text."""
from __future__ import annotations

from typing import Dict

from src.fonts.rtl_shaper import RtlShaper, is_rtl_language
from src.games.unity.guard import PROTECT_RE, tag_role

DEFAULT_TEMPLATE = "{target}\n({source})"
SHAPER = RtlShaper(PROTECT_RE, tag_role)


def make_bilingual(source: str, translation: str, template: str = DEFAULT_TEMPLATE) -> str:
    """Translation and original together; very short texts (buttons) stay single."""
    if len(source.strip()) <= 2 or not translation.strip() or source.strip() == translation.strip():
        return translation
    try:
        return template.format(target=translation, source=source)
    except (IndexError, KeyError, ValueError):
        return DEFAULT_TEMPLATE.format(target=translation, source=source)


def for_display(translations: Dict[str, str], language: str, shape: bool, bilingual: bool,
                template: str = DEFAULT_TEMPLATE) -> Dict[str, str]:
    """The cache and the editor keep reading order; only the files of the game are changed."""
    if bilingual:
        template = template.replace("\\n", "\n")
        translations = {source: make_bilingual(source, text, template) for source, text in translations.items()}
    if shape and is_rtl_language(language):
        translations = {source: SHAPER.shape(text) for source, text in translations.items()}
    return translations
