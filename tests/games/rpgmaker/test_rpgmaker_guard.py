"""RPG Maker and WOLF control codes survive translation."""
import pytest

from src.games.rpgmaker.constants import SAFE_INTERNAL_MERGE
from src.games.rpgmaker.guard import RPGMAKER_GUARD as GUARD

LINES = [
    r"\C[2]Harold\C[0] found \V[12] gold!\.",
    r"\n<Harold>We should go.",
    r"Take %1 and %2.",
    r"<WordWrap>You picked up \I[64]the key.",
    r"\cself[3] points, \udb[0:1:0] left",
    "First line of a box" + SAFE_INTERNAL_MERGE + "and the second.",
    r"if(s[1]) Open the door",
]


@pytest.mark.parametrize("line", LINES)
@pytest.mark.parametrize("mode", ["token", "xml"])
def test_codes_come_back_unchanged(line, mode):
    protected, found = GUARD.protect(line, mode)
    assert found, line
    assert GUARD.restore(protected, found, mode) == line
    assert GUARD.problem(line, line) is None


def test_the_engine_never_sees_a_code():
    protected, _ = GUARD.protect(r"\C[2]Harold\C[0] found \V[12] gold!\.")
    assert "\\" not in protected


def test_the_name_inside_a_speaker_tag_is_text():
    protected, _ = GUARD.protect(r"\n<Harold>We should go.")
    assert "Harold" in protected and "<" not in protected and ">" not in protected


def test_a_lost_or_invented_code_is_refused():
    assert GUARD.problem(r"\V[1] gold", "altin") == "placeholder_set_mismatch"
    assert GUARD.problem("gold", r"\V[1] altin") == "placeholder_set_mismatch"
    assert GUARD.problem(r"\n<Harold>Hi", r"Harold: Selam") == "placeholder_set_mismatch"


def test_a_dropped_code_that_stands_alone_is_put_back():
    assert GUARD.repair(r"Wait here.\!", "Burada bekle.") == r"Burada bekle. \!"
