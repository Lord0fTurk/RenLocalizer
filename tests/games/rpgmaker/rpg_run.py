"""Small games of every supported kind, and a whole run on them without an engine."""
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

import rubymarshal.writer
from rubymarshal.classes import RubyObject, Symbol

from src.games.base import TranslationOutcome
from src.games.rpgmaker.module import RPGMAKER
from src.pipeline.runner import GameRunner
from src.utils.config import ConfigManager

LINE = r"\C[2]Harold\C[0]: Where are we going?"
TITLE = "The Lost Forest"


def make_config(folder: Path) -> ConfigManager:
    Path(folder).mkdir(parents=True, exist_ok=True)
    config = ConfigManager(config_file=str(Path(folder) / "config.json"))
    config.app_settings.ui_language = "en"
    config.data_dir = str(folder)
    return config


def _json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def mv_like(folder: Path, engine: str) -> Path:
    web = folder / "www" if engine == "mv" else folder
    core = "rpg_core.js" if engine == "mv" else "rmmz_core.js"
    (web / "js" / "plugins").mkdir(parents=True)
    (web / "js" / core).write_text("// core", encoding="utf-8")
    (web / "js" / "plugins.js").write_text("var $plugins =\n[\n];\n", encoding="utf-8")
    (web / "index.html").write_text("<html></html>", encoding="utf-8")
    _json(web / "data" / "System.json", {"gameTitle": TITLE, "terms": {"basic": [], "commands": [], "messages": {}}})
    _json(web / "data" / "Map001.json", {"displayName": "Old Village", "events": [None, {
        "id": 1, "name": "EV001", "pages": [{"list": [
            {"code": 101, "indent": 0, "parameters": ["", 0, 0, 2]},
            {"code": 401, "indent": 0, "parameters": [LINE]},
            {"code": 0, "indent": 0, "parameters": []}]}]}]})
    (folder / "Game.exe").write_bytes(b"x")
    return folder


def _command(code, *parameters):
    return RubyObject("RPG::EventCommand", {"@code": code, "@indent": 0, "@parameters": list(parameters)})


def ruby(folder: Path, suffix: str, text: str = LINE) -> Path:
    data = folder / "Data"
    data.mkdir(parents=True)
    page = RubyObject("RPG::Event::Page", {"@list": [_command(101, "", 0, 0, 2), _command(401, text), _command(0)]})
    event = RubyObject("RPG::Event", {"@id": 1, "@name": "EV001", "@pages": [page]})
    game_map = RubyObject("RPG::Map", {"@display_name": "Old Village", "@events": {1: event}})
    for name, value in ((f"Map001{suffix}", game_map),
                        (f"System{suffix}", RubyObject("RPG::System", {"@game_title": TITLE, Symbol("@x").name: 0}))):
        with (data / name).open("wb") as handle:
            rubymarshal.writer.write(handle, value)
    (folder / "Game.exe").write_bytes(b"x")
    return folder


def wolf(folder: Path, encoding: str = "utf-8", text: str = "Where are we going?") -> Path:
    events = folder / "Data" / "Evtext"
    events.mkdir(parents=True)
    (folder / "Data" / "BasicData").mkdir()
    (folder / "Data" / "BasicData" / "Game.dat").write_bytes(b"x")
    (events / "Common000.txt").write_bytes(f"/ch 1\nYuri:\n{text}\n".encode(encoding))
    (folder / "Game.exe").write_bytes(b"x")
    return folder


def run_rpg(game, translations, config=None, language="turkish", **options):
    """*translations*: original -> text, or a function."""
    if config is None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
            return run_rpg(game, translations, make_config(data), language, **options)
    look_up = translations if callable(translations) else translations.get
    runner = GameRunner(config, None)
    runner.configure(RPGMAKER, game, target_language=language,
                     options={**RPGMAKER.run_options(config), **options})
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
    return SimpleNamespace(success=result.success, message=result.message, log=log, lines=seen,
                           output=result.output_path, stats=result.stats, texts=[line.text for line in seen])
