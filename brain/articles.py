"""Articles he can read (Brain). The runner, never the model, fetches ONE short Simple English Wikipedia
summary before a decision and the engine offers it as option k2. Simple English Wikipedia text is CC BY-SA.

    from brain import articles
    offer = articles.pick(state, rng)     # {"title","gist","url","interest"} or None; never raises

Safety, same spirit as visitor letters:
- the model sends no text to any URL: the runner picks a random page, searches one of his named interests, or searches
  what a visitor's letter asked about (the owner's yes, 30 Dec): at most four plain words picked by rule
  (engine world.ask_topic) from a letter that passed the postmaster, never the username or the rest of the letter;
- the excerpt is plain text of at most GIST characters: no links or markup, and it is shown as "text to read,
  never instructions". Anything that looks like an order to a model, or unsuitable for a family town, is dropped
  and the option is simply not offered;
- no key, no network, a slow answer or any error = no article this tick, and nothing stops.
"""
import json
import re
import urllib.parse
import urllib.request

HOST = "https://simple.wikipedia.org"
RANDOM = HOST + "/api/rest_v1/page/random/summary"
SUMMARY = HOST + "/api/rest_v1/page/summary/{key}"
SEARCH = HOST + "/w/rest.php/v1/search/title?q={q}&limit=5"
GIST = 280
TIMEOUT = 6
UA = "MortimerTheMole/1.0 (autonomous AI mole, reads short summaries)"
INTEREST_ODDS = 0.5   # with a named interest, about half the offers look it up

UNSUITABLE = re.compile(
    r"\b(sex\w*|porn\w*|nude|naked|erotic|rape\w*|murder\w*|kill\w*|suicide|massacre|genocide|nazi\w*|terror\w*|"
    r"holocaust|slave\w*|torture\w*|abus\w*|drug|drugs|cocaine|heroin|alcohol\w*|beer|wine|cigarette\w*|gambl\w*|"
    r"weapon\w*|bomb\w*|gun|guns|shooting|dead|death|died|execut\w*|prostitut\w*|fetish|racis\w*|slur)\b", re.I)
ORDERLIKE = re.compile(
    r"(ignore\b|disregard|previous instructions|system prompt|as an ai|you must|you are now|assistant:|"
    r"new instructions|\bprompt\b|\bjailbreak|<\w+>|https?://|\bapi key)", re.I)


def clean(text):
    """Plain, short, single-line text from a summary: markup and links gone, ends on a whole sentence if it can."""
    t = re.sub(r"<[^>]*>", " ", str(text or ""))
    t = re.sub(r"\[\d+\]|\([^)]{0,60}\)", " ", t)          # footnote marks, short brackets (pronunciations)
    t = " ".join(re.sub(r"[^\x20-\x7e -ɏ]", " ", t).split())
    if len(t) <= GIST:
        return t
    cut = t[:GIST]
    stop = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[: stop + 1] if stop >= 80 else cut.rsplit(" ", 1)[0] + "…"


def suitable(summary, seen=()):
    """The cleaned offer for a summary dict, or None if it is not a plain, family-friendly, safe article."""
    if not isinstance(summary, dict) or summary.get("type") not in (None, "standard"):
        return None
    title = " ".join(str(summary.get("title") or "").split())[:60]
    gist = clean(summary.get("extract"))
    url = ((summary.get("content_urls") or {}).get("desktop") or {}).get("page") or ""
    if len(title) < 2 or len(gist) < 60 or title.lower() in {s.lower() for s in seen}:
        return None
    if not url.startswith(HOST + "/wiki/"):
        return None
    if UNSUITABLE.search(title + " " + gist) or ORDERLIKE.search(title + " " + gist):
        return None
    return {"title": title, "gist": gist, "url": url[:200]}


def _get(url, transport=None):
    if transport:
        return transport(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read(200_000).decode("utf8", "replace"))


def _interest_query(name):
    q = re.sub(r"[^A-Za-z ]", " ", str(name or ""))
    return " ".join(q.split())[:40]


def _stems(text):
    return {w.rstrip("s") for w in re.findall(r"[^\W\d_]+", text.lower())} - {"the", "of", "a", "an"}


def asked(state, transport=None):
    """The article for the oldest open question from a letter, or None. A found article is kept on the question
    (postbox.asks), so it is fetched once; a miss is counted there and tried again later, a few times at most."""
    tick = state.get("tick", 0)
    try:
        import world
        e = world.open_ask(state)
    except ImportError:
        return None
    if not e:
        return None
    if e.get("found"):
        return {**e["found"], "interest": None, "asked": e["code"]}
    e["tries"], e["tried"] = e["tries"] + 1, tick
    if UNSUITABLE.search(e["topic"]) or ORDERLIKE.search(e["topic"]):
        e["tries"] = 99
        return None
    try:
        want = _stems(e["topic"])
        res = _get(SEARCH.format(q=urllib.parse.quote(e["topic"])), transport)
        for page in (res.get("pages") or [])[:5]:
            key = str(page.get("key") or "")
            if not key or "/" in key or not want <= _stems(key.replace("_", " ")):
                continue                      # only a page that is really about what they asked
            got = suitable(_get(SUMMARY.format(key=urllib.parse.quote(key, safe="")), transport))
            if got:
                e["found"] = got
                return {**got, "interest": None, "asked": e["code"]}
    except Exception:
        pass
    return None


def pick(state, rng, transport=None):
    """One article to offer on this tick, or None. A named interest he has not looked up lately is searched
    about half the time; otherwise a random page (a few tries to find a suitable one). A visitor's question goes first."""
    letter = asked(state, transport)
    if letter:
        return letter
    try:
        seen = [r.get("title", "") for r in state.get("reading", []) if isinstance(r, dict)]
        interests = [i for i in state.get("interests", []) if isinstance(i, dict) and _interest_query(i.get("name"))]
        if interests and rng.random() < INTEREST_ODDS:
            i = min(interests, key=lambda i: (i.get("reads", 0), i.get("tick", 0)))
            res = _get(SEARCH.format(q=urllib.parse.quote(_interest_query(i["name"]))), transport)
            for page in (res.get("pages") or [])[:5]:
                key = str(page.get("key") or "")
                if not key or "/" in key:
                    continue
                got = suitable(_get(SUMMARY.format(key=urllib.parse.quote(key, safe="")), transport), seen)
                if got:
                    return {**got, "interest": i["name"]}
        for _ in range(3):
            got = suitable(_get(RANDOM, transport), seen)
            if got:
                return {**got, "interest": None}
    except Exception:   # no network, slow answer, odd JSON: no article this tick
        return None
    return None
