# -*- coding: utf-8 -*-
"""Glossary list, add/remove, auto-translate, import and export.

Part of the QML bridge; split out of AppBackend. QML reaches it as
``appBackend.glossary``. It shares the app backend's config, settings and logger
through properties, so a replaced config is picked up here too.
"""

import asyncio
import threading

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot, pyqtProperty

from src.games.guard import NoGuard
from src.pipeline.constants import RENPY_TO_API_LANG
from src.translation.base import TranslationRequest
from src.translation.factory import build_translator, engine_enum
from src.utils.engine_registry import engine_spec


class GlossaryBackend(QObject):
    glossaryChanged = pyqtSignal()
    translatingChanged = pyqtSignal()
    glossaryToast = pyqtSignal(str, str)

    def __init__(self, app) -> None:
        super().__init__(app)
        self.app = app
        self._is_translating: bool = False
        app.settings.on("glossary", lambda: self.glossaryChanged.emit())

    # Shared state lives on the app backend.
    @property
    def config(self):
        return self.app.config

    @property
    def settings(self):
        return self.app.settings

    @property
    def logger(self):
        return self.app.logger

    @property
    def proxy_manager(self):
        return self.app.proxy_manager

    def _t(self, key: str, default: str, **values) -> str:
        text = self.app._t(key, default)
        for name, value in values.items():
            text = text.replace("{%s}" % name, str(value))
        return text

    # ── 📚 Sözlük Yönetimi (Glossary Management) ──────────────────────────

    @pyqtProperty(list, notify=glossaryChanged)
    def glossaryList(self) -> list:
        return self.settings.get_glossary_list()

    @pyqtProperty(bool, notify=translatingChanged)
    def isTranslating(self) -> bool:
        return self._is_translating

    @pyqtSlot(str, str)
    def addGlossaryItem(self, source: str, target: str) -> None:
        self.settings.add_glossary_item(source, target)

    @pyqtSlot(str, str, str)
    def updateGlossaryItem(self, old_source: str, new_source: str, target: str) -> None:
        old_key = (old_source or "").strip()
        new_key = (new_source or "").strip()
        new_val = (target or "").strip()
        if not new_key:
            return
        if not hasattr(self.config, "glossary"):
            self.config.glossary = {}
        if old_key and old_key != new_key:
            self.config.glossary.pop(old_key, None)
        self.config.glossary[new_key] = new_val
        self.config.save_glossary()
        self.glossaryChanged.emit()

    @pyqtSlot(str)
    def removeGlossaryItem(self, source: str) -> None:
        self.settings.remove_glossary_item(source)

    @pyqtSlot()
    def translateEmptyGlossary(self) -> None:
        """Boş hedef alanlarını seçili çeviri servisiyle çevir."""
        if self._is_translating:
            return
        threading.Thread(
            target=self._translate_empty_glossary_thread, daemon=True
        ).start()

    def _translate_empty_glossary_thread(self) -> None:
        self._is_translating = True
        self.translatingChanged.emit()
        try:
            if not hasattr(self.config, "glossary"):
                return
            empty_keys = [k for k, v in self.config.glossary.items() if not v]
            if not empty_keys:
                msg = self._t("glossary_msg_none_empty", "All words already have a translation.")
                self.app.logMessage.emit("info", msg)
                self.glossaryToast.emit(msg, "info")
                return

            engine_id = self.settings.get_selected_engine()
            engine = engine_enum(engine_id)
            label = engine_spec(engine_id).label
            if self.app._is_builtin_local_llm(engine) and not self.app.llama_server.is_running():
                msg = self._t("editor_suggest_server", "Start the local model server first (AI settings).")
                self.app.logMessage.emit("warning", msg)
                self.glossaryToast.emit(msg, "warning")
                return
            # Its own translator: a running translation may be using the app's.
            translator = build_translator(engine_id, self.config, self.proxy_manager)
            if translator is None:
                raise RuntimeError(label)

            start_msg = self._t(
                "glossary_msg_translating", "Translating {count} words with {engine}...",
                count=len(empty_keys), engine=label)
            self.app.logMessage.emit("info", start_msg)
            self.glossaryToast.emit(start_msg, "info")

            module = self.app.game.module()
            guard = module.guard if module else NoGuard()

            ts = getattr(self.config, "translation_settings", None)
            raw_src = getattr(ts, "source_language", "auto") if ts else "auto"
            raw_tgt = getattr(self.app, "_target_language", None) or (
                getattr(ts, "target_language", None) or self.config.default_renpy_language()
            )
            src_lang = RENPY_TO_API_LANG.get(raw_src.lower(), raw_src)
            tgt_lang = RENPY_TO_API_LANG.get(raw_tgt.lower(), raw_tgt)

            count = 0
            error = ""
            chunk_size = 25
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                for start in range(0, len(empty_keys), chunk_size):
                    chunk = empty_keys[start : start + chunk_size]
                    requests = [
                        TranslationRequest(
                            text=key,
                            source_lang=src_lang,
                            target_lang=tgt_lang,
                            engine=engine, guard=guard,
                        )
                        for key in chunk
                    ]
                    try:
                        results = loop.run_until_complete(translator.translate_batch(requests))
                        for key, res in zip(chunk, results or []):
                            if not (res and res.success):
                                error = getattr(res, "error", "") or label
                                continue
                            translated = res.translated_text
                            if translated and translated != key:
                                self.config.glossary[key] = translated
                                count += 1
                    except Exception as exc:
                        error = str(exc) or label
                        self.logger.warning(
                            "Failed to translate glossary batch starting at index %d: %s", start, exc
                        )
            finally:
                try:
                    loop.run_until_complete(translator.close())
                except Exception:
                    pass
                loop.close()

            if error and not count:
                raise RuntimeError(error)
            self.config.save_glossary()
            self.glossaryChanged.emit()
            done_msg = self._t("glossary_msg_translated", "{count} words were translated.", count=count)
            self.app.logMessage.emit("success", done_msg)
            self.glossaryToast.emit(done_msg, "success")
        except Exception as e:
            err_msg = self._t("glossary_msg_translate_failed", "The words could not be translated: {error}", error=e)
            self.app.logMessage.emit("error", err_msg)
            self.glossaryToast.emit(err_msg, "error")
        finally:
            self._is_translating = False
            self.translatingChanged.emit()

    @pyqtSlot()
    def fillEmptyGlossaryWithSource(self) -> None:
        """Fill empty targets with source text."""
        if not hasattr(self.config, "glossary"):
            return
        count = 0
        for k, v in self.config.glossary.items():
            if not v:
                self.config.glossary[k] = k
                count += 1
        if count > 0:
            self.config.save_glossary()
            self.glossaryChanged.emit()
            msg = self._t("glossary_msg_filled", "{count} words stay as they are.", count=count)
            self.app.logMessage.emit("success", msg)
            self.glossaryToast.emit(msg, "success")
        else:
            msg = self._t("log_empty_terms_none", "No empty terms to fill.")
            self.app.logMessage.emit("info", msg)
            self.glossaryToast.emit(msg, "info")

    @pyqtSlot(str)
    def exportGlossary(self, filepath: str) -> None:
        """Export glossary to JSON/XLSX/CSV."""
        try:
            from src.glossary.data_transfer import export_glossary_to_file

            glossary = getattr(self.config, "glossary", {})
            export_glossary_to_file(glossary, filepath)
            msg = self._t("glossary_msg_exported", "The glossary was saved: {path}", path=filepath)
            self.app.logMessage.emit("success", msg)
            self.glossaryToast.emit(msg, "success")
        except Exception as e:
            err_msg = self._t("glossary_msg_export_failed", "The glossary could not be saved: {error}", error=e)
            self.app.logMessage.emit("error", err_msg)
            self.glossaryToast.emit(err_msg, "error")

    @pyqtSlot(str)
    def importGlossary(self, filepath: str) -> None:
        """Import glossary from JSON/XLSX/CSV."""
        try:
            from src.glossary.data_transfer import import_glossary_from_file

            imported = import_glossary_from_file(filepath)
            if not hasattr(self.config, "glossary"):
                self.config.glossary = {}
            new_count = 0
            updated_count = 0
            for src, tgt in imported.items():
                if src in self.config.glossary:
                    if self.config.glossary[src] != tgt and tgt:
                        self.config.glossary[src] = tgt
                        updated_count += 1
                else:
                    self.config.glossary[src] = tgt
                    new_count += 1
            self.config.save_glossary()
            self.glossaryChanged.emit()
            msg = self._t("glossary_msg_imported", "{added} words added, {updated} changed.", added=new_count, updated=updated_count)
            self.app.logMessage.emit("success", msg)
            self.glossaryToast.emit(msg, "success")
        except Exception as e:
            err_msg = self._t("glossary_msg_import_failed", "The file could not be read: {error}", error=e)
            self.app.logMessage.emit("error", err_msg)
            self.glossaryToast.emit(err_msg, "error")
