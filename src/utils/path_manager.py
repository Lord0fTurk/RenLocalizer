import hashlib
import logging
import os
import sys
import platform
from pathlib import Path

from src.utils.new_file import new_file

logger = logging.getLogger(__name__)

def get_app_dir() -> Path:
    """Returns the physical directory of the executable or script."""
    if getattr(sys, 'frozen', False):
        if hasattr(sys, '_MEIPASS'):
            # Running as compiled PyInstaller executable
            return Path(sys.executable).parent.resolve()
    # Running as development script (run.py is 3 levels up from this file)
    return Path(__file__).resolve().parent.parent.parent

def is_appimage() -> bool:
    """Check if the application is running packaged as a Linux AppImage."""
    return 'APP_IMAGE' in os.environ or 'APPIMAGE' in os.environ

def get_system_data_dir() -> Path:
    """Determine the OS-specific standard application data directory."""
    system = platform.system()
    app_name = "RenLocalizer"
    
    if system == "Windows":
        base = os.environ.get("APPDATA")
        if not base:
             base = os.path.expanduser("~")
        return Path(base) / app_name
    elif system == "Darwin":
        return Path(os.path.expanduser(f"~/Library/Application Support/{app_name}"))
    else:
        # Linux and others (XDG Base Directory Specification)
        base = os.environ.get("XDG_DATA_HOME")
        if not base:
            base = os.path.expanduser("~/.local/share")
        return Path(base) / app_name

def get_data_path() -> Path:
    """
    Determine the active data path (Portable vs System mode).
    Returns the absolute Path where config, cache, logs, and glossary should be saved.
    """
    app_dir = get_app_dir()
    
    # 1. Force System Mode for AppImages (AppImage mounts are read-only)
    if is_appimage():
        return get_system_data_dir()
        
    # 2. Check for explicit portable marker
    if (app_dir / ".portable").exists():
        return app_dir
        
    # 3. Legacy Fallback: If config.json already exists in app_dir, 
    # and app_dir is writable, assume portable legacy mode to prevent data loss.
    if (app_dir / "config.json").exists() and os.access(app_dir, os.W_OK):
        return app_dir
        
    # 4. Default to System Data Directory for clean/first-time installations
    return get_system_data_dir()

def ensure_data_directories(data_path: Path):
    """Ensure essential data directories exist within the data path."""
    data_path.mkdir(parents=True, exist_ok=True)
    (data_path / "logs").mkdir(exist_ok=True)
    (data_path / "tm").mkdir(exist_ok=True)


import re
from typing import Optional

def normalize_project_name(name: str) -> str:
    """
    Strips version tags, duplicates, and platforms from a folder or file name 
    to produce a clean, stable project identifier.
    
    e.g. 'Lust Village v0.2.3-pc' -> 'Lust Village'
         'Game (1)' -> 'Game'
    """
    if not name:
        return ""
        
    # 1. Clean browser duplicates: e.g. "Game (1)" -> "Game"
    name = re.sub(r'\s*\(\d+\)\s*$', '', name)
    name = re.sub(r'\s*\[\d+\]\s*$', '', name)
    
    # 2. Strip version markers like v1.0, v1.0.0, 1.2, 0.4.5, 2026.04
    name = re.sub(r'(?i)\s+v?\d+(?:\.\d+)+(?:\s*-[a-zA-Z0-9]+)?\b', '', name)
    # also handle v1, v2 without dots if surrounded by spaces or dashes
    name = re.sub(r'(?i)\s+v\d+\b', '', name)
    name = re.sub(r'(?i)[-_\s]+v?\d+(?:\.\d+)+', '', name)
    
    # 3. Strip platform indicators
    name = re.sub(r'(?i)[-_\s]+(?:pc|win|mac|linux|android|windows|osx|universal|chrome|html5)\b', '', name)
    
    # 4. Strip build stage indicators
    name = re.sub(r'(?i)[-_\s]+(?:beta|alpha|preview|demo|patreon|sub|pirated|uncensored|mod|remastered)\b', '', name)
    
    # Clean up trailing spaces or dashes
    name = name.strip('-_ ')
    return name

def _safe_id_part(value: str) -> str:
    """Make a name from the game's own files safe to use as a folder name.

    ``config.save_directory`` is free text written by the game's author. A
    value such as ``..\\..\\x`` would send the cache folder outside the data
    folder. Ordinary ids (letters, digits, ``-``, ``_``) pass through unchanged,
    so existing caches keep their names.
    """
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", value)
    cleaned = re.sub(r"\.{2,}", "_", cleaned).strip(" .")
    return cleaned or "project"


def get_project_id(project_path: str, game_exe_path: Optional[str] = None) -> str:
    """
    Extracts a robust and stable project identifier for translation memory (cache).
    Tries strategies in order:
    1. options.rpy define config.save_directory or config.name
    2. clean game executable name
    3. first valid exe/py/sh file in project root
    4. normalized project folder name
    """
    if not project_path:
        return "default_project"

    # Strategy 1: Look inside game/options.rpy for config.save_directory or config.name
    options_path = os.path.join(project_path, 'game', 'options.rpy')
    if os.path.isfile(options_path):
        try:
            with open(options_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            # 1.1 Try config.save_directory
            match = re.search(r'define\s+config\.save_directory\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                val = match.group(1).strip()
                if val:
                    return f"renpy_{_safe_id_part(val)}"
            # 1.2 Try config.name
            match = re.search(r'define\s+config\.name\s*=\s*(?:_\()?["\']([^"\']+)["\']', content)
            if match:
                val = match.group(1).strip()
                if val:
                    cleaned = normalize_project_name(val)
                    if cleaned:
                        return f"renpy_{cleaned}"
        except Exception:
            pass
            
    # Strategy 2: If we have game_exe_path and it's a file, use the EXE name
    if game_exe_path and os.path.isfile(game_exe_path):
        exe_name = os.path.basename(game_exe_path)
        name_no_ext, _ = os.path.splitext(exe_name)
        if name_no_ext.lower() not in ("py", "exe", "sh", "run"):
            cleaned = normalize_project_name(name_no_ext)
            if cleaned:
                return cleaned

    # Strategy 3: Check root folder for Ren'Py executable files
    try:
        if os.path.isdir(project_path):
            files = sorted(os.listdir(project_path))
            candidates = []
            for f in files:
                f_path = os.path.join(project_path, f)
                if os.path.isfile(f_path) and f.lower().endswith(('.exe', '.sh', '.py')):
                    name_no_ext, _ = os.path.splitext(f)
                    if name_no_ext.lower() not in (
                        'opencode', 'unrpyc', 'python', 'run', 'unren',
                        'uninstall', 'setup', 'patch', 'game', 'renlocalizer', 'launcher'
                    ):
                        candidates.append(name_no_ext)
            if candidates:
                cleaned = normalize_project_name(candidates[0])
                if cleaned:
                    return cleaned
    except Exception:
        pass

    # Strategy 4: Fallback to normalized project directory basename
    norm = os.path.normpath(project_path)
    base = os.path.basename(norm)
    parts = norm.split(os.sep)
    # A macOS app's game sits in Game.app/Contents/Resources/autorun:
    # name the project after the app, not "autorun".
    if (len(parts) >= 4 and [p.lower() for p in parts[-3:]] == ['contents', 'resources', 'autorun']
            and parts[-4].lower().endswith('.app')):
        base = parts[-4][:-4]
    if base:
        cleaned = normalize_project_name(base)
        if cleaned:
            return cleaned

    return "default_project"


def unwrap_mac_app(path: str) -> str:
    """The folder that holds ``game/`` when *path* is a macOS Ren'Py app or a file in it.

    Ren'Py's mac package keeps the game in ``Game.app/Contents/Resources/autorun``
    (launcher/game/distribute.rpy). A path already inside ``autorun`` (such as a
    tl/ folder) and every other path are returned unchanged.
    """
    if not path:
        return path
    norm = os.path.normpath(path)
    current = norm
    while True:
        if os.path.basename(current).lower().endswith('.app'):
            autorun = os.path.join(current, 'Contents', 'Resources', 'autorun')
            if not os.path.isdir(os.path.join(autorun, 'game')):
                return path
            inside = os.path.normcase(norm + os.sep).startswith(os.path.normcase(autorun + os.sep))
            return path if inside else autorun
        parent = os.path.dirname(current)
        if parent == current:
            return path
        current = parent


def resolve_project_root(path: str) -> str:
    """Project root (the folder that contains ``game/``) for a folder, ``game/`` or an executable."""
    if not path:
        return ""
    path = unwrap_mac_app(path)
    candidate = path if os.path.isdir(path) else os.path.dirname(path)
    # A folder that has its own game/ is the root, whatever it is called
    if os.path.basename(os.path.normpath(candidate)).lower() == 'game' and not os.path.isdir(os.path.join(candidate, 'game')):
        return os.path.dirname(os.path.normpath(candidate))
    if not os.path.isdir(os.path.join(candidate, 'game')):
        parent = os.path.dirname(os.path.normpath(candidate))
        if os.path.isdir(os.path.join(parent, 'game')):
            return parent
    return candidate


# Programs shipped with a game (NW.js, Unity, WOLF, installers): never the game's own name.
_HELPER_PROGRAM = re.compile(
    r"(?i)^(?:nacl|nwjc|notification_helper|payload|chrome|crashpad|minidump|unitycrashhandler|unins|"
    r"(?:config|game|run|launcher|setup|patch|python|unrpyc|unren|renlocalizer|dxwebsetup|vc_?redist.*)$)")
# Folders that say nothing about the game in them; the folder above is asked instead.
_NAMELESS_FOLDERS = {"game", "files", "www", "build", "bin", "windows", "win", "win32", "win64", "x64", "x86",
                     "pc", "linux", "mac", "release", "data", "app"}


def game_name(project_path: str) -> str:
    """A name for the cache of a game that is not Ren'Py's; it stays the same for the game's next version."""
    folder = os.path.dirname(project_path) if os.path.isfile(project_path) else project_path
    folder = os.path.abspath(folder)
    try:
        programs = sorted(name for name in os.listdir(folder)
                          if name.lower().endswith((".exe", ".sh", ".x86_64"))
                          and os.path.isfile(os.path.join(folder, name)))
    except OSError:
        programs = []
    for program in programs:
        stem = os.path.splitext(program)[0]
        name = "" if _HELPER_PROGRAM.match(stem) else normalize_project_name(stem)
        if name:
            return _safe_id_part(name)
    while True:
        name = normalize_project_name(os.path.basename(folder))
        parent = os.path.dirname(folder)
        if name and name.lower() not in _NAMELESS_FOLDERS:
            return _safe_id_part(name)
        if parent == folder:
            return _safe_id_part(normalize_project_name(os.path.basename(os.path.normpath(project_path))))
        folder = parent


def game_place(project_path: str) -> str:
    """The name of this one copy of a game: two games never share it, even under the same name.

    For what must not be mixed up: the game's original files and the lines of its last run.
    """
    key = folder_key(os.path.abspath(project_path))
    return f"{game_name(project_path)}-{hashlib.sha256(key.encode('utf-8', 'surrogatepass')).hexdigest()[:10]}"


def project_folder_name(project_path: str, game_exe_path: Optional[str], game_type: str) -> str:
    """The project's folder under cache/.

    Ren'Py projects keep the place they always had; every other engine has its
    own ``@<type>`` folder, so equal names never share translations.
    """
    if game_type != "renpy":
        return os.path.join("@" + game_type, game_name(project_path))
    return get_project_id(project_path, game_exe_path).lstrip("@") or "project"


def folder_key(path: str) -> str:
    """How ``game_type_overrides`` names the folder of a selected game."""
    folder = os.path.dirname(path) if os.path.isfile(path) else path
    return os.path.normcase(os.path.normpath(folder)) if folder else ""


def run_record_file(config, project_path: str, target_language: str, game_type: str) -> str:
    """The lines of the last run, for the editor (``src/editor/run_record.py``)."""
    return os.path.join(config.data_dir, "runs", "@" + game_type, game_place(project_path), f"{target_language}.json")


def translation_cache_file(config, project_path: str, game_exe_path: Optional[str], target_language: str,
                           game_type: str = "renpy") -> str:
    """Path of the translation cache a run uses for this project and language."""
    if game_type != "renpy" or getattr(config.translation_settings, 'use_global_cache', True):
        id_path = project_path
        # TL mode points project_path at <project>/game; naming the cache
        # after "game" made every TL-mode project share one cache folder.
        if id_path and os.path.basename(os.path.normpath(id_path)).lower() == 'game':
            id_path = os.path.dirname(os.path.normpath(id_path))
        project_name = project_folder_name(id_path, game_exe_path, game_type)
        base_cache_dir = os.path.join(config.data_dir, getattr(config.translation_settings, 'cache_path', 'cache'))
        cache_dir = os.path.join(base_cache_dir, project_name, target_language)
    else:
        cache_dir = os.path.join(project_path, 'game', 'tl', target_language)
    return os.path.join(cache_dir, "translation_cache.json")


def probe_directory_writable(directory: str) -> bool:
    """True when a file can actually be created and removed in *directory*.

    os.access(W_OK) only checks the read-only attribute on Windows and ignores
    ACLs, so games under Program Files looked writable for standard users and
    the run failed much later with PermissionError (fine when run as admin).
    """
    try:
        fd, probe_path = new_file(directory, ".rl_write_probe_", "")
    except OSError as exc:
        logger.warning("Directory is not writable: %s (%s)", directory, exc)
        return False
    try:
        os.close(fd)
        os.unlink(probe_path)
    except OSError:
        pass
    return True
