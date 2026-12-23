// Small pixel pictures. ICONS, for the book, the bar and his gauges, are 11 by 11; STICKERS, the gifts that
// come with a letter, are 16 by 16. Both are in the style board's palette, drawn on
// a canvas from the rows below (one letter a pixel) and scaled up with square pixels.
export const INK = { k: '#1b1423', p: '#f4ecd6', c: '#5e3a2e', l: '#8c5234', L: '#c07a42', s: '#e6b876', e: '#ffe48f', g: '#f0b13b', y: '#ffe48f', b: '#a8384a', r: '#d9533b', n: '#ea8f9b', m: '#3e6a3e', f: '#74a84e', d: '#2f4f86', u: '#5c8fca', i: '#8fe0d4', t: '#5a5672', w: '#8d8aa3', h: '#c2dc72', v: '#a3878f', o: '#8d8aa3' };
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
  talk: ['.kkkkkkkkk.', 'kpppppppppk', 'kpppppppppk', 'kpbbpbbpbbk', 'kpbbpbbpbbk', 'kpppppppppk', 'kpppppppppk', '.kkkppkkkk.', '...kpk.....', '...kk......', '...........'],
  gossip: ['.kkkkkkkkk.', 'kppppbppppk', 'kpppbbbpppk', 'kpppbbbpppk', 'kppppbppppk', 'kpppppppppk', 'kppppbppppk', '.kkkkkkppk.', '......kppk.', '.......kkk.', '...........'],
  basket: ['...kkkkk...', '..kLLLLLk..', '.kLk...kLk.', 'kkLkkkkkLkk', 'ksssssssssk', 'kLsLsLsLsLk', 'ksLsLsLsLsk', 'kLsLsLsLsLk', '.kLsLsLsLk.', '.klllllllk.', '..kkkkkkk..'],
  mole: ['...kkkkk...', '..kwwwwwk..', '.kwwwwwwwk.', 'kwgggwgggwk', 'kwgpgggpgwk', 'kwgggwgggwk', 'ktwwwwwwwtk', '.ktwnnnwtk.', '..ktnnntk..', '...ktttk...', '....kkk....'],
  door: ['.kkkkkkkkk.', '.kLLLLLLLk.', '.kLlllllLk.', '.kLlLLLlLk.', '.kLlLLLlLk.', '.kLlllllLk.', '.kLLLLLgLk.', '.kLlllllLk.', '.kLlLLLlLk.', '.kLlllllLk.', 'kkkkkkkkkkk'],
  seal: ['...........', '...kkkkk...', '..kbbbbbk..', '.kbrbbbbbk.', 'kbrbggbbbbk', 'kbbgbbgbbbk', 'kbbbggbbbbk', '.kbbbbbbbk.', '..kbbbbbk..', '...kkkkk...', '...........'],
};
// the stamp on every postcard: him, in his spectacles
export const STAMP = ['k.k.k.k.k.k.k', '.kpppppppppk.', 'kpbbbbbbbbbpk', '.pbbbtttbbbp.', 'kpbbtwwwtbbpk', '.pbtwwwwwtbp.', 'kpbgggtgggbpk', '.pbgpgwgpgbp.', 'kpbgggtgggbpk', '.pbtwwnwwtbp.', 'kpbbtwnwtbbpk', '.pbbbtttbbbp.', 'kpbbbbbbbbbpk', '.pbggbgbggbp.', 'kpppppppppppk', '.k.k.k.k.k.k.'];
ICONS.read = ICONS.diary.map((row) => row.replace(/b/g, 'd'));   // a book, but not his

// one for each gift id the post office knows (postbox/lib.js, engine/world.py): letters keep the id, not the picture
export const STICKERS = {
  acorn: ['........k.......', '.......kck......', '.....kkcckk.....', '....kllLLLlkk...', '...klLLsLLLllk..', '..klLsLLsLLLllk.', '..klLLLLLLLlLck.', '..kccccccccccck.', '...kgyyggggLLk..', '...kgypgggLLLk..', '...kgyyggggLLk..', '...kggggggLLlk..', '....kggggLLlk...', '.....kggLLlk....', '......kklkk.....', '........k.......'],
  worm: ['................', '....kkk.........', '...knnnk........', '..knppnnk....kk.', '..knknknvk..knnk', '..knnnnnvk.knpnk', '..knnbnnvk.knnvk', '...knnnvk.knnnvk', '....knnvk.knnvk.', '....knnnvkknnvk.', '....knnnvknnnvk.', '.....knnnnnnvk..', '.....kvnnnnvk...', '......kvvvvk....', '.......kkkk.....', '................'],
  coin: ['......kkkk......', '....kkggggkk....', '...kggyyyyggk...', '..kgyyggggggLk..', '.kgyggggggggsLk.', '.kgygLggggLgsLk.', 'kgyggLLggLLggsLk', 'kgyggLLLLLLggsLk', 'kgyggLgLLgLggsLk', 'kgyggLggggLggsLk', '.kgygLggggLgsLk.', '.kgyggggggggsLk.', '..kgggggggssLk..', '...kLLssssLLk...', '....kkLLLLkk....', '......kkkk......'],
  mushroom: ['......kkkk......', '....kkbbrrkk....', '...kbbrrrrrrk...', '..kbrrpprrrrbk..', '.kbrrrpprrrppbk.', '.kbrrrrrrrrppbk.', 'kbrpprrrrrrrrrbk', 'kbrpprrrpprrrrbk', 'kbbrrrrrpprrrbbk', '.kbbbbbbbbbbbbk.', '..kkkpppppsskk..', '....kpppppssk...', '....kppppspsk...', '....kpppppssk...', '.....ksssssk....', '......kkkkk.....'],
  flower: ['......kk........', '..kk.kppk.kk....', '.kppkppppkppk...', '.kppppppppppsk..', '..kppgggggppsk..', '.kpppgyygLpppkk.', 'kppppgyggLpppppk', 'ksppsgggLLpppsk.', '.kkppsLLLsppsk..', '.kppppsppspppk..', '.kppskppskssk...', '..kffkkmkkkk....', '.kfhffkmkffk....', '..kfffmmfhffk...', '...kkmmmfffk....', '.....kkkkkk.....'],
  candle: ['.......k........', '......kyk.......', '......kyk.......', '.....kyegk......', '.....kyegk......', '......kgk.......', '.....kkckkk.....', '....kpppppsk....', '....kpppspsk....', '....kpppppsk.kk.', '....kppsppskkggk', '..kkkpppppsggkLk', '.kgggggggggggkLk', 'kgyygggggggLLgLk', '.kkgLLLLLLLkkkk.', '...kkkkkkkk.....'],
  cheese: ['................', '...........kk...', '........kkkyyk..', '.....kkkyyyyygk.', '..kkkyyyyyyyyggk', '.kyyyyyyyyyyyggk', 'kggggggggggggLLk', 'kgyyyLLyyyyyyLLk', 'kgyyLLLLyyyyyLLk', 'kgyyyLLyyyLyyLLk', 'kgyyyyyyyLLLyLLk', 'kgyLyyyyyyLyyLLk', 'kgLLLyyyyyyyyLk.', 'kgggggggggggLk..', '.kkkkkkkkkkkk...', '................'],
  bread: ['................', '....kkkkkkk.....', '..kkLLLLLLLkk...', '.kLLsssssssLLkk.', '.kLssesssessssLk', 'kLsseesseesssLlk', 'kLsesseesseesLlk', 'kLsssssssssssLlk', '.kLsppppppppsLlk', '.kLppppsppppsLlk', '.kLppspppppssLlk', '.kLpppppppspsLlk', '.kLpppppppppsLlk', '.kLLLLLLLLLLLlk.', '..kkkkkkkkkkkk..', '................'],
  star: ['.......kk.......', '......kygk......', '......kygk......', '.....kyyygk.....', '.kkkkkyyygkkkk..', 'kyyyyyypyyggggk.', '.kyyyyppyygggLk.', '..kyyyyyyyggLk..', '...kyyyyyggLk...', '...kyyyyygLLk...', '..kyyyyyyggLk...', '..kyyyggggLLk...', '.kyyggkkkLLLk...', '.kygkk...kkLk...', '..kk.......k....', '................'],
  key: ['..kkkk..........', '.kggggkk........', 'kgyyygggk.......', 'gyykkggLk.......', 'gyk..kgLk.......', 'gyk..kgLk.......', 'gygkkggLk.......', 'kggggyyggk......', '.kLLLkyyggk.....', '..kkk.kyyggk.k..', '.......kyyggkgk.', '........kyygggLk', '.........kygLkk.', '........kggLggk.', '........kgLkLk..', '.........kk.k...'],
  jewel: ['................', '....kkkkkkkk....', '...kiiuuuuddk...', '..kipiiuuuuddk..', '.kippiiuuuudddk.', 'kippiiiuuuuddddk', 'kiiiiiuuuuuddddk', 'kuuuuudddddttttk', '.kpiiiuuuuudddk.', '..kpiiuuuuuddk..', '...kpiiuuuddk...', '....kpiuuddk....', '.....kpuudk.....', '......kudk......', '.......kk.......', '................'],
  feather: ['...........kkk..', '.........kkuuuk.', '........kuuiiiuk', '.......kuiiipuk.', '......kuiiipuuk.', '....kkuiiipuudk.', '...kuuiiipuuddk.', '...kuiiipuuudk..', '..kuiiipuuuddk..', '..kuiipuuuddk...', '..kuipuuudkk....', '..kupudddk......', '..kpdddkk.......', '.kskkkk.........', 'ksk.............', '.k..............'],
  button: ['......kkkk......', '....kkrrrrkk....', '...krrnnnnrrk...', '..krnnrrrrrrrk..', '.krnrrrrrrrrrbk.', '.krnrrrrrrrrrbk.', 'krnrrkkrrkkrrrbk', 'krnrrkbrrkbrrrbk', 'krnrrrrrrrrrrrbk', 'krnrrkkrrkkrrrbk', '.krrrkbrrkbrrbk.', '.krrrrrrrrrrbbk.', '..krrrrrrrrbbk..', '...kbbrrrbbbk...', '....kkbbbbkk....', '......kkkk......'],
  clover: ['....kk....kk....', '...khhk..khhk...', '..khfffkkhfffk..', '.khffffhhfffffk.', '.kfffffffffffmk.', '..kffffmffffmk..', '...kfffmmffmk...', '..khffmmmfffk...', '.khffffmmffffk..', '.kfffffffffffmk.', '.kffffmkkffffmk.', '..kffmkmkkffmk..', '...kkkkmk.kkk...', '.....kmmk.......', '....kmmk........', '.....kk.........'],
  pebble: ['................', '................', '......kkkkk.....', '....kkwwwwwkk...', '...kwwppwwwwwk..', '..kwppwwwwwwwtk.', '.kwwpwwwwwwwwttk', '.kwwwwwwwtwwwttk', 'kwwwwwwwwwwwwttk', 'kwwtwwwwwwwwtttk', 'kwwwwwwwwwtttttk', '.kttwwwtttttttk.', '..kktttttttttk..', '....kkkkkkkkk...', '................', '................'],
  teacup: ['................', '....o..o........', '...o..o.........', '....o..o........', '..kkkkkkkkkk....', '.kppppppppppk...', 'kpLLLLLLLLLLpkk.', 'kppppppppppspppk', 'kppprpppprpskkpk', 'kpprrrpprrrskkpk', 'kppprpppprpskppk', '.kppppppppspppk.', '..kppppppskkkk..', '.ksssppppsssk...', '..kkssssskkk....', '....kkkkk.......'],
};

function paintRows(rows, cls) {
  const c = document.createElement('canvas');
  c.width = rows[0]?.length || 1; c.height = rows.length || 1;
  c.className = `pixel ${cls}`.trim();
  c.setAttribute('aria-hidden', 'true');
  const x = c.getContext('2d');
  rows.forEach((row, j) => [...row].forEach((ch, i) => { if (INK[ch]) { x.fillStyle = INK[ch]; x.fillRect(i, j, 1, 1); } }));
  return c;
}
export const icon = (name, cls = '') => paintRows(ICONS[name] || [], `ico ${cls}`.trim());
export const sticker = (id, cls = '') => paintRows(STICKERS[id] || [], `sticker ${cls}`.trim());
export const stamp = () => paintRows(STAMP, 'pc-stamp');
