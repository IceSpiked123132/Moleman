// Small pixel pictures for the book, the bar and his gauges: 11 by 11, in the style board's palette, drawn on
// a canvas from the rows below (one letter a pixel) and scaled up with square pixels.
const INK = { k: '#1b1423', p: '#f4ecd6', c: '#5e3a2e', l: '#8c5234', L: '#c07a42', s: '#e6b876', e: '#ffe48f', g: '#f0b13b', y: '#ffe48f', b: '#a8384a', r: '#d9533b', n: '#ea8f9b', m: '#3e6a3e', f: '#74a84e', d: '#2f4f86', u: '#5c8fca', i: '#8fe0d4', t: '#5a5672', w: '#8d8aa3' };
export const ICONS = {
  diary: ['.kkkkkkkkk.', 'kbbkpppppk.', 'kbbkpttppkk', 'kbbkpppppkk', 'kbbkptttpkk', 'kbbkpppppkk', 'kbbkpttppkk', 'kbbkpppppkk', 'kbbkkkkkkkk', 'kbbpppppppk', '.kkkkkkkkk.'],
  works: ['kkkkkkkkkkk', 'ksssssssssk', 'kskkkkkkksk', 'kskuuuyuksk', 'kskuuuuuksk', 'kskuufuuksk', 'kskfffffksk', 'kskmffmmksk', 'kskkkkkkksk', 'ksssssssssk', 'kkkkkkkkkkk'],
  letters: ['...........', 'kkkkkkkkkkk', 'kspppppppsk', 'kpspppppspk', 'kppspppsppk', 'kpppsbspppk', 'kppsbbbsppk', 'kpsppbppspk', 'ksppppppppk', 'kkkkkkkkkkk', '...........'],
  mind: ['...kkkkk...', '..kyyyyyk..', '.kyypyyyyk.', '.kypyyyygk.', '.kyyyyyygk.', '.kyyygyggk.', '..kyggggk..', '...kgggk...', '...ktttk...', '...ktttk...', '....kkk....'],
  money: ['...kkkkk...', '.kkgggggkk.', '.kgyyyyggk.', 'kgyygggyggk', 'kgyggkkgggk', 'kgyggkgsggk', 'kgyggkgsggk', 'kgyygggsggk', '.kgssssggk.', '.kkgggggkk.', '...kkkkk...'],
  find: ['...........', '.kk.kk.kk..', 'kbbkbbkbbk.', 'kbbkbbkbbk.', '.kk.kk.kk..', '..kkkkkk...', '.kbbbbbbk..', '.kbbbbbbbk.', '.kbbbbbbbk.', '..kbbbbkk..', '...kkkk....'],
  puff: ['...........', '....kkkk...', '..kkppppkk.', '.kppppppppk', 'kppppppppsk', 'kppkpppkpsk', 'kpppkkkppsk', '.kppppppsk.', '..kksksskk.', '...k.kk....', '..k........'],
  belly: ['....nn...n.', '...n..n.n..', '...n...n...', 'kkkkkkkkkkk', 'kesssssssLk', '.kssssssLk.', '.kssssssLk.', '..kLLLLLk..', '...kkkkk...', '...kcccck..', '...kkkkkk..'],
  smug: ['...........', '.....k.....', 'k...kgk...k', 'gk.kggyk.kg', 'kgkkgygkkgk', 'kggggyggggk', 'kgyggygggLk', 'kgbggdggbLk', 'kgggggggLLk', 'kkkkkkkkkkk', '...........'],
  calm: ['...i..i....', '....i..i...', '...i..i....', '...........', 'kkkkkkkkk..', 'kpmmmmmpkk.', 'kppppppsksk', 'kppppppskk.', '.kppppsk...', 'kkkkkkkkkk.', '.kssssssk..'],
  genius: ['.....k.....', '....kik....', '....kik....', '...kipik...', 'kkkiipiikkk', 'kiipppppiuk', 'kkkiipiukkk', '...kipuk...', '....kuk....', '....kuk....', '.....k.....'],
  dig: ['........kk.', '.......kssk', '......ksLk.', '.....ksLk..', '.kk.ksLk...', 'kwwkkLk....', 'kwwwtk.....', 'kwwwwtk....', 'kwwwwtk....', '.kwwttk....', '..kkkk.....'],
  rest: ['....kkkk...', '..kkyyk....', '.kyyyk.....', '.kyyk......', 'kyyyk......', 'kyyyk......', 'kyyyyk...kk', '.kyyyykkkgk', '.kgyyyyygk.', '..kkgggkk..', '....kkk....'],
  notice: ['.....k.....', 'kkkkkbkkkkk', 'kppppbppppk', 'kpttttttppk', 'kpppppppppk', 'kptttttttpk', 'kpppppppppk', 'kpttttppppk', 'kpppppppppk', 'kkkkkkkkkkk', '...........'],
  refused: ['...........', '.kk.....kk.', 'krrk...krrk', 'krrrk.krrrk', '.krrrkrrrk.', '..krrrrrk..', '.krrrkrrrk.', 'krrrk.krrrk', 'krrk...krrk', '.kk.....kk.', '...........'],
  seal: ['...........', '...kkkkk...', '..kbbbbbk..', '.kbrbbbbbk.', 'kbrbggbbbbk', 'kbbgbbgbbbk', 'kbbbggbbbbk', '.kbbbbbbbk.', '..kbbbbbk..', '...kkkkk...', '...........'],
};
ICONS.read = ICONS.diary.map((row) => row.replace(/b/g, 'd'));   // a book, but not his

export function icon(name, cls = '') {
  const c = document.createElement('canvas');
  c.width = c.height = 11;
  c.className = `pixel ico ${cls}`.trim();
  c.setAttribute('aria-hidden', 'true');
  const x = c.getContext('2d');
  (ICONS[name] || []).forEach((row, j) => [...row].forEach((ch, i) => { if (INK[ch]) { x.fillStyle = INK[ch]; x.fillRect(i, j, 1, 1); } }));
  return c;
}
