// The visit counter (Ops). Cookieless and personal-data-free by design: a visit is one page load, counted as a
// tally row of day + page + where it came from + country + device class. No IP address, no user agent, no
// identifier of any kind is stored and nothing is written to or read from the visitor's device. "Unique visitors"
// is a per-day number only: a one-way hash of IP + browser, salted afresh each day, is held until that day ends and
// then deleted, so nobody can be recognised on another day.
const BOT = /bot|crawl|spider|slurp|preview|headless|lighthouse|facebookexternalhit|curl|wget|python|node-fetch|monitor/i;
// In-app browsers often send no referrer; their user agent says which app opened the page.
const APPS = [[/musical_ly|tiktok|bytedance/i, "TikTok"], [/instagram/i, "Instagram"], [/fb_iab|fban|fbav/i, "Facebook"],
  [/youtube/i, "YouTube"], [/twitter/i, "X"], [/snapchat/i, "Snapchat"], [/reddit/i, "Reddit"]];
// Referrer host -> one named source, so every platform's link variants add up in one line.
const SITES = [[/(^|\.)(tiktok\.com|tiktokv\.com)$/, "TikTok"], [/(^|\.)(instagram\.com|ig\.me)$/, "Instagram"],
  [/(^|\.)(youtube\.com|youtu\.be|youtube-nocookie\.com)$/, "YouTube"], [/(^|\.)(x\.com|twitter\.com|t\.co)$/, "X"],
  [/(^|\.)(facebook\.com|fb\.com|fb\.me|l\.facebook\.com)$/, "Facebook"], [/(^|\.)reddit\.com$/, "Reddit"],
  [/(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com)$/, "Search"], [/(^|\.)(bsky\.app|threads\.net|snapchat\.com)$/, null]];

const clean = (v, max) => String(v || "").toLowerCase().replace(/^www\./, "").replace(/[^a-z0-9._\-\/]/g, "").slice(0, max);

export function deviceOf(ua) {
  ua = String(ua || "");
  if (/ipad|tablet|(android(?!.*mobile))/i.test(ua)) return "tablet";
  if (/mobi|iphone|android/i.test(ua)) return "phone";
  return "desktop";
}

// Returns the tally key for one hit, or null (a bot, or nonsense). Only the key's own fields are ever kept.
export function visitKey(url, req) {
  const ua = req.headers.get("user-agent") || "";
  if (!ua || BOT.test(ua)) return null;
  const q = url.searchParams;
  let ref = clean(q.get("r"), 40).split("/")[0];
  const site = SITES.find(([re]) => re.test(ref));
  if (site && site[1]) ref = site[1];
  if (!ref) { const a = APPS.find(([re]) => re.test(ua)); ref = a ? a[1] : ""; }
  const country = String((req.cf && req.cf.country) || "").toUpperCase();
  return {
    path: clean(q.get("p"), 30) || "/",
    ref: ref || "direct",
    src: clean(q.get("s"), 24),
    country: /^[A-Z]{2}$/.test(country) ? country : "??",
    device: deviceOf(ua),
  };
}

export async function countVisit(env, key, day) {
  const cap = Number(env.VISIT_ROWS_CAP) || 3000;       // a flood of made-up sources cannot fill the database
  const row = await env.DB.prepare("SELECT COUNT(*) AS n FROM visits WHERE day=?").bind(day).first();
  const q = (extra) => env.DB.prepare("INSERT INTO visits (day,path,ref,src,country,device,n) VALUES (?,?,?,?,?,?,1) ON CONFLICT(day,path,ref,src,country,device) DO UPDATE SET n=n+1" + extra);
  if ((row ? row.n : 0) >= cap) { key = { ...key, ref: "other", src: "" }; }
  await q("").bind(day, key.path, key.ref, key.src, key.country, key.device).run();
}

export const STEPS = ["talk", "letter", "workshop", "support", "write"];      // people per day who reached each
export const BOTS = ["bot", "dc"];                                              // not-people counts, per day
export const LENGTHS = ["d10", "d60", "d300", "dlong"];                          // visits per day by length

// The day's anonymous hash: HMAC with a salt that is different every day (see keyOf in worker.js).
export const dayHash = (hmac, salt, req) => hmac(salt, (req.headers.get("cf-connecting-ip") || "unknown") + "|" + (req.headers.get("user-agent") || ""));

// A page load: counts the day's unique visitors (first sight of this day's hash). The hash table is capped per day.
// Cloudflare's own bot score is a paid feature, so two plain signals: a user agent that says it is a robot, or a
// connection from a cloud/hosting company's network (people do not browse from those). Nothing about the hit is kept.
const HOSTING = /amazon|aws|google (llc|cloud)|googleusercontent|microsoft|azure|digitalocean|ovh|hetzner|linode|vultr|oracle|alibaba|tencent|choopa|scaleway|contabo|leaseweb|m247|datacamp|cogent|packet|colocrossing|hostinger|godaddy/i;
export function botKind(req) {
  const ua = req.headers.get("user-agent") || "";
  if (!ua || BOT.test(ua)) return "bot";
  return HOSTING.test(String((req.cf && req.cf.asOrganization) || "")) ? "dc" : null;
}

export async function countUnique(env, h, day) {
  const cap = Number(env.UNIQ_ROWS_CAP) || 20000;
  const row = await env.DB.prepare("SELECT COUNT(*) AS n FROM uniq_h WHERE day=?").bind(day).first();
  if ((row ? row.n : 0) >= cap) return;
  const r = await env.DB.prepare("INSERT OR IGNORE INTO uniq_h (day,h) VALUES (?,?)").bind(day, h).run();
  if (r.meta && r.meta.changes > 0) await env.DB.prepare("INSERT INTO uniques (day,n) VALUES (?,1) ON CONFLICT(day) DO UPDATE SET n=n+1").bind(day).run();
}

// A step reached (once per visitor per day) or a visit length (once per visit). Only names from the fixed lists count.
export async function countEvent(env, step, h, day) {
  const bump = () => env.DB.prepare("INSERT INTO events (day,step,n) VALUES (?,?,1) ON CONFLICT(day,step) DO UPDATE SET n=n+1").bind(day, step).run();
  if (LENGTHS.includes(step) || BOTS.includes(step)) return bump();
  if (!STEPS.includes(step)) return;
  const cap = Number(env.UNIQ_ROWS_CAP) || 20000;
  const row = await env.DB.prepare("SELECT COUNT(*) AS n FROM ev_h WHERE day=?").bind(day).first();
  if ((row ? row.n : 0) >= cap * 3) return;
  const r = await env.DB.prepare("INSERT OR IGNORE INTO ev_h (day,h,step) VALUES (?,?,?)").bind(day, h, step).run();
  if (r.meta && r.meta.changes > 0) await bump();
}

export async function visitReport(env, now, days) {
  const from = new Date((now - (days - 1) * 86400) * 1000).toISOString().slice(0, 10);
  const { results } = await env.DB.prepare("SELECT * FROM visits WHERE day>=? ORDER BY day").bind(from).all();
  const u = await env.DB.prepare("SELECT day, n FROM uniques WHERE day>=? ORDER BY day").bind(from).all();
  const ev = await env.DB.prepare("SELECT day, step, n FROM events WHERE day>=? ORDER BY day").bind(from).all();
  return { days, from, rows: results, uniques: u.results, events: ev.results };
}
