"""
Note Tag Parser for RPG Maker Note Fields.

RPG Maker note fields (Actor/Enemy/Item/Skill/State/etc.) contain free-form text
that often mixes natural language with custom markup tags used by plugins.

Example note field content:
    <SType: Magic>
    <Element: Fire>
    This is a custom description that should be translated.
    <Custom Death Message>
    %1 has been slain!
    </Custom Death Message>
    <Price: 100>

This parser identifies which parts of note fields are translatable text
and which are structural tags that should be preserved.
"""
import re
import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)

# A note is read by plugins, so the tag's own name decides, not how its value looks:
# "<Tags: EnemyAttackSkill>" and "action effect" look like text and break the game when translated.
_TAG_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
_TEXT_WORDS = frozenset({
    "description", "desc", "message", "msg", "text", "help", "lore", "biography", "bio", "profile", "summary",
    "flavor", "flavour", "quote", "caption", "subtitle", "title", "nickname", "dialogue", "dialog", "objective",
})
# "<Text Color: ...>", "<Message Sound: ...>": about the text, not the text.
_SETTING_WORDS = frozenset({
    "color", "colour", "sound", "se", "bgm", "bgs", "me", "font", "size", "width", "height", "x", "y", "speed", "icon",
    "image", "picture", "file", "filename", "folder", "align", "position", "type", "id", "ids", "num", "number",
    "switch", "variable", "effect", "key", "tag", "tags", "category", "window", "skin", "style", "delay", "duration",
})
_TEXT_CHARACTERS = ("説明", "解説", "メッセージ", "紹介", "テキスト", "描述", "介绍", "설명", "메시지")
_SHOWN_NAMES = frozenset({"name", "display name", "quest name"})
_SENTENCE_END = (".", "!", "?", "…", "。", "！", "？")


class NoteTagParser:
    """
    Parser for RPG Maker plugin note tags.
    
    Recognizes common tag formats:
    - Self-closing value tags: <TagName: value>
    - Multi-line block tags: <TagName>\\n...content...\\n</TagName>
    - Single tags: <TagName>
    
    Can extract translatable text from both tag values and free text between tags.
    """
    
    # Common plugin tags that contain translatable text values.
    # Research confirmed (VisuStella/YEP docs): these tags are player-visible in menus/profiles.
    TEXT_VALUE_TAGS = frozenset({
        # VisuStella / Yanfly — confirmed player-visible
        'description', 'help description', 'help', 'message',
        'biography', 'profile', 'actor description', 'character description',
        'custom death message', 'custom collapse effect',
        'on death', 'on revive', 'on escape',
        'menu text', 'help text', 'info text',
        'display name', 'display text',
        'quest name', 'quest title', 'quest objective', 'quest description',
        'quest reward', 'objective text', 'reward text', 'summary',
        'trait description', 'flavor text', 'lore',
        # MOG
        'name', 'title', 'description text',
        # Galv
        'popup text', 'battle text',
    })

    # Tag name KEYWORDS that indicate a code/script block — never translate content.
    # Research confirmed (VisuStella/YEP docs): these contain JS/Ruby code.
    CODE_BLOCK_TAG_KEYWORDS = frozenset({
        'eval', 'js', 'script', 'code', 'formula',
        'custom apply effect', 'custom damage effect', 'custom execute effect',
        'custom failure condition', 'custom confirm effect', 'custom regenerate effect',
        'custom action end effect', 'custom turn end effect', 'custom battle end effect',
        'custom requirement', 'custom condition', 'custom cost',
        'custom show eval', 'custom enable eval', 'custom trigger eval',
        'apply effect', 'execute effect', 'action sequence',
        'action end', 'turn end', 'battle end', 'phase start', 'phase end',
        'pre-damage', 'post-damage', 'pre-apply', 'post-apply',
        'on erased', 'on expire',
    })

    # Tag name SUBSTRINGS that strongly indicate a non-translatable technical block.
    # Keep only unambiguous code indicators — broad words like 'custom', 'effect',
    # 'action', 'condition' are intentionally excluded to avoid FP on player-visible
    # tags like <Custom Death Message> or <Action Text>.
    # Specific compound tags that use these words are handled by CODE_BLOCK_TAG_KEYWORDS.
    _CODE_TAG_SUBWORDS = frozenset({
        'eval', 'js', 'script', 'formula', 'sequence',
    })

    # Tags whose VALUES are NOT translatable (numbers, formulas, identifiers)
    SKIP_VALUE_TAGS = frozenset({
        'stype', 'element', 'price', 'hp', 'mp', 'tp', 'atk', 'def',
        'mat', 'mdf', 'agi', 'luk', 'hit', 'eva', 'cri', 'cnt',
        'hrg', 'mrg', 'trg', 'tgr', 'grd', 'rec', 'pha', 'mcr',
        'tcr', 'pdr', 'mdr', 'fdr', 'exr',
        'icon', 'icon index', 'animation', 'animation id',
        'skill', 'skill id', 'state', 'state id',
        'type', 'category', 'target', 'scope',
        'eval', 'custom', 'formula', 'condition',
        'priority', 'speed', 'motion', 'overlay',
        'notetag', 'meta', 'flag', 'trait', 'effect',
        'resistance', 'weakness', 'immunity', 'absorb',
        # FP-19: Additional RPG Maker plugin parameter identifiers (never player-visible)
        'param', 'xparam', 'sparam',         # stat parameter identifiers
        'learn', 'cost', 'buff', 'debuff',   # skill/state mechanics
        'level', 'class', 'equip',           # DB reference identifiers
        'passive state', 'require',          # passive/requirement tags
        'trigger', 'map id', 'region id', 'terrain tag',  # spatial/event identifiers
        'bypass', 'stencil',                 # rendering flags
        'switch', 'variable', 'timer',       # control flow
        'mode', 'blend', 'opacity',          # visual config
        'x', 'y', 'z', 'angle', 'scale', 'zoom',  # transform params
    })
    
    # Regex patterns
    # <TagName: value>
    _VALUE_TAG = re.compile(
        r'<\s*([^<>:]+?)\s*:\s*([^<>]+?)\s*>', re.IGNORECASE
    )
    # <TagName> ... </TagName>  (multiline)
    _BLOCK_TAG = re.compile(
        r'<\s*([^<>/]+?)\s*>(.*?)</\s*\1\s*>', 
        re.IGNORECASE | re.DOTALL
    )
    # <TagName>  (single, self-closing)
    _SINGLE_TAG = re.compile(
        r'<\s*([^<>:]+?)\s*>', re.IGNORECASE
    )
    
    def _is_code_block_tag(self, tag_lower: str) -> bool:
        """Return True when a tag name indicates JS/Ruby code content (never translatable).

        Research confirmed (VisuStella/YEP docs): tag names matching these patterns
        always contain script code that must not be sent to a translation engine.
        """
        if tag_lower in self.CODE_BLOCK_TAG_KEYWORDS:
            return True
        # Whole-word check avoids false positives like <Medieval Lore> matching 'eval'
        for subword in self._CODE_TAG_SUBWORDS:
            if re.search(rf"\b{re.escape(subword)}\b", tag_lower):
                return True
        return False

    @staticmethod
    def _trimmed_span(text: str, raw_start: int, raw_end: int) -> tuple[int, int, str]:
        """Return (trimmed_start, trimmed_end, trimmed_text) preserving outer padding positions."""
        slice_text = text[raw_start:raw_end]
        stripped = slice_text.strip()
        if not stripped:
            return raw_start, raw_start, ""
        leading = len(slice_text) - len(slice_text.lstrip())
        trailing = len(slice_text) - len(slice_text.rstrip())
        return raw_start + leading, raw_end - trailing, stripped

    def _collect_spans(
        self, note_text: str
    ) -> list[tuple[int, int, int, int, str, str, bool]]:
        """Collect non-overlapping note segments sorted by start offset.

        Each tuple is:
            (span_start, span_end, content_start, content_end, seg_type, text, is_translatable)
        """
        if not note_text or not note_text.strip():
            return []

        spans: list[tuple[int, int, int, int, str, str, bool]] = []
        used_ranges: list[tuple[int, int]] = []

        # Pass 1: block tags <TagName>...</TagName>
        for m in self._BLOCK_TAG.finditer(note_text):
            tag_name = m.group(1).strip()
            tag_lower = tag_name.lower()
            c_start, c_end, content = self._trimmed_span(note_text, m.start(2), m.end(2))

            if self._is_code_block_tag(tag_lower):
                is_text = False
            else:
                is_text = tag_lower in self.TEXT_VALUE_TAGS
                if not is_text and content:
                    is_text = self._looks_like_text(content)
                if is_text and self._is_technical_value(content):
                    is_text = False

            spans.append((m.start(), m.end(), c_start, c_end, 'block_tag', content, is_text))
            used_ranges.append((m.start(), m.end()))

        # Pass 2: value tags <TagName: value> outside block tags
        for m in self._VALUE_TAG.finditer(note_text):
            if self._in_ranges(m.start(), used_ranges):
                continue

            tag_name = m.group(1).strip()
            tag_lower = tag_name.lower()
            c_start, c_end, value = self._trimmed_span(note_text, m.start(2), m.end(2))

            is_text = tag_lower in self.TEXT_VALUE_TAGS
            if not is_text and tag_lower not in self.SKIP_VALUE_TAGS:
                is_text = self._looks_like_text(value, in_value_tag=True)
            if is_text and self._is_technical_value(value):
                is_text = False

            spans.append((m.start(), m.end(), c_start, c_end, 'value_tag', value, is_text))
            used_ranges.append((m.start(), m.end()))

        # Pass 3: single tags <TagName>
        for m in self._SINGLE_TAG.finditer(note_text):
            if self._in_ranges(m.start(), used_ranges):
                continue
            if any(s <= m.start() < e for s, e in used_ranges):
                continue
            used_ranges.append((m.start(), m.end()))

        # Pass 4: free text between tags
        used_ranges.sort()
        pos = 0
        for start, end in used_ranges:
            if pos < start:
                c_start, c_end, text = self._trimmed_span(note_text, pos, start)
                if text:
                    is_text = self._looks_like_text(text) and not self._is_technical_value(text)
                    spans.append((pos, start, c_start, c_end, 'free_text', text, is_text))
            pos = end
        if pos < len(note_text):
            c_start, c_end, text = self._trimmed_span(note_text, pos, len(note_text))
            if text:
                is_text = self._looks_like_text(text) and not self._is_technical_value(text)
                spans.append((pos, len(note_text), c_start, c_end, 'free_text', text, is_text))

        spans.sort(key=lambda item: item[0])
        return spans

    def parse_note(self, note_text: str) -> List[Tuple[str, str, bool]]:
        """
        Parse a note field into segments.
        
        Returns:
            List of (segment_text, segment_type, is_translatable) tuples.
            segment_type is one of: 'value_tag', 'block_tag', 'single_tag', 'free_text'
        """
        return [
            (content, seg_type, is_trans)
            for _s, _e, _cs, _ce, seg_type, content, is_trans in self._collect_spans(note_text)
        ]

    def extract_indexed_segments(self, note_text: str) -> list[tuple[int, int, str, str]]:
        """Return translatable `(content_start, content_end, seg_type, content)` spans."""
        return [
            (c_start, c_end, seg_type, content)
            for _s, _e, c_start, c_end, seg_type, content, is_trans in self._collect_spans(note_text)
            if is_trans and content and (len(content) > 1 or any(ord(c) > 127 for c in content))
        ]
    
    def shown_segments(self, note_text: str) -> list[tuple[int, int, int, str, str]]:
        """``(number, start, end, seg_type, content)`` of what the player reads.

        The numbers are those of ``extract_indexed_segments``: the records of earlier runs use them.
        """
        tags = {c_start: note_text[start:c_start] for start, _e, c_start, _ce, _t, _c, _ok in self._collect_spans(note_text)}
        has_tags = self._SINGLE_TAG.search(note_text) or self._VALUE_TAG.search(note_text)
        shown = []
        for number, (c_start, c_end, seg_type, content) in enumerate(self.extract_indexed_segments(note_text)):
            if seg_type == "free_text":
                # Between tags, or in a few words ("skill 1023"), it is a reminder for the game's own team.
                keep = not has_tags and self._is_sentence(content)
            else:
                keep = self._names_text(tags[c_start].strip().strip("<>:").strip(), seg_type) or self._is_sentence(content)
            if keep:
                shown.append((number, c_start, c_end, seg_type, content))
        return shown

    def _names_text(self, tag: str, seg_type: str) -> bool:
        """True when the tag's name says that its value is shown."""
        words = [word.lower() for word in _TAG_WORD.findall(tag)]
        if self._is_code_block_tag(tag.lower()) or _SETTING_WORDS.intersection(words):
            return False
        if _TEXT_WORDS.intersection(words) or any(mark in tag for mark in _TEXT_CHARACTERS):
            return True
        # "<fgName: ...>" is a file; a name on lines of its own, or in a tag that is only a name, is shown.
        return " ".join(words) in _SHOWN_NAMES or (seg_type == "block_tag" and "name" in words)

    @staticmethod
    def _is_sentence(content: str) -> bool:
        """A whole sentence is no command, whatever its tag is called."""
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        if not lines or not lines[-1].endswith(_SENTENCE_END) or any(re.match(r"[\w ]+:\s", line) for line in lines):
            return False
        return len(content.split()) >= 4 or (len(content) >= 8 and not content.isascii())

    def extract_translatable(self, note_text: str) -> List[str]:
        """
        Extract only the translatable text segments from a note field.
        
        Returns:
            List of translatable text strings
        """
        return [text for _n, _cs, _ce, _seg_type, text in self.shown_segments(note_text)]
    
    def rebuild_note(self, note_text: str, translations: dict) -> str:
        """
        Rebuild a note field by replacing translatable spans in reverse offset order.
        
        Args:
            note_text: Original note field
            translations: Dict mapping original text -> translated text
            
        Returns:
            Note field with translatable parts replaced
        """
        if not translations or not note_text:
            return note_text

        replacements: list[tuple[int, int, str]] = []
        for _n, c_start, c_end, _seg_type, content in self.shown_segments(note_text):
            if content in translations and translations[content]:
                replacements.append((c_start, c_end, translations[content]))

        if not replacements:
            return note_text

        result = note_text
        for c_start, c_end, translated in sorted(replacements, key=lambda item: item[0], reverse=True):
            result = result[:c_start] + translated + result[c_end:]
        return result
    def _looks_like_text(self, value: str, in_value_tag: bool = False) -> bool:
        """Check if a value looks like natural language text.

        Args:
            value: The string to examine.
            in_value_tag: True when the value comes from a ``<Tag: value>`` context.
                Value-tag content is far more likely to be a technical identifier
                (scope enum, stat name, numeric ID) than free text, so stricter
                rules apply.
        """
        if not value:
            return False
        
        # Has non-ASCII characters → likely CJK or other translatable text
        if any(ord(c) > 127 for c in value):
            return True

        # In value-tag context apply stricter heuristics (FP-18):
        # many spaced values are engine enums ("One Ally", "Battle Start", etc.)
        if in_value_tag:
            # Must have at least 2 words AND length > 8 AND contain common text markers
            # to be considered natural language text in a value tag.
            if ' ' in value:
                words = value.split()
                # 2-word combos are often enum strings ("One Ally", "All Enemies") → skip
                if len(words) <= 2:
                    # Only accept if it has punctuation or looks like a sentence
                    if not any(c in value for c in '!?.,:;') and not value[0].isupper():
                        return False
                    # Even with uppercase, 2-word all-ASCII combos are risky
                    _lower = value.strip().lower()
                    _SCOPE_LIKE = frozenset({
                        'one enemy', 'all enemies', 'one ally', 'all allies',
                        'one random enemy', 'the user', 'all party members',
                        'battle start', 'map start', 'common event',
                        'action button', 'player touch', 'event touch',
                        'slow start', 'slow end', 'normal mode', 'hard mode',
                        'easy mode', 'hp rate', 'mp rate', 'tp rate',
                        'gauge color', 'window skin', 'screen x', 'screen y',
                    })
                    if any(s in _lower for s in _SCOPE_LIKE):
                        return False
                # 3+ words with uppercase start → likely natural text
                if len(words) >= 3 and value[0].isupper():
                    return True
                if len(words) >= 3:
                    return True
            # No spaces in value-tag: only accept if clearly text-like (punctuation/length)
            if any(c in value for c in '!?.,:;'):
                return len(value) > 4
            # Sentence-like pattern in value-tag requires more length
            if value[0].isupper() and len(value) > 10:
                return True
            return False

        # Standard (free-text / block-tag) context: original rules
        # Has spaces → likely text
        if ' ' in value and len(value) > 3:
            return True
        
        # Contains common text indicators
        if any(c in value for c in '!?.,:;'):
            return len(value) > 2
        
        # Sentence-like pattern
        if value[0].isupper() and len(value) > 5:
            return True
        
        return False

    def _is_technical_value(self, value: str) -> bool:
        """Return True when a note value looks like an identifier, path, asset, or JS code."""
        if not isinstance(value, str):
            return True

        stripped = value.strip().strip('"\'')
        if not stripped:
            return True

        lower = stripped.lower()
        if lower in {"true", "false", "null", "undefined", "on", "off", "yes", "no"}:
            return True

        if stripped.isdigit():
            return True

        if re.fullmatch(r"0x[0-9a-fA-F]+", stripped):
            return True

        if ('/' in stripped or '\\' in stripped) and ' ' not in stripped:
            return True

        if any(lower.endswith(ext) for ext in ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ogg', '.wav', '.mp3', '.m4a', '.json', '.js')):
            return True

        # Underscored identifiers: block code-like patterns but not display names.
        # Block: UPPER_SNAKE (SKILL_TYPE), PascalCase_ID (Quest_01), digit-containing (item_3).
        # Allow: simple "Flame_Sword" (two+ alphabetic segments, no digits).
        if '_' in stripped and ' ' not in stripped:
            # Has digits → almost certainly a technical ID (Quest_01, item_3, bgm_001)
            if any(c.isdigit() for c in stripped):
                return True
            # UPPER_SNAKE_CASE (SKILL_TYPE_MAGIC)
            if re.fullmatch(r'[A-Z][A-Z0-9_]+', stripped):
                return True

        if len(stripped) <= 2 and stripped.isascii():
            return True

        # FP-21: Known RPG Maker state / element / status identifiers.
        # These are single capitalized words that match standard RPG state names.
        # e.g. "Poison", "Paralyze", "Blind", "Fire", "Ice" — used as DB references,
        # not as player-visible text (the actual display name is in the DB 'name' field).
        _KNOWN_RPGM_IDENTIFIERS: frozenset[str] = frozenset({
            'poison', 'paralyze', 'silence', 'blind', 'confusion', 'berserk',
            'sleep', 'stop', 'zombie', 'petrify', 'stone', 'freeze', 'burn',
            'stun', 'slow', 'haste', 'regen', 'mute',
            'fire', 'ice', 'thunder', 'water', 'wind', 'earth', 'light', 'dark',
            'holy', 'shadow', 'lightning', 'nature', 'magic', 'physical', 'neutral',
            'absorb', 'immunity', 'weakness', 'resistance', 'normal',
        })
        if stripped.lower() in _KNOWN_RPGM_IDENTIFIERS:
            return True

        # Structured config block: if majority of non-empty lines look like
        # "Key: simple_value" pairs (e.g. "Speed: 15", "Rate Y: 0.008", "HP Link: On"),
        # treat as technical plugin configuration, not translatable text.
        # This prevents false positives on block tags like <Visual Breathing Effect>
        # whose inner content is parameter data, not natural language.
        if '\n' in stripped:
            _kv_pattern = re.compile(r'^\s*[\w][\w\s]*:\s*[\d\w.%+-]+\s*$')
            non_empty_lines = [l for l in stripped.splitlines() if l.strip()]
            if non_empty_lines:
                kv_count = sum(1 for l in non_empty_lines if _kv_pattern.match(l))
                if kv_count / len(non_empty_lines) >= 0.6:
                    return True

        # JS/Ruby code detection for block content.
        # Research confirmed: VisuStella custom effect blocks contain JS code with these patterns.
        # Check per-line to handle multi-line code blocks.
        lines = stripped.splitlines()
        code_line_count = 0
        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue
            # JS keywords at line start
            if re.match(r'^(if\s*\(|else\s*\{|for\s*\(|while\s*\(|return\s|var\s|let\s|const\s|function\s|this\.|new\s)', line_stripped):
                code_line_count += 1
            # Line ends with semicolon or brace — strong JS indicator
            elif line_stripped.endswith((';', '{', '}')):
                code_line_count += 1
            # Method call pattern: word.method( or word.property.method(
            elif re.search(r'\w+\.\w+\s*\(', line_stripped):
                code_line_count += 1
            # RPG Maker JS globals
            elif any(kw in line_stripped for kw in ('$game', '$data', 'Game_', 'Scene_', 'Window_', 'BattleManager', 'SceneManager')):
                code_line_count += 1

        # If majority of non-empty lines look like code, treat as technical
        non_empty = sum(1 for l in lines if l.strip())
        if non_empty > 0 and code_line_count / non_empty >= 0.5:
            return True

        return False
    
    def _in_ranges(self, pos: int, ranges: List[Tuple[int, int]]) -> bool:
        """Check if a position falls within any of the given ranges."""
        return any(s <= pos < e for s, e in ranges)
