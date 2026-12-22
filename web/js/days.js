// One day count for the whole page: Day N = real days since his first line (Day 1), in the visitor's own time zone.
// The engine counts game days (24 ticks, about an hour), and so does he: the diary says so once, at the top.
// Nothing in the ledger changes: a game day is only looked up here as the real moment it happened.
// Runs without real times (ts) keep their game days.

const DAY = 86400000;
let ticks = [];
let totals = null;
let day0 = null;       // midnight before his first line

const msOf = (t) => {
  if (t?.at != null) return t.at;                 // live pacing: when the page let this tick out
  if (t?.ts == null || t.ts === '') return NaN;
  return new Date(typeof t.ts === 'number' ? t.ts * 1000 : t.ts).getTime();
};
const midnight = (ms) => { const d = new Date(ms); d.setHours(0, 0, 0, 0); return d.getTime(); };

// call it whenever the ledger changes (main.js, after pace()); totals.first_ts is his real first day when
// the page holds only his last few days
export function setDays(list, tot = null) {
  ticks = list || [];
  totals = tot;
  const first = ticks.find((t) => Number.isFinite(msOf(t)));
  const t0 = tot?.first_ts ? new Date(tot.first_ts).getTime() : NaN;
  day0 = first ? midnight(Number.isFinite(t0) ? Math.min(t0, msOf(first)) : msOf(first)) : null;
}

export function dayOf(ms) { return day0 == null || !Number.isFinite(ms) ? null : Math.round((midnight(ms) - day0) / DAY) + 1; }

// when a tick happened (or will, at his recent pace), in ms; NaN when the run has no real times
export function msOfTick(tick) {
  if (day0 == null || !Number.isFinite(tick)) return NaN;
  const a = ticks[0], b = ticks[ticks.length - 1];
  if (tick < a.tick) {
    // older than the lines we hold: between his first line and ours
    const t0 = totals?.first_ts ? new Date(totals.first_ts).getTime() : NaN, k0 = totals?.first_tick ?? 0;
    if (!Number.isFinite(t0) || a.tick <= k0) return msOf(a);
    return t0 + (msOf(a) - t0) * Math.max(0, (tick - k0) / (a.tick - k0));
  }
  if (tick > b.tick) {
    const back = ticks[Math.max(0, ticks.length - 201)];
    const pace = b.tick > back.tick ? (msOf(b) - msOf(back)) / (b.tick - back.tick) : 0;
    return msOf(b) + (tick - b.tick) * pace;
  }
  let lo = 0, hi = ticks.length - 1;
  while (lo < hi) { const m = (lo + hi) >> 1; if (ticks[m].tick < tick) lo = m + 1; else hi = m; }
  return msOf(ticks[lo]);
}

const time = (ms) => new Date(ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

// "Day 12 · 19:42" for a ledger line
export function dayTime(t) {
  const ms = msOf(t);
  const n = dayOf(ms);
  return n == null ? `Day ${t.day}, ${String(((t.tick % 24) + 24) % 24).padStart(2, '0')}:00` : `Day ${n} · ${time(ms)}`;
}
export function tickTime(tick) { return dayTime({ tick, day: Math.floor(tick / 24) + 1, at: Number.isFinite(msOfTick(tick)) ? msOfTick(tick) : null }); }

// the real day a game day fell on (its last tick: his nights and beliefs are written at bedtime)
export function realDay(gameDay) { return dayOf(msOfTick(gameDay * 24 - 1)) ?? gameDay; }

// the engine's own notices name a game day ("wants one crystal by day 209"): show the real moment instead
export function realNotice(text) {
  return String(text || '').replace(/\bby day (\d+)\b/g, (_, d) => `by ${tickTime(Number(d) * 24 - 1)}`);
}
