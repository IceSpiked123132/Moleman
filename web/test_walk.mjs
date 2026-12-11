// The visitor's paths (js/walk.js): run with  node web/test_walk.mjs  (test_web.py runs it when node is there)
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { buildGraph, nearest, steer, plan, follow, pointOf, nearestWay } from './js/walk.js';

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
  const big = buildGraph([[{ x: 6, y: N[0].y }, { x: 954, y: N[0].y }], ...w.nav.edges.map((e) => [N[e.a], N[e.b]])], 2, 2);
  const start = nearest(big, { x: 100, y: N[0].y });
  for (const n of w.nav.nodes) assert.ok(plan(big, start, nearest(big, n)), `node ${n.id} is cut off`);

  // and with the arrow keys alone: from the street to every node and back up, always some key
  // (or two together) that takes the rabbit closer along the tunnels
  const KEYS = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]].map(([x, y]) => ({ x, y }));
  const distTo = (to) => {
    const D = new Array(big.nodes.length).fill(Infinity);
    const T = big.edges[to.e];
    D[T.a] = to.t; D[T.b] = T.len - to.t;
    const done = new Set();
    for (;;) {
      let n = -1;
      for (let k = 0; k < D.length; k++) if (!done.has(k) && D[k] < Infinity && (n < 0 || D[k] < D[n])) n = k;
      if (n < 0) break;
      done.add(n);
      for (const i of big.adj[n]) { const E = big.edges[i]; const m = E.a === n ? E.b : E.a; D[m] = Math.min(D[m], D[n] + E.len); }
    }
    return (p) => (p.e === to.e ? Math.abs(p.t - to.t) : Math.min(p.t + D[big.edges[p.e].a], big.edges[p.e].len - p.t + D[big.edges[p.e].b]));
  };
  const walkTo = (from, to, label) => {
    const d = distTo(to);
    let p = from;
    for (let i = 0; i < 5000 && d(p) > 1.5; i++) {
      let best = null;
      for (const k of KEYS) { const r = steer(big, p, k, 1.5); if (r.moved && (!best || d(r.pos) < d(best))) best = r.pos; }
      assert.ok(best && d(best) < d(p) - 0.01, `${label}: stuck at ${JSON.stringify(pointOf(big, p))}`);
      p = best;
    }
    assert.ok(d(p) <= 1.5, `${label}: too far`);
    return p;
  };
  for (const n of w.nav.nodes) {
    const there = walkTo(start, nearest(big, n), `down to node ${n.id}`);
    walkTo(there, start, `back up from node ${n.id}`);
  }

  // just holding the up key, from anywhere, brings the rabbit back to the street (as the page does:
  // up where there is no way up heads for the nearest one)
  const holdUp = (p) => {
    for (let i = 0; i < 4000; i++) {
      if (pointOf(big, p).y <= N[0].y + 0.5) return true;
      const r = steer(big, p, { x: 0, y: -1 }, 2);
      if (r.moved) { p = r.pos; continue; }
      const to = nearestWay(big, p, { x: 0, y: -1 });
      if (!to) return false;
      const path = plan(big, p, to);
      let done = false;
      for (let j = 0; j < 2000 && !done; j++) ({ pos: p, arrived: done } = follow(big, p, path, to, 2));
    }
    return false;
  };
  for (const n of w.nav.nodes) assert.ok(holdUp(nearest(big, n)), `holding up from node ${n.id} does not reach the street`);
}
console.log('walk: ok');
