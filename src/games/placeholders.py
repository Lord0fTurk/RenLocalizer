# -*- coding: utf-8 -*-
"""How game code is hidden from AI models (XML) and web translators (HTML), the same for every engine."""
from __future__ import annotations

import re
from typing import Dict, Tuple

_SELF_CLOSING = re.compile(r'<ph\b[^>]*?\bid\s*=\s*["\']?([A-Za-z0-9_]+)["\']?\s*/>', re.IGNORECASE)
# The innermost element first: the content holds no other '<ph'. Repeated passes unwrap nested ones.
_ELEMENT = re.compile(
    r'<ph\b[^>]*\bid\s*=\s*["\']?([A-Za-z0-9_]+)["\']?[^>]*>((?:(?!<ph\b).)*?)</\s*ph\s*>', re.IGNORECASE | re.DOTALL)
# The AI prompts show __PH_0__-style examples. A model that answers in that
# style must not cost the line its translation.
_ASCII = re.compile(r'__PH_([A-Za-z0-9]+)__')
_SPAN = re.compile(
    r'<span\b(?=[^>]*(?:notranslate|translate\s*=\s*["\']?no))[^>]*>(.*?)</\s*span\s*>', re.IGNORECASE | re.DOTALL)

_STRAY_SPAN = re.compile(r'<span\b[^>]*(?:notranslate|translate\s*=\s*["\']?no)[^>]*>|</\s*span\s*>', re.IGNORECASE)


def wrap_xml(text: str, code: re.Pattern[str]) -> Tuple[str, Dict[str, str]]:
    """Every match of *code* as ``<ph id="N">code</ph>``: the model sees it, but leaves it alone."""
    found: Dict[str, str] = {}

    def wrap(match: re.Match[str]) -> str:
        key = str(len(found))
        found[key] = match.group(0)
        return f'<ph id="{key}">{match.group(0)}</ph>'

    return code.sub(wrap, text), found


def unwrap_xml(text: str, placeholders: Dict[str, str]) -> str:
    """The original code in place of the elements, whatever the model wrote inside them."""
    if not text or not placeholders:
        return text

    def original(match: re.Match[str]) -> str:
        return placeholders.get(match.group(1), match.group(0))    # unknown id: stays, and is reported later

    text = _SELF_CLOSING.sub(original, text)
    for _ in range(5):
        unwrapped = _ELEMENT.sub(original, text)
        if unwrapped == text:
            break
        text = unwrapped
    return _ASCII.sub(original, text)


def wrap_html(text: str, code: re.Pattern[str]) -> str:
    return code.sub(lambda match: f'<span translate="no" class="notranslate">{match.group(0)}</span>', text)


def unwrap_html(text: str) -> str:
    text = _SPAN.sub(r"\1", text)
    text = _STRAY_SPAN.sub("", text)
    for entity, char in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"), ("&amp;", "&")):
        text = text.replace(entity, char)
    return text
