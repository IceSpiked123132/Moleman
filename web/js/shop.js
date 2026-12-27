// Magpie & Sons: what the shop shows, outside and inside (the room itself is indoor.js). All of it is read from
// state.shop (CONTRACTS.md): names, prices, the jar, what he wishes for. It only shows; it never
// decides anything.
// The art is made by design/tools/make_shop.py; prices are painted here so they can change.

const INK = '#1b1423', PAPER = '#f4ecd6', LAMP = '#ffe48f';
const GLYPHS = {
  0: '111101101101111', 1: '010110010010111', 2: '110001010100111', 3: '110001010001110', 4: '101101111001001',
  5: '111100110001110', 6: '011100110101010', 7: '111001010010010', 8: '010101010101010', 9: '010101011001110',
  A: '010101111101101', D: '110101101101110', E: '111100110100111', G: '011100101101011', H: '101101111101101',
  I: '111010010010111', J: '001001001101010', K: '101101110101101', L: '100100100100111', M: '101111111101101',
  N: '110101101101101', O: '010101101101010', P: '110101110100100', R: '110101110101101', S: '011100010001110',
  T: '111010010010010', '?': '110001010000010', W: '101101111111101', Y: '101101010010010', '/': '001001010100100', ' ': '000000000000000',
};
export const textWidth = (s) => s.length * 4 - 1;

export function paintText(ctx, cx, y, s, colour, board = false) {
  const x0 = cx - (textWidth(s) >> 1);
  if (board) {
    ctx.fillStyle = INK; ctx.fillRect(x0 - 3, y - 2, textWidth(s) + 6, 9);
    ctx.fillStyle = PAPER; ctx.fillRect(x0 - 2, y - 1, textWidth(s) + 4, 7);
  }
  ctx.fillStyle = colour;
  [...s].forEach((ch, k) => {
    const g = GLYPHS[ch] || GLYPHS[' '];
    for (let i = 0; i < 15; i++) if (g[i] === '1') ctx.fillRect(x0 + k * 4 + (i % 3), y + Math.floor(i / 3), 1, 1);
  });
}

// 2000 -> 2K, 15000 -> 15K, for the narrow price tags in the window
export const shortPrice = (n) => (n >= 1000 ? `${Math.round(n / 1000)}K` : `${Math.round(n)}`);

// state.shop as the page uses it, or null when the game has no shop yet (then nothing is drawn)
export function readShop(state) {
  const s = state?.shop;
  if (!s || !Array.isArray(s.items)) return null;
  const items = s.items.map((i) => ({ id: String(i.id), name: String(i.name), price: Number(i.price) || 0, owned: !!i.owned, soldOut: !!i.sold_out, jar: Math.max(0, Math.floor(Number(i.jar) || 0)) }));
  const wish = items.find((i) => i.id === s.wish && !i.owned) || null;
  // every item has its own jar. With a wish the counter shows that one; without, all he has put by
  // (he may have gone off the idea and left the coins there)
  const jar = wish ? Math.max(0, Math.floor(Number(s.jar) || 0)) : items.reduce((n, i) => n + i.jar, 0);
  const goal = wish || [...items].sort((a, b) => b.jar - a.jar)[0];
  const level = !jar ? 0 : !goal?.price ? 4 : Math.max(1, Math.min(4, Math.floor((jar / goal.price) * 4)));
  return { items, wish, jar, level, rival: s.rival || null, bramWears: Array.isArray(s.bram_wears) ? s.bram_wears : [] };
}

export const has = (shop, id) => !!shop?.items.some((i) => i.id === id && i.owned);

export function jarLabel(shop) {
  if (shop.wish) return `${shop.jar}/${shop.wish.price}`;
  return shop.jar ? `JAR ${shop.jar}` : 'EMPTY';
}
