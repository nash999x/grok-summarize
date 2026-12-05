"""Minimal Grok API client (stdlib `urllib` only)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

API_URL = "https://api.x.ai/v1/chat/completions"
DEFAULT_MODEL = "grok-4.7"
DEFAULT_TIMEOUT = 60


class GrokAPIError(Exception):
    """Raised when the Grok API call fails."""


class GrokClient:
    """Thin wrapper around the Grok chat completions endpoint."""

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL,
                 timeout: int = DEFAULT_TIMEOUT) -> None:
        key = (api_key or "").strip()
        if not key:
            raise ValueError("missing API key")
        self.api_key = key
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict]) -> str:
        """Send `messages` to the model and return the assistant's reply."""
        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }).encode("utf-8")
        request = urllib.request.Request(
            API_URL,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", "replace").strip()
            except Exception:
                detail = ""
            message = f"Grok API returned HTTP {exc.code}"
            if detail:
                message += f": {detail[:300]}"
            raise GrokAPIError(message) from exc
        except urllib.error.URLError as exc:
            raise GrokAPIError(f"could not reach the Grok API: {exc.reason}") from exc
        except TimeoutError as exc:
            raise GrokAPIError(f"Grok API request timed out after {self.timeout}s") from exc
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise GrokAPIError("Grok API returned a non-JSON response") from exc
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GrokAPIError("Grok API response had no message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise GrokAPIError("Grok API returned an empty reply")
        return content
