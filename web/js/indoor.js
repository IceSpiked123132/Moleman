// Indoors: rooms you walk into from the street. A room is its own small map in the same world view,
// drawn far to the right of the town, with its own floor cells, camera edges, captions and people.
// Your rabbit moves through it with the same keys and physics as outside; Mortimer walks in and out
// of it. It only shows what state says; it never decides anything.
// Another indoor place is another entry in ROOMS: where its street door is, its cells and its picture.

import { Level, makeBody, navGraph, RABBIT } from './platform.js';
import { paintText, jarLabel } from './shop.js';

const DIR = '../design/shop/';
const FEET = 10;                    // the mole sprite's origin sits this far above his feet (as in world.js)
export const ROOM_X = 4000;         // far enough right that nothing of the town is ever in the picture

// '#' solid, '=' plank, 'H' ladder, '.' open (8 px cells, as in level.js)
function cells(w, rows, floor, things) {
  const m = Array.from({ length: rows }, (_, r) => (r >= floor ? '#' : '.').repeat(w).split(''));
  for (const [ch, c0, r0, c1, r1] of things) for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) m[r][c] = ch;
  return m.map((r) => r.join(''));
}

export const ROOMS = {
  shop: {
    w: 384, h: 240, floor: 184,
    // the ladder to the shelf where she keeps her own shiny things, and the shelf
    map: cells(48, 30, 23, [['H', 31, 14, 31, 22], ['=', 32, 14, 38, 14]]),
    door: 24,                       // middle of the door in the room
    spawn: 46,                      // where you stand when you have just come in
    slots: [150, 190, 230],         // the three pedestals (design/shop/shop.json)
    counter: 298,                   // Mortimer stands here to feed the jar
    jar: [306, 139], label: [315, 170], magpie: [334, 134],
  },
};

const PRICE_Y = 165, SHELF_Y = 148, FRAME = { hat: 0, spectacles: 1, plaque: 2 };
const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);

const MAGPIE_SAYS = [
  'Paws off the glass. Ears off the glass. All of you off the glass.',
  'Looking is free. Looking twice is also free, but I judge it.',
  'No credit. No layaway. Your own jar, on my counter, where I can admire it.',
  'The hat suits a mole. It would not suit you, Mr. Mule.',
  'Everything here is very fine. Ask the price tag, it agrees.',
  'My late husband collected spoons. I collect husbands\u2019 spoons.',
];
const BRAM_SAYS = ['Just looking.', 'Seen better. Once. In a dream.', 'How much for the glass dome on its own?', 'I could afford that. I choose not to. Loudly.'];

export class Indoor {
  constructor(scene) {
    this.scene = scene;
    this.id = null;               // the room your rabbit is in (null: outside)
    this.view = null;             // the room the camera is showing
    this.levels = {};
    this.street = null;           // your rabbit's place on the street while it is inside
    this.line = null;             // { x, y, text, until }: what somebody in the room is saying
    this.said = 0; this.sayAt = 0; this.bram = null; this.away = false;
    this.onChange = () => {};     // the camera moved between outside and a room
    this.onEnter = () => {};
    this.onLeave = () => {};
    this.build(ROOMS.shop);
  }

  static preload(scene) {
    scene.load.image('room-shop', `${DIR}room.png`);
    scene.load.image('room-shop-counter', `${DIR}counter.png`);
    scene.load.image('room-shop-beams', `${DIR}beams.png`);
    scene.load.spritesheet('magpie', `${DIR}magpie.png`, { frameWidth: 24, frameHeight: 32 });
    scene.load.spritesheet('jar', `${DIR}jar.png`, { frameWidth: 18, frameHeight: 24 });
  }

  build(room) {
    const s = this.scene, x = ROOM_X;
    s.add.rectangle(x - 3000, -2000, 6400, 4400, 0x1b1423).setOrigin(0).setDepth(0.4);
    s.add.image(x, 0, 'room-shop').setOrigin(0).setDepth(0.5);
    // night in the window and the door's glass
    this.nightGlass = [[52, 92, 72, 64], [8, 128, 32, 42]].map(([gx, gy, w, h]) => s.add.rectangle(x + gx, gy, w, h, 0x1b1423).setOrigin(0).setDepth(0.55).setAlpha(0));
    // the wished-for thing gets a light of its own
    this.spot = s.add.triangle(0, 0, 0, 108, 34, 108, 17, 0, 0xffe48f, 0.16).setOrigin(0).setDepth(0.58).setVisible(false);
    this.goods = room.slots.map((sx) => s.add.image(x + sx, SHELF_Y, 'shopitems', 0).setOrigin(0.5, 1).setDepth(0.6).setVisible(false));
    this.magpie = s.add.image(x + room.magpie[0], room.magpie[1], 'magpie', 0).setOrigin(0).setDepth(0.7);
    s.add.image(x, 0, 'room-shop-counter').setOrigin(0).setDepth(0.8);
    this.jar = s.add.image(x + room.jar[0], room.jar[1], 'jar', 0).setOrigin(0).setDepth(0.85);
    this.cards = s.textures.createCanvas('room-cards', room.w, room.h);
    s.add.image(x, 0, 'room-cards').setOrigin(0).setDepth(0.9);
    this.beams = s.add.image(x, 0, 'room-shop-beams').setOrigin(0).setDepth(11);
    this.bramSprite = s.add.sprite(x, room.floor, 'traders', 'bram_idle_0').setOrigin(0.5, 1).setDepth(8).setVisible(false);
    this.bramWear = ['spectacles', 'plaque'].map((id) => s.add.image(0, 0, 'shopitems', FRAME[id]).setOrigin(0.5, 1).setDepth(8.1).setVisible(false));
  }

  // ---------- which map your rabbit is on ----------
  get room() { return this.id ? ROOMS[this.id] : null; }
  level() { return this.id ? (this.levels[this.id] ??= new Level(this.room.map, { top: 0 })) : this.scene.L; }
  nav() { return this.id ? (this.room.nav ??= navGraph(this.level(), RABBIT)) : this.scene.nav('rabbit'); }
  // body coordinates (cells of the current map) <-> scene coordinates
  originX(homeX) { return this.id ? ROOM_X : -homeX; }

  // ---------- through the door ----------
  enter(homeX) {
    const s = this.scene;
    if (this.id || !s.shop) return false;
    this.street = s.body;
    this.id = 'shop';
    s.body = makeBody(this.room.spawn, this.room.floor);
    s.vState.auto = null;
    this.away = false;
    this.place(homeX);
    this.bramNow(true);
    this.say('magpie', 'A customer. Or a draught. Shut the door either way.', 3600);
    this.sayAt = s.time.now + 9000;
    this.onEnter();
    return true;
  }

  leave(homeX) {
    const s = this.scene;
    if (!this.id) return false;
    this.id = null;
    s.body = this.street;
    s.body.vx = s.body.vy = 0;
    s.body.face = -1;
    s.vState.auto = null;
    this.line = null;
    this.place(homeX);
    this.onLeave();
    return true;
  }

  place(homeX) {
    const s = this.scene, b = s.body;
    s.visitor.setPosition(Math.round(b.x + this.originX(homeX)), Math.round(b.y));
  }

  // at the doorway inside, after having stepped away from it: that is walking out
  atExit() {
    const b = this.scene.body;
    if (!this.id) return false;
    if (b.x > this.room.door + 16) this.away = true;
    return this.away && b.y >= this.room.floor - 1 && b.x <= this.room.door;
  }

  // ---------- Mortimer ----------
  moleSpot() {
    const shop = this.scene.shop, k = shop?.wish ? shop.items.findIndex((i) => i.id === shop.wish.id) : 0;
    return ROOMS.shop.slots[Math.max(0, Math.min(2, k))] - 31;
  }
  molePut(x, flip = false) { this.scene.mole.setPosition(ROOM_X + x, ROOMS.shop.floor - FEET).setRotation(0).setFlipX(flip).setAlpha(1); }
  async moleWalk(x, carrying) {
    const s = this.scene, m = s.mole, dx = ROOM_X + x - m.x;
    if (Math.abs(dx) < 1) return;
    if (s.reduced) { m.x = ROOM_X + x; return; }
    m.play(carrying ? 'carry' : 'walk', true);
    m.setFlipX(dx < 0);
    await s.tween({ targets: m, x: ROOM_X + x, duration: (Math.abs(dx) / 56) * 1000 });
    m.play('idle', true);
  }
  // he is at the street door: fade through it and go to stare at what he wants
  async moleIn(carrying) {
    const s = this.scene;
    if (!s.reduced) await s.tween({ targets: s.mole, alpha: 0, duration: 260 });
    s.indoors = true;
    this.molePut(ROOMS.shop.door);
    await this.moleWalk(this.moleSpot(), carrying);
    s.mole.setFlipX(false);
    if (s.shop?.wish) s.mole.play('gaze', true);
  }
  async moleOut() {
    const s = this.scene;
    // only worth watching him to the door if you are in there with him
    if (this.view === 'shop') { await this.moleWalk(ROOMS.shop.door); if (!s.reduced) await s.tween({ targets: s.mole, alpha: 0, duration: 200 }); }
    s.indoors = false;
    const door = s.centreOf('shop');
    s.mole.setPosition(door.x, door.y).setRotation(0).setAlpha(1);
  }

  // ---------- people ----------
  bramNow(snap) {
    const due = this.scene.inShop().bram, b = this.bramSprite;
    if (snap) {
      this.bram = due ? { to: 250, at: 0, gone: false } : null;
      b.setVisible(due).setPosition(ROOM_X + 250, ROOMS.shop.floor + 1).setFlipX(true);
    }
    if (due && !this.bram) { this.bram = { to: 212, at: 0, gone: false }; b.setVisible(true).setPosition(ROOM_X + ROOMS.shop.door, ROOMS.shop.floor + 1); }
    if (this.bram) this.bram.gone = !due;
  }

  bramStep(time, dt) {
    this.bramNow(false);
    const w = this.bram, b = this.bramSprite;
    if (!w) return;
    // in the middle of a chat with your rabbit: he stands still for it
    if (this.scene.held === 'bram' && !w.gone) { b.y = ROOMS.shop.floor + 1; w.to = b.x - ROOM_X; w.at = time + 4000; return; }
    const goal = ROOM_X + (w.gone ? ROOMS.shop.door : w.to), dx = goal - b.x;
    if (Math.abs(dx) > 1) {
      if (this.scene.reduced) b.x = goal;
      else b.x += Math.sign(dx) * Math.min(Math.abs(dx), 34 * dt);
      b.setFlipX(dx < 0);
      b.y = ROOMS.shop.floor + 1 - (this.scene.reduced ? 0 : Math.floor(time / 160) % 2);
      b.play('bram_idle', true);
    } else {
      b.y = ROOMS.shop.floor + 1;
      if (w.gone) { this.bram = null; b.setVisible(false); return; }
      if (time > w.at) { w.at = time + 7000; w.to = [172, 212, 256][Math.floor(Math.random() * 3)]; }
    }
  }

  say(who, text, ms = 4200) {
    const at = who === 'bram' ? { x: this.bramSprite.x, y: ROOMS.shop.floor - 34 } : { x: ROOM_X + ROOMS.shop.magpie[0] + 12, y: ROOMS.shop.magpie[1] - 2 };
    this.line = { who, ...at, text, until: this.scene.time.now + ms };
  }

  chatter(time) {
    if (this.line && time > this.line.until) this.line = null;
    if (this.line?.who === 'bram') this.line.x = this.bramSprite.x;
    if (time < this.sayAt) return;
    this.sayAt = time + 11000;
    this.said += 1;
    if (this.said % 2 && this.bram && !this.bram.gone) this.say('bram', BRAM_SAYS[(this.said >> 1) % BRAM_SAYS.length]);
    else this.say('magpie', MAGPIE_SAYS[(this.said >> 1) % MAGPIE_SAYS.length]);
  }

  // ---------- what you read by walking up to things ----------
  nearPlace() {
    const b = this.scene.body, shop = this.scene.shop, r = this.room;
    if (!shop) return null;
    const things = [];
    if (b.y < r.floor - 40) {
      things.push({ name: 'hoard', x: 282, caption: 'Her own hoard: a spoon, a button, a ring, one sock. None of it is for sale. All of it was somebody else\u2019s.' });
    } else {
      shop.items.slice(0, 3).forEach((i, k) => things.push({ name: `item-${i.id}`, keep: true, x: r.slots[k],
        caption: `${cap(i.name)}: ${i.price} coins. ${i.owned ? 'His already.' : i.soldOut ? 'Sold out, for now.' : shop.wish?.id === i.id ? `He wants this one. ${i.jar} put by.` : i.jar ? `${i.jar} put by.` : 'Not his. Yet.'}` }));
      things.push(
        { name: 'window', x: 88, caption: 'The town from the good side of the glass. Everything out there is cheaper.' },
        { name: 'clock', x: 124, caption: 'A cuckoo clock. The cuckoo left after a dispute over wages.' },
        { name: 'jar', keep: true, x: 308, caption: shop.jar ? `His jar: ${shop.jar} coins, out of the landlord\u2019s reach.` : 'His jar. Empty. It has his name on it, spelled nearly right.' },
        { name: 'freehold', x: 350, caption: 'The Freehold: his own burrow, and no more rent. Not for sale. One day.' });
    }
    let best = null;
    for (const t of things) { const d = Math.abs(t.x - b.x); if (d < 17 && (!best || d < best.d)) best = { ...t, d }; }
    return best;
  }

  neighbour() {
    const b = this.scene.body, r = this.room;
    if (b.y < r.floor - 40) return null;
    if (this.bram && !this.bram.gone && Math.abs(ROOM_X + b.x - this.bramSprite.x) < 24) return { id: 'bram', x: this.bramSprite.x, y: r.floor - 34 };
    if (b.x > 318) return { id: 'magpie', x: ROOM_X + r.magpie[0] + 12, y: r.magpie[1] - 2 };
    return null;
  }

  // ---------- what the room shows of state.shop ----------
  setShop(shop) {
    const r = ROOMS.shop, g = this.cards.context;
    g.clearRect(0, 0, r.w, r.h);
    if (shop) {
      this.goods.forEach((img, k) => {
        const i = shop.items[k];
        img.setVisible(!!i && !i.owned && !i.soldOut && i.id in FRAME);
        if (!i) return;
        if (i.id in FRAME) img.setFrame(FRAME[i.id]);
        const x = r.slots[k];
        paintText(g, x, PRICE_Y, i.owned ? 'SOLD' : i.soldOut ? 'GONE' : `${i.price}`, '#1b1423', true);
        if (!i.owned && i.jar && i.price) {
          g.fillStyle = '#1b1423'; g.fillRect(x - 11, PRICE_Y + 8, 22, 4);
          g.fillStyle = '#f0b13b'; g.fillRect(x - 10, PRICE_Y + 9, Math.max(1, Math.round(20 * Math.min(1, i.jar / i.price))), 2);
        }
      });
      this.jar.setFrame(shop.level);
      paintText(g, r.label[0], r.label[1], jarLabel(shop), '#1b1423', true);
    }
    this.cards.refresh();
    const k = shop?.wish ? shop.items.findIndex((i) => i.id === shop.wish.id) : -1;
    this.spot.setVisible(k >= 0 && k < 3).setPosition(ROOM_X + (r.slots[k] || 0) - 17, 41);
    this.wears = shop?.bramWears || [];
  }

  // ---------- every frame ----------
  update(time, delta) {
    const s = this.scene, dt = Math.min(delta, 50) / 1000;
    const want = s.camOnMole ? (s.indoors ? 'shop' : null) : this.id;
    if (want !== this.view) {
      this.view = want;
      s.setView(s.scale.width, s.scale.height);
      this.onChange(want);
      this.snap = true;
    }
    const dark = s.dark?.a || 0;
    for (const n of this.nightGlass) n.setAlpha(Math.min(0.75, dark * 1.7));
    this.beams.setAlpha(Math.max(0, 1 - dark * 3));
    if (!this.view) { if (this.bram) { this.bram = null; this.bramSprite.setVisible(false); } return; }
    this.bramStep(time, dt);
    this.chatter(time);
    this.magpie.setFrame(!s.reduced && time % 3700 < 160 ? 1 : 0);
    this.magpie.y = ROOMS.shop.magpie[1] - (!s.reduced && this.line?.who === 'magpie' ? Math.floor(time / 220) % 2 : 0);
    const worn = this.bram && this.wears;
    this.bramWear[0].setVisible(!!worn && worn.includes('spectacles')).setPosition(this.bramSprite.x + (this.bramSprite.flipX ? -3 : 3), this.bramSprite.y - 20);
    this.bramWear[1].setVisible(!!worn && worn.includes('plaque')).setPosition(this.bramSprite.x, this.bramSprite.y - 4);
  }

  // the camera's edges in a room; a view bigger than the room has the room in its middle
  bounds(w, h) {
    const r = ROOMS[this.view];
    const x = Math.max(0, Math.floor((w - r.w) / 2)), y = Math.max(0, Math.floor((h - r.h) / 2));
    return [ROOM_X - x, -y, Math.max(r.w, w), Math.max(r.h, h)];
  }
}

