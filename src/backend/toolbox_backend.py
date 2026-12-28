# -*- coding: utf-8 -*-
"""The Toolbox page: tools for every game, then those of the selected game's engine.

QML reaches it as ``appBackend.toolbox``. The engine's tools come from its
module (``GameModule.tools()``), so a new engine needs no interface code.
"""

import threading
from typing import Any, Dict, Optional, Tuple

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from src.games.base import RunFailed, ToolAction, ToolContext, ToolResult, ToolSpec

SHARED_TOOLS = (
    ToolSpec("revert", ("tool_revert_title", "Remove the translation"),
             ("tool_revert_desc", "Takes the files RenLocalizer added out of the game. They are kept in the app's data folder."),
             "undo2", (
        ToolAction("revert", ("btn_tool_revert", "Remove translation"),
                   ("tool_revert_confirm", "Take the translation \"{lang}\" out of this game?"),
                   needs_language=True, changes_game=True),)),
)


class ToolboxBackend(QObject):
    toolsChanged = pyqtSignal()
    busyChanged = pyqtSignal()
    confirmRequested = pyqtSignal("QVariantMap", arguments=["question"])
    notify = pyqtSignal(str, str, arguments=["level", "message"])
    _finished = pyqtSignal(object, bool)

    def __init__(self, app) -> None:
        super().__init__(app)
        self.app = app
        self._busy = False
        self._pending: Optional[Tuple[ToolAction, str, str, str]] = None  # what the open question is about
        self._finished.connect(self._on_finished)
        app.game.gameChanged.connect(self.toolsChanged)

    @property
    def config(self):
        return self.app.config

    # ── What the page shows ──────────────────────────────────────────────

    @pyqtProperty("QVariantList", notify=toolsChanged)
    def tools(self) -> list:
        module = self.app.game.module()
        return [self._tool_map(tool) for tool in (*SHARED_TOOLS, *(module.tools() if module else ()))]

    @staticmethod
    def _tool_map(tool: ToolSpec) -> Dict[str, Any]:
        def text(pair) -> Dict[str, str]:
            return {"key": pair[0], "text": pair[1]}
        return {
            "id": tool.id, "title": text(tool.title), "desc": text(tool.desc), "icon": tool.icon,
            "symptom": text(tool.symptom) if tool.symptom else None,
            "needsLanguage": any(action.needs_language for action in tool.actions),
            "actions": [{"id": action.id, "title": text(action.title), "needsLanguage": action.needs_language,
                         "needs": action.needs}
                        for action in tool.actions],
        }

    @pyqtProperty("QStringList", notify=toolsChanged)
    def languages(self) -> list:
        """The languages the selected game has a translation in."""
        source = self.app.game.editor_source()
        if source is None:
            return []
        # A translation made by the older separate app has no record, but the game holds it.
        return list(dict.fromkeys([*source.languages(), *source.module.translated_languages(source.run_path, self.config)]))

    @pyqtProperty(str, notify=toolsChanged)
    def defaultLanguage(self) -> str:
        """The target language when the game has it, else the first one."""
        languages = self.languages
        target = (self.app._target_language or "").lower()
        return next((name for name in languages if name.lower() == target), languages[0] if languages else "")

    @pyqtProperty(bool, notify=busyChanged)
    def busy(self) -> bool:
        return self._busy

    @pyqtSlot()
    def refresh(self) -> None:
        self.toolsChanged.emit()

    # ── Running ──────────────────────────────────────────────────────────

    @pyqtSlot(str, str)
    def runTool(self, action_id: str, language: str) -> None:
        self.runToolWith(action_id, language, "")

    @pyqtSlot(str, str, str)
    def runToolWith(self, action_id: str, language: str, picked: str) -> None:
        """*picked* is the file or folder the user chose for an action that needs one."""
        source = self.app.game.editor_source()
        if source is None:
            self._tell("error", self.app._t("log_select_game", "Please select a game folder or EXE first."))
            return
        action = next((action for tool in (*SHARED_TOOLS, *source.module.tools()) for action in tool.actions
                       if action.id == action_id), None)
        if action is None or (action.needs_language and not language) or (action.needs and not picked):
            return
        if action.confirm[0]:
            if self._may_run(action):
                self._pending = (action, language, source.root, picked)
                self.confirmRequested.emit({
                    "text": self.app._t(*action.confirm).replace("{lang}", language),
                    "button": self.app._t(*action.title)})
            return
        self._start(action, language, source, picked)

    @pyqtSlot()
    def confirmTool(self) -> None:
        """The user said yes to the question of ``confirmRequested``."""
        pending, self._pending = self._pending, None
        source = self.app.game.editor_source()
        if pending and source and source.root == pending[2]:
            self._start(pending[0], pending[1], source, pending[3])

    def _may_run(self, action: ToolAction) -> bool:
        if self._busy:
            return False
        if action.changes_game and self.app._is_translating:
            self._tell("warning", self.app._t("tool_err_translating", "A translation is running. Stop it first."))
            return False
        return True

    def _start(self, action: ToolAction, language: str, source: Any, picked: str = "") -> None:
        if not self._may_run(action):
            return
        module, path, config = source.module, source.run_path, self.config
        settings = config.translation_settings
        ctx = ToolContext(path, config, settings.target_language or config.default_renpy_language(), picked)

        def work() -> None:
            try:
                if action.id == "revert":
                    done = module.revert(path, config, language)
                    result = ToolResult(config.get_ui_text(
                        "tool_revert_done", "{count} files were taken out of the game. They are kept in: {path}"
                    ).replace("{count}", str(done.files)).replace("{path}", done.backup))
                else:
                    result = module.run_tool(action.id, ctx, language)
            except RunFailed as exc:
                result = ToolResult(str(exc), "error")
            except Exception as exc:
                self.app.logger.exception("Tool %s failed", action.id)
                result = ToolResult(str(exc), "error")
            self._finished.emit(result, action.changes_game)

        self._busy = True
        self.busyChanged.emit()
        self.app.logMessage.emit("info", f"{self.app._t(*action.title)}...")
        threading.Thread(target=work, daemon=True).start()

    def _on_finished(self, result: ToolResult, changed_game: bool) -> None:
        self._busy = False
        self.busyChanged.emit()
        self._tell(result.level, result.text)
        self.app.glossary.glossaryChanged.emit()
        self.toolsChanged.emit()
        if changed_game:
            self.app.refreshProjectInfo()

    def _tell(self, level: str, message: str) -> None:
        self.app.logMessage.emit(level, message)
        self.notify.emit(level, message)
