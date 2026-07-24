#!/bin/bash
# konsole-claude-counter — uninstall.sh
#
# Removes statusline components and integrations for both Claude Code
# and Gemini CLI, and deletes the `cognitive-report` utility.

set -euo pipefail

CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
CLAUDE_SETTINGS="$CLAUDE_DIR/settings.json"
CLAUDE_SCRIPT_DEST="$CLAUDE_DIR/konsole-claude-counter.sh"
CLAUDE_PYTHON_DEST="$CLAUDE_DIR/statusline.py"

GEMINI_DIR="${GEMINI_DIR:-$HOME/.gemini}"
GEMINI_SETTINGS="$GEMINI_DIR/settings.json"
GEMINI_PYTHON_DEST="$GEMINI_DIR/statusline.py"

REPORT_SCRIPT="$HOME/.local/bin/cognitive-report"

command -v jq >/dev/null 2>&1 || {
	echo "jq is required but not found. Install it first, e.g.:"
	echo "  sudo pacman -S jq"
	exit 1
}

# ---- Revert Claude Code Integration ------------------------------

if [ -f "$CLAUDE_SETTINGS" ]; then
	cp "$CLAUDE_SETTINGS" "${CLAUDE_SETTINGS}.bak.$(date +%s)"
	TMP=$(mktemp)
	jq 'del(.statusLine)' "$CLAUDE_SETTINGS" > "$TMP"
	mv "$TMP" "$CLAUDE_SETTINGS"
	echo "Removed statusLine entry from $CLAUDE_SETTINGS (backup taken)"
fi

if [ -f "$CLAUDE_SCRIPT_DEST" ]; then
	rm -f "$CLAUDE_SCRIPT_DEST"
	echo "Removed $CLAUDE_SCRIPT_DEST"
fi

if [ -f "$CLAUDE_PYTHON_DEST" ]; then
	rm -f "$CLAUDE_PYTHON_DEST"
	echo "Removed $CLAUDE_PYTHON_DEST"
fi

# ---- Revert Gemini CLI Integration -------------------------------

if [ -f "$GEMINI_SETTINGS" ]; then
	cp "$GEMINI_SETTINGS" "${GEMINI_SETTINGS}.bak.$(date +%s)"
	TMP=$(mktemp)
	# Delete custom theme and reset theme to classic/auto if it is FredianShield
	# Also delete the SessionStart hook if configured
	jq '
		del(.ui.customThemes.FredianShield) |
		if .ui.customThemes == {} then del(.ui.customThemes) else . end |
		if .ui.theme == "FredianShield" then .ui.theme = "classic" else . end |
		if .ui == {} then del(.ui) else . end |
		del(.hooks.SessionStart) |
		del(.hooks.AfterAgent) |
		if .hooks == {} then del(.hooks) else . end
	' "$GEMINI_SETTINGS" > "$TMP"
	mv "$TMP" "$GEMINI_SETTINGS"
	echo "Removed FredianShield theme, SessionStart, and AfterAgent hooks from $GEMINI_SETTINGS (backup taken)"
fi

if [ -f "$GEMINI_PYTHON_DEST" ]; then
	rm -f "$GEMINI_PYTHON_DEST"
	echo "Removed $GEMINI_PYTHON_DEST"
fi

# ---- Revert local command line utility ---------------------------

if [ -f "$REPORT_SCRIPT" ]; then
	rm -f "$REPORT_SCRIPT"
	echo "Removed $REPORT_SCRIPT"
fi

echo "Done. Uninstallation completed successfully."
