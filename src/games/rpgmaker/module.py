# -*- coding: utf-8 -*-
"""RPG Maker and WOLF RPG Editor as the app sees them."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.games.base import (
    GameModule, GameSession, OptionSpec, RevertResult, RunContext, RunFailed, ToolContext, ToolResult, ToolSpec,
)
from src.games.detection import entries, read_start, with_suffix
from src.games.rpgmaker.detect import detect
from src.games.rpgmaker.guard import RPGMAKER_GUARD
from src.games.rpgmaker.originals import Originals
from src.games.rpgmaker.patcher import load_manifest, resolve_mv_mz_web_root
from src.games.rpgmaker.patcher.patch_manager import PatchManager
from src.pipeline.constants import RENPY_TO_API_LANG
from src.utils.path_manager import probe_directory_writable, run_record_file


def _switch(name: str, title: str, hint: str, default: bool, place: str = "settings") -> OptionSpec:
    return OptionSpec(name, "switch", (f"rpgm_{name}_title", title), (f"rpgm_{name}_hint", hint),
                      default=default, place=place)


def _value(name: str, kind: str, title: str, hint: str, default: Any, place: str = "settings") -> OptionSpec:
    return OptionSpec(name, kind, (f"rpgm_{name}_title", title), (f"rpgm_{name}_hint", hint), default=default, place=place)


_OPTIONS = (
    _switch("auto_wordwrap", "Break long lines", "Keeps a longer translation inside the message box.", True, "run"),
    _switch("translate_notes", "Translate note fields", "Only for games that show their notes to the player.",
            False, "run"),
    _switch("plugin_js_ui_extraction", "Translate texts of plugins", "Menu texts written inside plugin scripts.",
            True, "run"),
    _switch("mv_mz_patch_mode", "Leave the game's files as they are (MV and MZ)",
            "The translation goes into a folder of its own, loaded by a small plugin.", True, "developer"),
    _switch("translate_comments", "Translate event comments", "Only for plugins that show comments in the game.", False, "developer"),
    _value("wordwrap_limit_standard", "number", "Line length", "Characters per line of a message box.", 50, "developer"),
    _value("wordwrap_limit_portrait", "number", "Line length beside a face",
           "Characters per line when a face picture is shown.", 38, "developer"),
    _value("font_path", "file", "Font of the translation",
           "A .ttf or .otf file, for letters the game's font does not have.", ""),
    _value("regex_blacklist", "text", "Texts never to translate", "Patterns (regular expressions), separated by ;", "", "developer"),
)


def game_folder(path: Path) -> Path:
    found = detect(path if path.is_dir() else path.parent)
    if found is not None:
        return found.root
    from src.games.registry import detect_game
    matches = detect_game(path, "rpgmaker")
    return matches[0].root if matches else (path if path.is_dir() else path.parent)


# Programs that come with a game (NW.js, WOLF's settings, installers) but are not the game.
_NOT_THE_GAME = ("nwjc", "nacl", "notification_helper", "payload", "chrome", "crashpad", "minidump", "config", "setup",
                 "unins")


def find_launcher(folder: Path, platform: str = sys.platform) -> str:
    """The game's program: its usual name, or the only one left when the developer renamed it; "" rather than a guess."""
    if platform.startswith("linux"):
        native = [path for name, path in entries(folder).items()
                  if ".so" not in path.suffixes and not name.endswith((".node", ".nexe"))
                  and path.is_file() and read_start(path, 4) == b"\x7fELF"]
        if native:
            return _the_game(native, ("game", "nw"))
    return _the_game(with_suffix(folder, ".exe"), ("game.exe",))


def _the_game(programs: List[Path], usual: Tuple[str, ...]) -> str:
    for name in usual:
        for path in programs:
            if path.name.lower() == name:
                return str(path)
    others = [path for path in programs if not path.name.lower().startswith(_NOT_THE_GAME)]
    return str(others[0]) if len(others) == 1 else ""


def language_name(code: str) -> str:
    """"tr" -> "turkish"; the code itself when the app has no name for it."""
    return next((name for name, api in RENPY_TO_API_LANG.items() if api.lower() == code.lower()), code)


def _title(folder: Path) -> str:
    for system in (folder / "www" / "data" / "System.json", folder / "data" / "System.json"):
        try:
            title = json.loads(system.read_text(encoding="utf-8-sig")).get("gameTitle")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(title, str) and title.strip():
            return title.strip()
    return folder.name


def _patch(folder: Path) -> Tuple[str, str]:
    """(web root, language code) of our patch in an MV/MZ game, or ("", "")."""
    web = resolve_mv_mz_web_root(str(folder))
    manifest = load_manifest(web) if web else None
    return (web, manifest.target_lang) if manifest else ("", "")


class RpgMakerModule(GameModule):
    id = "rpgmaker"
    label = "RPG Maker / WOLF"
    guard = RPGMAKER_GUARD

    def options(self) -> Tuple[OptionSpec, ...]:
        return _OPTIONS

    def inspect(self, path: Path, config: Any) -> Dict[str, Any]:
        folder = game_folder(path)
        found = detect(folder)
        info: Dict[str, Any] = {
            "ok": False, "project_dir": str(folder), "name": folder.name, "notices": [], "problem": "",
            "writable": probe_directory_writable(str(folder)),
        }
        if found is None:
            info["notices"].append({"level": "warn", "key": "game_not_recognized", "default": ""})
            return info
        if found.problem:
            info["notices"].append({"level": "warn", "key": found.problem, "default": ""})
        if not info["writable"]:
            info["notices"].append({"level": "warn", "key": "project_not_writable", "default": ""})
        info.update(ok=True, name=_title(folder), launcher=find_launcher(folder),
                    output="rpgmlocalizer_patch" if resolve_mv_mz_web_root(str(folder)) else "")
        return info

    def translated_languages(self, path: Path, config: Any) -> List[str]:
        folder = game_folder(path)
        _web, patched = _patch(folder)
        originals = Originals(config, folder)
        written = originals.language() if originals.current() else ""
        return sorted({language_name(code) for code in (patched, written) if code})

    def has_translation(self, path: Path, language: str, config: Any) -> bool:
        return bool(language) and language.lower() in [name.lower() for name in self.translated_languages(path, config)]

    def tools(self) -> Tuple[ToolSpec, ...]:
        from src.games.rpgmaker.tools import TOOLS
        return TOOLS

    def run_tool(self, action_id: str, ctx: ToolContext, language: str = "") -> ToolResult:
        from src.games.rpgmaker.tools import run
        return run(action_id, ctx, language)

    def revert(self, path: Path, config: Any, language: str = "") -> RevertResult:
        """Patch files move to the app's data folder; files translated in place get their originals back."""
        from src.games.removal import remove_empty, take_out

        folder = game_folder(path)
        code = RENPY_TO_API_LANG.get(language, language).lower()
        originals = Originals(config, folder)
        web, patched = _patch(folder)
        written = originals.current() if not language or originals.language().lower() == code else []
        if language and patched.lower() != code:
            web = ""
        if not web and not written:
            raise RunFailed(config.get_ui_text("tool_revert_none"))
        plugins = Originals(config, folder, "plugins")
        files: List[Path] = []
        rewrite: Dict[Path, bytes] = {game_file: original.read_bytes() for game_file, original in written}
        manager = None
        if web:
            manager = PatchManager(web)
            files = [file for file in Path(manager.patch_dir).rglob("*") if file.is_file()]
            plugin = Path(manager.runtime_plugin_path)
            if plugin.is_file():
                files.append(plugin)
            before = plugins.current()          # empty when the game or the player changed it since
            if before:
                rewrite.update({game_file: original.read_bytes() for game_file, original in before})
            else:
                text = manager.plugins_js_without_patch()
                if text is not None:
                    rewrite[Path(manager.plugin_js_path)] = text.encode("utf-8")
        backup = take_out(files, folder, config, path, self.id, rewrite)
        if manager is not None:
            remove_empty(Path(manager.patch_dir))
            plugins.forget()
        if written:
            originals.forget()
        records = Path(run_record_file(config, str(path), language or "x", self.id))
        for record in [records] if language else records.parent.glob("*.json"):
            record.unlink(missing_ok=True)      # the texts stay in the translation cache
        return RevertResult(files=len(files) + len(written), backup=str(backup))

    def open(self, ctx: RunContext) -> GameSession:
        from src.games.rpgmaker.session import RpgMakerSession
        return RpgMakerSession(ctx)


RPGMAKER = RpgMakerModule()
