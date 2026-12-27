# Mortimer on X

Up to four times a day (from 09:00, 13:00, 17:00 and 21:00 Dutch time) `ops/tweets.py` posts his best thought of the last
24 hours. The words are his, straight from the diary: one or more whole sentences, never edited, no extra model call. If
nothing is good enough he keeps quiet.

See what he would have posted, without sending anything:

```
py ops/live.py load
py ops/tweets.py sample runs/live --days 7
```

## Rules
- He only posts. No replies, mentions, likes, follows, links or hashtags. X wants written approval for AI replies.
- Never posted: anything within 48 ticks of a letter (240 after a sealed one), anything that mentions letters or the
  Benefactor, visitors' names or words, thoughts from the backup brain, names that are not the town's own, grim subjects.
  Limit: the words of a sealed letter are never saved, so they cannot be compared. The 240 ticks and the word list cover that.
- What he posted is kept in `tweets.json` with his run, so he does not repeat himself. It is written down before sending and
  never retried: a doubtful answer costs one post, never a double one.

## Cost (X's own price page, checked 2026-12-22)
A post costs $0.015, one with a link $0.20. Four a day is about $1.80 a month. https://docs.x.com/x-api/getting-started/pricing

## Set up once (Jonathan)
1. Make the account for Mortimer on X. X asks bots to say so: put something like "An AI mole. Automated account, run by
   @(the Benefactor's account)" and the site's address in the bio.
2. Have a second account for the Benefactor, not a personal one. On Mortimer's account: Settings > Your account > Automation >
   Managing account, and enter it. X's developer guidelines ask for this label, and it probably shows that account to everyone.
3. Signed in as **Mortimer**, open https://console.x.com and create an app. The keys belong to the account that makes the app.
   Set the app's permissions to **Read and write** before making the access token (a token made earlier stays read-only).
4. Buy a little credit there and set a monthly spending limit. Leave auto-recharge off.
5. In the Moleman repo: Settings > Secrets and variables > Actions > Secrets. Add `X_API_KEY`, `X_API_SECRET`,
   `X_ACCESS_TOKEN` and `X_ACCESS_SECRET`. Never paste them in a chat or a file.
6. When ready, on the Variables tab: add `X_POSTING` = `on`. Anything else, or removing it, switches him off.

If a post fails, the run's page in the Actions tab shows a warning with the reason. He himself carries on.
