"""Offline planner tests. All writes use temporary SQLite files."""
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from datetime import date, timedelta
from pathlib import Path
import sqlite3
from contextlib import closing
import JarvisHUD as h


class StepTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=patch.object(h,"PLAN_DB",Path(tmp.name)/"plan.db")
        db.start()
        self.addCleanup(db.stop)
        self.today=date(2026,12,21)

    def run_plan(self,action="list",**data):
        return h.plan_items(dict(data,action=action,date=self.today.isoformat()),self.today)

    def create(self,repeat="Once",start=None):
        return self.run_plan("save",title="Draft",project="Sample",minutes=25,priority="Normal",
                             repeat=repeat,start=(start or self.today).isoformat(),steps=["First","Second"])[0]

    def toggle(self,row,pos,checked=True):
        return self.run_plan("step",id=row["id"],revision=row["revision"],pos=pos,checked=checked)[0]

    def test_complete_and_reopen(self):
        initial=self.create()
        partial=self.toggle(initial,0)
        self.assertFalse(partial["finished"])
        with self.assertRaises(ValueError):
            self.toggle(initial,1)
        done=self.toggle(partial,1)
        self.assertTrue(done["finished"])
        self.today+=timedelta(days=1)
        self.assertTrue(self.run_plan()[0]["finished"])
        self.assertFalse(self.toggle(done,0,False)["finished"])

    def test_daily(self):
        done=self.toggle(self.toggle(self.create("Daily"),0),1)
        self.assertTrue(done["finished"])
        self.today+=timedelta(days=1)
        row=self.run_plan()[0]
        self.assertFalse(row["finished"] or any(x["checked"] for x in row["steps"]))

    def test_edit_and_rollback(self):
        row=self.toggle(self.create(),0)
        for steps in (["x"," X "], ["x"*121], list(map(str,range(13)))):
            with self.assertRaises(ValueError):
                self.run_plan("save",**dict(row,steps=steps,title="Changed"))
        self.assertEqual(row,self.run_plan()[0])
        changed=self.run_plan("save",**dict(row,steps=["New","First"]))[0]
        self.assertEqual([x["checked"] for x in changed["steps"]],[False,True])
        self.assertEqual(self.run_plan("remove",id=changed["id"],revision=changed["revision"]),[])
        with closing(sqlite3.connect(h.PLAN_DB)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM plan_steps").fetchone()[0],0)

    def test_future(self):
        row=self.create(start=self.today+timedelta(days=1))
        with self.assertRaises(ValueError):
            self.toggle(row,0)

    def test_plain_task(self):
        row=self.create()
        row=self.run_plan("save",**dict(row,steps=[]))[0]
        self.assertNotIn("steps",row)
        self.assertTrue(self.run_plan("complete",id=row["id"],revision=row["revision"])[0]["finished"])
