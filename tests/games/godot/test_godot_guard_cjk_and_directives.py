"""Ports from UnityLocalizer's guard: CJK bracket swaps, [name=value] directives, names beside kana/Han."""

import unittest

from src.games.godot.guard import GODOT_GUARD
from src.glossary.glossary_manager import GlossaryManager

SOURCE = "Hello, [player]."


class TestCjkBracketRecovery(unittest.TestCase):
    def setUp(self) -> None:
        self.tags = GODOT_GUARD.protect(SOURCE)[1]

    def test_swapped_brackets_are_consumed_with_the_token(self) -> None:
        for mangled in ("「ULPH_0」", "［ULPH_0］", "【ULPH＿０】", "（ULPH_0）", "《 ULPH-0 》"):
            restored = GODOT_GUARD.restore(f"こんにちは、{mangled}。", self.tags)
            self.assertEqual(restored, "こんにちは、[player]。", mangled)

    def test_a_legitimate_quote_next_to_a_token_is_kept(self) -> None:
        restored = GODOT_GUARD.restore("「こんにちは」 ⟦ULPH_0⟧", self.tags)
        self.assertEqual(restored, "「こんにちは」 [player]")


class TestDirectivesAndTerms(unittest.TestCase):
    def test_name_equals_value_directives_are_protected(self) -> None:
        self.assertEqual(list(GODOT_GUARD.protect("Wait[wait=0.5] now [pic=39]")[1].values()), ["[wait=0.5]", "[pic=39]"])

    def test_protected_name_is_found_beside_kana(self) -> None:
        for text, found in (("Aliceは勇者です", ["Alice"]), ("Alice is here", ["Alice"]), ("Malice is here", [])):
            terms = GlossaryManager.protect_terms(text, {"Alice": "Alice"})[1]
            self.assertEqual(list(terms.values()), found, text)
        terms = GlossaryManager.protect_terms("アルスは勇者だ", {"アルス": "Arus"})[1]
        self.assertEqual(list(terms.values()), ["Arus"])


if __name__ == "__main__":
    unittest.main()
