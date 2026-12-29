#!/usr/bin/env bash
# RenLocalizer CLI launcher for Linux/macOS
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_BINARY="$SCRIPT_DIR/RenLocalizerCLI"
# In the source this file is in build/linux/, two folders below run_cli.py
SOURCE_DIR="$(cd "$SCRIPT_DIR/../.." 2>/dev/null && pwd || echo "$SCRIPT_DIR")"
RUN_PY="$SOURCE_DIR/run_cli.py"
VENV_DIR="$SOURCE_DIR/venv"
REQ_FILE="$SOURCE_DIR/requirements.txt"

# Try PyInstaller bundle first, fallback to source
if [ -f "$APP_BINARY" ]; then
    exec "$APP_BINARY" "$@"
elif [ -f "$RUN_PY" ]; then
    # Auto-bootstrap venv if missing
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
        "$VENV_DIR/bin/pip" install -q -r "$REQ_FILE" 2>/dev/null || true
    fi
    exec "$VENV_DIR/bin/python" "$RUN_PY" "$@"
else
    echo "Error: RenLocalizerCLI not found in $SCRIPT_DIR"
    exit 1
fi
