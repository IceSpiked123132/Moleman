# Mortimer's post box (Ops)

A small Cloudflare Worker with a D1 database. Visitors send a letter from the site; the 20-minute run collects the
letters, the postmaster grades them, and the approved ones wait in Mortimer's post box file until he chooses to read them.
Design: the "Visitor letters to Mortimer: design" doc. Everything ships **off**.

## What it does and does not keep

| What | Kept | How long |
| --- | --- | --- |
| Username and letter text | D1 database | No letter stays longer than 7 days. One that was read is deleted a day later. |
| Salted hash of the sender's IP address (not the address) | D1 database | Deleted after the day it was made, by the daily clean-up |
| Proof-of-work challenges already used | D1 database | 1 day |
| IP addresses | Not stored by us. Cloudflare sees them while it delivers the request | Cloudflare's own policy |

The salt of the hash changes every day, so yesterday's hashes cannot be matched to today's.

## Limits (constants in `wrangler.toml`)

200 characters, 5 letters per sender per day, 120 accepted per day, 300 waiting, 7 days. Usernames: 3 to 16 characters
from letters, digits, space, `_ - .`; names like Mortimer, Benefactor, creator, patron, seal, wax, admin and the traders are
refused. Links, email addresses, phone numbers and a short word list are refused. The postmaster (Brain) is the real filter.
If more than half of the last 20 graded letters are rejected the post box closes itself until the next day.

## One-time setup (about 15 minutes)

1. Open dash.cloudflare.com and sign up with email (free, no card).
2. Click Workers & Pages in the left menu. If it asks for a workers.dev name, type `mortimer-post` (any free name works).
3. Click the profile icon, My Profile, API Tokens, Create Token. Use the template "Edit Cloudflare Workers", click Continue
   to summary, then Create Token. Copy the token now; it is shown once. If a later deploy says it has no permission for D1,
   edit the token and add "D1: Edit" under Account permissions.
4. On the Workers & Pages overview copy the Account ID from the right-hand side.
5. In VS Code's built-in terminal run `py -c "import secrets; print(secrets.token_urlsafe(32))"` and copy the output.
6. On github.com open the repo, Settings, Secrets and variables, Actions, New repository secret. Add three:
   `CLOUDFLARE_API_TOKEN` (step 3), `CLOUDFLARE_ACCOUNT_ID` (step 4), `LETTERS_TOKEN` (step 5).
7. On the Actions tab choose "Deploy post box" and click Run workflow. It creates the database (Western Europe hint),
   the tables and the Worker. The run's summary shows the Worker's address, like `https://mortimer-post.<you>.workers.dev`.
8. Settings, Secrets and variables, Actions, Variables, New repository variable: `LETTERS_URL` = that address.
9. Test while still closed: leave `LETTERS` unset and open the site with `?letters=1` (the form shows to you only).
   Send two letters, then run `py ops/postbox.py stats` with `LETTERS_URL` and `LETTERS_TOKEN` set in that terminal.
10. Go live: add the variable `LETTERS` = `on`. The next run opens the post office.

## The visit counter (private analytics)

Each page load sends one request to the Worker's `/hit`; it adds 1 to a tally (day, page, referrer host, `?s=` tag, country,
device class). Nothing else is kept: no IP, no user agent, no identifier, nothing stored in the visitor's browser, bots and
Do Not Track / Global Privacy Control skipped. Tallies are deleted after 90 days. Small print: `web/legal.html#counter`.
It uses the same URL as the post box, so it counts while `LETTERS` is `on`.

**See it:** open `<LETTERS_URL>/stats` (a bookmark works), type your `LETTERS_TOKEN`, pick 7/30/90 days.
The page is `stats.js` (look, sums and charts in one file, no outside scripts); its pictures and fonts are packed into
`stats_art.js` by `py postbox/tools/make_stats_art.py`, run again after the street, his moves or the fonts change. The rabbits
in the street are today's visitors. Days before 22 Dec 2026 have page loads only, so they are drawn in grey-brown.
**Tag your own links** so empty referrers (TikTok and Shorts often send none) are still told apart:
`https://mortimerthemole.com/?s=tiktok-bio`, `?s=short1`, `?s=x`. Links from TikTok, Instagram, YouTube, X, Facebook and Reddit are each shown under their own name (t.co, l.instagram.com, youtu.be and so on are folded in), and their in-app browsers are recognised when no referrer is sent.
**Not counted by design:** returning visitors, or anyone across two days. Visitors are counted per day only (a scrambled code, deleted when the day ends). Anyone can send fake hits, so treat small numbers as rough.
A merge that touches `postbox/` deploys by itself (Actions > Deploy post box).

## Off switches

1. **Normal:** set the repo variable `LETTERS` to `off`. The next run stops collecting and the next site build closes the form.
2. **Instant:** Cloudflare dashboard, Workers & Pages, mortimer-post, Settings, Variables: `OPEN` = `false`. New letters are refused at once.
3. **Emergency:** delete the Worker (or turn off its workers.dev route).
4. **Automatic:** closes until tomorrow at the daily cap, or when most graded letters were rejected.

## Reviewing held letters, removal on request

At your own computer, in VS Code's terminal, with `LETTERS_URL` and `LETTERS_TOKEN` set:

    py ops/postbox.py review                   # list letters the postmaster held
    py ops/postbox.py review approve CODE      # let him have it (optionally a tag: kind curious silly question other)
    py ops/postbox.py review reject CODE
    py ops/postbox.py review redact CODE       # wipe the text of a letter (removal request to hello@mortimerthemole.com)

A letter he already read is also in his public diary. To remove it from there on request: GitHub, Actions, Mortimer,
Run workflow, put the letter's 6-character code in "remove_letter". That run wipes the text and username from his ledger,
state and diary before it saves, and asks the post box to wipe its own copy. The code is in the ledger line (`post_visit`)
and in the visitor's own browser. His own thoughts that quote the letter are not changed, and copies others made of the
public page cannot be recalled.

## API (the contract the other roles build to)

- `GET /pow` then `POST /letter` `{user, text, pow:{algorithm, challenge, number, salt, signature}, hp}`, CORS only for the
  origins in `ALLOWED_ORIGINS`. Answers `{ok, reason, say, code?}`; `reason` is `ok`, `closed`, `busy`, `rate`, `content`, `pow`, `origin` or `error`.
- Runner (Bearer `LETTERS_TOKEN`): `GET /runner/new`, `/runner/approved`, `/runner/held`, `/runner/stats`;
  `POST /runner/grade` `{results:[{code,verdict,tag}]}`, `/runner/read` `{codes}`, `/runner/redact` `{code}`.
- `postbox/client/pow.js` is the browser side of the proof of work, for the Viewer to copy.

## Tests

    node --test postbox/test/*.test.mjs        # Worker and helpers, with a stand-in for D1 (Node 22)
    py -m unittest discover -s ops -t .        # the runner side

## Troubleshooting

- "Deploy post box" says the secrets are not set: add all three (step 6).
- The form says the post office is closed: `LETTERS` is not `on`, `LETTERS_URL` is not set, or the Worker's `OPEN` is `false`.
- No letters reach him: check `py ops/postbox.py stats`. Letters stay "new" until the postmaster (Brain) grades them, and
  nothing is approved while it fails or the $1.50 monthly cap is used (then they wait for your review).

## Private letters from the Benefactor (the desk)

Open `<your Worker address>/desk` (the same address as `LETTERS_URL`, add `/desk`). Type the token (the same value as the
`LETTERS_TOKEN` secret; your browser's password manager can remember it), write up to 400 characters, optionally pick a
parcel, press **Seal and send**. Nothing goes through GitHub, so it is not in any Actions log. The next 20-minute run
fetches it, Mortimer reads it once, and it is deleted from the post box. The words are never written to `state.json`, the
ledger, the diary or the data branch; the site only shows "A sealed letter, for his eyes only." His own reaction (a
thought, a note) is public, and the observation asks him to keep the words to himself. Unread letters expire after 7 days.
After merging, run **Deploy post box** once so the new table and page exist.
