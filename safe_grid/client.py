"""Official-API client for Muse (single account, HTTPS only).

- API key is read ONLY from the environment (MUSE_API_KEY). It is never
  written to a file, never printed, and never included in logs or errors.
- Base URL from MUSE_API_BASE_URL; default is a clearly-marked placeholder
  the user must replace with the current official endpoint.
- stdlib urllib only; 30 s timeout; no telemetry, no other external URLs.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.muse.ai/v1"  # PLACEHOLDER — set MUSE_API_BASE_URL
ENV_API_KEY = "MUSE_API_KEY"
ENV_BASE_URL = "MUSE_API_BASE_URL"


class MuseApiError(RuntimeError):
    pass


class MuseClient:
    def __init__(self, api_key: str | None = None, base_url: str | None = None,
                 timeout: float = 30.0):
        key = api_key if api_key is not None else os.environ.get(ENV_API_KEY)
        if not key:
            raise MuseApiError(
                f"{ENV_API_KEY} is not set. Export it in your shell; "
                "never write it to a file in this repo."
            )
        self._api_key = key  # kept in memory only
        self.base_url = (base_url or os.environ.get(ENV_BASE_URL)
                         or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout

    def chat(self, prompt: str, model: str = "muse-default") -> str:
        """Send one chat prompt; return the assistant text."""
        url = f"{self.base_url}/chat/completions"
        payload = json.dumps({
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self._api_key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # Never include request headers/body (which carry the key) in errors.
            raise MuseApiError(f"API request failed: HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise MuseApiError(f"API request failed: {exc.reason}") from exc
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise MuseApiError("unexpected API response shape") from exc
