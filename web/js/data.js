// Reads a run folder: ledger.jsonl and state.json (CONTRACTS.md v1). Nothing else.
// Every string from the run (thoughts, letters, titles) is data: the panel only ever
// puts it on the page with textContent, never as HTML.

export const CONTRACT_VERSION = 1;

export function runConfig(search = location.search) {
  const p = new URLSearchParams(search);
  const run = (p.get('run') || 'demo').replace(/[^A-Za-z0-9_.-]/g, '');
  // ?src= points at any folder that holds ledger.jsonl and state.json (another host, later a feed)
  let base = p.get('src');
  if (!base) base = run === 'demo' ? 'demo/' : `../runs/${run}/`;
  if (!base.endsWith('/')) base += '/';
  const poll = Math.max(2, Number(p.get('poll')) || 10);
  return { run, base, poll, start: p.get('t') };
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

  async fetchText(name) {
    const r = await fetch(this.base + name + `?_=${Date.now()}`, { cache: 'no-store' });
    if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
    return r.text();
  }

  async load() {
    const text = await this.fetchText('ledger.jsonl');
    this.ticks = parseLedger(text);
    this.lastSize = text.length;
    try { this.state = JSON.parse(await this.fetchText('state.json')); } catch { this.state = null; }
    return this.ticks;
  }

  // Polls for new ledger lines. A run that restarts (--fresh) shrinks the file: we reload.
  async poll() {
    let text;
    try { text = await this.fetchText('ledger.jsonl'); } catch { return 0; }
    if (text.length === this.lastSize) return 0;
    const all = parseLedger(text);
    this.lastSize = text.length;
    let added = 0;
    if (all.length < this.ticks.length || (all[0] && this.ticks[0] && all[0].tick !== this.ticks[0].tick)) {
      this.ticks = all;
      added = -1;
    } else {
      added = all.length - this.ticks.length;
      for (const t of all.slice(this.ticks.length)) this.ticks.push(t);
    }
    if (added) {
      try { this.state = JSON.parse(await this.fetchText('state.json')); } catch { /* keep the old one */ }
      this.listeners.forEach((f) => f(added));
    }
    return added;
  }

  onChange(f) { this.listeners.push(f); }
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
  joy: 'smug', calm: 'serene', wonder: 'curious', rattled: 'rattled',
  flat: 'flat', hungry: 'hungry', idle: 'fine',
};

export function projectsUpTo(ticks, i) {
  const map = new Map();
  for (let k = 0; k <= i && k < ticks.length; k++) {
    const p = ticks[k].project;
    if (!p || !ticks[k].accepted) continue;
    const cur = map.get(p.id) || { id: p.id, kind: p.kind, title: p.title, steps: 0, milestones: 0, lines: [], started: ticks[k].tick, last: ticks[k].tick };
    cur.title = p.title || cur.title;
    cur.steps = p.steps ?? cur.steps + 1;
    cur.last = ticks[k].tick;
    if (p.content) cur.lines.push({ tick: ticks[k].tick, text: p.content });
    if (ticks[k].event === 'project_milestone') cur.milestones += 1;
    map.set(p.id, cur);
  }
  return [...map.values()];
}

export function splitForDay(ticks, i) {
  const day = ticks[i]?.day;
  const c = { market: 0, workshop: 0, care: 0 };
  for (let k = i; k >= 0 && ticks[k].day === day; k--) {
    if (ticks[k].kind in c) c[ticks[k].kind] += 1;
  }
  return c;
}

export function hourOf(t) { return ((t.tick % 24) + 24) % 24; }
