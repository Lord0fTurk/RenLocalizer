# -*- coding: utf-8 -*-
"""Unity's code guard: rich text, C# format items, add-on tags and their order."""

import pytest

from src.fonts.rtl_shaper import RtlShaper
from src.games.unity.guard import PROTECT_RE, UNITY_GUARD, tag_role


def protect(text):
    protected, tokens = UNITY_GUARD.protect(text)
    return protected, list(tokens.values()), tokens


@pytest.mark.parametrize("text", [
    "Hello <color=#ff0000><b>Hero</b></color>! Your score is {0}.", "<size=24>Title</size> - Item: {itemName}",
])
@pytest.mark.parametrize("mode", ["token", "xml", "html"])
def test_protect_and_restore(text, mode):
    protected, tokens = UNITY_GUARD.protect(text, mode)
    assert UNITY_GUARD.restore(protected, tokens, mode) == text


@pytest.mark.parametrize(
    "text, token",
    [
        ("Score: {0,-6}", "{0,-6}"),
        ("Total: {2,5:0.00}", "{2,5:0.00}"),
        ("Hi {player.name}!", "{player.name}"),
        ("Gold: {$gold}", "{$gold}"),
        ("Hello {[PLAYER]}", "{[PLAYER]}"),
        ("Use {{braces}} here", "{{"),
        ("<#ff0000>Danger</color>", "<#ff0000>"),
        ("Line<br>Two", "<br>"),
        ("Line<br/>Two", "<br/>"),
        ("<nobr>No-break</nobr>", "<nobr>"),
        ("H<sub>2</sub>O", "<sub>"),
        ("<pos=50%>Right", "<pos=50%>"),
        ("[ff0000]Red[-] text", "[ff0000]"),
        ("[b]Bold[/b] text", "[/b]"),
    ],
)
def test_extended_tokens_are_protected(text: str, token: str) -> None:
    protected, tags, found = protect(text)
    assert token in tags
    assert token not in protected
    assert UNITY_GUARD.restore(protected, found) == text


@pytest.mark.parametrize(
    "original, broken",
    [
        ("Score: {0,-6}", "Skor:"),
        ("Hi {player.name}!", "Merhaba!"),
        ("Line<br>Two", "Satır İki"),
        ("[ff0000]Red[-]", "Kırmızı"),
        ("<#ff0000>Danger</color>", "Tehlike</color>"),
    ],
)
def test_dropped_extended_tokens_fail_integrity(original: str, broken: str) -> None:
    assert UNITY_GUARD.problem(original, broken) is not None


def test_escaped_braces_are_not_split() -> None:
    protected, tags, found = protect("{{literal}} {0}")
    assert tags == ["{{", "}}", "{0}"]
    assert "literal" in protected


def test_plain_brackets_and_text_untouched() -> None:
    text = "Press [Space] to jump (hold for 2s)"
    protected, tags, found = protect(text)
    assert tags == []
    assert protected == text


@pytest.mark.parametrize(
    "text, token",
    [
        ("<margin-left=1em>Indented</margin-left>", "<margin-left=1em>"),
        ("<margin-right=10%>Text", "<margin-right=10%>"),
        ("%1$s has %2$d gold", "%1$s"),
        ("%2$d gold left", "%2$d"),
        ("{count:plural:one item|{} items}", "{count:plural:one item|{} items}"),
        ("{0:plural:{} coin|{} coins}", "{0:plural:{} coin|{} coins}"),
        ("Total {0:{1}}", "{0:{1}}"),
    ],
)
def test_nested_and_positional_tokens_are_protected_whole(text: str, token: str) -> None:
    protected, tags, found = protect(text)
    assert token in tags
    assert token not in protected
    assert UNITY_GUARD.restore(protected, found) == text


def test_dropped_plural_structure_fails_integrity() -> None:
    assert UNITY_GUARD.problem("You have {0} {0:plural:coin|coins}", "Elinde {0} jeton var") is not None


@pytest.mark.parametrize(
    "mangled",
    [
        "［ULPH_0］嗨［ULPH_1］ ［ULPH_2］",
        "【ULPH_0】嗨【ULPH_1】 【ULPH_2】",
        "«ULPH_0»Hi«ULPH_1» «ULPH_2»",
        "ULPH_0 Hi ULPH_1 ULPH_2",
        "⟦ULPH 0⟧Hi⟦ULPH 1⟧ ⟦ULPH 2⟧",
    ],
)
def test_fuzzy_recovery_other_bracket_styles(mangled: str) -> None:
    original = "<b>Hi</b> {0}"
    _, tags, found = protect(original)
    restored = UNITY_GUARD.restore(mangled, found)
    assert "ULPH" not in restored
    assert [t for t in tags if t in restored] == tags


def test_fuzzy_recovery_never_eats_a_lone_bracket() -> None:
    _, tags, found = protect("Hi {0}")
    restored = UNITY_GUARD.restore("「Merhaba」 ULPH_0", found)
    assert restored == "「Merhaba」 {0}"
    assert UNITY_GUARD.restore("「ULPH_0 selam", found) == "「{0} selam"


def test_fuzzy_recovery_ignores_out_of_range_index() -> None:
    _, tags, found = protect("Hi {0}")
    assert UNITY_GUARD.restore("ULPH_7 selam", found) == "ULPH_7 selam"


@pytest.mark.parametrize("text, tokens", [
    ("Hi <wave a=2>Bob</wave>", ["<wave a=2>", "</wave>"]),
    ("{fade}Hi{/fade}", ["{fade}", "{/fade}"]),
    ("Wait <<wait 1>> here", ["<<wait 1>>"]),
    ('HP [lua(Variable["hp"])]', ['[lua(Variable["hp"])]']),
    ("[em1]Key[/em1]", ["[em1]", "[/em1]"]),
    ("A <?shake=1> B", ["<?shake=1>"]),
    ("<Unknown> says 3 < 4", []),
])
def test_addon_tags_are_hidden_from_engines(text: str, tokens: list[str]) -> None:
    protected, tags, found = protect(text)
    assert tags == tokens and UNITY_GUARD.restore(protected, found) == text


def test_animator_pairs_keep_their_order_in_rtl_text() -> None:
    shaped = RtlShaper(PROTECT_RE, tag_role).shape("{fade}שלום{/fade} [em1]של[/em1]")
    assert shaped.index("{fade}") < shaped.index("{/fade}") and shaped.index("[em1]") < shaped.index("[/em1]")


@pytest.mark.parametrize(("original", "translated", "repaired"), [
    ("what we're <i>supposed</i> to do", "ne </i>yapmamız<i> gerek", "ne <i>yapmamız</i> gerek"),
    ("<color=red>Danger</color>!", "</color>Tehlike<color=red>!", "<color=red>Tehlike</color>!"),
    ("<b><i>Hi</i></b> you", "<b><i>Selam</b></i> sana", "<b><i>Selam</i></b> sana"),
    ("<b>One</b> or <b>two</b>", "</b>Bir<b> ya da </b>iki<b>", "<b>Bir</b> ya da <b>iki</b>"),
    ("[ff0000]Fire[-] now", "[-]Ateş[ff0000] şimdi", "[ff0000]Ateş[-] şimdi"),
])
def test_swapped_tags_are_repaired(original: str, translated: str, repaired: str) -> None:
    assert UNITY_GUARD.problem(original, translated) == "tag_order_mismatch"
    assert UNITY_GUARD.repair(original, translated) == repaired


@pytest.mark.parametrize(("original", "translated"), [
    ("a <i>b</i> c", "a b</i><i> c"),  # nothing between the tags: which word was it?
    ("<b>a</b> <i>b</i>", "<b>a <i>b</b> c</i>"),  # crossed around words
])
def test_an_unclear_order_is_refused(original: str, translated: str) -> None:
    assert UNITY_GUARD.problem(original, translated)
    assert UNITY_GUARD.repair(original, translated) == translated


@pytest.mark.parametrize(("original", "translated"), [
    ("<color=red>Fire</color> and <color=blue>ice</color>", "<color=blue>buz</color> ve <color=red>ateş</color>"),
    ("<color=red>Danger", "<color=red>Tehlike"),  # left open by the game
    ("<b>a <i>b</b> c</i>", "<b>x <i>y</b> z</i>"),  # crossed by the game
    ("[-] Item", "[-] Eşya"),  # a dash in brackets, not a colour end
    ("<size=20>Hi</size><br>{0}", "{0}<br><size=20>Selam</size>"),
])
def test_tags_that_work_like_the_original_are_accepted(original: str, translated: str) -> None:
    assert UNITY_GUARD.problem(original, translated) is None
