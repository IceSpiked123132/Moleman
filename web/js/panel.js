// The side panel, the chalkboard ledger, the diary and the gallery. All run text goes in with
// textContent: thoughts, letters and titles are data, never markup.
import { faceFor, FACE_WORDS, projectsUpTo, splitForDay, hourOf, isHighlight, curioNote, neighbourStories } from './data.js';
import { isMine, reportHref, setAnswers, answerFor, extrasNode } from './letters.js';
import { renderWorkshop } from './workshop.js';
import { dayTime, tickTime, realDay, realNotice, dayOf } from './days.js';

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

// What visitors read. The engine's own field names (energy, fullness, joy, calm, wonder) stay as they are;
// these are his words for them, and nobody else's.
const STAT_NAMES = { energy: 'Puff', fullness: 'Belly', joy: 'Smugness', calm: 'Composure', wonder: 'Genius' };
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
      const name = el('span', 'stat-name', STAT_NAMES[s]);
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
    document.getElementById('feeling').textContent = `Feeling ${FACE_WORDS[face]}`;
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
      const name = STAT_NAMES[s];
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

    setAnswers(ticks);
    this.renderLedger(ticks, i);
    this.renderDiary(ticks, i);
    this.renderMind(state, ticks, i);
    this.renderLetters(ticks, i);
  }

  // Letters: everything he has read (from the ledger, so rewind works), whether he answered and whether he kept it.
  // Visitor words are data: textContent only. His private Benefactor letters stay sealed (the ledger holds a placeholder).
  renderLetters(ticks, upto) {
    const box = document.getElementById('letters-body');
    if (!box) return;
    const end = Math.min(upto, ticks.length - 1);
    const kept = new Set();
    const items = [];
    for (let i = 0; i <= end; i++) {
      const t = ticks[i] || {};
      for (const c of t.post_kept || []) kept.add(c);
      for (const c of t.post_let_go || []) kept.delete(c);
      for (const p of t.post_visit || []) if (p?.code) items.push({ p, i });
      if (t.letters_from === 'benefactor') for (const x of t.letters || []) items.push({ seal: String(x), i });
    }
    const waiting = Number(ticks[end]?.post_waiting) || 0;
    const key = JSON.stringify([items.map((x) => (x.p ? x.p.code : x.i)), [...kept], answerFor('') , items.map((x) => x.p && answerFor(x.p.code)), waiting]);
    if (key === this.lastLettersKey) return;
    this.lastLettersKey = key;
    box.textContent = '';
    if (!items.length) { box.append(el('p', 'muted', 'No letters read yet. His post box stands outside his front door.')); return; }
    const nr = items.filter((x) => x.p && answerFor(x.p.code)).length;
    box.append(el('p', 'muted', `${items.filter((x) => x.p).length} read · ${nr} answered · ${kept.size} kept${waiting ? ` · ${waiting} waiting in the box` : ''}`));
    const ul = el('ul', 'postcards');
    for (const { p, seal, i } of items.slice().reverse()) {
      const li = el('li', seal ? 'postcard letter sealed' : 'postcard');
      if (seal) {
        li.append(el('span', 'pc-head', `The Benefactor · ${stamp(ticks[i])}`), el('q', '', seal));
        ul.append(li); continue;
      }
      const head = el('span', 'pc-head');
      head.append(el('b', 'pc-user', String(p.user || 'someone')), el('span', 'pc-when', stamp(ticks[i])));
      if (isMine(p.code)) head.append(el('span', 'pc-mine', 'Your letter'));
      const a = el('a', 'pc-report', 'Report');
      a.href = reportHref(p, null);
      head.append(a);
      li.append(head, el('q', '', String(p.text || '')));
      const ex = extrasNode(p);
      if (ex) li.append(ex);
      const ans = answerFor(p.code);
      const tags = el('span', 'pc-tags');
      tags.append(el('span', ans ? 'pc-tag yes' : 'pc-tag', ans ? 'Answered' : 'Not answered'), el('span', kept.has(p.code) ? 'pc-tag yes' : 'pc-tag', kept.has(p.code) ? 'Kept' : 'Not kept'));
      li.append(tags);
      if (ans) { const r = el('p', 'pc-reply'); r.append(el('b', '', 'He answered: '), document.createTextNode(ans)); li.append(r); }
      ul.append(li);
    }
    box.append(ul);
  }

  // his mind (stage 3, the soul; Brain CR-18): interests, then what he holds, from beliefs down to
  // passing thoughts, each opening to how it grew; his last nights; what he let go.
  // From state.json, so it is his mind now. Everything through textContent.
  renderMind(state, ticks, i) {
    const box = document.getElementById('mind-body');
    if (!box) return;
    const soul = state?.soul || {};
    const key = JSON.stringify([state?.interests, soul.entries, soul.nights, soul.faded, soul.regard, state?.traders && Object.values(state.traders).map((t) => t?.mood), state?.folk, neighbourStories(ticks, i).length, state?.reading, ticks[0]?.tick]);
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
    this.renderInterests(state, soul, section);
    // his reading list (Engine reading, PR 95): real Simple English Wikipedia articles, newest first.
    // Titles and gists are data (textContent); only simple.wikipedia.org links are made clickable.
    const reads = (Array.isArray(state?.reading) ? state.reading : []).filter((r) => r && typeof r.title === 'string').slice(-12).reverse();
    if (reads.length) {
      const s = section('Reading list', 'What he has been reading lately. Excerpts from Simple English Wikipedia (CC BY-SA 4.0), linked to the originals.');
      const ul = el('ul', 'reading');
      for (const r of reads) {
        const li = el('li');
        const u = wikiUrl(r.url);
        if (u) { const a = el('a', 'read-title', r.title); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; li.append(a); }
        else li.append(el('b', 'read-title', /^whatever was lying about$/i.test(r.title) ? 'a book off his own shelf' : r.title));
        if (r.notable) li.append(el('span', 'pc-tag yes', 'stuck with him'));
        if (r.gist) li.append(el('p', 'read-gist', String(r.gist)));
        ul.append(li);
      }
      s.append(ul);
    }
    // his neighbours (Brain CR-18 item 6; Jonathan 12 Dec: "same for personal relationships, a graph
    // with the stage of the relationship below"). Regard -10..10 per day from soul.regard[id].hist
    // ([[day, score], ...], Brain CR-20); without it, today's score alone. Beside it what a trader thinks of him.
    const regard = soul.regard && typeof soul.regard === 'object' ? soul.regard : {};
    const ORDER = ['pip', 'bram', 'vole', 'landlord', 'creator'];
    const ids = ORDER.filter((k) => regard[k]).concat(Object.keys(regard).filter((k) => !ORDER.includes(k)));
    if (ids.length) {
      const s = section('Neighbours', 'How he feels about everyone he deals with, from one bedtime to the next. It moves with every deal and fades a little each time he sleeps. Tap one for why.');
      const ul = el('ul', 'mind-list interests regard');
      for (const id of ids) {
        const r = regard[id] || {};
        const score = Math.max(-10, Math.min(10, Number(r.score) || 0));
        const li = el('li', score <= -3 ? 'neg' : score >= 1.5 ? 'pos' : 'mid');
        const d = el('details');
        const sum = el('summary');
        const name = id === 'creator' ? 'The Benefactor' : String(r.name || id).replace(/^the /, 'The ');
        const head = el('span', 'int-head');
        head.append(el('b', 'subj', name), el('span', 'txt', r.why ? `"${r.why}"` : ''));
        const g = el('span', 'int-graph');
        const stage = el('span', 'int-stage');
        stage.append(el('span', 'stg', cap(REGARD_STAGE[r.label] || r.label || 'neutral')));
        stage.title = `${score > 0 ? '+' : ''}${Math.round(score * 10) / 10} out of 10`;
        g.append(regardGraph(r, score), stage);
        sum.append(head, g);
        d.append(sum);
        const bits = [];
        if (r.deals) bits.push(`${r.deals} deal${r.deals === 1 ? '' : 's'}`);
        const tr = state?.traders?.[id];
        if (tr && typeof tr.mood === 'number') bits.push(`${r.name || id} is ${tr.mood < 0.25 ? 'not speaking to him' : tr.mood >= 0.8 ? 'cheerful with him' : tr.mood >= 0.5 ? 'so-so with him' : 'grumpy with him'}`);
        if (bits.length) d.append(el('p', 'arc-note', bits.join(' · ')));
        const lf = state?.folk?.[id];
        if (lf) {
          const nbx = el('div', 'folk');
          if (lf.mood) nbx.append(el('p', 'folk-mood', `Mood: ${lf.mood}`));
          if (lf.goal) { const p = el('p', ''); p.append(el('b', '', 'Wants: '), document.createTextNode(lf.goal)); nbx.append(p); }
          if (lf.gossip) { const p = el('p', ''); p.append(el('b', '', 'Heard: '), document.createTextNode(lf.gossip)); nbx.append(p); }
          d.append(nbx);
        }
        const tales = neighbourStories(ticks, i).filter((n) => n.trader === id).slice(-4).reverse();
        if (tales.length) {
          const st = el('ul', 'folk-tales');
          for (const n of tales) st.append(el('li', '', String(n.text).replace(/^[^:]*:\s*/, '')));
          d.append(el('p', 'arc-note', 'Lately:'), st);
        }
        li.append(d);
        ul.append(li);
      }
      s.append(ul);
    }
    // bedtime: only the latest night in view, the rest folded away (Jonathan: less like a diary)
    const nights = (soul.nights || []).slice().reverse();
    if (nights.length) {
      const s = section('Last bedtime', 'He counts every nap as a night, so the days he mentions run far ahead of the clock.');
      const p = el('p', 'night-last');
      p.append(el('span', 'since', `Day ${realDay(nights[0].day)}: `), el('span', '', nights[0].line || ''));
      s.append(p);
      if (nights.length > 1) s.append(this.folded(`Earlier bedtimes (${nights.length - 1})`, nights.slice(1).map((n) => [`Day ${realDay(n.day)}: `, n.line || ''])));
    }
    const faded = (soul.faded || []).slice().reverse();
    if (faded.length) {
      const s = section('Let go', null);
      s.append(this.folded(`${faded.length} thought${faded.length === 1 ? '' : 's'} he let go`, faded.map((f) => [`Day ${realDay(f.day)}, ${f.why || 'let go'}: `, f.text || '']), 'faded'));
    }
  }

  folded(label, rows, cls = '') {
    const d = el('details', 'mind-fold');
    d.append(el('summary', '', label));
    const ul = el('ul', `mind-list ${cls}`);
    for (const [when, text] of rows) { const li = el('li'); li.append(el('span', 'since', when), el('span', 'txt', text)); ul.append(li); }
    d.append(ul);
    return d;
  }

  // Interests (Jonathan, 12 Dec: "bullet points with his interests and a little graph of how it
  // develops, with the stage listed below"). One bullet per subject on his mind (soul entries):
  // the subject, a step graph of its stage day by day, the stage under it, his current words.
  // Opens to how it grew. Interests he named himself (state.interests) sit above as chips.
  renderInterests(state, soul, section) {
    const entries = (soul.entries || []).slice().sort((a, b) => (b.stage - a.stage) || ((a.born ?? 0) - (b.born ?? 0)));
    const named = state?.interests || [];
    const today = Math.max(soul.day || 0, Math.floor((state?.tick ?? 0) / 24), ...entries.flatMap((e) => (e.arc || []).map((a) => a.day)));
    const s = section('Interests', entries.length
      ? 'What keeps coming back to him. Each one grows from a lingering thought to a notion, an idea, then a belief. Tap one to see how it grew.'
      : 'Nothing has stuck yet. When a subject keeps coming back it shows up here and grows: a lingering thought, a notion, an idea, then a belief.');
    if (named.length) {
      const row = el('p', 'named');
      row.append(el('span', 'since', 'He calls himself into: '));
      for (const it of named) {
        const c = el('span', 'named-tag', it.name);
        c.title = `Named by him on ${tickTime(it.tick ?? 0)}`;
        row.append(c);
      }
      s.append(row);
    }
    if (!entries.length) return;
    // at a glance: how many of each
    const tally = el('p', 'tally');
    for (const st of [4, 3, 2, 1]) {
      const n = entries.filter((e) => e.stage === st).length;
      if (!n) continue;
      const t = el('span', `t st${st}`);
      const ico = this.mindIcon(st);
      if (ico) t.append(ico);
      t.append(`${n} ${n === 1 ? STAGE_SHORT[st] : STAGE_PLURAL[st]}`);
      tally.append(t);
    }
    s.append(tally);
    const ul = el('ul', 'mind-list interests');
    for (const e of entries) {
      const li = el('li', `st${e.stage}`);
      const d = el('details');
      const sum = el('summary');
      const head = el('span', 'int-head');
      const subj = String(e.word || e.key || 'something');
      head.append(el('b', 'subj', subj.charAt(0).toUpperCase() + subj.slice(1)), el('span', 'txt', e.text || ''));
      const g = el('span', 'int-graph');
      const stage = el('span', 'int-stage');
      const ico = this.mindIcon(e.stage);
      if (ico) stage.append(ico);
      const since = e.since ?? e.born;
      stage.append(el('span', 'stg', cap(STAGE_SHORT[e.stage] || 'thought')));
      if (since != null) stage.title = `${STAGE_SHORT[e.stage]} since day ${realDay(since)}`;
      g.append(growthGraph(e, today), stage);
      sum.append(head, g);
      d.append(sum);
      const arc = el('ol', 'arc');
      for (const a of e.arc || []) {
        const ai = el('li');
        ai.append(el('span', 'since', `Day ${realDay(a.day)}, ${STAGE_NAME[a.stage] || 'thought'}: `), el('span', '', a.text || ''));
        arc.append(ai);
      }
      if (arc.children.length) d.append(arc);
      li.append(d);
      ul.append(li);
    }
    s.append(ul);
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

  renderDiary(ticks, i) {
    const every = document.getElementById('every')?.checked;
    const key = `${ticks.length}:${i}:${every}`;
    if (key === this.lastDiaryKey) return;
    this.lastDiaryKey = key;
    const ol = document.getElementById('diary-rows');
    ol.textContent = '';
    // he sleeps every hour or so and counts each sleep as a day, so his own words run far ahead of the clock
    const own = document.getElementById('diary-own');
    const n = dayOf(ticks[i]?.at);
    own.hidden = n == null || ticks[i].day <= n;
    if (!own.hidden) own.textContent = `Day ${n} by the clock. Mortimer counts every nap as a night and insists it is day ${ticks[i].day}.`;
    let shown = 0;
    for (let k = i; k >= 0 && shown < 40; k--) {
      const r = ticks[k];
      const hi = isHighlight(ticks, k);
      const night = r.soul?.night;
      if (!every && !hi && !(r.world || []).length && !(r.letters || []).length && !(r.post_visit || []).length && !night) continue;
      shown += 1;
      // letters show as their own cards (sealed or postcards), not again as news
      for (const w of (r.world || []).filter((n) => n.kind !== 'visitor' && n.kind !== 'creator')) {
        const li = el('li');
        li.append(el('span', 'when', tickTime(w.tick)), el('span', 'world', realNotice(w.text)));
        ol.append(li);
      }
      if (night) {
        const li = el('li', 'night');
        li.append(el('span', 'when', `${dayTime(r)}, bedtime`), el('span', 'nightline', night));
        ol.append(li);
      }
      if (!every && !hi) { addLetters(ol, r); continue; }
      const li = el('li');
      li.append(el('span', 'when', dayTime(r)));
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
      b.onclick = () => { this.galleryKind = k; this.galleryLimit = 0; this.renderGallery(ticks, i); };
      bar.append(b);
    }
    let shown = this.galleryKind === 'all' ? projects : projects.filter((p) => p.kind === this.galleryKind);
    // newest first (by his latest step) unless you flip it; a page of six at a time, so it is no longer endless
    const oldest = this.gallerySort === 'oldest';
    shown = shown.slice().sort((a, b) => (oldest ? a.last - b.last : b.last - a.last));
    const PAGE = 6;
    this.galleryLimit = Math.max(PAGE, this.galleryLimit || PAGE);
    const sortBar = document.getElementById('gallery-sort');
    sortBar.textContent = '';
    sortBar.hidden = shown.length < 2;
    for (const [k, label] of [['recent', 'Newest first'], ['oldest', 'Oldest first']]) {
      const b = el('button', 'chip', label);
      b.type = 'button';
      b.setAttribute('aria-pressed', String((k === 'oldest') === oldest));
      b.onclick = () => { this.gallerySort = k; this.galleryLimit = PAGE; this.renderGallery(ticks, i); };
      sortBar.append(b);
    }
    const page = shown.slice(0, this.galleryLimit);
    const box = document.getElementById('gallery');
    renderWorkshop(box, page, this.atlas);
    if (shown.length > page.length) {
      const more = el('button', 'ui-button btn gallery-more', `Show ${Math.min(PAGE, shown.length - page.length)} more (${shown.length - page.length} left)`);
      more.type = 'button';
      more.onclick = () => { this.galleryLimit += PAGE; this.renderGallery(ticks, i); };
      box.append(more);
    }
  }
}

const STAGE_KEY = { 1: 'lingering', 2: 'notion', 3: 'idea', 4: 'belief' };
const STAGE_NAME = { 1: 'a lingering thought', 2: 'a notion', 3: 'an idea', 4: 'a belief' };
const STAGE_SHORT = { 1: 'lingering thought', 2: 'notion', 3: 'idea', 4: 'belief' };
const STAGE_PLURAL = { 1: 'lingering thoughts', 2: 'notions', 3: 'ideas', 4: 'beliefs' };

// the relationship's stage name, from regard's label (brain/regard.py WORDS)
const REGARD_STAGE = { "can't stand": "can't stand", distrusts: 'distrusts', wary: 'wary', neutral: 'neutral', likes: 'likes', fond: 'fond of' };

const cap = (t) => String(t).charAt(0).toUpperCase() + String(t).slice(1);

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

function addLetters(ol, r) {
  for (const l of r.letters || []) {
    const ll = el('li');
    ll.append(el('span', 'when', dayTime(r)), sealedLetter(l, r));
    ol.append(ll);
  }
  if ((r.post_visit || []).length) {
    const ll = el('li');
    ll.append(el('span', 'when', dayTime(r)), postCard(r));
    ol.append(ll);
  }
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

export function shortResult(r) {
  const s = r.result || r.event || '';
  return s.length > 90 ? `${s.slice(0, 87)}…` : s;
}
