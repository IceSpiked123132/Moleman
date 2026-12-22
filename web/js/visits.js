// The visit counter's beacon. One tiny request per page load to our own post box Worker: the page name, the referring
// site's host name (nothing more of the address) and an optional ?s=tag you put on your own links. Nothing is stored in
// or read from the visitor's browser. Skipped when the browser says Do Not Track or Global Privacy Control.
// What the Worker keeps: postbox/visits.js. What we tell visitors: legal.html#counter.
// Also: how far a visitor gets (a step name from a fixed list: talk, letter, workshop, support, write) and how
// long the visit lasted (one coarse bucket, sent when the tab is left). No identifier goes with either.
let base = '';
const STEPS = new Set(['talk', 'letter', 'workshop', 'support', 'write']);
const sent = new Set();
export function track(step) {
  try {
    if (!base || !STEPS.has(step) || sent.has(step)) return;
    sent.add(step);
    fetch(`${base}/ev?e=${step}`, { method: 'POST', keepalive: true, mode: 'no-cors', credentials: 'omit', referrerPolicy: 'no-referrer' }).catch(() => {});
  } catch { /* counting must never break the page */ }
}
export async function countVisit(postOfficeFn) {
  try {
    if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
    const { url } = await postOfficeFn();
    if (!url) return;
    base = url;
    const t0 = performance.now();
    let sentLen = false;
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'hidden' || sentLen) return;
      sentLen = true;
      const sec = (performance.now() - t0) / 1000;
      const b = sec < 10 ? 'd10' : sec < 60 ? 'd60' : sec < 300 ? 'd300' : 'dlong';
      fetch(`${url}/ev?e=${b}`, { method: 'POST', keepalive: true, mode: 'no-cors', credentials: 'omit', referrerPolicy: 'no-referrer' }).catch(() => {});
    });
    let ref = '';
    try { const h = new URL(document.referrer).hostname; if (h && h !== location.hostname) ref = h; } catch { /* none */ }
    const q = new URLSearchParams({ p: location.pathname.replace(/\/index\.html$/, '/'), r: ref, s: new URLSearchParams(location.search).get('s') || '' });
    fetch(`${url}/hit?${q}`, { method: 'POST', keepalive: true, mode: 'no-cors', credentials: 'omit', referrerPolicy: 'no-referrer' }).catch(() => {});
  } catch { /* counting must never break the page */ }
}
