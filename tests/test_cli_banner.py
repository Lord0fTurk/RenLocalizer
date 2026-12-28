"""The banner names no single engine: the app translates games of four."""
import pytest

from src import cli_main


@pytest.mark.parametrize("rich", [True, False])
def test_the_banner_is_not_about_one_engine(rich, monkeypatch, capsys):
    if rich and not cli_main.RICH_AVAILABLE:
        pytest.skip("rich is not installed")
    monkeypatch.setattr(cli_main, "RICH_AVAILABLE", rich)
    cli_main.print_banner()
    shown = capsys.readouterr().out
    assert "Ren'Py" not in shown and "Game Translation Tool" in shown
