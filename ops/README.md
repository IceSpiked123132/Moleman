# Ops (ops/)

Owner: Ops. Reads `CONTRACTS.md` v1. Gets Mortimer's runs onto the public site, and later keeps him running 24/7.

## Publish a run (one command)

In VS Code, open the Moleman folder, then **Terminal → New Terminal**, and type:

```
py ops/publish.py first
```

`first` is the run name, the folder under `runs/`. It:

1. checks you are on `main` and pulls the latest,
2. copies `runs/first/` (ledger, state, diary and projects) to `ops/published/first/`, after scanning every file for anything that looks like an API key,
3. commits only that folder and pushes it,
4. prints the link, for example `https://icespiked123132.github.io/Moleman/web/?src=../ops/published/first/`. GitHub Pages updates about a minute later.

`runs/` itself stays private. Unread letters in `inbox.txt` are never published. Letters he has already read are in the ledger, so they are public.

The first time you push, Git may open a GitHub sign-in window. Sign in once and it remembers.

Other ways to run it:

| Command | What it does |
|---|---|
| `py ops/publish.py first --check` | Copy and scan only, no commit. Then `py web/serve.py` and open `http://localhost:8000/web/?src=../ops/published/first/` to see it before it goes public |
| `py ops/publish.py first --no-push` | Commit but do not push |
| `py ops/publish.py first --watch 15` | Publish again every 15 minutes (at least 10) while he runs in another terminal. Ctrl+C stops. For an evening, not for 24/7: every publish is a commit |

If something is wrong it says so in one line and publishes nothing (not on `main`, no such run, something like a key in a file, run over 50 MB).

`ops/published/index.json` lists every published run, newest first, with its day, tick and coins, and `latest` names the newest. The Viewer can use it later to open the newest run by default.

## Running him 24/7

See `RUNNING_247.md`: a recommendation (GitHub Actions on a schedule with Claude Haiku 5.5 or Gemini 2.5 Flash-Lite, about 2 to 3 dollars a month), the measured call volume and costs, and what Ops builds next.

## Test

```
py -m unittest discover -s ops -t .
```

The tests build a throwaway repo in a temp folder; they never touch your clone or GitHub.

## Files

- `publish.py`: the publish command.
- `test_ops.py`: its checks.
- `RUNNING_247.md`: 24/7 hosting and model recommendation.
- `published/`: runs you have published (made by `publish.py`, never edited by hand).
- Repo root `.nojekyll` (Viewer CR 2): GitHub Pages serves files as they are, without Jekyll.

## Change requests (not done here)

1. **Viewer**, `web/js/data.js`: when there is no `?src` or `?run`, open `ops/published/index.json` → `latest` if it exists, else `web/demo/`. Then the plain site link always shows the newest published run.
2. **Brain** and **Planner**: see `RUNNING_247.md`.
