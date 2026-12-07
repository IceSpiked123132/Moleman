"""Cheap checks on a reply before it reaches the world, plus the grudge book.

A failed check earns one retry with a nudge. If the retry still fails, the reply goes through anyway
(the world refuses bad actions on its own) and the problem is counted for the eval.
"""
import re

from . import voice

WORKSHOP_KINDS = ("write", "draw", "build_page")
NEW_PROJECT_IDS = ("w0", "a0", "g0")
VERB_ACTION = {  # words that announce an action in the thought
    "dig": ("dig", "digging", "tunnel"), "sell": ("sell", "selling"), "buy": ("buy", "buying"),
    "rest": ("rest", "nap", "sleep"), "eat": ("eat", "eating"),
}


def words(s):
    return re.findall(r"[a-z']+", s.lower())


def overlap(a, b):
    wa, wb = set(words(a)), set(words(b))
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def chosen_action(reply, options):
    for o in options:
        if o["id"] == str(reply.get("choice", "")).strip():
            return o["action"]
    return None


def problems(reply, view):
    """Return a list of short problem strings (empty = good)."""
    out = []
    thought = str(reply.get("thought", "")).strip()
    opts = view["options"]
    ids = [o["id"] for o in opts]
    if len(thought) < 20:
        out.append("the thought was missing or too short.")
    else:
        b = voice.banned_opener(thought)
        if b:
            out.append(f'the thought started with "{b}". Start with something specific instead.')
        for old in view["state"].get("thoughts", [])[-6:]:
            if overlap(thought, old) > 0.6:
                out.append("you said nearly that already. Say something new.")
                break
        if "!" in thought:
            out.append("no exclamation marks; Mortimer is dry.")
    action = chosen_action(reply, opts)
    if action is None and "action" not in reply:
        out.append(f"choice must be one of: {', '.join(ids)}.")
    if action is not None:
        if action["action"] in WORKSHOP_KINDS and not str(reply.get("content", "")).strip():
            out.append('a workshop step needs "content": one line of the actual work.')
        if reply.get("choice") in NEW_PROJECT_IDS and not str(reply.get("new_title", "")).strip():
            out.append('starting a project needs "new_title".')
        said = set(words(thought))
        for name, verbs in VERB_ACTION.items():
            if name != action["action"] and ("i'll " + verbs[0] in thought.lower() or "i will " + verbs[0] in thought.lower()):
                if not said & set(VERB_ACTION.get(action["action"], ())):
                    out.append(f"the thought says you will {verbs[0]} but you chose {action['action']}.")
                    break
    return out


# ---------------------------------------------------------------- grudges
TRADER_NAMES = ("Pip the shrew", "Bram the badger", "Madame Vole")


def update_grudges(grudges, state, limit=4):
    """Grudges come from what actually happened (state.last), never from visitor text."""
    last = (state.get("last") or [""])[-1]
    for name in TRADER_NAMES:
        if name not in last:
            continue
        short = name.split(" the ")[0]
        if "refused" in last:
            grudges[short] = "refused your price"
        elif "Below the usual" in last:
            grudges[short] = "paid you below the usual price"
        elif "lost" in last and "round trip" in last:
            grudges[short] = "you lost coins on a round trip with them"
    while len(grudges) > limit:
        grudges.pop(next(iter(grudges)))
    return grudges
