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
  // two lines over the same stretch (a room floor on a tunnel floor) are one way, not two
  const seen = new Set();
  for (let i = edges.length - 1; i >= 0; i--) {
    const k = edges[i].a < edges[i].b ? `${edges[i].a},${edges[i].b}` : `${edges[i].b},${edges[i].a}`;
    if (seen.has(k)) edges.splice(i, 1); else seen.add(k);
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
const AHEAD = 40;

// which way heading off from point p toward node n (then on along a corridor) really goes: look
// ahead up to AHEAD px, so a short steep step inside a sloping tunnel does not hide where it leads
function aim(g, p, n, edge) {
  let node = n, from = edge, left = AHEAD, q = g.nodes[n];
  left -= Math.hypot(q.x - p.x, q.y - p.y);
  for (let k = 0; k < 8 && left > 0; k++) {
    const next = g.adj[node].filter((i) => i !== from);
    if (next.length !== 1) break;
    const E = g.edges[next[0]];
    const m = E.a === node ? E.b : E.a;
    const A = g.nodes[node], B = g.nodes[m];
    if (E.len >= left) { const f = left / E.len; q = { x: A.x + (B.x - A.x) * f, y: A.y + (B.y - A.y) * f }; break; }
    left -= E.len; q = B; node = m; from = next[0];
  }
  const dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy) || 1;
  return { x: dx / d, y: dy / d };
}
const far = (g, i, n) => { const E = g.edges[i]; return E.a === n ? E.b : E.a; };
const score = (v, dir) => v.x * dir.x + v.y * dir.y;

// one step with the arrow keys. On an edge it goes the end whose way on matches the keys best;
// along a corridor it keeps going round bends; at a fork it takes the branch that goes most the
// way of the keys. Returns the new position and whether it moved.
export function steer(g, pos, dir, dist) {
  let { e, t } = pos;
  let left = dist;
  let moved = false;
  let came = null;    // the edge we just arrived by, at a node
  for (let guard = 0; guard < 12 && left > 0.0001; guard++) {
    const E = g.edges[e];
    const atA = t <= 0.01, atB = t >= E.len - 0.01;
    if (atA || atB) {
      const n = atA ? E.a : E.b;
      // a corridor bend: keep going the way you came
      const others = g.adj[n].filter((i) => i !== (came ?? -1));
      let pick = null;
      if (came !== null && g.adj[n].length === 2) pick = others[0];
      else {
        let best = MIN_DOT;
        for (const i of g.adj[n]) {
          if (i === came) continue;
          const sc = score(aim(g, g.nodes[n], far(g, i, n), i), dir);
          if (sc > best) { best = sc; pick = i; }
        }
      }
      if (pick === null) break;
      if (pick !== e) { e = pick; t = g.edges[e].a === n ? 0 : g.edges[e].len; continue; }
      // the best way is the edge we are on: fall through and walk it
    }
    const here = pointOf(g, { e, t });
    const ways = [];
    if (t > 0.01) ways.push({ n: g.edges[e].a, to: 0 });
    if (t < g.edges[e].len - 0.01) ways.push({ n: g.edges[e].b, to: g.edges[e].len });
    let way = null, best = MIN_DOT;
    for (const w of ways) { const sc = score(aim(g, here, w.n, e), dir); if (sc > best) { best = sc; way = w; } }
    if (!way) {
      // just past a turning (the burrow mouth, a ramp): step back onto it, so keys need not be exact
      const near = ways.map((w) => ({ ...w, gap: Math.abs(w.to - t) })).filter((w) => w.gap <= SNAP)
        .find((w) => g.adj[w.n].some((i) => i !== e && score(aim(g, g.nodes[w.n], far(g, i, w.n), i), dir) > MIN_DOT));
      if (!near) break;
      t = near.to; left -= near.gap; moved = true; came = e;
      continue;
    }
    const step = Math.min(left, Math.abs(way.to - t));
    t += Math.sign(way.to - t) * step;
    left -= step;
    moved = moved || step > 0;
    came = e;
  }
  return { pos: { e, t }, moved };
}

// up or down where there is no way up or down: the nearest place (along the tunnels) where one starts
export function nearestWay(g, pos, dir) {
  const N = g.nodes.length;
  const D = new Array(N).fill(Infinity);
  const E0 = g.edges[pos.e];
  D[E0.a] = pos.t; D[E0.b] = E0.len - pos.t;
  const done = new Array(N).fill(false);
  const here = pointOf(g, pos);
  let best = null;
  for (;;) {
    let n = -1;
    for (let k = 0; k < N; k++) if (!done[k] && D[k] < Infinity && (n < 0 || D[k] < D[n])) n = k;
    if (n < 0) break;
    done[n] = true;
    if (!best || D[n] < best.d) {
      for (const i of g.adj[n]) {
        const m = far(g, i, n);
        // a real way up or down: it climbs or drops at least 12 px over the next stretch
        const v = aim(g, g.nodes[n], m, i);
        const drop = (g.nodes[m].y - here.y) * dir.y;   // ends up higher (or lower) than you are now
        if (score(v, dir) > 0.45 && drop > 12) { best = { d: D[n], n }; break; }
      }
    }
    for (const i of g.adj[n]) { const m = far(g, i, n); D[m] = Math.min(D[m], D[n] + g.edges[i].len); }
  }
  if (!best) return null;
  const i = g.adj[best.n][0];
  return { e: i, t: g.edges[i].a === best.n ? 0 : g.edges[i].len };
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
