"""Offline speech preparation and trigger checks."""
import unittest
import JarvisHUD as hud


class SpeechTests(unittest.TestCase):
    def test_listen(self):
        for text in ("Hey Jarvis", "jar vis", "जार्विस सुनो", "हे जारविस", "जार्‍विस", "जार्वीस", "Jarwis please"):
            self.assertEqual(hud.wake_phrase(text), "wake", text)

    def test_interrupt(self):
        for text in ("Jarvis stop", "जार्विस रुक जाओ", "Jarvis bas karo"):
            self.assertEqual(hud.wake_phrase(text), "stop", text)
        self.assertEqual(hud.wake_phrase("रुको"), "interrupt")

    def test_ignore(self):
        for text in ("", "Jarvis send my files", "jarvis 1", "Javis is here", "Jarvis अब", "jarvis 中文", "jarvison", "garvis", "jarvises", "जार्विस मौसम"):
            self.assertIsNone(hud.wake_phrase(text), text)

    def test_ambiguous_wake(self):
        for phrase in ("the jarvis", "a jarvis", "travis", "service", "jarvis are", "jarvisuno tomorrow", "what is javas", "jarvis listen to this"):
            self.assertIsNone(hud.wake_phrase(phrase),phrase)

    def test_partial_command(self):
        import numpy as np
        from unittest.mock import Mock, patch
        from types import SimpleNamespace
        ear=Mock()
        parts=[SimpleNamespace(text=t,no_speech_prob=p,avg_logprob=-0.5)
               for t,p in (("Jarvis",.1),("what time is it",.8))]
        ear.transcribe.return_value=(parts,None)
        with patch.object(hud,"ear",ear), patch("faster_whisper.audio.decode_audio",return_value=np.ones(8000)):
            self.assertIsNone(hud.detect_wake(b"sample"))
            self.assertNotIn("initial_prompt",ear.transcribe.call_args.kwargs)

    def test_clock(self):
        for time, expected in [("१ बजकर ३० मिनट","डेढ़ बजे"), ("२ बजकर ३० मिनट","ढाई बजे"),
                               ("१२ बजकर ४५ मिनट","पौने एक बजे"), ("४ बजकर १५ मिनट","सवा चार बजे"),
                               ("८ बजकर ३० मिनट","साढ़े आठ बजे"), ("१० बजे","दस बजे")]:
            self.assertEqual(hud.hindi_pronunciation(time), expected)

    def test_mixed(self):
        self.assertEqual(hud.hindi_pronunciation("Ravi को WhatsApp पर PDF भेजो"),"Ravi को व्हाट्सऐप पर पी डी एफ़ भेजो")
