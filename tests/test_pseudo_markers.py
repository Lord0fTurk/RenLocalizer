"""The test engine's markers must not stop a game: "[" starts a variable in Ren'Py."""
import pytest

from src.editor.checks import find_problem
from src.games.renpy.guard import RENPY_GUARD
from src.translation import PseudoTranslator


@pytest.mark.parametrize("mode", ["expand", "accent", "both"])
def test_the_markers_are_not_read_as_a_variable(mode):
    shown = PseudoTranslator(mode=mode)._pseudo_transform("Start")
    assert shown != "Start" and not set("[]{}<>%") & set(shown)
    assert find_problem("Start", shown, RENPY_GUARD) is None
