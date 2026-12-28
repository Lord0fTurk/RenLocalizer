# -*- coding: utf-8 -*-
"""
Module-level constants and regex patterns for the translation pipeline.
"""

import re
from typing import Optional


def _get_renpy_to_api_lang():
    """Get Ren'Py to API language mapping from centralized config."""
    try:
        from src.utils.config import ConfigManager
        config = ConfigManager()
        return config.get_renpy_to_api_map()
    except Exception:
        return {
            "turkish": "tr", "english": "en", "german": "de", "french": "fr",
            "spanish": "es", "italian": "it", "portuguese": "pt", "russian": "ru",
            "polish": "pl", "dutch": "nl", "japanese": "ja", "korean": "ko",
            "chinese": "zh", "chinese_s": "zh-CN", "chinese_t": "zh-TW",
            "thai": "th", "vietnamese": "vi", "indonesian": "id", "malay": "ms",
            "hindi": "hi", "persian": "fa", "arabic": "ar", "czech": "cs",
            "danish": "da", "finnish": "fi", "greek": "el", "hebrew": "he",
            "hungarian": "hu", "norwegian": "no", "romanian": "ro", "swedish": "sv",
            "ukrainian": "uk", "bulgarian": "bg", "catalan": "ca", "croatian": "hr",
            "slovak": "sk", "slovenian": "sl", "serbian": "sr",
        }


class _LazyRenpyToApiLangMap:
    def __init__(self):
        self._cache = {}
        self._loaded = False

    def _load(self):
        if not self._loaded:
            self._cache = _get_renpy_to_api_lang()
            self._loaded = True
        return self._cache

    def get(self, key, default=None):
        return self._load().get(key, default)

    def items(self):
        return self._load().items()

    def __iter__(self):
        return iter(self._load())

    def __len__(self):
        return len(self._load())

    def __contains__(self, key):
        return key in self._load()


RENPY_TO_API_LANG = _LazyRenpyToApiLangMap()
 
RTL_LANGUAGES: frozenset = frozenset({
    "arabic", "farsi", "persian", "hebrew", "urdu", "pashto", "sindhi",
    "ar", "fa", "he", "ur", "ps", "sd",
})


def is_rtl_language(lang_code: Optional[str]) -> bool:
    """Check if a given language name or ISO code is Right-to-Left (RTL)."""
    if not lang_code:
        return False
    return lang_code.strip().lower() in RTL_LANGUAGES


CORE_UI_RETRY_STRINGS = {
    "About",
    "Auto",
    "Auto-Forward",
    "Auto-Forward Time",
    "Back",
    "Begin",
    "Clipboard Voicing",
    "Continue",
    "Display",
    "Empty Slot",
    "End Replay",
    "Fast Forward",
    "Fullscreen",
    "Gallery",
    "Help",
    "History",
    "Language",
    "Load",
    "Load Game",
    "Main Menu",
    "Music",
    "Music Volume",
    "Page",
    "Page Down",
    "Page Up",
    "Preferences",
    "Prefs",
    "Q.Load",
    "Q.Save",
    "Quit",
    "Replay",
    "Return",
    "Rollback",
    "Save",
    "Self-Voicing",
    "Skip",
    "Slots",
    "Sound",
    "Sound Volume",
    "Start",
    "Text Speed",
    "Unseen Text",
    "Voice",
    "Voice Volume",
    "Window",
}
SEPARATOR_REMNANTS = ("|||", "RNLSEP", "SEP777", "TXTSEP")
# v2.8.13: printf-style format specifiers (%s, %-5d, %(name)03d, %6.2f ...).
# Covers flags (- + # 0), width, precision, length modifiers and every
# conversion character Python's % operator accepts. The space flag is
# excluded on purpose so "% word" natural language is never matched.
PRINTF_SPEC_RE = re.compile(
    r"%\([^)]*\)[-+#0]*\d*(?:\.\d+)?[hlL]?[diouxXeEfFgGcrsa]"
    r"|%[-+#0]*\d*(?:\.\d+)?[hlL]?[diouxXeEfFgGcrsa]"
)
HTML_LEAK_RE = re.compile(r"</?(?:span|div)\b", re.IGNORECASE)
PLACEHOLDER_REMNANT_RE = re.compile(
    r"(?i)(?:R[A-Z]{0,6}LPH[0-9A-F]{3,}|XRPYX_[A-Z0-9_]+|RNPY_[A-Z0-9_]+)"
)
RENPY_KEYWORDS_TO_SKIP = {
    'label', 'scene', 'show', 'hide', 'with', 'call', 'jump', 'return',
    'play', 'stop', 'queue', 'pause', 'pass', 'define', 'default', 'init',
    'style', 'image', 'transform', 'python', 'if', 'elif', 'else', 'while',
    'for', 'renpy', 'nvl', 'voice', 'camera', 'window', 'frame', 'screen',
    'bar', 'vbar', 'viewport', 'add', 'use', 'has', 'on', 'key', 'timer',
    'input', 'sound', 'music', 'audio', 'showif', 'as', 'at', 'behind',
    'onlayer', 'zorder', 'parallel', 'block', 'contains', 'repeat', 'function',
    'layeredimage', 'group', 'attribute', 'auto', 'always', 'offer', 'side',
    'vpgrid', 'grid', 'fixed', 'hstack', 'vstack', 'drag', 'draggroup',
    'hotspot', 'hotbar', 'dismiss', 'transclude', 'testcase', 'menu',
    'style_prefix', 'style_suffix', 'text_style', 'size_group', 'variant',
    'id', 'mousearea', 'selected', 'sensitive', 'action', 'hovered', 'unhovered'
}


