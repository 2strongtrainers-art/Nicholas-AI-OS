"""Regression checks at the actual metered media request boundaries."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_market_brief
import render_photo_intro


class MediaSpendPolicyTests(unittest.TestCase):
    renderers = (render_market_brief, render_photo_intro)

    def test_key_alone_or_disabled_policy_cannot_make_a_provider_request(self):
        for renderer in self.renderers:
            for flag in (None, "false", "", "0", "yes"):
                with self.subTest(renderer=renderer.__name__, flag=flag):
                    env = {"ELEVENLABS_API_KEY": "test-key-never-sent"}
                    if flag is not None:
                        env["ALLOW_PAID_AI"] = flag
                    with tempfile.TemporaryDirectory() as td:
                        target = Path(td) / "existing.mp3"
                        target.write_bytes(b"existing take")
                        with patch.dict(os.environ, env, clear=True), patch.object(
                            renderer.urllib.request, "urlopen"
                        ) as request:
                            with self.assertRaisesRegex(RuntimeError, "ALLOW_PAID_AI"):
                                renderer.tts("Do not generate this.", target)
                            request.assert_not_called()
                        self.assertEqual(target.read_bytes(), b"existing take")

    def test_explicit_permission_preserves_august_nick_request_and_audio(self):
        for renderer in self.renderers:
            with self.subTest(renderer=renderer.__name__), tempfile.TemporaryDirectory() as td:
                target = Path(td) / "take.mp3"
                audio = b"mock-audio" * 150
                response = MagicMock()
                response.__enter__.return_value.read.return_value = audio
                with patch.dict(os.environ, {
                    "ALLOW_PAID_AI": "true", "ELEVENLABS_API_KEY": "test-key-never-sent"
                }, clear=True), patch.object(
                    renderer.urllib.request, "urlopen", return_value=response
                ) as request:
                    renderer.tts("Approved test narration.", target)
                req = request.call_args.args[0]
                self.assertEqual(req.method, "POST")
                self.assertIn("/eZ6srIcJSJNcqcDrI68r?", req.full_url)
                self.assertEqual(json.loads(req.data)["text"], "Approved test narration.")
                self.assertEqual(json.loads(req.data)["model_id"], "eleven_multilingual_v2")
                self.assertEqual(target.read_bytes(), audio)

    def test_permission_without_credentials_still_cannot_send(self):
        for renderer in self.renderers:
            with self.subTest(renderer=renderer.__name__), patch.dict(
                os.environ, {"ALLOW_PAID_AI": "true"}, clear=True
            ), patch.object(renderer.urllib.request, "urlopen") as request:
                with self.assertRaisesRegex(RuntimeError, "ELEVENLABS_API_KEY"):
                    renderer.tts("No account key.", "/unused-test-output.mp3")
                request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
