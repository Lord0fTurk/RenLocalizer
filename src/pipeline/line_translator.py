# -*- coding: utf-8 -*-
"""Translates the lines of any game.

Everything between "these are the texts" and "these are their translations":
external memory, cache, name protection, glossary, batching, retries, the
safety check of each result and the checkpoints. What differs per game comes in
through the context's guard and the two callables ``keep_line`` and
``protected_names``.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from src.games.base import Line, RunContext, TranslationOutcome
from src.games.guard import SplitPlan
from src.glossary.glossary_manager import COMMON_ENGLISH_STOPWORDS, GlossaryManager
from src.pipeline.diagnostics import RunDiagnostics
from src.pipeline.translating import (
    emit_batch_size_cap_notice_if_needed,
    execute_single_request_with_retry_mode,
    get_effective_translation_batch_size,
    get_guard_reason_text,
    get_requested_translation_batch_size,
    has_east_asian_letters,
    leftover_source_script,
    proper_names,
    retry_unchanged_candidate,
    sanitize_translation_for_output,
    should_retry_unchanged,
    should_retry_unchanged_core_ui,
)
from src.translation import GoogleTranslator, TranslationEngine, TranslationManager, TranslationRequest
from src.translation.ai_translator import profile_prefers_single_segment
from src.translation.exceptions import EngineUnavailableError
from src.translation.factory import build_translator, engine_enum
from src.utils.engine_registry import engine_spec, is_llm_engine, normalize_engine_id

logger = logging.getLogger(__name__)

# py3langid speaks bare ISO 639-1; the translation APIs want these spellings.
_OFFLINE_LANG_TO_API = {"zh": "zh-CN"}

# Persist the translation cache after this many newly translated lines.
CACHE_CHECKPOINT_INTERVAL = 100

# A name is short; a longer answer for one is an explanation, not a name.
NAME_ANSWER_LIMIT = 40
NAME_LIMIT = 300
_KANA_RE = re.compile("[\u3041-\u3096\u30a1-\u30fa]")
_HAN_START_RE = re.compile("[\u3400-\u4dbf\u4e00-\u9fff]")


def engine_label(engine: Any, settings: Any) -> str:
    """The name the user picked: DeepSeek and OpenRouter run as the OpenAI engine."""
    selected = engine_spec(getattr(settings, "selected_engine", ""))
    if selected is None or engine_enum(selected.id) != engine:
        selected = engine_spec(engine)
    return selected.label if selected else str(getattr(engine, "value", engine))


@dataclass
class _Sent:
    """Where a line's answers are in the batch."""

    line: Line
    start: int
    plan: Optional[SplitPlan] = None


@dataclass
class _Answer:
    line: Line
    text: Optional[str]                         # None: failed
    error: str = ""
    request: Optional[TranslationRequest] = None


class LineTranslator:
    def __init__(
        self,
        manager: TranslationManager,
        ctx: RunContext,
        cache_file: Path | str,
        *,
        keep_line: Callable[[Line], bool] = lambda line: True,
        protected_names: Callable[[List[Line]], Set[str]] = lambda lines: set(),
        memory: Any = None,                             # external TM: get_exact(text)
        context: Sequence[Line] = (),                   # the whole game, when only some lines are sent (editor)
    ) -> None:
        self.manager = manager
        self.ctx = ctx
        self.config = ctx.config
        self.settings = ctx.config.translation_settings
        self.guard = ctx.guard
        self.cache_file = str(cache_file)
        self.keep_line = keep_line
        self.protected_names = protected_names
        self.memory = memory
        self.context = context
        diagnostics = ctx.diagnostics or RunDiagnostics()
        self.report, self.record_event = diagnostics.report, diagnostics.record
        self.out = TranslationOutcome()
        self.source_lang = ctx.source_lang
        # The user's terms, plus this run's names. A copy: the names must not
        # leak into the saved glossary or the next game.
        self.glossary: Dict[str, str] = dict(getattr(ctx.config, "glossary", None) or {})
        self._whole_names: Set[str] = set()     # terms that never match inside a longer word
        self._llm = is_llm_engine(ctx.engine)
        self._memory_hits = 0
        self._stopped = False
        self._failures: List[str] = []
        self._unchanged_samples: List[str] = []
        self._loop: Any = None

    # ── Entry point ─────────────────────────────────────────────────────

    def translate(self, lines: List[Line]) -> TranslationOutcome:
        out = self.out
        self._note("set_provenance", engine=getattr(self.ctx.engine, "value", str(self.ctx.engine)), model=self._model_name())
        kept = [line for line in lines if self.keep_line(line)]
        skipped = len(lines) - len(kept)
        if skipped:
            self.ctx.log("debug", self.config.get_log_text("placeholder_excluded", count=skipped))
        # The completion report is built from these numbers instead of
        # assuming that a finished run translated everything.
        out.counts = {
            "requested": len(lines), "filtered_technical": skipped, "sent": len(kept),
            "cache_hits": 0, "engine_failed": 0, "guard_blocked": 0, "unchanged_by_engine": 0,
            "not_reached": 0, "stopped": False,
        }
        self._connect_engines()
        if not kept:
            return out

        batch_size = self._batch_size()
        self._open_cache()
        self.ctx.log("info", self.config.get_log_text(
            "translation_lang_api", lang=self.ctx.target_name or self.ctx.target_lang, api=self.ctx.target_lang))

        # One event loop for detection and all requests.
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        try:
            self._detect_source_language(kept)
            self._ensure_engine()
            self._probe_engine()
            # A few lines do not show which names the game has; the editor passes them all.
            self._protect_names(list(self.context) or kept)
            self._pin_names(list(self.context) or kept, kept)
            pending = self._resolve_without_engine(kept)
            self._translate_pending(pending, len(kept), batch_size)
            self._log_summary()
        finally:
            self._close()
        return out

    # ── Preparation ─────────────────────────────────────────────────────

    def _cancelled(self) -> bool:
        return self._stopped or self.ctx.cancelled()

    def _connect_engines(self) -> None:
        self.manager.should_stop_callback = self._cancelled
        for translator in self.manager.translators.values():
            if hasattr(translator, "status_callback"):
                translator.status_callback = self.ctx.log
            if hasattr(translator, "should_stop_callback"):
                translator.should_stop_callback = self._cancelled

    def _model_name(self) -> str:
        model = getattr(self.manager.translators.get(self.ctx.engine), "_model", "") or ""
        if model:
            return str(model)
        ts = self.settings
        if self.ctx.engine == TranslationEngine.GEMINI:
            return str(getattr(ts, "gemini_model", "") or "")
        if self.ctx.engine == TranslationEngine.LOCAL_LLM:
            gguf = str(getattr(ts, "local_llm_gguf_path", "") or "").strip()
            if str(getattr(ts, "local_llm_mode", "external") or "").strip().lower() == "builtin" and gguf:
                return Path(gguf).stem
            return str(getattr(ts, "local_llm_model", "") or "")
        return str(getattr(ts, "openai_model", "") or "") if self._llm else ""

    def _batch_size(self) -> int:
        engine, log = self.ctx.engine, self.ctx.log
        requested = get_requested_translation_batch_size(engine, self.config)
        size = get_effective_translation_batch_size(engine, self.config)
        if not self._llm:
            emit_batch_size_cap_notice_if_needed(requested, size, engine, self.config, log)
            return size
        batch_format = str(getattr(self.settings, "ai_batch_format", "scene") or "").strip().lower()
        if batch_format == "single" or profile_prefers_single_segment(self.config, engine=engine):
            log("info", self.config.get_log_text(
                "log_ai_single_segment_mode",
                "Single-segment mode: each line is sent as its own request (no batching, no neighbouring-line context).",
            ))
            return size
        log("debug", f"AI engine detected, {size} lines per step "
                     f"(ai_concurrency={getattr(self.settings, 'ai_concurrency', 1)})")
        if requested > 1000:
            log("info", self.config.get_log_text(
                "log_ai_batch_large_notice",
                "Large AI batch size in use ({batch}). This may increase token usage, latency, or API failure risk.",
                batch=requested,
            ))
        return size

    def _open_cache(self) -> None:
        folder = os.path.dirname(self.cache_file)
        if getattr(self.settings, "use_global_cache", True):
            self.ctx.log("info", f"Using global data cache: [{os.path.basename(os.path.dirname(folder))}]")
        else:
            self.ctx.log("info", "Using local project-specific cache.")
        os.makedirs(folder, exist_ok=True)
        if self.ctx.from_scratch:
            self.manager.clear_cache()
            self.ctx.log("info", self.config.get_log_text(
                "log_from_scratch_bypass",
                "From-scratch mode: bypassing existing translations, cache, and External TM.",
            ))
        else:
            self.manager.load_cache(self.cache_file)

    def _detect_source_language(self, lines: List[Line]) -> None:
        if self.source_lang.lower() != "auto":
            return
        log = self.ctx.log
        log("info", self.config.get_log_text("smart_detect_starting"))
        samples = [line.text for line in lines if len((line.text or "").strip()) > 3]
        detected = None
        # Offline first, only above its confidence threshold: a wrong source
        # language spoils the whole run.
        try:
            from src.utils.lang_detect import detect_source_language
            offline = detect_source_language(samples)
            if offline:
                detected = _OFFLINE_LANG_TO_API.get(offline, offline)
        except Exception as exc:
            logger.debug("py3langid offline detection error: %s", exc)
        # Only with Google selected: other engines' users did not choose to send text there.
        if not detected and self.ctx.engine == TranslationEngine.GOOGLE:
            try:
                google = GoogleTranslator(
                    config_manager=self.config, proxy_manager=getattr(self.manager, "proxy_manager", None))
                detected = self._run(google.detect_language(samples, target_lang=self.ctx.target_lang))
                self._run(google.close_session())
            except Exception as exc:
                logger.warning("Smart online language detection failed: %s", exc)
        if detected and detected.lower() == self.ctx.target_lang.lower():
            logger.warning("Smart language detection matched target language (%s); falling back to 'auto'", detected)
            detected = None
        if detected:
            self.source_lang = detected
            log("info", self.config.get_log_text("smart_detect_success", detected_lang=detected.upper()))
        else:
            self.source_lang = "auto"
            log("warning", self.config.get_log_text("smart_detect_fallback"))

    def _ensure_engine(self) -> None:
        """Callers normally register the translator; build it with the same factory when they did not."""
        engine = self.ctx.engine
        if engine in self.manager.translators:
            return
        engine_id = normalize_engine_id(getattr(self.settings, "selected_engine", ""))
        if engine_enum(engine_id) != engine:
            engine_id = engine.value
        built = build_translator(
            engine_id, self.config, getattr(self.manager, "proxy_manager", None),
            google=self.manager.translators.get(TranslationEngine.GOOGLE),
            status_callback=self.ctx.log,
        )
        if built is not None:
            self.manager.add_translator(engine, built)

    def _probe_engine(self) -> None:
        """Fail fast instead of quietly translating everything with the Google
        fallback when the selected AI server is down or the key is wrong."""
        translator = self.manager.translators.get(self.ctx.engine)
        if translator is None or not hasattr(translator, "probe_endpoint"):
            return
        reason = None
        try:
            reason = self._run(translator.probe_endpoint())
        except Exception as exc:
            logger.debug("Engine probe failed unexpectedly: %s", exc)
        if not reason:
            return
        message = self.config.get_log_text(
            "log_engine_unreachable",
            "The {engine} engine is not usable: {reason}. Nothing was translated — "
            "check the URL/API key, or start Ollama / LM Studio / the built-in server first.",
            engine=engine_label(self.ctx.engine, self.settings), reason=reason,
        )
        self.ctx.log("error", message)
        raise EngineUnavailableError(message)

    def _protect_names(self, lines: List[Line]) -> None:
        if not getattr(self.settings, "auto_protect_character_names", True):
            return
        # A term without a translation protects nothing, so it must not keep
        # the name from being protected here.
        known = {term.lower() for term, target in self.glossary.items() if (target or "").strip()}
        candidates = {(line.speaker or "").strip() for line in lines if line.protect_speaker}
        candidates |= set(self.protected_names(lines))
        # Speakers the game translates itself are kept only when the text shows they are names.
        translatable = {(line.speaker or "").strip() for line in lines if not line.protect_speaker}
        if translatable:
            candidates |= proper_names(translatable, "\n".join(line.text for line in lines))
        names = {
            name for name in candidates
            if len(name) >= 3 and name[0] not in "[{$" and name[0].isupper()
            and name.lower() not in known and name.lower() not in COMMON_ENGLISH_STOPWORDS
        }
        if names:
            self.glossary.update({name: name for name in sorted(names)})
            self.ctx.log("info", f"[AutoProtect] {len(names)} character name(s) protected: {', '.join(sorted(names)[:10])}")

    def _pin_names(self, lines: List[Line], sent: List[Line]) -> None:
        """A Japanese, Chinese or Korean name is translated once, and every line uses that form."""
        if not getattr(self.settings, "auto_protect_character_names", True):
            return
        known = {term.lower() for term, target in self.glossary.items() if (target or "").strip()}
        candidates = {(line.speaker or "").strip() for line in lines} | set(self.protected_names(lines))
        names = sorted(
            name for name in candidates
            if 2 <= len(name) <= 20 and has_east_asian_letters(name) and name.lower() not in known
            and (not self.context or any(name in line.text for line in sent))
        )[:NAME_LIMIT]
        if not names or self._cancelled():
            return
        requests = [self._request(Line(id=f"name:{name}", text=name), name) for name in names]
        # The editor leaves the cache out to get new translations, but a name
        # keeps the form the run gave it.
        with self.manager.with_cache():
            if self.context:
                self.manager.load_cache(self.cache_file)
            found = {name: self.manager.get_cached_translation(
                name, self.source_lang, self.ctx.target_lang, self.ctx.engine) for name in names}
            asked = [name for name in names if found[name] is None]
            answers = self._run(self.manager.translate_batch(
                [request for request, name in zip(requests, names) if found[name] is None])) if asked else []
            found.update(zip(asked, answers))
        pinned: Dict[str, str] = {}
        for name, result in found.items():
            if not (result and result.success):
                continue
            answer = (result.translated_text or "").strip().rstrip(".。!！")
            if (answer and answer != name and "\n" not in answer and len(answer) <= NAME_ANSWER_LIMIT
                    and not self.guard.problem(name, answer)
                    and not leftover_source_script(name, answer, self.ctx.target_lang)):
                pinned[name] = answer
        if pinned:
            self.glossary.update(pinned)
            # Chinese has neither spaces nor another script between words, so
            # nothing there shows where a word written in Han letters begins.
            japanese = any(_KANA_RE.search(line.text or "") for line in lines)
            self._whole_names = {name for name in pinned if japanese or not _HAN_START_RE.match(name)}
            shown = ", ".join(f"{name} = {answer}" for name, answer in list(pinned.items())[:10])
            self.ctx.log("info", f"[Names] {len(pinned)} name(s) translated once for all lines: {shown}")

    # ── Lines that need no engine ───────────────────────────────────────

    def _resolve_without_engine(self, lines: List[Line]) -> List[Line]:
        out, total = self.out, len(lines)
        retry_unchanged = bool(getattr(self.settings, "aggressive_retry_translation", False))
        pending: List[Line] = []
        hits = 0
        # A memory the user attached goes before our cache; an older app's cache only fills the gaps.
        first = self.memory if not getattr(self.memory, "last_resort", False) else None
        last = self.memory if first is None else None
        for line in lines:
            remembered = first.get_exact(line.text) if first is not None else None
            if remembered is not None:
                self._memory_hits += 1
                self._accept(line, remembered)
                continue
            if line.text in out.by_text:  # repeated text
                hits += 1
                self._accept(line, out.by_text[line.text])
                continue
            cached = None if self.ctx.from_scratch else self.manager.get_cached_translation(
                line.text, self.source_lang, self.ctx.target_lang, self.ctx.engine)
            if (cached and cached.success and cached.translated_text
                    and not (retry_unchanged and cached.translated_text.strip() == line.text.strip())):
                text = self.guard.normalize(line.text, self._apply_glossary(cached.translated_text, line.text))
                text, reason = self._check(line.text, text, line.file, line.id)
                if reason is None:
                    hits += 1
                    self.manager.cache_hits += 1
                    self._accept(line, text)
                    continue
            remembered = last.get_exact(line.text) if last is not None else None
            if remembered is not None:
                self._memory_hits += 1
                self._accept(line, remembered)
                continue
            pending.append(line)

        out.counts["cache_hits"] = hits
        if hits:
            self.ctx.log("info", self.config.get_log_text(
                "log_cache_fast_path_hits", "[Cache] {hits}/{total} lines resolved instantly from cache.",
                hits=hits, total=total))
        if not pending:
            self.ctx.log("success", self.config.get_log_text(
                "log_cache_fast_path_all", "All {total} lines resolved from cache; translation engine skipped.",
                total=total))
            self.ctx.progress(total, total, self.config.get_log_text("progress_cache_all", "Resolved from cache"))
        return pending

    def _accept(self, line: Line, text: str) -> None:
        self.out.translations[line.id] = text
        self.out.by_text.setdefault(line.text, text)
        if text != line.text:
            self._note("mark_translated", line.file, line.id, text, original_text=line.text)
        else:
            self._note("mark_unchanged", line.file, line.id, original_text=line.text)

    # ── Lines for the engine ────────────────────────────────────────────

    def _translate_pending(self, pending: List[Line], total: int, batch_size: int) -> None:
        out, count = self.out, len(pending)
        resolved = total - count
        # Progress starts at the cached lines, so checkpoints follow the difference.
        checkpoint, reached = resolved, 0
        for start in range(0, count, batch_size):
            if self._cancelled():
                break
            batch = pending[start:start + batch_size]
            reached = min(start + batch_size, count)
            current = resolved + reached
            self.ctx.progress(current, total, batch[0].text[:50])

            sent, requests = self._build_requests(batch)
            self.manager.set_proxy_enabled(self.ctx.use_proxy)
            self.manager.ai_request_delay = getattr(self.settings, "ai_request_delay", 1.5)
            results = self._run(self.manager.translate_batch(requests))

            segments: List[Tuple[str, str]] = []
            answers = [self._read_answer(item, requests, results, segments) for item in sent]
            self._preview(answers)
            for answer in answers:
                self._finish_line(answer)
            self._register_segments(segments)

            if not self.ctx.from_scratch and current - checkpoint >= CACHE_CHECKPOINT_INTERVAL:
                checkpoint = current
                self.manager.save_cache(self.cache_file)
                self.ctx.log_progress("debug", f"Checkpoint saved: {self.cache_file} (Progress: {current}/{total})")
            if any(result.quota_exceeded for result in results):
                self.ctx.log("error", self.config.get_log_text(
                    "error_api_quota", engine=getattr(self.ctx.engine, "value", str(self.ctx.engine))))
                out.stop_reason = "quota"
                self._stopped = True
                break
            self.ctx.log_progress("info", self.config.get_log_text("translated_count", current=current, total=total))

        out.not_reached = {line.id for line in pending[reached:]}
        out.counts.update(
            engine_failed=len(self._failures), unchanged_by_engine=len(self._unchanged_samples),
            not_reached=count - reached, stopped=self._cancelled(),
        )

    def _build_requests(self, batch: List[Line]) -> Tuple[List[_Sent], List[TranslationRequest]]:
        sent: List[_Sent] = []
        requests: List[TranslationRequest] = []
        splitting = getattr(self.settings, "enable_delimiter_aware_translation", True)
        for line in batch:
            plan = self.guard.split(line.text) if splitting else None
            sent.append(_Sent(line, len(requests), plan))
            if plan is None:
                requests.append(self._request(line, line.text))
                continue
            preview = line.text[:80].replace("<", "‹").replace(">", "›")
            self.ctx.log("debug", f"[{plan.label}] Split into {len(plan.parts) - plan.first_text} segments: {preview}")
            requests.extend(self._request(line, part) for part in plan.parts)
        return sent, requests

    def _request(self, line: Line, text: str) -> TranslationRequest:
        protected, placeholders = self.guard.protect(text, "xml" if self._llm else "token")
        if self.glossary:
            protected, terms = GlossaryManager.protect_terms(
                protected, self.glossary, xml_mode=self._llm, names=self._whole_names)
            placeholders.update(terms)
        return TranslationRequest(
            text=protected, source_lang=self.source_lang, target_lang=self.ctx.target_lang, engine=self.ctx.engine,
            metadata={
                "preprotected": True, "original_text": text, "translation_id": line.id,
                "file_path": line.file, "line_number": line.line, "character": line.speaker or None,
                "placeholders": placeholders, "xml_mode": self._llm,
            },
            guard=self.guard,
        )

    def _read_answer(self, item: _Sent, requests: List[TranslationRequest], results: List[Any],
                     segments: List[Tuple[str, str]]) -> _Answer:
        line, plan = item.line, item.plan
        texts: List[str] = []
        for index in range(item.start, item.start + (len(plan.parts) if plan else 1)):
            result = results[index] if index < len(results) else None
            if result is None:
                return _Answer(line, None, "missing_result")
            if not result.success or (plan and not result.translated_text):
                return _Answer(line, None, result.error or "empty", None if plan else requests[index])
            original = requests[index].metadata["original_text"]
            texts.append(self._apply_glossary(result.translated_text or "", original))
        if plan is None:
            return _Answer(line, texts[0], request=requests[item.start])
        joined = plan.join(texts)
        if joined is None:
            self.ctx.log("guard", self.config.get_log_text(
                "log_guard_structural_original",
                "{category} guard kept original text after structural validation: {preview}",
                category=f"[{plan.label}]", preview=line.text[:80]))
            return _Answer(line, line.text)
        segments.extend((part, text) for part, text in list(zip(plan.parts, texts))[plan.first_text:]
                        if part and text and part != text)
        return _Answer(line, joined)

    def _preview(self, answers: List[_Answer]) -> None:
        """The last line of the batch that actually changed."""
        for answer in reversed(answers):
            if answer.text and answer.text.strip() != answer.line.text.strip():
                self.ctx.line_done(answer.line.speaker or "", answer.line.text, answer.text)
                return

    def _finish_line(self, answer: _Answer) -> None:
        line = answer.line
        if answer.text is None:
            self._fail(line, answer.error or "empty")
            return
        raw = answer.text
        text = self.guard.normalize(line.text, raw)
        normalized = text != raw
        text, recovered, retry_kind, renormalized = self._retry_if_unchanged(answer, text)
        normalized = normalized or renormalized
        text, cleared = self._retry_if_source_left(answer, text)
        normalized = normalized or cleared

        before_check = text
        text, reason = self._check(line.text, text, line.file, line.id, line.line)
        cache_key = self.manager._cache_key_for(answer.request) if answer.request is not None else (
            getattr(self.ctx.engine, "value", str(self.ctx.engine)), self.source_lang, self.ctx.target_lang, line.text)
        if reason is not None:
            self._reject(line, reason, before_check, cache_key)
        elif normalized or recovered or text != before_check:
            self._cache("cache_update_text", cache_key, text)
        if not text:
            return
        self.out.translations[line.id] = text
        self.out.by_text.setdefault(line.text, text)
        if reason is None:
            self._report_result(line, text, raw, normalized, recovered, retry_kind)

    def _retry_if_unchanged(self, answer: _Answer, text: str) -> Tuple[str, bool, str, bool]:
        """(text, recovered, retry kind, normalized): asks once more for a sentence or
        a core button the engine gave back as it was."""
        original = answer.line.text.strip()
        exact = text.strip() == original
        recased = (bool(original) and text.strip().strip('"`\'“”').lower() == original.lower()
                   and should_retry_unchanged_core_ui(original))
        if not (exact or recased):
            return text, False, "", False
        wanted, kind = should_retry_unchanged(answer.line.text)
        if not wanted or self._cancelled():
            return text, False, kind, False
        text, recovered = retry_unchanged_candidate(
            self._loop, answer.request, answer.line.text, text, self.manager, retry_kind=kind)
        cleaned = self.guard.normalize(answer.line.text, text)
        renormalized = cleaned != text
        if recovered:
            return self._apply_glossary(cleaned, answer.line.text), True, kind, renormalized
        # "return" for "Return": keep the capitalisation of the original.
        return (original if recased else cleaned), False, kind, renormalized

    def _retry_if_source_left(self, answer: _Answer, text: str) -> Tuple[str, bool]:
        """Asks once more when Japanese, Chinese or Korean is left in a translated line,
        and keeps whichever answer holds less of it."""
        original = answer.line.text
        if answer.request is None or text.strip() == original.strip() or self._cancelled():
            return text, False
        left = leftover_source_script(original, text, self.ctx.target_lang, self.glossary.values())
        translator = self.manager.translators.get(answer.request.engine)
        if not left or translator is None:
            return text, False
        result = execute_single_request_with_retry_mode(self._loop, translator, answer.request, self.manager)
        if not (result and result.success and result.translated_text):
            return text, False
        again = self.guard.normalize(original, self._apply_glossary(result.translated_text, original))
        if (again.strip() == original.strip() or self.guard.problem(original, again)
                or leftover_source_script(original, again, self.ctx.target_lang, self.glossary.values()) >= left):
            return text, False
        return again, True

    def _reject(self, line: Line, reason: str, text: str, cache_key: Any) -> None:
        self.out.counts["guard_blocked"] += 1
        self.out.rejected[line.id] = reason
        self.out.rejected_texts[line.id] = text
        self.ctx.log("guard", self.config.get_log_text(
            "log_guard_reverted_translation",
            "Guard kept original text after suspicious translator output ({reason}) in {path}:{line}",
            reason=get_guard_reason_text(reason, self.config), path=line.file, line=line.line))
        self._cache("cache_remove", cache_key)

    def _fail(self, line: Line, error: str) -> None:
        self.out.failed.add(line.id)
        self.out.first_error = self.out.first_error or error
        where = f"{line.file}:{line.line}"
        self._failures.append(f"({error})" if where == ":0" else f"{where} ({error})")
        self._note("mark_skipped", line.file, f"translate_failed:{error}", {"text": line.text, "line_number": line.line})

    def _report_result(self, line: Line, text: str, raw: str, normalized: bool, recovered: bool, kind: str) -> None:
        event = dict(file_path=line.file, translation_id=line.id, original_text=line.text,
                     translated_text=text, line_number=line.line)
        if normalized:
            self._note("mark_normalized_wrapper", line.file, line.id,
                       original_text=line.text, translated_text=raw, normalized_text=text)
            self.record_event(category="normalized_wrapper", detail="outer_color_wrapper", **event)
        if recovered:
            self._note("mark_translated", line.file, line.id, text, original_text=line.text)
            self._note("mark_recovered", line.file, line.id, "retry", original_text=line.text, translated_text=text)
            self.record_event(category="recovered_by_retry", detail=f"{kind}_retry", **event)
        elif text == line.text:
            why = f"unchanged_{kind}" if kind else "unchanged_other"
            self._note("mark_unchanged", line.file, line.id, original_text=line.text, reason=why)
            self.record_event(category="unchanged_by_engine", detail=why, **event)
        else:
            self._note("mark_translated", line.file, line.id, text, original_text=line.text)
        if text == line.text:
            self.out.unchanged.add(line.id)
            self._unchanged_samples.append(f"UNCHANGED {line.file}:{line.line} -> {line.text[:80]}")

    def _register_segments(self, segments: List[Tuple[str, str]]) -> None:
        added = 0
        for original, translated in segments:
            text, reason = self._check(original, self.guard.normalize(original, translated), "strings.json", original)
            if reason is None and text != original and original not in self.out.by_text:
                self.out.by_text[original] = self.out.segments[original] = text
                added += 1
        if added:
            self.ctx.log_progress("debug", f"[AtomicSegments] {added} individual segment translations registered from delimiter groups")

    # ── Helpers ─────────────────────────────────────────────────────────

    def _run(self, awaitable: Any) -> Any:
        return self._loop.run_until_complete(awaitable)

    def _apply_glossary(self, text: str, original: str) -> str:
        if not self.glossary:
            return text
        return GlossaryManager.apply_glossary(
            text, self.glossary, original_text=original, target_language=self.ctx.target_name or self.ctx.target_lang,
            names=self._whole_names)

    def _check(self, original: str, text: str, file: str, line_id: str, line_number: int = 0) -> Tuple[str, Optional[str]]:
        return sanitize_translation_for_output(
            original=original, translated=text, file_path=file, translation_id=line_id,
            diagnostic_report=self.report, log_emit=self.ctx.log, config=self.config,
            record_guard_event_fn=self.record_event, guard=self.guard, line_number=line_number)

    def _note(self, method: str, *args: Any, **kwargs: Any) -> None:
        """The report is a by-product: a failure in it must not lose a translation."""
        try:
            getattr(self.report, method)(*args, **kwargs)
        except Exception as exc:
            logger.warning("Diagnostic report: %s failed: %s", method, exc)

    def _cache(self, method: str, *args: Any) -> None:
        try:
            self._run(getattr(self.manager, method)(*args))
        except Exception as exc:
            logger.warning("Translation cache: %s failed: %s", method, exc)

    def _log_summary(self) -> None:
        out, log, text = self.out, self.ctx.log, self.config.get_log_text
        done = len(out.translations.keys() | out.by_text.keys())
        if self._unchanged_samples:
            samples = self._unchanged_samples[:5]
            log("warning", text("unchanged_count_msg", unchanged=len(self._unchanged_samples), total=done))
            for sample in samples:
                log("warning", sample)
            self.ctx.log_error(f"UNCHANGED translations: {len(self._unchanged_samples)} / {done}\n" + "\n".join(samples))
            if not getattr(self.settings, "aggressive_retry_translation", False):
                log("info", text("log_hint_aggressive_retry"))
        if self._failures:
            sample = "\n".join(self._failures[:10])
            log("warning", text("translation_failed_count", count=len(self._failures), sample=sample))
            self.ctx.log_error(f"Translation failures ({len(self._failures)}):\n{sample}")
        self.manager.save_cache(self.cache_file)
        log("info", text("log_cache_saved", path=self.cache_file, count=done))
        if self.memory is not None and self._memory_hits:
            stats, names = self.memory.stats, self.memory.loaded_source_names
            log("info", f"[ExternalTM] {self._memory_hits} entries resolved from TM "
                        f"(hit rate: {stats['hit_rate']}%, {stats['misses']} misses)")
            if names:
                log("info", f"[ExternalTM] Sources: {', '.join(names)}")

    def _close(self) -> None:
        if not (self.ctx.from_scratch and self._cancelled()):
            try:
                self.manager.save_cache(self.cache_file)
            except Exception as exc:
                logger.debug("Final cache save: %s", exc)
        try:
            self._run(self.manager.close_all())
            self._run(self._loop.shutdown_asyncgens())
            self._run(self._loop.shutdown_default_executor())
        except Exception as exc:
            logger.debug("Event loop clean-up: %s", exc)
        finally:
            self._loop.close()
