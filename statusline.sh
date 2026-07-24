#!/bin/bash
# konsole-claude-counter — statusline.sh
#
# A Claude Code statusLine wrapper script that forwards everything
# to the newly rebuilt Python implementation (statusline.py).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/statusline.py" "$@"
