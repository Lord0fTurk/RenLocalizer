#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RenLocalizer CLI Launcher
Cross-platform headless command line interface
"""

import os
import sys
from pathlib import Path

# Text is collected in a spawned process. A frozen worker takes over right here, before anything else.
import multiprocessing
multiprocessing.freeze_support()

# RPG Maker's JavaScript is read by the app started again as a helper; it needs nothing else loaded.
if sys.argv[1:2] == ["--js-ast-worker"]:
    from src.games.rpgmaker.parsers.js_ast_worker import main as read_javascript

    sys.exit(read_javascript())

# A packaged build tries its own parts: no interface, no game, no network.
if __name__ == "__main__" and sys.argv[1:2] == ["--self-check"]:
    from src.self_check import run_from_command_line

    sys.exit(run_from_command_line())

# Ensure stdout uses UTF-8
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

def setup_environment() -> None:
    """Setup environment variables and paths."""
    # Suppress noisy Qt font and debug warnings
    if "QT_LOGGING_RULES" not in os.environ:
        os.environ["QT_LOGGING_RULES"] = "qt.qpa.fonts*=false;qt.text.font.db*=false;*.debug=false"

    # Add project root to Python path
    project_root = Path(__file__).parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

def main() -> int:
    setup_environment()
    
    try:
        from src.cli_main import main as cli_main
        return cli_main()
    except ImportError as e:
        print(f"Error: Could not import CLI module: {e}")
        print("Ensure you are running from the project root and all dependencies are installed.")
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

def _run() -> int:
    if sys.platform != "linux" or not getattr(sys, "frozen", False):
        return main()

    from src.utils.updater.state import linux_runtime_lock, load_update_state, update_is_active
    from src.utils.updater.target import is_linux_portable_install

    install_dir = Path(sys.executable).resolve().parent
    if not is_linux_portable_install(install_dir) or not os.access(install_dir, os.W_OK):
        return main()

    try:
        with linux_runtime_lock(install_dir):
            state = load_update_state(install_dir)
            if not update_is_active(state) or state.status == "prepared":
                return main()
    except TimeoutError:
        pass
    print("RenLocalizer update is in progress. Try again after installation.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(_run())
