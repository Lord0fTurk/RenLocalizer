# -*- coding: utf-8 -*-
"""A new, uniquely named file beside the one that is going to be replaced."""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Tuple, Union

_FLAGS = (os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0)
          | getattr(os, "O_NOFOLLOW", 0))


def new_file(directory: Union[str, Path], prefix: str = ".rl_", suffix: str = ".tmp") -> Tuple[int, str]:
    """(open descriptor, path). Raises OSError at once when the folder refuses new files.

    ``tempfile.mkstemp`` must not be used in a folder that is not ours: when Windows refuses the
    file (a game under Program Files), it tries two thousand million other names and never returns.
    """
    path = os.path.join(os.path.abspath(directory), f"{prefix}{uuid.uuid4().hex}{suffix}")
    return os.open(path, _FLAGS, 0o600), path
