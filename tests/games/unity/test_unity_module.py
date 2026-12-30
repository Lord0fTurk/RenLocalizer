# -*- coding: utf-8 -*-
"""Unity as the app sees it: a run, its options, its tools."""
import pytest
from unity_run import make_config, make_game, run_unity

from src.games.base import ToolContext
from src.games.describe import describe_game
from src.games.unity.harvesters import typetree_provider
from src.games.unity.hook_layout import dictionary_path
from src.games.unity.hook_manager import installer
from src.games.unity.hook_manager.font_provisioner import FontProvisioner
from src.games.unity.module import UNITY
from src.utils.downloader import FetchError

WORDS = {"Hello there, traveller.": "Merhaba yolcu.", "The door is locked.": "Kapı kilitli."}


@pytest.fixture(autouse=True)
def no_native_reader(monkeypatch):
    """The game is a stand-in: its "assemblies" must not reach the real .NET library, which can end the process."""
    monkeypatch.setattr(typetree_provider, "_new_generator", lambda version: None)


@pytest.fixture
def config(tmp_path):
    return make_config(tmp_path / "data")


@pytest.fixture
def game(tmp_path):
    return make_game(tmp_path / "My Game")


@pytest.fixture
def offline(monkeypatch):
    """The runtime is already installed and no font is fetched."""
    monkeypatch.setattr(installer.HookInstaller, "needs_install", classmethod(lambda cls, *a, **k: False))
    monkeypatch.setattr(FontProvisioner, "provision", classmethod(lambda cls, *a, **k: None))


def loose(game):
    return game / "Game_Data" / "StreamingAssets" / "dialogue.json"


def test_extract_translate_deploy_round_trip(game, config, offline):
    before = loose(game).read_bytes()
    result = run_unity(game, WORDS, config)
    assert result.success, (result.message, result.log)
    assert set(WORDS) <= set(result.texts)
    written = dictionary_path(game, "tr").read_text(encoding="utf-8-sig")
    assert "Hello there, traveller.=Merhaba yolcu." in written
    assert (game / "BepInEx" / "config" / "AutoTranslatorConfig.ini").is_file()
    assert loose(game).read_bytes() == before

    done = UNITY.revert(game, config)
    assert done.files and not dictionary_path(game, "tr").is_file()
    assert UNITY.translated_languages(game, None) == []


def test_loose_files_are_patched_only_when_asked(game, config, offline):
    assert run_unity(game, WORDS, config, patch_loose_files=True).success
    assert "Kapı kilitli." in loose(game).read_text(encoding="utf-8")
    assert UNITY.translated_languages(game, None) == ["turkish"]
    assert describe_game(str(game), config)["tl_languages"] == ["turkish"]  # the game card and `inspect`
    UNITY.revert(game, config)
    assert "The door is locked." in loose(game).read_text(encoding="utf-8")


def test_rerun_reads_the_backup_not_the_translated_file(game, config, offline):
    first = run_unity(game, WORDS, config, patch_loose_files=True)
    second = run_unity(game, {"The door is locked.": "Die Tür ist zu."}, config, "german", patch_loose_files=True)
    assert second.texts == first.texts
    assert "Die Tür ist zu." in loose(game).read_text(encoding="utf-8")


def test_from_scratch_keeps_the_previous_translation(game, config, offline):
    assert run_unity(game, WORDS, config).success
    assert run_unity(game, {"The door is locked.": "Kapı kapalı."}, config, from_scratch=True).success
    context = ToolContext(path=game, config=config, target_language="turkish")
    UNITY.run_tool("unity_restore", context, "turkish")
    assert "Kapı kilitli." in dictionary_path(game, "tr").read_text(encoding="utf-8-sig")


def test_source_language_is_detected_after_harvest(game, config, offline):
    japanese = ",".join('{"text": "扉には鍵がかかっています%d"}' % number for number in range(12))
    loose(game).write_text('{"lines": [%s]}' % japanese, encoding="utf-8")
    result = run_unity(game, {}, config, source="auto")
    assert result.source == "ja", result.log


@pytest.mark.parametrize(("il2cpp", "package", "xunity"), [(False, "mono_x64", "BepInEx-5"), (True, "il2cpp", "IL2CPP")])
def test_mono_and_il2cpp_choose_their_runtime(tmp_path, config, monkeypatch, il2cpp, package, xunity):
    asked = []

    def refuse(remote, *a, **k):
        asked.append(remote.filename)
        raise FetchError(remote.url, tmp_path / remote.filename, "offline")

    monkeypatch.setattr(installer, "download_cached", refuse)
    result = run_unity(make_game(tmp_path / "game", il2cpp=il2cpp), WORDS, config)
    assert not result.success
    assert any(xunity in name for name in asked), asked
    assert any(("win_x64" if not il2cpp else "IL2CPP") in name for name in asked), asked


def test_download_needs_consent_and_checksum(game, config, monkeypatch):
    asked = []
    monkeypatch.setattr(installer, "download_cached", lambda remote, *a, **k: asked.append(remote))
    notices = [notice["key"] for notice in UNITY.inspect(game, config)["notices"]]
    assert "unity_will_download" in notices
    result = run_unity(game, WORDS, config, download_runtime=False)
    assert not result.success and not asked
    assert not (game / "BepInEx").exists()
    packages = [*installer.BEPINEX_PACKAGES.values(), *installer.AUTOTRANSLATOR_PACKAGES.values()]
    assert all(len(package.sha256) == 64 and package.url.startswith("https://") for package in packages)


def test_anti_mod_warning_is_shown(game, config, offline, monkeypatch):
    monkeypatch.setattr("src.games.unity.session.find_bepinex_removers", lambda profile: ["AntiMod.Guard"])
    result = run_unity(game, WORDS, config)
    assert any("AntiMod.Guard" in message for message in result.warnings)


def test_uninstall_keeps_other_mods(game, config, offline):
    (game / "version.dll").write_bytes(b"MelonLoader")
    (game / "Mods").mkdir()
    (game / "BepInEx" / "plugins").mkdir(parents=True)
    (game / "BepInEx" / "plugins" / "Other.dll").write_bytes(b"x")
    UNITY.run_tool("unity_uninstall", ToolContext(path=game, config=config, target_language="turkish"))
    assert (game / "version.dll").is_file() and (game / "Mods").is_dir()
    assert (game / "BepInEx" / "plugins" / "Other.dll").is_file()


def test_the_editor_saves_without_reading_the_game_again(game, config, offline, monkeypatch):
    assert run_unity(game, WORDS, config).success
    source = UNITY.editor_source(game, config)
    assert source.languages() == ["turkish"]
    rows = [dict(row, id=number, translated="Selam yolcu.") for number, row in enumerate(source.load("turkish"))
            if row["original"] == "Hello there, traveller."]
    monkeypatch.setattr("src.games.unity.session.HarvestCollector", None)
    saved = source.save("turkish", rows)
    assert saved.saved_ids == [rows[0]["id"]], saved
    written = dictionary_path(game, "tr").read_text(encoding="utf-8-sig")
    assert "Selam yolcu." in written and "Kapı kilitli." in written


def test_a_translated_linux_game_starts_through_the_mod_loader(game, config):
    """Started directly, a Linux game never loads BepInEx and stays in its own language."""
    for path in [*game.glob("*.exe"), *game.glob("*.dll")]:
        path.unlink()
    program = game / "Game.x86_64"
    program.write_bytes(b"\x7fELF\x02" + b"\0" * 64)
    assert UNITY.inspect(game, config)["launcher"] == str(program)
    script = game / "run_bepinex.sh"
    script.write_text("#!/bin/sh\n", encoding="utf-8")
    assert UNITY.inspect(game, config)["launcher"] == str(script)


def test_a_windows_game_never_starts_through_the_linux_script(game, config):
    (game / "run_bepinex.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    assert UNITY.inspect(game, config)["launcher"].endswith(".exe")
