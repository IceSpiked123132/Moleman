"""Model providers (claude, gemini, ollama). Standard library only, no pip installs."""
import json
import os
import sys
import time
import urllib.error
import urllib.request

from .prompt import system_prompt


class BrainFailed(Exception):
    """One failed call. The engine falls back to its rule brain for this tick."""


class HTTPBrain:
    """Asks an LLM what to do. Uses only the standard library (no pip install).
    providers: claude, gemini, ollama (local, free)."""

    DEFAULTS = {
        "claude": ("claude-haiku-5-5", "https://api.anthropic.com", "ANTHROPIC_API_KEY", 0),
        "gemini": ("gemini-flash-latest", "https://generativelanguage.googleapis.com", "GEMINI_API_KEY", 4),
        "ollama": ("llama3.1:8b", "http://localhost:11434", None, 0),
    }

    def __init__(self, provider, model, max_calls, delay, base_url):
        dmodel, dbase, envkey, ddelay = self.DEFAULTS[provider]
        self.provider = provider
        self.model = model or dmodel
        self.base = (base_url or dbase).rstrip("/")
        self.delay = ddelay if delay is None else delay
        self.max_calls, self.calls, self.fails_in_row = max_calls, 0, 0
        self.key = os.environ.get(envkey) if envkey else None
        if envkey and not self.key:
            sys.exit(f"Set {envkey} first (see the instructions).")

    def _post(self, url, headers, body):
        req = urllib.request.Request(url, json.dumps(body).encode(),
                                     {"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())

    def _ask(self, obs):
        system = system_prompt()
        if self.provider == "claude":
            d = self._post(self.base + "/v1/messages",
                           {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                           {"model": self.model, "max_tokens": 400, "system": system,
                            "messages": [{"role": "user", "content": obs}]})
            return d["content"][0]["text"]
        if self.provider == "gemini":
            d = self._post(f"{self.base}/v1beta/models/{self.model}:generateContent",
                           {"x-goog-api-key": self.key},
                           {"systemInstruction": {"parts": [{"text": system}]},
                            "contents": [{"role": "user", "parts": [{"text": obs}]}],
                            "generationConfig": {"maxOutputTokens": 2048,
                                                 "responseMimeType": "application/json"}})
            return d["candidates"][0]["content"]["parts"][0]["text"]
        d = self._post(self.base + "/api/chat", {},
                       {"model": self.model, "stream": False, "format": "json",
                        "options": {"temperature": 0.9},
                        "messages": [{"role": "system", "content": system},
                                     {"role": "user", "content": obs}]})
        return d["message"]["content"]

    def _ask_with_retry(self, obs):
        """Busy or rate limited servers (503, 429 and friends) are usually temporary, so wait and retry."""
        waits = [5, 15, 30, 60]
        for i in range(len(waits) + 1):
            try:
                return self._ask(obs)
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or i == len(waits) or (self.provider == 'ollama' and e.code == 500):
                    raise
                body = e.read().decode("utf8", "replace")[:300].replace("\n", " ")
                print(f"Server error (HTTP {e.code}): {body}\n  retrying in {waits[i]}s... (Ctrl+C to stop)", file=sys.stderr)
                time.sleep(waits[i])

    def decide(self, view):
        if self.calls >= self.max_calls:
            raise StopIteration("call budget reached (--max-calls)")
        self.calls += 1
        try:
            text = self._ask_with_retry(view["observation"])
            a = json.loads(text[text.index("{"): text.rindex("}") + 1])
            if not isinstance(a, dict):
                raise ValueError("reply was not a JSON object")
            self.fails_in_row = 0
            if self.delay:
                time.sleep(self.delay)
            return a
        except Exception as e:
            detail = f"{type(e).__name__}: {e}"
            if isinstance(e, urllib.error.HTTPError):
                detail = f"HTTP {e.code}: " + e.read().decode("utf8", "replace")[:300]
            print("LLM call failed ->", detail, file=sys.stderr)
            self.fails_in_row += 1
            if self.fails_in_row >= 5:
                raise StopIteration("5 failed LLM calls in a row. Check the key, the model name and your rate limits.")
            raise BrainFailed(detail)
