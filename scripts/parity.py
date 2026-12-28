"""Before/after comparison of the pipeline's output, offline.

The 3.0.0 refactor moves and splits code that writes into games. This translates a
copy of a game with the pseudo engine and records a hash of every file, so two
versions of the code can be compared byte for byte.

    python scripts/parity.py copy --source <game> --dest <empty folder> [--without-rpy]
    python scripts/parity.py run --game <copy> --out <file.json> [--mode hybrid]
    python scripts/parity.py compare <old.json> <new.json>

``run`` writes into the game, so it only accepts a folder ``copy`` has marked.
Each run needs a fresh copy: a second run finds the first run's translation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = ".parity-copy"

# Pictures, sounds and videos are most of a game's size and the pipeline never reads them.
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".webm", ".mp4", ".mkv", ".avi",
         ".ogg", ".mp3", ".wav", ".opus", ".flac", ".ttf", ".otf"}
# Not part of what the game gets: reports with timestamps, caches, player data.
IGNORED_DIRS = {".diagnostics", "__pycache__", "cache", "saves"}
IGNORED_FILES = {MARKER, "run_state.json", "translation_cache.json", "log.txt"}
# .rpyc-only games: the source comments name a temporary folder with a random suffix.
# JSON files written next to a game, and what differs in them from run to run.
STAMPED_JSON = {"godotlocalizer_patch.json", "godotlocalizer_langpack.json", "mod_info.json", "manifest.json"}
STAMP_KEYS = ("created", "created_at", "updated_at", "tool_version", "mod_description")
BACKUPS = ".rpgm_backup"  # copies of the game's own files, named after the time
_TEMP_NAME = re.compile(rb"renlocalizer_unrpyc_[A-Za-z0-9_]{8}")


def snapshot(root: Path) -> dict[str, str]:
    """Relative path -> SHA-256 of every file that belongs to the translated game."""
    files = {}
    for path in sorted(Path(root).rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or path.name in IGNORED_FILES or IGNORED_DIRS & set(rel.parts[:-1]):
            continue
        files[rel.as_posix()] = hashlib.sha256(_TEMP_NAME.sub(b"renlocalizer_unrpyc", path.read_bytes())).hexdigest()
    return files


def diff(old: dict[str, str], new: dict[str, str]) -> list[str]:
    """``~`` changed, ``-`` gone, ``+`` new; ordered by path."""
    lines = []
    for name in sorted(set(old) | set(new)):
        if name not in new:
            lines.append(f"- {name}")
        elif name not in old:
            lines.append(f"+ {name}")
        elif old[name] != new[name]:
            lines.append(f"~ {name}")
    return lines


def stamps(root: Path) -> dict[str, tuple[int, int]]:
    """Relative path -> (time, size) of every file: cheap even for a game of several gigabytes."""
    return {path.relative_to(root).as_posix(): (path.stat().st_mtime_ns, path.stat().st_size)
            for path in sorted(Path(root).rglob("*")) if path.is_file() and path.name != MARKER and BACKUPS not in path.parts}


def _content(path: Path) -> bytes:
    """The bytes that count: without the date and the program version some files carry."""
    data = path.read_bytes()
    if path.name in STAMPED_JSON:
        info = json.loads(data)
        for holder in (info, info.get("properties")):
            for key in STAMP_KEYS if isinstance(holder, dict) else ():
                holder.pop(key, None)
        data = json.dumps(info, sort_keys=True).encode()
    return data


def changed_files(root: Path, before: dict[str, tuple[int, int]]) -> dict[str, str]:
    """Relative path -> SHA-256 of every file that is new or different since ``before``."""
    after = stamps(root)
    files = {name: "deleted" for name in before if name not in after}
    for name, stamp in after.items():
        if before.get(name) != stamp:
            files[name] = hashlib.sha256(_content(root / name)).hexdigest()
    return dict(sorted(files.items()))


def compare(old: dict, new: dict) -> list[str]:
    """Two records of ``run``. Those of the other engines also list the texts that were found."""
    if "texts" not in old:
        return diff(old, new)
    before, after = set(old["texts"]), set(new["texts"])
    return ([f"- text: {text!r}" for text in sorted(before - after)]
            + [f"+ text: {text!r}" for text in sorted(after - before)] + diff(old["files"], new["files"]))


def copy_game(source: Path, dest: Path, without_rpy: bool = False) -> None:
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if not source.is_dir():
        raise SystemExit(f"Not a game folder: {source}")
    if dest == source or source in dest.parents:
        raise SystemExit("The copy cannot be inside the game itself.")
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"The destination is not empty: {dest}")

    def skip(folder: str, names: list[str]) -> list[str]:
        out = []
        for name in names:
            path, suffix = Path(folder) / name, Path(name).suffix.lower()
            if path.is_dir():
                if name.lower() in ("cache", "saves", "__pycache__") or (Path(folder) == source and name == "lib"):
                    out.append(name)
            elif suffix in MEDIA:
                out.append(name)
            elif without_rpy and suffix == ".rpy" and path.with_suffix(".rpyc").exists():
                out.append(name)
        return out

    shutil.copytree(source, dest, ignore=skip, dirs_exist_ok=True)
    (dest / MARKER).write_text("Disposable copy made by scripts/parity.py\n", encoding="utf-8")


def translate(game: Path, language: str, mode: str, data_dir: Path, tl_mode: bool = False) -> None:
    """Run the whole pipeline on ``game`` with the pseudo engine and isolated settings."""
    os.environ.update(APPDATA=str(data_dir), XDG_DATA_HOME=str(data_dir),
                      RENLOCALIZER_NO_KEYRING="1", RENLOCALIZER_TARGET_LANG="tr")
    sys.path.insert(0, str(ROOT))
    from src.translation.proxy_manager import ProxyManager
    from src.games.renpy.module import RENPY
    from src.pipeline import GameRunner
    from src.translation.base import TranslationEngine
    from src.translation.manager import TranslationManager
    from src.translation.services import PseudoTranslator
    from src.utils.config import ConfigManager

    config = ConfigManager()
    if Path(config.data_dir).resolve() == ROOT:
        raise SystemExit("A config.json next to the sources would be used; remove it first.")
    settings = config.translation_settings
    settings.output_mode = mode
    settings.target_language = language
    settings.source_language = "en"
    settings.use_global_cache = False

    proxies = ProxyManager()
    manager = TranslationManager(proxies, config)
    # "expand" only adds markers; accenting would also rewrite the placeholder tokens.
    manager.add_translator(TranslationEngine.PSEUDO,
                           PseudoTranslator(mode="expand", proxy_manager=proxies, config_manager=config))
    pipeline = GameRunner(config, manager)
    results = []
    pipeline.finished.connect(results.append)
    pipeline.configure(RENPY, game, target_language=language, source_language="en", engine=TranslationEngine.PSEUDO,
                       options={"auto_unren": True, "include_rpyc": True, "include_deep_scan": True, "tl_mode": tl_mode})
    pipeline.run()
    if not results or not results[0].success:
        raise SystemExit(f"Translation failed: {results[0].message if results else 'no result'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    cp = sub.add_parser("copy", help="make a disposable copy of a game")
    cp.add_argument("--source", required=True, type=Path)
    cp.add_argument("--dest", required=True, type=Path)
    cp.add_argument("--without-rpy", action="store_true", help="leave only .rpyc where both exist")
    run = sub.add_parser("run", help="translate a copy and record its files")
    run.add_argument("--game", required=True, type=Path)
    run.add_argument("--out", required=True, type=Path)
    run.add_argument("--language", default="turkish")
    run.add_argument("--mode", default="hybrid", choices=("native", "hybrid", "strings"))
    run.add_argument("--tl", action="store_true", help="TL mode: --game is a copy whose tl/<language> is translated")
    cmp_ = sub.add_parser("compare", help="compare two recorded runs")
    cmp_.add_argument("old", type=Path)
    cmp_.add_argument("new", type=Path)

    try:
        args = parser.parse_args(argv)
        if args.command == "copy":
            copy_game(args.source, args.dest, args.without_rpy)
        elif args.command == "run":
            if not (args.game / MARKER).is_file():
                raise SystemExit(f"Refusing to write into {args.game}: it is not a copy made by 'copy'.")
            target = args.game.resolve()
            if args.tl:
                target = target / "game" / "tl" / args.language
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
                translate(target, args.language, args.mode, Path(data), args.tl)
            args.out.write_text(json.dumps(snapshot(args.game), indent=1), encoding="utf-8")
        else:
            changes = compare(json.loads(args.old.read_text(encoding="utf-8")),
                              json.loads(args.new.read_text(encoding="utf-8")))
            print("\n".join(changes) if changes else "identical")
            return 1 if changes else 0
    except SystemExit as error:
        if isinstance(error.code, str):
            print(error.code, file=sys.stderr)
            return 2
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
