from datetime import datetime
from typing import Tuple

VERSION = "3.0.0"
__version__ = VERSION
__version_info__: Tuple[int, int, int] = tuple(int(part) for part in VERSION.split("."))
__build_date__: str = datetime(2026, 12, 27).isoformat()
