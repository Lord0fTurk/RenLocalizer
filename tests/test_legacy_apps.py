"""What GodotLocalizer, UnityLocalizer and RPGMLocalizer left behind is read, never written."""
import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from src.games.rpgmaker.guard import RPGMAKER_GUARD
from src.utils import legacy_apps
from src.utils.config import ConfigManager
from src.utils.secret_store import SecretStore


class MemoryBackend:
    """Stands in for the credential store of the operating system."""

    def __init__(self):
        self.data = {}

    def get_password(self, service, name):
        return self.data.get((service, name))

    def set_password(self, service, name, value):
        self.data[(service, name)] = value

    def delete_password(self, service, name):
        self.data.pop((service, name), None)


def key(*parts):
    return hashlib.sha256("::".join(parts).encode("utf-8")).hexdigest()


def database(folder: Path, rows):
    (folder / "cache").mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(folder / "cache" / "translations.db")
    connection.execute("CREATE TABLE translations (cache_key TEXT PRIMARY KEY, source_text TEXT, translated_text TEXT)")
    connection.executemany("INSERT INTO translations VALUES (?, ?, ?)", rows)
    connection.commit()
    connection.close()


def rpgm_entries(folder: Path, project: str, entries):
    target = folder / "cache" / project / "tr"
    target.mkdir(parents=True, exist_ok=True)
    data = {hashlib.sha256(f"auto:tr:{source}".encode()).hexdigest()[:32]: {"translation": text, "engine": "google"}
            for source, text in entries.items()}
    (target / "translation_cache.json").write_text(json.dumps(data), encoding="utf-8")


def snapshot(folder: Path):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


@pytest.fixture
def old(tmp_path, monkeypatch):
    base = tmp_path / "old"
    base.mkdir()
    monkeypatch.setenv(legacy_apps.BASE_ENV, str(base))
    return base


@pytest.fixture
def config(tmp_path):
    folder = tmp_path / "new"
    folder.mkdir()
    made = ConfigManager(config_file=str(folder / "config.json"))
    made.data_dir = folder
    made.config_file = folder / "config.json"
    made.api_keys.openai_api_key = made.api_keys.gemini_api_key = made.api_keys.deepl_api_key = ""
    return made


@pytest.mark.parametrize("app", ["GodotLocalizer", "UnityLocalizer"])
def test_sqlite_caches_are_read_and_left_alone(app, old, config, tmp_path):
    database(old / app, [(key("Hello", "auto", "tr", "google"), "Hello", "Merhaba")])
    before = snapshot(old)
    kind = "godot" if app.startswith("Godot") else "unity"
    memory = legacy_apps.LegacyCache(kind, tmp_path / "Game", "tr")
    assert memory.get("Hello", "auto", "tr", "google") == "Merhaba"
    assert memory.get("Hello", "en", "tr", "openai") == "Merhaba"       # another engine and source setting
    assert memory.get("Bye", "auto", "tr", "google") is None
    memory.close()
    assert snapshot(old) == before


def test_rpgm_cache_is_found_by_the_games_title(old, tmp_path):
    game = tmp_path / "folder name"
    (game / "data").mkdir(parents=True)
    (game / "data" / "System.json").write_text(json.dumps({"gameTitle": "The Lost Forest v1.2"}), encoding="utf-8")
    rpgm_entries(old / "RPGMLocalizer", "The Lost Forest", {"Hello": "Merhaba"})
    memory = legacy_apps.LegacyCache("rpgmaker", game, "tr")
    assert memory.get("Hello", "ja", "tr", "openai") == "Merhaba"


def test_unusable_entries_are_not_used(old, tmp_path):
    database(old / "GodotLocalizer", [
        (key("Hello", "auto", "tr", "google"), "Hello", '<ph id="0">x</ph>'),
        (key(r"\V[1] gold", "auto", "tr", "google"), r"\V[1] gold", "altin"),
        (key("Empty", "auto", "tr", "google"), "Empty", "  ")])
    memory = legacy_apps.LegacyCache("godot", tmp_path, "tr").memory("auto", "google", RPGMAKER_GUARD)
    assert [memory.get_exact(text) for text in ("Hello", r"\V[1] gold", "Empty")] == [None, None, None]


def test_a_damaged_file_is_skipped_and_logged(old, tmp_path, caplog):
    (old / "GodotLocalizer" / "cache").mkdir(parents=True)
    (old / "GodotLocalizer" / "cache" / "translations.db").write_bytes(b"not a database at all")
    (old / "RPGMLocalizer" / "cache" / "Game" / "tr").mkdir(parents=True)
    (old / "RPGMLocalizer" / "cache" / "Game" / "tr" / "translation_cache.json").write_text("{", encoding="utf-8")
    assert legacy_apps.LegacyCache("godot", tmp_path, "tr").get("Hello", "auto", "tr", "google") is None
    assert legacy_apps.LegacyCache("rpgmaker", tmp_path / "Game", "tr").get("Hello", "auto", "tr", "google") is None
    assert "translations.db" in caplog.text and "translation_cache.json" in caplog.text


def test_found_apps_and_what_they_offer(old, config):
    assert legacy_apps.find_old_apps() == []
    (old / "GodotLocalizer").mkdir()
    (old / "GodotLocalizer" / "config.json").write_text(json.dumps({"engine": "openai", "openai_key": "sk-old"}))
    (old / "UnityLocalizer").mkdir()                                   # no settings: nothing to offer
    assert [app.name for app in legacy_apps.find_old_apps()] == ["GodotLocalizer"]


def test_settings_and_keys_are_taken_without_replacing_new_ones(old, config):
    folder = old / "UnityLocalizer"
    folder.mkdir()
    (folder / "config.json").write_text(json.dumps({
        "engine": "gemini", "target_lang": "de", "source_lang": "ja", "gemini_key": "g-old", "openai_key": "sk-old",
        "rtl_static_shaping": False}), encoding="utf-8")
    before = snapshot(old)
    config.api_keys.openai_api_key = "sk-new"
    config.secret_store = SecretStore(backend=MemoryBackend())
    app, = legacy_apps.find_old_apps()
    taken = legacy_apps.import_settings(app, config)
    assert config.api_keys.gemini_api_key == "g-old" and config.api_keys.openai_api_key == "sk-new"
    assert config.translation_settings.selected_engine == "gemini"
    assert config.translation_settings.target_language == "german"
    assert config.translation_settings.source_language == "ja"
    assert config.game_options("unity")["rtl_static_shaping"] is False
    assert config.translation_settings.allow_engine_fallback is False   # that app promised one service only
    assert "gemini_api_key" in taken and "openai_api_key" not in taken and "g-old" not in str(taken)
    assert "g-old" not in (config.data_dir / "config.json").read_text(encoding="utf-8")
    assert snapshot(old) == before


def test_keys_kept_in_the_old_apps_vault_are_taken(old, config):
    (old / "GodotLocalizer").mkdir()
    (old / "GodotLocalizer" / "config.json").write_text(json.dumps({"engine": "google", "gemini_key": ""}))
    vault = MemoryBackend()
    vault.set_password("GodotLocalizer", "gemini_key", "g-vault")
    vault.set_password("GodotLocalizer", "pck_encryption_key", "ab" * 32)
    config.secret_store = SecretStore(backend=MemoryBackend())
    app, = legacy_apps.find_old_apps()
    legacy_apps.import_settings(app, config, old_vault=vault)
    assert config.api_keys.gemini_api_key == "g-vault"
    assert config.game_options("godot")["pck_key"] == "ab" * 32



def test_our_own_cache_wins_over_the_old_one(old, config, tmp_path):
    """A line translated or corrected here since then is not replaced by the older app's text."""
    from types import SimpleNamespace

    from src.games.base import Line, RunContext
    from src.pipeline.line_translator import LineTranslator

    database(old / "GodotLocalizer", [(key(text, "auto", "tr", "google"), text, "eski") for text in ("Hello", "Bye")])
    ours = {"Hello": SimpleNamespace(success=True, translated_text="yeni")}
    manager = SimpleNamespace(cache_hits=0, get_cached_translation=lambda text, *rest: ours.get(text))
    ctx = RunContext(path=tmp_path, source_lang="auto", target_lang="tr", target_name="turkish",
                     engine="google", config=config, guard=RPGMAKER_GUARD)
    memory = legacy_apps.LegacyCache("godot", tmp_path, "tr").memory("auto", "google", RPGMAKER_GUARD)
    translator = LineTranslator(manager, ctx, tmp_path / "cache.json", memory=memory)
    lines = [Line(id=text, text=text, file="a.txt") for text in ("Hello", "Bye")]
    assert translator._resolve_without_engine(lines) == []
    assert translator.out.translations == {"Hello": "yeni", "Bye": "eski"}
