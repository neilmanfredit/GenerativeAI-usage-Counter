#!/bin/bash
# konsole-claude-counter — install.sh
#
# Copies statusline.sh into ~/.claude/ and merges the statusLine
# entry into ~/.claude/settings.json without disturbing anything
# else already in that file. Takes a timestamped backup first.

set -euo pipefail

CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
SETTINGS_FILE="$CLAUDE_DIR/settings.json"
SCRIPT_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/statusline.sh"
SCRIPT_DEST="$CLAUDE_DIR/konsole-claude-counter.sh"

command -v jq >/dev/null 2>&1 || {
	echo "jq is required but not found. Install it first, e.g.:"
	echo "  sudo pacman -S jq"
	exit 1
}

mkdir -p "$CLAUDE_DIR"
cp "$SCRIPT_SRC" "$SCRIPT_DEST"
chmod +x "$SCRIPT_DEST"
echo "Installed script -> $SCRIPT_DEST"

if [ -f "$SETTINGS_FILE" ]; then
	cp "$SETTINGS_FILE" "${SETTINGS_FILE}.bak.$(date +%s)"
	echo "Backed up existing settings.json"
	TMP=$(mktemp)
	jq --arg cmd "$SCRIPT_DEST" \
		'.statusLine = {"type": "command", "command": $cmd, "padding": 0}' \
		"$SETTINGS_FILE" > "$TMP"
	mv "$TMP" "$SETTINGS_FILE"
else
	jq -n --arg cmd "$SCRIPT_DEST" \
		'{"statusLine": {"type": "command", "command": $cmd, "padding": 0}}' \
		> "$SETTINGS_FILE"
fi

echo "Updated $SETTINGS_FILE"
echo
echo "Done. Restart Claude Code (or start a new session) to see the statusline."
echo "To customise, edit $SCRIPT_DEST directly, or set these env vars before"
echo "launching Claude Code: CC_BAR_WIDTH, CC_SHOW_GIT, CC_SHOW_RATE_LIMITS, CC_SHOW_COST."
