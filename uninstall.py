#!/usr/bin/env python3
# konsole-claude-counter — uninstall.py
#
# A platform-agnostic, pure-Python uninstaller for the Claude Code statusline
# and Gemini CLI custom Corporate theme and hooks. This script works natively
# on Linux, macOS, and Windows without external dependencies.

import os
import sys
import json
import shutil
import time
from pathlib import Path

def print_step(msg):
    print(f"\033[38;5;178m•\033[0m {msg}")

def print_success(msg):
    print(f"\033[32m✔\033[0m {msg}")

def print_error(msg):
    print(f"\033[31m✘\033[0m {msg}", file=sys.stderr)

def backup_file(file_path):
    if file_path.exists():
        backup_path = file_path.with_suffix(f".json.bak.{int(time.time())}")
        try:
            shutil.copy2(file_path, backup_path)
            print_step(f"Created backup of existing configuration: {backup_path.name}")
        except Exception as e:
            print_error(f"Failed to create backup of {file_path.name}: {e}")

def main():
    print("\n\033[1;38;5;178m┌────────────────────────────────────────────────────────┐\033[0m")
    print("\033[1;38;5;178m│       KONSOLE CLAUDE COUNTER — UNIVERSAL UNINSTALLER   │\033[0m")
    print("\033[1;38;5;178m└────────────────────────────────────────────────────────┘\033[0m\n")

    home = Path.home()
    claude_dir = Path(os.environ.get("CLAUDE_DIR", home / ".claude"))
    gemini_dir = Path(os.environ.get("GEMINI_CLI_HOME", home / ".gemini"))
    local_bin_dir = home / ".local" / "bin"
    is_windows = os.name == "nt"

    # ---- 1. Revert Claude Code Integration ------------------------
    print("\033[1;36m[Claude Code Reversion]\033[0m")
    claude_settings = claude_dir / "settings.json"
    if claude_settings.exists():
        try:
            backup_file(claude_settings)
            with open(claude_settings, "r", encoding="utf-8") as f:
                settings_data = json.load(f)
            
            if "statusLine" in settings_data:
                del settings_data["statusLine"]
                with open(claude_settings, "w", encoding="utf-8") as f:
                    json.dump(settings_data, f, indent=4)
                print_success(f"Removed statusLine entry from {claude_settings}")
            else:
                print_step("No statusLine configuration detected in Claude settings.")
        except Exception as e:
            print_error(f"Failed to update Claude settings: {e}")

    # Remove Claude statusline files
    claude_python_file = claude_dir / "statusline.py"
    if claude_python_file.exists():
        try:
            claude_python_file.unlink()
            print_success(f"Deleted {claude_python_file}")
        except Exception as e:
            print_error(f"Failed to delete {claude_python_file}: {e}")

    claude_wrapper_sh = claude_dir / "konsole-claude-counter.sh"
    if claude_wrapper_sh.exists():
        try:
            claude_wrapper_sh.unlink()
            print_success(f"Deleted {claude_wrapper_sh}")
        except Exception as e:
            print_error(f"Failed to delete {claude_wrapper_sh}: {e}")

    claude_wrapper_bat = claude_dir / "konsole-claude-counter.bat"
    if claude_wrapper_bat.exists():
        try:
            claude_wrapper_bat.unlink()
            print_success(f"Deleted {claude_wrapper_bat}")
        except Exception as e:
            print_error(f"Failed to delete {claude_wrapper_bat}: {e}")

    # ---- 2. Revert Gemini CLI Integration -------------------------
    print("\n\033[1;35m[Gemini CLI Reversion]\033[0m")
    gemini_settings = gemini_dir / "settings.json"
    if gemini_settings.exists():
        try:
            backup_file(gemini_settings)
            with open(gemini_settings, "r", encoding="utf-8") as f:
                settings_data = json.load(f)

            # Revert UI/Theme Customisations
            ui = settings_data.get("ui", {})
            if ui:
                # Reset theme to classic if it is set to Corporate
                if ui.get("theme") == "Corporate":
                    ui["theme"] = "classic"
                    print_success("Reset default theme to 'classic'")

                # Delete Corporate from custom themes
                custom_themes = ui.get("customThemes", {})
                if "Corporate" in custom_themes:
                    del custom_themes["Corporate"]
                    print_success("Removed Corporate theme settings")
                if not custom_themes and "customThemes" in ui:
                    del ui["customThemes"]

                # Remove added footer settings
                for key in ["hideFooter", "footer"]:
                    if key in ui:
                        del ui[key]
                
                if not ui:
                    del settings_data["ui"]

            # Revert Hooks
            hooks = settings_data.get("hooks", {})
            if hooks:
                for hook in ["SessionStart", "AfterAgent"]:
                    if hook in hooks:
                        existing_groups = hooks[hook]
                        if isinstance(existing_groups, list):
                            new_groups = []
                            for group in existing_groups:
                                if isinstance(group, dict) and "hooks" in group and isinstance(group["hooks"], list):
                                    # Filter out statusline.py from the hooks list
                                    group["hooks"] = [
                                        h for h in group["hooks"]
                                        if not (isinstance(h, dict) and "statusline.py" in h.get("command", ""))
                                    ]
                                    if group["hooks"]:
                                        new_groups.append(group)
                                elif isinstance(group, dict) and "statusline.py" in group.get("command", ""):
                                    # Skip legacy flat style hook
                                    pass
                                else:
                                    new_groups.append(group)
                            
                            if new_groups:
                                hooks[hook] = new_groups
                            else:
                                del hooks[hook]
                                print_success(f"Removed Gemini hook: {hook}")
                        else:
                            if isinstance(existing_groups, dict) and "statusline.py" in existing_groups.get("command", ""):
                                del hooks[hook]
                                print_success(f"Removed Gemini hook: {hook}")
                if not hooks:
                    del settings_data["hooks"]
                    if "hooksConfig" in settings_data:
                        del settings_data["hooksConfig"]

            with open(gemini_settings, "w", encoding="utf-8") as f:
                json.dump(settings_data, f, indent=4)
            print_success(f"Successfully reverted Gemini settings -> {gemini_settings}")

        except Exception as e:
            print_error(f"Failed to update Gemini settings: {e}")

    # Remove Gemini statusline files
    gemini_python_file = gemini_dir / "statusline.py"
    if gemini_python_file.exists():
        try:
            gemini_python_file.unlink()
            print_success(f"Deleted {gemini_python_file}")
        except Exception as e:
            print_error(f"Failed to delete {gemini_python_file}: {e}")

    # ---- 3. Revert Unified CLI Utility ----------------------------
    print("\n\033[1;33m[Unified CLI Utility Reversion]\033[0m")
    for filename in ["cognitive-report", "cognitive-report.bat"]:
        target = local_bin_dir / filename
        if target.exists():
            try:
                target.unlink()
                print_success(f"Deleted CLI shortcut: {target}")
            except Exception as e:
                print_error(f"Failed to delete {target}: {e}")

    print("\n\033[1;32m┌────────────────────────────────────────────────────────┐\033[0m")
    print("\033[1;32m│              UNINSTALLATION COMPLETED SUCCESS!         │\033[0m")
    print("\033[1;32m└────────────────────────────────────────────────────────┘\033[0m\n")
    print("All statusline integrations and associated files have been cleanly uninstalled.\n")

if __name__ == "__main__":
    main()
