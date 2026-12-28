"""
Parser Factory for RPGMLocalizer.
Returns the appropriate parser based on file extension.
"""
import os
from typing import Any, Optional

from .parsers.hendrix_csv_parser import HendrixLocalizationCsvParser, HENDRIX_CSV_FILENAME
from .parsers.json_parser import JsonParser
from .parsers.plain_text_parser import CreditsTextParser, SUPPORTED_TEXT_FILENAMES
from .parsers.remtairy_js_ui_parser import RemtairyTextManagerUiParser, is_remtairy_text_manager_file
from .parsers.remtairy_loc_parser import RemtairyLocParser, is_remtairy_loc_file
from .parsers.ruby_parser import RubyParser
from .parsers.ts_adv_scenario_parser import TsAdvScenarioParser, TS_SCENARIO_EXTENSION
from .parsers.wolf_parser import WolfParser
from .parsers.wolf_evtext_parser import WolfEvtextParser, is_wolf_evtext_file
from .parsers.base import BaseParser


def get_parser(file_path: str, settings: Optional[dict[str, Any]] = None) -> Optional[BaseParser]:
    """
    Get the appropriate parser for a file based on its extension.
    
    Args:
        file_path: Path to the file to parse
        settings: Pipeline settings
        
    Returns:
        Parser instance or None if no suitable parser found
    """
    ext = os.path.splitext(file_path)[1].lower()
    basename = os.path.basename(file_path).lower()
    settings = settings or {}

    if basename == HENDRIX_CSV_FILENAME:
        return HendrixLocalizationCsvParser(
            source_lang=settings.get('source_lang', 'auto'),
            target_lang=settings.get('target_lang', 'tr'),
            regex_blacklist=settings.get('regex_blacklist', [])
        )
    if ext == TS_SCENARIO_EXTENSION:
        return TsAdvScenarioParser(
            decode_key=settings.get('ts_decode_key', 255),
            regex_blacklist=settings.get('regex_blacklist', [])
        )
    
    if ext == ".json" and is_remtairy_loc_file(file_path):
        return RemtairyLocParser(
            active_language=settings.get('remtairy_language'),
            source_lang=settings.get('source_lang', 'auto'),
            regex_blacklist=settings.get('regex_blacklist', []),
        )

    if ext == ".js" and is_remtairy_text_manager_file(file_path):
        return RemtairyTextManagerUiParser(
            active_language=settings.get('remtairy_language'),
            source_lang=settings.get('source_lang', 'auto'),
            regex_blacklist=settings.get('regex_blacklist', []),
        )

    if ext in [".json", ".js"]:
        return JsonParser(
            translate_notes=settings.get('translate_notes', False),
            translate_comments=settings.get('translate_comments', False),
            source_lang=settings.get('source_lang', 'auto'),
            target_lang=settings.get('target_lang'),
            extra_locale_dirs=settings.get('external_locale_dirs'),
            preserve_system_locale=bool(settings.get('preserve_system_locale', False)),
            regex_blacklist=settings.get('regex_blacklist', [])
        )
    elif ext == ".txt":
        if is_wolf_evtext_file(file_path):
            return WolfEvtextParser(
                regex_blacklist=settings.get('regex_blacklist', []),
                translate_comments=settings.get('translate_comments', False)
            )
        elif os.path.basename(file_path).lower() in SUPPORTED_TEXT_FILENAMES:
            return CreditsTextParser(
                regex_blacklist=settings.get('regex_blacklist', [])
            )
    elif ext in [".rvdata2", ".rxdata", ".rvdata"]:
        return RubyParser(
            translate_notes=settings.get('translate_notes', False),
            translate_comments=settings.get('translate_comments', False),
            regex_blacklist=settings.get('regex_blacklist', [])
        )
    elif ext == ".mps":
        return WolfParser(
            regex_blacklist=settings.get('regex_blacklist', []),
            translate_comments=settings.get('translate_comments', False)
        )
    elif ext == ".dat" and basename not in ("game.dat", "sysdatabasebasic.dat"):
        return WolfParser(
            regex_blacklist=settings.get('regex_blacklist', []),
            translate_comments=settings.get('translate_comments', False)
        )
    
    return None


def get_supported_extensions() -> list:
    """Get list of supported file extensions."""
    return ['.json', '.rvdata2', '.rxdata', '.rvdata', '.js', '.txt', '.csv', TS_SCENARIO_EXTENSION, '.mps', '.dat']


def is_supported_file(file_path: str) -> bool:
    """Check if a file is supported for translation."""
    ext = os.path.splitext(file_path)[1].lower()
    basename = os.path.basename(file_path).lower()
    if basename == HENDRIX_CSV_FILENAME:
        return True
    if ext == '.txt':
        return os.path.basename(file_path).lower() in SUPPORTED_TEXT_FILENAMES or is_wolf_evtext_file(file_path)
    if ext == '.dat' and basename in ('game.dat', 'sysdatabasebasic.dat'):
        return False
    return ext in get_supported_extensions()
