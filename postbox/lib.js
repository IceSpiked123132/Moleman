// Pure helpers for the post box (no network, no database), so they can be tested on their own.
// Visitor text is data: it is cleaned, screened and capped here, and never treated as an instruction.

export const MAX_LETTER = 200;
export const USER_MIN = 3;
export const USER_MAX = 16;
export const TAGS = ["kind", "curious", "silly", "question", "other"];
export const VERDICTS = ["ok", "hold", "reject"];
// Pictures: a gift sticker is one id from this fixed list (nothing free-form). A drawing is 16x16 cells,
// 256 characters, each one palette index 0-9 or a-n (the 24 colours of Mortimer's palette). It is data, never a file.
export const GIFTS = ["acorn", "worm", "coin", "mushroom", "flower", "candle", "cheese", "bread", "star", "key", "jewel", "feather", "button", "clover", "pebble", "teacup"];
export function checkExtras(giftRaw, artRaw) {
  const gift = GIFTS.includes(giftRaw) ? giftRaw : null;
  let art = null;
  if (typeof artRaw === "string" && artRaw) {
    if (!/^[0-9a-n]{256}$/.test(artRaw)) return { ok: false, say: "That drawing came out garbled. Try drawing it again." };
    const counts = {};
    for (const c of artRaw) counts[c] = (counts[c] || 0) + 1;
    if (artRaw.length - Math.max(...Object.values(counts)) < 8) return { ok: false, say: "Draw a little more before you send it." };
    art = artRaw;
  }
  return { ok: true, gift, art };
}

// Invisible and direction-changing characters, plus every control character.
const INVISIBLE = /[\p{C}\u00AD\u034F\u061C\u115F\u1160\u17B4\u17B5\u180E\u2000-\u200F\u2028-\u202F\u205F-\u206F\u3000\u3164\uFE00-\uFE0F\uFEFF\uFFA0]/gu;
// The same set the engine strips from letters (clean_letter): braces, brackets, quotes, backticks, angle brackets.
const MARKUP = /[{}\[\]"`<>\\]/g;

export function cleanText(s, cap = MAX_LETTER) {
  let t = String(s ?? "").normalize("NFKC");
  t = t.replace(INVISIBLE, " ").replace(MARKUP, "");
  t = t.replace(/\s+/g, " ").trim();
  return Array.from(t).slice(0, cap).join("");
}

// Fold look-alike digits and symbols to letters, drop everything else: "B3n3f4ctor" -> "benefactor".
const LEET = { "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s", "!": "i", "|": "i" };
export function compact(s) {
  return String(s).normalize("NFKC").toLowerCase()
    .replace(/[0134578@$!|]/g, (c) => LEET[c])
    .replace(/[^a-z]/g, "");
}

// Names nobody may sign with: the creator's seal, the world's own names, and staff-sounding words.
const RESERVED_ANYWHERE = ["mortimer", "benefactor", "creator", "patron", "moderator", "administrator", "postmaster", "postmole", "madamevole", "bramthebadger", "pipthe"];
const RESERVED_WHOLE = ["admin", "seal", "wax", "waxseal", "sealed", "pip", "bram", "vole", "mod", "staff", "owner", "system", "narrator", "anthropic", "claude", "stranger"];
const RESERVED_START = ["admin", "mortimer", "benefactor", "creator", "patron", "wax"];

export function reservedName(user) {
  const c = compact(user);
  if (!c) return true;
  if (RESERVED_WHOLE.includes(c)) return true;
  if (RESERVED_START.some((r) => c.startsWith(r))) return true;
  return RESERVED_ANYWHERE.some((r) => c.includes(r));
}

// Usernames: 3 to 16 characters from a small set. Returns {ok, value} or {ok:false, say}.
export function checkUser(raw) {
  // No silent clean-up here: a username with anything outside the allowed set is refused.
  const v = String(raw ?? "").normalize("NFKC").trim().replace(/ {2,}/g, " ");
  if (v.length < USER_MIN || v.length > USER_MAX || !/^[A-Za-z0-9][A-Za-z0-9 _.\-]*[A-Za-z0-9]$/.test(v)) {
    return { ok: false, say: "Pick a made-up name of 3 to 16 characters: letters, numbers, spaces, _ - or ." };
  }
  if (reservedName(v)) return { ok: false, say: "That name is taken by someone in his world. Pick another." };
  return { ok: true, value: v };
}

// A short starter list. The postmaster (a model call) is the real filter; this only stops the obvious.
// Matched on whole words after folding look-alikes, so "class" and "Scunthorpe" pass.
const BLOCKED_WORDS = new Set([
  "fuck", "fucking", "fucker", "shit", "bitch", "cunt", "asshole", "dick", "cock", "pussy", "whore", "slut",
  "nigger", "nigga", "faggot", "fag", "retard", "retarded", "kike", "spic", "chink", "tranny",
  "nazi", "hitler", "rape", "rapist", "kys", "suicide",
  "kut", "kanker", "tyfus", "tering", "hoer", "lul", "klootzak", "mongool", "neuken", "pik",
]);

export function blockedWord(text) {
  const words = String(text).normalize("NFKC").toLowerCase().split(/[^\p{L}\p{N}@$!|]+/u).filter(Boolean);
  for (const w of words) {
    const folded = w.replace(/[0134578@$!|]/g, (c) => LEET[c]).replace(/[^a-z]/g, "");
    if (BLOCKED_WORDS.has(folded)) return true;
  }
  return false;
}

const URL_RE = /(https?:\/\/|www\.|\b[a-z0-9-]+\.(com|net|org|io|nl|de|uk|ru|xyz|me|co|app|dev|gg|tv|ly|be|fr|eu)\b)/i;
const EMAIL_RE = /[^\s@]+\s?(@|\(at\))\s?[^\s@]+\s?(\.|\(dot\))\s?[a-z]{2,}/i;
const PHONE_RE = /(?:\+?\d[\s().\-]*){8,}/;

// Letters may not carry links, addresses, phone numbers or the obvious bad words.
export function screenText(text) {
  if (!text) return { ok: false, say: "The letter is empty." };
  if (URL_RE.test(text)) return { ok: false, say: "Mortimer cannot open links. Leave the address out." };
  if (EMAIL_RE.test(text) || PHONE_RE.test(text)) return { ok: false, say: "Please leave out email addresses and phone numbers." };
  if (blockedWord(text)) return { ok: false, say: "Mortimer is a gentle mole. Please keep it kind." };
  return { ok: true, value: text };
}

export function checkLetter(userRaw, textRaw) {
  const u = checkUser(userRaw);
  if (!u.ok) return u;
  const text = cleanText(textRaw, MAX_LETTER);
  const t = screenText(text);
  if (!t.ok) return t;
  if (blockedWord(u.value)) return { ok: false, say: "Mortimer is a gentle mole. Please keep it kind." };
  return { ok: true, user: u.value, text: t.value };
}

// ---------------------------------------------------------------- proof of work (Altcha-style, our own code)
const enc = new TextEncoder();
export const hex = (buf) => Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, "0")).join("");
export async function sha256(s) { return hex(await crypto.subtle.digest("SHA-256", enc.encode(s))); }
export async function hmacHex(key, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", k, enc.encode(msg)));
}
export function timingSafeEqual(a, b) {
  a = String(a); b = String(b);
  let d = a.length ^ b.length;
  const n = Math.max(a.length, b.length);
  for (let i = 0; i < n; i++) d |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  return d === 0;
}

export const POW_MAX = 150000;   // about 75,000 hashes on average: around a second in a browser
export const POW_TTL = 600;      // seconds a challenge stays valid

export async function makePow(powKey, nowSec, max = POW_MAX, rand = (n) => Math.floor(Math.random() * n)) {
  const rnd = crypto.getRandomValues(new Uint8Array(12));
  const salt = hex(rnd) + "?expires=" + (nowSec + POW_TTL);
  const number = rand(max + 1);
  const challenge = await sha256(salt + number);
  const signature = await hmacHex(powKey, challenge);
  return { algorithm: "SHA-256", challenge, salt, maxnumber: max, signature };
}

// Returns {ok, challenge}. Single use is enforced by the caller (it stores the challenge).
export async function verifyPow(powKey, p, nowSec, max = POW_MAX) {
  if (!p || typeof p !== "object") return { ok: false };
  const { challenge, salt, signature, number } = p;
  if (![challenge, salt, signature].every((x) => typeof x === "string" && x.length < 200)) return { ok: false };
  if (!Number.isInteger(number) || number < 0 || number > max) return { ok: false };
  const m = /\?expires=(\d+)$/.exec(salt);
  if (!m || Number(m[1]) < nowSec) return { ok: false };
  if (!timingSafeEqual(await hmacHex(powKey, challenge), signature)) return { ok: false };
  if (!timingSafeEqual(await sha256(salt + number), challenge)) return { ok: false };
  return { ok: true, challenge };
}

export function randomCode(len = 6) {
  const alphabet = "abcdefghjkmnpqrstuvwxyz23456789";   // no 0/o/1/l/i
  const b = crypto.getRandomValues(new Uint8Array(len));
  return Array.from(b, (x) => alphabet[x % alphabet.length]).join("");
}

export const dayOf = (sec) => new Date(sec * 1000).toISOString().slice(0, 10);
