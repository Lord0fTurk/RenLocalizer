"""The suite never touches the data folder of whoever runs it."""

import os
import tempfile
from pathlib import Path

from src.utils.path_manager import get_data_path


def test_the_data_folder_is_a_temporary_one():
    assert get_data_path().resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    for name in ("APPDATA", "XDG_DATA_HOME"):
        assert Path(os.environ[name]).name.startswith("renlocalizer-tests-")
