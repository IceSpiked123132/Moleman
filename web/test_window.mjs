// A sliding published window (Ops PR 62): new lines by tick, older days backfilled, a new life reloads.
// node web/test_window.mjs
import assert from 'node:assert/strict';
import { RunSource } from './js/data.js';

const line = (tick) => JSON.stringify({ v: 1, tick, day: Math.floor(tick / 24), thought: `t${tick}` });
const ledger = (a, b) => Array.from({ length: b - a + 1 }, (_, k) => line(a + k)).join('\n') + '\n';
let files = {};
globalThis.fetch = async (url) => {
  const name = url.split('/').pop();
  if (!(name in files)) return { ok: false, status: 404 };
  return { ok: true, text: async () => files[name] };
};
files = { 'ledger.jsonl': ledger(100, 160), 'state.json': '{}', 'totals.json': JSON.stringify({ full_ledger: 'ledger-all.jsonl', first_ts: '2026-12-11T20:00:00Z' }), 'ledger-all.jsonl': ledger(0, 160) };
const src = new RunSource('x/');
const seen = [];
src.onChange((a, p) => seen.push([a, p || 0]));
await src.load();
assert.equal(src.ticks.length, 61);
// the window slides forward a day and two new lines arrive: only the two are added, no reload
files['ledger.jsonl'] = ledger(124, 162);
assert.equal(await src.poll(), 2);
assert.equal(src.ticks.at(-1).tick, 162);
assert.equal(src.ticks[0].tick, 100, 'lines already shown stay');
// the rest of his life comes in front
assert.equal(await src.backfill(), 100);
assert.equal(src.ticks[0].tick, 0);
assert.equal(src.ticks.length, 163);
assert.deepEqual(seen, [[2, 0], [0, 100]]);
// a fresh life: back to tick 0
files['ledger.jsonl'] = ledger(0, 3);
assert.equal(await src.poll(), -1);
assert.equal(src.ticks.length, 4);
// an old run with no totals.json: nothing to backfill
files = { 'ledger.jsonl': ledger(0, 10), 'state.json': '{}' };
const old = new RunSource('y/');
await old.load();
assert.equal(await old.backfill(), 0);
console.log('window ok');
