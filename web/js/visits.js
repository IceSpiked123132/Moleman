// The visit counter's beacon. One tiny request per page load to our own post box Worker: the page name, the referring
// site's host name (nothing more of the address) and an optional ?s=tag you put on your own links. Nothing is stored in
// or read from the visitor's browser. Skipped when the browser says Do Not Track or Global Privacy Control.
// What the Worker keeps: postbox/visits.js. What we tell visitors: legal.html#counter.
export async function countVisit(postOfficeFn) {
  try {
    if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
    const { url } = await postOfficeFn();
    if (!url) return;
    let ref = '';
    try { const h = new URL(document.referrer).hostname; if (h && h !== location.hostname) ref = h; } catch { /* none */ }
    const q = new URLSearchParams({ p: location.pathname.replace(/\/index\.html$/, '/'), r: ref, s: new URLSearchParams(location.search).get('s') || '' });
    fetch(`${url}/hit?${q}`, { method: 'POST', keepalive: true, mode: 'no-cors', credentials: 'omit', referrerPolicy: 'no-referrer' }).catch(() => {});
  } catch { /* counting must never break the page */ }
}
