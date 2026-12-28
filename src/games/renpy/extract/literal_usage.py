"""Where else is this string used? (the usage index)

A lone lowercase word such as `bathroom` can be a button label or a name the code
looks things up by. Its shape cannot say which; the rest of the game can. This module
reads every piece of code in a project once and records, for each string literal, the
roles it plays: used as a dictionary key or table index, passed to `jump` or `SetVariable`,
named as a label, an image or a screen. A word that plays one of those roles is a name the
code looks things up by: sending it for translation only wastes a request (or, in the
runtime-hook mode, rewrites a lookup), so it is left alone. A word that is merely compared,
or only ever appears as a value, stays text.

The index is built from three feeds that share `UsageIndex`:
  * `add_python`      Python source (a `$` line, a python block, a condition, an action)
  * `scan_rpy_text`   the lines of a `.rpy` script
  * `scan_rpyc_nodes` the node tree of a compiled `.rpyc` script
"""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Set

from src.games.renpy.extract.call_rules import BUILTIN_TABLE, CallRuleTable

# Roles that make a string code. Anything else (a plain value, a list item) proves nothing.
CODE_ROLES: FrozenSet[str] = frozenset({
    'code_arg',        # first argument of jump/call/show/SetVariable..., or the name in getattr()
    'subscript',       # table["x"], table.get("x")
    'dict_key',        # {"x": ...}
    'label',           # label x / jump x / call x
    'image',           # image x / show x / scene x / hide x
    'screen',          # screen x / use x / show screen x
    'dunder',          # __slots__ = ("x", ...)
})

# Recorded but not enough on its own: `state == "continue"` compares a value, and a value can also be
# a label the player reads ("continue" is a button in one of the test games). Ren'Py translates text
# when it is shown, never the Python value, so a word that is merely compared stays translatable.
WEAK_ROLES: FrozenSet[str] = frozenset({'compare'})

# A lone word like the ones whose role is in doubt.
_TOKEN_RE = re.compile(r'^[a-z][a-z0-9_\-]*$')

# Entry kinds whose position already says "this is shown to the player": the index never overrules them.
DISPLAY_TYPES = frozenset({
    'dialogue', 'narration', 'extend', 'bubble_dialogue', 'nvl_dialogue', 'menu', 'menu_choice', 'ui', 'ui_arg',
    'ui_action', 'ui_string', 'button', 'tooltip', 'screen_text', 'say_what', 'call_arg', 'translate',
})

_ACCESSORS = frozenset({'get', 'pop', 'setdefault', 'index', 'count', 'remove'})
_ATTRIBUTE_CALLS = frozenset({'getattr', 'hasattr', 'setattr', 'delattr'})
_IMAGE_STOP = frozenset({'at', 'with', 'as', 'behind', 'onlayer', 'zorder', 'expression', 'if', 'in', 'while'})


def is_lone_token(text: str) -> bool:
    return bool(_TOKEN_RE.match((text or '').strip()))


def _constant_str(node: Optional[ast.AST]) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


class UsageIndex:
    """String literal -> the set of roles it plays in the project."""

    def __init__(self, table: CallRuleTable = BUILTIN_TABLE) -> None:
        self._table = table
        self._roles: Dict[str, Set[str]] = {}

    # -- recording ---------------------------------------------------------------------------------
    def note(self, literal: str, role: str) -> None:
        if literal:
            self._roles.setdefault(literal, set()).add(role)

    def add_name(self, name: str, role: str) -> None:
        """A label, image, screen or jump target written as a name, not a string."""
        if name:
            self.note(name, role)

    def add_python(self, source: str) -> bool:
        """Record the roles of every string literal in `source`; False when it is not Python."""
        if not source or not source.strip():
            return False
        code = textwrap.dedent(source)
        tree: Optional[ast.AST] = None
        for mode in ('exec', 'eval'):
            try:
                tree = ast.parse(code, mode=mode)
                break
            except (SyntaxError, ValueError, RecursionError):
                continue
        if tree is None:
            return False
        self._visit(tree)
        return True

    def merge(self, other: 'UsageIndex') -> None:
        for literal, roles in other._roles.items():
            self._roles.setdefault(literal, set()).update(roles)

    # -- reading -----------------------------------------------------------------------------------
    def roles(self, literal: str) -> FrozenSet[str]:
        return frozenset(self._roles.get(literal, ()))

    def code_roles(self, literal: str) -> FrozenSet[str]:
        return self.roles(literal) & CODE_ROLES

    def is_code(self, literal: str) -> bool:
        return bool(self._roles.get(literal, set()) & CODE_ROLES)

    def __len__(self) -> int:
        return len(self._roles)

    def should_skip(self, text: str, text_type: str = '', speaker: str = '', marked: bool = False) -> bool:
        """True for a lone word that the project uses as code and that nothing says is shown text."""
        if marked or (speaker or '').strip() or text_type in DISPLAY_TYPES:
            return False
        stripped = (text or '').strip()
        return is_lone_token(stripped) and self.is_code(stripped)

    # -- Python analysis ----------------------------------------------------------------------------
    def _visit(self, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                for operand in [node.left, *node.comparators]:
                    self._constants(operand, 'compare')
            elif isinstance(node, ast.Subscript):
                self._constants(node.slice, 'subscript')
            elif isinstance(node, ast.Dict):
                for key in node.keys:
                    self._constants(key, 'dict_key')
            elif isinstance(node, ast.Call):
                self._call(node)
            elif isinstance(node, ast.Assign):
                self._dunder(node)

    def _constants(self, node: Optional[ast.AST], role: str) -> None:
        """The string in `node`, or the strings of a literal tuple/list/set (`x in ("a", "b")`)."""
        text = _constant_str(node)
        if text is not None:
            self.note(text, role)
        elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            for element in node.elts:
                text = _constant_str(element)
                if text is not None:
                    self.note(text, role)

    def _call(self, call: ast.Call) -> None:
        for arg in self._table.code_args(call):
            self._constants(arg, 'code_arg')
        func = call.func
        name = func.id if isinstance(func, ast.Name) else (func.attr if isinstance(func, ast.Attribute) else '')
        if name in _ATTRIBUTE_CALLS and len(call.args) >= 2:
            self._constants(call.args[1], 'code_arg')
        elif name in _ACCESSORS and isinstance(func, ast.Attribute) and call.args:
            self._constants(call.args[0], 'subscript')

    def _dunder(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id.startswith('__') and target.id.endswith('__'):
                self._constants(node.value, 'dunder')


# --- .rpy text ----------------------------------------------------------------------------------------
_NAME = r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*'
_LABEL_RE = re.compile(r'^\s*label\s+(\.?' + _NAME + r')')
_JUMP_RE = re.compile(r'^\s*(?:jump|call)\s+(?!screen\b|expression\b)(\.?' + _NAME + r')')
_SCREEN_DEF_RE = re.compile(r'^\s*screen\s+(' + _NAME + r')')
_SCREEN_USE_RE = re.compile(r'^\s*(?:(?:show|call|hide)\s+screen|use)\s+(' + _NAME + r')')
_IMAGE_DEF_RE = re.compile(r'^\s*image\s+(.+?)\s*[=:]')
_IMAGE_USE_RE = re.compile(r'^\s*(?:show|scene|hide)\s+(?!screen\b|expression\b)(.+)$')
_PYTHON_BLOCK_RE = re.compile(r'^\s*(?:init(?:\s+-?\d+)?\s+)?python(?:\s+\w+)*\s*(?:in\s+\w+)?\s*:\s*$')
_CONDITION_RE = re.compile(r'^\s*(?:if|elif|while|showif)\s+(.+?)\s*:\s*(?:#.*)?$')
_DEFINE_RE = re.compile(r'^\s*(?:define|default)\s+(?:-?\d+\s+)?(.+)$')
_ACTION_RE = re.compile(r'(?:^|\s)(?:action|hovered|unhovered|sensitive|selected)\s+(.+)$')
_MENU_CONDITION_RE = re.compile(r'^\s*(?:"[^"]*"|\'[^\']*\')\s+if\s+(.+?)\s*:\s*$')


def _image_words(spec: str) -> Iterable[str]:
    for word in re.split(r'[\s,]+', spec.strip()):
        if not word or word in _IMAGE_STOP or not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', word):
            if word in _IMAGE_STOP:
                break
            continue
        yield word


def _add_expression_prefix(index: 'UsageIndex', expression: str) -> None:
    """Record the longest leading part of `expression` that is Python (a screen property may follow it)."""
    words = expression.split()
    for count in range(len(words), max(len(words) - 6, 0), -1):
        if index.add_python(' '.join(words[:count])):
            return


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(' \t'))


def scan_rpy_text(text: str, index: UsageIndex) -> None:
    """Feed the roles found in the lines of one `.rpy` script into `index`."""
    lines = text.splitlines()
    position = 0
    while position < len(lines):
        line = lines[position]
        stripped = line.strip()
        position += 1
        if not stripped or stripped.startswith('#'):
            continue
        if _PYTHON_BLOCK_RE.match(line):
            base = _indent(line)
            block: List[str] = []
            while position < len(lines):
                follower = lines[position]
                if follower.strip() and _indent(follower) <= base:
                    break
                block.append(follower)
                position += 1
            index.add_python('\n'.join(block))
            continue
        if stripped.startswith('$'):
            index.add_python(stripped[1:].strip())
            continue
        match = _LABEL_RE.match(line)
        if match:
            index.add_name(match.group(1).lstrip('.'), 'label')
            continue
        match = _JUMP_RE.match(line)
        if match:
            index.add_name(match.group(1).lstrip('.'), 'label')
            continue
        match = _SCREEN_USE_RE.match(line) or _SCREEN_DEF_RE.match(line)
        if match:
            index.add_name(match.group(1), 'screen')
            continue
        match = _IMAGE_DEF_RE.match(line)
        if match:
            for word in _image_words(match.group(1)):
                index.add_name(word, 'image')
            continue
        match = _IMAGE_USE_RE.match(line)
        if match:
            for word in _image_words(match.group(1)):
                index.add_name(word, 'image')
            continue
        for pattern in (_CONDITION_RE, _MENU_CONDITION_RE, _DEFINE_RE):
            match = pattern.match(line)
            if match:
                index.add_python(match.group(1))
                break
        else:
            match = _ACTION_RE.search(line)
            if match:
                _add_expression_prefix(index, match.group(1))


# --- .rpyc node trees ----------------------------------------------------------------------------------
_NAME_ATTRIBUTES = {
    'FakeLabel': (('name', 'label'),),
    'FakeJump': (('target', 'label'),),
    'FakeCall': (('label', 'label'),),
    'FakeImage': (('imgname', 'image'),),
    'FakeScreen': (('name', 'screen'),),
    'FakeSLScreen': (('name', 'screen'),),
    'FakeSLUse': (('target', 'screen'),),
}


def _walk_graph(root: Any, visit) -> None:
    seen: Set[int] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None or isinstance(node, (int, float, bool, bytes)):
            continue
        if id(node) in seen:
            continue
        seen.add(id(node))
        visit(node)
        if isinstance(node, str):
            continue
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, (list, tuple, set, frozenset)):
            stack.extend(node)
        elif hasattr(node, '__dict__'):
            stack.extend(vars(node).values())


def scan_rpyc_nodes(nodes: Any, index: UsageIndex) -> None:
    """Feed the roles found in a compiled script's node tree into `index`."""

    def visit(node: Any) -> None:
        kind = type(node).__name__
        if kind == 'FakePyExpr':
            index.add_python(str(node))
            return
        if isinstance(node, str):
            return
        source = getattr(node, 'source', None)
        if kind == 'FakePyCode' and isinstance(source, str):
            index.add_python(source)
        if kind in ('FakeJump', 'FakeCall') and getattr(node, 'expression', False):
            return  # the target is an expression, not a name
        for attribute, role in _NAME_ATTRIBUTES.get(kind, ()):
            value = getattr(node, attribute, None)
            for word in ((value,) if isinstance(value, str) else (value if isinstance(value, (list, tuple)) else ())):
                if isinstance(word, str):
                    index.add_name(word.lstrip('.'), role)
        if kind == 'FakeScreen':
            screen_name = getattr(getattr(node, 'screen', None), 'name', None)
            if isinstance(screen_name, str):
                index.add_name(screen_name, 'screen')
        if kind in ('FakeShow', 'FakeScene', 'FakeHide'):
            imspec = getattr(node, 'imspec', None)
            names = imspec[0] if isinstance(imspec, (list, tuple)) and imspec else ()
            if isinstance(names, (list, tuple)):
                for word in names:
                    if isinstance(word, str):
                        index.add_name(word, 'image')

    _walk_graph(nodes, visit)
