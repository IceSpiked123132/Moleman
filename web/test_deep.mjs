// The Fossil Dig and the Deep Stream, read from the ledger. node web/test_deep.mjs
import assert from 'node:assert/strict';
import { deriveDeep, fossilCaption, streamCaption, shelfCaption } from './js/deep.js';

const bone = (event = 'bone_set') => ({ accepted: true, event, action: { action: 'bone' }, world: [] });
const bottle = (text, tick = 1) => ({ accepted: true, event: 'rested', action: { action: 'rest' }, tick, world: [{ kind: 'bottle', src: 'article', text, tick }] });
const fetch = { accepted: true, event: 'bottle_fetched', action: { action: 'bottle' }, world: [] };

const ticks = [bottle('A damp page.'), bone(), bone(), { accepted: false, event: 'refused_tired', action: { action: 'bone' } }, fetch, bone(), bottle('Gossip.', 9)];
let d = deriveDeep(ticks, 0);
assert.equal(d.bones, 0);
assert.equal(d.bottle.fetched, false);
d = deriveDeep(ticks, 5);
assert.equal(d.bones, 3, 'a refused bone adds nothing');
assert.equal(d.bottle.fetched, true);
assert.equal(d.fetched, 1);
d = deriveDeep(ticks, 6);
assert.equal(d.bottle.text, 'Gossip.', 'a new day brings a new bottle');
assert.equal(d.bottle.fetched, false);
assert.equal(d.lastFetched, 'A damp page.');
assert.match(shelfCaption(d), /One bottle.*damp page/);
assert.match(streamCaption(d), /bobbing/);
assert.equal(deriveDeep(ticks, 2).bones, 2, 'scrubbing back removes bones');

const full = [...Array(30)].map((_, i) => bone(i === 29 ? 'skeleton_done' : 'bone_set'));
d = deriveDeep(full, 99);
assert.equal(d.bones, 30);
assert.match(fossilCaption(d), /4000/);
d = deriveDeep([...full, { accepted: true, event: 'skeleton_sold', action: { action: 'bone', op: 'sell' } }, bone()], 99);
assert.equal(d.bones, 1);
assert.equal(d.sold, 1);
assert.match(fossilCaption(d), /sold one/);
console.log('deep ok');
