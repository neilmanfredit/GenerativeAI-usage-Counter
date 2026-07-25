#!/bin/sh
# konsole-claude-counter — uninstall.sh
#
# Delegates uninstallation to the platform-agnostic uninstall.py script.

set -eu

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$(dirname "$0")/uninstall.py" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "$(dirname "$0")/uninstall.py" "$@"
else
    echo "Error: Python is required to uninstall konsole-claude-counter." >&2
    exit 1
fi
