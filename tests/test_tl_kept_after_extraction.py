"""Extracting archives must not delete translations because of a folder named "common"."""
import pickle
import zlib

import pytest

from src.core.pipeline.orchestrator import TranslationPipeline
from src.core.translators.base import TranslationEngine
from src.core.translators.manager import TranslationManager
from src.utils.config import ConfigManager
from test_retranslate_from_scratch import _TaggingTranslator


def _write_rpa(path):
    index = zlib.compress(pickle.dumps({"images/a.txt": [(34, 1, b"")]}, 2))
    path.write_bytes(b"RPA-3.0 %016x %08x\n" % (35, 0) + b"x" + index)


@pytest.mark.parametrize("delete_archives", [True, False])
def test_other_languages_survive_in_a_steam_library(tmp_path, delete_archives):
    game = tmp_path / "steamapps" / "common" / "MyGame" / "game"
    french = game / "tl" / "french"
    (french / "common").mkdir(parents=True)
    (game / "script.rpy").write_text('label start:\n    "Hello there, my friend."\n', encoding="utf-8")
    _write_rpa(game / "images.rpa")
    kept = [french / "script.rpy", french / "common" / "extra.rpy"]
    for path in kept:
        path.write_text("# hand made\n", encoding="utf-8")

    config = ConfigManager(str(tmp_path / "config.json"))
    config.data_dir = str(tmp_path / "data")
    config.translation_settings.use_global_cache = False
    config.app_settings.delete_rpa_after_extract = delete_archives
    manager = TranslationManager(config)
    manager.add_translator(TranslationEngine.GOOGLE, _TaggingTranslator("MT"))
    pipeline = TranslationPipeline(config, manager)
    results = []
    pipeline.finished.connect(results.append)
    pipeline.configure(str(game.parent), "tr", "en", TranslationEngine.GOOGLE, auto_unren=True)
    pipeline.run()

    assert results[-1].success
    assert (game / "images" / "a.txt").exists()
    assert (game / "images.rpa").exists() is not delete_archives
    assert all(path.exists() for path in kept)
