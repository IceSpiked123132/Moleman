// The side panel, the chalkboard ledger, the diary and the gallery. All run text goes in with
// textContent: thoughts, letters and titles are data, never markup.
import { faceFor, FACE_WORDS, projectsUpTo, splitForDay, hourOf } from './data.js';

const STATS = ['energy', 'fullness', 'joy', 'calm', 'wonder'];
const KIND_WORD = { write: 'writing', draw: 'drawing', build_page: 'building' };

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

export function clock(t) {
  return `DAY ${t.day} · ${String(hourOf(t)).padStart(2, '0')}:00`;
}

export class Panel {
  constructor(atlas) {
    this.atlas = atlas; // { img: {ui, feelings, mortimer}, json: {...} }
    this.bars = {};
    const ul = document.getElementById('bars');
    for (const s of STATS) {
      const li = el('li');
      const c = el('canvas', 'pixel');
      c.width = 69; c.height = 9;
      c.setAttribute('aria-hidden', 'true');
      const label = el('span');
      li.append(c, label);
      ul.append(li);
      this.bars[s] = { c, label, li };
    }
    this.lastDiaryKey = null;
  }

  frame(sheet, name) { return this.atlas.json[sheet].frames[name].frame; }

  drawFrame(ctx, sheet, name, dx = 0, dy = 0, w, h, sx0 = 0, sy0 = 0) {
    const f = this.frame(sheet, name);
    ctx.drawImage(this.atlas.img[sheet], f.x + sx0, f.y + sy0, w ?? f.w, h ?? f.h, dx, dy, w ?? f.w, h ?? f.h);
  }

  render(ticks, i, state) {
    const t = ticks[i];
    if (!t) return;
    const face = faceFor(t);
    // portrait
    const pc = document.getElementById('portrait').getContext('2d');
    pc.imageSmoothingEnabled = false;
    pc.clearRect(0, 0, 16, 16);
    if (face === 'idle') this.drawFrame(pc, 'mortimer', 'idle_0', 0, 0, 16, 16, 15, 13);
    else this.drawFrame(pc, 'feelings', `${face}_portrait`);

    const projects = projectsUpTo(ticks, i);
    const cur = [...projects].sort((a, b) => b.last - a.last)[0];
    document.getElementById('feeling').textContent = `feeling ${FACE_WORDS[face]} · mood ${Math.round(t.mood ?? 0)}`;
    let purse = `${t.coins} coins`;
    if (t.debt) purse += ` · ${t.debt} debt`;
    if (cur && t.tick - cur.last < 24) purse += ` · ${KIND_WORD[cur.kind] || 'making'} ${cur.title}`;
    document.getElementById('purse').textContent = purse;

    // bars, drawn from Art's ui atlas: icon, frame, fill = round(56 * value / 100)
    for (const s of STATS) {
      const v = s === 'energy' || s === 'fullness' ? t[s] : t.feelings?.[s];
      const val = Math.max(0, Math.min(100, Math.round(v ?? 0)));
      const { c, label, li } = this.bars[s];
      const ctx = c.getContext('2d');
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, c.width, c.height);
      this.drawFrame(ctx, 'ui', `icon_${s}`, 0, 0);
      this.drawFrame(ctx, 'ui', 'bar_frame', 9, 0);
      const fw = Math.round(56 * val / 100);
      if (fw > 0) this.drawFrame(ctx, 'ui', `fill_${s}`, 11, 2, fw, 5);
      const name = this.atlas.json.ui.meta.stats[s].label;
      label.textContent = `${name} ${val}`;
      li.title = `${name} ${val} of 100`;
    }

    const sp = splitForDay(ticks, i);
    const tot = sp.market + sp.workshop + sp.care || 1;
    const pct = (n) => Math.round((100 * n) / tot);
    const split = document.getElementById('split');
    split.textContent = '';
    split.append('Today: ', el('b', 'm', `market ${pct(sp.market)}%`), ' · ', el('b', 'w', `workshop ${pct(sp.workshop)}%`), ' · ', el('b', 'c', `care ${pct(sp.care)}%`));

    this.renderLedger(ticks, i);
    this.renderDiary(ticks, i);
  }

  renderLedger(ticks, i) {
    const t = ticks[i];
    const due = 24 - ((t.tick + 1) % 24);
    document.getElementById('ledger-sum').textContent = `coins ${t.coins} · net worth ${t.net_worth ?? '?'} · rent due in ${due}`;
    const ol = document.getElementById('ledger-rows');
    ol.textContent = '';
    for (let k = i; k >= Math.max(0, i - 5); k--) {
      const r = ticks[k];
      const li = el('li');
      const kind = r.accepted ? (r.kind || 'none') : 'none';
      const chip = el('span', `chip ${kind}`);
      chip.title = r.accepted ? `${r.kind}` : 'refused';
      const what = el('span', r.accepted ? '' : 'refused', shortResult(r));
      const dc = r.deltas?.coins ?? 0;
      if (dc) what.append(' ', el('span', dc > 0 ? 'gain' : 'loss', `${dc > 0 ? '+' : ''}${dc}c`));
      li.append(chip, el('span', 'tk', String(r.tick)), what, el('span', 'why', r.thought ? `“${r.thought}”` : ''));
      ol.append(li);
    }
  }

  renderDiary(ticks, i) {
    const key = `${ticks.length}:${i}`;
    if (key === this.lastDiaryKey) return;
    this.lastDiaryKey = key;
    const ol = document.getElementById('diary-rows');
    ol.textContent = '';
    for (let k = i; k >= Math.max(0, i - 40); k--) {
      const r = ticks[k];
      for (const w of r.world || []) {
        const li = el('li');
        li.append(el('span', 'when', `Day ${Math.floor(w.tick / 24) + 1}, tick ${w.tick}`), el('span', 'world', w.text));
        ol.append(li);
      }
      const li = el('li');
      li.append(el('span', 'when', `Day ${r.day}, tick ${r.tick}`));
      li.append(el('span', '', r.thought || '(no thought given)'));
      li.append(el('span', 'res', r.project?.content ? `${shortResult(r)} “${r.project.content}”` : shortResult(r)));
      ol.append(li);
      for (const l of r.letters || []) {
        const ll = el('li');
        ll.append(el('span', 'when', `Day ${r.day}, tick ${r.tick}`), el('span', 'letter', `A letter from his creator: “${l.text ?? l}”`));
        ol.append(ll);
      }
    }
  }

  renderGallery(ticks, i) {
    const box = document.getElementById('gallery');
    box.textContent = '';
    const ps = projectsUpTo(ticks, i);
    if (!ps.length) { box.append(el('p', 'muted', 'Nothing yet. He has not picked up a quill, a brush or a hammer.')); return; }
    const noun = { write: 'chapters', draw: 'drawings', build_page: 'pages' };
    for (const p of ps) {
      const d = el('section', 'proj');
      d.append(el('h3', '', p.title || `Project ${p.id}`));
      d.append(el('p', 'meta', `${KIND_WORD[p.kind] || p.kind} · ${p.steps} steps · ${p.milestones} ${noun[p.kind] || 'milestones'} finished · since tick ${p.started}`));
      const ol = el('ol');
      for (const ln of p.lines) ol.append(el('li', '', ln.text));
      d.append(ol);
      box.append(d);
    }
  }
}

export function shortResult(r) {
  const s = r.result || r.event || '';
  return s.length > 90 ? `${s.slice(0, 87)}…` : s;
}
