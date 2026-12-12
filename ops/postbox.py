"""Mortimer's post box, the runner's side (Ops). ops/live.py calls this around each run.

    before_run(run_dir)       collect new letters, have the postmaster grade them, write his post box file
    after_run(run_dir, lines) tell the post box which letters he read, then remove the file
    py ops/postbox.py review  # you, locally: list held letters, then approve CODE or reject CODE
    py ops/postbox.py stats   # how many letters wait, are on hold, were read

Switches (from the workflow): LETTERS=on, LETTERS_URL (the Worker), LETTERS_TOKEN (secret). Anything else means off:
nothing is fetched and no file is written, so Mortimer never reads a letter. Every call here has a short timeout and
every failure is only printed: letters can break without ever stopping Mortimer.

Letters are data. They are never put into a prompt here. The postmaster (brain/postmaster.py, Brain's) answers with a
fixed list per letter, and only letters it grades "ok" reach his file. Until that module exists, nothing is approved.
Unread letters are never written to the run folder that is saved to the public data branch: the file lives only for
the length of a run (and live.save() deletes it again as a second guard).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

PRIVATE = "private.jsonl"   # the Benefactor's private letters: lives only for the length of a run, never saved
FILE = "postbox.jsonl"       # runs/live/postbox.jsonl: approved, unread letters (the engine reads it)
META = "postbox-meta.json"   # runs/live/postbox-meta.json: when the postmaster last ran (harmless, saved with the run)
GRADE_EVERY = 3300           # seconds: the postmaster runs at most about once an hour
TIMEOUT = 10
VERDICTS = ("ok", "hold", "reject")
TAGS = ("kind", "curious", "silly", "question", "other")


def enabled(env=None):
    env = os.environ if env is None else env
    return (env.get("LETTERS") or "").strip().lower() == "on" and bool(env.get("LETTERS_URL")) and bool(env.get("LETTERS_TOKEN"))


def site_open(env=None):
    """For the site build, which has no secret: the form is shown when LETTERS is on and an address is set."""
    env = os.environ if env is None else env
    return (env.get("LETTERS") or "").strip().lower() == "on" and bool(env.get("LETTERS_URL"))


def call(method, path, body=None, env=None):
    """One request to the Worker. Returns the decoded JSON, or None when anything goes wrong."""
    env = os.environ if env is None else env
    base = (env.get("LETTERS_URL") or "").rstrip("/")
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers={
        "Authorization": "Bearer " + (env.get("LETTERS_TOKEN") or ""), "Content-Type": "application/json",
        "User-Agent": "mortimer-runner"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf8"))
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"Post box: {method} {path} failed ({e.__class__.__name__}); carrying on without it.")
        return None


def _meta(run_dir):
    try:
        with open(os.path.join(run_dir, META), encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_meta(run_dir, m):
    with open(os.path.join(run_dir, META), "w", encoding="utf8") as f:
        json.dump(m, f)


def grade_with_postmaster(letters, run_dir):
    """Ask Brain's postmaster to grade a batch. Returns [{code, verdict, tag}] or None when it is not there yet."""
    try:
        from brain import postmaster   # Brain delivers this (change request in the letters brief)
    except ImportError:
        print("Post box: no postmaster yet, so no letter is approved.")
        return None
    try:
        out = postmaster.grade([{"code": l["code"], "user": l["user"], "text": l["text"], "art": l.get("art")} for l in letters],
                               os.path.join(run_dir, "postmaster-spend.json"))
    except Exception as e:   # never let grading stop Mortimer
        print(f"Post box: the postmaster failed ({e.__class__.__name__}); the letters wait.")
        return None
    return clean_results(out, {l["code"] for l in letters})


def clean_results(out, known):
    """Only fixed answers from the postmaster are passed on, nothing free-form."""
    res = []
    for r in out or []:
        if isinstance(r, dict) and r.get("code") in known and r.get("verdict") in VERDICTS:
            res.append({"code": r["code"], "verdict": r["verdict"], "tag": r.get("tag") if r.get("tag") in TAGS else "other"})
    return res


def before_run(run_dir, env=None, now=None, grader=grade_with_postmaster):
    """Collect, grade (at most hourly), and write the post box file of approved letters. Returns a one-line summary."""
    path = os.path.join(run_dir, FILE)
    for p in (path, os.path.join(run_dir, PRIVATE)):
        if os.path.exists(p):
            os.remove(p)
    if not enabled(env):
        return "Post box: off."
    now = time.time() if now is None else now
    meta = _meta(run_dir)
    if now - float(meta.get("graded_at", 0)) >= GRADE_EVERY:
        new = call("GET", "/runner/new?limit=20", env=env)
        letters = (new or {}).get("letters") or []
        if letters:
            results = grader(letters, run_dir)
            if results:
                call("POST", "/runner/grade", {"results": results}, env=env)
        if new is not None:
            meta["graded_at"] = now
            _save_meta(run_dir, meta)
    approved = call("GET", "/runner/approved?limit=100", env=env)
    rows = [l for l in (approved or {}).get("letters") or [] if isinstance(l, dict) and l.get("code")]
    if rows:
        with open(path, "w", encoding="utf8") as f:
            for l in rows:
                f.write(json.dumps({"code": l["code"], "user": l["user"], "text": l["text"], "tag": l.get("tag") or "other",
                                    "ts": l.get("ts"),
                                    **{k: l[k] for k in ("gift", "art") if l.get(k)}}, ensure_ascii=False) + "\n")
    priv = [l for l in ((call("GET", "/runner/private", env=env) or {}).get("letters") or []) if isinstance(l, dict) and l.get("code") and l.get("text")]
    if priv:
        with open(os.path.join(run_dir, PRIVATE), "w", encoding="utf8") as f:
            for l in priv:
                f.write(json.dumps({"code": l["code"], "text": l["text"], "gift": l.get("gift")}, ensure_ascii=False) + "\n")
    stats = call("GET", "/runner/stats", env=env) or {}
    return (f"Post box: {len(rows)} approved letters waiting for him, {stats.get('hold', '?')} on hold, "
            f"{stats.get('new', '?')} not graded yet, {stats.get('today', '?')} arrived today, "
            f"{len(priv)} private Benefactor letters.")


def read_codes(lines):
    """Codes of the letters he read in these ledger lines (the engine writes post_visit: [{code, user, text}])."""
    codes = []
    for l in lines:
        for v in (l.get("post_visit") or []):
            if isinstance(v, dict) and isinstance(v.get("code"), str):
                codes.append(v["code"])
    return codes


def after_run(run_dir, new_lines, env=None):
    """Tell the post box which letters he read, then remove the file so unread letters are never saved."""
    done = [c for l in new_lines for c in (l.get("private_read") or []) if isinstance(c, str)]
    if done and enabled(env):
        call("POST", "/runner/private-done", {"codes": done}, env=env)   # delivered: gone from the post box
        print(f"Post box: he read {len(done)} private Benefactor letters.")
    codes = read_codes(new_lines)
    if codes and enabled(env):
        call("POST", "/runner/read", {"codes": codes}, env=env)
        print(f"Post box: he read {len(codes)} letters this run.")
    for name in (FILE, PRIVATE):
        try:
            os.remove(os.path.join(run_dir, name))
        except OSError:
            pass


# ------------------------------------------------------------------ for the owner, at their own computer
PALETTE = ("1b1423 2a2338 3b3552 5a5672 8d8aa3 f4ecd6 5e3a2e 8c5234 c07a42 e6b876 43333f 6e5662 a3878f ea8f9b a8384a d9533b "
           "f0b13b ffe48f 3e6a3e 74a84e c2dc72 2f4f86 5c8fca 8fe0d4").split()


def show_art(art):
    """A held drawing as coloured blocks in the terminal, so the owner can see it before approving (VS Code's terminal does)."""
    if not re.fullmatch(r"[0-9a-n]{256}", str(art)):
        return "    (bad drawing)"
    rows = []
    for y in range(16):
        cells = ""
        for c in art[y * 16:(y + 1) * 16]:
            h = PALETTE["0123456789abcdefghijklmn".index(c)]
            cells += f"\x1b[48;2;{int(h[0:2], 16)};{int(h[2:4], 16)};{int(h[4:6], 16)}m  "
        rows.append("    " + cells + "\x1b[0m")
    return "\n".join(rows)


def review(argv):
    """py ops/postbox.py review            list held letters
       py ops/postbox.py review approve CODE [kind|curious|silly|question|other]
       py ops/postbox.py review reject CODE
       py ops/postbox.py review redact CODE   (removal on request: wipes the text)"""
    if not (os.environ.get("LETTERS_URL") and os.environ.get("LETTERS_TOKEN")):
        print("Set LETTERS_URL and LETTERS_TOKEN first (the same values as the repo's variable and secret).")
        return 1
    if not argv:
        held = (call("GET", "/runner/held?limit=50") or {}).get("letters") or []
        print(f"{len(held)} letters on hold." if held else "Nothing on hold.")
        for l in held:
            print(f"  {l['code']}  {l['user']}: {l['text']}" + (f"  [gift: {l['gift']}]" if l.get("gift") else ""))
            if l.get("art"):
                print(show_art(l["art"]))
        return 0
    verb, code = argv[0], (argv[1] if len(argv) > 1 else "")
    if verb in ("approve", "reject") and code:
        tag = argv[2] if len(argv) > 2 else "other"
        r = call("POST", "/runner/grade", {"results": [{"code": code, "verdict": "ok" if verb == "approve" else "reject", "tag": tag}]})
    elif verb == "redact" and code:
        r = call("POST", "/runner/redact", {"code": code})
    else:
        print(review.__doc__)
        return 1
    print(r)
    return 0 if r else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["review"]:
        return review(argv[1:])
    if argv[:1] == ["stats"]:
        print(call("GET", "/runner/stats"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
