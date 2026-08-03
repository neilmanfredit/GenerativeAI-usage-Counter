#!/usr/bin/env python3
# konsole-claude-counter — statusline.py
#
# A unified Claude Code and Gemini CLI session and token usage counter.
# A unified Claude Code and Gemini CLI session and token usage counter. Uses Python's pathlib module
# for multi-architecture compatibility across Linux, macOS, and Windows.
#
# Dual-purpose:
# 1. Statusline Mode (piped stdin or --statusline): behaves as a live
#    Claude Code statusLine command showing context window and rate-limits.
# 2. Standalone Mode (direct run): prints an executive, board-ready cognitive
#    resource report of historical usage across both tools.
#
# License: CC BY-NC-SA 4.0

import os
import sys
import json
import time
import subprocess

if os.name == 'nt':
    # Initialize ANSI escape character sequences on Windows 10+ CMD/PowerShell
    os.system('')
from pathlib import Path
from collections import defaultdict

# ---- Configuration & Branding -------------------------------------
GREEN = '\033[32m'
YELLOW = '\033[33m'
RED = '\033[31m'
GREY = '\033[90m'
GOLD = '\033[38;5;178m'
RESET = '\033[0m'
BOLD = '\033[1m'
CYAN = '\033[36m'

# Pricing per million tokens (UK Spellings: organisation, colour, licence)
PRICING = {
    "claude-sonnet": {
        "input": 3.00,
        "output": 15.00,
        "cache_write": 3.75,
        "cache_read": 0.30
    },
    "gemini-flash": {
        "input": 0.075,
        "output": 0.30,
        "cached": 0.01875
    },
    "gemini-pro": {
        "input": 1.25,
        "output": 5.00,
        "cached": 0.3125
    },
    "chatgpt": {
        "input": 2.50,
        "output": 10.00
    },
    "codex": {
        "input": 1.50,
        "output": 7.50
    },
    "copilot": {
        "input": 0.00,
        "output": 0.00
    }
}

def format_path(path_str):
    """Formats an absolute file system path to use relative home syntax."""
    if not path_str:
        return "Global / Unknown"
    try:
        p = Path(path_str).resolve()
        home = Path.home().resolve()
        if p == home:
            return "~"
        if home in p.parents:
            return f"~/{p.relative_to(home)}"
        return str(p)
    except Exception:
        return path_str

def get_copilot_dirs():
    """Locates Visual Studio and VS Code Copilot extension log directories across multiple operating systems.
    
    Supports standardised paths on Windows, macOS, and Linux.
    """
    dirs = []
    home = Path.home()
    
    # POSIX standards (Linux and macOS)
    dirs.append(home / ".config" / "github-copilot")
    dirs.append(home / "Library" / "Logs" / "GitHub Copilot")
    dirs.append(home / ".config" / "Code" / "logs")
    dirs.append(home / "Library" / "Application Support" / "Code" / "logs")
    
    # Windows-specific locations resolved via environment variables
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        dirs.append(Path(local_appdata) / "GitHub Copilot")
    else:
        dirs.append(home / "AppData" / "Local" / "GitHub Copilot")
        
    appdata = os.environ.get("APPDATA")
    if appdata:
        dirs.append(Path(appdata) / "Microsoft" / "VisualStudio")
        dirs.append(Path(appdata) / "Code" / "logs")
    else:
        dirs.append(home / "AppData" / "Roaming" / "Microsoft" / "VisualStudio")
        dirs.append(home / "AppData" / "Roaming" / "Code" / "logs")
        
    # De-duplicate paths while maintaining order
    seen = set()
    unique_dirs = []
    for d in dirs:
        try:
            resolved = d.expanduser().resolve()
            if resolved not in seen:
                seen.add(resolved)
                unique_dirs.append(resolved)
        except Exception:
            # Fallback if resolve is not possible
            resolved_flat = d.expanduser()
            if resolved_flat not in seen:
                seen.add(resolved_flat)
                unique_dirs.append(resolved_flat)
                
    return unique_dirs

def extract_tokens_from_json(data):
    """Recursively walks a JSON structure to locate and sum token usage metrics."""
    inp = 0
    outp = 0
    total = 0
    
    if isinstance(data, dict):
        # Support OpenAI / ChatGPT standard usage schema
        if "usage" in data and isinstance(data["usage"], dict):
            u = data["usage"]
            inp += u.get("prompt_tokens", u.get("input_tokens", 0))
            outp += u.get("completion_tokens", u.get("output_tokens", 0))
            total += u.get("total_tokens", 0)
            
        # Support other standard token metric keys
        inp += data.get("prompt_tokens", data.get("promptTokens", data.get("input_tokens", data.get("inputTokens", data.get("input", 0)))))
        outp += data.get("completion_tokens", data.get("completionTokens", data.get("output_tokens", data.get("outputTokens", data.get("output", 0)))))
        total += data.get("total_tokens", data.get("totalTokens", data.get("token_count", data.get("tokenCount", data.get("tokens", 0)))))
        
        for k, v in data.items():
            if k != "usage":
                i, o, t = extract_tokens_from_json(v)
                inp += i
                outp += o
                total += t
                
    elif isinstance(data, list):
        for item in data:
            i, o, t = extract_tokens_from_json(item)
            inp += i
            outp += o
            total += t
            
    return inp, outp, total

def parse_tokens_from_file(path):
    """Parses token metrics from an arbitrary JSON, JSONLines, or text log file.
    
    Employs robust parsing by attempting full-JSON parsing first, falling back 
    to high-performance line-by-line regular expression matching.
    """
    path = Path(path)
    if not path.exists():
        return 0, 0
        
    # Attempt parsing entire file as a single JSON object
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read().strip()
            if (content.startswith("{") and content.endswith("}")) or (content.startswith("[") and content.endswith("]")):
                try:
                    data = json.loads(content)
                    inp, outp, total = extract_tokens_from_json(data)
                    if inp == 0 and outp == 0 and total > 0:
                        inp = total
                    return inp, outp
                except Exception:
                    pass
    except Exception:
        pass
        
    # Fallback to line-by-line regex and inline JSON parsing
    inp = 0
    outp = 0
    import re
    p_prompt = re.compile(r'"?(?:prompt_tokens|input_tokens|promptTokens|input)"?\s*:\s*(\d+)')
    p_completion = re.compile(r'"?(?:completion_tokens|output_tokens|completionTokens|output)"?\s*:\s*(\d+)')
    p_total = re.compile(r'"?(?:token_count|total_tokens|tokens)"?\s*:\s*(\d+)')
    
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m_prompt = p_prompt.findall(line)
                m_comp = p_completion.findall(line)
                m_total = p_total.findall(line)
                
                line_inp = sum(int(x) for x in m_prompt)
                line_outp = sum(int(x) for x in m_comp)
                line_total = sum(int(x) for x in m_total)
                
                if line_inp > 0 or line_outp > 0:
                    inp += line_inp
                    outp += line_outp
                elif line_total > 0:
                    inp += line_total
                else:
                    if "{" in line and "}" in line:
                        try:
                            data = json.loads(line)
                            i, o, t = extract_tokens_from_json(data)
                            if i == 0 and o == 0 and t > 0:
                                i = t
                            inp += i
                            outp += o
                        except Exception:
                            pass
    except Exception:
        pass
        
    return inp, outp

def scan_and_parse_sessions(directory, tool_type):
    """Scans a directory recursively for JSON, JSONLines, or text session histories and parses tokens.
    
    Organises metrics by workspace directory path where possible.
    """
    sessions_count = 0
    total_in = 0
    total_out = 0
    total_cost = 0.0
    per_project = defaultdict(lambda: {"sessions": 0, "in": 0, "out": 0, "cost": 0.0})
    
    if not directory or not Path(directory).exists():
        return sessions_count, total_in, total_out, total_cost, per_project
        
    try:
        paths = []
        for ext in ["*.json", "*.jsonl", "*.txt", "*.log"]:
            paths.extend(Path(directory).rglob(ext))
            
        for path in paths:
            try:
                inp, outp = parse_tokens_from_file(path)
                if inp > 0 or outp > 0:
                    sessions_count += 1
                    project_path = ""
                    
                    # Search first part of the file for working directory / CWD metadata
                    try:
                        with open(path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read(4096)
                            import re
                            m_cwd = re.search(r'"(?:cwd|project|workspace)"\s*:\s*"([^"]+)"', content)
                            if m_cwd:
                                project_path = m_cwd.group(1)
                    except Exception:
                        pass
                        
                    cost = (inp * PRICING[tool_type]["input"] + outp * PRICING[tool_type]["output"]) / 1_000_000
                    
                    total_in += inp
                    total_out += outp
                    total_cost += cost
                    
                    per_project[project_path]["sessions"] += 1
                    per_project[project_path]["in"] += inp
                    per_project[project_path]["out"] += outp
                    per_project[project_path]["cost"] += cost
            except Exception:
                pass
    except Exception:
        pass
        
    return sessions_count, total_in, total_out, total_cost, per_project

def make_box_header(title):
    """Programmatically constructs an executive resource box top border of standardised width."""
    prefix = f"┌── {title} "
    dashes = 72 - len(prefix)
    return f"{prefix}{'─' * dashes}┐"

def print_header(title):
    """Prints a beautiful executive border box with gold brand accent."""
    print(f"{GOLD}┌{'─' * 68}┐{RESET}")
    print(f"{GOLD}│{BOLD}{title.center(68)}{RESET}{GOLD}│{RESET}")
    print(f"{GOLD}└{'─' * 68}┘{RESET}")

def run_statusline():
    """Live statusline mode for Claude Code statusLine integration."""
    try:
        input_str = sys.stdin.read()
        if not input_str.strip():
            print(f"  {GREY}context: warming up…{RESET}")
            return
        data = json.loads(input_str)
    except Exception:
        print(f"  {GREY}context: warming up…{RESET}")
        return
    run_statusline_with_data(data)

def run_statusline_with_data(data):
    """Processes already-parsed Claude Code statusLine data."""
    # Load configuration from environment
    bar_width = int(os.environ.get("CC_BAR_WIDTH", 10))
    show_git = os.environ.get("CC_SHOW_GIT", "1") == "1"
    show_rate_limits = os.environ.get("CC_SHOW_RATE_LIMITS", "1") == "1"
    show_cost = os.environ.get("CC_SHOW_COST", "1") == "1"

    # Line 1: Model, directory, and Git status
    model = data.get("model", {}).get("display_name", "Claude")
    current_dir = data.get("workspace", {}).get("current_dir", "")
    dirname = Path(current_dir).name if current_dir else "~"
    if not dirname:
        dirname = "~"

    line1 = f"{GOLD}[{model}]{RESET} 📁 {dirname}"

    if show_git and current_dir:
        try:
            # Check if directory is in a Git repository
            res = subprocess.run(["git", "-C", current_dir, "rev-parse", "--git-dir"], capture_output=True, text=True)
            if res.returncode == 0:
                res_branch = subprocess.run(["git", "-C", current_dir, "branch", "--show-current"], capture_output=True, text=True)
                branch = res_branch.stdout.strip()
                if branch:
                    res_staged = subprocess.run(["git", "-C", current_dir, "diff", "--cached", "--numstat"], capture_output=True, text=True)
                    staged_count = len(res_staged.stdout.strip().splitlines()) if res_staged.stdout.strip() else 0
                    res_mod = subprocess.run(["git", "-C", current_dir, "diff", "--numstat"], capture_output=True, text=True)
                    mod_count = len(res_mod.stdout.strip().splitlines()) if res_mod.stdout.strip() else 0

                    git_status = ""
                    if staged_count > 0:
                        git_status += f"{GREEN}+{staged_count}{RESET}"
                    if mod_count > 0:
                        git_status += f"{YELLOW}~{mod_count}{RESET}"

                    line1 += f" | 🌿 {branch} {git_status}"
        except Exception:
            pass

    # Line 2: Context window usage progress bar and session cost
    pct_raw = data.get("context_window", {}).get("used_percentage")
    if pct_raw is None or pct_raw == "null":
        line2 = f"{GREY}context: warming up…{RESET}"
    else:
        try:
            pct = int(float(pct_raw))
        except Exception:
            pct = 0

        filled = max(0, min(bar_width, int(pct * bar_width / 100)))
        empty = bar_width - filled
        bar_str = "█" * filled + "░" * empty

        # Colour-coded thresholds: green under 70%, yellow 70-89%, red 90%+
        colour = RED if pct >= 90 else (YELLOW if pct >= 70 else GREEN)

        tokens_in = data.get("context_window", {}).get("total_input_tokens", 0)
        ctx_size = data.get("context_window", {}).get("context_window_size", 200000)

        tokens_h = f"{tokens_in / 1000:.1f}k"
        ctx_size_h = f"{ctx_size / 1000:.0f}k"

        line2 = f"{colour}{bar_str}{RESET} {pct}% ({tokens_h}/{ctx_size_h})"

    if show_cost:
        cost = data.get("cost", {}).get("total_cost_usd", 0.0)
        line2 += f" | {GREY}${cost:.2f}{RESET}"

    # Line 3: 5-hour and 7-day rate limits
    line3 = ""
    if show_rate_limits:
        five_h = data.get("rate_limits", {}).get("five_hour", {})
        seven_d = data.get("rate_limits", {}).get("seven_day", {})

        five_h_pct = five_h.get("used_percentage") if five_h else None
        seven_d_pct = seven_d.get("used_percentage") if seven_d else None

        if (five_h_pct is not None and five_h_pct != "null") or (seven_d_pct is not None and seven_d_pct != "null"):
            parts = []
            now = time.time()

            def fmt_countdown(resets_at):
                if resets_at is None or resets_at == "null":
                    return ""
                try:
                    diff = int(float(resets_at)) - int(now)
                    if diff < 0:
                        diff = 0
                    h = diff // 3600
                    m = (diff % 3600) // 60
                    return f" ({h}h{m:02d}m)" if h > 0 else f" ({m}m)"
                except Exception:
                    return ""

            if five_h_pct is not None and five_h_pct != "null":
                try:
                    fh_pct = int(float(five_h_pct))
                except Exception:
                    fh_pct = 0
                fh_colour = RED if fh_pct >= 90 else (YELLOW if fh_pct >= 70 else GREEN)
                fh_countdown = fmt_countdown(five_h.get("resets_at"))
                parts.append(f"5h {fh_colour}{fh_pct}%{RESET}{GREY}{fh_countdown}{RESET}")

            if seven_d_pct is not None and seven_d_pct != "null":
                try:
                    sd_pct = int(float(seven_d_pct))
                except Exception:
                    sd_pct = 0
                sd_colour = RED if sd_pct >= 90 else (YELLOW if sd_pct >= 70 else GREEN)
                sd_countdown = fmt_countdown(seven_d.get("resets_at"))
                parts.append(f"7d {sd_colour}{sd_pct}%{RESET}{GREY}{sd_countdown}{RESET}")

            line3 = f" {GREY}|{RESET} ".join(parts)
        else:
            line3 = f"{GREY}usage limits: warming up…{RESET}"

    # Output standard formatted lines
    print("  " + line1)
    print("  " + line2)
    if line3:
        print("  " + line3)

    # Append Aider session stats if available
    aider = get_aider_session_stats()
    if aider:
        a_tokens, a_cost, a_msgs, a_model = aider
        a_tok_h = f"{a_tokens / 1000:.1f}k" if a_tokens >= 1000 else str(a_tokens)
        a_model_short = a_model.split("/")[-1] if "/" in a_model else a_model
        a_model_label = f" ({a_model_short})" if a_model_short else ""
        if a_cost > 0:
            a_cost_str = f"${a_cost:.4f}"
        else:
            a_cost_str = f"{GREY}local{RESET}"
        print(f"  {GOLD}[Aider{a_model_label}]{RESET} {a_tok_h} tok · {a_msgs} msg | {a_cost_str}")

def get_aider_session_stats():
    """Parses the most recent Aider session from ~/.aider/analytics.jsonl.

    Returns (total_tokens, total_cost, msg_count, model_name) or None if no
    message_send events exist in the current session. Cost is 0 for local
    Ollama models — callers should treat that as 'local' rather than 'zero'.
    """
    aider_path = Path(os.environ.get("AIDER_ANALYTICS", Path.home() / ".aider" / "analytics.jsonl"))
    if not aider_path.exists():
        return None

    try:
        events = []
        with open(aider_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except Exception:
                    pass

        if not events:
            return None

        # Find the last 'launched' event so we scope to the current session only
        last_launch_idx = -1
        for i, e in enumerate(events):
            if e.get("event") == "launched":
                last_launch_idx = i

        session_events = events[last_launch_idx + 1:] if last_launch_idx >= 0 else events

        total_tokens = 0
        total_cost = 0.0
        msg_count = 0
        model_name = ""

        for e in session_events:
            if e.get("event") == "message_send":
                props = e.get("properties", {})
                total_tokens += props.get("total_tokens", 0)
                total_cost = props.get("total_cost", 0.0)
                msg_count += 1
                if not model_name:
                    model_name = props.get("main_model", "")

        if msg_count == 0:
            return None

        return total_tokens, total_cost, msg_count, model_name
    except Exception:
        return None


def get_aider_alltime_stats():
    """Parses all Aider sessions from ~/.aider/analytics.jsonl.

    Returns (session_count, total_tokens, total_cost) across the full file.
    Because total_cost resets each session, cost is approximated as the sum of
    per-message 'cost' values, not the running 'total_cost' field.
    """
    aider_path = Path(os.environ.get("AIDER_ANALYTICS", Path.home() / ".aider" / "analytics.jsonl"))
    if not aider_path.exists():
        return 0, 0, 0.0

    session_count = 0
    total_tokens = 0
    total_cost = 0.0

    try:
        with open(aider_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                    evt = e.get("event")
                    if evt == "launched":
                        session_count += 1
                    elif evt == "message_send":
                        props = e.get("properties", {})
                        total_tokens += props.get("total_tokens", 0)
                        total_cost += props.get("cost", 0.0)
                except Exception:
                    pass
    except Exception:
        pass

    return session_count, total_tokens, total_cost


def get_gemini_quota_usage(gemini_dir):
    """Calculates cumulative 24h and 7d Gemini requests and costs across all session files on disk."""
    now = time.time()
    one_day = 24 * 3600
    seven_days = 7 * one_day

    turns_24h = 0
    turns_7d = 0
    cost_24h = 0.0
    cost_7d = 0.0

    if not gemini_dir or not Path(gemini_dir).exists():
        return turns_24h, turns_7d, cost_24h, cost_7d

    try:
        # Scan all session files
        session_paths = list(Path(gemini_dir).rglob("session-*.jsonl")) + list(Path(gemini_dir).rglob("session-*.json"))
        for path in session_paths:
            try:
                mtime = path.stat().st_mtime
                age = now - mtime
                if age > seven_days:
                    continue

                file_turns = 0
                file_cost = 0.0
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            if "tokens" in d:
                                file_turns += 1
                                tokens = d["tokens"]
                                model = d.get("model", "flash").lower()
                                tier = "gemini-pro" if "pro" in model else "gemini-flash"
                                inp = tokens.get("input", 0)
                                outp = tokens.get("output", 0)
                                cached = tokens.get("cached", 0)

                                cost = (inp * PRICING[tier]["input"] +
                                        outp * PRICING[tier]["output"] +
                                        cached * PRICING[tier]["cached"]) / 1_000_000
                                file_cost += cost
                        except Exception:
                            pass

                if age <= one_day:
                    turns_24h += file_turns
                    cost_24h += file_cost
                turns_7d += file_turns
                cost_7d += file_cost
            except Exception:
                pass
    except Exception:
        pass

    return turns_24h, turns_7d, cost_24h, cost_7d

def get_claude_quota_usage(claude_dir):
    """Calculates cumulative 24h and 7d Claude requests and costs across all session files on disk."""
    now = time.time()
    one_day = 24 * 3600
    seven_days = 7 * one_day

    turns_24h = 0
    turns_7d = 0
    cost_24h = 0.0
    cost_7d = 0.0

    if not claude_dir or not Path(claude_dir).exists():
        return turns_24h, turns_7d, cost_24h, cost_7d

    try:
        for path in Path(claude_dir).glob("projects/**/*.jsonl"):
            try:
                mtime = path.stat().st_mtime
                age = now - mtime
                if age > seven_days:
                    continue

                file_turns = 0
                file_cost = 0.0
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            if "message" in d and isinstance(d["message"], dict):
                                usage = d["message"].get("usage")
                                if usage:
                                    file_turns += 1
                                    inp = usage.get("input_tokens", 0)
                                    outp = usage.get("output_tokens", 0)
                                    c_write = usage.get("cache_creation_input_tokens", 0)
                                    c_read = usage.get("cache_read_input_tokens", 0)

                                    cost = (inp * PRICING["claude-sonnet"]["input"] +
                                            outp * PRICING["claude-sonnet"]["output"] +
                                            c_write * PRICING["claude-sonnet"]["cache_write"] +
                                            c_read * PRICING["claude-sonnet"]["cache_read"]) / 1_000_000
                                    file_cost += cost
                        except Exception:
                            pass

                if age <= one_day:
                    turns_24h += file_turns
                    cost_24h += file_cost
                turns_7d += file_turns
                cost_7d += file_cost
            except Exception:
                pass
    except Exception:
        pass

    return turns_24h, turns_7d, cost_24h, cost_7d

def get_gemini_status_from_transcript(transcript_path, cwd):
    """Parses Gemini CLI transcript file to return a compact status line."""
    try:
        path = Path(transcript_path)
        if not path.exists():
            return f"  {GREY}context: warming up…{RESET}"

        turns = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    if d.get("type") == "gemini" and "tokens" in d:
                        turns.append(d)
                except Exception:
                    pass

        if not turns:
            return f"  {GREY}context: warming up…{RESET}"

        last_turn = turns[-1]
        tokens = last_turn.get("tokens", {})
        model_name = last_turn.get("model", "flash").lower()

        # Calculate session cost
        total_cost = 0.0
        for t in turns:
            t_tokens = t.get("tokens", {})
            t_model = t.get("model", "flash").lower()
            tier = "gemini-pro" if "pro" in t_model else "gemini-flash"

            inp = t_tokens.get("input", 0)
            outp = t_tokens.get("output", 0)
            cached = t_tokens.get("cached", 0)

            cost = (inp * PRICING[tier]["input"] +
                    outp * PRICING[tier]["output"] +
                    cached * PRICING[tier]["cached"]) / 1_000_000
            total_cost += cost

        # Context window size
        if "pro" in model_name:
            display_model = "Gemini Pro"
            ctx_size = 2000000
        else:
            display_model = "Gemini Flash"
            ctx_size = 1000000

        input_tokens = tokens.get("input", 0)
        pct = int((input_tokens / ctx_size) * 100) if ctx_size > 0 else 0

        # Color coding
        colour = RED if pct >= 90 else (YELLOW if pct >= 70 else GREEN)

        bar_width = int(os.environ.get("CC_BAR_WIDTH", 10))
        filled = max(0, min(bar_width, int(pct * bar_width / 100)))
        empty = bar_width - filled
        bar_str = "█" * filled + "░" * empty

        tokens_h = f"{input_tokens / 1000:.1f}k"
        ctx_size_h = f"{ctx_size / 1000:.0f}k"

        dirname = Path(cwd).name if cwd else "~"
        if not dirname:
            dirname = "~"

        line1 = f"{GOLD}[{display_model}]{RESET} 📁 {dirname}"

        # Git status
        show_git = os.environ.get("CC_SHOW_GIT", "1") == "1"
        if show_git and cwd:
            try:
                res = subprocess.run(["git", "-C", cwd, "rev-parse", "--git-dir"], capture_output=True, text=True)
                if res.returncode == 0:
                    res_branch = subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True, text=True)
                    branch = res_branch.stdout.strip()
                    if branch:
                        res_staged = subprocess.run(["git", "-C", cwd, "diff", "--cached", "--numstat"], capture_output=True, text=True)
                        staged_count = len(res_staged.stdout.strip().splitlines()) if res_staged.stdout.strip() else 0
                        res_mod = subprocess.run(["git", "-C", cwd, "diff", "--numstat"], capture_output=True, text=True)
                        mod_count = len(res_mod.stdout.strip().splitlines()) if res_mod.stdout.strip() else 0

                        git_status = ""
                        if staged_count > 0:
                            git_status += f"{GREEN}+{staged_count}{RESET}"
                        if mod_count > 0:
                            git_status += f"{YELLOW}~{mod_count}{RESET}"

                        line1 += f" | 🌿 {branch} {git_status}"
            except Exception:
                pass

        line2 = f"{colour}{bar_str}{RESET} {pct}% ({tokens_h}/{ctx_size_h})"
        show_cost = os.environ.get("CC_SHOW_COST", "1") == "1"
        if show_cost:
            line2 += f" | {GREY}${total_cost:.4f}{RESET}"

        # Generate Line 3: 24h and 7d limit / quota status
        show_rate_limits = os.environ.get("CC_SHOW_RATE_LIMITS", "1") == "1"
        line3 = ""
        if show_rate_limits:
            gemini_dir_path = Path(os.environ.get("GEMINI_CLI_HOME", Path.home() / ".gemini"))
            turns_24h, turns_7d, cost_24h, cost_7d = get_gemini_quota_usage(gemini_dir_path)

            daily_quota = int(os.environ.get("GEMINI_DAILY_TURN_QUOTA", 200))
            weekly_quota = int(os.environ.get("GEMINI_WEEKLY_TURN_QUOTA", 1000))

            d_pct = int((turns_24h / daily_quota) * 100) if daily_quota > 0 else 0
            d_colour = RED if d_pct >= 90 else (YELLOW if d_pct >= 70 else GREEN)

            w_pct = int((turns_7d / weekly_quota) * 100) if weekly_quota > 0 else 0
            w_colour = RED if w_pct >= 90 else (YELLOW if w_pct >= 70 else GREEN)

            line3 = f"24h {d_colour}{d_pct}%{RESET}{GREY} (est. ${cost_24h:.2f}){RESET} {GREY}|{RESET} 7d {w_colour}{w_pct}%{RESET}{GREY} (est. ${cost_7d:.2f}){RESET}"

        if line3:
            return f"  {line1}\n  {line2}\n  {line3}"
        return f"  {line1}\n  {line2}"
    except Exception as e:
        return f"  {GREY}statusline: error parsing transcript ({str(e)}){RESET}"

def get_claude_status_from_log(log_path, cwd):
    """Parses Claude Code project log file to return a compact status line."""
    try:
        path = Path(log_path)
        if not path.exists():
            return f"  {GREY}context: warming up…{RESET}"

        turns = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    if "message" in d and isinstance(d["message"], dict):
                        usage = d["message"].get("usage")
                        if usage:
                            turns.append(usage)
                except Exception:
                    pass

        if not turns:
            return f"  {GREY}context: warming up…{RESET}"

        last_turn = turns[-1]

        # Calculate Claude cost
        total_cost = 0.0
        for u in turns:
            inp = u.get("input_tokens", 0)
            outp = u.get("output_tokens", 0)
            c_write = u.get("cache_creation_input_tokens", 0)
            c_read = u.get("cache_read_input_tokens", 0)

            cost = (inp * PRICING["claude-sonnet"]["input"] +
                    outp * PRICING["claude-sonnet"]["output"] +
                    c_write * PRICING["claude-sonnet"]["cache_write"] +
                    c_read * PRICING["claude-sonnet"]["cache_read"]) / 1_000_000
            total_cost += cost

        input_tokens = last_turn.get("input_tokens", 0)
        ctx_size = 200000
        pct = int((input_tokens / ctx_size) * 100) if ctx_size > 0 else 0

        # Color coding
        colour = RED if pct >= 90 else (YELLOW if pct >= 70 else GREEN)

        bar_width = int(os.environ.get("CC_BAR_WIDTH", 10))
        filled = max(0, min(bar_width, int(pct * bar_width / 100)))
        empty = bar_width - filled
        bar_str = "█" * filled + "░" * empty

        tokens_h = f"{input_tokens / 1000:.1f}k"
        ctx_size_h = f"{ctx_size / 1000:.0f}k"

        dirname = Path(cwd).name if cwd else "~"
        if not dirname:
            dirname = "~"

        line1 = f"{GOLD}[Claude Sonnet]{RESET} 📁 {dirname}"

        # Git status
        show_git = os.environ.get("CC_SHOW_GIT", "1") == "1"
        if show_git and cwd:
            try:
                res = subprocess.run(["git", "-C", cwd, "rev-parse", "--git-dir"], capture_output=True, text=True)
                if res.returncode == 0:
                    res_branch = subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True, text=True)
                    branch = res_branch.stdout.strip()
                    if branch:
                        res_staged = subprocess.run(["git", "-C", cwd, "diff", "--cached", "--numstat"], capture_output=True, text=True)
                        staged_count = len(res_staged.stdout.strip().splitlines()) if res_staged.stdout.strip() else 0
                        res_mod = subprocess.run(["git", "-C", cwd, "diff", "--numstat"], capture_output=True, text=True)
                        mod_count = len(res_mod.stdout.strip().splitlines()) if res_mod.stdout.strip() else 0

                        git_status = ""
                        if staged_count > 0:
                            git_status += f"{GREEN}+{staged_count}{RESET}"
                        if mod_count > 0:
                            git_status += f"{YELLOW}~{mod_count}{RESET}"

                        line1 += f" | 🌿 {branch} {git_status}"
            except Exception:
                pass

        line2 = f"{colour}{bar_str}{RESET} {pct}% ({tokens_h}/{ctx_size_h})"
        show_cost = os.environ.get("CC_SHOW_COST", "1") == "1"
        if show_cost:
            line2 += f" | {GREY}${total_cost:.2f}{RESET}"

        # Generate Line 3: 24h and 7d limit / quota status
        show_rate_limits = os.environ.get("CC_SHOW_RATE_LIMITS", "1") == "1"
        line3 = ""
        if show_rate_limits:
            claude_dir_path = Path(os.environ.get("CLAUDE_DIR", Path.home() / ".claude"))
            turns_24h, turns_7d, cost_24h, cost_7d = get_claude_quota_usage(claude_dir_path)

            daily_quota = int(os.environ.get("CLAUDE_DAILY_TURN_QUOTA", 100))
            weekly_quota = int(os.environ.get("CLAUDE_WEEKLY_TURN_QUOTA", 500))

            d_pct = int((turns_24h / daily_quota) * 100) if daily_quota > 0 else 0
            d_colour = RED if d_pct >= 90 else (YELLOW if d_pct >= 70 else GREEN)

            w_pct = int((turns_7d / weekly_quota) * 100) if weekly_quota > 0 else 0
            w_colour = RED if w_pct >= 90 else (YELLOW if w_pct >= 70 else GREEN)

            line3 = f"24h {d_colour}{d_pct}%{RESET}{GREY} (est. ${cost_24h:.2f}){RESET} {GREY}|{RESET} 7d {w_colour}{w_pct}%{RESET}{GREY} (est. ${cost_7d:.2f}){RESET}"

        if line3:
            return f"  {line1}\n  {line2}\n  {line3}"
        return f"  {line1}\n  {line2}"
    except Exception as e:
        return f"  {GREY}statusline: error parsing Claude log ({str(e)}){RESET}"

def get_latest_session_for_cwd(cwd, exclude_path=None):
    """Finds the most recently modified active session log file for the cwd, optionally excluding a path."""
    claude_dir = Path(os.environ.get("CLAUDE_DIR", Path.home() / ".claude"))
    gemini_dir = Path(os.environ.get("GEMINI_CLI_HOME", Path.home() / ".gemini"))
    cwd_path = Path(cwd).resolve()

    latest_file = None
    latest_mtime = 0
    tool = None

    # 1. Scan Claude sessions
    if claude_dir.exists():
        for path in claude_dir.glob("projects/**/*.jsonl"):
            if exclude_path and path.resolve() == Path(exclude_path).resolve():
                continue
            project_path = ""
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            if "cwd" in d:
                                project_path = d["cwd"]
                                break
                            elif "project" in d:
                                project_path = d["project"]
                                break
                        except Exception:
                            pass
            except Exception:
                continue

            if project_path:
                try:
                    p = Path(project_path).resolve()
                    if p == cwd_path:
                        mtime = path.stat().st_mtime
                        if mtime > latest_mtime:
                            latest_mtime = mtime
                            latest_file = path
                            tool = "claude"
                except Exception:
                    pass

    # 2. Scan Gemini sessions
    gemini_project_mappings = {}
    projects_json_path = gemini_dir / "projects.json"
    if projects_json_path.exists():
        try:
            with open(projects_json_path, "r", encoding="utf-8") as f:
                p_data = json.load(f)
                for path_str, short_name in p_data.get("projects", {}).items():
                    gemini_project_mappings[short_name] = path_str
        except Exception:
            pass

    if gemini_dir.exists():
        gemini_session_paths = list(gemini_dir.rglob("session-*.jsonl")) + list(gemini_dir.rglob("session-*.json"))
        for path in gemini_session_paths:
            if exclude_path and path.resolve() == Path(exclude_path).resolve():
                continue
            project_short_name = ""
            if len(path.parents) >= 3 and path.parents[1].name == "chats":
                project_short_name = path.parents[2].name
            elif len(path.parents) >= 2:
                project_short_name = path.parents[1].name

            project_path = gemini_project_mappings.get(project_short_name, "")
            if not project_path and project_short_name:
                project_path = f"~/.gemini/tmp/{project_short_name}"

            if project_path:
                try:
                    if project_path.startswith("~"):
                        p = Path(project_path).expanduser().resolve()
                    else:
                        p = Path(project_path).resolve()

                    if p == cwd_path or (cwd_path == Path.cwd() and p.name == cwd_path.name):
                        mtime = path.stat().st_mtime
                        if mtime > latest_mtime:
                            latest_mtime = mtime
                            latest_file = path
                            tool = "gemini"
                except Exception:
                    pass

    return latest_file, tool

def run_compact_statusline_standalone(cwd=None):
    """Outputs a single-line compact status representation for the current working directory."""
    if not cwd:
        cwd = os.getcwd()
    latest_file, tool = get_latest_session_for_cwd(cwd)
    if not latest_file:
        print(f"  {GREY}context: warming up…{RESET}")
        return

    if tool == "gemini":
        print(get_gemini_status_from_transcript(latest_file, cwd))
    elif tool == "claude":
        print(get_claude_status_from_log(latest_file, cwd))
    else:
        print(f"  {GREY}context: warming up…{RESET}")

def run_standalone():
    """Standalone dashboard mode summarizing cognitive resource usage."""
    # Define directories via environment variables with pathlib fallbacks
    claude_dir = Path(os.environ.get("CLAUDE_DIR", Path.home() / ".claude"))
    gemini_dir = Path(os.environ.get("GEMINI_CLI_HOME", Path.home() / ".gemini"))
    openai_dir = Path(os.environ.get("OPENAI_DIR", Path.home() / ".openai"))
    codex_dir = Path(os.environ.get("CODEX_DIR", Path.home() / ".codex"))

    # Trackers for general metrics
    project_metrics = defaultdict(lambda: {
        "claude_sessions": 0, "claude_in": 0, "claude_out": 0, "claude_create": 0, "claude_read": 0, "claude_cost": 0.0,
        "gemini_sessions": 0, "gemini_in": 0, "gemini_out": 0, "gemini_cached": 0, "gemini_cost": 0.0,
        "chatgpt_sessions": 0, "chatgpt_in": 0, "chatgpt_out": 0, "chatgpt_cost": 0.0,
        "codex_sessions": 0, "codex_in": 0, "codex_out": 0, "codex_cost": 0.0,
        "copilot_sessions": 0, "copilot_in": 0, "copilot_out": 0, "copilot_cost": 0.0
    })

    # 0. Parse Aider analytics (global file, not per-project)
    aider_sessions_count, total_aider_tokens, total_aider_cost = get_aider_alltime_stats()

    # 1. Parse Claude Code history and project sessions
    claude_sessions_count = 0
    if claude_dir.exists():
        # Find all project JSONL files using pathlib glob
        for path in claude_dir.glob("projects/**/*.jsonl"):
            turns = {}
            project_path = ""
            
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            # Extract working directory/cwd if available
                            if "cwd" in d:
                                project_path = d["cwd"]
                            elif "project" in d:
                                project_path = d["project"]
                                
                            # Extract message usage with de-duplication
                            if "message" in d and isinstance(d["message"], dict):
                                msg_id = d["message"].get("id")
                                usage = d["message"].get("usage")
                                if msg_id and usage:
                                    turns[msg_id] = usage
                        except Exception:
                            pass
            except Exception:
                continue

            if not project_path:
                # Fallback to reconstructing project directory path from the parent folder name
                parent_name = path.parent.name
                if parent_name.startswith("-home-") or parent_name.startswith("-"):
                    parts = [p for p in parent_name.split("-") if p]
                    if parts[0] == "home":
                        project_path = "/" + "/".join(parts)
                    else:
                        project_path = "/" + "/".join(parts)
                else:
                    project_path = ""

            claude_sessions_count += 1
            metrics = project_metrics[project_path]
            metrics["claude_sessions"] += 1

            for u in turns.values():
                inp = u.get("input_tokens", 0)
                outp = u.get("output_tokens", 0)
                c_write = u.get("cache_creation_input_tokens", 0)
                c_read = u.get("cache_read_input_tokens", 0)

                metrics["claude_in"] += inp
                metrics["claude_out"] += outp
                metrics["claude_create"] += c_write
                metrics["claude_read"] += c_read

                # Est. Claude Cost
                cost = (inp * PRICING["claude-sonnet"]["input"] +
                        outp * PRICING["claude-sonnet"]["output"] +
                        c_write * PRICING["claude-sonnet"]["cache_write"] +
                        c_read * PRICING["claude-sonnet"]["cache_read"]) / 1_000_000
                metrics["claude_cost"] += cost

    # 2. Parse Gemini CLI project short names mappings
    gemini_project_mappings = {}
    projects_json_path = gemini_dir / "projects.json"
    if projects_json_path.exists():
        try:
            with open(projects_json_path, "r", encoding="utf-8") as f:
                p_data = json.load(f)
                # Maps path -> short_name, we invert it to short_name -> path
                for path_str, short_name in p_data.get("projects", {}).items():
                    gemini_project_mappings[short_name] = path_str
        except Exception:
            pass

    # 3. Parse Gemini CLI sessions
    gemini_sessions_count = 0
    if gemini_dir.exists():
        # Recursively find session files using pathlib rglob
        gemini_session_paths = list(gemini_dir.rglob("session-*.jsonl")) + list(gemini_dir.rglob("session-*.json"))
        for path in gemini_session_paths:
            turns = {}
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            msg_id = d.get("id")
                            if msg_id and "tokens" in d:
                                turns[msg_id] = d
                        except Exception:
                            pass
            except Exception:
                continue

            # Identify project from file tree
            # For standard structure: tmp/<project_short_name>/chats/session-*.jsonl
            project_short_name = ""
            if len(path.parents) >= 3 and path.parents[1].name == "chats":
                project_short_name = path.parents[2].name
            elif len(path.parents) >= 2:
                project_short_name = path.parents[1].name

            project_path = gemini_project_mappings.get(project_short_name, "")
            if not project_path and project_short_name:
                # If we cannot map to absolute path, fall back to project short name
                project_path = f"~/.gemini/tmp/{project_short_name}"

            gemini_sessions_count += 1
            metrics = project_metrics[project_path]
            metrics["gemini_sessions"] += 1

            for t in turns.values():
                tokens = t["tokens"]
                model = t.get("model", "flash").lower()
                tier = "gemini-pro" if "pro" in model else "gemini-flash"

                inp = tokens.get("input", 0)
                outp = tokens.get("output", 0)
                cached = tokens.get("cached", 0)

                metrics["gemini_in"] += inp
                metrics["gemini_out"] += outp
                metrics["gemini_cached"] += cached

                # Est. Gemini Cost
                cost = (inp * PRICING[tier]["input"] +
                        outp * PRICING[tier]["output"] +
                        cached * PRICING[tier]["cached"]) / 1_000_000
                metrics["gemini_cost"] += cost

    # 4. Parse ChatGPT sessions
    chatgpt_sessions_count, total_chatgpt_in, total_chatgpt_out, total_chatgpt_cost, chatgpt_proj = scan_and_parse_sessions(openai_dir, "chatgpt")
    for p, met in chatgpt_proj.items():
        project_metrics[p]["chatgpt_sessions"] += met["sessions"]
        project_metrics[p]["chatgpt_in"] += met["in"]
        project_metrics[p]["chatgpt_out"] += met["out"]
        project_metrics[p]["chatgpt_cost"] += met["cost"]

    # 5. Parse Codex sessions
    codex_sessions_count, total_codex_in, total_codex_out, total_codex_cost, codex_proj = scan_and_parse_sessions(codex_dir, "codex")
    for p, met in codex_proj.items():
        project_metrics[p]["codex_sessions"] += met["sessions"]
        project_metrics[p]["codex_in"] += met["in"]
        project_metrics[p]["codex_out"] += met["out"]
        project_metrics[p]["codex_cost"] += met["cost"]

    # 6. Parse Copilot sessions across all extension log directories
    copilot_sessions_count = 0
    total_copilot_in = 0
    total_copilot_out = 0
    total_copilot_cost = 0.0
    for cop_dir in get_copilot_dirs():
        s_count, t_in, t_out, t_cost, p_proj = scan_and_parse_sessions(cop_dir, "copilot")
        copilot_sessions_count += s_count
        total_copilot_in += t_in
        total_copilot_out += t_out
        total_copilot_cost += t_cost
        for p, met in p_proj.items():
            project_metrics[p]["copilot_sessions"] += met["sessions"]
            project_metrics[p]["copilot_in"] += met["in"]
            project_metrics[p]["copilot_out"] += met["out"]
            project_metrics[p]["copilot_cost"] += met["cost"]

    # Calculate global sums
    total_claude_in = 0
    total_claude_out = 0
    total_claude_create = 0
    total_claude_read = 0
    total_claude_cost = 0.0

    total_gemini_in = 0
    total_gemini_out = 0
    total_gemini_cached = 0
    total_gemini_cost = 0.0

    for path_str, m in project_metrics.items():
        total_claude_in += m["claude_in"]
        total_claude_out += m["claude_out"]
        total_claude_create += m["claude_create"]
        total_claude_read += m["claude_read"]
        total_claude_cost += m["claude_cost"]

        total_gemini_in += m["gemini_in"]
        total_gemini_out += m["gemini_out"]
        total_gemini_cached += m["gemini_cached"]
        total_gemini_cost += m["gemini_cost"]

    # Render Executive AI Cognitive Resource Report
    print_header("AI COGNITIVE RESOURCE REPORT")
    print(f"{GREY}Report Date: {time.strftime('%A, %d %B %Y')} — UK System Standard{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('CLAUDE CODE RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {claude_sessions_count:<42} │")
    print(f"│  • Input Tokens Transmitted: {f'{total_claude_in:,}':<42} │")
    print(f"│  • Output Tokens Generated:  {f'{total_claude_out:,}':<42} │")
    print(f"│  • Cache Creation Volume:   {f'{total_claude_create:,}':<42} │")
    print(f"│  • Cache Read Hits Volume:   {f'{total_claude_read:,}':<42} │")
    print(f"│  • Estimated Claude Cost:    ${total_claude_cost:,.2f}{' ' * max(0, 42-len(f'${total_claude_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('GEMINI CLI RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {gemini_sessions_count:<42} │")
    print(f"│  • Input Tokens Transmitted: {f'{total_gemini_in:,}':<42} │")
    print(f"│  • Output Tokens Generated:  {f'{total_gemini_out:,}':<42} │")
    print(f"│  • Context Cached Volume:    {f'{total_gemini_cached:,}':<42} │")
    print(f"│  • Estimated Gemini Cost:    ${total_gemini_cost:,.2f}{' ' * max(0, 42-len(f'${total_gemini_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('CHATGPT RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {chatgpt_sessions_count:<42} │")
    print(f"│  • Input Tokens Transmitted: {f'{total_chatgpt_in:,}':<42} │")
    print(f"│  • Output Tokens Generated:  {f'{total_chatgpt_out:,}':<42} │")
    print(f"│  • Estimated ChatGPT Cost:   ${total_chatgpt_cost:,.2f}{' ' * max(0, 42-len(f'${total_chatgpt_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('CODEX RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {codex_sessions_count:<42} │")
    print(f"│  • Input Tokens Transmitted: {f'{total_codex_in:,}':<42} │")
    print(f"│  • Output Tokens Generated:  {f'{total_codex_out:,}':<42} │")
    print(f"│  • Estimated Codex Cost:     ${total_codex_cost:,.2f}{' ' * max(0, 42-len(f'${total_codex_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('GITHUB COPILOT RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {copilot_sessions_count:<42} │")
    print(f"│  • Input Tokens Transmitted: {f'{total_copilot_in:,}':<42} │")
    print(f"│  • Output Tokens Generated:  {f'{total_copilot_out:,}':<42} │")
    print(f"│  • Estimated Copilot Cost:   ${total_copilot_cost:,.2f}{' ' * max(0, 42-len(f'${total_copilot_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    aider_cost_label = f"${total_aider_cost:,.4f}" if total_aider_cost > 0 else "local (Ollama — no charge)"
    print(f"{GOLD}{BOLD}{make_box_header('AIDER RESOURCES')}{RESET}")
    print(f"│  • Active Sessions Tracked: {aider_sessions_count:<42} │")
    print(f"│  • Total Tokens Processed:  {f'{total_aider_tokens:,}':<42} │")
    print(f"│  • Estimated Aider Cost:    {aider_cost_label:<42} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    print(f"{GOLD}{BOLD}{make_box_header('GLOBAL COGNITIVE ALLOCATION')}{RESET}")
    total_sessions = (
        claude_sessions_count + gemini_sessions_count +
        chatgpt_sessions_count + codex_sessions_count + copilot_sessions_count +
        aider_sessions_count
    )
    total_cost = (
        total_claude_cost + total_gemini_cost +
        total_chatgpt_cost + total_codex_cost + total_copilot_cost + total_aider_cost
    )
    print(f"│  • Total AI Sessions:       {total_sessions:<42} │")
    print(f"│  • Combined Estimated Cost:  ${total_cost:,.2f}{' ' * max(0, 42-len(f'${total_cost:,.2f}'))} │")
    print(f"{GOLD}└{'─' * 71}┘{RESET}\n")

    # Render Project Breakdown Table
    print(f"{BOLD}PROJECT ALLOCATION ANALYSIS{RESET}")
    print(f"{GREY}{'─' * 70}{RESET}")
    print(f"{BOLD}{'Project / Directory':<36} {'Tool':<10} {'Sessions':<10} {'Est. Cost':<12}{RESET}")
    print(f"{GREY}{'─' * 70}{RESET}")

    # Sort projects by cost descending
    sorted_projects = sorted(project_metrics.items(), key=lambda x: (
        x[1]["claude_cost"] + x[1]["gemini_cost"] + x[1]["chatgpt_cost"] + x[1]["codex_cost"] + x[1]["copilot_cost"]
    ), reverse=True)
    
    for path_str, m in sorted_projects:
        formatted_project = format_path(path_str)
        # truncate project name if too long for layout
        if len(formatted_project) > 34:
            formatted_project = formatted_project[:31] + "..."
            
        printed_any = False
        tools_list = [
            ("Claude", m["claude_sessions"], m["claude_cost"]),
            ("Gemini", m["gemini_sessions"], m["gemini_cost"]),
            ("ChatGPT", m["chatgpt_sessions"], m["chatgpt_cost"]),
            ("Codex", m["codex_sessions"], m["codex_cost"]),
            ("Copilot", m["copilot_sessions"], m["copilot_cost"])
        ]
        
        for tool_name, sessions, cost in tools_list:
            if sessions > 0:
                proj_col = "" if printed_any else formatted_project
                print(f"{proj_col:<36} {tool_name:<10} {sessions:<10} ${cost:.2f}")
                printed_any = True

    print(f"{GREY}{'─' * 70}{RESET}")

def main():
    # If standard input is a TTY and user requested compact/statusline explicitly, run compact
    if sys.stdin.isatty():
        if "--statusline" in sys.argv or "--compact" in sys.argv or "-s" in sys.argv:
            run_compact_statusline_standalone()
            return
        run_standalone()
        return

    # Non-TTY mode: read stdin to see if it's a Gemini hook or Claude statusline
    try:
        input_str = sys.stdin.read()
        if not input_str.strip():
            # Warming up for Claude Code
            print(f"  {GREY}context: warming up…{RESET}")
            return
        data = json.loads(input_str)
    except Exception:
        # Fallback to warming up if we can't parse or read
        print(f"  {GREY}context: warming up…{RESET}")
        return

    # Check if this is a Gemini CLI hook
    if "hook_event_name" in data:
        event = data.get("hook_event_name")
        transcript_path = data.get("transcript_path")
        cwd = data.get("cwd", os.getcwd())

        # If it's SessionStart or AfterAgent, output the compact statusline via systemMessage
        if event in ("SessionStart", "AfterAgent"):
            status_text = ""
            if transcript_path:
                status_text = get_gemini_status_from_transcript(transcript_path, cwd)
            
            # Fallback if no turns are present in the current transcript (e.g. on SessionStart)
            if not status_text or "warming up…" in status_text:
                # Try finding the latest session for the current directory, excluding the current empty transcript
                latest_file, tool = get_latest_session_for_cwd(cwd, exclude_path=transcript_path)
                if latest_file and tool == "gemini":
                    status_text = get_gemini_status_from_transcript(latest_file, cwd)
                else:
                    status_text = f"{GREY}context: warming up…{RESET}"

            # Print to stderr so that Gemini CLI displays the statusline inline in the terminal
            sys.stderr.write(status_text + "\n")
            sys.stderr.flush()

            print(json.dumps({
                "systemMessage": status_text
            }))
        else:
            # For other hooks, return empty JSON to let the agent continue
            print(json.dumps({}))
    else:
        # Claude Code statusline payload
        run_statusline_with_data(data)

if __name__ == "__main__":
    main()
