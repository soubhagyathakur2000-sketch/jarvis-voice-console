"""Offline regression checks for the Windows release."""
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import JarvisHUD as hud
import SessionKey

ROOT = Path(__file__).resolve().parent


class ReleaseTests(unittest.TestCase):
    def test_installer_matches_dashboard(self):
        self.assertIn("Phase 80", hud.HTML)
        setup = (ROOT / "Setup-Jarvis.cmd").read_text()
        start = (ROOT / "Install-and-Start.cmd").read_text()
        self.assertIn('findstr /x /c:"80"', start)
        self.assertLess(setup.index("--offline-check"), setup.index('jarvis-ready.txt" echo 80'))
        self.assertIn("call Setup-Jarvis.cmd --batch", start)
        self.assertIn("call Start-Jarvis.cmd", start)

    def test_menu_offline(self):
        child = subprocess.run(
            [sys.executable, "-I", "-B", "JarvisHUD.py", "--menu", "--free-menu"],
            cwd=ROOT, input="b\nq\n", capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(child.returncode, 0)
        self.assertIn("JARVIS  /  80", child.stdout)
        self.assertEqual(child.stdout.count("PASS "), 4)
        self.assertNotIn("FAIL ", child.stdout)

    def test_temporary_key_cleanup(self):
        def fake_run(path, run_name):
            self.assertEqual(os.environ["JARVIS_SESSION_GROQ"], "sample-key")
            self.assertNotIn("sample-key", " ".join(sys.argv))
            self.assertEqual(run_name, "__main__")
            raise KeyboardInterrupt()
        with patch.dict(os.environ), patch.object(sys, "argv", ["SessionKey.py"]), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("getpass.getpass", return_value="sample-key"), \
                patch("runpy.run_path", side_effect=fake_run):
            with self.assertRaises(KeyboardInterrupt):
                SessionKey.main()
            self.assertNotIn("JARVIS_SESSION_GROQ", os.environ)

    def test_no_automatic_listening(self):
        self.assertIn("let wakeStartup=false;", hud.HTML)

    def test_mixed_request_only_drafts(self):
        import JarvisTools
        with patch.object(hud, "tools", JarvisTools), patch.object(JarvisTools, "open_app") as launch:
            result = hud.workflow_command("open Notepad then set volume to 30 percent")
            self.assertEqual(result["draft"], [["Open app", "notepad"], ["Set volume", "30%"]])
            launch.assert_not_called()
