# -*- coding: utf-8 -*-
"""Shell scripts of an exported patch for Linux and Steam Deck (POSIX sh, LF line endings)."""

from __future__ import annotations

INSTALL_SH = r"""#!/bin/sh
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PATCH_ROOT="$SCRIPT_DIR"
TARGET_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "======================================================="
echo "  RenLocalizer Offline Patch Installer [__LANG__]"
echo "======================================================="
echo ""

GAME_FOUND=0
for d in "$TARGET_DIR"/*_Data; do
    if [ -d "$d" ]; then
        GAME_FOUND=1
        break
    fi
done

if [ "$GAME_FOUND" -eq 0 ]; then
    echo "[ERROR] No Unity game was found next to this folder."
    echo "[ERROR] Copy this whole patch folder into the game's main folder"
    echo "[ERROR] (where the game executable is) and run this script again."
    echo ""
    exit 1
fi

echo "[*] Game folder: $TARGET_DIR"
echo "[*] Installing the offline translation (replaced files are kept as *.ul_orig)..."

TOOLS="__TOOLS__"

is_tool() {
    for t in $TOOLS; do
        if [ "$1" = "$t" ]; then
            return 0
        fi
    done
    return 1
}

# The list goes through a file, not a pipe: a loop at the end of a pipe runs in a subshell, where
# a failing cp would not stop the script and the install would be reported as a success.
LIST="$(mktemp)"
trap 'rm -f "$LIST"' EXIT
find "$PATCH_ROOT" -type f > "$LIST"
FAILED=0
while IFS= read -r src; do
    rel="${src#"$PATCH_ROOT"/}"
    if is_tool "$rel"; then
        continue
    fi
    dst="$TARGET_DIR/$rel"
    if ! mkdir -p "$(dirname "$dst")"; then
        echo "[ERROR] Could not create the folder for: $rel"
        FAILED=$((FAILED + 1))
        continue
    fi
    if [ ! -f "$dst.ul_orig" ] && [ ! -f "$dst.ul_new" ]; then
        if [ -f "$dst" ]; then
            { cp "$dst" "$dst.ul_tmp" && mv "$dst.ul_tmp" "$dst.ul_orig"; } || { echo "[ERROR] Could not back up: $rel"; FAILED=$((FAILED + 1)); continue; }
        else
            touch "$dst.ul_new" || { echo "[ERROR] Could not prepare: $rel"; FAILED=$((FAILED + 1)); continue; }
        fi
    fi
    cp "$src" "$dst" || { echo "[ERROR] Could not copy: $rel"; FAILED=$((FAILED + 1)); }
done < "$LIST"

# A copy can succeed and still leave nothing behind; the game would then start without the patch.
if [ "$FAILED" -eq 0 ]; then
    while IFS= read -r src; do
        rel="${src#"$PATCH_ROOT"/}"
        if ! is_tool "$rel" && [ ! -f "$TARGET_DIR/$rel" ]; then
            echo "[ERROR] Missing after the copy: $rel"
            FAILED=$((FAILED + 1))
        fi
    done < "$LIST"
fi

if [ "$FAILED" -gt 0 ]; then
    echo ""
    echo "[ERROR] $FAILED file(s) could not be installed. Check the folder permissions and run this script again."
    exit 1
fi

if [ -f "$TARGET_DIR/run_bepinex.sh" ]; then
    chmod +x "$TARGET_DIR/run_bepinex.sh"
    echo ""
    echo "======================================================="
    echo " [INFO] Native Linux game:"
    echo " Start the game through BepInEx. In Steam open Game Properties >"
    echo " Launch Options and add:  ./run_bepinex.sh %command%"
    echo " Without Steam, run ./run_bepinex.sh in the game folder."
    echo "======================================================="
fi

echo ""
echo "[SUCCESS] Patch installed successfully! 100% offline."
echo ""
echo "======================================================="
echo " [INFO] Steam Deck / Linux (Proton) Note:"
echo " If running this Windows game under Proton on Steam,"
echo " open Steam > Game Properties > Launch Options and add:"
echo ' WINEDLLOVERRIDES="winhttp=n,b" %command%'
echo "======================================================="
echo ""
exit 0
"""

UNINSTALL_SH = r"""#!/bin/sh
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PATCH_ROOT="$SCRIPT_DIR"
TARGET_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "======================================================="
echo "  RenLocalizer Patch Uninstaller (Vanilla Restore)"
echo "======================================================="
echo ""

GAME_FOUND=0
for d in "$TARGET_DIR"/*_Data; do
    if [ -d "$d" ]; then
        GAME_FOUND=1
        break
    fi
done

if [ "$GAME_FOUND" -eq 0 ]; then
    echo "[ERROR] No Unity game was found next to this folder."
    exit 1
fi

echo "[*] Restoring game files: $TARGET_DIR"

TOOLS="__TOOLS__"

is_tool() {
    for t in $TOOLS; do
        if [ "$1" = "$t" ]; then
            return 0
        fi
    done
    return 1
}

LIST="$(mktemp)"
trap 'rm -f "$LIST"' EXIT
find "$PATCH_ROOT" -type f > "$LIST"
FAILED=0
while IFS= read -r src; do
    rel="${src#"$PATCH_ROOT"/}"
    if is_tool "$rel"; then
        continue
    fi
    dst="$TARGET_DIR/$rel"
    if [ -f "$dst.ul_orig" ]; then
        mv -f "$dst.ul_orig" "$dst" || { echo "[ERROR] Could not restore: $rel"; FAILED=$((FAILED + 1)); }
    elif [ -f "$dst.ul_new" ]; then
        rm -f "$dst" "$dst.ul_new" || { echo "[ERROR] Could not remove: $rel"; FAILED=$((FAILED + 1)); }
    fi
done < "$LIST"

if [ "$FAILED" -gt 0 ]; then
    echo ""
    echo "[ERROR] $FAILED file(s) could not be restored. Check the folder permissions and run this script again."
    exit 1
fi

find "$PATCH_ROOT" -depth -type d | while IFS= read -r dir; do
    rel="${dir#"$PATCH_ROOT"}"
    if [ -n "$rel" ]; then
        rmdir "$TARGET_DIR$rel" 2>/dev/null || true
    fi
done

echo ""
echo "[SUCCESS] Original game files restored. You can delete this patch folder now."
echo ""
exit 0
"""
