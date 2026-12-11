// The burrow and the market, drawn with Phaser and scaled by whole numbers. With Art's big world
// (design/world) it is the town over a deep underground; without it, the wide town or the home screen.
// It only animates what a ledger line says happened; it never decides anything.
/* global Phaser */
import { buildGraph, nearest, steer, plan, follow as followPlan, pointOf, nearestWay } from './walk.js';

const SPR = '../design/sprites/';
const BOARD = '../design/style-board/';
const GOODS = ['worm', 'root', 'pebble', 'crystal', 'fossil', 'trinket', 'jewel'];
// All positions are the centre of Mortimer's body (he is about 27 x 19 px). Feet are 10 px lower.
const FLOOR = 117;          // chamber floor (Art's scene-bg.json)
const GROUND = 67;          // the market street
const HOME = { x: 166, y: FLOOR - 10 };
const SURFACE = [HOME, { x: 151, y: FLOOR - 10 }, { x: 151, y: GROUND - 10 }];
const TUNNEL_W = 21;        // wide enough for him, so he never clips through soil

// Tunnels he digs, one per layer, as centre lines. Only the dug part is drawn and walked; it grows
// with every dig on that layer (the engine keeps layers, not tunnel shapes: see web/README.md).
// Each starts inside the chamber, so the opening is cut through the chamber wall; the chamber is
// painted again on top (chamberLayer), so only the part outside the burrow shows.
export const TUNNELS = {
  1: [{ x: 114, y: FLOOR - 10 }, { x: 102, y: 102 }, { x: 88, y: 94 }, { x: 10, y: 88 }],
  2: [{ x: 226, y: FLOOR - 10 }, { x: 238, y: 106 }, { x: 254, y: 120 }, { x: 312, y: 124 }],
  3: [{ x: 140, y: FLOOR - 10 }, { x: 140, y: 126 }, { x: 140, y: 164 }, { x: 10, y: 164 }],
};
const TUNNEL_START = { 1: 53, 2: 52, 3: 89 };   // px dug before the first visible dig (from inside the chamber)
const PER_DIG = 3;

function length(pts) { let l = 0; for (let i = 1; i < pts.length; i++) l += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y); return l; }

// the dug part of a tunnel: its points up to length L
export function cut(pts, L) {
  const out = [pts[0]];
  let left = L;
  for (let i = 1; i < pts.length; i++) {
    const d = Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    if (left >= d) { out.push(pts[i]); left -= d; continue; }
    const f = left / d;
    out.push({ x: Math.round(pts[i - 1].x + (pts[i].x - pts[i - 1].x) * f), y: Math.round(pts[i - 1].y + (pts[i].y - pts[i - 1].y) * f) });
    break;
  }
  return out;
}

const FACING = { desk: 1, shelf: -1, pip: -1, bram: 1, vole: 1, dig1: -1, dig2: 1, dig3: -1 };
const TRADER_AT = { pip: { x: 24, flip: false }, bram: { x: 210, flip: true }, vole: { x: 280, flip: true } };
const STALL = { pip: 52, bram: 183, vole: 253 };   // where he stands: beside the trader, clear of the rent board
// The town (design/town) is three screens wide; Mortimer's home is the middle one. We keep his
// coordinates as they are and draw the town 320 px to the left, so the town runs x -320..640.
const TOWN = '../design/town/';
const WORLD = '../design/world/';
const JOIN = 2, ON_EDGE = 2;       // Art's nav shares node ids; allow a pixel or two of rounding
let HOME_X = 320;
const WALK_LEVELS = { surface: { x0: 6 - 320, x1: 954 - 320 } };
const WALK_PX_S = 70;

class Cancelled extends Error {}

export class WorldScene extends Phaser.Scene {
  constructor() {
    super('world');
    this.gen = 0;
    this.pending = new Set();
    this.place = 'home';
    this.speed = 1;
    this.reduced = false;
    this.onPop = () => {};
    this.dug = { 1: 0, 2: 0, 3: 0 };
    this.walk = false;  // true once your rabbit is in the world (always, after create)
    this.lookAt = null; // where the minimap sent the camera, for a while
  }

  preload() {
    this.load.image('bg', `${BOARD}scene-bg-320x180.png`);
    this.load.image('town', `${TOWN}town-960x180.png`);
    this.load.json('town_meta', `${TOWN}town.json`);
    // Art's big world (design/world): the town plus a deep underground, with a walking graph
    this.load.image('world', `${WORLD}world-960x540.png`);
    this.load.json('world_meta', `${WORLD}world.json`);
    this.load.atlas('visitor', `${SPR}visitor.png`, `${SPR}visitor.json`);
    this.load.json('visitor_meta', `${SPR}visitor.json`);
    this.load.json('bg_meta', `${BOARD}scene-bg.json`);
    for (let i = 1; i <= 3; i++) this.load.image(`gallery-${i}`, `${BOARD}gallery-${i}.png`);
    for (let i = 1; i <= 5; i++) this.load.image(`book-${i}`, `${BOARD}book-${i}.png`);
    for (const a of ['mortimer', 'feelings', 'traders', 'goods', 'tiles']) {
      this.load.atlas(a, `${SPR}${a}.png`, `${SPR}${a}.json`);
      this.load.json(`${a}_meta`, `${SPR}${a}.json`);
    }
  }

  create() {
    // three maps, best first: Art's big world (deep underground), the wide town, the home screen
    const town = this.cache.json.get('town_meta');
    const world = this.cache.json.get('world_meta');
    this.mode = world?.nav && town && this.textures.exists('world') ? 'world' : town && this.textures.exists('town') ? 'town' : 'home';
    // a screen taller than the map shows more sky above and more bedrock below it
    const mapH = this.mode === 'world' ? world.size?.h ?? 540 : 180;
    if (this.mode !== 'world') this.dug = { 1: TUNNEL_START[1], 2: TUNNEL_START[2], 3: TUNNEL_START[3] };
    this.add.rectangle(-2000, -400, 4000, 400, 0x2f4f86).setOrigin(0);
    this.add.rectangle(-2000, mapH, 4000, 400, 0x2a2338).setOrigin(0);
    if (this.mode === 'world') {
      HOME_X = town.home_x ?? 320;
      this.add.image(-HOME_X, 0, 'world').setOrigin(0);
      const W = world.size?.w ?? 960;
      this.worldBounds = { x: -HOME_X, w: W, h: mapH };
      this.townPlaces = (town.places || []).map((p) => ({ ...p, x: p.x - HOME_X }));
      this.underground = (world.scenery || []).filter((p) => p.caption).map((p) => ({ ...p, x: p.x - HOME_X }));
      this.blocked = (town.blocked || []).map((b) => ({ x0: b.x0 - HOME_X, x1: b.x1 - HOME_X }));
      WALK_LEVELS.surface.x0 = (town.walk?.surface?.x0 ?? 6) - HOME_X;
      WALK_LEVELS.surface.x1 = (town.walk?.surface?.x1 ?? W - 6) - HOME_X;
      this.setupWorld(world);
    } else if (this.mode === 'town') {
      HOME_X = town.home_x ?? 320;
      this.add.image(-HOME_X, 0, 'town').setOrigin(0);
      const W = town.size?.w ?? 960;
      this.worldBounds = { x: -HOME_X, w: W, h: 180 };
      this.townPlaces = (town.places || []).map((p) => ({ ...p, x: p.x - HOME_X }));
      this.underground = (town.underground || []).filter((p) => p.caption).map((p) => ({ ...p, x: p.x - HOME_X }));
      this.blocked = (town.blocked || []).map((b) => ({ x0: b.x0 - HOME_X, x1: b.x1 - HOME_X }));
      WALK_LEVELS.surface.x0 = (town.walk?.surface?.x0 ?? 6) - HOME_X;
      WALK_LEVELS.surface.x1 = (town.walk?.surface?.x1 ?? W - 6) - HOME_X;
    } else {
      this.add.image(0, 0, 'bg').setOrigin(0);
      this.worldBounds = { x: 0, w: 320, h: 180 };
      WALK_LEVELS.surface.x0 = 6; WALK_LEVELS.surface.x1 = 314;
      this.townPlaces = []; this.blocked = [];
    }
    // tunnels he has dug, under everything that moves; redrawn as they grow
    this.tunnelG = this.add.graphics();
    this.drawTunnels();
    if (this.mode !== 'world') this.chamberLayer();
    // his work lives in the world: a drawing on the wall per finished drawing, a book per chapter
    const ov = this.cache.json.get('bg_meta').overlays;
    const spot = (list, i, key) => (this.wm ? { x: list[i - 1].x - HOME_X, y: list[i - 1].y } : ov[key]);
    this.gallery = [1, 2, 3].map((i) => { const p = spot(this.wm?.gallery, i, `gallery-${i}`); return this.add.image(p.x, p.y, `gallery-${i}`).setOrigin(0).setVisible(false); });
    this.books = [1, 2, 3, 4, 5].map((i) => { const p = spot(this.wm?.books, i, `book-${i}`); return this.add.image(p.x, p.y, `book-${i}`).setOrigin(0).setVisible(false); });
    for (const a of ['mortimer', 'feelings', 'traders', 'visitor']) {
      const anims = this.cache.json.get(`${a}_meta`)?.animations || {};
      for (const [key, d] of Object.entries(anims)) {
        this.anims.create({ key, frames: d.frames.map((f) => ({ key: a, frame: f })), frameRate: d.frameRate, repeat: d.repeat });
      }
    }
    this.crack = this.add.image(0, 0, 'tiles', 'crack').setOrigin(0.5).setAlpha(0);

    this.traders = {};
    for (const [id, p] of Object.entries(TRADER_AT)) {
      this.traders[id] = this.add.sprite(p.x, 67, 'traders', `${id}_idle_0`).setOrigin(0.5, 1).setFlipX(p.flip).play(`${id}_idle`);
    }
    const start = this.wm ? this.centreOf('home') : HOME;
    this.mole = this.add.sprite(start.x, start.y, 'mortimer', 'idle_0').setOrigin(0.52, 0.7).setDepth(10).play('idle');
    this.makeVisitor();
    // your rabbit is always there, on the street by the burrow mouth, and the camera is on it
    this.walk = true;
    this.visitor.setVisible(true);
    this.vState.pos = nearest(this.graph, { x: 120, y: GROUND - 1 });
    this.placeVisitor();
    this.night = this.add.rectangle(0, 0, 320, 180, 0x1b1423, 1).setOrigin(0).setScrollFactor(0).setAlpha(0).setDepth(20);
    this.setView(this.scale.width, this.scale.height);
    if (this.readyCb) this.readyCb();
  }

  // ---------- control ----------
  setSpeed(s) {
    this.speed = s;
    this.time.timeScale = s;
    this.tweens.timeScale = s;
    this.anims.globalTimeScale = s;
  }

  cancel() {
    this.gen += 1;
    this.tweens.killAll();
    this.time.removeAllEvents();
    for (const r of this.pending) r();
    this.pending.clear();
  }

  later(ms) {
    return new Promise((res) => {
      this.pending.add(res);
      this.time.delayedCall(ms, () => { this.pending.delete(res); res(); });
    });
  }

  tween(cfg) {
    return new Promise((res) => {
      this.pending.add(res);
      this.tweens.add({ ...cfg, onComplete: () => { this.pending.delete(res); res(); } });
    });
  }

  async step(p, gen) {
    await p;
    if (gen !== this.gen) throw new Cancelled();
  }

  // ---------- Art's big world: places are spots on its walking graph (feet level) ----------
  setupWorld(world) {
    const at = (p) => ({ x: p[0] - HOME_X, y: p[1] });
    const sp = world.home?.spots || {};
    const N = Object.fromEntries(world.nav.nodes.map((n) => [n.id, { x: n.x - HOME_X, y: n.y }]));
    this.wm = {
      lines: world.nav.edges.filter((e) => N[e.a] && N[e.b]).map((e) => [N[e.a], N[e.b]]),
      streetY: N[0]?.y ?? GROUND,
      spots: { home: at(sp.rest || sp.door), desk: at(sp.desk), shelf: at(sp.shelf), bed: at(sp.bed || sp.rest) },
      faces: Object.fromEntries(Object.entries(world.dig_faces || {}).map(([k, f]) => [k, { x: f.x - HOME_X, y: f.y }])),
      gallery: world.home?.gallery || [],
      books: world.home?.books || [],
    };
    // the colours of Art's tunnels, so his own new digging looks the same
    const img = this.textures.get('world').getSourceImage();
    const c = document.createElement('canvas');
    c.width = 1; c.height = 1;
    const ctx = c.getContext('2d', { willReadFrequently: true });
    const pick = (x, y) => { ctx.clearRect(0, 0, 1, 1); ctx.drawImage(img, x + HOME_X, y, 1, 1, 0, 0, 1, 1); const d = ctx.getImageData(0, 0, 1, 1).data; return (d[0] << 16) | (d[1] << 8) | d[2]; };
    this.wm.colours = Object.fromEntries(Object.entries(this.wm.faces).map(([k, f]) => [k, pick(f.x + 6, f.y - 12)]));
  }

  // where each place is (feet), in the big world
  feetOf(place) {
    const W = this.wm;
    if (W.spots[place]) return W.spots[place];
    if (STALL[place]) return { x: STALL[place], y: W.streetY };
    const m = /^dig(\d)$/.exec(place);
    if (m && W.faces[m[1]]) { const f = W.faces[m[1]]; return { x: f.x - this.dug[m[1]] + 5, y: f.y }; }
    return W.spots.home;
  }

  centreOf(place) { const f = this.feetOf(place); return { x: f.x, y: f.y - 10 }; }

  // his way there along Art's tunnels (centre points)
  worldRoute(place) {
    const g = this.graph;
    const from = nearest(g, { x: this.mole.x, y: this.mole.y + 10 });
    const to = nearest(g, this.feetOf(place));
    const path = plan(g, from, to) || [];
    const pts = [...path.map((n) => g.nodes[n]), pointOf(g, to)];
    return pts.map((p) => ({ x: Math.round(p.x), y: Math.round(p.y) - 10 }));
  }

  // the burrow chamber from the background, alone, laid over the tunnels: a tunnel's rim stops at
  // the chamber wall and its clay runs straight in, so every tunnel opens into the burrow
  chamberLayer() {
    if (!this.textures.exists('chamber')) {
      const img = this.textures.get('bg').getSourceImage();
      const c = document.createElement('canvas');
      c.width = 320; c.height = 180;
      const ctx = c.getContext('2d', { willReadFrequently: true });
      ctx.drawImage(img, 0, 0);
      const px = ctx.getImageData(0, 0, 320, 180);
      const d = px.data;
      // per row, the chamber runs between its first and last wall-coloured pixel (Art's scene-bg)
      const wall = (i) => (d[i] === 94 && d[i + 1] === 58 && d[i + 2] === 46) || (d[i] === 67 && d[i + 1] === 51 && d[i + 2] === 63);
      const keep = new Uint8Array(320 * 180);
      let span = null;
      for (let y = 86; y <= 121; y++) {
        let x0 = -1, x1 = -1;
        for (let x = 95; x < 250; x++) if (wall((y * 320 + x) * 4)) { if (x0 < 0) x0 = x; x1 = x; }
        if (x0 >= 0) span = [x0, x1];   // the floor line row has no wall colour: keep the row above's span
        if (!span) continue;
        for (let x = span[0]; x <= span[1]; x++) keep[y * 320 + x] = 1;
      }
      // the way down to layer 3 goes through the floor
      const t3 = TUNNELS[3][0].x;
      for (let y = FLOOR - 4; y <= 121; y++) for (let x = t3 - 9; x <= t3 + 9; x++) keep[y * 320 + x] = 0;
      for (let k = 0; k < keep.length; k++) if (!keep[k]) d[k * 4 + 3] = 0;
      ctx.putImageData(px, 0, 0);
      this.textures.addCanvas('chamber', c);
    }
    this.add.image(0, 0, 'chamber').setOrigin(0);
  }

  // the view can be wider and taller than 320 x 180: centre the scene, sky above, bedrock below
  setView(w, h) {
    const b = this.worldBounds;
    const top = Math.max(0, Math.floor((h - b.h) / 2));
    const cam = this.cameras.main;
    cam.setBounds(b.x, -top, b.w, Math.max(b.h, h));
    if (!this.wm || h >= b.h) cam.scrollY = -top;
    this.night?.setSize(w, h);
  }
  camY() { return this.cameras.main.scrollY; }

  drawTunnels() {
    const g = this.tunnelG;
    g.clear();
    if (this.wm) {
      // his own digging: each dig pushes the tunnel past Art's dig face a pixel further west
      for (const [k, f] of Object.entries(this.wm.faces)) {
        const L = this.dug[k];
        if (L < 1) continue;
        const y = f.y - 13;
        g.lineStyle(28, 0x43333f, 1).lineBetween(f.x, y, f.x - L, y).fillStyle(0x43333f, 1).fillCircle(f.x - L, y, 14);
        g.lineStyle(25, this.wm.colours[k], 1).lineBetween(f.x + 2, y, f.x - L, y).fillStyle(this.wm.colours[k], 1).fillCircle(f.x - L, y, 12.5);
      }
      return;
    }
    const shaft = [{ x: 151, y: 92 }, { x: 151, y: GROUND - 4 }];
    const all = [shaft, ...[1, 2, 3].map((k) => cut(TUNNELS[k], this.dug[k]))];
    // a dark rim, then clay like the chamber walls; no cap where a tunnel meets the chamber
    for (const [w, c] of [[TUNNEL_W + 2, 0x43333f], [TUNNEL_W - 2, 0x5e3a2e]]) {
      g.lineStyle(w, c, 1).fillStyle(c, 1);
      for (const pts of all) {
        for (let i = 1; i < pts.length; i++) g.lineBetween(pts[i - 1].x, pts[i - 1].y, pts[i].x, pts[i].y);
        for (const p of pts.slice(1)) g.fillCircle(p.x, p.y, w / 2);
      }
    }
    // the floor of each tunnel catches a little light, so it reads as a passage
    g.lineStyle(1, 0x8c5234, 1);
    for (const pts of all.slice(1)) for (let i = 1; i < pts.length; i++) {
      if (Math.abs(pts[i].x - pts[i - 1].x) > Math.abs(pts[i].y - pts[i - 1].y)) g.lineBetween(pts[i - 1].x, pts[i - 1].y + TUNNEL_W / 2 - 1, pts[i].x, pts[i].y + TUNNEL_W / 2 - 1);
    }
  }

  // digs per layer so far: each one lengthens that tunnel a little
  setDigs(counts) {
    let changed = false;
    for (const k of [1, 2, 3]) {
      const face = this.wm?.faces[k];
      const L = face ? Math.min(Math.max(0, face.x - this.worldBounds.x - 16), (counts[k] || 0)) : Math.min(length(TUNNELS[k]), TUNNEL_START[k] + (counts[k] || 0) * PER_DIG);
      if (L !== this.dug[k]) { this.dug[k] = L; changed = true; }
    }
    if (changed) { this.drawTunnels(); this.buildPaths(); }
  }

  route(place) {
    if (place === 'home') return [HOME];
    if (place === 'desk') return [HOME, { x: 200, y: HOME.y }];
    if (place === 'shelf') return [HOME, { x: 134, y: HOME.y }];
    if (STALL[place]) return [...SURFACE, { x: STALL[place], y: GROUND - 10 }];
    const m = /^dig(\d)$/.exec(place);
    if (m) {
      const pts = cut(TUNNELS[m[1]], this.dug[m[1]]);
      const end = pts[pts.length - 1];
      const prev = pts[pts.length - 2] || pts[0];
      const d = Math.hypot(end.x - prev.x, end.y - prev.y) || 1;
      // stop a body length short of the face, so his nose is at the soil
      const stop = { x: Math.round(end.x - ((end.x - prev.x) / d) * 6), y: Math.round(end.y - ((end.y - prev.y) / d) * 6) };
      return [HOME, ...pts.slice(0, -1), stop];
    }
    return [HOME];
  }

  // the wall has room for three drawings and the shelf for five books; a new one always shows:
  // it takes the next frame round, with a little hop and a note, so the wall never goes quiet
  setProgress(drawings, chapters, announce = false) {
    this.gallery.forEach((g, i) => g.setVisible(i < drawings));
    this.books.forEach((b, i) => b.setVisible(i < chapters));
    const was = this.made || { drawings, chapters };
    this.made = { drawings, chapters };
    if (!announce) return;
    const hop = (img, text) => {
      img.baseY ??= img.y;
      const y = img.baseY;
      img.setY(y);
      this.tweens.add({ targets: img, y: y - 3, duration: 160, yoyo: true, repeat: 2, onComplete: () => img.setY(y) });
      this.onPop(img.x + img.width / 2, y - 4, text, 'gold');
    };
    if (drawings > was.drawings) hop(this.gallery[(drawings - 1) % this.gallery.length], 'New drawing!');
    if (chapters > was.chapters) hop(this.books[(chapters - 1) % this.books.length], 'New chapter!');
  }

  molePos() { return { x: this.mole.x, y: this.mole.y - 12 }; }

  // ---------- state without animation (scrubbing, first frame) ----------
  setHour(hour, animate = true) {
    let a = 0;
    if (hour >= 21 || hour <= 4) a = 0.45;
    else if (hour >= 19 || hour <= 5) a = 0.25;
    if (animate && !this.reduced) this.tweens.add({ targets: this.night, alpha: a, duration: 800 });
    else this.night.setAlpha(a);
  }

  snapTo(t) {
    this.cancel();
    const place = placeFor(t);
    const end = this.wm ? this.centreOf(place) : this.route(place).slice(-1)[0];
    this.place = place;
    this.mole.setPosition(end.x, end.y).setRotation(0);
    this.mole.setFlipX((FACING[place] || 1) < 0);
    this.crack.setAlpha(0);
    for (const tr of Object.values(this.traders)) tr.play(`${tr.frame.name.split('_')[0]}_idle`, true);
    this.setHour(t.tick % 24, false);
    this.rest(t, place);
  }

  // what he does while nothing happens: keep working, sleep, or wear his feeling
  rest(t, place) {
    const a = t.action?.action;
    const loop = { write: 'write', draw: 'draw', build_page: 'build', rest: 'sleep' }[a];
    if (t.accepted && loop) return this.mole.play(loop, true);
    const face = t.face || 'idle';
    if (face !== 'idle' && !['dig1', 'dig2', 'dig3'].includes(place)) {
      this.mole.setFlipX(false);
      return this.mole.play(face, true);
    }
    this.mole.play('idle', true);
  }

  // ---------- one tick ----------
  async playTick(t) {
    const gen = this.gen;
    const S = (p) => this.step(p, gen);
    try {
      this.setHour(t.tick % 24);
      const act = t.action || {};
      const a = act.action;
      const ev = t.event || '';
      if (!t.accepted) {
        await S(this.goTo(placeFor(t), false));
        this.pop('refused', 'bad');
        if (ev === 'haggle_refused' && this.traders[act.trader]) await S(this.traderSays(act.trader, 'NO.'));
        this.mole.play('sulk');
        await S(this.later(1400));
      } else if (a === 'dig') {
        const place = `dig${[1, 2, 3].includes(act.layer) ? act.layer : 1}`;
        await S(this.goTo(place, false));
        this.mole.play('dig');
        this.dust();
        await S(this.later(1300));
        if (ev === 'cave_in') {
          if (!this.reduced) this.cameras.main.shake(300, 0.01);
          this.crack.setPosition(this.mole.x + (this.mole.flipX ? -12 : 12), this.mole.y - 4).setAlpha(1);
          this.pop('cave-in!', 'bad');
          this.mole.play('sulk');
          await S(this.later(1400));
          this.crack.setAlpha(0);
        } else {
          const found = goodsIn(t.result);
          if (found.length) {
            await S(this.showGoods(found));
            if (ev === 'found_rare') { this.mole.play('celebrate'); await S(this.later(700)); }
          } else {
            this.pop('nothing', 'muted');
            this.mole.play('sulk');
            await S(this.later(900));
          }
          await S(this.goTo('home', found.length > 0));
        }
      } else if (a === 'sell' || a === 'buy') {
        await S(this.goTo(act.trader, a === 'sell'));
        const tr = this.traders[act.trader];
        if (tr) tr.play(`${act.trader}_talk`);
        this.mole.play('idle');
        await S(this.showGoods([{ good: act.good, qty: act.qty }], a === 'sell' ? 'give' : 'take'));
        const dc = t.deltas?.coins ?? 0;
        if (dc) this.pop(`${dc > 0 ? '+' : ''}${dc}c`, dc > 0 ? 'gold' : 'bad');
        if (tr) tr.play(`${act.trader}_idle`);
        const joy = t.deltas?.joy ?? 0;
        if (ev === 'sold_at_loss' || joy < 0) { this.mole.play('sulk'); await S(this.later(1200)); }
        else if (joy > 0) { this.mole.play('celebrate'); await S(this.later(700)); }
        else await S(this.later(500));
      } else if (a === 'craft') {
        await S(this.goTo('desk', false));
        this.mole.play('build');
        await S(this.later(1300));
        await S(this.showGoods([{ good: act.recipe, qty: 1 }]));
      } else if (a === 'eat') {
        await S(this.goTo('home', false));
        const root = act.good === 'root' || /root/.test(t.result || '');
        this.mole.setFlipX(false);
        this.mole.play(root ? 'eat_root' : 'eat');
        await S(this.later(1000));
        this.pop(`+${Math.max(0, t.deltas?.fullness ?? 0)} full`, 'pink');
        await S(this.later(500));
      } else if (a === 'rest') {
        await S(this.goTo('home', false));
        this.mole.play('sleep');
        await S(this.later(1200));
        this.pop(`+${Math.max(0, t.deltas?.energy ?? 0)} energy`, 'gold');
        await S(this.later(800));
      } else if (a === 'write' || a === 'draw' || a === 'build_page') {
        await S(this.goTo('desk', false));
        this.mole.play(a === 'build_page' ? 'build' : a);
        await S(this.later(1600));
        if (ev === 'project_milestone') {
          this.mole.play('celebrate');
          this.pop('milestone!', 'gold');
          await S(this.later(900));
        }
      } else if (a === 'read') {
        await S(this.goTo('shelf', false));
        this.mole.play('idle');
        this.pop('reading', 'muted');
        await S(this.later(1500));
      } else {
        await S(this.later(800));
      }
      this.rest(t, this.place);
    } catch (e) {
      if (!(e instanceof Cancelled)) throw e;
    }
  }

  // ---------- the visitor: a tourist only you can see. It never touches the run. ----------
  makeVisitor() {
    // Art's rabbit tourist (design/sprites/visitor.png)
    this.visitor = this.add.sprite(100, GROUND, 'visitor', 'visitor_idle_0').setOrigin(0.5, 1).setDepth(9).setVisible(false);
    if (this.anims.exists('visitor_idle')) this.visitor.play('visitor_idle');
    this.vState = { pos: null, path: null, to: null, keys: {}, moving: false, hop: 0, vy: 0 };
    this.buildPaths();
  }

  // the street, the burrow mouth, the chamber floor and every tunnel dug so far, at foot level
  buildPaths() {
    const S = WALK_LEVELS.surface;
    const feet = (pts) => pts.map((p) => ({ x: p.x, y: p.y + 10 }));
    const tunnels = [1, 2, 3].map((k) => {
      const pts = feet(cut(TUNNELS[k], this.dug[k]));
      // stop short of the soil face
      const L = length(pts);
      return L > 8 ? cut(pts, L - 5) : pts;
    });
    const doors = [1, 2, 3].map((k) => TUNNELS[k][0].x);
    const lines = [
      [{ x: S.x0, y: GROUND }, { x: S.x1, y: GROUND }],
      [{ x: 151, y: GROUND }, { x: 151, y: FLOOR }],
      [{ x: Math.min(...doors), y: FLOOR }, { x: Math.max(...doors), y: FLOOR }],
      ...tunnels,
    ];
    if (this.wm) lines.length = 0;
    const here = this.vState.pos && this.graph ? pointOf(this.graph, this.vState.pos) : null;
    if (this.wm) {
      // Art's tunnels, the street, and his own digging past each dig face
      const pts = this.wm.lines.flat();
      const join = (f) => pts.reduce((b, p) => (Math.hypot(p.x - f.x, p.y - f.y) < Math.hypot(b.x - f.x, b.y - f.y) ? p : b), pts[0]);
      const own = Object.entries(this.wm.faces).filter(([k]) => this.dug[k] > 0).map(([k, f]) => [join(f), { x: f.x - this.dug[k] + 5, y: f.y }]);
      this.graph = buildGraph([[{ x: S.x0, y: this.wm.streetY }, { x: S.x1, y: this.wm.streetY }], ...this.wm.lines, ...own], JOIN, ON_EDGE);
    } else this.graph = buildGraph(lines);
    if (here) { this.vState.pos = nearest(this.graph, here); this.vState.path = null; }
  }

  // what the visitor is standing next to: a place in town, or a thing in the soil, with Art's caption
  nearPlace() {
    if (!this.walk) return null;
    const { x, y } = this.visitor;
    let best = null;
    for (const p of this.townPlaces) {
      const d = Math.abs(p.x - x);
      if (y <= GROUND + 2 && d < 16 && (!best || d < best.d)) best = { ...p, d };
    }
    for (const p of this.underground || []) {
      const d = Math.hypot(p.x - x, p.y - (y - 8));
      if (d < 18 && (!best || d < best.d)) best = { ...p, d };
    }
    return best;
  }

  // where the camera looks: at the visitor when walking, else at Mortimer's home
  camX() { return this.cameras.main.scrollX; }

  // where his home is (feet), for the minimap
  homeFeet() { return this.wm ? this.wm.spots.home : { x: HOME.x, y: HOME.y + 10 }; }

  placeVisitor() {
    const v = this.vState;
    const p = pointOf(this.graph, v.pos);
    const x = Math.round(p.x);
    // around the pond the path runs a little higher
    const up = p.y <= GROUND && this.blocked.some((b) => x > b.x0 && x < b.x1) ? 5 : 0;
    this.visitor.setPosition(x, Math.round(p.y) - up - Math.round(v.hop));
  }

  // a hop: high in the open air, a small one under a tunnel roof
  jump() {
    const v = this.vState;
    if (!this.walk || v.hop > 0) return;
    v.vy = pointOf(this.graph, v.pos).y <= GROUND ? 150 : 70;
    v.hop = 0.01;
  }

  visitorPos() { return { x: this.visitor.x, y: this.visitor.y - 16 }; }

  // click or tap (world pixels): walk there along the street, down the burrow mouth and the tunnels
  visitorTo(x, y) {
    if (!this.walk) return;
    x += this.camX();
    // tap the visitor itself to hop
    if (Math.abs(x - this.visitor.x) < 10 && y > this.visitor.y - 20 && y < this.visitor.y + 2) { this.jump(); return; }
    const v = this.vState;
    const to = nearest(this.graph, { x, y });
    const path = plan(this.graph, v.pos, to);
    if (!to || path === null) return;
    v.to = to; v.path = path; v.chase = false;
    this.lookAt = null;
  }

  // look somewhere else for a while (the minimap); the visitor moving brings the camera back
  lookX() { return this.lookAt.x; }
  lookY() { return this.lookAt.y; }
  // look somewhere else while the minimap's window is dragged (world pixels); null snaps back
  look(p) { this.lookAt = p; }

  // send your rabbit somewhere (world pixels), e.g. to Mortimer
  visitorGo(x, y) {
    const v = this.vState;
    const to = nearest(this.graph, { x, y });
    const path = to && plan(this.graph, v.pos, to);
    if (!to || path === null) return;
    v.to = to; v.path = path;
  }

  // where Mortimer's feet are, for walking to him
  moleFeet() { return { x: this.mole.x, y: this.mole.y + 10 }; }

  // walk to Mortimer and keep after him if he moves on, until you are beside him
  chaseMole() { this.vState.chase = true; this.vState.chaseAt = 0; }

  update(time, delta) {
    if (!this.walk) return;
    const v = this.vState, k = v.keys;
    // walking pace; going somewhere you clicked (or after him) is a trot
    const step = ((v.path && !(k.left || k.right || k.up || k.down) ? 130 : 80) * delta) / 1000;
    if (v.chase) {
      const m = this.moleFeet(), here = pointOf(this.graph, v.pos);
      // beside him: stay there and tag along when he moves on, until you take the keys again
      if (Math.hypot(m.x - here.x, m.y - here.y) < 16) v.path = null;
      else if (time > v.chaseAt) { v.chaseAt = time + 400; this.visitorGo(m.x, m.y); }
    }
    const before = pointOf(this.graph, v.pos);
    let moved = false;
    if (v.hop > 0) {
      const dt = Math.min(delta, 50) / 1000;
      v.vy -= 520 * dt;
      v.hop = Math.max(0, v.hop + v.vy * dt);
      this.placeVisitor();
    }
    const dir = { x: (k.right ? 1 : 0) - (k.left ? 1 : 0), y: (k.down ? 1 : 0) - (k.up ? 1 : 0) };
    if (dir.x || dir.y) {
      v.path = null; v.chase = false;
      const r = steer(this.graph, v.pos, dir, step);
      v.pos = r.pos;
      moved = r.moved;
      if (r.moved) v.way = null;
      else if (dir.y && !dir.x) {
        // up or down where this tunnel has no way up or down: head for the nearest one
        const key = dir.y;
        if (!v.way || v.way.key !== key) {
          const to = nearestWay(this.graph, v.pos, { x: 0, y: key });
          v.way = to && { key, to, path: plan(this.graph, v.pos, to) };
        }
        if (v.way?.path) {
          const f = followPlan(this.graph, v.pos, v.way.path, v.way.to, step);
          v.pos = f.pos; moved = true;
          if (f.arrived) v.way = null;
        } else if (k.up) { this.jump(); k.up = false; }   // nowhere higher to go (the street): hop
      }
    } else if (v.path) {
      const r = followPlan(this.graph, v.pos, v.path, v.to, step);
      v.pos = r.pos;
      moved = true;
      if (r.arrived) v.path = null;
    }
    if (moved) {
      const after = pointOf(this.graph, v.pos);
      if (Math.abs(after.x - before.x) > 0.01) this.visitor.setFlipX(after.x < before.x);
    }
    if (moved !== v.moving) {
      v.moving = moved;
      if (this.anims.exists('visitor_walk')) this.visitor.play(moved ? 'visitor_walk' : 'visitor_idle', true);
    }
    if (moved) this.placeVisitor();
    // the camera stays on your rabbit, unless you are dragging the minimap's window somewhere
    if (this.lookAt !== null) this.follow(this.lookX(), -Infinity, Infinity, delta, this.lookY(), true);
    else this.follow(this.visitor.x, -Infinity, Infinity, delta, this.visitor.y - 10);
  }

  // keep x in view; when not walking, stay on his home screen (lo..hi). On a wide screen the home
  // screen fits exactly; on a phone the view is narrower and pans with him.
  follow(x, lo, hi, delta, y, now = false) {
    const cam = this.cameras.main;
    const w = this.scale.width;
    let want = Math.round(x - w / 2);
    want = hi - lo <= w ? Math.round((lo + hi - w) / 2) : Math.max(lo, Math.min(hi - w, want));
    const ease = (from, to) => (now || this.reduced || Math.abs(to - from) > 200 ? to : from + (to - from) * Math.min(1, delta / 150));
    if (Math.abs(want - cam.scrollX) >= 0.5) cam.scrollX = ease(cam.scrollX, want);
    // up and down too, in the big world; keep a little more below him than above
    if (y !== undefined && this.wm) {
      const b = cam.getBounds();
      const wantY = Math.max(b.y, Math.min(b.y + b.height - this.scale.height, Math.round(y - this.scale.height * 0.45)));
      if (Math.abs(wantY - cam.scrollY) >= 0.5) cam.scrollY = ease(cam.scrollY, wantY);
    }
  }

  // ---------- helpers ----------
  async goTo(place, carrying) {
    if (place === this.place) return;
    const pts = this.wm ? this.worldRoute(place) : [...[...this.route(this.place)].reverse(), ...this.route(place).slice(1)];
    this.place = place;
    // a long way (the deep layers) is walked briskly: at most about 3.5 s at 1x
    let total = 0;
    for (let i = 0, q = this.mole; i < pts.length; q = pts[i++]) total += Math.hypot(pts[i].x - q.x, pts[i].y - q.y);
    const pace = Math.max(WALK_PX_S, total / 3.5);
    this.mole.play(carrying ? 'carry' : 'walk', true);
    for (const p of pts) {
      const dx = p.x - this.mole.x;
      const dy = p.y - this.mole.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 1) continue;
      // face the way he goes; nose up a shaft, nose along a slope
      if (Math.abs(dx) >= Math.abs(dy)) {
        this.mole.setFlipX(dx < 0);
        const tilt = Math.max(-0.5, Math.min(0.5, Math.atan2(dy, Math.abs(dx))));
        this.mole.setRotation(dx < 0 ? -tilt : tilt);
      } else {
        this.mole.setFlipX(false);
        this.mole.setRotation(dy < 0 ? -Math.PI / 2 : Math.PI / 2);
      }
      if (this.reduced) { this.mole.setPosition(p.x, p.y); continue; }
      await this.tween({ targets: this.mole, x: p.x, y: p.y, duration: (dist / pace) * 1000 });
    }
    if (this.reduced) await this.later(200);
    this.mole.setRotation(0);
    this.mole.setFlipX((FACING[place] || 1) < 0);
  }

  pop(text, cls) {
    const p = this.molePos();
    this.onPop(p.x, p.y, text, cls);
  }

  async traderSays(id, text) {
    const tr = this.traders[id];
    tr.play(`${id}_talk`);
    this.onPop(tr.x, tr.y - 34, text, 'bad');
    await this.later(700);
    tr.play(`${id}_idle`);
  }

  async showGoods(list, dir = 'up') {
    let i = 0;
    for (const { good, qty } of list) {
      if (!GOODS.includes(good)) continue;
      const x = this.mole.x + (i++ - (list.length - 1) / 2) * 14;
      const icon = this.add.image(x, this.mole.y - 16, 'goods', good).setOrigin(0.5).setDepth(11);
      this.onPop(this.mole.x, this.mole.y - 24 - (i - 1) * 11, `${qty > 1 ? qty + ' ' : ''}${good}`, 'muted');
      let to = { y: icon.y - 12 };
      if (dir === 'give') { const tr = this.traders[this.place]; to = { x: tr.x, y: tr.y - 20 }; }
      if (dir === 'take') { icon.setPosition(this.traders[this.place].x, this.traders[this.place].y - 20); to = { x, y: this.mole.y - 16 }; }
      this.tween({ targets: icon, ...to, alpha: { from: 1, to: 0.15 }, duration: this.reduced ? 1 : 800 }).then(() => icon.destroy());
    }
    await this.later(900);
  }

  dust() {
    if (this.reduced) return;
    const colours = [0xc07a42, 0x8c5234, 0xe6b876];
    for (let i = 0; i < 8; i++) {
      const dir = this.mole.flipX ? 1 : -1;
      const d = this.add.rectangle(this.mole.x + (this.mole.flipX ? -12 : 12), this.mole.y + 4, 1, 1, colours[i % 3]).setDepth(11);
      this.tweens.add({
        targets: d, x: d.x + dir * Phaser.Math.Between(6, 16), y: d.y - Phaser.Math.Between(2, 10), alpha: 0,
        delay: i * 120, duration: 600, onComplete: () => d.destroy(),
      });
    }
  }
}

export function placeFor(t) {
  const a = t.action || {};
  switch (a.action) {
    case 'dig': return `dig${[1, 2, 3].includes(a.layer) ? a.layer : 1}`;
    case 'sell': case 'buy': return STALL[a.trader] ? a.trader : 'home';
    case 'craft': case 'write': case 'draw': case 'build_page': return 'desk';
    case 'read': return 'shelf';
    default: return 'home';
  }
}

export function goodsIn(result) {
  const out = [];
  const re = /(\d+) (worm|root|pebble|crystal|fossil|trinket|jewel)/g;
  let m;
  const found = (result || '').split('found')[1] || '';
  while ((m = re.exec(found))) out.push({ qty: Number(m[1]), good: m[2] });
  return out;
}

export function makeGame(parent, onReady) {
  const scene = new WorldScene();
  const game = new Phaser.Game({
    type: Phaser.AUTO, parent, width: 320, height: 180, pixelArt: true, roundPixels: true,
    backgroundColor: '#2a2338', scene, banner: false,
    scale: { mode: Phaser.Scale.NONE },
    audio: { noAudio: true },
  });
  scene.readyCb = () => onReady(scene, game);
  return { game, scene };
}
