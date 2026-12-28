# -*- coding: utf-8 -*-
"""What GodotLocalizer, UnityLocalizer and RPGMLocalizer left on this computer.

Their folders are read and never written: settings and API keys are copied
once, when the user says so, and their translation caches are looked into
where they are, so a game translated there is not sent to an engine again.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.pipeline.constants import RENPY_TO_API_LANG
from src.translation.manager import _CORRUPT_OR_PROTECTED_CACHE_RE
from src.utils.path_manager import normalize_project_name
from src.utils.secret_store import SecretStore

logger = logging.getLogger(__name__)

BASE_ENV = "RENLOCALIZER_OLD_APPS_DIR"     # where to look instead of the user's data folders (tests)
APPS = {"godot": "GodotLocalizer", "unity": "UnityLocalizer", "rpgmaker": "RPGMLocalizer"}
_ENGINES = ("google", "openai", "gemini", "deepseek", "local_llm", "deepl", "libretranslate", "openrouter", "nvidia",
            "bing")

# old setting -> (section of ours, field)
_KEYS = {
    "openai_key": ("api_keys", "openai_api_key"), "openai_api_key": ("api_keys", "openai_api_key"),
    "gemini_key": ("api_keys", "gemini_api_key"), "gemini_api_key": ("api_keys", "gemini_api_key"),
    "deepl_key": ("api_keys", "deepl_api_key"), "deepl_api_key": ("api_keys", "deepl_api_key"),
    "nvidia_key": ("api_keys", "nvidia_api_key"), "nvidia_api_key": ("api_keys", "nvidia_api_key"),
    "libretranslate_key": ("translation_settings", "libretranslate_api_key"),
    "libretranslate_api_key": ("translation_settings", "libretranslate_api_key"),
}
# These two share the OpenAI field here: taken only when that engine is the chosen one.
_SHARED_KEYS = {"deepseek": ("deepseek_key", "deepseek_api_key"), "openrouter": ("openrouter_key", "openrouter_api_key")}


@dataclass(frozen=True)
class OldApp:
    kind: str           # the game type it translated
    name: str
    folder: Path
    settings: Path


def data_folder(kind: str) -> Path:
    name = APPS[kind]
    base = os.environ.get(BASE_ENV)
    if not base:
        if platform.system() == "Windows":
            base = os.environ.get("APPDATA") or str(Path.home())
        elif platform.system() == "Darwin":
            base = str(Path.home() / "Library" / "Application Support")
        else:
            base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / name


def find_old_apps() -> List[OldApp]:
    """The older apps that left settings here."""
    found = []
    for kind, name in APPS.items():
        folder = data_folder(kind)
        for file in ("config.json", "settings.json"):
            if (folder / file).is_file():
                found.append(OldApp(kind, name, folder, folder / file))
                break
    return found


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        logger.warning("%s could not be read: %s", path, exc)
        return {}
    return data if isinstance(data, dict) else {}


def _old_vault(app: OldApp, backend: Any) -> Optional[SecretStore]:
    if backend is not None:
        return SecretStore(backend=backend, service=app.name)
    store = SecretStore(service=app.name)
    return store if store.available else None


def preview(app: OldApp, old_vault: Any = None) -> List[str]:
    """What *app* has to offer, by kind: keys, engine, languages, options."""
    old = _read_json(app.settings)
    vault = _old_vault(app, old_vault)
    names = [*_KEYS, *(name for group in _SHARED_KEYS.values() for name in group)]
    found = []
    if any(old.get(name) or (vault is not None and vault.get(name)) for name in names):
        found.append("keys")
    if str(old.get("engine") or "").lower() in _ENGINES:
        found.append("engine")
    if old.get("target_lang") or old.get("source_lang"):
        found.append("languages")
    from src.games.registry import load_module

    if any(old.get(option.id) not in (None, "") for option in load_module(app.kind).options()):
        found.append("options")
    return found


def import_settings(app: OldApp, config: Any, old_vault: Any = None) -> List[str]:
    """Copy what *app* knows and this app does not have yet; returns the names taken, never a value."""
    old = _read_json(app.settings)
    if not old:
        return []
    vault = _old_vault(app, old_vault)

    def secret(name: str) -> str:
        value = str(old.get(name) or "")
        return value or (vault.get(name) or "" if vault is not None else "")

    taken: List[str] = []
    for name, (section, field) in _KEYS.items():
        target = getattr(config, section)
        value = secret(name).strip()
        if value and not getattr(target, field, ""):
            setattr(target, field, value)
            taken.append(field)

    settings = config.translation_settings
    engine = str(old.get("engine") or "").lower()
    if engine in _ENGINES:
        settings.selected_engine = engine
        taken.append("engine")
    for name in _SHARED_KEYS.get(engine, ()):
        value = secret(name).strip()
        if value and not config.api_keys.openai_api_key:
            config.api_keys.openai_api_key = value
            taken.append("openai_api_key")

    target = str(old.get("target_lang") or "").strip()
    language = next((name for name, code in RENPY_TO_API_LANG.items() if code.lower() == target.lower()), "")
    if language:
        settings.target_language = language
        taken.append("target_language")
    source = str(old.get("source_lang") or "").strip()
    if source:
        settings.source_language = source
        taken.append("source_language")
    if app.kind == "unity" and hasattr(settings, "allow_engine_fallback"):
        settings.allow_engine_fallback = False      # that app said the text goes to the chosen service only
        taken.append("allow_engine_fallback")

    taken += _import_options(app, config, old, secret)
    config.save_config()
    return taken


def _import_options(app: OldApp, config: Any, old: Dict[str, Any], secret) -> List[str]:
    """The engine's own options, which kept their names."""
    from src.games.registry import load_module

    module = load_module(app.kind)
    present = config.game_options(app.kind)
    taken = []
    for option in module.options():
        if option.id in present:
            continue
        value = secret("pck_encryption_key") if option.id == "pck_key" else old.get(option.id)
        if isinstance(value, list):
            value = ";".join(str(item) for item in value)
        if value in (None, "") or option.clean(value) != value:
            continue
        module.set_option(config, option, value)
        taken.append(option.id)
    return taken


# ── Translation caches ──────────────────────────────────────────────────


def _rpgm_titles(game: Path) -> List[str]:
    """The names RPGMLocalizer may have filed this game under, in its order of preference."""
    names = []
    for package in (game / "package.json", game / "www" / "package.json"):
        if package.is_file():
            data = _read_json(package)
            window = data.get("window")
            names += [(window or {}).get("title") if isinstance(window, dict) else None, data.get("name")]
    for system in (game / "data" / "System.json", game / "www" / "data" / "System.json"):
        if system.is_file():
            names.append(_read_json(system).get("gameTitle"))
    try:
        ini = (game / "Game.ini").read_text(encoding="utf-8", errors="ignore")
        found = re.search(r"(?im)^\s*Title\s*=\s*(.+)$", ini)
        names.append(found.group(1) if found else None)
    except OSError:
        pass
    names.append(game.name)
    cleaned = [normalize_project_name(name.strip()) for name in names if isinstance(name, str) and name.strip()]
    return [re.sub(r'[\\/*?:"<>|]', "_", name) for name in dict.fromkeys(cleaned) if name]


class LegacyCache:
    """Read-only look-up in one older app's translations."""

    def __init__(self, kind: str, project: Path, lang: str) -> None:
        self.kind, self.lang = kind, lang
        folder = data_folder(kind)
        self._database: Optional[sqlite3.Connection] = None
        self._entries: Dict[str, Any] = {}
        if kind == "rpgmaker":
            self._load_json(folder / "cache", Path(project))
        else:
            self._open_database(folder / "cache" / "translations.db")

    def _open_database(self, path: Path) -> None:
        if not path.is_file():
            return
        try:
            self._database = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=1,
                                             check_same_thread=False)
            self._database.execute("SELECT cache_key, translated_text FROM translations LIMIT 1")
        except sqlite3.Error as exc:
            logger.warning("%s is not used: %s", path, exc)
            self.close()

    def _load_json(self, cache: Path, project: Path) -> None:
        for name in _rpgm_titles(project):
            file = cache / name / self.lang / "translation_cache.json"
            if file.is_file():
                self._entries = _read_json(file)
                return

    @property
    def available(self) -> bool:
        return self._database is not None or bool(self._entries)

    def get(self, text: str, source: str, target: str, engine: str) -> Optional[str]:
        """The old translation; the named engine's first, then any other's: it is the user's own."""
        sources = list(dict.fromkeys([source, "auto"]))
        if self.kind == "rpgmaker":
            for code in sources:
                key = hashlib.sha256(f"{code}:{target}:{text}".encode("utf-8", "surrogatepass")).hexdigest()[:32]
                entry = self._entries.get(key)
                if isinstance(entry, dict) and isinstance(entry.get("translation"), str):
                    return entry["translation"]
            return None
        if self._database is None:
            return None
        keys = [hashlib.sha256(f"{text}::{code}::{target}::{name}".encode("utf-8", "surrogatepass")).hexdigest()
                for name in dict.fromkeys([engine, *_ENGINES]) for code in sources]
        marks = ",".join("?" * len(keys))
        try:
            rows = dict(self._database.execute(
                f"SELECT cache_key, translated_text FROM translations WHERE cache_key IN ({marks})", keys))
        except sqlite3.Error as exc:
            logger.warning("Old cache read failed: %s", exc)
            return None
        return next((str(rows[key]) for key in keys if rows.get(key)), None)

    def close(self) -> None:
        if self._database is not None:
            self._database.close()
            self._database = None

    def memory(self, source: str, engine: str, guard: Any) -> "LegacyMemory":
        return LegacyMemory(self, source, engine, guard)


class LegacyMemory:
    """The cache as the translation memory of a run."""

    last_resort = True      # what was translated or corrected here since then wins

    def __init__(self, cache: LegacyCache, source: str, engine: str, guard: Any) -> None:
        self.cache, self.source, self.engine, self.guard = cache, source, engine, guard
        self._hits = self._misses = 0

    def get_exact(self, text: str) -> Optional[str]:
        found = self.cache.get(text, self.source, self.cache.lang, self.engine)
        if (found is None or not found.strip() or _CORRUPT_OR_PROTECTED_CACHE_RE.search(found)
                or self.guard.problem(text, found) is not None):
            self._misses += 1
            return None
        self._hits += 1
        return found

    @property
    def stats(self) -> Dict[str, Any]:
        total = self._hits + self._misses
        return {"hits": self._hits, "misses": self._misses,
                "hit_rate": round(100 * self._hits / total, 1) if total else 0.0}

    @property
    def loaded_source_names(self) -> List[str]:
        return [APPS[self.cache.kind]]


def old_memory(kind: str, project: Path, ctx: Any) -> Optional[LegacyMemory]:
    """``GameSession.memory()`` of the three engines: the older app's cache, when there is one."""
    cache = LegacyCache(kind, project, ctx.target_lang)
    if not cache.available:
        return None
    engine = getattr(ctx.engine, "value", ctx.engine) or "google"
    return cache.memory(ctx.source_lang, str(engine), ctx.guard)
