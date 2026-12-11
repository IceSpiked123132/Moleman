// Live pacing: a burst of ticks written at once is let out one at a time over the hour.
// node web/test_pace.mjs
import assert from 'node:assert/strict';
import { pace, released } from './js/data.js';

const H = Date.UTC(2026, 11, 11, 20, 0, 0);
const iso = (ms) => new Date(ms).toISOString();
const burst = (start, n) => Array.from({ length: n }, (_, k) => ({ tick: k, ts: iso(start + k * 2000) }));
// two hourly bursts of 6
const t = [...burst(H, 6), ...burst(H + 3600000, 6)];
pace(t, 600000);
assert.deepEqual(t.slice(0, 6).map((x) => (x.at - H) / 60000), [0, 10, 20, 30, 40, 50], 'first burst: one every 10 min');
assert.deepEqual(t.slice(6).map((x) => (x.at - H - 3600000) / 60000), [0, 10, 20, 30, 40, 50], 'last burst: the default spread');
// 25 minutes into the second hour: three of its six are out
assert.equal(released(t, H + 3600000 + 25 * 60000), 8);
// bursts every 10 minutes: the spread shrinks to fit, so the page never falls behind
const f = [...burst(H, 3), ...burst(H + 600000, 3)];
pace(f, 600000);
assert.equal((f[1].at - f[0].at) / 60000, 10 / 3);
// spread 0 or no ts: everything plays at once
pace(t, 0);
assert.equal(released(t, H), 5);
const old = [{ tick: 0 }, { tick: 1 }];
pace(old, 600000);
assert.equal(released(old, 0), 1);
console.log('pace ok');
