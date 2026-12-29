"""Model providers (claude, gemini, ollama). Standard library only, no pip installs.

Provider-agnostic by design: every provider gets the same system prompt, the same per-tick message
and the same checks. Only the transport differs, plus whatever the provider offers to enforce the
reply shape (Ollama takes a JSON schema in `format`). Swapping Ollama for an online model later
means picking another provider, nothing else.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

from . import checks, haggles, interests, letters, memory, plan, soul, workshop
from .prompt import PERSONA, system_prompt, user_message


class BrainFailed(Exception):
    """One failed call. The engine falls back to its rule brain for this tick."""


def reply_schema(option_ids):
    """JSON schema for the reply. The enum stops a small model from inventing an option id."""
    strokes = {"type": "array", "maxItems": workshop.MAX_STROKES, "items": {
        "type": "object",
        "properties": {"shape": {"type": "string", "enum": list(workshop.SHAPES)},
                       "color": {"type": "string", "enum": list(workshop.COLORS)},
                       **{k: {"type": "integer", "minimum": 0, "maximum": workshop.CANVAS - 1}
                          for k in ("x", "y", "r", "w", "h", "x2", "y2")}},
        "required": ["shape", "x", "y", "color"]}}
    block = {"type": "object", "properties": {
        "type": {"type": "string", "enum": list(workshop.BLOCK_TYPES)},
        "text": {"type": "string"},
        "style": {"type": "string", "enum": list(workshop.BLOCK_STYLES)}},
        "required": ["type", "text"]}
    return {
        "type": "object",
        "properties": {
            "thought": {"type": "string", "minLength": 20},
            "choice": {"type": "string", "enum": list(option_ids)},
            "content": {"type": "string"},
            "new_title": {"type": "string"},
            "note": {"type": "string"},
            "interest": {"type": "string"},
            "because": {"type": "string"},   # the soul entry this choice acts on (brain/soul.py)
            "strokes": strokes,
            "block": block,
            # Answers to letters he has read, and his keepsake box (engine world.handle_mail)
            "replies": {"type": "array", "maxItems": 5, "items": {
                "type": "object", "properties": {"code": {"type": "string"}, "text": {"type": "string", "maxLength": 140}},
                "required": ["code", "text"]}},
            "keep": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
            "let_go": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
            # Short plans (CR-16). Optional; plan.tidy drops it when the run has --steps 1.
            "then": {"type": "array", "maxItems": 2, "items": {
                "type": "object",
                "properties": {"choice": {"type": "string"}, "content": {"type": "string"},
                               "new_title": {"type": "string"}, "strokes": strokes, "block": block},
                "required": ["choice"]}},
        },
        "required": ["thought", "choice"],
    }


UNSUPPORTED = ("minLength", "maxLength", "minimum", "maximum", "maxItems", "minItems")


def strict_schema(schema):
    """The reply schema in the shape Claude's structured outputs accept: every object closed with
    additionalProperties false, length and number limits dropped (our checks and sanitizers enforce
    those anyway). The choice enum is dropped too, so the schema is the same every tick and the API
    compiles it once instead of on every call; checks.problems still catches an invented id."""
    if isinstance(schema, dict):
        out = {k: strict_schema(v) for k, v in schema.items() if k not in UNSUPPORTED}
        if out.get("type") == "object":
            out["additionalProperties"] = False
        return out
    if isinstance(schema, list):
        return [strict_schema(v) for v in schema]
    return schema


MAX_OPTIONAL = 24   # Anthropic refuses a schema with more optional fields than this (HTTP 400)


def count_optional(schema):
    """Optional properties in a schema, counted the way the API counts them."""
    n = 0
    if isinstance(schema, dict):
        if schema.get("type") == "object":
            n += len(schema.get("properties", {})) - len(schema.get("required", []))
        n += sum(count_optional(v) for v in schema.values())
    elif isinstance(schema, list):
        n += sum(count_optional(v) for v in schema)
    return n


def _require_all(schema):
    """Make every property of an object (and the objects inside it) required."""
    if isinstance(schema, dict):
        out = {k: _require_all(v) for k, v in schema.items()}
        if out.get("type") == "object" and "properties" in out:
            out["required"] = list(out["properties"])
        return out
    if isinstance(schema, list):
        return [_require_all(v) for v in schema]
    return schema


def claude_schema():
    s = strict_schema(reply_schema([]))
    s["properties"]["choice"] = {"type": "string"}
    # A follow-up step carries only choice, content and new_title here: the nested strokes and block
    # made the API answer "Schema is too complex" (HTTP 400). plan.tidy handles follow-ups without them.
    then = s["properties"]["then"]["items"]
    for k in ("strokes", "block"):
        then["properties"].pop(k, None)
    return s


def parse_reply(text):
    """Pull the JSON object out of a reply. Tolerates code fences and chatter around it; when there
    is no object at all, the error shows the start of what came back so a run log says why."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        shown = " ".join(text.split())[:120] or "(empty reply)"
        raise ValueError(f"reply had no JSON object: {shown!r}")
    a = json.loads(text[start: end + 1])
    if not isinstance(a, dict):
        raise ValueError("reply was not a JSON object")
    return a


class HTTPBrain:
    """Asks an LLM what to do, checks the reply, retries once with a nudge if it is weak.
    Defaults are pinned to cheap models for 24/7 runs (Ops CR-2): an alias like gemini-flash-latest
    can silently move to a much pricier model. Override with --model."""

    DEFAULTS = {
        "claude": ("claude-haiku-5-5", "https://api.anthropic.com", "ANTHROPIC_API_KEY", 0),
        "gemini": ("gemini-2.5-flash-lite", "https://generativelanguage.googleapis.com", "GEMINI_API_KEY", 4),
        "ollama": ("llama3.1:8b", "http://localhost:11434", None, 0),
    }
    TEMPERATURE = 0.7  # Ollama only; creativity should come from the prompt, not noise in the choice
    RETRIES = 1

    def __init__(self, provider, model, max_calls, delay, base_url, transport=None, steps=1):
        self.steps = max(1, min(3, int(steps or 1)))
        dmodel, dbase, envkey, ddelay = self.DEFAULTS[provider]
        self.provider = provider
        self.model = model or dmodel
        self.base = (base_url or dbase).rstrip("/")
        self.delay = ddelay if delay is None else delay
        self.max_calls, self.calls, self.fails_in_row = max_calls, 0, 0
        self.key = os.environ.get(envkey) if envkey else None
        if envkey and not self.key and transport is None:
            sys.exit(f"Set {envkey} first (see the instructions).")
        self.transport = transport or self._post
        self.models_seen = set()
        print(f"Brain: {self.provider}, model {self.model}", file=sys.stderr)
        self.grudges = {}
        self.stats = {"retries": 0, "still_flawed": 0}
        self.past = []  # his thoughts this run; the engine only keeps 6, openers and pet phrases need more

    # ------------------------------------------------------------ transport
    def _post(self, url, headers, body):
        req = urllib.request.Request(url, json.dumps(body).encode(),
                                     {"Content-Type": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())

    def _ask(self, system, msg, option_ids, schema=None):
        """One request. `schema`: the JSON schema of the reply; None means the tick reply."""
        if self.provider == "claude":
            d = self.transport(self.base + "/v1/messages",
                               {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                               {"model": self.model, "max_tokens": 2000,
                                # the fixed system text is cached (reads cost a tenth of normal input);
                                # runs make several calls a few seconds apart, so most calls hit it
                                "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                                # Haiku 5.5 thinks by default and thinking counts toward max_tokens (Ops CR-1):
                                # low effort keeps it short, 2000 leaves room for the reply.
                                # format: structured outputs, so the reply is always the JSON object
                                # (run 4 had ticks where Haiku answered in plain prose).
                                "output_config": {"effort": "low",
                                                  "format": {"type": "json_schema",
                                                             "schema": schema or claude_schema()}},
                                "messages": [{"role": "user", "content": msg}]})
            self._note_model(d.get("model"))
            self._note_usage(d.get("usage"))
            if d.get("stop_reason") in ("max_tokens", "refusal"):
                raise ValueError(f"Claude stopped early ({d['stop_reason']})")
            return "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text")
        if self.provider == "gemini":
            d = self.transport(f"{self.base}/v1beta/models/{self.model}:generateContent",
                               {"x-goog-api-key": self.key},
                               {"systemInstruction": {"parts": [{"text": system}]},
                                "contents": [{"role": "user", "parts": [{"text": msg}]}],
                                "generationConfig": {"maxOutputTokens": 2048,
                                                     "responseMimeType": "application/json"}})
            self._note_model(d.get("modelVersion"))
            return d["candidates"][0]["content"]["parts"][0]["text"]
        d = self.transport(self.base + "/api/chat", {},
                           {"model": self.model, "stream": False, "format": schema or reply_schema(option_ids),
                            "options": {"temperature": self.TEMPERATURE, "num_ctx": 4096},
                            "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": msg}]})
        return d["message"]["content"]

    def _note_usage(self, usage):
        """Add one call's token counts to usage.json in the run folder (per UTC day), so real spend can be read off.
        Needs MORTIMER_USAGE_FILE (ops/live.py sets it); never stops a tick."""
        path = os.environ.get("MORTIMER_USAGE_FILE")
        if not path or not isinstance(usage, dict):
            return
        try:
            try:
                with open(path, encoding="utf8") as f:
                    days = json.load(f)
            except (OSError, ValueError):
                days = {}
            day = days.setdefault(time.strftime("%Y-%m-%d", time.gmtime()),
                                  {"calls": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0})
            day["calls"] += 1
            day["input"] += int(usage.get("input_tokens") or 0)
            day["output"] += int(usage.get("output_tokens") or 0)
            day["cache_read"] += int(usage.get("cache_read_input_tokens") or 0)
            day["cache_write"] += int(usage.get("cache_creation_input_tokens") or 0)
            days = dict(sorted(days.items())[-45:])
            with open(path + ".tmp", "w", encoding="utf8") as f:
                json.dump(days, f)
            os.replace(path + ".tmp", path)
        except Exception:
            pass

    def _note_model(self, name):
        """Print the model the API says answered, once per new name, so a run shows what really ran."""
        if name and name not in self.models_seen:
            self.models_seen.add(name)
            print(f"Brain: answers come from {name}", file=sys.stderr)

    def _ask_with_retry(self, system, msg, option_ids, schema=None):
        """Busy or rate limited servers (503, 429 and friends) are usually temporary, so wait and retry."""
        waits = [5, 15, 30, 60]
        for i in range(len(waits) + 1):
            try:
                return self._ask(system, msg, option_ids, schema)
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504) or i == len(waits) or (self.provider == "ollama" and e.code == 500):
                    raise
                body = e.read().decode("utf8", "replace")[:300].replace("\n", " ")
                print(f"Server error (HTTP {e.code}): {body}\n  retrying in {waits[i]}s... (Ctrl+C to stop)", file=sys.stderr)
                time.sleep(waits[i])

    def _call(self, system, msg, option_ids, schema=None):
        if self.calls >= self.max_calls:
            raise StopIteration("call budget reached (--max-calls)")
        self.calls += 1
        try:
            a = parse_reply(self._ask_with_retry(system, msg, option_ids, schema))
            self.fails_in_row = 0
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
        finally:
            if self.delay:
                time.sleep(self.delay)

    # ------------------------------------------------------------ the interface the engine calls
    def decide(self, view):
        checks.update_grudges(self.grudges, view["state"])
        view = dict(view, options=haggles.drop(view["options"], view["state"]))  # no repeat pushes after a "no"
        system = system_prompt()
        ids = [o["id"] for o in view["options"]]
        a = self._call(system, user_message(view, self.grudges, past=self.past, steps=self.steps), ids)
        issues = checks.problems(a, view, self.past)
        tries = 0
        while issues and tries < self.RETRIES and self.calls < self.max_calls:
            tries += 1
            self.stats["retries"] += 1
            try:
                b = self._call(system, user_message(view, self.grudges, nudge=" ".join(issues), past=self.past, steps=self.steps), ids)
            except BrainFailed:
                break
            b = letters.carry(a, b)     # a rewritten thought must not lose the answers he had already given
            b_issues = checks.problems(b, view, self.past)
            if len(b_issues) <= len(issues):
                a, issues = b, b_issues
        if issues:
            self.stats["still_flawed"] += 1
        if view["options"] and "choice" in a:
            a = checks.fix_new_project(a, view["state"])
        if "strokes" in a:
            a["strokes"] = workshop.sanitize_strokes(a["strokes"])
        if "block" in a:
            a["block"] = workshop.sanitize_block(a["block"])
        if isinstance(a.get("thought"), str):
            a["thought"] = checks.clean_thought(a["thought"], view["state"])
            self.past = (self.past + [a["thought"]])[-20:]
        a = checks.clean_replies(a, view["state"])
        a = plan.tidy(a, self.steps, view["state"].get("energy"))
        a = soul.because(a, view["state"])
        a = interests.fill(a, view)
        if not a.get("note"):
            note = memory.auto_note(view["state"])
            if note:
                a["note"] = note
        return a

    # ------------------------------------------------------------ the night (brain/soul.py, Engine CR-17)
    def reflect(self, view):
        """Once a game day, at night: one model call words what the rules decided and adds a diary line.
        view = {"state", "day", "lines": that day's ledger lines}. Returns {"soul", "changes", "night"}.
        A failed call still applies the rules (falls, fades); moves that need words wait for the next night.
        Raises StopIteration only when the call budget is spent, so the next run reflects first."""
        prep = soul.prepare(view["state"], view.get("lines") or [], view["day"])
        if not (view.get("lines") or prep["soul"]["entries"]):
            return soul.finish(prep, None)
        system = PERSONA + "\n" + soul.REFLECT_SYSTEM
        msg = soul.reflection_message(prep, view["state"], view.get("lines") or [])
        try:   # Claude and Ollama get the reflection schema; Gemini plain JSON mode, as for ticks
            reply = self._call(system, msg, [], schema=soul.reflect_schema())
        except BrainFailed:
            reply = None
        return soul.finish(prep, reply)
