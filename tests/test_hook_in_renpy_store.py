# -*- coding: utf-8 -*-
"""The runtime hook runs in Ren'Py's store, where `dict`, `list` and `set` are
Ren'Py's own Revertable classes. json.loads() returns plain ones, so
isinstance(parsed, dict) is False there and the hook loaded nothing."""
import ast
import json
from types import SimpleNamespace

import pytest

from src.games.renpy.extract.deep_extraction import is_sentence_value
from src.games.renpy.extract.parser import RenPyParser
from src.games.renpy.write.runtime_hook_template import render_runtime_hook
from src.utils.config import ConfigManager


class RevertableDict(dict):
    pass


class RevertableList(list):
    pass


class RevertableSet(set):
    pass


def _python_blocks(rendered):
    """The bodies of the hook's `init ... python:` blocks, as Python source."""
    blocks = []
    for line in rendered.splitlines():
        if line.startswith("init ") and line.rstrip().endswith("python:"):
            blocks.append([])
        elif blocks and (line.startswith("    ") or not line.strip()):
            blocks[-1].append(line[4:])
    # `global` at the top of a block is fine in Ren'Py, and a no-op here.
    return ["\n".join(line for line in b if not line.startswith("global ")) for b in blocks]


@pytest.fixture
def hook(tmp_path):
    folder = tmp_path / "tl" / "turkish"
    folder.mkdir(parents=True)

    def load(translations):
        (folder / "strings.json").write_text(
            json.dumps({"translations": translations, "dynamic": {}}), encoding="utf-8")
        ns = {
            "dict": RevertableDict, "list": RevertableList, "set": RevertableSet,
            "config": SimpleNamespace(gamedir=str(tmp_path), say_menu_text_filter=None, replace_text=None,
                                      start_interact_callbacks=[], rtl=False),
            "renpy": SimpleNamespace(), "_preferences": SimpleNamespace(language="turkish"),
            "style": SimpleNamespace(),
        }
        for block in _python_blocks(render_runtime_hook("turkish")):
            ast.parse(block)
            exec(compile(block, "<hook>", "exec"), ns)
        return ns["config"].replace_text
    return load


def test_hook_loads_its_translations_with_renpys_own_dict(hook):
    replace = hook({"Find a job.": "Bir iş bul."})
    assert replace("Find a job.") == "Bir iş bul."
    assert replace("- Find a job.") == "- Bir iş bul."


def test_bullet_item_with_a_variable_is_translated(hook):
    replace = hook({
        "Enroll my [group!l] and myself into school.": "[group!l] ve kendimi okula yazdır.",
        "Visit all rooms ([seen]/4)": "Tüm odaları gez ([seen]/4)",
    })
    assert replace("- Enroll my roommates and myself into school.") == "- roommates ve kendimi okula yazdır."
    assert replace("- Visit all rooms (2/4)") == "- Tüm odaları gez (2/4)"


def test_bullet_item_does_not_match_a_template_without_enough_text(hook):
    replace = hook({"[a] of [b]": "[b] / [a]", "Lost [item] here today": "Bugün kaybedildi"})
    assert replace("- Two of them") == "- Two of them"
    # the translation dropped the variable: its value would vanish
    assert replace("- Lost keys here today") == "- Lost keys here today"


@pytest.mark.parametrize("value", [
    "Are you from the same town?",
    "{i}(Land rover??!){/i}",
    "And if that's what you think, how about you look around, you ignoramus?",
    "I came across something very interesting yesterday, so here it is",
    "Today was so embarrassing… I left early…",
])
def test_sentences_are_text(value):
    assert is_sentence_value(value)


@pytest.mark.parametrize("value", [
    "Alice", "Landlady", "Landlady's ex-husband", "Grandma's House Bar & Grill", "keyboard", "InfoWindow", "???",
    "images/Minigames/SP/pose 1.png", "", " +", "My Game_0_5", "https://example.com/some page.",
])
def test_names_and_identifiers_are_not(value):
    assert not is_sentence_value(value)


@pytest.mark.parametrize("statement", ["default", "define"])
@pytest.mark.parametrize("prefix", ["", "label a:\n\n    "])
def test_sentence_held_in_a_variable_is_extracted_with_deep_extraction_off(tmp_path, statement, prefix):
    """The app switches deep extraction off; a line stored in a variable and
    shown with "[line]" stayed in the original language."""
    game = tmp_path / "game"
    game.mkdir()
    indent = "    " if prefix else ""
    (game / "s.rpy").write_text(
        f'{prefix}{statement} line_1 = "Are you from the same town as me?"\n'
        f'{indent}{statement} hero = "Thomas"\n', encoding="utf-8")
    config = ConfigManager()
    config.translation_settings.enable_deep_extraction = False
    found = [e["text"] for entries in RenPyParser(config).extract_combined(str(game)).values() for e in entries]
    assert found == ["Are you from the same town as me?"]


@pytest.mark.parametrize("value, expected", [("Are you from the same town?", ["Are you from the same town?"]), ("Thomas", [])])
def test_compiled_script_gives_the_same_sentences(value, expected):
    from src.games.renpy.extract.rpyc_reader import ASTTextExtractor, FakeDefault

    config = ConfigManager()
    config.translation_settings.enable_deep_extraction = False
    extractor = ASTTextExtractor(config_manager=config)
    node = FakeDefault.__new__(FakeDefault)
    node.__dict__.update(varname="line_1", linenumber=3, code=SimpleNamespace(source=repr(value)))
    extractor._process_node(node, "")
    assert [e.text for e in extractor.extracted] == expected
