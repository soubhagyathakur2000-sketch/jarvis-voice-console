"""Context tests using synthetic messages only."""
import unittest
import JarvisHUD as h


def thread(*messages):
    return [{"role": "assistant" if i%2 else "user", "content": m}
            for i,m in enumerate(messages)]


class ContextTests(unittest.TestCase):
    def test_overflow(self):
        turns = thread("Plan a two-day trip to Goa", "a"*14000, "continue", "b"*14000+"end", "next")
        window = h.conversation_window(turns)
        self.assertEqual(h.followup_anchor(window[:-1]),turns[0]["content"])
        self.assertLessEqual(sum(len(t["content"]) for t in window),18000)
        self.assertTrue(window[-2]["content"].endswith("end"))
        self.assertEqual(len(turns[1]["content"]),14000)

    def test_small_window_preserved(self):
        turns = thread("draft a letter", "x"*9000, "make it formal")
        self.assertEqual(h.conversation_window(turns),turns)

    def test_language(self):
        turns = thread("हिंदी में कहानी लिखो", "एक दिन", "आगे बताओ", "फिर")
        self.assertEqual(h.response_language("keep going","auto",turns),"hi")
        self.assertEqual(h.followup_anchor(turns), turns[0]["content"])

    def test_selection(self):
        for phrase in ("Explain the second one.", "दूसरा वाला समझाओ", "doosra wala batao", "option 2"):
            turns=thread("Compare tools","1. A\n2. B",phrase)
            self.assertTrue(h.short_followup(phrase))
            self.assertIn("item 2",h.followup_hint(turns))
        self.assertFalse(h.short_followup("Send option 2 to Anil"))

    def test_no_guess(self):
        for answer in ("1. A", "1. A\n2. B\n1. C\n2. D", "No options"):
            self.assertIn("Ask which",h.followup_hint(thread("Compare",answer,"the second one")))
        self.assertIn("Ask which",h.followup_hint(thread("option 2")))

    def test_stale_note(self):
        turns=thread("Old project","1. A\n2. B","option 2")
        turns[1]["refs"]=["1.2"]
        safe=h.memory_history(turns,[])
        self.assertEqual(safe,turns[-1:])
        self.assertIn("Ask which",h.followup_hint(safe))
