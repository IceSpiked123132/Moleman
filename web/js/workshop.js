// The workshop, shown as things rather than lists: drawings hang in frames, the memoirs open as
// a book, and his web pages render in a little browser. Everything is drawn from the ledger's
// one-line `content` per step, composed with Art's sprites. No model-written HTML or images are
// ever put on the page: run text goes in with textContent only.

import { tickTime } from './days.js';

const PAPER = '#f4ecd6';
const CHARCOAL = ['#1b1423', '#5a5672', '#8d8aa3', '#f4ecd6']; // ink, stone, fog, paper
const SUBJECTS = [
  // [pattern, sheet, frame] in the order they are looked for
  [/\bpip\b/, 'traders', 'pip_idle_0'],
  [/\bbram\b/, 'traders', 'bram_idle_0'],
  [/\bvole\b/, 'traders', 'vole_idle_0'],
  [/\b(myself|self-portrait|mortimer|me|mole)\b/, 'mortimer', 'idle_0'],
  [/\bworms?\b/, 'goods', 'worm'],
  [/\broots?\b/, 'goods', 'root'],
  [/\bpebbles?\b/, 'goods', 'pebble'],
  [/\bcrystals?\b/, 'goods', 'crystal'],
  [/\bfossils?\b/, 'goods', 'fossil'],
  [/\btrinkets?\b/, 'goods', 'trinket'],
  [/\bjewels?\b/, 'goods', 'jewel'],
  [/\b(coins?|money|rent)\b/, 'goods', 'coin'],
  [/\bchair\b/, 'draw', 'chair'],
  [/\b(soil|dirt|earth|ground)\b/, 'draw', 'soil'],
  [/\b(sun|sunny|sunshine)\b/, 'draw', 'sun'],
  [/\b(moon|night|stars?)\b/, 'draw', 'moon'],
  [/\btrains?\b/, 'draw', 'train'],
  [/\b(lamp|light)\b/, 'draw', 'lamp'],
];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

function rng(seed) {
  let s = seed || 1;
  return () => { s = (Math.imul(s, 1103515245) + 12345) >>> 0; return s / 4294967296; };
}

// Split a project's lines into finished pieces (chapters, drawings, pages) and the one in progress.
export function piecesOf(project) {
  const pieces = [];
  let cur = [];
  for (const ln of project.lines) {
    cur.push(ln);
    if (ln.milestone) { pieces.push({ done: true, lines: cur }); cur = []; }
  }
  if (cur.length) pieces.push({ done: false, lines: cur });
  return pieces;
}

export function subjectsIn(text) {
  const t = text.toLowerCase();
  const out = [];
  for (const [re, sheet, frame] of SUBJECTS) {
    const m = t.match(re);
    if (m) out.push({ sheet, frame, at: m.index });
  }
  return out.sort((a, b) => a.at - b.at);
}

export function mediumOf(lines) {
  const t = lines.map((l) => l.text).join(' ').toLowerCase();
  if (/charcoal|pencil|graphite|ink|sketch/.test(t)) return 'charcoal';
  return 'colour';
}

// ---------- drawing from the Brain's shapes (32x32, names mapped to Art's palette) ----------
export const SHAPE_COLOURS = {
  ink: '#1b1423', soil: '#8c5234', clay: '#5e3a2e', cream: '#f4ecd6',
  moss: '#3e6a3e', sky: '#5c8fca', gold: '#f0b13b', rose: '#ea8f9b',
};
const int = (v, lo, hi) => Math.max(lo, Math.min(hi, Math.round(Number(v) || 0)));

export function paintShapes(canvas, shapes, done = true) {
  const N = 32;
  canvas.width = N; canvas.height = N;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = PAPER;
  ctx.fillRect(0, 0, N, N);
  const px = (x, y) => { if (x >= 0 && y >= 0 && x < N && y < N) ctx.fillRect(x, y, 1, 1); };
  for (const sh of shapes.slice(0, 400)) {
    if (!sh || typeof sh !== 'object') continue;
    ctx.fillStyle = SHAPE_COLOURS[sh.color] || SHAPE_COLOURS.ink;
    const x = int(sh.x, -N, 2 * N), y = int(sh.y, -N, 2 * N);
    const kind = sh.type || sh.shape || sh.kind || ('r' in sh ? 'circle' : 'w' in sh ? 'rect' : 'x2' in sh ? 'line' : 'dot');
    if (kind === 'circle') {
      const r = int(sh.r, 0, N);
      for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) if (dx * dx + dy * dy <= r * r + r * 0.8) px(x + dx, y + dy);
    } else if (kind === 'rect') {
      const w = int(sh.w, 0, N), h = int(sh.h, 0, N);
      for (let dy = 0; dy < h; dy++) for (let dx = 0; dx < w; dx++) px(x + dx, y + dy);
    } else if (kind === 'line') {
      let x0 = x, y0 = y; const x1 = int(sh.x2, -N, 2 * N), y1 = int(sh.y2, -N, 2 * N);
      const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
      let err = dx + dy;
      for (let n = 0; n < 200; n++) {
        px(x0, y0);
        if (x0 === x1 && y0 === y1) break;
        const e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
      }
    } else px(x, y);
  }
  if (!done) { ctx.fillStyle = 'rgba(244,236,214,0.45)'; ctx.fillRect(0, 0, N, N); }
}

// ---------- drawing composed from his notes (fallback while steps carry no shapes) ----------
function drawProp(ctx, name, x, y) {
  const r = (c, a, b, w, h) => { ctx.fillStyle = c; ctx.fillRect(a, b, w, h); };
  if (name === 'chair') {
    r('#8c5234', x + 2, y - 20, 2, 20); r('#8c5234', x + 12, y - 10, 2, 10);
    r('#c07a42', x + 2, y - 11, 12, 3); r('#8c5234', x + 2, y - 20, 9, 2);
    return 16;
  }
  if (name === 'soil') {
    for (let i = 0; i < 26; i++) r(i % 3 ? '#c07a42' : '#8c5234', x + i, y - 3 - (i * 7) % 3, 1, 3 + (i * 7) % 3);
    return 26;
  }
  if (name === 'sun') {
    r('#f0b13b', x + 3, y - 30, 8, 8); r('#ffe48f', x + 4, y - 29, 3, 3);
    for (const [dx, dy] of [[0, -27], [13, -27], [6, -34], [6, -20]]) r('#f0b13b', x + dx, y + dy, 2, 2);
    return 16;
  }
  if (name === 'moon') {
    r('#ffe48f', x + 4, y - 32, 7, 9); r(PAPER, x + 7, y - 31, 5, 7);
    r('#8fe0d4', x + 14, y - 34, 1, 1); r('#8fe0d4', x + 1, y - 26, 1, 1);
    return 16;
  }
  if (name === 'train') {
    r('#2f4f86', x, y - 12, 24, 8); r('#2f4f86', x + 16, y - 18, 6, 6); r('#a8384a', x + 2, y - 10, 12, 4);
    r('#1b1423', x + 3, y - 4, 4, 4); r('#1b1423', x + 15, y - 4, 4, 4); r('#8d8aa3', x + 18, y - 24, 3, 6);
    return 26;
  }
  if (name === 'lamp') {
    r('#1b1423', x + 5, y - 30, 1, 10); r('#f0b13b', x + 3, y - 20, 5, 5); r('#ffe48f', x + 4, y - 19, 2, 2);
    return 12;
  }
  return 0;
}

function toCharcoal(ctx, w, h) {
  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 10) continue;
    const l = 0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2];
    const c = CHARCOAL[l < 60 ? 0 : l < 120 ? 1 : l < 190 ? 2 : 3];
    d[i] = parseInt(c.slice(1, 3), 16); d[i + 1] = parseInt(c.slice(3, 5), 16); d[i + 2] = parseInt(c.slice(5, 7), 16);
  }
  ctx.putImageData(img, 0, 0);
}

// One drawing: every subject named in its steps, placed along a ground line, in charcoal or colour.
export function paintDrawing(canvas, atlas, piece, seed, medium) {
  const W = 96, H = 64;
  canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = PAPER;
  ctx.fillRect(0, 0, W, H);
  const rand = rng(seed);
  const subjects = [];
  for (const ln of piece.lines) for (const s of subjectsIn(ln.text)) {
    if (!subjects.some((x) => x.frame === s.frame)) subjects.push(s);
  }
  const shown = subjects.slice(0, 5);
  const ground = 54 + Math.floor(rand() * 4);
  // a wobbly ground line, so even an empty drawing is a drawing
  ctx.fillStyle = '#5a5672';
  for (let x = 4; x < W - 4; x++) if (rand() < 0.85) ctx.fillRect(x, ground + Math.round(Math.sin(x / 6 + seed) * 1), 1, 1);
  const slot = (W - 12) / Math.max(1, shown.length);
  shown.forEach((s, k) => {
    const cx = 6 + slot * k + slot / 2 + (rand() - 0.5) * 6;
    const by = ground + 1 + Math.round((rand() - 0.5) * 3);
    if (s.sheet === 'draw') { const w = 20; drawProp(ctx, s.frame, Math.round(cx - w / 2), by); return; }
    const f = atlas.json[s.sheet].frames[s.frame].frame;
    const flip = rand() < 0.4;
    ctx.save();
    if (flip) { ctx.translate(Math.round(cx), 0); ctx.scale(-1, 1); ctx.translate(-Math.round(cx), 0); }
    ctx.drawImage(atlas.img[s.sheet], f.x, f.y, f.w, f.h, Math.round(cx - f.w / 2), by - f.h, f.w, f.h);
    ctx.restore();
  });
  if (!shown.length) {
    // nothing we can name: an honest scribble
    ctx.fillStyle = '#1b1423';
    let x = 30, y = 36;
    for (let i = 0; i < 60; i++) { x += Math.round((rand() - 0.5) * 4); y += Math.round((rand() - 0.5) * 3); ctx.fillRect(Math.max(4, Math.min(W - 5, x)), Math.max(6, Math.min(ground - 2, y)), 1, 1); }
  }
  if (!piece.done) { ctx.fillStyle = 'rgba(244,236,214,0.55)'; ctx.fillRect(0, 0, W, H); }
  if (medium === 'charcoal') toCharcoal(ctx, W, H);
  return subjects;
}

// ---------- the dialog ----------
export function renderWorkshop(box, projects, atlas) {
  box.textContent = '';
  if (!projects.length) { box.append(el('p', 'muted', 'Nothing yet. He has not picked up a quill, a brush or a hammer.')); return; }
  for (const p of projects) {
    const sec = el('section', `proj proj-${p.kind}`);
    const pieces = piecesOf(p);
    const done = pieces.filter((x) => x.done).length;
    const noun = { write: ['chapter', 'chapters'], draw: ['drawing', 'drawings'], build_page: ['page', 'pages'] }[p.kind] || ['piece', 'pieces'];
    sec.append(el('h3', '', p.title || `Project ${p.id}`));
    sec.append(el('p', 'meta', `${done} ${done === 1 ? noun[0] : noun[1]} finished · begun ${tickTime(p.started)}`));
    if (p.kind === 'draw') sec.append(gallery(p, pieces, atlas));
    else if (p.kind === 'write') sec.append(book(p, pieces));
    else if (p.kind === 'build_page') sec.append(browser(p, pieces));
    box.append(sec);
  }
}

function gallery(p, pieces, atlas) {
  const wall = el('div', 'wall');
  const medium = mediumOf(p.lines);
  pieces.slice().reverse().forEach((piece, ri) => {
    const n = pieces.length - ri;
    const fig = el('figure', `frame${piece.done ? '' : ' wip'}`);
    const c = el('canvas', 'pixel');
    // a finished drawing: the engine's saved canvas; one in progress: the strokes so far
    const final = piece.lines.find((l) => l.final)?.final;
    const shapes = final || piece.lines.flatMap((l) => l.shapes || []);
    let subjects = [true];
    if (shapes.length) { paintShapes(c, shapes, piece.done); fig.classList.add('square'); }
    else subjects = paintDrawing(c, atlas, piece, hash(`${p.id}:${n}`), medium);
    c.setAttribute('role', 'img');
    c.setAttribute('aria-label', `${p.title} No. ${n}: ${piece.lines.map((l) => l.text).join(' ')}`);
    const cap = el('figcaption');
    cap.append(el('b', '', `${p.title}, No. ${n}${piece.done ? '' : ' (in progress)'}`));
    cap.append(el('span', '', `${medium === 'charcoal' ? 'Charcoal' : 'Paint'} on paper · ${piece.lines.length} sittings${subjects.length ? '' : ' · subject unclear'}`));
    const notes = el('details');
    notes.append(el('summary', '', 'His notes'));
    const ol = el('ol');
    for (const ln of piece.lines) if (ln.text) ol.append(el('li', '', ln.text));
    if (ol.children.length) { notes.append(ol); cap.append(notes); }
    fig.append(c, cap);
    wall.append(fig);
  });
  return wall;
}

function book(p, pieces) {
  const wrap = el('div', 'book');
  const nav = el('div', 'book-nav');
  const page = el('div', 'ui-notebook book-page');
  let at = Math.max(0, pieces.length - 1);
  const show = () => {
    page.textContent = '';
    const piece = pieces[at];
    page.append(el('h4', '', `${p.title}`));
    page.append(el('p', 'chapter', piece.done ? `Chapter ${at + 1}` : `Chapter ${at + 1} (still being written)`));
    for (const ln of piece.lines) if (ln.text) page.append(el('p', '', ln.text));
    prev.disabled = at === 0; next.disabled = at === pieces.length - 1;
    count.textContent = `${at + 1} of ${pieces.length}`;
  };
  const prev = el('button', 'ui-button btn small', '‹');
  const next = el('button', 'ui-button btn small', '›');
  prev.setAttribute('aria-label', 'Previous chapter'); next.setAttribute('aria-label', 'Next chapter');
  const count = el('span', 'muted');
  prev.onclick = () => { at -= 1; show(); };
  next.onclick = () => { at += 1; show(); };
  nav.append(prev, count, next);
  wrap.append(page, nav);
  show();
  return wrap;
}

// One block of the Brain's page (CR-12). Text only, never HTML.
const BLOCK_STYLES = new Set(['plain', 'blink', 'rainbow', 'border']);
function blockEl(b) {
  const text = String(b?.text ?? '').slice(0, 400);
  const style = BLOCK_STYLES.has(b?.style) ? b.style : 'plain';
  let e;
  switch (b?.type) {
    case 'heading': e = el('h5', 'mb-heading', text); break;
    case 'list': e = el('ul', 'mb-list'); text.split(' | ').forEach((it) => e.append(el('li', '', it))); break;
    case 'quote': e = el('blockquote', 'mb-quote', text); break;
    case 'marquee': e = el('div', 'mb-marquee'); e.append(el('span', '', text)); break;
    default: e = el('p', 'mb-text', text);
  }
  e.classList.add(`st-${style}`);
  return e;
}

// His page, as he describes it: one section per step, in the style his words name.
const STYLE_WORDS = [
  [/blink/, 'blink'], [/marquee|scroll/, 'marquee'], [/rainbow/, 'rainbow'], [/glitter|sparkl/, 'sparkle'],
  [/comic sans|wobbl/, 'wobble'], [/table/, 'table'], [/under construction/, 'construction'],
];
const BG = ['#f4ecd6', '#c2dc72', '#8fe0d4', '#ffe48f', '#e6b876'];

export function sectionOf(text) {
  const t = text.toLowerCase();
  const m = text.match(/about (.+?)(?:,|\.|$)/i);
  const heading = m ? m[1].replace(/^(the|my) /i, (w) => w) : text.replace(/^added /i, '').split(/[,.]/)[0];
  const styles = STYLE_WORDS.filter(([re]) => re.test(t)).map(([, s]) => s);
  return { heading: heading.charAt(0).toUpperCase() + heading.slice(1), styles };
}

// His published web (ops/pages.py, its own Pages repo). pages.json lists what is really there: no entry, no link.
export const PUBLISHED = 'https://mortimerthemole.github.io/mortimer-pages/';
let listing = null, listedAt = 0;
function published() {
  if (!listing || Date.now() - listedAt > 600000) {
    listedAt = Date.now();
    listing = fetch(`${PUBLISHED}pages.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  }
  return listing;
}

// The address of one published page, or null. The title must match too: a number can be reused after a wipe.
export function publishedUrl(list, p, n) {
  const site = list?.sites?.[p.id];
  if (!site || site.title !== p.title || !site.pages?.includes(n) || !/^[a-z0-9-]+$/.test(site.dir)) return null;
  return `${PUBLISHED}${site.dir}/page-${Number(n)}.html`;
}

function browser(p, pieces) {
  const win = el('div', 'browser');
  const bar = el('div', 'browser-bar');
  const tabs = el('div', 'browser-tabs');
  const addr = el('span', 'browser-addr', `mole://${p.title}`);
  bar.append(el('i'), el('i'), el('i'), addr);
  const view = el('div', 'browser-view');
  const real = el('a', 'browser-real', 'Open the real page ↗');
  real.target = '_blank'; real.rel = 'noopener'; real.hidden = true;
  let at = Math.max(0, pieces.length - 1);
  const link = () => published().then((list) => {
    const url = publishedUrl(list, p, at + 1);
    real.hidden = !url;
    if (url) real.href = url; else real.removeAttribute('href');
  });
  const show = () => {
    real.hidden = true;
    link();
    view.textContent = '';
    const piece = pieces[at];
    const pg = el('div', 'mpage');
    pg.style.background = BG[hash(`${p.id}:${at}`) % BG.length];
    pg.append(el('h4', 'mpage-title', `Welcome to ${p.title}${pieces.length > 1 ? `, page ${at + 1}` : ''}`));
    if (!piece.done) pg.append(el('p', 'construction', 'UNDER CONSTRUCTION'));
    const blocks = piece.lines.find((l) => l.finalBlocks)?.finalBlocks || piece.lines.flatMap((l) => l.blocks || []);
    if (blocks.length) {
      for (const b of blocks.filter((x) => x?.type !== 'look').slice(0, 200)) pg.append(blockEl(b));
    } else piece.lines.forEach((ln, k) => {
      const s = sectionOf(ln.text);
      const box = el('section', `msec ${s.styles.map((x) => `st-${x}`).join(' ')}`);
      box.style.borderColor = ['#a8384a', '#2f4f86', '#3e6a3e', '#d9533b'][k % 4];
      box.append(el('h5', '', s.heading), el('p', '', ln.text));
      pg.append(box);
    });
    pg.append(el('p', 'mpage-foot', `You are visitor No. ${(hash(p.title) % 900) + 7}. Best viewed underground.`));
    view.append(pg);
    tabs.querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', String(i === at)));
  };
  pieces.forEach((piece, i) => {
    const b = el('button', 'browser-tab', piece.done ? `Page ${i + 1}` : `Page ${i + 1}…`);
    b.onclick = () => { at = i; show(); };
    tabs.append(b);
  });
  win.append(bar, tabs, view, real);
  show();
  return win;
}
