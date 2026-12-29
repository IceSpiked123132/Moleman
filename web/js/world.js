// The burrow and the market, drawn with Phaser and scaled by whole numbers: Art's street on top of
// a platformer underground (js/level.js, painted by js/levelart.js, played by js/platform.js).
// Mortimer walks it on whatever the ledger says; your rabbit runs, jumps and climbs it with the keys.
// It only animates what a ledger line says happened; it never decides anything.
/* global Phaser */
import { SCREEN, paintScreen, textWidth } from './market.js';
import { tickTime } from './days.js';
import { MAP, LEVEL } from './level.js';
import { Level, makeBody, stepBody, navGraph, nearestNode, route, moves, RABBIT, MOLE, T } from './platform.js';
import { paintLevel, paintMinimap } from './levelart.js';
import { Xmas, snowify, xmasOn } from './christmas.js';
import { paintText, shortPrice, has } from './shop.js';
import { DeepPlaces, preloadDeep } from './deepview.js';
import { UpperPlaces, preloadUpper, upperPic } from './upperview.js';
import { Indoor, ROOM_X } from './indoor.js';
import { Errand, offToShop } from './errand.js';
import { pickHabit, habitMs, bestFind, orderTrader } from './habits.js';

const SPR = '../design/sprites/';
const BOARD = '../design/style-board/';
const TOWN = '../design/town/';
const WORLD = '../design/world/';
const DEPTH = '../design/world/parallax/';
const SHOP = '../design/shop/';
// Magpie & Sons, past the town limit: Art's world x of the shopfront and of its door (design/shop/shop.json)
const SHOP_X = 726, SHOP_DOOR = 778;
const GOODS = ['worm', 'root', 'pebble', 'crystal', 'fossil', 'trinket', 'jewel'];
// Mortimer's sprite is drawn by its centre; his feet are 10 px lower.
const FEET = 10;
const FACING = { fossil: 1, bank: 1, post: 1, desk: 1, shelf: -1, pip: -1, bram: 1, vole: 1, shop: -1, dig1: -1, dig2: -1, dig3: -1 };
const TRADER_AT = { pip: { x: 24, flip: false }, bram: { x: 210, flip: true }, vole: { x: 280, flip: true } };
const EXCHANGE_X = 256;   // Art's world x of the big market screen's left edge: between the town hall and Pip
// his curio shelf, over the bed (level px): x of its left end, width, height above the floor
const CURIO_SHELF = { x: 420, w: 42, up: 22 };
const CURIOS = ['fossil', 'crystal', 'trinket', 'jewel'];
const CURIO_DOES = { fossil: 'The fossil makes writing easier.', crystal: 'The crystal helps the drawing.', trinket: 'The trinket helps with the web pages.', jewel: 'The jewel makes him rest easier.' };
const POST_X = 452;       // Art's world x of his post box, on the street just left of his front door (door at 471)
const STALL = { pip: 52, bram: 183, vole: 253 };   // where he stands: beside the trader, clear of the rent board
// Art's world is 960 px wide and his home is its middle third: we keep his old coordinates and draw
// the world 320 px to the left, so Art's x is ours + 320.
let HOME_X = 320;
const WALK_PX_S = 56;   // a mole's walk: slower than your rabbit's run (84), so you can keep up and read him
const RENT_FONT = {
  0: ['###', '#.#', '#.#', '#.#', '###'], 1: ['.#.', '##.', '.#.', '.#.', '###'], 2: ['###', '..#', '###', '#..', '###'],
  3: ['###', '..#', '###', '..#', '###'], 4: ['#.#', '#.#', '###', '..#', '..#'], 5: ['###', '#..', '###', '..#', '###'],
  6: ['###', '#..', '###', '#.#', '###'], 7: ['###', '..#', '..#', '.#.', '.#.'], 8: ['###', '#.#', '###', '#.#', '###'],
  9: ['###', '#.#', '###', '..#', '###'], c: ['.##', '#..', '#..', '#..', '.##'], '!': ['#', '#', '#', '.', '#'],
};
const SECRETS_KEY = 'moleman.secrets';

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
    this.onSecret = () => {};
    this.onDoor = (through) => through();
    this.hopUntil = 0;
    this.walk = false;
    this.inset = { r: 0, b: 0 };
    this.reading = false; // the book is open: the camera keeps him company until you move your rabbit
    this.lookAt = null;   // where the minimap's window is being dragged to
    this.mode = 'world';
  }

  preload() {
    // the street with its sky cut out, and what stands behind it (design/tools/make_parallax.py)
    this.load.image('street', `${DEPTH}street.png`);
    for (const n of ['counters', 'lights']) this.load.image(`street-${n}`, `${DEPTH}${n}.png`);
    preloadDeep(this.load);
    preloadUpper(this.load);
    this.load.image('shopfront', `${SHOP}front.png`);
    this.load.spritesheet('shopitems', `${SHOP}items.png`, { frameWidth: 16, frameHeight: 12 });
    Indoor.preload(this);
    this.load.json('parallax', `${DEPTH}parallax.json`);
    this.load.once('filecomplete-json-parallax', (key, type, meta) => {
      for (const l of meta.layers) this.load.image(`far-${l.name}`, `${DEPTH}${l.image}`);
    });
    this.load.json('christmas', 'christmas.json');   // the Christmas look's switch
    this.load.json('world_meta', `${WORLD}world.json`);
    this.load.json('town_meta', `${TOWN}town.json`);
    this.load.atlas('visitor', `${SPR}visitor.png`, `${SPR}visitor.json`);
    this.load.json('visitor_meta', `${SPR}visitor.json`);
    for (let i = 1; i <= 3; i++) this.load.image(`gallery-${i}`, `${BOARD}gallery-${i}.png`);
    for (let i = 1; i <= 5; i++) this.load.image(`book-${i}`, `${BOARD}book-${i}.png`);
    for (const a of ['mortimer', 'moves', 'feelings', 'traders', 'goods', 'tiles']) {
      this.load.atlas(a, `${SPR}${a}.png`, `${SPR}${a}.json`);
      this.load.json(`${a}_meta`, `${SPR}${a}.json`);
    }
  }

  create() {
    const town = this.cache.json.get('town_meta') || {};
    const world = this.cache.json.get('world_meta') || {};
    HOME_X = town.home_x ?? 320;
    const L = (this.L = new Level(MAP, LEVEL));
    const W = L.w * T, H = L.top + L.h * T;
    this.worldBounds = { x: -HOME_X, w: W, h: H };
    this.add.rectangle(-2000, -400, 4000, 400, 0x2f4f86).setOrigin(0);
    this.add.rectangle(-2000, H, 4000, 400, 0x1b1423).setOrigin(0);
    this.xmas = xmasOn(this.cache.json.get('christmas'));
    this.makeDepth();
    // the level, painted once from Art's palette; his digging repaints a strip
    const art = (this.art = paintLevel(L, this.xmas ? snowify(this.textures.get('street').getSourceImage()) : this.textures.get('street').getSourceImage(),
      { walls: [upperPic(this, 'walls'), { img: this.textures.get('deep-cave').getSourceImage(), ...this.cache.json.get('deep_meta').cave }], trim: [upperPic(this, 'trim')], soft: this.cache.json.get('upper_meta').soft }));
    this.levelTex = this.textures.addCanvas('level', art.level);
    this.add.image(-HOME_X, 0, 'level').setOrigin(0);
    if (this.xmasOn()) this.xmasFx = new Xmas(this, this.textures.get('street').getSourceImage(), L, HOME_X, this.reduced);
    // the rent notice by his door: Art painted "15c!" into the picture; we paint his real rent over it
    this.rentCanvas = document.createElement('canvas');
    this.rentCanvas.width = 23; this.rentCanvas.height = 7;
    this.rentTex = this.textures.addCanvas('rentboard', this.rentCanvas);
    this.add.image(391 - HOME_X, 48, 'rentboard').setOrigin(0).setDepth(0.5).setVisible(false);
    this.rentImg = this.children.list[this.children.list.length - 1];
    // the minimap: the same cells, 1 px per 8
    this.found = new Set(JSON.parse(localStorage.getItem(SECRETS_KEY) || '[]').filter((id) => LEVEL.secrets.some((s) => s.id === id)));
    this.minimap = document.createElement('canvas');
    paintMinimap(L, this.minimap, this.found);

    this.townPlaces = (town.places || []).map((p) => ({ ...p, x: p.x - HOME_X }));
    this.townPlaces.push({ name: 'exchange', x: EXCHANGE_X + SCREEN.w / 2 - HOME_X, y: 56,
      caption: 'MOLE STREET EXCHANGE. Tap the screen for the charts. Past performance is no guarantee of worms.' });
    this.makeScreen(L);
    this.sights = LEVEL.sights.map((p) => ({ ...p, x: p.x - HOME_X }));
    // his work lives in his home: a drawing on the wall per finished drawing, a book per chapter.
    // Art's spots are for a floor 2 px lower than this level's.
    const dy = L.rowTop(LEVEL.home.floor) - (world.home?.floor_y ?? 172);
    const spot = (list, i) => ({ x: (list?.[i - 1]?.x ?? 400 + i * 16) - HOME_X, y: (list?.[i - 1]?.y ?? 120) + dy });
    this.gallery = [1, 2, 3].map((i) => { const p = spot(world.home?.gallery, i); return this.add.image(p.x, p.y, `gallery-${i}`).setOrigin(0).setVisible(false); });
    this.books = [1, 2, 3, 4, 5].map((i) => { const p = spot(world.home?.books, i); return this.add.image(p.x, p.y, `book-${i}`).setOrigin(0).setVisible(false); });
    this.makeCurios(L);
    this.deep = new DeepPlaces(this, HOME_X, art.open);
    this.sights.push(...Object.values(this.deep.sights));
    this.upper = new UpperPlaces(this, HOME_X);
    this.makePostBox(L);
    this.makeShop(L);
    for (const a of ['mortimer', 'moves', 'feelings', 'traders', 'visitor']) {
      const anims = this.cache.json.get(`${a}_meta`)?.animations || {};
      for (const [key, d] of Object.entries(anims)) {
        this.anims.create({ key, frames: d.frames.map((f) => ({ key: a, frame: f })), frameRate: d.frameRate, repeat: d.repeat });
      }
    }
    this.moves = this.cache.json.get('moves_meta');
    this.crack = this.add.image(0, 0, 'tiles', 'crack').setOrigin(0.5).setAlpha(0).setDepth(11);

    this.traders = {};
    this.errand = new Errand(TRADER_AT.bram.x, SHOP_DOOR - HOME_X);
    this.held = null;   // the neighbour you are talking to
    for (const [id, p] of Object.entries(TRADER_AT)) {
      this.traders[id] = this.add.sprite(p.x, L.top, 'traders', `${id}_idle_0`).setOrigin(0.5, 1).setFlipX(p.flip).play(`${id}_idle`);
    }
    // the stalls' counters stand in front of them; the windows and lamps come on when it gets dark
    this.add.image(-HOME_X, 0, 'street-counters').setOrigin(0).setDepth(0.9);
    // (once on the wall, once faintly over the night itself, so they shine through it)
    this.lights = [0.95, 20.1].map((z) => this.add.image(-HOME_X, 0, 'street-lights').setOrigin(0).setDepth(z).setAlpha(0));
    const start = this.centreOf('home');
    this.mole = this.add.sprite(start.x, start.y, 'mortimer', 'idle_0').setOrigin(0.52, 0.7).setDepth(10).play('idle');
    this.makeVisitor();
    // a secret is soil until your rabbit walks in
    this.covers = {};
    for (const s of LEVEL.secrets) {
      if (s.cover === false) continue;
      // the secret and a cell round it, as the level looks with the secret filled in
      const [c0, r0, c1, r1] = [s.area[0] - 1, s.area[1] - 1, s.area[2] + 1, s.area[3] + 1];
      const x = c0 * T, y = L.rowTop(r0), w = (c1 - c0 + 1) * T, h = (r1 - r0 + 1) * T;
      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      const ctx = c.getContext('2d');
      ctx.drawImage(art.hidden, x, y, w, h, 0, 0, w, h);
      // a hairline crack in each false wall, for sharp eyes
      ctx.fillStyle = 'rgba(27,20,35,0.5)';
      for (let r = r0; r <= r1; r++) for (let k = c0; k <= c1; k++) {
        if (MAP[r]?.[k] !== '?') continue;
        const bx = (k - c0) * T, by = (r - r0) * T;
        ctx.fillRect(bx + 3, by + 1, 1, 2); ctx.fillRect(bx + 4, by + 3, 1, 2); ctx.fillRect(bx + 3, by + 5, 1, 2);
      }
      const img = this.add.image(x - HOME_X, y, this.textures.addCanvas(`cover-${s.id}`, c).key).setOrigin(0).setDepth(13);
      if (this.found.has(s.id)) img.setVisible(false);
      this.covers[s.id] = img;
    }
    this.indoor = new Indoor(this);
    this.indoor.setShop(this.shop);
    this.night = this.add.rectangle(0, 0, 320, 180, 0x1b1423, 1).setOrigin(0).setScrollFactor(0).setAlpha(0).setDepth(20);
    this.walk = true;
    this.setView(this.scale.width, this.scale.height);
    if (this.readyCb) this.readyCb();
  }

  // ---------- what stands behind the street ----------
  // Each layer follows the camera by less than the street does, so the town has depth; the clouds
  // also drift. A layer as wide as the world, set at -HOME_X * follow, covers every camera position.
  makeDepth() {
    this.far = [];
    for (const l of this.cache.json.get('parallax')?.layers || []) {
      // a drifting layer is two copies side by side, so it wraps without a gap
      for (let k = 0; k < (l.drift ? 2 : 1); k++) {
        this.far.push({ name: l.name, img: this.add.image(0, 0, `far-${l.name}`).setOrigin(0), follow: l.follow, drift: l.drift, k });
      }
    }
    // Christmas: the far roofs and hills wear snow too
    if (this.xmas) for (const f of this.far) {
      if (f.k || !['hills', 'roofs'].includes(f.name)) continue;
      f.img.setTexture(this.textures.addCanvas(`xmas-far-${f.name}`, snowify(this.textures.get(`far-${f.name}`).getSourceImage(), { depth: 2 })).key);
    }
    this.drifted = 0;
    this.placeDepth(0);
  }

  // less motion: the town moves as one with the street and the clouds hold still; the sky barely
  // moves anyway, so it keeps its own pace and the sun stays in the home view
  xmasOn() { return !!this.xmas; }

  placeDepth(dt) {
    if (!this.reduced) this.drifted += dt;
    for (const f of this.far) {
      const follow = this.reduced && f.follow > 0.1 ? 1 : f.follow;
      const w = f.img.width;
      const off = f.drift ? f.k * w - (Math.floor(this.drifted * f.drift) % w) : 0;
      f.img.setScrollFactor(follow, 1).setX(Math.round(off - HOME_X * follow));
    }
  }

  // ---------- the big market screen in town ----------
  makeScreen(L) {
    this.screenTex = this.textures.createCanvas('exchange', SCREEN.w, SCREEN.h);
    this.screenAt = { x: EXCHANGE_X - HOME_X, y: L.top - SCREEN.h };
    this.add.image(this.screenAt.x, this.screenAt.y, 'exchange').setOrigin(0).setDepth(1);
    this.mk = { rows: [], crawl: 'THE EXCHANGE OPENS SOON', x: 0, step: 0, since: 0 };
    this.paintMarket();
    // the crawl moves a pixel at a time; the screen shows the next good every few seconds
    this.time.addEvent({ delay: 90, loop: true, callback: () => {
      const m = this.mk;
      if (this.reduced) { m.x = 0; } else { m.x -= 1; if (m.x < -textWidth(m.crawl) - 4) m.x = SCREEN.sw - 2; }
      if (++m.since >= 33) { m.since = 0; m.step += 1; }
      this.paintMarket();
    } });
  }
  // ---------- Magpie & Sons ----------
  // The shopfront is only there when the game has a shop (state.shop). Its window shows the goods
  // still for sale at the game's own prices; the room inside is js/shop.js.
  makeShop(L) {
    const x = SHOP_X - HOME_X, y = L.top + 2 - 68;
    this.shop = null;
    this.indoors = false;
    this.shopTex = this.textures.createCanvas('shopwindow', 64, 68);
    this.shopParts = [
      this.add.image(x, y, this.xmas ? this.textures.addCanvas('xmas-shopfront', snowify(this.textures.get('shopfront').getSourceImage())).key : 'shopfront').setOrigin(0).setDepth(0.6),
      this.add.image(x, y, 'shopwindow').setOrigin(0).setDepth(0.8),
    ];
    this.shopGoods = [11, 23, 34].map((sx) => this.add.image(x + sx, y + 51, 'shopitems', 0).setOrigin(0.5, 1).setDepth(0.7));
    // what he has bought: the hat on his head, the plaque by his door
    this.hat = this.add.image(0, 0, 'shopitems', 0).setOrigin(0.5, 1).setDepth(10.5).setVisible(false);
    this.plaque = this.add.image(463 - HOME_X, L.top - 6, 'shopitems', 2).setOrigin(0.5, 1).setDepth(0.9).setVisible(false);
    this.shopPlace = { name: 'shop', x: SHOP_DOOR - HOME_X, y: 56, caption: 'MAGPIE & SONS, Fine Things for Moles. Go in: looking is free.' };
    this.setShop(null);
  }

  // shop: readShop(state), or null
  setShop(shop, announce = false) {
    const was = this.shop;
    this.shop = shop;
    for (const o of this.shopParts) o.setVisible(!!shop);
    const ctx = this.shopTex.context;
    ctx.clearRect(0, 0, 64, 68);
    const FRAME = { hat: 0, spectacles: 1, plaque: 2 };
    this.shopGoods.forEach((img, k) => {
      const it = shop?.items[k];
      img.setVisible(!!it && !it.owned && !it.soldOut && it.id in FRAME);
      if (!it) return;
      if (it.id in FRAME) img.setFrame(FRAME[it.id]);
      paintText(ctx, [11, 23, 34][k], 54, it.owned || it.soldOut ? '-' : shortPrice(it.price), '#ffe48f');
    });
    this.shopTex.refresh();
    this.plaque.setVisible(has(shop, 'plaque'));
    this.indoor?.setShop(shop);
    // wound back to before there was a shop: everybody is out on the street
    if (!shop && this.indoor?.id) this.indoor.leave(HOME_X);
    if (!shop && this.indoors) { this.indoors = false; const f = this.centreOf('shop'); this.mole.setPosition(f.x, f.y).setAlpha(1); }
    this.townPlaces = this.townPlaces.filter((p) => p.name !== 'shop');
    if (shop) this.townPlaces.push(this.shopPlace);
    if (announce && was && shop?.items.some((i) => i.owned && !has(was, i.id))) this.onPop(this.mole.x, this.mole.y - 24, 'Bought!', 'gold');
  }

  // your rabbit on the street by the shop door (with where the door is, for the button)
  atShopDoor() {
    const b = this.body;
    if (!this.shop || !b || this.indoor?.id || b.y > this.L.top + 2 || Math.abs(b.x - SHOP_DOOR) > 16) return null;
    return { x: SHOP_DOOR - HOME_X, y: this.L.top - 34 };
  }

  // who is in the shop just now: he goes in to stare; Bram walks over now and then, more when he has his eye on something
  inShop() { return { mole: this.indoors, bram: !!this.shop && this.errand.inside }; }

  // Bram on his way between his stall and the shop (js/errand.js)
  bramStep(dt, time) {
    const e = this.errand, tr = this.traders.bram;
    const want = this.shop && offToShop(Date.now(), !!this.shop.rival) ? 'shop' : 'stall';
    const away = !e.home;
    e.step(dt, { want, held: this.held === 'bram', customer: this.place === 'bram', snap: this.reduced || !this.shop });
    tr.setVisible(!e.inside);
    if (e.home) {
      if (away) tr.setPosition(e.stall, this.L.top).setDepth(0).setFlipX(TRADER_AT.bram.flip);
      return;
    }
    tr.setPosition(Math.round(e.x), this.L.top - (e.flip === null ? 0 : Math.floor(time / 160) % 2)).setDepth(e.front ? 8 : 0);
    if (e.flip !== null) tr.setFlipX(e.flip);
  }

  // Mortimer is at the stall: a deal waits until Bram is behind the counter again
  async bramBack(gen) {
    for (let k = 0; k < 60 && !this.errand.home; k++) {
      if (!k) this.mole.play('idle', true);
      await this.later(100);
      if (gen !== this.gen) return;
    }
  }

  // every frame: who is visible on the street, and the hat riding on his head
  shopStep(dt, time) {
    this.bramStep(dt, time);
    const anim = this.mole.anims.currentAnim?.key || 'idle';
    // his moves say frame by frame where his head is (null: no room for a hat)
    const moving = this.mole.texture.key === 'moves';
    const head = moving ? this.moves.meta.hat[this.mole.frame.name] : [0, /^(sleep|sulk|dig)$/.test(anim) ? 2 : 0];
    const worn = has(this.shop, 'hat') && this.mole.alpha > 0.5 && !!head && (moving || !/^(carry|celebrate)$/.test(anim));
    this.hat.setVisible(worn);
    if (worn) this.hat.setPosition(Math.round(this.mole.x + (this.mole.flipX ? -4 - head[0] : 3 + head[0])), Math.round(this.mole.y - 7 + head[1]));
  }

  // His post box (Jonathan 12 Dec): a little box on a post beside his front door. He walks there to collect his
  // post (the "po" action). The flag goes up while letters are waiting (the ledger's post_waiting count).
  makePostBox(L) {
    const x = POST_X - HOME_X, y = L.top;
    const g = this.add.graphics().setDepth(1);
    g.fillStyle(0x5e3a2e, 1).fillRect(x - 1, y - 10, 2, 10);               // the post
    g.fillStyle(0x1b1423, 1).fillRect(x - 6, y - 18, 13, 9);               // outline
    g.fillStyle(0xa8384a, 1).fillRect(x - 5, y - 17, 11, 7);               // the box, berry red
    g.fillStyle(0xd9533b, 1).fillRect(x - 5, y - 17, 11, 2);
    g.fillStyle(0x1b1423, 1).fillRect(x - 2, y - 14, 5, 1);                // the slot
    this.postFlag = this.add.rectangle(x + 7, y - 20, 3, 5, 0xf0b13b).setOrigin(0.5, 0).setDepth(1).setVisible(false);
    this.sights.push({ name: 'post_box', x, y: y - 12, caption: 'His post box. Letters from strangers pile up here until he feels like collecting them. The flag is up when there is post.' });
  }
  setPostWaiting(n) { this.postFlag?.setVisible(n > 0); }

  // Rare goods (CR-22, Jonathan 12 Dec: shelf + held value + commissions). His curios sit on a little
  // wall shelf over the bed, one spot each; an order from a trader is pinned beside the Exchange screen.
  makeCurios(L) {
    const floor = L.rowTop(LEVEL.home.floor);
    const x0 = CURIO_SHELF.x - HOME_X, y = floor - CURIO_SHELF.up;
    const g = this.add.graphics().setDepth(1);
    g.fillStyle(0x6b4a2b, 1).fillRect(x0, y, CURIO_SHELF.w, 2);
    g.fillStyle(0xd9b26f, 1).fillRect(x0, y, CURIO_SHELF.w, 1);
    g.fillStyle(0x4a3220, 1).fillRect(x0 + 3, y + 2, 1, 3).fillRect(x0 + CURIO_SHELF.w - 4, y + 2, 1, 3);
    this.curios = {};
    CURIOS.forEach((good, k) => {
      this.curios[good] = this.add.image(x0 + 1 + k * 10, y, 'upper-curios', this.curioFrame(good)).setOrigin(0, 1).setDepth(1).setVisible(false);
    });
    this.sights.push({ name: 'curio_shelf', x: CURIO_SHELF.x + CURIO_SHELF.w / 2, y: y + 6, caption: 'His curio shelf. Empty, for now. A fossil, a crystal, a trinket or a jewel would look splendid here.' });
    // the order notice, pinned to the Exchange screen's left post
    const nx = EXCHANGE_X - HOME_X + 1, ny = L.top - 27;
    this.notice = this.add.container(nx, ny).setDepth(1).setVisible(false);
    const paper = this.add.graphics();
    paper.fillStyle(0x1b1423, 1).fillRect(-1, -1, 16, 17);
    paper.fillStyle(0xf4ecd6, 1).fillRect(0, 0, 14, 15);
    paper.fillStyle(0xa8384a, 1).fillRect(6, 0, 2, 2);     // the pin
    this.noticeIcon = this.add.image(2, 4, 'upper-curios', this.curioFrame('jewel')).setOrigin(0);
    this.notice.add([paper, this.noticeIcon]);
    this.wantedPlace = { name: 'wanted', x: nx + 7, y: 56, caption: '' };
  }

  // Art draws them at shelf size: a scaled-down picture shimmers at its edges when the camera moves
  curioFrame(good) { return this.cache.json.get('upper_meta').curios.names.indexOf(good); }

  // shelf: {good: count}; commission: null or {trader, good, pay, due_tick, reason}
  setCurios(shelf, commission, announce = false) {
    const held = shelf && typeof shelf === 'object' ? shelf : {};
    const was = this.curioHeld || {};
    this.curioHeld = { ...held };
    for (const good of CURIOS) {
      const n = Number(held[good]) || 0;
      const img = this.curios[good];
      img.setVisible(n > 0);
      if (announce && n > (Number(was[good]) || 0) && n > 0) {
        img.baseY ??= img.y;
        this.tweens.add({ targets: img, y: img.baseY - 3, duration: 160, yoyo: true, repeat: 2, onComplete: () => img.setY(img.baseY) });
        this.onPop(img.x + 5, img.baseY - 12, 'On the shelf!', 'gold');
      }
    }
    const sight = this.sights.find((p) => p.name === 'curio_shelf');
    const have = CURIOS.filter((g) => held[g] > 0);
    if (sight) {
      sight.caption = have.length
        ? `His curio shelf: ${have.map((g) => (held[g] > 1 ? `${held[g]} ${g}s` : `a ${g}`)).join(', ')}. ${have.map((g) => CURIO_DOES[g]).join(' ')}`
        : 'His curio shelf. Empty, for now. A fossil, a crystal, a trinket or a jewel would look splendid here.';
    }
    const open = commission && typeof commission === 'object' && CURIOS.includes(commission.good);
    this.notice.setVisible(!!open);
    this.townPlaces = this.townPlaces.filter((p) => p.name !== 'wanted');
    if (open) {
      this.noticeIcon.setFrame(this.curioFrame(commission.good));
      const who = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole' }[commission.trader] || commission.trader;
      const due = Number.isFinite(commission.due_tick) ? tickTime(commission.due_tick) : null;
      this.wantedPlace.caption = `WANTED: one ${commission.good}, for ${who}. Pays ${commission.pay} coins${due ? ` by ${due}` : ''}. ${commission.reason ? `"${commission.reason}"` : ''}`.trim();
      this.townPlaces.push(this.wantedPlace);
    }
  }

  paintMarket() {
    paintScreen(this.screenTex.context, this.mk.rows, this.mk.step, this.mk.crawl, this.mk.x);
    this.screenTex.refresh();
  }
  setMarket(rows, lines) {
    this.mk.rows = rows;
    const crawl = (lines || []).join('  +  ');
    if (crawl !== this.mk.crawl) { this.mk.crawl = crawl || 'NO NEWS. SUSPICIOUS.'; this.mk.x = SCREEN.sw - 2; }
    this.paintMarket();
  }
  // a click on the screen itself (screen-relative x, world y), not the posts
  screenHit(x, y) {
    if (!this.screenAt) return false;
    x += this.camX();
    const sx = this.screenAt.x, sy = this.screenAt.y;
    return x >= sx && x < sx + SCREEN.w && y >= sy && y < sy + SCREEN.sy + SCREEN.sh + 3;
  }

  // ---------- control ----------
  setSpeed(s) {
    this.speed = s;
    this.time.timeScale = s;
    this.tweens.timeScale = s;
    this.anims.globalTimeScale = s;
    // your rabbit runs on real time, whatever the replay speed
    this.visitor?.anims && (this.visitor.anims.timeScale = 1 / s);
  }

  cancel() {
    this.gen += 1;
    this.tweens.getTweensOf(this.mole).forEach((t) => t.stop());
    for (const t of this.tweens.getTweens()) if (!t.persist && t.targets?.[0] !== this.visitor) t.stop();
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

  // ---------- places ----------
  // where each of his places is (feet, our x)
  feetOf(place) {
    const L = this.L;
    const at = (c, r) => ({ x: L.mid(c) - HOME_X, y: L.rowTop(r) });
    if (LEVEL.places[place]) return at(LEVEL.places[place].c, LEVEL.places[place].r);
    if (place === 'post') return { x: POST_X - HOME_X - 10, y: L.top };
    if (STALL[place]) return { x: STALL[place], y: L.top };
    if (place === 'shop') return { x: SHOP_DOOR - HOME_X, y: L.top };
    const m = /^dig(\d)$/.exec(place);
    if (m && LEVEL.digs[m[1]]) { const d = LEVEL.digs[m[1]]; return { x: L.faceX(m[1]) + 5 - HOME_X, y: L.rowTop(d.r) }; }
    return at(LEVEL.places.home.c, LEVEL.places.home.r);
  }

  centreOf(place) { const f = this.feetOf(place); return { x: f.x, y: f.y - FEET }; }

  nav(who) {
    if (who === 'mole') return (this.moleNav ??= navGraph(this.L, MOLE));
    return (this.rabbitNav ??= navGraph(this.L, RABBIT));
  }

  // the open book covers the right (or, on a phone, the foot) of the view: r and b in world pixels. What
  // the camera follows then sits in the middle of what is left.
  setInset(r, b) {
    this.inset = { r: Math.round(r), b: Math.round(b) };
    this.setView(this.scale.width, this.scale.height);
  }

  // the view can be wider and taller than the map: sky above, bedrock below
  setView(w, h) {
    const b = this.worldBounds;
    const top = Math.max(0, Math.floor((h - b.h) / 2));
    const cam = this.cameras.main;
    // under an open book the view may run past the edge of the map: nobody sees that part
    const [x, y, bw, bh] = this.indoor?.view ? this.indoor.bounds(w, h) : [b.x, -top, b.w, Math.max(b.h, h)];
    cam.setBounds(x, y, bw + this.inset.r, bh + this.inset.b);
    this.night?.setSize(w, h);
  }
  camY() { return this.cameras.main.scrollY; }
  camX() { return this.cameras.main.scrollX; }

  // digs per layer so far: each one pushes that layer's tunnel a pixel further west
  setDigs(counts) {
    let changed = false;
    for (const k of [1, 2, 3]) {
      if (!this.L.setDug(k, counts[k] || 0)) continue;
      changed = true;
      const d = LEVEL.digs[k];
      this.art.repaint(0, this.L.rowTop(d.r - d.rows - 1), d.c * T + 8, this.L.rowTop(d.r) + 2);
    }
    if (!changed) return;
    this.levelTex.refresh();
    this.moleNav = null;
    this.rabbitNav = null;
    // scrubbing back can fill in a tunnel your rabbit is standing in: pop it out to the nearest floor
    const b = this.indoor?.id ? this.indoor.street : this.body;
    if (b && this.overlapsSoil(b)) {
      const k = nearestNode(this.nav('rabbit'), b.x, b.y);
      if (k !== null) { const n = this.nav('rabbit').unkey(k); b.x = this.L.mid(n.c); b.y = this.L.rowTop(n.f); b.vx = b.vy = 0; }
    }
  }

  overlapsSoil(b) {
    const L = this.L;
    for (let r = L.row(b.y - b.h + 0.5); r <= L.row(b.y - 0.5); r++) for (let c = L.col(b.x - b.w / 2 + 0.5); c <= L.col(b.x + b.w / 2 - 0.5); c++) if (L.solid(c, r)) return true;
    return false;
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

  // over his head, and over whatever he holds up there (a bone, a jewel, an idea)
  molePos() {
    const top = this.mole.texture.key === 'moves' ? this.moves.meta.top[this.mole.anims.currentAnim?.key] ?? 14 : 14;
    return { x: this.mole.x, y: this.mole.y - Math.max(12, 25 - top) };
  }

  // ---------- state without animation (scrubbing, first frame) ----------
  setHour(hour, animate = true) {
    let a = 0;
    if (hour >= 21 || hour <= 4) a = 0.45;
    else if (hour >= 19 || hour <= 5) a = 0.25;
    // night falls on the street; underground the lamps are always lit, so it fades with depth (update)
    this.dark ??= { a: 0 };
    if (animate && !this.reduced) this.tweens.add({ targets: this.dark, a, duration: 800 });
    else this.dark.a = a;
  }

  snapTo(t) {
    this.cancel();
    const place = placeFor(t);
    const end = this.centreOf(place);
    this.place = place;
    this.indoors = place === 'shop' && !!this.shop;
    this.mole.setPosition(end.x, end.y).setRotation(0).setAlpha(1);
    this.mole.setFlipX((FACING[place] || 1) < 0);
    if (this.indoors) this.indoor.molePut(this.indoor.moleSpot());
    this.crack.setAlpha(0);
    for (const tr of Object.values(this.traders)) tr.play(`${tr.frame.name.split('_')[0]}_idle`, true);
    this.setHour(t.tick % 24, false);
    this.rest(t, place);
  }

  // what he does while nothing happens: keep working, sleep, or wear his feeling
  rest(t, place) {
    const a = t.action?.action;
    const loop = { write: 'write', draw: 'draw', build_page: 'build', rest: 'sleep', read: 'read' }[a];
    if (this.indoors && this.shop?.wish) return this.mole.play('gaze', true);
    // his book is read by the shelf; anywhere else he has put it down
    if (t.accepted && loop && (loop !== 'read' || place === 'shelf')) return this.mole.play(loop, true);
    const face = t.face || 'idle';
    if (face !== 'idle' && !['dig1', 'dig2', 'dig3'].includes(place)) {
      this.mole.setFlipX(false);
      return this.mole.play(face, true);
    }
    this.mole.play('idle', true);
  }

  // ---------- between ticks: live, a tick comes every few minutes. He keeps at what he was doing
  // (writing, drawing, sleeping loop on their own); idle at home, he potters about his rooms.
  // Only looks: nothing here is a ledger action, and the next tick starts from wherever he is.
  async potter(t) {
    const a = t?.action?.action;
    if (t?.accepted && ['write', 'draw', 'build_page', 'rest', 'read'].includes(a)) return false;
    const home = ['home', 'bed', 'shelf', 'desk'];
    const gen = this.gen;
    // out at a dig face or a stall with nothing left to do there: he heads home
    // with a wish, he sometimes wanders off to press his nose against it (looks only)
    const next = this.shop?.wish && home.includes(this.place) && Math.random() < 0.2 ? 'shop'
      : !home.includes(this.place) ? 'home'
      : home.filter((p) => p !== this.place && p !== 'bed')[Math.floor(Math.random() * 2)] || 'home';
    try {
      await this.step(this.goTo(next, false), gen);
      this.rest(t, next);
      return true;
    } catch (e) {
      if (!(e instanceof Cancelled)) throw e;
      return false;
    }
  }

  // a little habit on the spot: he polishes his spectacles, counts his coins, snores (js/habits.js). Looks only.
  async habit(t) {
    if (this.reduced || !this.moves) return false;
    const gen = this.gen;
    const name = pickHabit(t, this.place, this.lastHabit);
    this.lastHabit = name;
    try {
      this.mole.play(name);
      await this.step(this.later(habitMs(name, this.moves.animations[name])), gen);
      this.rest(t, this.place);
      return true;
    } catch (e) {
      if (!(e instanceof Cancelled)) throw e;
      return false;
    }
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
          this.mole.play('bonk');
          await S(this.later(1700));
          this.crack.setAlpha(0);
        } else {
          const found = goodsIn(t.result);
          if (found.length) {
            await S(this.showGoods(found));
            if (ev === 'found_rare') {
              const best = bestFind(found);
              this.mole.play(best ? `treasure_${best}` : 'celebrate');
              await S(this.later(best ? 1700 : 700));
            }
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
        this.mole.play('haggle');
        await S(this.later(1600));
        await S(this.showGoods([{ good: act.good, qty: act.qty }], a === 'sell' ? 'give' : 'take'));
        const dc = t.deltas?.coins ?? 0;
        if (dc) this.pop(`${dc > 0 ? '+' : ''}${dc}c`, dc > 0 ? 'gold' : 'bad');
        if (tr) tr.play(`${act.trader}_idle`);
        const joy = t.deltas?.joy ?? 0;
        if (ev === 'sold_at_loss' || joy < 0) { this.mole.play('sulk'); await S(this.later(1200)); }
        else if (joy > 0) { this.mole.play('celebrate'); await S(this.later(700)); }
        else await S(this.later(500));
      } else if (a === 'fill' && this.traders[orderTrader(t.result)]) {
        const who = orderTrader(t.result);
        await S(this.goTo(who, true));
        this.traders[who].play(`${who}_talk`);
        this.mole.play('idle');
        const good = /^Brought the (\w+)/.exec(t.result)[1];
        await S(this.showGoods([{ good, qty: 1 }], 'give'));
        this.pop(`+${t.deltas?.coins ?? 0}c`, 'gold');
        this.traders[who].play(`${who}_idle`);
        this.mole.play('celebrate');
        await S(this.later(900));
      } else if (a === 'post') {
        await S(this.goTo('post', false));
        this.mole.play('letter');
        await S(this.later(4200));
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
        this.pop(`+${Math.max(0, t.deltas?.fullness ?? 0)} belly`, 'pink');
        await S(this.later(500));
      } else if (a === 'rest') {
        await S(this.goTo('home', false));
        this.mole.play('sleep');
        await S(this.later(1200));
        this.pop(`+${Math.max(0, t.deltas?.energy ?? 0)} puff`, 'gold');
        await S(this.later(800));
      } else if (a === 'write' || a === 'draw' || a === 'build_page') {
        await S(this.goTo('desk', false));
        this.mole.play(a === 'build_page' ? 'build' : a);
        await S(this.later(1600));
        if (ev === 'project_milestone') {
          this.mole.play('celebrate');
          this.pop('milestone!', 'gold');
          await S(this.later(900));
        } else if (ev === 'project_done') {
          this.mole.play('dance');
          this.pop('finished!', 'gold');
          await S(this.later(2400));
        }
      } else if (a === 'jar') {
        await S(this.goTo('shop', false));
        await S(this.later(900));
        if (this.indoors) await S(this.indoor.moleWalk(this.indoor.room?.counter ?? 298, t.event !== 'jar_taken'));
        const said = { jar_bought: ['bought!', 'gold'], jar_taken: ['jar raided', 'bad'], jar_let_go: ['never wanted it', 'muted'] }[t.event] || ['into the jar', 'gold'];
        this.pop(...said);
        await S(this.later(1800));
        if (this.indoors) { await S(this.indoor.moleWalk(this.indoor.moleSpot())); this.mole.setFlipX(false); }
      } else if (a === 'bone') {
        await this.playBone(S, t);
      } else if (a === 'bottle') {
        await this.playBottle(S);
      } else if (a === 'read') {
        await S(this.goTo('shelf', false));
        this.mole.setFlipX(true);   // away from the bed, so the book stands clear
        this.mole.play('read');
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

  // ---------- the deep places: the Fossil Dig and the Deep Stream (js/deepview.js) ----------
  // d = deriveDeep(...): bones, sold, fetched, bottle, lastFetched
  setDeep(d, announce = false) {
    const stream = this.sights.find((q) => q.name === 'stream');
    const caption = this.deep.set(d, announce);
    if (stream) stream.caption = caption;
  }

  // he sets a fossil into the skeleton, or fishes the bottle out: the walk is ordinary, this is what he does there
  async playBone(S, t) {
    await S(this.goTo('fossil', false));
    this.mole.setFlipX(false);
    this.mole.play('set_bone');
    await S(this.later(1900));
    this.deep.reveal();
    await S(this.later(900));
    const done = t.event === 'skeleton_done', sold = t.event === 'skeleton_sold';
    this.mole.play(done || sold ? 'celebrate' : 'idle');
    const d = this.deep.shown;
    this.pop(sold ? `+${t.deltas?.coins ?? 4000}c` : done ? 'it stands!' : d ? `bone ${d.bones} of ${d.need}` : 'bone set', 'gold');
    await S(this.later(done || sold ? 1500 : 900));
  }

  async playBottle(S) {
    await S(this.goTo('bank', false));
    this.mole.setFlipX(false);
    this.mole.play('fish');
    await S(this.later(3300));
    const b = this.deep.bottle;
    if (b.visible) {
      this.deep.carried = true;
      b.setDepth(10.2);
      try {
        this.mole.play('haul');
        await S(this.tween({ targets: b, x: this.mole.x + 12, y: this.mole.y + 2, rotation: -0.3, duration: 700, ease: 'Sine.easeOut' }));
        this.pop('a bottle!', 'gold');
        this.mole.play('idle');
        await S(this.later(900));
      } finally { b.setDepth(1.5); }
    }
    this.deep.shelve();
    // there is a page in it: he reads it on the spot (the letter, without its envelope)
    this.mole.play({ key: 'letter', startFrame: 6 });
    await S(this.later(2700));
  }

  // ---------- your rabbit: a tourist only you can see. It never touches the run. ----------
  makeVisitor() {
    const s = LEVEL.spawn;
    this.body = makeBody(s.x, s.y);
    this.visitor = this.add.sprite(s.x - HOME_X, s.y, 'visitor', 'visitor_idle_0').setOrigin(0.5, 1).setDepth(9);
    if (this.anims.exists('visitor_idle')) this.visitor.play('visitor_idle');
    this.vState = { keys: {}, pressed: {}, auto: null, chase: false, chaseAt: 0, anim: 'idle', squash: 0 };
  }

  // a key that does something the moment it goes down (jump, grab a ladder)
  press(what) { this.vState.pressed[what] = true; }
  jump() { this.press('jump'); }

  // what the rabbit is standing next to: a place in town, a sight underground, a secret it is in
  nearPlace() {
    if (this.indoor?.id) return this.indoor.nearPlace();
    const b = this.body;
    const x = b.x - HOME_X, y = b.y;
    let best = null;
    if (y <= this.L.top + 2) {
      for (const p of this.townPlaces) {
        const d = Math.abs(p.x - x);
        if (d < 16 && (!best || d < best.d)) best = { ...p, d };
      }
    }
    for (const p of this.sights) {
      const d = Math.hypot(Math.max(0, Math.abs(p.x - x) - (p.w || 0)), (p.y - y) * 1.5);
      if (d < 26 && (!best || d < best.d)) best = { ...p, d };
    }
    const s = this.secretAt(b);
    if (s && this.found.has(s.id)) best = { ...s, d: 0 };
    return best;
  }

  // the neighbour your rabbit is standing beside, with its screen position (for the Talk button)
  nearNeighbour() {
    if (this.indoor?.id) return this.indoor.neighbour();
    const b = this.body;
    if (!b || b.y > this.L.top + 2) return null;
    const x = b.x - HOME_X;
    // the nearest one; whoever you are talking to keeps you, also when Bram walks past
    const near = Object.entries(this.traders).filter(([, tr]) => tr.visible && Math.abs(tr.x - x) < 40)
      .sort((p, q) => (q[0] === this.held) - (p[0] === this.held) || Math.abs(p[1].x - x) - Math.abs(q[1].x - x));
    if (!near.length) return null;
    const [id, tr] = near[0];
    return { id, x: tr.x, y: tr.y - 24 };   // just over the head, so the sign leaves the stall's own board readable
  }

  // while you talk, a neighbour turns to your rabbit, and opens their mouth when it is their turn. Looks only:
  // a deal with Mortimer plays its own pictures over this.
  neighbourFaces(id, on) {
    this.held = on ? id : null;
    const tr = this.indoor?.id ? null : this.traders[id];
    if (tr) tr.setFlipX(on ? this.visitor.x < tr.x : TRADER_AT[id].flip);
  }

  neighbourSpeaks(id, on) {
    const tr = this.indoor?.id ? null : this.traders[id];
    if (tr) tr.play(`${id}_${on ? 'talk' : 'idle'}`, true);
  }

  secretAt(b) {
    const c = this.L.col(b.x), r = this.L.row(b.y - 4);
    return LEVEL.secrets.find((s) => c >= s.area[0] && c <= s.area[2] && r >= s.area[1] && r <= s.area[3]);
  }

  homeFeet() { return this.feetOf('home'); }
  visitorPos() { return { x: this.visitor.x, y: this.visitor.y - 16 }; }
  moleFeet() { return { x: this.mole.x, y: this.mole.y + FEET }; }
  // for the map, which only knows the town: somebody indoors is at that door
  moleMapFeet() { return this.indoors ? this.feetOf('shop') : this.moleFeet(); }
  moleMapPos() { return this.indoors ? this.centreOf('shop') : this.molePos(); }

  // ---------- through a door ----------
  enterShop() { if (!this.indoor.enter(HOME_X)) return false; this.settle(); return true; }
  leaveRoom() { return this.indoor.leave(HOME_X); }
  secretCount() { return { found: this.found.size, of: LEVEL.secrets.length }; }

  // click or tap (screen-relative x, world y): the rabbit makes its own way there
  visitorTo(x, y) {
    x += this.camX();
    this.reading = false;
    this.enterWhenThere = false;
    // a tap on your rabbit: a whole jump, as if the key were held (a phone has no jump button)
    if (Math.abs(x - this.visitor.x) < 10 && y > this.visitor.y - 20 && y < this.visitor.y + 2) { this.hopUntil = this.time.now + 300; this.jump(); return; }
    // indoors, a tap on the door walks you out of it (a phone has no arrow buttons)
    if (this.indoor.id && x < ROOM_X + 44 && y > 120 && y <= this.indoor.room.floor + 24) {
      this.vState.chase = false;
      this.indoor.away = true;
      this.visitorGo(ROOM_X + 10, this.indoor.room.floor);
      return;
    }
    // a tap on the shop itself: walk to its door and go in
    if (!this.indoor.id && this.shop && x >= SHOP_X - HOME_X && x < SHOP_X - HOME_X + 64 && y > this.L.top - 56 && y <= this.L.top + 4) {
      this.vState.chase = false;
      this.lookAt = null;
      if (this.atShopDoor()) this.onDoor(() => this.enterShop());
      else this.enterWhenThere = this.visitorGo(SHOP_DOOR - HOME_X, this.L.top);
      return;
    }
    this.vState.chase = false;
    this.visitorGo(x, y);
    this.lookAt = null;
  }

  // send your rabbit somewhere (world pixels, our x), e.g. to Mortimer
  visitorGo(x, y) {
    const G = this.indoor.nav();
    const b = this.body;
    const from = nearestNode(G, b.x, b.y);
    const to = nearestNode(G, x - this.indoor.originX(HOME_X), y);
    const steps = route(G, from, to);
    if (!steps) return false;
    this.vState.auto = { list: moves(G, { x: b.x, y: b.y }, steps), i: 0, t: 0 };
    return true;
  }

  // repaint the notice's second line with the rent as it is now (3x5 pixel digits in Art's brick red)
  setRent(n) {
    if (!Number.isFinite(n) || n === this.rentShown || !this.rentCanvas) return;
    this.rentShown = n;
    const x = this.rentCanvas.getContext('2d');
    x.fillStyle = '#2a2338'; x.fillRect(0, 0, 23, 7);
    x.fillStyle = '#d9533b';
    let cx = 2;
    for (const ch of `${Math.round(n)}c!`) {
      const g = RENT_FONT[ch]; if (!g) continue;
      g.forEach((row, ry) => [...row].forEach((c, rx) => { if (c === '#') x.fillRect(cx + rx, 1 + ry, 1, 1); }));
      cx += ch === '!' ? 2 : 4;
    }
    this.rentTex.refresh();
    this.rentImg.setVisible(true);
  }

  // walk to Mortimer and keep after him if he moves on, until you take the keys again
  chaseMole() { this.vState.chase = true; this.vState.chaseAt = 0; }

  look(p) { this.lookAt = p; }

  // one move of the rabbit's own walking: along, up a ladder, or a hop on an arc
  autoStep(dt) {
    const v = this.vState, b = this.body, L = this.indoor.level();
    const a = v.auto;
    const m = a.list[a.i];
    if (!m) { v.auto = null; this.settle(); return; }
    const dx = m.to.x - m.from.x, dy = m.to.y - m.from.y;
    const dist = Math.hypot(dx, dy);
    const arc = m.type === 'jump' || m.type === 'bounce' || m.type === 'fall' || m.type === 'step';
    const dur = arc ? 0.22 + Math.abs(dx) / 260 + Math.sqrt(Math.abs(dy)) / 22 : dist / (m.type === 'climb' ? 66 : m.type === 'swim' ? 50 : 92);
    a.t += dt;
    const f = Math.min(1, dur ? a.t / dur : 1);
    b.x = m.from.x + dx * f;
    if (arc) {
      const peak = Math.min(m.from.y, m.to.y) - (m.type === 'fall' ? 2 : m.type === 'bounce' ? 14 : 8);
      const q = 1 - f;
      b.y = q * q * m.from.y + 2 * q * f * peak + f * f * m.to.y;
    } else b.y = m.from.y + dy * f;
    if (Math.abs(dx) > 0.5) b.face = Math.sign(dx);
    b.climbing = m.type === 'climb';
    b.ground = !arc && !b.climbing;
    b.wet = m.type === 'swim';
    b.vx = arc || b.climbing ? 0 : Math.sign(dx) * 80;
    if (f >= 1) {
      a.i += 1; a.t = 0;
      if (arc && m.type !== 'fall') v.squash = -0.18;
      if (a.i >= a.list.length) { v.auto = null; this.settle(); }
    }
  }

  // after walking itself somewhere: standing, hanging on a ladder or swimming, as the place says
  settle() {
    const b = this.body, L = this.indoor.level();
    b.vx = 0; b.vy = 0;
    const c = L.col(b.x), r = L.row(b.y);
    b.wet = L.water(c, L.row(b.y - 3));
    b.ground = L.support(c, r) && !b.wet;
    b.climbing = !b.ground && !b.wet && (L.climb(c, L.row(b.y - 1)) || L.climb(c, r));
  }

  update(time, delta) {
    if (!this.body || !this.indoor) return;
    const v = this.vState, k = v.keys;
    // Up at a door goes through it
    if (v.pressed.up && this.atShopDoor()) { v.pressed = {}; k.up = false; this.onDoor(() => this.enterShop()); }
    else if (v.pressed.up && this.indoor.id && Math.abs(this.body.x - this.indoor.room.door) <= 16) { v.pressed = {}; k.up = false; this.onDoor(() => this.leaveRoom()); }
    const b = this.body;
    const dt = Math.min(delta, 50) / 1000;
    this.placeDepth(dt);
    if (this.xmasFx) { this.xmasFx.setReduced(this.reduced); this.xmasFx.update(dt, this.lights[1].alpha / 0.4); }
    this.deep.update(time);
    this.upper.update(time);
    this.shopStep(dt, time);
    const keyed = k.left || k.right || k.up || k.down || k.jump || v.pressed.jump || v.pressed.up;
    if (keyed) this.reading = false;
    if (keyed && (v.auto || v.chase)) { v.auto = null; v.chase = false; this.enterWhenThere = false; this.settle(); }
    if (v.chase && time > v.chaseAt) {
      v.chaseAt = time + 700;
      const inside = !!this.indoor.id;
      if (inside === this.indoors) {
        const m = this.moleFeet();
        // it stops beside him, not on top of him: two animals to look at, not one
        const dx = b.x - (m.x - this.indoor.originX(HOME_X)), far = Math.hypot(dx, m.y - b.y);
        if (far > 34 || (far < 14 && !v.auto)) this.visitorGo(m.x + (dx < 0 ? -24 : 24), m.y);
      } else if (this.indoors) {
        // he is in the shop and you are not: go to its door, and in
        if (this.atShopDoor()) this.onDoor(() => this.enterShop());
        else this.visitorGo(SHOP_DOOR - HOME_X, this.L.top);
      } else this.visitorGo(this.indoor.originX(HOME_X) + this.indoor.room.door - 4, this.indoor.room.floor);
    }
    let ev = {};
    const was = { x: b.x, y: b.y, ground: b.ground };
    if (v.auto) this.autoStep(dt);
    else ev = stepBody(this.indoor.level(), b, { ...k, jump: k.jump || time < this.hopUntil, jumpPressed: !!v.pressed.jump, upPressed: !!v.pressed.up }, dt);
    v.pressed = {};
    if (this.enterWhenThere && !v.auto) { this.enterWhenThere = false; if (this.atShopDoor()) this.onDoor(() => this.enterShop()); }
    // you walked out of the door
    if (this.indoor.atExit()) { this.onDoor(() => this.leaveRoom()); this.indoor.away = false; }
    // a little squash and stretch, dust when landing, a splash, a boing
    if (ev.jumped) v.squash = 0.22;
    if (ev.landed) { v.squash = -0.25; this.puff(b.x + this.indoor.originX(HOME_X), b.y, [0xc07a42, 0xe6b876, 0x8c5234]); }
    if (ev.bounced) { v.squash = 0.35; this.boing(); }
    if (ev.splashed) this.puff(b.x + this.indoor.originX(HOME_X), b.y - 6, [0x8fe0d4, 0xf4ecd6, 0x5c8fca], -1);
    v.squash *= Math.pow(0.0005, dt);
    const s = v.squash;
    this.visitor.setScale(1 - s * 0.5, 1 + s);
    this.visitor.setPosition(Math.round(b.x + this.indoor.originX(HOME_X)), Math.round(b.y));
    this.visitor.setFlipX((b.face || 1) < 0);
    // which pose: running, in the air, climbing, still
    const movedY = Math.abs(b.y - was.y) > 0.05, movedX = Math.abs(b.x - was.x) > 0.05;
    const pose = b.climbing ? (movedY ? 'walk' : 'hang') : (!b.ground && !b.wet) ? 'air' : (movedX ? 'walk' : 'idle');
    if (pose !== v.anim) {
      v.anim = pose;
      if (pose === 'walk' && this.anims.exists('visitor_walk')) this.visitor.play('visitor_walk', true);
      else if (pose === 'idle' && this.anims.exists('visitor_idle')) this.visitor.play('visitor_idle', true);
      else { this.visitor.stop(); this.visitor.setFrame(pose === 'air' ? 'visitor_walk_1' : 'visitor_idle_0'); }
    }
    this.visitor.setAngle(b.wet && !b.ground ? Math.sin(time / 300) * 6 : 0);
    // a secret: the soil in front of it melts away
    const sec = this.indoor.id ? null : this.secretAt(b);
    if (sec && !this.found.has(sec.id)) this.discover(sec);
    const depth = this.camY() + this.scale.height / 2 - this.L.top;
    this.indoor.update(time, delta);
    const room = this.indoor.view;
    this.night.setAlpha((this.dark?.a ?? 0) * (room ? 0.3 : Math.max(0.15, Math.min(1, 1 - depth / 220))));
    this.lights.forEach((l, i) => l.setAlpha(Math.min(1, (this.dark?.a ?? 0) / 0.45) * (i ? 0.4 : 1)));
    const snap = this.indoor.snap;
    this.indoor.snap = false;
    // the camera stays on your rabbit (a little ahead of it), unless you are dragging the minimap's window
    if (room) {
      // indoors the floor stays low in the picture; climbing lifts the view a little
      const who = this.camOnMole ? this.mole : this.visitor;
      const floor = 184;
      // (with a box over the foot of the picture, the floor comes up to its edge)
      this.follow(who.x, floor - (this.inset.b ? 10 : 40) + Math.min(0, (this.camOnMole ? floor : who.y) - floor) * 0.5, delta, snap);
    } else if (this.lookAt !== null) this.follow(this.lookAt.x, this.lookAt.y, delta, true);
    // video mode: the camera rides with Mortimer, your rabbit is hidden
    else if (this.camOnMole) this.follow(this.mole.x, this.mole.y - 6, delta, snap);
    // the book is open: he stays in view beside it
    else if (this.reading) this.follow(this.mole.x, this.mole.y - 6, delta, snap);
    // keeping him company: both of them in the middle, so he is never under the logbook
    else if (v.chase && !v.auto) this.follow((this.visitor.x + this.mole.x) / 2, this.visitor.y - 10, delta, snap);
    // less motion: the camera sits still on the rabbit, no look-ahead to swing when you turn
    else this.follow(this.visitor.x + (this.reduced ? 0 : (b.face || 1) * 18), this.visitor.y - 10, delta, snap);
  }

  discover(s) {
    this.found.add(s.id);
    try { localStorage.setItem(SECRETS_KEY, JSON.stringify([...this.found])); } catch { /* private mode: it is only remembered for now */ }
    const cover = this.covers[s.id];
    if (cover) this.tweens.add({ targets: cover, alpha: 0, duration: this.reduced ? 1 : 600, onComplete: () => cover.setVisible(false), persist: false });
    paintMinimap(this.L, this.minimap, this.found);
    this.onSecret(s, this.found.size, LEVEL.secrets.length);
  }

  puff(x, y, colours, up = 1) {
    if (this.reduced) return;
    for (let i = 0; i < 7; i++) {
      const d = this.add.rectangle(x + (i - 3) * 1.5, y - 1, 1, 1, colours[i % colours.length]).setDepth(11);
      this.tweens.add({
        targets: d, x: d.x + (i - 3) * Phaser.Math.Between(2, 4), y: d.y - up * Phaser.Math.Between(2, 7), alpha: 0,
        duration: 380 / this.speed, onComplete: () => d.destroy(),
      });
    }
  }

  boing() {
    const b = this.body;
    this.onPop(b.x - HOME_X, b.y - 20, 'boing!', 'pink');
  }

  // keep the camera on (x, y): smoothly, more room below than above
  follow(x, y, delta, now = false) {
    const cam = this.cameras.main;
    const w = this.scale.width, h = this.scale.height;
    const b = cam.getBounds();
    const wantX = Math.max(b.x, Math.min(b.x + b.width - w, Math.round(x - (w - this.inset.r) / 2)));
    // over the book on a phone there is only a strip: his feet go near its lower edge, so all of him shows
    const seen = h - this.inset.b, at = this.inset.b ? Math.max(seen * 0.55, seen - 21) : h * 0.55;
    const wantY = Math.max(b.y, Math.min(b.y + b.height - h, Math.round(y - at)));
    const ease = (from, to, k) => (now || this.reduced || Math.abs(to - from) > 200 ? to : from + (to - from) * Math.min(1, delta / k));
    cam.scrollX = Math.round(ease(cam.scrollX, wantX, 140));
    cam.scrollY = Math.round(ease(cam.scrollY, wantY, 110));
  }

  // ---------- Mortimer: his way through the level, by the same cells ----------
  async goTo(place, carrying) {
    if (place === this.place) {
      // cut short on the doorstep last time: finish going in
      if (place === 'shop' && this.shop && !this.indoors) await this.indoor.moleIn(carrying);
      return;
    }
    const gen = this.gen;
    this.mole.setAlpha(1);
    if (this.indoors) await this.indoor.moleOut();
    if (gen !== this.gen) return;
    const G = this.nav('mole');
    const here = { x: this.mole.x + HOME_X, y: this.mole.y + FEET };
    const f = this.feetOf(place);
    const goal = { x: f.x + HOME_X, y: f.y };
    const steps = route(G, nearestNode(G, here.x, here.y), nearestNode(G, goal.x, goal.y)) || [];
    const list = moves(G, here, steps);
    const last = list.length ? list[list.length - 1].to : here;
    if (Math.abs(last.x - goal.x) > 0.5 || last.y !== goal.y) list.push({ type: 'walk', from: last, to: goal });
    this.place = place;
    // a long way (the deep layers) is walked briskly: at most about 4 s at 1x
    let total = 0;
    for (const m of list) total += Math.abs(m.to.x - m.from.x) + Math.abs(m.to.y - m.from.y);
    // a long way (down to layer 3) may hurry him a little, never past your rabbit's run
    const pace = Math.min(80, Math.max(WALK_PX_S, total / 14));
    const gait = carrying ? 'carry' : 'walk';
    this.mole.play(gait, true);
    for (const m of list) {
      if (gen !== this.gen) return;   // called off half way (a jump in time): whoever called it off has placed him
      const to = { x: m.to.x - HOME_X, y: m.to.y - FEET };
      const dx = to.x - this.mole.x, dy = to.y - this.mole.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 0.5) continue;
      if (this.reduced) { this.mole.setPosition(to.x, to.y); continue; }
      if (m.type === 'climb') {
        // hand over hand, his back to us
        this.mole.setPosition(to.x, this.mole.y).setFlipX(false).setRotation(0).play('climb', true);
        await this.tween({ targets: this.mole, y: to.y, duration: (Math.abs(dy) / (pace * 0.8)) * 1000 });
      } else if (m.type === 'walk' || m.type === 'swim') {
        this.mole.setRotation(0).setFlipX(dx < 0).play(gait, true);
        await this.tween({ targets: this.mole, x: to.x, y: to.y, duration: (dist / pace) * 1000 });
      } else {
        // a scramble up a step or a drop: a short hop
        // (a real one is a leap: paws out, ears back)
        const leap = !carrying && Math.abs(dy) > 10;
        this.mole.setRotation(0).setFlipX(dx < 0).play(leap ? 'hop' : gait, true);
        const top = Math.min(this.mole.y, to.y) - (dy < 0 ? 5 : 2);
        const x0 = this.mole.x, y0 = this.mole.y;
        const o = { t: 0 };
        await this.tween({
          targets: o, t: 1, duration: 160 + Math.abs(dy) * 6,
          onUpdate: () => { const q = 1 - o.t; this.mole.setPosition(x0 + dx * o.t, q * q * y0 + 2 * q * o.t * top + o.t * o.t * to.y); },
        });
        this.mole.setPosition(to.x, to.y);
      }
    }
    if (gen !== this.gen) return;
    if (this.reduced) await this.later(200);
    this.mole.setRotation(0);
    this.mole.setFlipX((FACING[place] || 1) < 0);
    if (place === 'bram') await this.bramBack(gen);
    if (place === 'shop' && this.shop) await this.indoor.moleIn(carrying);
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
    case 'fill': return orderTrader(t.result) || 'home';
    case 'craft': case 'write': case 'draw': case 'build_page': return 'desk';
    case 'read': return 'shelf';
    case 'post': return 'post';
    case 'jar': return 'shop';
    case 'bone': return 'fossil';
    case 'bottle': return 'bank';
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
