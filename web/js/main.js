// Playback: replays a run's ledger tick by tick, then follows it live as new lines arrive.
import { runConfig, resolveLatest, RunSource, faceFor, projectsUpTo, isHighlight, CONTRACT_VERSION } from './data.js';
import { makeGame } from './world.js';
import { Panel, clock } from './panel.js';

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
let busy = false;

function loadImage(url) {
  return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error(url)); i.src = url; });
}

async function loadAtlases() {
  const img = {}, json = {};
  await Promise.all(['ui', 'feelings', 'mortimer', 'traders', 'goods'].map(async (k) => {
    json[k] = await (await fetch(`${SPR}${k}.json`)).json();
    img[k] = await loadImage(`${SPR}${k}.png`);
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
const phone = matchMedia('(max-width: 760px)');
const VIEW_ROWS = 180;   // world rows on screen on a desktop: close enough to see your rabbit's ears
function fitWorld() {
  const wrap = $('world-wrap');
  const canvas = $('world').querySelector('canvas');
  if (!canvas || !scene) return;
  document.documentElement.style.setProperty('--dock-h', `${document.querySelector('.dock').offsetHeight}px`);
  const w = wrap.clientWidth;
  if (phone.matches) {
    // whole-number pixels, close up: about 150 rows tall, as much width as fits; the camera follows your rabbit
    const s = Math.max(2, Math.min(4, Math.floor((window.innerHeight * 0.55) / 150)));
    const viewW = Math.min(scene.worldBounds.w, Math.ceil(w / s));
    size(canvas, viewW, Math.ceil((window.innerHeight * 0.55) / s), s);
    document.documentElement.style.setProperty('--world-h', `${canvas.offsetHeight}px`);
    return;
  }
  // desktop: the world fills the whole box at a whole-number scale, close enough that your rabbit
  // and Mortimer read clearly: about 180 rows of the world on screen (a 1080p screen is 6x)
  const h = wrap.clientHeight;
  const s = h >= 360 ? Math.max(2, Math.round(h / VIEW_ROWS)) : h / 180;
  const viewH = Math.ceil(h / s);
  const viewW = Math.min(scene.worldBounds.w, Math.ceil(w / s));
  size(canvas, viewW, viewH, s);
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
  const d = document.createElement('div');
  d.className = `pop ${cls || ''}`;
  d.textContent = text;
  const p = toScreen(x - (scene ? scene.camX() : 0), y);
  d.style.left = `${p.x}px`;
  d.style.top = `${p.y}px`;
  $('pops').append(d);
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
  // a bubble belongs to its tick: the next action clears it
  if (!isHighlight(ticks, i)) { b.hidden = true; bubbleAt = -1; return; }
  bubbleAt = i;
  const p = $('bubble-text');
  p.textContent = '';
  const tag = (t.letters || []).length ? 'After your letter' : t.interest ? `New interest: ${t.interest}` : TAGS[t.event];
  if (tag) { const s = document.createElement('span'); s.className = 'tag'; s.textContent = tag; p.append(s); }
  p.append(t.thought);
  b.hidden = false;
  bubbleSince = performance.now();
}

function track() {
  if (scene) {
    const b = $('bubble');
    const cx = scene.camX();
    const mp = scene.molePos();
    const cy = scene.camY();
    const away = mp.x - cx < -10 || mp.x - cx > scene.scale.width + 10 || mp.y - cy < -10 || mp.y - cy > scene.scale.height + 10;
    // off screen (you are walking elsewhere), his thought waits at the edge nearest him
    b.classList.toggle('away', away);
    const where = $('bubble-where');
    const wtext = !away ? '' : `Mortimer, ${mp.y - cy > scene.scale.height ? 'below' : mp.y - cy < 0 ? 'above' : mp.x - cx < 0 ? 'to the left' : 'to the right'}`;
    if (where.textContent !== wtext) where.textContent = wtext;
    if (!b.hidden && !phone.matches) {
      const m = toScreen(mp.x - cx, mp.y);
      const wr = $('world-wrap').getBoundingClientRect();
      const half = b.offsetWidth / 2;
      const x = Math.max(half + 8, Math.min(wr.width - half - 8, m.x));
      const top = Math.min(wr.height - 12, Math.max(b.offsetHeight + 26, m.y));
      b.style.left = `${x}px`;
      b.style.top = `${top}px`;
      b.style.setProperty('--tail', `${Math.max(16, Math.min(b.offsetWidth - 16, half + (m.x - x)))}px`);
    }
    $('btn-find').setAttribute('aria-pressed', String(!!scene.vState.chase));
    const you = $('you');
    {
      const v = toScreen(scene.visitorPos().x - cx, scene.visitorPos().y);
      you.style.left = `${v.x}px`;
      you.style.top = `${v.y}px`;
      const near = scene.nearPlace();
      const text = near ? near.caption : 'you';
      if (you.textContent !== text) { you.textContent = text; you.classList.toggle('caption', !!near); }
    }
  }
  drawMinimap();
  requestAnimationFrame(track);
}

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
  dot(scene.visitorPos(), 'visitor', '#ffffff');
  dot(scene.molePos(), 'mortimer', '#f0b13b');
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
  $('hud-time').textContent = clock(t);
  const live = i === ticks.length - 1;
  $('hud-mode').textContent = live ? 'LIVE' : 'REPLAY';
  $('hud').classList.toggle('live', live);
  sayThought(i);
  panel.renderLogbook(ticks, i);
  const digs = { 1: 0, 2: 0, 3: 0 };
  for (let k = 0; k <= i; k++) {
    const a = ticks[k].action;
    if (ticks[k].accepted && a?.action === 'dig' && digs[a.layer] != null) digs[a.layer] += 1;
  }
  scene.setDigs(digs);
  const s = $('scrub');
  s.max = String(ticks.length - 1);
  s.value = String(i);
  s.setAttribute('aria-valuetext', `${clock(t)}, tick ${t.tick}`);
}

function jump(i) {
  idx = Math.max(0, Math.min(ticks.length - 1, i));
  const t = ticks[idx];
  t.face = faceFor(t);
  scene.snapTo(t);
  show(idx);
}

async function loop() {
  for (;;) {
    if (playing && !busy && idx < ticks.length - 1) {
      busy = true;
      idx += 1;
      const t = ticks[idx];
      show(idx, true);
      const mine = idx;
      await scene.playTick(t);
      // a thought worth reading holds the story until it can be read
      if (mine === idx && bubbleAt === mine) {
        const left = readMs(t.thought) / Math.sqrt(speed) - (performance.now() - bubbleSince);
        const until = performance.now() + left;
        while (mine === idx && playing && performance.now() < until) await new Promise((r) => setTimeout(r, 100));
      }
      busy = false;
      if (mine === idx) await new Promise((r) => setTimeout(r, 400 / speed));
    } else {
      await new Promise((r) => setTimeout(r, 250));
    }
  }
}

function setPlaying(p) {
  playing = p;
  $('btn-play').textContent = p ? 'Pause' : 'Play';
  $('btn-play').setAttribute('aria-pressed', String(p));
}

function wire() {
  $('btn-play').onclick = () => setPlaying(!playing);
  const speeds = [1, 2, 4, 8];
  $('btn-speed').onclick = () => {
    speed = speeds[(speeds.indexOf(speed) + 1) % speeds.length];
    scene.setSpeed(speed);
    $('btn-speed').textContent = `${speed}×`;
  };
  $('scrub').oninput = (e) => { busy = false; jump(Number(e.target.value)); };
  $('btn-now').onclick = () => { busy = false; jump(ticks.length - 1); setPlaying(true); };
  const rm = $('reduced');
  rm.checked = matchMedia('(prefers-reduced-motion: reduce)').matches;
  scene.reduced = rm.checked;
  rm.onchange = () => { scene.reduced = rm.checked; };
  $('btn-more').onclick = () => { $('more').hidden = !$('more').hidden; };
  $('mini').onclick = () => {
    const pop = $('stats-pop');
    pop.hidden = !pop.hidden;
    $('mini').setAttribute('aria-expanded', String(!pop.hidden));
  };

  // drawers: diary or ledger, one at a time
  const drawer = $('drawer');
  let open = null;
  document.querySelectorAll('[data-drawer]').forEach((b) => {
    b.onclick = () => {
      const which = b.dataset.drawer;
      open = open === which ? null : which;
      drawer.hidden = !open;
      $('diary').hidden = open !== 'diary';
      $('ledger').hidden = open !== 'ledger';
      document.querySelectorAll('[data-drawer]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.drawer === open)));
      if (open) panel.render(ticks, idx, src.state);
    };
  });
  $('drawer-close').onclick = () => { open = null; drawer.hidden = true; document.querySelectorAll('[data-drawer]').forEach((x) => x.setAttribute('aria-pressed', 'false')); };
  const logT = $('log-toggle');
  const setLog = (open) => { $('log-rows').hidden = !open; logT.setAttribute('aria-expanded', String(open)); };
  setLog(true);
  logT.onclick = () => setLog($('log-rows').hidden);
  $('every').onchange = () => panel.renderDiary(ticks, idx);

  // your rabbit: only on your screen, Mortimer never sees it. This walks it over to him.
  $('btn-find').onclick = () => scene.chaseMole();
  $('world').addEventListener('pointerdown', (e) => {
    const c = $('world').querySelector('canvas').getBoundingClientRect();
    scene.visitorTo(((e.clientX - c.left) / c.width) * scene.scale.width, ((e.clientY - c.top) / c.height) * scene.scale.height + scene.camY());
  });
  // your rabbit: arrows or WASD run and climb, Space (or Up, or Z) jumps, Down drops through planks
  const KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'jump', KeyZ: 'jump', KeyK: 'jump' };
  const hold = (what, on) => {
    const k = scene.vState.keys;
    if (on && !k[what] && (what === 'jump' || what === 'up' || what === 'down')) scene.press(what);
    k[what] = on;
  };
  document.addEventListener('keydown', (e) => {
    if (e.target.closest?.('textarea, input[type=text], dialog')) return;
    if (KEYS[e.code]) { e.preventDefault(); if (!e.repeat) hold(KEYS[e.code], true); return; }
    // the replay: P plays and pauses, [ and ] step a tick
    if (e.code === 'KeyP') { setPlaying(!playing); }
    if (e.code === 'BracketRight') { busy = false; jump(idx + 1); }
    if (e.code === 'BracketLeft') { busy = false; jump(idx - 1); }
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

  const openGallery = () => { panel.renderGallery(ticks, idx); $('dlg-gallery').showModal(); };
  $('btn-gallery').onclick = openGallery;
  const letterCmd = () => {
    const text = $('letter').value.replace(/["\\\n\r`$]/g, ' ').trim();
    $('letter-cmd').textContent = `py engine/mole.py --run ${cfg.run === 'demo' ? 'first' : cfg.run} --message "${text}"`;
  };
  $('letter').oninput = letterCmd;
  $('btn-write').onclick = () => { letterCmd(); $('dlg-write').showModal(); $('more').hidden = true; };
  $('btn-copy').onclick = async () => {
    try { await navigator.clipboard.writeText($('letter-cmd').textContent); $('btn-copy').textContent = 'Copied'; } catch { $('btn-copy').textContent = 'Select and copy it'; }
  };
  $('btn-raw').onclick = () => {
    $('more').hidden = true;
    const ul = $('raw-links');
    ul.textContent = '';
    for (const f of ['ledger.jsonl', 'state.json', 'diary.md']) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = cfg.base + f; a.textContent = f; a.target = '_blank'; a.rel = 'noopener';
      li.append(a);
      ul.append(li);
    }
    const li = document.createElement('li');
    li.textContent = `${ticks.length} ticks, contract v${ticks[0]?.v ?? '?'}, source ${cfg.base}`;
    ul.append(li);
    $('dlg-raw').showModal();
  };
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
    const m = scene.moleFeet();
    const b = scene.worldBounds;
    const k = mm.getBoundingClientRect().width / b.w;   // screen px per world px on the map
    if (Math.hypot(p.x - m.x, p.y - m.y) * k < 12) scene.chaseMole();
    else { scene.vState.chase = false; scene.visitorGo(p.x, p.y); }
  };
  mm.addEventListener('pointerup', (e) => release(e, false));
  mm.addEventListener('pointercancel', (e) => release(e, true));
  window.addEventListener('resize', fitWorld);
  phone.addEventListener('change', fitWorld);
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
  ticks = src.ticks;
  if (ticks[0].v !== CONTRACT_VERSION) {
    const b = $('banner');
    b.hidden = false;
    b.textContent = `This run uses contract v${ticks[0].v}; the viewer was built for v${CONTRACT_VERSION}. Some things may look wrong.`;
  }
  const atlas = await loadAtlases();
  panel = new Panel(atlas);
  panel.onJump = (k) => { busy = false; jump(k); };

  await new Promise((res) => {
    makeGame('world', (sc) => { scene = sc; res(); });
  });
  scene.onPop = pop;
  window.mortimerScene = scene;   // for poking at it from the browser console
  wire();
  fitWorld();
  requestAnimationFrame(track);

  // start: ?t=<tick>, else the start of the latest day, so there is always a day to watch
  let start;
  if (cfg.start != null) start = Math.max(0, ticks.findIndex((t) => t.tick >= Number(cfg.start)));
  else {
    const lastDay = ticks[ticks.length - 1].day;
    start = ticks.findIndex((t) => t.day === lastDay);
  }
  jump(Math.max(0, start - 1));
  if (start === 0) { idx = -1; }

  src.onChange((added) => {
    ticks = src.ticks;
    if (added < 0) jump(0);
    else $('scrub').max = String(ticks.length - 1);
  });
  setInterval(() => src.poll(), cfg.poll * 1000);

  $('loading').classList.add('done');
  setTimeout(() => $('loading').remove(), 800);
  loop();
}

main();
