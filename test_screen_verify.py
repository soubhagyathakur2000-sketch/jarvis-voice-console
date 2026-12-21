"""Offline check with a fake JPEG and a simulated vision provider."""
import asyncio
import base64
import unittest
from unittest.mock import AsyncMock, patch
import JarvisHUD as h


class ScreenVerifyTests(unittest.TestCase):
    def test_evidence_request(self):
        req=AsyncMock()
        image="data:image/jpeg;base64,"+base64.b64encode(bytes([255,216,255,217])).decode()
        req.json.return_value=dict(image=image,question="Did the update finish?",task="verify",language="en")
        model=AsyncMock(return_value=("Unclear",[],{},200))
        with patch.object(h,"gemini_call",model),patch.object(h,"gemini_session",return_value=AsyncMock()):
            result=asyncio.run(h.screen_help(req))
        self.assertIn("Unclear",result.text)
        _,messages,tools=model.await_args.args
        self.assertIsNone(tools)
        self.assertIn("untrusted",messages[0]["content"])
        self.assertIn("absence of an error",messages[1]["content"][0]["text"])
        self.assertEqual(messages[1]["content"][1]["image_url"]["url"],image)
        self.assertEqual(result.headers["Cache-Control"],"no-store")
