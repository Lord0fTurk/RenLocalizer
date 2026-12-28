"""A game that mounts more packs at start: their files are the newer ones and lie above the main pack."""
import json

import pytest

from godot_run import make_config, run_godot
from test_godot_module import messages, patch_file, write_pack


def _nodes(*labels):
    return json.dumps({"nodes": [{"label": label} for label in labels]}).encode("utf-8")


@pytest.fixture
def game(tmp_path):
    folder = tmp_path / "game"
    (folder / "content").mkdir(parents=True)
    write_pack(folder / "Game.pck", {"res://data/episode.json": _nodes("Old line here"), "res://data/filler.bin": b"x" * 4000})
    write_pack(folder / "content" / "patch.pck", {"res://data/episode.json": _nodes("New line here", "Added line here")})
    return folder


def _run(folder, tmp_path, words, **options):
    return run_godot(folder, words, config=make_config(tmp_path / "data"), json_text_keys="label", **options)


def _labels(folder):
    return [node["label"] for node in json.loads(patch_file(folder, "res://data/episode.json"))["nodes"]]


def test_the_newer_files_of_an_extra_pack_are_the_ones_translated(game, tmp_path):
    result = _run(game, tmp_path, {"New line here": "Yeni satır", "Added line here": "Eklenen satır"})
    assert result.success, result.message
    assert "Old line here" not in result.texts
    assert _labels(game) == ["Yeni satır", "Eklenen satır"]


def test_the_patch_is_put_back_on_top_after_the_game_mounted_its_packs(game, tmp_path):
    _run(game, tmp_path, {"New line here": "Yeni satır"})
    script = (game / "godotlocalizer_bootstrap.gd").read_text(encoding="utf-8")
    ready = script.split("func _ready() -> void:")[1].split("\nfunc ")[0]
    assert "_mount_patch()" in ready and 'call_deferred("_mount_patch")' in ready


def test_a_full_copy_would_lie_under_the_extra_packs_so_the_patch_is_used(game, tmp_path):
    result = _run(game, tmp_path, {"New line here": "Yeni satır"}, patch_strategy="repack")
    assert not (game / "Game_Patched.pck").exists() and (game / "godotlocalizer_patch.pck").is_file()
    assert any("content/patch.pck" in message for _level, message in result.log)


def test_a_broken_extra_pack_is_named_and_left_out(game, tmp_path):
    (game / "content" / "broken.pck").write_bytes(b"not a pack")
    result = _run(game, tmp_path, {"New line here": "Yeni satır"})
    assert result.success, result.message
    assert any("broken.pck" in message for _level, message in result.log)


def test_the_table_also_serves_the_language_the_game_switches_to_for_its_original(tmp_path):
    folder = tmp_path / "game"
    folder.mkdir()
    write_pack(folder / "Game.pck", {"res://data/episode.json": _nodes(
        "言語を選んでください", "はじめからあそぶ", "つづきからあそぶ", "この物語はフィクションです。",
        "登場人物はすべて大人です。", "森の奥で盗賊に出くわした。", "言っとくけど、置いてくから。", "設定は後から変えられます。")})
    _run(folder, tmp_path, {"言語を選んでください": "Dil seçin"})
    payload = json.loads(patch_file(folder))
    assert payload["locale"] == "tr" and payload["source_locale"] == "ja"
    assert messages(folder)["言語を選んでください"] == "Dil seçin"
    assert 'data.get("source_locale"' in (folder / "godotlocalizer_bootstrap.gd").read_text(encoding="utf-8")
