# -*- coding: utf-8 -*-
"""The selected game: its engine, and the options that belong to that engine.

QML reaches it as ``appBackend.game``. The options come from the engine's
module (``GameModule.options()``), so a new engine needs no interface code.
"""

from pathlib import Path
from typing import Any, Dict, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

import src.games.registry as registry
from src.games.base import GameModule, OptionSpec
from src.games.describe import describe_game, solved_by_option
from src.utils.path_manager import folder_key


class GameBackend(QObject):
    gameChanged = pyqtSignal()
    valuesChanged = pyqtSignal()
    chooseRequested = pyqtSignal()                 # the folder fits several engines
    notReady = pyqtSignal(str, arguments=["message"])

    def __init__(self, app) -> None:
        super().__init__(app)
        self.app = app
        self._asked = ""       # the folder the engine question was shown for
        self._announced = ""   # the game the log already names
        for setting in ("output_mode", "scan_engine_common", "activate_language_on_launch",
                        "delete_rpa_after_extract", "translate_character_names", "rpyc_reader"):
            app.settings.on(setting, lambda *_: self.valuesChanged.emit())

    @property
    def config(self):
        return self.app.config

    # ── Which game ───────────────────────────────────────────────────────

    def _info(self) -> Dict[str, Any]:
        """What is known about the selected path; {} while it is still being read."""
        info = self.app._project_info or {}
        return info if info.get("path") and info["path"] == self.app._run_state_path() else {}

    def override_for(self, path: str) -> str:
        return self.config.app_settings.game_type_overrides.get(folder_key(path), "")

    def module(self) -> Optional[GameModule]:
        game_type = self._info().get("game_type", "")
        return registry.load_module(game_type) if registry.is_available(game_type) else None

    def editor_source(self) -> Any:
        """Where the editor finds the selected game's translation; None without a supported game."""
        info = self._info()
        if info:
            module = self.module() if len(info["matches"]) == 1 else None
            return module.editor_source(Path(info["run_path"]), self.config) if module else None
        # Opened before the background scan was done: only recognise the game.
        path = self.app._run_state_path()
        found = registry.detect_game(path, self.override_for(path)) if path else []
        if len(found) != 1 or not registry.is_available(found[0].game_type):
            return None
        module = registry.load_module(found[0].game_type)
        return module.editor_source(module.run_path(Path(path), found[0].root), self.config)

    def run_path(self) -> str:
        return self._info().get("run_path") or self.app._run_state_path()

    def shown(self, info: Dict[str, Any]) -> None:
        """A game was read: tell the page, and ask for the engine once when several fit."""
        self.gameChanged.emit()
        path = info.get("path", "")
        if not path or path == self._announced:
            return
        self._announced = path
        if info.get("ok") and not info.get("tl_mode"):
            self.app.logMessage.emit("info", self.app._t("log_game_detected", "{engine} game detected.").replace(
                "{engine}", " ".join(filter(None, (info["engine_label"], info["engine_version"])))))
        elif not info.get("ok"):
            self.app.logMessage.emit("warning", self._reason(info))
        if len(info.get("matches", [])) > 1 and path != self._asked:
            self._asked = path
            self.chooseRequested.emit()

    def check(self) -> bool:
        """Can the selected game be translated now? If not, the user is told why."""
        info = self._info()
        if not info:  # started before the background scan was done
            path = self.app._run_state_path()
            info = describe_game(path, self.config, self.override_for(path))
            self.app.show_project_info(info)
        if self._is_ready(info):
            return True
        if len(info["matches"]) > 1:
            self.chooseRequested.emit()
        else:
            message = self._reason(info)
            self.app.logMessage.emit("error", message)
            self.notReady.emit(message)
        return False

    def _reason(self, info: Dict[str, Any]) -> str:
        if not info.get("notices"):
            return self.app._t("game_not_recognized", "No supported game was found in this folder.")
        notice = info["notices"][0]
        return self.app._t(notice["key"], notice["default"]).replace("{engine}", notice.get("engine", ""))

    def _is_ready(self, info: Dict[str, Any]) -> bool:
        if not info.get("ok"):
            return False
        if not info.get("problem"):
            return True
        return solved_by_option(registry.load_module(info["game_type"]), self.config, info["problem"])

    @pyqtProperty("QVariantMap", notify=gameChanged)
    def info(self) -> dict:
        """``{type, label, version, problem}`` of the selected game; empty when there is none."""
        info = self._info()
        if not info.get("game_type"):
            return {}
        return {"type": info["game_type"], "label": info["engine_label"], "version": info["engine_version"],
                "problem": info["problem"]}

    @pyqtProperty(bool, notify=gameChanged)
    def ready(self) -> bool:
        return self._is_ready(self._info())

    @pyqtProperty("QStringList", constant=True)
    def supported(self) -> list:
        """The names of the engines this copy can translate."""
        return [registry.LABELS[game_type] for game_type in registry.GAME_TYPES if registry.is_available(game_type)]

    @pyqtProperty("QVariantList", notify=gameChanged)
    def choices(self) -> list:
        """The engines to choose from: the ones that fit, or all when only one or none does."""
        matches = self._info().get("matches", [])
        return matches if len(matches) > 1 else [
            {"type": game_type, "label": registry.LABELS[game_type]} for game_type in registry.GAME_TYPES]

    @pyqtSlot(str)
    def chooseGame(self, game_type: str) -> None:
        """The user names the engine of the selected folder. "" goes back to detecting it."""
        key = folder_key(self.app._run_state_path())
        if self.app._is_translating or not key:
            return
        chosen = self.config.app_settings.game_type_overrides
        chosen.pop(key, None)  # re-added at the end: the oldest answers are dropped first
        if game_type in registry.GAME_TYPES:
            chosen[key] = game_type
        self.config.save_config()
        self._announced = ""
        self.app.refreshProjectInfo()

    # ── Options ──────────────────────────────────────────────────────────

    @pyqtProperty("QVariantList", constant=True)
    def engines(self) -> list:
        """The engines that have options, for the Settings page."""
        return [{"type": game_type, "label": registry.LABELS[game_type]} for game_type in registry.GAME_TYPES
                if registry.is_available(game_type) and registry.load_module(game_type).options()]

    @pyqtProperty("QVariantList", notify=gameChanged)
    def runOptions(self) -> list:
        """The selected game's options on the Translate page."""
        module, problem = self.module(), self._info().get("problem", "")
        if module is None:
            return []
        return [self._option_map(option, problem) for option in module.options()
                if option.place == "run" or (problem and option.required_when == problem)]

    @pyqtSlot(str, result="QVariantList")
    def settingsOptions(self, game_type: str) -> list:
        """The options of an engine, for the Settings page. The technical ones only
        with the developer settings on, or when they were changed: a setting that
        does something must never be out of sight."""
        if not registry.is_available(game_type):
            return []
        expert = bool(self.config.app_settings.developer_mode)
        module = registry.load_module(game_type)
        return [self._option_map(option) for option in module.options()
                if expert or option.place != "developer"
                or module.option_value(self.config, option) != option.clean(option.default)]

    @staticmethod
    def _option_map(option: OptionSpec, problem: str = "") -> Dict[str, Any]:
        def text(pair) -> Dict[str, str]:
            return {"key": pair[0], "text": pair[1]}
        return {
            "id": option.id, "kind": option.kind, "title": text(option.title), "hint": text(option.hint),
            "required": bool(problem) and option.required_when == problem,
            "choices": [{"value": choice.value, "title": text(choice.title), "hint": text(choice.hint),
                         "recommended": choice.recommended}
                        for choice in option.choices],
        }

    @pyqtProperty("QVariantMap", notify=valuesChanged)
    def values(self) -> dict:
        """engine -> option -> value"""
        found: Dict[str, Dict[str, Any]] = {}
        for engine in self.engines:
            module = registry.load_module(engine["type"])
            found[module.id] = {option.id: module.option_value(self.config, option) for option in module.options()}
        return found

    @pyqtSlot(str, str, "QVariant")
    def setOption(self, game_type: str, option_id: str, value: Any) -> None:
        if self.app._is_translating or not registry.is_available(game_type):
            return
        module = registry.load_module(game_type)
        option = next((option for option in module.options() if option.id == option_id), None)
        if option is None or (option.kind == "choice" and option.clean(value) != value):
            return
        module.set_option(self.config, option, option.clean(value))
        self.config.save_config()
        self.valuesChanged.emit()
        self.app.refreshProjectInfo()  # an option can change what the card warns about
