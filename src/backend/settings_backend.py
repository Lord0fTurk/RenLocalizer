# -*- coding: utf-8 -*-
"""
SettingsBackend - Pluggable Settings Manager
============================================

Extracted from AppBackend. A plain-Python class that owns all setting
read/write logic, bridging ConfigManager and TranslationManager without
any Qt dependency.  Callers wire themselves via callbacks.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from src.translation import TranslationEngine, TranslationManager
from src.translation.constants import NVIDIA_DEFAULT_MODEL
from src.translation.factory import engine_enum
from src.utils.engine_registry import engine_ids
from src.utils.config import ConfigManager, TranslationSettings


# Shown only with the developer settings on, or when changed from the default:
# names of TranslationSettings fields. The engines mark theirs with place="developer".
ADVANCED_SETTINGS = (
    "max_concurrent_threads", "request_delay", "max_batch_size", "use_multi_endpoint", "enable_parallel_batch",
    "ai_temperature", "ai_max_tokens", "ai_timeout", "ai_batch_size", "ai_retry_count", "ai_concurrency",
    "ai_batch_format", "ai_scene_batch_size", "ai_model_profile",
    "local_llm_gpu_layers", "local_llm_ctx_size", "local_llm_server_path",
)


class SettingsBackend:
    """All settings management moved out of AppBackend into a testable, Qt-free unit.

    The class talks directly to *config* (ConfigManager) and
    *translation_manager* (TranslationManager).  Every ``set_*`` call fires
    the registered **callbacks** (e.g. ``on_max_threads_changed``) so that
    the caller (AppBackend) can relay them to QML via PyQt signals.
    """

    # ── Constructor ────────────────────────────────────────────────────────

    def __init__(
        self,
        config: ConfigManager,
        translation_manager: TranslationManager,
        logger: Optional[logging.Logger] = None,
        engine_getter: Optional[Callable[[str], TranslationEngine]] = None,
    ) -> None:
        self.config = config
        self.translation_manager = translation_manager
        self.logger = logger or logging.getLogger(__name__)

        if engine_getter is None:
            engine_getter = self._engine_from_str
        self._engine_getter = engine_getter

        # Resolve initial engine
        cfg_engine = self.config.translation_settings.selected_engine or "google"
        self._selected_engine: TranslationEngine = self._engine_getter(cfg_engine)
        if self._selected_engine not in {engine_enum(eid) for eid in engine_ids(gui=True)}:
            self._selected_engine = TranslationEngine.GOOGLE

        # ── Callback registries ──────────────────────────────────────────
        self._callbacks: Dict[str, List[Callable]] = {
            # General
            "max_threads": [],
            "request_delay": [],
            "max_batch_size": [],
            "multi_endpoint": [],
            "lingva_fallback": [],
            "engine_fallback": [],
            "deepl_api_key": [],
            "aggressive_retry": [],
            "use_cache": [],
            "check_for_updates": [],
            "enable_desktop_notifications": [],
            "developer_mode": [],
            "rpyc_reader": [],
            "deep_scan": [],
            "activate_language_on_launch": [],
            "delete_rpa_after_extract": [],
            "translate_character_names": [],
            "selected_engine": [],
            # OpenAI
            "openai_api_key": [],
            "openai_model": [],
            "openai_base_url": [],
            # Local LLM
            "local_llm_url": [],
            "local_llm_model": [],
            "local_llm_mode": [],
            "local_llm_gguf_path": [],
            "local_llm_server_path": [],
            "local_llm_backend": [],
            "local_llm_gpu_layers": [],
            "local_llm_ctx_size": [],
            # LibreTranslate
            "libretranslate_url": [],
            "libretranslate_api_key": [],
            # Custom endpoint
            "custom_endpoint_url": [],
            "custom_endpoint_api_key": [],
            # Gemini
            "gemini_api_key": [],
            "gemini_model": [],
            "gemini_safety_settings": [],
            # NVIDIA (Riva-Translate)
            "nvidia_api_key": [],
            "nvidia_model": [],
            # Advanced AI
            "ai_temperature": [],
            "ai_timeout": [],
            "ai_max_tokens": [],
            "ai_batch_size": [],
            "ai_retry_count": [],
            "ai_concurrency": [],
            "ai_request_delay": [],
            "ai_custom_system_prompt": [],
            "ai_model_profile": [],
            "ai_batch_format": [],
            "ai_scene_batch_size": [],
            # Output mode
            "output_mode": [],
            # UI language
            "language": [],
            # UI Theme & Accent
            "theme_mode": [],
            "accent_preset": [],
            # Glossary
            "glossary": [],
        }

    # ── Callback helpers ────────────────────────────────────────────────────

    def on(self, event: str, cb: Callable) -> None:
        """Register a callback for the given event name."""
        self._callbacks.setdefault(event, []).append(cb)

    def _emit(self, event: str, *args: Any) -> None:
        """Fire all registered callbacks for *event*."""
        for cb in self._callbacks.get(event, []):
            try:
                cb(*args)
            except Exception:
                self.logger.exception("SettingsBackend callback error [%s]", event)

    # ── Static helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _engine_from_str(engine_str: str) -> TranslationEngine:
        """Safely converts a string engine name to TranslationEngine enum."""
        return engine_enum(engine_str)

    # ═══════════════════════════════════════════════════════════════════════════
    #  General Translation Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_max_concurrent_threads(self) -> int:
        return self.config.translation_settings.max_concurrent_threads

    def set_max_concurrent_threads(self, val: int) -> None:
        self.config.translation_settings.max_concurrent_threads = max(1, int(val))
        self._emit("max_threads")

    def get_request_delay(self) -> float:
        return self.config.translation_settings.request_delay

    def set_request_delay(self, val: float) -> None:
        self.config.translation_settings.request_delay = max(0.0, float(val))
        self._emit("request_delay")

    def get_max_batch_size(self) -> int:
        return self.config.translation_settings.max_batch_size

    def set_max_batch_size(self, val: int) -> None:
        self.config.translation_settings.max_batch_size = max(1, int(val))
        self._emit("max_batch_size")

    def get_use_multi_endpoint(self) -> bool:
        return self.config.translation_settings.use_multi_endpoint

    def set_use_multi_endpoint(self, val: bool) -> None:
        self.config.translation_settings.use_multi_endpoint = bool(val)
        self._emit("multi_endpoint")

    def get_enable_lingva_fallback(self) -> bool:
        return self.config.translation_settings.enable_lingva_fallback

    def set_enable_lingva_fallback(self, val: bool) -> None:
        self.config.translation_settings.enable_lingva_fallback = bool(val)
        self._emit("lingva_fallback")

    def get_aggressive_retry(self) -> bool:
        return self.config.translation_settings.aggressive_retry_translation

    def set_aggressive_retry(self, val: bool) -> None:
        self.config.translation_settings.aggressive_retry_translation = bool(val)
        self._emit("aggressive_retry")

    def get_use_cache(self) -> bool:
        return self.config.translation_settings.use_cache

    def set_use_cache(self, val: bool) -> None:
        self.config.translation_settings.use_cache = bool(val)
        self.translation_manager.use_cache = bool(val)
        self._emit("use_cache")

    def get_check_for_updates(self) -> bool:
        return self.config.app_settings.check_for_updates

    def set_check_for_updates(self, val: bool) -> None:
        self.config.app_settings.check_for_updates = bool(val)
        self._emit("check_for_updates")

    def get_enable_desktop_notifications(self) -> bool:
        return getattr(self.config.app_settings, "enable_desktop_notifications", True)

    def set_enable_desktop_notifications(self, val: bool) -> None:
        self.config.app_settings.enable_desktop_notifications = bool(val)
        self._emit("enable_desktop_notifications")

    def get_developer_mode(self) -> bool:
        return bool(getattr(self.config.app_settings, "developer_mode", False))

    def set_developer_mode(self, val: bool) -> None:
        self.config.app_settings.developer_mode = bool(val)
        self._emit("developer_mode")

    def shown_advanced(self) -> List[str]:
        """The advanced settings to show: all for developers, else the ones that were changed."""
        if self.get_developer_mode():
            return list(ADVANCED_SETTINGS)
        plain = TranslationSettings()
        return [name for name in ADVANCED_SETTINGS
                if getattr(self.config.translation_settings, name) != getattr(plain, name)]

    def get_enable_rpyc_reader(self) -> bool:
        return self.config.translation_settings.enable_rpyc_reader

    def set_enable_rpyc_reader(self, val: bool) -> None:
        self.config.translation_settings.enable_rpyc_reader = bool(val)
        self._emit("rpyc_reader")

    def get_scan_engine_common(self) -> bool:
        return bool(getattr(self.config.translation_settings, "scan_engine_common", False))

    def set_scan_engine_common(self, val: bool) -> None:
        self.config.translation_settings.scan_engine_common = bool(val)
        self.config.save_config()
        self._emit("scan_engine_common")

    def get_enable_deep_scan(self) -> bool:
        return self.config.translation_settings.enable_deep_scan

    def set_enable_deep_scan(self, val: bool) -> None:
        self.config.translation_settings.enable_deep_scan = bool(val)
        self._emit("deep_scan")

    def get_activate_language_on_launch(self) -> bool:
        return bool(getattr(self.config.translation_settings, "activate_language_on_launch", True))

    def set_activate_language_on_launch(self, val: bool) -> None:
        self.config.translation_settings.activate_language_on_launch = bool(val)
        self._emit("activate_language_on_launch")

    def get_delete_rpa_after_extract(self) -> bool:
        return bool(getattr(self.config.app_settings, "delete_rpa_after_extract", True))

    def set_delete_rpa_after_extract(self, val: bool) -> None:
        self.config.app_settings.delete_rpa_after_extract = bool(val)
        self._emit("delete_rpa_after_extract")

    def get_translate_character_names(self) -> bool:
        return bool(getattr(self.config.translation_settings, "translate_character_names", False))

    def set_translate_character_names(self, val: bool) -> None:
        self.config.translation_settings.translate_character_names = bool(val)
        self._emit("translate_character_names")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Engine Selection
    # ═══════════════════════════════════════════════════════════════════════════

    def get_selected_engine(self) -> str:
        return self.config.translation_settings.selected_engine or self._selected_engine.value

    def set_selected_engine(self, engine_str: str) -> None:
        """Changes the active translation engine and persists to config."""
        clean_str = (engine_str or 'google').lower()
        new_engine = self._engine_getter(clean_str)
        old_str = (self.config.translation_settings.selected_engine or '').lower()
        self.config.translation_settings.selected_engine = clean_str
        self.config.save_config()
        self._selected_engine = new_engine
        if clean_str != old_str:
            self._emit("selected_engine", clean_str)

    # ═══════════════════════════════════════════════════════════════════════════
    #  OpenAI Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_openai_api_key(self) -> str:
        return self.config.api_keys.openai_api_key or ""

    def set_openai_api_key(self, val: str) -> None:
        self.config.api_keys.openai_api_key = val.strip()
        self._emit("openai_api_key")

    def get_openai_model(self) -> str:
        return self.config.translation_settings.openai_model or "gpt-4o-mini"

    def set_openai_model(self, val: str) -> None:
        self.config.translation_settings.openai_model = val.strip()
        self._emit("openai_model")

    def get_openai_base_url(self) -> str:
        return getattr(self.config.translation_settings, "openai_base_url", "") or ""

    def set_openai_base_url(self, val: str) -> None:
        self.config.translation_settings.openai_base_url = val.strip()
        self._emit("openai_base_url")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Local LLM Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_local_llm_url(self) -> str:
        return (
            getattr(self.config.translation_settings, "local_llm_url", "")
            or "http://localhost:11434/v1"
        )

    def set_local_llm_url(self, val: str) -> None:
        self.config.translation_settings.local_llm_url = val.strip()
        self._emit("local_llm_url")

    def get_local_llm_model(self) -> str:
        return (
            getattr(self.config.translation_settings, "local_llm_model", "")
            or "llama3.2"
        )

    def set_local_llm_model(self, val: str) -> None:
        self.config.translation_settings.local_llm_model = val.strip()
        self._emit("local_llm_model")

    # ── Built-in GGUF runner (llama.cpp server) ──────────────────────────
    def get_local_llm_mode(self) -> str:
        mode = getattr(self.config.translation_settings, "local_llm_mode", "external")
        return mode if mode in ("external", "builtin") else "external"

    def set_local_llm_mode(self, val: str) -> None:
        mode = str(val or "external").strip().lower()
        self.config.translation_settings.local_llm_mode = (
            mode if mode in ("external", "builtin") else "external"
        )
        self._emit("local_llm_mode")

    def get_local_llm_gguf_path(self) -> str:
        return getattr(self.config.translation_settings, "local_llm_gguf_path", "") or ""

    def set_local_llm_gguf_path(self, val: str) -> None:
        self.config.translation_settings.local_llm_gguf_path = str(val or "").strip()
        self._emit("local_llm_gguf_path")

    def get_local_llm_server_path(self) -> str:
        return getattr(self.config.translation_settings, "local_llm_server_path", "") or ""

    def set_local_llm_server_path(self, val: str) -> None:
        self.config.translation_settings.local_llm_server_path = str(val or "").strip()
        self._emit("local_llm_server_path")

    def get_local_llm_backend(self) -> str:
        backend = getattr(self.config.translation_settings, "local_llm_backend", "vulkan")
        return backend if backend in ("vulkan", "cuda", "cpu") else "vulkan"

    def set_local_llm_backend(self, val: str) -> None:
        backend = str(val or "vulkan").strip().lower()
        self.config.translation_settings.local_llm_backend = (
            backend if backend in ("vulkan", "cuda", "cpu") else "vulkan"
        )
        self._emit("local_llm_backend")

    def get_local_llm_gpu_layers(self) -> int:
        return int(getattr(self.config.translation_settings, "local_llm_gpu_layers", -1))

    def set_local_llm_gpu_layers(self, val: int) -> None:
        try:
            layers = int(val)
        except (TypeError, ValueError):
            layers = -1
        self.config.translation_settings.local_llm_gpu_layers = max(-1, min(layers, 999))
        self._emit("local_llm_gpu_layers")

    def get_local_llm_ctx_size(self) -> int:
        return int(getattr(self.config.translation_settings, "local_llm_ctx_size", 4096))

    def set_local_llm_ctx_size(self, val: int) -> None:
        try:
            ctx = int(val)
        except (TypeError, ValueError):
            ctx = 4096
        self.config.translation_settings.local_llm_ctx_size = max(512, min(ctx, 131072))
        self._emit("local_llm_ctx_size")

    # ── AI Model Profile (Hy-MT2 / generic) ───────────────────────────────

    _VALID_AI_MODEL_PROFILES = ("auto", "generic", "hy_mt2")

    def get_ai_model_profile(self) -> str:
        profile = getattr(
            self.config.translation_settings, "ai_model_profile", "auto"
        )
        return profile if profile in self._VALID_AI_MODEL_PROFILES else "auto"

    def set_ai_model_profile(self, val: str) -> None:
        profile = str(val or "auto").strip().lower()
        if profile not in self._VALID_AI_MODEL_PROFILES:
            profile = "auto"
        self.config.translation_settings.ai_model_profile = profile
        self._emit("ai_model_profile")

    _VALID_AI_BATCH_FORMATS = ("scene", "json", "xml", "single")

    def get_ai_batch_format(self) -> str:
        fmt = getattr(
            self.config.translation_settings, "ai_batch_format", "scene"
        )
        return fmt if fmt in self._VALID_AI_BATCH_FORMATS else "scene"

    def set_ai_batch_format(self, val: str) -> None:
        fmt = str(val or "scene").strip().lower()
        if fmt not in self._VALID_AI_BATCH_FORMATS:
            fmt = "scene"
        self.config.translation_settings.ai_batch_format = fmt
        self._emit("ai_batch_format")

    def get_ai_scene_batch_size(self) -> int:
        return getattr(
            self.config.translation_settings, "ai_scene_batch_size", 15
        )

    def set_ai_scene_batch_size(self, val: int) -> None:
        try:
            size = max(5, min(int(val), 50))
        except (ValueError, TypeError):
            size = 15
        self.config.translation_settings.ai_scene_batch_size = size
        self._emit("ai_scene_batch_size")

    def is_hy_mt2_model_detected(self) -> bool:
        """True when the configured local LLM model name is a Hy-MT family model."""
        try:
            from src.translation.ai_translator import detect_model_profile
        except Exception:
            return False
        if self.get_local_llm_mode() == "builtin":
            gguf_path = self.get_local_llm_gguf_path()
            if gguf_path:
                from pathlib import Path

                if detect_model_profile(Path(gguf_path).stem) == "hy_mt2":
                    return True
        model = self.get_local_llm_model()
        return detect_model_profile(model) == "hy_mt2"

    def is_hy_mt2_active(self) -> bool:
        """True when the Hy-MT2 profile is effectively in use (forced or detected)."""
        profile = self.get_ai_model_profile()
        if profile == "generic":
            return False
        if profile == "hy_mt2":
            return True
        return self.is_hy_mt2_model_detected()

    # ═══════════════════════════════════════════════════════════════════════════
    #  Factory Reset
    # ═══════════════════════════════════════════════════════════════════════════

    def factory_reset(self) -> bool:
        """Restore the first-launch state.

        Resets every setting to its default and removes all persisted user
        data inside the data directory: glossary / never-translate files,
        per-project translation caches, external TM files, logs and migration
        markers. The default config is then saved
        so the next launch starts clean.
        """
        import shutil
        from pathlib import Path

        data_dir = Path(self.config.data_dir)
        removed: List[str] = []

        # 1) Standalone user-data files
        for filename in (
            "glossary.json",
            "critical_terms.json",  # legacy: no longer read, still cleaned up
            "never_translate.json",
            "run_state.json",
            "engine_speed.json",
            ".migrated_286",
        ):
            p = data_dir / filename
            if p.exists():
                try:
                    p.unlink()
                    removed.append(filename)
                except Exception:
                    self.logger.warning("factory_reset: could not remove %s", p)

        # 2) Data directories (recreated empty below)
        for dirname in ("cache", "runs", "tm", "logs"):
            d = data_dir / dirname
            if d.is_dir():
                try:
                    shutil.rmtree(d)
                    removed.append(dirname + "/")
                except Exception:
                    self.logger.warning("factory_reset: could not remove %s", d)

        # 3) Reset in-memory settings and persist the defaults
        self.config.reset_to_defaults()
        self.config.glossary = {}
        self.config.never_translate_rules = {}
        self.config.save_config()

        # 4) Recreate the required empty directories
        try:
            from src.utils.path_manager import ensure_data_directories
            ensure_data_directories(data_dir)
        except Exception:
            self.logger.warning("factory_reset: could not recreate data directories")

        self.logger.info(
            "factory_reset complete: removed %s", ", ".join(removed) or "nothing"
        )
        return True

    # ═══════════════════════════════════════════════════════════════════════════
    #  LibreTranslate Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_libretranslate_url(self) -> str:
        return (
            getattr(self.config.translation_settings, "libretranslate_url", "")
            or "http://localhost:5000"
        )

    def set_libretranslate_url(self, val: str) -> None:
        self.config.translation_settings.libretranslate_url = val.strip()
        self._emit("libretranslate_url")

    def get_libretranslate_api_key(self) -> str:
        return getattr(self.config.translation_settings, "libretranslate_api_key", "")

    def set_libretranslate_api_key(self, val: str) -> None:
        self.config.translation_settings.libretranslate_api_key = val.strip()
        self._emit("libretranslate_api_key")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Custom Endpoint Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_custom_endpoint_url(self) -> str:
        return getattr(self.config.translation_settings, "custom_endpoint_url", "")

    def set_custom_endpoint_url(self, val: str) -> None:
        self.config.translation_settings.custom_endpoint_url = val.strip()
        self._emit("custom_endpoint_url")

    def get_custom_endpoint_api_key(self) -> str:
        return getattr(self.config.translation_settings, "custom_endpoint_api_key", "")

    def set_custom_endpoint_api_key(self, val: str) -> None:
        self.config.translation_settings.custom_endpoint_api_key = val.strip()
        self._emit("custom_endpoint_api_key")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Gemini Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_gemini_api_key(self) -> str:
        return self.config.api_keys.gemini_api_key or ""

    def set_gemini_api_key(self, val: str) -> None:
        self.config.api_keys.gemini_api_key = val.strip()
        self._emit("gemini_api_key")

    def get_gemini_model(self) -> str:
        return self.config.translation_settings.gemini_model or "gemini-2.5-flash"

    def set_gemini_model(self, val: str) -> None:
        self.config.translation_settings.gemini_model = val.strip()
        self._emit("gemini_model")

    # ═══════════════════════════════════════════════════════════════════════════
    #  NVIDIA (Riva-Translate) Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_deepl_api_key(self) -> str:
        return self.config.api_keys.deepl_api_key or ""

    def set_deepl_api_key(self, val: str) -> None:
        self.config.api_keys.deepl_api_key = (val or "").strip()
        self._emit("deepl_api_key")

    def get_allow_engine_fallback(self) -> bool:
        return self.config.translation_settings.allow_engine_fallback

    def set_allow_engine_fallback(self, val: bool) -> None:
        self.config.translation_settings.allow_engine_fallback = bool(val)
        self._emit("engine_fallback")

    def get_nvidia_api_key(self) -> str:
        return self.config.api_keys.nvidia_api_key or ""

    def set_nvidia_api_key(self, val: str) -> None:
        self.config.api_keys.nvidia_api_key = (val or "").strip()
        self._emit("nvidia_api_key")

    def get_nvidia_model(self) -> str:
        return getattr(self.config.translation_settings, "nvidia_model", "") or NVIDIA_DEFAULT_MODEL

    def set_nvidia_model(self, val: str) -> None:
        self.config.translation_settings.nvidia_model = (val or "").strip() or NVIDIA_DEFAULT_MODEL
        self._emit("nvidia_model")

    def get_gemini_safety_settings(self) -> str:
        return getattr(self.config.translation_settings, "gemini_safety_settings", "BLOCK_NONE") or "BLOCK_NONE"

    def set_gemini_safety_settings(self, val: str) -> None:
        self.config.translation_settings.gemini_safety_settings = (val or "BLOCK_NONE").strip()
        self._emit("gemini_safety_settings")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Advanced AI Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def get_ai_temperature(self) -> float:
        return self.config.translation_settings.ai_temperature

    def set_ai_temperature(self, val: float) -> None:
        self.config.translation_settings.ai_temperature = max(0.0, min(float(val), 2.0))
        self._emit("ai_temperature")

    def get_ai_timeout(self) -> int:
        return self.config.translation_settings.ai_timeout

    def set_ai_timeout(self, val: int) -> None:
        self.config.translation_settings.ai_timeout = max(5, min(int(val), 600))
        self._emit("ai_timeout")

    def get_ai_max_tokens(self) -> int:
        return self.config.translation_settings.ai_max_tokens

    def set_ai_max_tokens(self, val: int) -> None:
        self.config.translation_settings.ai_max_tokens = max(64, min(int(val), 32768))
        self._emit("ai_max_tokens")

    def get_ai_batch_size(self) -> int:
        return self.config.translation_settings.ai_batch_size

    def set_ai_batch_size(self, val: int) -> None:
        self.config.translation_settings.ai_batch_size = max(1, min(int(val), 10000))
        self._emit("ai_batch_size")

    def get_ai_retry_count(self) -> int:
        return self.config.translation_settings.ai_retry_count

    def set_ai_retry_count(self, val: int) -> None:
        self.config.translation_settings.ai_retry_count = max(0, min(int(val), 20))
        self._emit("ai_retry_count")

    def get_ai_concurrency(self) -> int:
        return self.config.translation_settings.ai_concurrency

    def set_ai_concurrency(self, val: int) -> None:
        self.config.translation_settings.ai_concurrency = max(1, min(int(val), 20))
        self._emit("ai_concurrency")

    def get_ai_request_delay(self) -> float:
        return self.config.translation_settings.ai_request_delay

    def set_ai_request_delay(self, val: float) -> None:
        self.config.translation_settings.ai_request_delay = max(
            0.0, min(float(val), 60.0)
        )
        self._emit("ai_request_delay")

    def get_enable_parallel_batch(self) -> bool:
        return self.config.translation_settings.enable_parallel_batch

    def set_enable_parallel_batch(self, val: bool) -> None:
        self.config.translation_settings.enable_parallel_batch = bool(val)
        self._emit("enable_parallel_batch")

    def get_ai_custom_system_prompt(self) -> str:
        return self.config.translation_settings.ai_custom_system_prompt or ""

    def set_ai_custom_system_prompt(self, val: str) -> None:
        self.config.translation_settings.ai_custom_system_prompt = val.strip()
        self._emit("ai_custom_system_prompt")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Output Mode
    # ═══════════════════════════════════════════════════════════════════════════

    def get_output_mode(self) -> str:
        return self.config.translation_settings.output_mode or "strings"

    def set_output_mode(self, val: str) -> None:
        self.config.translation_settings.output_mode = val or "strings"
        self.config.save_config()
        self._emit("output_mode")

    # ═══════════════════════════════════════════════════════════════════════════
    #  UI Language
    # ═══════════════════════════════════════════════════════════════════════════

    @staticmethod
    def get_available_ui_languages() -> list:
        return [
            {"code": "tr", "name": "Türkçe"},
            {"code": "en", "name": "English"},
            {"code": "de", "name": "Deutsch"},
            {"code": "fr", "name": "Français"},
            {"code": "es", "name": "Español"},
            {"code": "ru", "name": "Русский"},
            {"code": "fa", "name": "فارسی"},
            {"code": "zh-CN", "name": "中文 (简体)"},
            {"code": "ja", "name": "日本語"},
            {"code": "ko", "name": "한국어"},
            {"code": "it", "name": "Italiano"},
            {"code": "pt-BR", "name": "Português (Brasil)"},
        ]

    def get_current_ui_language(self) -> str:
        return self.config.app_settings.ui_language or "en"

    def set_ui_language(self, lang_code: str) -> None:
        try:
            from src.utils.config import Language

            lang = Language(lang_code)
            self.config.load_locale(lang)
            self.config.save_config()
            self._emit("language", lang_code)
        except Exception as e:
            self.logger.warning("Error setting UI language: %s", e)

    # ═══════════════════════════════════════════════════════════════════════════
    #  UI Theme & Accent
    # ═══════════════════════════════════════════════════════════════════════════

    def get_theme_mode(self) -> str:
        return self.config.app_settings.theme_mode or "obsidian"

    def set_theme_mode(self, mode: str) -> None:
        if mode not in ("obsidian", "daylight"):  # a stored "cyber_neon" (2.8.21) becomes dark
            mode = "obsidian"
        self.config.app_settings.theme_mode = mode
        self.config.save_config()
        self._emit("theme_mode", mode)

    def get_accent_preset(self) -> str:
        return self.config.app_settings.accent_preset or "cyan_teal"

    def set_accent_preset(self, preset: str) -> None:
        if preset not in ("cyan", "cyan_teal", "emerald", "indigo", "amber"):
            preset = "cyan_teal"
        self.config.app_settings.accent_preset = preset
        self.config.save_config()
        self._emit("accent_preset", preset)

    # ═══════════════════════════════════════════════════════════════════════════
    #  Target Language
    # ═══════════════════════════════════════════════════════════════════════════

    def get_target_languages(self) -> list:
        """Return target language list as list of {code, name} dicts."""
        languages = []
        for code, name in self.config.get_target_languages_for_ui():
            languages.append({"code": code, "name": name})
        return languages

    def get_target_language(self) -> str:
        return self.config.translation_settings.target_language or self.config.default_renpy_language()

    def set_target_language(self, lang: str) -> None:
        normalized = self.config.normalize_renpy_language_code(lang)
        self.config.translation_settings.target_language = normalized
        self.config.save_config()
        self.logger.info("[SettingsBackend] Target language: %s", normalized)

    # ═══════════════════════════════════════════════════════════════════════════
    #  Source Language
    # ═══════════════════════════════════════════════════════════════════════════

    def get_source_languages(self) -> list:
        languages = []
        for code, name in self.config.get_source_languages_for_ui():
            languages.append({"code": code, "name": name})
        return languages

    def get_source_language(self) -> str:
        return self.config.translation_settings.source_language or "auto"

    def set_source_language(self, lang: str) -> None:
        self.config.translation_settings.source_language = (
            lang.strip() if lang.strip() else "auto"
        )
        self.config.save_config()
        self.logger.info("[SettingsBackend] Source language: %s", lang or "auto")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Glossary Management
    # ═══════════════════════════════════════════════════════════════════════════

    def get_glossary_list(self) -> list:
        """Return glossary as list of {source, target} dicts."""
        if hasattr(self.config, "glossary") and self.config.glossary:
            return [{"source": k, "target": v} for k, v in self.config.glossary.items()]
        return []

    def add_glossary_item(self, source: str, target: str) -> None:
        if not source.strip():
            return
        if not hasattr(self.config, "glossary"):
            self.config.glossary = {}
        self.config.glossary[source.strip()] = target.strip()
        self.config.save_glossary()
        self._emit("glossary")

    def remove_glossary_item(self, source: str) -> None:
        if hasattr(self.config, "glossary") and source in self.config.glossary:
            del self.config.glossary[source]
            self.config.save_glossary()
            self._emit("glossary")

    # ═══════════════════════════════════════════════════════════════════════════
    #  Save Settings
    # ═══════════════════════════════════════════════════════════════════════════

    def save_settings(self) -> None:
        """Persist current settings to config.json while preserving runtime overrides."""

        # 1. Snapshot all mutable settings
        threads = self.config.translation_settings.max_concurrent_threads
        delay = self.config.translation_settings.request_delay
        batch_size = self.config.translation_settings.max_batch_size
        multi = self.config.translation_settings.use_multi_endpoint
        lingva = self.config.translation_settings.enable_lingva_fallback
        engine_fallback = self.config.translation_settings.allow_engine_fallback
        aggressive = self.config.translation_settings.aggressive_retry_translation
        cache_enabled = self.config.translation_settings.use_cache
        chk_updates = self.config.app_settings.check_for_updates
        rpyc = self.config.translation_settings.enable_rpyc_reader
        scan_engine_common = bool(getattr(self.config.translation_settings, "scan_engine_common", False))
        deep_scan = self.config.translation_settings.enable_deep_scan
        enable_parallel = self.config.translation_settings.enable_parallel_batch

        selected_engine_str = (
            self.config.translation_settings.selected_engine
            or self._selected_engine.value
        )
        activate_lang = getattr(
            self.config.translation_settings, "activate_language_on_launch", True
        )
        trans_char_names = getattr(
            self.config.translation_settings, "translate_character_names", False
        )
        delete_rpa = getattr(self.config.app_settings, "delete_rpa_after_extract", True)
        ai_profile = getattr(
            self.config.translation_settings, "ai_model_profile", "auto"
        )
        ai_bformat = getattr(
            self.config.translation_settings, "ai_batch_format", "scene"
        )
        ai_sbatch = getattr(
            self.config.translation_settings, "ai_scene_batch_size", 15
        )
        deepseek_think = getattr(
            self.config.translation_settings, "deepseek_thinking", False
        )
        desktop_notify = getattr(
            self.config.app_settings, "enable_desktop_notifications", True
        )
        developer_mode = bool(getattr(self.config.app_settings, "developer_mode", False))
        openai_key = self.config.api_keys.openai_api_key or ""
        openai_model = self.config.translation_settings.openai_model or "gpt-4o-mini"
        openai_base_url = (
            getattr(self.config.translation_settings, "openai_base_url", "") or ""
        )
        local_llm_url = (
            getattr(self.config.translation_settings, "local_llm_url", "") or ""
        )
        local_llm_model = (
            getattr(self.config.translation_settings, "local_llm_model", "")
            or "llama3.2"
        )
        local_llm_runtime = {
            key: getattr(self.config.translation_settings, key, default)
            for key, default in (
                ("local_llm_mode", "external"),
                ("local_llm_gguf_path", ""),
                ("local_llm_server_path", ""),
                ("local_llm_backend", "vulkan"),
                ("local_llm_gpu_layers", -1),
                ("local_llm_ctx_size", 4096),
                ("local_llm_server_port", 0),
            )
        }
        gemini_key = self.config.api_keys.gemini_api_key or ""
        gemini_model = self.config.translation_settings.gemini_model or "gemini-2.5-flash"
        gemini_safety = getattr(self.config.translation_settings, "gemini_safety_settings", "BLOCK_NONE") or "BLOCK_NONE"
        nvidia_key = self.config.api_keys.nvidia_api_key or ""
        deepl_key = self.config.api_keys.deepl_api_key or ""
        nvidia_model = self.get_nvidia_model()

        libretranslate_url = (
            getattr(self.config.translation_settings, "libretranslate_url", "")
            or "http://localhost:5000"
        )
        libretranslate_api_key = (
            getattr(self.config.translation_settings, "libretranslate_api_key", "") or ""
        )
        custom_endpoint_url = (
            getattr(self.config.translation_settings, "custom_endpoint_url", "") or ""
        )
        custom_endpoint_api_key = (
            getattr(self.config.translation_settings, "custom_endpoint_api_key", "")
            or ""
        )

        ai_temp = self.config.translation_settings.ai_temperature
        ai_timeo = self.config.translation_settings.ai_timeout
        ai_tokens = self.config.translation_settings.ai_max_tokens
        ai_bsize = self.config.translation_settings.ai_batch_size
        ai_retries = self.config.translation_settings.ai_retry_count
        ai_concur = self.config.translation_settings.ai_concurrency
        ai_delay = self.config.translation_settings.ai_request_delay
        ai_sys_prompt = self.config.translation_settings.ai_custom_system_prompt
        output_mode = self.config.translation_settings.output_mode
        game_settings = self.config.game_settings
        game_types = self.config.app_settings.game_type_overrides

        try:
            # 2. Reload config from disk to avoid overwriting full-version keys
            self.config.load_config()
            self.config.game_settings = game_settings
            self.config.app_settings.game_type_overrides = game_types

            # 3. Re-apply only the allowed settings
            self.config.translation_settings.max_concurrent_threads = threads
            self.config.translation_settings.request_delay = delay
            self.config.translation_settings.max_batch_size = batch_size
            self.config.translation_settings.use_multi_endpoint = multi
            self.config.translation_settings.enable_lingva_fallback = lingva
            self.config.translation_settings.allow_engine_fallback = engine_fallback
            self.config.translation_settings.aggressive_retry_translation = aggressive
            self.config.translation_settings.use_cache = cache_enabled
            self.config.app_settings.check_for_updates = chk_updates
            self.config.translation_settings.enable_rpyc_reader = rpyc
            self.config.translation_settings.scan_engine_common = scan_engine_common
            self.config.translation_settings.enable_deep_scan = deep_scan
            self.config.translation_settings.enable_parallel_batch = enable_parallel

            # Engine & AI
            self.config.translation_settings.selected_engine = selected_engine_str
            self.config.translation_settings.activate_language_on_launch = activate_lang
            self.config.app_settings.delete_rpa_after_extract = delete_rpa
            self.config.translation_settings.translate_character_names = trans_char_names
            self.config.translation_settings.ai_model_profile = ai_profile
            self.config.translation_settings.ai_batch_format = ai_bformat
            self.config.translation_settings.ai_scene_batch_size = ai_sbatch
            self.config.translation_settings.deepseek_thinking = deepseek_think
            self.config.app_settings.enable_desktop_notifications = desktop_notify
            self.config.app_settings.developer_mode = developer_mode
            self.config.api_keys.openai_api_key = openai_key
            self.config.translation_settings.openai_model = openai_model
            self.config.translation_settings.openai_base_url = openai_base_url
            self.config.translation_settings.local_llm_url = local_llm_url
            self.config.translation_settings.local_llm_model = local_llm_model
            for _key, _value in local_llm_runtime.items():
                setattr(self.config.translation_settings, _key, _value)

            # Gemini
            self.config.api_keys.gemini_api_key = gemini_key
            self.config.translation_settings.gemini_model = gemini_model
            self.config.translation_settings.gemini_safety_settings = gemini_safety

            # NVIDIA
            self.config.api_keys.nvidia_api_key = nvidia_key
            self.config.api_keys.deepl_api_key = deepl_key
            self.config.translation_settings.nvidia_model = nvidia_model

            # LibreTranslate / Custom
            self.config.translation_settings.libretranslate_url = libretranslate_url
            self.config.translation_settings.libretranslate_api_key = libretranslate_api_key
            self.config.translation_settings.custom_endpoint_url = custom_endpoint_url
            self.config.translation_settings.custom_endpoint_api_key = custom_endpoint_api_key

            # Advanced AI
            self.config.translation_settings.ai_temperature = ai_temp
            self.config.translation_settings.ai_timeout = ai_timeo
            self.config.translation_settings.ai_max_tokens = ai_tokens
            self.config.translation_settings.ai_batch_size = ai_bsize
            self.config.translation_settings.ai_retry_count = ai_retries
            self.config.translation_settings.ai_concurrency = ai_concur
            self.config.translation_settings.ai_request_delay = ai_delay
            self.config.translation_settings.ai_custom_system_prompt = ai_sys_prompt

            # Output mode
            self.config.translation_settings.output_mode = output_mode

            # 4. Save
            self.config.save_config()

            # 5. Restore runtime overrides
            self.config.translation_settings.enable_deep_extraction = False
            self.config.translation_settings.enable_unrpyc_decompile = False

            # 6. Apply to live translator instances
            if self.translation_manager:
                self.translation_manager.max_concurrent_requests = threads
                self.translation_manager.max_batch_size = batch_size
                self.translation_manager.use_cache = cache_enabled

                google_translator = self.translation_manager.translators.get(
                    TranslationEngine.GOOGLE
                )
                if google_translator:
                    google_translator.multi_q_concurrency = threads
                    google_translator.max_texts_per_slice = min(batch_size, 50)
                    google_translator._google_request_delay = delay
                    google_translator.use_multi_endpoint = multi
                    google_translator.enable_lingva_fallback = lingva
                    google_translator.aggressive_retry = aggressive

            return None
        except Exception:
            self.logger.exception("[SettingsBackend] save_settings error")
            raise
