// The side panel, the chalkboard ledger, the diary and the gallery. All run text goes in with
// textContent: thoughts, letters and titles are data, never markup.
import { faceFor, FACE_WORDS, projectsUpTo, splitForDay, hourOf, isHighlight } from './data.js';
import { renderWorkshop } from './workshop.js';

const STATS = ['energy', 'fullness', 'joy', 'calm', 'wonder'];
const KIND_WORD = { write: 'writing', draw: 'drawing', build_page: 'building' };

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

export function clock(t) {
  return `DAY ${t.day} · ${String(hourOf(t)).padStart(2, '0')}:00`;
}
function worldClock(t) { return `Day ${t.day}, ${String(hourOf(t)).padStart(2, '0')}:00 in his world`; }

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

// a word for each stat, so you can read him at a glance (low to high)
const STAT_WORDS = {
  energy: ['Exhausted', 'Tired', 'Fine', 'Lively'],
  fullness: ['Starving', 'Peckish', 'Fed', 'Stuffed'],
  joy: ['Glum', 'Meh', 'Cheerful', 'Delighted'],
  calm: ['Rattled', 'Uneasy', 'Settled', 'Serene'],
  wonder: ['Bored', 'Idle', 'Curious', 'Amazed'],
};
const STAT_HELP = {
  energy: 'Digging and making things use it; sleep brings it back.',
  fullness: 'Eating worms and roots fills him; everything else slowly empties him.',
  joy: 'Good deals and finished work lift it; losses sink it.',
  calm: 'Rest, reading and a full belly settle him; refusals, cave-ins and hunger rattle him. Under 30 he haggles worse.',
  wonder: 'Rare finds, reading and new projects spark it; boredom dulls it.',
};
function statWord(s, v) { return STAT_WORDS[s][Math.min(3, Math.floor(v / 25))]; }

export class Panel {
  constructor(atlas) {
    this.atlas = atlas; // { img: {ui, feelings, mortimer}, json: {...} }
    this.bars = {};
    const ul = document.getElementById('bars');
    for (const s of STATS) {
      const li = el('li');
      const c = el('canvas', 'pixel');
      c.width = 69; c.height = 9;
      c.setAttribute('aria-hidden', 'true');
      const label = el('span');
      li.append(c, label);
      ul.append(li);
      this.bars[s] = { c, label, li };
    }
    this.lastDiaryKey = null;
    // the five stats, big in the dock: icon, name, a word for how it is, and a bar
    this.stats = {};
    const box = document.getElementById('stats');
    for (const s of STATS) {
      const li = el('li', `stat st-${s}`);
      const c = el('canvas', 'pixel');
      c.width = 9; c.height = 9;
      c.setAttribute('aria-hidden', 'true');
      const name = el('span', 'stat-name', s[0].toUpperCase() + s.slice(1));
      const word = el('span', 'stat-word');
      const bar = el('span', 'stat-bar');
      const fill = el('i');
      bar.append(fill);
      li.append(c, name, word, bar);
      box.append(li);
      this.stats[s] = { li, c, word, fill };
    }
  }

  drawMeterIcons() {
    for (const s of STATS) {
      const c = this.stats[s].c.getContext('2d');
      c.imageSmoothingEnabled = false;
      this.drawFrame(c, 'ui', `icon_${s}`, 0, 0);
    }
  }


  frame(sheet, name) { return this.atlas.json[sheet].frames[name].frame; }

  drawFrame(ctx, sheet, name, dx = 0, dy = 0, w, h, sx0 = 0, sy0 = 0) {
    const f = this.frame(sheet, name);
    ctx.drawImage(this.atlas.img[sheet], f.x + sx0, f.y + sy0, w ?? f.w, h ?? f.h, dx, dy, w ?? f.w, h ?? f.h);
  }

  render(ticks, i, state) {
    const t = ticks[i];
    if (!t) return;
    if (!this.iconsDrawn) { this.drawMeterIcons(); this.iconsDrawn = true; }
    const face = faceFor(t);
    // portrait
    const pc = document.getElementById('portrait').getContext('2d');
    pc.imageSmoothingEnabled = false;
    pc.clearRect(0, 0, 16, 16);
    if (face === 'idle') this.drawFrame(pc, 'mortimer', 'idle_0', 0, 0, 16, 16, 15, 13);
    else this.drawFrame(pc, 'feelings', `${face}_portrait`);

    const projects = projectsUpTo(ticks, i);
    const cur = [...projects].sort((a, b) => b.last - a.last)[0];
    document.getElementById('feeling').textContent = `${FACE_WORDS[face]} · mood ${Math.round(t.mood ?? 0)}`;
    let purse = `${t.coins} coins`;
    if (t.debt) purse += ` · ${t.debt} debt`;
    document.getElementById('purse').textContent = purse;
    if (cur && t.tick - cur.last < 24) purse += ` · ${KIND_WORD[cur.kind] || 'making'} ${cur.title}`;
    document.getElementById('purse-long').textContent = purse;

    // bars, drawn from Art's ui atlas: icon, frame, fill = round(56 * value / 100)
    for (const s of STATS) {
      const v = s === 'energy' || s === 'fullness' ? t[s] : t.feelings?.[s];
      const val = Math.max(0, Math.min(100, Math.round(v ?? 0)));
      const { c, label, li } = this.bars[s];
      const ctx = c.getContext('2d');
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, c.width, c.height);
      this.drawFrame(ctx, 'ui', `icon_${s}`, 0, 0);
      this.drawFrame(ctx, 'ui', 'bar_frame', 9, 0);
      const fw = Math.round(56 * val / 100);
      if (fw > 0) this.drawFrame(ctx, 'ui', `fill_${s}`, 11, 2, fw, 5);
      const name = this.atlas.json.ui.meta.stats[s].label;
      label.textContent = `${name} ${val}`;
      li.title = `${name} ${val} of 100`;
      const st = this.stats[s];
      const w = statWord(s, val);
      st.word.textContent = w;
      st.fill.style.width = `${val}%`;
      st.li.classList.toggle('low', val < 25);
      st.li.title = `${name}: ${val} of 100 (${w}). ${STAT_HELP[s]}`;
    }

    const sp = splitForDay(ticks, i);
    const tot = sp.market + sp.workshop + sp.care || 1;
    const pct = (n) => Math.round((100 * n) / tot);
    const split = document.getElementById('split');
    split.textContent = '';
    split.append('Today: ', el('b', 'm', `market ${pct(sp.market)}%`), ' · ', el('b', 'w', `workshop ${pct(sp.workshop)}%`), ' · ', el('b', 'c', `care ${pct(sp.care)}%`));

    this.renderLedger(ticks, i);
    this.renderDiary(ticks, i);
  }

  renderLedger(ticks, i) {
    const t = ticks[i];
    const due = 24 - ((t.tick + 1) % 24);
    document.getElementById('ledger-sum').textContent = `coins ${t.coins} · net worth ${t.net_worth ?? '?'} · rent due in ${due}`;
    const ol = document.getElementById('ledger-rows');
    ol.textContent = '';
    for (let k = i; k >= Math.max(0, i - 23); k--) {
      const r = ticks[k];
      const li = el('li');
      const kind = r.accepted ? (r.kind || 'none') : 'none';
      const chip = el('span', `chip ${kind}`);
      chip.title = r.accepted ? `${r.kind}` : 'refused';
      const what = el('span', r.accepted ? '' : 'refused', shortResult(r));
      const dc = r.deltas?.coins ?? 0;
      if (dc) what.append(' ', el('span', dc > 0 ? 'gain' : 'loss', `${dc > 0 ? '+' : ''}${dc}c`));
      li.append(chip, el('span', 'tk', String(r.tick)), what, el('span', 'why', r.thought ? `“${r.thought}”` : ''));
      ol.append(li);
    }
  }

  // the logbook in the corner of the world: a live feed of what he says, newest first, stamped
  // with the real time he said it (ledger field ts, when the engine writes one; else world time)
  renderLogbook(ticks, i) {
    const feed = [];
    const seen = new Set();
    for (let k = i; k >= 0 && feed.length < 30; k--) {
      const th = (ticks[k].thought || '').trim();
      if (!th) continue;
      // one of each: the same line twice is not worth a second entry
      const gist = th.toLowerCase().replace(/[^a-z ]/g, '').split(/\s+/).slice(0, 5).join(' ');
      if (seen.has(gist)) continue;
      seen.add(gist);
      feed.push(k);
    }
    const key = feed.join(',');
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
      const b = el('button', isHighlight(ticks, k) ? 'log-entry hot' : 'log-entry');
      b.type = 'button';
      b.title = `${worldClock(r)}. Go to this moment`;
      b.append(el('span', 'when', showWhen ? when : ''), el('span', 'what', r.thought));
      b.onclick = () => this.onJump?.(k);
      li.append(b);
      ol.append(li);
    }
  }

  renderDiary(ticks, i) {
    const every = document.getElementById('every')?.checked;
    const key = `${ticks.length}:${i}:${every}`;
    if (key === this.lastDiaryKey) return;
    this.lastDiaryKey = key;
    const ol = document.getElementById('diary-rows');
    ol.textContent = '';
    let shown = 0;
    for (let k = i; k >= 0 && shown < 40; k--) {
      const r = ticks[k];
      const hi = isHighlight(ticks, k);
      if (!every && !hi && !(r.world || []).length && !(r.letters || []).length) continue;
      shown += 1;
      for (const w of r.world || []) {
        const li = el('li');
        li.append(el('span', 'when', `Day ${Math.floor(w.tick / 24) + 1}, tick ${w.tick}`), el('span', 'world', w.text));
        ol.append(li);
      }
      if (!every && !hi) { addLetters(ol, r); continue; }
      const li = el('li');
      li.append(el('span', 'when', `Day ${r.day}, tick ${r.tick}`));
      li.append(el('span', '', r.thought || '(no thought given)'));
      li.append(el('span', 'res', r.project?.content ? `${shortResult(r)} “${r.project.content}”` : shortResult(r)));
      ol.append(li);
      addLetters(ol, r);
    }
  }

  // the workshop: everything at once, or one gallery: his books, his drawings, his web pages
  renderGallery(ticks, i) {
    const projects = projectsUpTo(ticks, i);
    const bar = document.getElementById('gallery-filters');
    const kinds = [['all', 'Everything'], ['write', 'Books'], ['draw', 'Drawings'], ['build_page', 'Web pages']]
      .filter(([k]) => k === 'all' || projects.some((p) => p.kind === k));
    if (!kinds.some(([k]) => k === this.galleryKind)) this.galleryKind = 'all';
    bar.textContent = '';
    bar.hidden = kinds.length <= 2;   // one kind only: nothing to choose between
    for (const [k, label] of kinds) {
      const n = k === 'all' ? projects.length : projects.filter((p) => p.kind === k).length;
      const b = el('button', 'chip', `${label} (${n})`);
      b.type = 'button';
      b.setAttribute('aria-pressed', String(k === this.galleryKind));
      b.onclick = () => { this.galleryKind = k; this.renderGallery(ticks, i); };
      bar.append(b);
    }
    const shown = this.galleryKind === 'all' ? projects : projects.filter((p) => p.kind === this.galleryKind);
    renderWorkshop(document.getElementById('gallery'), shown, this.atlas);
  }
}

function addLetters(ol, r) {
  for (const l of r.letters || []) {
    const ll = el('li');
    ll.append(el('span', 'when', `Day ${r.day}, tick ${r.tick}`), el('span', 'letter', `A letter from his creator: “${l.text ?? l}”`));
    ol.append(ll);
  }
}

export function shortResult(r) {
  const s = r.result || r.event || '';
  return s.length > 90 ? `${s.slice(0, 87)}…` : s;
}
