// Visitor letters (Option B post box, ships dark). The form in "Write to him": a made-up username,
// a letter of 200 characters, a proof-of-work puzzle solved here in the browser (our own code, no
// scripts from other companies) and a honeypot. Nothing leaves the browser before Send.
// Whether the post office is open, and where it is, comes from letters.json, written at site build
// (Ops: repo variables LETTERS and LETTERS_URL). ?letters=1 shows the form while it is closed.
// Everything visitors wrote is data: it only reaches the page through textContent.

import { track } from './visits.js';
import { sticker } from './icons.js';

export const NAME_RE = /^[A-Za-z0-9 _.\-]{3,16}$/;
export const TEXT_MAX = 200;
export const REPORT_TO = 'hello@mortimerthemole.com';
const NAME_KEY = 'moleman.name';
const CODES_KEY = 'moleman.letters';

export function checkName(s) {
  const v = String(s || '').trim();
  if (v.length < 3) return 'Your name needs at least 3 characters.';
  if (v.length > 16) return 'Your name can be 16 characters at most.';
  if (!NAME_RE.test(v)) return 'Letters, digits, spaces, _ - and . only, please.';
  return null;
}
export function checkText(s) {
  const v = String(s || '').trim();
  if (v.length < 2) return 'Write him a few words first.';
  if (v.length > TEXT_MAX) return `${TEXT_MAX} characters at most.`;
  return null;
}

// ---------- pictures: a gift sticker (one of a fixed list) and a 16x16 drawing in Mortimer's palette ----------
// The drawing is 256 characters, one palette index (0-9, a-n) a cell. It is data, drawn onto a canvas, never a file.
// Each gift: what the visitor reads when it is picked. The pictures are STICKERS in icons.js, by the same id.
export const GIFTS = {
  acorn: 'An acorn. He will call it an investment.', worm: 'A worm. Not for eating. Probably.',
  coin: 'A pretend coin. He will bite it to check.', mushroom: 'A mushroom. Decorative, he hopes.',
  flower: 'A daisy. He has never seen one from this side.', candle: 'A candle, for writing by.',
  cheese: 'Cheese. The holes are his favourite part.', bread: 'A loaf, only slightly squashed by the post.',
  star: 'A star. He will assume he earned it.', key: 'A key. He will spend days looking for the door.',
  jewel: 'A jewel. The postmaster looked at it twice.', feather: 'A feather. It tickles the envelope.',
  button: 'A button. He has nothing to sew it on.', clover: 'A lucky clover. Rent is still due.',
  pebble: 'A pebble. A mole can always use one more.', teacup: 'A teacup. Tea not included.',
};
export const PALETTE = '1b1423 2a2338 3b3552 5a5672 8d8aa3 f4ecd6 5e3a2e 8c5234 c07a42 e6b876 43333f 6e5662 a3878f ea8f9b a8384a d9533b f0b13b ffe48f 3e6a3e 74a84e c2dc72 2f4f86 5c8fca 8fe0d4'.split(' ');
export const ART_CHARS = '0123456789abcdefghijklmn';
export const ART_RE = /^[0-9a-n]{256}$/;
export const BLANK_ART = ART_CHARS[5].repeat(256);   // paper colour
export function artInk(art) {   // enough on the page to count as a drawing: 8+ cells differ from the commonest colour
  if (!ART_RE.test(art || '')) return false;
  const n = {};
  for (const c of art) n[c] = (n[c] || 0) + 1;
  return art.length - Math.max(...Object.values(n)) >= 8;
}
export function drawArt(canvas, art, px = 8) {
  canvas.width = canvas.height = 16 * px;
  const g = canvas.getContext('2d');
  if (!ART_RE.test(art || '')) return canvas;
  for (let i = 0; i < 256; i++) { g.fillStyle = `#${PALETTE[ART_CHARS.indexOf(art[i])]}`; g.fillRect((i % 16) * px, Math.floor(i / 16) * px, px, px); }
  return canvas;
}
export function artCanvas(art) {
  const c = document.createElement('canvas');
  c.className = 'pc-art';
  c.setAttribute('role', 'img');
  c.setAttribute('aria-label', 'A little pixel drawing that came with the letter');
  return drawArt(c, art, 6);
}
// gift + drawing as a small block, for postcards, keepsakes and your own letters
export function extrasNode(p) {
  if (!p || (!p.gift && !p.art)) return null;
  const d = document.createElement('div');
  d.className = 'pc-extras';
  if (Object.hasOwn(GIFTS, p.gift || '')) { const g = document.createElement('span'); g.className = 'pc-gift'; g.append(sticker(p.gift)); g.title = `A gift: ${p.gift}`; g.setAttribute('role', 'img'); g.setAttribute('aria-label', `A gift sticker: ${p.gift}`); d.append(g); }
  if (ART_RE.test(p.art || '')) d.append(artCanvas(p.art));
  return d.childNodes.length ? d : null;
}

// ---------- what this browser remembers ----------
const load = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
export const myName = () => { const v = load(NAME_KEY, ''); return typeof v === 'string' ? v : ''; };
export function myLetters() {
  const v = load(CODES_KEY, []);
  return Array.isArray(v) ? v.filter((x) => x && typeof x.code === 'string') : [];
}
export function rememberLetter(code, text) {
  save(CODES_KEY, [...myLetters(), { code, text: String(text).slice(0, TEXT_MAX), at: new Date().toISOString() }].slice(-20));
}
export const isMine = (code) => !!code && myLetters().some((l) => l.code === code);

// codes he has read, from the ledger's post_visit lines: {code: tick index}
export function readCodes(ticks) {
  const out = {};
  ticks.forEach((t, i) => { for (const p of t.post_visit || []) if (p?.code) out[p.code] = i; });
  return out;
}

// (a second one, after he looked up what the letter asked about, is a P.S.)
// his answers, from the ledger's post_replies lines (he answers on the tick after he has read a letter): {code: text}
let answered = {};
export function setAnswers(ticks) {
  const out = {};
  for (const t of ticks || []) for (const r of t.post_replies || []) if (r?.code && typeof r.reply === 'string') out[r.code] = out[r.code] ? `${out[r.code]} P.S. ${r.reply}` : r.reply;
  answered = out;
  return out;
}
export const answerFor = (code) => (code && answered[code]) || '';

// ---------- proof of work (Altcha style): find n with sha256(salt + n) == challenge ----------
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
export async function solvePow(ch, onProgress) {
  if (!ch || ch.algorithm !== 'SHA-256' || !ch.challenge || ch.salt == null) throw new Error('bad puzzle');
  const enc = new TextEncoder();
  const max = Math.min(Number(ch.maxnumber) || 1e6, 1e7);
  const STEP = 500;
  for (let n0 = 0; n0 <= max; n0 += STEP) {
    const tries = [];
    for (let n = n0; n < n0 + STEP && n <= max; n++) tries.push(crypto.subtle.digest('SHA-256', enc.encode(`${ch.salt}${n}`)).then((h) => (hex(h) === ch.challenge ? n : -1)));
    const hit = (await Promise.all(tries)).find((n) => n >= 0);
    if (hit !== undefined) return { algorithm: ch.algorithm, challenge: ch.challenge, number: hit, salt: ch.salt, signature: ch.signature };
    onProgress?.(n0 / max);
  }
  throw new Error('no answer');
}

// ---------- the post office ----------
export async function postOffice() {
  const force = new URLSearchParams(location.search).get('letters') === '1';
  let cfg = {};
  try { const r = await fetch('letters.json', { cache: 'no-store' }); if (r.ok) cfg = await r.json(); } catch { /* closed */ }
  const url = typeof cfg.url === 'string' && /^https:\/\//.test(cfg.url) ? cfg.url.replace(/\/$/, '') : '';
  return { open: !!url && (cfg.open === true || force), url, force };
}

const SAY = {
  closed: 'The post office is closed just now. Try again later.',
  busy: 'His post box is full for today. Try again tomorrow.',
  rate: 'That is a lot of letters. Give him a while to catch up.',
  content: 'The postmaster sent that one back. No links, contact details or rude words, please.',
  pow: 'The stamp machine jammed. Press Send again.',
};

export async function send(url, user, text, hp, gift = null, art = null) {
  const pr = await fetch(`${url}/pow`, { cache: 'no-store' });
  if (!pr.ok) return { ok: false, reason: 'closed', say: SAY.closed };
  const pow = await solvePow(await pr.json());
  const r = await fetch(`${url}/letter`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ user, text, pow, hp, ...(gift ? { gift } : {}), ...(art ? { art } : {}) }) });
  let out = {};
  try { out = await r.json(); } catch { /* fall through */ }
  if (out.ok && typeof out.code === 'string') { track('letter'); return { ok: true, code: out.code }; }
  const reason = out.reason in SAY ? out.reason : 'closed';
  return { ok: false, reason, say: typeof out.say === 'string' && out.say ? out.say.slice(0, 200) : SAY[reason] };
}

// the "Report this letter" link: a pre-filled email
export function reportHref(p, day) {
  const subject = `Report a letter (${p.code || 'no code'})`;
  const body = `This letter on Mortimer's site should come down.\n\nCode: ${p.code || '?'}\nDay: ${day ?? '?'}\nFrom: ${p.user || '?'}\nText: ${p.text || ''}\n\nWhy:`;
  return `mailto:${REPORT_TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
