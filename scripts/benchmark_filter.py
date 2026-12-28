"""Speed baseline of the extraction filters on a real game's texts.

Read-only and offline. Corpora stay on the local machine (the tool prints only
truncated slow samples). Used to compare a redesigned filter with the current
one on the same texts:

    python scripts/benchmark_filter.py <game_dir> [--repeat 3] [--json out.json]

Reports, for the formatter's `_should_skip_translation` and the parser's
`is_meaningful_text`: total time, mean and percentile cost per text, split by
outcome (a text that passes every rule pays the most), the slowest texts, how
many regex calls and `re` cache lookups one pass makes, and how much a
per-text memo would save (the same strings repeat a lot in a game).
"""

from __future__ import annotations

import argparse
import cProfile
import json
import os
import pstats
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS.parent))
sys.path.insert(0, str(SCRIPTS))

import measure_filter  # noqa: E402  (sibling script: reuses its extraction)


def percentile(sorted_values: List[float], fraction: float) -> float:
    if not sorted_values:
        return 0.0
    index = min(len(sorted_values) - 1, int(round(fraction * (len(sorted_values) - 1))))
    return sorted_values[index]


def time_each(func: Callable[[str], Any], texts: List[str], accept: Callable[[Any], bool]) -> Dict[str, Any]:
    """Time every call on its own; keep the fastest of the passes per text."""
    best: List[int] = [0] * len(texts)
    outcome: List[bool] = [False] * len(texts)
    for index, text in enumerate(texts):
        started = time.perf_counter_ns()
        value = func(text)
        best[index] = time.perf_counter_ns() - started
        outcome[index] = accept(value)
    return {'ns': best, 'accepted': outcome}


def summarize(label: str, texts: List[str], runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    per_text = [min(run['ns'][i] for run in runs) for i in range(len(texts))]
    accepted = runs[0]['accepted']
    microseconds = sorted(value / 1000 for value in per_text)
    result: Dict[str, Any] = {
        'filter': label,
        'texts': len(texts),
        'total_ms': sum(per_text) / 1e6,
        'mean_us': statistics.fmean(per_text) / 1000 if per_text else 0.0,
        'p50_us': percentile(microseconds, 0.50),
        'p95_us': percentile(microseconds, 0.95),
        'p99_us': percentile(microseconds, 0.99),
        'max_us': microseconds[-1] if microseconds else 0.0,
    }
    for name, flag in (('accepted', True), ('rejected', False)):
        chosen = [per_text[i] for i in range(len(texts)) if accepted[i] is flag]
        result[f'{name}_count'] = len(chosen)
        result[f'{name}_mean_us'] = statistics.fmean(chosen) / 1000 if chosen else 0.0
    slow = sorted(range(len(texts)), key=lambda i: -per_text[i])[:5]
    result['slowest'] = [(round(per_text[i] / 1000, 1), len(texts[i]), texts[i][:50]) for i in slow]
    return result


def regex_calls(func: Callable[[str], Any], texts: List[str]) -> Dict[str, int]:
    """Count regex work in one pass: module-level re.* calls, `re._compile` lookups, Pattern methods."""
    profiler = cProfile.Profile()
    profiler.enable()
    for text in texts:
        func(text)
    profiler.disable()
    stats = pstats.Stats(profiler).stats
    counts = {'re_module_calls': 0, 're_compile_lookups': 0, 'pattern_method_calls': 0}
    for (filename, _line, name), (_cc, calls, _tt, _ct, _callers) in stats.items():
        normalized = filename.replace('\\', '/')
        if normalized.endswith('/re/__init__.py') or normalized.endswith('/re.py'):
            if name == '_compile':
                counts['re_compile_lookups'] += calls
            elif name in ('search', 'match', 'findall', 'sub', 'finditer', 'fullmatch', 'split'):
                counts['re_module_calls'] += calls
        elif name.startswith("<method '") and "of 're.Pattern' objects" in name:
            counts['pattern_method_calls'] += calls
    return counts


def memo_saving(func: Callable[[str], Any], texts: List[str]) -> Dict[str, float]:
    """Time of a whole pass with a dict memo versus none, on the same text order."""
    started = time.perf_counter()
    for text in texts:
        func(text)
    plain = time.perf_counter() - started
    memo: Dict[str, Any] = {}
    started = time.perf_counter()
    for text in texts:
        if text not in memo:
            memo[text] = func(text)
    memoized = time.perf_counter() - started
    return {
        'unique_texts': len(memo),
        'unique_ratio': len(memo) / max(len(texts), 1),
        'plain_ms': plain * 1000,
        'memo_ms': memoized * 1000,
    }


def print_summary(summary: Dict[str, Any]) -> None:
    print(f"\n== {summary['filter']}  ({summary['texts']} texts)")
    print(f"  total {summary['total_ms']:.1f} ms   mean {summary['mean_us']:.1f} us   "
          f"p50 {summary['p50_us']:.1f}   p95 {summary['p95_us']:.1f}   p99 {summary['p99_us']:.1f}   "
          f"max {summary['max_us']:.1f} us")
    print(f"  accepted: {summary['accepted_count']} texts, mean {summary['accepted_mean_us']:.1f} us"
          f"   rejected: {summary['rejected_count']} texts, mean {summary['rejected_mean_us']:.1f} us")
    for micro, length, preview in summary['slowest']:
        print(f'  slow: {micro:8.1f} us  len={length:<5} {preview!r}')


def main(argv: List[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument('game_dir', type=Path)
    args.add_argument('--repeat', type=int, default=3, help='passes per text; the fastest is kept')
    args.add_argument('--json', type=Path)
    options = args.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if not options.game_dir.is_dir():
        print(f'not a folder: {options.game_dir}', file=sys.stderr)
        return 2

    os.environ.setdefault('RENLOCALIZER_NO_KEYRING', '1')
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
    from src.games.renpy.extract.parser import RenPyParser
    from src.utils.config import ConfigManager

    entries = measure_filter.collect_entries(options.game_dir)
    texts = [entry.get('text') or '' for entry in entries if entry.get('text')]
    formatter = RenPyOutputFormatter()
    parser = RenPyParser(ConfigManager())
    subjects: List[Tuple[str, Callable[[str], Any], Callable[[Any], bool]]] = [
        ('formatter._should_skip_translation', formatter._should_skip_translation, lambda v: not v),
        ('parser.is_meaningful_text', parser.is_meaningful_text, lambda v: bool(v)),
    ]
    report: Dict[str, Any] = {'texts': len(texts), 'filters': []}
    for label, func, accept in subjects:
        for text in texts[:200]:  # warm-up: regex caches, lazy imports
            func(text)
        runs = [time_each(func, texts, accept) for _ in range(max(options.repeat, 1))]
        summary = summarize(label, texts, runs)
        summary['regex'] = regex_calls(func, texts)
        summary['memo'] = memo_saving(func, texts)
        report['filters'].append(summary)
        print_summary(summary)
        regex = summary['regex']
        print(f"  regex per text: re.* calls {regex['re_module_calls'] / len(texts):.1f}, "
              f"re._compile lookups {regex['re_compile_lookups'] / len(texts):.1f}, "
              f"Pattern method calls {regex['pattern_method_calls'] / len(texts):.1f}")
        memo = summary['memo']
        print(f"  unique texts {memo['unique_texts']} ({memo['unique_ratio']:.0%});  "
              f"pass {memo['plain_ms']:.1f} ms -> with memo {memo['memo_ms']:.1f} ms")
    if options.json:
        options.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
