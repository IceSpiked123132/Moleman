// Magpie & Sons: what the shop shows, and the room you can walk into. All of it is read from
// state.shop (CONTRACTS.md): names, prices, the jar, what he wishes for. It only shows; it never
// decides anything, and your rabbit's visit is seen by nobody but you.
// The art is made by design/tools/make_shop.py; prices are painted here so they can change.

const DIR = '../design/shop/';
const SPR = '../design/sprites/';
const INK = '#1b1423', PAPER = '#f4ecd6', LAMP = '#ffe48f';
const GLYPHS = {
  0: '111101101101111', 1: '010110010010111', 2: '110001010100111', 3: '110001010001110', 4: '101101111001001',
  5: '111100110001110', 6: '011100110101010', 7: '111001010010010', 8: '010101010101010', 9: '010101011001110',
  A: '010101111101101', D: '110101101101110', E: '111100110100111', G: '011100101101011', H: '101101111101101',
  I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111', M: '101111111101101',
  N: '110101101101101', O: '010101101101010', P: '110101110100100', R: '110101110101101', S: '011100010001110',
  T: '111010010010010', '?': '110001010000010', W: '101101111111101', Y: '101101010010010', '/': '001001010100100', ' ': '000000000000000',
};
export const textWidth = (s) => s.length * 4 - 1;

export function paintText(ctx, cx, y, s, colour, board = false) {
  const x0 = cx - (textWidth(s) >> 1);
  if (board) {
    ctx.fillStyle = INK; ctx.fillRect(x0 - 3, y - 2, textWidth(s) + 6, 9);
    ctx.fillStyle = PAPER; ctx.fillRect(x0 - 2, y - 1, textWidth(s) + 4, 7);
  }
  ctx.fillStyle = colour;
  [...s].forEach((ch, k) => {
    const g = GLYPHS[ch] || GLYPHS[' '];
    for (let i = 0; i < 15; i++) if (g[i] === '1') ctx.fillRect(x0 + k * 4 + (i % 3), y + Math.floor(i / 3), 1, 1);
  });
}

// 2000 -> 2K, 15000 -> 15K, for the narrow price tags in the window
export const shortPrice = (n) => (n >= 1000 ? `${Math.round(n / 1000)}K` : `${Math.round(n)}`);

// state.shop as the page uses it, or null when the game has no shop yet (then nothing is drawn)
export function readShop(state) {
  const s = state?.shop;
  if (!s || !Array.isArray(s.items)) return null;
  const items = s.items.map((i) => ({ id: String(i.id), name: String(i.name), price: Number(i.price) || 0, owned: !!i.owned, soldOut: !!i.sold_out, jar: Math.max(0, Math.floor(Number(i.jar) || 0)) }));
  const wish = items.find((i) => i.id === s.wish && !i.owned) || null;
  // every item has its own jar. With a wish the counter shows that one; without, all he has put by
  // (he may have gone off the idea and left the coins there)
  const jar = wish ? Math.max(0, Math.floor(Number(s.jar) || 0)) : items.reduce((n, i) => n + i.jar, 0);
  const goal = wish || [...items].sort((a, b) => b.jar - a.jar)[0];
  const level = !jar ? 0 : !goal?.price ? 4 : Math.max(1, Math.min(4, Math.floor((jar / goal.price) * 4)));
  return { items, wish, jar, level, rival: s.rival || null, bramWears: Array.isArray(s.bram_wears) ? s.bram_wears : [] };
}

export const has = (shop, id) => !!shop?.items.some((i) => i.id === id && i.owned);

export function jarLabel(shop) {
  if (shop.wish) return `${shop.jar}/${shop.wish.price}`;
  return shop.jar ? `JAR ${shop.jar}` : 'EMPTY';
}

// ---------- the room ----------
const load = (src) => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = src; });

export class ShopRoom {
  // dialog: the <dialog>; who() says who else is in: { mole, bram }
  constructor(dialog, who) {
    this.dialog = dialog;
    this.who = who;
    this.canvas = dialog.querySelector('canvas');
    this.line = dialog.querySelector('.shop-line');
    this.shop = null;
    this.keys = {};
    this.x = 16; this.to = null; this.face = 1; this.away = false;
    this.reduced = false;
    const KEY = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right' };
    dialog.addEventListener('keydown', (e) => { if (KEY[e.code]) { e.preventDefault(); this.keys[KEY[e.code]] = true; this.to = null; } });
    dialog.addEventListener('keyup', (e) => { if (KEY[e.code]) this.keys[KEY[e.code]] = false; });
    this.canvas.addEventListener('pointerdown', (e) => this.tap(e));
    dialog.addEventListener('close', () => { cancelAnimationFrame(this.raf); this.keys = {}; });
  }

  async ready() {
    this.art ??= (async () => {
      const json = async (u) => (await fetch(u)).json();
      const [meta, mortimer, traders, visitor] = await Promise.all([
        json(`${DIR}shop.json`), json(`${SPR}mortimer.json`), json(`${SPR}traders.json`), json(`${SPR}visitor.json`)]);
      const names = ['inside', 'counter', 'items', 'jar', 'magpie'];
      const imgs = await Promise.all([...names.map((n) => load(`${DIR}${n}.png`)),
        load(`${SPR}mortimer.png`), load(`${SPR}traders.png`), load(`${SPR}visitor.png`)]);
      const img = Object.fromEntries([...names, 'mortimer', 'traders', 'visitor'].map((n, i) => [n, imgs[i]]));
      return { meta, img, frames: { mortimer: mortimer.frames, traders: traders.frames, visitor: visitor.frames } };
    })();
    return this.art;
  }

  async open(reduced) {
    this.reduced = reduced;
    const art = await this.ready();
    if (this.dialog.open) return;
    this.x = art.meta.inside.exit_x + 14; this.to = null; this.face = 1; this.away = false;
    this.line.textContent = 'A bell rings. Mrs. Magpie looks up, sees no money on you, and looks down again.';
    this.dialog.showModal();
    this.canvas.focus();
    let last = performance.now();
    const loop = (now) => {
      this.step(Math.min(50, now - last) / 1000);
      last = now;
      if (!this.dialog.open) return;
      this.paint(art, now);
      this.raf = requestAnimationFrame(loop);
    };
    this.raf = requestAnimationFrame(loop);
  }

  step(dt) {
    let dx = (this.keys.right ? 1 : 0) - (this.keys.left ? 1 : 0);
    if (!dx && this.to !== null) dx = Math.abs(this.to - this.x) < 1 ? 0 : Math.sign(this.to - this.x);
    if (dx) { this.face = dx; this.x = Math.max(8, Math.min(168, this.x + dx * 60 * dt)); }
    else this.to = null;
    this.walking = !!dx;
    // the door is on the left: leave once you have stepped away and come back to it
    if (this.x > 30) this.away = true;
    if (this.away && this.x <= 17) this.dialog.close();
  }

  tap(e) {
    const r = this.canvas.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * this.canvas.width;
    const y = ((e.clientY - r.top) / r.height) * this.canvas.height;
    if (x < 30 && y > 70) { this.to = 16; this.away = true; if (this.x <= 17) this.dialog.close(); return; }
    this.line.textContent = this.about(x, y);
    this.to = Math.max(20, Math.min(168, x));
  }

  // what you learn by tapping a thing
  about(x, y) {
    const s = this.shop, inside = this.who();
    if (!s) return '';
    if (x > 128 && y > 40 && y < 70) return 'The Freehold: his own burrow, no more rent. Not for sale. One day.';
    if (x > 142 && y > 70 && y < 104) return 'Mrs. Magpie. "Lovely to see you, Mr. Mule." You are not a mole and it is not lovely.';
    if (x > 110 && x < 140 && y > 74) return s.jar ? `His jar: ${s.jar} coins, out of the landlord's reach.` : 'His jar. Empty. It has his name on it, spelled nearly right.';
    const shown = s.items.slice(0, 3);
    const slot = y > 44 && y < 76 ? [46, 70, 96].findIndex((c) => Math.abs(c - x) < 13) : -1;
    if (slot >= 0 && shown[slot]) {
      const i = shown[slot];
      return `${cap(i.name)}: ${i.price} coins. ${i.owned ? 'His already.' : i.soldOut ? 'Sold out, for now.' : i.jar ? `${i.jar} put by.` : ''}`.trim();
    }
    if (x > 30 && x < 58 && y > 80) return s.wish ? `The case: ${s.wish.name}. What he is saving for.` : 'The case is empty. He has not made up his mind.';
    if (inside.mole && x > 56 && x < 86 && y > 90) return s.wish ? `Mortimer is staring at ${s.wish.name}. Do not disturb a mole mid-longing.` : 'Mortimer is pretending he only came in out of the rain.';
    if (inside.bram && x > 86 && x < 110 && y > 90) return s.rival ? 'Bram: "Just looking." He is not just looking.' : 'Bram: "Seen better." He has not.';
    return 'Fine things. None of them yours.';
  }

  paint({ meta, img, frames }, now) {
    const s = this.shop, m = meta.inside;
    const g = this.canvas.getContext('2d');
    g.imageSmoothingEnabled = false;
    g.drawImage(img.inside, 0, 0);
    if (!s) return;
    const [iw, ih] = meta.item_frame;
    const good = (id, cx, bottom) => { const k = meta.items.indexOf(id); if (k >= 0) g.drawImage(img.items, k * iw, 0, iw, ih, cx - iw / 2, bottom - ih, iw, ih); };
    s.items.slice(0, m.slots.length).forEach((it, k) => {
      const cx = m.slots[k];
      if (!it.owned && !it.soldOut) good(it.id, cx, m.shelf_y);
      paintText(g, cx, m.price_y, it.owned ? 'SOLD' : it.soldOut ? 'GONE' : `${it.price}`, INK, true);
      // each item has its own jar: a little bar under the price shows what is put by for this one
      if (!it.owned && it.jar && it.price) {
        g.fillStyle = INK; g.fillRect(cx - 11, m.price_y + 8, 22, 4);
        g.fillStyle = '#f0b13b'; g.fillRect(cx - 10, m.price_y + 9, Math.max(1, Math.round(20 * Math.min(1, it.jar / it.price))), 2);
      }
    });
    if (s.wish && !s.wish.soldOut) good(s.wish.id, m.case[0], m.case[1]);
    paintText(g, m.case[0], m.case_label_y, s.wish ? 'WISH' : '?', INK, true);

    const sprite = (sheet, name, cx, floor, flip = false, drop = 0) => {
      const f = frames[sheet][name]?.frame;
      if (!f) return;
      const x = Math.round(cx - f.w / 2), y = floor - f.h + drop;
      g.save();
      if (flip) { g.translate(x * 2 + f.w, 0); g.scale(-1, 1); }
      g.drawImage(img[sheet], f.x, f.y, f.w, f.h, x, y, f.w, f.h);
      g.restore();
    };
    const beat = this.reduced ? 0 : Math.floor(now / 500) % 2;
    const inside = this.who();
    // he stands a long moment in front of the case
    if (inside.mole) {
      sprite('mortimer', `idle_${beat}`, m.stare_x, m.floor_y, true, 2);
      if (has(s, 'hat')) good('hat', m.stare_x - 3, m.floor_y - 14);
    }
    if (inside.bram) {
      sprite('traders', `bram_idle_${beat}`, m.bram_x, m.floor_y, false, 1);
      // bought to annoy: worn where he can be seen
      if (s.bramWears.includes('spectacles')) good('spectacles', m.bram_x + 3, m.floor_y - 20);
      if (s.bramWears.includes('plaque')) good('plaque', m.bram_x, m.floor_y - 4);
    }
    // Mrs. Magpie, behind her counter, blinks now and then
    const blink = !this.reduced && now % 3700 < 160 ? 24 : 0;
    g.drawImage(img.magpie, blink, 0, 24, 32, m.magpie[0], m.magpie[1], 24, 32);
    g.drawImage(img.counter, 0, 0);
    const [jw, jh] = m.jar_frame;
    g.drawImage(img.jar, s.level * jw, 0, jw, jh, m.jar[0], m.jar[1], jw, jh);
    paintText(g, m.label[0], m.label[1], jarLabel(s), INK, true);
    const step = this.walking && !this.reduced ? Math.floor(now / 120) % 4 : -1;
    sprite('visitor', step < 0 ? 'visitor_idle_0' : `visitor_walk_${step}`, this.x, m.floor_y + 6, this.face < 0, 1);
  }
}

const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
