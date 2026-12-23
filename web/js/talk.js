// Talking to a neighbour: the box at the foot of the world, with their picture, what they say and what you can ask.
// Only you see it, and Mortimer does not know. Nothing here calls a model: the news, the gossip and the wishes are
// the notes already written for them (state.folk), the rest is written below. Notes are data: textContent only.
import { icon } from './icons.js';

export const NAMES = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole', magpie: 'Mrs. Magpie' };
const MOODS = ['warm', 'busy', 'sour'];

// what each of them says to a rabbit: a hello per mood, a view of Mortimer (good, so-so, bad), a goodbye
const VOICE = {
  pip: {
    who: 'Sells worms. Prices negotiable, feelings not.',
    hello: {
      warm: ['A rabbit! Do you need a worm? Nobody needs a worm. Everybody buys one.', 'You again! Or a different rabbit! Either way, hello!'],
      busy: ['Hello, yes, hello. I am listening and also counting. Go.', 'Talk fast. I do.'],
      sour: ['Not today. Fine, today. But quickly.', 'I am in a mood. It is a small one, but it is all mine.'],
    },
    mole: ['The mole? Best customer I have. We argue over half a coin and then we both feel wonderful.',
      'He says my prices are an insult. They are a greeting.',
      'We are not speaking. I tell everybody. I talk about it all day.'],
    bye: 'Bye! Come back! Bye!',
  },
  bram: {
    who: 'No refunds, no smiles, good pebbles.',
    hello: {
      warm: ['Rabbit. Good to see you. Do not tell anyone I said that.', 'Stand there if you like. You are not in the way. Much.'],
      busy: ['Talk if you want. I can work and listen. Slowly.', 'One moment. There. That was the moment.'],
      sour: ['Hm. That was hello.', 'You are blocking the light. There was not much of it.'],
    },
    mole: ['Good digger. Says goodbye to every pebble before he sells it. I pretend not to hear.',
      'He haggles like weather. I wait until it passes.',
      'He knows what he did. Ask him. No, do not ask him.'],
    bye: 'Mind the step.',
  },
  vole: {
    who: 'Buys the fancy things. Bring a fossil, not small talk.',
    hello: {
      warm: ['A rabbit, how rustic. Come closer, dear, but not near the crystals.', 'You may admire the jewels. That part is free.'],
      busy: ['One moment, dear. A fossil is looking at me.', 'I can spare you a minute. It is a rather good one.'],
      sour: ['The market is loud, the light is poor, and now there is a rabbit.', 'I am not receiving today. You have been received by mistake.'],
    },
    mole: ['Dear Mortimer. Soil on everything he owns, and such taste.',
      'He has promise. He has had it for quite some time.',
      'He offered me a pebble. Me. We shall not discuss it.'],
    bye: 'Do close the air behind you.',
  },
  magpie: {
    who: 'Magpie & Sons. Fine things, fixed prices.',
    hello: { busy: ['You are a rabbit. We do not have a rabbit section. We never will.'] },
    mole: ['The mole? Stands there for hours. I have started dusting him.'],
    bye: 'Shut the door. Gently. It is older than you.',
  },
};
const text = (v) => (typeof v === 'string' ? v.trim() : '');

// everything they can say now: { mood, hello: [...], topics: [{ id, icon, label, lines }], bye }
export function conversation(id, state) {
  const v = VOICE[id];
  if (!v) return null;
  const f = state?.folk?.[id] || {};
  const mood = MOODS.includes(f.mood) ? f.mood : null;
  const topics = [];
  const add = (key, pic, label, ...lines) => { const l = lines.filter(Boolean); if (l.length) topics.push({ id: key, icon: pic, label, lines: l }); };
  if (id === 'magpie') {
    add('sons', 'notice', 'And the sons?', 'There are no sons. It looks better on the sign.');
    add('pay', 'money', 'How do I pay?', 'I take coins, shiny buttons and the occasional spoon. From him, coins.');
  } else {
    add('new', 'notice', 'What’s new?', text(f.story));
    add('gossip', 'gossip', 'Any gossip?', text(f.gossip));
    add('want', 'basket', 'Need anything?', text(f.goal) && `Top of my list: ${text(f.goal)}`);
  }
  // how they get on with him is the same number his trades run on
  const m = state?.traders?.[id]?.mood;
  const view = v.mole[typeof m !== 'number' || m >= 0.8 ? 0 : m >= 0.25 ? 1 : 2] || v.mole[0];
  const his = (Array.isArray(f.hello) ? f.hello : []).map(text).filter(Boolean);
  add('mole', 'mole', 'And Mortimer?', view, ...his.map((h) => `You should hear me with him. “${h}”`));
  return { mood, hello: v.hello[mood] || v.hello.busy, topics, bye: v.bye };
}

// ---------- their picture: the neighbour behind their own counter, 36 by 32 ----------
const P = { ink: '#1b1423', night: '#2a2338', slate: '#3b3552', stone: '#5a5672', paper: '#f4ecd6', clay: '#5e3a2e', loam: '#8c5234', top: '#c07a42', sand: '#e6b876',
  berry: '#a8384a', brick: '#d9533b', gold: '#f0b13b', lamp: '#ffe48f', moss: '#3e6a3e', deep: '#2f4f86', sky: '#5c8fca', ice: '#8fe0d4' };
const STALL = {
  pip: { back: [P.ice, P.sky], awning: [P.paper, P.brick], good: 'worm' },
  bram: { back: [P.sand, P.top], awning: [P.sky, P.deep], good: 'pebble' },
  vole: { back: [P.slate, P.night], awning: [P.gold, P.berry], good: 'jewel' },
  magpie: { back: [P.top, P.loam], awning: [P.lamp, P.moss], good: 'coin' },
};
export const PIC = { w: 36, h: 32 };
function paint(c, id, art, frame) {
  const x = c.getContext('2d'), s = STALL[id], { w, h } = PIC;
  const box = (col, a, b, cw, ch) => { x.fillStyle = col; x.fillRect(a, b, cw, ch); };
  x.imageSmoothingEnabled = false;
  box(s.back[0], 0, 0, w, h);
  // light above, darker towards the counter, with a dithered edge like the rest of the town
  box(s.back[1], 0, 20, w, h);
  for (let j = 14; j < 20; j++) for (let i = 0; i < w; i++) if (j > 17 ? (i + j) % 2 === 0 : (j % 2 === 0 && (i + j) % 4 === 0)) box(s.back[1], i, j, 1, 1);
  // them, big enough to see what they think of you
  const src = id === 'magpie' ? art.magpie : art.traders;
  const f = id === 'magpie' ? { x: frame === 'talk' ? 24 : 0, y: 0 } : art.frames?.[`${id}_${frame === 'talk' ? 'talk' : 'idle'}_0`]?.frame;
  if (src && f && (src.naturalWidth || src.width)) x.drawImage(src, f.x, f.y, 24, 26, 3, 3, 24, 26);
  // the awning over them, the counter in front, and what they deal in
  for (let i = 0; i < w; i += 6) {
    const col = s.awning[(i / 6) % 2];
    box(col, i, 0, 6, 4); box(col, i + 1, 4, 4, 1);
    box(P.ink, i, 4, 1, 1); box(P.ink, i + 5, 4, 1, 1); box(P.ink, i + 1, 5, 4, 1);
  }
  box(P.ink, 0, 25, w, 1); box(P.sand, 0, 26, w, 1); box(P.top, 0, 27, w, 1); box(P.loam, 0, 28, w, 4); box(P.clay, 0, 31, w, 1);
  for (let i = 8; i < w; i += 10) box(P.clay, i, 28, 1, 4);
  const g = art.goods?.[s.good]?.frame;
  if (g && art.goodsImg) x.drawImage(art.goodsImg, g.x, g.y, 16, 16, 21, 13, 16, 16);
}

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter((k) => k != null));
  return e;
}

const CPS = 45;   // letters a second

export class Talk {
  // o: { box, atlas, state(), reduced(), onOpen(id), onClose(id, goodbye), onSpeak(id, speaking) }
  constructor(o) {
    Object.assign(this, o);
    this.id = null;
    this.turn = {};      // how often each line was asked for, per neighbour, for this visit
    this.asked = {};
    const m = new Image();
    m.src = '../design/shop/magpie.png';
    m.onload = () => { if (this.id === 'magpie') this.face(); };
    this.art = { traders: o.atlas.img.traders, frames: o.atlas.json.traders?.frames, goodsImg: o.atlas.img.goods, goods: o.atlas.json.goods?.frames, magpie: m };
    this.build();
  }

  build() {
    this.pic = el('canvas', 'pixel talk-pic');
    this.pic.width = PIC.w; this.pic.height = PIC.h;
    this.pic.setAttribute('aria-hidden', 'true');
    this.name = el('h2');
    this.mood = el('span', 'talk-mood');
    this.sub = el('p', 'talk-sub');
    this.x = el('button', 'life-x talk-x', '×');
    this.x.setAttribute('aria-label', 'Stop talking');
    this.x.title = 'Stop talking (Esc)';
    this.x.onclick = () => this.close(true);
    this.said = el('span'); this.rest = el('span', 'talk-rest');
    const p = el('p', 'talk-words', this.said, this.rest);
    p.setAttribute('aria-hidden', 'true');
    p.onclick = () => this.finish();
    // the whole line at once for a screen reader; the letters above are for the eye
    this.loud = el('p', 'talk-loud');
    this.loud.setAttribute('role', 'status');
    this.asks = el('div', 'talk-asks');
    this.box.replaceChildren(el('div', 'talk-page', this.pic, el('header', '', el('div', 'talk-name', this.name, this.mood), this.sub), this.x, p, this.loud, this.asks));
  }

  get open() { return !!this.id; }

  start(id) {
    const c = conversation(id, this.state());
    if (!c) return;
    this.id = id;
    this.talk = c;
    this.asked = {};
    this.name.textContent = NAMES[id];
    this.sub.textContent = VOICE[id].who;
    this.mood.hidden = !c.mood;
    this.mood.textContent = c.mood || '';
    this.mood.className = `talk-mood ${c.mood || ''}`;
    this.asks.replaceChildren(...c.topics.map((t, k) => {
      const key = el('kbd', '', String(k + 1));
      key.setAttribute('aria-hidden', 'true');
      const b = el('button', 'talk-ask', icon(t.icon), el('span', '', t.label), key);
      b.type = 'button';
      b.onclick = () => this.ask(k);
      return b;
    }));
    this.box.hidden = false;
    this.onOpen(id);
    this.speak(this.next('hello', c.hello));
  }

  next(key, lines) {
    const k = `${this.id}.${key}`;
    this.turn[k] = ((this.turn[k] ?? -1) + 1) % lines.length;
    return lines[this.turn[k]];
  }

  ask(k) {
    const t = this.talk?.topics[k];
    if (!t) return;
    this.asked[t.id] = true;
    [...this.asks.children].forEach((b, i) => { b.classList.toggle('now', i === k); b.classList.toggle('asked', !!this.asked[this.talk.topics[i].id]); });
    this.speak(this.next(t.id, t.lines));
  }

  // T, for whoever only wants to press T: first the rest of the line, then the next thing you have not asked yet
  more() {
    if (this.timer) { this.finish(); return; }
    const ts = this.talk.topics, k = ts.findIndex((t) => !this.asked[t.id]);
    if (k >= 0) this.ask(k); else this.close(true);
  }

  speak(line) {
    this.finish();
    this.line = line;
    this.loud.textContent = `${NAMES[this.id]}: ${line}`;
    this.n = 0;
    this.show(this.reduced() ? line.length : 0);
    if (this.reduced()) { this.face(); return; }
    this.onSpeak(this.id, true);
    const from = performance.now();
    this.timer = setInterval(() => {
      const n = Math.min(line.length, Math.floor(((performance.now() - from) / 1000) * CPS));
      this.show(n);
      this.face(n < line.length && Math.floor(n / 5) % 2 === 0 ? 'talk' : 'idle');
      if (n >= line.length) this.finish();
    }, 33);
  }

  // the letters still to come keep their place, so the box never jumps while they talk
  show(n) { this.said.textContent = this.line.slice(0, n); this.rest.textContent = this.line.slice(n); }

  finish() {
    if (!this.timer) return;
    clearInterval(this.timer);
    this.timer = null;
    this.show(this.line.length);
    this.face();
    this.onSpeak(this.id, false);
  }

  face(frame = 'idle') { if (this.id) paint(this.pic, this.id, this.art, frame); }

  close(goodbye = false) {
    if (!this.id) return;
    this.finish();
    const id = this.id;
    this.id = null;
    if (this.box.contains(document.activeElement)) document.activeElement.blur();   // the arrows go back to your rabbit
    this.box.hidden = true;
    this.onClose(id, goodbye ? this.talk.bye : null);
  }
}

// ---------- the little sign over somebody's head (or a door): a key to press, or a picture to tap ----------
export function fillPrompt(b, touch, key, pic, label) {
  const want = `${touch}|${key}|${label}`;
  if (b.dataset.for === want) return;
  b.dataset.for = want;
  b.replaceChildren(touch ? icon(pic) : el('kbd', '', key), el('span', '', label));
}
