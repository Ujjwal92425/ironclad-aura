// node simulation/test_stones.mjs
import assert from 'node:assert/strict';
import * as layout from './js/town/layout.js';
import { inCanal, kick, stepStone } from './js/town/stones.js';

const stone = (x, z, o = {}) => ({ x, z, y: layout.heightAt(x, z) + .05, r: .07, vx: 0, vy: 0, vz: 0, wet: false, asleep: false, ...o });
const run = (s, seconds, walls = []) => {
  let splashes = 0;
  for (let i = 0; i < seconds * 120; i++) if (stepStone(s, 1 / 120, layout, walls) === 'splash') splashes++;
  return splashes;
};

// kicked along the street: moves, slows down, comes to rest on the ground
let s = stone(10, -20);
assert.ok(kick(s, { x: 9.7, y: 0, z: -20 }, 3, 0, () => .5));
run(s, 6);
assert.ok(s.x > 11 && s.x < 16, `rolled to ${s.x}`);
assert.ok(s.asleep && Math.abs(s.y - s.r * .7) < 1e-6);

// standing still or walking away never kicks
assert.ok(!kick(stone(10, -20), { x: 9.7, y: 0, z: -20 }, 0, 0));
assert.ok(!kick(stone(10, -20), { x: 9.7, y: 0, z: -20 }, -3, 0));

// over the bank: one splash, ends on the canal bed
s = stone(10, -22.8, { vz: -2.5 });
assert.equal(run(s, 8), 1);
assert.ok(inCanal(layout, s.x, s.z) && s.wet && s.asleep);
assert.ok(Math.abs(s.y - (layout.CANAL.bedY + s.r)) < 1e-6);

// on the bridge the parapets keep it out of the water
s = stone(0, -26.5, { vx: 6 });
assert.equal(run(s, 8), 0);
assert.ok(!s.wet && Math.abs(s.x) <= layout.BRIDGE.width / 2, `on deck at x ${s.x}`);
assert.ok(s.y >= layout.heightAt(s.x, s.z));

// a wall sends it back
s = stone(5, -17.5, { vz: 4 });
run(s, 4, [{ minX: 3, maxX: 7, minZ: -17, maxZ: -10 }]);
assert.ok(s.z < -17, `stopped before the wall at ${s.z}`);

console.log('stones ok');
