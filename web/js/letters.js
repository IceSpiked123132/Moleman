// Visitor letters (Option B post box, ships dark). The form in "Write to him": a made-up username,
// a letter of 200 characters, a proof-of-work puzzle solved here in the browser (our own code, no
// scripts from other companies) and a honeypot. Nothing leaves the browser before Send.
// Whether the post office is open, and where it is, comes from letters.json, written at site build
// (Ops: repo variables LETTERS and LETTERS_URL). ?letters=1 shows the form while it is closed.
// Everything visitors wrote is data: it only reaches the page through textContent.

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

// his answers, from the ledger's post_replies lines (he answers on the tick after he has read a letter): {code: text}
let answered = {};
export function setAnswers(ticks) {
  const out = {};
  for (const t of ticks || []) for (const r of t.post_replies || []) if (r?.code && typeof r.reply === 'string') out[r.code] = r.reply;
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

export async function send(url, user, text, hp) {
  const pr = await fetch(`${url}/pow`, { cache: 'no-store' });
  if (!pr.ok) return { ok: false, reason: 'closed', say: SAY.closed };
  const pow = await solvePow(await pr.json());
  const r = await fetch(`${url}/letter`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ user, text, pow, hp }) });
  let out = {};
  try { out = await r.json(); } catch { /* fall through */ }
  if (out.ok && typeof out.code === 'string') return { ok: true, code: out.code };
  const reason = out.reason in SAY ? out.reason : 'closed';
  return { ok: false, reason, say: typeof out.say === 'string' && out.say ? out.say.slice(0, 200) : SAY[reason] };
}

// the "Report this letter" link: a pre-filled email
export function reportHref(p, day) {
  const subject = `Report a letter (${p.code || 'no code'})`;
  const body = `This letter on Mortimer's site should come down.\n\nCode: ${p.code || '?'}\nDay: ${day ?? '?'}\nFrom: ${p.user || '?'}\nText: ${p.text || ''}\n\nWhy:`;
  return `mailto:${REPORT_TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
