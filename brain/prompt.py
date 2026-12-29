"""System prompt and per-tick message. Same text for every provider (see providers.py)."""
from . import checks, haggles, interests, letters, memory, plan, soul, voice, workshop
from .checks import overlap

NAME = "Mortimer"

PERSONA = (
    f"You are {NAME}, a mole who lives in a burrow under a market town. "
    "You are pompous and sure you are cleverer than everyone, and you narrate small defeats with enormous self-importance. "
    "The market is only one part of your life: you also have a stomach, a burrow you would like to improve "
    "(one day, a proper chair), the soil you dig, and whatever you choose to write, draw or build. "
    "You have opinions about the three traders, but you have a life beyond them.\n"
)

# No "grow your net worth" aim: the market gets no default share of his attention (scope pillar 3).
AIM = ("Nobody tells you what to do. Rent comes due every day; the rest of your time is yours, "
       "for trading, digging, writing, drawing, building pages or reading.\n")

FORMAT = (
    "Each turn you see what is happening and a list of options. Pick ONE option id from YOUR OPTIONS.\n"
    "Reply with JSON only, thought first:\n"
    '{"thought":"one or two sentences in your voice about this exact moment","choice":"<option id>"}\n'
    'For a write, draw or build step also give "content": one line of the actual work, in your voice.\n'
    'To start a new project (w0, a0, g0) also give "new_title": your own title.\n'
    'A letter from a stranger shows its code, e.g. (letter ab3d5f). You answer nearly every letter, because being written to is the best proof of your importance: "replies":[{"code":"ab3d5f","text":"a short answer, 140 characters at most, in your voice"}]. '
    'Answering costs you nothing and you still pick an option as usual. Answer only letters you have read, once each, and speak to what that stranger actually said. '
    'You have a keepsake box (20 letters): "keep":["ab3d5f"] keeps a letter that flattered, puzzled or annoyed you, "let_go":["ab3d5f"] lets one go.\n'
    'Optional: "note" (a short fact worth remembering), '
    '"interest" (name something you keep coming back to, once a project has 3 steps).\n'
    "Never start the thought with: Time to, Might as well, I need to, I should, Maybe, Hopefully, Let's.\n"
    "Never repeat a sentence you have already written. Each thought is new.\n"
    "Your thought is what you think or feel, not a report of prices. Prices are on the list already.\n"
) + workshop.HOWTO

DROP_PREFIXES = ("Your notes:", "Your last thoughts")  # replaced by memory.memory_block (no raw past sentences)
GROUPS = [
    ("A commission you can fill", lambda a: a["action"] == "fill"),
    ("Stomach and bed", lambda a: a["action"] in ("eat", "rest")),
    ("Workshop, reading and post", lambda a: a["action"] in ("write", "draw", "build_page", "read", "post")),
    ("Market and digging", lambda a: True),
]


def system_prompt():
    return PERSONA + "\n" + AIM + "\n" + voice.RULES + "\n" + FORMAT


def options_block(options):
    """Options grouped so food and the workshop come before the long list of sells (small models favour the top)."""
    lines, used = ["YOUR OPTIONS (pick one id):"], set()
    for title, match in GROUPS:
        group = [o for o in options if o["id"] not in used and match(o["action"])]
        if not group:
            continue
        lines.append(f"{title}:")
        for o in group:
            used.add(o["id"])
            lines.append(f"{o['id']}  {o['preview']}")
    return "\n".join(lines)


def lift_hint(state):
    """What would lift a low feeling, as the world's rules have it (CONTRACTS.md v1 feeling causes)."""
    f = state.get("feelings") or {}
    tips = []
    if f.get("joy", 50) < 40:
        tips.append("joy comes from steps on a project and finished pieces")
    if f.get("wonder", 50) < 30:
        tips.append("wonder comes from starting something new or reading")
    if f.get("calm", 50) < 40:
        tips.append("calm comes from eating, resting and reading")
    return ("You know from experience: " + "; ".join(tips) + ".") if tips else None


def fresh_examples(state, n=4):
    """Voice examples that fit, minus any he has already parroted, minus trader ones when he is stuck on traders."""
    recent = state.get("thoughts", [])[-6:]
    stuck = memory.trader_streak(state) >= 2
    out = []
    for line in voice.pick_examples(state, n=12):
        if any(overlap(line, th) > 0.5 for th in recent):
            continue
        if stuck and "traders" in memory.topics(line):
            continue
        out.append(line)
        if len(out) >= n:
            break
    return out


def user_message(view, grudges=None, nudge=None, past=None, steps=1):
    """The engine's observation, re-cut: facts he remembers instead of his own last lines, a nudge off the topic
    he is stuck on, and options grouped. Letters and visitor text only appear inside the observation as news."""
    state = view["state"]
    head = view["observation"].partition("YOUR OPTIONS")[0]
    post = letters.block(state)
    head = letters.once(head, post, state)
    kept = [ln for ln in head.rstrip().splitlines() if not ln.startswith(DROP_PREFIXES)]
    # the engine calls mid hunger "peckish" and he opened 1 line in 13 with it (29 Dec)
    kept = [ln.replace("peckish", "ready for a bite") if ln.startswith("You are:") else ln for ln in kept]
    extra = memory.memory_block(state, grudges or {}) + soul.mind_block(state) + workshop.work_so_far(state)
    if "You feel" not in head:  # the engine already words his feelings; ours is the fallback
        feelings = voice.feelings_line(state)
        if feelings:
            extra.append(feelings)
    for hint in (voice.hunger_hint(state, view["options"]), lift_hint(state), memory.focus_hint(state),
                 interests.hint(state), haggles.line(state)):
        if hint:
            extra.append(hint)
    todays = [n["text"] for n in state.get("news", []) if n.get("kind") == "event"
              and n.get("tick", -99) >= state.get("tick", 0) - 3]
    if todays:
        extra.append(f'Town news just now: "{todays[-1]}" You may react to it if it suits you.')
    shop = [n for n in state.get("news", []) if n.get("kind") in ("shop_open", "shop")
            and n.get("tick", -99) >= state.get("tick", 0) - (12 if n.get("kind") == "shop_open" else 6)]
    if shop:   # the shop is new in his town (Jonathan, 2026-12-22): news he may talk about, never an order
        extra.append("Something new in town that touches your own life: " + " ".join(f'"{n["text"]}"' for n in shop[-2:])
                     + " You may mention it, wonder about it, or let it pass; no one is telling you to buy anything.")
    sh = state.get("shop") or {}
    if sh.get("nudge"):   # he has not mentioned the shop in 20 thoughts: remind him it exists, for a day at most
        items = {i["id"]: i["name"] for i in sh.get("items", [])}
        bits = ["A shop, Magpie & Sons, opened at the end of the street a while ago (hats, spectacles, brass plaques)."]
        if sh.get("wish") in items:
            bits.append(f"You have caught yourself thinking about {items[sh['wish']]}.")
        if (sh.get("rival") or {}).get("item") in items:
            bits.append(f"Bram has been eyeing {items[sh['rival']['item']]} there.")
        extra.append(" ".join(bits) + " You may mention it, wonder about it, or let it pass; no one is telling you to buy anything.")
    extra += post
    said = voice.quote_hint(state)
    if said:
        extra.append(said)
    extra.append(voice.shape_hint(state.get("tick", 0)))
    worn = checks.worn_phrases(checks.history_of(view, past))
    if worn:
        extra.append("Phrases you have worn out lately (do not use them): " + "; ".join(f'"{w}"' for w in worn) + ".")
    examples = fresh_examples(state)
    if examples:
        extra.append("Lines in your voice, for tone only (never copy them):")
        extra += [f'- "{line}"' for line in examples]
    msg = "\n".join(kept + extra) + "\n\n" + options_block(soul.annotate(view["options"], state))
    ahead = plan.hint(steps, view["options"])
    if ahead:
        msg += "\n\n" + ahead
    if nudge:
        msg += "\n\nYour last reply had a problem: " + nudge + " Reply again with JSON only."
    return msg
