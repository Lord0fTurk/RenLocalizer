# -*- coding: utf-8 -*-
"""Format and framework parsers."""

from src.games.unity.parsers.base import BaseParser
from src.games.unity.parsers.streaming_assets import StreamingAssetsParser
from src.games.unity.parsers.auto_translator import AutoTranslatorParser
from src.games.unity.parsers.naninovel_parser import NaninovelParser

__all__ = [
    "BaseParser",
    "StreamingAssetsParser",
    "AutoTranslatorParser",
    "NaninovelParser",
]
