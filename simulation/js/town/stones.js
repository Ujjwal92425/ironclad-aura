// Loose stones on the street edges and banks. The knight's feet kick them; they bounce, roll, slow down and
// splash into the canal. Own tiny physics (no library): spheres against ground, walls and a few colliders.
// ponytail: stones do not collide with each other; add a pairwise pass if they ever look stacked.
import { loadGLB, seeded, TREES } from './nature.js';

const G = 9.8;

export function inCanal(layout, x, z) {
  const { CANAL, BRIDGE } = layout;
  return z > CANAL.minZ && z < CANAL.maxZ && Math.abs(x - BRIDGE.x) > BRIDGE.width / 2;
}

function solids(layout) {
  const list = layout.HOUSES.map((h) => {
    const t = layout.HOUSE_TYPES[h.type];
    return { minX: h.x - t.w / 2, maxX: h.x + t.w / 2, minZ: h.z - t.d / 2, maxZ: h.z + t.d / 2 };
  });
  for (const l of layout.LAMPS) list.push({ x: l.x, z: l.z, r: .16 });
  for (const b of layout.BENCHES) list.push({ minX: b.x - .85, maxX: b.x + .85, minZ: b.z - .2, maxZ: b.z + .2 });
  for (const trees of Object.values(TREES)) for (const [x, z, s] of trees) list.push({ x, z, r: .42 * s });
  const { well, anvil } = layout.SPOTS;
  list.push({ x: well.x, z: well.z, r: 1.05 }, { x: anvil.x, z: anvil.z, r: .38 });
  return list;
}

/** Advance one stone. s = {x, y, z, vx, vy, vz, r, wet, asleep}. Returns 'splash' on the frame it hits water. */
export function stepStone(s, dt, layout, walls) {
  if (s.asleep) return null;
  const { CANAL, BRIDGE, BOUNDS } = layout;
  let event = null;
  const px = s.x;
  s.vy -= G * dt;
  s.x += s.vx * dt;
  s.y += s.vy * dt;
  s.z += s.vz * dt;

  if (s.wet) {                                       // sinking: water drag, channel walls, bed
    const drag = Math.exp(-4 * dt);
    s.vx *= drag; s.vz *= drag; s.vy = Math.max(s.vy, -.7);
    s.x += .12 * dt;                                 // the current nudges it downstream
    s.z = Math.min(Math.max(s.z, CANAL.minZ + s.r), CANAL.maxZ - s.r);
    if (s.y <= CANAL.bedY + s.r) { s.y = CANAL.bedY + s.r; s.asleep = true; }
    return null;
  }

  // bridge parapets
  const half = BRIDGE.width / 2 - s.r;
  if (s.z > CANAL.minZ && s.z < CANAL.maxZ && Math.abs(px - BRIDGE.x) <= half && Math.abs(s.x - BRIDGE.x) > half) {
    s.x = BRIDGE.x + Math.sign(s.x - BRIDGE.x) * half;
    s.vx *= -.4;
  }

  for (const c of walls) {
    if (c.r !== undefined) {
      const dx = s.x - c.x, dz = s.z - c.z, d = Math.hypot(dx, dz), min = c.r + s.r;
      if (d >= min || d === 0) continue;
      const nx = dx / d, nz = dz / d, vn = s.vx * nx + s.vz * nz;
      s.x = c.x + nx * min; s.z = c.z + nz * min;
      if (vn < 0) { s.vx -= 1.45 * vn * nx; s.vz -= 1.45 * vn * nz; }
    } else {
      const ox = Math.min(s.x + s.r - c.minX, c.maxX - s.x + s.r), oz = Math.min(s.z + s.r - c.minZ, c.maxZ - s.z + s.r);
      if (ox <= 0 || oz <= 0) continue;
      if (ox < oz) {
        const side = s.x < (c.minX + c.maxX) / 2 ? -1 : 1;
        s.x = side < 0 ? c.minX - s.r : c.maxX + s.r;
        if (s.vx * side < 0) s.vx *= -.45;
      } else {
        const side = s.z < (c.minZ + c.maxZ) / 2 ? -1 : 1;
        s.z = side < 0 ? c.minZ - s.r : c.maxZ + s.r;
        if (s.vz * side < 0) s.vz *= -.45;
      }
    }
  }
  if (s.x < BOUNDS.minX || s.x > BOUNDS.maxX) { s.x = Math.min(Math.max(s.x, BOUNDS.minX), BOUNDS.maxX); s.vx *= -.4; }
  if (s.z < BOUNDS.minZ || s.z > BOUNDS.maxZ) { s.z = Math.min(Math.max(s.z, BOUNDS.minZ), BOUNDS.maxZ); s.vz *= -.4; }

  if (inCanal(layout, s.x, s.z)) {                  // nothing to land on but water
    if (s.y <= CANAL.waterY) {
      s.wet = true;
      s.vy *= .2;
      event = 'splash';
    }
    return event;
  }

  const floor = layout.heightAt(s.x, s.z) + s.r * .7;
  if (s.y <= floor) {
    s.y = floor;
    s.vy = s.vy < -1.1 ? -s.vy * .32 : 0;
    const slope = (layout.heightAt(s.x, s.z + .05) - layout.heightAt(s.x, s.z - .05)) / .1;
    s.vz -= G * slope * .6 * dt;                     // rolls down the bridge
    const v = Math.hypot(s.vx, s.vz);
    if (v > 0) {
      const k = Math.max(0, v - 3.5 * dt) / v;
      s.vx *= k; s.vz *= k;
    }
    if (s.vy === 0 && Math.hypot(s.vx, s.vz) < .06 && Math.abs(slope) < .12) { s.asleep = true; s.vx = s.vz = 0; }
  }
  return event;
}

/** Foot against stone: player at p moving with velocity (pvx, pvz). Returns true if it was kicked. */
export function kick(s, p, pvx, pvz, random = Math.random) {
  if (s.wet) return false;
  const dx = s.x - p.x, dz = s.z - p.z, d = Math.hypot(dx, dz), reach = s.r + .3;
  const speed = Math.hypot(pvx, pvz);
  if (d >= reach || speed < .15 || Math.abs(s.y - p.y) > .45) return false;
  const nx = d > 1e-4 ? dx / d : pvx / speed, nz = d > 1e-4 ? dz / d : pvz / speed;
  const into = pvx * nx + pvz * nz;
  if (into <= 0 || s.vx * nx + s.vz * nz > into) return false;
  const heft = Math.min(1.35, .065 / s.r + .35);      // small ones fly further
  const out = (into * .9 + .4) * heft;
  const jitter = (random() - .5) * .9;
  s.vx = nx * out + pvx * .3 - nz * jitter;
  s.vz = nz * out + pvz * .3 + nx * jitter;
  s.vy = out * (.2 + random() * .35);
  s.asleep = false;
  return true;
}

function scatter(layout, walls) {
  const rnd = seeded(5), list = [];
  const { SOUTH_STREET: S, NORTH_STREET: N, LANE, CANAL, TREE, BRIDGE } = layout;
  const free = (x, z) => Math.hypot(x - TREE.x, z - TREE.z) > 4.2 && !walls.some((c) => c.r !== undefined
    ? Math.hypot(x - c.x, z - c.z) < c.r + .2
    : x > c.minX - .2 && x < c.maxX + .2 && z > c.minZ - .2 && z < c.maxZ + .2);
  function add(n, area) {
    for (let i = 0, guard = 0; i < n && guard < n * 20; guard++) {
      const [x, z] = area();
      if (!free(x, z)) continue;
      const r = .035 + rnd() ** 2 * .075;
      list.push({ x, z, y: layout.heightAt(x, z) + r * .7, r, vx: 0, vy: 0, vz: 0, wet: false, asleep: true,
        kind: (rnd() * 3) | 0, yaw: rnd() * 6.28, tone: .75 + rnd() * .35 });
      i++;
    }
  }
  const along = (z, spread) => () => [(rnd() - .5) * 74, z + (rnd() - .5) * spread];
  add(14, along(S.minZ + .35, .4));                  // south bank
  add(14, along(N.maxZ - .35, .4));                  // north bank
  add(12, along(S.maxZ - .25, .35));                 // street edges by the houses
  add(10, along(N.minZ + .25, .35));
  add(10, () => [(rnd() < .5 ? -1 : 1) * (LANE.maxX + (rnd() - .5) * .5), LANE.minZ + rnd() * (LANE.maxZ - LANE.minZ)]);
  add(8, () => [(rnd() < .5 ? -1 : 1) * (BRIDGE.width / 2 - .45), CANAL.minZ + rnd() * (CANAL.maxZ - CANAL.minZ)]);
  add(12, () => [(rnd() - .5) * 8, S.minZ + rnd() * 9]);   // around the bridge foot and the lane, where one walks
  return list;
}

export async function create({ THREE, scene, loader, layout }) {
  const gltf = await loadGLB(loader);
  const walls = solids(layout);
  const stones = scatter(layout, walls);
  const root = new THREE.Group();
  root.name = 'town-stones';
  scene.add(root);

  const dummy = new THREE.Object3D(), colour = new THREE.Color();
  const meshes = [0, 1, 2].map((k) => {
    const mine = stones.filter((s) => s.kind === k);
    const node = gltf.scene.getObjectByName(`Stone_${k}`);
    let prim;
    node.traverse((o) => { if (o.isMesh) prim ??= o; });
    const im = new THREE.InstancedMesh(prim.geometry, prim.material, mine.length);
    im.castShadow = im.receiveShadow = true;
    im.frustumCulled = false;
    mine.forEach((s, i) => {
      s.index = i;
      s.mesh = im;
      s.quat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), s.yaw);
      im.setColorAt(i, colour.setScalar(s.tone));
      place(s);
    });
    root.add(im);
    return im;
  });
  function place(s) {
    dummy.position.set(s.x, s.y, s.z);
    dummy.quaternion.copy(s.quat);
    dummy.scale.set(s.r, s.r * .8, s.r);
    dummy.updateMatrix();
    s.mesh.setMatrixAt(s.index, dummy.matrix);
  }

  // ---- splashes: expanding rings and a few drops ----
  const ringGeo = new THREE.RingGeometry(.8, 1, 28).rotateX(-Math.PI / 2);
  const rings = Array.from({ length: 8 }, () => {
    const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xcfe3e8, transparent: true, depthWrite: false, opacity: 0 }));
    m.visible = false;
    m.userData.age = 9;
    root.add(m);
    return m;
  });
  const DROPS = 64;
  const drops = Array.from({ length: DROPS }, () => ({ x: 0, y: -50, z: 0, vx: 0, vy: 0, vz: 0, on: false }));
  const dropGeo = new THREE.BufferGeometry();
  dropGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(DROPS * 3).fill(-50), 3));
  const spray = new THREE.Points(dropGeo, new THREE.PointsMaterial({ color: 0xdcecf2, size: .045, transparent: true, opacity: .85, depthWrite: false }));
  spray.frustumCulled = false;
  root.add(spray);
  let nextRing = 0, nextDrop = 0;
  function splash(x, z, strength) {
    for (let i = 0; i < 2; i++) {
      const r = rings[nextRing++ % rings.length];
      r.position.set(x, layout.CANAL.waterY + .03, z);
      r.userData.age = -i * .22;
    }
    for (let i = 0; i < 16; i++) {
      const d = drops[nextDrop++ % DROPS], a = Math.random() * 6.28, v = .3 + Math.random() * .8;
      Object.assign(d, { x, y: layout.CANAL.waterY, z, vx: Math.cos(a) * v, vz: Math.sin(a) * v,
        vy: (1 + Math.random() * 1.8) * strength, on: true });
    }
  }

  let prev = null;
  return {
    stones,
    update(dt, ctx) {
      dt = Math.min(dt, 1 / 30);
      const p = ctx.playerPosition;
      prev ??= p.clone();
      let pvx = dt > 0 ? (p.x - prev.x) / dt : 0, pvz = dt > 0 ? (p.z - prev.z) / dt : 0;
      if (Math.hypot(pvx, pvz) > 8) pvx = pvz = 0;    // a teleport is not a kick
      prev.copy(p);
      const touched = new Set();
      for (const s of stones) {
        if (Math.abs(s.x - p.x) < .6 && Math.abs(s.z - p.z) < .6 && kick(s, p, pvx, pvz)) touched.add(s);
        if (s.asleep) continue;
        const speed = Math.hypot(s.vx, s.vz), vy = s.vy;
        // two sub-steps keep fast stones from passing through parapets
        for (let i = 0; i < 2; i++) {
          if (stepStone(s, dt / 2, layout, walls) === 'splash') splash(s.x, s.z, Math.min(1, .5 + Math.abs(vy) * .12));
        }
        if (speed > .02 && !s.wet) {
          const axis = dummy.position.set(s.vz, 0, -s.vx).normalize();
          s.quat.premultiply(dummy.quaternion.setFromAxisAngle(axis, (speed * dt) / s.r));
        }
        touched.add(s);
      }
      for (const s of touched) { place(s); s.mesh.instanceMatrix.needsUpdate = true; }

      for (const r of rings) {
        r.userData.age += dt;
        const a = r.userData.age;
        r.visible = a > 0 && a < 1.4;
        if (!r.visible) continue;
        r.scale.setScalar(.08 + a * .75);
        r.material.opacity = .55 * (1 - a / 1.4) * (1 - .7 * (ctx.time?.night ?? 0));
      }
      const pos = dropGeo.attributes.position;
      let moving = false;
      drops.forEach((d, i) => {
        if (!d.on) return;
        moving = true;
        d.vy -= G * dt;
        d.x += d.vx * dt; d.y += d.vy * dt; d.z += d.vz * dt;
        if (d.y < layout.CANAL.waterY - .05) { d.on = false; d.y = -50; }
        pos.setXYZ(i, d.x, d.y, d.z);
      });
      if (moving) pos.needsUpdate = true;
    },
    meshes,
  };
}
