"""The program icon has to be sharp from the taskbar (16 px) to the macOS dock (1024 px)."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "src" / "gui" / "icons"


def test_the_png_is_large_enough_for_every_platform():
    data = (ICONS / "icon.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1024, 1024)


def test_the_ico_has_its_own_drawing_for_each_windows_size():
    data = (ICONS / "icon.ico").read_bytes()
    count = struct.unpack("<HHH", data[:6])[2]
    sizes = {data[6 + 16 * i] or 256 for i in range(count)}
    assert {16, 24, 32, 48, 64, 128, 256} <= sizes


def test_the_top_bar_picture_is_there_and_packaged():
    assert (ICONS / "icon-small.png").exists()
    bar = (ROOT / "src" / "gui" / "qml" / "components" / "TopBar.qml").read_text(encoding="utf-8")
    assert 'get_asset_url("src/gui/icons/icon-small.png")' in bar
    spec = (ROOT / "build" / "RenLocalizer.spec").read_text(encoding="utf-8")
    assert "(ICONS, os.path.join('src', 'gui', 'icons'))" in spec


def test_every_icon_path_in_the_program_exists():
    import re

    for name in ("run.py", "src/backend/app_backend.py", "src/gui/qml/components/TopBar.qml"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert not re.findall(r"""["']icon(?:-small)?\.(?:png|ico)["']""", text), name
        paths = re.findall(r"""["'](src/gui/icons/[^"']+)["']""", text)
        assert paths, name
        assert all((ROOT / path).is_file() for path in paths), name


def test_the_opening_picture_does_not_fill_the_screen():
    from src.utils.constants import SPLASH_SIZE

    assert SPLASH_SIZE <= 320
    assert "SPLASH_SIZE" in (ROOT / "run.py").read_text(encoding="utf-8")


def test_linux_packages_do_not_enlarge_the_smallest_picture():
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "icon.ico[0]" not in release
