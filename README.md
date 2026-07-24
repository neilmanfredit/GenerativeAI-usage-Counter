# konsole-claude-counter

A unified, lightweight usage and counter statusline engine for both **Claude Code** and **Gemini CLI**.

This utility serves three distinct functions:
1. **Live statusLine Mode:** Hooks directly into Claude Code's native `statusLine` command interface to show real-time context window usage, branch git changes, session cost, and 5h/7d rate-limits in your terminal.
2. **Branded Gemini CLI theme:** Sets up a professional, board-ready corporate theme matching the Fredian Shield design standards (`#0d1b3e` and `#c8a82c`) in your Gemini CLI workspace settings.
3. **Standalone Executive Report:** A command-line dashboard (`cognitive-report`) that recursively aggregates logs across both toolsets (`~/.claude/` and `~/.gemini/`) using Python's `pathlib` for multi-architecture compatibility (Linux, macOS, and Windows) to produce an executive allocation report.

---

## Features

- **Unified Resource Tracking:** Parses and de-duplicates transaction turns for both Claude Code (JSONL project logs) and Gemini CLI (JSON/JSONL logs).
- **Executive Cognitive Reports:** Detailed summary of active sessions, total token volumes (input, output, cache-write, cache-read), and estimated costs for each platform.
- **Project Allocation Analysis:** Breakdowns of your resource consumption sorted by filesystem directory and AI tool.
- **Corporate Styling (Gemini CLI):** Registers the custom `FredianShield` theme in `~/.gemini/settings.json`, applying corporate navy and gold accents to your Gemini terminal.
- **Interactive Claude Statusline:**
  - Progress bar showing context window fill rates with adaptive green/yellow/red colour-coding.
  - Rate-limit indicators with remaining time countdowns.
  - Active git repository branch names with staged (`+`) and modified (`~`) indicators.
- **Purely Local & Safe:** Operates entirely offline with standard logs. No data is transmitted externally.

---

## Requirements

- **Python 3.6+** (for log parsing and statistics engine)
- **Bash & `jq`** (for Claude Code and Gemini settings plumbing)
- **Claude Code** (v2.1.90 or later for the full JSON payload schema)
- **Gemini CLI** (for Gemini session directories, tracking, and settings)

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

### 2. Install the Tracker Statusline & Corporate Theme

Clone this repository and run the automated installer:
```bash
git clone git@github.com:neilmanfredit/konsole-claude-counter.git
cd konsole-claude-counter
./install.sh
```

*This installer automatically detects which tools are available:*
- **For Claude Code:** Copies `statusline.sh` (the wrapper) and `statusline.py` (the statistics backend) into `~/.claude/` and registers the command inside `~/.claude/settings.json` safely after taking a backup.
- **For Gemini CLI:** Copies `statusline.py` into `~/.gemini/` and registers the elegant `FredianShield` corporate theme inside `~/.gemini/settings.json` safely after taking a backup.
- **CLI Command Shortcut:** Places a convenient executable `cognitive-report` in `~/.local/bin/` so you can generate your corporate dashboard instantly from any directory.

---

## Usage Instructions

### Standalone Dashboard (Unified Report)
Run the unified command from any directory:
```bash
cognitive-report
```
*Outputs a beautifully formatted corporate report matching the Fredian Shield design standards, complete with a project-by-project cost breakdown.*

### Real-Time statusLine (Claude Code)
The statusline loads automatically every time you launch Claude Code:
```bash
claude
```

---

## Configuration (Claude Code statusLine)

You can customise the Claude Code statusline display by setting these environment variables in your shell configuration profile (e.g., `~/.bashrc` or `~/.zshrc`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `CC_BAR_WIDTH` | `10` | Character width of progress bars |
| `CC_SHOW_GIT` | `1` | Show/hide the Git repository status |
| `CC_SHOW_RATE_LIMITS` | `1` | Show/hide the 5h/7d subscriber limit line |
| `CC_SHOW_COST` | `1` | Show/hide the running turn cost on line 2 |

*Set any variable to `0` to disable that feature.*

---

## Uninstallation

To cleanly remove all statusline wrappers, custom backend engines, CLI shortcuts, and settings/theme customisations, run:
```bash
./uninstall.sh
```

---

## License

CC BY-NC-SA 4.0 — see [LICENSE](LICENSE).
