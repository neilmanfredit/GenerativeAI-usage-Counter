import os
import sys
import json
import unittest
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

# Ensure the directory containing statusline.py is in sys.path
sys.path.insert(0, str(Path(__file__).parent.resolve()))

import statusline

class TestStatuslineFallback(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory to act as CLAUDE_DIR and GEMINI_CLI_HOME
        self.test_dir = tempfile.TemporaryDirectory()
        self.claude_dir = Path(self.test_dir.name) / ".claude"
        self.gemini_dir = Path(self.test_dir.name) / ".gemini"
        self.openai_dir = Path(self.test_dir.name) / ".openai"
        self.codex_dir = Path(self.test_dir.name) / ".codex"
        self.copilot_dir = Path(self.test_dir.name) / "copilot"
        
        self.claude_dir.mkdir(parents=True, exist_ok=True)
        self.gemini_dir.mkdir(parents=True, exist_ok=True)
        self.openai_dir.mkdir(parents=True, exist_ok=True)
        self.codex_dir.mkdir(parents=True, exist_ok=True)
        self.copilot_dir.mkdir(parents=True, exist_ok=True)
        
        # Override the environment variables used by statusline.py
        self.original_claude_dir = os.environ.get("CLAUDE_DIR")
        self.original_gemini_home = os.environ.get("GEMINI_CLI_HOME")
        self.original_openai_dir = os.environ.get("OPENAI_DIR")
        self.original_codex_dir = os.environ.get("CODEX_DIR")
        self.original_local_appdata = os.environ.get("LOCALAPPDATA")
        self.original_appdata = os.environ.get("APPDATA")
        
        os.environ["CLAUDE_DIR"] = str(self.claude_dir)
        os.environ["GEMINI_CLI_HOME"] = str(self.gemini_dir)
        os.environ["OPENAI_DIR"] = str(self.openai_dir)
        os.environ["CODEX_DIR"] = str(self.codex_dir)
        os.environ["LOCALAPPDATA"] = str(self.copilot_dir)
        os.environ["APPDATA"] = str(self.copilot_dir)
        
    def tearDown(self):
        # Restore environment variables
        if self.original_claude_dir is not None:
            os.environ["CLAUDE_DIR"] = self.original_claude_dir
        else:
            os.environ.pop("CLAUDE_DIR", None)
            
        if self.original_gemini_home is not None:
            os.environ["GEMINI_CLI_HOME"] = self.original_gemini_home
        else:
            os.environ.pop("GEMINI_CLI_HOME", None)
            
        if self.original_openai_dir is not None:
            os.environ["OPENAI_DIR"] = self.original_openai_dir
        else:
            os.environ.pop("OPENAI_DIR", None)
            
        if self.original_codex_dir is not None:
            os.environ["CODEX_DIR"] = self.original_codex_dir
        else:
            os.environ.pop("CODEX_DIR", None)
            
        if self.original_local_appdata is not None:
            os.environ["LOCALAPPDATA"] = self.original_local_appdata
        else:
            os.environ.pop("LOCALAPPDATA", None)
            
        if self.original_appdata is not None:
            os.environ["APPDATA"] = self.original_appdata
        else:
            os.environ.pop("APPDATA", None)
            
        # Clean up temporary directory
        self.test_dir.cleanup()

    def test_format_path(self):
        """Test formatting of directory paths into home-relative syntax."""
        with patch("pathlib.Path.home") as mock_home:
            mock_home.return_value = Path("/home/Konsolecode")
            # Inside home
            self.assertEqual(statusline.format_path("/home/Konsolecode/project"), "~/project")
            # Matches home exactly
            self.assertEqual(statusline.format_path("/home/Konsolecode"), "~")
            # Outside home
            self.assertEqual(statusline.format_path("/var/log"), "/var/log")

    def test_get_latest_session_for_cwd_claude(self):
        """Test scanning Claude projects and finding the latest modified log file."""
        cwd = "/home/Konsolecode/repos/konsole-claude-counter"
        
        # Create structured subfolders for projects mimicking Claude Code layout
        # project-1 folder
        proj_1_dir = self.claude_dir / "projects" / "home-Konsolecode-repos-konsole-claude-counter"
        proj_1_dir.mkdir(parents=True, exist_ok=True)
        
        session_1 = proj_1_dir / "session-1.jsonl"
        session_2 = proj_1_dir / "session-2.jsonl"
        
        # Write some logs showing the correct working directory (cwd)
        with open(session_1, "w") as f:
            f.write(json.dumps({"cwd": cwd}) + "\n")
            f.write(json.dumps({"message": {"id": "1", "usage": {"input_tokens": 100}}}) + "\n")
            
        with open(session_2, "w") as f:
            f.write(json.dumps({"cwd": cwd}) + "\n")
            f.write(json.dumps({"message": {"id": "2", "usage": {"input_tokens": 200}}}) + "\n")
            
        # Set modification times to control which is latest
        now = time.time()
        os.utime(session_1, (now - 100, now - 100))
        os.utime(session_2, (now - 10, now - 10))
        
        latest_file, tool = statusline.get_latest_session_for_cwd(cwd)
        self.assertEqual(tool, "claude")
        self.assertEqual(latest_file.resolve(), session_2.resolve())
        
        # Test excluding session_2
        latest_file, tool = statusline.get_latest_session_for_cwd(cwd, exclude_path=session_2)
        self.assertEqual(tool, "claude")
        self.assertEqual(latest_file.resolve(), session_1.resolve())

    def test_get_latest_session_for_cwd_gemini(self):
        """Test scanning Gemini chats and finding the latest session."""
        cwd = "/home/Konsolecode/repos/konsole-claude-counter"
        
        # Create projects.json mapping inside gemini directory
        projects_json = self.gemini_dir / "projects.json"
        with open(projects_json, "w") as f:
            json.dump({
                "projects": {
                    cwd: "konsole-claude-counter"
                }
            }, f)
            
        # Create chats directory
        chats_dir = self.gemini_dir / "tmp" / "konsole-claude-counter" / "chats"
        chats_dir.mkdir(parents=True, exist_ok=True)
        
        session_1 = chats_dir / "session-abc.jsonl"
        session_2 = chats_dir / "session-def.jsonl"
        
        with open(session_1, "w") as f:
            f.write(json.dumps({"id": "1", "type": "gemini", "model": "flash", "tokens": {"input": 1000, "output": 200, "cached": 0}}) + "\n")
            
        with open(session_2, "w") as f:
            f.write(json.dumps({"id": "2", "type": "gemini", "model": "flash", "tokens": {"input": 2000, "output": 400, "cached": 0}}) + "\n")
            
        now = time.time()
        os.utime(session_1, (now - 100, now - 100))
        os.utime(session_2, (now - 10, now - 10))
        
        latest_file, tool = statusline.get_latest_session_for_cwd(cwd)
        self.assertEqual(tool, "gemini")
        self.assertEqual(latest_file.resolve(), session_2.resolve())
        
        # Exclude session_2
        latest_file, tool = statusline.get_latest_session_for_cwd(cwd, exclude_path=session_2)
        self.assertEqual(tool, "gemini")
        self.assertEqual(latest_file.resolve(), session_1.resolve())

    def test_get_gemini_status_from_transcript(self):
        """Test parsing of Gemini transcript to produce the status line."""
        cwd = "/home/Konsolecode/repos/konsole-claude-counter"
        transcript = self.gemini_dir / "session-123.jsonl"
        
        # Scenario 1: File doesn't exist
        status = statusline.get_gemini_status_from_transcript(transcript, cwd)
        self.assertIn("warming up", status)
        
        # Scenario 2: Empty file
        transcript.touch()
        status = statusline.get_gemini_status_from_transcript(transcript, cwd)
        self.assertIn("warming up", status)
        
        # Scenario 3: Valid Gemini session
        with open(transcript, "w") as f:
            # Turn 1
            f.write(json.dumps({"id": "1", "type": "gemini", "model": "flash", "tokens": {"input": 10000, "output": 500, "cached": 1000}}) + "\n")
            # Turn 2
            f.write(json.dumps({"id": "2", "type": "gemini", "model": "flash", "tokens": {"input": 50000, "output": 1000, "cached": 5000}}) + "\n")
            
        status = statusline.get_gemini_status_from_transcript(transcript, cwd)
        # Verify that each line starts with exactly two spaces of padding
        for line in status.splitlines():
            self.assertTrue(line.startswith("  "))
        # Should show display name, directory name, progress bar, percentage, token usage, and cost
        self.assertIn("[Gemini Flash]", status)
        self.assertIn("konsole-claude-counter", status)
        self.assertIn(" 5% ", status)  # 50k out of 1000k is 5%
        self.assertIn("50.0k/1000k", status)
        
        # Cost calculation verification:
        # Turn 1: Flash pricing (Input: 0.075/M, Output: 0.30/M, Cached: 0.01875/M)
        # In: 10000 * 0.075/1e6 = 0.00075
        # Out: 500 * 0.30/1e6 = 0.000150
        # Cached: 1000 * 0.01875/1e6 = 0.00001875
        # Turn 1 total = 0.00091875
        # Turn 2:
        # In: 50000 * 0.075/1e6 = 0.00375
        # Out: 1000 * 0.30/1e6 = 0.0003
        # Cached: 5000 * 0.01875/1e6 = 0.00009375
        # Turn 2 total = 0.00414375
        # Total cost = 0.0050625 => $0.0051
        self.assertIn("$0.0051", status)

    def test_get_claude_status_from_log(self):
        """Test parsing of Claude log to produce the status line."""
        cwd = "/home/Konsolecode/repos/konsole-claude-counter"
        log = self.claude_dir / "session-abc.jsonl"
        
        # Scenario 1: File doesn't exist
        status = statusline.get_claude_status_from_log(log, cwd)
        self.assertIn("warming up", status)
        
        # Scenario 2: Valid Claude session
        with open(log, "w") as f:
            f.write(json.dumps({"cwd": cwd}) + "\n")
            f.write(json.dumps({"message": {"id": "1", "usage": {"input_tokens": 10000, "output_tokens": 500, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": 5000}}}) + "\n")
            
        status = statusline.get_claude_status_from_log(log, cwd)
        # Verify that each line starts with exactly two spaces of padding
        for line in status.splitlines():
            self.assertTrue(line.startswith("  "))
        self.assertIn("[Claude Sonnet]", status)
        self.assertIn("konsole-claude-counter", status)
        self.assertIn(" 5% ", status)  # 10k out of 200k is 5%
        self.assertIn("10.0k/200k", status)
        
        # Cost calculation verification:
        # Claude Pricing (Input: 3.00/M, Output: 15.00/M, Cache creation: 3.75/M, Cache read: 0.30/M)
        # In: 10k * 3/1e6 = 0.03
        # Out: 500 * 15/1e6 = 0.0075
        # Create: 1k * 3.75/1e6 = 0.00375
        # Read: 5k * 0.3/1e6 = 0.0015
        # Total = 0.03 + 0.0075 + 0.00375 + 0.0015 = 0.04275 => $0.04
        self.assertIn("$0.04", status)

    def test_main_gemini_hook_session_start_fallback(self):
        """Test the main hook fallback mechanism when SessionStart receives an empty/new transcript."""
        cwd = "/home/Konsolecode/repos/konsole-claude-counter"
        
        # 1. Register project mapping
        projects_json = self.gemini_dir / "projects.json"
        with open(projects_json, "w") as f:
            json.dump({
                "projects": {
                    cwd: "konsole-claude-counter"
                }
            }, f)
            
        chats_dir = self.gemini_dir / "tmp" / "konsole-claude-counter" / "chats"
        chats_dir.mkdir(parents=True, exist_ok=True)
        
        # 2. Setup a previous session (session-old.jsonl) with some valid turns
        old_session = chats_dir / "session-old.jsonl"
        with open(old_session, "w") as f:
            f.write(json.dumps({"id": "1", "type": "gemini", "model": "flash", "tokens": {"input": 45000, "output": 1200, "cached": 5000}}) + "\n")
        
        # Set older timestamp
        now = time.time()
        os.utime(old_session, (now - 100, now - 100))
        
        # 3. Setup a brand new empty session (session-new.jsonl) representing current startup
        new_session = chats_dir / "session-new.jsonl"
        new_session.touch()
        os.utime(new_session, (now, now))
        
        # 4. Prepare the SessionStart hook JSON stdin payload
        stdin_payload = {
            "hook_event_name": "SessionStart",
            "transcript_path": str(new_session),
            "cwd": cwd
        }
        
        # Mock sys.stdin.isatty to return False (non-TTY)
        # Mock sys.stdin.read to return our stdin_payload JSON
        # Capture sys.stdout to verify output
        with patch("sys.stdin.isatty", return_value=False), \
             patch("sys.stdin.read", return_value=json.dumps(stdin_payload)), \
             patch("sys.stdout.write") as mock_stdout_write:
            
            # Execute main
            statusline.main()
            
            # Retrieve what was written to stdout
            written_lines = [call[0][0] for call in mock_stdout_write.call_args_list]
            full_output = "".join(written_lines).strip()
            
            # Verify it printed valid JSON output matching schema
            data = json.loads(full_output)
            self.assertIn("systemMessage", data)
            
            # Verify the status text contains data from the OLD session, confirming the fallback worked!
            status_text = data["systemMessage"]
            self.assertIn("[Gemini Flash]", status_text)
            self.assertIn("konsole-claude-counter", status_text)
            self.assertIn(" 4% ", status_text)  # 45k / 1000k is 4.5%, cast to int is 4%
            self.assertIn("45.0k/1000k", status_text)
            self.assertIn("$0.0038", status_text)

    def test_extract_tokens_from_json(self):
        """Test recursive JSON token metrics extractor with diverse payload formats."""
        # Scenario 1: OpenAI ChatGPT standard usage format
        data1 = {"usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}
        inp, outp, tot = statusline.extract_tokens_from_json(data1)
        self.assertEqual((inp, outp, tot), (100, 50, 150))

        # Scenario 2: Nested usage
        data2 = {"session": {"details": {"input_tokens": 200, "output_tokens": 300, "totalTokens": 500}}}
        inp, outp, tot = statusline.extract_tokens_from_json(data2)
        self.assertEqual((inp, outp, tot), (200, 300, 500))

        # Scenario 3: List of messages/turns
        data3 = [
            {"promptTokens": 10, "completionTokens": 20},
            {"prompt_tokens": 30, "completion_tokens": 40}
        ]
        inp, outp, tot = statusline.extract_tokens_from_json(data3)
        self.assertEqual((inp, outp, tot), (40, 60, 0))

    def test_parse_tokens_from_file(self):
        """Test token parser with standard JSON, JSONLines, and text logs containing tokens."""
        # 1. Full JSON file
        json_file = Path(self.test_dir.name) / "test_session.json"
        with open(json_file, "w") as f:
            json.dump({"usage": {"prompt_tokens": 5000, "completion_tokens": 1000}}, f)
        inp, outp = statusline.parse_tokens_from_file(json_file)
        self.assertEqual((inp, outp), (5000, 1000))

        # 2. JSONLines file
        jsonl_file = Path(self.test_dir.name) / "test_session.jsonl"
        with open(jsonl_file, "w") as f:
            f.write(json.dumps({"prompt_tokens": 100, "completion_tokens": 50}) + "\n")
            f.write(json.dumps({"prompt_tokens": 200, "completion_tokens": 150}) + "\n")
        inp, outp = statusline.parse_tokens_from_file(jsonl_file)
        self.assertEqual((inp, outp), (300, 200))

        # 3. Raw Text Log file (matching with regexes)
        txt_file = Path(self.test_dir.name) / "copilot_telemetry.log"
        with open(txt_file, "w") as f:
            f.write("2026-07-26 INFO sent prompt: prompt_tokens: 1200\n")
            f.write("2026-07-26 INFO got response: completion_tokens: 400\n")
            f.write("2026-07-26 INFO telemetry logged: \"promptTokens\":300, \"completionTokens\":100\n")
        inp, outp = statusline.parse_tokens_from_file(txt_file)
        self.assertEqual((inp, outp), (1500, 500))

    def test_get_copilot_dirs(self):
        """Test Windows, macOS, and Linux Copilot path resolution."""
        # Test that Windows LOCALAPPDATA / APPDATA env variables are correctly resolved
        dirs = statusline.get_copilot_dirs()
        self.assertTrue(any("copilot" in str(d).lower() for d in dirs))
        
        # Test order and de-duplication
        dirs_resolved = [str(d) for d in dirs]
        self.assertEqual(len(dirs_resolved), len(set(dirs_resolved)))

    def test_scan_and_parse_sessions(self):
        """Test scanning directories recursively for session files and grouping by project."""
        # Create a mock project hierarchy in ~/.openai/
        proj_dir = self.openai_dir / "project-hat"
        proj_dir.mkdir(parents=True, exist_ok=True)
        
        sess_1 = proj_dir / "session-1.json"
        with open(sess_1, "w") as f:
            json.dump({
                "cwd": "/home/hat/repos/project-hat",
                "usage": {"prompt_tokens": 4000, "completion_tokens": 2000}
            }, f)
            
        sess_2 = proj_dir / "session-2.json"
        with open(sess_2, "w") as f:
            json.dump({
                "cwd": "/home/hat/repos/project-hat",
                "usage": {"prompt_tokens": 3000, "completion_tokens": 1000}
            }, f)

        sessions_count, total_in, total_out, total_cost, per_project = statusline.scan_and_parse_sessions(self.openai_dir, "chatgpt")
        
        self.assertEqual(sessions_count, 2)
        self.assertEqual(total_in, 7000)
        self.assertEqual(total_out, 3000)
        # Pricing for chatgpt: input 2.50/M, output 10.00/M
        # 7000 * 2.50 / 1e6 + 3000 * 10.00 / 1e6 = 0.0175 + 0.03 = 0.0475
        self.assertAlmostEqual(total_cost, 0.0475)
        self.assertIn("/home/hat/repos/project-hat", per_project)
        self.assertEqual(per_project["/home/hat/repos/project-hat"]["sessions"], 2)

    def test_run_standalone_all_providers(self):
        """Test that run_standalone outputs executive reporting sections and project tables for all 5 providers."""
        # 1. Mock Claude
        proj_claude = self.claude_dir / "projects" / "my-project"
        proj_claude.mkdir(parents=True, exist_ok=True)
        with open(proj_claude / "session.jsonl", "w") as f:
            f.write(json.dumps({"cwd": "/home/hat/repos/project-hat"}) + "\n")
            f.write(json.dumps({"message": {"id": "1", "usage": {"input_tokens": 10000, "output_tokens": 5000}}}) + "\n")

        # 2. Mock Gemini
        projects_json = self.gemini_dir / "projects.json"
        with open(projects_json, "w") as f:
            json.dump({"projects": {"/home/hat/repos/project-hat": "project-hat"}}, f)
        chats_dir = self.gemini_dir / "tmp" / "project-hat" / "chats"
        chats_dir.mkdir(parents=True, exist_ok=True)
        with open(chats_dir / "session-123.jsonl", "w") as f:
            f.write(json.dumps({"id": "1", "type": "gemini", "model": "flash", "tokens": {"input": 20000, "output": 10000, "cached": 0}}) + "\n")

        # 3. Mock ChatGPT
        with open(self.openai_dir / "chat.json", "w") as f:
            json.dump({
                "cwd": "/home/hat/repos/project-hat",
                "usage": {"prompt_tokens": 5000, "completion_tokens": 2000}
            }, f)

        # 4. Mock Codex
        with open(self.codex_dir / "codex.json", "w") as f:
            json.dump({
                "cwd": "/home/hat/repos/project-hat",
                "usage": {"prompt_tokens": 2000, "completion_tokens": 1000}
            }, f)

        # 5. Mock Copilot (inside LOCALAPPDATA / APPDATA)
        # Create GitHub Copilot subdirectory
        cop_local = self.copilot_dir / "GitHub Copilot"
        cop_local.mkdir(parents=True, exist_ok=True)
        with open(cop_local / "extension.log", "w") as f:
            f.write(json.dumps({"cwd": "/home/hat/repos/project-hat", "prompt_tokens": 1000, "completion_tokens": 500}) + "\n")

        # Capture run_standalone stdout
        with patch("sys.stdout.write") as mock_stdout_write:
            statusline.run_standalone()
            
            written_lines = [call[0][0] for call in mock_stdout_write.call_args_list]
            full_output = "".join(written_lines)
            
            # Verify headers and box titles are printed
            self.assertIn("AI COGNITIVE RESOURCE REPORT", full_output)
            self.assertIn("CLAUDE CODE RESOURCES", full_output)
            self.assertIn("GEMINI CLI RESOURCES", full_output)
            self.assertIn("CHATGPT RESOURCES", full_output)
            self.assertIn("CODEX RESOURCES", full_output)
            self.assertIn("GITHUB COPILOT RESOURCES", full_output)
            self.assertIn("GLOBAL COGNITIVE ALLOCATION", full_output)
            self.assertIn("PROJECT ALLOCATION ANALYSIS", full_output)
            
            # Verify project table displays our mock project
            self.assertIn("project-hat", full_output)
            self.assertIn("Claude", full_output)
            self.assertIn("Gemini", full_output)
            self.assertIn("ChatGPT", full_output)
            self.assertIn("Codex", full_output)
            self.assertIn("Copilot", full_output)

    def test_graceful_missing_path_failures(self):
        """Verify that all main parsing and status functions handle missing/invalid paths gracefully without throwing unhandled exceptions."""
        non_existent_path = Path("/this/path/does/not/exist/at/all/12345")
        
        # 1. parse_tokens_from_file with non-existent path
        inp, outp = statusline.parse_tokens_from_file(non_existent_path)
        self.assertEqual((inp, outp), (0, 0))
        
        # 2. scan_and_parse_sessions with non-existent path
        sessions, total_in, total_out, total_cost, proj = statusline.scan_and_parse_sessions(non_existent_path, "copilot")
        self.assertEqual(sessions, 0)
        self.assertEqual(total_in, 0)
        self.assertEqual(total_out, 0)
        self.assertEqual(total_cost, 0.0)
        self.assertEqual(len(proj), 0)
        
        # 3. get_gemini_quota_usage with non-existent path
        t_24h, t_7d, c_24h, c_7d = statusline.get_gemini_quota_usage(non_existent_path)
        self.assertEqual((t_24h, t_7d, c_24h, c_7d), (0, 0, 0.0, 0.0))
        
        # 4. get_claude_quota_usage with non-existent path
        t_24h, t_7d, c_24h, c_7d = statusline.get_claude_quota_usage(non_existent_path)
        self.assertEqual((t_24h, t_7d, c_24h, c_7d), (0, 0, 0.0, 0.0))
        
        # 5. get_latest_session_for_cwd with non-existent environment dirs
        with patch.dict(os.environ, {"CLAUDE_DIR": str(non_existent_path), "GEMINI_CLI_HOME": str(non_existent_path)}):
            latest_file, tool = statusline.get_latest_session_for_cwd("/some/cwd")
            self.assertIsNone(latest_file)
            self.assertIsNone(tool)

if __name__ == "__main__":
    unittest.main()
