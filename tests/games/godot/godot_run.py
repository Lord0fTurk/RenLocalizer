"""A whole Godot run without an engine: extract, the given translations, write."""

import tempfile
from pathlib import Path
from types import SimpleNamespace

from src.games.base import TranslationOutcome
from src.games.godot.module import GODOT
from src.pipeline.runner import GameRunner
from src.utils.config import ConfigManager


def make_config(folder: Path) -> ConfigManager:
    """Settings of their own, never the user's."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    config = ConfigManager(config_file=str(Path(folder) / "config.json"))
    config.app_settings.ui_language = "en"
    config.data_dir = str(folder)
    return config


def run_godot(game, translations, language="turkish", config=None, on_line=None, **options):
    """*translations*: original -> text, or a function. The result carries the log and the extracted lines."""
    if config is None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            return run_godot(game, translations, language, make_config(data), on_line, **options)
    look_up = translations if callable(translations) else translations.get
    runner = GameRunner(config, None)
    runner.configure(GODOT, game, target_language=language, options={**GODOT.run_options(config), **options})
    seen, log, results = [], [], []

    def translate(lines):
        seen.extend(lines)
        return TranslationOutcome(
            translations={line.id: look_up(line.text) or line.text for line in lines}, counts={"sent": len(lines)})

    runner.translate = translate
    runner.log_message.connect(lambda level, message: log.append((level, message)))
    runner.finished.connect(results.append)
    runner.run()
    result = results[0]
    return SimpleNamespace(success=result.success, message=result.message, stats=result.stats or {},
                           output=result.output_path, log=log, lines=seen, texts=[line.text for line in seen])
