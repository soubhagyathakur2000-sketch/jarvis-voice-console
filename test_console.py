"""Offline tests. No microphone, browser, account requests or model downloads."""
import unittest
from datetime import datetime
from unittest.mock import patch
import JarvisHUD as hud


class ConsoleTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(hud.quick_answer("15 percent of 1000"), "The answer is 150.")
        self.assertIn("undefined", hud.quick_answer("10 divided by 0"))

    def test_hindi(self):
        self.assertIn("8:45", hud.quick_answer("अभी कितने बजे हैं", now=datetime(2026, 1, 2, 8, 45)))

    def test_greeting(self):
        with patch.object(hud, "greeting_period", return_value="morning"):
            self.assertEqual(hud.greeting(), "Good morning.")

    def test_cloud_unavailable(self):
        import asyncio
        with patch.object(hud, "GEMINI_KEY", ""):
            self.assertEqual(asyncio.run(hud.gemini_call(None, [], None))[-1], 401)


if __name__ == "__main__":
    unittest.main()
