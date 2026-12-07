// The visitor's paths (js/walk.js): run with  node web/test_walk.mjs  (test_web.py runs it when node is there)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { buildGraph, nearest, steer, plan, follow, pointOf } from './js/walk.js';

const g = buildGraph([
  [{ x: -314, y: 67 }, { x: 634, y: 67 }],                       // the street
  [{ x: 151, y: 67 }, { x: 151, y: 117 }],                        // the burrow mouth
  [{ x: 114, y: 117 }, { x: 226, y: 117 }],                       // the chamber floor
  [{ x: 114, y: 117 }, { x: 102, y: 112 }, { x: 88, y: 104 }],     // tunnel 1, dug a little
  [{ x: 140, y: 117 }, { x: 140, y: 150 }],                       // tunnel 3, down through the floor
]);
const at = (pos) => { const p = pointOf(g, pos); return [Math.round(p.x), Math.round(p.y)]; };

// down near the burrow mouth goes down it, even a few pixels off
let pos = nearest(g, { x: 155, y: 67 });
let r = steer(g, pos, { x: 0, y: 1 }, 100);
assert.ok(r.moved);
assert.deepEqual(at(r.pos), [151, 117]);
// down in the middle of the street does nothing (the page makes up a hop instead)
assert.equal(steer(g, nearest(g, { x: 0, y: 67 }), { x: 0, y: -1 }, 5).moved, false);
// left along the floor turns into tunnel 1 and stops at its end
r = steer(g, r.pos, { x: -1, y: 0 }, 200);
assert.deepEqual(at(r.pos), [88, 104]);
// a click deep in tunnel 3 from the street: a route through the mouth and the floor
const from = nearest(g, { x: 20, y: 67 });
const to = nearest(g, { x: 141, y: 148 });
const path = plan(g, from, to);
assert.ok(path && path.length >= 3);
let p = from, done = false;
for (let i = 0; i < 2000 && !done; i++) ({ pos: p, arrived: done } = follow(g, p, path, to, 1));
assert.ok(done);
assert.deepEqual(at(p), [140, 148]);
// Art's big world, when it is there: every tunnel can be reached from the street
const WORLD = new URL('../design/world/world.json', import.meta.url);
if (fs.existsSync(WORLD)) {
  const w = JSON.parse(fs.readFileSync(WORLD, 'utf8'));
  const N = Object.fromEntries(w.nav.nodes.map((n) => [n.id, n]));
  const big = buildGraph([[{ x: 6, y: N[0].y }, { x: 954, y: N[0].y }], ...w.nav.edges.map((e) => [N[e.a], N[e.b]])], 14.5, 4);
  const start = nearest(big, { x: 100, y: N[0].y });
  for (const n of w.nav.nodes) assert.ok(plan(big, start, nearest(big, n)), `node ${n.id} is cut off`);
}
console.log('walk: ok');
