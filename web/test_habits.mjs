// His habits and moves. node web/test_habits.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { habitsFor, pickHabit, habitMs, bestFind, orderTrader } from './js/habits.js';

const sheet = JSON.parse(readFileSync(new URL('../design/sprites/moves.json', import.meta.url)));
const tick = (action, extra = {}) => ({ accepted: true, action: { action }, energy: 80, coins: 500, debt: 0, feelings: { joy: 80 }, ...extra });

// every habit he can pick is drawn, and short enough not to hold up his next move
for (const a of ['write', 'draw', 'build_page', 'rest', 'read', 'sell', 'eat']) {
  for (const place of ['home', 'desk', 'shop', 'pip', 'dig1']) {
    for (const h of habitsFor(tick(a, { energy: 10 }), place)) {
      assert.ok(sheet.animations[h], `${h} is drawn`);
      const ms = habitMs(h, sheet.animations[h]);
      assert.ok(ms > 200 && ms <= 5000, `${h} takes ${ms} ms`);
    }
  }
}
assert.ok(habitsFor(tick('rest'), 'home').every((h) => ['snore', 'sprawl'].includes(h)), 'asleep he only sleeps');
assert.ok(habitsFor(tick('eat', { energy: 20 }), 'home').includes('yawn'));
assert.ok(!habitsFor(tick('eat', { debt: 9 }), 'home').includes('dance'), 'no dancing in debt');
assert.ok(!habitsFor(tick('eat', { coins: 3 }), 'home').includes('count'), 'nothing to count');
assert.ok(habitsFor({ ...tick('write'), accepted: false }, 'home').includes('blink'), 'a refused plan is not work');
for (let r = 0; r <= 1; r += 0.05) assert.notEqual(pickHabit(tick('rest'), 'home', 'snore', r), 'snore', 'not twice running');

assert.equal(bestFind([{ good: 'pebble' }, { good: 'crystal' }, { good: 'jewel' }]), 'jewel');
assert.equal(bestFind([{ good: 'worm' }]), null);
assert.equal(orderTrader('Brought the jewel to Madame Vole: +92 coins, commission filled.'), 'vole');
assert.equal(orderTrader('Brought the crystal to Bram the badger: +43 coins, commission filled.'), 'bram');
assert.equal(orderTrader('Rested.'), null);

// the sheet itself: every frame of every move exists and says where his hat goes
for (const [name, a] of Object.entries(sheet.animations)) {
  for (const f of a.frames) {
    assert.ok(sheet.frames[f], `${name}: ${f}`);
    assert.ok(f in sheet.meta.hat, `${f}: hat`);
  }
}
console.log('habits ok');
