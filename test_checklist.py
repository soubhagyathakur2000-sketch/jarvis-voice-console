"""Exercise the voice command route with isolated planner data."""
import asyncio
from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch
import JarvisHUD as h


class VoiceChecklistTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        db=patch.object(h,"PLAN_DB",Path(folder.name)/"plan.db")
        db.start()
        self.addCleanup(db.stop)
        self.today=date.today()
        self.add("Work")

    def add(self,project):
        d=self.today.isoformat()
        h.plan_items(dict(action="save",title="Demo",project=project,date=d,start=d,
                          priority="Normal",repeat="Daily",minutes=20,steps=["Draft","Review"]),self.today)

    def ask(self,text,selection=None,hi=False):
        cmd=h.checklist_command(text,selection)
        self.assertIsNotNone(cmd)
        return h.checklist_reply(cmd,selection,self.today,hi)

    def test_repeated_and_undo(self):
        reply,key=self.ask("Jarvis, start checklist Demo.")
        self.assertIn("Draft",reply)
        reply,new=self.ask("Complete step one",key)
        self.assertIn("Review",reply)
        self.assertEqual(self.ask("Complete step 1",new)[1],new)
        self.assertEqual(self.ask("Next step",new)[1],new)
        done,latest=self.ask("complete step two",new)
        self.assertIn("2 of 2",done)
        self.assertTrue(h.plan_items({},self.today)[0]["finished"])
        self.assertIn("Draft",self.ask("undo step 1",latest)[0])
        self.assertFalse(h.plan_items({},self.today)[0]["finished"])

    def test_ambiguous(self):
        self.add("Other")
        self.assertIsNone(self.ask("Start checklist Demo")[1])
        self.assertIsNone(self.ask("Complete step two")[1])

    def test_stale(self):
        _,key=self.ask("select checklist demo")
        self.assertIsNone(self.ask("complete step two",dict(key,date=(self.today-timedelta(days=1)).isoformat()))[1])
        self.ask("complete step one",key)
        self.assertIsNone(self.ask("complete step two",key)[1])
        self.assertFalse(h.plan_items({},self.today)[0]["finished"])

    def test_hindi(self):
        _,key=self.ask("चेकलिस्ट शुरू करो Demo")
        text,new=self.ask("स्टेप एक पूरा करो।",key,True)
        self.assertIn("अगला स्टेप 2",text)
        self.assertIn("2 of 2",self.ask("step do complete karo",new)[0])

    def test_limits(self):
        _,key=self.ask("start checklist demo")
        for phrase in ["complete step thirteen","complete step one and two","complete step 0","complete step 3"]:
            self.ask(phrase,key)
        self.assertEqual(h.plan_items({},self.today)[0]["revision"],key["revision"])
        self.assertIsNone(h.checklist_command("next step"))
        self.assertIsNone(h.checklist_command("next",key))

    def test_chat_route(self):
        req=AsyncMock()
        req.json.return_value={"messages":[{"role":"user","content":"start checklist demo"}]}
        response=AsyncMock()
        with patch.object(h.web,"StreamResponse",return_value=response), patch.object(h,"chat_model",side_effect=AssertionError):
            asyncio.run(h.chat(req))
        rows=[json.loads(call.args[0]) for call in response.write.call_args_list]
        self.assertTrue(rows[0]["local"])
        self.assertIn("revision",rows[0]["checklist"])
        self.assertTrue(rows[-1]["done"])
