"""Engines rewrite the ⟦ULPH_n⟧ sentinel in many ways; every slot must still come back or be rejected."""

import unittest

from src.games.godot.guard import GODOT_GUARD

SOURCE = "Hello, [player]."


class TestPlaceholderRecovery(unittest.TestCase):
    def setUp(self) -> None:
        self.protected, self.tags = GODOT_GUARD.protect(SOURCE)

    def test_renamed_sentinel_is_restored_by_index(self) -> None:
        for mangled in (
            "⟦ulf_0⟧", "⟦ UPLH-0 ⟧", "⟦ULPH_0⟧", "[ULPH_0⟧", "⟦ulph_0]", "(ULPH_0)", "ULPH_0", "ULPH 0",
            "ULPH_0⟧", "⟦ulf_0", "&#10214;ULPH_0&#10215;", "⟦УЛПХ_0⟧",
        ):
            restored = GODOT_GUARD.restore(f"Merhaba, {mangled}.", self.tags)
            self.assertEqual(restored, "Merhaba, [player].", mangled)
            self.assertIsNone(GODOT_GUARD.problem(SOURCE, restored), mangled)

    def test_unrecoverable_sentinel_is_rejected_not_repaired_around(self) -> None:
        for broken in ("Merhaba, ⟦9⟧.", "Merhaba, ulf_0.", "Merhaba, ⟦ulf⟧."):
            restored = GODOT_GUARD.restore(broken, self.tags)
            self.assertIsNotNone(GODOT_GUARD.problem(SOURCE, restored), broken)
            self.assertEqual(GODOT_GUARD.repair(SOURCE, restored), restored, broken)

    def test_sentinel_characters_in_the_source_are_not_flagged(self) -> None:
        text = "Set A ⟦x⟧ to 1"
        self.assertIsNone(GODOT_GUARD.problem(text, text))


if __name__ == "__main__":
    unittest.main()
