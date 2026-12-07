"""
Brain package (owned by the Brain role). Handed over by Engine on 2026-12-07 as a straight port of the
stage 1 prompt and providers from mole.py, adjusted to contract v1. Brain owns everything here from now on.

Interface the engine calls (CONTRACTS.md, "Brain interface"):
    make_brain(provider, model=None, max_calls=100, delay=None, base_url=None) -> brain
    brain.decide(view) -> action dict
        view = {"state": <state.json dict>, "observation": <engine text view>, "options": [<option>, ...]}
    Raise BrainFailed when a call fails: the engine uses its rule brain for that tick.
    Raise StopIteration to stop the run (budget reached, too many failures).
"""
from .providers import HTTPBrain, BrainFailed  # noqa: F401

PROVIDERS = ("gemini", "ollama", "claude")


def make_brain(provider, model=None, max_calls=100, delay=None, base_url=None):
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}")
    return HTTPBrain(provider, model, max_calls, delay, base_url)
