# -*- coding: utf-8 -*-
"""
AppBackend - RenLocalizer Python-QML Köprüsü
==================================================

RenLocalizer çeviri akışı için Python-QML köprü katmanı.
Google Translate ve AI motorları (OpenAI, DeepSeek, LocalLLM) ile
çeviri sürecini yönetir.
"""

import logging
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot, pyqtProperty, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import QSystemTrayIcon

from src.utils.child_env import game_environment
from src.utils.config import ConfigManager
from src.version import VERSION
from src.translation import (
    TranslationManager,
    TranslationEngine,
)
from src.translation.local_llm_server import (
    LlamaServerError,
    LlamaServerManager,
    cleanup_stale_server,
)
from src.translation.proxy_manager import ProxyManager
from src.translation.ai_translator import (
    OPENROUTER_MIN_CONCURRENCY,
    OPENROUTER_MIN_MAX_TOKENS,
    OPENROUTER_MIN_SCENE_LINES,
    effective_openai_model,
    uses_openrouter,
)
from src.translation.factory import build_translator, engine_enum
from src.utils.engine_registry import (
    ENGINES as ENGINE_SPECS,
    is_llm_engine,
    normalize_engine_id,
    shows_api_quality_note,
)
from src.backend.game_backend import GameBackend
from src.games.describe import describe_game
from src.pipeline import GameRunner
from src.pipeline.base import PipelineStage
from src.backend.pipeline_worker import QtPipelineWorker
from src.backend.proxy_backend import ProxyBackend
from src.backend.toolbox_backend import ToolboxBackend
from src.backend.glossary_backend import GlossaryBackend
from src.backend.legacy_backend import LegacyBackend
from src.backend.settings_backend import SettingsBackend

# The completion dialog asks for support only after this many finished runs (never on the first ones).
SUPPORT_PROMPT_MIN_RUNS = 3


def _normalize_path(raw: str) -> str:
    """QML file:// URI'sini veya ham yolu OS path'e dönüştür."""
    if not raw:
        return raw
    clean_raw = raw.strip('"')
    # Eğer girdi düz bir OS yolu ise (URL şeması içermiyorsa), doğrudan temizle ve dön
    if "://" not in clean_raw:
        return os.path.normpath(clean_raw)
    local = QUrl(clean_raw).toLocalFile()
    if local:
        return os.path.normpath(local)
    try:
        parsed = urllib.parse.urlparse(clean_raw)
        path_str = parsed.path
        if sys.platform == "win32" and path_str.startswith("/"):
            path_str = path_str[1:]
        return os.path.normpath(urllib.parse.unquote(path_str))
    except Exception:
        return os.path.normpath(urllib.parse.unquote(clean_raw))


class AppBackend(QObject):
    """
    RenLocalizer — Python-QML köprüsü.

    Google Translate ve AI motorları (OpenAI, DeepSeek, LocalLLM) ile çeviri akışını yönetir.
    """

    # ── Signals (QML tarafından dinlenir) ────────────────────────────────
    logMessage = pyqtSignal(str, str, arguments=["level", "message"])
    progressChanged = pyqtSignal(int, int, str, arguments=["current", "total", "text"])
    stageChanged = pyqtSignal(str, str, arguments=["stage", "displayName"])
    translationStarted = pyqtSignal()
    translationFinished = pyqtSignal(bool, str, arguments=["success", "message"])
    # A line as it is translated (speaker, original, translation), about once per batch.
    lineTranslated = pyqtSignal(str, str, str, arguments=["speaker", "original", "translation"])
    # Internal: worker thread -> GUI thread hand-off after llama-server start.
    _builtinServerPrepared = pyqtSignal(bool, str)
    statsReady = pyqtSignal(
        int, int, int, arguments=["total", "translated", "untranslated"]
    )
    completionSummary = pyqtSignal(
        str,
        str,
        str,
        str,
        int,
        arguments=[
            "title",
            "message",
            "outputPath",
            "diagnosticPath",
            "reviewNoteCount",
        ],
    )
    completionStatsChanged = pyqtSignal()
    warningMessage = pyqtSignal(str, str, arguments=["title", "message"])
    updateAvailable = pyqtSignal(
        str, str, str, arguments=["currentVersion", "latestVersion", "releaseUrl"]
    )
    updateCheckFinished = pyqtSignal(bool, str, arguments=["hasUpdate", "message"])
    updateMetadataChanged = pyqtSignal()
    updateDownloadProgress = pyqtSignal(
        float, str, arguments=["progress", "statusText"]
    )
    updateDownloadStateChanged = pyqtSignal(
        str, str, arguments=["state", "errorMessage"]
    )
    _updateReadyToApply = pyqtSignal(object)
    updateBootNotification = pyqtSignal(
        str, str, str, arguments=["event", "version", "error"]
    )
    projectInfoChanged = pyqtSignal()
    resumeInfoChanged = pyqtSignal()
    existingTranslationChanged = pyqtSignal()
    estimateChanged = pyqtSignal()
    # Internal: line counting thread -> GUI thread (generation, line count)
    _linesCounted = pyqtSignal(int, int)
    recentProjectsChanged = pyqtSignal()
    # Internal: project inspection thread -> GUI thread (generation, info)
    _projectInfoReady = pyqtSignal(int, object)
    # ── Settings Signals (QML Two-way bindings) ────────────────────────
    maxThreadsChanged = pyqtSignal()
    requestDelayChanged = pyqtSignal()
    maxBatchSizeChanged = pyqtSignal()
    multiEndpointChanged = pyqtSignal()
    lingvaFallbackChanged = pyqtSignal()
    aggressiveRetryChanged = pyqtSignal()
    useCacheChanged = pyqtSignal()
    uiTriggerChanged = pyqtSignal()
    languageChanged = pyqtSignal(str)
    enableDeepScanChanged = pyqtSignal()
    enableDesktopNotificationsChanged = pyqtSignal()
    developerModeChanged = pyqtSignal()
    advancedNoteChanged = pyqtSignal()
    checkForUpdatesOnStartupChanged = pyqtSignal()
    selectedEngineChanged = pyqtSignal(str)
    openaiApiKeyChanged = pyqtSignal()
    openaiModelChanged = pyqtSignal()
    engineLimitsChanged = pyqtSignal()
    openaiBaseUrlChanged = pyqtSignal()
    geminiApiKeyChanged = pyqtSignal()
    geminiModelChanged = pyqtSignal()
    geminiSafetySettingsChanged = pyqtSignal()
    nvidiaApiKeyChanged = pyqtSignal()
    deeplApiKeyChanged = pyqtSignal()
    allowEngineFallbackChanged = pyqtSignal()
    nvidiaModelChanged = pyqtSignal()
    localLlmUrlChanged = pyqtSignal()
    localLlmModelChanged = pyqtSignal()
    localLlmModeChanged = pyqtSignal()
    localLlmGgufPathChanged = pyqtSignal()
    localLlmServerPathChanged = pyqtSignal()
    localLlmBackendChanged = pyqtSignal()
    localLlmGpuLayersChanged = pyqtSignal()
    localLlmCtxSizeChanged = pyqtSignal()
    localServerStatusChanged = pyqtSignal()
    libretranslateUrlChanged = pyqtSignal()
    libretranslateApiKeyChanged = pyqtSignal()
    customEndpointUrlChanged = pyqtSignal()
    customEndpointApiKeyChanged = pyqtSignal()
    aiTemperatureChanged = pyqtSignal()
    aiTimeoutChanged = pyqtSignal()
    aiMaxTokensChanged = pyqtSignal()
    aiBatchSizeChanged = pyqtSignal()
    aiRetryCountChanged = pyqtSignal()
    aiConcurrencyChanged = pyqtSignal()
    aiRequestDelayChanged = pyqtSignal()
    enableParallelBatchChanged = pyqtSignal()
    aiCustomSystemPromptChanged = pyqtSignal()
    aiModelProfileChanged = pyqtSignal()
    hyMt2StatusChanged = pyqtSignal()
    aiBatchFormatChanged = pyqtSignal()
    aiSceneBatchSizeChanged = pyqtSignal()
    themeModeChanged = pyqtSignal(str)
    accentPresetChanged = pyqtSignal(str)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        self._version = VERSION

        # ── ConfigManager ────────────────────────────────────────────────
        self.config = ConfigManager()

        # Settings are plain attribute writes; write them out shortly after they
        # change instead of only on a clean exit (a crash used to lose them).
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setInterval(5000)
        self._autosave_timer.timeout.connect(self._autosave_config)
        self._autosave_timer.start()

        # ── Migration to 2.8.6 ───────────────────────────────────────────
        # Reset previously forced-false settings to True once.
        migration_marker = Path(self.config.data_dir) / ".migrated_286"
        if not migration_marker.exists():
            self.config.translation_settings.enable_rpyc_reader = True
            self.config.translation_settings.enable_deep_scan = True
            try:
                self.config.save_config()
                migration_marker.touch()
            except Exception as e:
                self.logger.warning(f"Could not write migration marker: {e}")

        # Gerekmeyen ağır özellikleri kapat (hız + bellek tasarrufu)
        self.config.translation_settings.enable_deep_extraction = False
        self.config.translation_settings.enable_unrpyc_decompile = False
        # ── State ────────────────────────────────────────────────────────
        self._project_path: str = self.config.app_settings.last_input_directory or ""
        # Dashboard project card (src/games/renpy/project_info.py), refreshed off the GUI thread
        self._project_info: dict = {}
        self._project_info_gen = 0
        self._project_info_shown = 0  # the newest scan whose result arrived
        # Unfinished run of the selected game and language (core/run_state.py)
        self._resume_info: dict = {}
        # Pre-run estimate (core/estimate.py): lines found in the scripts, counted off the GUI thread
        self._estimate_lines: int = -1   # -1 = not counted yet
        self._estimate_gen = 0
        self._estimate_path: str = ""
        self._estimate: dict = {}
        self._run_started: float = 0.0
        self._target_language: str = (
            self.config.translation_settings.target_language or self.config.default_renpy_language()
        )
        self._is_translating: bool = False
        self._preparing_builtin_server: bool = False
        self._ui_trigger: bool = False
        # TL retranslation mode (Ren'Py SDK-generated tl/ directory)
        self._tl_mode: bool = False
        self._tl_source_path: str = ""

        # ── Pipeline ─────────────────────────────────────────────────────
        self.pipeline: Optional[GameRunner] = None
        self.pipeline_worker: Optional[QtPipelineWorker] = None

        # ── Translation Infrastructure ───────────────────────────────────
        self.proxy_manager = ProxyManager()
        self.proxy_manager.configure_from_settings(self.config.proxy_settings)

        self.translation_manager = TranslationManager(self.proxy_manager, self.config)
        # Owns the optional built-in llama-server child process (GGUF runner).
        self.llama_server = LlamaServerManager(log_callback=self.logMessage.emit)
        self._runtime_progress_pct: int = -1
        self._completion_stats_data: dict = {}
        self._last_update_result = None
        self._update_cancel_event = threading.Event()
        self._update_in_progress: bool = False
        self._update_health_checked = False
        self._updateReadyToApply.connect(self._on_update_ready_to_apply)
        # A hard kill of a previous run never reached shutdown(); reclaim the
        # VRAM and port a surviving llama-server would still be holding.
        try:
            cleanup_stale_server()
        except Exception as exc:
            self.logger.debug(f"[AppBackend] stale llama-server cleanup skipped: {exc}")

        # ── SettingsBackend ───────────────────────────────────────────────
        self.settings = SettingsBackend(
            config=self.config,
            translation_manager=self.translation_manager,
            logger=self.logger,
            engine_getter=self._engine_from_str,
        )
        self._selected_engine = self.settings._selected_engine

        # Wire SettingsBackend callbacks → PyQt signals
        self.settings.on("max_threads", lambda: self.maxThreadsChanged.emit())
        self.settings.on("request_delay", lambda: self.requestDelayChanged.emit())
        self.settings.on("max_batch_size", lambda: self.maxBatchSizeChanged.emit())
        self.settings.on("multi_endpoint", lambda: self.multiEndpointChanged.emit())
        self.settings.on("lingva_fallback", lambda: self.lingvaFallbackChanged.emit())
        self.settings.on("aggressive_retry", lambda: self.aggressiveRetryChanged.emit())
        self.settings.on("use_cache", lambda: self.useCacheChanged.emit())
        self.settings.on("check_for_updates", lambda: self.refreshUI())
        self.settings.on("enable_desktop_notifications", lambda: self.enableDesktopNotificationsChanged.emit())
        self.settings.on("developer_mode", lambda: self.developerModeChanged.emit())
        self.settings.on("developer_mode", lambda: self.advancedNoteChanged.emit())
        self.settings.on("deep_scan", lambda: self.enableDeepScanChanged.emit())
        self.settings.on("selected_engine", lambda engine_str: self.selectedEngineChanged.emit(engine_str))
        self.settings.on("selected_engine", lambda _engine: self.openaiModelChanged.emit())
        self.settings.on("openai_base_url", lambda: self.openaiModelChanged.emit())
        self.settings.on("selected_engine", lambda _engine: self.engineLimitsChanged.emit())
        self.settings.on("openai_base_url", lambda: self.engineLimitsChanged.emit())
        self.settings.on("openai_api_key", lambda: self.openaiApiKeyChanged.emit())
        self.settings.on("openai_model", lambda: self.openaiModelChanged.emit())
        self.settings.on("openai_base_url", lambda: self.openaiBaseUrlChanged.emit())
        self.settings.on("gemini_api_key", lambda: self.geminiApiKeyChanged.emit())
        self.settings.on("gemini_model", lambda: self.geminiModelChanged.emit())
        self.settings.on("gemini_safety_settings", lambda: self.geminiSafetySettingsChanged.emit())
        self.settings.on("nvidia_api_key", lambda: self.nvidiaApiKeyChanged.emit())
        self.settings.on("deepl_api_key", lambda: self.deeplApiKeyChanged.emit())
        self.settings.on("engine_fallback", lambda: self.allowEngineFallbackChanged.emit())
        self.settings.on("nvidia_model", lambda: self.nvidiaModelChanged.emit())
        self.settings.on("local_llm_url", lambda: self.localLlmUrlChanged.emit())
        self.settings.on("local_llm_model", lambda: self.localLlmModelChanged.emit())
        self.settings.on("local_llm_model", lambda: self.hyMt2StatusChanged.emit())
        self.settings.on("local_llm_mode", lambda: self.localLlmModeChanged.emit())
        self.settings.on("local_llm_mode", lambda: self.hyMt2StatusChanged.emit())
        self.settings.on("local_llm_gguf_path", lambda: self.localLlmGgufPathChanged.emit())
        self.settings.on("local_llm_gguf_path", lambda: self.hyMt2StatusChanged.emit())
        self.settings.on("local_llm_server_path", lambda: self.localLlmServerPathChanged.emit())
        self.settings.on("local_llm_backend", lambda: self.localLlmBackendChanged.emit())
        self.settings.on("local_llm_gpu_layers", lambda: self.localLlmGpuLayersChanged.emit())
        self.settings.on("local_llm_ctx_size", lambda: self.localLlmCtxSizeChanged.emit())
        self.settings.on("libretranslate_url", lambda: self.libretranslateUrlChanged.emit())
        self.settings.on("libretranslate_api_key", lambda: self.libretranslateApiKeyChanged.emit())
        self.settings.on("custom_endpoint_url", lambda: self.customEndpointUrlChanged.emit())
        self.settings.on("custom_endpoint_api_key", lambda: self.customEndpointApiKeyChanged.emit())
        self.settings.on("ai_temperature", lambda: self.aiTemperatureChanged.emit())
        self.settings.on("ai_timeout", lambda: self.aiTimeoutChanged.emit())
        self.settings.on("ai_max_tokens", lambda: self.aiMaxTokensChanged.emit())
        self.settings.on("ai_batch_size", lambda: self.aiBatchSizeChanged.emit())
        self.settings.on("ai_retry_count", lambda: self.aiRetryCountChanged.emit())
        self.settings.on("ai_concurrency", lambda: self.aiConcurrencyChanged.emit())
        self.settings.on("ai_request_delay", lambda: self.aiRequestDelayChanged.emit())
        self.settings.on("enable_parallel_batch", lambda: self.enableParallelBatchChanged.emit())
        self.settings.on("ai_custom_system_prompt", lambda: self.aiCustomSystemPromptChanged.emit())
        self.settings.on("ai_model_profile", lambda: self.aiModelProfileChanged.emit())
        self.settings.on("ai_model_profile", lambda: self.hyMt2StatusChanged.emit())
        self.settings.on("ai_batch_format", lambda: self.aiBatchFormatChanged.emit())
        self.settings.on("ai_scene_batch_size", lambda: self.aiSceneBatchSizeChanged.emit())
        self.settings.on("language", lambda lang_code: self.languageChanged.emit(lang_code))
        self.settings.on("theme_mode", lambda mode: self.themeModeChanged.emit(mode))
        self.settings.on("accent_preset", lambda preset: self.accentPresetChanged.emit(preset))
        self._builtinServerPrepared.connect(self._on_builtin_server_prepared)
        # Self-contained parts of the bridge live in their own QObjects; QML
        # reaches them as appBackend.proxy / .toolbox / .glossary.
        self._proxy_backend = ProxyBackend(self)
        self._game_backend = GameBackend(self)
        self._toolbox_backend = ToolboxBackend(self)
        self._glossary_backend = GlossaryBackend(self)
        self._legacy_backend = LegacyBackend(self)
        self._projectInfoReady.connect(self._on_project_info_ready)
        self._linesCounted.connect(self._on_lines_counted)

        # Google translator'ı her zaman hazırla (fallback)
        threading.Thread(target=self._setup_google_translator, daemon=True).start()
        # Seçili motora göre diğer translator'ları kur
        self._setup_selected_engine_async(self._selected_engine)

        # ── System Tray & Desktop Notifications ──────────────────────────
        self._tray_icon: Optional[QSystemTrayIcon] = None
        self._init_system_tray()

    # ── Private setup ────────────────────────────────────────────────────

    def _build_engine(self, engine_id: str):
        """Translator for *engine_id* from the current settings (or None).

        Every engine goes through the shared factory, so the GUI, the CLI and
        the pipeline cannot drift apart. No network I/O happens here.
        """
        return build_translator(
            engine_id,
            self.config,
            self.proxy_manager,
            google=self.translation_manager.translators.get(TranslationEngine.GOOGLE),
        )

    def _setup_engine(self, engine_id: str) -> None:
        """Build *engine_id*'s translator and register it under its engine."""
        try:
            translator = self._build_engine(engine_id)
            if translator is None:
                self.logger.warning(
                    "[AppBackend] %s could not be built from the current settings; Google is used.", engine_id
                )
                return
            self._replace_translator(engine_enum(engine_id), translator)
            self.logger.info("[AppBackend] %s translator ready.", engine_id)
        except ImportError as exc:
            self.logger.error("[AppBackend] Missing package for %s: %s", engine_id, exc)
            self.logMessage.emit("error", str(exc))
        except Exception as exc:
            self.logger.error("[AppBackend] %s translator could not be built: %s", engine_id, exc)

    def _engine_id_for(self, engine: TranslationEngine) -> str:
        """The id to build for an enum member.

        The OpenAI engine covers two ids ("openai" and "deepseek"); the stored
        selection says which one the user meant.
        """
        selected = normalize_engine_id(getattr(self.config.translation_settings, "selected_engine", ""))
        if engine_enum(selected) == engine:
            return selected
        return engine.value

    def _setup_google_translator(self) -> None:
        self._setup_engine("google")

    def _setup_libretranslate(self) -> None:
        self._setup_engine("libretranslate")

    def _setup_custom_endpoint(self) -> None:
        self._setup_engine("custom")

    def _setup_bing_translator(self) -> None:
        self._setup_engine("bing")

    def _setup_nvidia_translator(self) -> None:
        self._setup_engine("nvidia")

    @staticmethod
    def _engine_from_str(engine_str: str) -> TranslationEngine:
        """Engine id -> TranslationEngine (unknown ids fall back to Google)."""
        return engine_enum(engine_str)

    def _replace_translator(self, engine: TranslationEngine, translator) -> None:
        """Register *translator*, best-effort closing the instance it replaces."""
        previous = self.translation_manager.translators.get(engine)
        if previous is not None and previous is not translator and hasattr(previous, "close"):
            try:
                import asyncio
                try:
                    running_loop = asyncio.get_running_loop()
                except RuntimeError:
                    running_loop = None

                if running_loop is not None and running_loop.is_running():
                    running_loop.create_task(previous.close())
                else:
                    temp_loop = asyncio.new_event_loop()
                    try:
                        temp_loop.run_until_complete(previous.close())
                    finally:
                        temp_loop.close()
            except Exception:
                pass  # Old instance will be GC'd; never block translation on this
        self.translation_manager.add_translator(engine, translator)

    def _refresh_active_translator(self) -> None:
        """Rebuild the active engine's translator from the CURRENT config.

        Synchronous on purpose: constructors perform no network I/O, and a
        background setup thread could race the pipeline startup.
        """
        engine = self._selected_engine
        if engine == TranslationEngine.GOOGLE:
            return  # built once at startup; it has no settings of its own to pick up
        try:
            if is_llm_engine(engine):
                self._setup_ai_translator(engine)
            else:
                self._setup_engine(self._engine_id_for(engine))
        except Exception as exc:
            self.logger.warning(f"[AppBackend] Translator refresh failed: {exc}")

    def _is_builtin_local_llm(self, engine: Optional[TranslationEngine] = None) -> bool:
        engine = engine or self._selected_engine
        return (
            engine == TranslationEngine.LOCAL_LLM
            and getattr(self.config.translation_settings, "local_llm_mode", "external") == "builtin"
        )

    def _setup_selected_engine_async(self, engine: TranslationEngine) -> None:
        """Pre-build *engine*'s translator in the background, outside a run.

        Translation start always calls _refresh_active_translator(), so this is
        only a warm-up. It must not run during a translation: _replace_translator
        closes the previous instance — the one the running pipeline is using —
        from another thread and event loop.
        """
        if engine == TranslationEngine.GOOGLE:
            return
        if self._is_translating:
            self.logMessage.emit("info", self._t(
                "log_engine_change_next_run",
                "Engine settings saved; they will apply to the next translation run.",
            ))
            return
        if self._is_builtin_local_llm(engine):
            # Loading a GGUF into VRAM is deferred until a translation starts
            # (or the user presses "Start server"), not done on every launch.
            return
        if is_llm_engine(engine):
            target, args = self._setup_ai_translator, (engine,)
        else:
            target, args = self._setup_engine, (self._engine_id_for(engine),)
        threading.Thread(target=target, args=args, daemon=True).start()

    def _setup_ai_translator(self, engine: Optional[TranslationEngine] = None) -> None:
        """Builds and registers the selected AI translator in the translation manager."""
        if engine is None:
            engine = self._selected_engine
        if not is_llm_engine(engine):
            return
        try:
            translator = self._build_engine(self._engine_id_for(engine))
            if translator is None:
                return
            if self._is_builtin_local_llm(engine):
                # Built-in GGUF mode: run llama-server ourselves and translate
                # against it, so no Ollama / LM Studio install is needed.
                translator._base_url = self._start_builtin_server()
                translator._client = None  # rebuilt lazily against the new URL
            self._replace_translator(engine, translator)
            self.logger.info("[AppBackend] %s translator ready.", translator.__class__.__name__)
        except ImportError as exc:
            self.logger.error("[AppBackend] AI paket eksik: %s", exc)
            self.logMessage.emit("error", str(exc))
        except Exception as exc:
            self.logger.error("[AppBackend] AI translator kurulamadı: %s", exc)

    # ── Project helper (toolbox and editor both use it) ───────────────────

    # ── Sub-backends ─────────────────────────────────────────────────────

    @pyqtProperty(QObject, constant=True)
    def game(self) -> QObject:
        return self._game_backend

    @pyqtProperty(QObject, constant=True)
    def proxy(self) -> QObject:
        return self._proxy_backend

    @pyqtProperty(QObject, constant=True)
    def toolbox(self) -> QObject:
        return self._toolbox_backend

    @pyqtProperty(QObject, constant=True)
    def glossary(self) -> QObject:
        return self._glossary_backend

    @pyqtProperty(QObject, constant=True)
    def legacy(self) -> QObject:
        return self._legacy_backend

    # ── pyqtProperty ─────────────────────────────────────────────────────

    @pyqtProperty(str, constant=True)
    def version(self) -> str:
        return self._version

    @pyqtProperty(bool, notify=translationStarted)
    def isTranslating(self) -> bool:
        return self._is_translating

    @pyqtProperty("QVariantMap", notify=completionStatsChanged)
    def completionStats(self) -> dict:
        return getattr(self, "_completion_stats_data", {})

    @pyqtProperty(bool, notify=uiTriggerChanged)
    def rightToLeft(self) -> bool:
        """The interface language runs from right to left."""
        return getattr(self.config.app_settings.ui_language, "value", self.config.app_settings.ui_language) in ("fa", "ar", "he")

    @pyqtProperty(bool, notify=uiTriggerChanged)
    def uiTrigger(self) -> bool:
        return self._ui_trigger

    # ── Settings Properties (Two-way binding support) ──────────────────
    @pyqtProperty(int, notify=maxThreadsChanged)
    def maxConcurrentThreads(self) -> int:
        return self.settings.get_max_concurrent_threads()

    @maxConcurrentThreads.setter
    def maxConcurrentThreads(self, val: int) -> None:
        self.settings.set_max_concurrent_threads(val)

    @pyqtProperty(float, notify=requestDelayChanged)
    def requestDelay(self) -> float:
        return self.settings.get_request_delay()

    @requestDelay.setter
    def requestDelay(self, val: float) -> None:
        self.settings.set_request_delay(val)

    @pyqtProperty(int, notify=maxBatchSizeChanged)
    def maxBatchSize(self) -> int:
        return self.settings.get_max_batch_size()

    @maxBatchSize.setter
    def maxBatchSize(self, val: int) -> None:
        self.settings.set_max_batch_size(val)

    @pyqtProperty(bool, notify=multiEndpointChanged)
    def useMultiEndpoint(self) -> bool:
        return self.settings.get_use_multi_endpoint()

    @useMultiEndpoint.setter
    def useMultiEndpoint(self, val: bool) -> None:
        self.settings.set_use_multi_endpoint(val)

    @pyqtProperty(bool, notify=lingvaFallbackChanged)
    def enableLingvaFallback(self) -> bool:
        return self.settings.get_enable_lingva_fallback()

    @enableLingvaFallback.setter
    def enableLingvaFallback(self, val: bool) -> None:
        self.settings.set_enable_lingva_fallback(val)

    @pyqtProperty(bool, notify=aggressiveRetryChanged)
    def aggressiveRetry(self) -> bool:
        return self.settings.get_aggressive_retry()

    @aggressiveRetry.setter
    def aggressiveRetry(self, val: bool) -> None:
        self.settings.set_aggressive_retry(val)

    @pyqtProperty(bool, notify=useCacheChanged)
    def useCache(self) -> bool:
        return self.settings.get_use_cache()

    @useCache.setter
    def useCache(self, val: bool) -> None:
        self.settings.set_use_cache(val)

    @pyqtProperty(bool, notify=checkForUpdatesOnStartupChanged)
    def checkForUpdatesOnStartup(self) -> bool:
        return self.settings.get_check_for_updates()

    @checkForUpdatesOnStartup.setter
    def checkForUpdatesOnStartup(self, val: bool) -> None:
        self.settings.set_check_for_updates(val)
        self.refreshUI()

    @pyqtProperty(bool, notify=enableDesktopNotificationsChanged)
    def enableDesktopNotifications(self) -> bool:
        return self.settings.get_enable_desktop_notifications()

    @enableDesktopNotifications.setter
    def enableDesktopNotifications(self, val: bool) -> None:
        self.settings.set_enable_desktop_notifications(val)

    @pyqtProperty(bool, notify=developerModeChanged)
    def developerMode(self) -> bool:
        return self.settings.get_developer_mode()

    @developerMode.setter
    def developerMode(self, val: bool) -> None:
        self.settings.set_developer_mode(val)
        self.settings.save_settings()

    def _init_system_tray(self) -> None:
        """PyQt6 QSystemTrayIcon sistemini güvenle başlatır."""
        try:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self._tray_icon = QSystemTrayIcon(self)
                root_dir = Path(__file__).resolve().parent.parent.parent
                names = ("src/gui/icons/icon.ico", "src/gui/icons/icon.png")
                if sys.platform != "win32":
                    names = names[::-1]
                icon_path = next((root_dir / name for name in names if (root_dir / name).exists()), root_dir / names[0])
                if icon_path.exists():
                    self._tray_icon.setIcon(QIcon(str(icon_path)))
                self._tray_icon.show()
            else:
                self.logger.info("[AppBackend] QSystemTrayIcon is not available on this platform/environment.")
        except Exception as e:
            self.logger.warning(f"[AppBackend] Could not initialize QSystemTrayIcon: {e}")

    @pyqtSlot(str, str)
    @pyqtSlot(str, str, bool)
    def send_desktop_notification(
        self, title_key_or_text: str, message_key_or_text: str, is_error: bool = False
    ) -> None:
        """Kullanıcının aktif arayüz diline göre yerelleştirilmiş masaüstü bildirimi gönderir."""
        if not self.enableDesktopNotifications:
            return

        title = self._t(title_key_or_text, title_key_or_text)
        message = self._t(message_key_or_text, message_key_or_text)

        try:
            if self._tray_icon and QSystemTrayIcon.isSystemTrayAvailable():
                icon_type = (
                    QSystemTrayIcon.MessageIcon.Critical
                    if is_error
                    else QSystemTrayIcon.MessageIcon.Information
                )
                self._tray_icon.showMessage(title, message, icon_type, 5000)
            else:
                self.logger.info(f"[Desktop Notification] [{title}] {message}")
        except Exception as e:
            self.logger.warning(f"[AppBackend] Failed to send desktop notification: {e}")

    @pyqtProperty(bool, notify=enableDeepScanChanged)
    def enableDeepScan(self) -> bool:
        return self.settings.get_enable_deep_scan()

    @enableDeepScan.setter
    def enableDeepScan(self, val: bool) -> None:
        self.settings.set_enable_deep_scan(val)

    # ── AI Engine Settings Properties ────────────────────────────────────

    @pyqtProperty(str, notify=selectedEngineChanged)
    def selectedEngine(self) -> str:
        return self.settings.get_selected_engine()

    @pyqtProperty("QVariantList", notify=uiTriggerChanged)
    def engineList(self) -> list:
        """Engines for the dashboard list, from the registry: id, icon name, display name."""
        rows = []
        for spec in ENGINE_SPECS:
            if not spec.in_gui:
                continue
            name = spec.label
            if spec.desc:
                name = f"{name} ({self._t(spec.desc[0], spec.desc[1])})"
            rows.append({"id": spec.id, "icon": spec.icon, "name": name})
        return rows

    @pyqtProperty(bool, notify=selectedEngineChanged)
    def selectedEngineIsLlm(self) -> bool:
        """Instruction-following model: the AI settings (prompt, batch format...) apply."""
        return is_llm_engine(self.settings.get_selected_engine())

    @pyqtProperty(bool, notify=selectedEngineChanged)
    def selectedEngineShowsApiNote(self) -> bool:
        return shows_api_quality_note(self.settings.get_selected_engine())

    @pyqtSlot(str)
    def setSelectedEngine(self, engine_str: str) -> None:
        """Changes the active translation engine and sets it up if needed."""
        clean_str = (engine_str or "google").lower()
        new_engine = self._engine_from_str(clean_str)
        self.settings.set_selected_engine(clean_str)
        self._selected_engine = new_engine
        self._refresh_estimate()
        # Setup new engine in background if not Google (Google always active as fallback)
        self._setup_selected_engine_async(new_engine)

    @pyqtProperty(str, notify=openaiApiKeyChanged)
    def openaiApiKey(self) -> str:
        return self.settings.get_openai_api_key()

    @openaiApiKey.setter
    def openaiApiKey(self, val: str) -> None:
        self.settings.set_openai_api_key(val)

    # Lowest value that has an effect with the selected engine; the sliders start there.
    @pyqtProperty(int, notify=engineLimitsChanged)
    def aiConcurrencyMin(self) -> int:
        return OPENROUTER_MIN_CONCURRENCY if uses_openrouter(self.config) else 1

    @pyqtProperty(int, notify=engineLimitsChanged)
    def aiSceneLinesMin(self) -> int:
        return OPENROUTER_MIN_SCENE_LINES if uses_openrouter(self.config) else 5

    @pyqtProperty(int, notify=engineLimitsChanged)
    def aiMaxTokensMin(self) -> int:
        return OPENROUTER_MIN_MAX_TOKENS if uses_openrouter(self.config) else 256

    @pyqtProperty(str, notify=openaiModelChanged)
    def openaiModel(self) -> str:
        return effective_openai_model(
            self.settings.get_selected_engine(),
            self.settings.get_openai_model(),
            self.config.translation_settings.openai_base_url,
        )

    @openaiModel.setter
    def openaiModel(self, val: str) -> None:
        # The fields write back on focus loss; an untouched one must not replace
        # the stored name of another engine with this engine's default.
        if val.strip() != self.openaiModel:
            self.settings.set_openai_model(val)

    @pyqtProperty(str, notify=openaiBaseUrlChanged)
    def openaiBaseUrl(self) -> str:
        return self.settings.get_openai_base_url()

    @openaiBaseUrl.setter
    def openaiBaseUrl(self, val: str) -> None:
        self.settings.set_openai_base_url(val)

    @pyqtProperty(str, notify=localLlmUrlChanged)
    def localLlmUrl(self) -> str:
        return self.settings.get_local_llm_url()

    @localLlmUrl.setter
    def localLlmUrl(self, val: str) -> None:
        self.settings.set_local_llm_url(val)

    @pyqtProperty(str, notify=localLlmModelChanged)
    def localLlmModel(self) -> str:
        return self.settings.get_local_llm_model()

    @localLlmModel.setter
    def localLlmModel(self, val: str) -> None:
        self.settings.set_local_llm_model(val)

    # ── Built-in GGUF runner (llama.cpp server) ──────────────────────────

    @pyqtProperty(str, notify=localLlmModeChanged)
    def localLlmMode(self) -> str:
        return self.settings.get_local_llm_mode()

    @localLlmMode.setter
    def localLlmMode(self, val: str) -> None:
        self.settings.set_local_llm_mode(val)

    @pyqtProperty(str, notify=localLlmGgufPathChanged)
    def localLlmGgufPath(self) -> str:
        return self.settings.get_local_llm_gguf_path()

    @localLlmGgufPath.setter
    def localLlmGgufPath(self, val: str) -> None:
        self.settings.set_local_llm_gguf_path(_normalize_path(val) or val)

    @pyqtProperty(str, notify=localLlmServerPathChanged)
    def localLlmServerPath(self) -> str:
        return self.settings.get_local_llm_server_path()

    @localLlmServerPath.setter
    def localLlmServerPath(self, val: str) -> None:
        self.settings.set_local_llm_server_path(_normalize_path(val) or val)

    @pyqtProperty(str, notify=localLlmBackendChanged)
    def localLlmBackend(self) -> str:
        return self.settings.get_local_llm_backend()

    @localLlmBackend.setter
    def localLlmBackend(self, val: str) -> None:
        self.settings.set_local_llm_backend(val)

    @pyqtProperty(int, notify=localLlmGpuLayersChanged)
    def localLlmGpuLayers(self) -> int:
        return self.settings.get_local_llm_gpu_layers()

    @localLlmGpuLayers.setter
    def localLlmGpuLayers(self, val: int) -> None:
        self.settings.set_local_llm_gpu_layers(val)

    @pyqtProperty(int, notify=localLlmCtxSizeChanged)
    def localLlmCtxSize(self) -> int:
        return self.settings.get_local_llm_ctx_size()

    @localLlmCtxSize.setter
    def localLlmCtxSize(self, val: int) -> None:
        self.settings.set_local_llm_ctx_size(val)

    @pyqtProperty(str, notify=localServerStatusChanged)
    def localServerStatus(self) -> str:
        """stopped | downloading | starting | ready | error"""
        return self.llama_server.status

    @pyqtProperty(str, notify=localServerStatusChanged)
    def localServerDetail(self) -> str:
        return self.llama_server.base_url or self.llama_server.last_error

    @pyqtProperty(bool, notify=localServerStatusChanged)
    def localRuntimeReady(self) -> bool:
        """True when a llama-server binary is available (own or downloaded)."""
        try:
            return self.llama_server.resolve_binary(
                self.settings.get_local_llm_server_path(),
                self.settings.get_local_llm_backend(),
            ) is not None
        except Exception:
            return False

    @pyqtSlot(result=str)
    def localRuntimeDownloadSize(self) -> str:
        """Human-readable size hint for the selected backend download."""
        from src.translation.local_llm_server import resolve_asset_name

        name = resolve_asset_name(self.settings.get_local_llm_backend())
        return name or ""

    @pyqtSlot()
    def downloadLocalRuntime(self) -> None:
        """Downloads the pinned llama.cpp build (explicit user action)."""
        backend = self.settings.get_local_llm_backend()

        def _worker() -> None:
            self.localServerStatusChanged.emit()
            try:
                self.llama_server.download_runtime(backend, progress_cb=self._on_runtime_progress)
                self.logMessage.emit(
                    "success",
                    self._t("log_llama_runtime_ready", "llama.cpp runtime is ready."),
                )
            except LlamaServerError as exc:
                self.logMessage.emit("error", str(exc))
            except Exception as exc:
                self.logger.error("[AppBackend] llama.cpp runtime download failed: %s", exc)
                self.logMessage.emit("error", str(exc))
            finally:
                self._runtime_progress_pct = -1
                self.localServerStatusChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    def _on_runtime_progress(self, downloaded: int, total: int) -> None:
        if total <= 0:
            return
        pct = int(downloaded * 100 / total)
        if pct >= getattr(self, "_runtime_progress_pct", -1) + 10:
            self._runtime_progress_pct = pct
            self.logMessage.emit("info", f"[llama.cpp] {pct}% ({downloaded // 1048576}/{total // 1048576} MB)")

    @pyqtSlot()
    def startLocalServer(self) -> None:
        """Starts the built-in server with the configured GGUF model."""
        if self._is_translating:
            # start() restarts the server when settings changed, which would
            # cut off the running translation's requests.
            self.logMessage.emit("warning", self._t(
                "log_local_server_busy",
                "Stop the running translation before restarting the local model server.",
            ))
            return

        def _worker() -> None:
            self.localServerStatusChanged.emit()
            try:
                self._start_builtin_server()
                # Rebuild the translator so it points at the new base URL.
                self._setup_ai_translator(TranslationEngine.LOCAL_LLM)
            except LlamaServerError as exc:
                self.logMessage.emit("error", str(exc))
            except Exception as exc:
                self.logger.error("[AppBackend] llama-server start failed: %s", exc)
                self.logMessage.emit("error", str(exc))
            finally:
                self.localServerStatusChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    @pyqtSlot()
    def stopLocalServer(self) -> None:
        self.llama_server.stop()
        self.localServerStatusChanged.emit()

    def _start_builtin_server(self) -> str:
        """Starts (or reuses) the llama-server process; returns its base URL."""
        ts = self.config.translation_settings
        return self.llama_server.start(
            model_path=getattr(ts, "local_llm_gguf_path", ""),
            user_path=getattr(ts, "local_llm_server_path", ""),
            backend=getattr(ts, "local_llm_backend", "vulkan"),
            gpu_layers=getattr(ts, "local_llm_gpu_layers", -1),
            ctx_size=getattr(ts, "local_llm_ctx_size", 4096),
            parallel=max(1, int(getattr(ts, "ai_concurrency", 2) or 2)),
            port=getattr(ts, "local_llm_server_port", 0),
        )

    # ── AI Model Profile (Hy-MT2) Properties ──────────────────────────────

    @pyqtProperty(str, notify=aiModelProfileChanged)
    def aiModelProfile(self) -> str:
        return self.settings.get_ai_model_profile()

    @aiModelProfile.setter
    def aiModelProfile(self, val: str) -> None:
        self.settings.set_ai_model_profile(val)

    @pyqtProperty(bool, notify=hyMt2StatusChanged)
    def hyMt2Detected(self) -> bool:
        """True when the configured local LLM model name matches the Hy-MT family."""
        return self.settings.is_hy_mt2_model_detected()

    @pyqtProperty(bool, notify=hyMt2StatusChanged)
    def hyMt2Active(self) -> bool:
        """True when the Hy-MT2 profile is effectively in use (forced or detected)."""
        return self.settings.is_hy_mt2_active()

    # ── AI Batch Format & Scene Translation Mode Properties ───────────────

    @pyqtProperty(str, notify=aiBatchFormatChanged)
    def aiBatchFormat(self) -> str:
        return self.settings.get_ai_batch_format()

    @aiBatchFormat.setter
    def aiBatchFormat(self, val: str) -> None:
        self.settings.set_ai_batch_format(val)

    @pyqtProperty(int, notify=aiSceneBatchSizeChanged)
    def aiSceneBatchSize(self) -> int:
        return self.settings.get_ai_scene_batch_size()

    @aiSceneBatchSize.setter
    def aiSceneBatchSize(self, val: int) -> None:
        self.settings.set_ai_scene_batch_size(val)

    # Alias for QML convenience
    @pyqtProperty(int, notify=aiSceneBatchSizeChanged)
    def aiSceneSize(self) -> int:
        return self.settings.get_ai_scene_batch_size()

    @aiSceneSize.setter
    def aiSceneSize(self, val: int) -> None:
        self.settings.set_ai_scene_batch_size(val)

    # ── LibreTranslate Properties ─────────────────────────────────────────

    @pyqtProperty(str, notify=libretranslateUrlChanged)
    def libretranslateUrl(self) -> str:
        return self.settings.get_libretranslate_url()

    @libretranslateUrl.setter
    def libretranslateUrl(self, val: str) -> None:
        self.settings.set_libretranslate_url(val)

    @pyqtProperty(str, notify=libretranslateApiKeyChanged)
    def libretranslateApiKey(self) -> str:
        return self.settings.get_libretranslate_api_key()

    @libretranslateApiKey.setter
    def libretranslateApiKey(self, val: str) -> None:
        self.settings.set_libretranslate_api_key(val)

    # ── Custom Endpoint Properties ────────────────────────────────────────

    @pyqtProperty(str, notify=customEndpointUrlChanged)
    def customEndpointUrl(self) -> str:
        return self.settings.get_custom_endpoint_url()

    @customEndpointUrl.setter
    def customEndpointUrl(self, val: str) -> None:
        self.settings.set_custom_endpoint_url(val)

    @pyqtProperty(str, notify=customEndpointApiKeyChanged)
    def customEndpointApiKey(self) -> str:
        return self.settings.get_custom_endpoint_api_key()

    @customEndpointApiKey.setter
    def customEndpointApiKey(self, val: str) -> None:
        self.settings.set_custom_endpoint_api_key(val)

    # ── Gemini Properties ─────────────────────────────────────────────────

    @pyqtProperty(str, notify=geminiApiKeyChanged)
    def geminiApiKey(self) -> str:
        return self.settings.get_gemini_api_key()

    @geminiApiKey.setter
    def geminiApiKey(self, val: str) -> None:
        self.settings.set_gemini_api_key(val)

    @pyqtProperty(str, notify=geminiModelChanged)
    def geminiModel(self) -> str:
        return self.settings.get_gemini_model()

    @geminiModel.setter
    def geminiModel(self, val: str) -> None:
        self.settings.set_gemini_model(val)

    @pyqtProperty(str, notify=deeplApiKeyChanged)
    def deeplApiKey(self) -> str:
        return self.settings.get_deepl_api_key()

    @deeplApiKey.setter
    def deeplApiKey(self, val: str) -> None:
        self.settings.set_deepl_api_key(val)

    @pyqtProperty(bool, notify=allowEngineFallbackChanged)
    def allowEngineFallback(self) -> bool:
        return self.settings.get_allow_engine_fallback()

    @allowEngineFallback.setter
    def allowEngineFallback(self, val: bool) -> None:
        self.settings.set_allow_engine_fallback(val)
        # The translator was built with or without a second service.
        self._setup_selected_engine_async(self._selected_engine)

    # ── NVIDIA (Riva-Translate) Properties ────────────────────────────────

    @pyqtProperty(str, notify=nvidiaApiKeyChanged)
    def nvidiaApiKey(self) -> str:
        return self.settings.get_nvidia_api_key()

    @nvidiaApiKey.setter
    def nvidiaApiKey(self, val: str) -> None:
        self.settings.set_nvidia_api_key(val)

    @pyqtProperty(str, notify=nvidiaModelChanged)
    def nvidiaModel(self) -> str:
        return self.settings.get_nvidia_model()

    @nvidiaModel.setter
    def nvidiaModel(self, val: str) -> None:
        self.settings.set_nvidia_model(val)

    @pyqtProperty(str, notify=geminiSafetySettingsChanged)
    def geminiSafetySettings(self) -> str:
        return self.settings.get_gemini_safety_settings()

    @geminiSafetySettings.setter
    def geminiSafetySettings(self, val: str) -> None:
        self.settings.set_gemini_safety_settings(val)

    # ── Advanced AI Settings Properties ──────────────────────────────────

    @pyqtProperty(float, notify=aiTemperatureChanged)
    def aiTemperature(self) -> float:
        return self.settings.get_ai_temperature()

    @aiTemperature.setter
    def aiTemperature(self, val: float) -> None:
        self.settings.set_ai_temperature(val)

    @pyqtProperty(int, notify=aiTimeoutChanged)
    def aiTimeout(self) -> int:
        return self.settings.get_ai_timeout()

    @aiTimeout.setter
    def aiTimeout(self, val: int) -> None:
        self.settings.set_ai_timeout(val)

    @pyqtProperty(int, notify=aiMaxTokensChanged)
    def aiMaxTokens(self) -> int:
        return self.settings.get_ai_max_tokens()

    @aiMaxTokens.setter
    def aiMaxTokens(self, val: int) -> None:
        self.settings.set_ai_max_tokens(val)

    @pyqtProperty(int, notify=aiBatchSizeChanged)
    def aiBatchSize(self) -> int:
        return self.settings.get_ai_batch_size()

    @aiBatchSize.setter
    def aiBatchSize(self, val: int) -> None:
        self.settings.set_ai_batch_size(val)

    @pyqtProperty(int, notify=aiRetryCountChanged)
    def aiRetryCount(self) -> int:
        return self.settings.get_ai_retry_count()

    @aiRetryCount.setter
    def aiRetryCount(self, val: int) -> None:
        self.settings.set_ai_retry_count(val)

    @pyqtProperty(int, notify=aiConcurrencyChanged)
    def aiConcurrency(self) -> int:
        return self.settings.get_ai_concurrency()

    @aiConcurrency.setter
    def aiConcurrency(self, val: int) -> None:
        self.settings.set_ai_concurrency(val)

    @pyqtProperty(float, notify=aiRequestDelayChanged)
    def aiRequestDelay(self) -> float:
        return self.settings.get_ai_request_delay()

    @aiRequestDelay.setter
    def aiRequestDelay(self, val: float) -> None:
        self.settings.set_ai_request_delay(val)

    @pyqtProperty(bool, notify=enableParallelBatchChanged)
    def enableParallelBatch(self) -> bool:
        return self.settings.get_enable_parallel_batch()

    @enableParallelBatch.setter
    def enableParallelBatch(self, val: bool) -> None:
        self.settings.set_enable_parallel_batch(val)

    @pyqtProperty(str, notify=aiCustomSystemPromptChanged)
    def aiCustomSystemPrompt(self) -> str:
        return self.settings.get_ai_custom_system_prompt()

    @aiCustomSystemPrompt.setter
    def aiCustomSystemPrompt(self, val: str) -> None:
        self.settings.set_ai_custom_system_prompt(val)

    # ── Utility Slots ────────────────────────────────────────────────────

    @pyqtSlot(str)
    def copyToClipboard(self, text: str) -> None:
        """Copies the given text to system clipboard."""
        from PyQt6.QtGui import QGuiApplication

        clipboard = QGuiApplication.clipboard()
        if clipboard:
            clipboard.setText(text)

    @pyqtSlot(str, result=str)
    def urlToPath(self, url: str) -> str:
        """QML file:// URL'sini OS path'e çevirir."""
        return _normalize_path(url)

    @pyqtSlot(str, result=bool)
    def openLocalPath(self, path: str) -> bool:
        """Yerel dosya veya klasörü masaüstü kabuğuyla açar."""
        if not path:
            return False
        local = _normalize_path(path)
        if not local:
            return False
        return bool(QDesktopServices.openUrl(QUrl.fromLocalFile(local)))

    @pyqtSlot(result=str)
    def get_app_url(self) -> str:
        """Uygulamanın çalışma dizinini file:// URL olarak döndürür."""
        return QUrl.fromLocalFile(os.getcwd()).toString()

    @pyqtSlot(str, result=str)
    def get_asset_url(self, relative_path: str) -> str:
        """Asset'in tam dosya URL'sini döndürür (frozen bundle uyumlu)."""
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            base = Path(sys._MEIPASS)
        else:
            base = Path(os.getcwd())
        full = base / relative_path
        return QUrl.fromLocalFile(str(full)).toString()

    @pyqtSlot(result=bool)
    def clearTranslationCache(self) -> bool:
        """Seçili projenin yerel ve genel çeviri belleklerini (cache) temizler."""
        if not self._project_path:
            self.logMessage.emit(
                "warning",
                self._t("cache_no_project", "No project selected to clear cache."),
            )
            return False

        try:
            # 1. Clear memory cache in translation manager
            self.translation_manager._cache.clear()
            self.translation_manager.cache_hits = 0
            self.translation_manager.cache_misses = 0

            # Resolve actual project root directory and EXE path
            if os.path.isfile(self._project_path):
                project_dir = os.path.dirname(self._project_path)
                exe_path = self._project_path
            else:
                project_dir = self._project_path
                exe_path = None

            from src.utils.path_manager import project_folder_name

            project_name = project_folder_name(
                project_dir, exe_path, self._game_backend.info.get("type") or "renpy")

            # 2. Local cache deletion: <project_path>/game/tl/<lang>/translation_cache.json
            if self._target_language:
                local_cache = os.path.join(
                    self._project_path,
                    "game",
                    "tl",
                    self._target_language,
                    "translation_cache.json",
                )
                if os.path.exists(local_cache):
                    try:
                        os.remove(local_cache)
                        self.logMessage.emit(
                            "info",
                            f"Local project cache removed: {os.path.basename(local_cache)}",
                        )
                    except Exception as ex:
                        self.logMessage.emit(
                            "warning", f"Could not remove local cache: {ex}"
                        )

            # 3. Global project cache deletion: <data_dir>/cache/<project_name>/
            base_cache_dir = os.path.join(
                self.config.data_dir,
                getattr(self.config.translation_settings, "cache_path", "cache"),
            )
            global_project_cache = os.path.join(base_cache_dir, project_name)

            if os.path.exists(global_project_cache):
                import shutil

                try:
                    shutil.rmtree(global_project_cache)
                    self.logMessage.emit(
                        "info", f"Global cache for project '{project_name}' removed."
                    )
                except Exception as ex:
                    self.logMessage.emit(
                        "warning", f"Could not remove global cache folder: {ex}"
                    )

            self.logMessage.emit(
                "info",
                self._t(
                    "log_cache_cleared",
                    "Translation memory (cache) cleared successfully.",
                ),
            )
            return True
        except Exception as e:
            self.logger.exception("Failed to clear translation cache")
            self.logMessage.emit("error", f"Failed to clear cache: {e}")
            return False

    @pyqtSlot()
    def refreshUI(self) -> None:
        """Arayüzü yeniler ve uiTrigger sinyali gönderir."""
        self._ui_trigger = not self._ui_trigger
        self.uiTriggerChanged.emit()

    @pyqtSlot(str, result=str)
    def getText(self, key: str) -> str:
        return self.config.get_ui_text(key, key)

    @pyqtSlot(str, str, result=str)
    def getTextWithDefault(self, key: str, default: str) -> str:
        return self.config.get_ui_text(key, default)

    def _t(self, key: str, default: str) -> str:
        """Internal helper — localized log/UI string. Falls back to English."""
        return self.config.get_ui_text(key, default)

    # ── UI Language Management ──
    @pyqtSlot(result=list)
    def getAvailableUILanguages(self) -> list:
        return self.settings.get_available_ui_languages()

    @pyqtSlot(result=str)
    def getCurrentUILanguage(self) -> str:
        return self.settings.get_current_ui_language()

    @pyqtSlot(str)
    def setUILanguage(self, lang_code: str) -> None:
        self.settings.set_ui_language(lang_code)
        self.refreshUI()

    # ── UI Theme & Accent Slots ──────────────────────────────────────────

    @pyqtSlot(result=str)
    def getCurrentThemeMode(self) -> str:
        return self.settings.get_theme_mode()

    @pyqtSlot(str)
    def setThemeMode(self, mode: str) -> None:
        self.settings.set_theme_mode(mode)

    @pyqtSlot(result=str)
    def getCurrentAccentPreset(self) -> str:
        return self.settings.get_accent_preset()

    @pyqtSlot(str)
    def setAccentPreset(self, preset: str) -> None:
        self.settings.set_accent_preset(preset)

    # ── Language Slots ───────────────────────────────────────────────────

    @pyqtSlot(result=list)
    def getTargetLanguages(self) -> list:
        return self.settings.get_target_languages()

    @pyqtSlot(str, result=str)
    def languageLabel(self, folder: str) -> str:
        """The name of the language a translation folder is for; an unknown folder keeps its own name."""
        name = next((name for code, name in self.config.get_target_languages_for_ui() if code == folder), folder)
        return name.split(" (")[0]

    @pyqtProperty(str, constant=True)
    def systemLanguage(self) -> str:
        return self.config.default_renpy_language()

    @pyqtSlot(result=str)
    def getTargetLanguage(self) -> str:
        return self.settings.get_target_language()

    @pyqtSlot(str)
    def setTargetLanguage(self, lang: str) -> None:
        self.settings.set_target_language(lang)
        self._target_language = self.config.normalize_renpy_language_code(lang)
        self._refresh_resume_info()
        self.refreshUI()

    @pyqtSlot(result=list)
    def getSourceLanguages(self) -> list:
        return self.settings.get_source_languages()

    @pyqtSlot(result=str)
    def getSourceLanguage(self) -> str:
        return self.settings.get_source_language()

    @pyqtSlot(str)
    def setSourceLanguage(self, lang: str) -> None:
        self.settings.set_source_language(lang)
        self.refreshUI()

    # ── Project Slot ─────────────────────────────────────────────────────

    @pyqtSlot(str)
    def setProjectPath(self, path: str) -> None:
        """Select a game: its folder, its launcher or a folder inside it."""
        path = _normalize_path(path)
        if not path:
            return

        # macOS Ren'Py app: the game lives in Game.app/Contents/Resources/autorun.
        from src.utils.path_manager import unwrap_mac_app
        app_root = unwrap_mac_app(path)
        if app_root != path:
            path = app_root
            self.logMessage.emit(
                "info",
                self._t("log_mac_app_bundle", "macOS app package detected — using {path}").format(path=path),
            )

        self._project_path = path
        self._tl_mode = False
        self._tl_source_path = ""
        self.config.app_settings.last_input_directory = path
        self.config.save_config()
        self.logMessage.emit("info", self._t("log_project_path", "Game: {path}").replace("{path}", path))
        self._refresh_resume_info()

        # --- TL Retranslation mode detection ---
        # If the user selected a tl/ directory or a language subfolder inside tl/,
        # activate TL retranslation mode (fill empty translations in-place).
        norm = os.path.normpath(path)
        path_parts = norm.replace("\\", "/").split("/")
        is_tl_folder = (
            os.path.basename(norm).lower() == "tl"
            or (len(path_parts) >= 2 and path_parts[-2].lower() == "tl")
            or (
                # Cheap tests first: the tree walk below used to run for every
                # ordinary game folder, on the GUI thread.
                "tl" in norm.lower().replace("\\", "/").split("/")
                and os.path.isdir(path)
                and not os.path.isdir(os.path.join(path, "game"))
                and any(
                    f.lower().endswith(".rpy") for _, _, fs in os.walk(path) for f in fs
                )
            )
        )

        if is_tl_folder and os.path.isdir(path):
            self._tl_mode = True
            self._tl_source_path = path
            self.refreshProjectInfo()
            self.logMessage.emit(
                "info",
                self._t(
                    "log_tl_folder_detected",
                    "TL folder detected — Retranslation mode active. Only empty translations will be filled, existing translations will be preserved.",
                ),
            )
            return

        self.refreshProjectInfo()  # recognises the game and reports what it found

    @pyqtSlot(result=str)
    def getLastProjectPath(self) -> str:
        return self.config.app_settings.last_input_directory or ""

    # -- Dashboard project card, recent projects, game launch -----------------

    @pyqtProperty("QVariantMap", notify=projectInfoChanged)
    def projectInfo(self) -> dict:
        return self._project_info

    @pyqtProperty("QVariantList", notify=recentProjectsChanged)
    def recentProjects(self) -> list:
        return list(self.config.app_settings.recent_projects)

    @pyqtProperty("QVariantMap", notify=estimateChanged)
    def estimate(self) -> dict:
        """``{state: 'computing'|'ready', lines, left, seconds, duration}``; empty = nothing to show.

        ``seconds`` is 0 until the selected engine has a finished run on this machine."""
        return self._estimate

    def _refresh_estimate(self) -> None:
        from src.pipeline import estimate as est
        if not self._project_path or not self._project_info.get("ok"):
            new: dict = {}
        elif self._estimate_lines == 0:
            new = {}
        elif self._estimate_lines < 0:
            new = {"state": "computing"}
        else:
            lines = self._estimate_lines
            left = lines
            resume = self._resume_info
            if resume.get("available") and resume.get("total"):
                left = max(0, lines - int(resume.get("done", 0)))
            seconds = est.estimate_seconds(self._engine_id_for(self._selected_engine), left) or 0
            new = {"state": "ready", "lines": lines, "left": left, "seconds": seconds,
                   "duration": est.format_duration(seconds) if seconds else ""}
        if new != self._estimate:
            self._estimate = new
            self.estimateChanged.emit()

    def _start_line_count(self) -> None:
        """Count the game's lines in a worker thread (a few seconds on a big game)."""
        self._estimate_gen += 1
        gen = self._estimate_gen
        self._estimate_lines = -1
        module = self._game_backend.module() if not self._tl_mode else None
        if module is None:
            self._refresh_estimate()
            return
        path = Path(self._game_backend.run_path())

        def work() -> None:
            try:
                count = module.count_lines(path, self.config) or 0
            except Exception as exc:
                self.logger.debug("Line count failed for %s: %s", path, exc)
                count = 0
            try:
                self._linesCounted.emit(gen, count)
            except RuntimeError:
                pass  # backend torn down while counting

        threading.Thread(target=work, daemon=True).start()
        self._refresh_estimate()

    def _on_lines_counted(self, gen: int, count: int) -> None:
        if gen != self._estimate_gen:
            return  # a newer selection is being counted
        self._estimate_lines = max(0, count)   # 0 = counted, nothing found: no estimate
        self._refresh_estimate()

    @pyqtProperty(bool, notify=existingTranslationChanged)
    def hasExistingTranslation(self) -> bool:
        """True when the selected game and target language already have a translation."""
        module = self._game_backend.module()
        return module is not None and module.has_translation(
            Path(self._game_backend.run_path()), self._target_language, self.config)

    @pyqtProperty(bool, notify=existingTranslationChanged)
    def targetHasAuthorTranslation(self) -> bool:
        """The game holds a translation in the target language that we did not write."""
        languages = (self._project_info or {}).get("tl_author_languages") or []
        return (self._target_language or "").lower() in {lang.lower() for lang in languages}

    @pyqtProperty("QVariantMap", notify=resumeInfoChanged)
    def resumeInfo(self) -> dict:
        """``{available, done, total}``: a stopped run of this game and language can be continued."""
        return self._resume_info

    def _run_state_path(self) -> str:
        return self._tl_source_path if self._tl_mode else self._project_path

    def _refresh_resume_info(self) -> None:
        from src.pipeline import run_state
        entry = run_state.get(self._run_state_path(), self._target_language)
        info = {"available": True, "done": int(entry["done"]), "total": int(entry["total"])} if entry else {}
        if info != self._resume_info:
            self._resume_info = info
            self.resumeInfoChanged.emit()
        self.existingTranslationChanged.emit()
        self._refresh_estimate()

    @pyqtSlot()
    def refreshProjectInfo(self) -> None:
        """Recognise and re-read the selected game in a worker thread."""
        self._project_info_gen += 1
        gen = self._project_info_gen
        self._refresh_resume_info()
        path = self._run_state_path()
        override = self._game_backend.override_for(path)

        def work() -> None:
            info = describe_game(path, self.config, override)
            try:
                self._projectInfoReady.emit(gen, info)
            except RuntimeError:
                pass  # backend torn down while reading

        threading.Thread(target=work, daemon=True).start()

    def _on_project_info_ready(self, gen: int, info: dict) -> None:
        if gen != self._project_info_gen:
            return  # a newer selection is being read
        self._project_info_shown = gen
        self.show_project_info(info)

    def show_project_info(self, info: dict) -> None:
        self._project_info = info
        self.projectInfoChanged.emit()
        self.existingTranslationChanged.emit()
        if info.get("ok") and info.get("path") and info["path"] != self._estimate_path:
            self._estimate_path = info["path"]
            self._start_line_count()
        else:
            self._refresh_estimate()
        if info.get("ok") and info.get("path"):
            self._remember_recent_project(info["path"])
        self._game_backend.shown(info)

    def _remember_recent_project(self, path: str) -> None:
        from src.utils.config import MAX_RECENT_PROJECTS

        key = os.path.normcase(os.path.normpath(path))
        recent = [p for p in self.config.app_settings.recent_projects
                  if os.path.normcase(os.path.normpath(p)) != key]
        recent = ([path] + recent)[:MAX_RECENT_PROJECTS]
        if recent != self.config.app_settings.recent_projects:
            self.config.app_settings.recent_projects = recent
            self.config.save_config()
            self.recentProjectsChanged.emit()

    @pyqtSlot()
    def clearRecentProjects(self) -> None:
        self.config.app_settings.recent_projects = []
        self.config.save_config()
        self.recentProjectsChanged.emit()

    @pyqtSlot(bool)
    def setHideSupportPrompt(self, hide: bool) -> None:
        """'Don't show again' in the completion dialog's support row."""
        self.config.app_settings.hide_support_prompt = bool(hide)
        self.config.save_config()

    @pyqtSlot(result="QStringList")
    def shownAdvanced(self) -> list:
        """Names of the advanced settings the Settings page shows now."""
        return self.settings.shown_advanced()

    @pyqtProperty(bool, notify=advancedNoteChanged)
    def advancedNote(self) -> bool:
        """The note that some settings are behind the developer settings is still due."""
        app = self.config.app_settings
        return not (app.developer_mode or app.advanced_note_seen)

    @pyqtSlot()
    def dismissAdvancedNote(self) -> None:
        self.config.app_settings.advanced_note_seen = True
        self.config.save_config()
        self.advancedNoteChanged.emit()

    @pyqtProperty(int, constant=True)
    def windowWidth(self) -> int:
        return self.config.app_settings.window_width

    @pyqtProperty(int, constant=True)
    def windowHeight(self) -> int:
        return self.config.app_settings.window_height

    @pyqtSlot(int, int)
    def saveWindowSize(self, width: int, height: int) -> None:
        self.config.app_settings.window_width = width
        self.config.app_settings.window_height = height

    @pyqtSlot(result=bool)
    def launchGame(self) -> bool:
        """Start the selected game with its own launcher (.exe / .sh / .app)."""
        launcher = (self._project_info or {}).get("launcher") or ""
        if not launcher or not os.path.exists(launcher):
            self.logMessage.emit("warning", self._t(
                "log_launcher_not_found",
                "Could not find the game's launcher (.exe / .sh) in the project folder."))
            return False
        environment = game_environment()
        try:
            if sys.platform == "darwin" and launcher.lower().endswith(".app"):
                subprocess.Popen(["open", launcher], env=environment)
            elif launcher.lower().endswith(".sh"):
                subprocess.Popen(["/bin/sh", launcher], cwd=os.path.dirname(launcher), env=environment)
            else:
                subprocess.Popen([launcher], cwd=os.path.dirname(launcher), env=environment)
        except OSError as exc:
            self.logMessage.emit("error", self._t(
                "log_game_launch_failed", "Could not start the game: {error}").replace("{error}", str(exc)))
            return False
        self.logMessage.emit("info", self._t("log_game_launched", "Game started: {name}").replace(
            "{name}", os.path.basename(launcher)))
        return True

    # ── Translation Control Slots ────────────────────────────────────────

    @pyqtSlot()
    def startTranslation(self) -> None:
        """Çeviri pipeline'ını başlatır (normal veya TL retranslation modu)."""
        self._begin_translation(from_scratch=False)

    @pyqtSlot()
    def startTranslationFromScratch(self) -> None:
        """Mevcut çeviriyi yedekleyip önbellek/TM atlayarak sıfırdan yeniden çevirir."""
        self._begin_translation(from_scratch=True)

    def _begin_translation(self, *, from_scratch: bool) -> None:
        if not self._project_path:
            self.logMessage.emit(
                "error",
                self._t(
                    "log_select_game", "Please select a game folder or EXE first."
                ),
            )
            return

        if self._toolbox_backend.busy:  # it may be changing the same files
            self.logMessage.emit("warning", self._t("app_busy", "Another operation is in progress..."))
            return
        if self._is_translating or not self._game_backend.check():
            return

        self._retranslate_from_scratch = bool(from_scratch)
        self._is_translating = True
        self._completion_stats_data = {}  # an early failure must not show the last run's result
        self.completionStatsChanged.emit()
        self.translationStarted.emit()
        self._start_pipeline_translation()

    def _start_pipeline_translation(self, builtin_server_ready: bool = False) -> None:
        """Pipeline tabanlı çeviriyi başlatır (normal veya TL modu)."""
        if self._is_builtin_local_llm() and not builtin_server_ready:
            # Loading a GGUF can take a minute; doing it in the synchronous
            # refresh below froze the UI. Start (or reuse) the server on a
            # worker thread and come back here through a queued signal.
            self.logMessage.emit("info", self._t(
                "log_local_server_preparing",
                "Preparing the local model server before translation...",
            ))

            def _prepare() -> None:
                try:
                    self._start_builtin_server()
                    self._builtinServerPrepared.emit(True, "")
                except Exception as exc:
                    self.logger.error("[AppBackend] llama-server start failed: %s", exc)
                    self._builtinServerPrepared.emit(False, str(exc))

            self._preparing_builtin_server = True
            threading.Thread(target=_prepare, daemon=True).start()
            return

        try:
            # Rebuild the selected engine's translator from the CURRENT config.
            # Translator instances are created at app startup and cached in the
            # TranslationManager; without this refresh, settings edited in the
            # UI (model name, URL, concurrency, Hy-MT2 profile, ...) would not
            # apply until the app is restarted.
            self._refresh_active_translator()

            # Pipeline oluştur ve yapılandır
            self.pipeline = GameRunner(self.config, self.translation_manager)
            module = self._game_backend.module()
            
            # Ensure target and source languages are freshly synced from config
            effective_target = self.config.normalize_renpy_language_code(
                self.config.translation_settings.target_language or self._target_language or self.config.default_renpy_language()
            )
            self._target_language = effective_target
            effective_source = self.config.translation_settings.source_language or "auto"

            self.pipeline.configure(
                module, self._game_backend.run_path(),
                target_language=self._target_language,
                source_language=effective_source,
                engine=self._selected_engine,
                use_proxy=self.config.proxy_settings.enabled,
                from_scratch=bool(getattr(self, "_retranslate_from_scratch", False)),
                options={**module.run_options(self.config), "tl_mode": self._tl_mode},
            )

            # The pipeline calls its listeners in the worker thread. Listen through
            # the Qt worker instead: its signals are queued to this (GUI) thread.
            self.pipeline_worker = QtPipelineWorker(self.pipeline)
            self.pipeline_worker.stage_changed.connect(self._on_stage_changed)
            self.pipeline_worker.progress_updated.connect(self._on_progress_updated)
            self.pipeline_worker.log_message.connect(self._on_log_message)
            self.pipeline_worker.finished.connect(self._on_pipeline_finished)
            self.pipeline_worker.show_warning.connect(self._on_show_warning)
            self.pipeline_worker.line_translated.connect(self.lineTranslated)

            self.logMessage.emit(
                "info",
                self._t("log_translation_starting", "Translation starting..."),
            )

            # Worker thread'de pipeline'ı çalıştır
            self._run_started = time.monotonic()
            self.pipeline_worker.start()

        except Exception as exc:
            self.logger.exception("[AppBackend] startTranslation error")
            self.logMessage.emit("error", f"Translation start error: {exc}")
            self.alert_failure(str(exc))
            self._is_translating = False
            self.translationFinished.emit(False, str(exc))

    def _on_builtin_server_prepared(self, ok: bool, error: str) -> None:
        self.localServerStatusChanged.emit()
        if not self._preparing_builtin_server:
            return  # stopped while the model was loading
        self._preparing_builtin_server = False
        if ok:
            self._start_pipeline_translation(builtin_server_ready=True)
            return
        self.logMessage.emit("error", str(error))
        self.alert_failure(error)
        self._is_translating = False
        self.translationFinished.emit(False, error)

    def stop_translation(self, wait_ms: int = 0) -> None:
        """Stops the translation pipeline and optionally waits for worker thread termination."""
        if self._preparing_builtin_server:
            # No pipeline yet — the model is still loading. The server keeps
            # loading in the background and is reused by the next run.
            self._preparing_builtin_server = False
            self._is_translating = False
            self.logMessage.emit(
                "warning", self._t("log_stop_requested", "Stop request sent...")
            )
            self._completion_stats_data = {"outcome": "stopped"}
            self.completionStatsChanged.emit()
            self.translationFinished.emit(False, "stopped")
            return
        if self.pipeline and self._is_translating:
            self.pipeline.stop()
            self.logMessage.emit(
                "warning", self._t("log_stop_requested", "Stop request sent...")
            )
            if wait_ms > 0 and self.pipeline_worker and self.pipeline_worker.isRunning():
                self.pipeline_worker.wait(wait_ms)

    @pyqtSlot()
    def stopTranslation(self) -> None:
        """Çeviri pipeline'ını durdurur."""
        self.stop_translation(wait_ms=0)

    @pyqtSlot()
    def shutdown(self, timeout_ms: int = 3000) -> None:
        """Safely persists settings and stops worker thread on application exit."""
        try:
            self.llama_server.stop()
        except Exception as exc:
            self.logger.warning(f"[AppBackend] llama-server stop on shutdown failed: {exc}")

        try:
            self.persistSettingsOnExit()
        except Exception as exc:
            self.logger.warning(f"[AppBackend] persistSettingsOnExit on shutdown failed: {exc}")

        if self.pipeline and self._is_translating:
            try:
                self.pipeline.stop()
            except Exception as exc:
                self.logger.warning(f"[AppBackend] pipeline.stop on shutdown failed: {exc}")

        if self.pipeline_worker and self.pipeline_worker.isRunning():
            self.logger.info(f"[AppBackend] Waiting for pipeline worker to finish (timeout={timeout_ms}ms)...")
            finished = self.pipeline_worker.wait(timeout_ms)
            if not finished:
                self.logger.warning("[AppBackend] Pipeline worker did not finish in time during shutdown.")

    # ── Pipeline Signal Handlers ─────────────────────────────────────────

    def _on_stage_changed(self, stage: str, display_name: str) -> None:
        self.stageChanged.emit(stage, display_name)

    def _on_progress_updated(self, current: int, total: int, text: str) -> None:
        self.progressChanged.emit(current, total, text)

    def _on_log_message(self, level: str, message: str) -> None:
        self.logMessage.emit(level, message)

    def alert_failure(self, message: str) -> None:
        """A failure the user has to act on (key, quota, server, files): a box, not only a log line."""
        self.warningMessage.emit(self._t("pipeline_translate_failed", "Translation failed"), message)

    def _on_show_warning(self, title: str, message: str) -> None:
        self.warningMessage.emit(title, message)

    def _on_pipeline_finished(self, result: object) -> None:
        """Pipeline tamamlandığında veya hatayla bittiğinde çağrılır."""
        self._is_translating = False

        success = getattr(result, "success", False)
        message = getattr(result, "message", "")
        stats = getattr(result, "stats", None) or {}
        output_path = getattr(result, "output_path", "") or ""

        # İstatistikleri yayınla
        total = stats.get("total", 0)
        translated = stats.get("translated", 0)
        untranslated = stats.get("untranslated", total - translated)
        self.statsReady.emit(total, translated, untranslated)

        # Rich completion stats for v2.8.21 dialog
        same = stats.get("same_as_source", 0)
        playable_count = stats.get("playable_count", translated + same)
        playable_pct = stats.get("playable_pct", round((playable_count / total * 100.0) if total else 100.0, 1))
        # What the window calls this run: "complete", "stopped", "partial", "failed".
        # A run stopped before any line was translated ends in the IDLE stage.
        user_stopped = not success and getattr(result, "stage", None) == PipelineStage.IDLE
        outcome = stats.get("outcome", "complete") if success else ("stopped" if user_stopped else "failed")
        app = self.config.app_settings
        if success and translated:
            app.completed_runs += 1
            self.config.save_config()
        self._completion_stats_data = {
            "outcome": outcome,
            "stop_reason": stats.get("stop_reason", ""),
            "left": stats.get("left", 0),
            "kept": stats.get("kept", same),
            "not_reached": stats.get("not_reached", 0),
            "write_failures": stats.get("write_failures", 0),
            "unwritten": stats.get("unwritten", 0),
            "unwritten_files": stats.get("unwritten_files", []),
            "show_support": bool(outcome == "complete" and app.completed_runs >= SUPPORT_PROMPT_MIN_RUNS and not app.hide_support_prompt),
            "total": total,
            "translated": translated,
            "same_as_source": same,
            "empty": stats.get("empty", 0),
            "pending": stats.get("pending", 0),
            "guard_blocked": stats.get("guard_blocked", 0),
            "engine_failed": stats.get("engine_failed", 0),
            "playable_count": playable_count,
            "playable_pct": playable_pct,
            "saved_count": stats.get("saved_count", 0),
            "partial": bool(stats.get("partial", False)),
        }
        self.completionStatsChanged.emit()

        # Tamamlanma özeti
        if success:
            title = "Çeviri Tamamlandı"
            diag_path = getattr(result, "error", "") or ""
            # Diagnostic path'i stats'tan almayı dene
            if stats and "diagnostic_path" in stats:
                diag_path = stats["diagnostic_path"]
            self.completionSummary.emit(title, message, output_path, diag_path, 0)
            if outcome == "complete":
                self.send_desktop_notification(
                    "desktop_notify_complete_title",
                    "desktop_notify_complete_msg",
                    is_error=False,
                )
            elif outcome == "partial" or stats.get("stop_reason"):  # not when the user pressed Stop
                self.send_desktop_notification(
                    "completion_title_partial",
                    "desktop_notify_partial_msg",
                    is_error=False,
                )
        elif user_stopped:
            self.logMessage.emit("warning", message)
        else:
            error_detail = getattr(result, "error", "") or message
            self.logMessage.emit("error", f"Translation failed: {error_detail}")
            self.alert_failure(error_detail)
            self.send_desktop_notification(
                "desktop_notify_error_title",
                "desktop_notify_error_msg",
                is_error=True,
            )

        try:
            from src.pipeline import run_state
            run_state.record_finish(self._run_state_path(), self._target_language, stats)
            from src.pipeline import estimate as est
            sent_to_engine = int(stats.get("sent", 0) or 0) - int(stats.get("cache_hits", 0) or 0)
            if self._run_started and not stats.get("stopped"):
                est.record_run(self._engine_id_for(self._selected_engine), sent_to_engine,
                               time.monotonic() - self._run_started)
        except Exception as exc:
            self.logger.debug("run state not recorded: %s", exc)
        self._refresh_resume_info()
        self.translationFinished.emit(success, message)
        self.refreshProjectInfo()  # tl/ now has the new language

    @pyqtSlot()
    def saveSettings(self) -> None:
        """Kayıtlı ayarları config.json'a kalıcı olarak kaydeder (runtime override'lar korunarak)."""
        try:
            self.settings.save_settings()

            # Re-setup the active translator to apply newly saved settings
            self._setup_selected_engine_async(self._selected_engine)

            self.logMessage.emit(
                "success",
                self._t("log_settings_saved", "Settings saved successfully."),
            )
        except Exception as exc:
            self.logger.exception("[AppBackend] saveSettings error")
            self.logMessage.emit("error", f"Settings save failed: {exc}")

    def _autosave_config(self) -> None:
        try:
            self.config.save_if_changed()
        except Exception:
            self.logger.exception("[AppBackend] autosave failed")

    @pyqtSlot()
    def persistSettingsOnExit(self) -> None:
        """Best-effort persistence of in-memory settings when the app quits.

        Most setters only update the in-memory ConfigManager, so without this
        hook edits made in the UI (model name, server URL, concurrency,
        Hy-MT2 profile, temperature, ...) would be lost on restart.
        """
        try:
            self.config.save_config()
        except Exception:
            self.logger.exception("[AppBackend] persistSettingsOnExit failed")

    @pyqtSlot(result=str)
    def getDataDir(self) -> str:
        """Absolute path where config, caches, logs and glossary are stored."""
        return str(self.config.data_dir)

    @pyqtSlot(result=bool)
    def factoryReset(self) -> bool:
        """Restore the first-launch state: default settings + wiped user data."""
        if self._is_translating:
            self.logMessage.emit(
                "warning",
                self._t(
                    "factory_reset_busy",
                    "Stop the running translation before factory reset.",
                ),
            )
            return False
        try:
            self.settings.factory_reset()
            self._proxy_backend.reload()
            self._game_backend.valuesChanged.emit()

            # Sync runtime engine state back to the default engine
            self._selected_engine = TranslationEngine.GOOGLE
            self.settings._selected_engine = TranslationEngine.GOOGLE
            self.config.translation_settings.selected_engine = "google"

            # Clear the in-memory translation cache as well
            self.translation_manager._cache.clear()
            self.translation_manager.cache_hits = 0
            self.translation_manager.cache_misses = 0

            # Re-register the default translator with default settings
            self._setup_google_translator()

            self.refreshUI()
            self.logMessage.emit(
                "success",
                self._t(
                    "log_factory_reset_done",
                    "Factory reset complete. Restart the app for a clean start.",
                ),
            )
            return True
        except Exception as exc:
            self.logger.exception("[AppBackend] factoryReset error")
            self.logMessage.emit("error", f"Factory reset failed: {exc}")
            return False

    @pyqtSlot()
    def restartApplication(self) -> None:
        """Relaunch the application (used after factory reset)."""
        import subprocess

        try:
            if getattr(sys, "frozen", False):
                subprocess.Popen([sys.executable])
            else:
                repo_root = Path(__file__).resolve().parent.parent
                subprocess.Popen(
                    [sys.executable, str(repo_root / "run.py")],
                    cwd=str(repo_root),
                )
            from PyQt6.QtWidgets import QApplication

            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception as exc:
            self.logger.exception("[AppBackend] restartApplication error")
            self.logMessage.emit("error", f"Restart failed: {exc}")

    @pyqtProperty(bool, notify=updateMetadataChanged)
    def updateCanAutoUpdate(self) -> bool:
        return bool(self._last_update_result and self._last_update_result.can_auto_update)

    @pyqtProperty(str, notify=updateMetadataChanged)
    def updateAutoReason(self) -> str:
        return str(self._last_update_result.auto_update_reason) if self._last_update_result else ""

    @pyqtProperty(str, notify=updateMetadataChanged)
    def updateLatestVersion(self) -> str:
        return str(self._last_update_result.latest_version) if self._last_update_result else ""

    @pyqtProperty(str, notify=updateMetadataChanged)
    def updateReleaseUrl(self) -> str:
        return str(self._last_update_result.release_url) if self._last_update_result else ""

    @pyqtProperty(str, notify=updateMetadataChanged)
    def updateAssetSizeMB(self) -> str:
        if self._last_update_result and self._last_update_result.asset_size > 0:
            mb = self._last_update_result.asset_size / (1024 * 1024)
            return f"{mb:.1f} MB"
        return ""

    @pyqtProperty(bool, notify=updateMetadataChanged)
    def updateHasNewVersion(self) -> bool:
        return bool(self._last_update_result and self._last_update_result.update_available)

    @pyqtSlot(bool)
    def checkForUpdates(self, manual: bool = False) -> None:
        """Yeni güncellemeleri denetler (asenkron)."""
        if not manual and (not self.config.app_settings.check_for_updates
                           or os.environ.get("RENLOCALIZER_SKIP_STARTUP_UPDATE_CHECK")):
            return

        msg = self.config.get_ui_text("update_checking", "Checking for updates...")
        self.logMessage.emit("info", msg)
        threading.Thread(
            target=self._check_updates_thread, args=(manual,), daemon=True
        ).start()

    def _check_updates_thread(self, manual: bool) -> None:
        try:
            from src.utils.update_checker import check_for_updates

            result = check_for_updates(self._version)
            self._last_update_result = result
            self.updateMetadataChanged.emit()

            if result.error:
                if manual:
                    msg = self._t("log_update_check_failed", "Update check failed: {error}").replace("{error}", result.error)
                    self.logMessage.emit("error", msg)
                    self.updateCheckFinished.emit(False, msg)
                else:
                    self.logger.debug("[AppBackend] Startup update check failed: %s", result.error)
                return

            if result.update_available:
                skipped = (self.config.app_settings.skipped_update_version or "").strip()
                if not manual and skipped and skipped == result.latest_version:
                    self.logger.info(
                        "[AppBackend] Skipping update dialog for user-ignored version %s",
                        result.latest_version,
                    )
                    return

                log_msg = self.config.get_ui_text(
                    "log_update_available", "Update available: {version}"
                ).replace("{version}", result.latest_version)
                self.logMessage.emit("success", log_msg)
                self.updateAvailable.emit(
                    result.current_version,
                    result.latest_version,
                    result.release_url,
                )
                self.updateCheckFinished.emit(
                    True, f"Update found: {result.latest_version}"
                )
            else:
                msg = self.config.get_ui_text(
                    "update_check_no_update", "You are up to date."
                )
                if manual:
                    # The automatic check stays quiet when there is nothing new
                    self.logMessage.emit("info", msg)
                    self.updateCheckFinished.emit(False, msg)
        except RuntimeError as exc:
            # Underlying C++ object was destroyed while thread was finishing
            self.logger.debug(f"[AppBackend] Update check thread aborted due to object teardown: {exc}")
        except Exception as exc:
            try:
                err_msg = self.config.get_ui_text(
                    "log_update_check_failed", "Update check failed: {error}"
                ).replace("{error}", str(exc))
                self.logMessage.emit("error", err_msg)
                self.updateCheckFinished.emit(False, f"Update Check Failed: {exc}")
            except RuntimeError:
                pass

    @pyqtSlot(str)
    def skipUpdateVersion(self, version: str) -> None:
        """Persists *version* as skipped so automatic startup checks stay quiet for it."""
        clean = (version or "").strip()
        if not clean:
            return
        self.config.app_settings.skipped_update_version = clean
        self.config.save_config()
        self.logMessage.emit(
            "info",
            self._t("update_skipped_log", "Skipped update {version}").replace("{version}", clean),
        )

    @pyqtSlot()
    def openUpdateDialogFromSettings(self) -> None:
        """Opens the update dialog for the latest cached release or checks now."""
        res = self._last_update_result
        if res is not None and res.update_available:
            self.updateAvailable.emit(
                res.current_version, res.latest_version, res.release_url
            )
            return
        self.checkForUpdates(True)

    @pyqtSlot()
    def notifyStartupUpdateHealth(self) -> None:
        """Marks a pending self-update healthy once the GUI has loaded and notifies the user."""
        if self._update_health_checked:
            return
        self._update_health_checked = True
        try:
            from src.utils.updater.state import HEALTH_TOKEN_ENV, mark_update_healthy
            from src.utils.updater.target import DIRECTORY_PACKAGES, resolve_update_target

            target = resolve_update_target()
            if target.kind not in DIRECTORY_PACKAGES:
                return
            event = mark_update_healthy(
                target.install_path, target.install_path, running_version=self._version,
                transaction_id=os.environ.pop(HEALTH_TOKEN_ENV, ""),
            )
            if event is not None:
                self.updateBootNotification.emit(
                    str(event.get("event") or ""),
                    str(event.get("version") or ""),
                    str(event.get("error") or ""),
                )
        except Exception as exc:
            self.logger.debug("[AppBackend] notifyStartupUpdateHealth skipped: %s", exc)

    @pyqtSlot()
    def cancelAutoUpdate(self) -> None:
        """Signals an in-progress update download to abort."""
        self._update_cancel_event.set()

    @pyqtSlot()
    def startAutoUpdate(self) -> None:
        """Starts downloading, verifying, and staging the latest update in a worker thread."""
        if self._update_in_progress:
            return
        if self._is_translating:
            self.updateDownloadStateChanged.emit(
                "error",
                self._t(
                    "update_err_translating",
                    "Cannot update while a translation is running. Stop it first.",
                ),
            )
            return

        res = self._last_update_result
        if res is None or not res.update_available or not res.can_auto_update:
            self.updateDownloadStateChanged.emit(
                "error",
                self._t(
                    "update_err_unavailable",
                    "Automatic update is unavailable for this installation.",
                ),
            )
            return

        from src.utils.updater.state import acquire_update_lock
        from src.utils.updater.target import resolve_update_target

        target = resolve_update_target()
        if not target.can_auto_update:
            self.updateDownloadStateChanged.emit("error", self._t("update_err_unavailable", "Automatic update is unavailable."))
            return
        if not acquire_update_lock(target.install_path):
            self.updateDownloadStateChanged.emit(
                "error",
                self._t(
                    "update_err_locked",
                    "Another RenLocalizer update is already in progress.",
                ),
            )
            return

        self._update_in_progress = True
        self._update_cancel_event.clear()
        self.updateDownloadProgress.emit(0.0, "")
        self.updateDownloadStateChanged.emit("downloading", "")
        threading.Thread(
            target=self._auto_update_worker, args=(res, target), daemon=True
        ).start()

    def _auto_update_worker(self, res, target) -> None:
        from src.utils.downloader import DownloadCancelled
        from src.utils.updater.staging import prepare_staged_update
        from src.utils.updater.state import release_update_lock

        def _on_progress(downloaded: int, total: int) -> None:
            if total > 0:
                ratio = max(0.0, min(1.0, downloaded / total))
                dl_mb = downloaded / (1024 * 1024)
                tot_mb = total / (1024 * 1024)
                text = f"{dl_mb:.1f} / {tot_mb:.1f} MB ({int(ratio * 100)}%)"
            else:
                ratio = 0.0
                text = f"{downloaded / (1024 * 1024):.1f} MB"
            try:
                self.updateDownloadProgress.emit(ratio, text)
            except RuntimeError:
                pass

        def _on_status(stage: str) -> None:
            try:
                if stage in ("downloading", "extracting", "verifying_meta"):
                    mapped = "verifying" if stage == "verifying_meta" else stage
                    self.updateDownloadStateChanged.emit(mapped, "")
            except RuntimeError:
                pass

        try:
            payload_dir = prepare_staged_update(
                res,
                target,
                progress_cb=_on_progress,
                status_cb=_on_status,
                cancel_event=self._update_cancel_event,
            )
            self.updateDownloadProgress.emit(1.0, "100%")
            self._updateReadyToApply.emit(
                {
                    "payload_dir": payload_dir,
                    "target": target,
                    "version": res.latest_version,
                }
            )
        except DownloadCancelled:
            release_update_lock(target.install_path)
            self._update_in_progress = False
            try:
                self.updateDownloadStateChanged.emit("cancelled", "")
            except RuntimeError:
                pass
        except Exception as exc:
            release_update_lock(target.install_path)
            self._update_in_progress = False
            self.logger.exception("[AppBackend] Auto-update staging failed")
            try:
                self.updateDownloadStateChanged.emit("error", str(exc))
            except RuntimeError:
                pass

    @pyqtSlot(object)
    def _on_update_ready_to_apply(self, info: dict) -> None:
        """Runs on GUI thread: stops child servers, spawns apply helper, and quits."""
        from PyQt6.QtWidgets import QApplication
        from src.utils.updater.apply import launch_apply_helper
        from src.utils.updater.state import release_update_lock

        payload_dir: Path = info["payload_dir"]
        target = info["target"]
        version: str = info["version"]
        relaunch_args = [
            a for a in sys.argv[1:] if not a.startswith("--apply-update")
        ]

        if self._update_cancel_event.is_set():
            release_update_lock(target.install_path)
            self._update_in_progress = False
            self.updateDownloadStateChanged.emit("cancelled", "")
            return
        if self._is_translating:
            release_update_lock(target.install_path)
            self._update_in_progress = False
            self.updateDownloadStateChanged.emit(
                "error", self._t("update_err_translating", "Cannot update while a translation is running.")
            )
            return
        try:
            self.updateDownloadStateChanged.emit("applying", "")
            self.shutdown()
            launch_apply_helper(
                payload_dir, target, target_version=version, previous_version=self._version, relaunch_args=relaunch_args
            )
            release_update_lock(target.install_path)
            app = QApplication.instance()
            if app is not None:
                app.quit()
        except Exception as exc:
            release_update_lock(target.install_path)
            self._update_in_progress = False
            self.logger.exception("[AppBackend] Failed to launch update helper")
            self.updateDownloadStateChanged.emit("error", str(exc))
