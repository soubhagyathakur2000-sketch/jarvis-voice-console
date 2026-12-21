"""Offline workspace draft and approval tests. No apps are opened."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import JarvisHUD as h
import JarvisTools as pc


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for obj,key,value in [(pc,"WORK_DB",Path(folder.name)/"flows.db"),(h,"tools",pc)]:
            ctx=patch.object(obj,key,value)
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_drafts_only(self):
        with patch.object(pc,"open_app") as app,patch.object(pc,"open_url") as url:
            for name,steps in h.WORKSPACE_TEMPLATES.items():
                draft=h.workflow_command("Jarvis, prepare "+name+" workspace.")
                self.assertEqual(draft["draft"],steps)
                review=h.workflow_review(dict(action="once",steps=draft["draft"]))
                self.assertEqual(review[0],"once")
                self.assertIn("https://",review[3])
                self.assertIn("browser",review[4])
            app.assert_not_called()
            url.assert_not_called()
            self.assertFalse(pc.WORK_DB.exists())

    def test_languages(self):
        for phrase in ["क्लाइंट रिव्यू वर्कस्पेस खोलो।","client review workspace kholo","open my client review workspace"]:
            self.assertEqual(h.workflow_command(phrase)["draftName"],"Client review")
        self.assertIn("problem",h.workflow_command("prepare unknown workspace"))
        self.assertEqual(h.workflow_command("run workflow client review")["phrase"],"client review")
        self.assertIsNone(h.workflow_command("How do I prepare a workspace?"))

    def test_combination(self):
        saved=pc.workflows({})
        combined=saved[0]["steps"]+saved[1]["steps"]
        pc.workflows(dict(action="save",steps=combined,name="Combined"))
        self.assertTrue(all(row in pc.workflows({}) for row in saved))
        with self.assertRaises(ValueError):
            h.workflow_review(dict(action="once",steps=combined*2))
        with self.assertRaises(ValueError):
            h.workflow_review(dict(action="once",steps=[["Open app","cmd"]]))

    def test_stop_on_failure(self):
        with patch.object(pc,"open_app",return_value={"error":"missing"}) as app,patch.object(pc,"open_url") as url:
            result=pc.run_reviewed_steps(h.WORKSPACE_TEMPLATES["Web development"])
            self.assertIn("step 1",result["error"])
            self.assertEqual(result["output"].count("Skipped"),2)
            app.assert_called_once()
            url.assert_not_called()
