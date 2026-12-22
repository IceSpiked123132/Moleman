"""Removes chosen works (by project id) from a data checkout, keeping a backup copy first.

Used once to clear what the backup brain made while the Claude credit was out (projects 63-70 except the mixed ones).
It touches projects/<id>*, and the entries with that id in state.json "projects" and "finished_work". The ledger is
history and is left alone. Dry run unless --do is given.
Run: py ops/wipe_works.py <data_dir> <backup_dir> 63 64 65 66 67 68 69 70 [--do]
"""
import json
import os
import shutil
import sys


def wipe(data, backup, ids, do=False):
    ids = {int(i) for i in ids}
    acts = []
    pdir = os.path.join(data, "projects")
    for name in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
        if name[:3].isdigit() and int(name[:3]) in ids:
            acts.append(("file", name))
    st_path = os.path.join(data, "state.json")
    with open(st_path, encoding="utf8") as f:
        st = json.load(f)
    for key in ("projects", "finished_work"):
        for p in st.get(key, []):
            if p.get("id") in ids:
                acts.append((key, f'{p["id"]} {p.get("title")}'))
    if not do:
        return acts
    os.makedirs(os.path.join(backup, "projects"), exist_ok=True)
    shutil.copy(st_path, os.path.join(backup, "state.json"))
    for kind, name in acts:
        if kind == "file":
            shutil.move(os.path.join(pdir, name), os.path.join(backup, "projects", name))
    for key in ("projects", "finished_work"):
        st[key] = [p for p in st.get(key, []) if p.get("id") not in ids]
    with open(st_path, "w", encoding="utf8") as f:
        json.dump(st, f, ensure_ascii=False)
    return acts


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--do"]
    for a in wipe(args[0], args[1], args[2:], "--do" in sys.argv):
        print(*a)
