// The two places in the deep: the Fossil Dig (a giant skeleton he builds from fossils) and the Deep Stream
// (one bottle a real day). Everything is read from the ledger up to a tick, so scrubbing back is safe.
// Engine events (engine/world.py): bone_set, skeleton_done, skeleton_sold, bottle_fetched; world news kind "bottle".

export const BONES_NEEDED = 30;

// {bones, need, sold, fetched, bottle: {text, src, fetched, tick} | null, lastFetched: text | null}
export function deriveDeep(ticks, upto) {
  const d = { bones: 0, need: BONES_NEEDED, sold: 0, fetched: 0, bottle: null, lastFetched: null };
  for (let k = 0; k <= Math.min(upto, ticks.length - 1); k++) {
    const t = ticks[k];
    for (const w of t.world || []) {
      if (w?.kind === 'bottle' && typeof w.text === 'string') d.bottle = { text: w.text, src: w.src || 'stock', fetched: false, tick: w.tick ?? t.tick };
    }
    if (!t.accepted) continue;
    if (t.event === 'bone_set' || t.event === 'skeleton_done') d.bones = Math.min(d.need, d.bones + 1);
    else if (t.event === 'skeleton_sold') { d.bones = 0; d.sold += 1; }
    else if (t.event === 'bottle_fetched') {
      d.fetched += 1;
      if (d.bottle) { d.bottle.fetched = true; d.lastFetched = d.bottle.text; }
    }
  }
  return d;
}

export function fossilCaption(d) {
  if (d.bones >= d.need) return `The giant skeleton is finished, ${d.need} bones. Big claws, long nose, and he has not noticed a thing. Madame Vole offers 4000 coins. He may sell it, or leave it standing.`
    + (d.sold ? ` (He sold ${d.sold === 1 ? 'one' : d.sold} before.)` : '');
  const tail = d.sold ? ` He has sold ${d.sold === 1 ? 'one skeleton' : d.sold + ' skeletons'} to Madame Vole before. This is the next.` : '';
  if (!d.bones) return `The Fossil Dig. A chalk sketch on the wall, of something enormous. A fossil he sets in here is a fossil he does not sell.${tail}`;
  return `The Fossil Dig. A giant skeleton, ${d.bones} of ${d.need} bones in place. Every one is a fossil he chose not to sell.${tail}`;
}

export function streamCaption(d) {
  const b = d.bottle;
  if (!b) return 'An underground stream. The deepest, coldest bath in town. A bottle sometimes comes down it.';
  return b.fetched ? `The Deep Stream. He fished out today's bottle: ${b.text}`
    : `The Deep Stream. Today's bottle is bobbing past. ${b.text}`;
}

export function shelfCaption(d) {
  if (!d.fetched) return 'Soggy Post: his shelf for the bottles he fishes out of the stream. None yet.';
  return `Soggy Post. ${d.fetched === 1 ? 'One bottle' : d.fetched + ' bottles'} he has fished out of the stream. The last one: ${d.lastFetched}`;
}
