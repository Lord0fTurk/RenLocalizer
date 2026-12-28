# -*- coding: utf-8 -*-
"""Text inside a creator-defined statement is a string, not a say statement with an id of its own."""
from src.games.renpy.extract.parser import RenPyParser

SCRIPT = '''\
label chat:
    phone discussion "ella_msg":
        time year 2024 month 6 day 5
        label "'ella' online" delay -1
        "mc" "Hey! Thanks for the morning!"
        "ella" "Almost done here! Here you go..."
        image "ella" "pilot_10_ella_sexy_msg_1"
    phone end discussion
    e "This one is a real say statement."
    if flag:
        e "So is this one inside an if."
    menu:
        "Pick me":
            e "And this inside a menu choice."
    phone_ella "Hello from a character variable."
    return
'''


def _entries(tmp_path):
    path = tmp_path / "script.rpy"
    path.write_text(SCRIPT, encoding="utf-8")
    return {e["text"]: e for e in RenPyParser(None).extract_text_entries(path)}


def test_body_lines_become_plain_strings(tmp_path):
    entries = _entries(tmp_path)
    for text in ("Hey! Thanks for the morning!", "Almost done here! Here you go..."):
        assert entries[text]["text_type"] == "string"
        assert not entries[text]["character"]


def test_real_say_statements_stay_dialogue(tmp_path):
    entries = _entries(tmp_path)
    for text in (
        "This one is a real say statement.",
        "So is this one inside an if.",
        "And this inside a menu choice.",
        "Hello from a character variable.",
    ):
        assert entries[text]["text_type"] == "dialogue", text
        assert entries[text]["character"], text


def test_custom_statement_scan_ignores_known_statements():
    parser = RenPyParser(None)
    lines = SCRIPT.split("\n")
    inside = parser._custom_statement_lines(lines)
    assert inside == {3, 4, 5, 6, 7}


def test_python_and_screen_blocks_are_not_custom():
    parser = RenPyParser(None)
    script = (
        "init python:\n"
        "    def f(x):\n"
        "        return x\n"
        "screen s():\n"
        "    vbox:\n"
        "        text \"hi\"\n"
        "label l:\n"
        "    e \"line\"\n"
    )
    assert parser._custom_statement_lines(script.split("\n")) == set()
