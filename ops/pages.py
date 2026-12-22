"""His own little web: renders Mortimer's finished web pages (build_page projects) to plain static files.

Output (all of it static, no JavaScript, nothing loaded from anywhere else):
    <dest>/index.html            the front door: a list of his sites
    <dest>/<site>/index.html     the newest page of a site
    <dest>/<site>/page-N.html    each finished page; the one in progress is marked UNDER CONSTRUCTION
It is meant to be pushed to a separate public repo with GitHub Pages (see ops/PAGES.md).

Safety: what he writes is data. Every piece of text goes through html.escape, links are never made, there is no
script, no form, no image, no iframe, and a Content-Security-Policy meta tag forbids all of them anyway.
Run: py ops/live.py pages <dest>
"""
import hashlib
import html
import json
import os
import re
import shutil

STYLES = {"plain", "blink", "rainbow", "border"}
BG = ["#f4ecd6", "#c2dc72", "#8fe0d4", "#ffe48f", "#e6b876"]
MAX_BLOCKS = 200
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"

CSS = """body{margin:0;font:17px/1.5 'Times New Roman',serif;color:#1b1423;background:#1b1423}
.page{max-width:44rem;margin:0 auto;padding:1rem 1.2rem 2rem;min-height:100vh;box-sizing:border-box}
h1{font:28px 'Courier New',monospace;text-align:center;color:#8c2f4a;text-shadow:2px 2px 0 #e0b038;margin:.4rem 0 1rem}
h2{font:22px 'Courier New',monospace;color:#1f5a86;margin:1rem 0 .3rem}
nav{text-align:center;margin:.5rem 0 1rem}nav a,nav span{display:inline-block;margin:.1rem .3rem;padding:.1rem .6rem;border:2px solid #1b1423;background:#fff8;color:#1b1423;text-decoration:none}
nav .here{background:#1b1423;color:#f4ecd6}
blockquote{margin:.8rem 1rem;padding-left:.7rem;border-left:4px solid #8c2f4a;font-style:italic}
.marquee{overflow:hidden;white-space:nowrap;background:#1b1423;color:#ffe48f;font-family:'Courier New',monospace;padding:.3rem 0;margin:.8rem 0}
.marquee span{display:inline-block;padding-left:100%;animation:m 9s linear infinite}@keyframes m{to{transform:translateX(-100%)}}
.blink{animation:b 1s steps(2) infinite}@keyframes b{50%{opacity:.25}}
.rainbow{background:linear-gradient(90deg,#d9533b,#e0b038,#4a9a4a,#3a8fd6,#8c2f4a);-webkit-background-clip:text;background-clip:text;color:transparent}
.border{border:3px double #8c2f4a;padding:.4rem}
.uc{text-align:center;font:16px 'Courier New',monospace;background:repeating-linear-gradient(45deg,#e0b038 0 10px,#1b1423 10px 20px);color:#f4ecd6;padding:.3rem;text-shadow:1px 1px 0 #1b1423}
footer{text-align:center;font-size:14px;color:#555;margin-top:2rem}
.card{background:#fff8;border:3px solid #1b1423;padding:.5rem 1rem;margin:.8rem 0}
@media (prefers-reduced-motion:reduce){.blink,.marquee span{animation:none}.marquee span{padding-left:.5rem}}"""


def esc(t, n=400):
    return html.escape(str(t if t is not None else "")[:n], quote=True)


def slug(title, pid):
    s = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower().replace(".html", "")).strip("-")[:40]
    return f"{int(pid):03d}-{s or 'site'}"


def _bg(seed):
    return BG[int(hashlib.sha1(seed.encode()).hexdigest(), 16) % len(BG)]


def block_html(b):
    if not isinstance(b, dict):
        return ""
    text = esc(b.get("text"))
    style = b.get("style") if b.get("style") in STYLES else "plain"
    cls = "" if style == "plain" else f" {style}"
    kind = b.get("type")
    if kind == "heading":
        return f'<h2 class="{cls.strip()}">{text}</h2>'
    if kind == "list":
        items = "".join(f"<li>{esc(i.strip())}</li>" for i in str(b.get("text") or "")[:400].split(" | ") if i.strip())
        return f'<ul class="{cls.strip()}">{items}</ul>'
    if kind == "quote":
        return f'<blockquote class="{cls.strip()}">{text}</blockquote>'
    if kind == "marquee":
        return f'<div class="marquee{cls}"><span>{text}</span></div>'
    return f'<p class="{cls.strip()}">{text}</p>'


def page_html(title, n, total, blocks, done, nav_links, seed):
    body = "".join(block_html(b) for b in (blocks or [])[:MAX_BLOCKS])
    uc = "" if done else '<p class="uc">UNDER CONSTRUCTION</p>'
    nav = "".join(f'<span class="here">{label}</span>' if here else f'<a href="{href}">{label}</a>' for label, href, here in nav_links)
    head = f"Welcome to {esc(title, 80)}" + (f", page {n}" if total > 1 else "")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><meta name="referrer" content="no-referrer">'
            f'<title>{esc(title, 80)}</title><style>{CSS}</style></head>'
            f'<body style="background:{_bg(seed)}"><div class="page"><h1>{head}</h1>{uc}<nav>{nav}</nav>{body}'
            f'<footer>Built by paw, between digs, by Mortimer the mole. Best viewed underground.<br>'
            f'<a href="../index.html">All his sites</a></footer></div></body></html>')


def sites_of(run_dir):
    out = []
    pdir = os.path.join(run_dir, "projects")
    if not os.path.isdir(pdir):
        return out
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(pdir, name), encoding="utf8") as f:
                p = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(p, dict) and p.get("kind") == "build_page" and isinstance(p.get("id"), int):
            out.append(p)
    return out


def render(run_dir, dest):
    """Writes the whole little web into dest (emptied first). Returns the number of pages written."""
    dest = os.path.abspath(dest)
    for entry in os.listdir(dest) if os.path.isdir(dest) else []:
        if entry != ".git":
            full = os.path.join(dest, entry)
            shutil.rmtree(full) if os.path.isdir(full) else os.remove(full)
    os.makedirs(dest, exist_ok=True)
    written = 0
    cards = []
    sites = sorted(sites_of(run_dir), key=lambda p: -int(p.get("last_tick") or 0))
    for p in sites:
        pages = [pg for pg in (p.get("pages") or []) if isinstance(pg, dict)]
        wip = p.get("blocks") or []
        entries = [(pg.get("n") or i + 1, pg.get("blocks") or [], True) for i, pg in enumerate(pages)]
        if wip:
            entries.append((len(entries) + 1, wip, False))
        if not entries:
            continue
        sl, title = slug(p.get("title"), p["id"]), str(p.get("title") or "untitled")
        os.makedirs(os.path.join(dest, sl))
        for idx, (n, blocks, done) in enumerate(entries):
            links = [(f"Page {m}" + ("" if d else "…"), f"page-{m}.html", m == n) for m, _, d in entries]
            doc = page_html(title, n, len(entries), blocks, done, links, f"{p['id']}:{n}")
            names = [f"page-{n}.html"] + (["index.html"] if idx == len(entries) - 1 else [])
            for fn in names:
                with open(os.path.join(dest, sl, fn), "w", encoding="utf8") as f:
                    f.write(doc)
            written += 1
        cards.append(f'<div class="card"><h2><a href="{sl}/index.html">{esc(title, 80)}</a></h2>'
                     f'<p>{len(entries)} page{"s" if len(entries) != 1 else ""}, last touched at tick {esc(p.get("last_tick"), 12)}.</p></div>')
    front = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><title>Mortimer\'s web pages</title><style>{CSS}</style></head>'
             '<body style="background:#f4ecd6"><div class="page"><h1>Mortimer\'s corner of the web</h1>'
             '<p>Pages built by a mole, by paw. Nobody told him what to write. <a href="https://mortimerthemole.com/">Come and watch him live.</a></p>'
             + ("".join(cards) or "<p>Nothing built yet. He is still digging.</p>")
             + '<footer>Everything here is made by an AI mole in a pretend town. The coins are fake.</footer></div></body></html>')
    with open(os.path.join(dest, "index.html"), "w", encoding="utf8") as f:
        f.write(front)
    open(os.path.join(dest, ".nojekyll"), "w").close()
    return written
