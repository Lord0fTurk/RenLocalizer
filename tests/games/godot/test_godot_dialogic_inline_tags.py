"""Dialogic inline effects ([pause=0.5s] ...) must reach the game untouched."""

import unittest

from src.games.godot.guard import GODOT_GUARD

SOURCE = "Something is there[pause=0.5s].[pause=0.5s].[pause=0.5s]."
MANGLED = "Bir şey var[duraklatma=0,5sn].[duraklatma=0,5sn].[duraklatma=0,5sn]."


class TestDialogicInlineTags(unittest.TestCase):
    def test_pause_tags_are_protected(self) -> None:
        _protected, tokens = GODOT_GUARD.protect(SOURCE)
        self.assertEqual(list(tokens.values()), ["[pause=0.5s]"] * 3)

    def test_subscripted_variable_is_protected(self) -> None:
        text = 'Lust: {Save.dict["characters"]["Morgan"]["lust_bar_value"]}'
        self.assertEqual(list(GODOT_GUARD.protect(text)[1].values()), ['{Save.dict["characters"]["Morgan"]["lust_bar_value"]}'])

    def test_translated_pause_tag_is_rejected(self) -> None:
        self.assertIsNotNone(GODOT_GUARD.problem(SOURCE, MANGLED))
        self.assertIsNone(GODOT_GUARD.problem(SOURCE, "Bir şey var[pause=0.5s].[pause=0.5s].[pause=0.5s]."))



if __name__ == "__main__":
    unittest.main()
