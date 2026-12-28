"""The run every game goes through (src/pipeline/runner.py)."""

from unittest.mock import MagicMock

import pytest

from fake_game import FakeGame
from src.games.base import RunFailed
from src.pipeline import GameRunner, PipelineStage
from src.translation import TranslationEngine, TranslationManager, TranslationResult
from src.translation.base import BaseTranslator
from src.utils.config import ConfigManager, TranslationSettings

TEXTS = ["Good morning.", "How are you?", "See you later.", "Good night.", "The end is near."]


class FakeEngine(BaseTranslator):
    def __init__(self, answer):
        super().__init__()
        self.answer, self.sent = answer, []

    async def translate_single(self, request):
        self.sent.append(request.text)
        text = self.answer(request.text)
        return TranslationResult(request.text, text or "", "en", "tr", request.engine, text is not None,
                                 error=None if text else "down", metadata=request.metadata)

    def get_supported_languages(self):
        return {}


@pytest.fixture
def play(tmp_path):
    def _play(game, answer=lambda t: "TR " + t, *, before=None, **configure):
        settings = TranslationSettings()
        settings.max_batch_size = 2
        config = MagicMock(spec=ConfigManager)
        config.translation_settings, config.data_dir, config.glossary = settings, str(tmp_path), {}
        config.get_log_text.side_effect = lambda key, *a, **k: f"[{key}]"
        config.get_ui_text.side_effect = lambda key, *a, **k: f"[{key}]"
        manager = TranslationManager(config_manager=config)
        manager.max_retries = 0
        engine = FakeEngine(answer)
        manager.add_translator(TranslationEngine.GOOGLE, engine)
        runner = GameRunner(config, manager)
        runner.configure(game, tmp_path, target_language="turkish", source_language="en",
                         engine=TranslationEngine.GOOGLE, **configure)
        stages, results = [], []
        runner.stage_changed.connect(lambda stage, message: stages.append(stage))
        runner.finished.connect(results.append)
        if before:
            before(runner)
        runner.run()
        assert len(results) == 1
        return results[0], stages, engine
    return _play


def test_stage_order(play):
    game = FakeGame(TEXTS)
    result, stages, _ = play(game)
    assert result.success and result.stage == PipelineStage.COMPLETED
    assert stages == ["translating", "saving", "completed"]
    assert game.calls == ["extract", "write"]
    assert game.written["L0"] == "TR Good morning."
    assert result.stats["outcome"] == "complete" and result.stats["translated"] == 5


def test_stop_during_extract_writes_nothing(play):
    game = FakeGame(TEXTS)
    result, _, engine = play(game, before=lambda r: setattr(game, "on_extract", r.stop))
    assert not result.success and result.stage == PipelineStage.IDLE
    assert game.calls == ["extract"] and engine.sent == []


def test_stop_during_translate_writes_finished_lines(play):
    game = FakeGame(TEXTS)
    result, _, _ = play(game, before=lambda r: r.line_translated.connect(lambda *a: r.stop()))
    assert set(game.written) == {"L0", "L1"}
    assert result.success and result.stats["outcome"] == "stopped"
    assert result.stats["left"] == 3 and result.stats["not_reached"] == 3


def test_write_failure_is_partial_not_complete(play):
    game = FakeGame(TEXTS)
    game.unwritable = ["data.bin"]
    result, _, _ = play(game)
    assert result.stats["outcome"] == "partial" and result.stats["write_failures"] == 1


def test_left_lines_prevent_100_percent(play):
    result, _, _ = play(FakeGame(TEXTS), lambda t: None if "end" in t else "TR " + t)
    assert result.stats["outcome"] == "partial" and result.stats["left"] == 1
    assert result.stats["playable_pct"] < 100


def test_names_kept_on_purpose_are_not_left(play):
    result, _, _ = play(FakeGame(TEXTS), lambda t: t if "end" in t else "TR " + t)
    assert result.stats["left"] == 0 and result.stats["kept"] == 1 and result.stats["outcome"] == "complete"


def test_no_lines_reports_nothing_to_translate(play):
    game = FakeGame([])
    result, stages, _ = play(game)
    assert result.success and result.message == "[pipeline_all_already_translated]"
    assert "translating" not in stages


def test_an_engine_that_translates_nothing_fails_and_writes_nothing(play):
    game = FakeGame(TEXTS)
    result, _, _ = play(game, lambda t: None)
    assert not result.success and result.stage == PipelineStage.ERROR
    assert "write" not in game.calls


def test_a_problem_the_game_names_reaches_the_user(play):
    game = FakeGame(TEXTS)

    def fail():
        raise RunFailed("The game is encrypted.")

    game.on_extract = fail
    result, _, _ = play(game)
    assert not result.success and result.message == "The game is encrypted."


def test_from_scratch_restores_backup_when_cancelled(play):
    game = FakeGame(TEXTS)
    play(game, from_scratch=True, before=lambda r: setattr(game, "on_extract", r.stop))
    assert game.calls == ["backup", "extract", "restore token"]


def test_from_scratch_keeps_the_new_translation_when_finished(play):
    game = FakeGame(TEXTS)
    play(game, from_scratch=True)
    assert game.calls == ["backup", "extract", "write"]


def test_the_engine_gets_a_language_code_not_a_name(play):
    seen = []
    game = FakeGame(TEXTS)
    play(game, before=lambda r: seen.append((r.ctx.target_lang, r.ctx.target_name)))
    assert seen == [("tr", "turkish")]
