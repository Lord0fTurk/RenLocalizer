# -*- coding: utf-8 -*-
"""One run on an RPG Maker or WOLF RPG Editor game."""
from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.games.base import Extraction, GameSession, Line, RunContext, RunFailed, RunStopped, TranslationOutcome, WriteResult
from src.games.rpgmaker.parsers import js_reader
from src.games.rpgmaker.originals import Originals, digest, put_back
from src.games.rpgmaker.patcher import load_manifest, resolve_mv_mz_web_root
from src.games.rpgmaker.patcher.patch_manager import PatchManager
from src.games.rpgmaker.paths import get_data_dir
from src.games.rpgmaker.workshop import Workshop
from src.pipeline.base import PipelineStage
from src.utils.legacy_apps import old_memory
from src.utils.path_manager import game_place, probe_directory_writable, translation_cache_file

_DIALOGUE = ("message_dialogue", "dialogue", "scroll_text", "choice", "speaker")
# Who is talking: the name box of an MZ "Show Text" command, or a name tag MV
# plugins read out of the line itself (\\n<Mayor>). The box's other lines follow
# as the next commands.
_NAME_BOX_RE = re.compile(r"^(.*)\.(\d+)\.parameters\.4$")
_TEXT_LINE_RE = re.compile(r"^(.*)\.(\d+)\.parameters\.0$")
_NAME_TAG_RE = re.compile(r"\\(?:name|n[cr]?)<((?:[^<>]|<[^>]*>)*)>", re.IGNORECASE)
_ACTOR_RE = re.compile(r"\\n\[(\d+)\]", re.IGNORECASE)
_MESSAGE_CODE_RE = re.compile(r"\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)?|\\\W")


def speakers_of(entries: List[Tuple[str, str, str, str]]) -> Dict[Tuple[str, str], str]:
    """(file, key) of a message line -> the name shown above it."""
    actors = {key.split(".")[0]: text for file, key, text, _tag in entries
              if Path(file).name.lower() == "actors.json" and key.endswith(".name")}

    def shown(name: str) -> str:
        name = _ACTOR_RE.sub(lambda match: actors.get(match[1], ""), name)
        return _MESSAGE_CODE_RE.sub("", name).strip()

    found: Dict[Tuple[str, str], str] = {}
    box: Tuple[str, str, int, str] | None = None      # file, command list, last command, name
    for file, key, text, tag in entries:
        tag = re.split(r" \||/", tag)[0]           # "message_dialogue/hasPicture | EV001"
        header = _NAME_BOX_RE.match(key) if tag == "name" else None
        if header:
            name = shown(text)
            box = (file, header[1], int(header[2]), name) if name else None
            continue
        line = _TEXT_LINE_RE.match(key) if tag == "message_dialogue" else None
        if not line:
            box = None
            continue
        follows = box and (file, line[1], int(line[2])) == (box[0], box[1], box[2] + 1)
        tagged = _NAME_TAG_RE.search(text)
        name = shown(tagged[1]) if tagged else box[3] if follows else ""
        if name:
            found[(file, key)] = name
        box = (file, line[1], int(line[2]), name) if name else None
    return found


def settings_of(options: Dict[str, Any], project: Path, source: str, target: str) -> Dict[str, Any]:
    """What the readers and writers call their settings."""
    blacklist = [part.strip() for part in str(options.get("regex_blacklist") or "").split(";") if part.strip()]
    return {**options, "regex_blacklist": blacklist, "project_path": str(project),
            "source_lang": source, "target_lang": target}


class RpgMakerSession(GameSession):
    def __init__(self, ctx: RunContext) -> None:
        self.ctx, self.text = ctx, ctx.config.get_ui_text
        self.project = ctx.path if ctx.path.is_dir() else ctx.path.parent
        self.cache_file = Path(translation_cache_file(ctx.config, str(ctx.path), None, ctx.target_name, "rpgmaker"))
        self.originals = Originals(ctx.config, self.project)
        self.plugins = Originals(ctx.config, self.project, "plugins")     # plugins.js from before our patch
        self._temporary: List[tempfile.TemporaryDirectory] = []
        self._shadow: Dict[str, str] = {}       # set when the run works on a copy with the originals
        self.root = self.project
        self.shop: Workshop | None = None
        self.parsed: Dict[str, Any] = {}

    def _workshop(self, root: Path) -> Workshop:
        backups = get_data_dir(self.ctx.config) / "backups" / game_place(str(self.project))
        shop = Workshop(settings_of(self.ctx.options, root, self.ctx.source_lang, self.ctx.target_lang),
                        self.ctx.cancelled, str(backups))
        shop.log_message.connect(lambda level, message: self.ctx.log(level, message))
        shop.progress_updated.connect(self.ctx.progress)
        return shop

    def _patches(self) -> bool:
        """MV and MZ games get a patch beside their files, which stay as they are."""
        return bool(self.ctx.options.get("mv_mz_patch_mode", True)) and bool(resolve_mv_mz_web_root(str(self.project)))

    # ── Reading ─────────────────────────────────────────────────────────

    def memory(self) -> Any:
        """What the older, separate app already translated for this game."""
        return old_memory("rpgmaker", self.project, self.ctx)

    def extract(self) -> Extraction:
        try:
            return self._extract()
        finally:
            js_reader.close()

    def _extract(self) -> Extraction:
        self.ctx.stage(PipelineStage.PARSING, self.text("stage_parsing"))
        if not probe_directory_writable(str(self.project)):
            raise RunFailed(self.text("project_not_writable"))
        self.root = self.project
        if self.originals.current():
            temporary = tempfile.TemporaryDirectory(prefix="rl_rpg_")
            self._temporary.append(temporary)
            self.root = Path(temporary.name) / self.project.name
            self._shadow = self.originals.copy_of_game(self.root)
        self.shop = self._workshop(self.root)
        data = self.shop._find_data_dir(str(self.root))
        if not data:
            raise RunFailed(self.text("game_no_text_found"))
        self.shop.profile()
        files = self.shop._collect_files(data)
        if not files:
            wolf = any(self.project.glob("*.wolf")) or any(self.project.glob("[Dd]ata/*.wolf"))
            raise RunFailed(self.text("game_problem_wolf_archive" if wolf else "game_no_text_found"))
        entries, self.parsed, _listed = self.shop._extract_all_text(files, progress_callback=self.ctx.progress)
        if self.ctx.cancelled():
            raise RunStopped
        names = speakers_of(entries)
        lines = [self._line(file, key, text, tag, names.get((file, key), "")) for file, key, text, tag in entries]
        if not lines:
            raise RunFailed(self.text("game_no_text_found"))
        return Extraction(lines=lines, known=[])

    def _relative(self, file: str) -> str:
        return Path(file).relative_to(self.root).as_posix()

    def _line(self, file: str, key: str, text: str, tag: str, speaker: str = "") -> Line:
        relative = self._relative(file)
        kind = "dialogue" if tag.startswith(_DIALOGUE) else "ui"
        return Line(id=f"{relative}::{key}", text=text, file=relative, kind=kind,
                    speaker=speaker, protect_speaker=not speaker)

    # ── Writing ─────────────────────────────────────────────────────────

    def write(self, extraction: Extraction, outcome: TranslationOutcome) -> WriteResult:
        results: Dict[Tuple[str, str], str] = {}
        for line in extraction.lines:
            found = outcome.translations.get(line.id)
            if found and found != line.text:
                relative, key = line.id.split("::", 1)
                results[(str(Path(self.root / relative)), key)] = found
        if not results:
            return WriteResult(files_written=0, failed=[], output_path=str(self.project))
        try:
            written = self._write(results)
            written.totals = self._totals(len(extraction.lines), results)
            return written
        except OSError as exc:
            raise RunFailed(self.text("game_write_failed").replace("{error}", str(exc))) from exc
        finally:
            js_reader.close()

    def _totals(self, total: int, results: Dict[Tuple[str, str], str]) -> Dict[str, int]:
        """What the game really got: the parsers leave out texts that may be file names."""
        refused = [(file, key) for file, key in results if file in self.parsed and key in self.parsed[file][0].refused_paths]
        if refused:
            texts = [text for file, key in refused[:5] for path, text, _tag in self.parsed[file][1] if path == key]
            self.ctx.log("warning", self.text("rpgm_lines_left")
                         .replace("{count}", str(len(refused))).replace("{examples}", ", ".join(texts)))
        done = len(results) - len(refused)
        return {"total": total, "translated": done, "same_as_source": total - done, "empty": 0}

    def _write(self, results: Dict[Tuple[str, str], str]) -> WriteResult:
        shop, language = self.shop, self.ctx.target_lang
        # Stop ends the translating; what is translated by then is still written, and written whole.
        shop.cancelled = lambda: False
        self._font()
        touched = {file for file, _key in results}
        plugins = self._plugins_before()
        failed = shop._save_translations(self.parsed, results)
        if plugins and digest(plugins[0]) != digest(plugins[1]):
            self.plugins.record([plugins], language)
        if self._shadow:
            changed = put_back(self.root, self.root, self.project, self._shadow, shop.backup_manager)
        else:
            changed = []
            for original, backup, _time in list(shop.backup_manager.backup_log):
                game_file = Path(original).resolve()
                if game_file.is_file() and digest(game_file) != digest(Path(backup)):
                    changed.append((self.project / game_file.relative_to(self.project.resolve()), Path(backup)))
        patched = self._patches() and not self._shadow
        if not patched:
            self.originals.record(changed, language)
        written = sorted(str(self.project / Path(file).relative_to(self.root)) for file in touched if file not in failed)
        output, outputs = str(self.project), written
        if patched:
            web = Path(resolve_mv_mz_web_root(str(self.project)))
            manifest = web / "rpgmlocalizer_patch" / "manifest.json"
            if load_manifest(str(web)) is not None:
                output, outputs = str(manifest.parent), [str(manifest)]
        return WriteResult(files_written=len(written), failed=[Path(file).name for file in failed],
                           output_path=output, outputs=outputs)

    def _plugins_before(self) -> Tuple[Path, Path] | None:
        """(plugins.js, a copy of it) when a patch is about to add its entry, so removal can undo that exactly."""
        if not self._patches():
            return None
        manager = PatchManager(resolve_mv_mz_web_root(str(self.project)))
        present = Path(manager.plugin_js_path)
        if not present.is_file():
            return None
        ours = any(game_file == present for game_file, _original in self.plugins.current())
        if not ours and manager.plugins_js_without_patch() is not None:
            return None     # it already holds our entry and we do not know how it looked before
        temporary = tempfile.TemporaryDirectory(prefix="rl_rpg_")
        self._temporary.append(temporary)
        copy = Path(temporary.name) / present.name
        shutil.copy2(present, copy)
        return present, copy

    def _font(self) -> None:
        path = str(self.ctx.options.get("font_path") or "")
        if not path:
            return
        if not Path(path).is_file():
            raise RunFailed(self.text("rpgm_font_missing").replace("{path}", path))
        web = self.shop._resolve_patch_web_root(str(self.project))
        if web:
            self.shop._stage_patch_font(path)
        else:
            self.shop._install_project_font(path, str(self.project))

    def __del__(self) -> None:
        for temporary in self._temporary:
            try:
                temporary.cleanup()
            except OSError:
                shutil.rmtree(temporary.name, ignore_errors=True)
