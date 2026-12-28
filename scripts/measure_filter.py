"""Measure how well the extraction filters agree with a reference translation.

Read-only: nothing is written into the game folder and no translation engine
or network is used. The reference is a `tl/<lang>` folder the game ships (or
any other `translate` files); the tool never stores game text in this
repository, it only prints what it finds.

    python scripts/measure_filter.py <game_dir> [--reference <tl/lang dir>]
                                     [--json report.json] [--samples 8]

What it reports
  * kept / rejected entries and which filter rule rejected them (rule id)
  * with a reference: reference texts we do not produce ("missing") and the
    rule that rejects each, or "no rule rejects it" when extraction never saw it
  * with a reference: texts we produce that the reference does not have ("extra")
  * rejected entries that the reference does contain ("false rejects") per rule
  * time spent in each filter
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

_DIALOGUE_BLOCK = re.compile(
    r'translate \S+ \S+:\s*\n\s*(?:#[^\n]*\n\s*)*?#\s+(?:\S+ )?"((?:[^"\\]|\\.)*)"',
)
_OLD_STRING = re.compile(r'^\s+old "((?:[^"\\]|\\.)*)"', re.M)
_WORD = re.compile(r"[A-Za-zÀ-ɏ']{2,}")
_VAR = re.compile(r'\[[^\[\]]+\]')
_TAG = re.compile(r'\{[^{}]*\}')


def unescape(text: str) -> str:
    """Undo the escapes a translate file uses for a string literal."""
    return text.replace('\\n', '\n').replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')


def normalize(text: str) -> str:
    return unescape(text).strip()


def read_reference(root: Path) -> set:
    """Source texts of every dialogue block and `old` string under a tl folder."""
    texts: set = set()
    for path in sorted(root.rglob('*.rpy')):
        try:
            body = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        for match in _DIALOGUE_BLOCK.finditer(body):
            texts.add(normalize(match.group(1)))
        for match in _OLD_STRING.finditer(body):
            texts.add(normalize(match.group(1)))
    texts.discard('')
    return texts


def shape_of(text: str) -> str:
    """Coarse class of a text, used to group "extra" entries."""
    s = text.strip()
    if re.fullmatch(r'[A-Za-z0-9_]+(?:[._\-][A-Za-z0-9_]+)+', s) and ' ' not in s:
        return 'dotted/underscored key' if ('.' in s or '_' in s) else 'dashed key'
    if re.fullmatch(r'[a-z0-9_]+', s):
        return 'single lowercase token'
    core = _TAG.sub('', _VAR.sub('', s))
    words = _WORD.findall(core)
    if not words:
        return 'no words'
    if len(words) >= 3:
        return 'prose' + (' with variables' if _VAR.search(s) else '')
    return 'short text' + (' with variables' if _VAR.search(s) else '')


def collect_entries(game_dir: Path) -> List[Dict[str, Any]]:
    os.environ.setdefault('RENLOCALIZER_NO_KEYRING', '1')
    from src.games.renpy.extract.parser import RenPyParser
    from src.utils.config import ConfigManager

    config = ConfigManager()
    config.translation_settings.use_global_cache = False
    parser = RenPyParser(config)
    results = parser.extract_combined(str(game_dir), include_rpy=True, include_rpyc=True, include_deep_scan=False)
    return [entry for entries in results.values() for entry in entries]


def collect_tl_entries(tl_dir: Path, language: str) -> List[Dict[str, Any]]:
    """Entries the translate step sees: the generated `tl/<language>` files, parsed back."""
    os.environ.setdefault('RENLOCALIZER_NO_KEYRING', '1')
    from src.games.renpy.extract.tl_parser import TLParser

    entries: List[Dict[str, Any]] = []
    for tl_file in TLParser().parse_directory(str(tl_dir), language):
        for entry in tl_file.entries:
            entries.append({'text': entry.original_text, 'character': entry.character or ''})
    return entries


def classify(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Apply the translate-step filter to every entry and keep the reasons."""
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
    from src.games.renpy.extract.extraction import is_nontranslatable_identifier_entry

    formatter = RenPyOutputFormatter()
    kept: List[str] = []
    rejected: List[Tuple[str, str]] = []
    by_rule: Counter = Counter()
    started = time.perf_counter()
    for entry in entries:
        text = entry.get('text') or ''
        if not text:
            continue
        who = (entry.get('character') or '').strip()
        if is_nontranslatable_identifier_entry(entry):
            rejected.append((text, 'is_nontranslatable_identifier_entry'))
            by_rule['is_nontranslatable_identifier_entry'] += 1
            continue
        if who or entry.get('marked'):
            kept.append(text)
            continue
        rule = formatter.skip_reason(text)
        if rule:
            rejected.append((text, rule))
            by_rule[rule] += 1
        else:
            kept.append(text)
    traced_seconds = time.perf_counter() - started

    plain_started = time.perf_counter()
    for entry in entries:
        text = entry.get('text') or ''
        if text:
            formatter._should_skip_translation(text)
    plain_seconds = time.perf_counter() - plain_started
    return {
        'kept': kept,
        'rejected': rejected,
        'by_rule': by_rule,
        'formatter_seconds': plain_seconds,
        'traced_seconds': traced_seconds,
    }


def reject_reason(text: str) -> str:
    """Which filter rejects a reference text ("parse:..." / "fmt:..."), or "" when none does."""
    os.environ.setdefault('RENLOCALIZER_NO_KEYRING', '1')
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
    from src.games.renpy.extract.parser import RenPyParser
    from src.utils.config import ConfigManager

    cache = reject_reason.__dict__
    if 'parser' not in cache:
        cache['parser'] = RenPyParser(ConfigManager())
        cache['formatter'] = RenPyOutputFormatter()
    return cache['parser'].reject_reason(text) or cache['formatter'].skip_reason(text) or ''


def compare(kept: Iterable[str], rejected: List[Tuple[str, str]], reference: set, samples: int) -> Dict[str, Any]:
    ours = {normalize(text) for text in kept}
    blob = '\n'.join(ours)
    rejected_texts = {normalize(text): rule for text, rule in rejected}

    missing: List[Tuple[str, str]] = []
    covered_as_fragment = 0
    for text in sorted(reference):
        if text in ours:
            continue
        if text in blob:
            covered_as_fragment += 1
            continue
        rule = rejected_texts.get(text) or reject_reason(text) or 'no rule rejects it (never extracted)'
        missing.append((text, rule))

    extra = [text for text in ours if text not in reference]
    extra_shapes = Counter(shape_of(text) for text in extra)

    false_rejects: Dict[str, List[str]] = defaultdict(list)
    for text, rule in rejected_texts.items():
        if text in reference:
            false_rejects[rule].append(text)

    missing_rules = Counter(rule for _, rule in missing)
    words = lambda t: len(_WORD.findall(_TAG.sub('', _VAR.sub('', t))))
    return {
        'reference_texts': len(reference),
        'ours': len(ours),
        'matched': len(ours & reference),
        'covered_as_fragment': covered_as_fragment,
        'missing': len(missing),
        'missing_with_words': sum(1 for text, _ in missing if words(text) >= 2),
        'missing_by_rule': missing_rules,
        'missing_samples': [(t[:100], r) for t, r in missing if words(t) >= 2][:samples],
        'extra': len(extra),
        'extra_by_shape': extra_shapes,
        'extra_samples': {shape: [t[:80] for t in extra if shape_of(t) == shape][:samples] for shape in extra_shapes},
        'false_rejects': {rule: len(items) for rule, items in false_rejects.items()},
        'false_reject_samples': {rule: [t[:80] for t in items[:samples]] for rule, items in false_rejects.items()},
    }


def print_report(report: Dict[str, Any]) -> None:
    print(f"entries: {report['entries']}  kept: {report['kept']}  rejected: {report['rejected']}")
    print(f"formatter time: {report['formatter_seconds'] * 1000:.1f} ms "
          f"({report['formatter_us_per_text']:.1f} us/text)")
    print('\nrejections by rule:')
    for rule, count in report['rejected_by_rule'].most_common(15):
        print(f'  {count:6d}  {rule}')
    comparison = report.get('comparison')
    if not comparison:
        return
    print(f"\nreference texts: {comparison['reference_texts']}  ours: {comparison['ours']}  "
          f"matched: {comparison['matched']}  covered as fragment: {comparison['covered_as_fragment']}")
    print(f"missing: {comparison['missing']} ({comparison['missing_with_words']} with words)")
    for rule, count in comparison['missing_by_rule'].most_common(10):
        print(f'  {count:6d}  {rule}')
    for text, rule in comparison['missing_samples']:
        print(f'     - {text!r}  <- {rule}')
    print(f"\nextra (ours but not in reference): {comparison['extra']}")
    for shape, count in comparison['extra_by_shape'].most_common():
        print(f'  {count:6d}  {shape}')
    if comparison['false_rejects']:
        print('\nrejected entries the reference contains (false rejects):')
        for rule, count in sorted(comparison['false_rejects'].items(), key=lambda kv: -kv[1]):
            print(f'  {count:6d}  {rule}')
            for sample in comparison['false_reject_samples'][rule][:3]:
                print(f'          {sample!r}')


def main(argv: Optional[List[str]] = None) -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument('game_dir', type=Path)
    args.add_argument('--reference', type=Path, help='tl/<lang> folder to compare against')
    args.add_argument('--json', type=Path, help='write the full report here')
    args.add_argument('--samples', type=int, default=8)
    args.add_argument('--tl-dir', type=Path,
                      help='measure the translate-step filter on this generated game/tl folder instead of extraction')
    args.add_argument('--lang', help='language folder inside --tl-dir (required with --tl-dir)')
    options = args.parse_args(argv)
    if options.tl_dir and not options.lang:
        args.error('--tl-dir needs --lang')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    if not options.game_dir.is_dir():
        print(f'not a folder: {options.game_dir}', file=sys.stderr)
        return 2
    if options.tl_dir:
        entries = collect_tl_entries(options.tl_dir, options.lang)
    else:
        entries = collect_entries(options.game_dir)
    result = classify(entries)
    texts = [e.get('text') or '' for e in entries if e.get('text')]
    report: Dict[str, Any] = {
        'entries': len(entries),
        'kept': len(result['kept']),
        'rejected': len(result['rejected']),
        'rejected_by_rule': result['by_rule'],
        'formatter_seconds': result['formatter_seconds'],
        'formatter_us_per_text': result['formatter_seconds'] / max(len(texts), 1) * 1e6,
    }
    if options.reference:
        report['comparison'] = compare(result['kept'], result['rejected'],
                                       read_reference(options.reference), options.samples)
    print_report(report)
    if options.json:
        options.json.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=dict), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
