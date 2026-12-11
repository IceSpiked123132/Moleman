"""Cheap checks on a reply before it reaches the world, plus the grudge book.

A failed check earns one retry with a nudge. If the retry still fails, the reply goes through anyway
(the world refuses bad actions on its own) and the problem is counted for the eval.
"""
import re

from . import memory, voice, workshop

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
    if min(len(wa), len(wb)) < 5:  # too short to call it a repeat
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def chosen_action(reply, options):
    for o in options:
        if o["id"] == str(reply.get("choice", "")).strip():
            return o["action"]
    return None


# Words from our machinery, not from his world. A mole has no ticks, menus or prompts.
META = re.compile(r"\b(ticks?|options?|prompt|instructions?|json|menu|grudge book|fresh grudges?|my notes say|"
                  r"memory block|focus hint|[dsbpe]\d+)\b", re.I)


def meta_word(thought):
    m = META.search(thought)
    return m.group(0) if m else None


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
        first = " ".join(words(thought)[:3])
        if any(" ".join(words(old)[:3]) == first for old in view["state"].get("thoughts", [])[-6:]):
            out.append(f'you started with "{first}" recently. Open differently.')
        copied = copied_from(thought, view["state"])
        if copied:
            out.append(f"you copied a line ({copied}). Write a new sentence of your own.")
        meta = meta_word(thought)
        if meta:
            out.append(f'the thought mentioned "{meta}", which is our machinery, not his world. Stay in character.')
        if memory.focus_hint(view["state"]) and "traders" in memory.topics(thought):
            out.append("you were asked to think about something other than the traders and coins this time.")
    action = chosen_action(reply, opts)
    if action is None and "action" not in reply:
        out.append(f"choice must be one of: {', '.join(ids)}.")
    if action is not None:
        if action["action"] == "sell" and action.get("price_pct", 1) > 1 and \
                view["state"].get("feelings", {}).get("calm", 50) < 40:
            out.append("your nerves are shot (calm is low), so haggles fail more. Sell at the plain price or do something else.")
        food = [o["id"] for o in opts if o["action"]["action"] == "eat"]
        if view["state"].get("fullness", 100) < 30 and food and action["action"] != "eat":
            out.append(f"you are hungry and have food on hand ({', '.join(food)}). Eat, or say plainly why not.")
        if action["action"] in WORKSHOP_KINDS and not str(reply.get("content", "")).strip():
            out.append('a workshop step needs "content": one line of the actual work.')
        if action["action"] == "draw" and not workshop.sanitize_strokes(reply.get("strokes")):
            out.append('a drawing step needs "strokes": 1 to 3 shapes, e.g. [{"shape":"circle","x":16,"y":12,"r":6,"color":"gold"}].')
        if action["action"] == "build_page" and not workshop.sanitize_block(reply.get("block")):
            out.append('a build step needs "block", e.g. {"type":"heading","text":"...","style":"blink"}.')
        if action["action"] in WORKSHOP_KINDS:
            proj = next((p for p in view["state"].get("projects", []) if p["id"] == action.get("project")), None)
            content = str(reply.get("content", ""))
            if proj and any(overlap(content, old) > 0.6 or run_of_words(content, old, 5) for old in proj.get("lines", [])):
                out.append("that line is nearly the same as an earlier line of this project. Make the next part different.")
        if reply.get("choice") in NEW_PROJECT_IDS and not str(reply.get("new_title", "")).strip():
            out.append('starting a project needs "new_title".')
        said = set(words(thought))
        for name, verbs in VERB_ACTION.items():
            if name != action["action"] and ("i'll " + verbs[0] in thought.lower() or "i will " + verbs[0] in thought.lower()):
                if not said & set(VERB_ACTION.get(action["action"], ())):
                    out.append(f"the thought says you will {verbs[0]} but you chose {action['action']}.")
                    break
    return out


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.?])\s+", text.strip()) if x.strip()]


def run_of_words(a, b, n=7):
    """True if a and b share a run of n words in a row (copying, not coincidence)."""
    wa, wb = words(a), words(b)
    grams = {tuple(wa[i:i + n]) for i in range(len(wa) - n + 1)}
    return any(tuple(wb[i:i + n]) in grams for i in range(len(wb) - n + 1))


def copied_from(thought, state):
    for old in state.get("thoughts", [])[-6:]:
        if run_of_words(thought, old):
            return "from your own recent thoughts"
    for lines in voice.EXAMPLES.values():
        for ex in lines:
            if run_of_words(thought, ex):
                return "from the voice examples"
    return None


def clean_thought(thought, state, max_sentences=2):
    """Last line of defence: drop sentences he already wrote or copied, keep at most two.
    Never invents words; if everything was a copy, the original stays (and the eval counts it)."""
    recent = state.get("thoughts", [])[-6:]
    examples = [ex for lines in voice.EXAMPLES.values() for ex in lines]
    keep = []
    for sent in sentences(thought):
        if any(run_of_words(sent, old, 6) or overlap(sent, old) > 0.8 for old in recent + examples):
            continue
        keep.append(sent)
    if not keep:
        return thought
    return " ".join(keep[:max_sentences])


KIND_OF_NEW = {"w0": "write", "a0": "draw", "g0": "build_page"}
KIND_NOUN = {"write": "writing", "draw": "drawing", "build_page": "page"}


def fix_new_project(reply, state):
    """Stop the world refusing a new project over a missing or clashing title (run 3: about a fifth of wasted ticks).
    Uses only his own words: new_title, else title, else the start of his content."""
    kind = KIND_OF_NEW.get(str(reply.get("choice", "")).strip())
    if not kind:
        return reply
    title = str(reply.get("new_title") or reply.get("title") or "").strip()
    if not title:
        title = " ".join(str(reply.get("content", "")).split()[:5]).strip(" .,;:") or "Untitled"
    for p in state.get("projects", []):
        if p["title"].lower() == title.lower():
            if p["kind"] == kind:  # he meant to continue it: do that instead of a refused duplicate
                reply = dict(reply, choice=f"p{p['id']}")
                reply.pop("new_title", None)
                return reply
            title = f"{title} ({KIND_NOUN[kind]})"
    return dict(reply, new_title=title[:60])


# ---------------------------------------------------------------- grudges
TRADER_NAMES = ("Pip the shrew", "Bram the badger", "Madame Vole")


def update_grudges(grudges, state, limit=4):
    """Grudges come from what actually happened (state.last), never from visitor text.
    Stored as {who: (why, tick)} so only fresh ones are shown (memory.fresh_grudges)."""
    last = (state.get("last") or [""])[-1]
    tick = state.get("tick", 0)
    for name in TRADER_NAMES:
        if name not in last:
            continue
        short = name.split(" the ")[0]
        if "refused" in last:
            grudges[short] = ("refused your price", tick)
        elif "Below the usual" in last:
            grudges[short] = ("paid you below the usual price", tick)
        elif "lost" in last and "round trip" in last:
            grudges[short] = ("you lost coins on a round trip with them", tick)
    while len(grudges) > limit:
        grudges.pop(next(iter(grudges)))
    return grudges
