// Plays the level with the real physics: from the street, try every simple move (walk, jumps with
// and without a run-up, short hops, climbing, dropping through, swimming) from every place you can
// stand, and check that every secret is reachable and that you can get back to the street from
// everywhere you can get to.  node web/test_physics_reach.mjs  (slow-ish: a few seconds)
import assert from 'node:assert/strict';
import { MAP, LEVEL } from './js/level.js';
import { Level, makeBody, stepBody, T } from './js/platform.js';

const L = new Level(MAP, LEVEL);
const DT = 1 / 60;
const keyOf = (b) => {
  const c = L.col(b.x);
  if (b.climbing) return `k${c},${Math.round(b.y / 4)}`;
  if (b.wet) return `w${c},${Math.round(b.y / 8)}`;
  return `s${Math.round(b.x / 2)},${Math.round(b.y)}`;
};
const clone = (b) => ({ ...b });
// run a plan: list of [seconds, input]; stop early once settled (on the ground, on a rope, in water)
function play(b0, plan, maxT = 3) {
  const b = clone(b0);
  let t = 0;
  let prev = {};
  for (const [secs, inp] of plan) {
    for (let s = 0; s < secs && t < maxT; s += DT, t += DT) {
      const i = { ...inp, jumpPressed: inp.jump && !prev.jump, upPressed: inp.up && !prev.up };
      stepBody(L, b, i, DT);
      prev = inp;
    }
  }
  // then let go of everything until it settles
  for (let s = 0; s < 2.5 && !(b.ground && Math.abs(b.vx) < 1) && !b.climbing; s += DT) {
    stepBody(L, b, {}, DT);
    if (b.wet && Math.abs(b.vy) < 2 && s > 0.6) break;
  }
  return b;
}
function moves(b) {
  const out = [];
  const D = [-1, 1];
  const dirIn = (d) => (d < 0 ? { left: true } : { right: true });
  if (b.climbing) {
    out.push([[0.12, { up: true }]], [[0.12, { down: true }]]);
    for (const d of D) out.push([[0.3, dirIn(d)]], [[0.05, { jump: true, ...dirIn(d) }], [0.5, { jump: true, ...dirIn(d) }]]);
    return out;
  }
  for (const d of D) out.push([[8 / 84 + 0.03, dirIn(d)]], [[0.35, dirIn(d)]]);
  out.push([[0.15, { up: true }]], [[0.2, { down: true }]], [[0.5, { jump: true }]]);
  for (const d of D) {
    for (const delay of [0, 0.12, 0.24]) {
      for (const hold of [0.12, 0.3, 0.9]) out.push([[delay, { jump: true }], [hold, { jump: true, ...dirIn(d) }], [1, { jump: true }]]);
    }
    out.push([[0.1, { jump: true }]], [[0.06, { jump: true, ...dirIn(d) }], [0.25, dirIn(d)]]);
  }
  if (b.wet) for (const d of [-1, 0, 1]) out.push([[0.05, { jump: true, ...(d ? dirIn(d) : {}) }], [0.4, d ? dirIn(d) : {}]]);
  return out;
}

const start = makeBody(300, LEVEL.top);
const seen = new Map([[keyOf(start), start]]);
const edges = new Map();
const todo = [start];
while (todo.length) {
  const b = todo.pop();
  const k = keyOf(b);
  const outs = new Set();
  for (const plan of moves(b)) {
    const n = play(b, plan);
    if (!(n.ground || n.climbing || n.wet)) continue;
    const nk = keyOf(n);
    outs.add(nk);
    if (!seen.has(nk)) { seen.set(nk, n); todo.push(n); }
  }
  edges.set(k, outs);
}
// back to the street from everywhere
const onStreet = (b) => !b.climbing && !b.wet && b.y === LEVEL.top;
const rev = new Map();
for (const [a, outs] of edges) for (const z of outs) { if (!rev.has(z)) rev.set(z, []); rev.get(z).push(a); }
const back = new Set([...seen].filter(([, b]) => onStreet(b)).map(([k]) => k));
const q = [...back];
while (q.length) { const z = q.pop(); for (const a of rev.get(z) || []) if (!back.has(a)) { back.add(a); q.push(a); } }
const stuck = [...seen].filter(([k]) => !back.has(k)).map(([, b]) => `(${L.col(b.x)},${L.row(b.y - 1)})`);
const fails = [];
if (stuck.length) fails.push(`stuck (no way back to the street) at cells ${[...new Set(stuck)].slice(0, 20).join(' ')} (${stuck.length})`);
for (const s of LEVEL.secrets) {
  const [c0, r0, c1, r1] = s.area;
  const hit = [...seen.values()].some((b) => { const c = L.col(b.x), r = L.row(b.y - 1); return c >= c0 && c <= c1 && r >= r0 && r <= r1; });
  if (!hit) fails.push(`secret ${s.id} not reachable with the real physics`);
}
for (const k of [1, 2, 3]) {
  const d = LEVEL.digs[k];
  const hit = [...seen.values()].some((b) => L.col(b.x) === d.c && b.y === L.rowTop(d.r));
  if (!hit) fails.push(`dig face ${k} not reachable`);
}
// every platform (plank, bone, ice block; the mushroom only bounces) is something you can stand on: each run of them
// must be stood on somewhere (Jonathan, 11 Dec: "impossible to get on the top ones")
const tops = [];
for (let r = 0; r < L.h; r++) {
  for (let c = 0; c < L.w; c++) {
    const ch = MAP[r][c];
    if (!'=bc'.includes(ch) || (c > 0 && MAP[r][c - 1] === ch)) continue;
    let e = c; while (MAP[r][e + 1] === ch) e++;
    tops.push({ ch, r, c0: c, c1: e });
  }
}
const stood = [...seen.values()].filter((b) => b.ground);
for (const t of tops) {
  const on = stood.some((b) => b.y === L.rowTop(t.r) && b.x + 3.5 > t.c0 * T && b.x - 3.5 < (t.c1 + 1) * T);
  if (!on) fails.push(`platform '${t.ch}' at cols ${t.c0}-${t.c1} row ${t.r} can't be stood on`);
}
console.log(`physics: ${seen.size} places reached`);
if (fails.length) { console.error(fails.join('\n')); process.exit(1); }
console.log('physics reach ok');
