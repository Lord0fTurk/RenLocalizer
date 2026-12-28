# -*- coding: utf-8 -*-
"""Godot as the app sees it."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.games.base import (
    Choice, GameModule, GameSession, OptionSpec, RevertResult, RunContext, RunFailed, ToolContext, ToolResult, ToolSpec,
)
from src.games.godot.guard import GODOT_GUARD
from src.pipeline.constants import RENPY_TO_API_LANG
from src.utils.path_manager import probe_directory_writable, run_record_file

_OPTIONS = (
    OptionSpec("pck_key", "secret", ("godot_key_title", "Encryption key of the game"),
               ("godot_key_hint", "64 characters (0-9, a-f). Only the game's developer has it."),
               default="", required_when="game_problem_godot_key"),
    OptionSpec("bilingual_mode", "switch", ("godot_bilingual_title", "Show the original below the translation"),
               ("godot_bilingual_hint", "Good for learning a language. Lines with variables or colours stay single."),
               default=False, place="run"),
    OptionSpec("json_text_keys", "text", ("godot_fields_title", "More data fields to translate"),
               ("godot_fields_hint", "Usually empty. If text is missing, the log names fields you can add here, separated by commas."),
               default="", place="run"),
    OptionSpec("length_limits", "text", ("godot_limits_title", "Character limits of the game"),
               ("godot_limits_hint", "Usually empty. Only when the game stops at start saying a text is too long. "
                "Write field=characters, separated by commas, for example label=60, text=40."),
               default="", place="developer"),
    OptionSpec("patch_strategy", "choice", ("godot_strategy_title", "How the translation is added"), default="overlay", choices=(
        Choice("overlay", ("godot_strategy_overlay", "Small patch"),
               ("godot_strategy_overlay_hint", "Adds a few files next to the game. The game's own files stay as they are."),
               recommended=True),
        Choice("repack", ("godot_strategy_copy", "Full copy"),
               ("godot_strategy_copy_hint", "Writes a second, translated package as large as the game. For games that ignore the patch.")),
    )),
    OptionSpec("font_path", "file", ("godot_font_title", "Font for missing letters"),
               ("godot_font_hint", "Only when the game shows empty boxes instead of letters (.ttf or .otf)."), default=""),
    OptionSpec("rtl_static_shaping", "switch", ("godot_rtl_title", "Join Arabic letters for Godot 3 games"),
               ("godot_rtl_hint", "Godot 3 cannot draw Arabic, Persian or Hebrew correctly by itself."), default=True, place="developer"),
    OptionSpec("gdre_path", "file", ("godot_gdre_path_title", "GDRE Tools program"),
               ("godot_gdre_path_hint", "Only when you already have it. The Toolbox can download it."), default="", place="developer"),
    OptionSpec("bilingual_template", "text", ("godot_template_title", "Form of the two-language text"),
               ("godot_template_hint", "{target} is the translation, {source} the original, \\n a new line."),
               default="{target}\\n({source})", place="developer"),
)


def _folder(path: Path) -> Path:
    return path if path.is_dir() else path.parent


class GodotModule(GameModule):
    id = "godot"
    label = "Godot"
    guard = GODOT_GUARD

    def options(self) -> Tuple[OptionSpec, ...]:
        return _OPTIONS

    def inspect(self, path: Path, config: Any) -> Dict[str, Any]:
        from src.games.godot.langpack import find_language_root
        from src.games.godot.patcher.package import patch_status
        from src.games.godot.pck.crypto import PCKEncryptionError, PCKKeyRequiredError
        from src.games.godot.pck.reader import CustomPckSignatureError, PCKReader
        from src.games.godot.project import FULL_COPY, find_launcher, pack_size, pick_game_file

        folder = _folder(path)
        info: Dict[str, Any] = {
            "ok": False, "project_dir": str(folder), "name": folder.name, "notices": [], "problem": "",
            "writable": probe_directory_writable(str(folder)),
        }

        def notice(key: str) -> None:
            info["notices"].append({"level": "warn", "key": key, "default": ""})

        if not info["writable"]:
            notice("project_not_writable")
        key = str(config.game_options(self.id).get("pck_key") or "")
        try:
            pack = pick_game_file(folder, key)
        except CustomPckSignatureError:
            return {**info, "ok": True, "problem": "game_problem_godot_custom"}
        except (OSError, PCKEncryptionError):
            notice("game_not_recognized")
            return info
        launcher = find_launcher(pack)
        size = pack_size(pack)
        if find_language_root(folder):
            output = "external/mods/lang_{language}"
        else:
            full = self.option_value(config, next(option for option in _OPTIONS if option.id == "patch_strategy")) == "repack"
            output = FULL_COPY if full else "godotlocalizer_patch.pck"
        info.update(ok=True, name=pack.stem, launcher=str(launcher or ""), output=output, facts=[[size["name"], size["size"]]])
        try:
            reader = PCKReader(pack, key=key or None)
            reader.open()
            reader.verify_key()
        except PCKKeyRequiredError:
            info["problem"] = "game_problem_godot_key"
        except PCKEncryptionError:
            info["problem"] = "game_problem_godot_key"
            notice("godot_key_wrong")
        except (OSError, ValueError):
            info["ok"] = False
            notice("godot_unreadable")
        if patch_status(folder, pack).game_updated:
            notice("godot_game_updated")
        return info

    def count_lines(self, path: Path, config: Any) -> Optional[int]:
        from src.games.godot.reading import read_text
        try:
            return len(read_text(_folder(path), {**self.run_options(config), "gdre_path": ""}, "auto", config.get_ui_text).texts())
        except (RunFailed, OSError, ValueError):
            return None

    def has_translation(self, path: Path, language: str, config: Any) -> bool:
        return bool(language) and language.lower() in [name.lower() for name in self.translated_languages(path, config)]

    def translated_languages(self, path: Path, config: Any) -> List[str]:
        from src.games.godot.project import is_locale, our_translations
        found: List[str] = []
        for locale, _files in our_translations(_folder(path)):
            if locale:
                name = next((name for name, code in RENPY_TO_API_LANG.items() if is_locale(code, locale)), locale)
                found.append(name)
        return list(dict.fromkeys(found))

    def tools(self) -> Tuple[ToolSpec, ...]:
        from src.games.godot.tools import TOOLS
        return TOOLS

    def run_tool(self, action_id: str, ctx: ToolContext, language: str = "") -> ToolResult:
        from src.games.godot.tools import run
        return run(action_id, ctx)

    def revert(self, path: Path, config: Any, language: str = "") -> RevertResult:
        """Also takes out what GodotLocalizer added: the files have the same names."""
        from src.games.godot.project import is_locale, our_translations, override_without_us
        from src.games.removal import remove_empty, take_out

        folder = _folder(path)
        code = RENPY_TO_API_LANG.get(language, language)
        files = [file for locale, found in our_translations(folder) for file in found
                 if not (language and locale) or is_locale(locale, code)]
        rewrite: Dict[Path, bytes] = {}
        ours_removed = any(file.parent == folder and file.suffix == ".gd" for file in files)
        cleaned = override_without_us(folder)
        # Our line without its script: left behind when somebody deleted the files by hand.
        if cleaned is not None and (ours_removed or not our_translations(folder)):
            config_file = folder / "override.cfg"
            if cleaned:
                rewrite[config_file] = cleaned
            else:
                files.append(config_file)
        if not files and not rewrite:
            raise RunFailed(config.get_ui_text("tool_revert_none"))
        backup = take_out(files, folder, config, path, self.id, rewrite)
        for pack in {file.parents[len(file.relative_to(folder).parts) - 4] for file in files
                     if file.relative_to(folder).parts[0] == "external"}:
            remove_empty(pack)
        records = Path(run_record_file(config, str(path), language or "x", self.id))
        for record in [records] if language else records.parent.glob("*.json"):
            record.unlink(missing_ok=True)      # the texts stay in the translation cache
        return RevertResult(files=len(files) + len(rewrite), backup=str(backup))

    def open(self, ctx: RunContext) -> GameSession:
        from src.games.godot.session import GodotSession
        return GodotSession(ctx)


GODOT = GodotModule()
