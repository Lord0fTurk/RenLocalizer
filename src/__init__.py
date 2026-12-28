"""
Src module for RenLocalizer
=============================

Note: GUI modules are not imported at package level to avoid 
Qt import issues during PyInstaller bundling. Import them directly:
    from src.gui.main_window import MainWindow
"""

from . import utils
from .version import VERSION
# gui module is imported lazily to avoid Qt import at package level

__all__ = ['utils', 'VERSION']
