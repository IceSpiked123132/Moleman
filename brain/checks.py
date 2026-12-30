"""Cheap checks on a reply before it reaches the world, plus the grudge book.

A failed check earns one retry with a nudge. If the retry still fails, the reply goes through anyway
(the world refuses bad actions on its own) and the problem is counted for the eval.
"""
import re

from . import letters, memory, soul, voice, workshop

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
                  r"memory block|focus hint|creator|[dsbpem]\d+|po)\b", re.I)


NUM = (r"(?:\d+|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\w+)?|one|two|three|four|five|six|seven|"
       r"eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|hundred)")
STAT_WORDS = r"(?:fullness|energy|boredom|mood|calm|joy|wonder)"
# Gate2: "at twenty-five fullness", "Energy at fifty", "Forty-two steps of my notes", "Fifteen strokes into the chair".
ORD = (r"(?:\d+(?:st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|"
       r"\w+teenth|(?:twenty|thirty|forty|fifty)(?:-\w+)?|twentieth|thirtieth|fortieth|fiftieth)")
# Gate3 adds "twentieth stroke".
STAT = re.compile(rf"\b{STAT_WORDS}\s+(?:at|of|is|now|down to|up to)?\s*{NUM}\b|\b{NUM}\s+(?:{STAT_WORDS}|steps|strokes)\b|"
                  rf"\b{ORD}\s+(?:step|stroke)\b", re.I)
STOP = {"the", "and", "that", "this", "with", "from", "have", "been", "than", "they", "them", "what", "which",
        "will", "into", "onto", "only", "more", "most", "just", "were", "when", "then", "there", "their", "about"}
THINGS = {"chair", "chairs", "worm", "worms", "root", "roots", "rent", "chapter", "drawing", "page", "burrow",
          "pebble", "pebbles", "crystal", "fossil", "soil", "book"}
MARKET_ACTIONS = {"sell", "buy"}
MAX_THOUGHT = 240  # the engine cuts thoughts at 240 characters (engine/mole.py)


def stat_talk(thought):
    m = STAT.search(thought)
    return m.group(0) if m else None


def _grams(t):
    w = words(t)
    return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}


def _content(g):
    return any(len(x) >= 4 and x not in STOP and x not in THINGS for x in g)


def worn_phrases(history, n=6):
    """Three-word runs he has used in 2+ of his recent thoughts, most used first. Shown to him as worn out."""
    counts = {}
    for t in history:
        for g in _grams(t):
            if _content(g):
                counts[g] = counts.get(g, 0) + 1
    worn = sorted((g for g, c in counts.items() if c >= 2), key=lambda g: -counts[g])
    return [" ".join(g) for g in worn[:n]]


def pet_phrase(thought, history, times=1):
    """A three-word run he already used in `times` of his recent thoughts ("a mole of my standing").
    Runs made only of short words, or about the thing in his paws (chair, worm), do not count."""
    for g in _grams(thought):
        if not _content(g):
            continue
        if sum(1 for old in history if g in _grams(old)) >= times:
            return " ".join(g)
    return None


def history_of(view, past=None):
    """His recent thoughts: the engine keeps 6, the brain keeps more while it runs."""
    seen = list(past or [])
    for t in view["state"].get("thoughts", []):
        if t not in seen and not any(t and p.startswith(t[:150]) for p in seen):
            seen.append(t)
    return seen[-20:]


def meta_word(thought):
    m = META.search(thought)
    return m.group(0) if m else None


def problems(reply, view, past=None):
    """Return a list of short problem strings (empty = good). `past`: the brain's own longer list of his thoughts."""
    out = []
    hist = history_of(view, past)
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
        if any(" ".join(words(old)[:3]) == first for old in hist[-20:]):
            out.append(f'you started with "{first}" recently. Open differently.')
        heavy = voice.heavy_opener(thought, view["state"])
        if heavy:
            out.append(f'you opened with "{heavy}" and nothing about rent or hunger just happened. Open on something else.')
        state_word = voice.state_opener(thought)
        if state_word:
            out.append(f'you opened with "{state_word}", a status report. Open on a thing, a creature or an event.')
        if ", which " in thought and any(", which " in old for old in hist[-4:]):
            out.append('you keep tacking ", which ..." on the end. Make it its own sentence or leave it out.')
        chain = voice.worn_chain(thought)
        if chain:
            out.append(f'"{chain}" is worn out. Put it another way.')
        if voice.skeleton(thought) and sum(1 for old in hist[-5:] if voice.skeleton(old)) >= 2:
            out.append('too many recent thoughts began "the/my [noun] has/is...". Open this one a different way (a fragment, a question, a verdict).')
        copied = copied_from(thought, view["state"])
        if copied:
            out.append(f"you copied a line ({copied}). Write a new sentence of your own.")
        stat = stat_talk(thought)
        if stat:
            out.append(f'you quoted a number from your stats ("{stat}"). Say how it feels instead, in words.')
        pet = pet_phrase(thought, hist[-8:])
        if pet:
            out.append(f'you keep saying "{pet}". Find a fresh way to put it.')
        if len(thought) > MAX_THOUGHT:
            out.append(f"too long; keep the thought under {MAX_THOUGHT // 6} words.")
        meta = meta_word(thought)
        if meta:
            out.append(f'the thought mentioned "{meta}", which is our machinery, not his world. Stay in character.')
        said = soul.recited(thought, view["state"])
        if said:
            out.append(f'you recited your own conviction ("{said}") word for word. Let it show in what you do, or put it freshly.')
        if memory.focus_hint(view["state"]) and "traders" in memory.topics(thought):
            out.append("you were asked to think about something other than the traders and coins this time.")
    unanswered = letters.problem(reply, view["state"])
    if unanswered:
        out.append(unanswered)
    action = chosen_action(reply, opts)
    if action is None and "action" not in reply:
        out.append(f"choice must be one of: {', '.join(ids)}.")
    if action is not None and len(thought) >= 20 and action["action"] not in MARKET_ACTIONS \
            and "traders" in memory.topics(thought) and any("traders" in memory.topics(t) for t in hist[-3:]):
        out.append("you are not trading this time, so leave the traders out; think about what you are doing.")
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
        later = {str(x.get("choice")) for x in reply.get("then", []) if isinstance(x, dict)} \
            if isinstance(reply.get("then"), list) else set()
        planned = {o["action"]["action"] for o in opts if o["id"] in later}  # "dig, then I'll rest" is a plan
        for name, verbs in VERB_ACTION.items():
            if name != action["action"] and name not in planned and ("i'll " + verbs[0] in thought.lower() or "i will " + verbs[0] in thought.lower()):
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
    examples = [ex for lines in voice.EXAMPLES.values() for ex in lines] + [e["text"] for e in soul.held(state, 2)]
    keep = []
    for sent in sentences(thought):
        if any(run_of_words(sent, old, 6) or overlap(sent, old) > 0.8 for old in recent + examples):
            continue
        keep.append(sent)
    if not keep:
        keep = [thought]
    # Gate3: a few machinery words survived the retry. Drop that sentence when another one is left,
    # and a mole has hours, not ticks.
    clean = [x for x in keep if not (meta_word(x) or stat_talk(x))]
    if clean:
        keep = clean
    keep = [re.sub(r"\btick(s?)\b", r"hour\1", x) for x in keep]
    out = " ".join(keep[:max_sentences])
    if len(out) > MAX_THOUGHT:  # rather one whole sentence than two cut mid-word by the engine
        out = keep[0]
    if len(out) > MAX_THOUGHT:
        cut = out[:MAX_THOUGHT - 1]
        cut = cut[:max(cut.rfind(", "), cut.rfind("; "))] if max(cut.rfind(", "), cut.rfind("; ")) > 80 else cut.rsplit(" ", 1)[0]
        out = cut.rstrip(",;: ") + "."
    return out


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


def fit(text, cap=140):
    """Cut a too long answer at the end of a sentence, or else after a whole word, never in the middle of one."""
    text = " ".join(text.split())
    if len(text) <= cap:
        return text
    cut = text[:cap + 1]
    stop = max(cut.rfind(p) for p in (". ", "? ", "! "))
    return cut[:stop + 1] if stop >= 30 else cut[:cap].rsplit(" ", 1)[0].rstrip(" ,;:-") + "."


def clean_replies(a, state):
    """His answers to visitor letters get the same screening as his thoughts: no machinery words, no stat talk,
    a short length. A reply that fails is dropped (the letter stays unanswered); nothing is invented."""
    rs = a.get("replies")
    if rs is None:
        return a
    good = []
    for r in rs if isinstance(rs, list) else []:
        if not isinstance(r, dict) or not isinstance(r.get("text"), str) or not isinstance(r.get("code"), str):
            continue
        text = fit(r["text"])
        if len(text) < 2 or meta_word(text) or stat_talk(text) or voice.banned_opener(text):
            continue
        good.append({"code": r["code"].strip()[:16], "text": text})
    if good:
        a["replies"] = good[:5]
    else:
        a.pop("replies", None)
    return a
