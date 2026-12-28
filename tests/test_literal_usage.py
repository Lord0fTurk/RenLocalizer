# -*- coding: utf-8 -*-
"""The usage index: a lone word the project uses as a name is code, a word that is only shown stays text."""
from src.games.renpy.extract.literal_usage import (
    CODE_ROLES,
    WEAK_ROLES,
    UsageIndex,
    is_lone_token,
    scan_rpy_text,
    scan_rpyc_nodes,
)
from src.games.renpy.extract.parser import RenPyParser
from src.games.renpy.extract import rpyc_reader as rr
from src.utils.config import ConfigManager


def _roles(source, literal):
    index = UsageIndex()
    assert index.add_python(source)
    return set(index.roles(literal))


# --- roles found in Python ------------------------------------------------------------------------------
def test_python_roles_of_a_string():
    assert _roles('if state == "ready":\n    pass', "ready") == {"compare"}
    assert _roles('x = ("a", "b")\nif y in ("a", "b"):\n    pass', "b") == {"compare"}
    assert _roles('rooms["bathroom"] = 1', "bathroom") == {"subscript"}
    assert _roles('room_map = {"bathroom": 1}', "bathroom") == {"dict_key"}
    assert _roles('table.get("bathroom")', "bathroom") == {"subscript"}
    assert _roles('renpy.jump("bathroom")', "bathroom") == {"code_arg"}
    assert _roles('SetVariable("score", 1)', "score") == {"code_arg"}
    assert _roles('getattr(player, "score")', "score") == {"code_arg"}
    assert _roles('__slots__ = ("chars", "code")', "chars") == {"dunder"}


def test_plain_values_prove_nothing():
    assert _roles('names = ["bathroom", "kitchen"]\ntitle = "kitchen"', "kitchen") == set()
    assert _roles('renpy.notify("bathroom")', "bathroom") == set()


def test_non_python_is_ignored_and_indented_blocks_are_dedented():
    index = UsageIndex()
    assert index.add_python("this is (not python") is False
    assert index.add_python("    if x == 'ok':\n        pass") is True
    assert index.roles("ok") == {"compare"}


# --- roles found in .rpy lines ------------------------------------------------------------------------------
SCRIPT = '''\
label start:
    show eileen happy at left with dissolve
    scene bg bedroom
    $ mood = "calm"
    $ room_map["kitchen"] = 1
    jump finale
    call .sub
    if place == "garden":
        pass
    menu:
        "Go out" if flag == "outside":
            pass
screen status(msg):
    use gallery_tab
    textbutton "Open" action SetVariable("opened", True)
init python:
    def check(x):
        return x == "sleeping"
image logo = "logo.png"
define base = {"limit": 3}
'''


def test_rpy_lines_feed_names_and_python():
    index = UsageIndex()
    scan_rpy_text(SCRIPT, index)
    for word, role in [("start", "label"), ("finale", "label"), ("sub", "label"), ("eileen", "image"),
                       ("happy", "image"), ("bg", "image"), ("bedroom", "image"), ("status", "screen"),
                       ("gallery_tab", "screen"), ("logo", "image")]:
        assert role in index.roles(word), (word, role)
    assert "subscript" in index.roles("kitchen")
    assert "compare" in index.roles("garden") and "compare" in index.roles("outside")
    assert "code_arg" in index.roles("opened")
    assert "compare" in index.roles("sleeping")
    assert "dict_key" in index.roles("limit")
    assert index.roles("calm") == frozenset()          # a value only
    assert "dissolve" not in index.roles("with")        # transition words are not names


# --- roles found in compiled scripts ----------------------------------------------------------------------------
def test_rpyc_nodes_feed_names_and_code():
    jump = rr.FakeJump()
    jump.target = "finale"
    call = rr.FakeCall()
    call.label = "chapter_two"
    dynamic = rr.FakeJump()
    dynamic.target = "from_expression"
    dynamic.expression = True
    show = rr.FakeShow()
    show.imspec = (("eileen", "happy"), None, None, [], None, None, None)
    code = rr.FakePyCode()
    code.source = 'renpy.jump("elsewhere")\nif mood == "calm":\n    pass'
    expr = rr.FakePyExpr('phone["contacts"]')
    index = UsageIndex()
    scan_rpyc_nodes([jump, call, dynamic, show, [code, {"cond": expr}]], index)
    assert "label" in index.roles("finale") and "label" in index.roles("chapter_two")
    assert index.roles("from_expression") == frozenset()   # an expression, not a name
    assert "image" in index.roles("eileen") and "image" in index.roles("happy")
    assert "code_arg" in index.roles("elsewhere") and "compare" in index.roles("calm")
    assert "subscript" in index.roles("contacts")


def test_node_graphs_with_cycles_do_not_loop():
    first, second = rr.FakeJump(), rr.FakeJump()
    first.target, second.target = "a_label", "b_label"
    first.other, second.other = second, first
    index = UsageIndex()
    scan_rpyc_nodes([first], index)
    assert {"a_label", "b_label"} <= set(index._roles)


# --- the decision ----------------------------------------------------------------------------------------------
def test_lone_tokens():
    assert is_lone_token("bathroom") and is_lone_token("hall_2") and is_lone_token("auto-forward")
    assert not is_lone_token("Bathroom") and not is_lone_token("two words") and not is_lone_token("a.b")


def test_a_lone_word_used_as_a_name_is_skipped_unless_something_says_it_is_shown():
    index = UsageIndex()
    index.add_python('rooms = {"bathroom": 1}')
    assert index.should_skip("bathroom", "data_string")
    assert index.should_skip("bathroom", "python_string")
    assert not index.should_skip("bathroom", "menu")                       # a menu caption is shown
    assert not index.should_skip("bathroom", "ui")
    assert not index.should_skip("bathroom", "data_string", marked=True)   # _("bathroom"): the author said so
    assert not index.should_skip("bathroom", "data_string", speaker="e")
    assert not index.should_skip("Bathroom", "data_string")                # not a lone lowercase word
    assert not index.should_skip("bathroom upstairs", "data_string")
    assert not index.should_skip("kitchen", "data_string")                 # no evidence at all


def test_merely_compared_words_stay_text():
    index = UsageIndex()
    index.add_python('if button == "continue":\n    pass')
    assert "compare" in WEAK_ROLES and "compare" not in CODE_ROLES
    assert index.roles("continue") == {"compare"} and not index.is_code("continue")
    assert not index.should_skip("continue", "data_string")


def test_indexes_merge():
    first, second = UsageIndex(), UsageIndex()
    first.note("a", "label")
    second.note("a", "image")
    first.merge(second)
    assert first.roles("a") == {"label", "image"} and len(first) == 1


# --- end to end through extract_combined --------------------------------------------------------------------------
GAME = '''\
label start:
    $ rooms = {"bathroom": 1}
    $ places = ["bathroom", "kitchen"]
    e "Hello there, how are you today?"
    textbutton "kitchen" action NullAction()
    return
'''


def _extract(tmp_path, enabled=True):
    (tmp_path / "script.rpy").write_text(GAME, encoding="utf-8")
    config = ConfigManager()
    config.translation_settings.use_global_cache = False
    config.translation_settings.enable_usage_policy = enabled
    parser = RenPyParser(config)
    results = parser.extract_combined(str(tmp_path), include_rpy=True, include_rpyc=False)
    texts = {e["text"] for entries in results.values() for e in entries}
    return parser, texts


def test_extract_combined_leaves_out_words_the_project_uses_as_names(tmp_path):
    parser, texts = _extract(tmp_path)
    assert "Hello there, how are you today?" in texts
    assert "bathroom" not in texts
    assert "bathroom" in parser.last_usage_report["dropped_words"] or parser.last_usage_report["dropped_entries"] == 0


def test_the_policy_can_be_switched_off_for_diagnosis(tmp_path):
    parser, texts = _extract(tmp_path, enabled=False)
    assert parser.last_usage_report == {}
    assert "Hello there, how are you today?" in texts


def test_diagnostic_report_carries_usage_policy():
    from src.pipeline.diagnostics import DiagnosticReport
    report = DiagnosticReport()
    report.usage_policy = {'dropped_entries': 1, 'dropped_words': ['bathroom']}
    assert report.to_dict()['usage_policy']['dropped_words'] == ['bathroom']
