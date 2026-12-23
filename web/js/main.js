// Playback: replays a run's ledger tick by tick, then follows it live as new lines arrive.
import { runConfig, resolveLatest, RunSource, faceFor, projectsUpTo, isHighlight, CONTRACT_VERSION, pace, released } from './data.js';
import { makeGame } from './world.js';
import { readShop } from './shop.js';
import { deriveDeep } from './deep.js';
import { Panel, clock } from './panel.js';
import { drawCard, SITE } from './moments.js';
import { board, seriesAt, tradesUpTo, headlines } from './market.js';
import { LifeBook } from './life.js';
import { icon, sticker, stamp } from './icons.js';
import { countVisit, track as countStep } from './visits.js';
import { setDays, dayOf, dayTime } from './days.js';
import { postOffice, send, checkName, checkText, myName, myLetters, rememberLetter, readCodes, answerFor, setAnswers, TEXT_MAX, GIFTS, PALETTE, ART_CHARS, BLANK_ART, artInk, drawArt } from './letters.js';

const $ = (id) => document.getElementById(id);
let cfg = runConfig();
let src = new RunSource(cfg.base);
const SPR = '../design/sprites/';

let ticks = [];
let idx = -1;
let playing = true;
let speed = 1;
let scene = null;
let panel = null;
let life = null;
let busy = false;
let atlas = null;
// ?video=1: for screen recording. No rabbit, no panels, the camera stays on Mortimer, big bubble.
// ?video=1&frame=9x16 also fits the world into a tall box for Shorts, Reels and TikTok.
const VIDEO = new URLSearchParams(location.search).get('video') === '1';
const TALL = VIDEO && new URLSearchParams(location.search).get('frame') === '9x16';

function loadImage(url) {
  return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error(url)); i.src = url; });
}

async function loadAtlases() {
  const img = {}, json = {};
  await Promise.all(['ui', 'feelings', 'mortimer', 'traders', 'goods', 'mind'].map(async (k) => {
    try {
      json[k] = await (await fetch(`${SPR}${k}.json`)).json();
      img[k] = await loadImage(`${SPR}${k}.png`);
    } catch (e) { if (k !== 'mind') throw e; }   // the mind icons are a nicety
  }));
  return { img, json };
}

// the waking-up screen: Mortimer sleeps, then the page opens
async function loadingMole() {
  try {
    const [json, img] = await Promise.all([fetch(`${SPR}mortimer.json`).then((r) => r.json()), loadImage(`${SPR}mortimer.png`)]);
    const c = $('loading-mole').getContext('2d');
    const frames = json.animations.sleep.frames;
    let n = 0;
    const draw = () => {
      if ($('loading').classList.contains('done')) return;
      const f = json.frames[frames[n++ % frames.length]].frame;
      c.clearRect(0, 0, 32, 32);
      c.drawImage(img, f.x, f.y, 32, 32, 0, 0, 32, 32);
      setTimeout(draw, 700);
    };
    draw();
  } catch { /* the text is enough */ }
}

function fail(msg, hint) {
  const p = $('loading-text');
  p.textContent = msg;
  if (hint) { p.append(document.createElement('br')); const c = document.createElement('code'); c.textContent = hint; p.append(c); }
}

// ---------- world size: as big as the screen allows, whole-number scale when it is large ----------
const phone = matchMedia('(max-width: 760px) and (min-height: 501px)');   // a phone on its side gets the wide layout, compact
const VIEW_ROWS = 180;   // world rows on screen on a desktop: close enough to see your rabbit's ears
function fitWorld() {
  const wrap = $('world-wrap');
  const canvas = $('world').querySelector('canvas');
  if (!canvas || !scene) return;
  document.documentElement.style.setProperty('--dock-h', `${document.querySelector('.dock').offsetHeight}px`);
  requestAnimationFrame(insetWorld);
  const w = wrap.clientWidth;
  if (phone.matches) {
    // portrait phone: the world fills the screen above the dock, about 120 world px across (3x on a normal phone)
    const s = Math.max(2, Math.floor(w / 120));
    const viewW = Math.min(scene.worldBounds.w, Math.ceil(w / s));
    size(canvas, viewW, Math.ceil(wrap.clientHeight / s), s);
    return;
  }
  // desktop: the world fills the whole box at a whole-number scale, close enough that your rabbit
  // and Mortimer read clearly: about 180 rows of the world on screen (a 1080p screen is 6x)
  const h = wrap.clientHeight;
  // (a phone on its side: about 130 rows, so the rabbit stays big)
  const s = h >= 360 ? Math.max(2, Math.round(h / VIEW_ROWS)) : h / 130;
  const viewH = Math.ceil(h / s);
  const viewW = Math.min(scene.worldBounds.w, Math.ceil(w / s));
  size(canvas, viewW, viewH, s);
}

// the open book covers part of the world: the camera then keeps to the part you can still see
function insetWorld() {
  const c = $('world').querySelector('canvas').getBoundingClientRect();
  const k = c.width / scene.scale.width;
  if (!life?.open) { scene.setInset(0, 0); return; }
  // where the book comes to rest: the offsets leave out its slide into view
  const b = $('life'), m = $('life-marks');
  if (phone.matches) scene.setInset(0, Math.max(0, (c.bottom - b.offsetTop - m.offsetTop) / k));
  else scene.setInset(Math.max(0, (c.right - b.offsetLeft - m.offsetLeft) / k), 0);
}

function size(canvas, vw, vh, s) {
  if (scene.scale.width !== vw || scene.scale.height !== vh) {
    scene.scale.resize(vw, vh);
    scene.setView(vw, vh);
  }
  canvas.style.width = `${Math.round(vw * s)}px`;
  canvas.style.height = `${Math.round(vh * s)}px`;
}

// world pixels -> pixels inside the world box
function toScreen(x, y) {
  const c = $('world').querySelector('canvas');
  const cr = c.getBoundingClientRect();
  const wr = $('world-wrap').getBoundingClientRect();
  const vw = scene ? scene.scale.width : 320;
  const vh = scene ? scene.scale.height : 180;
  const cy = scene ? scene.camY() : 0;
  return { x: cr.left - wr.left + (x / vw) * cr.width, y: cr.top - wr.top + ((y - cy) / vh) * cr.height, k: cr.width / vw };
}

function pop(x, y, text, cls) {
  // said in another map (indoors while you are out, or the other way round): not on this screen
  if (scene && Math.abs(x - scene.camX() - scene.scale.width / 2) > 1500) return;
  const d = document.createElement('div');
  d.className = `pop ${cls || ''}`;
  d.textContent = text;
  const p = toScreen(x - (scene ? scene.camX() : 0), y);
  d.style.top = `${p.y}px`;
  $('pops').append(d);
  // short words rise from his head; near an edge they slide in rather than get cut off
  const half = d.offsetWidth / 2, W = $('pops').clientWidth;
  d.style.left = `${Math.max(half + 6, Math.min(W - half - 6, p.x))}px`;
  setTimeout(() => d.remove(), 1200 / Math.max(1, speed / 2));
}

// ---------- the thought bubble: only for thoughts worth hearing ----------
let bubbleAt = -1;
let bubbleSince = 0;
// time to read a thought at 1x: a calm pace, about 3 words a second, never under 6 s
function readMs(text) {
  const words = (text || '').trim().split(/\s+/).length;
  return Math.max(6000, 2500 + words * 330);
}
const TAGS = {
  project_milestone: 'Finished!', found_rare: 'A find', cave_in: 'Cave-in', haggle_refused: 'Refused',
  sold_at_loss: 'Sold at a loss', found_nothing: 'Nothing', refused_tired: 'Too tired', refused_mood: 'Not in the mood',
};
function sayThought(i) {
  const t = ticks[i];
  const b = $('bubble');
  const p = $('bubble-text');
  // a thought that grew overnight into an idea or a belief: that is the bubble this time
  const grew = (t.soul?.changes || []).filter((c) => c.to >= 3 && c.to > (c.from ?? 0)).sort((x, y) => y.to - x.to)[0];
  // a bubble belongs to its tick: the next action clears it
  // a plan's follow-up steps repeat the first step's thought word for word: one bubble per plan
  if (!grew && (!isHighlight(ticks, i) || t.plan)) { b.hidden = true; bubbleAt = -1; return; }
  bubbleAt = i;
  p.textContent = '';
  const tag = grew ? (grew.to === 4 ? 'New belief' : 'New idea')
    : (t.letters || []).length ? 'After your letter' : t.interest ? `New interest: ${t.interest}` : TAGS[t.event];
  if (tag) {
    const s = document.createElement('span');
    s.className = 'tag';
    const ico = grew && panel?.mindIcon(grew.to);   // Art's lightbulb or stone on a thought that grew
    if (ico) s.append(ico);
    s.append(tag);
    p.append(s);
  }
  p.append(grew ? grew.text || '' : t.thought);
  b.hidden = false;
  bubbleSince = performance.now();
}

// ---------- placing a box over the world: near its anchor, inside the screen, off the panels ----------
// the bubble and the caption never squeeze against an edge (they keep their own width) and never
// sit on the logbook, the map or the HUD: they slide aside, or flip below, by the shortest way
const PANELS = ['logbook', 'minimap', 'secrets', 'hud', 'nap', 'welcome', 'back', 'life', 'life-marks'];
function panelRects(wr) {
  const out = [];
  for (const id of PANELS) {
    const e = $(id);
    if (!e || e.offsetParent === null) continue;
    const r = e.getBoundingClientRect();
    if (r.width && r.height) out.push({ l: r.left - wr.left - 6, t: r.top - wr.top - 6, r: r.right - wr.left + 6, b: r.bottom - wr.top + 6 });
  }
  return out;
}
// (ax, ay) is the point above which the box wants to sit, gap the room for a tail; by is where it
// goes when it must flip below. Returns the box's top-left and whether it flipped.
function placeBox(el, ax, ay, gap, by, wr, rects) {
  const w = el.offsetWidth, h = el.offsetHeight, m = 8;
  const cx = (x) => Math.max(m, Math.min(wr.width - w - m, x));
  const cy = (y) => Math.max(m, Math.min(wr.height - h - m, y));
  const hits = (p) => rects.some((o) => p.x < o.r && p.x + w > o.l && p.y < o.b && p.y + h > o.t);
  const want = { x: ax - w / 2, y: ay - gap - h };
  const tries = [];
  for (const y0 of [ay - gap - h, by + gap]) {
    const y = cy(y0), x = cx(ax - w / 2);
    tries.push({ x, y });
    for (const o of rects) {
      tries.push({ x: cx(o.l - w), y }, { x: cx(o.r), y }, { x, y: cy(o.b) }, { x, y: cy(o.t - h) });
    }
  }
  let best = null, bestCost = Infinity;
  for (const p of tries) {
    if (hits(p)) continue;
    const cost = Math.abs(p.x - want.x) + Math.abs(p.y - want.y) * 1.5;
    if (cost < bestCost) { best = p; bestCost = cost; }
  }
  best = best || tries[0];
  return { x: Math.round(best.x), y: Math.round(best.y), below: best.y > ay - h / 2 };
}

// Place captions show in full until they have been on screen about 10 s in all (so you can walk back
// and finish one), then count as read in this browser and the plain "you" tag shows there instead
// (Jonathan, 12 Dec: "they get tiresome"). Keyed by the caption's text: a changed caption (a new order on
// the notice, a new curio on the shelf) shows again.
const READ_MS = 10000;
const capRead = (() => { try { return JSON.parse(localStorage.getItem('moleman.captions') || '{}'); } catch { return {}; } })();
let capLast = 0;
// the notice by his door says what the rent really is now (the landlord keeps raising it), and what he owes
function rentCaption(fallback) {
  const st = src?.state;
  if (!st || !Number.isFinite(st.rent)) return fallback;
  const owes = st.debt > 0 ? ` He owes ${st.debt}c in arrears.` : '';
  return `RENT ${st.rent}c. Due whenever he has just paid it, like a bad joke.${owes}`;
}
function readOnce(place) {
  const now = performance.now();
  const dt = capLast ? Math.min(250, now - capLast) : 0;
  capLast = now;
  if (!place?.caption) return null;
  const key = place.caption;
  if (capRead[key] === true) return null;
  capRead[key] = (capRead[key] || 0) + dt;
  if (capRead[key] >= READ_MS) {
    capRead[key] = true;
    try {
      const done = Object.fromEntries(Object.entries(capRead).filter(([, v]) => v === true));
      localStorage.setItem('moleman.captions', JSON.stringify(done));
    } catch { /* private mode: read for this visit only */ }
  }
  return place;
}

function track() {
  if (scene) {
    const b = $('bubble');
    const cx = scene.camX();
    const mp = scene.molePos();
    const cy = scene.camY();
    // his thought shows by his head while he is on screen; when you are off exploring, it is
    // in the logbook only (no box pinned to the edge of the screen)
    const away = mp.x - cx < 0 || mp.x - cx > scene.scale.width || mp.y - cy < 0 || mp.y - cy > scene.scale.height;
    b.classList.toggle('offstage', away);
    document.body.classList.toggle('mole-away', away);   // on a phone his latest words then show on the logbook's handle
    const wr = $('world-wrap').getBoundingClientRect();
    const rects = panelRects(wr);
    if (!b.hidden && !away) {
      const m = toScreen(mp.x - cx, mp.y);
      const f = toScreen(mp.x - cx, scene.moleFeet().y);
      // never over your rabbit either
      const v0 = toScreen(scene.visitorPos().x - cx, scene.visitorPos().y);
      const k = v0.k || 1;
      const rab = { l: v0.x - 8 * k, t: v0.y - 10 * k, r: v0.x + 8 * k, b: v0.y + 28 * k };
      // on a phone the page goes on below the world: keep the bubble inside the picture
      const box = wr;
      // and never over Mortimer himself (on a phone at the market there is no room above him: it goes below or beside)
      const me = { l: m.x - 10 * k, t: m.y - 2, r: m.x + 10 * k, b: f.y };
      const p = placeBox(b, m.x, m.y, 18, f.y, box, [...rects, rab, me]);
      b.style.left = `${p.x}px`;
      b.style.top = `${p.y}px`;
      b.classList.toggle('below', p.below);
      b.style.setProperty('--tail', `${Math.max(16, Math.min(b.offsetWidth - 16, m.x - p.x))}px`);
    }
    $('btn-find').setAttribute('aria-pressed', String(!!scene.vState.chase));
    {
      // Talk: only beside a neighbour; what they say comes from the notes already written for them (no model call per click)
      const nb = scene.nearNeighbour?.();
      const tb = $('talk-btn'), tx = $('talk-box');
      if (!nb) talkId = null;
      tb.hidden = !nb;
      if (nb) { const w = phone.matches || matchMedia('(pointer: coarse)').matches ? 'Talk' : 'Press T to talk'; if (tb.textContent !== w) tb.textContent = w; }
      if (nb) {
        const q = toScreen(nb.x - cx, nb.y);
        tb.style.left = `${Math.max(4, Math.min(wr.width - tb.offsetWidth - 4, q.x - tb.offsetWidth / 2))}px`;
        tb.style.top = `${Math.max(4, q.y - tb.offsetHeight - 4)}px`;
        tb.dataset.id = nb.id;
        if (talkId === nb.id && !tx.hidden) {
          // like a speech bubble: above the neighbour's head (above the Talk hint), never over them or you;
          // if there is no room up there it goes under the stall
          tx.style.left = `${Math.max(4, Math.min(wr.width - tx.offsetWidth - 4, q.x - tx.offsetWidth / 2))}px`;
          const btnTop = Math.max(4, q.y - tb.offsetHeight - 4);
          let top = btnTop - tx.offsetHeight - 8;
          const above = top >= 4;
          if (!above) top = Math.min(wr.height - tx.offsetHeight - 4, q.y + 34 * (q.k || 1) + 10);
          tx.style.top = `${top}px`;
          tx.classList.toggle('above', above);
          // your rabbit under it? it goes see-through
          const v = toScreen(scene.visitorPos().x - cx, scene.visitorPos().y), k = v.k || 1;
          const r = { l: tx.offsetLeft, t: tx.offsetTop, r: tx.offsetLeft + tx.offsetWidth, b: tx.offsetTop + tx.offsetHeight };
          tx.classList.toggle('see-through', v.x + 8 * k > r.l && v.x - 8 * k < r.r && v.y + 14 * k > r.t && v.y - 14 * k < r.b);
        }
      }
      tx.hidden = !nb || talkId !== nb.id;
    }
    {
      // Go in: beside the shop door
      const door = scene.atShopDoor?.(), gb = $('shop-btn');
      gb.hidden = !door;
      if (door) {
        const w = phone.matches || matchMedia('(pointer: coarse)').matches ? 'Go in' : 'Press E to go in';
        if (gb.textContent !== w) gb.textContent = w;
        const q = toScreen(door.x - cx, door.y);
        gb.style.left = `${Math.max(4, Math.min(wr.width - gb.offsetWidth - 4, q.x - gb.offsetWidth / 2))}px`;
        gb.style.top = `${Math.max(4, q.y - gb.offsetHeight - 4)}px`;
      }
    }
    {
      // somebody in the room saying something
      const line = scene.indoor?.view && $('talk-box').hidden ? scene.indoor.line : null, el = $('npc-line');
      el.hidden = !line;
      if (line) {
        const q = toScreen(line.x - cx, line.y);
        // somebody off the picture is named, so a phone can tell who is talking
        const text = q.x < 0 || q.x > wr.width ? `${NAMES[line.who]}: ${line.text}` : line.text;
        if (el.textContent !== text) el.textContent = text;
        el.style.left = `${Math.max(4, Math.min(wr.width - el.offsetWidth - 4, q.x - el.offsetWidth / 2))}px`;
        el.style.top = `${Math.max(4, q.y - el.offsetHeight - 6)}px`;
      }
    }
    const you = $('you');
    {
      const np = scene.nearPlace();
      if (np?.name === 'rent_board') np.caption = rentCaption(np.caption);
      // he has the floor: while his thought is up on screen, a place says nothing
      const speaking = !b.hidden && !away;
      const near = np?.keep && !speaking ? np : readOnce(speaking ? null : np);
      const text = near ? near.caption : 'you';
      if (you.textContent !== text) { you.textContent = text; you.classList.toggle('caption', !!near); }
      const v = toScreen(scene.visitorPos().x - cx, scene.visitorPos().y);
      const feet = toScreen(0, scene.visitorPos().y + 26).y;
      // and never under his thought
      // the plain "you" tag stays above your rabbit even under the logbook or map (Jonathan, 12 Dec), and
      // goes see-through there; a place caption still steps around them
      const near2 = near ? [...rects] : [];
      if (near && !away) { const q = toScreen(mp.x - cx, mp.y), k = q.k || 1; near2.push({ l: q.x - 13 * k, t: q.y - 6 * k, r: q.x + 13 * k, b: q.y + 10 * k }); }   // nor over him
      if (!b.hidden && !away) { const q = b.getBoundingClientRect(); near2.push({ l: q.left - wr.left - 4, t: q.top - wr.top - 4, r: q.right - wr.left + 4, b: q.bottom - wr.top + 18 }); }
      const p = placeBox(you, v.x, v.y, 2, feet, wr, near2);
      you.style.left = `${p.x}px`;
      you.style.top = `${p.y}px`;
      const yw = you.offsetWidth, yh = you.offsetHeight;
      you.classList.toggle('faint', !near && rects.some((o) => p.x < o.r && p.x + yw > o.l && p.y < o.b && p.y + yh > o.t));
      // the logbook and the map fade while your rabbit (or Mortimer) is behind them
      for (const id of ['logbook', 'minimap']) {
        const e = $(id);
        if (!e || e.offsetParent === null || phone.matches) continue;
        const r = e.getBoundingClientRect();
        // anywhere in its column, a little past its edge: a jump up into it or a bounce under it
        const l = r.left - wr.left - 40, rr = r.right - wr.left + 40;
        const under = id === 'logbook'
          ? (q) => q.x > l && q.x < rr && q.y < r.bottom - wr.top + 140
          : (q) => q.x > l && q.x < rr && q.y > r.top - wr.top - 140;
        // your rabbit anywhere in its column; Mortimer only when he is really behind it
        const mq = toScreen(mp.x - cx, mp.y);
        const behind = !away && mq.x > r.left - wr.left && mq.x < r.right - wr.left && mq.y > r.top - wr.top && mq.y < r.bottom - wr.top + 30;
        e.classList.toggle('see-through', under(v) || behind);
      }
    }
  }
  drawMinimap();
  requestAnimationFrame(track);
}

// ---------- talking to a neighbour (visitor only; Mortimer does not know) ----------
let talkId = null;
const NAMES = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole', magpie: 'Mrs. Magpie' };
const MAGPIE_TALK = [
  'Welcome to Magpie & Sons. There are no sons. It looks better on the sign.',
  'The mole? Stands there for hours. I have started dusting him.',
  'I take coins, shiny buttons and the occasional spoon. From him, coins.',
  'You are a rabbit. We do not have a rabbit section. We never will.',
];
const talkTurn = {};
function talk(id) {
  const f = src?.state?.folk?.[id];
  const lines = [];
  if (id === 'magpie') lines.push(...MAGPIE_TALK.map((l) => [l, null]));
  if (f) {
    for (const h of f.hello || []) lines.push([h, null]);
    if (f.gossip) lines.push([f.gossip, 'gossip']);
    if (f.story) lines.push([f.story, 'lately']);
    if (f.goal) lines.push([f.goal, 'wants']);
  }
  if (!lines.length) lines.push([`${NAMES[id]} nods, busy with the stall.`, null]);
  const [text, tag] = lines[(talkTurn[id] = ((talkTurn[id] ?? -1) + 1) % lines.length)];
  const box = $('talk-box');
  box.replaceChildren();
  const head = document.createElement('div'); head.className = 'talk-head';
  const h = document.createElement('b'); h.textContent = NAMES[id];
  head.append(h);
  if (f?.mood) { const m = document.createElement('span'); m.className = 'talk-mood'; m.textContent = f.mood; head.append(m); }
  const p = document.createElement('p'); p.textContent = text;     // text from the notes, never HTML
  box.append(head, p);
  const foot = document.createElement('div'); foot.className = 'talk-foot';
  if (tag) { const t = document.createElement('span'); t.className = 'talk-tag'; t.textContent = tag; foot.append(t); }
  if (lines.length > 1) { const n = document.createElement('span'); n.className = 'talk-more'; n.textContent = phone.matches || matchMedia('(pointer: coarse)').matches ? 'tap Talk again' : 'T again for more'; foot.append(n); }
  if (foot.childNodes.length) box.append(foot);
  talkId = id; box.hidden = false;
  countStep('talk');
}
$('talk-btn').onclick = () => talk($('talk-btn').dataset.id);

// ---------- the minimap: the whole world small, a marker for him and one for you ----------
// drawn from the level itself (1 px per 8 world px; secrets stay soil until you find them),
// with Art's markers (design/world/minimap-markers.png)
const markers = new Image();
markers.src = '../design/world/minimap-markers.png';
const ok = (i) => i.complete && i.naturalWidth > 0;
function drawMinimap() {
  const c = $('minimap');
  if (!scene || !scene.worldBounds || c.offsetParent === null) return;
  const b = scene.worldBounds;
  const H = Math.round(c.width * (b.h / b.w));
  if (c.height !== H) { c.height = H; c.style.aspectRatio = `${c.width} / ${H}`; }
  const ctx = c.getContext('2d');
  const kx = c.width / b.w, ky = c.height / b.h;
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(scene.minimap, 0, 0, c.width, c.height);
  // what the screen shows now
  ctx.strokeStyle = '#f4ecd6';
  ctx.lineWidth = 1;
  const vx = Math.round((scene.camX() - b.x) * kx), vy = Math.round(Math.max(0, scene.camY()) * ky);
  ctx.strokeRect(vx + 0.5, vy + 0.5, Math.round(scene.scale.width * kx) - 1, Math.min(c.height - vy, Math.round(scene.scale.height * ky)) - 1);
  const FRAMES = { mortimer: 0, visitor: 5, home: 10 };
  const dot = (p, who, fill) => {
    const x = Math.round((p.x - b.x) * kx), y = Math.round(p.y * ky);
    if (ok(markers)) { ctx.drawImage(markers, FRAMES[who], 0, 5, 5, x - 7, y - 7, 15, 15); return; }
    ctx.fillStyle = '#1b1423'; ctx.fillRect(x - 3, y - 3, 6, 6);
    ctx.fillStyle = fill; ctx.fillRect(x - 2, y - 2, 4, 4);
  };
  dot(scene.homeFeet(), 'home', '#8c5234');
  if (!scene.indoor.id) dot(scene.visitorPos(), 'visitor', '#ffffff');
  dot(scene.moleMapPos(), 'mortimer', '#f0b13b');
}

// the secrets your rabbit has found (remembered in this browser only)
function showSecrets(found, of) {
  $('secrets').textContent = `Secrets ${found}/${of}`;
  $('secrets').classList.toggle('all', found === of);
}

// ---------- show one tick ----------
function show(i, announce = false) {
  const t = ticks[i];
  t.face = faceFor(t);
  panel.render(ticks, i, src.state);
  let drawings = 0, chapters = 0;
  for (const p of projectsUpTo(ticks, i)) {
    if (p.kind === 'draw') drawings += p.milestones;
    if (p.kind === 'write') chapters += p.milestones;
  }
  scene.setProgress(drawings, chapters, announce);
  scene.setCurios?.(src.state?.shelf, src.state?.commission, announce);
  scene.setPostWaiting?.(t.post_waiting || 0);
  scene.setRent?.(src.state?.rent);
  scene.setShop?.(readShop(src.state), announce);
  $('hud-time').textContent = hudClock(t);
  liveHud();
  sayThought(i);
  panel.renderLogbook(ticks, i);
  showPeek(i);
  showMarket(i);
  life?.feed(ticks, i, src.state);
  const digs = { 1: 0, 2: 0, 3: 0 };
  for (let k = 0; k <= i; k++) {
    const a = ticks[k].action;
    if (ticks[k].accepted && a?.action === 'dig' && digs[a.layer] != null) digs[a.layer] += 1;
  }
  scene.setDigs(digs);
  scene.setDeep?.(deriveDeep(ticks, i), announce);
}

// the logbook's handle on a phone: his latest words in one line, for when he is off screen and has no bubble
function showPeek(i) {
  let k = i;
  while (k > 0 && !(ticks[k].thought || '').trim()) k--;
  const said = (ticks[k].thought || '').trim();
  $('log-peek').textContent = said ? `“${said}”` : 'Logbook';
}

// the market: the big screen in town
function showMarket(i) {
  const t = ticks[i];
  if (!t) return;
  const rows = board(seriesAt(src.state, t.tick));
  scene.setMarket?.(rows, headlines(rows, tradesUpTo(ticks, i), src.state?.news, t.tick));
}

// the HUD clock: Day N counts real days since his first ledger line; the time is real (now when
// live, the moment's own time when you look back). Runs without ts keep his world clock.
function hudClock(t) {
  if (t.at == null) return clock(t);
  const when = idx >= released(ticks) ? new Date() : new Date(t.at);
  const n = dayOf(when.getTime());
  return `DAY ${n} · ${when.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

// LIVE once you are at the newest tick the page has let out; the next one waits its turn
function liveHud() {
  const top = released(ticks);
  const live = idx >= top;
  const next = ticks[top + 1];
  let txt = live ? 'LIVE' : 'REPLAY';
  if (live && next?.at != null) {
    const m = Math.max(1, Math.round((next.at - Date.now()) / 60000));
    txt = `LIVE · next in ${m} min`;
  }
  if ($('hud-mode').textContent !== txt) $('hud-mode').textContent = txt;
  if (ticks[idx]) { const c = hudClock(ticks[idx]); if ($('hud-time').textContent !== c) $('hud-time').textContent = c; }
  // looking back at an older moment: one button brings you back to now
  $('btn-live').hidden = live;
  $('hud').classList.toggle('live', live);
  napping(live);
}

// when no new line has come from his run for over an hour (the run chain stalled, or GitHub is slow),
// say so instead of looking frozen
const NAP_MS = 60 * 60 * 1000;
function napping(live) {
  const last = src.ticks[src.ticks.length - 1];
  const ts = last?.ts == null ? NaN : new Date(typeof last.ts === 'number' ? last.ts * 1000 : last.ts).getTime();
  const nap = live && Number.isFinite(ts) && Date.now() - ts > NAP_MS && released(ticks) >= ticks.length - 1;
  if ($('nap').hidden === nap) $('nap').hidden = !nap;
  if (nap && $('hud-mode').textContent !== 'NAPPING') $('hud-mode').textContent = 'NAPPING';
}

function jump(i) {
  idx = Math.max(0, Math.min(released(ticks), i));
  const t = ticks[idx];
  t.face = faceFor(t);
  scene.snapTo(t);
  show(idx);
}

// ---------- rewind: scrub back through his past, then back to live ----------
let rewinding = false;
let rwQueued = -1;
const rwDay = (t) => { const d = new Date(t.at ?? 0); d.setHours(0, 0, 0, 0); return d.getTime(); };

function rewindUi() {
  const top = released(ticks);
  const r = $('rw-range');
  r.max = String(top);
  r.value = String(Math.min(idx, top));
  const t = ticks[idx];
  if (!t) return;
  const when = t.at != null ? new Date(t.at) : null;
  const day = when ? when.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short' }) + ' · ' + when.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : clock(t);
  $('rw-when').textContent = idx >= top ? `${day} · now` : `${day} · ${top - idx} thoughts ago`;
  const said = (t.thought || '').trim();
  $('rw-said').textContent = said ? `“${said.length > 160 ? said.slice(0, 157) + '…' : said}”` : 'He said nothing.';
  $('rw-prev').disabled = $('rw-day-').disabled = idx <= 0;
  $('rw-next').disabled = $('rw-day+').disabled = idx >= top;
}

function rewindTo(i) {
  if (!rewinding) enterRewind();
  busy = false;
  jump(i);
  rewindUi();
}

function setPlay(on) {
  playing = on;
  const b = $('rw-play');
  b.textContent = on ? '⏸\uFE0E Pause' : '▶\uFE0E Play';
  b.setAttribute('aria-pressed', on ? 'true' : 'false');
}

function enterRewind() {
  rewinding = true;
  setPlay(false);   // time stops where you put it; nothing plays until you go back to live
  $('rewind').hidden = false;
  $('btn-rewind').setAttribute('aria-expanded', 'true');
  $('btn-rewind').setAttribute('aria-pressed', 'true');
  rewindUi();
  requestAnimationFrame(fitWorld);
}

function exitRewind() {
  if (!rewinding) return;
  rewinding = false;
  playing = true;
  document.body.classList.remove('rw-hidden');
  $('rewind').hidden = true;
  $('btn-rewind').setAttribute('aria-expanded', 'false');
  $('btn-rewind').setAttribute('aria-pressed', 'false');
  requestAnimationFrame(fitWorld);
}

// Rewind is for recording videos, not for visitors: it exists only with ?rewind=1 (R toggles the bar,
// which also works with ?video=1 where the dock is hidden).
const REWIND = new URLSearchParams(location.search).get('rewind') === '1';
function wireRewind() {
  if (!REWIND) return;
  $('btn-rewind').hidden = false;
  document.addEventListener('keydown', (e) => {
    const k = e.key.toLowerCase();
    // text boxes keep their letters; the replay slider is an input too, and must not swallow R or C
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('textarea,input:not([type=range])')) return;
    if (k === 'c') { scene.camOnMole = !scene.camOnMole; scene.lookAt = null; return; }   // C: camera on Mortimer / on the rabbit
    if (k !== 'r') return;
    if (rewinding) { busy = false; exitRewind(); jump(released(ticks)); } else enterRewind();
  });
  $('btn-rewind').onclick = () => {
    if (rewinding) { busy = false; exitRewind(); jump(released(ticks)); return; }
    enterRewind();
  };
  $('rw-live').onclick = () => { busy = false; exitRewind(); jump(released(ticks)); };
  // Play: he moves and speaks through the past from here (waiting time between runs is skipped).
  $('rw-play').onclick = () => { if (!playing && idx >= released(ticks)) return; setPlay(!playing); };
  $('rw-prev').onclick = () => rewindTo(idx - 1);
  $('rw-next').onclick = () => rewindTo(idx + 1);
  // a day at a time: the first thought of the previous day, or of the next one
  $('rw-day-').onclick = () => {
    const d = rwDay(ticks[idx]);
    let k = idx; while (k > 0 && rwDay(ticks[k]) >= d) k--;
    const e = rwDay(ticks[k]); while (k > 0 && rwDay(ticks[k - 1]) === e) k--;
    rewindTo(k);
  };
  $('rw-day+').onclick = () => {
    const d = rwDay(ticks[idx]);
    let k = idx; const top = released(ticks);
    while (k < top && rwDay(ticks[k]) <= d) k++;
    rewindTo(k);
  };
  // dragging the slider: one jump per frame, so a long drag stays smooth
  $('rw-range').oninput = (e) => {
    const was = rwQueued;
    rwQueued = Number(e.target.value);
    if (was >= 0) return;
    requestAnimationFrame(() => { const i = rwQueued; rwQueued = -1; rewindTo(i); });
  };
  document.addEventListener('keydown', (e) => {
    if (!rewinding || e.target.closest?.('input[type=text],textarea')) return;
    if (e.key === 'Escape') { busy = false; exitRewind(); jump(released(ticks)); }
    const k = e.key.toLowerCase();
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === 'p') $('rw-play').click();                                   // P: play / pause
    else if (k === 'h') document.body.classList.toggle('rw-hidden');       // H: hide / show the rewind bar (replay keeps going)
  });
}

let lastActed = performance.now();
let nextHabit = lastActed + 8000;
async function loop() {
  for (;;) {
    if (playing && !busy && idx < released(ticks)) {
      busy = true;
      idx += 1;
      const t = ticks[idx];
      show(idx, true);
      const mine = idx;
      if (rewinding) rewindUi();
      await scene.playTick(t);
      // a thought worth reading holds the story until it can be read
      if (mine === idx && bubbleAt === mine) {
        const left = readMs(t.thought) / Math.sqrt(speed) - (performance.now() - bubbleSince);
        const until = performance.now() + left;
        while (mine === idx && playing && performance.now() < until) await new Promise((r) => setTimeout(r, 100));
      }
      busy = false;
      lastActed = performance.now();
      if (mine === idx) await new Promise((r) => setTimeout(r, 400 / speed));
      if (rewinding && idx >= released(ticks)) setPlay(false);   // caught up with now: stop, nothing to wait for
    } else {
      liveHud();
      // live, waiting for the next tick: every half minute or so he potters about (looks only)
      if (playing && !rewinding && !busy && idx >= 0 && idx >= released(ticks) && performance.now() - lastActed > 25000 + Math.random() * 20000) {
        busy = true;
        const mine = idx;
        await scene.potter(ticks[idx]);
        if (mine === idx) busy = false;
        lastActed = performance.now();
      } else if (playing && !rewinding && !busy && idx >= 0 && idx >= released(ticks) && performance.now() > nextHabit) {
        // and every ten seconds or so a little habit where he stands
        busy = true;
        const mine = idx;
        await scene.habit(ticks[idx]);
        if (mine === idx) busy = false;
        nextHabit = performance.now() + 7000 + Math.random() * 8000;
      }
      await new Promise((r) => setTimeout(r, 250));
    }
  }
}

function wire() {
  // live only: no play button or timeline, and the logbook is for reading (it never moves time);
  // this stays as a safety net should the page ever show an older moment
  $('btn-live').onclick = () => { busy = false; exitRewind(); jump(released(ticks)); };
  wireRewind();
  const rm = $('reduced');
  rm.checked = matchMedia('(prefers-reduced-motion: reduce)').matches;
  scene.reduced = rm.checked;
  document.body.classList.toggle('reduced', rm.checked);
  rm.onchange = () => { scene.reduced = rm.checked; document.body.classList.toggle('reduced', rm.checked); };
  for (const [id, pic] of [['btn-life', 'diary'], ['btn-write', 'letters'], ['btn-find', 'find']]) $(id).prepend(icon(pic));
  $('purse').before(icon('money'));
  // the two cards over the bar: one at a time, and a tap anywhere else puts them away
  const cards = [['btn-more', 'more', '#btn-more'], ['mini', 'stats-pop', '#him']];
  const card = (open) => {
    for (const [b, c] of cards) { $(c).hidden = c !== open; $(b).setAttribute('aria-expanded', String(c === open)); }
    panel.paintGauges();
  };
  $('btn-more').onclick = () => card($('more').hidden ? 'more' : null);
  $('him').onclick = () => card($('stats-pop').hidden ? 'stats-pop' : null);
  document.addEventListener('pointerdown', (e) => {
    for (const [, c, from] of cards) if (!$(c).hidden && !e.target.closest?.(`#${c}, ${from}`)) card(null);
  });

  // the book of his life: diary, works, letters, mind and money (it remembers the last ribbon)
  life = new LifeBook({
    atlas, panel,
    onWrite: () => openWrite(),
    onShare: (m) => openCard(m),
    onOpen: (tab, was) => {
      if (tab === 'works') countStep('workshop');
      if (was) return;
      leaveWelcome();
      card(null);
      if (phone.matches) setLog(false);
      scene.reading = true;
      $('btn-life').setAttribute('aria-expanded', 'true');
      insetWorld();
    },
    onClose: () => { scene.reading = false; $('btn-life').setAttribute('aria-expanded', 'false'); insetWorld(); },
  });
  $('btn-life').onclick = () => { if (life.open) life.close(); else life.show(); };
  const logT = $('log-toggle');
  const setLog = (open) => { document.body.classList.toggle('log-open', open); $('log-rows').hidden = !open; logT.setAttribute('aria-expanded', String(open)); };
  // on a short screen (a phone on its side) the logbook starts folded, so the world shows
  setLog(!matchMedia('(max-height: 500px) and (orientation: landscape), (max-width: 760px)').matches);
  // on a phone the logbook is a sheet under the world: tap its handle, or pull it up and push it down
  let pull = null, pulled = false;
  logT.addEventListener('pointerdown', (e) => { pull = e.clientY; pulled = false; logT.setPointerCapture?.(e.pointerId); });
  logT.addEventListener('pointermove', (e) => {
    if (pull == null || pulled || !phone.matches || Math.abs(e.clientY - pull) < 16) return;
    pulled = true;
    setLog(e.clientY < pull);
  });
  for (const ev of ['pointerup', 'pointercancel']) logT.addEventListener(ev, () => { pull = null; });
  logT.onclick = () => { if (pulled) { pulled = false; return; } setLog($('log-rows').hidden); };

  // your rabbit: only on your screen, Mortimer never sees it. This walks it over to him.
  $('btn-find').onclick = () => { leaveWelcome(); if (phone.matches) life.close(); scene.reading = life.open; scene.chaseMole(); };
  $('world').addEventListener('pointerdown', (e) => {
    leaveWelcome(6000);
    if (phone.matches && (life.open || !$('log-rows').hidden)) { setLog(false); life.close(); return; }   // a tap on the world puts the sheet away
    const c = $('world').querySelector('canvas').getBoundingClientRect();
    // the big screen in town opens the book at the graphs
    if (scene.screenHit?.(((e.clientX - c.left) / c.width) * scene.scale.width, ((e.clientY - c.top) / c.height) * scene.scale.height + scene.camY())) { life.go('money', 'graphs'); return; }
    scene.visitorTo(((e.clientX - c.left) / c.width) * scene.scale.width, ((e.clientY - c.top) / c.height) * scene.scale.height + scene.camY());
  });
  // your rabbit: arrows or WASD run and climb, Space (or Up, or Z) jumps, Down drops through planks
  const KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'jump', KeyZ: 'jump', KeyK: 'jump' };
  const hold = (what, on) => {
    if (on) leaveWelcome(6000);
    const k = scene.vState.keys;
    if (on && !k[what] && (what === 'jump' || what === 'up' || what === 'down')) scene.press(what);
    k[what] = on;
  };
  // Walking the world, Tab does not wander onto the bar and Space jumps, whatever button you clicked
  // last. Inside an open window (letters, the book of his life, the little pop-ups) Tab works as usual.
  const WINDOWS = 'dialog, .life, .stats-pop, .more, .welcome';
  let tabbed = false;   // moving through a window's buttons by keyboard since the last click
  document.addEventListener('pointerdown', () => { tabbed = false; }, true);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') {
      if (document.querySelector('dialog[open]') || e.target.closest?.(WINDOWS)) tabbed = true;
      else e.preventDefault();
      return;
    }
    if (e.target.closest?.('textarea, input[type=text], input:not([type]), dialog')) return;
    if (e.code === 'Escape' && (!$('more').hidden || !$('stats-pop').hidden)) { card(null); return; }
    if (e.code === 'Escape' && life.open) {
      if (!$('life-back').hidden) $('life-back').click();   // from one work back to all of them, then out of the book
      else { life.close(); $('btn-life').focus(); }
      return;
    }
    // reading: the arrows belong to the book; Space only presses a button you have reached with Tab
    if (e.code === 'Space' && tabbed && e.target.closest?.(WINDOWS)) return;
    if (e.code !== 'Space' && KEYS[e.code] && e.target.closest?.('.life, .stats-pop, .more')) return;
    if (KEYS[e.code]) {
      e.preventDefault();
      // let go of a clicked button, or releasing Space would press it again
      if (e.code === 'Space' && e.target.matches?.('button, a, input')) e.target.blur();
      if (!e.repeat) hold(KEYS[e.code], true);
      return;
    }
    if (e.code === 'KeyT' && !e.ctrlKey && !e.metaKey && !e.altKey && !$('talk-btn').hidden && !e.repeat) { talk($('talk-btn').dataset.id); return; }
    if (e.code === 'KeyE' && !e.ctrlKey && !e.metaKey && !e.altKey && !$('shop-btn').hidden && !e.repeat) { openShop(); return; }
    if (e.code === 'Escape' && scene.indoor.id) { scene.onDoor(() => scene.leaveRoom()); return; }
  });
  document.addEventListener('keyup', (e) => { if (KEYS[e.code]) hold(KEYS[e.code], false); });
  window.addEventListener('blur', () => { for (const k of Object.keys(scene.vState.keys)) scene.vState.keys[k] = false; });
  // on a touch screen: a pad of big buttons
  document.querySelectorAll('#pad [data-key]').forEach((btn) => {
    const what = btn.dataset.key;
    const on = (e) => { e.preventDefault(); btn.setPointerCapture?.(e.pointerId); hold(what, true); };
    const off = (e) => { e.preventDefault(); hold(what, false); };
    btn.addEventListener('pointerdown', on);
    btn.addEventListener('pointerup', off);
    btn.addEventListener('pointercancel', off);
    btn.addEventListener('contextmenu', (e) => e.preventDefault());
  });
  scene.onSecret = (s, found, of) => {
    showSecrets(found, of);
    const v = scene.visitorPos();
    pop(v.x, v.y - 8, `Secret found: ${s.name}!`, 'gold');
  };
  showSecrets(scene.secretCount().found, scene.secretCount().of);

  wireDoors();
  const openShop = () => {
    for (const k of Object.keys(scene.vState.keys)) scene.vState.keys[k] = false;
    scene.onDoor(() => scene.enterShop());
  };
  $('shop-btn').onclick = openShop;
  $('btn-write').onclick = () => openWrite();
  $('btn-share').onclick = async () => {
    card(null);
    const url = `${location.origin}${location.pathname.replace(/index\.html$/, '')}`;   // the plain page: no ?t=, no ?s= tags
    const text = 'Mortimer is an AI mole running his own life, live. Nobody tells him what to do.';
    try {
      if (navigator.share) await navigator.share({ title: 'Mortimer the Mole', text, url });
      else { await navigator.clipboard.writeText(`${text} ${url}`); { const v = scene.visitorPos(); pop(v.x, v.y - 8, 'Link copied', 'gold'); }; }
    } catch { /* cancelled */ }
  };
  wireWrite();
  
  wireWelcome();
  wireSupport();
  wireCard();
  // the minimap: drag its window to look around (it snaps back to your rabbit when you let go);
  // click a spot to walk there, or click Mortimer's marker to walk to him
  const mm = $('minimap');
  const mapAt = (e) => {
    const c = mm.getBoundingClientRect();
    const b = scene.worldBounds;
    return { x: b.x + ((e.clientX - c.left) / c.width) * b.w, y: ((e.clientY - c.top) / c.height) * b.h };
  };
  let drag = null;
  mm.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    mm.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, moved: false };
  });
  mm.addEventListener('pointermove', (e) => {
    if (!drag) return;
    if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 4) return;
    drag.moved = true;
    mm.classList.add('dragging');
    scene.look(mapAt(e));
  });
  const release = (e, cancelled) => {
    if (!drag) return;
    const was = drag;
    drag = null;
    mm.classList.remove('dragging');
    scene.look(null);
    if (was.moved || cancelled) return;
    const p = mapAt(e);
    const m = scene.moleMapFeet();
    const b = scene.worldBounds;
    const k = mm.getBoundingClientRect().width / b.w;   // screen px per world px on the map
    if (Math.hypot(p.x - m.x, p.y - m.y) * k < 12) scene.chaseMole();
    else { scene.vState.chase = false; scene.visitorGo(p.x, p.y); }
  };
  mm.addEventListener('pointerup', (e) => release(e, false));
  mm.addEventListener('pointercancel', (e) => release(e, true));
  window.addEventListener('resize', fitWorld);
  // the bar can change height after the first fit (its words and meters arrive later)
  new ResizeObserver(() => requestAnimationFrame(fitWorld)).observe($('world-wrap'));
  phone.addEventListener('change', fitWorld);
}

// ---------- Moments: the clip-worthy bits, each one a quote card to save ----------
const site = () => {
  // the address people can type: this page's own host and folder, without /web/ (works on a custom domain too)
  if (!/^https?:$/.test(location.protocol) || /^(localhost|127\.)/.test(location.hostname)) return SITE;
  return `${location.host}${location.pathname.replace(/\/web\/.*$/, '').replace(/\/$/, '')}`;
};
let shown = null;
async function openCard(m) {
  shown = m;
  try { await Promise.all(['64px "Pixelify Sans"', '44px "Atkinson Hyperlegible"'].map((f) => document.fonts.load(f))); } catch { /* system fonts then */ }
  const when = (() => { const d = new Date(ticks[m.i].at ?? ticks[m.i].ts); return Number.isNaN(d.getTime()) ? `Day ${m.day}` : d.toLocaleDateString([], { day: 'numeric', month: 'short' }); })();
  const c = drawCard($('card-canvas'), m, atlas, when);
  const a = $('card-save');
  a.removeAttribute('href');
  c.toBlob((blob) => { if (blob) { if (a.dataset.url) URL.revokeObjectURL(a.dataset.url); a.dataset.url = URL.createObjectURL(blob); a.href = a.dataset.url; } });
  a.download = `mortimer-${m.kind}-${m.tick}.png`;
  $('card-copy').textContent = 'Copy text';
  if (!$('dlg-card').open) $('dlg-card').showModal();
}
function wireCard() {
  $('card-copy').onclick = async () => {
    if (!shown) return;
    const text = `"${shown.quote}" (Mortimer the Mole, live at ${site()})`;
    try { await navigator.clipboard.writeText(text); $('card-copy').textContent = 'Copied'; } catch { $('card-copy').textContent = 'Could not copy'; }
  };
}

// ---------- Write to him: the visitor letter form (post box, Option B) ----------
let office = null;                       // the resolved post office: {open, url, force}
let officeP = null;                      // the same, as a promise, so it is fetched once and shared
const getOffice = () => (officeP = officeP || postOffice());
countVisit(getOffice);                   // cookieless page-load tally (legal.html#counter)
async function openWrite() {
  leaveWelcome();
  countStep('write');
  office = await getOffice();
  if (office.open && !$('w-name').value) $('w-name').value = myName();
  $('w-posted').hidden = true;
  showMine();
  writePage('new');
  if (!$('dlg-write').open) $('dlg-write').showModal();
  $('w-page').focus();
}
// its two pages, by ribbon once this browser has posted something: a new letter, and your own letters
function writePage(tab) {
  const mine = tab === 'mine';
  for (const [id, on] of [['w-mark-new', !mine], ['w-mark-mine', mine]]) $(id).setAttribute('aria-selected', String(on));
  $('w-mine').hidden = !mine;
  $('write-closed').hidden = mine || office.open;
  $('write-form').hidden = mine || !office.open;
  $('write-close-only').hidden = mine || office.open;
  $('write-h').textContent = mine ? 'Your letters' : 'A letter for Mortimer';
  $('write-sub').textContent = mine ? 'Only this browser remembers which ones are yours.' : office.open ? 'It waits in his post box until he feels like collecting it. He may answer. He may keep it.' : 'He would have read it. Eventually.';
}
// this browser's own letters: read (with the day) or still waiting in his post box
function showMine() {
  const mine = myLetters().slice().reverse();
  $('w-marks').hidden = !mine.length;
  const ul = $('w-mine-rows');
  ul.textContent = '';
  const read = readCodes(ticks);
  setAnswers(ticks);
  const add = (box, tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; e.textContent = text; box.append(e); return e; };
  for (const l of mine) {
    const li = add(ul, 'li', 'pc', ''), at = read[l.code];
    li.append(stamp());
    add(add(li, 'h4', '', ''), 'span', at != null ? 'tag read' : 'tag', at != null ? `Read on ${dayTime(ticks[at])}` : 'Waiting in his post box');
    add(li, 'p', '', l.text || '');
    const ans = answerFor(l.code);
    if (ans) { const a = add(li, 'p', 'answer', ''); add(a, 'b', '', 'He answered: '); a.append(`“${ans}”`); }
  }
}
// the gift picker and the 16x16 drawing pad
let pick = { gift: null, art: BLANK_ART, ink: 14 };
let resetPictures = () => {};
function wirePictures() {
  const gifts = $('w-gifts');
  const tell = () => { $('w-gift-say').textContent = pick.gift ? GIFTS[pick.gift] : 'One fits in the envelope, if you like.'; marks(); };
  // a dot on the button of the page you are not looking at, so you know what is already in the envelope
  const marks = () => { $('w-pick-gift').classList.toggle('has', !!pick.gift); $('w-pick-draw').classList.toggle('has', artInk(pick.art)); };
  for (const id of Object.keys(GIFTS)) {
    const b = document.createElement('button');
    b.type = 'button'; b.append(sticker(id)); b.title = id; b.setAttribute('aria-label', `Gift: ${id}`); b.setAttribute('aria-pressed', 'false');
    b.onclick = () => { pick.gift = pick.gift === id ? null : id; for (const x of gifts.children) x.setAttribute('aria-pressed', String(x === b && pick.gift === id)); tell(); };
    gifts.append(b);
  }
  const cv = $('w-canvas'), pal = $('w-pal');
  const paint = () => { drawArt(cv, pick.art, 13); marks(); };
  PALETTE.forEach((hex, i) => {
    const b = document.createElement('button');
    b.type = 'button'; b.style.background = `#${hex}`; b.setAttribute('aria-label', `Colour ${i + 1}`); b.setAttribute('aria-pressed', String(i === pick.ink));
    b.onclick = () => { pick.ink = i; for (const x of pal.children) x.setAttribute('aria-pressed', String(x === b)); };
    pal.append(b);
  });
  let last = null;
  const cell = (e) => {
    const r = cv.getBoundingClientRect();
    return [Math.min(15, Math.max(0, Math.floor(((e.clientX - r.left) / r.width) * 16))), Math.min(15, Math.max(0, Math.floor(((e.clientY - r.top) / r.height) * 16)))];
  };
  const dot = (e) => {   // every cell on the line from the last one, so a quick drag leaves no gaps
    const [x, y] = cell(e), [x0, y0] = last || [x, y];
    const n = Math.max(Math.abs(x - x0), Math.abs(y - y0), 1);
    for (let k = 1; k <= n; k++) {
      const i = Math.round(y0 + ((y - y0) * k) / n) * 16 + Math.round(x0 + ((x - x0) * k) / n);
      pick.art = pick.art.slice(0, i) + ART_CHARS[pick.ink] + pick.art.slice(i + 1);
    }
    last = [x, y];
    paint();
  };
  let down = false;
  cv.onpointerdown = (e) => { down = true; last = null; cv.setPointerCapture(e.pointerId); dot(e); };
  cv.onpointermove = (e) => { if (down) dot(e); };
  cv.onpointerup = cv.onpointercancel = () => { down = false; last = null; };
  $('w-clear').onclick = () => { pick.art = BLANK_ART; paint(); };
  const show = (draw) => {
    $('w-gift').hidden = draw; $('w-draw').hidden = !draw;
    $('w-pick-gift').setAttribute('aria-pressed', String(!draw)); $('w-pick-draw').setAttribute('aria-pressed', String(draw));
  };
  $('w-pick-gift').onclick = () => show(false);
  $('w-pick-draw').onclick = () => show(true);
  resetPictures = () => {
    pick = { ...pick, gift: null, art: BLANK_ART };
    for (const x of gifts.children) x.setAttribute('aria-pressed', 'false');
    show(false); paint(); tell();
  };
  resetPictures();
}
function wireWrite() {
  wirePictures();
  const f = $('write-form'), say = (t, bad = false) => { $('w-status').textContent = t; $('w-status').classList.toggle('bad', bad); };
  $('w-text').oninput = () => { $('w-count').textContent = `${$('w-text').value.length} / ${TEXT_MAX}`; };
  $('w-close').onclick = $('w-x').onclick = () => $('dlg-write').close();
  $('w-mark-new').prepend(icon('letters')); $('w-mark-mine').prepend(icon('read')); $('w-send').prepend(icon('letters'));
  $('w-mark-new').onclick = () => writePage('new');
  $('w-mark-mine').onclick = () => writePage('mine');
  // a press on the dark around it puts it away; a half written letter is still there next time
  $('dlg-write').addEventListener('click', (e) => {
    const r = $('dlg-write').getBoundingClientRect();
    if (e.target === $('dlg-write') && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) $('dlg-write').close();
  });
  f.onsubmit = async (e) => {
    e.preventDefault();
    const user = $('w-name').value.trim(), text = $('w-text').value.trim();
    const bad = checkName(user) || checkText(text);
    if (bad) { say(bad, true); return; }
    try { localStorage.setItem('moleman.name', JSON.stringify(user)); } catch { /* private mode */ }
    $('w-send').disabled = true;
    say('Licking the stamp...');
    try {
      const hadArt = artInk(pick.art);
      const r = await send(office.url, user, text, $('w-site').value, pick.gift, hadArt ? pick.art : null);
      if (r.ok) {
        rememberLetter(r.code, text);
        resetPictures();
        panel.lastLogKey = null; life.forget();   // so a card already on screen can say "Your letter"
        $('w-text').value = '';
        $('w-count').textContent = `0 / ${TEXT_MAX}`;
        say('');
        $('w-posted').textContent = hadArt ? 'Posted. A person checks drawings before he can see them, then it waits in his post box.' : 'Posted. It is waiting in his post box. He collects when he feels like it, so look under Letters in the book of his life tomorrow for what he made of it.';
        $('w-posted').hidden = false;
        showMine();
        writePage('mine');
        $('w-page').focus();
      } else say(r.say, true);
    } catch {
      say('The post office did not answer. Try again in a bit.', true);
    } finally { $('w-send').disabled = false; }
  };
}

// every popup gets an X at its top right, so nobody has to scroll to the bottom to close it
function wireDialogX() {
  for (const d of document.querySelectorAll('dialog.dlg')) {
    if (d.querySelector(':scope > .dlg-body')) continue;
    let x = d.querySelector('.w-x');
    if (!x) {
      x = document.createElement('button');
      x.type = 'button'; x.className = 'w-x'; x.setAttribute('aria-label', 'Close'); x.textContent = '×';
    }
    x.onclick = () => d.close();
    // the body scrolls on its own, so the X can stick out past the panel's corner
    const body = document.createElement('div'); body.className = 'dlg-body';
    while (d.firstChild) body.append(d.firstChild);
    d.append(x, body);
  }
}

// ---------- first visit: one strip that says who he is ----------
// It never covers him, and it goes after the first thing you do (at once when a window opens, a few
// seconds later when you start to walk).
let leaving = 0;
function leaveWelcome(ms = 0) {
  const w = $('welcome');
  if (w.hidden) return;
  if (ms) { leaving = leaving || setTimeout(leaveWelcome, ms); return; }
  w.hidden = true;
  try { localStorage.setItem('moleman.welcome', '1'); } catch { /* private mode: it shows again next time */ }
}
function wireWelcome() {
  wireDialogX();
  let seen = false;
  try { seen = localStorage.getItem('moleman.welcome') === '1'; } catch { /* private mode: show it */ }
  if (!seen && !VIDEO) {
    const c = $('welcome-face').getContext('2d');
    c.imageSmoothingEnabled = false;
    panel.drawFrame(c, 'feelings', 'joy_portrait');
    $('welcome').hidden = false;
  }
  $('welcome-find').onclick = () => {
    leaveWelcome();
    scene.chaseMole();
    const m = scene.molePos();
    if (!document.body.classList.contains('mole-away')) pop(m.x, m.y - 16, 'Here he is', 'gold');   // already in view: point at him
  };
  $('welcome-x').onclick = () => leaveWelcome();
  welcomeBack(seen);
}

// a returning visitor hears what happened while they were away (moleman.last: when, and which tick)
function welcomeBack(seen) {
  if (VIDEO) return;
  const top = ticks[released(ticks)];
  let last = null;
  try { last = JSON.parse(localStorage.getItem('moleman.last') || 'null'); } catch { /* none */ }
  const save = () => { try { localStorage.setItem('moleman.last', JSON.stringify({ at: Date.now(), tick: ticks[released(ticks)]?.tick ?? 0 })); } catch { /* fine */ } };
  addEventListener('pagehide', save);
  if (!seen || !last || !top || Date.now() - last.at < 30 * 60 * 1000) { save(); return; }
  const fresh = ticks.filter((t) => t.tick > last.tick && t.tick <= top.tick);
  save();
  if (!fresh.length) return;
  const letters = fresh.filter((t) => (t.letters || []).length).length;
  const rent = fresh.filter((t) => (t.world || []).some((w) => w.kind === 'rent_short' || w.kind === 'rent_settled')).length;
  const bits = [`${fresh.length} new thought${fresh.length === 1 ? '' : 's'}`];
  if (letters) bits.push(`${letters} letter${letters === 1 ? '' : 's'} read`);
  if (rent) bits.push('a rent day');
  const el = $('back');
  el.textContent = `Welcome back. While you were away: ${bits.join(', ')}. His diary has it all.`;
  el.hidden = false;
  setTimeout(() => { el.hidden = true; }, 12000);
  el.onclick = () => { el.hidden = true; life.go('diary', null); };
}

// ---------- optional tip jar: a plain link, shown only when web/support.json holds a Ko-fi address ----------
async function wireSupport() {
  try {
    const { url } = await (await fetch('support.json', { cache: 'no-cache' })).json();
    if (typeof url !== 'string' || !/^https:\/\/ko-fi\.com\/[A-Za-z0-9_\-\/]+$/.test(url)) return;
    const a = $('btn-support');
    a.href = url;
    a.hidden = false;
    a.addEventListener('click', () => countStep('support'));
  } catch { /* no tip jar */ }
}

// ---------- doors: a short wipe, and the phone's back button leads out again ----------
function wireDoors() {
  const wipe = $('door-wipe');
  let going = false;
  scene.onDoor = (through) => {
    if (going) return;
    if (scene.reduced) { through(); return; }
    going = true;
    wipe.classList.add('shut');
    setTimeout(() => { through(); setTimeout(() => { wipe.classList.remove('shut'); going = false; }, 80); }, 190);
  };
  scene.indoor.onEnter = () => { history.pushState({ room: 'shop' }, ''); leaveWelcome(); };
  scene.indoor.onLeave = () => { if (history.state?.room) history.back(); };
  scene.indoor.onChange = (room) => $('world-wrap').classList.toggle('indoors', !!room);
  window.addEventListener('popstate', () => { if (scene.indoor.id && !history.state?.room) scene.onDoor(() => scene.leaveRoom()); });
  // a reload inside leaves the history entry behind, with you back on the street
  if (history.state?.room) history.replaceState(null, '');
}

// ---------- video mode ----------
function videoMode() {
  document.body.classList.add('video');
  document.body.classList.toggle('tall', TALL);
  $('video-mark').hidden = false;
  scene.camOnMole = true;
  // the replay recorder keeps his rabbit (the narrator); plain ?video=1 hides it
  if (!REWIND) scene.visitor?.setVisible(false);
}

async function main() {
  loadingMole();
  cfg = await resolveLatest(cfg);
  src = new RunSource(cfg.base);
  try {
    await src.load();
  } catch (e) {
    const hint = cfg.run === 'demo' ? null : `py engine/mole.py --run ${cfg.run} --ticks 48`;
    fail(`No run found at ${cfg.base}. Start one, then reload.`, hint);
    return;
  }
  if (!src.ticks.length) { fail(`The run at ${cfg.base} has no ticks yet. Waiting…`); }
  while (!src.ticks.length) { await new Promise((r) => setTimeout(r, cfg.poll * 1000)); await src.load().catch(() => {}); }
  ticks = pace(src.ticks, cfg.spread * 1000);
  setDays(ticks, src.totals);
  if (ticks[0].v !== CONTRACT_VERSION) {
    const b = $('banner');
    b.hidden = false;
    b.textContent = `This run uses contract v${ticks[0].v}; the viewer was built for v${CONTRACT_VERSION}. Some things may look wrong.`;
  }
  atlas = await loadAtlases();
  panel = new Panel(atlas);

  await new Promise((res) => {
    makeGame('world', (sc) => { scene = sc; res(); });
  });
  scene.onPop = pop;
  window.mortimerScene = scene;   // for poking at it from the browser console
  wire();
  if (VIDEO) videoMode();
  fitWorld();
  requestAnimationFrame(track);

  // start: ?t=<tick> to look back at a moment, else now (the page is live only)
  let start = released(ticks);
  if (cfg.start != null) start = Math.max(0, ticks.findIndex((t) => t.tick >= Number(cfg.start)));
  jump(start);
  // your rabbit sets off to find him straight away, so you open on Mortimer, not an empty street
  if (!VIDEO && cfg.start == null) scene.chaseMole();


  src.onChange((added, prepended = 0) => {
    ticks = pace(src.ticks, cfg.spread * 1000);
    setDays(ticks, src.totals);
    if (prepended) {
      // older days arrived (the full ledger): everything we point at moves down by that many
      idx += prepended;
      if (bubbleAt >= 0) bubbleAt += prepended;
      life.forget();
      if (ticks[idx]) show(idx);
      return;
    }
    if (added < 0) jump(0);
    if (rewinding) rewindUi();
  });
  setTimeout(() => src.backfill(), 3000);
  setInterval(() => src.poll(), cfg.poll * 1000);

  $('loading').classList.add('done');
  setTimeout(() => $('loading').remove(), 800);
  loop();
}

main();
