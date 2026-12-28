"""A whole Unity run without an engine or a network: extract, the given translations, write."""

import tempfile
from pathlib import Path
from types import SimpleNamespace

from src.games.base import TranslationOutcome
from src.games.unity.module import UNITY
from src.pipeline.runner import GameRunner
from src.utils.config import ConfigManager


def make_config(folder: Path) -> ConfigManager:
    """Settings of their own, never the user's."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    config = ConfigManager(config_file=str(Path(folder) / "config.json"))
    config.app_settings.ui_language = "en"
    config.data_dir = str(folder)
    return config


def make_game(folder: Path, il2cpp: bool = False) -> Path:
    """The smallest folder that is a Unity game: a player, its data and one loose dialogue file."""
    data = folder / "Game_Data"
    (data / "StreamingAssets").mkdir(parents=True)
    (folder / "Game.exe").write_bytes(b"MZ")
    (folder / "UnityPlayer.dll").write_bytes(b"MZ")
    (data / "globalgamemanagers").write_bytes(b"\0" * 20 + b"2022.3.5f1\0")
    if il2cpp:
        (folder / "GameAssembly.dll").write_bytes(b"MZ")
        (data / "il2cpp_data" / "Metadata").mkdir(parents=True)
    else:
        (data / "Managed").mkdir()
        (data / "Managed" / "Assembly-CSharp.dll").write_bytes(b"MZ")
    (data / "StreamingAssets" / "dialogue.json").write_text(
        '{"lines": [{"text": "Hello there, traveller."}, {"text": "The door is locked."}]}', encoding="utf-8")
    return folder


def run_unity(game, translations, config=None, language="turkish", source="en", from_scratch=False, **options):
    """*translations*: original -> text. The result carries the log, the warnings and the extracted lines."""
    if config is None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            return run_unity(game, translations, make_config(data), language, source, from_scratch, **options)
    runner = GameRunner(config, None)
    runner.configure(UNITY, game, target_language=language, source_language=source, from_scratch=from_scratch,
                     options={**UNITY.run_options(config), "harvest_isolated": False, **options})
    seen, log, warnings, results = [], [], [], []

    def translate(lines):
        seen.extend(lines)
        return TranslationOutcome(
            translations={line.id: translations.get(line.text) or line.text for line in lines},
            counts={"sent": len(lines)})

    runner.translate = translate
    runner.log_message.connect(lambda level, message: log.append((level, message)))
    runner.show_warning.connect(lambda title, message: warnings.append(message))
    runner.finished.connect(results.append)
    runner.run()
    result = results[0]
    return SimpleNamespace(success=result.success, message=result.message, log=log, warnings=warnings, lines=seen,
                           texts=sorted(line.text for line in seen), source=runner.ctx.source_lang)
