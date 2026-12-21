"""Offline tests using synthetic timelines. No live planner or Google access."""
import asyncio
from datetime import datetime, timedelta
import unittest
from unittest.mock import patch
import JarvisHUD as h


class PriorityTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,9)
        self.base=dict(id=1,title="Inbox",minutes=25,active=True,finished=False,
                       start="2026-12-21",priority="Normal",late=False)
        self.started=dict(self.base,id=2,title="Draft",steps=[
            dict(checked=True,label="private"),dict(checked=False,label="private")])
        self.tasks=[self.base,self.started]

    def alert(self,minutes):
        return dict(due=(self.now+timedelta(minutes=minutes)).timestamp(),title="Private label")

    def test_tie_and_priority(self):
        self.assertEqual(h.ranked_plan(self.tasks)[0]["id"],2)
        for change in (dict(priority="High"),dict(late=True,priority="Low")):
            self.assertEqual(h.ranked_plan([dict(self.base,**change),self.started])[0]["id"],1)
        self.assertEqual(h.ranked_plan([dict(self.started,finished=True),self.base]),[self.base])

    def test_resume(self):
        focus={"minutes":25}
        suggestion=h.plan_suggestion(self.tasks,[],None,self.now,focus=focus)
        self.assertIn("Resume at step 2",suggestion)
        self.assertNotIn("private",suggestion)
        self.assertEqual(focus["task"],2)
        another=h.focus_request("another option",focus)
        self.assertIn("Inbox",h.plan_suggestion(self.tasks,[],None,self.now,focus=another))
        self.assertIn("स्टेप 2",h.priority_summary(self.now,self.tasks,[],[],hi=True))
        self.assertIn("Resume at step 2",h.priority_summary(self.now,self.tasks,[],[]))

    def test_buffer_and_due_minute(self):
        alerts=[self.alert(29),self.alert(29),self.alert(1445)]
        blocks=h.time_blocks(self.tasks,None,self.now,5,alerts=alerts)
        self.assertEqual(blocks["rows"][0]["kind"],"reminder")
        self.assertEqual(blocks["rows"][1]["start"],"09:30")
        self.assertEqual(blocks["rows"][1]["title"],"Draft")
        self.assertNotIn("Private label",str(blocks))
        self.assertEqual(len(blocks["rows"]),3)
        self.assertIn("No task fits",h.plan_suggestion(self.tasks,alerts,None,self.now,5))

    def test_meeting_and_followup(self):
        cal={"events":[dict(time="09:15-09:45",title="Meeting")]}
        marker=dict(self.alert(20),client=True)
        rows=h.time_blocks(self.tasks,cal,self.now,5,alerts=[marker])["rows"]
        self.assertEqual([r["start"] for r in rows[:3]],["09:15","09:20","09:50"])
        self.assertIn("client follow-up",h.plan_suggestion(self.tasks,[marker],None,self.now,focus={"minutes":60}))
        self.assertIn("due now",h.plan_suggestion(self.tasks,[dict(self.alert(0),client=True)],None,self.now))

    def test_planner_reads_client_deadlines(self):
        records=[dict(company="Private",stage="Active",due=1)]
        with patch.object(h,"plan_items",return_value=self.tasks), patch.object(h,"reminders",return_value=[]), \
             patch.object(h,"clients",return_value={"items":records}), patch.object(h,"refresh_google_state",return_value=False):
            plan=asyncio.run(h.daily_plan({"action":"list"}))
        self.assertIn("client follow-up",plan["suggestion"])
        self.assertNotIn("Private",str(plan))
