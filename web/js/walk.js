// Where the visitor can walk: the street, the burrow mouth, the chamber floor and every tunnel he
// has dug, as a graph of straight edges at foot level. Pure functions (no Phaser), shared by the
// page and the tests. A position is { e: edge index, t: distance from the edge's first node }.

// lines: arrays of points. Points within `join` px of each other become one node, so lines that
// meet join; a point within `onEdge` px of another line splits that line there and joins it.
export function buildGraph(lines, join = 1, onEdge = 1) {
  const near = (p, q) => Math.hypot(p.x - q.x, p.y - q.y) <= join;
  const nodes = [];
  const edges = [];
  const nodeAt = (p) => {
    let i = nodes.findIndex((n) => near(n, p));
    if (i < 0) { nodes.push({ x: p.x, y: p.y }); i = nodes.length - 1; }
    return i;
  };
  for (const line of lines) {
    for (let k = 1; k < line.length; k++) {
      const a = nodeAt(line[k - 1]), b = nodeAt(line[k]);
      if (a === b) continue;
      const len = Math.hypot(nodes[b].x - nodes[a].x, nodes[b].y - nodes[a].y);
      edges.push({ a, b, len });
    }
  }
  // a line that passes through another line's end point (the burrow mouth on the street) joins it there
  for (let n = 0; n < nodes.length; n++) {
    for (let i = 0; i < edges.length; i++) {
      const e = edges[i];
      if (e.a === n || e.b === n) continue;
      const q = project(nodes, e, nodes[n]);
      if (q.d <= onEdge && q.t > 1 && q.t < e.len - 1) {
        const tail = { a: n, b: e.b, len: e.len - q.t };
        e.b = n; e.len = q.t;
        edges.push(tail);
      }
    }
  }
  const adj = nodes.map(() => []);
  edges.forEach((e, i) => { adj[e.a].push(i); adj[e.b].push(i); });
  return { nodes, edges, adj };
}

function project(nodes, e, p) {
  const A = nodes[e.a], B = nodes[e.b];
  const ux = (B.x - A.x) / e.len, uy = (B.y - A.y) / e.len;
  const t = Math.max(0, Math.min(e.len, (p.x - A.x) * ux + (p.y - A.y) * uy));
  const x = A.x + ux * t, y = A.y + uy * t;
  return { t, x, y, d: Math.hypot(p.x - x, p.y - y) };
}

export function pointOf(g, pos) {
  const e = g.edges[pos.e];
  const A = g.nodes[e.a], B = g.nodes[e.b];
  const f = e.len ? pos.t / e.len : 0;
  return { x: A.x + (B.x - A.x) * f, y: A.y + (B.y - A.y) * f };
}

// the unit direction of an edge, leaving node n
function dirFrom(g, i, n) {
  const e = g.edges[i];
  const from = g.nodes[n], to = g.nodes[e.a === n ? e.b : e.a];
  return { x: (to.x - from.x) / e.len, y: (to.y - from.y) / e.len };
}

export function nearest(g, p) {
  let best = null;
  g.edges.forEach((e, i) => {
    const q = project(g.nodes, e, p);
    // prefer what is under the click: vertical distance counts double, so a click in the soil
    // picks the tunnel at that depth rather than the street above it
    const score = Math.hypot(p.x - q.x, (p.y - q.y) * 2);
    if (!best || score < best.score) best = { e: i, t: q.t, score };
  });
  return best && { e: best.e, t: best.t };
}

const MIN_DOT = 0.35;
const SNAP = 7;
const dot2 = (g, i, n, dir) => { const d = dirFrom(g, i, n); return d.x * dir.x + d.y * dir.y; };

// one step with the arrow keys: along the current edge if it goes that way, else onto the edge at
// the next node that goes most that way. Returns the new position and whether it moved.
export function steer(g, pos, dir, dist) {
  let { e, t } = pos;
  let left = dist;
  let moved = false;
  for (let guard = 0; guard < 8 && left > 0; guard++) {
    const E = g.edges[e];
    const u = dirFrom(g, e, E.a);
    const dot = u.x * dir.x + u.y * dir.y;
    const atA = t <= 0.01, atB = t >= E.len - 0.01;
    if (Math.abs(dot) >= MIN_DOT && !(dot < 0 && atA) && !(dot > 0 && atB)) {
      const nt = Math.max(0, Math.min(E.len, t + Math.sign(dot) * left));
      left -= Math.abs(nt - t);
      t = nt;
      moved = true;
      continue;
    }
    // at a node: take the edge that goes most the way of the keys. Just past a turning (up the
    // burrow mouth, down a tunnel), step back onto it first, so the keys need not be pixel-exact.
    let n = atA ? E.a : atB ? E.b : null;
    if (n === null) {
      if (Math.abs(dot) >= MIN_DOT) break;
      const end = t < E.len - t ? E.a : E.b;
      const gap = Math.min(t, E.len - t);
      if (gap > SNAP || !g.adj[end].some((i) => i !== e && dot2(g, i, end, dir) > MIN_DOT)) break;
      t = end === E.a ? 0 : E.len;
      left -= gap;
      moved = true;
      n = end;
    }
    let pick = null, pickDot = MIN_DOT;
    for (const i of g.adj[n]) {
      if (i === e) continue;
      const d = dirFrom(g, i, n);
      const dd = d.x * dir.x + d.y * dir.y;
      if (dd > pickDot) { pick = i; pickDot = dd; }
    }
    if (pick === null) break;
    e = pick;
    t = g.edges[pick].a === n ? 0 : g.edges[pick].len;
  }
  return { pos: { e, t }, moved };
}

// a click: the nodes to pass through, shortest first (Dijkstra), ending at the target position
export function plan(g, from, to) {
  if (from.e === to.e) return [];
  const N = g.nodes.length;
  const dist = new Array(N).fill(Infinity);
  const prev = new Array(N).fill(-1);
  const F = g.edges[from.e];
  dist[F.a] = from.t; dist[F.b] = F.len - from.t;
  const done = new Array(N).fill(false);
  for (;;) {
    let n = -1;
    for (let k = 0; k < N; k++) if (!done[k] && dist[k] < Infinity && (n < 0 || dist[k] < dist[n])) n = k;
    if (n < 0) break;
    done[n] = true;
    for (const i of g.adj[n]) {
      const E = g.edges[i];
      const m = E.a === n ? E.b : E.a;
      if (dist[n] + E.len < dist[m]) { dist[m] = dist[n] + E.len; prev[m] = n; }
    }
  }
  const T = g.edges[to.e];
  const viaA = dist[T.a] + to.t, viaB = dist[T.b] + (T.len - to.t);
  let n = viaA <= viaB ? T.a : T.b;
  if (dist[n] === Infinity) return null;
  const path = [];
  while (n >= 0) { path.unshift(n); n = prev[n]; }
  return path;
}

// move along a plan: toward the next node in it, then onto the target edge
export function follow(g, pos, path, to, dist) {
  let { e, t } = pos;
  let left = dist;
  for (let guard = 0; guard < 8 && left > 0; guard++) {
    const E = g.edges[e];
    if (!path.length) {
      if (e !== to.e) { e = to.e; t = to.t; break; }
      const nt = t + Math.max(-left, Math.min(left, to.t - t));
      left -= Math.abs(nt - t);
      t = nt;
      if (Math.abs(t - to.t) < 0.01) return { pos: { e, t }, arrived: true };
      continue;
    }
    const n = path[0];
    if (E.a !== n && E.b !== n) {
      // the plan's first node is on another edge that meets this one: hop over at the shared node
      const shared = [E.a, E.b].find((m) => g.adj[m].some((i) => g.edges[i].a === n || g.edges[i].b === n));
      if (shared === undefined) { path.shift(); continue; }
      path.unshift(shared);
      continue;
    }
    const goal = E.a === n ? 0 : E.len;
    const nt = t + Math.max(-left, Math.min(left, goal - t));
    left -= Math.abs(nt - t);
    t = nt;
    if (Math.abs(t - goal) < 0.01) {
      path.shift();
      const next = path.length ? path[0] : null;
      const nextEdge = next !== null
        ? g.adj[n].find((i) => (g.edges[i].a === next || g.edges[i].b === next))
        : (g.adj[n].includes(to.e) ? to.e : undefined);
      if (nextEdge === undefined) { if (next === null) return { pos: { e, t }, arrived: true }; continue; }
      e = nextEdge;
      t = g.edges[e].a === n ? 0 : g.edges[e].len;
    }
  }
  return { pos: { e, t }, arrived: false };
}
