// Mortimer's little habits: what he does with himself between two ledger lines. Looks only, never an action.
// The drawings are design/sprites/moves.* (design/tools/make_mortimer_moves.py). No Phaser in here.

// breaks in the long loops: he writes, draws, builds and sleeps for minutes on end
const BREAKS = {
  write: ['think', 'think', 'crumple', 'sneeze', 'polish', 'yawn'],
  draw: ['squint', 'squint', 'squint', 'sneeze', 'polish', 'stare'],
  build_page: ['stare', 'scratch', 'polish', 'yawn'],
  rest: ['snore', 'snore', 'sprawl'],
  read: ['polish', 'sneeze', 'yawn', 'stare'],
};
const COMMON = ['blink', 'blink', 'polish', 'scratch', 'stare', 'sneeze'];
// these repeat until told to stop: how many rounds he does
const ROUNDS = { dance: 4 };

// what would suit him now. t: the ledger line he is on; place: where he stands
export function habitsFor(t, place) {
  const a = t?.accepted ? t.action?.action : null;
  if (BREAKS[a]) return BREAKS[a];
  if (place === 'shop') return ['polish', 'count'];
  const out = [...COMMON];
  if ((t?.energy ?? 100) < 40) out.push('yawn', 'yawn', 'yawn');
  if ((t?.coins ?? 0) >= 50 && ['home', 'desk', 'shelf', 'bed'].includes(place)) out.push('count', 'count');
  if ((t?.feelings?.joy ?? 0) >= 75 && !t?.debt) out.push('dance', 'dance');
  return out;
}

// one of them, never the same twice running (unless it is the only one). roll: 0..1
export function pickHabit(t, place, last, roll = Math.random()) {
  const all = habitsFor(t, place);
  const fresh = all.filter((h) => h !== last);
  const from = fresh.length ? fresh : all;
  return from[Math.min(from.length - 1, Math.floor(roll * from.length))];
}

// how long a move takes, in ms. anim: its entry in moves.json
export function habitMs(name, anim) {
  return Math.round((anim.frames.length / anim.frameRate) * (ROUNDS[name] || 1) * 1000);
}

// the best thing in a find, to hold up over his head
export function bestFind(goods) {
  const have = new Set(goods.map((g) => g.good));
  return ['jewel', 'fossil', 'crystal'].find((g) => have.has(g)) || null;
}

// the trader he brings an order to: the ledger only says it in words
export function orderTrader(result) {
  const m = /^Brought the \w+ to (Pip|Bram|Madame Vole)/.exec(result || '');
  return m ? { Pip: 'pip', Bram: 'bram', 'Madame Vole': 'vole' }[m[1]] : null;
}
