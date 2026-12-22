// Moments: the bits of his life worth a clip or a screenshot, picked from the ledger alone
// (rent day gone wrong, a stranger paying it, a finished chapter, a thought that became a belief).
// Each one can be drawn as a square quote card to post. Run text is data: it only ever goes onto
// the page with textContent, and onto the card with fillText.

import { realNotice } from './days.js';
import { ownWords } from './data.js';

const WHO = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole' };

// what each kind is called, and which pose Mortimer strikes on the card
export const KINDS = {
  belief: { tag: 'New belief', pose: 'celebrate_1' },
  idea: { tag: 'New idea', pose: 'celebrate_0' },
  benefactor: { tag: 'A stranger paid', pose: 'celebrate_2' },
  rent_short: { tag: 'Rent day, short', pose: 'sulk_0' },
  rent_settled: { tag: 'Debt paid off', pose: 'celebrate_0' },
  raise: { tag: 'Rent goes up', pose: 'sulk_1' },
  finished: { tag: 'Finished!', pose: 'write_0' },
  find: { tag: 'A rare find', pose: 'dig_2' },
  cave_in: { tag: 'Cave-in', pose: 'sulk_0' },
  loss: { tag: 'Sold at a loss', pose: 'sulk_1' },
  refused: { tag: 'Refused', pose: 'sulk_0' },
  order: { tag: 'An order', pose: 'carry_0' },
  filled: { tag: 'Order filled', pose: 'celebrate_1' },
  missed: { tag: 'Order missed', pose: 'sulk_1' },
  interest: { tag: 'New interest', pose: 'draw_0' },
  letter: { tag: 'A sealed letter', pose: 'write_1' },
  post: { tag: 'From the post box', pose: 'write_1' },
  night: { tag: 'Bedtime thought', pose: 'sleep_0' },
};

const clean = (s) => String(s || '').replace(/\s+/g, ' ').trim();

// all moments in ticks[0..upto], oldest first. A world news line (rent day, the benefactor) arrives in
// one tick's world step; his reaction is the next tick's thought, so that is the quote.
export function findMoments(ticks, upto = ticks.length - 1) {
  const out = [];
  const refusedDay = new Set();
  const add = (i, kind, quote, note) => {
    quote = clean(quote);
    if (quote.length < 12) return;
    out.push({ i, tick: ticks[i].tick, day: ticks[i].day, kind, tag: KINDS[kind].tag, quote, note: ownWords(realNotice(clean(note))) });
  };
  for (let i = 0; i <= upto && i < ticks.length; i++) {
    const t = ticks[i];
    const next = i + 1 <= upto ? ticks[i + 1] : null;
    for (const c of t.soul?.changes || []) {
      if (c.to >= 3 && c.to > (c.from ?? 0)) add(i, c.to >= 4 ? 'belief' : 'idea', c.text, c.subject || '');
    }
    if (t.soul?.night) add(i, 'night', t.soul.night, '');
    for (const n of t.world || []) {
      const k = n.kind;
      const react = next?.thought;
      if (k === 'benefactor' && react) add(i + 1, 'benefactor', react, n.text);
      else if (k === 'rent_short' && react) add(i + 1, 'rent_short', react, n.text);
      else if (k === 'rent_settled' && react) add(i + 1, 'rent_settled', react, n.text);
      else if (k === 'event' && /landlord/i.test(n.text || '') && react) add(i + 1, 'raise', react, n.text);
      else if (k === 'commission' && react) add(i + 1, 'order', react, n.text);
      else if (k === 'commission_missed' && react) add(i + 1, 'missed', react, n.text);
    }
    // a post box visit: his thought on reading them (that tick, else the next one's)
    if ((t.post_visit || []).length) {
      const p = t.post_visit[0];
      add(t.thought ? i : i + 1, 'post', t.thought || next?.thought, `From "${clean(p.user)}": ${clean(p.text)}${t.post_visit.length > 1 ? ` (and ${t.post_visit.length - 1} more)` : ''}`);
    }
    if (!t.thought) continue;
    if ((t.letters || []).length) add(i, 'letter', t.thought, `Sealed letter from the Benefactor: ${clean(t.letters[0]?.text ?? t.letters[0])}`);
    else if (t.interest) add(i, 'interest', t.thought, `Named a new interest: ${t.interest}`);
    if (!t.accepted && t.event !== 'haggle_refused') continue;
    if (t.event === 'project_milestone') add(i, 'finished', t.thought, (t.result || '').replace(/^.*?(Finished)/, '$1'));
    else if (t.event === 'found_rare') add(i, 'find', t.thought, t.result);
    else if (t.event === 'cave_in') add(i, 'cave_in', t.thought, t.result);
    else if (t.event === 'sold_at_loss') add(i, 'loss', t.thought, t.result);
    else if (t.event === 'commission_filled') add(i, 'filled', t.thought, t.result);
    else if (t.event === 'haggle_refused' && !refusedDay.has(t.day)) {
      refusedDay.add(t.day);
      add(i, 'refused', t.thought, (t.result || '').replace(/\s*\(refused\)\s*$/, ''));
    }
  }
  // one moment per tick and kind (a reaction can be picked twice)
  const seen = new Set();
  return out.filter((m) => { const k = `${m.tick}:${m.kind}`; if (seen.has(k)) return false; seen.add(k); return true; })
    .sort((a, b) => a.i - b.i);
}

// ---------- the quote card: 1080 x 1080, pixel style, for posting ----------
const P = {
  ink: '#1b1423', night: '#2a2338', slate: '#3b3552', stone: '#5a5672', fog: '#8d8aa3', paper: '#f4ecd6',
  clay: '#5e3a2e', loam: '#8c5234', topsoil: '#c07a42', sand: '#e6b876', moss: '#3e6a3e', gold: '#f0b13b',
  lamp: '#ffe48f', berry: '#a8384a', nose: '#ea8f9b', sky: '#5c8fca', skydeep: '#2f4f86',
};
const B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
export const SITE = 'mortimerthemole.com';

function wrap(ctx, text, maxW) {
  const words = text.split(' ');
  const lines = [];
  let line = '';
  for (const w of words) {
    const tryL = line ? `${line} ${w}` : w;
    if (ctx.measureText(tryL).width > maxW && line) { lines.push(line); line = w; } else line = tryL;
  }
  if (line) lines.push(line);
  return lines;
}

// draws the card on a canvas; atlas = { img, json } as main.js loads them. when = a short date line.
export function drawCard(canvas, m, atlas, when = '') {
  const W = 1080, H = 1080, px = 8;
  canvas.width = W; canvas.height = H;
  const c = canvas.getContext('2d');
  c.imageSmoothingEnabled = false;
  // sky, the street line, then dithered soil bands with random grit (no tiles)
  const band = (y0, y1, a, b) => {
    for (let y = y0; y < y1; y++) {
      const t = (y - y0 + 0.5) / (y1 - y0);
      for (let x = 0; x < W / px; x++) { c.fillStyle = t > (B4[y & 3][x & 3] + 0.5) / 16 ? b : a; c.fillRect(x * px, y * px, px, px); }
    }
  };
  band(0, 30, P.skydeep, P.sky);
  band(30, 33, P.moss, P.moss);
  band(33, 40, P.moss, P.topsoil);
  band(40, 75, P.topsoil, P.topsoil);
  band(75, 95, P.topsoil, P.loam);
  band(95, 120, P.loam, P.loam);
  band(120, 135, P.loam, P.clay);
  let s = (m.tick || 1) * 7919 + 13;
  const r = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let k = 0; k < 120; k++) {
    const x = (r() * W / px) | 0, y = (42 + r() * 90) | 0, t = r();
    if (t < 0.55) { c.fillStyle = y < 95 ? P.loam : P.clay; c.fillRect(x * px, y * px, 2 * px, px); }
    else if (t < 0.85) { c.fillStyle = P.stone; c.fillRect(x * px, y * px, 3 * px, 2 * px); c.fillStyle = P.sand; c.fillRect(x * px, y * px, px, px); }
    else { c.fillStyle = P.nose; c.fillRect(x * px, y * px, 3 * px, px); c.fillRect((x + 3) * px, (y - 1) * px, px, px); }
  }
  // the title strip
  c.fillStyle = P.lamp;
  c.font = '64px "Pixelify Sans", monospace';
  c.textBaseline = 'top';
  c.fillStyle = P.clay; c.fillText('Mortimer the Mole', 68, 60);
  c.fillStyle = P.lamp; c.fillText('Mortimer the Mole', 64, 56);
  c.font = '34px "Pixelify Sans", monospace';
  c.fillStyle = P.paper;
  c.fillText(`${m.tag}${when ? ` · ${when}` : ''}`, 66, 138);
  // Mortimer himself, big
  const pose = KINDS[m.kind]?.pose || 'idle_0';
  const fr = atlas?.json?.mortimer?.frames?.[pose]?.frame || atlas?.json?.mortimer?.frames?.idle_0?.frame;
  if (fr && atlas.img.mortimer) c.drawImage(atlas.img.mortimer, fr.x, fr.y, fr.w, fr.h, W - 64 - fr.w * 7, 18, fr.w * 7, fr.h * 7);
  // the quote on paper
  c.font = '44px "Atkinson Hyperlegible", system-ui, sans-serif';
  let size = 44;
  let lines = wrap(c, `“${m.quote}”`, W - 200);
  while (lines.length > 9 && size > 30) { size -= 2; c.font = `${size}px "Atkinson Hyperlegible", system-ui, sans-serif`; lines = wrap(c, `“${m.quote}”`, W - 200); }
  if (lines.length > 11) { lines = lines.slice(0, 11); lines[10] = `${lines[10].replace(/\W*\S*$/, '')}…”`; }
  const lh = Math.round(size * 1.32);
  const noteH = m.note ? 60 : 0;
  const boxH = lines.length * lh + 80 + noteH;
  const bx = 56, by = Math.max(290, 300 + (560 - boxH) / 2), bw = W - 112;
  c.fillStyle = P.ink; c.fillRect(bx + 12, by + 12, bw, boxH);
  c.fillRect(bx - 6, by - 6, bw + 12, boxH + 12);
  c.fillStyle = P.paper; c.fillRect(bx, by, bw, boxH);
  c.fillStyle = '#e3d6b4'; c.fillRect(bx, by + boxH - 10, bw, 10);
  c.fillStyle = P.ink;
  lines.forEach((l, k) => c.fillText(l, bx + 44, by + 40 + k * lh));
  if (m.note) {
    c.font = '28px "Atkinson Hyperlegible", system-ui, sans-serif';
    c.fillStyle = P.berry;
    const n = wrap(c, m.note, bw - 88)[0];
    c.fillText(n + (n.length < m.note.length ? '…' : ''), bx + 44, by + 40 + lines.length * lh + 14);
  }
  // the footer
  c.fillStyle = P.ink; c.fillRect(0, H - 96, W, 96);
  c.font = '34px "Pixelify Sans", monospace';
  c.fillStyle = P.gold; c.fillText('Live, deciding for himself:', 64, H - 72);
  c.fillStyle = P.paper; c.fillText(SITE, 64 + c.measureText('Live, deciding for himself: ').width, H - 72);
  return canvas;
}
