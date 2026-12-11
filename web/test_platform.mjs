// The platformer level and physics (js/level.js, js/platform.js):  node web/test_platform.mjs
// test_web.py runs it when node is there.
import assert from 'node:assert/strict';
import { MAP, LEVEL } from './js/level.js';
import { Level, makeBody, stepBody, navGraph, nearestNode, route, reach, RABBIT, MOLE, T } from './js/platform.js';

const L = new Level(MAP, LEVEL);
const fails = [];
const check = (ok, msg) => { if (!ok) fails.push(msg); };

// ---- the map
assert.equal(MAP.length, 60);
for (const [i, r] of MAP.entries()) assert.equal(r.length, 120, `row ${i}`);
for (const r of MAP) assert.match(r, /^[#.=HR?bcM~]+$/);

// ---- your rabbit can get everywhere, and back up to the street from everywhere
const R = navGraph(L, RABBIT);
const street = nearestNode(R, 300, LEVEL.top);
assert.notEqual(street, null);
const there = reach(R, street);
const back = new Set();
{
  const rev = new Map();
  for (const [a, es] of R.adj) for (const e of es) { if (!rev.has(e.to)) rev.set(e.to, []); rev.get(e.to).push(a); }
  const todo = [street]; back.add(street);
  while (todo.length) { const n = todo.pop(); for (const m of rev.get(n) || []) if (!back.has(m)) { back.add(m); todo.push(m); } }
}
const stuck = [...there].filter((k) => !back.has(k)).map((k) => R.unkey(k));
check(!stuck.length, `rabbit gets stuck at ${JSON.stringify(stuck.slice(0, 8))} (${stuck.length})`);
const unreached = [...R.adj.keys()].filter((k) => !there.has(k)).map((k) => R.unkey(k));
check(!unreached.length, `rabbit cannot reach ${JSON.stringify(unreached.slice(0, 8))} (${unreached.length})`);
for (const s of LEVEL.secrets) {
  const [c0, r0, c1, r1] = s.area;
  const inside = [...there].some((k) => { const { c, f } = R.unkey(k); return c >= c0 && c <= c1 && f - 1 >= r0 && f - 1 <= r1; });
  check(inside, `secret ${s.id} out of reach`);
}
for (const k of [1, 2, 3]) {
  const d = LEVEL.digs[k];
  check(there.has(R.key(d.c, d.r)), `rabbit cannot reach dig face ${k}`);
}

// ---- Mortimer walks to all his places and back, before and after a lot of digging
for (const dug of [0, 200]) {
  for (const k of [1, 2, 3]) L.setDug(k, dug);
  const M = navGraph(L, MOLE);
  const home = M.key(LEVEL.places.home.c, LEVEL.places.home.r);
  const spots = { street: M.key(Math.floor(503 / T), 0), pip: M.key(Math.floor(372 / T), 0), vole: M.key(Math.floor(573 / T), 0) };
  for (const [n, p] of Object.entries(LEVEL.places)) spots[n] = M.key(p.c, p.r);
  for (const k of [1, 2, 3]) spots[`dig${k}`] = nearestNode(M, L.faceX(k) + 5, L.rowTop(LEVEL.digs[k].r));
  for (const [n, s] of Object.entries(spots)) {
    check(M.adj.has(s), `Mortimer cannot stand at ${n} (dug ${dug})`);
    check(route(M, home, s) !== null, `Mortimer cannot walk home -> ${n} (dug ${dug})`);
    check(route(M, s, home) !== null, `Mortimer cannot walk ${n} -> home (dug ${dug})`);
  }
}
for (const k of [1, 2, 3]) L.setDug(k, 0);

// ---- physics
const run = (b, inp, secs) => { for (let t = 0; t < secs; t += 1 / 60) stepBody(L, b, inp, 1 / 60); return b; };
// standing on the street does not sink
let b = run(makeBody(300, LEVEL.top), {}, 1);
assert.equal(b.y, LEVEL.top);
assert.ok(b.ground);
// a full jump rises about four cells, not five
b = makeBody(300, LEVEL.top);
let top = b.y;
stepBody(L, b, { jump: true, jumpPressed: true }, 1 / 60);
for (let i = 0; i < 60; i++) { stepBody(L, b, { jump: true }, 1 / 60); top = Math.min(top, b.y); }
assert.ok(LEVEL.top - top >= 4 * T && LEVEL.top - top < 5 * T, `jump height ${LEVEL.top - top}`);
// a tap is a short hop
b = makeBody(300, LEVEL.top); top = b.y;
stepBody(L, b, { jump: true, jumpPressed: true }, 1 / 60);
for (let i = 0; i < 60; i++) { stepBody(L, b, {}, 1 / 60); top = Math.min(top, b.y); }
assert.ok(LEVEL.top - top < 2.5 * T, `hop height ${LEVEL.top - top}`);
// down the burrow mouth ladder, all the way to his floor, then back up to the street
b = makeBody(L.mid(58), LEVEL.top);
run(b, { down: true }, 4);
assert.equal(b.y, L.rowTop(13), 'down the mouth ladder');
run(b, { up: true }, 4);
assert.equal(b.y, LEVEL.top, 'up the mouth ladder');
assert.ok(b.ground && !b.climbing);
// you cannot walk into soil
b = makeBody(L.mid(12), L.rowTop(13));
run(b, { left: true }, 2);
assert.ok(b.x - b.w / 2 >= 11 * T - 0.01, 'stopped by the dig face');
// Down on a plank drops through it
b = makeBody(L.mid(38), L.rowTop(10));
run(b, {}, 0.3);
assert.equal(b.y, L.rowTop(10), 'stands on the plank');
run(b, { down: true }, 0.1); run(b, {}, 1);
assert.equal(b.y, L.rowTop(13), 'dropped through to the floor');
// the mushroom throws you high
b = makeBody(L.mid(110), L.rowTop(50));
top = b.y;
for (let i = 0; i < 120; i++) { stepBody(L, b, {}, 1 / 60); top = Math.min(top, b.y); }
assert.ok(L.rowTop(55) - top > 9 * T, `bounce ${L.rowTop(55) - top}`);
// water: you sink slowly and can swim up
b = makeBody(L.mid(84), L.rowTop(55));
run(b, {}, 0.5);
assert.ok(b.wet, 'in the pool');
const deep = b.y;
run(b, { jump: true, jumpPressed: true }, 1 / 60); run(b, {}, 0.15);
assert.ok(b.y < deep, 'a stroke lifts you');
// digging opens his tunnel for you too
assert.ok(L.solid(9, 12));
L.setDug(1, 30);
assert.ok(!L.solid(9, 12) && L.solid(6, 12));
L.setDug(1, 0);
assert.ok(L.solid(9, 12));

if (fails.length) { console.error(fails.join('\n')); process.exit(1); }
console.log('platform ok');
