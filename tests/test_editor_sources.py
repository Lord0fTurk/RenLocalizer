"""The editor reads and writes any game through its module's source."""

import json
import os
from types import SimpleNamespace

import pytest

from src.editor.cache_sync import sync_translation_cache
from src.editor.run_record import RunRecord
from src.editor.source import SaveOutcome
from src.editor.store import EditorStore
from src.games.base import Extraction, Line, RunFailed, TranslationOutcome, WriteResult
from src.games.renpy.module import RENPY
from src.pipeline.runner import GameRunner
from src.utils.config import ConfigManager
from tests.fake_game import FakeGame, FakeSession


class FileSession(FakeSession):
    """Writes every translation into one file, like a patch."""

    def extract(self):
        lines = [Line(id=f"L{i}", text=text, speaker="Mia" if i == 0 else "", file="dialog/intro",
                      line=i, kind="dialogue" if i == 0 else "ui") for i, text in enumerate(self.game.texts)]
        return Extraction(lines[1:], known=lines[:1]) if self.game.first_is_known else Extraction(lines)

    def write(self, extraction, outcome):
        patch = self.ctx.path / "patch.json"
        if self.game.unwritable:
            return WriteResult(files_written=0, failed=["patch.json"], output_path=str(patch))
        patch.write_text(json.dumps(outcome.translations), encoding="utf-8")
        return WriteResult(files_written=1, failed=[], output_path=str(patch), outputs=[str(patch)])


class FileGame(FakeGame):
    first_is_known = False

    def open(self, ctx):
        return FileSession(ctx, self)


@pytest.fixture
def setup(tmp_path):
    config = ConfigManager(config_file=str(tmp_path / "data" / "config.json"))
    config.data_dir = str(tmp_path / "data")
    folder = tmp_path / "My Game"
    folder.mkdir()
    return SimpleNamespace(config=config, folder=folder, game=FileGame(["Hello.", "Start", "Sword"]))


def _translated(setup, translations, rejected=None):
    """A run of the fake game with these results."""
    runner = GameRunner(setup.config, None)
    runner.configure(setup.game, setup.folder, target_language="turkish")
    runner.translate = lambda lines: TranslationOutcome(
        translations=dict(translations), rejected=dict(rejected or {}), counts={"sent": 3})
    results = []
    runner.finished.connect(results.append)
    runner.run()
    assert results[0].success, results[0].message
    return setup.game.editor_source(setup.folder, setup.config)


def _rows(source, language="turkish"):
    return [dict(row, id=number) for number, row in enumerate(source.load(language), 1)]


def _patch(setup):
    return json.loads((setup.folder / "patch.json").read_text(encoding="utf-8"))


def test_a_run_leaves_a_record_the_editor_can_open(setup):
    source = _translated(setup, {"L0": "Merhaba.", "L1": "Start"}, rejected={"L1": "placeholder_set_mismatch"})
    assert source.languages() == ["turkish"]
    first, second, third = _rows(source)
    assert (first["original"], first["translated"], first["speaker"], first["kind"]) == ("Hello.", "Merhaba.", "Mia", "dialogue")
    assert first["file_rel"] == "dialog/intro"
    assert (second["translated"], second["rejected"], second["kind"]) == ("Start", "placeholder_set_mismatch", "string")
    assert third["translated"] == ""  # never answered


def test_record_round_trip_keeps_rejected_reasons(tmp_path):
    record = RunRecord(tmp_path / "@fake" / "game" / "turkish.json")
    record.write([Line(id="a", text="Hi [name]")], TranslationOutcome(
        translations={"a": "Hi [name]"}, rejected={"a": "placeholder_set_mismatch"}), [])
    entry, = RunRecord(record.path).read()
    assert entry["rejected"] == "placeholder_set_mismatch" and entry["text"] == "Hi [name]"


def test_lines_the_game_already_had_are_in_the_record(setup):
    setup.game.first_is_known = True
    source = _translated(setup, {"L1": "Başla", "L2": "Kılıç"})
    assert [row["original"] for row in _rows(source)] == ["Hello.", "Start", "Sword"]


def test_saving_edits_updates_record_cache_and_game(setup):
    source = _translated(setup, {"L0": "Merhaba.", "L1": "Start", "L2": "Kılıç"})
    row = _rows(source)[1]
    outcome = source.save("turkish", [dict(row, translated="Başla")])
    assert outcome.saved_ids == [row["id"]] and not outcome.conflicts
    assert _patch(setup) == {"L0": "Merhaba.", "L1": "Başla", "L2": "Kılıç"}
    assert [r["translated"] for r in _rows(source)] == ["Merhaba.", "Başla", "Kılıç"]
    # Our own save is not a change from outside.
    assert source.save("turkish", [dict(row, translated="Başlat")]).saved_ids == [row["id"]]
    assert source.cache_file("turkish").replace(os.sep, "/").endswith("cache/@fake/My Game/turkish/translation_cache.json")


def test_game_changed_outside_is_a_conflict(setup):
    source = _translated(setup, {"L0": "Merhaba.", "L1": "Start", "L2": "Kılıç"})
    row = _rows(source)[1]
    (setup.folder / "patch.json").write_text('{"changed": "by someone else"}', encoding="utf-8")
    outcome = source.save("turkish", [dict(row, translated="Başla")])
    assert outcome.conflicts and not outcome.saved_ids
    assert _patch(setup) == {"changed": "by someone else"}


def test_a_line_the_game_no_longer_has_is_reported(setup):
    source = _translated(setup, {"L0": "Merhaba.", "L1": "Start", "L2": "Kılıç"})
    rows = _rows(source)
    setup.game.texts = setup.game.texts[:2]
    outcome = source.save("turkish", [dict(rows[1], translated="Başla"), dict(rows[2], translated="Pala")])
    assert (outcome.saved_ids, outcome.failed_ids) == ([rows[1]["id"]], [rows[2]["id"]])


def test_a_failed_write_keeps_the_record(setup):
    source = _translated(setup, {"L0": "Merhaba.", "L1": "Start", "L2": "Kılıç"})
    setup.game.unwritable = ["patch.json"]
    outcome = source.save("turkish", [dict(_rows(source)[1], translated="Başla")])
    assert outcome.errors and not outcome.saved_ids
    assert _rows(source)[1]["translated"] == "Start"


def test_missing_record_says_translate_first(setup):
    source = setup.game.editor_source(setup.folder, setup.config)
    assert source.languages() == [] and source.load("turkish") == []
    with pytest.raises(RunFailed):
        source.save("turkish", [{"id": 1, "block_id": "L0", "translated": "x"}])


def test_a_damaged_record_is_no_record(tmp_path):
    path = tmp_path / "turkish.json"
    path.write_text("{broken", encoding="utf-8")
    assert RunRecord(path).read() == []


def test_the_renpy_source_reads_tl_and_keeps_no_record(tmp_path):
    folder = tmp_path / "proj" / "game" / "tl" / "turkish"
    folder.mkdir(parents=True)
    (folder / "script.rpy").write_text('translate turkish strings:\n\n    old "Start"\n    new "Start"\n', encoding="utf-8")
    config = ConfigManager(config_file=str(tmp_path / "data" / "config.json"))
    for selected in (tmp_path / "proj", tmp_path / "proj" / "game", folder):
        source = RENPY.editor_source(selected, config)
        assert source.languages() == ["turkish"] and source.name == "proj", selected
    row, = _rows(source)
    outcome = source.save("turkish", [dict(row, translated="Başla", status="translated", problem="")])
    assert isinstance(outcome, SaveOutcome) and outcome.saved_ids == [1]
    assert 'new "Başla"' in (folder / "script.rpy").read_text(encoding="utf-8-sig")
    assert RENPY.keeps_record is False


def test_same_text_twice_keeps_two_different_unsaved_edits():
    from src.editor.store import EditorStore
    from src.games.guard import NoGuard
    rows = [{"file_path": "", "file_rel": "g", "line": 0, "kind": "string", "original": "Back", "translated": "",
             "block_id": block} for block in ("menu", "spine")]
    store = EditorStore(NoGuard())
    store.load(rows)
    first, second = store.ids()
    store.update(first, "Geri")
    store.update(second, "Sırt")
    store.load(rows)
    assert [store.get(i)["translated"] for i in store.ids()] == ["Geri", "Sırt"]


def test_cache_sync_lives_in_the_shared_editor(tmp_path):
    cache = tmp_path / "translation_cache.json"
    cache.write_text(json.dumps({"google": {"auto": {"tr": {"Start": "Baş"}}}}), encoding="utf-8")
    assert sync_translation_cache(str(cache), ["tr"], {"Start": "Başla"}) == 1


def test_a_speaker_the_game_translates_itself_stays_so_in_the_editor(setup, tmp_path):
    source = _translated(setup, {"L0": "Merhaba."})
    record = source._record("turkish")
    record.write([Line(id="a", text="Hi", speaker="Mayor", protect_speaker=False),
                  Line(id="b", text="Yo", speaker="Mia")], TranslationOutcome(), [])
    store = EditorStore(setup.game.guard)
    store.load(source.load("turkish"))
    assert [(line.speaker, line.protect_speaker) for line in store.lines()] == [("Mayor", False), ("Mia", True)]
    store.close()
