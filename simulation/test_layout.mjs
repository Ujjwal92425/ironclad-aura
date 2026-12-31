// node simulation/test_layout.mjs
import assert from 'node:assert/strict';
import * as L from './js/town/layout.js';

const box = (h) => { const t = L.HOUSE_TYPES[h.type]; return [h.x - t.w / 2, h.x + t.w / 2, h.z - t.d / 2, h.z + t.d / 2]; };
const inside = (x, z) => L.HOUSES.some((h) => { const [a, b, c, d] = box(h); return x > a && x < b && z > c && z < d; });

assert.equal(L.HOUSES.length, 12);
assert.equal(new Set(L.HOUSES.map((h) => h.type)).size, 4);
for (const [i, a] of L.HOUSES.entries()) {
  const [x0, x1, z0, z1] = box(a);
  assert.ok(L.walkable(x0, z0) && L.walkable(x1, z1), `house ${i} out of bounds`);
  for (const b of L.HOUSES.slice(i + 1)) {
    const [u0, u1, v0, v1] = box(b);
    assert.ok(x1 <= u0 || u1 <= x0 || z1 <= v0 || v1 <= z0, `house ${i} overlaps another`);
  }
}
for (const p of [...L.LAMPS, ...L.BENCHES, ...Object.values(L.SPOTS), ...L.ROUTES.flat().map(([x, z]) => ({ x, z }))]) {
  assert.ok(L.walkable(p.x, p.z) && !inside(p.x, p.z), `bad point ${p.x},${p.z}`);
}
assert.ok(!L.walkable(10, -26), 'canal must block');
assert.ok(L.walkable(0, -26), 'bridge must be walkable');
assert.ok(Math.abs(L.heightAt(0, -26.5) - L.BRIDGE.rise) < 1e-9, 'bridge crown height');
assert.equal(L.heightAt(0, 0), 0);
console.log('layout ok');
