// The market screen: prices from state.hist, cut to the tick being shown; his trades from the ledger.
// node web/test_market.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { seriesAt, board, tradesUpTo, headlines, quip, pixelText, GOODS } from './js/market.js';

const state = { tick: 100, hist: { 'pip:worm': [2, 2, 2, 3], 'bram:pebble': [5, 4], 'pip:pebble': [4.4, 4.5], 'x:nonsense': [1] }, news: [{ tick: 99, kind: 'event', text: 'Cold snap' }] };
// live: everything; looking back 2 ticks: the 2 newest prices are cut off
let s = seriesAt(state, 100);
assert.deepEqual(s.worm.pip.vals, [2, 2, 2, 3]);
assert.equal(s.worm.pip.end, 100);
assert.ok(!s.nonsense, 'unknown goods are ignored');
s = seriesAt(state, 98);
assert.deepEqual(s.worm.pip.vals, [2, 2]);
assert.ok(!s.pebble, 'no prices yet at that tick');
// the board: best price wins, change over the window
const rows = board(seriesAt(state, 100));
const peb = rows.find((r) => r.good === 'pebble');
assert.equal(peb.best, 'pip');
assert.equal(peb.now, 4.5);
const worm = rows.find((r) => r.good === 'worm');
assert.equal(Math.round(worm.pct), 50);
assert.deepEqual(rows.map((r) => r.good), GOODS.filter((g) => ['worm', 'pebble'].includes(g)), 'goods in a fixed order');
// trades: price each from the result text, only accepted sells and buys, only up to the index
const ticks = [
  { tick: 1, accepted: true, event: 'sold', action: { action: 'sell', good: 'worm', trader: 'pip', qty: 7 }, result: 'Sold 7 worm to Pip the shrew for 17 coins (2.4 each, +17 coins).' },
  { tick: 2, accepted: false, event: 'haggle_refused', action: { action: 'sell', good: 'worm', trader: 'pip' }, result: 'no' },
  { tick: 3, accepted: true, event: 'bought', action: { action: 'buy', good: 'root', trader: 'pip', qty: 1 }, result: 'Bought 1 root from Pip the shrew for 3 coins (3.0 each, -3 coins).' },
];
assert.deepEqual(tradesUpTo(ticks, 0), [{ tick: 1, side: 'sell', good: 'worm', trader: 'pip', qty: 7, each: 2.4, loss: false }]);
assert.equal(tradesUpTo(ticks, 2).length, 2);
// headlines: world news, his trades, a quip per good
const h = headlines(rows, tradesUpTo(ticks, 2), state.news, 100);
assert.ok(h.includes('COLD SNAP'));
assert.ok(h.some((x) => x.startsWith('MORTIMER BUYS 1 ROOT')));
assert.ok(quip(worm).includes('WRM up 50%'));
// the town screen's font draws without a canvas
const px = [];
pixelText({ fillRect: (x, y) => px.push([x, y]) }, 'WRM 2.4', 0, 0, '#fff');
assert.ok(px.length > 20);
// the demo run has prices for every good a trader buys
const demo = JSON.parse(readFileSync(new URL('./demo/state.json', import.meta.url)));
assert.equal(board(seriesAt(demo, demo.tick)).length, 7);
console.log('market ok');
