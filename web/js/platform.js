// The platformer: the level as cells, your rabbit's physics, and the routes Mortimer (and your
// rabbit, when it walks itself somewhere) takes through it. No Phaser here, so the tests can run it
// in node (test_platform.mjs). Positions are Art's world pixels; a body's y is its feet.

export const T = 8;
const SOLID = '#c';
const ONEWAY = '=bM';
const CLIMB = 'HR';

export class Level {
  constructor(map, meta) {
    this.orig = map.map((r) => r.split(''));
    this.map = map.map((r) => r.split(''));
    this.w = map[0].length;
    this.h = map.length;
    this.top = meta.top;
    this.meta = meta;
    this.dug = { 1: 0, 2: 0, 3: 0 };
  }

  cell(c, r) {
    if (c < 0 || c >= this.w || r >= this.h) return '#';
    if (r < 0) return '.';          // the sky over the street
    return this.map[r][c];
  }
  col(x) { return Math.floor(x / T); }
  row(y) { return Math.floor((y - this.top) / T); }
  rowTop(r) { return this.top + r * T; }
  mid(c) { return c * T + T / 2; }
  solid(c, r) { return SOLID.includes(this.cell(c, r)); }
  climb(c, r) { return CLIMB.includes(this.cell(c, r)); }
  water(c, r) { return this.cell(c, r) === '~'; }
  // something you land on from above but pass through from below: planks, bones, the mushroom,
  // and the top rung of a ladder or rope that has open air over it
  oneway(c, r) {
    const ch = this.cell(c, r);
    if (ONEWAY.includes(ch)) return true;
    return CLIMB.includes(ch) && !CLIMB.includes(this.cell(c, r - 1)) && !SOLID.includes(this.cell(c, r - 1));
  }
  support(c, r) { return this.solid(c, r) || this.oneway(c, r); }

  // where his own tunnel on a layer ends now (x of the soil face)
  faceX(layer) { const d = this.meta.digs[layer]; return d.c * T - this.dug[layer]; }

  // his digging: each dig pushes that layer's tunnel one pixel further west of its dig face.
  // Cells open once the tunnel has passed their right half, so the rabbit can follow him in.
  setDug(layer, px) {
    const d = this.meta.digs[layer];
    if (!d) return false;
    const L = Math.max(0, Math.min(px, d.c * T - T));
    if (L === this.dug[layer]) return false;
    this.dug[layer] = L;
    const edge = d.c * T - L;
    for (let r = d.r - d.rows; r < d.r; r++) {
      for (let c = 0; c < d.c; c++) this.map[r][c] = c * T + T / 2 >= edge ? '.' : this.orig[r][c];
    }
    return true;
  }
}

// ---------------------------------------------------------------- your rabbit's physics
export const PHYS = {
  run: 84, acc: 900, dec: 1400, air: 700,
  g: 860, jump: 245, cut: 110, fall: 330,
  climb: 66, coyote: 0.09, buffer: 0.13,
  swimG: 200, sink: 46, stroke: 150, swimRun: 56,
  bounce: 400,
};

export function makeBody(x, y) {
  return { x, y, vx: 0, vy: 0, w: 8, h: 12, ground: true, climbing: false, wet: false, coyote: 0, buffer: 0, dropTill: -1, t: 0, bouncy: false };
}

const approach = (v, to, d) => (v < to ? Math.min(to, v + d) : Math.max(to, v - d));

// one frame. input: left, right, up, down, jump (held), jumpPressed / upPressed (this frame only).
// Returns what happened, for the dust and splashes: { jumped, landed, bounced, splashed, climbing }
export function stepBody(L, b, inp, dt) {
  const ev = {};
  let first = true;
  let left = Math.min(dt, 0.05);
  while (left > 1e-6) {
    const h = Math.min(left, 1 / 120);
    sub(L, b, inp, h, ev, first);
    first = false;
    left -= h;
  }
  ev.climbing = b.climbing;
  return ev;
}

// the columns under the body, the one under its middle first: a rope or ladder anywhere under
// you counts, so you never have to stand pixel-exact over a one-cell shaft to use it
function bodyCols(L, b) {
  const m = L.col(b.x), a = L.col(b.x - b.w / 2 + 0.5), z = L.col(b.x + b.w / 2 - 0.5);
  return [m, a, z].filter((k, i, all) => all.indexOf(k) === i);
}
function grabCol(L, b) {
  for (const k of bodyCols(L, b)) if (L.climb(k, L.row(b.y - 1)) || L.climb(k, L.row(b.y - b.h / 2))) return k;
  return null;
}
function canGrab(L, b) { return grabCol(L, b) !== null; }
// standing on (or over) the top of a ladder or rope: the column to climb down
function downCol(L, b) {
  for (const k of bodyCols(L, b)) if (L.climb(k, L.row(b.y + 1))) return k;
  return null;
}

function sub(L, b, inp, dt, ev, first) {
  b.t += dt;
  const dir = (inp.right ? 1 : 0) - (inp.left ? 1 : 0);
  const c = L.col(b.x);
  if (first && (inp.jumpPressed || (inp.upPressed && !canGrab(L, b)))) b.buffer = PHYS.buffer;
  else b.buffer = Math.max(0, b.buffer - dt);
  const wasWet = b.wet;
  b.wet = L.water(c, L.row(b.y - 3));
  if (b.wet && !wasWet && b.vy > 40) ev.splashed = true;

  // grab a ladder or rope: Up when you are at one, Down when you stand on its top
  if (!b.climbing) {
    let k = null;
    if (inp.up && !inp.jumpPressed && b.buffer === 0 && (k = grabCol(L, b)) !== null) b.climbing = true;
    else if (inp.down && b.ground && (k = downCol(L, b)) !== null) {
      b.climbing = true;
      b.y += 1;
    }
    if (b.climbing) { b.x = L.mid(k); b.vx = 0; b.vy = 0; b.ground = false; b.bouncy = false; return; }
  }

  if (b.climbing) {
    const cx = L.mid(c);
    b.x += Math.max(-80 * dt, Math.min(80 * dt, cx - b.x));
    b.vx = 0;
    b.vy = ((inp.down ? 1 : 0) - (inp.up ? 1 : 0)) * PHYS.climb;
    if (b.buffer > 0) {                       // jump off
      b.climbing = false; b.buffer = 0;
      b.vy = -PHYS.jump * 0.8; b.vx = dir * PHYS.run;
      ev.jumped = true;
      return;
    }
    if (dir && !inp.up && !inp.down) {        // step off sideways
      b.climbing = false; b.vx = dir * PHYS.run * 0.7;
      return;
    }
    let ny = b.y + b.vy * dt;
    if (b.vy < 0) {
      // at the top rung with open air above: step up onto it and stand
      const r = L.row(b.y - 1);
      if (L.climb(c, r) && !L.climb(c, r - 1)) {
        const topY = L.rowTop(r);
        if (ny <= topY) {
          if (L.solid(c, r - 1)) ny = topY;
          else { b.y = topY; b.climbing = false; b.ground = true; b.vy = 0; return; }
        }
      }
      // never through soil overhead
      const head = L.row(ny - b.h);
      if (L.solid(c, head)) ny = L.rowTop(head + 1) + b.h;
    } else if (b.vy > 0) {
      const r = L.row(ny);
      if (L.solid(c, r) || (L.oneway(c, r) && !L.climb(c, r))) {   // the floor at the bottom
        b.y = L.rowTop(r); b.climbing = false; b.ground = true; b.vy = 0; return;
      }
    }
    b.y = ny;
    if (!L.climb(c, L.row(b.y - 1)) && !L.climb(c, L.row(b.y))) b.climbing = false;   // ran out of rope
    return;
  }

  // run
  const max = b.wet ? PHYS.swimRun : PHYS.run;
  const acc = b.ground ? (dir ? PHYS.acc : PHYS.dec) : PHYS.air;
  b.vx = approach(b.vx, dir * max, acc * dt);
  if (dir) b.face = dir;

  // jump (a little after leaving an edge still counts; a press just before landing too)
  b.coyote = b.ground ? PHYS.coyote : Math.max(0, b.coyote - dt);
  if (b.buffer > 0) {
    if (b.wet) {
      // a stroke: near the surface it lifts you out onto the bank
      const nearTop = !L.water(c, L.row(b.y - 3) - 1);
      b.vy = -(nearTop ? PHYS.jump * 0.85 : PHYS.stroke);
      b.buffer = 0; ev.jumped = true;
    } else if (b.coyote > 0) {
      b.vy = -PHYS.jump; b.coyote = 0; b.buffer = 0; b.ground = false; b.bouncy = false;
      ev.jumped = true;
    }
  }
  // Down on a plank or a bone: drop through it
  if (inp.down && b.ground && first) {
    const r = L.row(b.y);
    const cols = [L.col(b.x - b.w / 2 + 0.5), L.col(b.x + b.w / 2 - 0.5)];
    if (cols.every((k) => !L.solid(k, r) && !L.climb(k, r))) { b.dropTill = b.t + 0.25; b.ground = false; b.y += 1; }
  }
  // let go of the key early for a short hop
  if (!(inp.jump || inp.up) && b.vy < -PHYS.cut && !b.bouncy) b.vy = -PHYS.cut;
  b.vy = Math.min(b.vy + (b.wet ? PHYS.swimG : PHYS.g) * dt, b.wet ? PHYS.sink : PHYS.fall);

  moveX(L, b, b.vx * dt);
  moveY(L, b, b.vy * dt, ev);
}

function moveX(L, b, dx) {
  if (!dx) return;
  const nx = b.x + dx;
  const r0 = L.row(b.y - b.h + 0.01), r1 = L.row(b.y - 0.01);
  const edge = dx > 0 ? nx + b.w / 2 - 0.001 : nx - b.w / 2;
  const c = L.col(edge);
  for (let r = r0; r <= r1; r++) {
    if (L.solid(c, r)) {
      b.x = dx > 0 ? c * T - b.w / 2 : (c + 1) * T + b.w / 2;
      b.vx = 0;
      return;
    }
  }
  b.x = nx;
}

function moveY(L, b, dy, ev) {
  const c0 = L.col(b.x - b.w / 2 + 0.01), c1 = L.col(b.x + b.w / 2 - 0.01);
  if (dy < 0) {
    const ny = b.y + dy;
    const r = L.row(ny - b.h);
    for (let c = c0; c <= c1; c++) {
      if (L.solid(c, r)) { b.y = L.rowTop(r + 1) + b.h; b.vy = 0; return; }
    }
    b.y = ny; b.ground = false;
    return;
  }
  const ny = b.y + dy;
  const rA = L.row(b.y), rB = L.row(ny + 0.001);
  for (let r = rA; r <= rB; r++) {
    const top = L.rowTop(r);
    if (b.y > top + 0.001 || ny < top) continue;      // feet do not cross this row's top
    let land = null;
    for (let c = c0; c <= c1; c++) {
      if (L.solid(c, r)) land = 'solid';
      else if (!land && L.oneway(c, r) && b.t >= b.dropTill) land = L.cell(c, r) === 'M' ? 'boing' : 'oneway';
    }
    if (land) {
      const wasAir = !b.ground;
      b.y = top;
      if (land === 'boing' && b.vy > 60) {
        b.vy = -PHYS.bounce; b.ground = false; b.bouncy = true; ev.bounced = true;
        return;
      }
      if (wasAir && b.vy > 120) ev.landed = true;
      b.vy = 0; b.ground = true; b.bouncy = false;
      return;
    }
  }
  b.y = ny;
  b.ground = false;
}

// ---------------------------------------------------------------- routes through the level
// A node is a place to be with your feet on the top of row f in column c (key f * w + c, f >= -1).
// opt: height (rows the body needs), jump (rows up a jump reaches, 0 for Mortimer), gap (cols he
// steps over), step (rows he scrambles up or down at once), drop (most rows he lets himself fall).
export const RABBIT = { height: 2, jump: 4, across: 5, gap: 0, step: 0, drop: 99, swim: true, bounce: 11 };
export const MOLE = { height: 3, jump: 0, across: 0, gap: 2, step: 1, drop: 2, swim: false, bounce: 0 };

export function navGraph(L, opt) {
  const W = L.w;
  const key = (c, f) => (f + 1) * W + c;
  const clear = (c, f0, f1) => { for (let r = f0; r <= f1; r++) if (L.solid(c, r)) return false; return true; };
  const body = (c, f) => clear(c, f - opt.height, f - 1);
  const stand = (c, f) => c >= 0 && c < W && L.support(c, f) && body(c, f);
  const hold = (c, f) => L.climb(c, f - 1) && body(c, f);
  const swim = (c, f) => opt.swim && L.water(c, f - 1);
  const node = (c, f) => stand(c, f) || hold(c, f) || swim(c, f);
  const adj = new Map();
  const add = (a, b, type, cost) => {
    if (!adj.has(a)) adj.set(a, []);
    adj.get(a).push({ to: b, type, cost });
  };
  // a jump: along the start floor to some column k, straight up to the apex, across, then down
  // into (c2, f2). k may be one past either end (you jump out round a ledge's lip).
  const arc = (c, f, c2, f2) => {
    const apex = Math.min(f, f2);
    const lo = Math.min(c, c2) - 1, hi = Math.max(c, c2) + 1;
    const run = (a, b, top, bot) => { const s = Math.sign(b - a); for (let x = a; ; x += s) { if (!clear(x, top, bot)) return false; if (x === b) return true; } };
    for (let r = apex; r < f2; r++) if (L.support(c2, r) && !L.climb(c2, r)) return false;
    for (let k = lo; k <= hi; k++) {
      if (!run(c, k, f - opt.height, f - 1)) continue;
      if (!clear(k, apex - opt.height, f - 1)) continue;
      if (!run(k, c2, apex - opt.height, apex - 1)) continue;
      return true;
    }
    return false;
  };
  // falling straight down column c from row f: where you land (or start swimming)
  const fallTo = (c, f, max) => {
    for (let r = f; r < L.h && r - f <= max; r++) {
      if (L.water(c, r)) return swim(c, r + 1) ? r + 1 : null;
      if (L.support(c, r)) return stand(c, r) ? r : null;
    }
    return null;
  };
  for (let f = -1; f < L.h; f++) {
    for (let c = 0; c < W; c++) {
      if (!node(c, f)) continue;
      const k = key(c, f);
      const st = stand(c, f);
      for (const s of [-1, 1]) {
        const n = c + s;
        if (st && stand(n, f)) add(k, key(n, f), 'walk', 1);
        if (swim(c, f) && (swim(n, f) || stand(n, f))) add(k, key(n, f), 'swim', 2);
        // Mortimer is wider than a cell: he steps over a narrow hole
        if (st && opt.gap) {
          for (let g = 1; g <= opt.gap; g++) {
            const m = c + s * (g + 1);
            let ok = true;
            for (let q = 1; q <= g; q++) if (!body(c + s * q, f) || L.support(c + s * q, f)) ok = false;
            if (ok && stand(m, f)) { add(k, key(m, f), 'walk', g + 1); break; }
          }
        }
        // he scrambles up or down a small step
        if (st && opt.step) {
          for (let d = 1; d <= opt.step; d++) {
            if (stand(n, f - d) && body(c, f - d)) add(k, key(n, f - d), 'step', 1.5 + d);
            if (stand(n, f + d) && body(n, f)) add(k, key(n, f + d), 'step', 1.5 + d);
          }
        }
        // off an edge: fall
        if ((st || hold(c, f)) && !L.support(n, f) && body(n, f) && !L.solid(n, f)) {
          const to = fallTo(n, f, opt.drop);
          if (to !== null && to > f) add(k, key(n, to), 'fall', 1 + (to - f) * 0.3);
        }
      }
      // swim up and down
      if (swim(c, f)) for (const d of [-1, 1]) if (swim(c, f + d) || (d < 0 && stand(c, f + d))) add(k, key(c, f + d), 'swim', 2);
      // down through a plank or bone
      if (st && opt.jump && L.oneway(c, f) && !L.climb(c, f) && L.cell(c, f) !== 'M') {
        const to = fallTo(c, f + 1, opt.drop);
        if (to !== null) add(k, key(c, to), 'fall', 1 + (to - f) * 0.3);
      }
      // ladders and ropes, up and down
      if (hold(c, f) || (st && L.climb(c, f))) {
        if (hold(c, f) && node(c, f - 1) && (hold(c, f - 1) || stand(c, f - 1))) add(k, key(c, f - 1), 'climb', 1.2);
        if ((hold(c, f + 1) || (L.climb(c, f) && stand(c, f + 1)))) add(k, key(c, f + 1), 'climb', 1.2);
      }
      // jumps (and the mushroom's boing)
      const up = L.cell(c, f) === 'M' ? opt.bounce : (st || swim(c, f)) ? opt.jump : 0;
      if (up) {
        const reach = L.cell(c, f) === 'M' ? 5 : opt.across;
        const fromWater = !st && swim(c, f);
        if (fromWater && L.water(c, f - 2)) continue;   // only from the surface
        for (let dy = -6; dy <= up; dy++) {
          for (let dx = -reach; dx <= reach; dx++) {
            if (!dx && dy <= 0) continue;
            if (dy > 2 && Math.abs(dx) > (L.cell(c, f) === 'M' ? 5 : 3)) continue;
            const c2 = c + dx, f2 = f - dy;
            if (!stand(c2, f2) || !arc(c, f, c2, f2)) continue;
            if (!dx && L.climb(c, f - 1)) continue;
            add(k, key(c2, f2), L.cell(c, f) === 'M' ? 'bounce' : 'jump', 2 + Math.abs(dx) * 0.4 + Math.max(0, dy) * 0.8);
          }
        }
      }
    }
  }
  return { L, opt, adj, key, unkey: (k) => ({ c: k % W, f: Math.floor(k / W) - 1 }), node, stand };
}

// the node nearest to a point (feet), preferring one at or a little below it
export function nearestNode(G, x, y) {
  const { L } = G;
  const c0 = L.col(x), f0 = Math.round((y - L.top) / T);
  let best = null;
  for (let df = -6; df <= 12; df++) {
    for (let dc = -12; dc <= 12; dc++) {
      const c = c0 + dc, f = f0 + df;
      if (!G.adj.has(G.key(c, f))) continue;
      const score = Math.abs(dc) + Math.abs(df) * (df < 0 ? 2.5 : 1.5);
      if (!best || score < best.score) best = { score, k: G.key(c, f) };
    }
  }
  return best ? best.k : null;
}

// shortest way from node a to node b: a list of steps { c, f, type } (Dijkstra)
export function route(G, a, b) {
  if (a === null || b === null) return null;
  if (a === b) return [];
  const dist = new Map([[a, 0]]);
  const prev = new Map();
  const open = [[0, a]];
  const done = new Set();
  while (open.length) {
    let i = 0;
    for (let j = 1; j < open.length; j++) if (open[j][0] < open[i][0]) i = j;
    const [d, n] = open[i];
    open[i] = open[open.length - 1];
    open.pop();
    if (done.has(n)) continue;
    done.add(n);
    if (n === b) break;
    for (const e of G.adj.get(n) || []) {
      const nd = d + e.cost;
      if (nd < (dist.get(e.to) ?? Infinity)) { dist.set(e.to, nd); prev.set(e.to, { n, type: e.type }); open.push([nd, e.to]); }
    }
  }
  if (!prev.has(b)) return null;
  const out = [];
  for (let n = b; n !== a; n = prev.get(n).n) out.unshift({ ...G.unkey(n), type: prev.get(n).type });
  return out;
}

// every node you can get to from a (for the tests)
export function reach(G, a) {
  const seen = new Set([a]);
  const todo = [a];
  while (todo.length) {
    const n = todo.pop();
    for (const e of G.adj.get(n) || []) if (!seen.has(e.to)) { seen.add(e.to); todo.push(e.to); }
  }
  return seen;
}

// a route as moves to animate: runs of walking or climbing joined, each jump or fall on its own.
// Points are feet positions in world pixels.
export function moves(G, from, steps) {
  const { L } = G;
  const pt = (s) => ({ x: L.mid(s.c), y: L.rowTop(s.f) });
  const out = [];
  let at = from;
  for (const s of steps) {
    const p = pt(s);
    const last = out[out.length - 1];
    const kind = s.type === 'swim' ? 'swim' : s.type;
    if (last && last.type === kind && (kind === 'walk' || kind === 'climb' || kind === 'swim')) last.to = p;
    else out.push({ type: kind, from: at, to: p });
    at = p;
  }
  return out;
}
