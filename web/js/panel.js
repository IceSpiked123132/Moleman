// How he is (his face, his purse, his five gauges) and the logbook, plus the letter cards and little graphs the
// book shares with them. All run text goes in with textContent: thoughts, letters and titles are data, never markup.
import { faceFor, FACE_WORDS, projectsUpTo, splitForDay, hourOf, isHighlight, curioNote, neighbourStories, STAT_NAMES } from './data.js';
import { isMine, reportHref, setAnswers, answerFor, extrasNode } from './letters.js';
import { Gauge } from './gauges.js';
import { dayTime, realDay, realNotice, dayOf } from './days.js';

const STATS = ['energy', 'fullness', 'joy', 'calm', 'wonder'];
const KIND_WORD = { write: 'writing', draw: 'drawing', build_page: 'building' };

// only links to Simple English Wikipedia become clickable
export function wikiUrl(u) {
  try { const x = new URL(String(u)); return x.protocol === 'https:' && x.hostname === 'simple.wikipedia.org' ? x.href : ''; } catch { return ''; }
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

export function clock(t) {
  return `DAY ${t.day} · ${String(hourOf(t)).padStart(2, '0')}:00`;
}

// the real time of a ledger line, in the visitor's own time zone: "20:41" today, "10 Dec 20:41"
// before. ts is ISO 8601 (or seconds since 1970); lines without it show his world clock.
export function realTime(t) {
  if (t.at != null) return new Date(t.at);   // live pacing: when the page let this tick out
  if (t.ts == null || t.ts === '') return null;
  const d = new Date(typeof t.ts === 'number' ? t.ts * 1000 : t.ts);
  return Number.isNaN(d.getTime()) ? null : d;
}
export function stamp(t, now = new Date()) {
  const d = realTime(t);
  if (!d) return clock(t);
  const time = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  if (d.toDateString() === now.toDateString()) return time;
  return `${d.toLocaleDateString([], { day: 'numeric', month: 'short' })} ${time}`;
}

// a word for how each one is, low to high (short: a phone shows only the word)
const STAT_WORDS = {
  energy: ['Spent', 'Winded', 'Steady', 'Brisk'],
  fullness: ['Hollow', 'Peckish', 'Fed', 'Stuffed'],
  joy: ['Stung', 'Modest', 'Proud', 'Smug'],
  calm: ['Frantic', 'Ruffled', 'Settled', 'Regal'],
  wonder: ['Dull', 'Dozing', 'Stirring', 'Ablaze'],
};
const STAT_HELP = {
  energy: 'How much digging is left in him. Work uses it up; sleep brings it back.',
  fullness: 'Worms and roots fill it; everything else slowly empties it.',
  joy: 'Good deals and finished work feed it; losses are taken personally.',
  calm: 'Rest, reading and a full belly restore it; refusals, cave-ins and hunger ruin it. Under 30 he haggles worse.',
  wonder: 'Rare finds, reading and new projects set it off; doing the same thing twice puts it out.',
};
function statWord(s, v) { return STAT_WORDS[s][Math.min(3, Math.floor(v / 25))]; }

const SAYS = /(Pip|Bram|Madame Vole) says: "([^"]{6,200})"/;
const SPEAKER_WORDS = { Pip: ['pip', 'shrew'], Bram: ['bram', 'badger'], 'Madame Vole': ['vole', 'madame'] };
// A trader's line from the tick before, shown beside his thought when the thought is plainly about it (it names the
// speaker, or shares two longer words with the line). Data only: set with textContent by el().
function traderQuote(ticks, k) {
  const prev = k > 0 ? ticks[k - 1] : null;
  const m = prev && typeof prev.result === 'string' ? SAYS.exec(prev.result) : null;
  const th = String(ticks[k].thought || '').toLowerCase();
  if (!m || !th) return null;
  const named = SPEAKER_WORDS[m[1]].some((w) => new RegExp(`\\b${w}\\b`).test(th));
  const shared = new Set(m[2].toLowerCase().match(/[a-z]{5,}/g) || []);
  const common = (th.match(/[a-z]{5,}/g) || []).filter((w) => shared.has(w));
  return named || new Set(common).size >= 2 ? { who: m[1], text: m[2] } : null;
}

export class Panel {
  constructor(atlas) {
    this.atlas = atlas; // { img: {ui, feelings, mortimer}, json: {...} }
    // the five gauges, twice: in the bar, and with what each one means on the card above his face
    const phone = matchMedia('(max-width: 760px), (max-height: 500px)');
    this.gauges = [];
    const make = (box, s, scale, help) => {
      const li = el('li', `stat st-${s}`);
      const g = new Gauge(s, scale);
      const word = el('b', 'stat-word');
      const glass = el('span', 'glass');
      glass.append(g.canvas);
      li.append(g.icon, el('span', 'stat-name', STAT_NAMES[s]), word, glass);
      if (help) li.append(el('p', 'stat-help', help));
      document.getElementById(box).append(li);
      this.gauges.push({ s, g, li, word, long: !!help });
    };
    for (const s of STATS) make('stats', s, () => (phone.matches ? 2 : 3));
    for (const s of STATS) make('bars', s, () => 2, STAT_HELP[s]);
    let step = 0;
    const paint = () => this.gauges.forEach(({ g }) => g.paint(step, document.body.classList.contains('reduced')));
    this.paintGauges = paint;
    setInterval(() => { if (!document.hidden) { step += 1; paint(); } }, 240);
    addEventListener('resize', paint);
  }

  frame(sheet, name) { return this.atlas.json[sheet].frames[name].frame; }

  // Art's mind-stage icons (design/sprites/mind.*): 9x9 beside an entry, 16x16 on a bubble
  mindIcon(stage, big = false) {
    const name = `${big ? 'bubble' : 'mind'}_${STAGE_KEY[stage]}`;
    if (!this.atlas.img.mind || !this.atlas.json.mind?.frames?.[name]) return null;
    const f = this.frame('mind', name);
    const c = document.createElement('canvas');
    c.width = f.w; c.height = f.h;
    c.className = big ? 'mind-bubble-ico' : `mind-ico st${stage}`;
    c.setAttribute('aria-hidden', 'true');
    const x = c.getContext('2d');
    x.imageSmoothingEnabled = false;
    this.drawFrame(x, 'mind', name);
    return c;
  }

  drawFrame(ctx, sheet, name, dx = 0, dy = 0, w, h, sx0 = 0, sy0 = 0) {
    const f = this.frame(sheet, name);
    ctx.drawImage(this.atlas.img[sheet], f.x + sx0, f.y + sy0, w ?? f.w, h ?? f.h, dx, dy, w ?? f.w, h ?? f.h);
  }

  render(ticks, i, state) {
    const t = ticks[i];
    if (!t) return;
    const face = faceFor(t);
    // portrait
    const pc = document.getElementById('portrait').getContext('2d');
    pc.imageSmoothingEnabled = false;
    pc.clearRect(0, 0, 16, 16);
    if (face === 'idle') this.drawFrame(pc, 'mortimer', 'idle_0', 0, 0, 16, 16, 15, 13);
    else this.drawFrame(pc, 'feelings', `${face}_portrait`);

    const projects = projectsUpTo(ticks, i);
    const cur = [...projects].sort((a, b) => b.last - a.last)[0];
    document.getElementById('feeling').textContent = `Feeling ${FACE_WORDS[face]}`;
    const coins = t.coins.toLocaleString('en-GB');
    document.getElementById('purse').textContent = t.debt ? `${coins}, owes ${t.debt}` : coins;
    const busy = cur && t.tick - cur.last < 24 ? `, ${KIND_WORD[cur.kind] || 'making'} “${cur.title}”` : '';
    document.getElementById('purse-long').textContent = `${coins} coins${t.debt ? `, ${t.debt} owed` : ''}${busy}.`;

    for (const { s, g, li, word, long } of this.gauges) {
      const v = s === 'energy' || s === 'fullness' ? t[s] : t.feelings?.[s];
      const val = Math.max(0, Math.min(100, Math.round(v ?? 0)));
      const w = statWord(s, val);
      g.set(val);
      word.textContent = long ? `${w}, ${val}` : w;
      li.classList.toggle('low', val < 25);
      if (!long) li.title = `${STAT_NAMES[s]}: ${val} of 100 (${w}). ${STAT_HELP[s]}`;
    }
    this.paintGauges();

    const sp = splitForDay(ticks, i);
    const tot = sp.market + sp.workshop + sp.care || 1;
    const pct = (n) => Math.round((100 * n) / tot);
    const split = document.getElementById('split');
    split.textContent = '';
    split.append('Today: ', el('b', 'm', `market ${pct(sp.market)}%`), ' · ', el('b', 'w', `workshop ${pct(sp.workshop)}%`), ' · ', el('b', 'c', `care ${pct(sp.care)}%`));

    setAnswers(ticks);
  }

  // the logbook in the corner of the world: a live feed of what he says, newest first, stamped
  // with the real time he said it (ledger field ts, when the engine writes one; else world time)
  // Reading only: a thought is not a link back in time. "Show older thoughts" at the bottom
  // lets more of them in, 30 at a time, and lets the logbook grow taller.
  renderLogbook(ticks, i) {
    this.logLimit = this.logLimit || 30;
    const feed = [];
    const seen = new Set();
    const nb = new Map();
    for (const n of neighbourStories(ticks, i)) nb.set(n.k, n);
    let more = false;
    for (let k = i; k >= 0; k--) {
      const th = (ticks[k].thought || '').trim();
      const note = curioNote(ticks[k]) || (ticks[k].post_visit || []).length || (ticks[k].letters || []).length || nb.has(k);
      if (note) { if (feed.length >= this.logLimit) { more = true; break; } feed.push(k); if (!th) continue; seen.add(th.toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).slice(0, 5).join(' ')); continue; }
      if (!th) continue;
      // one of each: the same line twice is not worth a second entry
      const gist = th.toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).slice(0, 5).join(' ');
      if (seen.has(gist)) continue;
      seen.add(gist);
      if (feed.length >= this.logLimit) { more = true; break; }
      feed.push(k);
    }
    const key = `${feed.join(',')}:${more}`;
    if (key === this.lastLogKey) return;
    this.lastLogKey = key;
    const ol = document.getElementById('log-rows');
    ol.textContent = '';
    if (!feed.length) { ol.append(el('li', 'muted', 'Nothing said yet.')); return; }
    // a burst of ticks lands at once: the time shows once for the lot, not on every line
    let lastStamp = null;
    for (const k of feed) {
      const r = ticks[k];
      const when = stamp(r);
      const showWhen = when !== lastStamp;
      lastStamp = when;
      const li = el('li');
      const b = el('div', isHighlight(ticks, k) ? 'log-entry hot' : 'log-entry');
      b.title = dayTime(r);
      b.append(el('span', 'when', showWhen ? when : ''));
      if ((r.letters || []).length) b.append(...r.letters.map((l) => sealedLetter(l, r)));
      if ((r.post_visit || []).length) b.append(postCard(r));
      if ((r.thought || '').trim()) b.append(el('span', 'what', r.thought));
      const note = curioNote(r);
      if (note) b.append(el('span', `log-curio ${note.kind}`, realNotice(note.text)));
      const rd = r.reading && wikiUrl(r.reading.url) ? r.reading : null;
      if (rd) { const a = el('a', 'log-read', `read: ${rd.title}`); a.href = wikiUrl(rd.url); a.target = '_blank'; a.rel = 'noopener noreferrer'; b.append(a); }
      if (nb.has(k)) b.append(el('span', 'log-curio neighbour', nb.get(k).text));
      const tq = traderQuote(ticks, k);
      if (tq) b.append(el('span', 'log-curio trader', `${tq.who}: “${tq.text}”`));
      li.append(b);
      ol.append(li);
    }
    if (more) {
      const li = el('li');
      const b = el('button', 'log-more', 'Show older thoughts');
      b.type = 'button';
      b.onclick = () => {
        this.logLimit += 30;
        document.getElementById('logbook')?.classList.add('expanded');
        this.renderLogbook(ticks, i);
      };
      li.append(b);
      ol.append(li);
    }
  }
}

const STAGE_KEY = { 1: 'lingering', 2: 'notion', 3: 'idea', 4: 'belief' };
const STAGE_SHORT = { 1: 'lingering thought', 2: 'notion', 3: 'idea', 4: 'belief' };

function svgBox(W, H) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'growth');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('width', String(W));
  svg.setAttribute('height', String(H));
  svg.setAttribute('role', 'img');
  const mk = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, String(attrs[k])); svg.append(n); return n; };
  const label = (text) => { const t = document.createElementNS(NS, 'title'); t.textContent = text; svg.prepend(t); svg.setAttribute('aria-label', text); };
  return { svg, mk, label };
}

// A small line of how he felt about someone, -10 (bottom) to +10 (top), one point per night.
export function regardGraph(r, score) {
  const W = 96, H = 30, P = 3;
  let pts = (Array.isArray(r.hist) ? r.hist : []).filter((h) => Array.isArray(h) && Number.isFinite(h[0]) && Number.isFinite(Number(h[1])))
    .map(([d, v]) => [d, Math.max(-10, Math.min(10, Number(v)))]).sort((a, b) => a[0] - b[0]);
  if (!pts.length) pts = [[r.day ?? 0, score]];
  const d0 = pts[0][0], d1 = Math.max(pts[pts.length - 1][0], d0 + 1);
  const x = (d) => P + ((d - d0) / (d1 - d0)) * (W - 2 * P);
  const y = (v) => H / 2 - (v / 10) * (H / 2 - P);
  const { svg, mk, label } = svgBox(W, H);
  mk('line', { x1: P, x2: W - P, y1: y(0), y2: y(0), class: 'grid zero' });
  mk('line', { x1: P, x2: W - P, y1: y(10), y2: y(10), class: 'grid' });
  mk('line', { x1: P, x2: W - P, y1: y(-10), y2: y(-10), class: 'grid' });
  if (pts.length === 1) pts = [[d0, pts[0][1]], [d1, pts[0][1]]];
  mk('path', { d: pts.map(([d, v], k) => `${k ? 'L' : 'M'}${x(d).toFixed(1)} ${y(v).toFixed(1)}`).join(' '), class: 'step' });
  const [ld, lv] = pts[pts.length - 1];
  mk('rect', { x: x(ld) - 2, y: y(lv) - 2, width: 4, height: 4, class: `dot ${lv <= -3 ? 'neg' : lv >= 1.5 ? 'pos' : 'mid'}` });
  label(Array.isArray(r.hist) && r.hist.length ? pts.map(([d, v]) => `Day ${realDay(d)}: ${v > 0 ? '+' : ''}${Math.round(v)}`).join(', ') : 'The graph fills in night by night.');
  return svg;
}

// A small step graph of one interest: stage 1 (bottom) to 4 (top), from the day it was born to today.
// SVG built element by element; no text from the data goes into markup.
export function growthGraph(e, today) {
  const W = 96, H = 30, P = 3;
  const arc = (e.arc || []).filter((a) => Number.isFinite(a.day) && a.stage >= 1 && a.stage <= 4).sort((a, b) => a.day - b.day);
  const born = arc.length ? arc[0].day : (e.born ?? today);
  const end = Math.max(today, born + 1, arc.length ? arc[arc.length - 1].day : 0);
  const x = (d) => P + ((d - born) / (end - born)) * (W - 2 * P);
  const y = (st) => H - P - ((st - 1) / 3) * (H - 2 * P);
  const { svg, mk, label } = svgBox(W, H);
  for (let st = 1; st <= 4; st++) mk('line', { x1: P, x2: W - P, y1: y(st), y2: y(st), class: 'grid' });
  if (!arc.length) arc.push({ day: born, stage: e.stage || 1 });
  let d = '';
  arc.forEach((a, k) => { d += k ? ` H${x(a.day).toFixed(1)} V${y(a.stage).toFixed(1)}` : `M${x(a.day).toFixed(1)} ${y(a.stage).toFixed(1)}`; });
  d += ` H${x(end).toFixed(1)}`;
  mk('path', { d, class: 'step' });
  for (const a of arc) mk('rect', { x: x(a.day) - 2, y: y(a.stage) - 2, width: 4, height: 4, class: `dot st${a.stage}` });
  label(arc.map((a) => `Day ${realDay(a.day)}: ${STAGE_SHORT[a.stage]}`).join(', '));
  return svg;
}

// The Benefactor's letters come under a wax seal (darker paper). Only the engine's own field says so
// (ledger letters_from, the creator path); the text never decides it. Older runs had no field: their
// letters came the same way, so they are sealed too.
export function sealedLetter(l, r) {
  const box = el('div', 'letter sealed');
  const seal = el('span', 'seal');
  seal.setAttribute('aria-hidden', 'true');
  box.append(seal, el('b', 'from', 'A sealed letter from the Benefactor'), el('q', '', String(l?.text ?? l ?? '')));
  return box;
}

// a post box visit: plain postcards, each with its username; yours is tagged; each can be reported
export function postCard(r) {
  const box = el('div', 'postbox-card');
  box.append(el('b', 'from', 'He checked the post box'));
  const ul = el('ul', 'postcards');
  for (const p of r.post_visit || []) {
    const li = el('li', 'postcard');
    const head = el('span', 'pc-head');
    head.append(el('b', 'pc-user', String(p.user || 'someone')));
    if (isMine(p.code)) head.append(el('span', 'pc-mine', 'Your letter'));
    const a = el('a', 'pc-report', 'Report this letter');
    a.href = reportHref(p, dayOf(r.at) ?? r.day);
    head.append(a);
    li.append(head, el('q', '', String(p.text || '')));
    const ex = extrasNode(p);
    if (ex) li.append(ex);
    const ans = answerFor(p.code);
    if (ans) {
      const r = el('p', 'pc-reply');
      r.append(el('b', '', isMine(p.code) ? 'He answered you: ' : 'He answered: '), document.createTextNode(ans));
      li.append(r);
    }
    ul.append(li);
  }
  box.append(ul);
  return box;
}
