"""Korean release strings retain English structure and formatting contracts."""
import json
import string
from pathlib import Path

import pytest


def test_korean_matches_current_english_locale():
    locales = Path(__file__).resolve().parents[1] / 'locales'
    english = json.loads((locales / 'en.json').read_text(encoding='utf-8'))
    korean = json.loads((locales / 'ko.json').read_text(encoding='utf-8'))
    formatter = string.Formatter()

    def compare(source, translated):
        assert source.keys() == translated.keys()
        for key, value in source.items():
            actual = translated[key]
            assert type(actual) is type(value), key
            if isinstance(value, dict):
                compare(value, actual)
            elif isinstance(value, str):
                assert actual.strip(), key
                expected_fields = sorted((name, spec, conversion) for _, name, spec, conversion
                                         in formatter.parse(value) if name is not None)
                actual_fields = sorted((name, spec, conversion) for _, name, spec, conversion
                                       in formatter.parse(actual) if name is not None)
                assert actual_fields == expected_fields, key

    compare(english, korean)


@pytest.mark.parametrize('system_locale', ['ko_KR', 'ko'])
def test_korean_system_locale_is_detected(system_locale, monkeypatch):
    from src.utils import config

    from types import SimpleNamespace
    monkeypatch.setattr(config, 'os', SimpleNamespace(name='posix', environ={}))
    monkeypatch.setattr(config.locale, 'getlocale', lambda: (system_locale, 'UTF-8'))
    assert config.detect_system_language() == 'ko'
