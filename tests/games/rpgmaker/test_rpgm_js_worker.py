"""The JavaScript reader runs in its own process, from whatever folder the app was started in."""
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.validation import Validator


def test_the_worker_starts_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert Validator.validate_js_syntax('this.drawText("Hello there", 0, 0);').is_valid
    found = JsonParser()._filter_js_strings_by_safe_sinks('this.drawText("Hello there", 0, 0);', isolate_native=True)
    assert "Hello there" in str(found)
