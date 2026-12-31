# -*- coding: utf-8 -*-
"""One run on a Godot game."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.fonts.rtl_shaper import RtlShaper, is_rtl_language
from src.games.base import Extraction, GameSession, Line, RunContext, RunFailed, RunStopped, TranslationOutcome, WriteResult
from src.games.godot.bilingual import DEFAULT_TEMPLATE, combine
from src.games.godot.font_engine.glyph_coverage import GlyphCoverageChecker
from src.games.godot.guard import PROTECT_RE, tag_role
from src.games.godot.harvest import build_localized_files, build_optimized_translations, build_runtime_extras, build_runtime_messages, script_literals
from src.games.godot import limits
from src.games.godot.boot_errors import learned
from src.games.godot.langpack import LangPackError, build_pack, pack_code, pack_dir
from src.games.godot.patcher.overlay_patcher import OverlayPatcher
from src.games.godot.patcher.package import write_sidecar
from src.games.godot.patcher.repack_patcher import RepackPatcher
from src.games.godot.pck.layered import LayeredPCKReader
from src.games.godot.project import FULL_COPY
from src.games.godot.reading import GodotText, read_text
from src.pipeline.base import PipelineStage
from src.utils.lang_detect import detect_source_language
from src.utils.legacy_apps import old_memory
from src.utils.path_manager import probe_directory_writable, translation_cache_file

SHAPER = RtlShaper(PROTECT_RE, tag_role)


def line_id(text: str) -> str:
    """The same text has the same id in every run: the editor finds its line again."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


class GodotSession(GameSession):
    def __init__(self, ctx: RunContext) -> None:
        self.ctx, self.options, self.text = ctx, ctx.options, ctx.config.get_ui_text
        self.folder = ctx.path if ctx.path.is_dir() else ctx.path.parent
        self.cache_file = Path(translation_cache_file(ctx.config, str(ctx.path), None, ctx.target_name, "godot"))
        self.game: Optional[GodotText] = None
        self._files_read = 0
        self._limits: Dict[str, int] = {}          # text -> the most characters the game takes
        self._places: Dict[str, int] = {}          # one place of a text -> the same

    # ── Reading ─────────────────────────────────────────────────────────

    def memory(self) -> Any:
        """What the older, separate app already translated for this game."""
        return old_memory("godot", self.folder, self.ctx)

    def extract(self) -> Extraction:
        self.ctx.stage(PipelineStage.PARSING, self.text("stage_parsing"))
        if not probe_directory_writable(str(self.folder)):
            raise RunFailed(self.text("project_not_writable"))
        font = self.options.get("font_path", "")
        if font and not Path(font).is_file():
            raise RunFailed(self.text("godot_font_missing").replace("{path}", font))
        game = read_text(self.folder, self.options, self.ctx.source_lang, self.text, self.ctx.log, self._checkpoint)
        if game.schema and pack_code(self.ctx.target_lang) in game.schema.references:
            raise RunFailed(self.text("godot_pack_official").replace("{lang}", self.ctx.target_lang))
        self.game = game
        found, unread = limits.parse(self.options.get("length_limits", ""))
        for part in unread:
            self.ctx.log("warning", self.text("godot_limits_bad").replace("{part}", part))
        self._limits = limits.by_text(game, found)
        self._places = learned(self.ctx.config, self.folder)     # entry key -> limit, from the game's own log
        for text, keys in game.keys_of.items():
            here = [self._places[key] for key in keys if key in self._places]
            if here and len(here) == len(keys):
                self._limits[text] = min([*here, self._limits.get(text, here[0])])
        lines = [self._line(game, text) for text in game.texts()]
        if not lines:
            raise RunFailed(self.text("game_no_text_found"))
        return Extraction(lines=lines, known=[])

    def _checkpoint(self) -> None:
        if self.ctx.cancelled():
            raise RunStopped
        self._files_read += 1

    @staticmethod
    def _line(game: GodotText, text: str) -> Line:
        keys = game.keys_of.get(text)
        entry = game.entries[keys[0]] if keys else None
        return Line(id=line_id(text), text=text, speaker=game.speaker(text), kind=game.kind(text),
                    file=entry.source_file if entry else "external/data", line=(entry.line_number or 0) if entry else 0)

    # ── Writing ─────────────────────────────────────────────────────────

    def write(self, extraction: Extraction, outcome: TranslationOutcome) -> WriteResult:
        translations = {line.text: found for line in extraction.lines
                        if (found := outcome.translations.get(line.id)) and found != line.text}
        self._hold_long(extraction, outcome, translations)
        try:
            return self._write_pack(translations) if self.game.schema else self._write_patch(translations)
        except OSError as exc:
            raise RunFailed(self.text("game_write_failed").replace("{error}", str(exc))) from exc

    def _hold_long(self, extraction: Extraction, outcome: TranslationOutcome, translations: Dict[str, str]) -> None:
        """Keep the original of what the game would refuse, and count it as held back."""
        held = {text for text, limit in self._limits.items()
                if text in translations and not limits.fits(translations[text], limit)}
        if not held:
            return
        for text in held:
            del translations[text]
        for line in extraction.lines:
            if line.text in held:
                outcome.translations[line.id] = line.text
                outcome.rejected[line.id] = "length_limit"
                outcome.counts["guard_blocked"] = outcome.counts.get("guard_blocked", 0) + 1
        self.ctx.log("warning", self.text("godot_limits_note").replace("{count}", str(len(held))))

    def _shown(self, translations: Dict[str, str], shape: bool) -> Dict[str, str]:
        """What the game shows: with the original beside it, or in the letter forms Godot 3 cannot make itself."""
        if is_rtl_language(self.ctx.target_lang):       # mixed text directions are not worth the confusion
            return {source: SHAPER.shape(text) for source, text in translations.items()} if shape else translations
        if not self.options.get("bilingual_mode"):
            return translations
        template = self.options.get("bilingual_template") or DEFAULT_TEMPLATE
        shown = {source: combine(source, text, template) for source, text in translations.items()}
        for source, limit in self._limits.items():     # the translation alone where both do not fit
            if source in shown and not limits.fits(shown[source], limit):
                shown[source] = translations[source]
        return shown

    def _write_pack(self, translations: Dict[str, str]) -> WriteResult:
        """The game loads its own kind of language pack: add one in the same form."""
        game, language = self.game, self.ctx.target_lang
        shown = self._shown(translations, shape=False)
        try:
            build_pack(game.schema, shown, language, {text: shown[text] for text in game.keys_of if text in shown})
        except LangPackError as exc:
            raise RunFailed(str(exc)) from exc
        OverlayPatcher(self.folder).remove_patch()
        folder = pack_dir(game.schema.root, language)
        files = sorted(str(path) for path in folder.rglob("*") if path.is_file())
        return WriteResult(files_written=len(files), failed=[], output_path=str(folder), outputs=files,
                           notes=[self.text("godot_pack_note").replace("{lang}", pack_code(language))])

    def _write_patch(self, translations: Dict[str, str]) -> WriteResult:
        game, language = self.game, self.ctx.target_lang
        reader = game.reader
        godot4 = reader.engine_version[0] >= 4
        shown = self._shown(translations, shape=not godot4 and self.options.get("rtl_static_shaping", True))
        entries = list(game.entries.values())
        for text, keys in game.keys_of.items():
            for key in keys:
                if key in game.entries:
                    value = shown.get(text, "")
                    if key in self._places and not limits.fits(value, self._places[key]):
                        value = ""
                    game.entries[key].translation = value
        files = build_localized_files(reader, entries, game.json_keys, script_literals(reader, entries))
        # A full copy of the main package would lie under the game's extra packs: only the patch stays on top.
        if self.options.get("patch_strategy") == "repack" and not isinstance(reader, LayeredPCKReader):
            target = self.folder / FULL_COPY
            RepackPatcher.repack(reader.file_path, target, files, key=reader.key)
            return WriteResult(files_written=1, failed=[], output_path=str(target), outputs=[str(target)],
                               notes=[self.text("godot_copy_note").replace("{file}", FULL_COPY)])
        patcher = OverlayPatcher(self.folder, is_godot4=godot4, engine_version=reader.engine_version)
        patcher.build_overlay_patch(
            files, target_locale=language, font_bytes=self._font(), runtime_translations=build_runtime_messages(entries),
            optimized_translations=build_optimized_translations(reader, entries, language),
            extra_translations=build_runtime_extras(entries), source_locale=self._source_locale())
        write_sidecar(self.folder, language, godot4, reader.engine_version, Path(reader.file_path))
        # override.cfg is not listed: the player may change it, and the game's own settings live there.
        written: List[str] = [str(self.folder / name) for name in (
            patcher.DEFAULT_PATCH_PCK, patcher.BOOTSTRAP_SCRIPT_NAME, patcher.SIDECAR_NAME)]
        return WriteResult(files_written=len(written), failed=[], output_path=written[0], outputs=written)

    def _source_locale(self) -> str:
        """The language of the original texts: a game may switch to it by name after our start-up."""
        if self.ctx.source_lang and self.ctx.source_lang != "auto":
            return self.ctx.source_lang
        return detect_source_language(self.game.texts()) or ""

    def _font(self) -> Optional[bytes]:
        path = self.options.get("font_path", "")
        if not path:
            return None
        try:
            report = GlyphCoverageChecker.check_font_file(path, self.ctx.target_lang)
            if not report.is_fully_covered:
                self.ctx.log("warning", glyph_message(self.text, path, report.missing_chars))
        except ValueError:
            pass    # no list of letters for this language
        return Path(path).read_bytes()


def glyph_message(text, font: str, missing: List[str]) -> str:
    return text("godot_font_glyphs").replace("{font}", Path(font).name).replace("{chars}", "".join(missing[:20]))
