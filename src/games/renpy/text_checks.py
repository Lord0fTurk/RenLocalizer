# -*- coding: utf-8 -*-
"""Is a translated line still valid Ren'Py? Tags, variables and formats."""
from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from src.games.renpy.tag_structure import introduces_replacement_char
from src.games.renpy.patterns import (
    HOTKEY_SOURCE_RE,
    OUTER_COLOR_WRAPPER_RE,
    PLACEHOLDER_BRACKET_RE,
    RENPY_TAG_RE,
    SAFE_COLOR_HEX_RE,
)
from src.pipeline.constants import HTML_LEAK_RE, PLACEHOLDER_REMNANT_RE, PRINTF_SPEC_RE, SEPARATOR_REMNANTS


def extract_validation_placeholders(text: str, source_text: str = '') -> List[str]:
    placeholders = PLACEHOLDER_BRACKET_RE.findall(text or '')
    hotkey_match = HOTKEY_SOURCE_RE.match((source_text or '').strip())
    if hotkey_match and placeholders:
        hotkey_suffix = f"[{hotkey_match.group('hotkey').upper()}]"
        stripped_text = (text or '').strip()
        if stripped_text.endswith(hotkey_suffix):
            for idx in range(len(placeholders) - 1, -1, -1):
                if placeholders[idx].upper() == hotkey_suffix:
                    placeholders.pop(idx)
                    break
    return sorted(re.sub(r'\s+', '', ph) for ph in placeholders)


def validate_placeholders(original: str, translated: str) -> bool:
    """
    Çeviri sonrası değişkenlerin doğruluğunu kontrol eder.
    v2.7.2: Fuzzy matching - boşluklu versiyonları da kabul et.
    """
    orig_vars = PLACEHOLDER_BRACKET_RE.findall(original)
    for var in orig_vars:
        if var not in translated:
            var_content = var[1:-1]
            var_normalized = re.sub(r'\s+', '', var_content)
            found = False
            for trans_var in PLACEHOLDER_BRACKET_RE.findall(translated):
                trans_content = trans_var[1:-1]
                trans_normalized = re.sub(r'\s+', '', trans_content)
                if var_normalized == trans_normalized:
                    found = True
                    break
            if not found:
                return False
    return True


# ── Text tag order ─────────────────────────────────────────────────────
# '{{' is an escaped brace, not a tag (Ren'Py textsupport.tokenize).
_TAG_TOKEN_RE = re.compile(r"\{\{|\{([^{}]*)\}")


def _tag_events(text: str) -> List[Tuple[int, int, str, bool]]:
    """(start, end, name, is_close) for every Ren'Py text tag in *text*."""
    events = []
    for match in _TAG_TOKEN_RE.finditer(text or ''):
        body = match.group(1)
        if body is None:
            continue
        body = body.strip()
        if not body or body.startswith('#'):
            continue
        is_close = body.startswith('/')
        name = (body[1:] if is_close else body).partition('=')[0].partition(':')[0].strip()
        if name:
            events.append((match.start(), match.end(), name, is_close))
    return events


def _paired_tag_names(original: str) -> set:
    """Tags that the source closes, i.e. the ones Ren'Py keeps on its style stack."""
    return {name for _, _, name, is_close in _tag_events(original) if is_close}


def renpy_tag_order_problem(text: str, paired: Optional[set] = None) -> Optional[str]:
    """Ren'Py's own rule (renpy.text.extras.check_text_tags) for *text*.

    Returns 'unopened' for a close tag with nothing open, which Ren'Py
    raises on when it shows the line ("closes a text tag that isn't
    open"), 'misnested' for a close tag that does not close the most
    recently opened one, or None.
    """
    if paired is None:
        paired = _paired_tag_names(text)
    stack: List[str] = []
    for _, _, name, is_close in _tag_events(text):
        if name not in paired:
            continue
        if not is_close:
            stack.append(name)
        elif not stack:
            return 'unopened'
        elif stack[-1] != name:
            return 'misnested'
        else:
            stack.pop()
    return None


def _tag_order_breaks(original: str, translated: str) -> bool:
    """True when *translated* has a tag-order error that *original* does not."""
    paired = _paired_tag_names(original)
    if not paired:
        return False
    source_problem = renpy_tag_order_problem(original, paired)
    problem = renpy_tag_order_problem(translated, paired)
    if problem is None:
        return False
    # A sloppy source may be misnested on its own; never accept a line
    # that makes Ren'Py raise when the source does not.
    return source_problem is None or (problem == 'unopened' and source_problem != 'unopened')


def repair_renpy_tag_order(original: str, translated: str) -> str:
    """Put text tags an engine swapped back into an order Ren'Py accepts.

    When word order changes, engines can move a tag pair around the words:
    "what we're {i}supposed{/i} to be doing" came back as
    "... gereken {/i} şeyi{i}yapıyoruz". A close tag that comes before
    its opener is swapped with that opener, so the pair wraps the words
    the engine put between them, and spacing around the moved tags follows
    the source. Anything else, or a result that is still wrong, returns
    *translated* unchanged for the output guard to reject.
    """
    if not translated or '{' not in translated or '⟦' in original or '⟦' in translated:
        return translated
    if sorted(RENPY_TAG_RE.findall(original)) != sorted(RENPY_TAG_RE.findall(translated)):
        return translated
    if not _tag_order_breaks(original, translated):
        return translated
    paired = _paired_tag_names(original)

    parts: List[List[Any]] = []   # [text, tag name or None, is_close]
    pos = 0
    for start, end, name, is_close in _tag_events(translated):
        if start > pos:
            parts.append([translated[pos:start], None, False])
        parts.append([translated[start:end], name, is_close])
        pos = end
    if pos < len(translated):
        parts.append([translated[pos:], None, False])
    tags = [i for i, part in enumerate(parts) if part[1] in paired]

    moved = set()
    for _ in range(len(tags)):
        stack: List[int] = []
        bad = None
        for i in tags:
            if not parts[i][2]:
                stack.append(i)
            elif stack and parts[stack[-1]][1] == parts[i][1]:
                stack.pop()
            else:
                bad = i
                break
        if bad is None:
            break
        if stack:
            return translated  # misnested, not a swapped pair
        opener = next((j for j in tags if j > bad and not parts[j][2] and parts[j][1] == parts[bad][1]), None)
        if opener is None:
            return translated
        parts[bad][0], parts[opener][0] = parts[opener][0], parts[bad][0]
        parts[bad][2], parts[opener][2] = False, True
        moved.update((bad, opener))

    def text_at(i):
        return parts[i] if 0 <= i < len(parts) and parts[i][1] is None else None

    for i in sorted(moved):
        tag = parts[i][0]
        before, after = text_at(i - 1), text_at(i + 1)
        if not parts[i][2]:
            # "{i} word" -> " {i}word"; keep a space before the tag if the source has one
            if after is not None and after[0][:1].isspace():
                after[0] = after[0].lstrip()
                if before is not None and not before[0][-1:].isspace():
                    before[0] += ' '
            elif before is not None and before[0][-1:].isalnum() and (' ' + tag) in original:
                before[0] += ' '
        else:
            # "word {/i}" -> "word{/i} "; keep a space after the tag if the source has one
            if before is not None and before[0][-1:].isspace():
                before[0] = before[0].rstrip()
                if after is not None and not after[0][:1].isspace():
                    after[0] = ' ' + after[0]
            elif after is not None and after[0][:1].isalnum() and (tag + ' ') in original:
                after[0] = ' ' + after[0]

    repaired = ''.join(part[0] for part in parts)
    if _tag_order_breaks(original, repaired):
        return translated
    return repaired


def _opens_more_brackets(original: str, translated: str) -> bool:
    """A "[" the original does not have starts a variable, whatever follows it:
    "[Note: he agreed]" or a lone "[" stops the game when the line is shown."""
    allowed = original.count('[')
    hotkey = HOTKEY_SOURCE_RE.match(original.strip())
    if hotkey and translated.strip().upper().endswith(f"[{hotkey.group('hotkey').upper()}]"):
        allowed += 1
    return translated.count('[') > allowed


def classify_translation_corruption(original: str, translated: str) -> Optional[str]:
    orig = (original or '').strip()
    trans = (translated or '').strip()
    if not orig or not trans:
        return None
    if any(remnant in trans for remnant in SEPARATOR_REMNANTS):
        return 'separator_remnant'
    if '\u27e6' in trans or '\u27e7' in trans or PLACEHOLDER_REMNANT_RE.search(trans) or '<ph id=' in trans or '</ph>' in trans:
        return 'placeholder_remnant'
    if HTML_LEAK_RE.search(trans):
        return 'html_leakage'
    if introduces_replacement_char(orig, trans):
        return 'replacement_char'
    if len(trans) > max(len(orig) * 4, len(orig) + 80):
        return 'length_inflation'
    # "[[" is an escaped "[" ("[[SHOUTING]" shows as "[SHOUTING]"): the word is
    # text to translate, not a variable. The escape itself must survive.
    if orig.count('[[') != trans.count('[['):
        return 'placeholder_set_mismatch'
    orig_vars, trans_vars = orig.replace('[[', ''), trans.replace('[[', '')
    if not validate_placeholders(original=orig_vars, translated=trans_vars):
        return 'placeholder_set_mismatch'
    if extract_validation_placeholders(orig_vars) != extract_validation_placeholders(trans_vars, source_text=orig_vars):
        return 'placeholder_set_mismatch'
    if _opens_more_brackets(orig_vars, trans_vars):
        return 'placeholder_set_mismatch'
    if '\u27e6' not in orig and '\u27e7' not in orig:
        if sorted(RENPY_TAG_RE.findall(orig)) != sorted(RENPY_TAG_RE.findall(trans)):
            return 'renpy_tag_set_mismatch'
        # Same tags in an order Ren'Py rejects: "{/i} word{i}" makes the game
        # raise "closes a text tag that isn't open" when the line is shown.
        if _tag_order_breaks(orig, trans):
            return 'renpy_tag_order_mismatch'
        # v2.8.13: printf-style format specifiers must survive translation
        # intact — a dropped or mutated %-specifier breaks the game's
        # string formatting at runtime ("%d items" → TypeError). The same
        # token-absence guard as the tag check above applies: when the
        # original still carries ⟦…⟧ tokens its specifier count is
        # distorted by the protect step, so comparison is skipped.
        if sorted(PRINTF_SPEC_RE.findall(orig)) != sorted(PRINTF_SPEC_RE.findall(trans)):
            return 'printf_set_mismatch'
    return None


def normalize_outer_color_wrapper(original: str, translated: str) -> str:
    """
    Pure helper: unwrap exactly one balanced outer
    ``{color=#rgb|#rgba|#rrggbb|#rrggbbaa}...{/color}`` pair.

    Returns the inner text only when every strict boundary holds;
    otherwise returns ``translated`` unchanged. Never mutates inputs,
    never logs, never touches global state, and never weakens
    ``classify_translation_corruption()`` — the unwrapped value must
    pass the same full integrity battery as any other translation.

    Boundaries (all must hold):
      1. ``original`` contains zero Ren'Py tags (``RENPY_TAG_RE``),
         including disambiguation ``{#...}`` tags.
      2. ``translated`` is exactly one wrapper: anchored at both ends,
         no leading/trailing text, strict lowercase tag name, and a
         literal safe hex argument (``SAFE_COLOR_HEX_RE``) — no named
         colors, ``gui.*`` references, expressions, or whitespace.
      3. Inner text is non-empty and contains no tags at all
         (no nesting, no stray closers).
      4. The unwrapped value passes ``classify_translation_corruption``
         (separator/placeholder remnants, HTML leakage, length,
         placeholder set, tag set, printf specifiers).
    """
    orig = (original or '').strip()
    trans = translated or ''
    if RENPY_TAG_RE.search(orig):
        return translated
    match = OUTER_COLOR_WRAPPER_RE.match(trans)
    if match is None or not SAFE_COLOR_HEX_RE.fullmatch(match.group('hex')):
        return translated
    inner = match.group('inner')
    if not inner.strip() or RENPY_TAG_RE.search(inner):
        return translated
    if classify_translation_corruption(orig, inner) is not None:
        return translated
    return inner
