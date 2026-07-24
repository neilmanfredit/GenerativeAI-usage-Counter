#!/bin/bash
# konsole-claude-counter — uninstall.sh
#
# Removes the statusLine entry from ~/.claude/settings.json and
# deletes the installed script. Leaves everything else untouched.

set -euo pipefail

CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
SETTINGS_FILE="$CLAUDE_DIR/settings.json"
SCRIPT_DEST="$CLAUDE_DIR/konsole-claude-counter.sh"

command -v jq >/dev/null 2>&1 || {
	echo "jq is required but not found. Install it first, e.g.:"
	echo "  sudo pacman -S jq"
	exit 1
}

if [ -f "$SETTINGS_FILE" ]; then
	cp "$SETTINGS_FILE" "${SETTINGS_FILE}.bak.$(date +%s)"
	TMP=$(mktemp)
	jq 'del(.statusLine)' "$SETTINGS_FILE" > "$TMP"
	mv "$TMP" "$SETTINGS_FILE"
	echo "Removed statusLine entry from $SETTINGS_FILE (backup taken)"
fi

if [ -f "$SCRIPT_DEST" ]; then
	rm -f "$SCRIPT_DEST"
	echo "Removed $SCRIPT_DEST"
fi

PYTHON_DEST="$CLAUDE_DIR/statusline.py"
if [ -f "$PYTHON_DEST" ]; then
	rm -f "$PYTHON_DEST"
	echo "Removed $PYTHON_DEST"
fi

echo "Done. Restart Claude Code to apply."
