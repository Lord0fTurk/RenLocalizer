# -*- coding: utf-8 -*-
"""One run on a Unity game: runtime, harvest, filters; then the offline dictionary of XUnity."""
from __future__ import annotations

import hashlib
import logging
import shutil
from pathlib import Path
from typing import Any, List, Optional

from src.fonts.rtl_shaper import is_rtl_language
from src.games.base import Extraction, GameSession, Line, RunContext, RunFailed, RunStopped, TranslationOutcome, WriteResult, write_failure
from src.games.unity.display import DEFAULT_TEMPLATE, SHAPER, for_display
from src.games.unity.engine_profiler import EngineProfiler, UnityGameProfile
from src.games.unity.fonts import set_up_fonts
from src.games.unity.harvesters.anti_mod import MAX_REPORTED_NAMES, find_bepinex_removers
from src.games.unity.harvesters.data_lines import split_data_lines
from src.games.unity.harvesters.harvest_collector import CHANNELS, HarvestCollector, HarvestResult
from src.games.unity.harvesters.harvest_stats import HarvestStats
from src.games.unity.harvesters.ignore_rules import filter_ignored, parse_rules
from src.games.unity.harvesters.memory_guard import format_size
from src.games.unity.hook_layout import dictionary_path, substitutions_path
from src.games.unity.hook_manager.installer import HookInstaller, RuntimeSetupError
from src.games.unity.messages import message, reporter
from src.games.unity.parsers.auto_translator import AutoTranslatorParser
from src.games.unity.parsers.loc_table import DEFAULT_SOURCE_LANGUAGE, base_language, resolve_source_language
from src.games.unity.parsers.streaming_assets import StreamingAssetsParser
from src.games.unity.patching.translation_backup import create_backup
from src.games.unity.progress import CancelToken, OperationCancelled, emit
from src.games.unity.script_filter import filter_foreign_script
from src.pipeline.base import PipelineStage
from src.translation.proxy_manager import ProxyManager
from src.utils import downloader
from src.utils.legacy_apps import old_memory
from src.utils.lang_detect import detect_source_language
from src.utils.path_manager import probe_directory_writable, translation_cache_file

logger = logging.getLogger(__name__)

CACHE_COPY = "cache.json"       # beside a backup: the translations the run replaced


def line_id(text: str) -> str:
    """The same text has the same id in every run: the editor finds its line again."""
    return hashlib.sha1(text.encode("utf-8", errors="surrogatepass")).hexdigest()[:16]


def _names(files: List[str], limit: int = 3) -> str:
    shown = ", ".join(files[:limit])
    return f"{shown} (+{len(files) - limit})" if len(files) > limit else shown


class _Cancel(CancelToken):
    """The copied code asks a token; the answer is the run's."""

    def __init__(self, ctx: RunContext) -> None:
        super().__init__()
        self._ctx = ctx

    @property
    def is_cancelled(self) -> bool:
        return self._ctx.cancelled()

    def raise_if_cancelled(self) -> None:
        if self.is_cancelled:
            raise OperationCancelled()


class UnitySession(GameSession):
    def __init__(self, ctx: RunContext) -> None:
        self.ctx, self.options, self.text = ctx, ctx.options, ctx.config.get_ui_text
        self.cache_file = Path(translation_cache_file(ctx.config, str(ctx.path), None, ctx.target_name, "unity"))
        self.report = reporter(ctx.config, ctx.log, ctx.progress, ctx.warn)
        self._profile: Optional[UnityGameProfile] = None
        self._loose: List[Path] = []

    @property
    def profile(self) -> UnityGameProfile:
        if self._profile is None:
            try:
                self._profile = EngineProfiler.profile_game(self.ctx.path)
            except (OSError, ValueError) as exc:
                raise RunFailed(str(exc)) from exc
        return self._profile

    def _log(self, level: str, key: str, **params: Any) -> None:
        self.ctx.log(level, message(self.ctx.config, key, **params))

    def _source(self) -> str:
        return resolve_source_language(self.ctx.source_lang)

    # ── Before the run ──────────────────────────────────────────────────

    def backup(self) -> Any:
        """The present translation and its cache; None for a game without one."""
        root, language = self.profile.game_path, self.ctx.target_lang
        dictionary = dictionary_path(root, language)
        if not dictionary.is_file():
            return None
        patched = [path.with_suffix("") for path in self._streaming_backups(root) if path.with_suffix("").is_file()]
        try:
            backup = create_backup(root, language, [dictionary, substitutions_path(root, language), *patched])
            if self.cache_file.is_file():
                shutil.copyfile(self.cache_file, backup.folder / CACHE_COPY)
        except OSError as exc:
            raise RunFailed(self.text("game_write_failed").replace("{error}", str(exc))) from exc
        return backup

    def restore_backup(self, token: Any) -> None:
        """A failed run changed nothing worth keeping: the copy goes again."""
        root = self.profile.game_path
        try:
            for name, stored in token.files.items():
                if stored is not None:
                    shutil.copyfile(token.folder / stored, root / name)
            if (token.folder / CACHE_COPY).is_file():
                shutil.copyfile(token.folder / CACHE_COPY, self.cache_file)
        except OSError as exc:
            self.ctx.log("error", f"{exc}: {token.folder}")
            return
        shutil.rmtree(token.folder, ignore_errors=True)

    @staticmethod
    def _streaming_backups(root: Path) -> List[Path]:
        return sorted(path for data in root.glob("*_Data") for path in (data / "StreamingAssets").rglob("*.bak"))

    # ── Reading ─────────────────────────────────────────────────────────

    def memory(self) -> Any:
        """What the older, separate app already translated for this game."""
        return old_memory("unity", self.ctx.path if self.ctx.path.is_dir() else self.ctx.path.parent, self.ctx)

    def extract(self) -> Extraction:
        self.ctx.stage(PipelineStage.VALIDATING, self.text("stage_validating"))
        profile = self.profile
        if not probe_directory_writable(str(profile.game_path)):
            raise RunFailed(self.text("project_not_writable"))
        cancel = _Cancel(self.ctx)
        try:
            self._prepare_runtime(cancel)
            self.ctx.stage(PipelineStage.PARSING, self.text("stage_parsing"))
            harvest = self._harvest(profile, cancel)
        except OperationCancelled as exc:
            raise RunStopped from exc
        if not harvest.strings:
            raise RunFailed(self.text("game_no_text_found"))
        if self.options.get("patch_loose_files"):
            self._loose = list(harvest.streaming_files)
        return Extraction(lines=[Line(id=line_id(text), text=text, file=harvest.sources.get(text, ""))
                                 for text in harvest.strings])

    def reload(self, lines: List[Line]) -> Extraction:
        """The editor saves lines a run already found: reading a large game again takes minutes."""
        if self.options.get("patch_loose_files"):
            parser = StreamingAssetsParser(source_lang=self._source())
            self._loose = [path.with_suffix("") for path in self._streaming_backups(self.profile.game_path)
                           if parser.extract_strings(path.with_suffix(""))]
        return Extraction(lines=lines)

    def _prepare_runtime(self, cancel: CancelToken) -> None:
        """Install or repair BepInEx + XUnity when they are missing or do not fit the game."""
        profile, root = self.profile, self.profile.game_path
        removers = find_bepinex_removers(profile)
        if removers:
            emit(self.report, "pipeline.anti_mod_detected", names=", ".join(removers[:MAX_REPORTED_NAMES]))
        if not (profile.is_windows_build or profile.is_linux_build):
            self.ctx.log("warning", self.text("unity_platform_unsupported"))
            return
        arguments = (profile.is_64bit, profile.is_il2cpp, profile.metadata_version, profile.is_linux_build)
        if not HookInstaller.needs_install(root, *arguments):
            HookInstaller.apply_runtime_fixes(root, profile.unity_version, profile.is_il2cpp, self.report)
            return
        if not self.options.get("download_runtime", True):
            raise RunFailed(self.text("unity_download_off"))
        if not profile.architecture_certain:
            self.ctx.log("warning", self.text("unity_bitness_uncertain"))
        cancel.raise_if_cancelled()
        if self.ctx.use_proxy:
            proxies = ProxyManager()
            proxies.configure_from_settings(self.ctx.config.proxy_settings)
            proxies.load_configured()
            downloader.set_proxies(proxy.url for proxy in proxies.proxies)
        self.ctx.log("info", self.text("unity_downloading"))
        try:
            HookInstaller.ensure_runtime(
                root, is_64bit=profile.is_64bit, is_il2cpp=profile.is_il2cpp, target_lang=self.ctx.target_lang,
                progress_callback=self.report, unity_version=profile.unity_version, source_lang=self._source(),
                metadata_version=profile.metadata_version, linux=profile.is_linux_build,
                executable_name=profile.game_exe.name if profile.game_exe else "")
        except RuntimeSetupError as exc:
            reason = message(self.ctx.config, exc.reason_key, error=exc.detail[:200], **exc.params)
            raise RunFailed(reason) from exc
        self._profile = None        # the installed files change what the profile says
        cancel.raise_if_cancelled()

    def _collector(self, source_language: str) -> HarvestCollector:
        return HarvestCollector(
            self.report, source_language,
            skip_channels=frozenset(name for name in CHANNELS if not self.options.get(f"harvest_{name}", True)),
            memory_guard=self.options.get("harvest_memory_guard", True),
            isolated=self.options.get("harvest_isolated", True))

    def _harvest(self, profile: UnityGameProfile, cancel: CancelToken) -> HarvestResult:
        harvest = self._collector(self._source()).collect(profile, cancel)
        if harvest.strings and self.ctx.source_lang == "auto":
            harvest = self._detect_source(profile, harvest, cancel)
        self._filter(harvest)
        self._report_coverage(harvest.stats)
        return harvest

    def _detect_source(self, profile: UnityGameProfile, harvest: HarvestResult,
                       cancel: CancelToken) -> HarvestResult:
        """Also reads the language tables again when the game turns out not to be English."""
        detected = detect_source_language(harvest.strings)
        # A game with only Japanese tables gives no table text with the English default.
        locale = harvest.stats.dominant_skipped_locale()
        if locale and (detected is None or base_language(detected) == DEFAULT_SOURCE_LANGUAGE):
            detected = base_language(locale)
        if detected is None:
            emit(self.report, "pipeline.source_detect_failed")
            return harvest
        self.ctx.source_lang = detected
        self.ctx.log("info", self.text("unity_source_detected").replace("{code}", detected))
        language_dependent = bool(harvest.streaming_files) or harvest.stats.language_sensitive
        if language_dependent and base_language(detected) != DEFAULT_SOURCE_LANGUAGE:
            harvest = self._collector(detected).recollect(profile, harvest, cancel)
        return harvest

    def _filter(self, harvest: HarvestResult) -> None:
        """Other languages of the game, script data and the user's ignore list are not sent."""
        source = self.ctx.source_lang
        if source != "auto":
            result = filter_foreign_script(harvest.strings, source)
            if result.removed and result.mismatch:
                emit(self.report, "pipeline.source_script_mismatch", language=source, count=result.removed)
            elif result.removed:
                harvest.strings = result.kept
                emit(self.report, "pipeline.foreign_text_removed", count=result.removed, language=source)
        if self.options.get("harvest_split_data_lines", True):
            split = split_data_lines(harvest.strings)
            if split.lines_removed:
                for segment, line in split.origin.items():
                    harvest.sources.setdefault(segment, harvest.sources.get(line, "assets"))
                harvest.strings = split.strings
                emit(self.report, "pipeline.data_lines_split", count=split.lines_removed, words=split.segments_added)
        rules = parse_rules(str(self.options.get("ignore_rules") or "").replace(";", "\n"),
                            engine_placeholders=self.options.get("ignore_engine_placeholders", True))
        ignored = filter_ignored(harvest.strings, rules)
        if ignored.removed:
            harvest.strings = ignored.kept
            emit(self.report, "pipeline.ignored_text_removed", count=ignored.removed)

    def _report_coverage(self, stats: HarvestStats) -> None:
        """Which parts of the game could not be read completely."""
        logger.info("Harvest coverage: %s", stats.to_report())
        if stats.files_failed:
            emit(self.report, "pipeline.harvest_warn_unreadable_files", count=len(stats.files_failed),
                 names=_names(stats.files_failed))
        if stats.raw_scanned_objects:
            emit(self.report, "pipeline.harvest_warn_raw_scan", count=stats.raw_scanned_objects,
                 files=len(stats.raw_scanned_files), names=_names(stats.raw_scanned_files))
        oversized = stats.files_skipped_for_memory
        if oversized:
            emit(self.report, "pipeline.harvest_warn_oversized", count=len(oversized),
                 names=_names([f"{found.name} ({format_size(found.disk_bytes)})" for found in oversized]))
        if stats.texts_undecoded:
            emit(self.report, "pipeline.harvest_warn_undecoded", count=stats.texts_undecoded)
        if stats.encrypted_code:
            emit(self.report, "pipeline.harvest_warn_code_encrypted")

    # ── Writing ─────────────────────────────────────────────────────────

    def write(self, extraction: Extraction, outcome: TranslationOutcome) -> WriteResult:
        profile, language = self.profile, self.ctx.target_lang
        root = profile.game_path
        translations = {line.text: found for line in extraction.lines
                        if (found := outcome.translations.get(line.id)) and found != line.text}
        emit(self.report, "pipeline.deploying")
        shape = self.options.get("rtl_static_shaping", True)
        shown = for_display(
            translations, language, shape, bool(self.options.get("bilingual_mode")) and not is_rtl_language(language),
            self.options.get("bilingual_template") or DEFAULT_TEMPLATE)
        dictionary = dictionary_path(root, language)
        failed: List[str] = []
        left: List[str] = []        # not patched, but the dictionary still translates them in the game
        why = {}
        try:
            if shown and not AutoTranslatorParser().apply_translations(dictionary, shown):
                raise OSError(str(dictionary))
            terms = {term: target for term, target in (getattr(self.ctx.config, "glossary", None) or {}).items()
                     if str(target or "").strip()}
            if terms and not AutoTranslatorParser().apply_substitutions(substitutions_path(root, language), terms):
                emit(self.report, "pipeline.glossary_not_written")
            parser = StreamingAssetsParser(source_lang=self._source(), target_lang=language)
            for path in self._loose:
                try:
                    if not parser.apply_translations(path, shown):
                        left.append(path.name)
                except (OSError, ValueError) as exc:
                    logger.warning("Failed applying translations to %s: %s", path.name, exc)
                    failed.append(path.name)
                    why[path.name] = write_failure(exc)
            if failed or left:
                emit(self.report, "pipeline.loose_files_failed", count=len(failed) + len(left),
                     names=_names([*failed, *left]))
            set_up_fonts(profile, language, self._source(), shown.values(), self.options, self.ctx.config,
                         self.ctx.log, self.report)
        except OSError as exc:
            raise RunFailed(self.text("game_write_failed").replace("{error}", str(exc))) from exc
        if shape and is_rtl_language(language):
            wrapping = sum(1 for text in shown.values() if SHAPER.has_wrapping_line(text))
            if wrapping:
                emit(self.report, "pipeline.rtl_long_lines", count=wrapping)
        written = [str(dictionary)] if dictionary.is_file() else []
        return WriteResult(files_written=len(written) + len(self._loose) - len(failed) - len(left), failed=failed, why=why,
                           output_path=str(dictionary), outputs=written)
