// What the page makes of state.shop (CONTRACTS.md): no shop, a wish, no wish at all, and the price tags.
import assert from 'node:assert/strict';
import { readShop, has, jarLabel, shortPrice } from './js/shop.js';

const items = [['hat', 2000], ['spectacles', 6000]].map(([id, price]) => ({ id, name: `the ${id}`, price, owned: false }));

assert.equal(readShop({}), null, 'no shop in the game: nothing is drawn');
const wishing = readShop({ shop: { jar: 1308.6, wish: 'spectacles', items } });
assert.equal(jarLabel(wishing), '1308/6000', 'any item can be the wish');
assert.equal(wishing.level, 1);
const loose = readShop({ shop: { jar: 0, wish: null, items } });
assert.equal(loose.wish, null);
assert.equal(jarLabel(loose), 'EMPTY');
assert.equal(loose.level, 0);
// he went off the idea: the coins are still in that item's jar
assert.equal(jarLabel(readShop({ shop: { jar: 0, wish: null, items: [{ ...items[0], jar: 500 }, { ...items[1], jar: 400 }] } })), 'JAR 900');
assert.equal(has(readShop({ shop: { items: [{ ...items[0], owned: true }] } }), 'hat'), true);
assert.equal(shortPrice(15000), '15K');
console.log('shop OK');
