// node simulation/test_collision.mjs
import assert from 'node:assert/strict';
import { resolve, cameraDistance, overlap, HOUSE_BOXES, WATER_BOXES } from './js/town/collision.js';
import { BRIDGE, CANAL, HOUSES, heightAt, walkable } from './js/town/layout.js';

const R = 0.3, solid = [...HOUSE_BOXES, ...WATER_BOXES];
const clear = (p, list = solid) => list.every((c) => overlap(c, p.x, p.z, R).depth < 1e-5);
// walk in a straight line for `secs` at run speed, checking every frame
function walk(from, dirX, dirZ, secs, list = solid) {
  let p = { ...from };
  const len = Math.hypot(dirX, dirZ);
  for (let t = 0; t < secs; t += 1 / 30) {
    p = resolve(p, { x: p.x + (dirX / len) * 4 / 30, z: p.z + (dirZ / len) * 4 / 30 }, R, list);
    assert.ok(walkable(p.x, p.z) && clear(p, list), `bad spot ${p.x.toFixed(2)}, ${p.z.toFixed(2)}`);
  }
  return p;
}

// open ground: exactly where asked
assert.deepEqual(resolve({ x: 0, z: 0 }, { x: 0.1, z: -0.1 }, R, solid), { x: 0.1, z: -0.1 });

// into a house wall at an angle: stops a radius short and slides along it
const h = HOUSE_BOXES[HOUSES.findIndex((q) => q.z < -36 && q.x === 10)];
let p = walk({ x: h.minX + 1, z: h.maxZ + 2 }, 0.5, -1, 1);
assert.ok(Math.abs(p.z - (h.maxZ + R)) < 1e-6 && p.x > h.minX + 1.8, `slide ${p.x},${p.z}`);
// a wall is never tunnelled through, even with a huge step
p = resolve({ x: h.minX + 2, z: h.maxZ + 1 }, { x: h.minX + 2, z: h.minZ - 1 }, R, solid);
assert.ok(p.z >= h.maxZ + R - 1e-6, 'tunnelled');

// canal edge: stays dry, can still walk along it
p = walk({ x: 10, z: -20 }, 0.3, -1, 3);
assert.ok(p.z >= CANAL.maxZ + R - 1e-6 && p.x > 10.5, `edge ${p.x},${p.z}`);

// straight across the bridge, south to north, climbing and coming down
p = walk({ x: 0, z: -19 }, 0, -1, 4);
assert.ok(p.z < BRIDGE.minZ - 1, `crossed, got ${p.z}`);
assert.ok(heightAt(0, -26.5) > 0.9);
// diagonally on the deck: slides along the parapet, still gets across
p = walk({ x: 0, z: -20 }, 0.6, -1, 5);
assert.ok(p.z < CANAL.minZ, `parapet snag at ${p.x},${p.z}`);
// at a ramp's side from the street: stopped by the parapet, never a step up through it
p = walk({ x: 3, z: -22.4 }, -1, 0, 1);
assert.ok(Math.abs(p.x - (BRIDGE.width / 2 + 0.3 + R)) < 1e-6, `side entry ${p.x},${p.z}`);
// approaching the bridge head-on but off-centre slides on to the deck instead of sticking
p = walk({ x: 1.6, z: -20 }, 0, -1, 3);
assert.ok(p.z < CANAL.minZ, `stuck at the parapet end ${p.x},${p.z}`);

// a person: go round, never overlap, and a body that starts overlapping can walk out
const person = { x: 0, z: 5, r: 0.3 };
p = walk({ x: 0.2, z: 7 }, 0, -1, 2, [person]);
assert.ok(p.z < 4.5, `stuck on a walker ${p.z}`);
p = resolve({ x: 0.3, z: 5 }, { x: 0.45, z: 5 }, R, [person]);
assert.ok(p.x > 0.3, 'cannot escape an overlap');
p = resolve({ x: 0.3, z: 5 }, { x: 0.2, z: 5 }, R, [person]);
assert.ok(p.x >= 0.3, 'walked further into a person');

// camera: stops in front of a house, unhindered in the open and above the roof
const south = { x: 0, y: 0, z: -1 };
assert.ok(Math.abs(cameraDistance({ x: 10, y: 1.45, z: h.maxZ + 0.3 }, south, 4) - 0.05) < 1e-6);
assert.equal(cameraDistance({ x: 0, y: 1.45, z: 0 }, south, 4), 4);
assert.equal(cameraDistance({ x: 10, y: 12, z: h.maxZ + 0.3 }, south, 4), 4);
// above head height the eaves and signs count too
const out = { x: 0, y: 0, z: -1 };
assert.ok(Math.abs(cameraDistance({ x: 10, y: 2.2, z: h.maxZ + 2 }, out, 4) - (2 - 0.9)) < 1e-6, 'overhang');
assert.ok(Math.abs(cameraDistance({ x: 10, y: 1.45, z: h.maxZ + 2 }, out, 4) - (2 - 0.25)) < 1e-6, 'wall below the eaves');
console.log('collision ok');
