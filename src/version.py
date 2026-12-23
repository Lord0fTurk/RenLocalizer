from datetime import datetime
from typing import Tuple

VERSION = "2.9.3"
__version__ = VERSION
__version_info__: Tuple[int, int, int] = tuple(int(part) for part in VERSION.split("."))
__build_date__: str = datetime(2026, 12, 23).isoformat()
