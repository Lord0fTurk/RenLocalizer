"""The missing-letters warning appears only when the player would see it."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.games.unity import fonts


@pytest.mark.parametrize("texts, warned", [
    (["Işık"], False),          # letters are missing: a font of the system takes over
    (["Isik ♥"], True),         # only a symbol is missing: the bundle stays, and the symbol does not show
])
def test_letters_missing_from_the_bundle_are_not_announced_when_another_font_draws_them(
        tmp_path, monkeypatch, texts, warned):
    used, events = {}, []
    monkeypatch.setattr(fonts.FontProvisioner, "provision", lambda *args: tmp_path / "bundle")
    monkeypatch.setattr(fonts, "tmp_bundle_codepoints", lambda bundle: set(map(ord, "Isik ")))
    monkeypatch.setattr(fonts.FontBootstrap, "inject_font", lambda root, **options: used.update(options) or True)
    monkeypatch.setattr(fonts, "emit", lambda report, key, **values: events.append(key))
    profile = SimpleNamespace(game_path=tmp_path, is_il2cpp=False, unity_version="6000.6.2f1", is_linux_build=False)
    fonts.set_up_fonts(profile, "tr", "en", texts, {}, None, lambda *args: None, None)
    assert bool(used["tmp_override_font"]) is not warned
    assert events == (["font.coverage_missing"] if warned else [])
