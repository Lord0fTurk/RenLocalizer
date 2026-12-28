"""Every interface language holds the same texts with the same placeholders."""

import json
import re
from pathlib import Path

import pytest

LOCALES = Path(__file__).resolve().parent.parent / "locales"
LANGUAGES = ["de", "en", "es", "fa", "fr", "it", "ja", "ko", "pt-BR", "ru", "tr", "zh-CN"]
PLACEHOLDER = re.compile(r"\{\w*\}|%\d|%[sd]")


def flat(data, prefix=""):
    out = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out.update(flat(value, prefix + key + "."))
        else:
            out[prefix + key] = value
    return out


def texts(code):
    return flat(json.loads((LOCALES / f"{code}.json").read_text(encoding="utf-8-sig")))


def test_twelve_language_files():
    assert sorted(p.stem for p in LOCALES.glob("*.json")) == sorted(LANGUAGES)


@pytest.mark.parametrize("code", [c for c in LANGUAGES if c != "en"])
def test_same_keys_and_placeholders(code):
    english, other = texts("en"), texts(code)
    assert sorted(other) == sorted(english)
    wrong = [
        key for key, value in english.items()
        if sorted(PLACEHOLDER.findall(str(value))) != sorted(PLACEHOLDER.findall(str(other[key])))
    ]
    assert wrong == []
    assert [key for key, value in other.items() if isinstance(value, list) != isinstance(english[key], list)] == []


def test_every_language_file_can_be_chosen():
    from src.backend.settings_backend import SettingsBackend
    from src.utils.config import Language

    assert sorted(entry["code"] for entry in SettingsBackend.get_available_ui_languages()) == sorted(LANGUAGES)
    assert sorted(language.value for language in Language) == sorted(LANGUAGES)


@pytest.mark.parametrize("system, expected", [
    ("it_IT", "it"), ("pt_BR", "pt-BR"), ("pt_PT", "pt-BR"), ("en_GB", "en"), ("lt_LT", "en"),
])
def test_system_language_is_followed(monkeypatch, system, expected):
    import src.utils.config as config

    monkeypatch.setattr(config.os, "name", "posix")
    monkeypatch.setattr(config.locale, "getlocale", lambda *a: (system, "UTF-8"))
    for name in ("LANG", "LANGUAGE", "LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(name, raising=False)
    assert config.detect_system_language() == expected


@pytest.mark.parametrize("code", LANGUAGES)
def test_the_app_shows_the_file_of_the_chosen_language(tmp_path, code):
    from src.utils.config import ConfigManager

    config = ConfigManager(config_file=str(tmp_path / "config.json"))
    config.app_settings.ui_language = code
    assert config.get_ui_text("engine_fallback_title") == texts(code)["engine_fallback_title"]
