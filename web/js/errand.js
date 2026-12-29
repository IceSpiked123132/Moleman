// Bram's walk between his stall and Magpie & Sons. Looks only: who is where changes no price and no deal.
// He comes out at the side of his counter, walks along the street in front of the stalls and goes in at the shop door.
export const ROUND = 240000;    // one round, by the clock, so a reload finds him in the same place
const OUT = 178;                // clear of the left end of his counter (town px, like the stalls)
const PACE = 34, HURRY = 90;    // px a second; he hurries when there is a customer

// is he off to the shop at this moment? Half his time while he has his eye on something, a quarter otherwise
export const offToShop = (now, rival) => now % ROUND < (rival ? ROUND / 2 : ROUND / 4);

export class Errand {
  constructor(stall, door) {
    this.stall = stall; this.behind = stall - OUT; this.length = this.behind + (door - OUT);
    this.d = 0;                  // how far along the way: 0 is behind his counter, length is the shop door
    this.inside = false;
    this.flip = null;            // which way he faces while he walks; null: standing
    this.fresh = true;
  }

  get home() { return this.d === 0 && !this.inside; }
  get x() { return this.d <= this.behind ? this.stall - this.d : OUT + (this.d - this.behind); }
  get front() { return this.d >= this.behind; }   // in front of the counters, or still behind his own

  // want: 'shop' or 'stall'. held: somebody is talking to him, so he stays where he is. customer: Mortimer is at
  // his stall or on his way, and that comes first.
  step(dt, { want, held = false, customer = false, snap = false }) {
    const shop = want === 'shop' && !customer;
    const goal = shop ? this.length : 0;
    this.flip = null;
    if (snap || this.fresh) { this.fresh = false; this.d = goal; this.inside = shop; return; }
    if (held && !customer) return;
    this.inside = shop && (this.inside || this.d === goal);
    if (this.d === goal) return;
    const go = (customer ? HURRY : PACE) * dt, was = this.x;
    this.d = this.d < goal ? Math.min(goal, this.d + go) : Math.max(goal, this.d - go);
    this.inside = shop && this.d === goal;
    if (this.x !== was) this.flip = this.x < was;
  }
}
