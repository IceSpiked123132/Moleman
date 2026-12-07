// Playback: replays a run's ledger tick by tick, then follows it live as new lines arrive.
import { runConfig, RunSource, faceFor, projectsUpTo, CONTRACT_VERSION } from './data.js';
import { makeGame } from './world.js';
import { Panel, clock, shortResult } from './panel.js';

const $ = (id) => document.getElementById(id);
const cfg = runConfig();
const src = new RunSource(cfg.base);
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
  await Promise.all(['ui', 'feelings', 'mortimer'].map(async (k) => {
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

// ---------- world size: whole-number scale when it fits, else fill the phone width ----------
function fitWorld() {
  const wrap = $('world-wrap');
  const canvas = $('world').querySelector('canvas');
  if (!canvas) return;
  const avail = wrap.parentElement.clientWidth - 6;
  const availH = window.innerWidth <= 900 ? window.innerHeight * 0.42 : window.innerHeight * 0.66;
  let s = Math.min(Math.floor(avail / 320), Math.floor(availH / 180));
  if (s < 2) s = Math.min(avail / 320, availH / 180);
  canvas.style.width = `${Math.floor(320 * s)}px`;
  canvas.style.height = `${Math.floor(180 * s)}px`;
}

// ---------- pops: crisp HTML text over the canvas ----------
function pop(x, y, text, cls) {
  const d = document.createElement('div');
  d.className = `pop ${cls || ''}`;
  d.textContent = text;
  d.style.left = `${(x / 320) * 100}%`;
  d.style.top = `${(y / 180) * 100}%`;
  $('pops').append(d);
  setTimeout(() => d.remove(), 1200 / Math.max(1, speed / 2));
}

// ---------- show one tick ----------
function show(i) {
  const t = ticks[i];
  t.face = faceFor(t);
  panel.render(ticks, i, src.state);
  let drawings = 0, chapters = 0;
  for (const p of projectsUpTo(ticks, i)) {
    if (p.kind === 'draw') drawings += p.milestones;
    if (p.kind === 'write') chapters += p.milestones;
  }
  scene.setProgress(drawings, chapters);
  $('hud-time').textContent = clock(t);
  const live = i === ticks.length - 1;
  $('hud-mode').textContent = live ? 'LIVE' : 'REPLAY';
  $('hud').classList.toggle('live', live);
  const cap = $('caption');
  cap.textContent = '';
  const q = document.createElement('q');
  q.textContent = t.thought || '(no thought given)';
  const res = document.createElement('span');
  res.className = 'res';
  res.textContent = `Tick ${t.tick}: ${shortResult(t)}`;
  cap.append(q, res);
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
      show(idx);
      const mine = idx;
      await scene.playTick(t);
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
  document.querySelectorAll('[data-speed]').forEach((b) => {
    b.onclick = () => {
      speed = Number(b.dataset.speed);
      scene.setSpeed(speed);
      document.querySelectorAll('[data-speed]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    };
  });
  $('scrub').oninput = (e) => { busy = false; jump(Number(e.target.value)); };
  $('btn-now').onclick = () => { busy = false; jump(ticks.length - 1); setPlaying(true); };
  const rm = $('reduced');
  rm.checked = matchMedia('(prefers-reduced-motion: reduce)').matches;
  scene.reduced = rm.checked;
  rm.onchange = () => { scene.reduced = rm.checked; };
  document.addEventListener('keydown', (e) => {
    if (e.target.closest('textarea, input, dialog')) return;
    if (e.code === 'Space') { e.preventDefault(); setPlaying(!playing); }
    if (e.code === 'ArrowRight') { busy = false; jump(idx + 1); }
    if (e.code === 'ArrowLeft') { busy = false; jump(idx - 1); }
  });

  // phone tabs: diary, ledger (moved into the sheet), gallery
  const ledger = $('ledger');
  const home = ledger.parentElement;
  const phone = matchMedia('(max-width: 900px)');
  const placeLedger = () => {
    if (phone.matches) $('tab-ledger-slot').append(ledger); else home.append(ledger);
    showTab(phone.matches ? currentTab : 'diary');
  };
  let currentTab = 'diary';
  const showTab = (tab) => {
    if (tab === 'gallery') { openGallery(); return; }
    currentTab = tab;
    $('diary').hidden = phone.matches && tab !== 'diary';
    ledger.hidden = phone.matches && tab !== 'ledger';
    document.querySelectorAll('.tab').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tab === tab)));
  };
  document.querySelectorAll('.tab').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  phone.addEventListener('change', () => { placeLedger(); fitWorld(); });
  placeLedger();

  const openGallery = () => { panel.renderGallery(ticks, idx); $('dlg-gallery').showModal(); };
  $('btn-gallery').onclick = openGallery;
  const letterCmd = () => {
    const text = $('letter').value.replace(/["\\\n\r`$]/g, ' ').trim();
    $('letter-cmd').textContent = `py engine/mole.py --run ${cfg.run === 'demo' ? 'first' : cfg.run} --message "${text}"`;
  };
  $('letter').oninput = letterCmd;
  $('btn-write').onclick = () => { letterCmd(); $('dlg-write').showModal(); };
  $('btn-copy').onclick = async () => {
    try { await navigator.clipboard.writeText($('letter-cmd').textContent); $('btn-copy').textContent = 'Copied'; } catch { $('btn-copy').textContent = 'Select and copy it'; }
  };
  $('btn-raw').onclick = () => {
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
  window.addEventListener('resize', fitWorld);
}

async function main() {
  loadingMole();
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

  await new Promise((res) => {
    makeGame('world', (sc) => { scene = sc; res(); });
  });
  scene.onPop = pop;
  wire();
  fitWorld();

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
