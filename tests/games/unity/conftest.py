# -*- coding: utf-8 -*-
"""Unity tests never read or write the real data folder."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture(autouse=True)
def unity_data_dir(tmp_path_factory, monkeypatch):
    folder = tmp_path_factory.mktemp("unity_data")
    monkeypatch.setattr("src.games.unity.paths.get_data_path", lambda: folder)
    return folder / "unity"
