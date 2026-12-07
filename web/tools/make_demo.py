"""Rebuilds the demo run the hosted viewer plays when no ?run= is given.

Runs the real engine with the rule brain (no model needed) into web/demo/, with one creator
letter halfway, so the page has something to show before a model run is published.

Run from the repo root:  py web/tools/make_demo.py
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "web")
TMP = os.path.join(ROOT, "runs")
MOLE = [sys.executable, os.path.join(ROOT, "engine", "mole.py"), "--runs-dir", TMP, "--run", "viewer-demo", "--seed", "7"]


def run(*args):
    subprocess.run(MOLE + list(args), check=True, stdout=subprocess.DEVNULL)


run("--brain", "heuristic", "--ticks", "120", "--fresh")
run("--message", "Have you ever seen a train?")
run("--brain", "heuristic", "--ticks", "120")
dst = os.path.join(OUT, "demo")
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(os.path.join(TMP, "viewer-demo"), dst)
n = sum(1 for _ in open(os.path.join(dst, "ledger.jsonl"), encoding="utf-8"))
print(f"Wrote {dst} ({n} ticks)")
