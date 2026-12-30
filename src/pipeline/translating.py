# -*- coding: utf-8 -*-
"""
Helpers of the shared translate step (line_translator.py).
"""

import logging
import re
import time

from src.games.guard import TextGuard
from src.utils.engine_registry import is_llm_engine
from typing import Optional, Tuple, Any



def get_guard_reason_text(reason: str, config) -> str:
    reason_key_map = {
        'separator_remnant': ('guard_reason_separator_remnant', 'separator markers leaked into the output'),
        'placeholder_remnant': ('guard_reason_placeholder_remnant', 'placeholder tokens leaked into the output'),
        'html_leakage': ('guard_reason_html_leakage', 'HTML markup leaked into the output'),
        'length_inflation': ('guard_reason_length_inflation', 'translated text expanded far beyond the source'),
        'placeholder_set_mismatch': ('guard_reason_placeholder_set_mismatch', 'placeholder structure changed'),
        'renpy_tag_set_mismatch': ('guard_reason_renpy_tag_set_mismatch', "Ren'Py text tags changed"),
        'renpy_tag_order_mismatch': ('guard_reason_renpy_tag_order_mismatch', "Ren'Py text tags out of order"),
        'renpy_tag_order_invalid': ('guard_reason_renpy_tag_order_invalid', "Ren'Py text tags were reordered or left unbalanced"),
        'replacement_char': ('guard_reason_replacement_char', 'the output contains unreadable characters (U+FFFD)'),
        'printf_set_mismatch': ('guard_reason_printf_set_mismatch', 'printf-style format specifiers changed'),
    }
    key, default = reason_key_map.get(reason, ('guard_reason_unknown', (reason or 'suspicious translator output').replace('_', ' ')))
    return config.get_log_text(key, default)


def restore_edge_whitespace(original: str, translated: str) -> str:
    """Give the translation the same leading and trailing whitespace as the source.

    Protecting a line for the engine strips it, so a source such as
    ``"Version [v]\\n"`` (a real trailing newline) or ``"Hello "`` came back
    without it. Ren'Py matches ``old`` text exactly and shows ``new`` as written,
    so a line break or space the author put at the edge has to survive. Text the
    engine returned with its own edge whitespace is normalised to the source's.
    """
    if not original or not translated or not original.strip():
        return translated
    lead = original[:len(original) - len(original.lstrip())]
    trail = original[len(original.rstrip()):]
    return lead + translated.strip() + trail


def sanitize_translation_for_output(
    *,
    original: str,
    translated: str,
    file_path: str,
    translation_id: str,
    diagnostic_report,
    log_emit,
    config,
    record_guard_event_fn,
    guard: TextGuard,
    line_number: int = 0,
) -> Tuple[str, Optional[str]]:
    translated = guard.repair(original, translated)
    reason = guard.problem(original, translated)
    if reason is None:
        return restore_edge_whitespace(original, translated), None

    record_guard_event_fn(
        category='blocked_as_corrupted',
        file_path=file_path,
        translation_id=translation_id,
        original_text=original,
        translated_text=translated,
        detail=reason,
        line_number=line_number,
    )
    try:
        diagnostic_report.mark_blocked(
            file_path,
            translation_id,
            'corrupt_blocked',
            original_text=original,
            translated_text=translated,
        )
    except Exception as exc:
        logging.getLogger(__name__).debug("Blocked entry could not be recorded in the diagnostic report: %s", exc)
    return original, reason


def should_retry_unchanged_core_ui(original_text: str) -> bool:
    from .constants import CORE_UI_RETRY_STRINGS
    return (original_text or '').strip() in CORE_UI_RETRY_STRINGS


def is_sentence_shaped_natural_language(text: str) -> bool:
    """
    Deterministic check: returns True if text looks like a natural-language
    sentence (e.g. 'She strokes your cock.'), warranting exactly one translation retry.
    Strictly excludes names, interjections, identifiers, code, and isolated short UI phrases.
    """
    if not text:
        return False
    raw = (text or '').strip()
    # Strip disambiguation tags if any ({#tag})
    raw = re.sub(r'\{#[^}]*\}', '', raw).strip()
    # Strip Ren'Py display tags ({color=...}, {b}, {i}, etc.)
    clean = re.sub(r'\{/?[^}]+\}', '', raw).strip()
    # Strip Ren'Py placeholders [var]
    clean = re.sub(r'\[[^\]]+\]', '', clean).strip()
    if not clean or len(clean) < 6:
        return False

    # Must not contain underscores (identifier/code) or path separators
    if '_' in clean or '/' in clean or '\\' in clean:
        return False

    # Must not look like code, format specs, or variable assignment
    if any(sig in clean for sig in ('%s', '%d', '()', '==', '!=', '+=', '-=', '->', '$')):
        return False

    has_terminal_punct = clean.endswith(('.', '!', '?', '…', '。', '！', '？', '"', "'", '”', '’'))

    # Special handling for unsegmented CJK text (Japanese / Chinese without spaces)
    if re.search(r'[\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff]', clean):
        return len(clean) >= 4 and has_terminal_punct

    words = clean.split()
    if len(words) < 2:
        return False

    # Two-word sentences must end with terminal punctuation (. ! ? …)
    if len(words) == 2:
        if not clean.endswith(('.', '!', '?', '…')):
            return False
        if not all(any(c.isalpha() for c in w) for w in words):
            return False

    # Must have a high ratio of alphabetic words
    alpha_words = [w for w in words if any(c.isalpha() for c in w)]
    if len(alpha_words) < 2 or (len(alpha_words) / len(words)) < 0.7:
        return False

    # Reject if uppercase and short (likely UI button, menu header, or acronym)
    if clean.isupper() and len(words) <= 4:
        return False

    # Must start with a capital letter, dialogue quotes, or end with sentence punctuation
    starts_capital = clean[0].isupper() or (clean[0] in ('"', "'", '“', '‘') and len(clean) > 1 and clean[1].isupper())
    if not (starts_capital or has_terminal_punct):
        return False

    # Skip if first word is a raw Ren'Py keyword (e.g. "scene bg room", "show eileen happy")
    from .constants import RENPY_KEYWORDS_TO_SKIP
    first_token = words[0].strip('"\';:,.-!?').lower()
    if first_token in RENPY_KEYWORDS_TO_SKIP and not has_terminal_punct:
        return False

    return True


# Kana, Han and Hangul letters; punctuation and the marks emoticons are built from are not listed.
_EAST_ASIAN_RE = re.compile(r'[\u3041-\u3096\u30a1-\u30fa\uff66-\uff9d\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7a3]+')


def leftover_source_script(original: str, translated: str, target_lang: str, terms=()) -> int:
    """How many Japanese, Chinese or Korean letters of the original an answer still holds.

    0 when the target language is written with them. *terms* are glossary
    translations, which stay as the user wrote them.
    """
    if str(target_lang or '').lower().split('-')[0] in ('ja', 'zh', 'ko'):
        return 0
    if not _EAST_ASIAN_RE.search(original or ''):
        return 0
    text = translated or ''
    for term in terms:
        if term:
            text = text.replace(term, '')
    # Letters that stand alone are emoticons or symbols more often than missed words.
    return sum(len(run) for run in _EAST_ASIAN_RE.findall(text) if len(run) > 1)


def has_east_asian_letters(text: str) -> bool:
    return bool(_EAST_ASIAN_RE.search(text or ''))


def proper_names(candidates, text: str) -> set:
    """The one-word candidates *text* shows to be names rather than words.

    A name appears capitalised inside a sentence and never in small letters; a
    title such as "Mayor" or "Guard" also appears as an ordinary word, and pinning
    it would break sentences like "Guard the door".
    """
    found = set()
    for name in candidates:
        if len(name) < 3 or not name.isalpha() or not name[0].isupper():
            continue
        word = re.escape(name)
        if (re.search(rf'(?<=[a-z,] ){word}\b', text)
                and not re.search(rf'\b{re.escape(name.lower())}\b', text)):
            found.add(name)
    return found


def should_retry_unchanged(original_text: str) -> Tuple[bool, str]:
    """
    Classify whether an unchanged translation output should be retried once.
    Returns (should_retry: bool, retry_kind: str).
    retry_kind is 'core_ui' or 'sentence' or empty ''.
    """
    orig = (original_text or '').strip()
    if not orig:
        return False, ''
    if should_retry_unchanged_core_ui(orig):
        return True, 'core_ui'
    if is_sentence_shaped_natural_language(orig):
        return True, 'sentence'
    return False, ''


def get_requested_translation_batch_size(engine, config) -> int:
    if is_llm_engine(engine):
        return getattr(config.translation_settings, 'ai_batch_size', 15)
    return getattr(config.translation_settings, 'max_batch_size', 100)


def get_effective_translation_batch_size(engine, config) -> int:
    from src.utils.config import get_effective_batch_size as _get_eff
    requested = get_requested_translation_batch_size(engine, config)
    if is_llm_engine(engine):
        # translate_batch() runs its chunks in parallel, up to ai_concurrency.
        # A step of one chunk (ai_batch_size) left a single request in flight
        # in scene/JSON/XML mode whatever the setting said (GitHub #21).
        from src.translation.ai_translator import ai_lines_per_request, ai_request_concurrency
        concurrency = ai_request_concurrency(config)
        return max(requested, ai_lines_per_request(config, engine) * concurrency)
    return _get_eff(requested, engine)


def emit_batch_size_cap_notice_if_needed(requested: int, effective: int, engine, config, log_emit) -> None:
    if effective == requested:
        return
    from src.utils.config import get_engine_batch_size_cap
    cap = get_engine_batch_size_cap(engine) or effective
    engine_name = getattr(engine, 'value', str(engine))
    log_emit("info", config.get_log_text(
        'log_batch_size_engine_cap_applied',
        'Requested batch size {requested} exceeds the effective limit for {engine}; using {effective} (cap: {cap}).',
        requested=requested, engine=engine_name, effective=effective, cap=cap,
    ))


def execute_single_request_with_retry_mode(loop, translator, request, manager=None) -> Optional[Any]:
    """One more try for a line; None when it failed. With *manager*, Stop ends the wait at once:
    a throttled service (Google after a 429) otherwise holds every line for up to 25 seconds."""
    watch = getattr(manager, '_await_unless_stopped', None)

    def ask():
        answer = translator.translate_single(request)
        return loop.run_until_complete(watch(answer) if callable(watch) else answer)

    ts = getattr(translator, '_config_manager', None)
    if ts is None:
        original_flag = getattr(translator, 'aggressive_retry', None)
        try:
            if original_flag is not None:
                translator.aggressive_retry = True
            return ask()
        except Exception:
            return None
        finally:
            if original_flag is not None:
                translator.aggressive_retry = original_flag

    ts_settings = getattr(ts, 'translation_settings', None)
    original_config_flag = getattr(ts_settings, 'aggressive_retry_translation', False) if ts_settings else False
    original_translator_flag = getattr(translator, 'aggressive_retry', None)
    try:
        if ts_settings is not None:
            ts_settings.aggressive_retry_translation = True
        if original_translator_flag is not None:
            translator.aggressive_retry = True
        return ask()
    except Exception:
        return None
    finally:
        if ts_settings is not None:
            ts_settings.aggressive_retry_translation = original_config_flag
        if original_translator_flag is not None:
            translator.aggressive_retry = original_translator_flag


def retry_unchanged_candidate(
    loop, request, original_text: str, current_text: str, translation_manager, retry_kind: str = 'core_ui'
) -> Tuple[str, bool]:
    if request is None:
        return current_text, False

    orig = (original_text or '').strip()
    if retry_kind == 'core_ui':
        if not should_retry_unchanged_core_ui(orig):
            return current_text, False
    elif retry_kind == 'sentence':
        if not is_sentence_shaped_natural_language(orig):
            return current_text, False
    else:
        should_retry, _ = should_retry_unchanged(orig)
        if not should_retry:
            return current_text, False

    translator = translation_manager.translators.get(request.engine)
    if translator is None:
        return current_text, False

    retry_result = execute_single_request_with_retry_mode(loop, translator, request, translation_manager)
    if retry_result and getattr(retry_result, 'success', False):
        retry_text = (getattr(retry_result, 'translated_text', '') or '').strip()
        if retry_text and retry_text != orig:
            return retry_text, True

    stopped = getattr(translation_manager, 'should_stop_callback', None)
    if callable(stopped) and stopped():
        return current_text, False

    fallback_translator = getattr(translator, 'fallback_translator', None) or getattr(translator, '_fallback', None)
    if (
        fallback_translator is not None
        and getattr(translator, 'fallback_for_unchanged_retry', True)
        and not is_translator_cooling_down(fallback_translator)
    ):
        # AI requests carry XML-protected text; the fallback engine needs the
        # original source text so it can apply its own placeholder scheme.
        build_fb = getattr(translator, '_build_fallback_request', None)
        fallback_request = build_fb(request, fallback_translator) if callable(build_fb) else request
        fallback_result = execute_single_request_with_retry_mode(
            loop, fallback_translator, fallback_request, translation_manager)
        if fallback_result and getattr(fallback_result, 'success', False):
            fallback_text = (getattr(fallback_result, 'translated_text', '') or '').strip()
            if fallback_text and fallback_text != orig:
                return fallback_text, True

    return current_text, False


def is_translator_cooling_down(translator) -> bool:
    """
    True while a translator is inside its own rate-limit cooldown window
    (GoogleTranslator sets `_global_cooldown_until` after a 429). The unchanged
    second-opinion retry is opportunistic, so it must not stall the run by
    queueing behind a throttled fallback engine (Bing/Gemini -> Google).
    """
    until = getattr(translator, '_global_cooldown_until', 0) or 0
    try:
        return float(until) > time.time()
    except (TypeError, ValueError):
        return False


def get_extraction_mode(config) -> str:
    ts = getattr(config, 'translation_settings', None)
    mode = str(getattr(ts, 'extraction_mode', 'balanced') or 'balanced').strip().lower()
    if mode not in ('strict', 'balanced', 'aggressive'):
        return 'balanced'
    return mode


def is_aggressive_extraction_mode(config) -> bool:
    return get_extraction_mode(config) == 'aggressive'
