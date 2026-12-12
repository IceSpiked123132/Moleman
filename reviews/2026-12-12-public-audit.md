# Review: public repo audit (privacy and safety), 12 Dec 2026

Role: Review. Scope: every file on every branch and all 160 commits in history (main, mortimer-data,
all claude/* branches), PR bodies and comments, images, the workflow, and repo settings that the API shows.

## Verdict

Safe to promote. No API key or other secret was ever committed, no local paths or home folders,
no location. Strangers cannot run the workflow, spend money or write to the repo. Visitor messages
are off: the site is static and the only way in is a letter through Run workflow, which needs write access.

## Findings by severity

### High
None.

### Medium
1. **Owner's email in commit metadata.** 58 commits (merges and edits made on github.com) carry the
   owner's personal email as author. Anyone can see it by adding `.patch` to a commit URL. The files
   themselves contain no email. Fix forward in GitHub account settings (Emails: keep private, block
   pushes that expose it). Removing it from old commits needs a history rewrite (changes every commit id);
   only with the owner's OK.
2. **Secret scanning and push protection are off.** Free on public repos. Turn on so a key pasted by
   accident is blocked before it lands.
3. **No protection on main.** Nobody else has write access today, so this is a guard against mistakes:
   a ruleset that blocks force pushes and deletion of main. Do not add one to mortimer-data: the
   workflow force-replaces that branch every run.

### Low
4. **Workflow permissions are workflow-wide.** Both jobs get contents, pages, issues and actions write.
   The `next` job only needs `actions: write`. See CR-A.
5. **`.gitignore` has no key-file patterns** (`.env`, `*.key`). See CR-B.
6. **Actions settings** to check in the browser: default workflow permissions read-only, fork PR
   workflows need approval for all outside contributors. The workflow has no `pull_request`,
   `pull_request_target`, `issues` or `issue_comment` trigger, so fork PRs and comments run nothing today.
7. **First name** appears in about 25 files as "(first name, 12 Dec)" design notes, and in PR bodies.
   First name only, no surname. Fine to keep; not shown on the site.
8. **Action versions are pinned by tag**, not commit SHA (official `actions/*` only). Acceptable.
9. **20 old claude/* branches** are public. Harmless; delete for tidiness if wanted.
10. Issues are open to anyone. No workflow reacts to them; spam is the worst case.
    Interaction limits can be switched on for launch week.

### Checked and fine
- Secrets: regex scan of all history for Anthropic, Google, GitHub, AWS keys and private-key blocks;
  only test placeholders (`"sk-ant-" + "a" * 30`) and the scanner's own pattern.
- Paths and personal data: no `C:\Users`, home folders, clone folder name, phone, address or location
  in any commit. 71 image blobs: no EXIF, GPS or text metadata.
- mortimer-data: diary, ledger, projects, state only. No names or keys.
- Workflow: secret only reaches the run step, inputs go through `env` (no script injection),
  provider never prints the key, forks get no secrets.
- Viewer: no `innerHTML` anywhere (enforced by `web/test_web.py`), so model text cannot inject HTML.
- `claude.ai` links in commits and PR bodies point to a private project; they need the owner's login.

## Change requests (Review edits nothing outside reviews/)

**CR-A (Ops, `.github/workflows/mortimer.yml`): least privilege per job.**
Why: a bug or compromised step in `next` should not be able to push code or deploy Pages.
What: replace the top-level `permissions:` block with `permissions: {}` and put
`contents: write, pages: write, id-token: write, issues: write, actions: write` on job `live`
(it reads the data branch, deploys, opens issues) and only `actions: write` on job `next`.
Run actionlint and `py -m unittest discover -s ops -t .` after.

**CR-B (Ops, `.gitignore`): keep keys out by default.**
Add: `.env`, `.env.*`, `*.key`, `*.pem`, `secrets*.txt`.
