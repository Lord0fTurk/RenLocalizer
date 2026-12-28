"""Rules of the parser's "is this worth translating?" filter, one step per statement.

Each step takes the parser (for its compiled patterns) and a ParserView and returns the
id of the rule when it rejects the text, ACCEPT for a deliberate early exit, or None.
Steps run in the order of PARSER_RULES and the first non-None answer wins. Several steps
only prepare state for later ones (the normalised text, a markup-free copy, ...): they
read and write it on the view. Rule ids ("parse:<name>") appear in reports and logs, so
a rename is a visible change.
"""

import re

from src.games.renpy.extract.text_filter import (
    ACCEPT,
    LEGIT_SCRIPT_RANGES,
    UI_GLYPH_CHARS,
    FilterRule,
    _ASSIGNMENT_SHAPE_RE,
    _ASTERISK_EMPHASIS_RE,
    _RENPY_ESCAPED_LITERAL_RE,
    _RENPY_ESCAPED_MARKUP_RE,
    _looks_like_path_or_url,
)


def _step_00_empty_or_too_long(self, v):
    # Optimization: Prevent regex engine freeze (ReDoS) on massive strings
    text = v.text
    if not text or len(text) > 4096:
        return 'parse:empty_or_too_long'
    return None


def _step_01_blank_after_unescape(self, v):
    # Ren'Py writes a literal bracket/brace as an escape: the menu choice
    # "\\[Sleep until the next morning\\]" is plain display text, not an
    # interpolation. The heuristics below read markup, path and symbol
    # syntax, so they must see the words it renders as — otherwise the
    # backslash looks like a path separator, the brackets look like a
    # variable, and the entry is dropped before it is ever translated
    # (309 such menu choices in FunTanariZ 1.12 alone).
    text = v.text
    try:
        if "\\" in text:
            text = _RENPY_ESCAPED_MARKUP_RE.sub("", text)
            text = _RENPY_ESCAPED_LITERAL_RE.sub(r"\1", text)
            if not text.strip():
                return 'parse:blank_after_unescape'
    finally:
        v.text = text
    return None


def _step_02_blank_after_marker_removal(self, v):
    # The same label reaches us as "[[Sleep until the next morning]" once the
    # extractor normalises \[ to Ren'Py's doubled form. Drop the escape marker
    # so the heuristics below judge the words rather than mistaking the whole
    # sentence for a [variable].
    text = v.text
    try:
        if "[[" in text or "{{" in text:
            text = text.replace("[[", "").replace("{{", "")
            if not text.strip():
                return 'parse:blank_after_marker_removal'
    finally:
        v.text = text
    return None


def _step_03_accept(self, v):
    text = v.text
    if self._is_standard_renpy_ui_text(text):
        return ACCEPT
    return None


def _step_04_set_text_no_tags(self, v):
    # Crash Prevention: Reject file paths, URLs, and asset names immediately
    # Using structural markup stripping before fallback regex checks.
    # Fast path: skip markup stripping if no markup characters present
    text = v.text
    try:
        if '{' in text or '[' in text:
            _text_no_tags = self._strip_markup_structurally(text)
            if not _text_no_tags:
                _text_no_tags = re.sub(r'\{/?[^}]*\}', '', text) if '{' in text else text
        else:
            _text_no_tags = text
    finally:
        v._text_no_tags = _text_no_tags
    return None


def _step_05_path_or_url(self, v):
    _text_no_tags = v._text_no_tags
    if _looks_like_path_or_url(_text_no_tags):
        return 'parse:path_or_url'
    return None


def _step_06_set_text_lower(self, v):
    text = v.text
    try:
        text_lower = text.lower().strip()
    finally:
        v.text_lower = text_lower
    return None


def _step_07_file_extension(self, v):
    # Extension Check (Case-insensitive)
    text_lower = v.text_lower
    if any(text_lower.endswith(ext) for ext in self.file_extensions):
        return 'parse:file_extension'
    return None


def _step_08_wrapped_heading(self, v):
    # v2.8.13: Skip wrapped section headings on single-token strings
    # e.g. "---Drops---", "===TITLE===" — menu dividers, not dialogue
    text = v.text
    if self._is_wrapped_heading(text.strip()):
        return 'parse:wrapped_heading'
    return None


def _step_09_single_char_not_glyph(self, v):
    # Allow single-character UI text that is explicitly translatable (e.g. _("<"), _(">"))
    text = v.text
    if len(text.strip()) < 2 and text.strip() not in UI_GLYPH_CHARS:
        return 'parse:single_char_not_glyph'
    return None


def _step_10_set_text_strip(self, v):
    text = v.text
    try:
        text_strip = text.strip()
    finally:
        v.text_strip = text_strip
    return None


def _step_11a_blank_multiline(self, v):
    # Skip generated translation/TL snippets or fragments from .tl/.rpy translation blocks
    # e.g. lines starting with 'translate <lang>' or containing 'old'/'new' markers
    text = v.text
    if '\n' in text:
        stripped = text.strip()
        if not stripped:
            return 'parse:blank_multiline'
    return None


def _step_11b_translate_block_start(self, v):
    text = v.text
    if '\n' in text:
        stripped = text.strip()
        first_line = stripped.splitlines()[0].lower()
        if first_line.startswith('translate '):
            return 'parse:translate_block_start'
    return None


def _step_11c_translation_snippet(self, v):
    text = v.text
    if '\n' in text:
        tl_lower = text.lower()
        if 'translate ' in tl_lower or 'generated by renlocalizer' in tl_lower:
            return 'parse:translation_snippet'
    return None


def _step_11d_old_new_marker(self, v):
    text = v.text
    if '\n' in text:
        tl_lower = text.lower()
        if re.search(r'(^|\n)\s*(old|new)\b', tl_lower):
            return 'parse:old_new_marker'
    return None


def _step_12_old_new_word(self, v):
    # Skip very short fragments that are only 'old'/'new' markers
    text_lower = v.text_lower
    if re.fullmatch(r"\s*(old|new)\s*", text_lower):
        return 'parse:old_new_word'
    return None


def _step_13_renpy_technical_term(self, v):
    text_lower = v.text_lower
    if text_lower in self.renpy_technical_terms:
        return 'parse:renpy_technical_term'
    return None


def _step_14_audio_command_tag(self, v):
    # Reject audio commands wrapped in angle brackets (e.g., <silence 0.4>, <from 2.0>)
    text_strip = v.text_strip
    if re.match(r'^\s*<[a-zA-Z0-9_.\s]+>\s*$', text_strip):
        return 'parse:audio_command_tag'
    return None


def _step_15_underscore_prefix(self, v):
    # Reject internal Ren'Py names (starting with _) or internal files (starting with 00)
    text_strip = v.text_strip
    if text_strip.startswith('_') and ' ' not in text_strip:
        return 'parse:underscore_prefix'
    return None


def _step_16_file_index_00(self, v):
    text_strip = v.text_strip
    if text_strip.startswith('00') and not any(ch.isalpha() for ch in text_strip[:5]):
        return 'parse:file_index_00'
    return None


def _step_17_technical_id(self, v):
    text_strip = v.text_strip
    if self.technical_id_re.match(text_strip):
        return 'parse:technical_id'
    return None


def _step_18_printf_only(self, v):
    # FIX v2.6.6: Improved placeholder detection
    # Old pattern rejected even non-technical text in brackets like "[Привет]"
    # New logic: Only reject technical placeholders, not user text
    text = v.text
    if re.fullmatch(r"%s", text) or re.fullmatch(r"%\([^)]+\)[sdif]", text):
        # These are definitely Python format strings - reject them
        return 'parse:printf_only'
    return None


def _step_19_set_bracket_match(self, v):
    # For bracketed content, check if it's a technical placeholder
    text = v.text
    try:
        bracket_match = re.fullmatch(r"\s*\[([^\]]+)\]\s*", text)
    finally:
        v.bracket_match = bracket_match
    return None


def _step_20a_technical_placeholder(self, v):
    bracket_match = v.bracket_match
    if bracket_match:
        inner = bracket_match.group(1).strip()
        # ALWAYS reject if contains technical markers
        if any(c in inner for c in '._=' ) or any(c.isdigit() for c in inner):
            return 'parse:technical_placeholder'  # It's a technical placeholder
    return None


def _step_20b_expression_in_brackets(self, v):
    bracket_match = v.bracket_match
    if bracket_match:
        inner = bracket_match.group(1).strip()
        # Several plain words cannot be a Ren'Py interpolation: a variable
        # name holds no spaces, and an expression would carry an operator or
        # a call. Menu labels written as "\[Sleep until the next morning\]"
        # reach us unescaped and land here, so treating multi-word content as
        # technical silently dropped every one of them (309 in FunTanariZ
        # 1.12 alone). Expressions keep being rejected by the marker check
        # above plus the operator check here.
        if len(inner.split()) > 1:
            if any(c in inner for c in '+*/%(),<>|&'):
                return 'parse:expression_in_brackets'  # looks like an expression, e.g. [a + b]
    return None


def _step_20c_accept_phrase(self, v):
    bracket_match = v.bracket_match
    if bracket_match:
        inner = bracket_match.group(1).strip()
        if len(inner.split()) > 1:
            return ACCEPT  # a phrase the player reads
    return None


def _step_20d_latin_single_word_placeholder(self, v):
    bracket_match = v.bracket_match
    if bracket_match:
        inner = bracket_match.group(1).strip()
        if len(inner.split()) <= 1:
            # Single word: only reject if it looks like English variable/keyword
            # (not Cyrillic, CJK, or other user language text)
            if not re.search(r'[а-яА-ЯёЁ\u4e00-\u9fff\u3040-\u30ff\u0600-\u06ff]', inner):
                # No non-Latin script detected - likely technical English placeholder
                # Examples: [item], [player], [inventory] - common game variables
                return 'parse:latin_single_word_placeholder'
    return None


def _step_21_set_brace_match(self, v):
        # Has non-Latin script (Cyrillic, CJK, Arabic) - it's user text, not technical
        # Keep it for translation

    # For brace content (e.g., {color=...})
    text = v.text
    try:
        brace_match = re.fullmatch(r"\s*\{([^}]+)\}\s*", text)
    finally:
        v.brace_match = brace_match
    return None


def _step_22_technical_tag(self, v):
    brace_match = v.brace_match
    if brace_match:
        inner = brace_match.group(1).strip()
        # If it contains = or other format markers, it's technical
        if '=' in inner or any(c in inner for c in '#:_'):
            return 'parse:technical_tag'  # It's a technical tag
    return None


def _step_23a_format_placeholders_only(self, v):
    # Skip Python format strings like {:,}, {:3d}, {}, {}Attitude:{} {}, etc.
    # These are used for number/string formatting and should not be translated
    # v2.7.2: Distinguish Ren'Py display tags from Python format placeholders
    # Ren'Py tags: {color=#f00}, {b}, {/b}, {i}, {size=24}, {cps=20}, {w}, {p}, {nw}
    # Python fmt:  {}, {:3d}, {0}, {name}, {:,}
    text_strip = v.text_strip
    if '{' in text_strip:
        # Count ONLY Python format placeholders (not Ren'Py display tags)
        all_braces = re.findall(r'\{([^}]*)\}', text_strip)
        py_format_count = 0
        for inner_brace in all_braces:
            stripped_inner = inner_brace.strip()
            # Ren'Py tags: start with letter or / (color, b, i, size, /color, /b etc.)
            if re.match(r'^/?[a-zA-Z]', stripped_inner):
                continue  # It's a Ren'Py display tag, skip
            # Empty {} or format specs like :3d, :, etc. are Python format
            py_format_count += 1

        if py_format_count >= 1:
            # Remove ALL brace content and check remaining
            remaining = re.sub(r'\{[^}]*\}', '', text_strip).strip()
            has_cyrillic = bool(re.search(r'[а-яА-ЯёЁ]', remaining))
            min_len = 2 if has_cyrillic else 3
            if not any(ch.isalpha() for ch in remaining) or len(remaining) < min_len:
                return 'parse:format_placeholders_only'
    return None


def _step_23b_format_placeholders_dominate(self, v):
    # Skip Python format strings like {:,}, {:3d}, {}, {}Attitude:{} {}, etc.
    # These are used for number/string formatting and should not be translated
    # v2.7.2: Distinguish Ren'Py display tags from Python format placeholders
    # Ren'Py tags: {color=#f00}, {b}, {/b}, {i}, {size=24}, {cps=20}, {w}, {p}, {nw}
    # Python fmt:  {}, {:3d}, {0}, {name}, {:,}
    text_strip = v.text_strip
    if '{' in text_strip:
        # Count ONLY Python format placeholders (not Ren'Py display tags)
        all_braces = re.findall(r'\{([^}]*)\}', text_strip)
        py_format_count = 0
        for inner_brace in all_braces:
            stripped_inner = inner_brace.strip()
            # Ren'Py tags: start with letter or / (color, b, i, size, /color, /b etc.)
            if re.match(r'^/?[a-zA-Z]', stripped_inner):
                continue  # It's a Ren'Py display tag, skip
            # Empty {} or format specs like :3d, :, etc. are Python format
            py_format_count += 1

        if py_format_count >= 1:
            # Remove ALL brace content and check remaining
            remaining = re.sub(r'\{[^}]*\}', '', text_strip).strip()
            # If format placeholders dominate the string (2+ placeholders with short remaining), skip
            if py_format_count >= 2 and len(remaining) < 10:
                return 'parse:format_placeholders_dominate'
    return None


def _step_24_technical_term_or_command(self, v):
    # --- O(1) Optimization: Use Pre-compiled Regex ---
    text = v.text
    text_lower = v.text_lower
    if self.technical_re.search(text_lower) or self.renpy_command_re.match(text):
         return 'parse:technical_term_or_command'
    return None


def _step_25_asset_extension_inside(self, v):
    text_lower = v.text_lower
    if any(ext in text_lower for ext in ['.png', '.jpg', '.mp3', '.ogg']):
        return 'parse:asset_extension_inside'
    return None


def _step_26_integer_only(self, v):
    text = v.text
    if re.match(r'^[-+]?\d+$', text.strip()):
        return 'parse:integer_only'
    return None


def _step_27_regex_syntax_or_escape(self, v):
    text = v.text
    if re.search(r'\\x[0-9a-fA-F]{2}|(?:\(\?\:|\(\?P<|\[@-Z\\-_\]|\[0-\?\]\*|\[ -/\]\*|\[@-~\])', text):
         return 'parse:regex_syntax_or_escape'
    return None


def _step_28_symbol_density(self, v):
    text_strip = v.text_strip
    if len(text_strip) > 15:
        # FIX v2.7.1: Strip Ren'Py display tags before counting symbols
        # so that {b}, {/b}, {color=#f00}, [player] don't inflate the ratio.
        _stripped_for_sym = re.sub(r'\{/?[^}]*\}|\[[^\]]*\]', '', text_strip)
        # *Knock* *Knock* / *sigh*: asterisks around words are emphasis,
        # not code symbols (sound-effect lines were dropped as code).
        _stripped_for_sym = _ASTERISK_EMPHASIS_RE.sub(lambda m: m.group(1), _stripped_for_sym)
        # "?" is ordinary punctuation ("(Big sis????!!!!)"), not a regex symbol.
        symbol_count = len(re.findall(r'[\\#\[\](){}|*+^$]', _stripped_for_sym))
        if symbol_count > len(_stripped_for_sym) * 0.25 if _stripped_for_sym else False:
            return 'parse:symbol_density'
    return None


def _step_29a_replacement_char(self, v):
    # --- NEW: Gibbberish / Binary / Encrypted String Detection ---
    # Strings like ">0ہWwLmw8g/τyMȫ9{h|f0`0Z" or binary junk found in .rpyc files
    text_strip = v.text_strip
    if len(text_strip) > 8:
        # Check for the Unicode Replacement Character (U+FFFD) - definitive junk
        if '\ufffd' in text_strip:
            return 'parse:replacement_char'
    return None


def _step_29b_strange_char_ratio(self, v):
    text_strip = v.text_strip
    if len(text_strip) > 8:
        # Count "broken" or very unusual characters for a translation string
        # (Outside standard Latin, Cyrillic, CJK, and common punctuation)
        # Many obfuscated games use ranges that look like junk.
        # Updated to include:
        # - Latin Extended-A/B (Turkish, Viet, etc.): \u0100-\u024F
        # - Cyrillic Supplement: \u0400-\u052F
        # - General Punctuation (Em dash, quotes): \u2000-\u206F
        # - Arabic/Farsi: \u0600-\u06FF
        # - Hebrew: \u0590-\u05FF
        strange_chars = len(re.findall(
            r'[^\x20-\x7E\s\u0400-\u052F\u2000-\u206F' + LEGIT_SCRIPT_RANGES + r']', text_strip))
        if strange_chars > len(text_strip) * 0.4:
            return 'parse:strange_char_ratio'
    return None


def _step_29c_low_alpha_ratio(self, v):
    text_strip = v.text_strip
    if len(text_strip) > 8:
        # Check ratio of letters to total length
        # Real sentences (even short ones) have high letter density.
        # Junk/Encrypted strings have lots of numbers/symbols/null-like chars.
        # FIX v2.7.1: Strip Ren'Py tags and interpolation brackets before counting
        # so that {cps=45}, {w}, [player_name] markup doesn't skew the ratio.
        _stripped_for_alpha = re.sub(r'\{/?[^}]*\}|\[[^\]]*\]', '', text_strip)
        alpha_count = sum(1 for ch in _stripped_for_alpha if ch.isalpha())
        _effective_len = len(_stripped_for_alpha) if _stripped_for_alpha else len(text_strip)
        if alpha_count < _effective_len * 0.2 and _effective_len > 10:
            return 'parse:low_alpha_ratio'
    return None


def _step_29d_low_alpha_high_variety(self, v):
    text_strip = v.text_strip
    if len(text_strip) > 8:
        _stripped_for_alpha = re.sub(r'\{/?[^}]*\}|\[[^\]]*\]', '', text_strip)
        alpha_count = sum(1 for ch in _stripped_for_alpha if ch.isalpha())
        _effective_len = len(_stripped_for_alpha) if _stripped_for_alpha else len(text_strip)
        # High unique character variety in non-alpha strings is a sign of entropy (encryption/junk)
        if alpha_count < _effective_len * 0.4:
            unique_chars = len(set(_stripped_for_alpha))
            if unique_chars > _effective_len * 0.7 and _effective_len > 8:
                return 'parse:low_alpha_high_variety'
    return None


def _step_30_translation_wrapper_code(self, v):
    # -------------------------------------------------------------

    # FIX: Reject strings that are actually code wrappers captured by mistake
    # e.g. '_("Text")' or "_('Text')"
    text = v.text
    if (text.startswith('_("') and text.endswith('")')) or \
       (text.startswith("_('") and text.endswith("')")):
        return 'parse:translation_wrapper_code'
    return None


def _step_31_set_no_tags_concat(self, v):
    # --- NEW: Expression / Concatenation Detection ---
    # Strings like '"inventory/" + i.img' or '"part" + str(val)'
    # FIX: Ensure '+' is not just part of a Ren'Py tag (e.g., {size=+10})
    text_strip = v.text_strip
    try:
        _no_tags_concat = re.sub(r'\{/?[^}]*\}', '', text_strip)
    finally:
        v._no_tags_concat = _no_tags_concat
    return None


def _step_32_string_concatenation_expression(self, v):
    text_strip = v.text_strip
    _no_tags_concat = v._no_tags_concat
    if ('"' in text_strip or "'" in text_strip) and ('+' in _no_tags_concat or 'str(' in text_strip or 'int(' in text_strip):
        return 'parse:string_concatenation_expression'
    return None


def _step_33_function_call(self, v):
    # Reject obvious function calls or code-like literals captured as strings
    # e.g. some_func(arg), module.attr, key: value
    # "Wow (Why do I feel...)" has a space before "(": dialogue, not a call.
    text_strip = v.text_strip
    if re.match(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\(.*\)$', text_strip):
        return 'parse:function_call'
    return None


def _step_34_dotted_identifier_path(self, v):
    text_strip = v.text_strip
    if re.match(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$', text_strip): # Multiple dots (module.attr)
        return 'parse:dotted_identifier_path'
    return None


def _step_35_key_value(self, v):
    text_strip = v.text_strip
    if re.match(r'^[A-Za-z0-9_\-]+\s*:\s*[A-Za-z0-9_\-]+$', text_strip):
        return 'parse:key_value'
    return None


def _step_36_assignment_shape(self, v):
    text_strip = v.text_strip
    if '=' in text_strip and not (text_strip.startswith('{') or '[' in text_strip):
        # Likely an assignment if it has '=' but no Ren'Py tags/interpolations nearby
        # Dialogue rarely has '=' unless it's a tag like {color=#f00}
        # Only "name = value" is code: the left side is one identifier.
        # "Dorothan's Continuance = Yes" (status text) and "1 + 1 = 2" are not.
        if not re.search(r'\{[^}]*=[^}]*\}', text_strip) and _ASSIGNMENT_SHAPE_RE.match(text_strip):
            return 'parse:assignment_shape'
    return None


def _step_37_set_is_multiline(self, v):
    # Docstring / Embedded Code detection: Reject strings containing Python code
    # These are often docstrings or code blocks captured by mistake from .rpyc files
    text_strip = v.text_strip
    try:
        is_multiline = '\n' in text_strip
    finally:
        v.is_multiline = is_multiline
    return None


def _step_38a_python_def_or_class(self, v):
    text_strip = v.text_strip
    is_multiline = v.is_multiline
    if is_multiline or len(text_strip) > 60:
        # Python definitions as code, not prose: "the extra class isn't
        # mandatory" is dialogue, "class Foo(object):" is not.
        if re.search(r'(?m)^\s*(?:def\s+\w+\s*\(|class\s+\w+\s*[(:])|\bdef\s+\w+\s*\([^)]*\)\s*:', text_strip):
            return 'parse:python_def_or_class'
    return None


def _step_38b_code_patterns(self, v):
    text_strip = v.text_strip
    is_multiline = v.is_multiline
    if is_multiline or len(text_strip) > 60:
        # Check for common Python/Ren'Py code patterns
        # O(1) Optimization: Use Pre-compiled Regex
        if self.code_patterns_re.search(text_strip):
             return 'parse:code_patterns'
    return None


def _step_38c_technical_words_in_block(self, v):
    text_strip = v.text_strip
    text_lower = v.text_lower
    is_multiline = v.is_multiline
    if is_multiline or len(text_strip) > 60:
        # Word heuristics only for multi-line blocks (docstrings captured
        # from .rpyc). On one long line they dropped real dialogue such as
        # "what do they get in return?" or any sentence with two of the
        # everyday words in renpy_technical_terms ("window", "quick"...).
        if is_multiline:
            tech_word_count = sum(1 for word in text_lower.split() if word in self.renpy_technical_terms)
            if tech_word_count >= 2 or re.search(r'(?m)^\s*(?:return|import|python)\b', text_lower):
                return 'parse:technical_words_in_block'
    return None


def _step_39_too_few_letters(self, v):
    # Remove placeholders/tags like [who.name] or {color=...} and check remaining content
    # BUT: Only apply this check if there's meaningful content after removal
    # If text is ONLY brackets with valid content inside (e.g., "[Привет]"), it should pass
    text_strip = v.text_strip
    try:
        cleaned = re.sub(r'(\[[^\]]+\]|\{[^}]+\})', '', text_strip).strip()

        # If cleaned is empty, check if original text was ONLY brackets with content
        # In that case, it's already validated by earlier checks
        if not cleaned:
            # Original text is only brackets/braces - allow it if it passed earlier checks
            # (It would have failed earlier if it was a technical placeholder)
            pass
        else:
            # Text contains content after removing placeholders/tags
            # Ensure remaining content is meaningful
            alpha_count = sum(1 for ch in cleaned if ch.isalpha())
            # Russian "Я" (I), "Да" (Yes) are 1-2 chars; one CJK character
            # ("啊", "嗯") is already a whole word or interjection.
            min_alpha = 1 if re.search(r'[а-яА-ЯёЁ぀-ヿ㐀-鿿가-힯]', cleaned) else 2
            # FIX v2.7.1: If original text contains Ren'Py interpolation [var],
            # the cleaned text may lose all alpha chars but the text is still
            # dialogue with runtime substitution (e.g. "......[name]?").
            # In this case, skip the strict alpha check — the punctuation
            # structure itself needs translation for some languages.
            has_renpy_interpolation = bool(re.search(r'\[[^\]]+\]', text_strip))
            if not has_renpy_interpolation and alpha_count < min_alpha:
                # Allow single non-alpha UI text characters (e.g. _("<"), _(">"))
                if len(text_strip) != 1 or text_strip not in UI_GLYPH_CHARS:
                    return 'parse:too_few_letters'
    except Exception:
        self.logger.debug("is_meaningful_text inner check failed")
    return None


def _step_40_common_parameter_name(self, v):
    # ============================================================
    # V2.6.6: FALSE POSITIVE PREVENTION FOR NEW PATTERNS
    # ============================================================

    # 1. Reject single-word parameter names (screen parameters)
    # Example: "title", "message", "player_name" - these are variable names, not text
    # ALLOW: Multi-word strings or strings with spaces
    text_strip = v.text_strip
    if len(text_strip.split()) == 1 and text_strip.replace('_', '').isalnum():
        # It's a valid identifier-like string (variable name) - likely a parameter, not text
        # BUT: Allow if it's a common translatable word (checked below)
        common_params = {
            'title', 'message', 'text', 'label', 'caption', 'tooltip',
            'header', 'footer', 'content', 'description', 'name', 'value',
            'prompt', 'placeholder', 'default', 'prefix', 'suffix', 'hint'
        }
        if text_strip.lower() in common_params and len(text_strip) < 15:
            # Single-word common parameter - likely a variable name
            return 'parse:common_parameter_name'
    return None


def _step_41_translatable_variable_only(self, v):
    # 2. Reject strings that are only interpolation placeholders
    # Example: "[mood!t]" without surrounding text
    # ALLOW: "I'm feeling [mood!t]." - has actual text
    text_strip = v.text_strip
    if re.fullmatch(r'\s*\[\w+!t\]\s*', text_strip):
        return 'parse:translatable_variable_only'
    return None


def _step_42_set_no_tags_for_param(self, v):
    # 3. Reject Text() constructor technical parameters
    # Example: "size=24", "color=#fff", "font=DejaVuSans.ttf"
    # ALLOW: Actual text content in Text()
    # FIX v2.7.1: Strip Ren'Py display tags first so {color=#f00}Text{/color} isn't rejected
    text_strip = v.text_strip
    try:
        _no_tags_for_param = re.sub(r'\{/?[^}]*\}', '', text_strip) if '{' in text_strip else text_strip
    finally:
        v._no_tags_for_param = _no_tags_for_param
    return None


def _step_43_text_parameter_assignment(self, v):
    _no_tags_for_param = v._no_tags_for_param
    if '=' in _no_tags_for_param and re.search(r'\b(size|color|font|outlines|xalign|yalign|xpos|ypos|style|textalign)\s*=', _no_tags_for_param, re.IGNORECASE):
        return 'parse:text_parameter_assignment'
    return None


def _step_44_underscore_identifier(self, v):
    # v2.7.2 / v2.8.17: Skip technical identifier strings that are snake_case
    # or Mixed_Case identifiers with underscores and no spaces.
    # e.g., "game_state", "player_name", "bg_forest", "u2_Fire_And_Ice",
    # "alt_K_RETURN" — always code identifiers, never translatable text.
    text_strip = v.text_strip
    if '_' in text_strip and ' ' not in text_strip and re.match(r'^[A-Za-z0-9_]+$', text_strip):
        return 'parse:underscore_identifier'
    return None


def _step_45_set_nvl_commands(self, v):
    # 4. Reject NVL mode technical commands
    # Example: "clear", "show", "hide" when used alone
    try:
        nvl_commands = {'clear', 'show', 'hide', 'menu', 'nvl'}
    finally:
        v.nvl_commands = nvl_commands
    return None


def _step_46_nvl_command(self, v):
    text_strip = v.text_strip
    nvl_commands = v.nvl_commands
    if text_strip.lower() in nvl_commands:
        return 'parse:nvl_command'
    return None


def _step_47_no_letters(self, v):
    text = v.text
    text_strip = v.text_strip
    return None if ((any(ch.isalpha() for ch in text) or (text_strip in UI_GLYPH_CHARS)) and len(text.strip()) >= 1) else 'parse:no_letters'
    return None


PARSER_RULES = (
    FilterRule('_step_00_empty_or_too_long', _step_00_empty_or_too_long, ('parse:empty_or_too_long',), accept=False),
    FilterRule('_step_01_blank_after_unescape', _step_01_blank_after_unescape, ('parse:blank_after_unescape',), accept=False),
    FilterRule('_step_02_blank_after_marker_removal', _step_02_blank_after_marker_removal, ('parse:blank_after_marker_removal',), accept=False),
    FilterRule('_step_03_accept', _step_03_accept, (), accept=True),
    FilterRule('_step_04_set_text_no_tags', _step_04_set_text_no_tags, (), accept=False),
    FilterRule('_step_05_path_or_url', _step_05_path_or_url, ('parse:path_or_url',), accept=False),
    FilterRule('_step_06_set_text_lower', _step_06_set_text_lower, (), accept=False),
    FilterRule('_step_07_file_extension', _step_07_file_extension, ('parse:file_extension',), accept=False),
    FilterRule('_step_08_wrapped_heading', _step_08_wrapped_heading, ('parse:wrapped_heading',), accept=False),
    FilterRule('_step_09_single_char_not_glyph', _step_09_single_char_not_glyph, ('parse:single_char_not_glyph',), accept=False),
    FilterRule('_step_10_set_text_strip', _step_10_set_text_strip, (), accept=False),
    FilterRule('_step_11a_blank_multiline', _step_11a_blank_multiline, ('parse:blank_multiline',), accept=False),
    FilterRule('_step_11b_translate_block_start', _step_11b_translate_block_start, ('parse:translate_block_start',), accept=False),
    FilterRule('_step_11c_translation_snippet', _step_11c_translation_snippet, ('parse:translation_snippet',), accept=False),
    FilterRule('_step_11d_old_new_marker', _step_11d_old_new_marker, ('parse:old_new_marker',), accept=False),
    FilterRule('_step_12_old_new_word', _step_12_old_new_word, ('parse:old_new_word',), accept=False),
    FilterRule('_step_13_renpy_technical_term', _step_13_renpy_technical_term, ('parse:renpy_technical_term',), accept=False),
    FilterRule('_step_14_audio_command_tag', _step_14_audio_command_tag, ('parse:audio_command_tag',), accept=False),
    FilterRule('_step_15_underscore_prefix', _step_15_underscore_prefix, ('parse:underscore_prefix',), accept=False),
    FilterRule('_step_16_file_index_00', _step_16_file_index_00, ('parse:file_index_00',), accept=False),
    FilterRule('_step_17_technical_id', _step_17_technical_id, ('parse:technical_id',), accept=False),
    FilterRule('_step_18_printf_only', _step_18_printf_only, ('parse:printf_only',), accept=False),
    FilterRule('_step_19_set_bracket_match', _step_19_set_bracket_match, (), accept=False),
    FilterRule('_step_20a_technical_placeholder', _step_20a_technical_placeholder, ('parse:technical_placeholder',), accept=False),
    FilterRule('_step_20b_expression_in_brackets', _step_20b_expression_in_brackets, ('parse:expression_in_brackets',), accept=False),
    FilterRule('_step_20c_accept_phrase', _step_20c_accept_phrase, (), accept=True),
    FilterRule('_step_20d_latin_single_word_placeholder', _step_20d_latin_single_word_placeholder, ('parse:latin_single_word_placeholder',), accept=False),
    FilterRule('_step_21_set_brace_match', _step_21_set_brace_match, (), accept=False),
    FilterRule('_step_22_technical_tag', _step_22_technical_tag, ('parse:technical_tag',), accept=False),
    FilterRule('_step_23a_format_placeholders_only', _step_23a_format_placeholders_only, ('parse:format_placeholders_only',), accept=False),
    FilterRule('_step_23b_format_placeholders_dominate', _step_23b_format_placeholders_dominate, ('parse:format_placeholders_dominate',), accept=False),
    FilterRule('_step_24_technical_term_or_command', _step_24_technical_term_or_command, ('parse:technical_term_or_command',), accept=False),
    FilterRule('_step_25_asset_extension_inside', _step_25_asset_extension_inside, ('parse:asset_extension_inside',), accept=False),
    FilterRule('_step_26_integer_only', _step_26_integer_only, ('parse:integer_only',), accept=False),
    FilterRule('_step_27_regex_syntax_or_escape', _step_27_regex_syntax_or_escape, ('parse:regex_syntax_or_escape',), accept=False),
    FilterRule('_step_28_symbol_density', _step_28_symbol_density, ('parse:symbol_density',), accept=False),
    FilterRule('_step_29a_replacement_char', _step_29a_replacement_char, ('parse:replacement_char',), accept=False),
    FilterRule('_step_29b_strange_char_ratio', _step_29b_strange_char_ratio, ('parse:strange_char_ratio',), accept=False),
    FilterRule('_step_29c_low_alpha_ratio', _step_29c_low_alpha_ratio, ('parse:low_alpha_ratio',), accept=False),
    FilterRule('_step_29d_low_alpha_high_variety', _step_29d_low_alpha_high_variety, ('parse:low_alpha_high_variety',), accept=False),
    FilterRule('_step_30_translation_wrapper_code', _step_30_translation_wrapper_code, ('parse:translation_wrapper_code',), accept=False),
    FilterRule('_step_31_set_no_tags_concat', _step_31_set_no_tags_concat, (), accept=False),
    FilterRule('_step_32_string_concatenation_expression', _step_32_string_concatenation_expression, ('parse:string_concatenation_expression',), accept=False),
    FilterRule('_step_33_function_call', _step_33_function_call, ('parse:function_call',), accept=False),
    FilterRule('_step_34_dotted_identifier_path', _step_34_dotted_identifier_path, ('parse:dotted_identifier_path',), accept=False),
    FilterRule('_step_35_key_value', _step_35_key_value, ('parse:key_value',), accept=False),
    FilterRule('_step_36_assignment_shape', _step_36_assignment_shape, ('parse:assignment_shape',), accept=False),
    FilterRule('_step_37_set_is_multiline', _step_37_set_is_multiline, (), accept=False),
    FilterRule('_step_38a_python_def_or_class', _step_38a_python_def_or_class, ('parse:python_def_or_class',), accept=False),
    FilterRule('_step_38b_code_patterns', _step_38b_code_patterns, ('parse:code_patterns',), accept=False),
    FilterRule('_step_38c_technical_words_in_block', _step_38c_technical_words_in_block, ('parse:technical_words_in_block',), accept=False),
    FilterRule('_step_39_too_few_letters', _step_39_too_few_letters, ('parse:too_few_letters',), accept=False),
    FilterRule('_step_40_common_parameter_name', _step_40_common_parameter_name, ('parse:common_parameter_name',), accept=False),
    FilterRule('_step_41_translatable_variable_only', _step_41_translatable_variable_only, ('parse:translatable_variable_only',), accept=False),
    FilterRule('_step_42_set_no_tags_for_param', _step_42_set_no_tags_for_param, (), accept=False),
    FilterRule('_step_43_text_parameter_assignment', _step_43_text_parameter_assignment, ('parse:text_parameter_assignment',), accept=False),
    FilterRule('_step_44_underscore_identifier', _step_44_underscore_identifier, ('parse:underscore_identifier',), accept=False),
    FilterRule('_step_45_set_nvl_commands', _step_45_set_nvl_commands, (), accept=False),
    FilterRule('_step_46_nvl_command', _step_46_nvl_command, ('parse:nvl_command',), accept=False),
    FilterRule('_step_47_no_letters', _step_47_no_letters, ('parse:no_letters',), accept=False),
)
