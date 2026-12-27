"""His own little web: renders Mortimer's finished web pages (build_page projects) to plain static files.

Output (all of it static, no JavaScript, nothing loaded from anywhere else):
    <dest>/index.html            the front door: a list of his sites
    <dest>/<site>/index.html     the newest page of a site
    <dest>/<site>/page-N.html    each finished page; the one in progress is marked UNDER CONSTRUCTION
    <dest>/pages.json            the list of published pages, read by the main site to link to them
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

STYLES = {"plain", "blink", "rainbow", "border", "shake", "shadow", "stamp", "glow", "tilt"}
MAX_BLOCKS = 200
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"

# His design choices. A "look" block (text like "font=mono palette=night layout=sidebar") picks from these lists and
# nothing else; whatever he leaves out is filled in from a hash of the site, so no two sites share one template.
FONTS = {"serif": "Georgia,'Times New Roman',serif", "mono": "'Courier New',Courier,monospace",
         "hand": "'Comic Sans MS','Chalkboard SE','Segoe Print',cursive", "slab": "Rockwell,'Courier New',serif",
         "sans": "Verdana,Geneva,sans-serif", "fancy": "Papyrus,'Brush Script MT',fantasy"}
# palette: (page background, text, accent, second accent, card)
PALETTES = {"paper": ("#f4ecd6", "#1b1423", "#8c2f4a", "#1f5a86", "#fffaf0"),
            "night": ("#1c1b3a", "#f1e9ff", "#ffd166", "#7bdff2", "#2d2b57"),
            "moss": ("#c2dc72", "#1e2a12", "#2f5d1e", "#8c2f4a", "#e6f2b8"),
            "bubblegum": ("#ffc2e2", "#3a1230", "#d6246e", "#2a7de1", "#ffe6f3"),
            "sunset": ("#ff9a5c", "#2b0f1a", "#7a1d3a", "#fff1b8", "#ffd2a8"),
            "ocean": ("#8fe0d4", "#0d2a33", "#0b5d7a", "#d6502b", "#d5f6f1"),
            "clay": ("#e6b876", "#2a1a0c", "#8a3b12", "#26547c", "#f4d9a8"),
            "lavender": ("#d9c8f5", "#241a3b", "#6a2fb0", "#c2185b", "#efe6ff"),
            "tomato": ("#e8523f", "#fff4e0", "#ffe27a", "#1b1423", "#c93e2c"),
            "mustard": ("#ffe48f", "#2a210a", "#9a4a00", "#2a5d8f", "#fff3c4"),
            "ink": ("#14120f", "#e9e2cf", "#e0b038", "#d9533b", "#26221c")}
LAYOUTS = ("center", "left", "wide", "narrow", "framed", "sidebar")
HEADERS = ("banner", "plain", "stamp", "underline", "big")
DECOS = ("none", "stars", "dots", "stripes", "grid", "checker", "waves")
FRAMES = ("none", "double", "dashed", "thick", "round", "shadow")
NAVS = ("tabs", "plain", "bottom")
OPTIONS = {"font": tuple(FONTS), "head": tuple(FONTS), "palette": tuple(PALETTES), "layout": LAYOUTS,
           "header": HEADERS, "deco": DECOS, "frame": FRAMES, "nav": NAVS}

DECO_CSS = {"none": "none",
            "stars": "radial-gradient(var(--a) 1.5px,transparent 2px) 0 0/46px 46px,radial-gradient(var(--b) 1px,transparent 1.6px) 23px 23px/46px 46px",
            "dots": "radial-gradient(var(--a2) 3px,transparent 3.5px) 0 0/22px 22px",
            "stripes": "repeating-linear-gradient(135deg,var(--a2) 0 8px,transparent 8px 24px)",
            "grid": "linear-gradient(var(--a2) 1px,transparent 1px) 0 0/28px 28px,linear-gradient(90deg,var(--a2) 1px,transparent 1px) 0 0/28px 28px",
            "checker": "conic-gradient(var(--a2) 25%,transparent 0 50%,var(--a2) 0 75%,transparent 0) 0 0/40px 40px",
            "waves": "repeating-radial-gradient(circle at 0 100%,transparent 0 14px,var(--a2) 14px 16px)"}

BASE_CSS = """*{box-sizing:border-box}
html{background:var(--deco),var(--bg);min-height:100%}
body{margin:0;font:18px/1.55 var(--bf);color:var(--ink)}
.page{position:relative;max-width:44rem;margin:0 auto;padding:1.2rem 1.2rem 2rem;min-height:100vh}
h1,h2{font-family:var(--hf)}
h1{font-size:30px;margin:.4rem 0 1rem;line-height:1.15;color:var(--a)}
h2{font-size:23px;color:var(--b);margin:1.1rem 0 .3rem}
a{color:var(--b)}
nav{margin:.5rem 0 1rem;text-align:center}
nav a,nav span{display:inline-block;margin:.15rem .25rem;padding:.1rem .6rem;color:var(--ink)}
nav .here{font-weight:bold}
blockquote{margin:.8rem 1rem;padding-left:.8rem;border-left:5px solid var(--a);font-style:italic}
.marquee{overflow:hidden;white-space:nowrap;background:var(--ink);color:var(--bg);font-family:var(--hf);padding:.3rem 0;margin:.8rem 0}
.marquee span{display:inline-block;padding-left:100%;animation:m 9s linear infinite}@keyframes m{to{transform:translateX(-100%)}}
.callout{background:var(--card);border:3px solid var(--a);padding:.6rem 1rem;margin:1rem 0;font-weight:bold}
.divider{text-align:center;margin:1.2rem 0;color:var(--a);letter-spacing:.3em;font-family:var(--hf)}
.blink{animation:b 1s steps(2) infinite}@keyframes b{50%{opacity:.25}}
.rainbow{background:linear-gradient(90deg,#d9533b,#e0b038,#4a9a4a,#3a8fd6,#8c2f4a);-webkit-background-clip:text;background-clip:text;color:transparent}
.border{border:3px double var(--a);padding:.4rem}
.shake{display:inline-block;animation:s .3s linear infinite}@keyframes s{25%{transform:translate(1px,1px)}75%{transform:translate(-1px,-1px)}}
.shadow{text-shadow:3px 3px 0 var(--a2)}
.stamp{display:inline-block;border:3px solid var(--a);color:var(--a);padding:.1rem .6rem;transform:rotate(-3deg);text-transform:uppercase;font-weight:bold}
.glow{text-shadow:0 0 6px var(--a),0 0 14px var(--a)}
.tilt{display:inline-block;transform:rotate(2deg)}
.uc{text-align:center;font:16px 'Courier New',monospace;background:repeating-linear-gradient(45deg,#e0b038 0 10px,#1b1423 10px 20px);color:#f4ecd6;padding:.3rem;text-shadow:1px 1px 0 #1b1423}
footer{text-align:center;font-size:14px;opacity:.75;margin-top:2rem}
.card{background:var(--card);border:3px solid var(--ink);padding:.5rem 1rem;margin:.8rem 0}
@media (prefers-reduced-motion:reduce){.blink,.marquee span,.shake{animation:none}.marquee span{padding-left:.5rem}}"""

HEADER_CSS = {"banner": "h1{background:var(--a);color:var(--bg);padding:.5rem .8rem;margin-top:0}",
              "plain": "h1{font-size:26px}",
              "stamp": "h1{display:inline-block;border:4px solid var(--a);padding:.2rem .8rem;transform:rotate(-2deg);text-transform:uppercase}.hd{text-align:center}",
              "underline": "h1{border-bottom:4px dotted var(--b);padding-bottom:.3rem}",
              "big": "h1{font-size:clamp(36px,9vw,64px);letter-spacing:-.02em;text-align:center}"}
FRAME_CSS = {"none": "", "double": "border:6px double var(--a);", "dashed": "border:3px dashed var(--a);",
             "thick": "border:8px solid var(--ink);", "round": "border:3px solid var(--a);border-radius:26px;",
             "shadow": "border:2px solid var(--ink);box-shadow:8px 8px 0 var(--a);"}
LAYOUT_CSS = {"center": ".page{text-align:left}",
              "left": ".page{margin:0;max-width:34rem}",
              "wide": ".page{max-width:62rem}",
              "narrow": ".page{max-width:30rem}",
              "framed": ".page{background:var(--card);margin:1.5rem auto;min-height:0;max-width:42rem;box-shadow:0 0 0 3px var(--ink),10px 10px 0 var(--a)}",
              "sidebar": ".page{max-width:60rem;display:flex;flex-wrap:wrap;gap:0 1.5rem}.page>.hd,.page>footer,.page>.uc{flex:1 0 100%}"
                         ".page>nav{flex:0 0 11rem;text-align:left}.page>nav a,.page>nav span{display:block;margin:.2rem 0}.page>main{flex:1 1 18rem;min-width:0}"
                         "@media(max-width:560px){.page>nav{flex-basis:100%;text-align:center}.page>nav a,.page>nav span{display:inline-block}}"}


def _pick(seed, key, options):
    h = int(hashlib.sha1(f"{seed}|{key}".encode()).hexdigest(), 16)
    return options[h % len(options)]


def parse_look(text):
    """'font=mono palette=night' -> {'font': 'mono', ...}. Only whitelisted keys and values survive."""
    out = {}
    for k, v in re.findall(r"([a-z]+)\s*[=:]\s*([a-z]+)", str(text or "").lower()):
        if k in OPTIONS and v in OPTIONS[k]:
            out[k] = v
    return out


def looks_of(blocks):
    """The design he asked for in a list of blocks (later look blocks win key by key)."""
    out = {}
    for b in blocks or []:
        if isinstance(b, dict) and b.get("type") == "look":
            out.update(parse_look(b.get("text")))
    return out


def full_look(chosen, seed):
    """His choices, with every missing one filled in from a hash of the site, so unchosen sites still differ."""
    return {k: chosen.get(k) or _pick(seed, k, opts) for k, opts in OPTIONS.items()}


def css_for(look):
    bg, ink, a, b, card = PALETTES[look["palette"]]
    var = (f":root{{--bg:{bg};--ink:{ink};--a:{a};--b:{b};--card:{card};--a2:{a}33;--bf:{FONTS[look['font']]};"
           f"--hf:{FONTS[look['head']]};--deco:{DECO_CSS[look['deco']]}}}")
    frame = FRAME_CSS[look["frame"]]
    extra = f".card,.callout,blockquote.border,.border{{{frame}}}" if frame else ""
    navs = {"tabs": "nav a,nav span{border:2px solid var(--ink);background:var(--card)}nav .here{background:var(--ink);color:var(--bg)}",
            "plain": "nav a,nav span{padding:0}nav a+a:before,nav span+a:before,nav a+span:before{content:'| ';color:var(--a)}",
            "bottom": "nav a,nav span{border-bottom:3px solid var(--a)}"}[look["nav"]]
    return var + BASE_CSS + HEADER_CSS[look["header"]] + LAYOUT_CSS[look["layout"]] + navs + extra


def esc(t, n=400):
    return html.escape(str(t if t is not None else "")[:n], quote=True)


def slug(title, pid):
    s = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower().replace(".html", "")).strip("-")[:40]
    return f"{int(pid):03d}-{s or 'site'}"


def _canned():
    """Exact lines the backup (rule) brain used to write into pages. They are left out of what gets published."""
    try:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine", "rule_pieces.py")
        spec = importlib.util.spec_from_file_location("_rule_pieces_canned", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return set(mod.HEADINGS) | set(mod.TEXTS) | {" | ".join(x) for x in mod.LISTS}
    except Exception:
        return set()


CANNED = _canned()


def real_blocks(blocks):
    """Blocks he wrote himself: not the backup brain's canned lines."""
    return [b for b in (blocks or []) if isinstance(b, dict) and not (b.get("type") != "look" and b.get("text") in CANNED)]


def shown_title(title):
    return re.sub(r"\.html?$", "", str(title or "untitled").strip(), flags=re.I) or "untitled"


def block_html(b):
    if not isinstance(b, dict) or b.get("type") == "look":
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
    if kind == "callout":
        return f'<div class="callout{cls}">{text}</div>'
    if kind == "divider":
        return f'<div class="divider{cls}">{text}</div>'
    return f'<p class="{cls.strip()}">{text}</p>'


def page_html(title, n, total, blocks, done, nav_links, look):
    body = "".join(block_html(b) for b in (blocks or [])[:MAX_BLOCKS])
    uc = "" if done else '<p class="uc">UNDER CONSTRUCTION</p>'
    nav = "".join(f'<span class="here">{label}</span>' if here else f'<a href="{href}">{label}</a>' for label, href, here in nav_links)
    nav = f"<nav>{nav}</nav>" if total > 1 else ""
    head = esc(shown_title(title), 80) + (f", page {n}" if total > 1 else "")
    top = f'<div class="hd"><h1>{head}</h1></div>{uc}'
    body = f"<main>{body}</main>"
    inner = (nav + top + body) if look["nav"] != "bottom" else (top + body + nav)
    if look["layout"] == "sidebar":
        inner = top + nav + body
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><meta name="referrer" content="no-referrer">'
            f'<title>{esc(shown_title(title), 80)}</title><style>{css_for(look)}</style></head>'
            f'<body><div class="page">{inner}'
            f'<footer>Built by paw, between digs, by Mortimer the mole.<br>'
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
    listed = {}   # pages.json: what really got published, so the main site links to nothing that is not there
    sites = sorted(sites_of(run_dir), key=lambda p: -int(p.get("last_tick") or 0))
    for p in sites:
        pages = [pg for pg in (p.get("pages") or []) if isinstance(pg, dict)]
        wip = p.get("blocks") or []
        entries = [(pg.get("n") or i + 1, pg.get("blocks") or [], True) for i, pg in enumerate(pages)]
        if wip:
            entries.append((len(entries) + 1, wip, False))
        # drop the backup brain's canned lines; a page with nothing of his own left is not published
        entries = [(n, real_blocks(bl), d) for n, bl, d in entries]
        entries = [(n, bl, d) for n, bl, d in entries if any(b.get("type") != "look" for b in bl)]
        if not entries:
            continue
        sl, title = slug(p.get("title"), p["id"]), str(p.get("title") or "untitled")
        os.makedirs(os.path.join(dest, sl))
        chosen = {}
        for idx, (n, blocks, done) in enumerate(entries):
            chosen.update(looks_of(blocks))
            look = full_look(chosen, str(p["id"]))
            links = [(f"Page {m}" + ("" if d else "…"), f"page-{m}.html", m == n) for m, _, d in entries]
            doc = page_html(title, n, len(entries), blocks, done, links, look)
            names = [f"page-{n}.html"] + (["index.html"] if idx == len(entries) - 1 else [])
            for fn in names:
                with open(os.path.join(dest, sl, fn), "w", encoding="utf8") as f:
                    f.write(doc)
            written += 1
        listed[str(p["id"])] = {"title": title, "dir": sl, "pages": [n for n, _, _ in entries]}
        c = PALETTES[look["palette"]]
        cards.append(f'<div class="card" style="background:{c[4]};color:{c[1]};border-color:{c[2]};font-family:{FONTS[look["font"]]}">'
                     f'<h2 style="color:{c[2]};font-family:{FONTS[look["head"]]}"><a style="color:{c[2]}" href="{sl}/index.html">{esc(shown_title(title), 80)}</a></h2>'
                     f'<p>{len(entries)} page{"s" if len(entries) != 1 else ""}, last touched at tick {esc(p.get("last_tick"), 12)}.</p></div>')
    front = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><title>Mortimer\'s web pages</title><style>{css_for(full_look({}, "front"))}</style></head>'
             '<body><div class="page"><h1>Mortimer\'s corner of the web</h1>'
             '<p>Pages built by a mole, by paw. Nobody told him what to write. <a href="https://mortimerthemole.com/">Come and watch him live.</a></p>'
             + ("".join(cards) or "<p>Nothing built yet. He is still digging.</p>")
             + '<footer>Everything here is made by an AI mole in a pretend town. The coins are fake.</footer></div></body></html>')
    with open(os.path.join(dest, "index.html"), "w", encoding="utf8") as f:
        f.write(front)
    with open(os.path.join(dest, "pages.json"), "w", encoding="utf8") as f:
        json.dump({"v": 1, "sites": listed}, f, ensure_ascii=False)
    open(os.path.join(dest, ".nojekyll"), "w").close()
    return written
