# -*- coding: utf-8 -*-
"""Language names and codes as games spell them -> the codes the font tables use."""
from __future__ import annotations

from typing import Dict

LANG_NAME_TO_CODE: Dict[str, str] = {
    # Turkish
    "turkish": "tr", "tur": "tr", "tr": "tr",
    # Russian & Cyrillic
    "russian": "ru", "rus": "ru", "ru": "ru",
    "ukrainian": "uk", "ukr": "uk", "uk": "uk",
    "belarusian": "be", "bel": "be", "be": "be",
    # Japanese
    "japanese": "ja", "jpn": "ja", "japan": "ja", "nihongo": "ja", "ja": "ja", "jp": "ja",
    # Korean
    "korean": "ko", "kor": "ko", "korea": "ko", "hangul": "ko", "ko": "ko", "kr": "ko",
    # Chinese (Simplified)
    "chinese": "zh", "chi": "zh", "zho": "zh", "zh": "zh",
    "schinese": "zh", "chinese_s": "zh", "chinese_simplified": "zh",
    "simplified_chinese": "zh", "zh_cn": "zh", "zh_hans": "zh", "zh_sg": "zh", "zh_s": "zh",
    # Chinese (Traditional)
    "tchinese": "zh_tw", "chinese_t": "zh_tw", "chinese_traditional": "zh_tw",
    "traditional_chinese": "zh_tw", "zh_tw": "zh_tw", "zh_hant": "zh_tw", "zh_hk": "zh_tw", "zh_t": "zh_tw",
    # RTL Languages
    "arabic": "ar", "ara": "ar", "ar": "ar",
    "persian": "fa", "fas": "fa", "per": "fa", "farsi": "fa", "fa": "fa",
    "hebrew": "he", "heb": "he", "iw": "he", "he": "he",
    "urdu": "ur", "urd": "ur", "ur": "ur",
    # Southeast Asian & Indic
    "thai": "th", "tha": "th", "th": "th",
    "vietnamese": "vi", "vie": "vi", "vi": "vi",
    "indonesian": "id", "ind": "id", "id": "id",
    "malay": "ms", "msa": "ms", "ms": "ms",
    "hindi": "hi", "hin": "hi", "hi": "hi",
    "bengali": "bn", "ben": "bn", "bn": "bn",
    # European / Latin
    "english": "en", "eng": "en", "en": "en",
    "french": "fr", "fra": "fr", "fre": "fr", "francais": "fr", "fr": "fr",
    "german": "de", "deu": "de", "ger": "de", "deutsch": "de", "de": "de",
    "spanish": "es", "spa": "es", "espanol": "es", "castilian": "es", "es": "es",
    "italian": "it", "ita": "it", "italiano": "it", "it": "it",
    "portuguese": "pt", "por": "pt", "portugues": "pt", "pt": "pt",
    "brazilian": "pt_br", "brazilian_portuguese": "pt_br", "pt_br": "pt_br",
    "polish": "pl", "pol": "pl", "polski": "pl", "pl": "pl",
    "czech": "cs", "ces": "cs", "cze": "cs", "cs": "cs",
    "hungarian": "hu", "hun": "hu", "hu": "hu",
    "romanian": "ro", "ron": "ro", "rum": "ro", "ro": "ro",
    "greek": "el", "ell": "el", "gre": "el", "el": "el",
}
