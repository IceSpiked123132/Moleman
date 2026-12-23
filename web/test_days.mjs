// One day count: Day N is real days since his first line, whatever the engine's game day says.
// Run: node web/test_days.mjs   (test_web.py runs it too)
import assert from 'node:assert/strict';
import { setDays, dayOf, msOfTick, dayTime, tickTime, realDay, realNotice } from './js/days.js';
import { ownWords, curioNote } from './js/data.js';

const H = 3600000;
const first = new Date(2026, 11, 11, 22, 0).getTime();              // local time: day 1, late evening
const at = (tick) => first + tick * H / 24;                         // a game day an hour
const all = Array.from({ length: 2401 }, (_, tick) => ({ tick, day: Math.floor(tick / 24) + 1, at: at(tick) }));

setDays(all, null);
assert.equal(dayOf(first), 1);
assert.equal(dayOf(new Date(2026, 11, 12, 0, 1).getTime()), 2, 'a new day starts at midnight, not 24 h later');
assert.equal(dayOf(at(2400)), 6, 'game day 101 is real day 6');
assert.match(dayTime(all[2400]), /^Day 6 · /);
assert.equal(msOfTick(48), at(48));
assert.equal(realDay(1), 1);
assert.equal(realDay(50), dayOf(at(50 * 24 - 1)));

// the page holds only his last days: older ticks are placed between his first line and ours, later ones at his pace
setDays(all.slice(2300), { first_ts: new Date(first).toISOString(), first_tick: 0 });
assert.equal(dayOf(at(2400)), 6, 'day 1 comes from the totals, not from the first line we hold');
assert.ok(Math.abs(msOfTick(1000) - at(1000)) < H / 24);
assert.ok(Math.abs(msOfTick(2448) - at(2448)) < H / 24);
assert.equal(realNotice('Bram wants one crystal by day 102 and will pay 35 coins.'), `Bram wants one crystal by ${tickTime(102 * 24 - 1)} and will pay 35 coins.`);
assert.doesNotMatch(realNotice('by day 102'), /102/);

// a run without real times keeps its game days
setDays([{ tick: 30, day: 2 }], null);
assert.equal(dayTime({ tick: 30, day: 2 }), 'Day 2, 06:00');
assert.equal(realDay(7), 7);
assert.equal(realNotice('by day 3'), 'by Day 3, 23:00');
// the engine's result lines in his words
assert.equal(ownWords('Ate a root (+15 fullness, +12 energy).'), 'Ate a root (+15 belly, +12 puff).');
assert.equal(ownWords('Too tired to dig layer 3 (needs 20 energy).'), 'Too tired to dig layer 3 (needs 20 puff).');
assert.equal(ownWords('Set a fossil into the giant skeleton at the Fossil Dig (-2 energy): bone 5 of 30.'), 'Set a fossil into the giant skeleton at the Fossil Dig: bone 5 of 30.');
assert.equal(curioNote({ accepted: true, event: 'bottle_fetched', result: "Fished today's bottle out of the Deep Stream (-2 energy). A damp page." }).text, "Fished today's bottle out of the Deep Stream. A damp page.");
assert.equal(ownWords('Graham Joyce wrote of energy.'), 'Graham Joyce wrote of energy.');
console.log('days: ok');
