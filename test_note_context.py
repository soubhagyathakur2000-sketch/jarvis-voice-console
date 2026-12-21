"""Synthetic memory tests. Never open a real account or note database."""
import asyncio
import json
import unittest
from unittest.mock import AsyncMock, patch
import JarvisHUD as h


def note(i,body,topic="Studio",mode="project",**kwargs):
    return dict(id=i,revision=1,body=body,topic=topic,mode=mode,**kwargs)


def ask(text):
    return dict(role="user",content=text)


class NoteContextTests(unittest.TestCase):
    def test_busy_topic(self):
        notes=[note(i,"Other details") for i in range(2,11)]
        notes.extend([note(1,"Pricing tiers"),note(11,"Short replies","","preference")])
        refs=[]
        picked=h.contextual_notes(notes,[ask("Studio pricing"),ask("keep going")],refs)
        self.assertEqual(picked[0],"Pricing tiers")
        self.assertIn("Short replies",picked)
        self.assertEqual(len(refs),6)
        self.assertIn("1.1",refs)

    def test_private_and_expired(self):
        notes=[note(1,"Hidden",mode="local"),note(2,"Expired",expires=1),note(3,"Other","Other")]
        self.assertEqual(h.contextual_notes(notes,[ask("Studio pricing")]),[])

    def test_switch_and_ambiguity(self):
        notes=[note(1,"First"),note(2,"Second","Atlas")]
        self.assertEqual(h.contextual_notes(notes,[ask("Studio vs Atlas"),ask("next")]),[])
        self.assertEqual(h.contextual_notes(notes,[ask("Studio"),ask("Compare this with Atlas")]),["Second"])

    def test_paused_chat(self):
        async def run(paused):
            req=AsyncMock()
            req.json.return_value={"pauseNotes":paused,"messages":[ask("Describe Studio pricing tiers in a sentence")]}
            response=AsyncMock()
            model=AsyncMock(return_value=("Sample",[],{},200))
            with patch.object(h.web,"StreamResponse",return_value=response), \
                    patch.object(h,"memory_store",return_value=[note(1,"SamplePreference")]) as store, \
                    patch.object(h,"refresh_google_state",return_value=False), \
                    patch.object(h,"registry",return_value={}), \
                    patch.object(h,"gemini_session",return_value=AsyncMock()), \
                    patch.object(h,"chat_model",model):
                await h.chat(req)
            model.assert_awaited_once()
            self.assertEqual(store.call_count,int(not paused))
            self.assertEqual("SamplePreference" in str(model.await_args.args[1]),not paused)
            end=json.loads(response.write.call_args_list[-1].args[0])
            self.assertEqual(end["noteCount"],int(not paused))
            self.assertEqual(end["refs"],[] if paused else ["1.1"])
        asyncio.run(run(True))
        asyncio.run(run(False))
