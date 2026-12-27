// His five gauges: little corked glass tubes, filled from the left. Whole pixels only: the canvas is as many
// art pixels wide as fit, so a tube is never blurred or stretched.
import { icon } from './icons.js';

export const GAUGE_ICON = { energy: 'puff', fullness: 'belly', joy: 'smug', calm: 'calm', wonder: 'genius' };
// [shine, body, shade] of what is in each tube
const JUICE = {
  energy: ['#ffe48f', '#f0b13b', '#c07a42'],
  fullness: ['#f4ecd6', '#ea8f9b', '#a8384a'],
  joy: ['#f0b13b', '#d9533b', '#a8384a'],
  calm: ['#c2dc72', '#74a84e', '#3e6a3e'],
  wonder: ['#8fe0d4', '#5c8fca', '#2f4f86'],
};
const INK = '#1b1423', GLASS = '#e6d9b8', DIM = '#cdbb93', WHITE = '#fffaf0';
const H = 9;

// one tube: w art pixels long, v 0..100, step moves the bubbles and the lapping edge
export function drawTube(c, stat, v, w, step = 0) {
  if (c.width !== w || c.height !== H) { c.width = w; c.height = H; }
  const x = c.getContext('2d');
  const box = (col, a, b, ww, hh) => { x.fillStyle = col; x.fillRect(a, b, ww, hh); };
  x.clearRect(0, 0, w, H);
  const cork = 4, L = w - cork;                       // the glass is L long, the cork sits in its mouth
  box(INK, 2, 0, L - 2, H); box(INK, 1, 1, L, H - 2); box(INK, 0, 2, L, H - 4);
  box(GLASS, 2, 1, L - 3, H - 2); box(GLASS, 1, 2, L - 2, H - 4);
  box(DIM, 2, H - 2, L - 3, 1);
  // the cork
  box(INK, L - 1, 1, cork + 1, H - 2); box('#c07a42', L, 2, cork - 1, H - 4); box('#e6b876', L, 2, cork - 1, 1); box('#8c5234', L, H - 3, cork - 1, 1);
  // what is in it
  const room = L - 2, n = Math.max(v > 0 ? 1 : 0, Math.round((room * v) / 100));
  const [shine, body, shade] = JUICE[stat];
  for (let k = 0; k < n; k++) {
    const px = 1 + k, end = k === 0 || k === room - 1;
    const top = end ? 2 : 1, bot = end ? H - 3 : H - 2;
    // the last pixel laps up and down: a full tube has no edge to lap
    const lap = k === n - 1 && n < room ? (step % 4 < 2 ? 2 : 0) : 0;
    box(body, px, top + lap, 1, bot - top + 1 - lap);
    if (!lap) box(shine, px, top, 1, 1);
    box(shade, px, bot, 1, 1);
  }
  // bubbles wander up the tube
  if (n > 8) for (let k = 0; k < 2; k++) { const p = 3 + ((step + k * 13 + stat.length * 5) % (n - 4)); box(shine, p, 3 + ((p + k) % 3), 1, 1); }
  // quarter marks on the glass, and a glint along the top
  for (const q of [0.25, 0.5, 0.75]) box(INK, 1 + Math.round(room * q), H - 3, 1, 2);
  box(WHITE, 3, 2, Math.min(7, L - 8), 1); box(WHITE, 12, 2, 2, 1);
}

export class Gauge {
  constructor(stat, scale) {
    this.stat = stat; this.scale = scale; this.v = null; this.shown = 0;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'pixel tube';
    this.canvas.setAttribute('aria-hidden', 'true');
    this.icon = icon(GAUGE_ICON[stat]);
  }
  set(v) { this.v = v; if (this.w == null) this.shown = v; }
  // fit the tube to its place: art pixels = css width / scale
  paint(step, still) {
    const room = this.canvas.parentElement?.clientWidth || 0;
    if (!room || this.v == null) return;
    const s = this.scale();
    this.w = Math.max(20, Math.floor(room / s));
    this.shown = still ? this.v : this.shown + Math.sign(this.v - this.shown) * Math.min(Math.abs(this.v - this.shown), 2);
    const key = `${this.w}:${s}:${this.shown}:${still ? 0 : step}`;
    if (key === this.key) return;
    this.key = key;
    drawTube(this.canvas, this.stat, this.shown, this.w, still ? 0 : step);
    this.canvas.style.width = `${this.w * s}px`;
    this.canvas.style.height = `${H * s}px`;
  }
}
