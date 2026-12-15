# Running Mortimer 24/7 on an online model (Ops recommendation)

Ops, 7 Dec 2026. Status: **decided by Jonathan on 11 Dec 2026**: GitHub Actions, Claude Haiku 5.5, 12 ticks an hour as 4 ticks every 20 minutes with `--steps 2` (since 11 Dec evening). Built in `.github/workflows/mortimer.yml` and `ops/live.py`; setup in `ops/README.md`. Prices are rough, read on 7 Dec 2026, and change often. Fake money only: the only real money here is the hosting and model bill.

## Short answer

1. **Model:** Claude Haiku 5.5 or Gemini 2.5 Flash-Lite. Either costs **about 1.50 to 3 dollars a month** at one tick every 10 minutes. Let Brain pick the one whose diary is funnier on the same seed.
2. **Where:** a **scheduled GitHub Actions workflow** in the repo. It costs **nothing**, needs no machine at home, and publishes each run straight to the site. Second choice: a small Hetzner cloud server at **about 7 to 8 euros a month** with VAT. A Raspberry Pi works too but now costs **about 100 to 130 euros up front** because of the 2026 memory price rises.
3. **Total:** about **2 to 3 dollars a month** with GitHub Actions, about **10 euros a month** with a server. Both are under the scope's 15 euro ceiling.

## How much he uses (measured)

One tick sends one prompt: about 2,500 characters of system prompt plus about 3,600 of situation (measured on a rule-brain run with `brain/` as it is today), so **about 1,600 input tokens**. A reply is a thought and a choice, about 150 to 250 tokens, plus some thinking on newer models. Brain's copy check retries some ticks, so count **1.3 calls a tick**.

| Pace | Ticks a day | Calls a month | Input tokens a month | Output tokens a month |
|---|---|---|---|---|
| 1 tick every 10 min (scope) | 144 | about 5,600 | about 9 M | about 1 to 3 M |

At this pace a game day (24 ticks) lasts 4 real hours, which matches the scope's "a few real hours".

## Model cost at that pace

| Model | Price per million tokens (in / out) | Per month | Notes |
|---|---|---|---|
| Gemini 2.5 Flash-Lite | 0.10 / 0.40 dollars | **about 1.50 dollars** (may fit the free tier) | Cheapest. Free tier exists but is rate limited; check limits in Google AI Studio |
| Claude Haiku 5.5 | 0.10 / 0.50 dollars | **about 2 to 3 dollars** | Thinks by default; see change request 1 |
| Gemini 3.1 Flash-Lite | 0.25 / 1.50 dollars | about 4 to 6 dollars | Newer Flash-Lite |
| Claude Sonnet 5.5 | 2 / 10 dollars | about 30 to 45 dollars | Too dear for 24/7; fine for a one-day showcase |
| Gemini 3.5 Flash | 1.50 / 9 dollars | about 25 to 40 dollars | Watch out: see change request 2 |

Sources: [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), Anthropic model pricing (Claude API reference, cached 3 Nov 2026).

Safety rails that already exist: `--max-calls` (hard cap per run), stop after 5 failures in a row, and the rule brain covers any failed tick. Add one more outside the code: **a monthly spend limit of 5 dollars** in the Anthropic Console or a Google Cloud budget alert. Then a bug can never cost more than that.

## Where it runs

| Option | Cost | Upkeep | Good | Bad |
|---|---|---|---|---|
| **GitHub Actions on a schedule** (recommended) | Free on a public repo. A private repo gets 2,000 free minutes a month, and an hourly run uses about 720 | None. The API key lives in the repo's Secrets | No machine to keep on. Publishing is built in. Every run has a log | Schedules can start 5 to 30 minutes late when GitHub is busy. Each run is a short burst, so the page gets a few ticks at a time. Not in the scope's list yet (Planner) |
| Hetzner cloud server (CX23 or CAX11, 2 CPU, 4 GB) | 5.99 to 6.49 euros a month before VAT ([Hetzner](https://www.hetzner.com/cloud/cost-optimized)) | Linux updates, a service that restarts him, a watchdog | Truly continuous, one tick every 10 minutes exactly | Some Linux to learn. Hetzner marks these plans as often sold out, so pick the one in stock |
| Raspberry Pi 5 at home | About 80 to 100 dollars for a 2 or 4 GB board after the 2026 rises ([Raspberry Pi](https://raspberrypi.com/news/more-memory-driven-price-rises)), plus power supply, case and card, then about 1 euro of power a month | Same as a server, plus your home internet and power | Yours, no monthly fee | Highest up-front cost now. Stops when the power or Wi-Fi does |

None of these runs a local model well, so all three use an online model. The laptop stays free.

**Why GitHub Actions first:** you already have the repo, Pages and git. A workflow runs `py engine/mole.py` for a few ticks every hour, then publishes, using the same `ops/publish.py` idea. There is nothing to buy, install or keep switched on, and if you go private later the free minutes still cover it.

## What Ops built (11 Dec 2026)

1. `.github/workflows/mortimer.yml`: every ~16 minutes, 6 ticks per run with `--steps 3`, `--max-calls 10`, a 20 minute timeout (the watchdog), so at most 900 calls a day (about 25 cents a day at Haiku prices, even if every call is used; normally about 7 to 9 calls an hour).
2. State between runs kept on a separate `mortimer-data` branch with no history, so the main branch does not grow by a commit every hour.
3. The workflow deploys the site itself (Pages source: GitHub Actions) with the live run at `ops/published/live/`. The viewer already opens the latest run from `ops/published/index.json`, so no Viewer change was needed.
4. A health line: if no new tick lands for 3 hours, the workflow fails and GitHub emails you.

Cadence: 6 ticks every ~16 minutes (since 15 Dec). To go to every 10 minutes later, change the cron line to `*/10 * * * *` and the ticks to 2; GitHub may skip some of those runs when it is busy, so check a day of runs before relying on it.

## Change requests (not done here)

1. **Brain**, `brain/providers.py`: Claude Haiku 5.5 thinks by default, and its thinking counts toward `max_tokens` (600 today), so replies could be cut off. Set a low effort (`"output_config": {"effort": "low"}`) and raise `max_tokens` to about 2,000, then test 48 ticks.
2. **Brain**, `brain/providers.py`: the Gemini default is `gemini-flash-latest`, an alias that moves to Google's newest Flash. Today that can mean 1.50 / 9 dollars per million instead of 0.10 / 0.40. Pin a Flash-Lite model for 24/7 runs.
3. **Planner**, scope: add "GitHub Actions on a schedule" to the 24/7 options and the cost table, if Jonathan picks it.
