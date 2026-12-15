# -*- coding: utf-8 -*-
"""Glossary list, add/remove, auto-translate, import and export.

Part of the QML bridge; split out of AppBackend. QML reaches it as
``appBackend.glossary``. It shares the app backend's config, settings and logger
through properties, so a replaced config is picked up here too.
"""

import asyncio
import threading

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot, pyqtProperty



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

    def _t(self, key: str, default: str) -> str:
        return self.app._t(key, default)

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
        """Boş hedef alanlarını Google Translate ile çevir."""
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
                msg = "✅ All glossary terms already have translations."
                self.app.logMessage.emit("info", msg)
                self.glossaryToast.emit(msg, "info")
                return

            start_msg = f"🌐 Translating {len(empty_keys)} empty terms via Google..."
            self.app.logMessage.emit("info", start_msg)
            self.glossaryToast.emit(start_msg, "info")
            from src.core.translator import (
                GoogleTranslator,
                TranslationEngine,
                TranslationRequest,
            )
            from src.tools.font_injector import _normalize_lang_code

            ts = getattr(self.config, "translation_settings", None)
            raw_src = getattr(ts, "source_language", "auto") if ts else "auto"
            raw_tgt = getattr(self.app, "_target_language", None) or (
                getattr(ts, "target_language", None) or self.config.default_renpy_language()
            )
            src_lang = _normalize_lang_code(raw_src) if raw_src != "auto" else "auto"
            tgt_lang = _normalize_lang_code(raw_tgt)

            translator = GoogleTranslator(
                config_manager=self.config,
                proxy_manager=self.proxy_manager,
            )
            count = 0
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
                            engine=TranslationEngine.GOOGLE,
                        )
                        for key in chunk
                    ]
                    try:
                        results = loop.run_until_complete(translator.translate_batch(requests))
                        for key, res in zip(chunk, results or []):
                            translated = getattr(res, "translated_text", "") if res else ""
                            if translated and translated != key:
                                self.config.glossary[key] = translated
                                count += 1
                    except Exception:
                        self.logger.warning(
                            "Failed to translate glossary batch starting at index %d", start
                        )
            finally:
                try:
                    loop.run_until_complete(translator.close())
                except Exception:
                    pass
                loop.close()

            self.config.save_glossary()
            self.glossaryChanged.emit()
            done_msg = f"✅ {count} glossary terms translated and saved."
            self.app.logMessage.emit("success", done_msg)
            self.glossaryToast.emit(done_msg, "success")
        except Exception as e:
            err_msg = f"❌ Glossary translation failed: {e}"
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
            msg = f"✅ {count} empty terms filled with source text."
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
            from src.utils.data_transfer import export_glossary_to_file

            glossary = getattr(self.config, "glossary", {})
            export_glossary_to_file(glossary, filepath)
            msg = f"📤 Glossary exported to: {filepath}"
            self.app.logMessage.emit("success", msg)
            self.glossaryToast.emit(msg, "success")
        except Exception as e:
            err_msg = f"❌ Export error: {e}"
            self.app.logMessage.emit("error", err_msg)
            self.glossaryToast.emit(err_msg, "error")

    @pyqtSlot(str)
    def importGlossary(self, filepath: str) -> None:
        """Import glossary from JSON/XLSX/CSV."""
        try:
            from src.utils.data_transfer import import_glossary_from_file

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
            msg = f"📥 Imported: {new_count} new, {updated_count} updated."
            self.app.logMessage.emit("success", msg)
            self.glossaryToast.emit(msg, "success")
        except Exception as e:
            err_msg = f"❌ Import error: {e}"
            self.app.logMessage.emit("error", err_msg)
            self.glossaryToast.emit(err_msg, "error")
