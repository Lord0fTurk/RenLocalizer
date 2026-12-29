# -*- coding: utf-8 -*-
"""Unity as the app sees it."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.games.base import (
    Choice, GameModule, GameSession, OptionSpec, RevertResult, RunContext, RunFailed, ToolContext, ToolResult, ToolSpec,
)
from src.games.unity.display import DEFAULT_TEMPLATE
from src.games.unity.guard import UNITY_GUARD
from src.games.unity.hook_layout import LINUX_LAUNCH_SCRIPT
from src.pipeline.constants import RENPY_TO_API_LANG
from src.utils.path_manager import probe_directory_writable, run_record_file


def _switch(name: str, key: str, title: str, hint: str, default: bool = True, place: str = "settings") -> OptionSpec:
    return OptionSpec(name, "switch", (f"unity_{key}_title", title), (f"unity_{key}_hint", hint),
                      default=default, place=place)


_OPTIONS = (
    OptionSpec("font_mode", "choice", ("unity_font_mode_title", "Font of the translation"), default="auto", place="run",
               choices=(
        Choice("auto", ("unity_font_auto", "Automatic"),
               ("unity_font_auto_hint", "The game keeps its fonts; missing letters come from a fallback font."),
               recommended=True),
        Choice("system", ("unity_font_system", "Font of this computer"),
               ("unity_font_system_hint", "Every text uses the named font.")),
        Choice("file", ("unity_font_file", "Font file"),
               ("unity_font_file_hint", "A .ttf or .otf file installed on this computer.")),
    )),
    OptionSpec("font_name", "text", ("unity_font_name_title", "Font name"),
               ("unity_font_name_hint", "Only for \"Font of this computer\". Empty: Arial."), default="", place="run"),
    OptionSpec("font_path", "file", ("unity_font_path_title", "Font file"),
               ("unity_font_path_hint", "Only for \"Font file\"."), default="", place="run"),
    _switch("patch_loose_files", "loose", "Also change the game's loose text files",
            "Only when some texts stay untranslated. The original files are kept as .bak.", False, "run"),
    _switch("download_runtime", "runtime", "Download the mod loader when it is missing",
            "BepInEx and XUnity.AutoTranslator (free, MIT licences) from GitHub, into the game folder."),
    _switch("harvest_assets", "harvest_assets", "Read asset and scene files", "Most of a game's text is here.", place="developer"),
    _switch("harvest_code", "harvest_code", "Read texts in the game's code", "Messages built by scripts.", place="developer"),
    _switch("harvest_streaming", "harvest_streaming", "Read loose data files", "Files in StreamingAssets.", place="developer"),
    _switch("harvest_localization", "harvest_localization", "Read language tables", "The game's own translation files.", place="developer"),
    _switch("harvest_memory_guard", "memory_guard", "Skip files too large for this computer's memory",
            "Turn off only with plenty of free memory.", place="developer"),
    _switch("harvest_isolated", "isolated", "Read asset files in a separate process",
            "A damaged file then cannot close the app.", place="developer"),
    _switch("harvest_split_data_lines", "split_data", "Take only the words out of script data lines",
            "Lines like key=\"a|b\" are code with words inside.", place="developer"),
    _switch("ignore_engine_placeholders", "placeholders", "Skip Unity's sample texts",
            "New Text, Button, Option A and similar.", place="developer"),
    OptionSpec("ignore_rules", "text", ("unity_ignore_title", "Texts never to translate"),
               ("unity_ignore_hint", "Separated by ;  A trailing * matches a beginning, re: a pattern."), default="", place="developer"),
    _switch("rtl_static_shaping", "rtl", "Join Arabic letters and fix the direction",
            "Unity cannot draw Arabic, Persian or Hebrew correctly by itself.", place="developer"),
    _switch("bilingual_mode", "bilingual", "Show the original below the translation",
            "Good for learning a language.", False),
    OptionSpec("bilingual_template", "text", ("unity_template_title", "Form of the two-language text"),
               ("unity_template_hint", "{target} is the translation, {source} the original, \\n a new line."),
               default=DEFAULT_TEMPLATE.replace("\n", "\\n"), place="developer"),
)


def our_dictionaries(root: Path) -> Dict[str, List[Path]]:
    """Language code -> the files this app wrote for it."""
    from src.games.unity.hook_layout import DICTIONARY_FILE, SUBSTITUTIONS_FILE

    found: Dict[str, List[Path]] = {}
    for dictionary in sorted((root / "BepInEx" / "Translation").glob(f"*/Text/{DICTIONARY_FILE}")):
        substitutions = dictionary.with_name(SUBSTITUTIONS_FILE)
        found[dictionary.parents[1].name] = [dictionary, *([substitutions] if substitutions.is_file() else [])]
    return found


def language_name(code: str) -> str:
    """"tr" -> "turkish"; the code itself when the app has no name for it."""
    return next((name for name, api in RENPY_TO_API_LANG.items() if api.lower() == code.lower()), code)


def game_root(path: Path) -> Path:
    if path.is_file() or path.name.endswith("_Data"):
        return path.parent
    return path


def _launcher(root: Path, profile: Any) -> Path | None:
    """The game's program; for a Linux game with the mod loader its script, which alone loads the translation."""
    script = root / LINUX_LAUNCH_SCRIPT
    return script if profile.is_linux_build and script.is_file() else profile.game_exe


class UnityModule(GameModule):
    id = "unity"
    label = "Unity"
    guard = UNITY_GUARD

    def options(self) -> Tuple[OptionSpec, ...]:
        return _OPTIONS

    def inspect(self, path: Path, config: Any) -> Dict[str, Any]:
        from src.games.unity.engine_profiler import EngineProfiler
        from src.games.unity.hook_manager.installer import HookInstaller

        root = game_root(path)
        info: Dict[str, Any] = {
            "ok": False, "project_dir": str(root), "name": root.name, "notices": [], "problem": "",
            "writable": probe_directory_writable(str(root)),
        }

        def notice(key: str, default: str, level: str = "warn") -> None:
            info["notices"].append({"level": level, "key": key, "default": default})

        try:
            profile = EngineProfiler.profile_game(path)
        except (OSError, ValueError):
            notice("game_not_recognized", "")
            return info
        if not info["writable"]:
            notice("project_not_writable", "")
        info.update(
            ok=True, launcher=str(_launcher(root, profile) or ""), output="BepInEx/Translation/{language}",
            facts=[["IL2CPP" if profile.is_il2cpp else "Mono", "64-bit" if profile.is_64bit else "32-bit"]])
        if not (profile.is_windows_build or profile.is_linux_build):
            notice("unity_platform_unsupported", "Only Windows and Linux games can show the translation.")
        elif HookInstaller.needs_install(
                root, profile.is_64bit, profile.is_il2cpp, profile.metadata_version, profile.is_linux_build):
            notice("unity_will_download",
                   "The first translation downloads BepInEx and XUnity.AutoTranslator into the game folder.", "info")
        return info

    def has_translation(self, path: Path, language: str, config: Any) -> bool:
        return bool(language) and language.lower() in [name.lower() for name in self.translated_languages(path, config)]

    def translated_languages(self, path: Path, config: Any) -> List[str]:
        return [language_name(code) for code in our_dictionaries(game_root(path))]

    def tools(self) -> Tuple[ToolSpec, ...]:
        from src.games.unity.tools import TOOLS
        return TOOLS

    def run_tool(self, action_id: str, ctx: ToolContext, language: str = "") -> ToolResult:
        from src.games.unity.tools import run
        return run(action_id, ctx, language)

    def revert(self, path: Path, config: Any, language: str = "") -> RevertResult:
        """Also takes out what UnityLocalizer added: the files have the same names. The mod loader stays."""
        from src.games.removal import take_out

        root = game_root(path)
        code = RENPY_TO_API_LANG.get(language, language).lower()
        dictionaries = our_dictionaries(root)
        files = [file for found, mine in dictionaries.items() if not language or found.lower() == code
                 for file in mine]
        rewrite: Dict[Path, bytes] = {}
        # Loose files hold one language: they go back when no translation stays.
        if not language or all(found.lower() == code for found in dictionaries):
            for data in root.glob("*_Data"):
                for copy in sorted((data / "StreamingAssets").rglob("*.bak")):
                    original = copy.with_suffix("")
                    if original.is_file():
                        rewrite[original] = copy.read_bytes()
                        files.append(copy)
        if not files:
            raise RunFailed(config.get_ui_text("tool_revert_none"))
        backup = take_out(files, root, config, path, self.id, rewrite)
        records = Path(run_record_file(config, str(path), language or "x", self.id))
        for record in [records] if language else records.parent.glob("*.json"):
            record.unlink(missing_ok=True)      # the texts stay in the translation cache
        return RevertResult(files=len(files), backup=str(backup))

    def open(self, ctx: RunContext) -> GameSession:
        from src.games.unity.session import UnitySession
        return UnitySession(ctx)


UNITY = UnityModule()
