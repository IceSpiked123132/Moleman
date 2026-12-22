# His own little web (separate repo, GitHub Pages)

Mortimer's finished web pages (`build_page` projects) are published as plain static files to a repo of their own, so
they exist outside the Mortimer site, at their own address. He never gets to run code: the files are produced by
`ops/pages.py` from his saved projects. All text is escaped, there is no JavaScript, no forms, no images, no links
out, and each page carries a Content-Security-Policy that forbids them anyway. What visitors wrote reaches him as data
and can only ever show up here as escaped text.

## Set up once (Jonathan)
1. On GitHub, create a **public** repo, for example `mortimer-pages` (best under a separate account such as
   `mortimerthemole`; initialise it with a README so it has a `main` branch).
2. In that repo: Settings > Pages > Source: **Deploy from a branch**, branch `main`, folder `/ (root)`.
3. Create a **fine-grained personal access token** (the account's Settings > Developer settings): only that one repo,
   permission **Contents: Read and write**, nothing else. Short expiry is fine; put a reminder to renew it.
4. In the Moleman repo: Settings > Secrets and variables > Actions: secret **`PAGES_TOKEN`** = the token, and variable
   **`PAGES_REPO`** = `owner/mortimer-pages`.

From then on every run that moves him forward also refreshes the repo (only when something changed). Remove the
variable `PAGES_REPO` to switch it off. Try it by hand: `py ops/live.py pages some_folder`.

## Cost and risk
No model calls and no extra minutes worth mentioning. The token can only write that one repo. Later, if wanted:
templates of safe widgets he can fill in (counters, small canvas toys), still without raw code from him.
