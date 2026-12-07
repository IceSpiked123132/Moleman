// The burrow and the market, drawn with Phaser at 320x180 and scaled by whole numbers.
// It only animates what a ledger line says happened; it never decides anything.
/* global Phaser */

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
export const TUNNELS = {
  1: [{ x: 102, y: 102 }, { x: 88, y: 94 }, { x: 10, y: 88 }],
  2: [{ x: 238, y: 106 }, { x: 254, y: 120 }, { x: 312, y: 124 }],
  3: [{ x: 140, y: 126 }, { x: 140, y: 164 }, { x: 10, y: 164 }],
};
// where each tunnel leaves the chamber floor
const DOOR = { 1: { x: 114, y: FLOOR - 10 }, 2: { x: 226, y: FLOOR - 10 }, 3: { x: 140, y: FLOOR - 10 } };
const TUNNEL_START = { 1: 40, 2: 40, 3: 70 };   // px dug before the first visible dig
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
let HOME_X = 320;
const WALK_LEVELS = { surface: { y: GROUND - 10, x0: 6 - 320, x1: 954 - 320 }, floor: { y: FLOOR - 10, x0: 118, x1: 222 } };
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
    this.dug = { 1: TUNNEL_START[1], 2: TUNNEL_START[2], 3: TUNNEL_START[3] };
    this.walk = null;   // the visitor, when someone is walking around
  }

  preload() {
    this.load.image('bg', `${BOARD}scene-bg-320x180.png`);
    this.load.image('town', `${TOWN}town-960x180.png`);
    this.load.json('town_meta', `${TOWN}town.json`);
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
    // the wide town if Art's map is there, else just the home screen
    const town = this.cache.json.get('town_meta');
    if (town && this.textures.exists('town')) {
      HOME_X = town.home_x ?? 320;
      this.add.image(-HOME_X, 0, 'town').setOrigin(0);
      const W = town.size?.w ?? 960;
      this.cameras.main.setBounds(-HOME_X, 0, W, 180);
      this.townPlaces = (town.places || []).map((p) => ({ ...p, x: p.x - HOME_X }));
      this.blocked = (town.blocked || []).map((b) => ({ x0: b.x0 - HOME_X, x1: b.x1 - HOME_X }));
      WALK_LEVELS.surface.x0 = (town.walk?.surface?.x0 ?? 6) - HOME_X;
      WALK_LEVELS.surface.x1 = (town.walk?.surface?.x1 ?? W - 6) - HOME_X;
    } else {
      this.add.image(0, 0, 'bg').setOrigin(0);
      this.cameras.main.setBounds(0, 0, 320, 180);
      WALK_LEVELS.surface.x0 = 6; WALK_LEVELS.surface.x1 = 314;
      this.townPlaces = []; this.blocked = [];
    }
    // his work lives in the world: a drawing on the wall per finished drawing, a book per chapter
    const ov = this.cache.json.get('bg_meta').overlays;
    this.gallery = [1, 2, 3].map((i) => this.add.image(ov[`gallery-${i}`].x, ov[`gallery-${i}`].y, `gallery-${i}`).setOrigin(0).setVisible(false));
    this.books = [1, 2, 3, 4, 5].map((i) => this.add.image(ov[`book-${i}`].x, ov[`book-${i}`].y, `book-${i}`).setOrigin(0).setVisible(false));
    for (const a of ['mortimer', 'feelings', 'traders', 'visitor']) {
      const anims = this.cache.json.get(`${a}_meta`)?.animations || {};
      for (const [key, d] of Object.entries(anims)) {
        this.anims.create({ key, frames: d.frames.map((f) => ({ key: a, frame: f })), frameRate: d.frameRate, repeat: d.repeat });
      }
    }
    // tunnels he has dug, under everything that moves; redrawn as they grow
    this.tunnelG = this.add.graphics();
    this.drawTunnels();
    this.crack = this.add.image(0, 0, 'tiles', 'crack').setOrigin(0.5).setAlpha(0);

    this.traders = {};
    for (const [id, p] of Object.entries(TRADER_AT)) {
      this.traders[id] = this.add.sprite(p.x, 67, 'traders', `${id}_idle_0`).setOrigin(0.5, 1).setFlipX(p.flip).play(`${id}_idle`);
    }
    this.mole = this.add.sprite(HOME.x, HOME.y, 'mortimer', 'idle_0').setOrigin(0.52, 0.7).setDepth(10).play('idle');
    this.makeVisitor();
    this.night = this.add.rectangle(0, 0, 320, 180, 0x1b1423, 1).setOrigin(0).setScrollFactor(0).setAlpha(0).setDepth(20);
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

  drawTunnels() {
    const g = this.tunnelG;
    g.clear();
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
      const L = Math.min(length(TUNNELS[k]), TUNNEL_START[k] + (counts[k] || 0) * PER_DIG);
      if (L !== this.dug[k]) { this.dug[k] = L; changed = true; }
    }
    if (changed) this.drawTunnels();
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
      return [HOME, DOOR[m[1]], ...pts.slice(0, -1), stop];
    }
    return [HOME];
  }

  setProgress(drawings, chapters) {
    this.gallery.forEach((g, i) => g.setVisible(i < drawings));
    this.books.forEach((b, i) => b.setVisible(i < chapters));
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
    const pts = this.route(place);
    const end = pts[pts.length - 1];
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
    this.vState = { level: 'surface', x: 100, target: null, keys: {}, moving: false };
  }

  // what the visitor is standing next to: a place in town with Art's caption
  nearPlace() {
    if (!this.walk || this.vState.level !== 'surface') return null;
    let best = null;
    for (const p of this.townPlaces) {
      const d = Math.abs(p.x - this.visitor.x);
      if (d < 16 && (!best || d < best.d)) best = { ...p, d };
    }
    return best;
  }

  // where the camera looks: at the visitor when walking, else at Mortimer's home
  camX() { return this.cameras.main.scrollX; }

  setWalking(on) {
    this.walk = on;
    this.visitor.setVisible(on);
    if (on) {
      this.vState.level = 'surface'; this.vState.target = null;
      this.vState.x = Math.round(this.camX() + this.scale.width / 2 - 30);
      this.placeVisitor();
    }
  }

  placeVisitor() {
    const L = WALK_LEVELS[this.vState.level];
    const x = Math.round(this.vState.x);
    // around the pond the path runs a little higher
    const up = this.vState.level === 'surface' && this.blocked.some((b) => x > b.x0 && x < b.x1) ? 5 : 0;
    this.visitor.setPosition(x, L.y + 10 - up);
  }

  visitorPos() { return { x: this.visitor.x, y: this.visitor.y - 16 }; }

  // click or tap: walk to the nearest walkable spot, through the burrow mouth if needed
  visitorTo(x, y) {
    if (!this.walk) return;
    x += this.camX();
    const level = y < (GROUND + FLOOR) / 2 ? 'surface' : 'floor';
    const L = WALK_LEVELS[level];
    this.vState.target = { level, x: Math.max(L.x0, Math.min(L.x1, x)) };
  }

  update(time, delta) {
    if (!this.walk) { this.follow(this.mole.x, 0, 320, delta); return; }
    const v = this.vState, k = v.keys;
    const step = (60 * delta) / 1000;
    let moved = false;
    const L = WALK_LEVELS[v.level];
    if (k.left || k.right) {
      v.target = null;
      v.x = Math.max(L.x0, Math.min(L.x1, v.x + (k.right ? step : -step)));
      this.visitor.setFlipX(!!k.left);
      moved = true;
    } else if ((k.up || k.down) && Math.abs(v.x - 151) < 10) {
      v.target = null;
      if (k.up && v.level === 'floor') v.level = 'surface';
      if (k.down && v.level === 'surface') v.level = 'floor';
      v.x = 151;
      k.up = k.down = false;
      moved = true;
    } else if (v.target) {
      const goal = v.target.level === v.level ? v.target.x : 151;
      const d = goal - v.x;
      if (Math.abs(d) <= step) {
        v.x = goal;
        if (v.target.level !== v.level) v.level = v.target.level; else v.target = null;
      } else { v.x += Math.sign(d) * step; this.visitor.setFlipX(d < 0); }
      moved = true;
    }
    if (moved !== v.moving) {
      v.moving = moved;
      if (this.anims.exists('visitor_walk')) this.visitor.play(moved ? 'visitor_walk' : 'visitor_idle', true);
    }
    if (moved) this.placeVisitor();
    // the camera follows the visitor along the street
    this.follow(this.visitor.x, -Infinity, Infinity, delta);
  }

  // keep x in view; when not walking, stay on his home screen (lo..hi). On a wide screen the home
  // screen fits exactly; on a phone the view is narrower and pans with him.
  follow(x, lo, hi, delta) {
    const cam = this.cameras.main;
    const w = this.scale.width;
    let want = Math.round(x - w / 2);
    want = Math.max(lo, Math.min(hi - w, want));
    const d = want - cam.scrollX;
    if (Math.abs(d) < 0.5) return;
    cam.scrollX = this.reduced || Math.abs(d) > 200 ? want : cam.scrollX + d * Math.min(1, delta / 150);
  }

  // ---------- helpers ----------
  async goTo(place, carrying) {
    if (place === this.place) return;
    const back = [...this.route(this.place)].reverse();
    const out = this.route(place).slice(1);
    this.place = place;
    const pts = [...back, ...out];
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
      await this.tween({ targets: this.mole, x: p.x, y: p.y, duration: (dist / WALK_PX_S) * 1000 });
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
