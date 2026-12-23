// What the neighbours can say to a visitor. node web/test_talk.mjs
import assert from 'node:assert/strict';
import { conversation, NAMES } from './js/talk.js';

const folk = { mood: 'sour', goal: 'Sell a button.', story: 'I lost a button.', gossip: 'Bram hums.', hello: ['Mortimer! Buttons!'] };
const state = { folk: { pip: folk }, traders: { pip: { mood: 0.1 }, bram: { mood: 0.5 } } };
const ids = (c) => c.topics.map((t) => t.id);

const pip = conversation('pip', state);
assert.equal(pip.mood, 'sour');
assert.deepEqual(ids(pip), ['new', 'gossip', 'want', 'mole']);
assert.equal(pip.topics[0].lines[0], 'I lost a button.');
assert.match(pip.topics[3].lines[0], /not speaking/, 'his view of Mortimer follows their trades');
assert.match(pip.topics[3].lines[1], /Mortimer! Buttons!/, 'what is meant for Mortimer is quoted, not said to the rabbit');

// no notes yet, broken notes, no state at all: they still talk, and never about "undefined"
for (const st of [null, {}, { folk: { bram: { mood: 'furious', story: 7, hello: 'x' } } }, state]) {
  for (const id of Object.keys(NAMES)) {
    const c = conversation(id, st);
    const all = [...c.hello, c.bye, ...c.topics.flatMap((t) => [t.label, ...t.lines])];
    assert.ok(c.hello.length && c.topics.length, id);
    assert.ok(all.every((l) => typeof l === 'string' && l && !/undefined|null/.test(l)), id);
  }
}
assert.equal(conversation('nobody', state), null);
console.log('talk ok');
