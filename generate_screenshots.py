#!/usr/bin/env python3
# generate_screenshots.py
#
# Programmatically generates elegant, high-resolution terminal screenshots
# for both Claude Code and Gemini CLI statuslines, plus the standalone
# cognitive resource report, matching the Fredian Shield brand guidelines.

import os
import sys
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Brand Design Tokens
COLOR_PRIMARY_NAVY = (13, 27, 62)       # #0d1b3e
COLOR_ACCENT_GOLD  = (200, 168, 44)     # #c8a82c
COLOR_PURE_WHITE   = (255, 255, 255)   # #ffffff
COLOR_LIGHT_BLUE   = (240, 244, 248)   # #f0f4f8
COLOR_MUTED_TEXT   = (74, 85, 104)     # #4a5568

# Terminal Window Colors
COLOR_CHARCOAL_BG  = (22, 22, 22)       # #161616
COLOR_CHARCOAL_HDR = (45, 48, 59)       # #2d303b
COLOR_NAVY_HDR     = (26, 38, 74)       # #1a264a

COLOR_GREY_TEXT    = (124, 131, 137)   # #7c8389
COLOR_GREEN        = (184, 187, 38)    # #b8bb26
COLOR_YELLOW       = (250, 189, 47)    # #fabd2f
COLOR_RED          = (251, 73, 52)     # #fb4934
COLOR_BLUE         = (131, 165, 152)   # #83a598

# Window Chrome Buttons
BTN_RED            = (255, 95, 86)     # #ff5f56
BTN_YELLOW         = (255, 189, 46)    # #ffbd2e
BTN_GREEN          = (39, 201, 63)     # #27c93f

def find_font():
    """Finds a beautiful monospaced font on the system."""
    potential_paths = [
        "/usr/share/fonts/TTF/HackNerdFontMono-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/TTF/LiberationMono-Regular.ttf",
        "/usr/lib/REAPER/Resources/LiberationMono-Regular.ttf"
    ]
    for path in potential_paths:
        if os.path.exists(path):
            return path
    return None

def parse_ansi_line(text, default_color=COLOR_PURE_WHITE, is_bold=False):
    """Parses ANSI escape codes from a line and returns a list of (segment, color, bold)."""
    ansi_re = re.compile(r'\x1b\[([0-9;]*)m')
    segments = []
    
    current_color = default_color
    current_bold = is_bold
    
    color_map = {
        "30": (40, 40, 40),
        "31": COLOR_RED,
        "32": COLOR_GREEN,
        "33": COLOR_YELLOW,
        "34": COLOR_BLUE,
        "35": (211, 134, 155), # Magenta
        "36": (142, 192, 124), # Cyan
        "37": COLOR_GREY_TEXT,
        "90": COLOR_GREY_TEXT,
        "91": COLOR_RED,
        "92": COLOR_GREEN,
        "93": COLOR_YELLOW,
        "94": COLOR_BLUE,
        "95": (211, 134, 155),
        "96": (142, 192, 124),
        "97": COLOR_PURE_WHITE,
    }
    
    parts = ansi_re.split(text)
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            # This is an ANSI code
            codes = part.split(';')
            if '0' in codes or not part:
                current_color = default_color
                current_bold = is_bold
            if '1' in codes:
                current_bold = True
            
            # Check for 256-color gold (38;5;178)
            if len(codes) >= 3 and codes[0] == '38' and codes[1] == '5':
                if codes[2] == '178':
                    current_color = COLOR_ACCENT_GOLD
                else:
                    current_color = COLOR_YELLOW
            else:
                for c in codes:
                    if c in color_map:
                        current_color = color_map[c]
        else:
            # This is text content
            if part:
                segments.append((part, current_color, current_bold))
                
    return segments

def draw_terminal_window(width, height, title, lines_data, font_path, bg_color, header_color):
    """Draws a complete terminal window with standard OS chrome and text lines."""
    # Create high-res canvas (with super-sampling for pristine quality)
    scale = 2
    canvas_w, canvas_h = width * scale, height * scale
    
    img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Load fonts
    font_size = 14 * scale
    font_bold_size = 14 * scale
    
    if font_path:
        font = ImageFont.truetype(font_path, font_size)
        # Attempt to find bold partner if DejaVu or Hack is used
        bold_path = font_path.replace(".ttf", "-Bold.ttf").replace("Mono.ttf", "Mono-Bold.ttf")
        if not os.path.exists(bold_path):
            bold_path = font_path.replace("Mono", "Mono-Bold").replace("Regular", "Bold")
        if not os.path.exists(bold_path):
            bold_path = font_path
        font_bold = ImageFont.truetype(bold_path, font_bold_size)
    else:
        # Fallback
        font = ImageFont.load_default()
        font_bold = font

    # Draw rounded rectangle terminal background
    r = 10 * scale
    draw.rounded_rectangle([0, 0, canvas_w, canvas_h], radius=r, fill=bg_color)
    
    # Draw header bar
    draw.rounded_rectangle([0, 0, canvas_w, 32 * scale], radius=r, fill=header_color)
    # Overwrite bottom corners of header to make them square
    draw.rectangle([0, 32 * scale - r, canvas_w, 32 * scale], fill=header_color)
    
    # Draw window chrome controls (Red, Yellow, Green circles)
    btn_r = 5 * scale
    cy = 16 * scale
    draw.ellipse([15 * scale - btn_r, cy - btn_r, 15 * scale + btn_r, cy + btn_r], fill=BTN_RED)
    draw.ellipse([31 * scale - btn_r, cy - btn_r, 31 * scale + btn_r, cy + btn_r], fill=BTN_YELLOW)
    draw.ellipse([47 * scale - btn_r, cy - btn_r, 47 * scale + btn_r, cy + btn_r], fill=BTN_GREEN)
    
    # Draw centered header title
    title_font_size = 12 * scale
    title_font = ImageFont.truetype(font_path, title_font_size) if font_path else font
    tw = draw.textlength(title, font=title_font)
    draw.text(((canvas_w - tw) // 2, cy - 8 * scale), title, fill=COLOR_GREY_TEXT, font=title_font)
    
    # Render text lines
    x_offset = 20 * scale
    y_offset = 45 * scale
    line_height = 22 * scale
    
    for line in lines_data:
        curr_x = x_offset
        for text_segment, color, is_bold in line:
            active_font = font_bold if is_bold else font
            draw.text((curr_x, y_offset), text_segment, fill=color, font=active_font)
            # Advance pointer
            segment_w = draw.textlength(text_segment, font=active_font)
            curr_x += segment_w
        y_offset += line_height
        
    # Downscale to targeted size for clean anti-aliased output
    return img.resize((width, height), Image.Resampling.LANCZOS)

def create_claude_screenshot(font_path, output_dir):
    """Creates a beautiful mock terminal of Claude Code statusline integration."""
    title = "claude — Konsolecode@workspace: ~/repos/GenerativeAI-usage-Counter"
    
    # Define styled terminal lines
    # (text, color, is_bold)
    lines_data = [
        [("Konsolecode@workspace:~/repos/GenerativeAI-usage-Counter$ ", COLOR_GREEN, True), ("claude", COLOR_PURE_WHITE, False)],
        [("Claude Code ", (102, 217, 239), True), ("v0.2.9", COLOR_GREY_TEXT, False)],
        [("Communicating with server...", COLOR_GREY_TEXT, False)],
        [("", COLOR_PURE_WHITE, False)],
        [("> Refactoring complete. Running the unit tests to confirm success...", COLOR_PURE_WHITE, False)],
        [("  ✔ ", COLOR_GREEN, True), ("test_statusline.py - 6 tests passed successfully.", COLOR_PURE_WHITE, False)],
        [("", COLOR_PURE_WHITE, False)],
        # The 3-line statusline
        parse_ansi_line("\x1b[38;5;178m[Claude 3.5 Sonnet]\x1b[0m \x1b[90m|\x1b[0m 📁 GenerativeAI-usage-Counter \x1b[90m|\x1b[0m 🌿 main \x1b[32m+2\x1b[0m\x1b[33m~1\x1b[0m", default_color=COLOR_PURE_WHITE),
        parse_ansi_line("\x1b[32m████████░░\x1b[0m 80% (160k/200k) \x1b[90m|\x1b[0m \x1b[90m$1.42\x1b[0m", default_color=COLOR_PURE_WHITE),
        parse_ansi_line("5h \x1b[32m42%\x1b[0m\x1b[90m (2h15m)\x1b[0m \x1b[90m|\x1b[0m 7d \x1b[32m12%\x1b[0m\x1b[90m (3d04h)\x1b[0m", default_color=COLOR_PURE_WHITE),
        [("", COLOR_PURE_WHITE, False)],
        [("claude > ", COLOR_ACCENT_GOLD, True)]
    ]
    
    img = draw_terminal_window(800, 310, title, lines_data, font_path, COLOR_CHARCOAL_BG, COLOR_CHARCOAL_HDR)
    img.save(output_dir / "claude_statusline.png", "PNG")
    print(f"Generated {output_dir / 'claude_statusline.png'}")

def create_report_screenshot(font_path, output_dir):
    """Creates a beautiful mock terminal showing the output of cognitive-report."""
    title = "cognitive-report — Corporate Executive Resource Dashboard"
    
    # Standalone output report text with ANSI styling showing all 5 providers
    report_text = """Konsolecode@workspace:~/repos/GenerativeAI-usage-Counter$ cognitive-report
[38;5;178m┌────────────────────────────────────────────────────────────────────┐[0m
[38;5;178m│                    AI COGNITIVE RESOURCE REPORT                    │[0m
[38;5;178m└────────────────────────────────────────────────────────────────────┘[0m
[90mReport Date: Sunday, 26 July 2026 — UK System Standard[0m

[38;5;178m┌── CLAUDE CODE RESOURCES ──────────────────────────────────────────────┐[0m
│  • Active Sessions Tracked: 1                                          │
│  • Input Tokens Transmitted: 1,245,600                                  │
│  • Output Tokens Generated:  234,010                                    │
│  • Cache Creation Volume:   1,120,000                                  │
│  • Cache Read Hits Volume:   840,000                                    │
│  • Estimated Claude Cost:    4.82                                     │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[38;5;178m┌── GEMINI CLI RESOURCES ───────────────────────────────────────────────┐[0m
│  • Active Sessions Tracked: 5                                          │
│  • Input Tokens Transmitted: 5,334,731                                  │
│  • Output Tokens Generated:  21,774                                     │
│  • Context Cached Volume:    4,400,157                                  │
│  • Estimated Gemini Cost:    /usr/bin/bash.81                                      │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[38;5;178m┌── CHATGPT RESOURCES ──────────────────────────────────────────────────┐[0m
│  • Active Sessions Tracked: 3                                          │
│  • Input Tokens Transmitted: 120,400                                    │
│  • Output Tokens Generated:  45,800                                     │
│  • Estimated ChatGPT Cost:   /usr/bin/bash.76                                      │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[38;5;178m┌── CODEX RESOURCES ────────────────────────────────────────────────────┐[0m
│  • Active Sessions Tracked: 2                                          │
│  • Input Tokens Transmitted: 42,100                                     │
│  • Output Tokens Generated:  15,400                                     │
│  • Estimated Codex Cost:     /usr/bin/bash.18                                      │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[38;5;178m┌── GITHUB COPILOT RESOURCES ───────────────────────────────────────────┐[0m
│  • Active Sessions Tracked: 4                                          │
│  • Input Tokens Transmitted: 154,200                                    │
│  • Output Tokens Generated:  64,900                                     │
│  • Estimated Copilot Cost:   /usr/bin/bash.00                                      │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[38;5;178m┌── GLOBAL COGNITIVE ALLOCATION ────────────────────────────────────────┐[0m
│  • Total AI Sessions:       15                                         │
│  • Combined Estimated Cost:  5.77                                     │
[38;5;178m└───────────────────────────────────────────────────────────────────────┘[0m

[1mPROJECT ALLOCATION ANALYSIS[0m
[90m──────────────────────────────────────────────────────────────────────[0m
[1mProject / Directory                  Tool       Sessions   Est. Cost   [0m
[90m──────────────────────────────────────────────────────────────────────[0m
~/repos/GenerativeAI-usage-Counter   Gemini     3          /usr/bin/bash.81
                                     ChatGPT    1          /usr/bin/bash.76
                                     Copilot    1          /usr/bin/bash.00
~/repos/konsole-claude-counter       Claude     1          4.82
                                     Gemini     1          /usr/bin/bash.00
                                     Codex      1          /usr/bin/bash.18
~/repos                              Gemini     1          /usr/bin/bash.00
[90m──────────────────────────────────────────────────────────────────────[0m"""

    lines_data = []
    for line in report_text.splitlines():
        lines_data.append(parse_ansi_line(line, default_color=COLOR_PURE_WHITE))
        
    img = draw_terminal_window(800, 1050, title, lines_data, font_path, COLOR_CHARCOAL_BG, COLOR_CHARCOAL_HDR)
    img.save(output_dir / "cognitive_report.png", "PNG")
    print(f"Generated {output_dir / 'cognitive_report.png'}")

def create_copilot_screenshot(font_path, output_dir):
    """Creates a beautiful mock window representing VS Code / Visual Studio Copilot log console."""
    title = "Visual Studio Code — Output (GitHub Copilot)"
    
    lines_data = [
        [("[2026-07-26 13:14:02.124] [INFO] [default] Requesting completion for statusline.py", COLOR_GREY_TEXT, False)],
        [("[2026-07-26 13:14:02.341] [INFO] [default] Sending prompt to Copilot API...", COLOR_GREY_TEXT, False)],
        [("[2026-07-26 13:14:02.812] [INFO] [telemetry] Logged request metrics:", COLOR_BLUE, False)],
        parse_ansi_line('    {', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('      "model": "gpt-4o",', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('      "prompt_tokens": 1250,', COLOR_GREEN),
        parse_ansi_line('      "completion_tokens": 420,', COLOR_YELLOW),
        parse_ansi_line('      "total_tokens": 1670', COLOR_BLUE),
        parse_ansi_line('    }', default_color=COLOR_PURE_WHITE),
        [("[2026-07-26 13:14:02.825] [INFO] [default] Received 1 completion suggestion.", COLOR_GREEN, True)],
        [("[2026-07-26 13:14:02.828] [INFO] [default] Suggestion accepted by user.", COLOR_GREEN, True)]
    ]
    
    img = draw_terminal_window(800, 310, title, lines_data, font_path, COLOR_CHARCOAL_BG, COLOR_CHARCOAL_HDR)
    img.save(output_dir / "copilot_vscode.png", "PNG")
    print(f"Generated {output_dir / 'copilot_vscode.png'}")

def create_chatgpt_screenshot(font_path, output_dir):
    """Creates a beautiful mock window representing ChatGPT ~/.openai/ history session files."""
    title = "chatgpt — ~/.openai/session-817d792.json"
    
    lines_data = [
        parse_ansi_line('{', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('  "session_id": "sess_817d792",', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('  "cwd": "/home/nixadmin/repos/GenerativeAI-usage-Counter",', COLOR_ACCENT_GOLD),
        parse_ansi_line('  "timestamp": "2026-07-26T13:14:27Z",', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('  "model": "gpt-4o",', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('  "usage": {', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('    "prompt_tokens": 4500,', COLOR_GREEN),
        parse_ansi_line('    "completion_tokens": 1500,', COLOR_YELLOW),
        parse_ansi_line('    "total_tokens": 6000', COLOR_BLUE),
        parse_ansi_line('  }', default_color=COLOR_PURE_WHITE),
        parse_ansi_line('}', default_color=COLOR_PURE_WHITE)
    ]
    
    img = draw_terminal_window(800, 310, title, lines_data, font_path, COLOR_CHARCOAL_BG, COLOR_CHARCOAL_HDR)
    img.save(output_dir / "chatgpt_session.png", "PNG")
    print(f"Generated {output_dir / 'chatgpt_session.png'}")

def main():
    output_dir = Path(__file__).parent.resolve() / "docs"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    font_path = find_font()
    if font_path:
        print(f"Using high-quality monospaced font: {font_path}")
    else:
        print("Warning: Could not find system monospaced font. Using fallback.", file=sys.stderr)
        
    create_claude_screenshot(font_path, output_dir)
    create_report_screenshot(font_path, output_dir)
    create_copilot_screenshot(font_path, output_dir)
    create_chatgpt_screenshot(font_path, output_dir)
    
    print("\n✔ All screenshots programmatically generated inside docs/ successfully!")

if __name__ == "__main__":
    main()
