"""Tests for the Grok API client (network mocked, no real API calls)."""

import json
import unittest
import urllib.error
from types import SimpleNamespace
from unittest import mock

from grok_summarize.client import GrokAPIError, GrokClient


def _fake_response(payload):
    body = json.dumps(payload).encode("utf-8")
    response = mock.MagicMock()
    response.read.return_value = body
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def _chat_payload(text="TL;DR: Hello."):
    return {"choices": [{"message": {"role": "assistant", "content": text}}]}


class TestGrokClientInit(unittest.TestCase):
    def test_missing_key_raises(self):
        with self.assertRaises(ValueError):
            GrokClient("")
        with self.assertRaises(ValueError):
            GrokClient("   ")

    def test_key_is_stripped(self):
        client = GrokClient("  xai-test  ")
        self.assertEqual(client.api_key, "xai-test")


class TestGrokClientChat(unittest.TestCase):
    def test_chat_returns_assistant_text(self):
        with mock.patch(
            "grok_summarize.client.urllib.request.urlopen",
            return_value=_fake_response(_chat_payload("TL;DR: Done.")),
        ) as urlopen:
            client = GrokClient("xai-test")
            self.assertEqual(
                client.chat([{"role": "user", "content": "Summarize this."}]),
                "TL;DR: Done.",
            )
        request = urlopen.call_args[0][0]
        self.assertEqual(request.full_url, "https://api.x.ai/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer xai-test")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "grok-4.7")
        self.assertEqual(body["messages"][0]["content"], "Summarize this.")

    def test_chat_uses_custom_model(self):
        with mock.patch(
            "grok_summarize.client.urllib.request.urlopen",
            return_value=_fake_response(_chat_payload()),
        ) as urlopen:
            GrokClient("xai-test", model="grok-4.7").chat(
                [{"role": "user", "content": "hi"}]
            )
        body = json.loads(urlopen.call_args[0][0].data.decode("utf-8"))
        self.assertEqual(body["model"], "grok-4.7")

    def test_http_error_raises_grok_api_error(self):
        error = urllib.error.HTTPError(
            "https://api.x.ai/v1/chat/completions",
            401, "Unauthorized", None, None,
        )
        error.read = lambda: b'{"error": "bad key"}'
        with mock.patch(
            "grok_summarize.client.urllib.request.urlopen", side_effect=error
        ):
            with self.assertRaises(GrokAPIError) as ctx:
                GrokClient("xai-bad").chat([{"role": "user", "content": "hi"}])
        self.assertIn("401", str(ctx.exception))

    def test_non_json_response_raises_grok_api_error(self):
        response = mock.MagicMock()
        response.read.return_value = b"not json"
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        with mock.patch(
            "grok_summarize.client.urllib.request.urlopen", return_value=response
        ):
            with self.assertRaises(GrokAPIError):
                GrokClient("xai-test").chat([{"role": "user", "content": "hi"}])

    def test_missing_content_raises_grok_api_error(self):
        with mock.patch(
            "grok_summarize.client.urllib.request.urlopen",
            return_value=_fake_response({"choices": []}),
        ):
            with self.assertRaises(GrokAPIError):
                GrokClient("xai-test").chat([{"role": "user", "content": "hi"}])


if __name__ == "__main__":
    unittest.main()
