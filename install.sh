#!/bin/bash
# konsole-claude-counter — install.sh
#
# Unified installer for Claude Code statusline and Gemini CLI custom branding.
# Merges the statusLine entry into ~/.claude/settings.json, registers
# the Fredian Shield corporate theme in ~/.gemini/settings.json, and
# sets up a local CLI utility `cognitive-report`. Takes backups first.

set -euo pipefail

# ---- Paths & Directories -----------------------------------------
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
CLAUDE_SETTINGS="$CLAUDE_DIR/settings.json"
CLAUDE_SCRIPT_DEST="$CLAUDE_DIR/konsole-claude-counter.sh"
CLAUDE_PYTHON_DEST="$CLAUDE_DIR/statusline.py"

GEMINI_DIR="${GEMINI_DIR:-$HOME/.gemini}"
GEMINI_SETTINGS="$GEMINI_DIR/settings.json"
GEMINI_PYTHON_DEST="$GEMINI_DIR/statusline.py"

LOCAL_BIN_DIR="$HOME/.local/bin"

SCRIPT_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/statusline.sh"
PYTHON_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/statusline.py"

# ---- Prerequisite checks -----------------------------------------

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

# Detect installed targets
HAS_CLAUDE=0
HAS_GEMINI=0

if command -v claude >/dev/null 2>&1 || [ -d "$CLAUDE_DIR" ]; then
	HAS_CLAUDE=1
fi

if command -v gemini >/dev/null 2>&1 || [ -d "$GEMINI_DIR" ]; then
	HAS_GEMINI=1
fi

if [ "$HAS_CLAUDE" -eq 0 ] && [ "$HAS_GEMINI" -eq 0 ]; then
	echo "Note: Neither Claude Code nor Gemini CLI were found on your PATH or home directories."
	echo "The installer will configure both environments as standard targets."
	HAS_CLAUDE=1
	HAS_GEMINI=1
fi

# ---- Claude Code Installation ------------------------------------

if [ "$HAS_CLAUDE" -eq 1 ]; then
	echo "Configuring Claude Code integration..."
	mkdir -p "$CLAUDE_DIR"
	cp "$SCRIPT_SRC" "$CLAUDE_SCRIPT_DEST"
	chmod +x "$CLAUDE_SCRIPT_DEST"
	echo "  • Installed Claude wrapper -> $CLAUDE_SCRIPT_DEST"

	cp "$PYTHON_SRC" "$CLAUDE_PYTHON_DEST"
	chmod +x "$CLAUDE_PYTHON_DEST"
	echo "  • Installed Claude backend -> $CLAUDE_PYTHON_DEST"

	if [ -f "$CLAUDE_SETTINGS" ]; then
		cp "$CLAUDE_SETTINGS" "${CLAUDE_SETTINGS}.bak.$(date +%s)"
		echo "  • Backed up existing Claude settings.json"
		TMP=$(mktemp)
		jq --arg cmd "$CLAUDE_SCRIPT_DEST" \
			'.statusLine = {"type": "command", "command": $cmd, "padding": 0}' \
			"$CLAUDE_SETTINGS" > "$TMP"
		mv "$TMP" "$CLAUDE_SETTINGS"
	else
		jq -n --arg cmd "$CLAUDE_SCRIPT_DEST" \
			'{"statusLine": {"type": "command", "command": $cmd, "padding": 0}}' \
			> "$CLAUDE_SETTINGS"
	fi
	echo "  • Updated $CLAUDE_SETTINGS"
fi

# ---- Gemini CLI Installation -------------------------------------

if [ "$HAS_GEMINI" -eq 1 ]; then
	echo "Configuring Gemini CLI integration..."
	mkdir -p "$GEMINI_DIR"
	cp "$PYTHON_SRC" "$GEMINI_PYTHON_DEST"
	chmod +x "$GEMINI_PYTHON_DEST"
	echo "  • Installed Gemini backend -> $GEMINI_PYTHON_DEST"

	# Register the FredianShield theme inside settings.json
	if [ -f "$GEMINI_SETTINGS" ]; then
		cp "$GEMINI_SETTINGS" "${GEMINI_SETTINGS}.bak.$(date +%s)"
		echo "  • Backed up existing Gemini settings.json"
		TMP=$(mktemp)
		jq --arg cmd "$GEMINI_PYTHON_DEST" '
			.ui.theme = "FredianShield" |
			.ui.customThemes.FredianShield = {
				"name": "FredianShield",
				"type": "custom",
				"background": { "primary": "#0d1b3e" },
				"text": { "primary": "#ffffff", "secondary": "#4a5568", "accent": "#c8a82c" },
				"border": { "default": "#e2e8f0", "focused": "#c8a82c" },
				"status": { "success": "#b8bb26", "warning": "#fabd2f", "error": "#fb4934" }
			} |
			.hooks.SessionStart = [
				{
					"matcher": "startup",
					"hooks": [
						{
							"name": "statusline",
							"type": "command",
							"command": ("python3 " + $cmd),
							"description": "Displays the compact AI usage status on session start."
						}
					]
				}
			] |
			.hooks.AfterAgent = [
				{
					"matcher": ".*",
					"hooks": [
						{
							"name": "statusline",
							"type": "command",
							"command": ("python3 " + $cmd),
							"description": "Displays the compact AI usage status line after each turn."
						}
					]
				}
			]
		' "$GEMINI_SETTINGS" > "$TMP"
		mv "$TMP" "$GEMINI_SETTINGS"
	else
		jq -n --arg cmd "$GEMINI_PYTHON_DEST" '
			{
				"ui": {
					"theme": "FredianShield",
					"customThemes": {
						"FredianShield": {
							"name": "FredianShield",
							"type": "custom",
							"background": { "primary": "#0d1b3e" },
							"text": { "primary": "#ffffff", "secondary": "#4a5568", "accent": "#c8a82c" },
							"border": { "default": "#e2e8f0", "focused": "#c8a82c" },
							"status": { "success": "#b8bb26", "warning": "#fabd2f", "error": "#fb4934" }
						}
					}
				},
				"hooks": {
					"SessionStart": [
						{
							"matcher": "startup",
							"hooks": [
								{
									"name": "statusline",
									"type": "command",
									"command": ("python3 " + $cmd),
									"description": "Displays the compact AI usage status on session start."
								}
							]
						}
					],
					"AfterAgent": [
						{
							"matcher": ".*",
							"hooks": [
								{
									"name": "statusline",
									"type": "command",
									"command": ("python3 " + $cmd),
									"description": "Displays the compact AI usage status line after each turn."
								}
							]
						}
					]
				}
			}
		' > "$GEMINI_SETTINGS"
	fi
	echo "  • Updated $GEMINI_SETTINGS with FredianShield brand theme and SessionStart hook"
fi

# ---- Local Command Line Utility ----------------------------------

if [ -d "$LOCAL_BIN_DIR" ] || mkdir -p "$LOCAL_BIN_DIR" 2>/dev/null; then
	REPORT_SCRIPT="$LOCAL_BIN_DIR/cognitive-report"
	cat << 'EOF' > "$REPORT_SCRIPT"
#!/bin/bash
# cognitive-report — A unified AI usage and cost reporter.

if ! command -v python3 >/dev/null 2>&1; then
	echo "Error: Python 3 is required to run cognitive-report." >&2
	exit 1
fi

if [ -f "$HOME/.gemini/statusline.py" ]; then
	exec python3 "$HOME/.gemini/statusline.py" "$@"
elif [ -f "$HOME/.claude/statusline.py" ]; then
	exec python3 "$HOME/.claude/statusline.py" "$@"
else
	echo "Error: statusline.py is not installed in ~/.gemini/ or ~/.claude/" >&2
	exit 1
fi
EOF
	chmod +x "$REPORT_SCRIPT"
	echo "Installed unified CLI shortcut -> $REPORT_SCRIPT"
fi

echo
echo "Installation complete!"
if [ "$HAS_CLAUDE" -eq 1 ]; then
	echo "• Claude Code: Launch or restart a session ('claude') to see the statusline."
fi
if [ "$HAS_GEMINI" -eq 1 ]; then
	echo "• Gemini CLI: The Fredian Shield corporate style is now configured as your default theme."
fi
if [ -f "$LOCAL_BIN_DIR/cognitive-report" ]; then
	echo "• Standalone report: Run 'cognitive-report' to generate your corporate dashboard from any directory."
fi
