"""Every request carries the protection of its own game (src/games/guard.py)."""

import ast
import asyncio
import hashlib
import uuid
from pathlib import Path

import pytest

from src.editor.checks import find_problem
from src.games.guard import NoGuard
from src.games.renpy import syntax_guard as sg
from src.games.renpy.guard import RENPY_GUARD
from src.translation import TranslationEngine, TranslationRequest
from src.translation.ai_prompts import build_translation_prompt
from src.translation.services import BingTranslator

ROOT = Path(__file__).resolve().parent.parent

SAMPLES = [
    "Hello.", "", "   ", "[name]", "Hi [name]!", "Hi [player.name!t], welcome.", "{i}Really?{/i}",
    "{b}{i}Nested{/i}{/b} text", "{color=#ff0000}Red{/color} and [x]", "{#save}A", "Wait...{w=0.5} what?",
    "%(count)s items", "%d of %d", "100%% sure", "[[Shouting]", "[[a]] b", "{{literal}}", "\\[escaped\\]",
    "{size=+10}BIG{/size}", "{a=https://example.com}link{/a}", "[inventory[0]]", "{image=heart.png}",
    "Tom & Jerry", "5 < 10 > 2", "Line one\nline two", "{p}New paragraph", "[a][b][c]", "{i}[a]{/i}",
    "She said {i}no{/i}, then {b}yes{/b}.", "%s%s", "?A001? odd", "{rb}漢字{/rb}{rt}かんじ{/rt}", "【漢字｜かんじ】",
    "Ünïcödé [değişken]", "{cps=20}Slow{/cps}", "{nw}", "[x:.2f] km", "{font=DejaVuSans.ttf}F{/font}",
    "Unclosed {i}tag", "Closed tag{/i}",
]


@pytest.mark.parametrize("text", SAMPLES)
def test_renpy_guard_matches_the_old_functions(text, monkeypatch):
    # Tokens carry a random part; fix it so two calls can be compared.
    monkeypatch.setattr(sg.uuid, "uuid4", lambda: uuid.UUID(int=0xABCDEF << 104))
    g = RENPY_GUARD
    assert g.protect(text) == sg.protect_renpy_syntax(text)
    assert g.protect(text, "xml") == sg.protect_renpy_syntax_xml(text)
    html = sg.protect_renpy_syntax_html(text)
    assert g.protect(text, "html") == (html, {})
    assert g.restore(html, {}, "html") == sg.restore_renpy_syntax_html(html)
    for mode, protect, restore in (("token", sg.protect_renpy_syntax, sg.restore_renpy_syntax),
                                   ("xml", sg.protect_renpy_syntax_xml, sg.restore_renpy_syntax_xml)):
        protected, found = protect(text)
        assert g.restore(protected, found, mode) == restore(protected, found)
        assert g.missing("nothing", found) == sg.validate_translation_integrity("nothing", found)


class MarkGuard(NoGuard):
    """A made-up game whose only code is \\N, unknown to Ren'Py."""

    prompt_context = "a test game"
    token_marker = "MARK"

    def protect(self, text, mode="token"):
        return text.replace("\\N", "⟦MARK_0⟧"), ({"⟦MARK_0⟧": "\\N"} if "\\N" in text else {})


def test_two_guards_in_one_batch_do_not_mix(monkeypatch):
    async def echo(self, indices, texts, src, tgt, raw, errors):
        for i in indices:
            raw[i] = texts[i].replace("Hello", "Merhaba")

    monkeypatch.setattr(BingTranslator, "_translate_indices", echo)
    requests = [TranslationRequest(text, "en", "tr", TranslationEngine.BING, guard=guard)
                for text, guard in (("Hello [name]", RENPY_GUARD), ("Hello \\N", MarkGuard()))]
    results = asyncio.run(BingTranslator().translate_batch(requests))
    assert [r.translated_text for r in results] == ["Merhaba [name]", "Merhaba \\N"]


def test_a_request_without_a_guard_is_an_error():
    with pytest.raises(TypeError):
        TranslationRequest("Hello", "en", "tr", TranslationEngine.GOOGLE)


def test_no_guard_restores_and_checks_what_it_is_given():
    guard = NoGuard()
    assert guard.protect("Hi [name]") == ("Hi [name]", {})
    assert guard.restore("A ⟦G0⟧ b", {"⟦G0⟧": "Sword"}) == "A Sword b"
    assert guard.missing("A b", {"⟦G0⟧": "Sword"}) == ["Sword"]


def test_engines_do_not_import_a_game():
    offenders = []
    for path in (ROOT / "src" / "translation").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else \
                [a.name for a in node.names] if isinstance(node, ast.Import) else []
            offenders += [f"{path.name}:{node.lineno} {n}" for n in names
                          if n.startswith("src.games.") and n != "src.games.guard"]
    assert offenders == []


@pytest.mark.parametrize("fmt, xml, digest", [
    ("single", True, "d0134861102d8eca"),
    ("single", False, "68d81826bf798e60"),
    ("scene", True, "2d8e0af1f596dca6"),
    ("scene", False, "7a18d8fc7dc9763e"),
    ("xml", True, "64ae6b08c3742e85"),
    ("xml", False, "0083ef7f60c2e3b7"),
    ("json", True, "de37faf8994e630f"),
    ("json", False, "2552f2d4d575c67a"),
])
def test_renpy_prompt_is_unchanged(fmt, xml, digest):
    prompt = build_translation_prompt("English", "Turkish", fmt, xml, context=RENPY_GUARD.prompt_context)
    assert hashlib.sha256(prompt.encode()).hexdigest()[:16] == digest


def test_prompt_names_the_game_of_the_request():
    prompt = build_translation_prompt("English", "Turkish", "single", context="a Unity game")
    assert "You are localizing a Unity game from English into Turkish." in prompt
    assert "Ren'Py" not in prompt


def test_editor_uses_the_guard_of_its_game():
    from src.editor.checks import find_problem

    assert find_problem("Hi [name]", "Selam", RENPY_GUARD) == "placeholder_set_mismatch"
    assert find_problem("Hi [name]", "Selam", NoGuard()) is None


@pytest.mark.parametrize("original, translated", [
    ("Start", "[!!! Start !!!]"),
    ("Start", "Başla ["),
    ("He nodded.", "Başını salladı. [Not: onayladı]"),
    ("Hi [name]", "Selam [name] [çevirmen notu]"),
])
def test_a_bracket_the_original_does_not_have_is_refused(original, translated):
    """Ren'Py reads "[" as the start of a variable and stops the game when it cannot."""
    assert find_problem(original, translated, RENPY_GUARD) == "placeholder_set_mismatch"


@pytest.mark.parametrize("original, translated", [
    ("[Press Enter]", "[Enter'a bas]"),
    ("Hi [name]", "Selam [name]"),
    ("[items[0]] found", "[items[0]] bulundu"),
    ("[[SHOUTING LOUD]", "[[ÇOK BAĞIRIYOR]"),
    ("Save / S", "Kaydet [S]"),
])
def test_brackets_of_the_original_are_accepted(original, translated):
    assert find_problem(original, translated, RENPY_GUARD) is None
