// What moves in the upper two layers: the mushrooms' light, whoever lives in the train and the drain's drip
// (pictures by design/tools/make_upper.py). The still walls are painted into the level (js/levelart.js).
const UPPER = '../design/upper/';

export function preloadUpper(load) {
  load.json('upper_meta', `${UPPER}upper.json`);
  load.once('filecomplete-json-upper_meta', (key, type, m) => {
    for (const n of ['glow', 'eyes', 'curios']) load.spritesheet(`upper-${n}`, `${UPPER}${n}.png`, { frameWidth: m[n].frame[0], frameHeight: m[n].frame[1] });
  });
  for (const n of ['walls', 'trim']) load.image(`upper-${n}`, `${UPPER}${n}.png`);
}

// one of Art's pictures for paintLevel(): {img, x, y}
export const upperPic = (scene, n) => ({ img: scene.textures.get(`upper-${n}`).getSourceImage(), ...scene.cache.json.get('upper_meta')[n] });

export class UpperPlaces {
  constructor(scene, homeX) {
    const m = scene.cache.json.get('upper_meta');
    this.scene = scene;
    const at = (n, frame) => scene.add.image(m[n].x - homeX, m[n].y, `upper-${n}`, frame).setOrigin(0).setDepth(0.7);
    this.glow = [0, 1].map((f) => at('glow', f).setAlpha(0.2));
    this.eyes = at('eyes', 0);
    this.drip = scene.add.rectangle(105 - homeX, 0, 1, 2, 0x8fe0d4).setOrigin(0).setDepth(0.7).setVisible(false);
  }

  // every frame. Less motion: the light is even and the eyes stay open
  update(time) {
    const still = this.scene.reduced;
    this.glow.forEach((g, i) => g.setAlpha(still ? 0.18 : 0.18 + 0.16 * Math.sin(time / 1300 + i * Math.PI)));
    // look for a while, blink, and now and then nobody is there at all
    const t = time % 23000;
    this.eyes.setFrame(!still && t % 4100 < 160 ? 1 : 0).setVisible(still || t < 17000);
    // the drain drips down the old tree's shaft
    const d = time % 2900, y = Math.round(111 + (d / 1000) ** 2 * 130);
    this.drip.setY(y).setVisible(!still && y < 168);
  }
}
