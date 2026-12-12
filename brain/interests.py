"""Interests he names himself (scope: "if he keeps coming back to something, that becomes an interest and he
names it himself"). Live, 12 Dec: after 160 ticks and a 61-step book on furniture, Haiku had named none, so the
Mind tab's Interests list stayed empty.

Two steps, both in his own words:
- a nudge in the tick prompt while a project he keeps returning to (3+ steps) is not yet covered by an interest;
- if he still has not named it by the time it has 8 steps, a step on that project names it for him from its own
  title (or the soul's word for it), e.g. "On the Matter of Furniture" -> "furniture".
The engine still decides: it accepts an interest only once a project has 3+ steps, keeps 5, ignores duplicates.
"""
import re

from . import soul

NUDGE_AT, NAME_AT = 3, 8
KIND_WORD = {"write": "writing", "draw": "drawing", "build_page": "web pages"}
SKIP = {"matter", "notes", "book", "chapter", "chapters", "page", "pages", "drawing", "drawings", "study", "untitled",
        "brief", "history", "memoirs", "complete", "collected", "seen", "below", "above", "html", "mortimer"}


def _words(s):
    return [w for w in re.findall(r"[a-z]+", str(s).lower()) if len(w) > 3]


def covered(project, state):
    """True if one of his interests already speaks of this project (its kind or a word of its title)."""
    title = {soul.norm(w) for w in _words(project.get("title", ""))}
    kind = KIND_WORD.get(project.get("kind"), "")
    for i in state.get("interests", []):
        name = {soul.norm(w) for w in _words(i.get("name", ""))}
        if name & title or soul.norm(kind) in name:
            return True
    return False


def due(state, at=NUDGE_AT):
    """His most worked-on project that no interest covers yet, or None."""
    if len(state.get("interests", [])) >= 5:
        return None
    ps = [p for p in state.get("projects", []) if p.get("steps", 0) >= at and not covered(p, state)]
    return max(ps, key=lambda p: p["steps"]) if ps else None


def name_for(project, state):
    """A one or two word name, from his own soul if a thought of his is about this project, else from its title."""
    title = project.get("title", "")
    for e in soul.held(state, 1):
        if soul.mentions(e["key"], title):
            return e.get("word") or e["key"]
    words = [w for w in _words(title) if w not in SKIP and w not in soul.STOP]
    if words:
        return max(words, key=len)
    return KIND_WORD.get(project.get("kind"), "making things")


def hint(state):
    p = due(state)
    if not p:
        return None
    return (f'You keep going back to "{p["title"]}". If it has become one of your interests, name it in "interest": '
            f'one to three words of your own (for example "{name_for(p, state)}").')


def fill(reply, view):
    """When he works on a long-running project no interest covers yet, and names none himself, name it for him."""
    if reply.get("interest"):
        return reply
    p = due(view["state"], NAME_AT)
    if not p:
        return reply
    choice = str(reply.get("choice", ""))
    if choice != f"p{p['id']}" and reply.get("project") != p["id"]:
        return reply
    reply["interest"] = name_for(p, view["state"])
    return reply
