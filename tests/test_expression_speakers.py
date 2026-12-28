"""Speakers written as an expression, very short spoken lines, hidden labels."""
import hashlib

import pytest

from src.games.renpy.extract.output_formatter import format_renpy_speaker
from src.games.renpy.extract.parser import RenPyParser
from src.games.renpy.extract.extraction import generate_native_tlid_content
from src.games.renpy.extract.tl_parser import TLParser
from src.utils.config import ConfigManager

SCRIPT = '''label day1:
    Character("???", kind=eve) "Sure thing."
    Character(_("Waitress"), color=get("a")) "Hello, ladies." with vpunch
    eve "I..."
    eve "150 for 20."
    eve "..."
    eve happy "Fine then."
    $ x = Character("Bob", color="#fff")
'''


@pytest.fixture
def config(tmp_path):
    return ConfigManager(str(tmp_path / "config.json"))


def _entries(tmp_path, config, source):
    path = tmp_path / "script.rpy"
    path.write_text(source, encoding="utf-8")
    return RenPyParser(config).extract_text_entries(path)


def _id(label, code):
    return f"{label}_{hashlib.md5((code + chr(13) + chr(10)).encode()).hexdigest()[:8]}"


def test_lines_get_the_id_renpy_uses_and_can_be_filled_in(tmp_path, config):
    entries = _entries(tmp_path, config, SCRIPT)
    texts = [e["text"] for e in entries]
    assert "..." not in texts and "Bob" not in texts and "???" not in texts
    content = generate_native_tlid_content(entries, str(tmp_path), target_language="turkish",
                                           source_language="en", config=config, lang_name="turkish")
    for code in ('Character("???", kind=eve) "Sure thing."',
                 'Character(_("Waitress"), color=get("a")) "Hello, ladies." with vpunch',
                 'eve "I..."', 'eve "150 for 20."', 'eve happy "Fine then."'):
        assert f"translate turkish {_id('day1', code)}:" in content, code

    tl = tmp_path / "tl" / "turkish"
    tl.mkdir(parents=True)
    out = tl / "script.rpy"
    out.write_text(content, encoding="utf-8-sig")
    parser = TLParser()
    parsed = parser.parse_file(str(out))
    found = {e.original_text: e for e in parsed.entries}
    assert {"Sure thing.", "Hello, ladies.", "I...", "150 for 20."} <= set(found)
    updated = parser.update_translations(parsed, {e.translation_id: "TR " + e.original_text for e in parsed.entries})
    assert 'Character("???", kind=eve) "TR Sure thing."' in updated
    assert 'Character(_("Waitress"), color=get("a")) "TR Hello, ladies." with vpunch' in updated
    assert 'eve "TR I..."' in updated


@pytest.mark.parametrize("who", ['Character("Bob")', 'Character("???", kind=eve)', "who(1)"])
def test_call_is_never_quoted(who):
    assert format_renpy_speaker(who) == who


def test_compiled_call_speaker_without_comma_stays_valid(tmp_path, config):
    entry = {"text": "Hi there.", "character": 'Character("Bob")', "text_type": "dialogue",
             "context_path": ["label:day1"], "file_path": str(tmp_path / "s.rpyc"), "line_number": 2}
    content = generate_native_tlid_content([entry], str(tmp_path), target_language="turkish",
                                           source_language="en", config=config, lang_name="turkish")
    code = 'Character("Bob") "Hi there."'
    assert f"translate turkish {_id('day1', code)}:" in content and '"Character(' not in content


def test_hidden_label_lines_belong_to_the_previous_label(tmp_path, config):
    entries = _entries(tmp_path, config, '''label day1:
    eve "Before the call."
label secret hide:
    eve "Inside the hidden one."
label .sub:
    eve "Below the local label."
''')
    context = {e["text"]: e["context_path"][-1] for e in entries}
    assert context["Inside the hidden one."] == "label:day1"
    assert context["Below the local label."] == "label:secret.sub"


def test_name_inside_a_call_speaker_is_not_a_text(tmp_path, config):
    entries = _entries(tmp_path, config, 'label a:\n    Character("Waitress", kind=anon) "Hello, ladies."\n')
    assert [e["text"] for e in entries] == ["Hello, ladies."]


def test_deep_scan_guess_does_not_hide_compiled_dialogue(tmp_path, config, monkeypatch):
    game = tmp_path / "game"
    game.mkdir()
    script = game / "script.rpy"
    script.write_text("label a:\n    pass\n", encoding="utf-8")
    parser = RenPyParser(config)
    text = "You can change this setting later."
    monkeypatch.setattr(parser, "extract_from_directory_with_deep_scan", lambda *a, **k: {
        script: [{"text": text, "text_type": "deep_scan", "is_deep_scan": True},
                 {"text": "Known line.", "text_type": "dialogue"}]})
    monkeypatch.setattr(parser, "extract_from_rpyc_directory", lambda *a, **k: {
        game / "script.rpyc": [{"text": t, "text_type": "dialogue", "character": "eve", "identifier": i}
                               for t, i in ((text, "a_1"), ("Known line.", "a_2"))]})
    result = parser.extract_combined(str(game), include_rpyc=True, include_deep_scan=True)
    assert [e["identifier"] for e in result[game / "script.rpyc"]] == ["a_1"]


def test_guesses_about_code_do_not_apply_to_speech(config):
    parser = RenPyParser(config)
    first, second = sorted(t for t in parser.renpy_technical_terms if t.isalpha())[:2]
    text = f"She talks about {first} and\n also about {second} all day long."
    assert not parser.is_meaningful_text(text)
    assert parser.is_spoken_line(text, "eve") and not parser.is_spoken_line(text, "")
    assert not parser.is_spoken_line("...", "eve") and not parser.is_spoken_line("images/a.png", "eve")


def test_image_names_in_picture_blocks_are_not_dialogue(tmp_path, config):
    path = tmp_path / "script.rpy"
    path.write_text("""image spin:
    "Bottle spin one" with Dissolve(0.1)
    pause 0.1
    contains:
        "Bottle spin two"
    Text("Real words here")
layeredimage hero:
    always "Hero base body"
    attribute sad:
        "Hero sad face"
label a:
    show bottle at left:
        "Bottle spin three"
    scene:
        "Bottle spin four"
    "Bottle spin one"
    show bottle
    "He shows her the scene:"
    eve "A real line."
""", encoding="utf-8")
    entries = RenPyParser(config).extract_with_deep_scan(path)
    assert [(e["line_number"], e["text"]) for e in entries] == [
        (6, "Real words here"), (16, "Bottle spin one"), (18, "He shows her the scene:"), (19, "A real line.")]


def test_last_item_of_a_multiline_list_is_not_dialogue(tmp_path, config):
    entries = _entries(tmp_path, config, """default names = [
    "Lexi (the first)",
    "Zoey"
]
define broken = [
label a:
    "A real line."
    $ x = [1,
        "Vanessa"
    ]
    "Another (real) line."
""")
    assert [e["text"] for e in entries if e["text_type"] == "dialogue"] == ["A real line.", "Another (real) line."]


def test_menu_question_without_speaker_is_only_a_string(tmp_path, config):
    entries = _entries(tmp_path, config, """label a:
    menu:
        "Where to?"
        "Home":
            "You go home."
    menu:
        eve "And then?"
        "Sleep":
            pass
""")
    content = generate_native_tlid_content(entries, str(tmp_path), target_language="turkish",
                                           source_language="en", config=config, lang_name="turkish")
    assert content.count("Where to?") == 1 and 'old "Where to?"' in content
    assert f"translate turkish {_id('a', 'eve ' + chr(34) + 'And then?' + chr(34) + ' nointeract')}:" in content
    assert f"translate turkish {_id('a', chr(34) + 'You go home.' + chr(34))}:" in content
