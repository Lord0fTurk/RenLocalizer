"""A game whose files cannot be read is reported; nothing in the app fails on it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "games" / "rpgmaker"))
import rpg_run  # noqa: E402

from src.games.describe import describe_game  # noqa: E402


def broken_game(tmp_path):
    game = rpg_run.mv_like(tmp_path / "game", "mz")
    (game / "data" / "System.json").write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
    return game


def test_the_card_of_a_damaged_game_is_complete(tmp_path):
    config = rpg_run.make_config(tmp_path / "data")
    info = describe_game(str(broken_game(tmp_path)), config)
    healthy = describe_game(str(rpg_run.mv_like(tmp_path / "healthy", "mz")), config)
    assert not info["ok"]
    assert info["game_type"] == "rpgmaker" and len(info["matches"]) == 1
    assert set(describe_game("", config)) <= set(info) and healthy["ok"]  # every key the page and Translate read
    assert [notice["key"] for notice in info["notices"]] == ["game_unreadable"]


def test_an_engine_whose_detection_fails_is_not_fatal(tmp_path, monkeypatch):
    import src.games.registry as registry

    def fail(*args, **kwargs):
        raise ValueError("damaged")

    monkeypatch.setattr(registry, "detect_game", fail)
    info = describe_game(str(tmp_path), rpg_run.make_config(tmp_path / "data"))
    assert not info["ok"] and info["matches"] == []
    assert [notice["key"] for notice in info["notices"]] == ["game_unreadable"]
