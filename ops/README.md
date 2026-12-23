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

Every published run (by hand or live) has a short `ledger.jsonl` with only his last 3 game days, so a first visit stays small, plus `ledger-all.jsonl` (every line) and `totals.json` (running totals over his whole life: `ticks`, `first_tick`, `first_ts`, `ledger_from_tick`, `ledger_from_day`, `digs` per layer `"1"`..`"3"`, `finds` per good, `events` and `kinds` counts, `trades` {sold, bought, coins_in, coins_out}, `milestones`, `letters`, `refused`). Projects stay complete in `projects/<id>.json`.

`ops/published/index.json` lists every published run, newest first, with its day, tick and coins, and `latest` names the newest. The Viewer can use it later to open the newest run by default.

## Running him 24/7 (GitHub Actions)

Decided by Jonathan on 11 Dec 2026: GitHub Actions, Claude Haiku 5.5. Since 11 Dec evening: since 15 Dec: about 22 ticks an hour, 6 ticks every ~16 minutes, one model call planning up to 3 ticks (`--steps 3`), so about 7 to 9 calls an hour (the page spreads each burst out evenly).

`.github/workflows/mortimer.yml` runs every ~16 minutes. GitHub's own schedule turned out to be unreliable (on 11 Dec it did not fire once in two hours), so **each run starts the next one**: a small second job waits about 14 minutes and then starts the workflow again. An hourly cron at :41 is only a backup that restarts him if that chain ever breaks; a run whose last save is under 12 minutes old stands down, so there is never more than one chain. Each run:

1. loads his run from the `mortimer-data` branch (`ops/live.py load`),
2. lets him take 4 ticks with Claude Haiku 5.5, one call planning 2 ticks, at most 8 model calls (`ops/live.py run`),
3. saves the run back to `mortimer-data` as one commit that replaces the last, so nothing piles up (`ops/live.py save`),
4. rebuilds the site from main plus his run and deploys it (`ops/live.py site`). The plain site link opens his live run,
5. checks his health (`ops/live.py health`): if he took no tick, or the model missed half his ticks, the run fails and an issue called **Mortimer needs a look** is opened and assigned to you, so GitHub emails you.

A merge to main only rebuilds the site. A run is stopped after 20 minutes (the watchdog). Main never gets a commit from the workflow.

### Setup (Jonathan, once, in the browser, before merging)

1. **Key:** in the [Anthropic Console](https://console.anthropic.com), create a new API key just for this (call it `mortimer-github`). Under **Limits**, set a monthly spend limit of 5 dollars.
2. **Secret:** on GitHub open the repo, **Settings → Secrets and variables → Actions → New repository secret**. Name `ANTHROPIC_API_KEY`, paste the key, **Add secret**. Nobody can read it back, and it never shows in logs.
3. **Pages:** **Settings → Pages → Build and deployment → Source: GitHub Actions**. The site stays up; from now on the workflow publishes it.
4. Merge the pull request. The site is rebuilt within a couple of minutes.
5. **Start him:** **Actions** tab → **Mortimer** (left) → **Run workflow** → **Run workflow**. A minute later he is live at the site link, and from then on every ~16 minutes.

### Day to day

- **Write him a letter:** Actions → Mortimer → Run workflow, type it in the letter box (200 characters). He reads it on his next tick. The log of a public repo is public, so the letter is too (it would be on the site once he reads it anyway).
- **Pause him:** Actions → Mortimer → **⋯** (top right) → **Disable workflow**. **Enable workflow** brings him back where he was.
- **See how he is doing:** each run in the Actions tab shows his day, coins and last thoughts on its summary page.
- **Start over:** delete the `mortimer-data` branch (Code → branches). The next run starts a fresh life.
- If the site stops moving, open Actions → Mortimer and click **Run workflow** once: that restarts the chain. (GitHub also turns off the backup schedule in a public repo after 60 days with no activity.)
- The waiting job uses runner minutes while it waits. That is free on a public repo. On a private repo it would use up the 2,000 free minutes in a couple of days, so switch to plain cron before going private.

Costs and the reasoning: `RUNNING_247.md` (about 2 to 3 dollars a month for the model, nothing for GitHub on a public repo).

## Test

```
py -m unittest discover -s ops -t .
```

The tests build a throwaway repo in a temp folder; they never touch your clone or GitHub.

## Files

- `publish.py`: the publish command.
- `test_ops.py`: its checks.
- `live.py`: the scheduled run (load, run, save, site, health), called by `.github/workflows/mortimer.yml`.
- `test_live.py`: its checks (two hourly bursts on the rule brain against a throwaway repo).
- `tweets.py`: his posts on X, off unless `X_POSTING` is `on` (setup and rules: `TWEETS.md`). `test_tweets.py`: its checks.
- `RUNNING_247.md`: 24/7 hosting and model recommendation.
- `published/`: runs you have published (made by `publish.py`, never edited by hand).
- Repo root `.nojekyll` (Viewer CR 2): GitHub Pages serves files as they are, without Jekyll.

## Change requests (not done here)

None open. (Viewer's default to the latest published run is done in PR 20, Brain's model fixes in PR 19.)

## Visitor letters (post box)

Visitors can send letters through a Cloudflare Worker in `postbox/` (setup and off switches: `postbox/README.md`).
`ops/postbox.py` is the runner's side: each run it collects new letters, has Brain's postmaster grade them (at most about
hourly), and writes the approved ones to `runs/live/postbox.jsonl` for the engine; afterwards it tells the Worker which
letters he read (ledger `post_visit`) and deletes the file again. `ops/live.py save` also deletes it, so unread letters never
reach the public `mortimer-data` branch. Off unless the repo variable `LETTERS` is `on` and `LETTERS_URL` plus the secret
`LETTERS_TOKEN` are set. `ops/live.py site` writes `web/letters.json` (`{"open", "url"}`) from those variables.
A broken post box never stops Mortimer: every call has a 10-second timeout and failures are only printed.

Removal on request: Actions, Mortimer, Run workflow, "remove_letter" = the letter's 6-character code (`ops/live.py redact`).
The site publishes only `web/`, `index.html`, `.nojekyll`, `ops/published/` and the picture and style files under `design/`
(`live.publishable`); docs, reviews, code and notes stay in the repo.
Postmaster check: Actions, "Postmaster check", Run workflow. It grades the 62 hostile letters with the real model (about 1 cent)
and lists every letter whose verdict misses what `brain/hostile_letters.json` expects.
