// Visitor letters: form checks, the proof-of-work solver, read codes, the report link. node web/test_letters.mjs
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { checkName, checkText, solvePow, readCodes, reportHref } from './js/letters.js';

assert.equal(checkName('Grub42'), null);
assert.equal(checkName('a.b c_d-e'), null);
assert.ok(checkName('ab'), 'too short');
assert.ok(checkName('x'.repeat(17)), 'too long');
assert.ok(checkName('Grub"42'), 'no quotes');
assert.ok(checkName('<b>hi</b>'), 'no brackets');
assert.equal(checkText('Hello Mortimer!'), null);
assert.ok(checkText('x'.repeat(201)));
assert.ok(checkText(' '));

const salt = 'abc123?expires=1';
const n = 4321;
const challenge = createHash('sha256').update(`${salt}${n}`).digest('hex');
const sol = await solvePow({ algorithm: 'SHA-256', challenge, salt, maxnumber: 10000, signature: 'sig' });
assert.deepEqual(sol, { algorithm: 'SHA-256', challenge, number: n, salt, signature: 'sig' });
await assert.rejects(solvePow({ algorithm: 'MD5', challenge, salt }));

assert.deepEqual(readCodes([{}, { post_visit: [{ code: 'a1b2c3' }, { code: 'zz' }] }, { post_visit: null }]), { a1b2c3: 1, zz: 1 });
const href = reportHref({ code: 'a1b2c3', user: 'Grub42', text: 'hi & bye' }, 4);
assert.ok(href.startsWith('mailto:hello@mortimerthemole.com?subject='));
assert.ok(decodeURIComponent(href).includes('Code: a1b2c3'));
console.log('letters ok');
import { setAnswers, answerFor } from './js/letters.js';
setAnswers([{}, { post_replies: [{ code: 'a1b2c3', reply: 'Thank you.' }] }]);
assert.equal(answerFor('a1b2c3'), 'Thank you.');
assert.equal(answerFor('nope'), '');
setAnswers([{ post_replies: [{ code: 'a1b2c3', reply: 'Later.' }] }, { post_replies: [{ code: 'a1b2c3', reply: 'It is a cat.' }] }]);
assert.equal(answerFor('a1b2c3'), 'Later. P.S. It is a cat.');
console.log('answers ok');
import { artInk, GIFTS, PALETTE, BLANK_ART, ART_CHARS } from './js/letters.js';
assert.equal(PALETTE.length, 24); assert.equal(ART_CHARS.length, 24);
assert.equal(artInk(BLANK_ART), false, 'blank page is not a drawing');
assert.equal(artInk(BLANK_ART.slice(0, 10) + 'f'.repeat(9) + BLANK_ART.slice(19)), true);
assert.equal(artInk('zz'), false);
assert.ok(Object.keys(GIFTS).length === 16);
console.log('pictures ok');

// every gift the post box knows has a drawing in our own colours, and a line to go with it
import { STICKERS, STAMP, INK } from './js/icons.js';
import { GIFTS as BOX } from '../postbox/lib.js';
assert.deepEqual(Object.keys(GIFTS).sort(), [...BOX].sort());
assert.deepEqual(Object.keys(STICKERS).sort(), [...BOX].sort());
for (const [id, rows] of Object.entries({ ...STICKERS, stamp: STAMP })) {
  assert.equal(rows.length, 16, id);
  for (const r of rows) { assert.equal(r.length, rows[0].length, id); assert.ok([...r].every((c) => c === '.' || c === ' ' || INK[c]), `${id}: ${r}`); }
}
console.log('stickers ok');
