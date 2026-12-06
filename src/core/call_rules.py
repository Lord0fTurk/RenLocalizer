"""Which argument of which function call is text, and which is code.

Ren'Py games hand text to the screen through function calls (`renpy.notify("Saved")`,
`Tooltip("Hello")`) and hand names to the engine the same way (`renpy.jump("next")`).
A string's shape cannot tell the two apart; its position in the call can. This module
holds that knowledge as data, in one table, instead of the three hard-coded copies the
extractors used to carry.

A rule is written in a small notation (one rule per line, `#` starts a comment):

    Quest: 1, 2, 3        # arguments 1, 2 and 3 (counted from 1) are text
    ui_btn: hint=         # the keyword argument `hint` is text
    show_msg: 1, title=   # both
    !renpy.jump: 1        # a leading ! marks CODE positions: never translate them
    *.notify: 1           # any receiver, same as plain `notify`

A name without a dot matches the last part of any call (`notify` matches
`renpy.notify(...)` and `phone.notify(...)`); a dotted name must match in full.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

# What the caller does with a matched argument.
KIND_STRING = 'string'        # a plain string constant
KIND_FSTRING = 'fstring'      # an f-string (the caller reconstructs the template)
KIND_MENU_ITEMS = 'menu_items'  # [("caption", value), ...]: the first item of each tuple is text


@dataclass(frozen=True)
class CallRule:
    """One function (or several names that behave alike) and its text/code positions."""

    names: Tuple[str, ...]
    positions: Tuple[int, ...] = ()        # 0-based positional arguments that are text
    keywords: Tuple[str, ...] = ()         # keyword arguments that are text
    all_positions: bool = False            # every positional argument is text
    code_positions: Tuple[int, ...] = ()   # 0-based positional arguments that are code
    context: str = ''                      # {name} / {keyword} are filled in
    text_type: str = 'ui_arg'
    extended: bool = False                 # only with the "extended API" extraction option
    menu_items: bool = False               # positions hold a list of (caption, value) tuples
    source: str = 'built-in'

    @property
    def is_code_rule(self) -> bool:
        return bool(self.code_positions) and not (self.positions or self.keywords or self.all_positions)


@dataclass(frozen=True)
class TextArg:
    """A call argument the rules say is text."""

    node: ast.expr
    kind: str
    context: str
    text_type: str
    rule: CallRule


def call_names(call: ast.Call) -> Tuple[str, str]:
    """(dotted name, last part) of the called function; ("", "") when it is not a plain name chain."""
    parts: List[str] = []
    node = call.func
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    elif parts:
        # something like get_thing().notify(...): only the last part is known
        return parts[0], parts[0]
    else:
        return '', ''
    parts.reverse()
    return '.'.join(parts), parts[-1]


def _string_constant(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


# --- the built-in table ------------------------------------------------------------------------------
# Moved here from three places in the extractors; the behaviour is the same unless a comment says otherwise.
BUILTIN_RULES: Tuple[CallRule, ...] = (
    # Translation helpers: every argument is text.
    CallRule(('_', '__', 'p'), all_positions=True, text_type='call_arg'),
    # First argument is text.
    CallRule(('notify', 'renpy.notify', 'Confirm', 'Notify', 'MouseTooltip', 'ui.text', 'ui.textbutton', 'ui.label'),
             positions=(0,), context='call:{name}', text_type='ui_arg'),
    CallRule(('input', 'renpy.input'), positions=(0,), keywords=('prompt',), context='input_prompt', text_type='ui_arg'),
    CallRule(('renpy.say',), positions=(1,), context='say_what', text_type='dialogue'),
    CallRule(('achievement.register',), keywords=('title', 'description'), context='achievement_{keyword}',
             text_type='ui_string'),
    CallRule(('Tooltip',), positions=(0,), context='tooltip', text_type='ui_string'),
    # "Extended API" coverage (deep extraction option).
    CallRule(('QuickSave',), keywords=('message',), context='QuickSave.message', text_type='ui_string', extended=True),
    CallRule(('CopyToClipboard',), positions=(0,), context='CopyToClipboard', text_type='ui_string', extended=True),
    CallRule(('FilePageNameInputValue',), keywords=('pattern', 'auto', 'quick'), context='FilePageName.{keyword}',
             text_type='ui_string', extended=True),
    CallRule(('narrator',), positions=(0,), context='narrator', text_type='dialogue', extended=True),
    CallRule(('renpy.display_notify',), positions=(0,), context='display_notify', text_type='ui_arg', extended=True),
    CallRule(('renpy.display_menu',), positions=(0,), context='display_menu.caption', text_type='menu_choice',
             extended=True, menu_items=True),
    CallRule(('renpy.confirm',), positions=(0,), context='renpy.confirm', text_type='ui_arg', extended=True),
    # Code positions: these arguments name labels, images and variables, never text.
    CallRule(('renpy.jump', 'renpy.call', 'renpy.show', 'renpy.hide', 'renpy.scene', 'renpy.show_screen',
              'renpy.hide_screen', 'renpy.call_screen', 'renpy.call_in_new_context', 'renpy.with_statement',
              'renpy.music.play', 'renpy.music.queue', 'renpy.sound.play'),
             code_positions=(0,)),
    CallRule(('SetVariable', 'SetField', 'SetDict', 'ToggleVariable', 'ToggleField', 'ToggleDict',
              'SetScreenVariable', 'ToggleScreenVariable', 'Jump', 'Call', 'Show', 'Hide', 'ShowMenu',
              'Play', 'Queue', 'Stop', 'Function'),
             code_positions=(0,)),
)


class CallRuleTable:
    """Looks calls up in a list of rules (built-in first, then the user's; the later rule wins)."""

    def __init__(self, rules: Sequence[CallRule] = BUILTIN_RULES) -> None:
        self.rules: Tuple[CallRule, ...] = tuple(rules)
        self._by_name: Dict[str, List[CallRule]] = {}
        for rule in self.rules:
            for name in rule.names:
                self._by_name.setdefault(name, []).append(rule)

    def with_rules(self, extra: Iterable[CallRule]) -> 'CallRuleTable':
        return CallRuleTable(tuple(self.rules) + tuple(extra))

    def rules_for(self, call: ast.Call) -> List[CallRule]:
        """Rules that apply to this call: a dotted name beats the bare last part."""
        dotted, last = call_names(call)
        if not dotted:
            return []
        found: List[CallRule] = []
        for key in ((dotted, last) if dotted != last else (dotted,)):
            for rule in self._by_name.get(key, ()):
                if not any(rule is seen for seen in found):  # one rule can list both names
                    found.append(rule)
        return found

    def text_args(self, call: ast.Call, extended: bool = True) -> Iterator[TextArg]:
        """The arguments of `call` that are text, with the context and type to record them under."""
        dotted, last = call_names(call)
        for rule in self.rules_for(call):
            if rule.extended and not extended:
                continue
            if not (rule.positions or rule.keywords or rule.all_positions):
                continue
            name = dotted if dotted.startswith('renpy.') or dotted in rule.names else last
            context = rule.context.format(name=name, keyword='{keyword}')
            if rule.all_positions:
                for arg in call.args:
                    yield from self._arg(arg, rule, context)
            for index in rule.positions:
                if index < len(call.args):
                    yield from self._arg(call.args[index], rule, context)
            for keyword in call.keywords:
                if keyword.arg in rule.keywords:
                    yield from self._arg(keyword.value, rule, context.replace('{keyword}', keyword.arg))

    @staticmethod
    def _arg(arg: ast.expr, rule: CallRule, context: str) -> Iterator[TextArg]:
        if rule.menu_items:
            if isinstance(arg, ast.List):
                for element in arg.elts:
                    if isinstance(element, ast.Tuple) and element.elts and _string_constant(element.elts[0]):
                        yield TextArg(element.elts[0], KIND_STRING, context, rule.text_type, rule)
            return
        if _string_constant(arg):
            yield TextArg(arg, KIND_STRING, context, rule.text_type, rule)
        elif isinstance(arg, ast.JoinedStr) and rule.all_positions:
            yield TextArg(arg, KIND_FSTRING, context, rule.text_type, rule)

    def code_args(self, call: ast.Call) -> List[ast.expr]:
        """The arguments of `call` that are code (jump targets, variable names...)."""
        found: List[ast.expr] = []
        for rule in self.rules_for(call):
            for index in rule.code_positions:
                if index < len(call.args):
                    found.append(call.args[index])
        return found

    def is_code_call(self, name: str) -> bool:
        """True when `name` (dotted or bare) only has code positions, so its strings are never text."""
        rules = self._by_name.get(name, ())
        return bool(rules) and all(rule.is_code_rule for rule in rules)

    def legacy_map(self, extended: bool = True) -> Dict[str, Dict[str, List]]:
        """`{name: {'pos': [...], 'kw': [...]}}` for the text rules, the shape `get_merged_text_calls` returns.

        Code rules and "every argument" rules are left out: the callers of this map take a
        listed name as "its text arguments are at these positions"."""
        table: Dict[str, Dict[str, List]] = {}
        for rule in self.rules:
            if rule.extended and not extended:
                continue
            if rule.all_positions or not (rule.positions or rule.keywords):
                continue
            for name in rule.names:
                entry = table.setdefault(name, {'pos': [], 'kw': []})
                entry['pos'] = sorted(set(entry['pos']) | set(rule.positions))
                entry['kw'] = sorted(set(entry['kw']) | set(rule.keywords))
        return table


# --- the notation -----------------------------------------------------------------------------------
_NAME_RE = re.compile(r'^(?:\*\.)?[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$')
_KEYWORD_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=$')


def parse_rules(text: str) -> Tuple[List[CallRule], List[Tuple[int, str]]]:
    """Read rules written in the notation above: (rules, [(line number, message), ...])."""
    rules: List[CallRule] = []
    errors: List[Tuple[int, str]] = []
    seen: Dict[Tuple[bool, str], int] = {}
    for number, raw in enumerate((text or '').splitlines(), start=1):
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        is_code = line.startswith('!')
        if is_code:
            line = line[1:].strip()
        if ':' not in line:
            errors.append((number, "expected 'name: positions'"))
            continue
        name, _, items = line.partition(':')
        name = name.strip()
        if not _NAME_RE.match(name):
            errors.append((number, f"'{name}' is not a function name"))
            continue
        if name.startswith('*.'):
            name = name[2:]
        positions: List[int] = []
        keywords: List[str] = []
        valid = True
        for item in (part.strip() for part in items.split(',')):
            if not item:
                continue
            if item.isdigit() and int(item) >= 1:
                positions.append(int(item) - 1)
            elif _KEYWORD_RE.match(item):
                keywords.append(item[:-1])
            else:
                errors.append((number, f"'{item}' is neither a position (1, 2, ...) nor a keyword (name=)"))
                valid = False
        if not valid:
            continue
        if not positions and not keywords:
            errors.append((number, 'no position or keyword given'))
            continue
        if is_code and keywords:
            errors.append((number, 'a ! rule takes positions only'))
            continue
        key = (is_code, name)
        if key in seen:
            errors.append((number, f"'{name}' is already defined on line {seen[key]}"))
            continue
        seen[key] = number
        positions = sorted(set(positions))
        if is_code:
            rules.append(CallRule((name,), code_positions=tuple(positions), source='user'))
        else:
            rules.append(CallRule((name,), positions=tuple(positions), keywords=tuple(sorted(set(keywords))),
                                  context='call:{name}', text_type='ui_arg', source='user'))
    # a position that is both text and code makes no sense
    text_by_name = {name: set(rule.positions) for rule in rules if not rule.is_code_rule for name in rule.names}
    for rule in rules:
        if rule.is_code_rule:
            for name in rule.names:
                clash = text_by_name.get(name, set()) & set(rule.code_positions)
                if clash:
                    errors.append((seen[(True, name)], f"'{name}' marks position {sorted(p + 1 for p in clash)} as text and code"))
    return rules, errors


BUILTIN_TABLE = CallRuleTable()


def parse_call(source: str) -> Optional[ast.Call]:
    """The call expression of a one-line statement such as `$ renpy.notify("Hi")`, or None."""
    snippet = source.strip().lstrip('$').strip()
    try:
        tree = ast.parse(snippet, mode='eval')
    except SyntaxError:
        return None
    return tree.body if isinstance(tree.body, ast.Call) else None
