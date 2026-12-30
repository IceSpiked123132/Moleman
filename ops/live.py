"""Mortimer's 24/7 run on GitHub Actions (Ops). The workflow .github/workflows/mortimer.yml calls this.

    python ops/live.py load                 # fetch his saved run from the data branch into runs/live/
    python ops/live.py run --ticks 6        # (optional letter in $LETTER) let him live a few ticks
    python ops/live.py save                 # store runs/live/ on the data branch: one commit, no history
    python ops/live.py site _site           # the whole site plus his live run, ready for GitHub Pages
    python ops/live.py redact CODE          # removal on request: wipe one visitor letter from his run
    python ops/live.py health               # fail (so GitHub opens an issue) if he did not move or the model is down

Where things live:
- Code: main, as always. The workflow never commits to main, so main does not grow every hour.
- His run: the `mortimer-data` branch, holding only runs/live/ as one commit that is replaced every hour.
  If the branch is lost he starts over, nothing else breaks.
- The site: built from main plus his run, deployed by the workflow. The viewer opens ops/published/live/
  by default through ops/published/index.json, exactly as with a run published by hand (ops/publish.py).

Fake money only. Creator letters are data: they go in through the engine's --message, never into a prompt.
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ops import publish, postbox, pages  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = "live"
BRANCH = "mortimer-data"
BOT = ("Mortimer's clock", "41898282+github-actions[bot]@users.noreply.github.com")
FALLBACK_LIMIT = 0.5   # half or more of the ticks on the rule brain means the model is not answering


def run_dir():
    return os.path.join(ROOT, "runs", RUN)


def health_file():
    return os.path.join(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir(), "mortimer-health.json")


def git(*args, env=None, inp=None, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, env=env, input=inp)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.decode(errors='replace').strip()}")
    return r


def ledger(path=None):
    path = path or os.path.join(run_dir(), "ledger.jsonl")
    try:
        with open(path, encoding="utf8") as f:
            return parse_lines(f.read())
    except OSError:
        return []


def parse_lines(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def current_tick():
    try:
        with open(os.path.join(run_dir(), "state.json"), encoding="utf8") as f:
            return int(json.load(f).get("tick", 0))
    except (OSError, ValueError):
        return 0


# ------------------------------------------------------------------ load and save (data branch)
def load():
    d = run_dir()
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    if git("fetch", "-q", "--depth", "1", "origin", f"refs/heads/{BRANCH}", check=False).returncode:
        print(f"No {BRANCH} branch yet: Mortimer starts a fresh life.")
        with open(last_save_file(), "w") as f:
            f.write("0")
        return
    tar = git("archive", "--format=tar", "FETCH_HEAD").stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for m in t.getmembers():
            if m.name.startswith(("/", "..")) or ".." in m.name.split("/") or not (m.isfile() or m.isdir()):
                continue
            t.extract(m, d)
    when = git("log", "-1", "--format=%ct", "FETCH_HEAD", check=False).stdout.decode().strip()
    with open(last_save_file(), "w") as f:
        f.write(when or "0")
    print(f"Loaded his run from {BRANCH}: tick {current_tick()}.")


def last_save_file():
    return os.path.join(os.path.dirname(health_file()), "mortimer-last-save.txt")


def due(min_gap_minutes, now=None):
    """True when his last save is at least min_gap_minutes old (or there is none).
    Every run starts the next one (see the workflow), and the hourly cron restarts the chain if it breaks.
    A run that finds a save younger than the gap stands down and starts nothing, so two chains never run side by side."""
    import time
    try:
        with open(last_save_file()) as f:
            last = int(f.read().strip() or 0)
    except (OSError, ValueError):
        last = 0
    age = (now or time.time()) - last
    ok = last == 0 or age >= min_gap_minutes * 60
    print(f"Last save {int(age // 60)} minutes ago: {'his turn' if ok else 'too soon, another run already has him'}.")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"due={'true' if ok else 'false'}\n")
    return ok


def save():
    d = run_dir()
    if not os.path.isfile(os.path.join(d, "state.json")):
        print("Nothing to save yet (he has no state.json). The health check will say why.")
        return
    try:
        os.remove(os.path.join(d, postbox.FILE))   # unread visitor letters must never reach the public data branch
    except OSError:
        pass
    try:
        os.remove(os.path.join(d, postbox.PRIVATE))   # nor the Benefactor's private letters
    except OSError:
        pass
    files = sorted(os.path.relpath(os.path.join(p, n), d) for p, _, ns in os.walk(d) for n in ns)
    try:
        publish.scan(d, files)   # the data branch is public too
    except publish.Stop as e:
        raise SystemExit(str(e))
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tempfile.mkdtemp(), "index"),
               GIT_AUTHOR_NAME=BOT[0], GIT_AUTHOR_EMAIL=BOT[1], GIT_COMMITTER_NAME=BOT[0], GIT_COMMITTER_EMAIL=BOT[1])
    # a private index and work tree, so main's checkout and index are never touched
    git(f"--work-tree={d}", "add", "--all", "--force", ".", env=env)
    tree = git("write-tree", env=env).stdout.decode().strip()
    st = publish.summary(d)
    msg = f"Mortimer, day {st['day']}, tick {st['tick']}, {st['coins']} coins"
    sha = git("commit-tree", tree, "-m", msg, env=env).stdout.decode().strip()
    git("push", "-q", "--force", "origin", f"{sha}:refs/heads/{BRANCH}")
    print(f"Saved to {BRANCH}: {msg}")


# ------------------------------------------------------------------ one hourly burst
def run(ticks, max_calls, brain, model, steps=1):
    d = run_dir()
    os.makedirs(d, exist_ok=True)
    before = current_tick()
    lines_before = len(ledger())
    py = [sys.executable, os.path.join(ROOT, "engine", "mole.py"), "--run", RUN]
    try:   # the neighbours' own lives: one batched Gemini call every ~3 h, never stops a run (brain/neighbours.py)
        from brain import neighbours
        print("Neighbours:", neighbours.refresh(d))
    except Exception as e:
        print(f"Neighbours: skipped ({type(e).__name__})")
    print(postbox.before_run(d))       # visitor letters (off unless LETTERS=on); never stops a run
    letter = (os.environ.get("LETTER") or "").strip()
    if letter:
        gift = re.sub(r"[^a-z]", "", (os.environ.get("GIFT") or "").lower())   # a good the Benefactor sends along (engine checks it)
        subprocess.run(py + ["--message", (f"@gift:{gift} " if gift else "") + letter[:400]], cwd=ROOT, check=True)
    cmd = py + ["--brain", brain, "--ticks", str(ticks), "--max-calls", str(max_calls)]
    if model:
        cmd += ["--model", model]
    if steps > 1:
        if engine_has("--steps"):
            cmd += ["--steps", str(steps)]   # one model call plans up to `steps` ticks (Engine PR 35)
        else:
            print(f"This engine has no --steps yet, so each tick gets its own call (asked for --steps {steps}).")
    # token counts per day land in runs/live/usage.json (saved with the run), so real spend can be read off
    env = dict(os.environ, MORTIMER_USAGE_FILE=os.path.join(d, "usage.json"))
    code = subprocess.run(cmd, cwd=ROOT, env=env).returncode
    postbox.after_run(d, ledger()[lines_before:])   # tell the post box what he read, and delete the file
    with open(health_file(), "w") as f:
        json.dump({"before": before, "lines": lines_before, "exit": code, "brain": brain}, f)
    print(f"Engine exit code {code}; tick {before} -> {current_tick()}.")


def engine_has(flag):
    try:
        with open(os.path.join(ROOT, "engine", "mole.py"), encoding="utf8") as f:
            return f'"{flag}"' in f.read()
    except OSError:
        return False


def health():
    """Exit 1 with a plain reason when something needs a look. The workflow then opens an issue."""
    try:
        with open(health_file()) as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = {"lines": None, "exit": None}
    lines = ledger()
    new = lines[h["lines"]:] if isinstance(h.get("lines"), int) else lines[-6:]
    problems = []
    if h.get("exit"):
        problems.append(f"The engine stopped with exit code {h['exit']}. If the log says 'Set ANTHROPIC_API_KEY first', "
                        "the repo secret is missing.")
    if not new:
        problems.append("He did not take a single tick this hour.")
    elif h.get("brain") not in (None, "heuristic"):
        fb = sum(1 for l in new if l.get("brain") == "fallback")
        if fb / len(new) >= FALLBACK_LIMIT:
            problems.append(f"The model did not answer for {fb} of {len(new)} ticks (the rule brain covered them). "
                            "Usual causes: the API key is wrong or out of credit, or Anthropic is down.")
    report(new, problems)
    if problems:
        print("NEEDS A LOOK: " + " ".join(problems))
        return 1
    print(f"Healthy: {len(new)} new ticks.")
    return 0


def report(new, problems):
    """A short summary on the run's page in the Actions tab, plus the text for an issue."""
    st = publish.summary(run_dir())
    out = [f"### Mortimer: day {st['day']}, tick {st['tick']}, {st['coins']} coins", ""]
    out += [f"- **Needs a look:** {p}" for p in problems]
    for l in new[-6:]:
        out.append(f"- tick {l.get('tick')} ({l.get('brain')}): {str(l.get('thought') or '')[:160]}")
    text = "\n".join(out) + "\n"
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf8") as f:
            f.write(text)
    with open(os.path.join(os.path.dirname(health_file()), "mortimer-issue.md"), "w", encoding="utf8") as f:
        f.write(text)


# ------------------------------------------------------------------ removal on request
REMOVED = "[letter removed on request]"


def redact(code):
    """Removal on request: wipe one visitor letter from his saved run by its 6-character code.
    In the ledger the letter's text and username become a placeholder; the same text is replaced in state.json, the diary
    and other text files of the run. Run it inside a workflow run (input remove_letter), between load and save, so no
    other run can write the old text back. His own thoughts that quote the letter are not touched."""
    if not re.fullmatch(r"[a-z2-9]{6}", code or ""):
        raise SystemExit("A letter code is 6 characters (letters a-z without i/l/o, digits 2-9).")
    d = run_dir()
    path = os.path.join(d, "ledger.jsonl")
    texts, out = set(), []
    for l in ledger(path):
        for v in l.get("post_visit") or []:
            if isinstance(v, dict) and v.get("code") == code:
                texts.add(str(v.get("text") or ""))
                v["text"], v["user"] = REMOVED, "removed"
                v.pop("gift", None)
                v.pop("art", None)
        for v in l.get("post_replies") or []:      # his answer to that letter may repeat what it said
            if isinstance(v, dict) and v.get("code") == code:
                texts.add(str(v.get("reply") or ""))
                v["reply"] = REMOVED
        out.append(l)
    sp = os.path.join(d, "state.json")        # the keepsake box holds a copy of the letter: drop it
    if os.path.isfile(sp):
        with open(sp, encoding="utf8") as f:
            stt = json.load(f)
        pb = stt.get("postbox") if isinstance(stt, dict) else None
        if isinstance(stt, dict) and any(n.get("code") == code for n in stt.get("news") or [] if isinstance(n, dict)):
            for n in stt["news"]:
                if isinstance(n, dict) and n.get("code") == code:
                    texts.add(str(n.get("body") or ""))
            stt["news"] = [n for n in stt["news"] if not (isinstance(n, dict) and n.get("code") == code)]
            with open(sp, "w", encoding="utf8") as f:
                json.dump(stt, f)
        for box, name in (("kept", "keepsake box"), ("recent", "recent letters"), ("asks", "list of things to look up")):
            if isinstance(pb, dict) and any(k.get("code") == code for k in pb.get(box) or []):
                for k in pb[box]:
                    if k.get("code") == code:
                        texts.add(str(k.get("text") or ""))
                pb[box] = [k for k in pb[box] if k.get("code") != code]
                with open(sp, "w", encoding="utf8") as f:
                    json.dump(stt, f)
                print(f"Removed the letter from his {name}.")
    if not texts:
        print(f"No letter with code {code} in his ledger. If it is still unread, remove it in the post box "
              "(py ops/postbox.py review redact CODE).")
    else:
        with open(path, "w", encoding="utf8") as f:
            for l in out:
                f.write(json.dumps(l, ensure_ascii=False) + "\n")
        for rel in sorted(os.path.relpath(os.path.join(p, n), d) for p, _, ns in os.walk(d) for n in ns):
            if rel == "ledger.jsonl" or not rel.endswith((".json", ".jsonl", ".md", ".txt")) or rel == postbox.FILE:
                continue
            fp = os.path.join(d, rel)
            with open(fp, encoding="utf8") as f:
                raw = f.read()
            new = raw
            for t in texts:
                if len(t) >= 12:     # a very short text could match inside other words
                    new = new.replace(t, REMOVED).replace(json.dumps(t, ensure_ascii=False)[1:-1], REMOVED)
            if new != raw:
                with open(fp, "w", encoding="utf8") as f:
                    f.write(new)
                print(f"Removed the letter text from {rel}.")
        print(f"Letter {code} removed from his run.")
    if postbox.enabled():
        postbox.call("POST", "/runner/redact", {"code": code})   # also wipes the post box's own copy, if it still has one


# ------------------------------------------------------------------ the site
SITE_FILES = ("index.html", ".nojekyll")
SITE_DIRS = ("web/", "ops/published/")
SITE_ASSETS = (".png", ".gif", ".jpg", ".jpeg", ".webp", ".svg", ".css", ".json", ".ttf", ".woff", ".woff2")


def publishable(rel):
    """What goes to the public site: index.html, .nojekyll, web/, ops/published/ and the picture/style assets under
    design/ that web/ points at (../design/...). Docs, reviews, code, tests and notes stay in the repo only."""
    if rel in SITE_FILES or rel.startswith(SITE_DIRS):
        return True
    return rel.startswith("design/") and not rel.startswith("design/tools/") and rel.lower().endswith(SITE_ASSETS)


def site(dest):
    dest = os.path.abspath(dest)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for rel in git("ls-files", "-z").stdout.decode().split("\0"):
        if not rel or not publishable(rel):
            continue
        src = os.path.join(ROOT, rel)
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(os.path.join(dest, rel)), exist_ok=True)
            shutil.copyfile(src, os.path.join(dest, rel))
    d = run_dir()
    out = os.path.join(dest, "ops", "published")
    if os.path.isfile(os.path.join(d, "ledger.jsonl")):
        rels = publish.files_to_publish(d)    # ledger, state, diary, projects; never inbox.txt
        try:
            publish.scan(d, rels)
        except publish.Stop as e:
            raise SystemExit(str(e))
        for rel in rels:
            os.makedirs(os.path.dirname(os.path.join(out, RUN, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(d, rel), os.path.join(out, RUN, rel))
        publish.trim_ledger(os.path.join(out, RUN))   # last 3 days + ledger-all.jsonl + totals.json
        os.makedirs(out, exist_ok=True)
        publish.write_index(RUN, publish.summary(d), out=out)
        print(f"Site built in {dest} with his live run at ops/published/{RUN}/.")
    else:
        print(f"Site built in {dest} (no live run yet).")
    write_letters_json(dest)   # after the copy, so it replaces the committed default (closed)


def write_letters_json(dest):
    """web/letters.json in the site tells the page whether the post office is open and where it is
    (the Viewer reads {"open", "url"}; the committed default is {"open": false, "url": ""}).
    LETTERS=on and a LETTERS_URL make it open; anything else writes it closed."""
    on = postbox.site_open()
    info = {"open": on, "url": os.environ["LETTERS_URL"].rstrip("/") if on else ""}
    os.makedirs(os.path.join(dest, "web"), exist_ok=True)
    with open(os.path.join(dest, "web", "letters.json"), "w", encoding="utf8") as f:
        json.dump(info, f)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("load")
    sub.add_parser("save")
    r = sub.add_parser("run")
    r.add_argument("--ticks", type=int, default=6)
    r.add_argument("--max-calls", type=int, default=15)
    r.add_argument("--brain", default="claude")
    r.add_argument("--model", default="claude-haiku-5-5")
    r.add_argument("--steps", type=int, default=1, help="ticks one model call may plan (engine --steps, 1 to 3)")
    s = sub.add_parser("site")
    s.add_argument("dest")
    pg = sub.add_parser("pages", help="render his web pages to static files (for his own Pages repo)")
    pg.add_argument("dest")
    sub.add_parser("health")
    rm = sub.add_parser("redact")
    rm.add_argument("code")
    g = sub.add_parser("due")
    g.add_argument("--min-gap", type=float, default=15, help="minutes since his last save before he may go again")
    a = p.parse_args(argv)
    if a.cmd == "load":
        load()
    elif a.cmd == "save":
        save()
    elif a.cmd == "run":
        run(max(1, min(a.ticks, 24)), max(1, min(a.max_calls, 60)), a.brain, a.model or None, max(1, min(a.steps, 3)))
    elif a.cmd == "site":
        site(a.dest)
    elif a.cmd == "pages":
        print(f"{pages.render(run_dir(), a.dest)} page(s) written to {a.dest}.")
    elif a.cmd == "redact":
        redact(a.code)
    elif a.cmd == "health":
        return health()
    elif a.cmd == "due":
        due(a.min_gap)
    return 0


if __name__ == "__main__":
    sys.exit(main())
