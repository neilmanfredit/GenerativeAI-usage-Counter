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
PYTHON_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/statusline.py"
PYTHON_DEST="$CLAUDE_DIR/statusline.py"

# ---- prerequisite checks -----------------------------------------

check_bash_version() {
	if [ -z "${BASH_VERSINFO:-}" ] || [ "${BASH_VERSINFO[0]}" -lt 4 ]; then
		echo "Warning: bash 4.0+ is recommended (found: ${BASH_VERSION:-unknown})." >&2
	fi
}

install_jq() {
	local pkg_mgr=""
	if command -v pacman >/dev/null 2>&1; then pkg_mgr="pacman"
	elif command -v apt >/dev/null 2>&1; then pkg_mgr="apt"
	elif command -v dnf >/dev/null 2>&1; then pkg_mgr="dnf"
	elif command -v brew >/dev/null 2>&1; then pkg_mgr="brew"
	fi

	if [ -z "$pkg_mgr" ]; then
		echo "jq is required but not found, and no supported package manager"
		echo "(pacman/apt/dnf/brew) was detected. Install jq manually, then re-run this script."
		exit 1
	fi

	if [ ! -t 0 ]; then
		echo "jq is required but not found. Install it, e.g.:"
		case "$pkg_mgr" in
			pacman) echo "  sudo pacman -S jq" ;;
			apt)    echo "  sudo apt install jq" ;;
			dnf)    echo "  sudo dnf install jq" ;;
			brew)   echo "  brew install jq" ;;
		esac
		echo "Then re-run this script."
		exit 1
	fi

	read -r -p "jq is required but not installed. Install it now via $pkg_mgr? [Y/n] " reply
	case "$reply" in
		[nN]*)
			echo "Skipping install — re-run this script once jq is available."
			exit 1
			;;
	esac

	case "$pkg_mgr" in
		pacman) sudo pacman -S --noconfirm jq ;;
		apt)    sudo apt update && sudo apt install -y jq ;;
		dnf)    sudo dnf install -y jq ;;
		brew)   brew install jq ;;
	esac

	command -v jq >/dev/null 2>&1 || {
		echo "jq install appears to have failed. Install it manually and re-run this script."
		exit 1
	}
	echo "jq installed successfully."
}

check_bash_version
command -v jq >/dev/null 2>&1 || install_jq

if ! command -v claude >/dev/null 2>&1; then
	echo "Note: the 'claude' command wasn't found on PATH. This script only takes"
	echo "effect once Claude Code is installed and run — see https://code.claude.com."
fi

# -------------------------------------------------------------------


mkdir -p "$CLAUDE_DIR"
cp "$SCRIPT_SRC" "$SCRIPT_DEST"
chmod +x "$SCRIPT_DEST"
echo "Installed wrapper -> $SCRIPT_DEST"

cp "$PYTHON_SRC" "$PYTHON_DEST"
chmod +x "$PYTHON_DEST"
echo "Installed backend -> $PYTHON_DEST"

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
