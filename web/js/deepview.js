// The Fossil Dig and the Deep Stream in the world: pictures by design/tools/make_deep.py (design/deep).
// The still cave behind them is painted into the level (js/levelart.js, stampCave); this file adds what
// changes: the skeleton's 31 frames, the falling water, the glow-worms, the bottle and the ones he keeps.
import { fossilCaption, streamCaption, shelfCaption } from './deep.js';

const DEEP = '../design/deep/';
const BONE_DUST = [0xf4ecd6, 0xe6b876, 0xa3878f];

export function preloadDeep(load) {
  const key = 'filecomplete-json-deep_meta';
  load.json('deep_meta', `${DEEP}deep.json`);
  load.once(key, (k, type, m) => {
    for (const n of ['fall', 'surface', 'glow', 'bottle', 'kept']) load.spritesheet(`deep-${n}`, `${DEEP}${n}.png`, { frameWidth: m[n].frame[0], frameHeight: m[n].frame[1] });
  });
  for (const n of ['cave', 'dig', 'spring']) load.image(`deep-${n}`, `${DEEP}${n}.png`);
}

export class DeepPlaces {
  // open(x, y): is that level pixel open (not soil)? The dig's pictures are cut to the cave with it.
  constructor(scene, homeX, open) {
    const m = (this.m = scene.cache.json.get('deep_meta'));
    this.scene = scene;
    this.shown = null;         // the last deriveDeep()
    this.stage = -1;           // how many bones are on show: may wait for him to walk over
    this.held = null;          // bones to show once he has set them in place
    this.fetching = false;     // he is on his way to the bottle: keep it afloat until he has it
    this.carried = false;      // the bottle is in his paws: the water no longer moves it
    const at = (p, tex, depth, frame) => scene.add.image(p.x - homeX, p.y, tex, frame).setOrigin(0).setDepth(depth);
    const [dw, dh] = m.dig.frame;
    this.open = new Uint8Array(dw * dh);
    for (let y = 0; y < dh; y++) for (let x = 0; x < dw; x++) this.open[y * dw + x] = open(m.dig.x + x, m.dig.y + y) ? 1 : 0;
    this.digTex = scene.textures.createCanvas('deep-dig-now', dw, dh);
    at(m.dig, 'deep-dig-now', 0.9);
    this.dust = { homeX };
    this.glow = [0, 1].map((f) => at(m.glow, 'deep-glow', 0.7, f).setAlpha(0.5));
    this.fall = at(m.fall, 'deep-fall', 0.8, 0);
    at(m.spring, 'deep-spring', 0.85);
    // two small fish minding their business
    this.fish = [{ from: 690, y: 525, reach: 34, pace: 9000 }, { from: 640, y: 530, reach: 24, pace: 7000 }].map((f) => {
      const g = scene.add.graphics().setDepth(0.8);
      g.fillStyle(0x8fe0d4, 1).fillRect(-2, 0, 4, 1).fillRect(-4, -1, 1, 1).fillRect(-3, 0, 1, 1).fillRect(-4, 1, 1, 1);
      g.fillStyle(0x5c8fca, 1).fillRect(-1, 1, 3, 1);
      g.fillStyle(0x1b1423, 1).fillRect(1, 0, 1, 1);
      return { ...f, g, x0: f.from - homeX };
    });
    // the water in front of whoever swims in it, and its moving top
    scene.add.rectangle(m.pool.x - homeX, m.pool.y, m.pool.w, m.pool.h, 0x2f4f86, 0.26).setOrigin(0).setDepth(12);
    this.surface = at(m.surface, 'deep-surface', 12.1, 0);
    this.home = { x: m.bottle.x - homeX, y: m.bottle.y };
    const [bw, bh] = m.bottle.frame, [fx, fy] = m.bottle.foot;
    this.bottle = scene.add.image(this.home.x, this.home.y, 'deep-bottle', 1).setOrigin(fx / bw, fy / bh).setDepth(1.5).setVisible(false);
    const [kw, kh] = m.kept.frame, [kx, ky] = m.kept.foot;
    this.kept = m.kept.at.map(([x, y], f) => scene.add.image(x - homeX, y, 'deep-kept', f).setOrigin(kx / kw, ky / kh).setDepth(0.9).setVisible(false));
    const floor = m.dig.y + dh;
    // w: how far to either side of x a sight still counts as "beside you"
    this.sights = {
      fossil_dig: { name: 'fossil_dig', x: 258 - homeX, y: floor, w: 74, caption: '' },
      bottle_shelf: { name: 'bottle_shelf', x: 535 - homeX, y: floor - 8, w: 14, caption: '' },
    };
    this.draw(0);
  }

  // the dig with n bones, cut to the cave's own edge
  draw(n) {
    if (n === this.stage) return;
    this.stage = n;
    const [w, h] = this.m.dig.frame, ctx = this.digTex.context;
    const img = this.scene.textures.get('deep-dig').getSourceImage();
    const cols = Math.floor(img.width / w);
    ctx.clearRect(0, 0, w, h);
    ctx.drawImage(img, (n % cols) * w, Math.floor(n / cols) * h, w, h, 0, 0, w, h);
    const d = ctx.getImageData(0, 0, w, h);
    for (let i = 0; i < this.open.length; i++) if (!this.open[i]) d.data[i * 4 + 3] = 0;
    ctx.putImageData(d, 0, 0);
    this.digTex.refresh();
  }

  // d = deriveDeep(...). announce: it is happening now, so what he does waits until he is there to do it
  set(d, announce = false) {
    const was = this.shown;
    this.shown = d;
    this.held = announce && was && was.bones !== d.bones ? Math.min(d.bones, d.need) : null;
    if (this.held === null) this.draw(Math.min(d.bones, d.need));
    this.fetching = !!(announce && was && d.bottle?.fetched && was.bottle && !was.bottle.fetched);
    this.kept.forEach((img, i) => img.setVisible(i < d.fetched - (this.fetching ? 1 : 0)));
    this.carried = false;
    this.scene.tweens.killTweensOf(this.bottle);
    this.bottle.setPosition(this.home.x, this.home.y).setVisible(!!d.bottle && (!d.bottle.fetched || this.fetching));
    this.sights.fossil_dig.caption = fossilCaption(d);
    this.sights.bottle_shelf.caption = shelfCaption(d);
    return streamCaption(d);
  }

  // he has set it (or sold the lot): show it, with a little dust where it went in
  reveal() {
    if (this.held === null) return;
    const n = this.held;
    this.held = null;
    const more = n > this.stage;
    this.draw(n);
    const b = this.m.dig.bones[n - 1];
    if (more && b) this.scene.puff(b.x - this.dust.homeX, b.y, BONE_DUST, -1);
  }

  // he has fished it out, it goes on the shelf
  shelve() {
    this.bottle.setVisible(false).setPosition(this.home.x, this.home.y);
    this.carried = false;
    this.fetching = false;
    this.kept.forEach((img, i) => img.setVisible(i < (this.shown?.fetched ?? 0)));
  }

  // every frame. Less motion: the water stands still, the glow-worms shine evenly
  update(time) {
    const still = this.scene.reduced;
    this.fall.setFrame(still ? 0 : Math.floor(time / 90) % this.m.fall.frames);
    this.surface.setFrame(still ? 0 : Math.floor(time / 260) % this.m.surface.frames);
    this.glow.forEach((g, i) => g.setAlpha(still ? 0.35 : 0.35 + 0.35 * Math.sin(time / 1100 + i * Math.PI)));
    for (const f of this.fish) {
      const a = still ? 0 : (time / f.pace) * 2 * Math.PI;
      f.g.setPosition(Math.round(f.x0 + f.reach * Math.sin(a)), f.y).setScale(Math.cos(a) < 0 ? -1 : 1, 1);
    }
    if (this.carried) return;
    this.bottle.setFrame(still || time % 3400 < 500 ? 1 : 0);
    this.bottle.setPosition(this.home.x, still ? this.home.y : this.home.y + Math.round(1.2 * Math.sin(time / 480)));
    this.bottle.setRotation(still ? 0 : 0.07 * Math.sin(time / 700));
  }
}
