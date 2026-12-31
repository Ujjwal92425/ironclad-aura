// Who may stand where: houses, canal water, bridge parapets and whatever the town modules add.
// collider = { x, z, r } | { minX, maxX, minZ, maxZ }. Plain maths, no Three.js, so node can test it.
import { BOUNDS, BRIDGE, CANAL, HOUSES, HOUSE_TYPES, walkable } from './layout.js';

const EAVES = { cottage: 6, townhouse: 9, smithy: 7, tavern: 9 };   // camera occluder heights, roof included

export const HOUSE_BOXES = HOUSES.map((h) => {
  const t = HOUSE_TYPES[h.type];                                      // yaw is 0 or PI, so w stays along x
  return { minX: h.x - t.w / 2, maxX: h.x + t.w / 2, minZ: h.z - t.d / 2, maxZ: h.z + t.d / 2, height: EAVES[h.type] };
});

const half = BRIDGE.width / 2, PARAPET = 0.3;   // parapets stand just outside the deck, where canal.js builds them
export const WATER_BOXES = [
  // the water either side of the bridge: the body stays its radius back from the edge
  { minX: BOUNDS.minX, maxX: BRIDGE.x - half, minZ: CANAL.minZ, maxZ: CANAL.maxZ },
  { minX: BRIDGE.x + half, maxX: BOUNDS.maxX, minZ: CANAL.minZ, maxZ: CANAL.maxZ },
  // parapets run the whole deck, ramps included, so nobody steps onto a ramp from the side
  ...[BRIDGE.x - half - PARAPET, BRIDGE.x + half].map((x) => ({ minX: x, maxX: x + PARAPET, minZ: BRIDGE.minZ, maxZ: BRIDGE.maxZ })),
];

// eaves, the smithy awning and the signs stick out up to 0.9 m above head height: walkable under, not for the camera
const OVERHANG = 0.9, HEAD = 1.85;
export const CAMERA_BOXES = [...HOUSE_BOXES, ...HOUSE_BOXES.map((b) => ({
  minX: b.minX - OVERHANG, maxX: b.maxX + OVERHANG, minZ: b.minZ - OVERHANG, maxZ: b.maxZ + OVERHANG,
  minY: HEAD, height: b.height, margin: 0,
}))];

// how far a body at (x, z) sinks into c (> 0 = overlap) and the direction that gets it out
export function overlap(c, x, z, radius) {
  if (c.r !== undefined) {
    const dx = x - c.x, dz = z - c.z, d = Math.hypot(dx, dz);
    return { depth: c.r + radius - d, nx: d ? dx / d : 1, nz: d ? dz / d : 0 };
  }
  const dx = x - Math.min(Math.max(x, c.minX), c.maxX), dz = z - Math.min(Math.max(z, c.minZ), c.maxZ);
  const d = Math.hypot(dx, dz);
  if (d > 0) return { depth: radius - d, nx: dx / d, nz: dz / d };
  const faces = [[x - c.minX, -1, 0], [c.maxX - x, 1, 0], [z - c.minZ, 0, -1], [c.maxZ - z, 0, 1]];
  const [near, nx, nz] = faces.reduce((a, b) => (b[0] < a[0] ? b : a));
  return { depth: near + radius, nx, nz };
}

// Walk from prev towards next, sliding along anything solid. A body already inside something may
// walk out of it but never further in.
// ponytail: tests every collider every step (a few hundred); bucket by grid cell if that ever shows up.
export function resolve(prev, next, radius, colliders) {
  let x = prev.x, z = prev.z;
  const dx = next.x - x, dz = next.z - z;
  const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (radius / 2)));
  for (let i = 0; i < steps; i++) {
    const tx = x + dx / steps, tz = z + dz / steps;
    let px = tx, pz = tz;
    for (let pass = 0; pass < 3; pass++) {
      for (const c of colliders) {
        const o = overlap(c, px, pz, radius);
        if (o.depth > 0) { px += o.nx * o.depth; pz += o.nz * o.depth; }
      }
    }
    const before = colliders.map((c) => Math.max(0, overlap(c, x, z, radius).depth));
    const free = ([a, b]) => (walkable(a, b) || !walkable(x, z))
      && colliders.every((c, j) => overlap(c, a, b, radius).depth <= before[j] + 1e-6);
    const step = [[px, pz], [px, z], [x, pz], [tx, z], [x, tz]].find(free);
    if (!step) break;
    [x, z] = step;
  }
  return { x, z };
}

// how far the camera can sit from `target` along the unit vector `dir` before a house gets in the way
export function cameraDistance(target, dir, max, boxes = CAMERA_BOXES) {
  let best = max;
  for (const b of boxes) {
    const inMargin = target.x > b.minX - 0.25 && target.x < b.maxX + 0.25 && target.z > b.minZ - 0.25 && target.z < b.maxZ + 0.25;
    const m = inMargin ? 0 : b.margin ?? 0.25;
    let enter = 0, leave = best;
    for (const [o, d, lo, hi] of [[target.x, dir.x, b.minX - m, b.maxX + m], [target.z, dir.z, b.minZ - m, b.maxZ + m], [target.y, dir.y, b.minY ?? 0, b.height]]) {
      if (Math.abs(d) < 1e-9) {
        if (o < lo || o > hi) leave = -1;
        continue;
      }
      const t0 = (lo - o) / d, t1 = (hi - o) / d;
      enter = Math.max(enter, Math.min(t0, t1));
      leave = Math.min(leave, Math.max(t0, t1));
    }
    if (enter < leave) best = enter;
  }
  return best;
}
