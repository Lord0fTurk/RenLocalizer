# -*- coding: utf-8 -*-
"""
Extraction-stage functions: UNRPA, GENERATING, PARSING.
Functions the Ren'Py session extracts text with.
"""

import os
import re
import ast
import time
import logging
import hashlib
from typing import List, Dict, Optional, Set, Tuple, Any
from pathlib import Path

from src.games.renpy.patterns import (
    COVERAGE_AUDIT_EXCLUDE_DIRS,
    QUOTED_LITERAL_RE,
    TEXTUAL_UI_HINT_RE,
    HELPER_PROPERTY_RE,
    IMAGE_ONLY_BLOCK_RE,
    DYNAMIC_UI_LINE_RE,
)
from src.pipeline.constants import RENPY_TO_API_LANG, RENPY_KEYWORDS_TO_SKIP
from .validating import has_rpyc_files
from src.games.renpy.extract.output_formatter import format_renpy_speaker, is_speaker_call

logger = logging.getLogger(__name__)


def run_extraction(project_path: str, config, log_emit, log_error, warn=None) -> bool:
    """RPA arşivlerini unrpa ile aç (tüm platformlarda çalışır)."""
    try:
        log_emit("info", config.get_log_text('unren_starting'))
        from src.games.renpy.archive.unrpa_adapter import UnrpaAdapter
        from pathlib import Path as _Path

        adapter = UnrpaAdapter()
        project_path_obj = _Path(project_path)
        game_dir = project_path_obj / "game"

        if not game_dir.exists():
            if project_path_obj.name == "game":
                game_dir = project_path_obj
            else:
                game_dir = project_path_obj

        log_emit("info", config.get_log_text('log_rpa_extracting', path=game_dir))

        try:
            delete_archives = bool(getattr(config.app_settings, 'delete_rpa_after_extract', True))
            success = adapter.extract_game(game_dir, delete_archives=delete_archives)
            if adapter.last_conflicts:
                names = [name for kept in adapter.last_conflicts.values() for name in kept]
                message = config.get_log_text(
                    'log_rpa_conflicts',
                    "{archives}: {count} files in the game folder differ from the archive and were kept, and so was "
                    "the archive. If this is a game update, delete these old files and translate again: {files}",
                    archives=', '.join(adapter.last_conflicts), count=len(names),
                    files=', '.join(names[:5]) + (' ...' if len(names) > 5 else ''),
                )
                log_emit("warning", message)
                if warn:
                    warn(message)
            if success:
                log_emit("info", config.get_log_text('unren_completed'))
                return True
            else:
                log_emit("info", config.get_log_text('log_rpa_not_found_or_extracted'))
                if has_rpyc_files(str(game_dir)):
                    log_emit("info", config.get_log_text('log_rpyc_continue'))
                    return True
                return False
        except Exception as e:
            log_emit("error", config.get_log_text('log_rpa_error', error=str(e)))
            if has_rpyc_files(str(game_dir)):
                log_emit("info", config.get_log_text('log_rpyc_fallback_continue'))
                return True
            return False

    except Exception as e:
        log_emit("error", config.get_log_text('unren_general_error', error=str(e)))
        return False


def cleanup_legacy_mod_files(game_dir: str, log_emit, config=None) -> int:
    """UnRen'in eklediği mod dosyalarını temizle."""
    cleanup_patterns = [
        "unren-console.rpy", "unren-console.rpyc",
        "unren-qmenu.rpy", "unren-qmenu.rpyc",
        "unren-quick.rpy", "unren-quick.rpyc",
        "unren-rollback.rpy", "unren-rollback.rpyc",
        "unren-skip.rpy", "unren-skip.rpyc",
    ]

    deleted_count = 0
    for filename in cleanup_patterns:
        filepath = os.path.join(game_dir, filename)
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                log_emit("info", config.get_log_text('unren_mod_deleted', filename=filename)
                    if config else f"Temizlendi: {filename}")
                deleted_count += 1
        except Exception as e:
            log_emit("warning", f"Silinemedi {filename}: {e}")

    return deleted_count


def escape_rpy_string(text: str) -> str:
    """Ren'Py string formatı için escape et"""
    if not text:
        return text
    text = text.replace('\\', '\\\\')
    text = text.replace('"', '\\"')
    text = text.replace('\n', '\\n')
    text = text.replace('\t', '\\t')
    return text


def collapse_source_whitespace(text: str) -> str:
    """What Ren'Py's lexer does to a string literal from a .rpy file before it
    becomes a say statement: runs of plain spaces/tabs become one space
    ("Perfect!  Catch ya" is stored as "Perfect! Catch ya"). Only spaces the
    author escaped ("\\ ") survive, and encode_say_string() then writes those
    as "\\ ". Text read from source must go through this before hashing.
    """
    return re.sub(r'(?<!\\)[ \t]{2,}', ' ', text) if text else text


def encode_say_string_for_tlid(text: str) -> str:
    """Mirror Ren'Py's own `encode_say_string()` (renpy/ast.py) so that the MD5
    hash we compute for a fallback Native TLID matches what Ren'Py's compiler
    would hash for the same dialogue line. Order matters: backslash first,
    then newline/quote, then the "second of two consecutive spaces" rule.
    """
    if not text:
        return text
    text = text.replace('\\', '\\\\')
    text = text.replace('\n', '\\n')
    text = text.replace('"', '\\"')
    text = re.sub(r'(?<= ) ', '\\ ', text)
    return text


def is_nontranslatable_identifier_entry(entry) -> bool:
    """style_prefix gibi kimlik/anahtar tipindeki girdiler çevrilmemeli."""
    try:
        if isinstance(entry, dict):
            character = (entry.get('character') or '').strip().lower()
        else:
            character = (getattr(entry, 'character', '') or '').strip().lower()
        return character == 'style_prefix'
    except Exception:
        return False


def _decode_literal_candidate(raw_literal: str) -> str:
    try:
        value = ast.literal_eval(raw_literal)
        return value if isinstance(value, str) else ""
    except Exception:
        return raw_literal.strip('"\'')


def _block_has_textual_hint(parser, block_lines: List[str]) -> bool:
    for line in block_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if TEXTUAL_UI_HINT_RE.search(line):
            return True
        if not HELPER_PROPERTY_RE.match(line) and 'Notify(' not in line:
            continue
        for raw_literal in QUOTED_LITERAL_RE.findall(line):
            candidate = _decode_literal_candidate(raw_literal)
            if candidate and parser.is_meaningful_text(candidate):
                return True
    return False


def _iter_audit_files(game_dir: str, extension: str):
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = sorted(d for d in dirs if d.lower() not in COVERAGE_AUDIT_EXCLUDE_DIRS)
        for filename in sorted(files):
            if filename.lower().endswith(extension):
                yield Path(root) / filename


def _relative_audit_path(game_dir: str, file_path: Path) -> str:
    try:
        return file_path.relative_to(game_dir).as_posix()
    except Exception:
        return file_path.as_posix()


def audit_image_only_ui(game_dir: str, config) -> Dict[str, Any] | None:
    from src.games.renpy.extract.parser import RenPyParser
    from src.utils.encoding import read_text_safely

    parser = RenPyParser(config)
    samples: List[Dict[str, Any]] = []
    count = 0

    for file_path in _iter_audit_files(game_dir, '.rpy'):
        content = read_text_safely(file_path)
        if not content:
            continue
        lines = content.splitlines()
        idx = 0
        while idx < len(lines):
            raw_line = lines[idx]
            match = IMAGE_ONLY_BLOCK_RE.match(raw_line)
            if not match:
                idx += 1
                continue

            start_idx = idx
            block_lines = [raw_line]
            stripped = raw_line.strip()
            base_indent = len(raw_line) - len(raw_line.lstrip())
            idx += 1

            if stripped.endswith(':'):
                while idx < len(lines):
                    next_line = lines[idx]
                    next_stripped = next_line.strip()
                    if next_stripped and not next_stripped.startswith('#'):
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent <= base_indent:
                            break
                    block_lines.append(next_line)
                    idx += 1

            if _block_has_textual_hint(parser, block_lines):
                continue

            count += 1
            if len(samples) < 20:
                samples.append({
                    'file_path': _relative_audit_path(game_dir, file_path),
                    'line_number': start_idx + 1,
                    'kind': match.group('kind'),
                })

    if not count:
        return None
    return {
        'code': 'image_only_ui',
        'count': count,
        'samples': samples,
    }


def audit_compiled_only_scripts(game_dir: str, config, include_rpyc: bool = False) -> Dict[str, Any] | None:
    rpyc_enabled = bool(
        getattr(config.translation_settings, 'enable_rpyc_reader', False)
        or include_rpyc
    )
    if rpyc_enabled:
        return None

    rpy_paths = {
        _relative_audit_path(game_dir, path.with_suffix(''))
        for path in _iter_audit_files(game_dir, '.rpy')
    }
    rpyc_only = sorted(
        _relative_audit_path(game_dir, path)
        for path in _iter_audit_files(game_dir, '.rpyc')
        if _relative_audit_path(game_dir, path.with_suffix('')) not in rpy_paths
    )
    if not rpyc_only:
        return None
    return {
        'code': 'compiled_only_scripts',
        'count': len(rpyc_only),
        'samples': [{'file_path': path} for path in rpyc_only[:20]],
    }


def audit_dynamic_ui_runtime(game_dir: str, config, runtime_hook_enabled: bool = False) -> Dict[str, Any] | None:
    from src.utils.encoding import read_text_safely

    if runtime_hook_enabled:
        return None

    samples: List[Dict[str, Any]] = []
    count = 0
    for file_path in _iter_audit_files(game_dir, '.rpy'):
        content = read_text_safely(file_path)
        if not content:
            continue
        for idx, raw_line in enumerate(content.splitlines(), start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            if not DYNAMIC_UI_LINE_RE.search(raw_line):
                continue
            count += 1
            if len(samples) < 20:
                samples.append({
                    'file_path': _relative_audit_path(game_dir, file_path),
                    'line_number': idx,
                    'preview': stripped[:160],
                })

    if not count:
        return None
    return {
        'code': 'dynamic_ui_runtime',
        'count': count,
        'samples': samples,
    }



# define/default text that other text shows with [name]. Ren'Py translates the
# text around [name] ("I feel [mood]"), never the value that is put in, unless
# the field says [name!t]. Checked against Ren'Py 8.5.3 (substitutions.py) and a
# test game: neither output mode translated such a value.
_ASSIGN_TEXT_RE = re.compile(
    r"""^\s*(?:define|default)\s+(?:-?\d+\s+)?(?P<name>[A-Za-z_]\w*)\s*=\s*(?:_\(\s*)?"""
    r"""(?P<lit>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')"""
)
_STRING_LITERAL_RE = re.compile(r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'""")
_INTERPOLATION_RE = re.compile(
    r"\[(?P<name>[A-Za-z_]\w*)(?P<rest>(?:\.\w+|\[[^\[\]]*\])*)(?P<conv>![A-Za-z]+)?(?::[^\]]*)?\]"
)


_CHARACTER_ARG_RE = re.compile(r"Character\(\s*(?:_\(\s*)?(?P<name>[A-Za-z_]\w*)\s*[,)]")
_NAME_TOKENS = {'mc', 'hero', 'heroine', 'player', 'who', 'char', 'character', 'protagonist', 'pov'}


def _looks_like_a_name_variable(variable: str) -> bool:
    """Names of people and places must stay as written; `[name!t]` would send
    them to the translator, so such variables are never suggested."""
    lowered = variable.lower()
    return 'name' in lowered or 'nick' in lowered or bool(_NAME_TOKENS & set(lowered.split('_')))


def audit_interpolated_text_values(game_dir: str, config) -> Dict[str, Any] | None:
    from src.games.renpy.extract.marked_strings import worth_translating
    from src.utils.encoding import read_text_safely

    defined: Dict[str, Dict[str, Any]] = {}
    uses: Dict[str, int] = {}
    character_args: Set[str] = set()
    for file_path in _iter_audit_files(game_dir, '.rpy'):
        content = read_text_safely(file_path)
        if not content:
            continue
        rel = _relative_audit_path(game_dir, file_path)
        for idx, raw_line in enumerate(content.splitlines(), start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            for cm in _CHARACTER_ARG_RE.finditer(raw_line):
                character_args.add(cm.group('name'))
            m = _ASSIGN_TEXT_RE.match(raw_line)
            defined_name = m.group('name') if m else None
            if m:
                value = m.group('lit')[1:-1]
                if worth_translating(value) and defined_name not in defined:
                    defined[defined_name] = {
                        'variable': defined_name, 'value': value[:80],
                        'file_path': rel, 'line_number': idx,
                    }
            for lit in _STRING_LITERAL_RE.findall(raw_line):
                for um in _INTERPOLATION_RE.finditer(lit):
                    if (
                        um.group('name') == defined_name
                        or um.group('rest')
                        or 't' in (um.group('conv') or '').lower()
                    ):
                        continue
                    uses[um.group('name')] = uses.get(um.group('name'), 0) + 1

    risky = [
        dict(info, uses=uses[name]) for name, info in defined.items()
        if uses.get(name) and name not in character_args and not _looks_like_a_name_variable(name)
    ]
    if not risky:
        return None
    risky.sort(key=lambda r: (-r['uses'], r['variable']))
    return {
        'code': 'interpolated_define_values',
        'count': len(risky),
        'samples': risky[:20],
    }


def collect_coverage_warnings(game_dir: str, config, diagnostic_report, runtime_hook_enabled: bool = False, include_rpyc: bool = False) -> List[Dict[str, Any]]:
    from .validating import is_runtime_hook_enabled as _hook_enabled

    warnings: List[Dict[str, Any]] = []
    hook_on = runtime_hook_enabled or _hook_enabled(config)

    for collector in (
        audit_image_only_ui,
        audit_compiled_only_scripts,
        audit_dynamic_ui_runtime,
        audit_interpolated_text_values,
    ):
        try:
            if collector is audit_dynamic_ui_runtime:
                warning = collector(game_dir, config, runtime_hook_enabled=hook_on)
            elif collector is audit_compiled_only_scripts:
                warning = collector(game_dir, config, include_rpyc=include_rpyc)
            else:
                warning = collector(game_dir, config)
        except Exception as exc:
            logger.debug("Coverage audit '%s' failed: %s", collector.__name__, exc)
            continue
        if warning:
            warnings.append(warning)
            diagnostic_report.add_coverage_warning(
                warning['code'],
                warning['count'],
                samples=warning.get('samples'),
            )
    return warnings


def reopen_stale_tl_entries(tl_files, config, diagnostic_report, record_translation_guard_event) -> Dict[str, int]:
    """Reopen stale TL entries for retranslation."""
    from src.games.renpy.text_checks import classify_translation_corruption

    reopened_counts = {
        'reopened': 0,
        'corrupted': 0,
        'unchanged_core_ui': 0,
    }

    from src.pipeline.constants import CORE_UI_RETRY_STRINGS

    for tl_file in tl_files:
        for entry in tl_file.entries:
            translated = (entry.translated_text or '').strip()
            if not translated:
                continue

            reason: Optional[str] = None
            corruption_reason = classify_translation_corruption(entry.original_text, translated)
            if corruption_reason is not None:
                reason = 'corrupted'
                detail = corruption_reason
            elif (
                (entry.original_text or '').strip() in CORE_UI_RETRY_STRINGS
                and (
                    translated == (entry.original_text or '').strip()
                    or translated.strip('"`\'“”').lower() == (entry.original_text or '').strip().lower()
                )
            ):
                reason = 'unchanged_core_ui'
                detail = 'unchanged_core_ui'
            else:
                continue

            reopened_counts['reopened'] += 1
            reopened_counts[reason] += 1
            entry.translated_text = ''
            record_translation_guard_event(
                category='reopened_for_retranslation',
                file_path=entry.file_path or tl_file.file_path,
                translation_id=entry.translation_id or entry.compute_id(),
                original_text=entry.original_text,
                translated_text=translated,
                detail=detail,
                line_number=entry.line_number,
            )

    return reopened_counts


def generate_all_strings_file(
    entries: List[dict],
    game_dir: str,
    target_language: str,
    source_language: str,
    engine,
    translation_manager,
    config,
    log_emit,
    lang_name: str = None,
) -> Optional[str]:
    """
    Tüm çevrilecek metinleri (diyalog + UI) tek bir strings.rpy dosyasında topla.
    """
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter

    formatter = RenPyOutputFormatter()
    skipped = 0
    lines = []
    lines.append("# Translation strings file")
    lines.append("# Auto-generated by RenLocalizer")
    lines.append("# Using Ren'Py String Translation format for maximum compatibility")
    lines.append("")

    target_lang = lang_name if lang_name else target_language
    rel_path_cache = {}
    seen_texts = set()
    entries_added = 0

    for i, entry in enumerate(entries):
        text = entry.get('text', '')
        # Strings the author marked with _() are translated whatever they
        # look like (Ren'Py's own rule); the code heuristics are for the rest.
        if not text or formatter.rejects_for_translation(text, marked=bool(entry.get('marked'))):
            skipped += 1
            continue

        if text in seen_texts:
            continue
        seen_texts.add(text)

        file_path = entry.get('file_path', '')
        line_num = entry.get('line_number', 0)
        character = entry.get('character', '')
        text_type = entry.get('text_type', 'unknown')
        is_nontranslatable = is_nontranslatable_identifier_entry(entry)

        escaped_text = escape_rpy_string(text)

        if file_path in rel_path_cache:
            rel_path = rel_path_cache[file_path]
        else:
            rel_path = 'unknown'
            if file_path:
                try:
                    rel_path = os.path.relpath(file_path, game_dir)
                except ValueError:
                    rel_path = os.path.abspath(file_path)
            rel_path_cache[file_path] = rel_path

        entry_lines = []

        comment_parts = [f"{rel_path}:{line_num}"]
        if character:
            comment_parts.append(f"({character})")
        if text_type and text_type != 'dialogue':
            comment_parts.append(f"[{text_type}]")
        if entry.get('is_engine_common'):
            comment_parts.append('[engine_common]')

        entry_lines.append(f"    # {' '.join(comment_parts)}")

        cached_translation = ""
        if translation_manager and not is_nontranslatable:
            api_target = RENPY_TO_API_LANG.get(target_language, target_language)
            api_source = RENPY_TO_API_LANG.get(source_language, source_language)
            cache_key = (engine.value, api_source, api_target, text)
            cached_res = translation_manager._cache.get(cache_key)

            if not cached_res:
                for k, v in translation_manager._cache.items():
                    if len(k) >= 4 and k[2] == api_target and k[3] == text:
                        cached_res = v
                        break

            if cached_res and cached_res.success:
                cached_translation = escape_rpy_string(cached_res.translated_text)

        if is_nontranslatable:
            cached_translation = escaped_text

        entry_lines.append(f'    old "{escaped_text}"')
        entry_lines.append(f'    new "{cached_translation}"')
        entry_lines.append("")

        lines.extend(entry_lines)
        entries_added += 1

        if i % 100 == 0:
            time.sleep(0.001)

    if entries_added == 0:
        return None

    header = [
        "# Translation strings file",
        "# Auto-generated by RenLocalizer",
        "# Using Ren'Py String Translation format for maximum compatibility",
        "",
        f"translate {target_lang} strings:",
        ""
    ]

    if skipped:
        try:
            log_emit("debug", config.get_log_text('technical_entries_skipped', count=skipped)
                if config else f"Teknik girdiler atlandı: {skipped}")
        except Exception:
            pass

    return '\n'.join(header + lines)


def generate_native_tlid_content(
    entries: List[dict],
    game_dir: str,
    target_language: str = "english",
    source_language: str = "english",
    engine=None,
    translation_manager=None,
    config=None,
    lang_name: str = None,
    seen_string_texts: Optional[Set[str]] = None,
) -> str:
    """
    Generate native TLID format output for dialogues + strings: for UI text.

    ``seen_string_texts`` must be shared across every file of one run (seeded
    with the ``old "..."`` entries already on disk). Ren'Py keys string
    translations globally, so emitting the same ``old`` in two files under
    tl/<lang>/ makes the game refuse to start with "A translation for ...
    already exists at <other file>". Dialogue lines can be demoted to string
    entries here (multi-speaker or engine-code speakers), which happens after
    the pipeline's own global dedup — so this set is the only thing standing
    between two files and that crash.
    """
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter

    target_lang = lang_name or target_language
    formatter = RenPyOutputFormatter()

    lines = []
    lines.append("# Translation strings file")
    lines.append("# Auto-generated by RenLocalizer")
    lines.append("# Native TLID + String Translation format")
    lines.append("")

    seen_tlids: Dict[str, int] = {}
    if seen_string_texts is None:
        seen_string_texts = set()
    seen_dialogue_keys: set = set()
    entries_added = 0
    skipped = 0
    cache_by_target_text: Optional[Dict[Tuple[str, str], Any]] = None

    dialogue_entries = []
    string_entries = []

    for entry in entries:
        text = entry.get('text', '')
        if not text:
            continue
        who = (entry.get('character') or '').strip()
        text_type = entry.get('text_type', '')

        # Safety net: only filter non-dialogue text with _should_skip_translation.
        # Spoken character dialogue (who is present) must never be dropped by code pattern filters.
        # Strings marked with _() by the author skip the code heuristics too.
        if formatter.rejects_for_translation(text, speaker=who, marked=bool(entry.get('marked'))):
            skipped += 1
            continue

        # A menu question without a speaker is a caption of the menu, not a say
        # statement (Ren'Py: parse_menu), so it is translated as a string only.
        narrated_caption = (bool(entry.get('menu_caption')) and not who
                            and not entry.get('speaker_source') and text_type != 'extend')
        is_dialogue = not narrated_caption and (bool(who) or text_type in ('dialogue', 'narration', 'extend', 'bubble_dialogue', 'nvl_dialogue'))

        if is_dialogue:
            # For dialogue: deduplicate by exact file + line + text so distinct branches/scenes
            # sharing the same dialogue line both get native TLID blocks.
            d_key = (entry.get('file_path', ''), entry.get('line_number', 0), text)
            if d_key in seen_dialogue_keys:
                continue
            seen_dialogue_keys.add(d_key)
            dialogue_entries.append(entry)
        else:
            # For UI strings: Ren'Py allows each old "..." only once in translate strings:
            if text in seen_string_texts:
                continue
            seen_string_texts.add(text)
            string_entries.append(entry)

    if dialogue_entries:
        for entry in dialogue_entries:
            text = entry.get('text', '')
            who = entry.get('character', '')
            file_path = entry.get('file_path', '')
            # The speaker as written in the script. A quoted name ("Shop Owner",
            # "[a] and [b]") is an ordinary say statement in Ren'Py: its id is
            # hashed with the quotes, and without them the translated line
            # would name an undefined variable (NameError in game).
            speaker_source = str(entry.get('speaker_source') or '').strip()
            if not speaker_source and len(who) >= 2 and who[0] == who[-1] and who[0] in '"\'' or is_speaker_call(who):
                speaker_source = who
            if speaker_source:
                who = speaker_source

            if who and not speaker_source and (
                ',' in who
                or ' and ' in who or ' y ' in who or ' et ' in who
                or ' und ' in who or ' e ' in who or ' i ' in who
                or ' en ' in who or ' ja ' in who or ' och ' in who
                or ' \u00e9s ' in who or ' dan ' in who or ' & ' in who
                or len(re.findall(r'\[', who)) >= 2
                or who.strip('"\'').lower() in RENPY_KEYWORDS_TO_SKIP
            ):
                if text in seen_string_texts:
                    continue
                seen_string_texts.add(text)
                string_entries.append(entry)
                continue

            fmt_who = format_renpy_speaker(who)
            # Image attributes written between speaker and text ('gwen talk laugh "..."')
            # belong to the statement: the translation line repeats them, or the sprite change is lost.
            say_attrs = str(entry.get('say_attrs') or '')
            if fmt_who and say_attrs:
                fmt_who += say_attrs
            # Clauses after the text (" nointeract", " with vpunch") are part
            # of the id and the translation must repeat them: a menu question
            # without "nointeract" waits for a click before the choices appear.
            # A menu caption is stored with "nointeract" even if not written.
            say_tail = str(entry.get('say_tail') or '')
            if entry.get('menu_caption') and 'nointeract' not in say_tail:
                say_tail = ' nointeract' + say_tail
            # The comment is what Ren'Py's own template writes (Say.get_code()):
            # quotes and backslashes escaped, so 'k "\\"Hi.\\""' reads back as
            # the original text instead of 'k ""Hi.""'.
            encoded_comment = encode_say_string_for_tlid(collapse_source_whitespace(text))
            escaped_source = (f'{fmt_who} "{encoded_comment}"' if fmt_who else f'"{encoded_comment}"') + say_tail

            # Real Ren'Py identifier from the compiled .rpyc AST (Translate/
            # TranslateSay node) is the exact id the game will look up at
            # runtime — use it verbatim instead of guessing a hash.
            real_id = str(entry.get('identifier') or '').strip()

            label = 'start'
            ctx = entry.get('context', '')
            ctx_path = entry.get('context_path', [])

            if ctx and 'label:' in str(ctx):
                for part in reversed(str(ctx).split('/')):
                    if part.startswith('label:'):
                        label = part.replace('label:', '')
                        break
            elif ctx_path:
                for p in reversed(ctx_path):
                    if p.lower().startswith('label:'):
                        label = p.replace('label:', '').replace('Label:', '')
                        break

            # Sanitize label to contain only valid Ren'Py identifier chars
            label = re.sub(r'[^a-zA-Z0-9_]', '_', label)

            if real_id:
                base_tlid = real_id
            else:
                # Fallback: no ground-truth id available (.rpy source not yet
                # compiled) — approximate it, matching encode_say_string() so
                # quotes/backslashes/newlines don't silently break the match.
                encoded_text = encode_say_string_for_tlid(collapse_source_whitespace(text))
                hash_source = (f'{who}{say_attrs} "{encoded_text}"' if who else f'"{encoded_text}"') + say_tail
                tlid_hash = hashlib.md5((hash_source + '\r\n').encode('utf-8')).hexdigest()[:8]
                base_tlid = f'{label}_{tlid_hash}'

            # Ensure TLID is a valid Ren'Py identifier without illegal characters (e.g. dots)
            base_tlid = re.sub(r'[^a-zA-Z0-9_]', '_', base_tlid)

            if base_tlid in seen_tlids:
                seen_tlids[base_tlid] += 1
                tlid = f'{base_tlid}_{seen_tlids[base_tlid]}'
            else:
                seen_tlids[base_tlid] = 0
                tlid = base_tlid

            if file_path:
                try:
                    rel = os.path.relpath(file_path, game_dir)
                except ValueError:
                    rel = file_path
                lines.append(f"# {rel}")

            lines.append(f"translate {target_lang} {tlid}:")
            lines.append("")
            lines.append(f'    # {escaped_source}')

            cached = ""
            if translation_manager:
                api_target = RENPY_TO_API_LANG.get(target_language, target_language)
                api_source = RENPY_TO_API_LANG.get(source_language, source_language)
                cache_engine = engine.value if hasattr(engine, 'value') else str(engine or 'google')
                cache_key = (cache_engine, api_source, api_target, text)
                cached_res = translation_manager._cache.get(cache_key)
                if not cached_res:
                    # Engine/source-agnostic lookup (e.g. auto-detected source or a
                    # fallback engine). Index is built once; a per-entry scan of the
                    # cache would be O(entries x cache) on large projects.
                    if cache_by_target_text is None:
                        cache_by_target_text = {}
                        for k, v in translation_manager._cache.items():
                            if len(k) >= 4:
                                cache_by_target_text.setdefault((k[2], k[3]), v)
                    cached_res = cache_by_target_text.get((api_target, text))
                if cached_res and cached_res.success:
                    cached = escape_rpy_string(cached_res.translated_text)

            if cached:
                lines.append((f'    {fmt_who} "{cached}"' if fmt_who else f'    "{cached}"') + say_tail)
            else:
                lines.append((f'    {fmt_who} ""' if fmt_who else '    ""') + say_tail)

            lines.append("")
            entries_added += 1

    if string_entries:
        lines.append("")
        lines.append(f"translate {target_lang} strings:")
        lines.append("")

        for entry in string_entries:
            text = entry.get('text', '')
            file_path = entry.get('file_path', '')
            line_num = entry.get('line_number', 0) or 1
            character = entry.get('character', '')
            text_type = entry.get('text_type', '')

            escaped_text = escape_rpy_string(text)

            try:
                rel_path = os.path.relpath(file_path, game_dir) if file_path else ""
            except (ValueError, Exception):
                rel_path = file_path or ""

            comment_parts = [f"{rel_path}:{line_num}"] if rel_path else [f":{line_num}"]
            if character:
                comment_parts.append(f"({character})")
            if text_type and text_type != 'dialogue':
                comment_parts.append(f"[{text_type}]")
            if entry.get('is_engine_common'):
                comment_parts.append('[engine_common]')

            lines.append(f"    # {' '.join(comment_parts)}")

            cached = ""
            if translation_manager:
                api_target = RENPY_TO_API_LANG.get(target_language, target_language)
                api_source = RENPY_TO_API_LANG.get(source_language, source_language)
                cache_engine = engine.value if hasattr(engine, 'value') else str(engine or 'google')
                cache_key = (cache_engine, api_source, api_target, text)
                cached_res = translation_manager._cache.get(cache_key)
                if not cached_res:
                    # Engine/source-agnostic lookup (e.g. auto-detected source or a
                    # fallback engine). Index is built once; a per-entry scan of the
                    # cache would be O(entries x cache) on large projects.
                    if cache_by_target_text is None:
                        cache_by_target_text = {}
                        for k, v in translation_manager._cache.items():
                            if len(k) >= 4:
                                cache_by_target_text.setdefault((k[2], k[3]), v)
                    cached_res = cache_by_target_text.get((api_target, text))
                if cached_res and cached_res.success:
                    cached = escape_rpy_string(cached_res.translated_text)

            lines.append(f'    old "{escaped_text}"')
            lines.append(f'    new "{cached}"')
            lines.append("")
            entries_added += 1

    if not entries_added:
        return ""

    if skipped:
        logger.debug("Native TLID: %d technical entries skipped", skipped)

    return '\n'.join(lines)


def _extract_tl_dialogue_blocks(dialogue_text: str, renpy_lang: str) -> List[Tuple[str, str]]:
    """Splits dialogue content into individual blocks: (tlid, full_block_text)."""
    if not dialogue_text.strip():
        return []
    pattern = re.compile(rf'^\s*translate\s+{re.escape(renpy_lang)}\s+(\w+)\s*:', re.MULTILINE)
    matches = list(pattern.finditer(dialogue_text))
    if not matches:
        return []
    blocks = []
    for idx, match in enumerate(matches):
        tlid = match.group(1)
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(dialogue_text)
        block_text = dialogue_text[start:end].strip()
        if block_text and tlid != 'strings':
            blocks.append((tlid, block_text))
    return blocks


def _extract_tl_string_entries(strings_text: str) -> List[Tuple[str, str]]:
    """Splits string body into individual entries: (old_text_raw, full_entry_text)."""
    if not strings_text.strip():
        return []
    lines = strings_text.splitlines()
    entries = []
    current_entry_lines: List[str] = []
    current_old: Optional[str] = None
    # Escape-aware body: the text ends only at an unescaped quote. The old
    # "(?:(?!q).|\\.)*" stopped at the first escaped quote, so 'Say \"hi\" now'
    # and 'Say \"bye\" later' looked identical and the second was dropped.
    old_re = re.compile(r'^\s*old\s+(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q))[^\\])*)(?P=q)')

    for line in lines:
        stripped = line.strip()
        old_match = old_re.match(stripped)
        if old_match:
            current_old = old_match.group('text')
            current_entry_lines.append(line)
        elif current_old is not None:
            current_entry_lines.append(line)
            if re.match(r'^\s*new\s+(?P<q>["\'])', stripped):
                entries.append((current_old, '\n'.join(current_entry_lines)))
                current_entry_lines = []
                current_old = None
        else:
            if stripped:
                current_entry_lines.append(line)

    if current_old is not None and current_entry_lines:
        entries.append((current_old, '\n'.join(current_entry_lines)))

    return entries


# Only files RenLocalizer wrote are edited.
_OWN_TL_HEADERS = ('Auto-generated by RenLocalizer', 'Exported from RenLocalizer', 'Strings found via unrpyc')
_OWN_OLD_RE = re.compile(r'^\s+old\s+"((?:[^"\\]|\\.)*)"\s*$')


_SOURCE_COMMENT_RE = re.compile(r'^# \S.*\.rpym?c?(:\d+)?\s*$')
_OWN_BLOCK_RE = re.compile(r'^translate\s+\w+\s+(\w+)\s*:\s*$')


def free_tl_path(full_path: str) -> str:
    """Where to write a generated tl file without replacing the author's.

    ``screens.rpyc`` without ``screens.rpy`` is the game's own translation. A
    screens.rpy next to it would make Ren'Py recompile over it, so ours gets
    another name.
    """
    if not os.path.exists(full_path) and os.path.exists(full_path + 'c'):
        return os.path.splitext(full_path)[0] + '_rl.rpy'
    return full_path


def has_own_tl_header(path) -> bool:
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='replace') as handle:
            head = handle.read(300)
    except OSError:
        return False
    return any(header in head for header in _OWN_TL_HEADERS)


def has_author_translation(lang_dir: str) -> bool:
    """tl/<lang> holds translation files RenLocalizer did not write."""
    from src.games.renpy.constants import is_renlocalizer_generated_script

    for root, _dirs, files in os.walk(lang_dir):
        names = {name.lower() for name in files}
        for name in files:
            low = name.lower()
            if is_renlocalizer_generated_script(name):
                continue
            if low.endswith('.rpyc') and low[:-1] not in names:
                return True
            if low.endswith('.rpy') and not has_own_tl_header(os.path.join(root, name)):
                return True
    return False


def shipped_tl_strings(lang_dir: str) -> Set[str]:
    """``old`` texts of the game's own compiled translation in this language."""
    return shipped_translation(lang_dir)[0]


def shipped_translation(lang_dir: str) -> Tuple[Set[str], Set[str]]:
    """(``old`` texts, dialogue ids) of the game's own compiled translation.

    Some games ship tl/<lang>/*.rpyc without sources. Ren'Py loads them, and
    stops at start-up when another file translates the same string again; for
    a repeated dialogue id the file loaded last silently wins.
    """
    from src.games.renpy.extract.rpyc_reader import read_rpyc_file

    found: Set[str] = set()
    ids: Set[str] = set()
    for root, _dirs, files in os.walk(lang_dir):
        names = {name.lower() for name in files}
        for name in files:
            if not name.lower().endswith('.rpyc') or name[:-1].lower() in names:
                continue
            try:
                stack = list(read_rpyc_file(os.path.join(root, name)))
            except Exception as exc:
                logger.warning(f"Could not read shipped translation {name}: {exc}")
                continue
            seen: Set[int] = set()
            while stack:
                node = stack.pop()
                if id(node) in seen:
                    continue
                seen.add(id(node))
                if type(node).__name__ == 'FakeTranslateString':
                    old = getattr(node, 'old', None)
                    if isinstance(old, str):
                        found.add(old)
                identifier = getattr(node, 'identifier', None)
                if isinstance(identifier, str) and identifier and getattr(node, 'language', None):
                    ids.add(identifier.replace('.', '_'))
                block = getattr(node, 'block', None)
                if isinstance(block, list):
                    stack.extend(block)
    return found, ids


def _without_strings(lines: List[str], shipped: Set[str], unescape) -> Tuple[List[str], int]:
    """Cut the old/new pairs listed in *shipped*, with their comment lines."""
    kept: List[str] = []
    removed = 0
    index = 0
    while index < len(lines):
        match = _OWN_OLD_RE.match(lines[index])
        # Exact text: Ren'Py keeps repeated spaces in an "old" string.
        if match and unescape(match.group(1)) in shipped:
            while kept and (not kept[-1].strip() or kept[-1].startswith((' ', '\t'))
                            and kept[-1].lstrip().startswith('#')):
                kept.pop()
            index += 1
            while index < len(lines) and not lines[index].lstrip().startswith('new '):
                index += 1
            index += 1
            removed += 1
            continue
        kept.append(lines[index])
        index += 1

    # An empty "translate <lang> strings:" block does not parse.
    result: List[str] = []
    for position, line in enumerate(kept):
        if line.startswith('translate ') and line.rstrip().endswith(' strings:'):
            following = next((other for other in kept[position + 1:]
                              if other.strip() and not other.lstrip().startswith('#')), '')
            if not following.startswith((' ', '\t')):
                continue
        result.append(line)
    return result, removed


def _without_dialogue(lines: List[str], ids: Set[str]) -> Tuple[List[str], int]:
    """Cut ``translate <lang> <id>:`` blocks the game already has."""
    kept: List[str] = []
    removed = 0
    skipping = False
    for line in lines:
        if line.strip() and not line.startswith((' ', '\t')):
            match = _OWN_BLOCK_RE.match(line)
            skipping = bool(match) and match.group(1) in ids
            if skipping:
                removed += 1
                while kept and (not kept[-1].strip() or _SOURCE_COMMENT_RE.match(kept[-1])):
                    kept.pop()
                kept.append('')
        if not skipping:
            kept.append(line)
    return kept, removed


def drop_shipped_duplicate_strings(lang_dir: str, unescape) -> int:
    """Remove strings the game already translates from RenLocalizer's files."""
    from src.utils.encoding import read_text_safely, save_text_safely

    if not os.path.isdir(lang_dir):
        return 0
    shipped, shipped_ids = shipped_translation(lang_dir)
    if not shipped and not shipped_ids:
        return 0
    total = 0
    for root, _dirs, files in os.walk(lang_dir):
        for name in files:
            if not name.lower().endswith('.rpy'):
                continue
            path = Path(root) / name
            content = read_text_safely(path)
            if not any(header in content[:300] for header in _OWN_TL_HEADERS):
                continue
            lines, removed = _without_strings(content.lstrip('\ufeff').split('\n'), shipped, unescape)
            lines, removed_blocks = _without_dialogue(lines, shipped_ids)
            removed += removed_blocks
            if removed:
                save_text_safely(path, '\n'.join(lines), encoding='utf-8-sig', newline='\n')
                total += removed
    return total


def _trim_blank_lines(text: str) -> str:
    """Drop leading/trailing blank lines but keep the first line's indentation.

    ``str.strip()`` also removes the spaces in front of the first ``old "..."``
    line, which leaves it at column 0 under ``translate x strings:`` and Ren'Py
    refuses to parse the block.
    """
    lines = text.split('\n')
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return '\n'.join(lines).rstrip()


def merge_tl_content(existing_content: str, new_content: str, renpy_lang: str) -> str:
    """
    Merge newly generated TL content (dialogue blocks + strings block) into an existing TL file.
    Ensures dialogue blocks are placed with dialogue, and string entries are placed under strings:
    without creating duplicate 'translate <lang> strings:' headers, duplicate TLIDs, or duplicate strings.
    """
    strings_header = f"translate {renpy_lang} strings:"

    # Strip top comment headers from new_content
    new_lines = new_content.splitlines()
    body_lines = []
    in_header = True
    for line in new_lines:
        if in_header and (line.startswith('#') or not line.strip()):
            continue
        in_header = False
        body_lines.append(line)
    body_text = _trim_blank_lines('\n'.join(body_lines))
    if not body_text:
        return existing_content

    # Split new content into dialogue part and strings part
    new_strings_idx = body_text.find(strings_header)
    if new_strings_idx >= 0:
        new_dialogue = _trim_blank_lines(body_text[:new_strings_idx])
        new_strings = _trim_blank_lines(body_text[new_strings_idx + len(strings_header):])
    else:
        new_dialogue = _trim_blank_lines(body_text)
        new_strings = ""

    # Collect existing TLIDs from existing_content (excluding 'strings')
    existing_tlids = set(
        re.findall(rf'^\s*translate\s+{re.escape(renpy_lang)}\s+(\w+)\s*:', existing_content, re.MULTILINE)
    )
    existing_tlids.discard('strings')

    # Deduplicate new dialogue blocks: omit blocks whose TLID is already in existing_content
    new_dialogue_blocks = _extract_tl_dialogue_blocks(new_dialogue, renpy_lang)
    filtered_dialogue_parts = []
    seen_new_tlids = set(existing_tlids)
    for tlid, blk in new_dialogue_blocks:
        if tlid not in seen_new_tlids:
            seen_new_tlids.add(tlid)
            filtered_dialogue_parts.append(blk)
    filtered_new_dialogue = '\n\n'.join(filtered_dialogue_parts).strip()

    # Collect existing old "..." entries from existing strings section
    exist_strings_idx = existing_content.find(strings_header)
    existing_olds: Set[str] = set()
    if exist_strings_idx >= 0:
        existing_strings_part = existing_content[exist_strings_idx:]
    else:
        existing_strings_part = existing_content

    for m in re.finditer(r'^\s*old\s+(?P<q>["\'])(?P<text>(?:\\.|(?!(?P=q))[^\\])*)(?P=q)', existing_strings_part, re.MULTILINE):
        existing_olds.add(m.group('text'))

    # Deduplicate new string entries: omit entries whose old text is already in existing_content
    new_string_entries = _extract_tl_string_entries(new_strings)
    filtered_string_parts = []
    seen_new_olds = set(existing_olds)
    for old_text, entry_text in new_string_entries:
        if old_text not in seen_new_olds:
            seen_new_olds.add(old_text)
            filtered_string_parts.append(entry_text)
    filtered_new_strings = _trim_blank_lines('\n\n'.join(filtered_string_parts))

    # If no new dialogue or string entries survived deduplication, keep existing content
    if not filtered_new_dialogue and not filtered_new_strings:
        return existing_content

    if exist_strings_idx >= 0:
        before_strings = existing_content[:exist_strings_idx].rstrip()
        after_strings = existing_content[exist_strings_idx + len(strings_header):].rstrip()

        parts = [before_strings]
        if filtered_new_dialogue:
            parts.append(filtered_new_dialogue)
        parts.append(strings_header)
        if after_strings.strip():
            parts.append(_trim_blank_lines(after_strings))
        if filtered_new_strings:
            parts.append(filtered_new_strings)
        return '\n\n'.join(parts) + '\n'
    else:
        parts = [existing_content.rstrip()]
        if filtered_new_dialogue:
            parts.append(filtered_new_dialogue)
        if filtered_new_strings:
            parts.append(strings_header)
            parts.append(filtered_new_strings)
        return '\n\n'.join(parts) + '\n'
