// His life: results in plain words, every coin explained, and works that were taken back stay gone.
import assert from 'node:assert';
import { plainResult, coinMoves, projectsUpTo } from './js/data.js';

assert.equal(plainResult({ result: 'Started a new draw project, "The Lamp" (-10 energy).' }), 'Started drawing “The Lamp”');
assert.equal(plainResult({ result: 'Write: step 12 of "On Mud". Finished chapter 3!' }), 'Finished chapter 3 of “On Mud”');
assert.equal(plainResult({ result: 'Build page: step 2 of "mole.html".' }), 'Built a bit more of “mole.html”');
assert.equal(plainResult({ result: 'Rested in the burrow (+40 energy).' }), 'Rested in the burrow (+40 puff).');
assert.ok(plainResult({ result: 'x'.repeat(400) }).length <= 130);
assert.equal(plainResult(null), '');

const t = (tick, coins, own = 0, world = []) => ({ tick, coins, deltas: { coins: own }, world, result: own ? 'Sold 1 worm to Pip the shrew for 3 coins.' : 'Dug.' });
const run = [t(1, 100), t(2, 103, 3, [{ kind: 'rent_paid', text: 'Rent day. 50 coins.' }]), t(3, 53), t(4, 53)];
const moves = coinMoves(run, 3);
assert.deepEqual(moves.map((m) => [m.k, m.c, !!m.rent]), [[2, -50, true], [1, 3, false]]);
assert.equal(moves[0].text, 'Rent');
assert.equal(moves.reduce((n, m) => n + m.c, 0), run[3].coins - run[0].coins, 'the moves add up to the purse');

const w = (tick, id, kind, title, accepted = true) => ({ tick, accepted, project: { id, kind, title, steps: 1 }, event: 'project_step' });
const works = [w(1, 1, 'draw', 'Kept'), w(2, 2, 'write', 'Wiped'), w(3, 3, 'draw', 'Wiped too'), w(4, 2, 'draw', 'New number two')];
assert.deepEqual(projectsUpTo(works, 2).map((p) => p.title), ['Kept', 'Wiped', 'Wiped too']);
assert.deepEqual(projectsUpTo(works, 3).map((p) => p.title), ['Kept', 'New number two']);
const last = [{ ...w(1, 1, 'write', 'Book'), event: 'project_done' }];
assert.equal(projectsUpTo(last, 0)[0].milestones, 1, 'the last chapter counts as finished');
console.log('life ok');
