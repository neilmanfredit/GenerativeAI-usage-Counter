#!/bin/sh
# konsole-claude-counter — install.sh
#
# Delegates installation to the platform-agnostic install.py script.

set -eu

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$(dirname "$0")/install.py" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "$(dirname "$0")/install.py" "$@"
else
    echo "Error: Python is required to install konsole-claude-counter." >&2
    exit 1
fi
