"""
Brain package (owned by the Brain role). Handed over by Engine on 2026-12-07; stage 2 voice, checks and
eval added by Brain (see stage2-voice-and-decisions.md). Tests: py -m unittest discover -s brain -t .

Interface the engine calls (CONTRACTS.md, "Brain interface"):
    make_brain(provider, model=None, max_calls=100, delay=None, base_url=None, steps=1) -> brain
    brain.decide(view) -> action dict
        view = {"state": <state.json dict>, "observation": <engine text view>, "options": [<option>, ...]}
    brain.reflect(view) -> {"soul", "changes", "night"}   once a game day, at night (brain/soul.py, Engine CR-17)
        view = {"state": <state.json dict>, "day": <day just ended>, "lines": [<that day's ledger lines>]}
    soul.rule_reflect(view) is the same night for the rule brain (no model) and for a failed reflect.
    Raise BrainFailed when a call fails: the engine uses its rule brain for that tick.
    Raise StopIteration to stop the run (budget reached, too many failures).
"""
from .providers import HTTPBrain, BrainFailed  # noqa: F401
from .soul import rule_reflect  # noqa: F401

PROVIDERS = ("gemini", "ollama", "claude")


def make_brain(provider, model=None, max_calls=100, delay=None, base_url=None, steps=1):
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}")
    return HTTPBrain(provider, model, max_calls, delay, base_url, steps=steps)
