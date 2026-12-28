"""The program icon has to be sharp from the taskbar (16 px) to the macOS dock (1024 px)."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_png_is_large_enough_for_every_platform():
    data = (ROOT / "icon.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1024, 1024)


def test_the_ico_has_its_own_drawing_for_each_windows_size():
    data = (ROOT / "icon.ico").read_bytes()
    count = struct.unpack("<HHH", data[:6])[2]
    sizes = {data[6 + 16 * i] or 256 for i in range(count)}
    assert {16, 24, 32, 48, 64, 128, 256} <= sizes


def test_the_top_bar_picture_is_there_and_packaged():
    assert (ROOT / "icon-small.png").exists()
    assert "'icon-small.png'" in (ROOT / "RenLocalizer.spec").read_text(encoding="utf-8")


def test_the_opening_picture_does_not_fill_the_screen():
    from src.utils.constants import SPLASH_SIZE

    assert SPLASH_SIZE <= 320
    assert "SPLASH_SIZE" in (ROOT / "run.py").read_text(encoding="utf-8")


def test_linux_packages_do_not_enlarge_the_smallest_picture():
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "icon.ico[0]" not in release
