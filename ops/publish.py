"""Put one of Mortimer's runs on the public site (Ops).

    py ops/publish.py first              # copy runs/first, commit it, push it, print the link
    py ops/publish.py first --no-push    # copy and commit only (push later with: git push)
    py ops/publish.py first --watch 15   # keep publishing every 15 minutes while he runs (Ctrl+C stops)
    py ops/publish.py first --check      # copy only, no git: see what would go public

runs/ stays private (gitignored). This copies the files the site needs into ops/published/<name>/,
which is committed, so GitHub Pages serves it. The viewer opens it with ?src=../ops/published/<name>/.

What goes public: ledger.jsonl, state.json, diary.md and projects/ (CONTRACTS.md v1).
What stays home: inbox.txt (letters he has not read yet) and anything else in the run folder.
Letters he has already read are part of the ledger and state, so they are public once delivered.

Before anything is copied, every file is scanned for things that look like API keys. If one is found,
nothing is published. Fake money only: there is nothing to publish but coins.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")
OUT = os.path.join(ROOT, "ops", "published")
FILES = ("ledger.jsonl", "state.json", "diary.md")
DIRS = ("projects",)
MAX_MB = 50          # GitHub refuses files over 100 MB; warn well before that
MIN_WATCH = 10       # minutes. GitHub Pages rebuilds at most about 10 times an hour
NAME_OK = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
# Anthropic, Google, OpenAI and GitHub key shapes, plus "api_key": "..." style lines
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}|AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}"
                    r"|(api[_-]?key|secret|password|token)\"?\s*[:=]\s*\"?[A-Za-z0-9_\-]{16,}", re.I)


class Stop(Exception):
    """A plain-language reason to stop. Printed without a traceback."""


def git(*args, check=True):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        raise Stop(f"git {' '.join(args)} failed:\n{(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def site_url(name):
    """https://<user>.github.io/<Repo>/web/?src=../ops/published/<name>/ from the origin remote."""
    try:
        remote = git("remote", "get-url", "origin")
    except (Stop, FileNotFoundError):
        remote = ""
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", remote)
    owner, repo = (m.group(1), m.group(2)) if m else ("icespiked123132", "Moleman")
    return f"https://{owner.lower()}.github.io/{repo}/web/?src=../ops/published/{name}/"


def files_to_publish(src):
    out = [f for f in FILES if os.path.isfile(os.path.join(src, f))]
    for d in DIRS:
        base = os.path.join(src, d)
        for dirpath, _, names in os.walk(base):
            for n in sorted(names):
                out.append(os.path.relpath(os.path.join(dirpath, n), src))
    return out


def scan(src, rel_paths):
    total = 0
    for rel in rel_paths:
        path = os.path.join(src, rel)
        total += os.path.getsize(path)
        with open(path, encoding="utf8", errors="replace") as f:
            for i, line in enumerate(f, 1):
                if SECRET.search(line):
                    raise Stop(f"{rel} line {i} looks like it holds a key or password. Nothing was published.\n"
                               "Take it out of the run folder (or start a fresh run) and try again.")
    if total > MAX_MB * 1024 * 1024:
        raise Stop(f"The run is {total / 1048576:.0f} MB, over the {MAX_MB} MB limit for the site.")
    return total


def summary(src):
    try:
        with open(os.path.join(src, "state.json"), encoding="utf8") as f:
            st = json.load(f)
        return {"tick": st.get("tick"), "day": (st.get("tick") or 0) // 24 + 1, "coins": st.get("coins")}
    except (OSError, ValueError):
        return {"tick": None, "day": None, "coins": None}


def copy_run(name):
    src = os.path.join(RUNS, name)
    if not os.path.isfile(os.path.join(src, "ledger.jsonl")):
        have = sorted(d for d in os.listdir(RUNS)) if os.path.isdir(RUNS) else []
        hint = f" Runs you have: {', '.join(have)}." if have else " There is no runs/ folder yet: run Mortimer first."
        raise Stop(f"runs/{name}/ has no ledger.jsonl.{hint}")
    rels = files_to_publish(src)
    size = scan(src, rels)
    dst = os.path.join(OUT, name)
    tmp = dst + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    for rel in rels:
        os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
        shutil.copyfile(os.path.join(src, rel), os.path.join(tmp, rel))
    same = snapshot(tmp) == snapshot(dst)
    shutil.rmtree(dst, ignore_errors=True)
    os.replace(tmp, dst)
    info = summary(dst)
    if not same:
        write_index(name, info)
    return info, len(rels), size


def snapshot(folder):
    """{relative path: bytes} for a folder, to tell whether anything changed since the last publish."""
    out = {}
    for dirpath, _, names in os.walk(folder):
        for n in names:
            path = os.path.join(dirpath, n)
            with open(path, "rb") as f:
                out[os.path.relpath(path, folder)] = f.read()
    return out


def write_index(name, info, out=None):
    """ops/published/index.json: every published run, newest first, so a page can list them."""
    OUT = out or globals()["OUT"]
    path = os.path.join(OUT, "index.json")
    try:
        with open(path, encoding="utf8") as f:
            idx = json.load(f)
    except (OSError, ValueError):
        idx = {"v": 1, "runs": []}
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    idx["runs"] = [r for r in idx.get("runs", []) if r.get("name") != name and os.path.isdir(os.path.join(OUT, r.get("name", "")))]
    idx["runs"].insert(0, {"name": name, "src": f"ops/published/{name}/", "published": now, **info})
    idx["latest"] = name
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(idx, f, indent=1)
        f.write("\n")


def check_git():
    try:
        git("--version")
    except FileNotFoundError:
        raise Stop("Git is not installed or not on PATH. Install it from https://git-scm.com and open a new terminal.")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != "main":
        raise Stop(f"You are on branch '{branch}'. The site is built from main, so switch first:\n    git checkout main")
    staged = git("diff", "--cached", "--name-only")
    if staged:
        raise Stop("Some other files are staged for a commit. Commit or unstage them first (git status shows them).")


def commit_and_push(name, info, push):
    rel = f"ops/published/{name}"
    git("add", "--all", "--", rel, "ops/published/index.json")
    if not git("diff", "--cached", "--name-only"):
        print("Nothing new since the last publish.")
        return False
    msg = f"OPS: publish run {name} (day {info['day']}, tick {info['tick']})"
    git("commit", "-q", "-m", msg, "--", rel, "ops/published/index.json")
    print(f"Committed: {msg}")
    if push:
        r = subprocess.run(["git", "push", "-q"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode:
            print("Push was refused, fetching the latest main and trying once more...")
            git("pull", "--rebase", "-q")
            git("push", "-q")
        print("Pushed. GitHub Pages updates in about a minute.")
    return True


def publish_once(name, push, use_git):
    if use_git:
        check_git()
        if push:
            git("pull", "--ff-only", "-q", check=False)
    info, n, size = copy_run(name)
    print(f"Copied runs/{name}/ -> ops/published/{name}/  ({n} files, {size / 1024:.0f} KB, day {info['day']}, tick {info['tick']})")
    if use_git:
        commit_and_push(name, info, push)
    print(f"Watch him at: {site_url(name)}")


def main(argv=None):
    p = argparse.ArgumentParser(description="Publish a run of Mortimer to the public site.")
    p.add_argument("run", nargs="?", default="first", help="run name, the folder under runs/ (default: first)")
    p.add_argument("--no-push", action="store_true", help="commit but do not push")
    p.add_argument("--check", action="store_true", help="copy and scan only; no commit, no push")
    p.add_argument("--watch", type=float, metavar="MINUTES", help=f"publish again every MINUTES (at least {MIN_WATCH})")
    a = p.parse_args(argv)
    if not NAME_OK.match(a.run):
        print("Run names use letters, digits, - _ and . only.")
        return 2
    try:
        if not a.watch:
            publish_once(a.run, not a.no_push, not a.check)
            return 0
        every = max(MIN_WATCH, a.watch)
        print(f"Publishing runs/{a.run}/ every {every:g} minutes. Ctrl+C stops.")
        while True:
            try:
                publish_once(a.run, not a.no_push, not a.check)
            except Stop as e:
                print(f"Skipped this round: {e}")
            time.sleep(every * 60)
    except Stop as e:
        print(e)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
