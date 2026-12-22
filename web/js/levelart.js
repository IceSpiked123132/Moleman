// Paints the platformer level (js/level.js) in Art's palette, the way Art paints the big world
// (design/tools/make_underground.py): soil bands blended with a 4x4 ordered dither, tunnels as the
// soil one or two steps darker, floors lit (sand), ceilings in shadow, the right-hand walls catching
// the upper-left light, lamps with dithered pools of light. The street on top is Art's own pixels.
// Collision stays on the 8 px cells; only the look of the edges is roughened, never the floors.

export const PAL = {
  ink: '#1b1423', night: '#2a2338', slate: '#3b3552', stone: '#5a5672', fog: '#8d8aa3', paper: '#f4ecd6',
  clay: '#5e3a2e', loam: '#8c5234', topsoil: '#c07a42', sand: '#e6b876',
  furdark: '#43333f', fur: '#6e5662', furlight: '#a3878f', nose: '#ea8f9b',
  berry: '#a8384a', brick: '#d9533b', gold: '#f0b13b', lamp: '#ffe48f',
  moss: '#3e6a3e', leaf: '#74a84e', lime: '#c2dc72', skydeep: '#2f4f86', sky: '#5c8fca', ice: '#8fe0d4',
};
const NAMES = Object.keys(PAL);
const I = Object.fromEntries(NAMES.map((n, i) => [n, i + 1]));   // 0 = transparent
const RGB = [[0, 0, 0, 0], ...NAMES.map((n) => { const h = PAL[n]; return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16), 255]; })];
const step = (pairs) => { const t = new Uint8Array(NAMES.length + 1); t.forEach((_, i) => { t[i] = i; }); for (const [a, b] of pairs) t[I[a]] = I[b]; return t; };
// one step along each ramp (Art's LIGHTER / DARKER)
const LIGHTER = step([['ink', 'night'], ['night', 'slate'], ['slate', 'stone'], ['stone', 'fog'], ['fog', 'paper'], ['clay', 'loam'], ['loam', 'topsoil'], ['topsoil', 'sand'], ['sand', 'lamp'], ['furdark', 'fur'], ['fur', 'furlight'], ['furlight', 'paper'], ['berry', 'brick'], ['brick', 'gold'], ['gold', 'lamp'], ['moss', 'leaf'], ['leaf', 'lime'], ['lime', 'lamp'], ['skydeep', 'sky'], ['sky', 'ice'], ['ice', 'paper'], ['nose', 'paper']]);
const DARKER = step([['night', 'ink'], ['slate', 'night'], ['stone', 'slate'], ['fog', 'stone'], ['paper', 'fog'], ['clay', 'furdark'], ['loam', 'clay'], ['topsoil', 'loam'], ['sand', 'topsoil'], ['furdark', 'ink'], ['fur', 'furdark'], ['furlight', 'fur'], ['nose', 'berry'], ['berry', 'furdark'], ['brick', 'berry'], ['gold', 'topsoil'], ['lamp', 'gold'], ['moss', 'night'], ['leaf', 'moss'], ['lime', 'leaf'], ['skydeep', 'night'], ['sky', 'skydeep'], ['ice', 'sky']]);
const B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
const bayer = (x, y) => (B4[y & 3][x & 3] + 0.5) / 16;
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hash = (x, y) => { let h = Math.imul(x * 374761393 + y * 668265263, 1274126177); h ^= h >>> 13; return ((h >>> 0) % 1000) / 1000; };

class Px {
  constructor(w, h) { this.w = w; this.h = h; this.a = new Uint8Array(w * h); }
  get(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h ? this.a[y * this.w + x] : 0; }
  set(x, y, c) { if (x >= 0 && y >= 0 && x < this.w && y < this.h && c) this.a[y * this.w + x] = typeof c === 'string' ? I[c] : c; }
  rect(x0, y0, x1, y1, c) { for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) this.set(x, y, c); }
  dither(x0, x1, y0, y1, top, bot) {
    for (let y = y0; y < y1; y++) { const t = (y - y0 + 0.5) / Math.max(1, y1 - y0); for (let x = x0; x < x1; x++) this.set(x, y, t > bayer(x, y) ? bot : top); }
  }
  shift(x, y, table) { const v = this.get(x, y); if (v) this.set(x, y, table[v]); }
  toCanvas(canvas, y0 = 0) {
    const ctx = canvas.getContext('2d');
    const img = ctx.createImageData(this.w, this.h - y0);
    for (let i = y0 * this.w, j = 0; i < this.a.length; i++, j += 4) { const c = RGB[this.a[i]]; img.data[j] = c[0]; img.data[j + 1] = c[1]; img.data[j + 2] = c[2]; img.data[j + 3] = c[3]; }
    ctx.putImageData(img, 0, y0);
  }
}

function crystal(p, x, y, h) {
  for (let dy = 0; dy < h; dy++) for (let dx = -(dy >> 1); dx <= dy >> 1; dx++) p.set(x + dx, y + dy, dx < 0 ? 'ice' : dx === 0 ? 'sky' : 'skydeep');
  p.set(x, y - 1, 'paper');
}

// ---------------------------------------------------------------- soil (Art's bands and grit)
function soil(p, L) {
  const W = p.w, H = p.h, a1 = L.top, b1 = 200, b2 = 360;
  p.rect(0, a1, W, b1, 'topsoil');
  p.dither(0, W, a1, a1 + 6, 'moss', 'topsoil');
  p.dither(0, W, b1 - 24, b1, 'topsoil', 'loam');
  p.rect(0, b1, W, b2, 'loam');
  p.dither(0, W, b2 - 24, b2, 'loam', 'clay');
  p.rect(0, b2, W, H, 'slate');
  p.dither(0, W, b2 - 6, b2 + 6, 'clay', 'slate');
  p.dither(0, W, H - 50, H, 'slate', 'night');
  const r = rng(21);
  const R = (a, b) => a + Math.floor(r() * (b - a));
  for (let i = 0; i < 260; i++) {
    const x = R(0, W), y = R(a1 + 8, b1 - 6);
    if (r() < 0.5) { const n = R(3, 9); for (let k = 0; k < n; k++) p.set(x + k, y + (k % 3 === 1 ? 1 : 0), 'loam'); }
    else { p.set(x, y, 'sand'); p.set(x + 1, y, 'sand'); }
  }
  for (let i = 0; i < 22; i++) {
    const x = R(10, W - 10), y = R(a1 + 10, b1 - 8);
    [0, -1, -1, 0, 1, 1, 0].forEach((dy, k) => p.set(x + k, y + dy, 'nose'));
    p.set(x + 6, y, 'berry');
  }
  for (let i = 0; i < 240; i++) {
    const x = R(0, W - 3), y = R(b1 + 2, b2 - 4);
    p.rect(x, y, x + 3, y + 2, 'stone'); p.set(x, y, 'fog'); p.set(x + 2, y + 1, 'slate');
  }
  for (let i = 0; i < 34; i++) crystal(p, R(10, W - 10), R(b2 + 8, H - 12), [5, 6, 7][R(0, 3)]);
  for (let i = 0; i < 300; i++) p.set(R(0, W), R(b2, H), 'stone');
}

// ---------------------------------------------------------------- which pixels are open
function openMask(L, w, h) {
  const m = new Uint8Array(w * h);
  const T = 8;
  const open = (c, r) => !L.solid(c, r) && r >= 0;
  const ceilN = (x, r) => Math.floor(1.6 + 1.4 * Math.sin(x * 0.29 + r * 1.7) + hash(x >> 1, r) * 0.9);
  const wallN = (y, c) => Math.floor(0.8 + 0.9 * Math.sin(y * 0.41 + c * 2.3) + hash(c, y >> 1) * 0.6);
  for (let r = 0; r < L.h; r++) {
    for (let c = 0; c < L.w; c++) {
      if (!open(c, r)) continue;
      const shaft = L.climb(c, r) || L.climb(c, r - 1);
      const up = L.solid(c, r - 1) && r > 0, lt = L.solid(c - 1, r), rt = L.solid(c + 1, r), dn = L.solid(c, r + 1);
      for (let ly = 0; ly < T; ly++) {
        const y = L.top + r * T + ly;
        if (y >= h) continue;
        for (let lx = 0; lx < T; lx++) {
          const x = c * T + lx;
          let soilHere = false;
          if (up && !shaft && ly < ceilN(x, r)) soilHere = true;
          if (lt && lx < wallN(y, c) && !shaft) soilHere = true;
          if (rt && 7 - lx < wallN(y, c + 1) && !shaft) soilHere = true;
          // round the corners: a ceiling meets a wall
          if (up && lt && lx + ly < 5) soilHere = true;
          if (up && rt && 7 - lx + ly < 5) soilHere = true;
          if (!up && !lt && L.solid(c - 1, r - 1) && r > 0 && lx + ly < 2) soilHere = true;
          if (!up && !rt && L.solid(c + 1, r - 1) && r > 0 && 7 - lx + ly < 2) soilHere = true;
          // a little fillet where a floor meets a wall
          if (dn && lt && lx + (7 - ly) < 2) soilHere = true;
          if (dn && rt && (7 - lx) + (7 - ly) < 2) soilHere = true;
          if (!soilHere) m[y * w + x] = 1;
        }
      }
    }
  }
  // his own digging: exact to the pixel
  for (const k of [1, 2, 3]) {
    const d = L.meta.digs[k];
    if (!L.dug[k]) continue;
    const x0 = L.faceX(k), x1 = d.c * 8;
    const y0 = L.top + (d.r - d.rows) * 8, y1 = L.top + d.r * 8;
    for (let y = y0; y < y1; y++) {
      const roof = y - y0 < 2 + Math.floor(hash(y, k) * 1.5);
      for (let x = Math.max(0, x0 + (y - y0 < 3 || y1 - y < 2 ? 1 : 0)); x < x1; x++) if (!roof || x > x0 + 3) m[y * w + x] = 1;
    }
  }
  return m;
}

// ---------------------------------------------------------------- the painting
// world: Art's world image (for the street rows). Returns canvases: level (everything still),
// soil (the soil before any tunnel, for the secret covers)
// cave: {img, x, y}, Art's back walls for the deepest cavern (design/deep/cave.png)
export function paintLevel(L, world, cave) {
  const w = L.w * 8, h = L.top + L.h * 8;
  const p = new Px(w, h);
  soil(p, L);
  scenery(p, L, world);
  const soilOnly = new Px(w, h);
  soilOnly.a.set(p.a);
  const m = openMask(L, w, h);
  carve(p, m, 0, 0, w, h);
  const walls = caveWalls(cave);
  stampCave(p, m, walls, 0, 0, w, h);
  // the deepest cavern brings its own light
  const lamps = lampSpots(L, m, w, h).filter((s) => !walls || s.y < 376 || s.x < walls.x || s.x > 800);
  for (const s of lamps) lamp(p, m, s.x, s.y, w);
  furniture(p, L);
  treasures(p, L);
  props(p, L);
  // the canvases
  const mk = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  const level = mk();
  p.toCanvas(level, L.top);
  const ctx = level.getContext('2d');
  if (world) ctx.drawImage(world, 0, 0, w, L.top + 2, 0, 0, w, L.top + 2);
  // holes in the street (the burrow mouth, the rabbit holes): their open pixels go over the grass
  for (let x = 0; x < w; x++) for (let y = L.top; y < L.top + 2; y++) if (m[y * w + x]) { const c = RGB[p.a[y * w + x]]; ctx.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`; ctx.fillRect(x, y, 1, 1); }
  const soilC = mk();
  soilOnly.toCanvas(soilC, L.top);
  return { level, soil: soilC, lamps, open: (x, y) => m[y * w + x], hidden: hiddenLevel(L, world, mk, walls), repaint: (x0, y0, x1, y1) => repaint(L, p, soilOnly, level, x0, y0, x1, y1, walls) };
}

// the same level with every hidden secret filled in with soil: the covers are cut from this, so a
// secret's room leaves no lit edge or rim behind before your rabbit finds it
function hiddenLevel(L, world, mk, walls) {
  const map = L.orig.map((r) => r.slice());
  for (const s of L.meta.secrets || []) {
    if (s.cover === false) continue;
    const [c0, r0, c1, r1] = s.area;
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) map[r][c] = '#';
  }
  const H = Object.create(Object.getPrototypeOf(L));
  Object.assign(H, L, { map, dug: { 1: 0, 2: 0, 3: 0 } });
  const w = L.w * 8, h = L.top + L.h * 8;
  const p = new Px(w, h);
  soil(p, H);
  scenery(p, H, world);
  const m = openMask(H, w, h);
  carve(p, m, 0, 0, w, h);
  stampCave(p, m, walls, 0, 0, w, h);
  furniture(p, H);
  props(p, H);
  const c = mk();
  p.toCanvas(c, L.top);
  return c;
}

// after a dig: paint that strip again from the soil
function repaint(L, p, soilOnly, canvas, x0, y0, x1, y1, walls) {
  const w = p.w;
  const m = openMask(L, w, p.h);
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) p.a[y * w + x] = soilOnly.a[y * w + x];
  carve(p, m, x0, y0, x1, y1);
  stampCave(p, m, walls, x0, y0, x1, y1);
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(x1 - x0, y1 - y0);
  for (let y = y0, j = 0; y < y1; y++) for (let x = x0; x < x1; x++, j += 4) { const c = RGB[p.a[y * w + x]]; img.data.set(c, j); }
  ctx.putImageData(img, x0, y0);
}

// Art's cave walls as palette numbers
function caveWalls(cave) {
  if (!cave) return null;
  const { width: w, height: h } = cave.img;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(cave.img, 0, 0);
  const d = ctx.getImageData(0, 0, w, h).data;
  const index = new Map(RGB.slice(1).map((v, i) => [(v[0] << 16) | (v[1] << 8) | v[2], i + 1]));
  const a = new Uint8Array(w * h);
  for (let i = 0; i < a.length; i++) if (d[i * 4 + 3]) a[i] = index.get((d[i * 4] << 16) | (d[i * 4 + 1] << 8) | d[i * 4 + 2]) || 0;
  return { a, w, h, x: cave.x, y: cave.y };
}

// they show wherever the level is open: soil, floors and lit edges stay as carved
function stampCave(p, m, walls, x0, y0, x1, y1) {
  if (!walls) return;
  for (let y = Math.max(y0, walls.y); y < Math.min(y1, walls.y + walls.h); y++) {
    for (let x = Math.max(x0, walls.x); x < Math.min(x1, walls.x + walls.w); x++) {
      const v = walls.a[(y - walls.y) * walls.w + x - walls.x];
      if (v && m[y * p.w + x]) p.a[y * p.w + x] = v;
    }
  }
}

// tunnels: the soil one or two steps darker; floors lit, ceilings in shadow, walls by the light
function carve(p, m, x0, y0, x1, y1) {
  const w = p.w;
  const src = p.a.slice();
  const o = (x, y) => x >= 0 && y >= 0 && x < w && y < p.h && m[y * w + x];
  for (let y = y0; y < y1; y++) {
    for (let x = x0; x < x1; x++) {
      const s = src[y * w + x];
      if (!s) continue;
      if (o(x, y)) {
        const back = DARKER[s];
        p.a[y * w + x] = bayer(x, y) < 0.7 ? back : DARKER[back];
        continue;
      }
      if (o(x, y - 1)) {                                   // a floor: packed and lit
        p.a[y * w + x] = [I.topsoil, I.loam, I.moss].includes(s) ? I.sand : LIGHTER[s];
        if (!o(x, y + 1) && y + 1 < p.h) p.a[(y + 1) * w + x] = src[(y + 1) * w + x] === I.sand ? I.topsoil : LIGHTER[src[(y + 1) * w + x]];
      } else if (o(x, y + 1)) p.a[y * w + x] = DARKER[DARKER[s]];     // a ceiling: overhang shadow
      else if (o(x - 1, y)) p.a[y * w + x] = LIGHTER[s];              // faces the light
      else if (o(x + 1, y)) p.a[y * w + x] = DARKER[s];               // in shade
    }
  }
}

// a lamp every so often along the ceilings of the bigger spaces
function lampSpots(L, m, w) {
  const out = [];
  for (let r = 1; r < L.h - 3; r++) {
    for (let c = 1; c < L.w - 1; c++) {
      if (!(L.solid(c, r - 1) && !L.solid(c, r) && !L.solid(c, r + 1) && !L.solid(c, r + 2))) continue;
      if (L.climb(c, r) || L.climb(c - 1, r) || L.climb(c + 1, r) || L.cell(c, r) === '?') continue;
      if ((L.meta.secrets || []).some((s) => c >= s.area[0] - 1 && c <= s.area[2] + 1 && r >= s.area[1] - 1 && r <= s.area[3] + 1)) continue;
      const x = c * 8 + 4;
      let y = L.top + r * 8;
      while (y < L.top + r * 8 + 6 && !m[y * w + x]) y++;
      if (out.some((q) => Math.abs(q.x - x) < 96 && Math.abs(q.y - y) < 40)) continue;
      if (hash(c, r) < 0.35) continue;
      out.push({ x, y });
    }
  }
  return out;
}

function lamp(p, m, x, cy, w) {
  const ly = cy + 6;
  for (let yy = ly - 26; yy < ly + 30; yy++) {
    for (let xx = x - 34; xx < x + 35; xx++) {
      if (xx < 0 || yy < 0 || xx >= w || yy >= p.h || !m[yy * w + xx]) continue;
      const d = Math.hypot(xx - x, (yy - ly) * 1.2);
      if (d < 32 && bayer(xx, yy) < ((32 - d) / 32) * 0.85) p.shift(xx, yy, LIGHTER);
    }
  }
  for (let yy = cy; yy < ly - 2; yy++) p.set(x, yy, 'ink');
  p.rect(x - 1, ly - 2, x + 2, ly + 2, 'gold');
  p.set(x - 1, ly - 2, 'lamp'); p.set(x, ly - 1, 'lamp');
  p.rect(x - 2, ly + 2, x + 3, ly + 3, 'ink');
}

// ---------------------------------------------------------------- props on the cells
function props(p, L) {
  for (let r = 0; r < L.h; r++) {
    for (let c = 0; c < L.w; c++) {
      const ch = L.cell(c, r);
      const x = c * 8, y = L.top + r * 8;
      if (ch === 'H') ladder(p, x, y, !L.climb(c, r - 1));
      else if (ch === 'R') rope(p, x, y, c, r, L);
      else if (ch === '=') plank(p, x, y, L.cell(c - 1, r) !== '=', L.cell(c + 1, r) !== '=');
      else if (ch === 'b') bone(p, x, y, L.cell(c - 1, r) !== 'b', L.cell(c + 1, r) !== 'b');
      else if (ch === 'c') crystalBlock(p, x, y, c);
      else if (ch === 'M') mushroom(p, x, y);
    }
  }
  // roots dangling from the ceilings of layer 1, little crystals in layer 3
  const r = rng(5);
  for (let c = 1; c < L.w - 1; c++) {
    for (let row = 1; row < L.h; row++) {
      if (!(L.solid(c, row - 1) && !L.solid(c, row)) || L.climb(c, row)) continue;
      const v = r();
      const x = c * 8 + Math.floor(r() * 8), y0 = L.top + row * 8;
      if (row <= 16 && v < 0.12) {
        const n = 3 + Math.floor(r() * 6);
        let y = y0;
        while (y < y0 + 4 && p.get(x, y) !== I.loam && p.get(x, y) !== I.clay) y++;
        for (let k = 0; k < n; k++) p.set(x + (k % 4 === 3 ? 1 : 0), y + k, k === n - 1 ? 'clay' : 'loam');
      } else if (row >= 37 && v < 0.1) {
        for (let k = 0; k < 3; k++) p.set(x, y0 + 2 + k, k === 2 ? 'paper' : 'ice');
      }
    }
  }
}

function ladder(p, x, y, top) {
  for (let k = 0; k < 8; k++) {
    p.set(x + 1, y + k, 'topsoil'); p.set(x + 2, y + k, 'loam');
    p.set(x + 5, y + k, 'loam'); p.set(x + 6, y + k, 'clay');
  }
  for (const k of [1, 5]) { p.rect(x + 3, y + k, x + 5, y + k + 1, 'sand'); p.set(x + 3, y + k + 1, 'loam'); p.set(x + 4, y + k + 1, 'loam'); }
  if (top) { p.set(x + 1, y, 'sand'); p.set(x + 6, y, 'topsoil'); }
}

function rope(p, x, y, c, r, L) {
  for (let k = 0; k < 8; k++) {
    const yy = y + k;
    const dx = Math.round(Math.sin(yy / 5 + c) * 1.2);
    p.set(x + 3 + dx, yy, 'loam'); p.set(x + 4 + dx, yy, 'clay');
    if (hash(c, yy) < 0.07) { p.set(x + 2 + dx, yy, 'leaf'); p.set(x + 1 + dx, yy - 1, 'moss'); }
    if (hash(yy, c) < 0.05) { p.set(x + 5 + dx, yy, 'leaf'); p.set(x + 6 + dx, yy + 1, 'moss'); }
  }
  if (!L.climb(c, r + 1) && !L.solid(c, r + 1)) { p.set(x + 3, y + 8, 'loam'); p.set(x + 2, y + 9, 'clay'); p.set(x + 5, y + 8, 'clay'); }
}

function plank(p, x, y, l, r) {
  p.rect(x, y, x + 8, y + 1, 'sand');
  p.rect(x, y + 1, x + 8, y + 3, 'topsoil');
  p.rect(x, y + 3, x + 8, y + 4, 'loam');
  p.set(x + 2, y + 2, 'clay');
  if (l) { p.set(x, y, 'topsoil'); p.rect(x + 1, y + 4, x + 2, y + 7, 'clay'); }
  if (r) { p.set(x + 7, y, 'topsoil'); p.rect(x + 7, y + 1, x + 8, y + 4, 'loam'); p.rect(x + 6, y + 4, x + 7, y + 7, 'clay'); }
}

function bone(p, x, y, l, r) {
  p.rect(x, y + 1, x + 8, y + 3, 'paper');
  p.rect(x, y + 3, x + 8, y + 4, 'fog');
  if (l) { p.rect(x, y, x + 2, y + 5, 'paper'); p.set(x, y + 4, 'fog'); p.set(x + 1, y + 5, 'fog'); }
  if (r) { p.rect(x + 6, y, x + 8, y + 5, 'paper'); p.set(x + 7, y + 4, 'fog'); p.set(x + 6, y + 5, 'fog'); }
}

function crystalBlock(p, x, y, c) {
  for (let ly = 0; ly < 8; ly++) {
    for (let lx = 0; lx < 8; lx++) {
      const d = lx - ly * 0.5 + (c % 2) * 2;
      p.set(x + lx, y + ly, ly === 0 ? 'paper' : d < 2 ? 'ice' : d < 5 ? 'sky' : 'skydeep');
    }
  }
  p.set(x + 2, y + 2, 'paper');
}

function mushroom(p, x, y) {
  // stem
  p.rect(x + 3, y + 4, x + 6, y + 8, 'paper'); p.rect(x + 5, y + 4, x + 6, y + 8, 'fog');
  // cap, a little wider than the cell
  p.rect(x - 1, y + 1, x + 9, y + 4, 'berry');
  p.rect(x, y, x + 8, y + 1, 'brick');
  p.rect(x + 1, y + 1, x + 4, y + 2, 'nose');
  p.set(x + 1, y + 2, 'paper'); p.set(x + 5, y + 1, 'paper'); p.set(x + 7, y + 2, 'paper');
  p.rect(x - 1, y + 4, x + 9, y + 5, 'furdark');
}

// ---------------------------------------------------------------- his home and the things to find
function furniture(p, L) {
  const floor = L.top + L.meta.home.floor * 8, cx = 480;
  // desk with the diary notebook, right side
  const dx0 = cx + 40;
  p.rect(dx0, floor - 9, dx0 + 29, floor - 6, 'topsoil'); p.rect(dx0, floor - 9, dx0 + 29, floor - 8, 'sand');
  p.rect(dx0 + 1, floor - 6, dx0 + 4, floor, 'loam'); p.rect(dx0 + 25, floor - 6, dx0 + 28, floor, 'clay');
  p.rect(dx0 + 6, floor - 11, dx0 + 19, floor - 9, 'paper'); p.set(dx0 + 12, floor - 11, 'fog'); p.set(dx0 + 12, floor - 10, 'fog');
  p.set(dx0 + 20, floor - 15, 'paper'); p.set(dx0 + 19, floor - 14, 'paper'); p.set(dx0 + 18, floor - 13, 'ink');
  // bookshelf, left side (books are overlays: one per finished chapter)
  const sx0 = cx - 88;
  for (const py of [floor - 1, floor - 14]) { p.rect(sx0, py, sx0 + 23, py + 2, 'topsoil'); p.set(sx0, py, 'sand'); }
  p.rect(sx0, floor - 14, sx0 + 2, floor, 'loam'); p.rect(sx0 + 21, floor - 14, sx0 + 23, floor, 'clay');
  // bed: a sock-stuffed nest
  const bx0 = cx - 60;
  p.rect(bx0, floor - 6, bx0 + 31, floor, 'loam'); p.rect(bx0, floor - 6, bx0 + 31, floor - 4, 'topsoil');
  p.rect(bx0 + 1, floor - 9, bx0 + 10, floor - 4, 'paper'); p.set(bx0 + 1, floor - 9, 'lamp');
  p.rect(bx0 + 9, floor - 8, bx0 + 31, floor - 4, 'skydeep'); p.rect(bx0 + 9, floor - 8, bx0 + 31, floor - 6, 'sky');
  for (let i = 0; i < 3; i++) p.set(bx0 + 13 + i * 6, floor - 6, 'gold');
  // rug
  for (let x = cx - 20; x < cx + 30; x++) if (!(x >= 512 && x < 520)) p.set(x, floor, (Math.floor(x / 3) % 2) ? 'berry' : 'brick');
  // the trapdoor's lid, leaning open beside the hole
  p.rect(521, floor - 10, 523, floor, 'loam'); p.rect(523, floor - 9, 524, floor, 'clay'); p.set(521, floor - 10, 'sand');
  // dig faces: pick marks in the soil where his own tunnels begin
  for (const k of [1, 2, 3]) {
    const d = L.meta.digs[k];
    const x = d.c * 8, y = L.top + d.r * 8;
    for (let i = 0; i < 5; i++) p.set(x - 3 + (i % 2), y - 4 - i * 3, 'ink');
    p.set(x, y - 3, 'sand');
  }
}

// Art's scenery, taken from its world image where it lies in plain soil, plus the secrets' contents
function scenery(p, L, world) {
  if (world) {
    // the old drain pipe in layer 1 (Art's pixels; plain soil around it left out)
    const c = document.createElement('canvas');
    c.width = 140; c.height = 10;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(world, 16, 101, 140, 10, 0, 0, 140, 10);
    const d = ctx.getImageData(0, 0, 140, 10).data;
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 140; x++) {
        const k = (y * 140 + x) * 4;
        const hex = '#' + [d[k], d[k + 1], d[k + 2]].map((v) => v.toString(16).padStart(2, '0')).join('');
        const name = NAMES.find((n) => PAL[n] === hex);
        if (name && ['fog', 'stone', 'slate'].includes(name)) p.set(16 + x, 101 + y, name);
      }
    }
  }
}

// what the secrets hold, painted inside their rooms
function treasures(p, L) {
  const sec = Object.fromEntries((L.meta.secrets || []).map((s) => [s.id, s]));
  const floorOf = (s) => L.top + (s.area[3] + 1) * 8;
  // the worm stash: a heap of worms and a sign
  if (sec.worm_stash) {
    const f = floorOf(sec.worm_stash), x0 = sec.worm_stash.area[0] * 8 + 10;
    for (let i = 0; i < 9; i++) {
      const x = x0 + (i % 5) * 7 + (i > 4 ? 3 : 0), y = f - 3 - (i > 4 ? 3 : 0);
      [0, -1, -1, 0, 1, 1, 0].forEach((dy, k) => p.set(x + k, y + dy, 'nose'));
      p.set(x + 6, y, 'berry');
    }
    p.rect(x0 + 40, f - 14, x0 + 52, f - 8, 'sand'); p.rect(x0 + 45, f - 8, x0 + 47, f, 'loam');
    p.rect(x0 + 42, f - 12, x0 + 50, f - 11, 'berry');
  }
  // the rival's diary, open on the floor
  if (sec.diary) {
    const f = floorOf(sec.diary), x0 = sec.diary.area[0] * 8 + 14;
    p.rect(x0, f - 3, x0 + 12, f, 'paper'); p.rect(x0 + 6, f - 3, x0 + 7, f, 'fog');
    for (const k of [1, 2]) { p.rect(x0 + 1, f - 3 + k, x0 + 5, f - 2 + k, 'stone'); p.rect(x0 + 8, f - 3 + k, x0 + 11, f - 2 + k, 'stone'); }
    p.rect(x0 - 1, f - 1, x0 + 13, f, 'berry');
  }
  // the lost boot (Art's boot)
  if (sec.boot) {
    const f = floorOf(sec.boot), bx = sec.boot.area[0] * 8 + 16, by = f - 9;
    p.rect(bx, by, bx + 7, by + 9, 'clay'); p.rect(bx, by + 6, bx + 12, by + 9, 'clay');
    p.rect(bx, by, bx + 2, by + 9, 'loam'); p.rect(bx + 1, by + 8, bx + 12, by + 9, 'ink');
    p.set(bx + 2, by + 2, 'sand'); p.set(bx + 2, by + 4, 'sand');
  }
  // the fossil: its skull on the hidden shelf, smiling
  if (sec.skull) {
    const f = floorOf(sec.skull), fx = sec.skull.area[0] * 8 + 18;
    for (let y = f - 14; y < f; y++) for (let x = fx; x < fx + 18; x++) if (((x - fx - 9) / 9) ** 2 + ((y - f + 7) / 7) ** 2 < 1) p.set(x, y, 'paper');
    p.set(fx + 12, f - 10, 'ink'); p.set(fx + 13, f - 10, 'ink');
    p.rect(fx + 5, f - 4, fx + 15, f - 3, 'fog'); p.set(fx + 4, f - 5, 'fog'); p.set(fx + 15, f - 5, 'fog');
    p.rect(fx - 20, f - 2, fx, f - 1, 'paper');
  }
  // the half-buried chest at the bottom of the pool (Art's chest)
  if (sec.chest) {
    const f = floorOf(sec.chest), chx = sec.chest.area[0] * 8 + 14, chy = f - 7;
    p.rect(chx, chy, chx + 15, chy + 8, 'loam'); p.rect(chx, chy - 3, chx + 15, chy, 'topsoil');
    p.rect(chx, chy - 3, chx + 2, chy + 8, 'sand'); p.rect(chx + 6, chy - 1, chx + 9, chy + 2, 'gold');
    p.rect(chx - 1, chy + 7, chx + 16, chy + 8, 'ink');
  }
  // tiny spectacles on a little cushion, in the nook over the hall
  if (sec.specs) {
    const f = floorOf(sec.specs), x0 = sec.specs.area[0] * 8 + 22;
    p.rect(x0 - 4, f - 3, x0 + 18, f, 'berry'); p.rect(x0 - 3, f - 4, x0 + 17, f - 3, 'nose');
    for (const dx of [0, 8]) {
      p.rect(x0 + dx, f - 10, x0 + dx + 6, f - 4, 'gold');
      p.rect(x0 + dx + 1, f - 9, x0 + dx + 5, f - 5, 'ice'); p.set(x0 + dx + 1, f - 9, 'paper');
    }
    p.rect(x0 + 6, f - 9, x0 + 8, f - 8, 'gold');
    p.rect(x0 - 3, f - 9, x0, f - 8, 'gold'); p.rect(x0 + 14, f - 9, x0 + 17, f - 8, 'gold');
  }
  // crystals in the grotto
  if (sec.grotto) {
    const f = floorOf(sec.grotto), x0 = sec.grotto.area[0] * 8;
    for (const [dx, hh] of [[6, 10], [14, 7], [22, 13], [31, 8], [40, 11]]) crystal(p, x0 + dx, f - hh, hh);
  }
}

// the minimap: 1 px per 8 world px. Sky, the soil bands, open ground grey, his home sand, water blue.
export function paintMinimap(L, canvas, found = new Set()) {
  const w = L.w, h = Math.ceil((L.top + L.h * 8) / 8);
  canvas.width = w; canvas.height = h;
  const ctx = canvas.getContext('2d');
  const top = L.top / 8;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      let col;
      const r = Math.floor(y - top);
      if (r < 0) col = y < top - 1 ? PAL.skydeep : PAL.leaf;
      else {
        const ch = L.cell(x, r);
        const secret = (L.meta.secrets || []).find((s) => x >= s.area[0] && x <= s.area[2] && r >= s.area[1] && r <= s.area[3]);
        const hidden = secret && !found.has(secret.id);
        if (ch === '~') col = PAL.sky;
        else if (!L.solid(x, r) && !hidden) col = (r >= 3 && r <= 12 && x >= L.meta.home.c0 && x <= L.meta.home.c1) ? PAL.sand : (L.climb(x, r) ? PAL.gold : PAL.fog);
        else col = r <= 16 ? PAL.topsoil : r <= 36 ? PAL.loam : PAL.slate;
      }
      ctx.fillStyle = col;
      ctx.fillRect(x, y, 1, 1);
    }
  }
}
