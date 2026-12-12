"""Mortimer's memory, as the Brain shows it to the model.

Lesson from the first Ollama run (7 Dec): showing a small model its own last thoughts makes it copy them,
and a grudge book shown every tick makes it talk about Pip forever. So the model sees:
- facts he remembers (notes from real events, his projects, letters, what he read), never his own sentences;
- which topics he has been on lately, as a count, with a nudge to think about something else;
- grudges only while they are fresh.
The Brain also writes notes itself after notable events (via the reply's "note" field, which the engine
keeps in state.memory), so memory survives resumes without any new engine field.
"""
import re

TRADER_WORDS = ("pip", "bram", "vole", "shrew", "badger", "trader", "market", "stall", "coins", "price", "haggl")
TOPIC_WORDS = {
    "traders": TRADER_WORDS,
    "food": ("worm", "root", "stomach", "hungry", "belly", "eat", "fullness", "supper", "breakfast"),
    "work": ("chapter", "page", "drawing", "draw", "write", "wrote", "memoir", "portrait", "project", "book"),
    "digging": ("dig", "soil", "layer", "tunnel", "hole", "pebble", "crystal", "fossil"),
    "home": ("burrow", "chair", "bed", "nap", "rest"),
    "rent": ("rent", "landlord", "debt"),
}


def topics(thought):
    t = thought.lower()
    return {name for name, ws in TOPIC_WORDS.items() if any(w in t for w in ws)}


def trader_streak(state, n=3):
    """How many of his last n thoughts were about traders or the market."""
    return sum(1 for th in state.get("thoughts", [])[-n:] if "traders" in topics(th))


def focus_hint(state):
    """When he has been stuck on traders, name something else that is really in his life right now."""
    if trader_streak(state) < 2:
        return None
    tick = state.get("tick", 0)
    choices = []
    projects = sorted(state.get("projects", []), key=lambda p: -p.get("last_tick", 0))
    if projects:
        p = projects[0]
        line = f' (last line: "{p["lines"][-1]}")' if p.get("lines") else ""
        choices.append(f'your {p["kind"].replace("_", " ")} project "{p["title"]}"{line}')
    else:
        choices.append("something you might make: a piece of writing, a drawing or a little web page")
    letters = state.get("inbox", [])
    if letters:
        choices.append(f'the sealed letter from the Benefactor: "{letters[-1]["text"]}"')
    if state.get("reading"):
        choices.append(f'what you read in "{state["reading"][-1]["title"]}"')
    if state.get("fullness", 100) < 50:
        choices.append("your stomach")
    choices += ["your burrow and the proper chair you want one day", "how you actually feel today",
                "the soil, the dark and the quiet down here"]
    pick = choices[tick % len(choices)] if len(choices) > 1 else choices[0]
    return (f"You have talked about traders and coins in {trader_streak(state)} of your last 3 thoughts. "
            f"This time do not mention Pip, Bram or Vole: think about {pick}.")


# ---------------------------------------------------------------- notes the Brain writes for him
NOTE_PATTERNS = [
    (re.compile(r"refused my (price|offer)"), lambda d, last: f"Day {d}: {_who(last)} refused my haggle."),
    (re.compile(r"lost (\d+) coins on the round trip"), lambda d, last: f"Day {d}: lost coins buying and reselling. Never again."),
    (re.compile(r"Above the usual"), lambda d, last: f"Day {d}: {_who(last)} paid above the usual for {_good(last)}."),
    (re.compile(r"Cave-in"), lambda d, last: f"Day {d}: layer 3 caved in on me."),
    (re.compile(r"found [^.]*(crystal|fossil)"), lambda d, last: f"Day {d}: found a {_rare(last)} in my own tunnel."),
    (re.compile(r"Finished"), lambda d, last: f"Day {d}: {last.split('. ')[-1].strip()}"),
    (re.compile(r"Started a new"), lambda d, last: f"Day {d}: {last.split('. ')[0].strip()}."),
    (re.compile(r"Rent day\. Paid \d+ coins, debt now [1-9]"), lambda d, last: f"Day {d}: could not pay all the rent."),
]


def _who(s):
    for name in ("Pip", "Bram", "Madame Vole"):
        if name in s:
            return name
    return "A trader"


def _good(s):
    m = re.search(r"Sold \d+ (\w+)", s)
    return m.group(1) if m else "my goods"


def _rare(s):
    return "fossil" if "fossil" in s else "crystal"


def auto_note(state):
    """A one line note about the last notable event, or None. Skips notes he already has."""
    last = (state.get("last") or [""])[-1]
    news = [n["text"] for n in state.get("news", []) if n.get("tick", -99) >= state.get("tick", 0) - 1]
    day = state.get("tick", 0) // 24 + 1
    for text in [last] + news:
        for pat, make in NOTE_PATTERNS:
            if pat.search(text):
                note = make(day, text)[:160]
                if note not in state.get("memory", []):
                    return note
    return None


# ---------------------------------------------------------------- what the model sees
def fresh_grudges(grudges, tick, within=24):
    return {who: why for who, (why, t) in grudges.items() if tick - t <= within}


def memory_block(state, grudges):
    lines = []
    notes = state.get("memory", [])[-6:]
    if notes:
        lines.append("Things you remember: " + " ".join(n if n.endswith(".") else n + "." for n in notes))
    fresh = fresh_grudges(grudges, state.get("tick", 0))
    if fresh and trader_streak(state) == 0:  # gate2: grudge reminders kept Pip in 40% of thoughts
        lines.append("Still sore about: " + "; ".join(f"{w} ({why})" for w, why in list(fresh.items())[-2:]) + ".")
    if state.get("reading"):
        lines.append(f'Last thing you read: "{state["reading"][-1]["title"]}".')
    recent = state.get("thoughts", [])[-6:]
    if recent:
        counts = {}
        for th in recent:
            for tp in topics(th):
                counts[tp] = counts.get(tp, 0) + 1
        if counts:
            top = ", ".join(f"{k} ({v})" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
            lines.append(f"Topics of your last {len(recent)} thoughts: {top}. Say something you have not said yet.")
    return lines
