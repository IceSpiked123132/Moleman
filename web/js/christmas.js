// The Christmas look. OFF unless web/christmas.json says {"on": true} (it switches itself off after "until").
// To look at it without switching it on for everyone: add ?xmas=1 to the address (?xmas=0 forces it off).
// Pure drawing in Art's palette: no model calls, no new files to load. Snow on roofs, fairy lights, wreaths,
// a decorated tree, and falling snow that holds still in "Less motion".
const WHITE = '#f4ecd6', SHADE = '#8fe0d4', DEEP = '#5c8fca';
const BULBS = ['#d9533b', '#f0b13b', '#74a84e', '#5c8fca', '#ea8f9b'];
const GLOW = ['#ffe48f', '#ffe48f', '#c2dc72', '#8fe0d4', '#ffe48f'];

export function xmasOn(cfg, search = location.search, now = new Date()) {
  const q = new URLSearchParams(search).get('xmas');
  if (q === '1') return true;
  if (q === '0') return false;
  if (!cfg || cfg.on !== true) return false;
  if (cfg.until && now > new Date(`${cfg.until}T23:59:59`)) return false;
  return true;
}

// a repeatable "random" so the snow lies the same on every visit
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

function copy(img) {
  const c = document.createElement('canvas');
  c.width = img.width; c.height = img.height;
  c.getContext('2d').drawImage(img, 0, 0);
  return c;
}
function topOf(d, w, h, x) {
  for (let y = 0; y < h; y++) if (d[(y * w + x) * 4 + 3] > 128) return y;
  return -1;
}

// snow on whatever stands highest in each column of a layer (roofs, signs, awnings, hills, trees)
export function snowify(img, { depth = 3, seed = 7 } = {}) {
  const c = copy(img), ctx = c.getContext('2d'), w = c.width, h = c.height;
  const d = ctx.getImageData(0, 0, w, h).data, r = rng(seed);
  const tops = Array.from({ length: w }, (_, x) => topOf(d, w, h, x));
  for (let x = 0; x < w; x++) {
    const y = tops[x];
    if (y < 0) continue;
    // deeper where the next columns are lower (a roof's shoulders hold the most)
    const slope = Math.max(0, Math.min(2, ((tops[x - 1] ?? y) - y > 0 ? 1 : 0) + ((tops[x + 1] ?? y) - y > 0 ? 1 : 0)));
    const n = Math.max(1, depth - 1 + (r() < 0.3 ? 1 : 0) - (slope ? 0 : 1));
    ctx.fillStyle = WHITE;
    ctx.fillRect(x, y, 1, n);
    ctx.fillStyle = SHADE;
    ctx.fillRect(x, y + n, 1, 1);
  }
  // drifts on the ground: the street's last rows
  if (img.height === 68) {
    for (let x = 0; x < w; x++) {
      if (d[(64 * w + x) * 4 + 3] < 128) continue;
      ctx.fillStyle = WHITE;
      ctx.fillRect(x, 64, 1, 1 + (Math.sin(x / 5) + Math.sin(x / 13) > 0.4 ? 1 : 0) + (r() < 0.2 ? 1 : 0));
      if (r() < 0.5) { ctx.fillStyle = SHADE; ctx.fillRect(x, 66, 1, 1); }
    }
  }
  return c;
}

// Everything added on top of the street (world px, the street is 960 wide, home view starts at homeX)
const AWNINGS = [[327, 384], [511, 573], [579, 639]];            // worm, bits-and-pieces and bones stalls
const ROOFS = [[3, 49], [49, 89], [203, 253], [643, 685]];       // bread, socks, town hall, tea
const WREATHS = [[37, 55], [76, 56], [229, 55], [671, 55]];      // front doors
const TREES = [[100, 31], [802, 27]];                            // the two trees: x centre, top of the leaves
const SHOP = [727, 789];                                         // Magpie & Sons' awning (only if the shop is there)
// a string of lights sagging in four swags from a to b, hung at y
const swag = (a, b, y, x) => Math.round(y + 2 * Math.sin(Math.PI * ((((x - a) / (b - a)) * 4) % 1)));
const AWNING_Y = 46, SHOP_Y = 32;

export class Xmas {
  constructor(scene, street, L, homeX, reduced) {
    this.scene = scene; this.L = L; this.homeX = homeX;
    const w = street.width, h = street.height;
    const d = copy(street).getContext('2d').getImageData(0, 0, w, h).data;
    const top = (x) => topOf(d, w, h, Math.max(0, Math.min(w - 1, x)));
    // bulbs: along the awnings (a sagging string) and just under the snow on the roofs
    const bulbs = [];
    for (const [a, b] of AWNINGS) for (let x = a + 2; x < b; x += 5) bulbs.push([x, swag(a, b, AWNING_Y, x)]);
    for (const [a, b] of ROOFS) for (let x = a; x <= b; x += 4) { const y = top(x); if (y >= 0) bulbs.push([x, y + 4]); }
    for (const [cx, ty] of TREES) for (let i = 0; i < 7; i++) bulbs.push([cx - 7 + i * 2 + (i % 2), ty + 6 + ((i * 5) % 11)]);
    this.bulbs = bulbs;

    const shopBulbs = [];
    for (let x = SHOP[0] + 2; x < SHOP[1]; x += 5) shopBulbs.push([x, swag(...SHOP, SHOP_Y, x)]);

    const paint = (list, strings, phase) => {
      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      // wires first
      g.fillStyle = '#3b3552';
      for (const [a, b, y] of strings) for (let x = a; x <= b; x++) g.fillRect(x, swag(a, b, y, x) - 1, 1, 1);
      list.forEach(([x, y], i) => {
        const on = (i + phase) % 2 === 0;
        const k = i % BULBS.length;
        if (on) {
          g.globalAlpha = 0.35; g.fillStyle = GLOW[k]; g.fillRect(x - 1, y - 1, 3, 3);   // a soft halo
          g.globalAlpha = 1; g.fillStyle = BULBS[k]; g.fillRect(x, y, 1, 1);
          g.fillStyle = '#fff8e0'; g.globalAlpha = 0.9; g.fillRect(x, y, 1, 1); g.globalAlpha = 1;
          g.fillStyle = BULBS[k]; g.fillRect(x, y + 1, 1, 1);
        } else { g.fillStyle = '#5e3a2e'; g.fillRect(x, y, 1, 1); }
      });
      return c;
    };
    // static dressing: icicles, wreaths, baubles and stars
    const st = document.createElement('canvas');
    st.width = w; st.height = h;
    const g = st.getContext('2d');
    const r = rng(3);
    for (const [a, b] of AWNINGS) for (let x = a + 1; x < b; x += 3) {
      g.fillStyle = WHITE; g.fillRect(x, 46, 1, 1 + (r() < 0.5 ? 1 : 0));
      g.fillStyle = SHADE; g.fillRect(x, 48, 1, 1);
    }
    for (const [x, y] of WREATHS) {
      g.fillStyle = '#3e6a3e'; g.fillRect(x - 2, y - 2, 5, 5);
      g.fillStyle = '#74a84e'; g.fillRect(x - 2, y - 2, 5, 1); g.fillRect(x - 2, y + 2, 5, 1);
      g.clearRect(x - 1, y - 1, 3, 3);
      g.fillStyle = '#d9533b'; g.fillRect(x - 1, y + 2, 3, 1); g.fillRect(x - 2, y + 3, 1, 1); g.fillRect(x + 2, y + 3, 1, 1);
      g.fillStyle = '#ffe48f'; g.fillRect(x - 2, y - 1, 1, 1);
    }
    for (const [cx, ty] of TREES) {
      // the star, and baubles across the leaves
      g.fillStyle = '#ffe48f'; g.fillRect(cx - 1, ty - 3, 3, 1); g.fillRect(cx, ty - 4, 1, 3); g.fillRect(cx, ty - 2, 1, 3);
      g.fillStyle = '#f0b13b'; g.fillRect(cx, ty - 3, 1, 1);
      for (let i = 0; i < 6; i++) {
        g.fillStyle = BULBS[(i * 2) % BULBS.length];
        g.fillRect(cx - 6 + ((i * 7) % 13), ty + 4 + ((i * 5) % 12), 2, 2);
      }
    }
    // little gifts by the tea house and under each tree
    const gift = (x, y, c1, c2) => { g.fillStyle = c1; g.fillRect(x, y, 5, 4); g.fillStyle = c2; g.fillRect(x + 2, y, 1, 4); g.fillRect(x, y + 1, 5, 1); };
    gift(107, 62, '#a8384a', '#ffe48f'); gift(790, 62, '#2f4f86', '#f4ecd6'); gift(808, 62, '#3e6a3e', '#ea8f9b');

    const key = (n) => `xmas-${n}`;
    const awnings = AWNINGS.map(([a, b]) => [a, b, AWNING_Y]);
    const textures = (name, list, strings) => [0, 1].map((i) => scene.textures.addCanvas(key(`${name}-${i}`), paint(list, strings, i)).key);
    this.texs = textures('lights', bulbs, awnings);
    this.shopTexs = textures('shoplights', shopBulbs, [[...SHOP, SHOP_Y]]);
    scene.textures.addCanvas(key('dress'), st);
    this.dress = scene.add.image(-homeX, 0, key('dress')).setOrigin(0).setDepth(0.3);
    // once on the wall and once over the night, as the street's own lamps do, so they shine through it
    const hung = (tex) => [0.95, 20.2].map((z) => scene.add.image(-homeX, 0, tex).setOrigin(0).setDepth(z));
    this.lights = hung(this.texs[0]);
    this.shopLights = hung(this.shopTexs[0]);
    this.t = 0; this.phase = 0; this.reduced = reduced;

    // falling snow: flakes in two depths, only in the sky above the street
    this.flakes = [];
    const rf = rng(11);
    for (let i = 0; i < 90; i++) {
      const near = i % 3 === 0;
      this.flakes.push({ x: rf() * 400, y: rf() * 70, v: near ? 14 + rf() * 6 : 6 + rf() * 4, par: near ? 1 : 0.6, sz: near ? 2 : 1,
        sw: rf() * 6.28, spd: 0.6 + rf(), obj: scene.add.rectangle(0, 0, near ? 2 : 1, near ? 2 : 1, 0xf4ecd6).setOrigin(0).setDepth(9).setAlpha(near ? 0.95 : 0.7) });
    }
  }

  setReduced(v) { this.reduced = v; }

  // night: how dark it is (0..1), from the street's own lamps
  update(dt, night = 0) {
    const cam = this.scene.cameras.main, wv = cam.worldView, ground = this.L.top;
    // the lights blink in turn; in Less motion they stay lit, steady
    if (!this.reduced) this.t += dt;
    const p = this.reduced ? 0 : Math.floor(this.t / 0.7) % 2;
    if (p !== this.phase) {
      this.phase = p;
      for (const l of this.lights) l.setTexture(this.texs[p]);
      for (const l of this.shopLights) l.setTexture(this.shopTexs[p]);
    }
    this.lights[1].setAlpha(night * 0.8);
    this.shopLights.forEach((l, i) => l.setVisible(!!this.scene.shop).setAlpha(i ? night * 0.8 : 1));
    const indoors = !!this.scene.indoor?.id;
    const top = Math.min(wv.y, 0) - 4;
    const span = ground - 4 - top;
    for (const f of this.flakes) {
      if (!this.reduced) { f.y += f.v * dt; f.sw += dt * f.spd; }
      if (f.y > span) f.y -= span;
      const sx = (((f.x - wv.x * f.par) % wv.width) + wv.width) % wv.width;
      const sway = this.reduced ? 0 : Math.sin(f.sw) * 2;
      const wy = top + f.y;
      f.obj.setPosition(Math.round(wv.x + sx + sway), Math.round(wy));
      f.obj.setVisible(!indoors && wy > wv.y - 2 && wy < wv.bottom);
    }
  }
}
