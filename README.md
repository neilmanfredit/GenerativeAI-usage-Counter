# konsole-claude-counter

A lightweight statusline for [Claude Code](https://code.claude.com) that shows
context window usage, session cost, and 5-hour / 7-day rate-limit usage —
built with Konsole on Arch Linux in mind, but it works in any terminal that
supports ANSI colour (GNOME Terminal, Kitty, WezTerm, iTerm2, etc.).

It's the terminal equivalent of the token-counter browser extensions people
run for claude.ai, but for Claude Code sessions — using Claude Code's own
[`statusLine`](https://code.claude.com/docs/en/statusline) hook rather than
intercepting any network traffic.

## Features

- Context window usage — percentage, progress bar, and token count vs the
  model's context limit
- Session cost (`cost.total_cost_usd`)
- 5-hour and 7-day rate-limit usage bars, with a countdown to each reset
  (Pro/Max subscribers only — Claude Code doesn't expose this data on other
  plans)
- Git branch and staged/modified file counts for the current directory
- Colour-coded thresholds: green under 70%, yellow 70–89%, red 90%+
- No dependencies beyond `bash` and `jq` — nothing phones home, nothing
  reads your conversation content

## Screenshot

```
[Sonnet] 📁 my-project | 🌿 main +2~1
████░░░░░░ 42% (84.2k/200k) | $1.23
5h 24% (2h13m) | 7d 91% (3d15h)
```

(Colours don't render in plain text — the bar and percentages are
green/yellow/red depending on usage.)

## Requirements

- `bash`
- `jq` — `install.sh` checks for this and offers to install it for you via
  `pacman`, `apt`, `dnf`, or `brew` (whichever it detects), so you usually
  don't need to do anything. To install it yourself: `sudo pacman -S jq` on
  Arch, `apt install jq` on Debian/Ubuntu.
- Claude Code v2.1.90 or later (for `rate_limits` and `context_window` fields
  in the statusline payload — check `claude --version`)

## Install

```bash
git clone git@github.com:<your-username>/konsole-claude-counter.git
cd konsole-claude-counter
./install.sh
```

This copies `statusline.sh` to `~/.claude/konsole-claude-counter.sh` and adds
(or merges) a `statusLine` entry in `~/.claude/settings.json`. If a
`settings.json` already exists, it's backed up first
(`settings.json.bak.<timestamp>`) and only the `statusLine` key is touched —
everything else in the file is left alone.

Restart Claude Code, or start a new session, to see it.

## Uninstall

```bash
./uninstall.sh
```

Removes the `statusLine` entry from `settings.json` (backing it up first) and
deletes the installed script.

## Configuration

Set these environment variables before launching Claude Code (e.g. in your
`~/.bashrc` or `~/.zshrc`) to tweak what's shown:

| Variable               | Default | Effect                                  |
| ----------------------- | ------- | ---------------------------------------- |
| `CC_BAR_WIDTH`          | `10`    | Width of the progress bars, in characters |
| `CC_SHOW_GIT`           | `1`     | Show git branch / status on line 1        |
| `CC_SHOW_RATE_LIMITS`   | `1`     | Show the 5h/7d rate-limit line            |
| `CC_SHOW_COST`          | `1`     | Show session cost on line 2               |

Set any of these to `0` to hide that section.

## How it works

Claude Code runs the configured `statusLine` command on session start and
after most turns, piping a JSON blob describing the current session (model,
token counts, cost, rate limits, git info) to it on stdin. This script reads
that JSON with `jq` and prints a formatted status line back to stdout, which
Claude Code then displays. Full schema:
https://code.claude.com/docs/en/statusline

### "warming up…"

Context and rate-limit figures aren't known until Claude Code's first API
response of the session completes — this is a Claude Code limitation, not
something a script can fetch sooner. Until then, this script shows
`warming up…` rather than a misleading `0%` (which would look like a fresh,
untouched quota). It resolves itself after your first message. If your plan
doesn't expose rate limits at all (e.g. pay-as-you-go API usage rather than
Pro/Max), set `CC_SHOW_RATE_LIMITS=0` to hide that line permanently instead
of seeing "warming up…" indefinitely.

## License

CC BY-NC-SA 4.0 — see [LICENSE](LICENSE).
