"""Rules of the formatter's technical-text filter, one function per rule.

Each rule takes the formatter (for its compiled patterns) and a TextView and returns
the id of the rule when it rejects the text, ACCEPT when it declares the text fine
(a deliberate early exit), or None to let the next rule look. Rules run in the order
of FORMATTER_RULES; the first non-None answer wins. Inside the block before the early
ACCEPT every rule only rejects, so their order changes the reported id but never the
decision: specific shape rules come first, broad catch-alls (markup_only_no_words,
character statistics) last. Rule ids ("fmt:<name>") appear in
reports and logs, so a rename is a visible change.
"""

import re

from src.games.renpy.extract.text_filter import (
    ACCEPT,
    LEGIT_SCRIPT_RANGES,
    FilterRule,
    _STRANGE_CHAR_RE,
    _UNUSUAL_CHAR_RE,
)


def _rule_empty(self, v):
    # Skip empty text
    text_strip = v.text_strip
    if not text_strip:
        return 'fmt:empty'
    return None


def _rule_regex_syntax_or_escape(self, v):
    # --- CRITICAL SAFETY: Skip regexes and technical code sequences ---
    # Strings containing regex syntax like (?:, (?P<, \x1B, or heavy regex markers
    # These are commonly found in renpy/common scripts and must never be translated.
    text_lower = v.text_lower
    if re.search(r'\\x[0-9a-fA-F]{2}|(?:\(\?\:|\(\?P<|\[@-Z\\-_\]|\[0-\?\]\*|\[ -/\]\*|\[@-~\])', text_lower):
         return 'fmt:regex_syntax_or_escape'
    return None


def _rule_underscore_prefix(self, v):
    # Skip underscore prefixes (internal variables)
    text_strip = v.text_strip
    if text_strip.startswith('_') and ' ' not in text_strip:
        return 'fmt:underscore_prefix'
    return None


def _rule_file_index_00(self, v):
    # Skip internal file indices (starting with 00)
    text_strip = v.text_strip
    if text_strip.startswith('00') and not any(ch.isalpha() for ch in text_strip[:5]):
        return 'fmt:file_index_00'
    return None


def _rule_shader_glsl(self, v):
    # Shader/GLSL check
    text = v.text
    if re.search(r'\b(?:uniform|attribute|varying)\s+(?:lowp\s+|mediump\s+|highp\s+)?(?:float|int|bool|vec[234]|mat[234]|sampler2D)\b|\b(?:vec[234]|mat[234]|texture2D)\s*\(|\b(?:gl_FragColor|gl_Position|sampler2D|v_tex_coord|a_tex_coord|a_position|u_transform|u_lod_bias)\b', text):
        return 'fmt:shader_glsl'
    return None


def _rule_python_code(self, v):
    # --- PYTHON CODE / DOCSTRING DETECTION ---
    # Skip strings containing Python code patterns (commonly from docstrings)
    # These cause critical game-breaking issues when translated
    text_strip = v.text_strip
    if self._PYTHON_CODE_RE.search(text_strip):
        return 'fmt:python_code'
    return None


def _rule_string_concat(self, v):
    # --- STRING CONCATENATION / CODE EXPRESSIONS ---
    # Skip strings that are Python string concatenation or code expressions
    # e.g., "inventory/"+i.img+".png", "ui/" + l + "_quest_select.png"
    text_strip = v.text_strip
    if re.search(r'"\s*\+\s*\w+\s*\+\s*"', text_strip):  # "xxx" + var + "xxx"
        return 'fmt:string_concat'
    return None


def _rule_attr_plus_concat(self, v):
    text_strip = v.text_strip
    if re.search(r'\w+\.\w+\s*\+', text_strip):  # object.attr +
        return 'fmt:attr_plus_concat'
    return None


def _rule_builtin_call(self, v):
    # --- PYTHON BUILT-IN FUNCTION CALLS ---
    # Skip strings containing Python function calls like str(), int(), len()
    # v2.5.0: Now smarter - if the string is long and has spaces, it's likely a quest text
    # we only skip short technical strings like "image_"+str(i)+".png"
    text_strip = v.text_strip
    if len(text_strip) < 80 or ' ' not in text_strip.strip():
        if self._PYTHON_BUILTIN_CALLS_RE.search(text_strip):
            return 'fmt:builtin_call'
    return None


def _rule_path_concat(self, v):
    # --- FILE PATH PATTERNS WITH VARIABLES ---
    # Skip strings that look like path templates with string concatenation
    # e.g., "minigame/dice_"+str(one)+".png", "images/"+name+".jpg"
    # NOTE: Pattern requires quotes or '/' to avoid catching "2 + 2", "Add +5"
    text_strip = v.text_strip
    if re.search(r'["\'][\w/]*["\']\s*\+\s*\w+', text_strip) or re.search(r'\w+/\w+\s*\+\s*\w+', text_strip):
        return 'fmt:path_concat'
    return None


def _rule_markup_only_no_words(self, v):
    # If after removing all tags/vars, only punctuation/numbers/spaces remain, skip
    # "I'm" counts as a word too ("[povname]... I'm...").
    # Single navigation glyphs ("<", ">", arrows) are real button labels; the
    # parser already keeps them, so the formatter must not drop them again.
    text_strip = v.text_strip
    stripped_of_tags = self._TAG_RE.sub('', text_strip)
    stripped_of_vars = self._VARIABLE_RE.sub('', stripped_of_tags)
    stripped_of_markup = stripped_of_vars.strip()
    if (stripped_of_markup and text_strip not in self._UI_GLYPH_TEXTS
            and not re.search(r'[a-zA-Z\u00C0-\u024F' + LEGIT_SCRIPT_RANGES + r']{2,}', stripped_of_markup)
            and not re.search(r"[A-Za-z]['\u2019][A-Za-z]", stripped_of_markup)
            # One CJK / kana / Hangul character is a word of its own ("嗯~", "啊……").
            and not re.search(r'[぀-ヿ㐀-鿿가-힯]', stripped_of_markup)
            # "[name], I..." and "[name] a ...": a lone I / a / A is an English word.
            # Only when markup was removed: a bare "a" or "A" on its own stays technical.
            and not (stripped_of_markup != text_strip
                     and re.search(r"(?<![A-Za-z'\u2019])[IAa](?![A-Za-z'\u2019])", stripped_of_markup))):
        return 'fmt:markup_only_no_words'
    return None


def _rule_single_technical_word(self, v):
    # --- SINGLE TECHNICAL WORDS ---
    # Skip very short strings that are likely technical identifiers
    # e.g., "img", "id", "name" (without context)
    text_strip = v.text_strip
    if len(text_strip) <= 4 and text_strip.isalpha() and text_strip.islower():
        if text_strip in {'img', 'id', 'name', 'type', 'key', 'val', 'var', 'str', 'int', 'len', 'max', 'min', 'sum', 'map', 'set', 'get', 'put', 'add', 'del', 'pop', 'all', 'any', 'obj', 'src', 'dst', 'pos', 'neg', 'abs', 'ord', 'chr', 'hex', 'oct', 'bin', 'dir', 'cls', 'fmt', 'arg', 'opt', 'cfg', 'env', 'tmp', 'msg', 'err', 'log', 'dbg', 'idx', 'ptr', 'buf', 'ctx', 'ref'}:
            return 'fmt:single_technical_word'
    return None


def _rule_cli_argument(self, v):
    # Command line arguments
    text_strip = v.text_strip
    if re.match(r'^--?[a-z0-9_\-]+$', text_strip):
        return 'fmt:cli_argument'
    return None


def _rule_replacement_char(self, v):
    # Gibberish / Binary / Encrypted String Detection (Safety Net)
    # CRITICAL: Detect corrupted strings from .rpyc files

    # CHECK 1: Replacement character and common corruption indicators
    text_strip = v.text_strip
    if '\ufffd' in text_strip:  # Unicode replacement character
        return 'fmt:replacement_char'
    return None


def _rule_private_use_chars(self, v):
    # CHECK 2: Private Use Area characters (typically from binary corruption)
    # These are characters in ranges that should never appear in normal text
    text_strip = v.text_strip
    if re.search(r'[\uE000-\uF8FF\uFFF0-\uFFFF]', text_strip):
        return 'fmt:private_use_chars'
    return None


def _rule_control_chars(self, v):
    # CHECK 3: Control characters (except common whitespace)
    # Characters 0x00-0x1F (except tab, newline, carriage return) and 0x7F-0x9F
    text_strip = v.text_strip
    if re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', text_strip):
        return 'fmt:control_chars'
    return None


def _rule_strange_char_ratio(self, v):
    # If more than 30% strange characters, it's likely corrupted
    text_strip = v.text_strip
    strange_chars = len(_STRANGE_CHAR_RE.findall(text_strip))
    if (len(text_strip) > 0 and strange_chars > len(text_strip) * 0.3
            and text_strip not in self._UI_GLYPH_TEXTS):
        return 'fmt:strange_char_ratio'
    return None


def _rule_low_alpha_ratio(self, v):
    # CHECK 5: Strings with very few alphabetic characters
    text_strip = v.text_strip
    if len(text_strip) > 3:
        alpha_count = sum(1 for ch in text_strip if ch.isalpha())
        # If less than 20% alphabetic and string is longer than 5 chars, likely binary
        if alpha_count < len(text_strip) * 0.2 and len(text_strip) > 5:
            return 'fmt:low_alpha_ratio'
    return None


def _rule_low_alpha_high_variety(self, v):
    # CHECK 5: Strings with very few alphabetic characters
    text_strip = v.text_strip
    if len(text_strip) > 3:
        alpha_count = sum(1 for ch in text_strip if ch.isalpha())
        # Low alpha ratio + high character variety = likely random/binary data
        # (Needs more than 8 characters, like the parser's copy of this rule: on a
        # four-character "啊！……" the variety ratio says nothing.)
        if alpha_count < len(text_strip) * 0.4 and len(text_strip) > 8:
            unique_chars = len(set(text_strip))
            if unique_chars > len(text_strip) * 0.7:
                return 'fmt:low_alpha_high_variety'
    return None


def _rule_rpyc_corruption_pattern(self, v):
    # CHECK 6: Detect specific patterns of rpyc corruption
    # Strings like "z�X�", "qu�p��", "@Bq#8W" - random looking with special chars
    text_strip = v.text_strip
    if len(text_strip) >= 3 and len(text_strip) <= 15:
        # Count chars outside every legitimate script range (Latin, Cyrillic,
        # CJK, Japanese, Korean, Hebrew, Arabic/Persian/Urdu). Replacement
        # chars, PUA, and random binary bytes are NOT in this set, so they
        # still count as "unusual" — but real CJK/RTL words no longer do.
        unusual_sequences = len(_UNUSUAL_CHAR_RE.findall(text_strip))
        ascii_letters = len(re.findall(r'[a-zA-Z]', text_strip))
        # If we have unusual chars and very few letters, skip
        if unusual_sequences >= 1 and ascii_letters <= 3:
            return 'fmt:rpyc_corruption_pattern'
    return None


def _rule_symbol_density(self, v):
    # Heuristic: If string is long and has high punctuation/symbol density, it's likely code/regex
    text_strip = v.text_strip
    if len(text_strip) > 20:
        # Ren'Py markup ([var], {tag}) and "?" / "*" are ordinary text, not
        # code symbols: count them out like the parser does.
        _sym_text = self._TAG_RE.sub('', self._VARIABLE_RE.sub('', text_strip))
        symbol_count = len(re.findall(r'[\\#\[\](){}|+^$]', _sym_text))
        if _sym_text and symbol_count > len(_sym_text) * 0.3:
            return 'fmt:symbol_density'
    return None


def _rule_format_placeholders_only(self, v):
    # Skip Python format strings like {:,}, {:3d}, {}, {}Attitude:{} {}
    # These are used for number/string formatting and should not be translated
    text_strip = v.text_strip
    if '{' in text_strip:
        # First strip Ren'Py text tags before counting format placeholders.
        # Tags like {b}, {/b}, {i}, {color=#fff}, {/color}, {size=20} etc.
        # are legitimate Ren'Py markup, NOT Python format placeholders.
        _renpy_tag_stripped = re.sub(
            r'\{/?(?:b|i|u|s|plain|color|font|size|cps|nw|fast|w|p|a|outlinecolor|alpha|k|rt|rb|image|space|vspace)(?:=[^}]*)?\}',
            '', text_strip
        )
        # Count ACTUAL format placeholders (not Ren'Py tags)
        format_count = len(self._FORMAT_PLACEHOLDER_RE.findall(_renpy_tag_stripped))
        if format_count >= 1:
            # Remove format placeholders and check remaining content
            remaining = self._FORMAT_PLACEHOLDER_RE.sub('', _renpy_tag_stripped).strip()
            # If remaining has no meaningful letters, skip
            if not re.search(r'[a-zA-ZçğıöşüÇĞIİÖŞÜа-яА-Яа-яА-Я]{3,}', remaining):
                return 'fmt:format_placeholders_only'
    return None


def _rule_format_placeholders_dominate(self, v):
    # Skip Python format strings like {:,}, {:3d}, {}, {}Attitude:{} {}
    # These are used for number/string formatting and should not be translated
    text_strip = v.text_strip
    if '{' in text_strip:
        # First strip Ren'Py text tags before counting format placeholders.
        # Tags like {b}, {/b}, {i}, {color=#fff}, {/color}, {size=20} etc.
        # are legitimate Ren'Py markup, NOT Python format placeholders.
        _renpy_tag_stripped = re.sub(
            r'\{/?(?:b|i|u|s|plain|color|font|size|cps|nw|fast|w|p|a|outlinecolor|alpha|k|rt|rb|image|space|vspace)(?:=[^}]*)?\}',
            '', text_strip
        )
        # Count ACTUAL format placeholders (not Ren'Py tags)
        format_count = len(self._FORMAT_PLACEHOLDER_RE.findall(_renpy_tag_stripped))
        if format_count >= 1:
            # Remove format placeholders and check remaining content
            remaining = self._FORMAT_PLACEHOLDER_RE.sub('', _renpy_tag_stripped).strip()
            # If format placeholders dominate the string, skip
            if format_count >= 2 and len(remaining) < 10:
                return 'fmt:format_placeholders_dominate'
    return None


def _rule_file_extension(self, v):
    # Skip file names/paths (fonts, images, audio, etc.)
    text_lower = v.text_lower
    if any(text_lower.endswith(ext) for ext in self.SKIP_FILE_EXTENSIONS):
        return 'fmt:file_extension'
    return None


def _rule_folder_prefix_path(self, v):
    # Skip paths starting with common folder names (case-insensitive for Linux)
    text_lower = v.text_lower
    if text_lower.startswith(('fonts/', 'images/', 'audio/', 'music/', 'sounds/', 
                               'gui/', 'screens/', 'script/', 'game/', 'tl/',
                               'video/', 'videos/', 'backgrounds/', 'sfx/', 'bgm/',
                               'cg/', 'bg/', 'movies/', 'sound/')):
        return 'fmt:folder_prefix_path'
    return None


def _rule_slash_path(self, v):
    # Skip paths with slashes (file paths like "fonts/something.otf")
    text_strip = v.text_strip
    if '/' in text_strip and ' ' not in text_strip:
        if self._FILE_PATH_SLASH_RE.match(text_strip):
            return 'fmt:slash_path'
    return None


def _rule_backslash_path(self, v):
    # Skip backslash paths (Windows style)
    text_strip = v.text_strip
    if '\\' in text_strip and ' ' not in text_strip:
        if self._FILE_PATH_BACKSLASH_RE.match(text_strip):
            return 'fmt:backslash_path'
    return None


def _rule_data_file_extension(self, v):
    # v2.8.13: Data-file references (json/xml/csv/txt/dat/sav/...) on
    # single-token strings — including non-ASCII asset stems that the
    # ASCII-only path regexes above cannot match ("img/キャラ.dat").
    text_strip = v.text_strip
    text_lower = v.text_lower
    if ' ' not in text_strip:
        if any(text_lower.endswith(ext) for ext in self.ASSET_DATA_EXTENSIONS):
            return 'fmt:data_file_extension'
    return None


def _rule_path_with_extension(self, v):
    # v2.8.13: Data-file references (json/xml/csv/txt/dat/sav/...) on
    # single-token strings — including non-ASCII asset stems that the
    # ASCII-only path regexes above cannot match ("img/キャラ.dat").
    text_strip = v.text_strip
    if ' ' not in text_strip:
        if ('/' in text_strip or '\\' in text_strip) and self._GENERIC_FILE_EXT_RE.search(text_strip):
            return 'fmt:path_with_extension'
    return None


def _rule_url(self, v):
    # Skip URLs (using cached pattern)
    text_lower = v.text_lower
    if self._URL_RE.match(text_lower):
        return 'fmt:url'
    return None


def _rule_hex_color(self, v):
    # Skip hex color codes (using cached pattern)
    text_strip = v.text_strip
    if self._HEX_COLOR_RE.match(text_strip):
        return 'fmt:hex_color'
    return None


def _rule_number(self, v):
    # Skip pure numbers (using cached pattern)
    text_strip = v.text_strip
    if self._NUMBER_RE.match(text_strip):
        return 'fmt:number'
    return None


def _rule_renpy_technical_term(self, v):
    # Skip Ren'Py technical terms - ONLY exact lowercase match
    # "history" -> skip, "History" -> translate (UI label)
    text_strip = v.text_strip
    if text_strip in self.RENPY_TECHNICAL_TERMS:
        return 'fmt:renpy_technical_term'
    return None


def _rule_python_constant(self, v):
    # v2.7.3: Python builtin constants as standalone text
    # "True", "False", "None" are NEVER translatable — they are Python keywords
    text_strip = v.text_strip
    if text_strip in ('True', 'False', 'None'):
        return 'fmt:python_constant'
    return None


def _rule_accept_dotted_ui_label(self, v):
    text_strip = v.text_strip
    _translatable_dotted_ui = {'Q.Save', 'Q.Load', 'Q.Menu', 'A.Save', 'A.Load', 'S.Save', 'S.Load'}
    if text_strip in _translatable_dotted_ui:
        return ACCEPT
    return None


def _rule_function_call(self, v):
    # Skip likely function calls or code-like literals
    text_strip = v.text_strip
    if self._FUNC_CALL_RE.match(text_strip):
        return 'fmt:function_call'
    return None


def _rule_negated_function_call(self, v):
    # Also skip 'not func_call()' patterns (negated code expressions)
    text_strip = v.text_strip
    if text_strip.startswith('not ') and self._FUNC_CALL_RE.match(text_strip[4:].strip()):
        return 'fmt:negated_function_call'
    return None


def _rule_module_attribute(self, v):
    # Skip module.attribute references
    text_strip = v.text_strip
    if self._MODULE_ATTR_RE.match(text_strip):
        return 'fmt:module_attribute'
    return None


def _rule_code_expression(self, v):
    # Skip code expressions: dotted access + subscript/comparison
    # e.g., tris.attr['SLU'] >= 3, GAME.mc.getTally('Job') or ...
    text_strip = v.text_strip
    if self._CODE_EXPR_RE.match(text_strip):
        return 'fmt:code_expression'
    return None


def _rule_key_value(self, v):
    # Skip key:value like config entries
    text_strip = v.text_strip
    if self._KEYVAL_RE.match(text_strip):
        return 'fmt:key_value'
    return None


def _rule_angle_placeholder_or_audio(self, v):
    # Skip angled placeholder markers like ⟦V000⟧ or audio commands like <silence 0.4>
    text_strip = v.text_strip
    if self._ANGLE_PLACEHOLDER_RE.search(text_strip) or self._ANGLE_AUDIO_CMD_RE.match(text_strip):
        return 'fmt:angle_placeholder_or_audio'
    return None


def _rule_glob_pattern(self, v):
    text_strip = v.text_strip
    _tag_stripped_for_glob = self._TAG_RE.sub('', text_strip)
    if '*' in _tag_stripped_for_glob and ('/' in _tag_stripped_for_glob or '\\' in _tag_stripped_for_glob):
        return 'fmt:glob_pattern'
    return None


def _rule_glob_double_star(self, v):
    text_strip = v.text_strip
    _tag_stripped_for_glob = self._TAG_RE.sub('', text_strip)
    if re.search(r'\*\*?/\*\*?', _tag_stripped_for_glob):
        return 'fmt:glob_double_star'
    return None


def _rule_dotted_identifier_path(self, v):
    # Skip module.attribute references (stricter: multiple dots or technical prefixes)
    text_strip = v.text_strip
    if re.match(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$', text_strip):
        return 'fmt:dotted_identifier_path'
    return None


def _rule_technical_dotted_prefix(self, v):
    text_lower = v.text_lower
    if text_lower.startswith(('renpy.', 'config.', 'gui.', '_.')):
        return 'fmt:technical_dotted_prefix'
    return None


def _rule_question_mark_placeholder(self, v):
    # Skip question-mark placeholders like ?V000? ?T000?
    text_strip = v.text_strip
    if self._QMARK_PLACEHOLDER_RE.search(text_strip):
        return 'fmt:question_mark_placeholder'
    return None


def _rule_config_version(self, v):
    # Skip obvious config/version placeholders that should remain untouched
    text_strip = v.text_strip
    if "config.version" in text_strip or "[config." in text_strip:
        return 'fmt:config_version'
    return None


def _rule_snake_case(self, v):
    # Skip snake_case identifiers (using cached pattern)
    text_strip = v.text_strip
    if self._SNAKE_CASE_RE.match(text_strip):
        return 'fmt:snake_case'
    return None


def _rule_screaming_snake_case(self, v):
    # Skip SCREAMING_SNAKE_CASE constants (using cached pattern)
    text_strip = v.text_strip
    if self._SCREAMING_SNAKE_RE.match(text_strip):
        return 'fmt:screaming_snake_case'
    return None


def _rule_underscore_identifier(self, v):
    # v2.8.17: Skip any underscore-joined identifier token (mixed case)
    # e.g. u2_Fire_And_Ice, alt_K_RETURN — code identifiers, never text.
    text_strip = v.text_strip
    if self._IDENTIFIER_WITH_UNDERSCORE_RE.match(text_strip):
        return 'fmt:underscore_identifier'
    return None


def _rule_camel_case(self, v):
    # v2.8.13: Skip camelCase identifiers (using cached pattern)
    # e.g. getUserName, playIntro — code identifiers, not UI text.
    text_strip = v.text_strip
    if self._CAMEL_CASE_RE.match(text_strip):
        return 'fmt:camel_case'
    return None


def _rule_dotted_data_key(self, v):
    text_strip = v.text_strip
    if self._DOTTED_KEY_RE.match(text_strip):
        return 'fmt:dotted_data_key'
    return None


def _rule_wrapped_heading(self, v):
    # v2.8.13: Skip wrapped section headings on single-token strings,
    # e.g. "---Drops---", "===TITLE===", "~~separator~~". These are
    # menu/section dividers, not translatable dialogue. Requires 2+
    # repeats of the same non-alphanumeric wrapper character on BOTH
    # ends, so em-dash dialogue ("—Wait—", "— What?") is untouched.
    text_strip = v.text_strip
    if self._is_wrapped_heading(text_strip):
        return 'fmt:wrapped_heading'
    return None


def _rule_game_save_id(self, v):
    # Skip save identifiers like "GameName-1234567890" (using cached pattern)
    text_strip = v.text_strip
    if self._GAME_SAVE_ID_RE.match(text_strip):
        return 'fmt:game_save_id'
    return None


def _rule_version_string(self, v):
    # Skip version strings (using cached pattern)
    text_lower = v.text_lower
    if self._VERSION_RE.match(text_lower):
        return 'fmt:version_string'
    return None


def _rule_markup_only(self, v):
    text_strip = v.text_strip
    stripped_of_tags = self._TAG_RE.sub('', text_strip)
    stripped_of_vars = self._VARIABLE_RE.sub('', stripped_of_tags)
    if not stripped_of_vars.strip():
        return 'fmt:markup_only'
    return None


def _rule_python_condition(self, v):
    # =================================================================
    # v2.7.3: Additional False-Positive Guards (from crash analysis)
    # =================================================================

    # --- PYTHON CONDITION STRINGS ---
    # Pattern: 'var_name' in obj.attr  /  'reactor activated' in GAME.mc.done
    # These are game logic conditions that MUST NOT be translated.
    text_strip = v.text_strip
    if self._PYTHON_CONDITION_RE.match(text_strip):
        return 'fmt:python_condition'
    return None


def _rule_dotted_in_list(self, v):
    # --- DOTTED PATH + IN [LIST] ---
    # Pattern: GAME.hour in [18,19,20], GAME.getStarSys().ID in ['X']
    text_strip = v.text_strip
    if self._DOTTED_IN_RE.match(text_strip):
        return 'fmt:dotted_in_list'
    return None


def _rule_dotted_compare(self, v):
    # --- DOTTED PATH + COMPARISON/MODULO ---
    # Pattern: GAME.day%5 == 0, GAME.hour < 18
    text_strip = v.text_strip
    if self._DOTTED_COMPARE_RE.match(text_strip):
        return 'fmt:dotted_compare'
    return None


def _rule_list_comprehension(self, v):
    # --- LIST COMPREHENSION ---
    # Pattern: [x >= 70 for x in bot.skills.values()].count(True) >= 3
    text_strip = v.text_strip
    if self._LIST_COMPREHENSION_RE.search(text_strip):
        return 'fmt:list_comprehension'
    return None


def _rule_bracket_method_call(self, v):
    # --- METHOD CALL ON BRACKET/PAREN RESULT ---
    # Pattern: ].count(True), ).items(), ).ID
    text_strip = v.text_strip
    if self._BRACKET_METHOD_RE.search(text_strip) and '.' in text_strip:
        return 'fmt:bracket_method_call'
    return None


def _rule_code_logic_dotted(self, v):
    # --- CODE LOGIC WITH DOTTED ACCESS ---
    # Pattern: not GAME.questSys.isDone('QID_...')
    #          khelara not in GAME.crew
    #          GAME.hour < 18 and GAME.questSys.isDone(...)
    # IMPORTANT: Require at least one dotted path (obj.attr) to avoid
    # catching natural language like "Getting in Shape"
    # A real obj.attr path, not a sentence's full stop: "Maybe in time.",
    # "Keep in mind." and "But in the end, ..." are dialogue.
    text_strip = v.text_strip
    if self._CODE_LOGIC_RE.match(text_strip) and self._DOTTED_NAME_RE.search(text_strip):
        return 'fmt:code_logic_dotted'
    return None


def _rule_dotted_ref_with_operator(self, v):
    text_strip = v.text_strip
    dot_refs = re.findall(r'[A-Za-z_]\w{2,}\.\w+', text_strip)
    if len(dot_refs) >= 1 and re.search(r'\b(?:and|or|not)\b|[<>=!]=|(?<![<>])[<>](?![<>])', text_strip):
        return 'fmt:dotted_ref_with_operator'
    return None


def _rule_short_all_caps_term(self, v):
    # --- SHORT ALL_CAPS GAME TERMS ---
    # Pattern: NOT, REP, INT, CON, STR, DEX, TEC (game stat abbreviations)
    # These are 2-6 uppercase letters, commonly used as skill/stat identifiers.
    # EXCLUSION: Common English words that SHOULD be translated when Title Case is used
    # but are game tokens when ALL_CAPS. We only skip pure ALL_CAPS 2-6 char strings.
    text_strip = v.text_strip
    if self._SHORT_ALL_CAPS_RE.match(text_strip):
        # Safety: allow very common English words even in ALL_CAPS
        # "OK", "NO" are valid UI labels, but "NOT", "REP", "STR" etc. are game stats
        _caps_translate_whitelist = {
            'OK', 'NO', 'ON', 'UP', 'GO', 'OR', 'AN', 'IF', 'BY', 'IN', 'IS', 'DO',
            'YES', 'YEP', 'YEA', 'NAH', 'HI', 'HEY', 'BYE', 'AH', 'OH', 'AW', 'OW',
            'EW', 'OOH', 'AAH', 'HMM', 'HM', 'UM', 'UH', 'WOW', 'YAY', 'BOO', 'YO',
            'WHO', 'WHY', 'HOW', 'HUH', 'EH', 'WAIT', 'STOP', 'HELP', 'COME', 'LOOK',
            'WHAT', 'SURE', 'FINE', 'DONE', 'NEXT', 'BACK', 'AWAY', 'HERE', 'OVER',
            'LEFT', 'GOOD', 'AT', 'TO', 'ME', 'HE', 'SHE', 'US', 'SO', 'AS', 'AM',
            'BE', 'IT', 'WE', 'MY', 'HIS', 'HER', 'OUR', 'ITS',
            # v2.8.8: Difficulty levels & common game UI (false positives)
            'EASY', 'NORMAL', 'HARD', 'MEDIUM', 'CUM', 'SEX', 'ASS',
            'NEW', 'OLD', 'TOP', 'BEST', 'FAST', 'SLOW', 'HIGH', 'LOW',
            'BIG', 'HOT', 'WET', 'DRY', 'FUN', 'CUT', 'RUN', 'FLY',
            'DAY', 'NIGHT', 'SUN', 'MOON', 'SKY', 'SEA',
            'MAN', 'WOMAN', 'BOY', 'GIRL', 'GUY', 'LAD',
            'RED', 'BLUE', 'GREEN', 'PINK', 'GOLD', 'DARK', 'LIGHT',
            'FREE', 'OPEN', 'CLOSE', 'LOCK', 'SAVE', 'LOAD', 'PLAY',
            'MAIN', 'MENU', 'EXIT', 'QUIT', 'HOME', 'PAGE', 'FILE',
            'SIZE', 'TEXT', 'FONT', 'SOUL', 'LIFE', 'LOVE', 'HATE',
            'TRUE', 'FALSE', 'MALE', 'FEMALE', 'BOTH',
            'POV',
            'ALL', 'ANY', 'SOME', 'MANY', 'FEW', 'MORE', 'LESS',
            'WIN', 'LOSE', 'DRAW', 'SHOT', 'HIT', 'KILL', 'DIE',
            'GET', 'SET', 'PUT', 'LET', 'ASK', 'TALK'
        }
        if text_strip not in _caps_translate_whitelist:
            return 'fmt:short_all_caps_term'
    return None


def _rule_format_template(self, v):
    # --- FORMAT STRING TEMPLATES ---
    # Pattern: "Track: {} | Dist: {}".format(race.ground, race.laps)
    text_strip = v.text_strip
    if self._FORMAT_TEMPLATE_RE.search(text_strip):
        return 'fmt:format_template'
    return None


def _rule_quoted_identifier_expression(self, v):
    # --- PYTHON EXPRESSION WITH SINGLE-QUOTED IDENTIFIERS ---
    # Strings that start with a single-quoted identifier followed by code operators
    # e.g., 'exemption_talk' in moira.done → missed by _PYTHON_CONDITION_RE if multiline
    text_strip = v.text_strip
    if text_strip.startswith("'") and re.match(r"^'[\w.]+'", text_strip):
        # If the rest contains code-like pattern, skip
        rest = re.sub(r"^'[\w.]+'", '', text_strip).strip()
        if rest and re.match(r'^(?:in\b|not\b|and\b|or\b|==|!=|>=|<=|>|<)', rest):
            return 'fmt:quoted_identifier_expression'
    return None


def _rule_character_code_parameter(self, v):
    # =================================================================
    # v2.8.3: Ren'Py-Specific False Positive Guards
    # =================================================================

    # --- CHARACTER CODE PARAMETER STRINGS ---
    # Pattern: who_prefix="[", what_suffix=")", voice_tag="eileen_voice"
    # These are code parameters inside Character() definitions — NOT translatable
    text_strip = v.text_strip
    if self._CHAR_CODE_PARAM_RE.search(text_strip):
        return 'fmt:character_code_parameter'
    return None


def _rule_gui_font_assignment(self, v):
    # --- GUI FONT/CONFIG ASSIGNMENTS ---
    # Pattern: define gui.text_font = "Noto Sans.ttf", config.window_title = "..."
    # Font paths and config settings are NOT translatable text
    text_strip = v.text_strip
    if self._GUI_FONT_ASSIGN_RE.search(text_strip):
        return 'fmt:gui_font_assignment'
    return None


def _rule_image_tag_reference(self, v):
    # --- IMAGE TAG REFERENCES ---
    # Pattern: image="char_eileen" in Character definition
    # Image tags are asset references, NOT translatable
    text_strip = v.text_strip
    if self._IMAGE_TAG_REF_RE.search(text_strip):
        return 'fmt:image_tag_reference'
    return None


FORMATTER_RULES = (
    FilterRule('_rule_empty', _rule_empty, ('fmt:empty',), accept=False),
    FilterRule('_rule_regex_syntax_or_escape', _rule_regex_syntax_or_escape, ('fmt:regex_syntax_or_escape',), accept=False),
    FilterRule('_rule_underscore_prefix', _rule_underscore_prefix, ('fmt:underscore_prefix',), accept=False),
    FilterRule('_rule_file_index_00', _rule_file_index_00, ('fmt:file_index_00',), accept=False),
    FilterRule('_rule_shader_glsl', _rule_shader_glsl, ('fmt:shader_glsl',), accept=False),
    FilterRule('_rule_python_code', _rule_python_code, ('fmt:python_code',), accept=False),
    FilterRule('_rule_string_concat', _rule_string_concat, ('fmt:string_concat',), accept=False),
    FilterRule('_rule_attr_plus_concat', _rule_attr_plus_concat, ('fmt:attr_plus_concat',), accept=False),
    FilterRule('_rule_builtin_call', _rule_builtin_call, ('fmt:builtin_call',), accept=False),
    FilterRule('_rule_path_concat', _rule_path_concat, ('fmt:path_concat',), accept=False),
    FilterRule('_rule_url', _rule_url, ('fmt:url',), accept=False),
    FilterRule('_rule_hex_color', _rule_hex_color, ('fmt:hex_color',), accept=False),
    FilterRule('_rule_number', _rule_number, ('fmt:number',), accept=False),
    FilterRule('_rule_file_extension', _rule_file_extension, ('fmt:file_extension',), accept=False),
    FilterRule('_rule_folder_prefix_path', _rule_folder_prefix_path, ('fmt:folder_prefix_path',), accept=False),
    FilterRule('_rule_slash_path', _rule_slash_path, ('fmt:slash_path',), accept=False),
    FilterRule('_rule_backslash_path', _rule_backslash_path, ('fmt:backslash_path',), accept=False),
    FilterRule('_rule_data_file_extension', _rule_data_file_extension, ('fmt:data_file_extension',), accept=False),
    FilterRule('_rule_path_with_extension', _rule_path_with_extension, ('fmt:path_with_extension',), accept=False),
    FilterRule('_rule_renpy_technical_term', _rule_renpy_technical_term, ('fmt:renpy_technical_term',), accept=False),
    FilterRule('_rule_python_constant', _rule_python_constant, ('fmt:python_constant',), accept=False),
    FilterRule('_rule_single_technical_word', _rule_single_technical_word, ('fmt:single_technical_word',), accept=False),
    FilterRule('_rule_cli_argument', _rule_cli_argument, ('fmt:cli_argument',), accept=False),
    FilterRule('_rule_format_placeholders_only', _rule_format_placeholders_only, ('fmt:format_placeholders_only',), accept=False),
    FilterRule('_rule_format_placeholders_dominate', _rule_format_placeholders_dominate, ('fmt:format_placeholders_dominate',), accept=False),
    FilterRule('_rule_markup_only_no_words', _rule_markup_only_no_words, ('fmt:markup_only_no_words',), accept=False),
    FilterRule('_rule_replacement_char', _rule_replacement_char, ('fmt:replacement_char',), accept=False),
    FilterRule('_rule_private_use_chars', _rule_private_use_chars, ('fmt:private_use_chars',), accept=False),
    FilterRule('_rule_control_chars', _rule_control_chars, ('fmt:control_chars',), accept=False),
    FilterRule('_rule_strange_char_ratio', _rule_strange_char_ratio, ('fmt:strange_char_ratio',), accept=False),
    FilterRule('_rule_low_alpha_ratio', _rule_low_alpha_ratio, ('fmt:low_alpha_ratio',), accept=False),
    FilterRule('_rule_low_alpha_high_variety', _rule_low_alpha_high_variety, ('fmt:low_alpha_high_variety',), accept=False),
    FilterRule('_rule_rpyc_corruption_pattern', _rule_rpyc_corruption_pattern, ('fmt:rpyc_corruption_pattern',), accept=False),
    FilterRule('_rule_symbol_density', _rule_symbol_density, ('fmt:symbol_density',), accept=False),
    FilterRule('_rule_accept_dotted_ui_label', _rule_accept_dotted_ui_label, (), accept=True),
    FilterRule('_rule_function_call', _rule_function_call, ('fmt:function_call',), accept=False),
    FilterRule('_rule_negated_function_call', _rule_negated_function_call, ('fmt:negated_function_call',), accept=False),
    FilterRule('_rule_module_attribute', _rule_module_attribute, ('fmt:module_attribute',), accept=False),
    FilterRule('_rule_code_expression', _rule_code_expression, ('fmt:code_expression',), accept=False),
    FilterRule('_rule_key_value', _rule_key_value, ('fmt:key_value',), accept=False),
    FilterRule('_rule_angle_placeholder_or_audio', _rule_angle_placeholder_or_audio, ('fmt:angle_placeholder_or_audio',), accept=False),
    FilterRule('_rule_glob_pattern', _rule_glob_pattern, ('fmt:glob_pattern',), accept=False),
    FilterRule('_rule_glob_double_star', _rule_glob_double_star, ('fmt:glob_double_star',), accept=False),
    FilterRule('_rule_dotted_identifier_path', _rule_dotted_identifier_path, ('fmt:dotted_identifier_path',), accept=False),
    FilterRule('_rule_technical_dotted_prefix', _rule_technical_dotted_prefix, ('fmt:technical_dotted_prefix',), accept=False),
    FilterRule('_rule_question_mark_placeholder', _rule_question_mark_placeholder, ('fmt:question_mark_placeholder',), accept=False),
    FilterRule('_rule_config_version', _rule_config_version, ('fmt:config_version',), accept=False),
    FilterRule('_rule_snake_case', _rule_snake_case, ('fmt:snake_case',), accept=False),
    FilterRule('_rule_screaming_snake_case', _rule_screaming_snake_case, ('fmt:screaming_snake_case',), accept=False),
    FilterRule('_rule_underscore_identifier', _rule_underscore_identifier, ('fmt:underscore_identifier',), accept=False),
    FilterRule('_rule_camel_case', _rule_camel_case, ('fmt:camel_case',), accept=False),
    FilterRule('_rule_dotted_data_key', _rule_dotted_data_key, ('fmt:dotted_data_key',), accept=False),
    FilterRule('_rule_wrapped_heading', _rule_wrapped_heading, ('fmt:wrapped_heading',), accept=False),
    FilterRule('_rule_game_save_id', _rule_game_save_id, ('fmt:game_save_id',), accept=False),
    FilterRule('_rule_version_string', _rule_version_string, ('fmt:version_string',), accept=False),
    FilterRule('_rule_markup_only', _rule_markup_only, ('fmt:markup_only',), accept=False),
    FilterRule('_rule_python_condition', _rule_python_condition, ('fmt:python_condition',), accept=False),
    FilterRule('_rule_dotted_in_list', _rule_dotted_in_list, ('fmt:dotted_in_list',), accept=False),
    FilterRule('_rule_dotted_compare', _rule_dotted_compare, ('fmt:dotted_compare',), accept=False),
    FilterRule('_rule_list_comprehension', _rule_list_comprehension, ('fmt:list_comprehension',), accept=False),
    FilterRule('_rule_bracket_method_call', _rule_bracket_method_call, ('fmt:bracket_method_call',), accept=False),
    FilterRule('_rule_code_logic_dotted', _rule_code_logic_dotted, ('fmt:code_logic_dotted',), accept=False),
    FilterRule('_rule_dotted_ref_with_operator', _rule_dotted_ref_with_operator, ('fmt:dotted_ref_with_operator',), accept=False),
    FilterRule('_rule_short_all_caps_term', _rule_short_all_caps_term, ('fmt:short_all_caps_term',), accept=False),
    FilterRule('_rule_format_template', _rule_format_template, ('fmt:format_template',), accept=False),
    FilterRule('_rule_quoted_identifier_expression', _rule_quoted_identifier_expression, ('fmt:quoted_identifier_expression',), accept=False),
    FilterRule('_rule_character_code_parameter', _rule_character_code_parameter, ('fmt:character_code_parameter',), accept=False),
    FilterRule('_rule_gui_font_assignment', _rule_gui_font_assignment, ('fmt:gui_font_assignment',), accept=False),
    FilterRule('_rule_image_tag_reference', _rule_image_tag_reference, ('fmt:image_tag_reference',), accept=False),
)
