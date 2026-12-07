// The burrow and the market, drawn with Phaser at 320x180 and scaled by whole numbers.
// It only animates what a ledger line says happened; it never decides anything.
/* global Phaser */

const SPR = '../design/sprites/';
const BOARD = '../design/style-board/';
const GOODS = ['worm', 'root', 'pebble', 'crystal', 'fossil', 'trinket', 'jewel'];
const HOME = { x: 160, y: 117 };
const SURFACE = [HOME, { x: 151, y: 117 }, { x: 151, y: 92 }, { x: 150, y: 67 }];

// Feet positions. A path always starts at HOME; moving A -> B walks A back home, then out to B.
const PLACES = {
  home: [HOME],
  desk: [HOME, { x: 196, y: 117 }],
  shelf: [HOME, { x: 136, y: 117 }],
  dig1: [HOME, { x: 108, y: 110 }, { x: 62, y: 100 }],
  dig2: [HOME, { x: 232, y: 112 }, { x: 268, y: 132 }],
  dig3: [HOME, { x: 112, y: 116 }, { x: 92, y: 140 }, { x: 74, y: 170 }],
  pip: [...SURFACE, { x: 56, y: 67 }],
  bram: [...SURFACE, { x: 188, y: 67 }],
  vole: [...SURFACE, { x: 258, y: 67 }],
};
const FACING = { desk: 1, shelf: -1, pip: -1, bram: 1, vole: 1, dig1: -1, dig2: 1, dig3: -1 };
const TRADER_AT = { pip: { x: 30, flip: false }, bram: { x: 210, flip: true }, vole: { x: 280, flip: true } };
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
  }

  preload() {
    this.load.image('bg', `${BOARD}scene-bg-320x180.png`);
    this.load.json('bg_meta', `${BOARD}scene-bg.json`);
    for (let i = 1; i <= 3; i++) this.load.image(`gallery-${i}`, `${BOARD}gallery-${i}.png`);
    for (let i = 1; i <= 5; i++) this.load.image(`book-${i}`, `${BOARD}book-${i}.png`);
    for (const a of ['mortimer', 'feelings', 'traders', 'goods', 'tiles']) {
      this.load.atlas(a, `${SPR}${a}.png`, `${SPR}${a}.json`);
      this.load.json(`${a}_meta`, `${SPR}${a}.json`);
    }
  }

  create() {
    this.add.image(0, 0, 'bg').setOrigin(0);
    // his work lives in the world: a drawing on the wall per finished drawing, a book per chapter
    const ov = this.cache.json.get('bg_meta').overlays;
    this.gallery = [1, 2, 3].map((i) => this.add.image(ov[`gallery-${i}`].x, ov[`gallery-${i}`].y, `gallery-${i}`).setOrigin(0).setVisible(false));
    this.books = [1, 2, 3, 4, 5].map((i) => this.add.image(ov[`book-${i}`].x, ov[`book-${i}`].y, `book-${i}`).setOrigin(0).setVisible(false));
    for (const a of ['mortimer', 'feelings', 'traders']) {
      const anims = this.cache.json.get(`${a}_meta`).animations || {};
      for (const [key, d] of Object.entries(anims)) {
        this.anims.create({ key, frames: d.frames.map((f) => ({ key: a, frame: f })), frameRate: d.frameRate, repeat: d.repeat });
      }
    }
    // tunnels he has dug, under everything that moves
    const g = this.add.graphics();
    for (const k of ['dig1', 'dig2', 'dig3']) {
      const pts = PLACES[k].slice(1);
      // a dark core with a clay rim, like the shaft down from the burrow mouth
      for (const [w, c] of [[9, 0x5e3a2e], [6, 0x43333f]]) {
        g.lineStyle(w, c, 1);
        for (let i = 1; i < pts.length; i++) g.lineBetween(pts[i - 1].x, pts[i - 1].y - 4, pts[i].x, pts[i].y - 4);
        const end = pts[pts.length - 1];
        g.fillStyle(c, 1).fillCircle(end.x, end.y - 5, w / 2 + 2);
      }
    }
    this.crack = this.add.image(PLACES.dig3[3].x - 4, PLACES.dig3[3].y - 22, 'tiles', 'crack').setOrigin(0.5).setAlpha(0);

    this.traders = {};
    for (const [id, p] of Object.entries(TRADER_AT)) {
      this.traders[id] = this.add.sprite(p.x, 67, 'traders', `${id}_idle_0`).setOrigin(0.5, 1).setFlipX(p.flip).play(`${id}_idle`);
    }
    this.mole = this.add.sprite(HOME.x, HOME.y + 1, 'mortimer', 'idle_0').setOrigin(0.5, 1).play('idle');
    this.night = this.add.rectangle(0, 0, 320, 180, 0x1b1423, 1).setOrigin(0).setAlpha(0);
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

  setProgress(drawings, chapters) {
    this.gallery.forEach((g, i) => g.setVisible(i < drawings));
    this.books.forEach((b, i) => b.setVisible(i < chapters));
  }

  molePos() { return { x: this.mole.x, y: this.mole.y - 28 }; }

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
    const pts = PLACES[place];
    const end = pts[pts.length - 1];
    this.place = place;
    this.mole.setPosition(end.x, end.y + 1);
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
        const place = `dig${act.layer || 1}`;
        await S(this.goTo(place, false));
        this.mole.play('dig');
        this.dust();
        await S(this.later(1300));
        if (ev === 'cave_in') {
          if (!this.reduced) this.cameras.main.shake(300, 0.01);
          this.crack.setAlpha(1);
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

  // ---------- helpers ----------
  async goTo(place, carrying) {
    if (place === this.place) return;
    const back = [...PLACES[this.place]].reverse();
    const out = PLACES[place].slice(1);
    this.place = place;
    const pts = [...back, ...out];
    this.mole.play(carrying ? 'carry' : 'walk', true);
    for (const p of pts) {
      const dx = p.x - this.mole.x;
      const dy = p.y + 1 - this.mole.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 1) continue;
      if (Math.abs(dx) > 1) this.mole.setFlipX(dx < 0);
      if (this.reduced) { this.mole.setPosition(p.x, p.y + 1); continue; }
      await this.tween({ targets: this.mole, x: p.x, y: p.y + 1, duration: (dist / WALK_PX_S) * 1000 });
    }
    if (this.reduced) await this.later(200);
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
      const icon = this.add.image(x, this.mole.y - 26, 'goods', good).setOrigin(0.5);
      this.onPop(this.mole.x, this.mole.y - 34 - (i - 1) * 11, `${qty > 1 ? qty + ' ' : ''}${good}`, 'muted');
      let to = { y: icon.y - 12 };
      if (dir === 'give') { const tr = this.traders[this.place]; to = { x: tr.x, y: tr.y - 20 }; }
      if (dir === 'take') { icon.setPosition(this.traders[this.place].x, this.traders[this.place].y - 20); to = { x, y: this.mole.y - 26 }; }
      this.tween({ targets: icon, ...to, alpha: { from: 1, to: 0.15 }, duration: this.reduced ? 1 : 800 }).then(() => icon.destroy());
    }
    await this.later(900);
  }

  dust() {
    if (this.reduced) return;
    const colours = [0xc07a42, 0x8c5234, 0xe6b876];
    for (let i = 0; i < 8; i++) {
      const dir = this.mole.flipX ? 1 : -1;
      const d = this.add.rectangle(this.mole.x, this.mole.y - 4, 1, 1, colours[i % 3]);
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
    case 'dig': return `dig${a.layer || 1}`;
    case 'sell': case 'buy': return PLACES[a.trader] ? a.trader : 'home';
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
