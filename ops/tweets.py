"""Mortimer on X (Ops). A few times a day his best recent diary thought goes out as a post, in his own words.

    python ops/tweets.py post                  # the workflow step: posts at most one thought, only when X_POSTING=on
    python ops/tweets.py sample DIR --days 7   # what he would have posted, from a saved run folder; sends nothing

No model calls: the words are already in his ledger and a plain scoring rule picks them. A post is one or more whole
sentences he really thought, in order, never edited. He only posts: no replies, mentions, links or hashtags
(X allows automated entertainment posts, AI replies need its written approval, and a post with a link costs 13 times as much).

What never goes out (see `blocked`): anything near or about a letter, any visitor's name or words, thoughts the rule
brain wrote, any name that is not one of the town's own, handles, links and numbers-heavy bookkeeping.
Switch: repo variable X_POSTING must be exactly "on" and the four X_* secrets must be set. Setup: ops/TWEETS.md.
"""
import argparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://api.x.com/2/tweets"
FILE = "tweets.json"                 # in the run folder, saved with his run on the mortimer-data branch
KEYS = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")
ZONE = ZoneInfo("Europe/Amsterdam")
SLOTS = (9, 13, 17, 21)              # local hours; one post per slot, so four a day at most
SLOT_OPEN = 3                        # hours a slot stays open; a missed one is skipped, never caught up
FRESH_HOURS = 24                     # only thoughts this recent
MIN_LEN, MAX_LEN = 45, 240           # X allows 280
MIN_SCORE = 3.0                      # below this he keeps quiet
KEEP_POSTS = 400                     # posts remembered, so he does not repeat himself

# ------------------------------------------------------------------ what never goes out
LETTER_TICKS = 48                    # quiet after a letter (it stays in his news for 12 to 24 ticks)
PRIVATE_TICKS = 240                  # longer after a sealed one, whose words we cannot compare with
LETTERISH = re.compile(
    r"\b(letters?|benefactors?|patrons?|admirers?|visitors?|strangers?|correspond\w*|envelopes?|postbox|post box|post|postcards?|"
    r"parcels?|tokens?|gifts?|stickers?|keepsakes?|seal(ed|s)?|wax|secrets?|private\w*|confid\w*|signed|"
    r"wrote|written|writes to me|reply|replies|replied|creators?|humans?|jonathan)\b", re.I)
GRIM = re.compile(
    r"\b(suicid\w*|kill\w*|murder\w*|rap(e|ed|ist)|hang(ed|ing)? (myself|himself|herself)|corpses?|genocid\w*|holocaust|nazis?|hitler|"
    r"terror\w*|slaves?|slavery|racis\w*|sex\w*|porn\w*|nud(e|es|ity)|drugs?|cancer|bomb\w*|massacre\w*|elections?|"
    r"politicians?|president|jews?|jewish|muslims?|islam\w*|christians?|fuck\w*|shit\w*|bitch\w*|cunt\w*)\b", re.I)
ODD = re.compile(r"[@#$<>{}\[\]_|\\/*]|https?:|www\.|\w\.\w|\bAI\b|\bprompt\b|\btokens?\b|\bticks?\b", re.I)
TOWN = {"mortimer", "pip", "pip's", "bram", "bram's", "madame", "vole", "vole's", "magpie", "mrs", "mole", "street", "i",
        "i'm", "i'll", "i've", "i'd", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
        "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
        "december", "christmas"}

# ------------------------------------------------------------------ what makes a good one
# Game bookkeeping: true, but dull to someone who has never seen the site.
DULL = re.compile(
    r"\b(energy|fullness|peckish|hungry|bored|boredom|restless\w*|steps?|layers?|chapters?|milestones?|commission\w*|percent|"
    r"drawings?|coins?|sell|selling|next|tonight|today|carry on|press on|continue|finish(ed|ing)?|sensible move|plan)\b", re.I)
# Half-finished work a stranger cannot see, so the joke gets lost.
INSIDE = re.compile(r"\b(underside|panels?|panes?|sills?|dormers?|rail|eaves?|strokes?|canvas|the (picture|page|sentence|glass|passage|story))\b", re.I)
# Turns of phrase that make his lines land on their own.
WIT = re.compile(
    r"\b(which is|which i|as if|nobody|no one|never once|only honest|deserves?|dignity|dignified|insult\w*|resent|grudg\w*|critics?|"
    r"tactical|general|gentleman|philosoph\w*|opinions?|manners|politeness|respectable|sulk\w*|smug|vanity|genius|suspicious|"
    r"suspect|admire\w*|flatter\w*|complain\w*|complaints?|argue\w*|apolog\w*|refuse|shrews?|landlord\w*|rent|worms?|a mole|soil|"
    r"my character|sneer\w*|bargain|robbery|economics|proper|modest|taste)\b", re.I)
# A sentence that leans on the one before it cannot open a post.
LEANS = re.compile(r"^(it|its|it's|they|them|their|those|these|this|that|he|she|his|her|him|and|but|so|or|then|also|afterwards|either|both|"
                   r"another|one more|such|still|yet|fine|instead)\b", re.I)
STOP = set("a an and are as at be been before but by for from had has have he her him his i if in into is it its let me more most my "
           "no nor not of off on one only or our out own shall she so than that the their them then there they this those to too up "
           "was we what when where which while who will with would you your a mole".split())


def words(text):
    return re.findall(r"[a-z']+", text.lower().replace("\u2019", "'"))


def content(text):
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words(text) if w not in STOP and len(w) > 2}


def when(line):
    try:
        return dt.datetime.fromisoformat(str(line.get("ts")).replace("Z", "+00:00"))
    except ValueError:
        return None


class Guard:
    """Everything about the whole ledger that decides whether a thought may leave the town."""

    def __init__(self, lines):
        self.common = set()          # words he also writes in lower case, so a capital does not make them a name
        self.names, self.shingles, self.quiet = set(), set(), []
        for l in lines:
            self.common.update(re.findall(r"(?<![\w'])[a-z][a-z']*", str(l.get("thought") or "")))
            t = int(l.get("tick") or 0)
            for v in l.get("post_visit") or []:
                self.quiet.append((t, t + LETTER_TICKS))
                self.names.update(w for w in words(str(v.get("user") or "")) if len(w) > 2 and w not in ("mole", "the"))
                self.shingles |= self.grams(str(v.get("text") or ""))
            for v in l.get("post_replies") or []:
                self.quiet.append((t, t + LETTER_TICKS))
                self.shingles |= self.grams(str(v.get("reply") or ""))
            for text in l.get("letters") or []:
                self.quiet.append((t, t + LETTER_TICKS))
                self.shingles |= self.grams(str(text))
            if l.get("private_read"):
                self.quiet.append((t, t + PRIVATE_TICKS))

    @staticmethod
    def grams(text, n=4):
        w = words(text)
        return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}

    def near_letter(self, tick):
        return any(a <= tick <= b for a, b in self.quiet)

    def blocked(self, line, text=None):
        """The reason this thought stays home, or None. Checks the whole thought, not only the part to be posted."""
        whole = str(line.get("thought") or "")
        if line.get("brain") != "claude":
            return "not his own words"
        if not line.get("accepted", True):
            return "refused"
        if self.near_letter(int(line.get("tick") or 0)):
            return "near a letter"
        if LETTERISH.search(whole):
            return "about a letter"
        if self.names & set(words(whole)):
            return "a visitor's name"
        if self.grams(whole) & self.shingles:
            return "a letter's words"
        if GRIM.search(whole):
            return "a grim word"
        part = whole if text is None else text
        if ODD.search(part) or not part.isprintable():
            return "odd characters"
        for w in re.findall(r"[^\W\d_][\w'\u2019]*", part):
            low = w.lower().replace("\u2019", "'")
            if w[0].isupper() and low not in TOWN and low not in self.common:
                return "an unknown name"
        return None


def cuts(thought):
    """Whole sentences of one thought, in order: every run that can stand on its own."""
    s = [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", " ".join(thought.split())) if x]
    for i in range(len(s)):
        if i and LEANS.match(s[i]):
            continue
        for j in range(i + 1, len(s) + 1):
            text = " ".join(s[i:j])
            if MIN_LEN <= len(text) <= MAX_LEN and text[-1] in ".!?":
                yield text


def score(text):
    n = len(text)
    wit = {m.group(0).lower() for m in WIT.finditer(text)}
    s = 1.3 * min(len(wit), 4)
    s -= 1.5 * len(DULL.findall(text))
    s -= 1.0 * len(INSIDE.findall(text))
    s -= 1.0 * len(re.findall(r"\d+", text))
    s -= 1.0 * len(re.findall(r"\bI (shall|will|intend|mean)\b|\bI'll\b", text))      # plans age badly
    s -= 1.0 if LEANS.match(text) else 0
    s += 1.0 if 70 <= n <= 170 else 0
    s -= (n - 170) / 40 if n > 170 else 0
    s += 0.7 if re.search(r"\b(Pip|Bram|Vole)\b", text) else 0
    return round(s, 2)


def pairs(text):
    """Neighbouring words that carry meaning, such as (tactical, withdrawal) or (rent, paid)."""
    w = [x for x in words(text) if x not in STOP and len(x) > 2]
    return set(zip(w, w[1:]))


def alike(a, b):
    """0 to 1: how much of the shorter post's vocabulary the other one shares."""
    a, b = content(a), content(b)
    return len(a & b) / max(1, min(len(a), len(b)))


def pick(lines, posted, now, guard=None):
    """The best thought of the last FRESH_HOURS that is allowed out and is unlike what he already posted, or None."""
    guard = guard or Guard(lines)
    old = [p for p in posted if p.get("text")]
    recent = [content(p["text"]) for p in old[-6:]]
    phrases = set().union(*(pairs(p["text"]) for p in old[-100:])) if old else set()
    done = {p.get("tick") for p in old}
    best = None
    seen = set()
    for l in lines:
        t = when(l)
        thought = str(l.get("thought") or "")
        if t is None or not (now - dt.timedelta(hours=FRESH_HOURS) <= t <= now):
            continue
        if l.get("tick") in done or thought in seen:       # one plan repeats its thought for up to three ticks
            continue
        seen.add(thought)
        for text in cuts(thought):
            s = score(text)
            s -= 0.8 * sum(len(content(text) & r) for r in recent)       # not the same stool four times a day
            s -= 1.2 if ", which" in text and any(", which" in p["text"] for p in old[-2:]) else 0     # his favourite sentence shape
            s -= 1.5 * len(pairs(text) & phrases)                        # a pet phrase once in about a month
            if s < MIN_SCORE or (best and s <= best["score"]):
                continue
            if guard.blocked(l, text) or any(alike(text, p["text"]) >= 0.5 for p in old):
                continue
            best = {"tick": l.get("tick"), "text": text, "score": round(s, 2)}
    return best


def slot(now):
    """The name of the posting slot open at this moment ("2026-12-23 13"), or None."""
    local = now.astimezone(ZONE)
    for h in SLOTS:
        if h <= local.hour < h + SLOT_OPEN:
            return f"{local:%Y-%m-%d} {h:02d}"
    return None


# ------------------------------------------------------------------ sending
def quote(s):
    return urllib.parse.quote(str(s), safe="~")


def auth_header(keys, url=URL, method="POST", nonce=None, stamp=None):
    """OAuth 1.0a (HMAC-SHA1). A JSON body is not part of the signature."""
    p = {"oauth_consumer_key": keys["X_API_KEY"], "oauth_nonce": nonce or secrets.token_hex(16),
         "oauth_signature_method": "HMAC-SHA1", "oauth_timestamp": str(stamp or int(time.time())),
         "oauth_token": keys["X_ACCESS_TOKEN"], "oauth_version": "1.0"}
    base = "&".join([method, quote(url), quote("&".join(f"{quote(k)}={quote(v)}" for k, v in sorted(p.items())))])
    key = f"{quote(keys['X_API_SECRET'])}&{quote(keys['X_ACCESS_SECRET'])}"
    p["oauth_signature"] = base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    return "OAuth " + ", ".join(f'{quote(k)}="{quote(v)}"' for k, v in sorted(p.items()))


def send(text, keys):
    """Returns (post id or None, short problem or None). One try only, so a doubtful answer can never post twice."""
    req = urllib.request.Request(URL, data=json.dumps({"text": text}).encode(), method="POST",
                                 headers={"Authorization": auth_header(keys), "Content-Type": "application/json",
                                          "User-Agent": "mortimer-ops"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return str(json.load(r)["data"]["id"]), None
    except urllib.error.HTTPError as e:
        why = {401: "the keys are wrong", 402: "the X credit is used up", 403: "X refused it (is the app set to Read and write?)",
               429: "too many requests"}.get(e.code, "X said no")
        return None, f"HTTP {e.code}: {why}"
    except Exception as e:       # no answer: it may or may not be up
        return None, f"no clear answer ({type(e).__name__})"


def load_posts(run):
    try:
        with open(os.path.join(run, FILE), encoding="utf8") as f:
            return list(json.load(f)["posts"])
    except FileNotFoundError:
        return []


def save_posts(run, posts):
    path = os.path.join(run, FILE)
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump({"posts": posts[-KEEP_POSTS:]}, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def read_ledger(run):
    out = []
    with open(os.path.join(run, "ledger.jsonl"), encoding="utf8") as f:
        for line in f:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def post(run, env=os.environ, now=None, sender=send):
    if (env.get("X_POSTING") or "").strip().lower() != "on":
        return "X: posting is off."
    keys = {k: (env.get(k) or "").strip() for k in KEYS}
    missing = [k for k in KEYS if not keys[k]]
    if missing:
        return f"X: switched on, but these secrets are missing: {', '.join(missing)}."
    now = now or dt.datetime.now(dt.timezone.utc)
    s = slot(now)
    if not s:
        return "X: not a posting hour."
    posts = load_posts(run)          # an unreadable file raises: better silent than posting twice
    if any(p.get("slot") == s for p in posts):
        return "X: already done for this part of the day."
    choice = pick(read_ledger(run), posts, now)
    if not choice:
        return "X: nothing good enough to say. He keeps quiet."
    # Written down before it is sent: whatever happens next, this slot and this thought are used up.
    entry = {"slot": s, "tick": choice["tick"], "ts": f"{now.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}",
             "text": choice["text"], "id": None}
    save_posts(run, posts + [entry])
    entry["id"], problem = sender(choice["text"], keys)
    if problem:
        entry["problem"] = problem
    save_posts(run, posts + [entry])
    # ::warning:: puts it on the run's page; the run itself goes on
    return f"::warning::X: not posted, {problem}." if problem else f"X: posted tick {entry['tick']}: {entry['text']}"


def sample(run, days, end=None):
    """Plays the last `days` whole days again, slot by slot, each with only what he had thought by then."""
    lines = read_ledger(run)
    guard = Guard(lines)
    end = end or max(t for t in map(when, lines) if t).astimezone(ZONE).date()
    out = []
    for d in range(days, 0, -1):
        day = end - dt.timedelta(days=d - 1)
        for h in SLOTS:
            now = dt.datetime(day.year, day.month, day.day, h, 10, tzinfo=ZONE)
            c = pick(lines, out, now, guard)
            if c:
                out.append({"slot": f"{day} {h:02d}", **c})
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("post")
    s = sub.add_parser("sample")
    s.add_argument("run")
    s.add_argument("--days", type=int, default=7)
    s.add_argument("--end", type=dt.date.fromisoformat, help="last day, YYYY-MM-DD (default: his last)")
    a = p.parse_args(argv)
    if a.cmd == "post":
        print(post(os.path.join(ROOT, "runs", "live")))
    else:
        for c in sample(a.run, a.days, a.end):
            print(f"{c['slot']}:00  tick {c['tick']}  ({c['score']})\n  {c['text']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
