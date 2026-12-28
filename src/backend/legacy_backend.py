# -*- coding: utf-8 -*-
"""Taking over settings from the older, separate apps (asked once, also in Settings).

Part of the QML bridge; QML reaches it as ``appBackend.legacy``.
"""

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot, pyqtProperty

from src.utils import legacy_apps


class LegacyBackend(QObject):
    changed = pyqtSignal()

    def __init__(self, app) -> None:
        super().__init__(app)
        self.app = app
        self._found = legacy_apps.find_old_apps()

    @property
    def config(self):
        return self.app.config

    def _unseen(self):
        return [a for a in self._found if a.name not in self.config.app_settings.old_apps_seen]

    @pyqtProperty(bool, notify=changed)
    def ask(self) -> bool:
        """An app is here that the user has not been asked about."""
        return bool(self._unseen())

    @pyqtProperty(list, notify=changed)
    def apps(self) -> list:
        """What each older app offers, as text for the dialog; never a key."""
        labels = {
            "keys": ("legacy_item_keys", "API keys"), "engine": ("legacy_item_engine", "translation engine"),
            "languages": ("legacy_item_languages", "languages"), "options": ("legacy_item_options", "game options"),
        }
        offers = []
        for app in self._found:
            items = [self.config.get_ui_text(*labels[item]) for item in legacy_apps.preview(app)]
            offers.append({"name": app.name, "items": ", ".join(items)})
        return offers

    def _remember(self) -> None:
        seen = self.config.app_settings.old_apps_seen
        seen.extend(a.name for a in self._found if a.name not in seen)
        self.config.save_config()
        self.changed.emit()

    @pyqtSlot()
    def notNow(self) -> None:
        self._remember()

    @pyqtSlot()
    def takeOver(self) -> None:
        if self.app.isTranslating:
            return
        taken = []
        # Newest first is not known; the first app that has a value wins, and nothing of ours is replaced.
        for app in self._found:
            try:
                taken += legacy_apps.import_settings(app, self.config)
            except Exception:
                self.app.logger.exception("Settings of %s could not be taken over", app.name)
                self.app.logMessage.emit("warning", self.config.get_ui_text(
                    "legacy_import_failed", "The settings of {app} could not be read.").replace("{app}", app.name))
        self._remember()
        if not taken:
            return
        # The running app holds copies of some settings.
        self.app.setSelectedEngine(self.config.translation_settings.selected_engine)
        for signal in (self.app.openaiApiKeyChanged, self.app.geminiApiKeyChanged, self.app.nvidiaApiKeyChanged,
                       self.app.deeplApiKeyChanged, self.app.allowEngineFallbackChanged,
                       self.app.openaiModelChanged, self.app.geminiModelChanged):
            signal.emit()
        self.app.selectedEngineChanged.emit(self.config.translation_settings.selected_engine)
        self.app.game.valuesChanged.emit()
        self.app.refreshUI()
        self.app.logMessage.emit("success", self.config.get_ui_text(
            "legacy_imported", "Settings taken over from the older app."))
