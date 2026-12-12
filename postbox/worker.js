// Mortimer's post box (Cloudflare Worker + D1). Ops owns this.
// Visitors POST a letter; it is cleaned, screened and stored as "new". The 20-minute run (ops/live.py) collects
// new letters, has the postmaster grade them, and writes the approved ones into Mortimer's post box file.
// Letters are data here: nothing in a letter is ever run, fetched or obeyed.
import { checkExtras,
  TAGS, VERDICTS, POW_MAX, checkLetter, makePow, verifyPow, hmacHex, timingSafeEqual, randomCode, dayOf,
} from "./lib.js";

const json = (obj, status = 200, extra = {}) =>
  new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", "cache-control": "no-store", ...extra } });

const num = (v, d) => (Number.isFinite(Number(v)) && v !== "" && v != null ? Number(v) : d);
const origins = (env) => String(env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
const keyOf = (env, label) => hmacHex(env.LETTERS_TOKEN || "unset", label);   // one secret; the other keys derive from it

function cors(req, env) {
  const o = req.headers.get("origin");
  if (o && origins(env).includes(o)) return { "access-control-allow-origin": o, "vary": "origin", "access-control-allow-headers": "content-type", "access-control-allow-methods": "GET, POST, OPTIONS" };
  return {};
}

async function meta(env, k) { const r = await env.DB.prepare("SELECT v FROM meta WHERE k=?").bind(k).first(); return r ? r.v : null; }
async function setMeta(env, k, v) { await env.DB.prepare("INSERT INTO meta (k,v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v").bind(k, String(v)).run(); }

async function isOpen(env, now) {
  if (String(env.OPEN).toLowerCase() === "false") return false;
  const until = num(await meta(env, "closed_until"), 0);
  return now >= until;
}

// ---------------------------------------------------------------- visitors
async function powChallenge(req, env, now) {
  if (!(await isOpen(env, now))) return json({ ok: false, reason: "closed", say: "The post office is closed for now." }, 200, cors(req, env));
  return json(await makePow(await keyOf(env, "pow"), now, num(env.POW_MAX, POW_MAX)), 200, cors(req, env));
}

async function postLetter(req, env, now) {
  const h = cors(req, env);
  const reply = (ok, reason, say, status = 200, extra = {}) => json({ ok, reason, say, ...extra }, status, h);
  const origin = req.headers.get("origin");
  if (!origin || !origins(env).includes(origin)) return reply(false, "origin", "This letter box only takes letters from Mortimer's own page.", 403);
  const len = num(req.headers.get("content-length"), 0);
  if (len > 4096) return reply(false, "content", "That is a lot of mail for one envelope.", 413);
  let body;
  try { body = JSON.parse((await req.text()).slice(0, 4096)); } catch { return reply(false, "content", "That letter came out garbled. Try again.", 400); }
  if (!body || typeof body !== "object") return reply(false, "content", "That letter came out garbled. Try again.", 400);
  if (body.hp) return reply(true, "ok", "Thank you!", 200, { code: randomCode() });   // honeypot: look like success, store nothing
  if (!(await isOpen(env, now))) return reply(false, "closed", "The post office is closed for now. Try again later.");

  const day = dayOf(now);
  const checked = checkLetter(body.user, body.text);
  if (!checked.ok) return reply(false, "content", checked.say);

  const extras = checkExtras(body.gift, body.art);
  if (!extras.ok) return reply(false, "content", extras.say);

  const pow = await verifyPow(await keyOf(env, "pow"), body.pow, now, num(env.POW_MAX, POW_MAX));
  if (!pow.ok) return reply(false, "pow", "The little puzzle did not check out. Reload the page and try again.");

  // Challenges are single use.
  const used = await env.DB.prepare("INSERT OR IGNORE INTO pow_used (challenge, at) VALUES (?,?)").bind(pow.challenge, now).run();
  if (!used.meta || used.meta.changes < 1) return reply(false, "pow", "The little puzzle was already used. Reload the page and try again.");

  const dayCap = num(env.DAY_CAP, 120), waitCap = num(env.WAIT_CAP, 300), senderCap = num(env.SENDER_CAP, 5);
  const today = await env.DB.prepare("SELECT n FROM daily WHERE day=?").bind(day).first();
  if (today && today.n >= dayCap) return reply(false, "busy", "The post sack is full for today. Come back tomorrow.");
  const waiting = await env.DB.prepare("SELECT COUNT(*) AS n FROM letters WHERE status IN ('new','ok','hold')").first();
  if (waiting && waiting.n >= waitCap) return reply(false, "busy", "The post sack is full. Mortimer has a lot of reading to do.");

  // Sender limit: a salted hash of the IP address, with a salt that changes every day. The address itself is never stored.
  const ip = req.headers.get("cf-connecting-ip") || "unknown";
  const hash = await hmacHex(await keyOf(env, "salt:" + day), ip);
  const row = await env.DB.prepare("SELECT n FROM senders WHERE day=? AND h=?").bind(day, hash).first();
  if (row && row.n >= senderCap) return reply(false, "rate", "That is plenty for today. Come back tomorrow.");
  await env.DB.prepare("INSERT INTO senders (day,h,n) VALUES (?,?,1) ON CONFLICT(day,h) DO UPDATE SET n=n+1").bind(day, hash).run();

  let code = randomCode();
  for (let i = 0; i < 5; i++) {
    const r = await env.DB.prepare("INSERT OR IGNORE INTO letters (code,user,text,status,ts,created) VALUES (?,?,?,?,?,?)")
      .bind(code, checked.user, checked.text, "new", new Date(now * 1000).toISOString(), now).run();
    if (r.meta && r.meta.changes > 0) break;
    code = randomCode();
  }
  if (extras.gift || extras.art) await env.DB.prepare("INSERT OR REPLACE INTO extras (code,gift,art) VALUES (?,?,?)").bind(code, extras.gift, extras.art).run();
  await env.DB.prepare("INSERT INTO daily (day,n) VALUES (?,1) ON CONFLICT(day) DO UPDATE SET n=n+1").bind(day).run();
  return reply(true, "ok", "Posted! Mortimer reads his post when he feels like it.", 200, { code });
}

// ---------------------------------------------------------------- the runner (needs the token)
async function authed(req, env) {
  const got = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  return !!env.LETTERS_TOKEN && got.length > 0 && timingSafeEqual(got, env.LETTERS_TOKEN);
}
const lim = (url, d, max) => Math.max(1, Math.min(max, num(url.searchParams.get("limit"), d)));
const pub = (r) => ({ code: r.code, user: r.user, text: r.text, tag: r.tag || null, ts: r.ts, gift: r.gift || null, art: r.art || null });
const SEL = "SELECT l.*, e.gift AS gift, e.art AS art FROM letters l LEFT JOIN extras e ON e.code = l.code";

async function runner(req, env, url, now) {
  if (!(await authed(req, env))) return json({ ok: false }, 401);
  const path = url.pathname;
  if (req.method === "GET" && path === "/runner/new") {
    const { results } = await env.DB.prepare(SEL + " WHERE l.status='new' ORDER BY l.created LIMIT ?").bind(lim(url, 20, 50)).all();
    return json({ letters: results.map(pub) });
  }
  if (req.method === "GET" && path === "/runner/approved") {
    const { results } = await env.DB.prepare(SEL + " WHERE l.status='ok' ORDER BY l.created LIMIT ?").bind(lim(url, 100, 300)).all();
    return json({ letters: results.map(pub) });
  }
  if (req.method === "GET" && path === "/runner/held") {
    const { results } = await env.DB.prepare(SEL + " WHERE l.status='hold' ORDER BY l.created LIMIT ?").bind(lim(url, 50, 100)).all();
    return json({ letters: results.map(pub) });
  }
  if (req.method === "GET" && path === "/runner/stats") {
    const { results } = await env.DB.prepare("SELECT status, COUNT(*) AS n FROM letters GROUP BY status").all();
    const out = { new: 0, ok: 0, hold: 0, read: 0 };
    for (const r of results) out[r.status] = r.n;
    const t = await env.DB.prepare("SELECT n FROM daily WHERE day=?").bind(dayOf(now)).first();
    return json({ ...out, today: t ? t.n : 0, open: await isOpen(env, now) });
  }
  if (req.method === "POST" && path === "/runner/grade") {
    const body = await req.json().catch(() => null);
    const list = body && Array.isArray(body.results) ? body.results.slice(0, 100) : null;
    if (!list) return json({ ok: false, error: "results needed" }, 400);
    let done = 0;
    for (const r of list) {
      if (!r || typeof r.code !== "string" || !VERDICTS.includes(r.verdict)) continue;
      const tag = TAGS.includes(r.tag) ? r.tag : "other";
      let res;
      if (r.verdict === "reject") res = await env.DB.prepare("DELETE FROM letters WHERE code=? AND status IN ('new','hold')").bind(r.code).run();
      else res = await env.DB.prepare("UPDATE letters SET status=?, tag=? WHERE code=? AND status IN ('new','hold')").bind(r.verdict, tag, r.code).run();
      if (res.meta && res.meta.changes > 0) {
        done++;
        await env.DB.prepare("INSERT INTO verdicts (verdict) VALUES (?)").bind(r.verdict).run();
      }
    }
    // Automatic close: more than half of the last 20 graded letters rejected looks like an attack. Closed until tomorrow.
    const { results } = await env.DB.prepare("SELECT verdict FROM verdicts ORDER BY id DESC LIMIT 20").all();
    let closed = false;
    if (results.length >= 20 && results.filter((v) => v.verdict === "reject").length > 10) {
      const tomorrow = (Math.floor(now / 86400) + 1) * 86400;
      await setMeta(env, "closed_until", tomorrow);
      closed = true;
    }
    await env.DB.prepare("DELETE FROM verdicts WHERE id <= (SELECT MAX(id) FROM verdicts) - 100").run();
    return json({ ok: true, done, closed });
  }
  if (req.method === "POST" && path === "/runner/read") {
    const body = await req.json().catch(() => null);
    const codes = body && Array.isArray(body.codes) ? body.codes.filter((c) => typeof c === "string").slice(0, 100) : null;
    if (!codes) return json({ ok: false, error: "codes needed" }, 400);
    let done = 0;
    for (const c of codes) {
      const r = await env.DB.prepare("UPDATE letters SET status='read', read_at=? WHERE code=? AND status IN ('ok','new','hold')").bind(now, c).run();
      if (r.meta && r.meta.changes > 0) done++;
    }
    return json({ ok: true, done });
  }
  if (req.method === "POST" && path === "/runner/redact") {      // removal on request: wipe the text of a letter
    const body = await req.json().catch(() => null);
    if (!body || typeof body.code !== "string") return json({ ok: false, error: "code needed" }, 400);
    const r = await env.DB.prepare("UPDATE letters SET text='[letter removed on request]', user='removed' WHERE code=?").bind(body.code).run();
    await env.DB.prepare("DELETE FROM extras WHERE code=?").bind(body.code).run();
    return json({ ok: true, done: r.meta ? r.meta.changes : 0 });
  }
  return json({ ok: false }, 404);
}

// ---------------------------------------------------------------- daily clean-up
export async function cleanup(env, now) {
  const days = num(env.EXPIRE_DAYS, 7);
  const cutoff = now - days * 86400;
  // At most 7 days in total, whatever happened to the letter. A letter that was read is gone after a day:
  // its public copy is in his diary, so the post box has no use for it.
  await env.DB.prepare("DELETE FROM letters WHERE created < ?").bind(cutoff).run();
  await env.DB.prepare("DELETE FROM letters WHERE status='read' AND read_at < ?").bind(now - 86400).run();
  await env.DB.prepare("DELETE FROM extras WHERE code NOT IN (SELECT code FROM letters)").run();
  await env.DB.prepare("DELETE FROM senders WHERE day < ?").bind(dayOf(now)).run();
  await env.DB.prepare("DELETE FROM daily WHERE day < ?").bind(dayOf(now - 30 * 86400)).run();
  await env.DB.prepare("DELETE FROM pow_used WHERE at < ?").bind(now - 86400).run();
}

export async function handle(req, env, now = Math.floor(Date.now() / 1000)) {
  const url = new URL(req.url);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(req, env) });
  try {
    if (url.pathname.startsWith("/runner/")) return await runner(req, env, url, now);
    if (req.method === "GET" && url.pathname === "/pow") return await powChallenge(req, env, now);
    if (req.method === "POST" && url.pathname === "/letter") return await postLetter(req, env, now);
    if (url.pathname === "/") return json({ ok: true, name: "Mortimer's post box" });
    return json({ ok: false }, 404);
  } catch (e) {
    return json({ ok: false, reason: "error", say: "The post office hit a snag. Try again in a bit." }, 500, cors(req, env));
  }
}

export default {
  fetch: (req, env) => handle(req, env),
  scheduled: (_event, env, ctx) => ctx.waitUntil(cleanup(env, Math.floor(Date.now() / 1000))),
};
