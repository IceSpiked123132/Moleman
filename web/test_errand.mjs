// Bram's walk to the shop and back. node web/test_errand.mjs
import assert from 'node:assert/strict';
import { Errand, offToShop, ROUND } from './js/errand.js';

const away = (rival) => { let n = 0; for (let t = 0; t < ROUND; t += 1000) n += offToShop(t, rival); return n / (ROUND / 1000); };
assert.equal(away(true), 0.5, 'half his time when he wants something: the stall is never empty for days');
assert.equal(away(false), 0.25);

const e = new Errand(210, 458), dt = 0.05;
e.step(dt, { want: 'stall' });
assert.ok(e.home && e.x === 210, 'the page opens with him in place');
// to the shop: no jumps, out from behind the counter first, then along the front
let last = e.x, s = 0;
for (; !e.inside && s < 60; s += dt) {
  e.step(dt, { want: 'shop' });
  assert.ok(Math.abs(e.x - last) <= 34 * dt + 1e-9, 'he walks, he does not jump');
  if (!e.front) assert.equal(e.flip, true);
  last = e.x;
}
assert.ok(e.inside && e.x === 458 && s < 12, `at the door in ${s.toFixed(1)} s`);
e.step(dt, { want: 'stall', held: true });
assert.ok(e.inside, 'he does not walk off while you talk to him');
// a customer beats a chat, and he is quick about it
for (s = 0; !e.home && s < 60; s += dt) e.step(dt, { want: 'shop', held: true, customer: true });
assert.ok(e.home && s < 4.5, `back for a customer in ${s.toFixed(1)} s`);
for (s = 0; s < 2; s += dt) e.step(dt, { want: 'shop' });
const x = e.x;
e.step(dt, { want: 'shop', held: true });
assert.equal(e.x, x, 'stopped on the street for a chat');
e.step(dt, { want: 'shop', snap: true });
assert.ok(e.inside, 'less motion: straight there');
console.log('errand OK');
