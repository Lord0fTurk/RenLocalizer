"""Per-rule contribution of the two extraction filters on a game's real texts.

Read-only and offline, like measure_filter.py. The filters stop at the first rule that
rejects a text, so a rule hidden behind an earlier one never shows up. Both filters are
rule registries now, so this tool asks each rule on its own (`matching_rules`) and reports,
per rule:

    hits     texts the rule would reject on its own merits
    first    texts it rejects today (no earlier rule got there first)
    sole     texts only this rule rejects (remove it and they would pass)
    shadow   hits - first: texts an earlier rule already rejects, and which one

and how the formatter relates to the parser (what the second filter adds).

    python scripts/rule_contribution.py <game_dir> [--tl-dir <game/tl> --lang <dir>]
                                        [--raw-strings <dir of .rpy>] [--reference <tl/lang dir>]
                                        [--json out.json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS.parent))
sys.path.insert(0, str(SCRIPTS))

import measure_filter  # noqa: E402  (sibling script: extraction and reference reading)


_BS = chr(92)
_NL = chr(10)
_LITERAL_RE = re.compile(
    '"((?:[^"' + _BS + _BS + _NL + ']|' + _BS + _BS + '.)*)"' + '|' + "'((?:[^'" + _BS + _BS + _NL + "]|" + _BS + _BS + ".)*)'"
)


def read_string_literals(root: Path) -> List[str]:
    """Every quoted string in the .rpy files under `root` (what the filters see before they decide)."""
    found: set = set()
    for path in sorted(root.rglob('*.rpy')):
        try:
            body = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        for match in _LITERAL_RE.finditer(body):
            text = match.group(1) if match.group(1) is not None else match.group(2)
            if text:
                found.add(measure_filter.unescape(text))
    return sorted(found)


def evaluate_formatter(texts: List[str], formatter: Any) -> List[List[str]]:
    """The formatter's rules are a registry, so each one is simply evaluated on its own."""
    return [formatter.matching_rules(text) for text in texts]


def evaluate_parser(texts: List[str], parser: Any) -> List[List[str]]:
    """Same for the parser filter: its steps run in order on one view, so later rules see the normalised text."""
    return [parser.matching_rules(text) for text in texts]


def summarize(label: str, ids: List[str], hits_per_text: List[List[str]], texts: List[str],
              reference: Optional[set]) -> Dict[str, Any]:
    hits: Counter = Counter()
    first: Counter = Counter()
    sole: Counter = Counter()
    shadowers: Dict[str, Counter] = defaultdict(Counter)
    false_first: Counter = Counter()
    for text, found in zip(texts, hits_per_text):
        for rule in found:
            hits[rule] += 1
        if not found:
            continue
        first[found[0]] += 1
        if len(found) == 1:
            sole[found[0]] += 1
        for later in found[1:]:
            shadowers[later][found[0]] += 1
        if reference is not None and measure_filter.normalize(text) in reference:
            false_first[found[0]] += 1
    rows = []
    for rule in ids:
        name = f'{label}:{rule}'
        top = shadowers[name].most_common(1)
        rows.append({
            'rule': name, 'hits': hits[name], 'first': first[name], 'sole': sole[name],
            'shadowed': hits[name] - first[name],
            'shadowed_by': top[0][0] if top and hits[name] - first[name] else '',
            'false_rejects': false_first[name],
        })
    return {'filter': label, 'rules': rows, 'rejected_texts': sum(1 for found in hits_per_text if found)}


def print_summary(summary: Dict[str, Any], total: int) -> None:
    rows = sorted(summary['rules'], key=lambda row: (-row['first'], -row['hits'], row['rule']))
    print(f"\n== {summary['filter']} filter: {summary['rejected_texts']} of {total} texts rejected by at least one rule")
    print(f"{'rule':44} {'hits':>6} {'first':>6} {'sole':>6} {'shadow':>6} {'wrong':>6}  shadowed by")
    for row in rows:
        print(f"{row['rule']:44} {row['hits']:6d} {row['first']:6d} {row['sole']:6d} "
              f"{row['shadowed']:6d} {row['false_rejects']:6d}  {row['shadowed_by']}")
    silent = [row['rule'] for row in rows if row['hits'] == 0]
    redundant = [row['rule'] for row in rows if row['hits'] and row['sole'] == 0]
    print(f"\nnever fire on this corpus ({len(silent)}): {', '.join(r.split(':', 1)[1] for r in silent)}")
    print(f"fire but never alone, so removable here without changing a decision ({len(redundant)}): "
          f"{', '.join(r.split(':', 1)[1] for r in redundant)}")


def layering(parser_hits: List[List[str]], formatter_hits: List[List[str]]) -> Dict[str, Any]:
    both = parser_only = formatter_only = neither = 0
    formatter_adds: Counter = Counter()
    parser_adds: Counter = Counter()
    for p, f in zip(parser_hits, formatter_hits):
        if p and f:
            both += 1
        elif p:
            parser_only += 1
            parser_adds[p[0]] += 1
        elif f:
            formatter_only += 1
            formatter_adds[f[0]] += 1
        else:
            neither += 1
    return {'both_reject': both, 'parser_only': parser_only, 'formatter_only': formatter_only,
            'neither': neither, 'parser_adds': parser_adds, 'formatter_adds': formatter_adds}


def main(argv: Optional[List[str]] = None) -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument('game_dir', type=Path)
    args.add_argument('--tl-dir', type=Path, help='also include the entries of this generated game/tl folder')
    args.add_argument('--lang', help='language folder inside --tl-dir')
    args.add_argument('--reference', type=Path, help='tl/<lang> folder; rejected texts it contains count as wrong')
    args.add_argument('--raw-strings', type=Path,
                      help='folder of .rpy files (for example decompiled scripts): add every quoted string in them')
    args.add_argument('--json', type=Path)
    options = args.parse_args(argv)
    if options.tl_dir and not options.lang:
        args.error('--tl-dir needs --lang')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if not options.game_dir.is_dir():
        print(f'not a folder: {options.game_dir}', file=sys.stderr)
        return 2

    os.environ.setdefault('RENLOCALIZER_NO_KEYRING', '1')
    from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
    from src.games.renpy.extract.parser import RenPyParser
    from src.games.renpy.extract.parser_rules import PARSER_RULES
    from src.utils.config import ConfigManager

    entries = measure_filter.collect_entries(options.game_dir)
    if options.tl_dir:
        entries += measure_filter.collect_tl_entries(options.tl_dir, options.lang)
    texts = {entry['text'] for entry in entries if entry.get('text')}
    if options.raw_strings:
        texts |= set(read_string_literals(options.raw_strings))
    texts = sorted(texts)
    reference = measure_filter.read_reference(options.reference) if options.reference else None

    formatter = RenPyOutputFormatter()
    parser = RenPyParser(ConfigManager())
    formatter_hits = evaluate_formatter(texts, formatter)
    parser_hits = evaluate_parser(texts, parser)

    report = {
        'texts': len(texts),
        'formatter': summarize('fmt', [i.split(':', 1)[1] for i in RenPyOutputFormatter.rule_ids()],
                               formatter_hits, texts, reference),
        'parser': summarize('parse', [i.split(':', 1)[1] for i in RenPyParser.rule_ids()],
                            parser_hits, texts, reference),
        'layering': layering(parser_hits, formatter_hits),
        'shared_steps': [list(rule.ids) for rule in PARSER_RULES if len(rule.ids) > 1],
    }
    print(f"{len(texts)} distinct texts")
    print_summary(report['formatter'], len(texts))
    print_summary(report['parser'], len(texts))
    if report['shared_steps']:
        groups = '; '.join('/'.join(i.split(':', 1)[1] for i in ids) for ids in report['shared_steps'])
        print()
        print('note: these parser rules share one step; a later id is counted only when the earlier ids of the')
        print('same step did not fire, so its hits are a lower bound: ' + groups)
    layer = report['layering']
    print(f"\nlayering: both reject {layer['both_reject']}, parser only {layer['parser_only']}, "
          f"formatter only {layer['formatter_only']}, neither {layer['neither']}")
    print('  what the formatter adds on top of the parser:', layer['formatter_adds'].most_common(8))
    print('  what the parser rejects that the formatter would keep:', layer['parser_adds'].most_common(8))
    if options.json:
        options.json.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=dict), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
