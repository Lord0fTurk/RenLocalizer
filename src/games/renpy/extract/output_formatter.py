"""
Output Formatter
===============

Formats translation results into Ren'Py translate block format.
"""

import logging
import hashlib
from typing import List, Dict, TYPE_CHECKING, Optional
import re

from src.games.renpy.constants import SPEAKER_CALL_PATTERN
from src.games.renpy.extract.formatter_rules import FORMATTER_RULES
from src.games.renpy.extract.text_filter import (  # noqa: F401  (re-exported: the parser and tests import them from here)
    LEGIT_SCRIPT_RANGES,
    UI_GLYPH_CHARS,
    is_wrapped_heading,
    matching_rules,
    run_rules,
)

if TYPE_CHECKING:
    pass

_SPEAKER_CALL_RE = re.compile(SPEAKER_CALL_PATTERN)


def is_speaker_call(who: Optional[str]) -> bool:
    """True for a speaker written as a call, such as Character("???", kind=eve)."""
    return bool(who) and _SPEAKER_CALL_RE.fullmatch(str(who).strip()) is not None


def format_renpy_speaker(who: Optional[str]) -> str:
    """Format character/speaker name for Ren'Py script dialogue.
    
    If who is empty, returns empty string.
    If who is already enclosed in quotes, returns who as-is.
    If who is a valid Python identifier or dotted identifier (e.g., 'e', 'm', 'Student.npc'),
    and not a reserved Ren'Py keyword, returns who unquoted.
    Otherwise (e.g., '???', 'Old Man', '123', 'define'), wraps who in double quotes.
    """
    if not who:
        return ""
    who_str = str(who).strip()
    if not who_str:
        return ""
    if len(who_str) >= 2 and who_str[0] == who_str[-1] and who_str[0] in ('"', "'"):
        return who_str
    if _SPEAKER_CALL_RE.fullmatch(who_str):
        return who_str  # Character("???", kind=eve): an expression, not a name
    renpy_keywords = {
        'label', 'scene', 'show', 'hide', 'with', 'call', 'jump', 'return',
        'play', 'stop', 'queue', 'pause', 'pass', 'define', 'default', 'init',
        'style', 'image', 'transform', 'python', 'if', 'elif', 'else', 'while',
        'for', 'renpy', 'nvl', 'voice', 'camera', 'window', 'frame', 'screen',
        'bar', 'vbar', 'viewport', 'add', 'use', 'has', 'on', 'key', 'timer',
        'input', 'sound', 'music', 'audio'
    }
    if who_str.lower() in renpy_keywords:
        return f'"{who_str}"'
    if all(part.isidentifier() for part in who_str.split('.')):
        return who_str
    return f'"{who_str}"'


class RenPyOutputFormatter:
    #: Language the translations are in (code or Ren'Py name); lets the glossary
    #: capitalise by that language's rules. None = language-neutral rules.
    target_language: Optional[str] = None

    def apply_glossary(self, text: str, glossary: dict, original_text: str = None) -> str:
        """
        Glossary'deki terimleri öncelik sırasına göre (uzun terim önce) metin içinde değiştirir.
        """
        from src.glossary.glossary_manager import GlossaryManager
        return GlossaryManager.apply_glossary(
            text, glossary, original_text=original_text, target_language=self.target_language
        )
    
    # File extensions that should never be translated
    SKIP_FILE_EXTENSIONS = (
        '.otf', '.ttf', '.woff', '.woff2',  # Fonts
        '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.ico',  # Images
        '.mp3', '.ogg', '.wav', '.flac', '.aac', '.m4a',  # Audio
        '.mp4', '.webm', '.avi', '.mkv', '.mov',  # Video
        '.rpy', '.rpyc', '.rpa',  # Ren'Py files
        '.py',  # Only Python source should be skipped
    )

    # v2.8.13: Data-file extensions commonly shipped beside Ren'Py games
    # (save files, config dumps, music tracker formats, layered-artwork
    # sources). Checked only on single-token strings so that dialogue
    # mentioning a file name in a sentence is still translated.
    ASSET_DATA_EXTENSIONS = (
        '.json', '.xml', '.csv', '.txt', '.dat', '.sav',
        '.mid', '.midi', '.psd',
    )
    
    # Ren'Py technical terms that should never be translated
    # NOTE: Only lowercase terms here - Title Case like "History" are valid UI labels
    RENPY_TECHNICAL_TERMS = {
        # Screen elements & style identifiers (always lowercase in code)
        'say', 'window', 'namebox', 'choice', 'quick', 'navigation',
        'return_button', 'page_label', 'page_label_text', 'slot',
        'slot_time_text', 'slot_name_text', 'save_delete', 'pref',
        'radio', 'check', 'slider', 'tooltip_icon', 'tooltip_frame',
        'dismiss', 'history_name', 'color',  # Note: removed 'history', 'help' - valid UI labels
        'confirm_prompt', 'notify',
        'nvl_window', 'nvl_button', 'medium', 'touch', 'small',
        'replay_locked',
        # Style & layout properties
        'show', 'hide', 'unicode', 'center',
        'top', 'bottom', 'true', 'false', 'none', 'null', 'auto',
        # Common screen/action identifiers
        'add_post', 'card', 'money_get', 'money_pay', 'mp',
        'pass_time', 'rel_down', 'rel_up',
        # Input/output
        'input', 'output', 'default', 'value',
        # Common config/variable names
        'id', 'name', 'type', 'style', 'action', 'hovered', 'unhovered',
        'selected', 'insensitive', 'activate', 'alternate',
        # Common technical single words
        'idle', 'hover', 'focus', 'selected_idle',
        'selected_hover', 'selected_focus', 'selected_insensitive',
        # Transitions & Motion
        'dissolve', 'fade', 'pixellate', 'move', 'moveinright', 'moveoutright',
        'moveinleft', 'moveoutleft', 'moveintop', 'moveouttop', 'moveinbottom', 'moveoutbottom',
        'inright', 'inleft', 'intop', 'inbottom', 'outright', 'outleft', 'outtop', 'outbottom',
        'wiperight', 'wipeleft', 'wipeup', 'wipedown',
        'slideright', 'slideleft', 'slideup', 'slidedown',
        'slideawayright', 'slideawayleft', 'slideawayup', 'slideawaydown',
        'irisout', 'irisin', 'pushright', 'pushleft', 'pushup', 'pushdown',
        'zoom', 'alpha', 'xalign', 'yalign', 'xpos', 'ypos', 'xanchor', 'yanchor',
        'xzoom', 'yzoom', 'rotate', 'around', 'align', 'pos', 'anchor',
        'rgba', 'rgb', 'hex', 'matrix', 'linear', 'ease', 'easein', 'easeout',
        'xsize', 'ysize', 'xminimum', 'yminimum', 'xmaximum', 'ymaximum',
        'xfill', 'yfill', 'xoffset', 'yoffset', 'spacing', 'padding', 'margin',
        'crop', 'corner1', 'corner2', 'subpixel', 'rotate_pad', 'matrixcolor',
        'blur', 'nearest', 'fit', 'tile', 'xtile', 'ytile', 'events', 'zpos', 'depth',
        'line_leading', 'line_spacing', 'text_align', 'textalign', 'justify',
        'kerning', 'hinting', 'antialias', 'adjust_spacing', 'vertical',
        # Engine Keywords & Screen Language
        'ascii', 'eval', 'exec', 'latin', 'western', 'greedy', 'freetype',
        'narrator', 'fixed', 'grid', 'viewport', 'vpgrid', 'canvas',
        'layeredimage', 'transform', 'camera', 'expression', 'assert',
        'hotspot', 'hotbar', 'areapicker', 'drag', 'draggroup', 'showif',
        'after_load', 'after_warp', 'before_main_menu', 'splashscreen',
        'config', 'preferences', 'gui', 'persistent',
        'scene', 'with', 'at', 'behind', 'as', 'onlayer', 'zorder',
        'parallel', 'block', 'contains', 'pause', 'repeat', 'function',
        'return', 'screen', 'label', 'menu', 'init', 'call', 'jump',
        'python', 'define', 'image', 'sound', 'music', 'audio', 'voice',
        'textbutton', 'imagebutton', 'mousearea', 'nearrect',
        'hbox', 'vbox', 'vbar', 'transclude', 'testcase',
        'nvl', 'elif', 'outlines',
        'vscroller', 'hscroller', 'button',
        'zsync', 'zsyncmake', 'rpu', 'ecdsa', 'rsa', 'bbcode', 'markdown',
        'utf8', 'latin1',
        # Built-in Actions & Special Properties
        'showscreen', 'hidescreen', 'togglescreen', 'setvariable', 'togglevariable',
        'setscreenvariable', 'togglescreenvariable', 'filesave', 'fileload',
        'filedelete', 'filepage', 'fileaction', 'filepagenext', 'filepageprevious',
        'quicksave', 'quickload', 'mainmenu', 'quit', 'openurl', 'nullaction',
        'selectedif', 'sensitiveif', 'showtransient', 'hidetransient',
        'group', 'attribute', 'always', 'offer', 'side', 'hstack', 'vstack',
    }
    
    # Pre-compiled regex patterns for performance (class-level caching)
    _FORMAT_PLACEHOLDER_RE = re.compile(r'\{[^}]*\}')
    # A Ren'Py interpolation holds a Python expression, which never contains a
    # bare space — so `[Sleep until the next morning]` (an escaped menu label
    # that reaches us unescaped) is display text, not a variable. Matching it
    # as one made the 'nothing but markup' checks below drop the whole label.
    _VARIABLE_RE = re.compile(r'\[[^\[\]\s]+\]')
    _DISAMBIGUATION_RE = re.compile(r'\{#[^}]+\}')
    _TAG_RE = re.compile(r'\{[^{}]*\}')
    _URL_RE = re.compile(r'^(https?://|ftp://|mailto:|www\.)')
    _HEX_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{3,8}$')
    _NUMBER_RE = re.compile(r'^-?\d+\.?\d*$')
    # obj.method(...) dahil. The name is an identifier chain and the "(" follows it
    # directly: "Ahhh...(thought)" and "Wow (Why?)" are dialogue, not calls.
    _FUNC_CALL_RE = re.compile(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\(.*\)$')
    _MODULE_ATTR_RE = re.compile(r'^[A-Za-z_]\w*\.[A-Za-z_]\w*$')
    _KEYVAL_RE = re.compile(r'^[A-Za-z0-9_\-]+\s*:\s*[A-Za-z0-9_\-]+$')
    # Code expression detection: dotted access + subscript/comparison/boolean
    # Catches: tris.attr['SLU'] >= 3, GAME.mc.getTally('Job') or ..., obj.isAt() in [...]
    _CODE_EXPR_RE = re.compile(
        r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'    # obj.attr.method start (not "Ahhh...")
        r'(?:\[.*?\]|\(.*?\))'               # followed by subscript or call
        r'(?:\s*(?:>=|<=|==|!=|>|<|\band\b|\bor\b|\bnot\b|\bin\b)\s*.+)?$'  # optional comparison
    )
    _SNAKE_CASE_RE = re.compile(r'^[a-z][a-z0-9]*(_[a-z0-9]+)+$')
    _SCREAMING_SNAKE_RE = re.compile(r'^[A-Z][A-Z0-9]*(_[A-Z0-9]+)+$')
    # v2.8.17: Any underscore-joined identifier token (mixed case), e.g.
    # u2_Fire_And_Ice, alt_K_RETURN, meta_K_LEFT — code identifiers, never text.
    # Supersets _SNAKE_CASE_RE (lower) and _SCREAMING_SNAKE_RE (upper).
    _IDENTIFIER_WITH_UNDERSCORE_RE = re.compile(r'^[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+$')
    # v2.8.13: camelCase identifiers (getUserName, playIntro) — code, not text.
    # Safety-net parity with the parser's is_meaningful_text() camelCase check.
    _CAMEL_CASE_RE = re.compile(r'^[a-z][a-zA-Z0-9]*[A-Z][a-zA-Z0-9]*$')
    # One-character UI labels (page/next buttons). Same set as the parser's
    # single-character exception, minus brackets that are Ren'Py syntax.
    _UI_GLYPH_TEXTS = frozenset(c for c in UI_GLYPH_CHARS if c not in '{}[]()')
    # Dotted data keys with no spaces and 2+ dots, numeric segments included:
    # park.exercise.7.mc_leave, kitchen.easy.1.wife, objective.phase.0. They
    # key text tables; the _MODULE_ATTR_RE rule only knew two identifier segments.
    _DOTTED_KEY_RE = re.compile(r'^[a-z][a-z0-9_\-]*(?:\.[A-Za-z0-9_\-]+){2,}$')
    # v2.8.13: Generic file-extension suffix used together with a path
    # separator to catch asset references whose stems use non-ASCII
    # characters (e.g. "img/キャラ.dat"), which the ASCII-only path
    # regexes above cannot match.
    _GENERIC_FILE_EXT_RE = re.compile(r'\.[A-Za-z0-9]{2,5}$')
    _GAME_SAVE_ID_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*-\d+$')
    _VERSION_RE = re.compile(r'^v?\d+\.\d+(\.\d+)?([a-z])?$')
    _FILE_PATH_SLASH_RE = re.compile(r'^[a-zA-Z0-9_/.\-]+$')
    _FILE_PATH_BACKSLASH_RE = re.compile(r'^[a-zA-Z0-9_\\\.\-]+$')
    _ANGLE_PLACEHOLDER_RE = re.compile(r'[\u27e6\u27e7]')  # ⟦placeholder⟧ gibi
    _ANGLE_AUDIO_CMD_RE = re.compile(r'^\s*<[a-zA-Z0-9_.\s]+>\s*$')  # <silence 0.4>, <from 2.0> gibi
    _QMARK_PLACEHOLDER_RE = re.compile(r'\?[A-Za-z]\d{3}\?')  # ?V000? ?T000? vb.
    # v2.7.3: Python condition pattern — 'var_name' in obj.attr (multi-word support)
    # Now handles: 'reactor activated' in GAME.mc.done (spaces inside quotes)
    _PYTHON_CONDITION_RE = re.compile(
        r"""^\s*['"][^'"]+['"]\s+(?:not\s+)?in\s+[A-Za-z_]\w*\.\w+"""
    )
    # v2.7.3: Code logic with dotted access — not GAME.x.y(), khelara not in GAME.crew
    # obj.attr / GAME.questSys.isDone: a dot between two identifier characters.
    _DOTTED_NAME_RE = re.compile(r'[A-Za-z_]\w*\.[A-Za-z_]\w*')
    _CODE_LOGIC_RE = re.compile(
        r'^\s*(?:not\s+)?[A-Za-z_][\w.]*(?:\([^)]*\))?'
        r'\s+(?:not\s+)?in\s+[A-Za-z_][\w.]*'
    )
    # v2.7.3: Dotted path IN list — GAME.hour in [18,19], GAME.getStarSys().ID in ['X']
    _DOTTED_IN_RE = re.compile(
        r'^\s*[A-Za-z_][\w.]*(?:\([^)]*\))?(?:\.[A-Za-z_]\w*)*\s+(?:not\s+)?in\s+\['
    )
    # v2.7.3: Dotted path + comparison/modulo — GAME.day%5 == 0, GAME.hour < 18
    _DOTTED_COMPARE_RE = re.compile(
        r'^\s*[A-Za-z_][\w.]*(?:\([^)]*\))?(?:\.[A-Za-z_]\w*)*[%\s]*(?:==|!=|>=|<=|<|>)'
    )
    # v2.7.3: List comprehension — [x >= 70 for x in items]
    _LIST_COMPREHENSION_RE = re.compile(
        r'\[.*\bfor\s+\w+\s+in\b.*\]'
    )
    # v2.7.3: Method call on bracket/paren result — ].count(True), ).items()
    _BRACKET_METHOD_RE = re.compile(
        r'[\]\)]\s*\.\w+\s*\('
    )
    # v2.7.3: Short ALL_CAPS game terms (2-6 pure uppercase letters)
    _SHORT_ALL_CAPS_RE = re.compile(r'^[A-Z]{2,6}$')
    # v2.7.3: Format string templates: "...".format(...)
    _FORMAT_TEMPLATE_RE = re.compile(r'"[^"]*"\s*\.format\s*\(')
    
    # v2.8.3: Ren'Py-specific false positive patterns (from official docs research)
    # Character definition code strings that are NOT translatable
    _CHAR_CODE_PARAM_RE = re.compile(
        r'(?:who_prefix|what_suffix|who_suffix|what_prefix|voice_tag|image|icon|sound)\s*='
    )
    # GUI font/config assignments (value side)
    _GUI_FONT_ASSIGN_RE = re.compile(
        r'(?:define\s+)?(?:gui|config)\.\w*(?:font|size|spacing|color|delay)\s*='
    )
    # Image tag references in define/Character statements
    _IMAGE_TAG_REF_RE = re.compile(
        r'(?:^|\s)image\s*=\s*["\'][a-zA-Z0-9_\-]+["\']'
    )
    # Ren'Py show/scene/hide attribute strings (e.g., 'happy', 'concerned')
    _SHOW_ATTR_RE = re.compile(
        r'^\s*(?:show|scene|hide)\s+[a-zA-Z_]\w*\s+[a-zA-Z_]\w*\s*$'
    )

    # Pre-compiled Python code & builtin call patterns for high performance
    _PYTHON_CODE_RE = re.compile(
        r'(?:'
        r'\bdef\s+\w+\s*\(|'
        r'\bclass\s+\w+\s*[:\(]|'
        r'(?:^|\n)\s*for\s+\w+\s+in\s+\w+\s*:|'
        r'\bif\s+\w+\s+in\s+\w+:|'
        r'(?:^|[:;\n]\s*)import\s+\w+|'
        r'\bfrom\s+\w+\s+import|'
        r'\breturn\s+(?:self|cls|True|False|None|\d|\(|\[|\{|"|\')|'
        r'(?:^|[:;\n]\s*)raise\s+(?:[A-Z]\w*|e|err|ex|exc)\b|'
        r'(?:^|[:;\n]\s*)raise\s+\w+\s*\(|'
        r'\btry\s*:|'
        r'\bexcept\s+\w*:|'
        r'(?:^|\n)\s*while\s+\w+\s*:|'
        r'\bwhile\s+(?:True|False|not\s+|\d)|'
        r'\blambda\s+\w*:|'
        r'\bwith\s+\w+\s*\(.*\)\s+as\s+|'
        r'renpy\.\w+\.\w+|'
        r'renpy\.\w+\(|'
        r'_\w+\[|'
        r'\w+\s*=\s*\[|'
        r'\w+\s*=\s*\{|'
        r'\w+\s*=\s*True\b|'
        r'\w+\s*=\s*False\b|'
        r'\w+\s*=\s*None\b'
        r')'
    )
    _PYTHON_BUILTIN_CALLS_RE = re.compile(
        r'\b(?:str|int|float|len|list|dict|tuple|set|abs|min|max|round|range|format|repr|ord|chr)\s*\('
    )

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.rule_hits: Dict[str, int] = {}  # how often each rule decided (reset by the caller)
    
    def _should_skip_translation(self, text: str) -> bool:
        """True when `text` is technical (see `skip_reason` for which rule says so)."""
        return self.skip_reason(text) is not None

    def skip_reason(self, text: str) -> Optional[str]:
        """
        Check if a text should be skipped from translation output.
        Returns the id of the rule that rejects it ("fmt:<name>"), or None when the
        text may be translated. The ids are stable: reports and tests refer to them.
        This is a SAFETY NET - parser should have already filtered most of these.
        The rules live in formatter_rules.FORMATTER_RULES, one function per rule.
        """
        reason = run_rules(FORMATTER_RULES, self, text)
        if reason is not None:
            self.rule_hits[reason] = self.rule_hits.get(reason, 0) + 1
        return reason

    def rejects_for_translation(self, text: str, speaker: Optional[str] = '', marked: bool = False) -> bool:
        """True when `text` must not be sent for translation.

        The one place for the exemption policy: spoken dialogue (a speaker is present) and
        strings the author marked with _() are never dropped by the code heuristics.
        """
        if marked or (speaker or '').strip():
            return False
        return self.skip_reason(text) is not None

    def matching_rules(self, text: str) -> List[str]:
        """Every rule that rejects `text` on its own, in rule order (tools and tests)."""
        return matching_rules(FORMATTER_RULES, self, text)

    @staticmethod
    def rule_ids() -> List[str]:
        """All rejecting rule ids, in the order the rules run."""
        return [rule_id for rule in FORMATTER_RULES for rule_id in rule.ids]

    def _is_wrapped_heading(self, text: str) -> bool:
        return is_wrapped_heading(text)

    def sanitize_translation_id(self, text: str) -> str:
        """Create a valid Ren'Py translation ID from text (sanitized, short)."""
        text = re.sub(r'[^a-zA-Z0-9_]', '_', text)
        text = re.sub(r'_+', '_', text).strip('_')
        if text and text[0].isdigit():
            text = '_' + text
        return (text or 'translated_text')[:50]

    def make_hash_id(self, original_text: str, context_path: Optional[List[str]] = None,
                     file_path: str = "", line_number: int = 0) -> str:
        """Hash-based primary ID; context-aware to avoid collisions."""
        base = f"{file_path}:{line_number}:{'|'.join(context_path or [])}:{original_text}"
        digest = hashlib.sha1(base.encode("utf-8", errors="ignore")).hexdigest()[:16]
        return f"id_{digest}"
    
    def escape_renpy_string(self, text: str) -> str:
        """Escape special characters for Ren'Py strings.
        
        Handles:
        - Backslashes, quotes, newlines, tabs, carriage returns
        - Protects Ren'Py variables [var], [var!t] and tags {tag}
        - Protects disambiguation tags {#identifier}
        - Handles double brackets [[ and {{
        """
        if not text:
            return text
            
        import re
        
        # Find all Ren'Py variables [variable] and expressions (including !t flag)
        variable_pattern = re.compile(r'\[[^\[\]]+\]')
        variables = variable_pattern.findall(text)
        
        # CRITICAL: Find disambiguation tags {#...} FIRST - these must be preserved exactly
        disambiguation_pattern = re.compile(r'\{#[^}]+\}')
        disambiguation_tags = disambiguation_pattern.findall(text)
        
        # Find all Ren'Py tags like {i}, {b}, {color=#ff0000}, {/i}, etc.
        tag_pattern = re.compile(r'\{[^{}]*\}')
        tags = tag_pattern.findall(text)
        
        # Replace variables and tags with placeholders temporarily
        temp_text = text
        protection_map = {}
        counter = 0
        
        # Protect disambiguation tags FIRST (highest priority)
        for dtag in disambiguation_tags:
            placeholder = f"⟦DIS{counter:03d}⟧"
            protection_map[placeholder] = dtag
            temp_text = temp_text.replace(dtag, placeholder, 1)
            counter += 1
        
        # Protect variables
        for var in variables:
            placeholder = f"⟦VAR{counter:03d}⟧"
            protection_map[placeholder] = var
            temp_text = temp_text.replace(var, placeholder, 1)
            counter += 1
        
        # Protect tags (excluding disambiguation which are already protected)
        for tag in tags:
            if tag.startswith('{#'):  # Skip disambiguation tags
                continue
            placeholder = f"⟦TAG{counter:03d}⟧"
            protection_map[placeholder] = tag
            temp_text = temp_text.replace(tag, placeholder, 1)
            counter += 1
        
        # Now escape special characters for Ren'Py string literal.
        # IMPORTANT: Escape backslashes FIRST to prevent double-escaping.
        # Previous bug: [[ was converted to \[\[ then \\ escaped all \,
        # producing \\[\\[ (double-escaped and invalid Ren'Py).
        temp_text = temp_text.replace('\\', '\\\\')  # Escape backslashes first
        temp_text = temp_text.replace('"', '\\"')     # Escape double quotes
        temp_text = temp_text.replace('\r', '')       # Remove carriage returns
        temp_text = temp_text.replace('\n', '\\n')    # Escape newlines
        temp_text = temp_text.replace('\t', '\\t')    # Escape tabs
        # Note: [[ and {{ are already correct Ren'Py escapes for literal
        # [ and { brackets. They must be preserved as-is (not re-escaped).
        # [variable] and {tag} patterns were protected via placeholders above.
        
        # Restore variables and tags
        for placeholder, original_content in protection_map.items():
            temp_text = temp_text.replace(placeholder, original_content)
        
        return temp_text
    
    def generate_translation_block(self, 
                                 original_text: str, 
                                 translated_text: str, 
                                 language_code: str,
                                 translation_id: str = None,
                                 context: str = None,
                                 mode: str = "simple") -> str:
        """Generate a single translation block."""
        
        if not translation_id:
            # Create string-based translation that matches any label
            # This is more compatible with existing Ren'Py games
            import hashlib
            text_hash = hashlib.md5(original_text.encode('utf-8')).hexdigest()[:8]
            translation_id = f"strings_{text_hash}"
        
        escaped_original = self.escape_renpy_string(original_text)
        escaped_translated = self.escape_renpy_string(translated_text)
        
        if mode == "old_new":
            # Old/new format - INDIVIDUAL ENTRY (for building larger block)
            block = (
                f"    old \"{escaped_original}\"\n"
                f"    new \"{escaped_translated}\"\n\n"
            )
        else:
            # Simple format - original text in comment, direct translation line
            comment_original = escaped_original.replace('\n', '\\n')
            block = (
                f"    # \"{comment_original}\"\n"
                f"    \"{escaped_translated}\"\n\n"
            )
        
        return block
    
    def generate_character_translation(self,
                                     character_name: str,
                                     original_text: str,
                                     translated_text: str,
                                     language_code: str,
                                     translation_id: str = None,
                                     mode: str = "simple") -> str:
        """Generate a character dialogue translation block."""
        
        escaped_original = self.escape_renpy_string(original_text)
        escaped_translated = self.escape_renpy_string(translated_text)
        fmt_char = format_renpy_speaker(character_name)
        
        if mode == "old_new":
            # String-based format - INDIVIDUAL ENTRY (for building larger block)
            block = (
                f"    old {fmt_char} \"{escaped_original}\"\n"
                f"    new {fmt_char} \"{escaped_translated}\"\n\n"
            )
        else:
            # Simple format - original text in comment, direct translation line
            comment_original = escaped_original.replace('\n', '\\n')
            block = (
                f"    # {fmt_char} \"{comment_original}\"\n"
                f"    {fmt_char} \"{escaped_translated}\"\n\n"
            )
        
        return block
    
    def generate_menu_translation(self,
                                menu_options: List[Dict],
                                language_code: str,
                                menu_id: str = None) -> str:
        """Generate menu translation block - DEPRECATED. 
        
        Menu translations should use translate strings format instead.
        This method is kept for compatibility but menu items should be 
        included in the main strings block.
        """
        
        # Menu choices should be in translate strings block, not separate menu blocks
        # According to RenPy documentation: menu choices use "translate strings" format
        
        block = f"# NOTE: Menu choices should be in 'translate {language_code} strings:' block\n"
        block += "# This is the old format and may not work properly in RenPy\n\n"
        
        if not menu_id:
            menu_id = f"menu_{self.sanitize_translation_id('_'.join([opt['original'] for opt in menu_options[:3]]))}"
        
        block += f"translate {language_code} {menu_id}:\n\n"
        
        for i, option in enumerate(menu_options):
            original = self.escape_renpy_string(option['original'])
            translated = self.escape_renpy_string(option['translated'])
            # Add each choice with real newlines
            block += f'    # "{original}"\n'
            block += f'    "{translated}"\n'
        
        block += "\n"
        return block
