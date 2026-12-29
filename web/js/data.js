// Reads a run folder: ledger.jsonl and state.json (CONTRACTS.md v1). Nothing else.
// Every string from the run (thoughts, letters, titles) is data: the panel only ever
// puts it on the page with textContent, never as HTML.

export const CONTRACT_VERSION = 1;

export function runConfig(search = location.search) {
  const p = new URLSearchParams(search);
  const auto = !p.get('run') && !p.get('src');
  const run = (p.get('run') || 'demo').replace(/[^A-Za-z0-9_.-]/g, '');
  // ?src= points at any folder that holds ledger.jsonl and state.json (another host, later a feed)
  let base = p.get('src');
  if (!base) base = run === 'demo' ? 'demo/' : `../runs/${run}/`;
  if (!base.endsWith('/')) base += '/';
  // new lines come in bursts every ~16 minutes; the page spreads them out itself, so a check every 30 s is plenty
  const poll = Math.max(2, Number(p.get('poll')) || 30);
  // ?spread=<seconds> between the ticks of a burst (default 300: runs come every ~16 min with 6 ticks, the page shrinks the gap to fit;
  // 0 = play a burst at once)
  const sp = Number(p.get('spread'));
  const spread = Number.isFinite(sp) && p.get('spread') !== null ? Math.max(0, sp) : 300;
  return { run, base, poll, start: p.get('t'), auto, spread };
}

// With no ?run or ?src, open the newest run Ops has published (ops/published/index.json),
// else the demo. Only a plain folder name from the index is accepted.
export async function resolveLatest(cfg) {
  if (!cfg.auto) return cfg;
  try {
    const r = await fetch(`../ops/published/index.json?_=${Date.now()}`, { cache: 'no-store' });
    if (!r.ok) return cfg;
    const idx = await r.json();
    const name = String(idx.latest || '');
    if (!/^[A-Za-z0-9_.-]+$/.test(name) || name.startsWith('.')) return cfg;
    return { ...cfg, run: name, base: `../ops/published/${name}/`, published: true };
  } catch { return cfg; }
}

export function parseLedger(text) {
  const out = [];
  const lines = text.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (!line) continue;
    try {
      out.push(JSON.parse(line));
    } catch (e) {
      // the engine may be halfway through writing the last line; anything else is skipped
      if (i < lines.length - 1) console.warn('ledger: skipped a bad line', i + 1);
    }
  }
  return out;
}

export class RunSource {
  constructor(base) {
    this.base = base;
    this.ticks = [];
    this.state = null;
    this.listeners = [];
    this.lastSize = -1;
  }

  // 'no-cache' asks the host whether the file changed (ETag) and reuses the copy we have when it did not:
  // a poll of an unchanged ledger costs a few hundred bytes, not the whole file (it grows ~400 KB a day)
  async fetchText(name) {
    const r = await fetch(this.base + name, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
    return r.text();
  }

  async load() {
    const text = await this.fetchText('ledger.jsonl');
    this.ticks = parseLedger(text);
    this.lastSize = text.length;
    try { this.state = JSON.parse(await this.fetchText('state.json')); } catch { this.state = null; }
    // Ops may publish only his last few days in ledger.jsonl, with his whole life in ledger-all.jsonl
    // and totals.json beside it (Ops PR 62). Older runs have neither: then ledger.jsonl is everything.
    try { this.totals = JSON.parse(await this.fetchText('totals.json')); } catch { this.totals = null; }
    return this.ticks;
  }

  // The rest of his life, after the page is up: prepends the older lines from the full ledger so the
  // workshop, the tunnels and Moments see everything. Calls the listeners with { prepended: n }.
  async backfill() {
    const full = this.totals?.full_ledger;
    if (!full || !/^[A-Za-z0-9_.-]+$/.test(full) || !this.ticks.length) return 0;
    let older;
    try { older = parseLedger(await this.fetchText(full)); } catch { return 0; }
    const first = this.ticks[0].tick;
    const add = older.filter((t) => t.tick < first);
    if (!add.length) return 0;
    this.ticks = [...add, ...this.ticks];
    this.listeners.forEach((f) => f(0, add.length));
    return add.length;
  }

  // Polls for new ledger lines, matched by tick: the published window may slide forward (its first
  // lines drop off), which is not a new life. A run that starts again (--fresh) goes back in ticks: we reload.
  async poll() {
    let text;
    try { text = await this.fetchText('ledger.jsonl'); } catch { return 0; }
    if (text.length === this.lastSize) return 0;
    const all = parseLedger(text);
    this.lastSize = text.length;
    if (!all.length) return 0;
    const last = this.ticks[this.ticks.length - 1];
    let added = 0;
    if (!last || all[all.length - 1].tick < last.tick || (all[0].tick === 0 && this.ticks[0]?.tick > 0 && all.length < this.ticks.length)) {
      this.ticks = all;
      added = -1;
    } else {
      const fresh = all.filter((t) => t.tick > last.tick);
      for (const t of fresh) this.ticks.push(t);
      added = fresh.length;
    }
    if (added) {
      try { this.state = JSON.parse(await this.fetchText('state.json')); } catch { /* keep the old one */ }
      try { this.totals = JSON.parse(await this.fetchText('totals.json')); } catch { /* keep */ }
      this.listeners.forEach((f) => f(added));
    }
    return added;
  }

  onChange(f) { this.listeners.push(f); }
}

// ---- live pacing: the engine writes a burst of ticks at once (say 6 an hour). The page lets them
// out one at a time, spread over the gap to the next burst, so he lives through the hour instead
// of doing six things in a minute and then lying still. t.at = when this page plays the tick (ms).
// Lines without ts (older runs) play as soon as they are reached. spreadMs 0 turns it off.
export function pace(ticks, spreadMs) {
  const tsOf = (t) => { const d = t.ts == null ? NaN : new Date(typeof t.ts === 'number' ? t.ts * 1000 : t.ts).getTime(); return d; };
  let b = 0;
  while (b < ticks.length) {
    const t0 = tsOf(ticks[b]);
    let e = b + 1;
    while (e < ticks.length && Number.isFinite(t0) && Math.abs(tsOf(ticks[e]) - tsOf(ticks[e - 1])) < 120000) e++;
    const next = e < ticks.length ? tsOf(ticks[e]) : NaN;
    const n = e - b;
    const gap = !spreadMs || !Number.isFinite(t0) ? 0
      : Math.min(spreadMs, Number.isFinite(next) ? Math.max(0, next - t0) / n : spreadMs);
    for (let k = b; k < e; k++) ticks[k].at = Number.isFinite(t0) ? t0 + (k - b) * gap : null;
    b = e;
  }
  return ticks;
}

// the last tick this page may play now
export function released(ticks, now = Date.now()) {
  let i = ticks.length - 1;
  while (i > 0 && ticks[i].at != null && ticks[i].at > now) i--;
  return i;
}

// ---- derived views, all computed from ledger lines up to index i ----

export function faceFor(t) {
  const f = t.feelings || {};
  if ((t.fullness ?? 100) < 30) return 'hungry';
  if ((f.calm ?? 50) < 30) return 'rattled';
  if ((f.wonder ?? 50) < 20) return 'flat';
  const top = ['joy', 'calm', 'wonder'].filter((k) => (f[k] ?? 0) >= 60).sort((a, b) => f[b] - f[a])[0];
  return top || 'idle';
}

export const FACE_WORDS = {
  joy: 'smug', calm: 'serene', wonder: 'inspired', rattled: 'rattled',
  flat: 'uninspired', hungry: 'hungry', idle: 'fine',
};

// What visitors read. The engine's own field names (energy, fullness, joy, calm, wonder) stay as they are;
// these are his words for them, and nobody else's.
export const STAT_NAMES = { energy: 'Puff', fullness: 'Belly', joy: 'Smugness', calm: 'Composure', wonder: 'Genius' };
// the same in the engine's result lines: "Rested in the burrow (+40 energy)" reads "(+40 puff)".
// What a thing cost him, "(-2 energy)", is bookkeeping and is left out (old ledger lines included).
export function ownWords(text) {
  return String(text || '').replace(/ \(-\d+ energy\)/g, '').replace(/(\d|\bextra) (energy|fullness|joy|calm|wonder)\b/g, (_, n, s) => `${n} ${STAT_NAMES[s].toLowerCase()}`);
}

// a result line as a person would say it: no step numbers, no sums in brackets, no trader's speech
const DID = { Write: ['Wrote', 'Started writing'], Draw: ['Drew', 'Started drawing'], 'Build page': ['Built', 'Started building'] };
export function plainResult(r) {
  const s = String(r?.result || r?.event || '');
  let m = /^Started a new (write|draw|build page) project, "(.+?)"(?: \(|\.)/.exec(s);
  if (m) return `${DID[m[1][0].toUpperCase() + m[1].slice(1)][1]} “${m[2]}”`;
  m = /^(Write|Draw|Build page): step \d+ of "(.+?)"\.(?: Finished (\w+ \d+)!)?( That finishes)?/.exec(s);
  if (m) return m[3] ? `Finished ${m[3]} of “${m[2]}”${m[4] ? ', the last one' : ''}` : `${DID[m[1]][0]} a bit more of “${m[2]}”`;
  const out = ownWords(s.replace(/ (?:Pip|Bram|Madame Vole) says: ".*$/, '').replace(/ \([^()]*coins?\)/g, '').replace(/: [+-]\d+ coins, commission filled/, ', as ordered'));
  return out.length > 130 ? `${out.slice(0, 127)}…` : out;
}

// Everything that moved his purse up to tick i, newest first: {k, c, text}. What an action earned or cost is in its
// deltas; the rest (rent, the landlord, the Benefactor) shows as the purse changing between two ticks, and the
// news of the tick before says why.
export function coinMoves(ticks, i) {
  const out = [];
  for (let k = Math.min(i, ticks.length - 1); k >= 0; k--) {
    const t = ticks[k], own = t.deltas?.coins || 0;
    if (own) out.push({ k, c: own, text: plainResult(t) });
    const rest = k > 0 ? Math.round((t.coins - ticks[k - 1].coins - own) * 100) / 100 : 0;
    if (!rest) continue;
    const news = [...(ticks[k - 1].world || []), ...(t.world || [])].find((w) => /^(rent_|benefactor)/.test(w.kind || '') && w.kind !== 'rent_warning');
    out.push({ k, c: rest, text: news?.kind === 'rent_paid' ? 'Rent' : news ? String(news.text || '').split(/[.:] /)[0] : 'Loose change', rent: news?.kind === 'rent_paid' });
  }
  return out;
}

export function projectsUpTo(ticks, i) {
  const map = new Map();
  for (let k = 0; k <= i && k < ticks.length; k++) {
    const p = ticks[k].project;
    if (!p || !ticks[k].accepted) continue;
    // his projects are numbered in order: a number that starts over as something else means the works
    // from there on were taken back, so they leave the shelf too
    const old = map.get(p.id);
    if (old && p.title && (old.kind !== p.kind || old.title !== p.title)) for (const id of [...map.keys()]) if (id >= p.id) map.delete(id);
    const cur = map.get(p.id) || { id: p.id, kind: p.kind, title: p.title, steps: 0, milestones: 0, lines: [], started: ticks[k].tick, last: ticks[k].tick };
    cur.title = p.title || cur.title;
    cur.steps = p.steps ?? cur.steps + 1;
    cur.last = ticks[k].tick;
    // strokes (a drawing step) and block (a page step): CONTRACTS.md v1, section 4
    const strokes = Array.isArray(p.strokes) && p.strokes.length ? p.strokes : null;
    const block = p.block && typeof p.block === 'object' ? [p.block] : null;
    // the last piece of a work says project_done instead of project_milestone
    const milestone = ticks[k].event === 'project_milestone' || ticks[k].event === 'project_done' || !!p.finished;
    // a finished piece always counts, even on a step with no note, strokes or block
    if (p.content || strokes || block || milestone) {
      const fin = p.finished && typeof p.finished === 'object' ? p.finished : null;
      cur.lines.push({ tick: ticks[k].tick, text: p.content || '', milestone, shapes: strokes, blocks: block,
        final: fin && Array.isArray(fin.strokes) && fin.strokes.length ? fin.strokes : null,
        finalBlocks: fin && Array.isArray(fin.blocks) && fin.blocks.length ? fin.blocks : null });
    }
    if (ticks[k].event === 'project_milestone' || ticks[k].event === 'project_done') cur.milestones += 1;
    map.set(p.id, cur);
  }
  return [...map.values()];
}

export function splitForDay(ticks, i) {
  const t = ticks[i];
  const c = { market: 0, workshop: 0, care: 0 };
  // today is the real day (runs without real times: his game day)
  const from = t?.at == null ? null : new Date(t.at).setHours(0, 0, 0, 0);
  for (let k = i; k >= 0 && (from == null ? ticks[k].day === t.day : ticks[k].at >= from); k--) {
    if (ticks[k].kind in c) c[ticks[k].kind] += 1;
  }
  return c;
}

export function hourOf(t) { return ((t.tick % 24) + 24) % 24; }

// Is this tick worth a thought bubble? Routine trades and "Back to digging" are not;
// milestones, letters, refusals, rare finds, big mood swings and fresh phrasing are.
const LOUD = new Set(['project_milestone', 'found_rare', 'cave_in', 'haggle_refused', 'sold_at_loss', 'found_nothing',
  'refused_invalid', 'refused_tired', 'refused_no_food', 'refused_mood', 'refused_grudge']);

export function interest(ticks, i) {
  const t = ticks[i];
  const th = (t.thought || '').trim();
  if (th.length < 12) return 0;
  let s = 0;
  if (LOUD.has(t.event)) s += 3;
  if ((t.letters || []).length || (t.post_visit || []).length) s += 3;
  if ((t.world || []).some((w) => w.kind === 'rent_short')) s += 2;
  if (t.interest) s += 3;
  if (Math.abs(t.mood_delta || 0) >= 2) s += 1;
  const opener = th.toLowerCase().split(/\s+/).slice(0, 3).join(' ');
  let fresh = true;
  for (let k = Math.max(0, i - 12); k < i; k++) {
    if ((ticks[k].thought || '').toLowerCase().split(/\s+/).slice(0, 3).join(' ') === opener) { fresh = false; break; }
  }
  if (fresh) s += 2;
  if (th.length >= 45) s += 1;
  if (/^(back to|bored of)/i.test(th)) s -= 2;
  return s;
}

export function isHighlight(ticks, i) {
  const t = ticks[i];
  if ((t.thought || '').trim().length < 12) return false;
  if ((t.letters || []).length || (t.post_visit || []).length || t.interest || LOUD.has(t.event)) return true;
  return interest(ticks, i) >= 3;
}

// Rare goods in the logbook (CR-22): whether a curio was kept or let go, and the trader's orders.
// One short line per tick, or null. Built from the ledger line only (action, event, result, world news).
const CURIO = new Set(['fossil', 'crystal', 'trinket', 'jewel']);
const WHO = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole' };
export function curioNote(t) {
  if (!t) return null;
  const a = t.action || {};
  const g = a.good || a.recipe;
  if (t.accepted && t.event === 'commission_filled') return { kind: 'sold', text: ownWords(t.result || 'Commission filled.') };
  if (t.accepted && CURIO.has(g)) {
    const q = a.qty > 1 ? `${a.qty} ${g}s` : `the ${g}`;
    if (a.action === 'sell') return { kind: 'sold', text: `Let ${q} go to ${WHO[a.trader] || a.trader}.` };
    if (a.action === 'buy') return { kind: 'kept', text: `Bought ${a.qty > 1 ? `${a.qty} ${g}s` : `a ${g}`} from ${WHO[a.trader] || a.trader}, for the shelf.` };
    if (a.action === 'craft') return { kind: 'kept', text: `Made a ${g}. Onto the shelf it goes.` };
  }
  if (t.accepted && (t.event === 'bone_set' || t.event === 'skeleton_done')) return { kind: 'kept', text: ownWords(t.result || 'A fossil set into the giant skeleton.') };
  if (t.accepted && t.event === 'skeleton_sold') return { kind: 'sold', text: ownWords(t.result || 'The skeleton went to Madame Vole.') };
  if (t.accepted && t.event === 'bottle_fetched') return { kind: 'kept', text: ownWords(t.result || "Fished today's bottle out of the Deep Stream.") };
  if (t.accepted && t.event === 'found_rare') {
    const found = ['fossil', 'crystal'].filter((x) => new RegExp(`\\b${x}`, 'i').test(t.result || ''));
    if (found.length) return { kind: 'kept', text: `Found a ${found.join(' and a ')}. Kept for the shelf.` };
  }
  for (const n of t.world || []) {
    if (n.kind === 'commission' || n.kind === 'commission_missed') return { kind: n.kind === 'commission' ? 'order' : 'missed', text: n.text };
  }
  return null;
}

// The neighbours' own stories (ledger `world` news of kind "neighbour", one every ~3 h per neighbour).
// Not all of them are worth the logbook: per neighbour per day the longest one (the fullest story) goes in,
// so about three a day. Rewind-safe: scans ticks 0..upto. Returns [{k, tick, trader, text}], oldest first.
export function neighbourStories(ticks, upto) {
  const best = new Map();
  for (let k = 0; k <= Math.min(upto, ticks.length - 1); k++) {
    for (const w of ticks[k].world || []) {
      if (w?.kind !== 'neighbour' || typeof w.text !== 'string' || !w.text.trim()) continue;
      const key = `${Math.floor((w.tick ?? ticks[k].tick ?? 0) / 24)}:${w.trader || ''}`;
      const cur = best.get(key);
      if (!cur || w.text.length > cur.text.length) best.set(key, { k, tick: w.tick ?? ticks[k].tick, trader: w.trader || '', text: w.text });
    }
  }
  return [...best.values()].sort((a, b) => a.k - b.k);
}
