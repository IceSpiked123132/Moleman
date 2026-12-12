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
    this.renderMind(state, ticks, i);
  }

  // his mind (stage 3, the soul; Brain CR-18): interests, then what he holds, from beliefs down to
  // passing thoughts, each opening to how it grew; his last nights; what he let go.
  // From state.json, so it is his mind now. Everything through textContent.
  renderMind(state, ticks, i) {
    const box = document.getElementById('mind-body');
    if (!box) return;
    const soul = state?.soul || {};
    const key = JSON.stringify([state?.interests, soul.entries, soul.nights, soul.faded, soul.regard, state?.traders && Object.values(state.traders).map((t) => t?.mood)]);
    if (key === this.lastMindKey) return;
    this.lastMindKey = key;
    box.textContent = '';
    const section = (title, note) => {
      const s = el('section', 'mind-sec');
      s.append(el('h3', '', title));
      if (note) s.append(el('p', 'mind-note', note));
      box.append(s);
      return s;
    };
    // interests, and the work that feeds each one
    const ints = state?.interests || [];
    const sI = section('Interests', ints.length ? null : 'None yet. They come when he keeps going back to the same kind of work.');
    if (ints.length) {
      const ul = el('ul', 'mind-list');
      const projects = projectsUpTo(ticks, i);
      const KIND = { writing: 'write', drawing: 'draw', building: 'build_page', 'web pages': 'build_page' };
      for (const it of ints) {
        const li = el('li');
        li.append(el('b', '', it.name), el('span', 'since', ` since day ${Math.floor((it.tick ?? 0) / 24) + 1}`));
        const feed = projects.filter((p) => p.kind === KIND[it.name] || (p.title || '').toLowerCase().includes(String(it.name).toLowerCase()));
        if (feed.length) li.append(el('span', 'feeds', `: ${feed.map((p) => p.title).join(', ')}`));
        ul.append(li);
      }
      sI.append(ul);
    }
    // his neighbours (Brain CR-18 item 6): how much he likes each of them, -10 to 10, and why;
    // beside the traders, what they think of him (their mood toward him in the engine)
    const regard = soul.regard && typeof soul.regard === 'object' ? soul.regard : {};
    const ids = ['pip', 'bram', 'vole', 'landlord', 'creator'].filter((k) => regard[k]).concat(Object.keys(regard).filter((k) => !['pip', 'bram', 'vole', 'landlord', 'creator'].includes(k)));
    if (ids.length) {
      const s = section('Neighbours', 'How he feels about everyone he deals with. It moves with every deal, and fades a little each night.');
      const ul = el('ul', 'mind-list regard');
      for (const id of ids) {
        const r = regard[id] || {};
        const score = Math.max(-10, Math.min(10, Number(r.score) || 0));
        const li = el('li', score <= -3 ? 'neg' : score >= 1.5 ? 'pos' : 'mid');
        const name = id === 'creator' ? 'You, his creator' : String(r.name || id).replace(/^the /, 'The ');
        const head = el('div', 'rg-head');
        head.append(el('b', '', name), el('span', 'rg-label', ` ${r.label || ''}`));
        const bar = el('div', 'rg-bar');
        bar.title = `${score > 0 ? '+' : ''}${Math.round(score * 10) / 10} out of 10`;
        const fill = el('span', 'rg-fill');
        fill.style.width = `${Math.abs(score) * 5}%`;
        fill.style[score < 0 ? 'right' : 'left'] = '50%';
        bar.append(fill);
        const bits = [];
        if (r.why) bits.push(`"${r.why}"`);
        if (r.deals) bits.push(`${r.deals} deal${r.deals === 1 ? '' : 's'}`);
        const tr = state?.traders?.[id];
        if (tr && typeof tr.mood === 'number') bits.push(`${r.name || id} is ${tr.mood < 0.25 ? 'not speaking to him' : tr.mood >= 0.8 ? 'cheerful with him' : tr.mood >= 0.5 ? 'so-so with him' : 'grumpy with him'}`);
        li.append(head, bar);
        if (bits.length) li.append(el('span', 'since', bits.join(' · ')));
        ul.append(li);
      }
      s.append(ul);
    }
    // what he holds, by stage
    const entries = soul.entries || [];
    const SHELVES = [[4, 'Beliefs', 'Part of who he is.'], [3, 'Ideas', 'Something he means to do about it.'],
      [2, 'Notions', 'He has put it into words.'], [1, 'Lingering thoughts', 'It keeps coming back.']];
    if (!entries.length && !(soul.nights || []).length) {
      section('Thoughts', 'Nothing has stuck yet. A thought that keeps coming back day after day grows: a lingering thought, a notion, an idea, then a belief.');
    }
    for (const [stage, title, note] of SHELVES) {
      const mine = entries.filter((e) => e.stage === stage);
      if (!mine.length) continue;
      const s = section(title, note);
      const ul = el('ul', `mind-list shelf st${stage}`);
      for (const e of mine) {
        const li = el('li');
        const d = el('details');
        const sum = el('summary');
        const ico = this.mindIcon(stage);
        if (ico) sum.append(ico);
        sum.append(el('span', 'txt', e.text || ''), el('span', 'since', ` since day ${e.since ?? e.born ?? '?'}`));
        d.append(sum);
        const arc = el('ol', 'arc');
        for (const a of e.arc || []) {
          const ai = el('li');
          ai.append(el('span', 'since', `Day ${a.day}, ${STAGE_NAME[a.stage] || 'thought'}: `), el('span', '', a.text || ''));
          arc.append(ai);
        }
        if (arc.children.length) d.append(arc);
        li.append(d);
        ul.append(li);
      }
      s.append(ul);
    }
    const nights = soul.nights || [];
    if (nights.length) {
      const s = section('Last nights', 'What he thought over before sleep.');
      const ul = el('ul', 'mind-list');
      for (const n of nights.slice().reverse()) { const li = el('li'); li.append(el('span', 'since', `Day ${n.day}: `), el('span', '', n.line || '')); ul.append(li); }
      s.append(ul);
    }
    const faded = soul.faded || [];
    if (faded.length) {
      const s = section('Let go', null);
      const ul = el('ul', 'mind-list faded');
      for (const f of faded.slice().reverse()) { const li = el('li'); li.append(el('span', 'txt', f.text || ''), el('span', 'since', ` day ${f.day}, ${f.why || 'let go'}`)); ul.append(li); }
      s.append(ul);
    }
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
      const chip = el('span', `kind-dot ${kind}`);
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
  // Reading only: a thought is not a link back in time. "Show older thoughts" at the bottom
  // lets more of them in, 30 at a time, and lets the logbook grow taller.
  renderLogbook(ticks, i) {
    this.logLimit = this.logLimit || 30;
    const feed = [];
    const seen = new Set();
    let more = false;
    for (let k = i; k >= 0; k--) {
      const th = (ticks[k].thought || '').trim();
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
      b.title = worldClock(r);
      b.append(el('span', 'when', showWhen ? when : ''), el('span', 'what', r.thought));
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
      const night = r.soul?.night;
      if (!every && !hi && !(r.world || []).length && !(r.letters || []).length && !night) continue;
      shown += 1;
      for (const w of r.world || []) {
        const li = el('li');
        li.append(el('span', 'when', `Day ${Math.floor(w.tick / 24) + 1}, tick ${w.tick}`), el('span', 'world', w.text));
        ol.append(li);
      }
      if (night) {
        const li = el('li', 'night');
        li.append(el('span', 'when', `Day ${r.soul.day ?? r.day}, night`), el('span', 'nightline', night));
        ol.append(li);
      }
      if (!every && !hi) { addLetters(ol, r); continue; }
      const li = el('li');
      li.append(el('span', 'when', `Day ${r.day}, tick ${r.tick}`));
      // a plan's later steps carry no thought of their own (the engine writes a placeholder)
      li.append(el('span', '', r.plan ? '(carrying on with his plan)' : r.thought || '(no thought given)'));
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

const STAGE_KEY = { 1: 'lingering', 2: 'notion', 3: 'idea', 4: 'belief' };
const STAGE_NAME = { 1: 'a lingering thought', 2: 'a notion', 3: 'an idea', 4: 'a belief' };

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
