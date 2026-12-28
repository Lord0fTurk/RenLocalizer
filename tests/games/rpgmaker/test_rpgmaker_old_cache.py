"""A game translated with RPGMLocalizer is not sent to the engine again."""
import hashlib
import json

from rpg_run import LINE, make_config, mv_like

from src.games.rpgmaker.module import RPGMAKER
from src.pipeline.runner import GameRunner
from src.utils import legacy_apps


def test_a_run_uses_the_old_cache(tmp_path, monkeypatch):
    game = mv_like(tmp_path / "My Game", "mv")
    old = tmp_path / "old"
    folder = old / "RPGMLocalizer" / "cache" / "The Lost Forest" / "tr"
    folder.mkdir(parents=True)
    translation = r"\C[2]Harold\C[0]: Nereye?"
    entry = hashlib.sha256(f"auto:tr:{LINE}".encode()).hexdigest()[:32]
    (folder / "translation_cache.json").write_text(json.dumps({entry: {"translation": translation}}), encoding="utf-8")
    monkeypatch.setenv(legacy_apps.BASE_ENV, str(old))
    runner = GameRunner(make_config(tmp_path / "data"), None)
    runner.configure(RPGMAKER, game, source_language="auto", target_language="turkish",
                     options=RPGMAKER.run_options(runner.config))
    assert runner.session.memory().get_exact(LINE) == translation
