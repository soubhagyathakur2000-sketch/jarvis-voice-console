"""Offline tests. No microphone, browser, account requests or model downloads."""
import unittest
from datetime import datetime
from unittest.mock import patch
import JarvisHUD as hud


class ConsoleTests(unittest.TestCase):
    def test_typed_multiplication(self):
        for expr in ("12 x 3","12X3","12 × 3","12 * 3"):
            self.assertEqual(hud.quick_answer(expr), "The answer is 36.")
        self.assertEqual(hud.quick_answer("12 ÷ 3"), "The answer is 4.")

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


    def test_hindi_voice(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        import numpy as np
        synth = Mock(return_value=(np.zeros(120), 24000))
        with patch.object(hud, "voice", SimpleNamespace(create=synth)), patch.object(hud, "phonemes", str):
            for choice in hud.HINDI_VOICES:
                hud.make_audio("आज meeting है", "george", 1, choice)
                self.assertEqual(synth.call_args.kwargs["voice"], choice)
            hud.make_audio("Tomorrow", "george")
            self.assertEqual(synth.call_args.kwargs["voice"], "bm_george")

    def test_expiration(self):
        with patch.object(hud.time, "monotonic", return_value=30000), patch.object(hud, "opened_at", 29900):
            with patch.object(hud, "last_input", 28199):
                self.assertLess(hud.remaining(), 0)
            with patch.object(hud, "last_input", 30000), patch.object(hud, "opened_at", 0):
                self.assertLess(hud.remaining(), 0)


if __name__ == "__main__":
    unittest.main()
