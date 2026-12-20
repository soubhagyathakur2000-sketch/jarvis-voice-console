"""Offline scheduling checks using an isolated client database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import JarvisHUD as hud


class ClientTests(unittest.TestCase):
    def test_priorities(self):
        for query in ("Sales priorities", "Who should I contact first?", "आज सबसे पहले किसे कॉल करूँ?"):
            self.assertEqual(hud.brief_command(query), "priorities")
        rows = [
            dict(id=i, company="Example", stage=stage, due=due, amount=None, nextstep="private note")
            for i, (stage, due) in enumerate([
                ("Lost", 1), ("Completed", 1), ("Active", None), ("Lead", 200),
                ("Contacted", None), ("Proposal", None), ("Active", 125), ("Lead", 100)
            ])
        ]
        priorities = hud.sales_priorities(rows, 100, 200)
        self.assertEqual([item["id"] for item in priorities], [7, 6, 5])
        self.assertNotIn("private note", hud.sales_readout(dict(items=rows, priorities=priorities)))

    def test_schedule(self):
        with TemporaryDirectory() as folder, patch.object(hud, "CLIENT_DB", Path(folder) / "sample.db"):
            row = hud.clients(dict(action="save", company="Example", stage="Lead"))["items"][0]
            updated = hud.clients(dict(row, action="save", due=int(time.time()) + 200000))
            self.assertFalse(updated["priorities"])
            with self.assertRaises(ValueError):
                hud.clients(dict(row, action="save", due=None))
            cleared = hud.clients(dict(updated["items"][0], action="save", due=None))
            self.assertTrue(cleared["priorities"])
