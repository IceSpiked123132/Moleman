// Neighbour stories: one per neighbour per day (the fullest), oldest first. node web/test_neighbours.mjs
import assert from 'node:assert/strict';
import { neighbourStories } from './js/data.js';
const w = (tick, trader, text) => ({ tick, kind: 'neighbour', trader, text });
const T = [{ tick: 0, world: [w(0, 'pip', 'Pip: short')] }, { tick: 3, world: [w(3, 'pip', 'Pip: a much longer story today'), w(3, 'bram', 'Bram: hm')] },
  { tick: 30, world: [w(30, 'pip', 'Pip: day two'), { tick: 30, kind: 'rent', text: 'x' }] }];
const s = neighbourStories(T, 2);
assert.deepEqual(s.map((x) => x.text), ['Pip: a much longer story today', 'Bram: hm', 'Pip: day two']);
assert.equal(neighbourStories(T, 0).length, 1, 'rewind-safe');
console.log('neighbours ok');
