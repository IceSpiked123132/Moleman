// The market screen: what the traders pay for each good, as graphs. It reads state.hist
// (CONTRACTS.md v1: the last 48 bid prices per trader:good, one a tick) and the ledger's trades.
// Nothing here is model text except trade results, and those only go on the page as textContent.

import { dayTime, msOfTick } from './days.js';

export const GOODS = ['worm', 'root', 'pebble', 'crystal', 'fossil', 'trinket', 'jewel'];
export const TICKER = { worm: 'WRM', root: 'ROOT', pebble: 'PBBL', crystal: 'CRYS', fossil: 'FOSL', trinket: 'TRNK', jewel: 'JWL' };
export const TRADER_NAME = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole' };
export const TRADER_COLOUR = { pip: '#f0b13b', bram: '#8fe0d4', vole: '#ea8f9b' };
const UP = '#c2dc72', DOWN = '#d9533b', FLAT = '#8d8aa3';

// The price series at the tick being shown. hist's last entry belongs to state.tick, one per tick
// before it, so looking back cuts the newest prices off (no spoilers from the future).
export function seriesAt(state, tick) {
  const hist = state?.hist || {};
  const cut = Math.max(0, (state?.tick ?? tick) - (tick ?? state?.tick ?? 0));
  const out = {};
  for (const [key, arr] of Object.entries(hist)) {
    const [tid, good] = key.split(':');
    if (!GOODS.includes(good) || !Array.isArray(arr)) continue;
    const vals = arr.slice(0, Math.max(0, arr.length - cut)).map(Number).filter(Number.isFinite);
    if (!vals.length) continue;
    const end = (state?.tick ?? 0) - cut;
    (out[good] ||= {})[tid] = { vals, end };   // vals[k] is the price at tick end - (len - 1 - k)
  }
  return out;
}

// One row per good: the best price on offer now, and how it moved over the last day (24 ticks).
export function board(series) {
  const rows = [];
  for (const good of GOODS) {
    const by = series[good];
    if (!by) continue;
    let best = null;
    for (const [tid, s] of Object.entries(by)) {
      const now = s.vals[s.vals.length - 1];
      if (!best || now > best.now) best = { tid, now, s };
    }
    const v = best.s.vals;
    const then = v[Math.max(0, v.length - 25)];
    const pct = then ? ((best.now - then) / then) * 100 : 0;
    const lo = Math.min(...v), hi = Math.max(...v);
    rows.push({ good, ticker: TICKER[good], best: best.tid, now: best.now, pct, lo, hi, spark: v });
  }
  return rows;
}

// His trades up to ledger index i: tick, sell or buy, good, trader, qty and the price each.
export function tradesUpTo(ticks, i) {
  const out = [];
  for (let k = 0; k <= i && k < ticks.length; k++) {
    const t = ticks[k];
    if (!t.accepted || !['sold', 'sold_at_loss', 'bought'].includes(t.event)) continue;
    const a = t.action || {};
    const m = /\((\d+(?:\.\d+)?) each/.exec(t.result || '');
    const q = /(?:Sold|Bought) (\d+)/.exec(t.result || '');
    if (!GOODS.includes(a.good)) continue;
    out.push({ tick: t.tick, side: t.event === 'bought' ? 'buy' : 'sell', good: a.good, trader: a.trader,
      qty: q ? Number(q[1]) : Number(a.qty) || 0, each: m ? Number(m[1]) : null, loss: t.event === 'sold_at_loss' });
  }
  return out;
}

// ---- the funny bits: one line per good, picked by direction, steady for a whole tick ----
const QUIPS = {
  up: [
    '{T} up {P}. Analysts credit "vibes".',
    '{T} up {P}. Pip denies everything.',
    '{T} rallies {P}. Mortimer claims he saw it coming. He did not.',
    '{T} up {P}. A bubble, says Bram, who is long {G}s.',
    '{T} climbs {P} on rumours of a hungry bird.',
  ],
  down: [
    '{T} down {P}. Panic in the burrows.',
    '{T} slides {P}. Mortimer blames the moon.',
    '{T} down {P}. Madame Vole is "not surprised, darling".',
    '{T} sinks {P}. Someone dumped a sack of {G}s. It was Mortimer.',
    '{T} off {P}. Analysts recommend lying very still.',
  ],
  flat: [
    '{T} flat. Like the soil. Like Mortimer\'s prospects.',
    '{T} unchanged. Traders seen yawning.',
    '{T} steady. Nobody has thought about {G}s all day.',
    '{T} going nowhere, which is also where Mortimer is going.',
  ],
};
export function quip(row, salt = 0) {
  const dir = row.pct >= 1 ? 'up' : row.pct <= -1 ? 'down' : 'flat';
  const list = QUIPS[dir];
  const h = [...row.good].reduce((a, c) => a + c.charCodeAt(0), 0) + salt;
  return list[h % list.length].replace('{T}', row.ticker).replace('{P}', `${Math.abs(row.pct).toFixed(0)}%`).replace(/\{G\}/g, row.good);
}

// The ticker tape: market news from the world, his own trades as headlines, and a quip per good.
export function headlines(rows, trades, news, tick) {
  const out = [];
  for (const n of news || []) {
    if (n.kind === 'event' && (tick == null || n.tick <= tick)) out.push(String(n.text || '').toUpperCase());
  }
  const last = trades.slice(-3).reverse();
  for (const tr of last) {
    if (tr.side === 'sell') out.push(tr.loss ? `MORTIMER SELLS ${tr.qty} ${tr.good.toUpperCase()} AT A LOSS. SHAREHOLDERS (HIM) FURIOUS`
      : `MORTIMER UNLOADS ${tr.qty} ${tr.good.toUpperCase()} TO ${TRADER_NAME[tr.trader]?.toUpperCase() || 'A TRADER'}${tr.each ? ` AT ${tr.each.toFixed(1)}` : ''}`);
    else out.push(`MORTIMER BUYS ${tr.qty} ${tr.good.toUpperCase()}. "AN INVESTMENT," HE SAYS, CHEWING`);
  }
  for (const r of rows) out.push(quip(r, tick || 0).toUpperCase());
  out.push('RENT REMAINS UNMOVED BY MARKET CONDITIONS');
  return out;
}

export const fmt = (p) => (p >= 10 ? p.toFixed(1) : p.toFixed(2));
export const arrow = (pct) => (pct >= 1 ? '▲' : pct <= -1 ? '▼' : '■');
export const trendColour = (pct) => (pct >= 1 ? UP : pct <= -1 ? DOWN : FLAT);

// ---- drawing: tiny canvases, scaled up with pixelated rendering, so it looks like the world ----
export function drawSpark(c, vals, colour) {
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height;
  ctx.clearRect(0, 0, w, h);
  if (!vals.length) return;
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  ctx.fillStyle = colour;
  let py = null;
  for (let x = 0; x < w; x++) {
    const v = vals[Math.round((x / Math.max(1, w - 1)) * (vals.length - 1))];
    const y = hi === lo ? Math.floor(h / 2) : Math.round((h - 1) - ((v - lo) / span) * (h - 1));
    const a = py == null ? y : py;
    ctx.fillRect(x, Math.min(a, y), 1, Math.abs(a - y) + 1);
    py = y;
  }
}

// the big chart: every trader's price for one good, his trades as coins on the line
export function drawChart(c, by, trades, endTick) {
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height, pad = 2;
  ctx.fillStyle = '#1b1423';
  ctx.fillRect(0, 0, W, H);
  const all = Object.values(by).flatMap((s) => s.vals).concat(trades.map((t) => t.each).filter(Number.isFinite));
  if (!all.length) return null;
  let lo = Math.min(...all), hi = Math.max(...all);
  if (hi - lo < hi * 0.1) { const m = (hi + lo) / 2; lo = m - Math.max(0.5, m * 0.08); hi = m + Math.max(0.5, m * 0.08); }
  lo = Math.max(0, lo);
  const n = Math.max(...Object.values(by).map((s) => s.vals.length));
  const start = endTick - (n - 1);
  const X = (tick) => pad + Math.round(((tick - start) / Math.max(1, n - 1)) * (W - 2 * pad - 1));
  const Y = (v) => pad + Math.round((1 - (v - lo) / (hi - lo)) * (H - 2 * pad - 1));
  // dotted grid: a line a day (24 ticks), four across
  ctx.fillStyle = '#3b3552';
  for (let k = 1; k < 4; k++) { const y = pad + Math.round((k / 4) * (H - 2 * pad)); for (let x = 0; x < W; x += 2) ctx.fillRect(x, y, 1, 1); }
  for (let t = start; t <= endTick; t++) if (t % 24 === 0) { const x = X(t); for (let y = 0; y < H; y += 2) ctx.fillRect(x, y, 1, 1); }
  for (const [tid, s] of Object.entries(by)) {
    ctx.fillStyle = TRADER_COLOUR[tid] || '#f4ecd6';
    const off = s.end - (s.vals.length - 1);
    let px = null, py = null;
    s.vals.forEach((v, k) => {
      const x = X(off + k), y = Y(v);
      if (px != null) {
        for (let xx = px; xx <= x; xx++) {
          const yy = Math.round(py + ((y - py) * (xx - px)) / Math.max(1, x - px));
          ctx.fillRect(xx, yy, 1, 1);
          if (xx > px) { const prev = Math.round(py + ((y - py) * (xx - 1 - px)) / Math.max(1, x - px)); ctx.fillRect(xx, Math.min(prev, yy), 1, Math.abs(prev - yy) + 1); }
        }
        // always close the step: a steep jump inside one pixel column (or one column apart) leaves no gap
        ctx.fillRect(x, Math.min(py, y), 1, Math.abs(py - y) + 1);
      }
      px = x; py = y;
    });
  }
  // his trades: a gold coin where he sold, a pink one where he bought, a red one for a loss
  for (const t of trades) {
    if (t.tick < start || t.tick > endTick || !Number.isFinite(t.each)) continue;
    const x = X(t.tick), y = Y(t.each);
    ctx.fillStyle = '#1b1423';
    ctx.fillRect(x - 2, y - 2, 5, 5);
    ctx.fillStyle = t.loss ? DOWN : t.side === 'buy' ? '#ea8f9b' : '#ffe48f';
    ctx.fillRect(x - 1, y - 2, 3, 5); ctx.fillRect(x - 2, y - 1, 5, 3);
  }
  return { lo, hi, start, end: endTick };
}

// ---- a 3x5 pixel font for the screen in town (world pixels, no smoothing) ----
const F = {
  A: '010101111101101', B: '110101110101110', C: '011100100100011', D: '110101101101110', E: '111100110100111',
  F: '111100110100100', G: '011100101101011', H: '101101111101101', I: '111010010010111', J: '001001001101010',
  K: '101101110101101', L: '100100100100111', M: '101111111101101', N: '110101101101101', O: '010101101101010',
  P: '110101110100100', Q: '010101101110011', R: '110101110101101', S: '011100010001110', T: '111010010010010',
  U: '101101101101111', V: '101101101101010', W: '101101111111101', X: '101101010101101', Y: '101101010010010',
  Z: '111001010100111', 0: '111101101101111', 1: '010110010010111', 2: '110001010100111', 3: '110001010001110',
  4: '101101111001001', 5: '111100110001110', 6: '011100111101111', 7: '111001010010010', 8: '111101111101111',
  9: '111101111001110', '.': '000000000000010', '%': '101001010100101', '+': '000010111010000', '-': '000000111000000',
  '▲': '000010111000000', '▼': '000000111010000', '■': '000111111111000', ':': '000010000010000', '!': '010010010000010',
  "'": '010010000000000', ' ': '000000000000000',
};
export function pixelText(ctx, text, x, y, colour) {
  ctx.fillStyle = colour;
  let cx = x;
  for (const ch of String(text).toUpperCase()) {
    const g = F[ch] ?? F[' '];
    for (let i = 0; i < 15; i++) if (g[i] === '1') ctx.fillRect(cx + (i % 3), y + Math.floor(i / 3), 1, 1);
    cx += 4;
  }
  return cx - x;
}
export const textWidth = (s) => String(s).length * 4 - 1;

// The big screen in town: posts, a frame, a dark screen. Shows one good at a time:
// name, price and change on top, its last two days as a line, and a crawl of headlines below.
export const SCREEN = { w: 68, h: 64, sx: 4, sy: 6, sw: 60, sh: 32 };
export function paintScreen(ctx, rows, step, crawl, crawlX) {
  const { w, sx, sy, sw, sh } = SCREEN;
  ctx.clearRect(0, 0, w, SCREEN.h);
  // posts (loam, lit from the upper left) down to the street
  for (const px of [8, w - 11]) {
    ctx.fillStyle = '#5e3a2e'; ctx.fillRect(px, sy + sh, 3, SCREEN.h - sy - sh);
    ctx.fillStyle = '#8c5234'; ctx.fillRect(px, sy + sh, 1, SCREEN.h - sy - sh);
  }
  // frame
  ctx.fillStyle = '#1b1423'; ctx.fillRect(sx - 3, sy - 3, sw + 6, sh + 6);
  ctx.fillStyle = '#5a5672'; ctx.fillRect(sx - 2, sy - 2, sw + 4, sh + 4);
  ctx.fillStyle = '#8d8aa3'; ctx.fillRect(sx - 2, sy - 2, sw + 4, 1); ctx.fillRect(sx - 2, sy - 2, 1, sh + 4);
  ctx.fillStyle = '#2a2338'; ctx.fillRect(sx, sy, sw, sh);
  // a lamp on top, because every serious exchange has one
  ctx.fillStyle = '#d9533b'; ctx.fillRect(w / 2 - 1, sy - 5, 3, 2);
  ctx.fillStyle = (step % 2) ? '#ffe48f' : '#a8384a'; ctx.fillRect(w / 2, sy - 5, 1, 1);
  if (!rows.length) { pixelText(ctx, 'CLOSED', sx + 18, sy + 13, '#8d8aa3'); return; }
  const r = rows[step % rows.length];
  const col = trendColour(r.pct);
  pixelText(ctx, r.ticker, sx + 2, sy + 2, '#f4ecd6');
  pixelText(ctx, `${arrow(r.pct)}${Math.abs(r.pct).toFixed(0)}%`, sx + 4 + textWidth(r.ticker) + 2, sy + 2, col);
  const price = fmt(r.now);
  pixelText(ctx, price, sx + sw - 2 - textWidth(price), sy + 2, '#ffe48f');
  // the line
  const gc = document.createElement('canvas');
  gc.width = sw - 4; gc.height = 14;
  drawSpark(gc, r.spark, col);
  ctx.fillStyle = '#3b3552';
  for (let x = sx + 2; x < sx + sw - 2; x += 2) ctx.fillRect(x, sy + 15, 1, 1);
  ctx.drawImage(gc, sx + 2, sy + 9);
  // crawl: headlines scroll along the bottom of the screen
  ctx.fillStyle = '#1b1423'; ctx.fillRect(sx, sy + 24, sw, 8);
  ctx.save();
  ctx.beginPath(); ctx.rect(sx + 1, sy + 24, sw - 2, 8); ctx.clip();
  pixelText(ctx, crawl, sx + 1 + crawlX, sy + 26, '#8fe0d4');
  ctx.restore();
}

// ---- the dialog: a row per good on the left, the chosen good's chart on the right ----
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

// how long before the newest price the chart starts, in real time
function ago(start, end) {
  const h = (msOfTick(end) - msOfTick(start)) / 3600000;
  if (!Number.isFinite(h)) return `${end - start} moves ago`;
  return h < 1.5 ? 'an hour ago' : `${Math.round(h)} hours ago`;
}

export class MarketView {
  // icon(ctx, good): draws the good's 16x16 sprite
  constructor(root, icon) {
    this.root = root;
    this.icon = icon;
    this.pick = null;
  }

  render(ticks, i, state) {
    const $ = (id) => this.root.querySelector(`#${id}`);
    const t = ticks[i];
    const tick = t?.tick ?? state?.tick;
    const series = seriesAt(state, tick);
    const rows = board(series);
    const trades = tradesUpTo(ticks, i);
    $('mk-when').textContent = t ? dayTime(t) : '';
    // the tape
    const tape = $('mk-tape-text');
    tape.textContent = headlines(rows, trades, state?.news, tick).join('   ✦   ');
    tape.style.animationDuration = `${Math.max(20, tape.textContent.length / 6)}s`;
    if (!rows.length) {
      $('mk-rows').textContent = '';
      $('mk-title').textContent = 'The exchange is closed. Nobody has priced a worm yet.';
      return;
    }
    if (!this.pick || !series[this.pick]) {
      // start on the day's biggest mover: the most interesting line on the board
      this.pick = [...rows].sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct))[0].good;
    }
    const ol = $('mk-rows');
    ol.textContent = '';
    for (const r of rows) {
      const li = el('li');
      const b = el('button', 'mk-row');
      b.type = 'button';
      b.setAttribute('aria-pressed', String(r.good === this.pick));
      b.title = `${r.good}: best price ${fmt(r.now)} coins from ${TRADER_NAME[r.best]}. Click for the chart.`;
      const ic = el('canvas', 'pixel mk-icon');
      ic.width = 16; ic.height = 16;
      this.icon(ic.getContext('2d'), r.good);
      const name = el('span', 'mk-tk');
      name.append(el('b', null, r.ticker), el('small', null, r.good));
      const sp = el('canvas', 'pixel mk-spark');
      sp.width = 40; sp.height = 10;
      drawSpark(sp, r.spark, trendColour(r.pct));
      const pr = el('span', 'mk-price', fmt(r.now));
      const ch = el('span', 'mk-ch', `${arrow(r.pct)} ${Math.abs(r.pct).toFixed(1)}%`);
      ch.style.color = trendColour(r.pct);
      b.append(ic, name, sp, pr, ch);
      b.onclick = () => { this.pick = r.good; this.render(ticks, i, state); };
      li.append(b);
      ol.append(li);
    }
    // the chart
    const row = rows.find((r) => r.good === this.pick);
    const by = series[this.pick];
    const mine = trades.filter((x) => x.good === this.pick);
    const end = Math.max(...Object.values(by).map((s) => s.end));
    const info = drawChart($('mk-chart'), by, mine, end);
    $('mk-title').textContent = `${row.ticker} · ${this.pick}s · best ${fmt(row.now)} coins from ${TRADER_NAME[row.best]}`;
    $('mk-hi').textContent = info ? fmt(info.hi) : '';
    $('mk-lo').textContent = info ? fmt(info.lo) : '';
    $('mk-x0').textContent = info ? ago(info.start, info.end) : '';
    const leg = $('mk-legend');
    leg.textContent = '';
    for (const tid of Object.keys(by)) {
      const li = el('li', null, TRADER_NAME[tid] || tid);
      li.style.setProperty('--sw', TRADER_COLOUR[tid] || '#f4ecd6');
      leg.append(li);
    }
    if (mine.some((x) => x.tick >= (info?.start ?? 0))) {
      const li = el('li', 'coin', 'his deals');
      leg.append(li);
    }
    $('mk-quip').textContent = quip(row, tick || 0);
    // what he is sitting on, at today's best prices
    const inv = state?.inv || {};
    const parts = rows.filter((r) => inv[r.good] > 0).map((r) => `${inv[r.good]} ${r.good}${inv[r.good] === 1 ? '' : 's'} (${Math.round(inv[r.good] * r.now)})`);
    const total = rows.reduce((a, r) => a + (inv[r.good] || 0) * r.now, 0);
    $('mk-sack').textContent = parts.length
      ? `His portfolio, latest count: ${parts.join(', ')}. Worth about ${Math.round(total)} coins, or one very good afternoon.`
      : 'His portfolio, latest count: empty. Fully diversified into nothing.';
  }
}
