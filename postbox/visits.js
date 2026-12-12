// The visit counter (Ops). Cookieless and personal-data-free by design: a visit is one page load, counted as a
// tally row of day + page + where it came from + country + device class. No IP address, no user agent, no
// identifier of any kind is stored, nothing is written to or read from the visitor's device, and nothing is
// joined across visits, so "unique visitors" is deliberately not a number we have.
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

export async function visitReport(env, now, days) {
  const from = new Date((now - (days - 1) * 86400) * 1000).toISOString().slice(0, 10);
  const { results } = await env.DB.prepare("SELECT * FROM visits WHERE day>=? ORDER BY day").bind(from).all();
  return { days, from, rows: results };
}
