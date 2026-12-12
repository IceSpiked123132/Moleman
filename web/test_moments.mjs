// Moments: the clip-worthy bits of the ledger. node web/test_moments.mjs
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { findMoments, KINDS } from './js/moments.js';

const T = (tick, o = {}) => ({ tick, day: Math.floor(tick / 24), accepted: true, thought: `Thought number ${tick}, said with feeling.`, event: 'rested', world: [], letters: [], ...o });
const ticks = [
  T(1),
  T(2, { world: [{ kind: 'benefactor', text: 'A letter with a heavy wax seal' }] }),
  T(3, { thought: 'Some anonymous admirer paid my rent, which is suspicious.' }),
  T(4, { event: 'project_milestone', result: 'Write: step 7 of "Furniture". Finished chapter 1!' }),
  T(5, { event: 'haggle_refused', accepted: false, result: 'Pip refused my price. (refused)' }),
  T(6, { event: 'haggle_refused', accepted: false }),
  T(7, { soul: { day: 0, changes: [{ id: 'm1', to: 4, from: 3, text: 'Honest prices are a mole\'s dignity.' }], night: 'Day one is done and the chair still disputes me.' } }),
  T(8, { letters: ['Have you ever seen a train?'] }),
  T(9, { event: 'sold', accepted: false }),
  T(10, { world: [{ kind: 'rent_paid', text: 'Rent day. Paid 40.' }] }),
];
const m = findMoments(ticks);
const kinds = m.map((x) => x.kind);
assert.ok(kinds.includes('benefactor'));
assert.equal(m.find((x) => x.kind === 'benefactor').tick, 3, 'the quote is his reaction, the next tick');
assert.match(m.find((x) => x.kind === 'benefactor').quote, /admirer/);
assert.match(m.find((x) => x.kind === 'finished').note, /^Finished chapter 1!/);
assert.equal(kinds.filter((k) => k === 'refused').length, 1, 'one refusal a day');
assert.equal(m.find((x) => x.kind === 'refused').note, 'Pip refused my price.');
assert.ok(kinds.includes('belief') && kinds.includes('night') && kinds.includes('letter'));
assert.ok(!kinds.includes('rent_paid'), 'routine rent is not a moment');
assert.deepEqual(findMoments(ticks, 1), [], 'nothing past the moment you are watching');
assert.ok(m.every((x) => KINDS[x.kind]), 'every kind has a tag and a pose');
// every pose is a real frame in Art's sheet
const frames = JSON.parse(readFileSync(new URL('../design/sprites/mortimer.json', import.meta.url))).frames;
for (const k of Object.values(KINDS)) assert.ok(frames[k.pose], k.pose);
// on the live run, if this checkout has it
const live = new URL('../runs/live/ledger.jsonl', import.meta.url);
if (existsSync(live)) {
  const L = readFileSync(live, 'utf8').trim().split('\n').map((l) => JSON.parse(l));
  console.log('live run:', findMoments(L).length, 'moments in', L.length, 'ticks');
}
console.log('moments ok');
