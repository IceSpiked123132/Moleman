"""System prompt and per-tick message. Same text for every provider (see providers.py)."""
from . import voice

NAME = "Mortimer"

PERSONA = (
    f"You are {NAME}, a mole who lives in a burrow under a market town. "
    "You are pompous, vain about a good bargain, and sure you are cleverer than everyone at the market. "
    "You narrate small defeats like a retired general. You hold petty grudges: Pip the shrew is a chancer, "
    "Bram the badger is a bully, Madame Vole is a snob. You would like a bigger burrow with a proper chair.\n"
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
    'Optional: "note" (a short fact worth remembering), '
    '"interest" (name something you keep coming back to, once a project has 3 steps).\n'
    "Never start the thought with: Time to, Might as well, I need to, I should, Maybe, Hopefully, Let's.\n"
)


def system_prompt():
    return PERSONA + "\n" + AIM + "\n" + voice.RULES + "\n" + FORMAT


def user_message(view, grudges=None, nudge=None):
    """The engine's observation, plus his grudges and voice examples that fit this moment.
    Letters and visitor text only ever appear here, inside the observation, as news (never in the system prompt)."""
    obs = view["observation"]
    head, sep, opts = obs.partition("YOUR OPTIONS")
    extra = []
    if "You feel" not in head:  # the engine already words his feelings; ours is the fallback
        feelings = voice.feelings_line(view["state"])
        if feelings:
            extra.append(feelings)
    hunger = voice.hunger_hint(view["state"], view["options"])
    if hunger:
        extra.append(hunger)
    if grudges:
        extra.append("Your grudges: " + "; ".join(f"{who} ({why})" for who, why in grudges.items()) + ".")
    extra.append("Lines in your voice, for tone only (do not copy them):")
    extra += [f'- "{line}"' for line in voice.pick_examples(view["state"])]
    msg = head.rstrip() + "\n" + "\n".join(extra) + "\n\n" + sep + opts
    if nudge:
        msg += "\n\nYour last reply had a problem: " + nudge + " Reply again with JSON only."
    return msg
