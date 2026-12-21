"""Exercise reminders with temporary local data and a fixed clock."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import JarvisHUD as h


class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,5,4,9,0)
        self.stamp=int(self.now.timestamp())
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for attr in ("REMINDER_DB","CLIENT_DB"):
            db=patch.object(h,attr,Path(tmp.name)/(attr+".db"))
            db.start()
            self.addCleanup(db.stop)

    def test_snooze(self):
        with patch.object(h.time,"time",return_value=self.stamp-100):
            row=h.reminders(dict(action="add",title="Test",due=self.stamp))[0]
        with patch.object(h.time,"time",return_value=self.stamp):
            request=dict(row,action="snooze")
            for invalid in [0,True,"10",25,1.5]:
                with self.assertRaises(ValueError):
                    h.reminders(dict(request,minutes=invalid))
            self.assertEqual(h.reminders(dict(request,minutes=30))[0]["due"],self.stamp+1800)
            with self.assertRaises(ValueError):
                h.reminders(request)
        self.assertEqual(h.snooze_seconds({}),600)

    def test_client_revision(self):
        with patch.object(h.time,"time",return_value=self.stamp-120):
            row=h.clients(dict(action="save",company="Sample",stage="Lead",due=self.stamp))["items"][0]
        with patch.object(h.time,"time",return_value=self.stamp):
            command=dict(action="snooze",id=-row["id"],revision=row["revision"],due=self.stamp,minutes=60)
            self.assertEqual(h.combined_reminders(command)[0]["due"],self.stamp+3600)
            with self.assertRaises(ValueError):
                h.combined_reminders(command)

    def test_morning(self):
        alerts=[dict(title="Private",due=self.stamp+x) for x in (-420,600,900,86400)]
        card=h.proactive_cards(self.now,[],alerts,None,0)[0]["text"]
        for part in ("due now: 1","09:10","less than 15 minutes"):
            self.assertIn(part,card)
        self.assertNotIn("Private",card)
        self.assertNotIn("Next reminder",h.proactive_cards(self.now,[],alerts[-1:],None,0)[0]["text"])
        self.assertIn("7 min",h.priority_summary(self.now,[],alerts,[]))
        self.assertIn("7 मिनट",h.priority_summary(self.now,[],alerts,[],hi=True))
