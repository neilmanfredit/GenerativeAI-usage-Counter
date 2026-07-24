# konsole-claude-counter

A unified, lightweight usage and counter statusline engine for both **Claude Code** and **Gemini CLI**.

This utility serves two distinct functions:
1. **Live statusLine Mode:** Hooks directly into Claude Code's native `statusLine` command interface to show real-time context window usage, branch git changes, session cost, and 5h/7d rate-limits in your terminal.
2. **Standalone Executive Report:** A command-line dashboard that recursively aggregates logs across both toolsets (`~/.claude/` and `~/.gemini/`) using Python's `pathlib` for multi-architecture compatibility (Linux, macOS, and Windows) to produce a board-ready executive allocation report.

---

## Features

- **Unified Resource Tracking:** Parses and de-duplicates transaction turns for both Claude Code (JSONL project logs) and Gemini CLI (JSON/JSONL logs).
- **Executive Cognitive Reports:** Detailed summary of active sessions, total token volumes (input, output, cache-write, cache-read), and estimated costs for each platform.
- **Project Allocation Analysis:** Breakdowns of your resource consumption sorted by filesystem directory and AI tool.
- **Interactive Claude Statusline:**
  - Progress bar showing context window fill rates with adaptive green/yellow/red color-coding.
  - Rate-limit indicators with remaining time countdowns.
  - Active git repository branch names with staged (`+`) and modified (`~`) indicators.
- **Purely Local & Safe:** Operates entirely offline with standard logs. No data is transmitted externally.

---

## Requirements

- **Python 3.6+** (for log parsing and statistics engine)
- **Bash & `jq`** (for Claude Code statusline plumbing and configuration merging)
- **Claude Code** (v2.1.90 or later for the full JSON payload schema)
- **Gemini CLI** (for Gemini session directories and tracking)

---

## Installation & Setup

### 1. Prerequisite Installations

To ensure both CLI frameworks are installed globally, execute:
```bash
# Install Claude Code
npm install -g @anthropic/code

# Install Gemini CLI
npm install -g @google/gemini-cli
```

### 2. Install the Tracker Statusline

Clone this repository and run the automated installer:
```bash
git clone git@github.com:neilmanfredit/konsole-claude-counter.git
cd konsole-claude-counter
./install.sh
```

*This copies `statusline.sh` (the wrapper) and `statusline.py` (the statistics backend) into `~/.claude/` and registers the command inside `~/.claude/settings.json` safely after taking a backup.*

---

## Usage Instructions

### Standalone Dashboard (Unified Report)
Run the script directly to see an executive summary of cognitive allocations across your projects:
```bash
./statusline.py
```
*Outputs a beautifully formatted corporate report matching the Fredian Shield design standards, complete with a project-by-project cost breakdown.*

### Real-Time statusLine (Claude Code)
The statusline loads automatically every time you launch Claude Code:
```bash
claude
```

---

## Configuration (Claude Code statusLine)

You can customize the Claude Code statusline display by setting these environment variables in your shell configuration profile (e.g., `~/.bashrc` or `~/.zshrc`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `CC_BAR_WIDTH` | `10` | Character width of progress bars |
| `CC_SHOW_GIT` | `1` | Show/hide the Git repository status |
| `CC_SHOW_RATE_LIMITS` | `1` | Show/hide the 5h/7d subscriber limit line |
| `CC_SHOW_COST` | `1` | Show/hide the running turn cost on line 2 |

*Set any variable to `0` to disable that feature.*

---

## Uninstallation

To cleanly remove the statusline wrapper, backend engine, and configuration entries, run:
```bash
./uninstall.sh
```

---

## License

CC BY-NC-SA 4.0 — see [LICENSE](LICENSE).
