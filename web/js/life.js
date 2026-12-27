// "His life": one book with five ribbons. Diary, Works, Letters, Mind and Money, which used to be four windows.
// It lies beside him (above the bar on a phone), so he stays in view while you read.
// Everything he, his neighbours or a visitor wrote is data: it goes on the page with textContent only.
import { projectsUpTo, isHighlight, neighbourStories, plainResult, coinMoves } from './data.js';
import { isMine, reportHref, answerFor, extrasNode } from './letters.js';
import { piecesOf, paintShapes, paintDrawing, mediumOf, renderWorkshop } from './workshop.js';
import { dayTime, tickTime, realDay, realNotice, dayOf, msOfTick } from './days.js';
import { MarketView, board, seriesAt, drawSpark, fmt, arrow, trendColour } from './market.js';
import { findMoments } from './moments.js';
import { readShop } from './shop.js';
import { sealedLetter, postCard, wikiUrl, growthGraph, regardGraph } from './panel.js';
import { icon, stamp } from './icons.js';

export const TABS = ['diary', 'works', 'letters', 'mind', 'money'];
const $ = (id) => document.getElementById(id);
const PAGE = 40;

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter((k) => k != null && k !== ''));
  return e;
}
function button(cls, onclick, ...kids) {
  const b = el('button', cls, ...kids);
  b.type = 'button';
  b.onclick = onclick;
  return b;
}
const num = (n) => Math.round(n).toLocaleString('en-GB');
const signed = (n) => `${n > 0 ? '+' : '−'}${num(Math.abs(n))}`;

const KIND = {
  draw: { shelf: 'Drawings', one: 'drawing', many: 'drawings' },
  write: { shelf: 'Books', one: 'chapter', many: 'chapters' },
  build_page: { shelf: 'Web pages', one: 'page', many: 'pages' },
};
const NEIGHBOUR = { pip: 'Pip', bram: 'Bram', vole: 'Madame Vole', magpie: 'Mrs. Magpie', landlord: 'The landlord', creator: 'The Benefactor' };
const STAGE = { 1: 'lingering thought', 2: 'notion', 3: 'idea', 4: 'belief' };

// the facts between him and Mrs. Magpie, from state.shop: what he owns and what sits in her jars
function betweenThem(shop) {
  const items = Array.isArray(shop?.items) ? shop.items : [];
  const out = [];
  const owned = items.filter((i) => i.owned).map((i) => i.name);
  if (owned.length) out.push(`He has bought ${owned.join(' and ')} from her.`);
  for (const i of items) if (!i.owned && i.jar > 0) out.push(`Her jar for ${i.name} holds ${num(i.jar)} of ${num(i.price)} coins.`);
  return out;
}

// what kind of moment a diary line is, as a small picture
function lineIcon(t) {
  if (!t.accepted) return 'refused';
  const a = t.action?.action;
  if (a === 'dig') return 'dig';
  if (a === 'rest') return 'rest';
  if (a === 'eat') return 'belly';
  if (a === 'read') return 'read';
  if (a === 'post') return 'letters';
  return t.kind === 'workshop' ? 'works' : t.kind === 'market' ? 'money' : 'diary';
}

export class LifeBook {
  // atlas: Art's sheets; onWrite, onShare(moment), onOpen(tab), onClose
  constructor({ atlas, panel, onWrite, onShare, onOpen, onClose }) {
    Object.assign(this, { atlas, panel, onWrite, onShare, onOpen, onClose });
    this.root = $('life');
    this.tab = 'diary';
    this.sub = {};          // what is opened inside a tab: works {kind} or {project}, money 'graphs' or 'all'
    this.limit = {};
    this.keys = {};
    this.every = false;
    this.market = new MarketView($('life-graphs'), (ctx, good) => panel.drawFrame(ctx, 'goods', good));
    try { const saved = localStorage.getItem('moleman.journal'); if (TABS.includes(saved)) this.tab = saved; } catch { /* fine */ }
    for (const k of TABS) {
      const m = $(`mark-${k}`);
      m.prepend(icon(k));
      m.onclick = () => { if (this.tab === k && this.sub[k]) this.go(k, null); else this.show(k); };
      m.onkeydown = (e) => {
        const d = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[e.key];
        if (!d) return;
        e.preventDefault(); e.stopPropagation();
        const next = TABS[(TABS.indexOf(this.tab) + d + TABS.length) % TABS.length];
        this.show(next); $(`mark-${next}`).focus();
      };
    }
    $('life-x').onclick = () => this.close();
  }

  get open() { return !this.root.hidden; }

  // the ledger it reads from, up to the tick on screen
  feed(ticks, i, state) {
    this.ticks = ticks; this.i = i; this.state = state;
    if (this.open) this.render();
  }

  show(tab = this.tab, sub) {
    this.tab = tab;
    if (sub !== undefined) this.sub[tab] = sub;
    try { localStorage.setItem('moleman.journal', tab); } catch { /* fine */ }
    const was = this.open;
    this.root.hidden = false;
    document.body.classList.add('life-open');
    for (const k of TABS) {
      const on = k === tab;
      $(`mark-${k}`).setAttribute('aria-selected', String(on));
      $(`mark-${k}`).tabIndex = on ? 0 : -1;
      $(`life-${k}`).hidden = !on;
    }
    $('life-page').setAttribute('aria-labelledby', `mark-${tab}`);
    this.render();
    if (!was) $(`mark-${tab}`).focus({ preventScroll: true });
    this.onOpen?.(tab, was);
  }

  // open or leave a page inside a tab, from its top
  go(tab, sub) {
    this.limit = {};
    this.show(tab, sub);
    $(`life-${tab}`).scrollTop = 0;
    if (tab === 'money') $('life-graphs').scrollTop = 0;
    $('life-page').focus({ preventScroll: true });
  }

  close() {
    if (!this.open) return;
    this.root.hidden = true;
    document.body.classList.remove('life-open');
    this.onClose?.();
  }

  forget() { this.keys = {}; }   // paint afresh next time (your own letter was just posted, older days arrived)

  title(h, sub, back) {
    $('life-h').textContent = h;
    $('life-sub').textContent = sub;
    const b = $('life-back');
    b.hidden = !back;
    b.onclick = back || null;
  }

  // fill a tab again only when what it shows changed; keep your place on the page and what you had unfolded
  fill(tab, key, build) {
    const box = $(`life-${tab}`);
    key = JSON.stringify(key);
    if (this.keys[tab] === key) return;
    this.keys[tab] = key;
    const h = box.scrollHeight, s = box.scrollTop;
    const opened = new Set([...box.querySelectorAll('details[open][data-k]')].map((d) => d.dataset.k));
    box.replaceChildren(...build().filter(Boolean));
    for (const d of box.querySelectorAll('details[data-k]')) if (opened.has(d.dataset.k)) d.open = true;
    // the diary grows at the top: what you were reading stays under your eyes
    if (s > 4) box.scrollTop = tab === 'diary' ? s + Math.max(0, box.scrollHeight - h) : s;
  }

  render() {
    if (!this.ticks?.[this.i]) return;
    this[this.tab]();
  }

  more(id, left, label = 'Show older') {
    if (left <= 0) return null;
    return button('b-more', () => { this.limit[id] = (this.limit[id] || PAGE) + PAGE; this.render(); }, `${label} (${num(left)} more)`);
  }

  heading(text, link, onclick) { return el('div', 'sec', el('h3', '', text), link ? button('sec-link', onclick, link) : null); }

  // ---------- diary ----------
  diary() {
    const { ticks, i } = this;
    const t = ticks[i], n = dayOf(t.at);
    this.title('The Diary of Mortimer', n != null && t.day > n ? `Day ${n} by the clock. Day ${t.day} by his own count, naps included.` : 'In his own words. Nobody asked him to.');
    const max = this.limit.diary || PAGE;
    this.fill('diary', [ticks.length, i, this.every, max], () => {
      const chips = el('div', 'pick');
      chips.setAttribute('role', 'group'); chips.setAttribute('aria-label', 'How much of it');
      for (const [every, label] of [[false, 'The good bits'], [true, 'Every single move']]) {
        const b = button('', () => { this.every = every; this.limit = {}; this.render(); $('life-diary').scrollTop = 0; $('life-diary').querySelector('.pick [aria-pressed="true"]')?.focus(); }, label);
        b.setAttribute('aria-pressed', String(this.every === every));
        chips.append(b);
      }
      const share = new Map(findMoments(ticks, i).map((m) => [m.i, m]));
      const ol = el('ol', 'entries');
      let shown = 0, day = null, left = 0;
      const said = new Set();
      const row = (when, pic, cls, ...kids) => {
        const [d, h] = when.includes(' · ') ? when.split(' · ') : when.split(', ');
        if (d !== day) { day = d; if (shown || d !== dayTime(t).split(/ · |, /)[0]) ol.append(el('li', 'day', d)); }
        ol.append(el('li', `e ${cls}`, el('span', 't', h || ''), icon(pic), el('div', 'said', ...kids)));
      };
      for (let k = i; k >= 0; k--) {
        const r = ticks[k];
        const thought = (r.thought || '').trim();
        // letters show as cards, the neighbours' tales are under Mind, and a rent paid on time is no news
        const news = (r.world || []).filter((w) => !['visitor', 'creator', 'neighbour'].includes(w.kind) && (this.every || w.kind !== 'rent_paid'));
        const post = (r.letters || []).length || (r.post_visit || []).length;
        const night = r.soul?.night;
        // a plan's later steps repeat its first thought: they are moves, not good bits
        const again = thought.slice(0, 30).toLowerCase();
        const good = isHighlight(ticks, k) && !r.plan && !said.has(again);
        if (!this.every && !good && !news.length && !post && !night) continue;
        if (shown >= max) { left += 1; continue; }
        if (good) said.add(again);
        shown += 1;
        // newest first: the news of a tick's world step came after what he did in it
        for (const w of news.slice().reverse()) row(tickTime(w.tick ?? r.tick), w.kind === 'benefactor' ? 'seal' : 'notice', 'world', el('p', '', realNotice(w.text)));
        if (night) row(dayTime(r), 'rest', 'night', el('p', '', night), el('small', '', 'His last thought at bedtime'));
        for (const l of r.letters || []) row(dayTime(r), 'seal', '', sealedLetter(l, r));
        if ((r.post_visit || []).length) row(dayTime(r), 'letters', '', postCard(r));
        if (!this.every && !good) continue;
        const res = el('small', r.accepted ? '' : 'no', plainResult(r));
        const c = r.deltas?.coins || 0;
        if (c) res.append(' ', el('b', c > 0 ? 'up' : 'dn', `${signed(c)} coin${Math.abs(c) === 1 ? '' : 's'}`));
        const m = share.get(k);
        if (m && good) {
          const b = button('b-share', () => this.onShare(m), 'Share');
          b.title = 'Make a picture of this moment';
          res.append(' ', b);
        }
        row(dayTime(r), lineIcon(r), r.accepted ? '' : 'refused', el('p', thought && !r.plan ? '' : 'quiet', r.plan ? 'Carrying on with his plan.' : thought || 'He said nothing.'), res);
      }
      return [chips, ol, this.more('diary', left)];
    });
  }

  // ---------- works ----------
  works() {
    const { ticks, i } = this;
    const sub = this.sub.works;
    const projects = projectsUpTo(ticks, i).sort((a, b) => b.last - a.last);
    const lastMark = projects.map((p) => p.last)[0];
    if (sub?.project != null) {
      const p = projects.find((x) => x.id === sub.project);
      if (p) {
        this.title(p.title || 'Untitled', KIND[p.kind] ? `One of his ${KIND[p.kind].shelf.toLowerCase()}.` : 'One of his works.', () => this.go('works', sub.from ? { kind: sub.from } : null));
        this.fill('works', ['p', p.id, p.last], () => { const box = el('div', 'shop-floor one'); renderWorkshop(box, [p], this.atlas); return [box]; });
        return;
      }
    }
    if (sub?.kind) {
      const K = KIND[sub.kind];
      const list = projects.filter((p) => p.kind === sub.kind);
      const max = this.limit.shelf || 6;
      const done = list.reduce((n, p) => n + piecesOf(p).filter((x) => x.done).length, 0);
      this.title(K.shelf, `${num(done)} ${done === 1 ? K.one : K.many} finished. He considers each of them the best one.`, () => this.go('works', null));
      this.fill('works', ['k', sub.kind, max, this.oldest, lastMark], () => {
        const chips = el('div', 'pick');
        chips.setAttribute('role', 'group'); chips.setAttribute('aria-label', 'Order');
        for (const [o, label] of [[false, 'Newest first'], [true, 'Oldest first']]) {
          const b = button('', () => { this.oldest = o; this.limit = {}; this.render(); $('life-works').scrollTop = 0; }, label);
          b.setAttribute('aria-pressed', String(!!this.oldest === o));
          chips.append(b);
        }
        const box = el('div', 'shop-floor');
        const order = this.oldest ? list.slice().reverse() : list;
        renderWorkshop(box, order.slice(0, max), this.atlas);
        const left = list.length - max;
        return [chips, box, left > 0 ? button('b-more', () => { this.limit.shelf = max + 6; this.render(); }, `Show ${Math.min(6, left)} more (${left} left)`) : null];
      });
      return;
    }
    this.title('Works', 'Everything he has made. He would like you to know that it was difficult.');
    this.fill('works', ['all', lastMark, projects.length], () => {
      if (!projects.length) return [el('p', 'none', 'Nothing yet. He has not picked up a quill, a brush or a hammer.')];
      const out = [];
      // the thing he is busy with, if he is
      const cur = projects[0], pieces = piecesOf(cur);
      const wip = pieces[pieces.length - 1];
      const K = KIND[cur.kind] || KIND.draw;
      if (wip) {
        const lines = wip.lines.map((l) => l.text).filter(Boolean);
        const verb = cur.kind === 'draw' ? 'On the easel now' : cur.kind === 'write' ? 'On his desk now' : 'On the anvil now';
        const art = cur.kind === 'draw' ? this.framed(cur, wip, pieces.length) : el('div', 'cover', icon(cur.kind === 'write' ? 'diary' : 'works'));
        out.push(this.heading(verb), button('easel', () => this.go('works', { project: cur.id }), art,
          el('span', 'e-txt', el('span', 'tag', wip.done ? `${K.one} ${pieces.length} just finished` : `${K.one} ${pieces.length} under way`), el('b', '', cur.title), lines.length ? el('i', '', `“${lines[lines.length - 1]}”`) : null)));
      }
      for (const kind of ['draw', 'write', 'build_page']) {
        const list = projects.filter((p) => p.kind === kind);
        if (!list.length) continue;
        const S = KIND[kind];
        const done = list.reduce((n, p) => n + piecesOf(p).filter((x) => x.done).length, 0);
        out.push(this.heading(S.shelf, `All ${num(done)}${kind === 'draw' ? '' : ` ${done === 1 ? S.one : S.many}`}`, () => this.go('works', { kind })));
        if (kind === 'draw') {
          const all = list.flatMap((p) => piecesOf(p).map((x, k) => ({ p, x, no: k + 1 })).filter(({ x }) => x.done));
          all.sort((a, b) => b.x.lines[b.x.lines.length - 1].tick - a.x.lines[a.x.lines.length - 1].tick);
          const row = el('div', 'row4');
          for (const { p, x, no } of all.slice(0, 4)) {
            const b = button('', () => this.go('works', { project: p.id }), this.framed(p, x, no));
            b.title = `${p.title}, No. ${no}`; b.setAttribute('aria-label', b.title);
            row.append(b);
          }
          out.push(row);
        } else {
          const row = el('div', 'spines');
          list.slice(0, 4).forEach((p) => {
            const n = piecesOf(p).filter((x) => x.done).length;
            row.append(button(`spine s${p.id % 4}`, () => this.go('works', { project: p.id }), el('b', '', p.title || 'Untitled'), n ? `${n} ${n === 1 ? S.one : S.many}` : 'Just begun'));
          });
          out.push(row);
        }
      }
      return out;
    });
  }

  framed(p, piece, no) {
    const c = el('canvas', 'pixel');
    const shapes = piece.lines.find((l) => l.final)?.final || piece.lines.flatMap((l) => l.shapes || []);
    if (shapes.length) paintShapes(c, shapes, true);
    else paintDrawing(c, this.atlas, { ...piece, done: true }, p.id * 31 + no, mediumOf(p.lines));
    return el('span', 'fr', c);
  }

  // ---------- letters: all he has read, whether he answered, whether he kept it ----------
  letters() {
    const { ticks, i } = this;
    this.title('Letters', 'He reads them when he feels like it. He may answer. He may not.');
    const kept = new Set(), items = [];
    for (let k = 0; k <= i; k++) {
      const t = ticks[k];
      for (const c of t.post_kept || []) kept.add(c);
      for (const c of t.post_let_go || []) kept.delete(c);
      for (const p of t.post_visit || []) if (p?.code) items.push({ p, t });
      // the Benefactor's private letters stay sealed: the ledger holds only a placeholder
      if (t.letters_from === 'benefactor') for (const x of t.letters || []) items.push({ seal: String(x?.text ?? x), t });
    }
    items.reverse();
    const waiting = Number(ticks[i].post_waiting) || 0;
    const max = this.limit.letters || PAGE;
    this.fill('letters', [items.map((x) => (x.p ? [x.p.code, answerFor(x.p.code), isMine(x.p.code)] : x.t.tick)), [...kept], waiting, max], () => {
      const write = el('div', 'write-row', button('door', () => this.onWrite(), icon('letters'), 'Write to him'),
        waiting ? el('span', '', `${num(waiting)} waiting in his post box.`) : null);
      if (!items.length) return [write, el('p', 'none', 'No letters read yet. His post box stands outside his front door.')];
      const ul = el('ul', 'cards');
      for (const { p, seal, t } of items.slice(0, max)) {
        const read = `Read on ${dayTime(t).replace(/^D/, 'd').replace(' · ', ', ')}`;
        if (seal != null) { ul.append(el('li', 'pc sealed', el('h4', '', 'The Benefactor'), el('p', '', seal), el('small', '', `${read}. Sealed with wax.`), icon('seal', 'wax'))); continue; }
        const li = el('li', 'pc', stamp(), el('h4', '', String(p.user || 'someone'), isMine(p.code) ? el('span', 'tag', 'Your letter') : null), el('p', '', String(p.text || '')));
        const ex = extrasNode(p);
        if (ex) li.append(ex);
        const ans = answerFor(p.code);
        if (ans) li.append(el('p', 'answer', el('b', '', isMine(p.code) ? 'He answered you: ' : 'He answered: '), `“${ans}”`));
        const rep = el('a', '', 'Report');
        rep.href = reportHref(p, dayOf(t.at) ?? t.day);
        rep.setAttribute('aria-label', 'Report this letter');
        li.append(el('small', '', `${read}.${ans ? '' : ' Not answered.'}${kept.has(p.code) ? ' He kept it.' : ''} `, rep));
        ul.append(li);
      }
      return [write, ul, this.more('letters', items.length - max)];
    });
  }

  // ---------- mind ----------
  mind() {
    const { ticks, i, state } = this;
    this.title('On his mind', 'A thought that keeps coming back grows into an idea, then a belief.');
    const soul = state?.soul || {};
    const tales = neighbourStories(ticks, i);
    this.fill('mind', [state?.interests, soul.entries, soul.nights, soul.faded, soul.regard, state?.shop, state?.folk, tales.length, state?.reading, ticks[0]?.tick], () => {
      const out = [];
      const entries = (soul.entries || []).slice().sort((a, b) => (b.stage - a.stage) || ((b.since ?? 0) - (a.since ?? 0)));
      const today = Math.max(soul.day || 0, Math.floor((state?.tick ?? 0) / 24), ...entries.flatMap((e) => (e.arc || []).map((a) => a.day)));
      const at = (n) => entries.filter((e) => e.stage === n);
      out.push(this.heading('What he believes'));
      if (!at(4).length) out.push(el('p', 'none', 'Nothing yet. A thought has to come back many nights running before he will swear by it.'));
      for (const e of at(4)) out.push(this.grown(e, today, 'bel', el('small', '', `A belief since day ${realDay(e.since ?? e.born)}`)));
      if (at(3).length) out.push(this.heading('Ideas he is trying out'), ...at(3).map((e) => this.grown(e, today, 'li', null, this.panel.mindIcon(3))));
      const small = [...at(2), ...at(1)];
      if (small.length) {
        out.push(this.fold('small', `${small.length} thought${small.length === 1 ? '' : 's'} that may come to nothing`,
          small.map((e) => this.grown(e, today, 'li', null, this.panel.mindIcon(e.stage)))));
      }
      const named = (state?.interests || []).filter((x) => x?.name);
      if (named.length) out.push(el('p', 'named', 'He says he is into ', el('b', '', named.slice(-5).map((x) => String(x.name)).join(', ')), '.'));

      const regard = { ...(soul.regard && typeof soul.regard === 'object' ? soul.regard : {}) };
      // Mrs. Magpie is on the list as soon as her shop is open; her score moves only when something happens
      if (state?.shop?.announced && !regard.magpie) regard.magpie = { score: 0, label: 'neutral' };
      const ORDER = Object.keys(NEIGHBOUR);
      const ids = ORDER.filter((k) => regard[k]).concat(Object.keys(regard).filter((k) => !ORDER.includes(k)));
      if (ids.length) out.push(this.heading('How he feels about the neighbours'), ...ids.map((id) => this.neighbour(id, regard[id] || {}, tales)));

      // his reading (Simple English Wikipedia, CC BY-SA): only links to it become clickable
      const reads = [];
      for (const r of (Array.isArray(state?.reading) ? state.reading : []).slice().reverse()) if (r && typeof r.title === 'string' && !reads.some((x) => x.title === r.title)) reads.push(r);
      if (reads.length) {
        const line = (r) => {
          const u = wikiUrl(r.url);
          let name = el('b', '', /^whatever was lying about$/i.test(r.title) ? 'A book off his own shelf' : r.title);
          if (u) { name = el('a', '', r.title); name.href = u; name.target = '_blank'; name.rel = 'noopener noreferrer'; }
          return el('div', 'li', icon('read'), el('div', '', name, r.notable ? el('span', 'tag', 'stuck with him') : null, r.gist ? el('small', '', String(r.gist)) : null));
        };
        out.push(this.heading('What he has been reading'), ...reads.slice(0, 3).map(line));
        if (reads.length > 3) out.push(this.fold('reads', `${Math.min(9, reads.length - 3)} more`, reads.slice(3, 12).map(line)));
        out.push(el('p', 'fine', 'Excerpts from Simple English Wikipedia (CC BY-SA 4.0), linked to the originals.'));
      }

      const nights = (soul.nights || []).slice().reverse();
      if (nights.length) {
        const night = (n) => el('div', 'li night', icon('rest'), el('div', '', n.line || '', el('small', '', `Day ${realDay(n.day)}`)));
        out.push(this.heading('His last thought at bedtime'), night(nights[0]));
        if (nights.length > 1) out.push(this.fold('nights', 'Earlier bedtimes', nights.slice(1).map(night)));
      }
      const faded = (soul.faded || []).slice().reverse();
      if (faded.length) out.push(this.fold('faded', `${faded.length} thought${faded.length === 1 ? '' : 's'} he let go`, faded.map((f) => el('div', 'li gone', el('div', '', el('s', '', f.text || ''), el('small', '', `Day ${realDay(f.day)}, ${f.why || 'let go'}`))))));
      return out;
    });
  }

  fold(key, label, rows) {
    const d = el('details', 'fold', el('summary', '', label), ...rows);
    d.dataset.k = key;
    return d;
  }

  // a thought of his; it opens to how it grew
  grown(e, today, cls, note, pic) {
    const arc = e.arc || [];
    const d = el('details', `grown ${cls}`, el('summary', '', pic, el('span', '', e.text || '', note)));
    d.dataset.k = `g${e.id ?? e.key}`;
    d.append(growthGraph(e, today));
    const ol = el('ol', 'arc');
    for (const a of arc) ol.append(el('li', '', el('small', '', `Day ${realDay(a.day)}, ${STAGE[a.stage] || 'thought'}`), a.text || ''));
    d.append(ol);
    return d;
  }

  neighbour(id, r, tales) {
    const score = Math.max(-10, Math.min(10, Number(r.score) || 0));
    const name = NEIGHBOUR[id] || String(r.name || id);
    const d = el('details', `nb ${score <= -3 ? 'neg' : score >= 1.5 ? 'pos' : ''}`,
      el('summary', '', this.face(id), el('span', 'nb-who', el('b', '', name), r.why ? el('small', '', String(r.why)) : null), el('span', 'nb-word', String(r.label || 'neutral'))));
    d.dataset.k = `n${id}`;
    const more = el('div', 'nb-more', regardGraph(r, score));
    const f = this.state?.folk?.[id];
    const line = (label, text) => (text ? el('p', '', el('b', '', `${label}: `), String(text)) : null);
    const mood = this.state?.traders?.[id]?.mood;
    const back = typeof mood === 'number' ? `${mood < 0.25 ? 'Not speaking to him' : mood >= 0.8 ? 'Cheerful' : mood >= 0.5 ? 'So-so' : 'Grumpy'}${r.deals ? `, after ${num(r.deals)} deals` : ''}` : '';
    more.append(...[line('And the other way round', back), line('Mood', f?.mood), line('Wants', f?.goal), line('Heard', f?.gossip)].filter(Boolean));
    if (id === 'magpie') more.append(...betweenThem(this.state?.shop).map((t) => line('Between them', t)).filter(Boolean));
    const mine = tales.filter((n) => n.trader === id).slice(-3).reverse();
    if (mine.length) more.append(line('Lately', mine.map((n) => String(n.text).replace(/^[^:]*:\s*/, '')).join(' ')));
    d.append(more);
    return d;
  }

  face(id) {
    const c = el('canvas', 'pixel face');
    c.width = c.height = 20;
    c.setAttribute('aria-hidden', 'true');
    if (id === 'magpie') {   // the first of her two frames (design/shop/magpie.png, 24x32 each)
      const img = new Image();
      img.onload = () => c.getContext('2d').drawImage(img, 2, 3, 20, 20, 0, 0, 20, 20);
      img.src = '../design/shop/magpie.png';
      return c;
    }
    const fr = this.atlas.json.traders?.frames?.[`${id}_idle_0`]?.frame;
    if (!fr) return el('span', 'face', icon(id === 'creator' ? 'seal' : 'notice'));
    const x = c.getContext('2d');
    x.drawImage(this.atlas.img.traders, fr.x + Math.max(0, (fr.w - 20) >> 1), fr.y + 2, 20, 20, 0, 0, 20, 20);
    return c;
  }

  // ---------- money: his purse, what he saves for, the exchange, every coin in and out ----------
  money() {
    const { ticks, i, state } = this;
    const t = ticks[i], sub = this.sub.money;
    $('life-graphs').hidden = sub !== 'graphs';
    $('life-money').hidden = sub === 'graphs';
    const back = () => this.go('money', null);
    if (sub === 'graphs') {
      this.title('Mole Street Exchange', 'What the traders pay him. Not financial advice, least of all for moles.', back);
      this.market.render(ticks, i, state);
      return;
    }
    const moves = coinMoves(ticks, i);
    const line = (m) => el('li', '', el('span', 't', dayTime(ticks[m.k]).split(/ · |, /)[1] || ''), el('b', m.c > 0 ? 'up' : 'dn', signed(m.c)), el('span', '', m.text));
    if (sub === 'all') {
      const max = this.limit.money || PAGE;
      this.title('In and out', `${num(moves.length)} times his purse changed. He remembers the bad ones.`, back);
      this.fill('money', ['all', i, ticks.length, max], () => {
        const ol = el('ol', 'moves');
        let day = null;
        for (const m of moves.slice(0, max)) {
          const d = dayTime(ticks[m.k]).split(/ · |, /)[0];
          if (d !== day) { day = d; ol.append(el('li', 'day', d)); }
          ol.append(line(m));
        }
        return [ol, this.more('money', moves.length - max)];
      });
      return;
    }
    this.title('Money', 'All of it pretend. None of it, he says, enough.');
    this.fill('money', ['main', i, ticks.length, state?.tick], () => {
      const out = [];
      const due = 24 - ((t.tick + 1) % 24);
      const ms = msOfTick(t.tick + due) - (t.at ?? NaN);
      const min = Math.round(ms / 300000) * 5;
      const when = !Number.isFinite(ms) ? `due in ${due} moves` : min < 5 ? 'due any minute' : min < 100 ? `due in about ${min} minutes` : `due in about ${Math.round(min / 60)} hours`;
      out.push(el('div', 'purse',
        el('div', '', el('b', '', icon('money'), num(t.coins)), t.debt ? `coins in his purse, and ${num(t.debt)} owed` : 'coins in his purse, no debt'),
        state?.rent == null ? null : el('div', '', el('b', '', num(state.rent)), `rent, ${when}`)));
      const shop = readShop(state);
      if (shop) {
        const next = shop.items.filter((x) => !x.owned).sort((a, b) => a.price - b.price)[0];
        const mine = shop.items.filter((x) => x.owned).map((x) => x.name);
        if (shop.wish) {
          const bar = el('span', 'jar-bar', el('i', ''));
          bar.firstChild.style.width = `${Math.min(100, (100 * shop.jar) / (shop.wish.price || 1))}%`;
          out.push(el('p', 'save', 'Saving for: ', el('b', '', `${shop.wish.name}.`), ` ${num(shop.jar)} of ${num(shop.wish.price)} coins in the jar at Magpie & Sons.`, bar));
        } else if (next) out.push(el('p', 'save', 'Saving for: ', el('b', '', 'nothing yet.'), ` ${next.name.charAt(0).toUpperCase()}${next.name.slice(1)} at Magpie & Sons is ${num(next.price)}.`));
        if (mine.length) out.push(el('p', 'save', 'Bought and paid for: ', el('b', '', `${mine.join(', ')}.`)));
      }
      const rows = board(seriesAt(state, t.tick));
      out.push(this.heading('What the town pays', rows.length ? 'Graphs' : null, () => this.go('money', 'graphs')));
      if (rows.length) {
        const bd = el('div', 'slate');
        for (const r of rows) {
          const g = el('canvas', 'pixel good'); g.width = g.height = 16;
          this.panel.drawFrame(g.getContext('2d'), 'goods', r.good);
          const s = el('canvas', 'pixel spark'); s.width = 60; s.height = 10;
          drawSpark(s, r.spark, trendColour(r.pct));
          const c = el('span', 'ch', `${arrow(r.pct)} ${Math.abs(r.pct).toFixed(0)}%`);
          c.style.color = trendColour(r.pct);
          const b = button('g', () => { this.market.pick = r.good; this.go('money', 'graphs'); }, g, el('span', 'nm', r.good), s, el('span', 'pr', fmt(r.now)), c);
          b.title = `${r.good}: the best price is ${fmt(r.now)} coins. Open the graph.`;
          bd.append(b);
        }
        out.push(bd);
      } else out.push(el('p', 'none', 'The exchange is closed. Nobody has priced a worm yet.'));
      out.push(this.heading('In and out', moves.length > 8 ? 'All of it' : null, () => this.go('money', 'all')));
      out.push(moves.length ? el('ol', 'moves', ...moves.slice(0, 8).map(line)) : el('p', 'none', 'Not one coin has moved.'));
      return out;
    });
  }
}
