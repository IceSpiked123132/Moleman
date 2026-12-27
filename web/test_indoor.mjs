// Indoor maps: every room can be walked from its door to its far end and up to what is high,
// with the same physics as the town.
import assert from 'node:assert/strict';
import { ROOMS } from './js/indoor.js';
import { Level, navGraph, nearestNode, route, RABBIT } from './js/platform.js';

for (const [id, room] of Object.entries(ROOMS)) {
  assert.ok(room.map.every((r) => r.length * 8 === room.w), `${id}: the cells are as wide as the room`);
  const G = navGraph(new Level(room.map, { top: 0 }), RABBIT);
  const from = nearestNode(G, room.spawn, room.floor);
  const reach = (x, y) => route(G, from, nearestNode(G, x, y));
  assert.ok(reach(10, room.floor), `${id}: you can get back out of the door`);
  assert.ok(reach(room.w - 40, room.floor), `${id}: the far end of the floor`);
}
const shop = ROOMS.shop, G = navGraph(new Level(shop.map, { top: 0 }), RABBIT);
const up = route(G, nearestNode(G, shop.spawn, shop.floor), nearestNode(G, 282, 112));
assert.ok(up && up.some((s) => s.type === 'climb'), 'the ladder goes up to the hoard');
console.log('indoor OK');
