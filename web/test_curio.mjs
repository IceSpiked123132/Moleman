// Rare goods in the logbook (CR-22): kept or let go, and the traders' orders. node web/test_curio.mjs
import assert from 'node:assert/strict';
import { curioNote } from './js/data.js';

const ok = (action, event, result, world) => ({ accepted: true, action, event, result, world });
assert.equal(curioNote(ok({ action: 'sell', trader: 'vole', good: 'jewel', qty: 1 }, 'sold', 'Sold 1 jewel')).kind, 'sold');
assert.match(curioNote(ok({ action: 'sell', trader: 'vole', good: 'jewel', qty: 1 }, 'sold', '')).text, /jewel go to Madame Vole/);
assert.equal(curioNote(ok({ action: 'sell', trader: 'pip', good: 'worm', qty: 3 }, 'sold', '')), null, 'worms are not curios');
assert.equal(curioNote(ok({ action: 'buy', trader: 'bram', good: 'trinket', qty: 1 }, 'bought', '')).kind, 'kept');
assert.equal(curioNote(ok({ action: 'craft', recipe: 'jewel' }, 'crafted', '')).kind, 'kept');
assert.match(curioNote(ok({ action: 'dig', layer: 3 }, 'found_rare', 'Dug and found 1 fossil and 2 pebble.')).text, /fossil/);
assert.equal(curioNote(ok({ action: 'fill' }, 'commission_filled', 'Brought the jewel to Madame Vole: +75 coins, commission filled.')).kind, 'sold');
assert.equal(curioNote(ok({ action: 'rest' }, 'rested', '', [{ kind: 'commission', text: 'Madame Vole posts an order' }])).kind, 'order');
assert.equal(curioNote(ok({ action: 'rest' }, 'rested', '', [{ kind: 'commission_missed', text: 'Too late' }])).kind, 'missed');
assert.equal(curioNote({ accepted: false, action: { action: 'sell', good: 'jewel' }, event: 'refused_mood' }), null, 'a refused sale is not a sale');
assert.equal(curioNote(ok({ action: 'bone' }, 'bone_set', 'Set a fossil into the giant skeleton: bone 3 of 30.')).kind, 'kept');
assert.equal(curioNote(ok({ action: 'bone', op: 'sell' }, 'skeleton_sold', 'Sold the skeleton.')).kind, 'sold');
assert.match(curioNote(ok({ action: 'bottle' }, 'bottle_fetched', 'Fished today\'s bottle. A damp page.')).text, /damp page/);
console.log('curio ok');
