"""One helper process reads many JavaScript files; a helper that fails is replaced."""
import subprocess
import sys

import pytest

from src.games.rpgmaker.parsers import js_reader

CODE = 'this.drawText("Hello there", 0, 0);'


@pytest.fixture(autouse=True)
def fresh_reader():
    js_reader.close()
    yield
    js_reader.close()


def count_processes(monkeypatch):
    started = []
    real = subprocess.Popen

    def popen(*args, **kwargs):
        started.append(args[0])
        return real(*args, **kwargs)

    monkeypatch.setattr(js_reader.subprocess, "Popen", popen)
    return started


def test_one_process_answers_many_requests(monkeypatch):
    started = count_processes(monkeypatch)
    for number in range(5):
        spans = js_reader.ask("spans", CODE.replace("there", f"number {number}"), timeout=60)
        assert f"Hello number {number}" in str(spans)
    assert js_reader.ask("validate", "var a = ;", timeout=60)["valid"] is False
    assert js_reader.ask("validate", "var café = 'ü';", timeout=60)["valid"] is True
    assert len(started) == 1


def test_a_helper_that_died_is_replaced(monkeypatch):
    started = count_processes(monkeypatch)
    js_reader.ask("validate", CODE, timeout=60)
    js_reader._process.kill()
    js_reader._process.wait()
    assert js_reader.ask("validate", CODE, timeout=60)["valid"] is True
    assert len(started) == 2


def test_a_helper_that_hangs_is_stopped(monkeypatch):
    real = subprocess.Popen
    monkeypatch.setattr(js_reader, "js_worker",
                        lambda mode: ([sys.executable, "-c", "import time; time.sleep(60)"], None))
    with pytest.raises(subprocess.TimeoutExpired):
        js_reader.ask("validate", CODE, timeout=1)
    assert js_reader._process is None
    assert subprocess.Popen is real


def test_a_helper_that_crashes_on_a_file_reports_it(monkeypatch):
    monkeypatch.setattr(js_reader, "js_worker", lambda mode: ([sys.executable, "-c", "raise SystemExit(3)"], None))
    with pytest.raises(OSError):
        js_reader.ask("validate", CODE, timeout=120)


def test_close_ends_the_process():
    js_reader.ask("validate", CODE, timeout=60)
    process = js_reader._process
    js_reader.close()
    assert process.poll() is not None and js_reader._process is None


def test_a_run_over_many_plugins_starts_few_helpers(tmp_path, monkeypatch):
    import json

    from rpg_run import make_config, mv_like, run_rpg

    game = mv_like(tmp_path / "game", "mz")
    entries = []
    for number in range(100):
        (game / "js" / "plugins" / f"Menu{number}.js").write_text(
            f'Window_Base.prototype.draw{number} = function() {{ this.drawText("Open chest {number}", 0, 0); }};\n',
            encoding="utf-8")
        entries.append({"name": f"Menu{number}", "status": True, "description": "", "parameters": {}})
    (game / "js" / "plugins.js").write_text("var $plugins =\n" + json.dumps(entries) + ";\n", encoding="utf-8")
    started = count_processes(monkeypatch)
    result = run_rpg(game, lambda text: "TR " + text, config=make_config(tmp_path / "data"))
    assert result.success and len([text for text in result.texts if "Open chest" in text]) == 100, result.log
    if sys.platform == "win32":
        assert 1 <= len(started) <= 2  # one while reading, one while writing
    assert js_reader._process is None
