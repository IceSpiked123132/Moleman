// Mortimer's post box (Cloudflare Worker + D1). Ops owns this.
// Visitors POST a letter; it is cleaned, screened and stored as "new". The 20-minute run (ops/live.py) collects
// new letters, has the postmaster grade them, and writes the approved ones into Mortimer's post box file.
// Letters are data here: nothing in a letter is ever run, fetched or obeyed.
import { visitKey, countVisit, visitReport, countUnique, countEvent, dayHash, botKind } from "./visits.js";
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
  if (req.method === "GET" && path === "/runner/visits") return json(await visitReport(env, now, lim(url, 30, 90)));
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
  if (req.method === "GET" && path === "/runner/private") {      // the Benefactor's private letters, not yet delivered
    const { results } = await env.DB.prepare("SELECT code, text, gift FROM private ORDER BY created LIMIT 10").all();
    return json({ letters: results.map((r) => ({ code: r.code, text: r.text, gift: r.gift || null })) });
  }
  if (req.method === "POST" && path === "/runner/private-done") {   // delivered: gone from here
    const body = await req.json().catch(() => null);
    const codes = body && Array.isArray(body.codes) ? body.codes.filter((c) => typeof c === "string").slice(0, 20) : null;
    if (!codes) return json({ ok: false, error: "codes needed" }, 400);
    let done = 0;
    for (const c of codes) {
      const r = await env.DB.prepare("DELETE FROM private WHERE code=?").bind(c).run();
      if (r.meta && r.meta.changes > 0) done++;
    }
    return json({ ok: true, done });
  }
  if (req.method === "POST" && path === "/runner/private") {        // the compose page posts here (same token)
    const body = await req.json().catch(() => null);
    const text = String((body && body.text) || "").replace(/[\u0000-\u001f\u007f]+/g, " ").replace(/\s+/g, " ").trim().slice(0, 400);
    const gift = body && GOODS.includes(body.gift) ? body.gift : null;
    if (text.length < 2) return json({ ok: false, say: "Write something first." }, 400);
    const waiting = await env.DB.prepare("SELECT COUNT(*) AS n FROM private").first();
    if (waiting && waiting.n >= 10) return json({ ok: false, say: "Ten letters are already waiting. Let him read some first." }, 429);
    const code = randomCode();
    await env.DB.prepare("INSERT INTO private (code,text,gift,created) VALUES (?,?,?,?)").bind(code, text, gift, now).run();
    return json({ ok: true, say: "Sealed and posted. He will find it on his next run (within about 20 minutes)." });
  }
  return json({ ok: false }, 404);
}

const GOODS = ["worm", "root", "pebble", "crystal", "fossil", "trinket", "jewel"];

// The Benefactor's desk: a plain page that asks for the token, then posts to /runner/private. The token is never in the
// address and never stored by the page; the browser's password manager can remember it. No third-party scripts.
const DESK = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>The Benefactor's desk</title>
<style>body{font:16px/1.4 Georgia,serif;background:#1b1423;color:#f4ecd6;max-width:34rem;margin:0 auto;padding:1rem}
input,textarea,select,button{font:inherit;width:100%;box-sizing:border-box;margin:.3rem 0 .8rem;padding:.6rem;border-radius:6px;border:1px solid #5a5672;background:#2a2338;color:#f4ecd6}
button{background:#c07a42;border:0;color:#1b1423;font-weight:bold}small{color:#8d8aa3}#say{min-height:1.4em}</style></head><body>
<h1>The Benefactor's desk</h1><p><small>A private letter for Mortimer. Visitors never see its words; only how he reacts is public.</small></p>
<form id="f" autocomplete="on"><label>Token<input id="t" name="password" type="password" autocomplete="current-password" required></label>
<label>Letter (up to 400 characters)<textarea id="x" rows="7" maxlength="400" required></textarea></label>
<label>A small parcel with it (optional)<select id="g"><option value="">none</option><option>worm</option><option>root</option><option>pebble</option><option>crystal</option><option>fossil</option><option>trinket</option><option>jewel</option></select></label>
<button>Seal and send</button><p id="say"></p></form>
<script>document.getElementById("f").onsubmit=async(e)=>{e.preventDefault();const s=document.getElementById("say");s.textContent="...";
try{const r=await fetch("/runner/private",{method:"POST",headers:{"authorization":"Bearer "+document.getElementById("t").value,"content-type":"application/json"},
body:JSON.stringify({text:document.getElementById("x").value,gift:document.getElementById("g").value})});
const j=await r.json().catch(()=>({}));if(r.status===401){s.textContent="That token is not right.";return}
s.textContent=j.say||"Something went wrong.";if(j.ok)document.getElementById("x").value=""}catch(_){s.textContent="Could not reach the post office."}}</script></body></html>`;

// The Benefactor's counter page: asks for the token, then reads /runner/visits. No third-party scripts, nothing stored.
const STATS = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>The Benefactor's counter</title>
<style>body{font:16px/1.4 Georgia,serif;background:#1b1423;color:#f4ecd6;max-width:40rem;margin:0 auto;padding:1rem}
input,select,button{font:inherit;box-sizing:border-box;padding:.6rem;border-radius:6px;border:1px solid #5a5672;background:#2a2338;color:#f4ecd6}
button{background:#c07a42;border:0;color:#1b1423;font-weight:bold}small{color:#8d8aa3}h2{margin:1.4rem 0 .4rem;font-size:1.05rem}
.row{display:flex;align-items:center;gap:.5rem;margin:.15rem 0}.row b{flex:0 0 9rem;font-weight:normal;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar{height:.9rem;background:#c07a42;border-radius:3px;min-width:2px}.n{color:#8d8aa3;font-size:.9rem}.big{font-size:2.2rem}</style></head><body>
<h1>The Benefactor's counter</h1><p><small>No visitor is identified or followed. "Unique visitors" is counted per day only (a scrambled code that is deleted when the day ends), so nobody is recognised on another day.</small></p>
<form id="f"><input id="t" type="password" autocomplete="current-password" placeholder="Token" required> <select id="d"><option value="7">7 days</option><option value="30" selected>30 days</option><option value="90">90 days</option></select> <button>Show</button></form>
<p id="say"></p><div id="out"></div>
<script>
const $=(i)=>document.getElementById(i),E=(s)=>String(s).replace(/[&<>"]/g,(c)=>"&#"+c.charCodeAt(0)+";");
const NAMES=(()=>{try{return new Intl.DisplayNames(["en"],{type:"region"})}catch(_){return null}})();
function topList(rows,key,label){const m={};rows.forEach((r)=>{const k=r[key]||"(none)";m[k]=(m[k]||0)+r.n});const e=Object.entries(m).sort((a,b)=>b[1]-a[1]).slice(0,12),mx=e.length?e[0][1]:1;
return "<h2>"+label+"</h2>"+e.map(([k,v])=>'<div class="row"><b>'+E(label==="Countries"&&NAMES&&k!=="??"?NAMES.of(k)||k:k)+'</b><div class="bar" style="width:'+Math.round(v/mx*55)+'%"></div><span class="n">'+v+"</span></div>").join("")}
$("f").onsubmit=async(e)=>{e.preventDefault();$("say").textContent="...";
try{const r=await fetch("/runner/visits?limit="+$("d").value,{headers:{authorization:"Bearer "+$("t").value}});
if(r.status===401){$("say").textContent="That token is not right.";return}const j=await r.json();$("say").textContent="";
const rows=j.rows,tot=rows.reduce((a,r)=>a+r.n,0),by={};rows.forEach((r)=>by[r.day]=(by[r.day]||0)+r.n);
const days=Object.keys(by).sort(),mx=Math.max(1,...Object.values(by));
const uq={};(j.uniques||[]).forEach((r)=>uq[r.day]=r.n);const ut=Object.values(uq).reduce((a,v)=>a+v,0);
const evt={},lastDay=days.length?days[days.length-1]:"";(j.events||[]).forEach((r)=>evt[r.step]=(evt[r.step]||0)+r.n);
const STEPN=[["talk","Talked to a neighbour"],["write","Opened Write to him"],["letter","Sent a letter"],["workshop","Opened the workshop"],["support","Clicked the coffee link"]];
const LEN=[["d10","Under 10 seconds"],["d60","10 to 60 seconds"],["d300","1 to 5 minutes"],["dlong","Over 5 minutes"]];
const lt=LEN.reduce((a,[k])=>a+(evt[k]||0),0)||1;
$("out").innerHTML='<div class="big">'+tot+'</div><small>page loads since '+E(j.from)+"</small><div class=\'big\'>"+ut+"</div><small>visitor-days (each person counted once per day; the same person on two days counts twice)</small><h2>Per day: loads / unique visitors</h2>"+days.map((d)=>'<div class="row"><b>'+d+'</b><div class="bar" style="width:'+Math.round(by[d]/mx*55)+'%"></div><span class="n">'+by[d]+" / "+(uq[d]||0)+"</span></div>")
+"<h2>How far they get (share of visitor-days)</h2>"+STEPN.map(([k,l])=>'<div class="row"><b>'+l+'</b><div class="bar" style="width:'+Math.round((evt[k]||0)/Math.max(1,ut)*55)+'%"></div><span class="n">'+(evt[k]||0)+" · "+Math.round((evt[k]||0)/Math.max(1,ut)*100)+"%</span></div>").join("")
+"<h2>How long they stay</h2>"+LEN.map(([k,l])=>'<div class="row"><b>'+l+'</b><div class="bar" style="width:'+Math.round((evt[k]||0)/lt*55)+'%"></div><span class="n">'+(evt[k]||0)+"</span></div>").join("")
+"<h2>Not counted above: bots</h2>"+[["bot","Robots that say so (crawlers, previews, scripts)"],["dc","Machines in data centres (cloud servers)"]].map(([k,l])=>'<div class="row"><b>'+l+'</b><span class="n">'+(evt[k]||0)+"</span></div>").join("")+"<small>Most of the odd visits from far away are these: the web is full of crawlers that look at every new site. They are kept out of the numbers above.</small>"
+topList(rows,"device","Device")+topList(rows,"ref","Came from")+topList(rows,"src","Tagged links (?s=...)")+topList(rows,"country","Countries")+topList(rows,"path","Pages")}
catch(_){$("say").textContent="Could not reach the counter."}}</script></body></html>`;

// ---------------------------------------------------------------- daily clean-up
export async function cleanup(env, now) {
  const days = num(env.EXPIRE_DAYS, 7);
  const cutoff = now - days * 86400;
  // At most 7 days in total, whatever happened to the letter. A letter that was read is gone after a day:
  // its public copy is in his diary, so the post box has no use for it.
  await env.DB.prepare("DELETE FROM letters WHERE created < ?").bind(cutoff).run();
  await env.DB.prepare("DELETE FROM letters WHERE status='read' AND read_at < ?").bind(now - 86400).run();
  await env.DB.prepare("DELETE FROM private WHERE created < ?").bind(cutoff).run();
  await env.DB.prepare("DELETE FROM extras WHERE code NOT IN (SELECT code FROM letters)").run();
  await env.DB.prepare("DELETE FROM senders WHERE day < ?").bind(dayOf(now)).run();
  await env.DB.prepare("DELETE FROM daily WHERE day < ?").bind(dayOf(now - 30 * 86400)).run();
  await env.DB.prepare("DELETE FROM visits WHERE day < ?").bind(dayOf(now - 90 * 86400)).run();   // tallies kept 90 days
  await env.DB.prepare("DELETE FROM uniques WHERE day < ?").bind(dayOf(now - 90 * 86400)).run();
  await env.DB.prepare("DELETE FROM events WHERE day < ?").bind(dayOf(now - 90 * 86400)).run();
  await env.DB.prepare("DELETE FROM uniq_h WHERE day < ?").bind(dayOf(now)).run();               // the day's hashes go when the day is over
  await env.DB.prepare("DELETE FROM ev_h WHERE day < ?").bind(dayOf(now)).run();
  await env.DB.prepare("DELETE FROM pow_used WHERE at < ?").bind(now - 86400).run();
}

export async function handle(req, env, now = Math.floor(Date.now() / 1000)) {
  const url = new URL(req.url);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(req, env) });
  try {
    if (url.pathname.startsWith("/runner/")) return await runner(req, env, url, now);
    if (req.method === "GET" && url.pathname === "/pow") return await powChallenge(req, env, now);
    if (req.method === "POST" && url.pathname === "/letter") return await postLetter(req, env, now);
    if (url.pathname === "/hit" && (req.method === "POST" || req.method === "GET")) {
      const key = visitKey(url, req);
      const bot = botKind(req);
      if (bot) await countEvent(env, bot, "", dayOf(now));
      else if (key) {
        await countVisit(env, key, dayOf(now));
        await countUnique(env, await dayHash(hmacHex, await keyOf(env, "uv:" + dayOf(now)), req), dayOf(now));
      }
      return new Response(null, { status: 204, headers: cors(req, env) });
    }
    if (url.pathname === "/ev" && (req.method === "POST" || req.method === "GET")) {
      if (!botKind(req) && visitKey(new URL("https://x/?p=/"), req)) await countEvent(env, url.searchParams.get("e") || "", await dayHash(hmacHex, await keyOf(env, "uv:" + dayOf(now)), req), dayOf(now));   // bots are not counted
      return new Response(null, { status: 204, headers: cors(req, env) });
    }
    if (req.method === "GET" && url.pathname === "/stats") return new Response(STATS, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex", "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'" } });
    if (req.method === "GET" && url.pathname === "/desk") return new Response(DESK, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex", "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'" } });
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
