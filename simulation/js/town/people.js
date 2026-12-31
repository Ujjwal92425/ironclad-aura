// Twelve townspeople: eight MPFB2 bodies (models/town/people/build_people.py), shared clips,
// work spots, walking routes, night-time homecoming and heads that follow the knight.
import * as THREE_NS from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

const WALK_SPEED = 1.2;
const UP = new THREE_NS.Vector3(0, 1, 0);
const v1 = new THREE_NS.Vector3(), v2 = new THREE_NS.Vector3(), v3 = new THREE_NS.Vector3();
const q1 = new THREE_NS.Quaternion(), q2 = new THREE_NS.Quaternion();
const m1 = new THREE_NS.Matrix4();
const smoothTo = (from, to, rate, dt) => from + (to - from) * Math.min(1, rate * dt);
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export async function create({ THREE, scene, loader, layout }) {
  const gltf = await loader.loadAsync(new URL('../../assets/town/people.glb', import.meta.url).href);
  const { heightAt, walkable, SPOTS, ROUTES, BENCHES, HOUSES, HOUSE_TYPES, BRIDGE, CANAL } = layout;

  // GLTFLoader suffixes repeated bone names; every body has the same bones, so restore them
  const renamed = new Map();
  gltf.scene.traverse((o) => {
    const name = o.userData.name && THREE.PropertyBinding.sanitizeNodeName(o.userData.name);
    if (name && name !== o.name) { renamed.set(o.name, name); o.name = name; }
  });
  const find = (name) => gltf.scene.getObjectByName(name);
  const bodies = Array.from({ length: 8 }, (_, i) => find(`Rig${i}`));
  const tools = Object.fromEntries(['Hammer', 'Tongs', 'Broom', 'Bucket', 'BucketR', 'Basket'].map((n) => [n, find(`Tool_${n}`)]));
  const refHips = bodies[0].getObjectByName('pelvis').position.clone();
  const refSpeed = bodies[0].userData.walkSpeed || 0.93;

  const seen = new Set();
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.receiveShadow = true;
    const m = o.material;
    if (seen.has(m)) return;
    seen.add(m);
    if (/^(Hair|Brow|Lash|Eye)/.test(m.name)) {
      Object.assign(m, { transparent: false, depthWrite: true, alphaTest: m.name.startsWith('Hair') ? 0.35 : 0.45, side: THREE.DoubleSide });
      m.alphaToCoverage = true;
    }
    if (m.name.startsWith('Skin')) { m.roughness = 0.62; m.side = THREE.FrontSide; }
    if (m.name === 'Cloth' || m.name === 'Leather') m.side = THREE.DoubleSide; // hems, veils, hat brims
  });

  // ---- clips, adapted per body: rotations are shared, only hip travel is scaled to leg length
  const baseClips = {};
  for (const clip of gltf.animations) {
    const tracks = [];
    for (const t of clip.tracks) {
      const [node, prop] = t.name.split('.');
      const bone = renamed.get(node) || node;
      if (prop === 'quaternion' || (prop === 'position' && bone === 'pelvis')) {
        const copy = t.clone();
        copy.name = `${bone}.${prop}`;
        tracks.push(copy);
      }
    }
    baseClips[clip.name] = new THREE.AnimationClip(clip.name, -1, tracks);
  }
  const clipCache = bodies.map((rig) => {
    const hips = rig.getObjectByName('pelvis').position;
    const ratio = hips.length() / refHips.length();
    const clips = {};
    for (const [name, base] of Object.entries(baseClips)) {
      const c = base.clone();
      const t = c.tracks.find((k) => k.name === 'pelvis.position');
      if (t) {
        const vals = Float32Array.from(t.values);
        for (let i = 0; i < vals.length; i += 3) {
          vals[i] = hips.x + (vals[i] - refHips.x) * ratio;
          vals[i + 1] = hips.y + (vals[i + 1] - refHips.y) * ratio;
          vals[i + 2] = hips.z + (vals[i + 2] - refHips.z) * ratio;
        }
        t.values = vals;
      }
      clips[name] = c;
    }
    return { clips, ratio };
  });

  // a clip with one arm frozen in the carrying pose (a basket hangs from it)
  const holding = (clips, name, side) => {
    const arm = new RegExp(`^(upperarm|lowerarm|hand|index_0\\d|middle_0\\d|ring_0\\d|pinky_0\\d|thumb_0\\d)_${side}\\.`);
    const tracks = clips[name].tracks.filter((t) => !arm.test(t.name));
    for (const t of clips.Carry.tracks) {
      if (arm.test(t.name)) tracks.push(new t.constructor(t.name, [0], Array.from(t.values.slice(0, 4))));
    }
    return new THREE.AnimationClip(`${name}Hold`, clips[name].duration, tracks);
  };

  // ---- static things walkers must go round (mine and the props standing on the streets)
  const AVOID = [
    // wide enough to clear the merchant behind the stall and the customer in front of it
    { x: SPOTS.stall.x + 0.1, z: SPOTS.stall.z, r: 1.85 }, { x: SPOTS.chat.x, z: SPOTS.chat.z, r: 1.25 },
    { x: SPOTS.anvil.x, z: SPOTS.anvil.z + 0.2, r: 1.0 }, { x: SPOTS.tavernTable.x, z: SPOTS.tavernTable.z, r: 1.2 },
    { x: SPOTS.cart.x, z: SPOTS.cart.z, r: 1.5 }, { x: SPOTS.sweeper.x, z: SPOTS.sweeper.z, r: 1.1 },
    { x: SPOTS.well.x, z: SPOTS.well.z, r: 1.1 },
    ...layout.LAMPS.map((l) => ({ x: l.x, z: l.z, r: 0.45 })),
    ...BENCHES.map((b) => ({ x: b.x, z: b.z, r: 1.0 })),
  ];

  // closed polyline -> points every 25 cm, bent round the obstacles
  function makePath(points) {
    const out = [];
    for (let i = 0; i < points.length; i++) {
      const [ax, az] = points[i], [bx, bz] = points[(i + 1) % points.length];
      const n = Math.max(1, Math.round(Math.hypot(bx - ax, bz - az) / 0.25));
      for (let k = 0; k < n; k++) out.push({ x: ax + (bx - ax) * k / n, z: az + (bz - az) * k / n });
    }
    for (let pass = 0; pass < 12; pass++) {
      for (const p of out) {
        for (const o of AVOID) {
          const dx = p.x - o.x, dz = p.z - o.z, d = Math.hypot(dx, dz);
          if (d >= o.r) continue;
          const nx = o.x + (d > 0.01 ? dx / d : 0) * o.r, nz = o.z + (d > 0.01 ? dz / d : 1) * o.r;
          if (walkable(nx, nz)) { p.x = nx; p.z = nz; } else { p.z = 2 * o.z - nz; }
        }
      }
      for (let i = 0; i < out.length; i++) {
        const a = out[(i + out.length - 1) % out.length], b = out[(i + 1) % out.length], p = out[i];
        const x = (a.x + p.x * 2 + b.x) / 4, z = (a.z + p.z * 2 + b.z) / 4;
        if (walkable(x, z)) { p.x = x; p.z = z; }
      }
    }
    return out;
  }

  // doors are not in the middle of the front (the smithy's is left of its open forge window)
  const DOOR_X = { cottage: -0.55, townhouse: 1.75, smithy: -2.45, tavern: 0 }; // Door_* nodes in houses.glb
  const doors = HOUSES.map((h) => {
    const at = (out) => {
      const d = HOUSE_TYPES[h.type].d / 2 + out, side = DOOR_X[h.type];
      return { x: h.x + Math.cos(h.yaw) * side + Math.sin(h.yaw) * d, z: h.z - Math.sin(h.yaw) * side + Math.cos(h.yaw) * d };
    };
    return { ...at(0.1), step: at(1.6) }; // walk to the step first, then straight in
  });
  const canalMid = (CANAL.minZ + CANAL.maxZ) / 2;
  const homeOf = (x, z) => {
    let best = null, bd = Infinity;
    for (const door of doors) {
      if ((door.z > canalMid) !== (z > canalMid)) continue;
      const d = Math.hypot(door.x - x, door.z - z);
      if (d < bd) { bd = d; best = door; }
    }
    return best;
  };

  // ---- the townspeople
  const people = [];
  const group = new THREE.Group();
  group.name = 'Townspeople';
  scene.add(group);

  // a second colourway: re-dye the coloured cloth, leave the linen (bright vertices) alone
  function dye(mesh, tint) {
    mesh.geometry = mesh.geometry.clone();
    const c = mesh.geometry.attributes.color;
    for (let i = 0; i < c.count; i++) {
      if (Math.max(c.getX(i), c.getY(i), c.getZ(i)) < 0.4) c.setXYZ(i, c.getX(i) * tint[0], c.getY(i) * tint[1], c.getZ(i) * tint[2]);
    }
  }

  function person(body, opts) {
    const rig = clone(bodies[body]);
    rig.position.set(0, 0, 0);
    const root = new THREE.Group();
    root.add(rig);
    group.add(root);
    const meshes = [];
    rig.traverse((o) => {
      if (!o.isMesh) return;
      meshes.push(o);
      o.castShadow = !/^(Eye|Brow|Lash)/.test(o.material.name);
      o.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.9, 0), 1.4);
      if (opts.tint && o.material.name === 'Cloth') dye(o, opts.tint);
    });
    const bones = {};
    rig.traverse((o) => { if (o.isBone) bones[o.name] = o; });
    const { clips, ratio } = clipCache[body];
    const mixer = new THREE.AnimationMixer(rig);
    const p = {
      root, rig, meshes, bones, mixer, clips, ratio, x: 0, z: 0, yaw: 0, speed: 0, offset: 0, waited: 0,
      state: 'work', tools: {}, saved: [], lag: 0, look: 0, shadows: true, actions: {}, current: null,
      nightOwl: false, phase: people.length * 1.37, ...opts,
    };
    p.play = (name, fade = 0.35) => {
      if (p.current === name) return;
      let a = p.actions[name];
      if (!a) {
        const clip = p.hold && name !== 'Carry' ? holding(clips, name, p.hold) : clips[name];
        a = p.actions[name] = mixer.clipAction(clip);
      }
      a.reset().setEffectiveWeight(1).fadeIn(p.current ? fade : 0).play();
      a.time = p.phase % a.getClip().duration;
      if (p.current) p.actions[p.current].fadeOut(fade);
      p.current = name;
    };
    for (const t of opts.carry || []) {
      p.tools[t] = tools[t].clone();
      p.tools[t].traverse((o) => { if (o.isMesh) o.castShadow = true; });
      group.add(p.tools[t]);
    }
    people.push(p);
    return p;
  }

  const stand = (p, x, z, yaw) => { p.x = p.spotX = x; p.z = p.spotZ = z; p.yaw = p.spotYaw = yaw; };

  // smith, merchant and customer, sweeper
  const smith = person(0, { kind: 'smith', clip: 'Hammer', carry: ['Hammer', 'Tongs'] });
  stand(smith, SPOTS.anvil.x, SPOTS.anvil.z + 0.6, Math.PI);
  const merchant = person(1, { kind: 'stand', clip: 'Talk', alt: 'Idle' });
  stand(merchant, SPOTS.stall.x, SPOTS.stall.z + 0.95, Math.PI);
  const customer = person(4, { kind: 'stand', clip: 'Idle', alt: 'Talk', hold: 'l', carry: ['Basket'] });
  stand(customer, SPOTS.stall.x + 0.25, SPOTS.stall.z - 0.95, 0);
  const sweeper = person(5, { kind: 'stand', clip: 'Sweep', carry: ['Broom'] });
  stand(sweeper, SPOTS.sweeper.x, SPOTS.sweeper.z, SPOTS.sweeper.yaw);
  // chatting pair
  const chatA = person(2, { kind: 'stand', clip: 'Talk', alt: 'Idle' });
  stand(chatA, SPOTS.chat.x - 0.48, SPOTS.chat.z, Math.PI / 2 - 0.15);
  const chatB = person(4, { kind: 'stand', clip: 'Idle', alt: 'Talk', tint: [1.35, 0.8, 0.6] });
  stand(chatB, SPOTS.chat.x + 0.48, SPOTS.chat.z, -Math.PI / 2 + 0.2);
  // two on benches, both watching the water
  const sit = (body, b, opts) => {
    const p = person(body, { kind: 'sit', ...opts });
    stand(p, BENCHES[b].x, BENCHES[b].z, BENCHES[b].yaw);
    return p;
  };
  sit(7, 0, { clip: 'Sit', nightOwl: true });
  sit(6, 3, { clip: 'SitTalk', alt: 'Sit' });

  // walkers and the water carrier
  const walker = (body, points, start, opts = {}) => {
    const p = person(body, { kind: 'walk', clip: 'Walk', state: 'route', ...opts });
    p.path = makePath(points);
    p.s = Math.floor(start * p.path.length);
    Object.assign(p, { x: p.path[p.s].x, z: p.path[p.s].z, spotX: p.path[p.s].x, spotZ: p.path[p.s].z });
    const next = p.path[(p.s + 1) % p.path.length];
    p.yaw = Math.atan2(next.x - p.x, next.z - p.z);
    return p;
  };
  walker(3, [[-8.6, -13.6], [-2, -15], [-0.9, -19], [-0.9, -32], [-6, -32.8], [-12, -32.6], [-6, -33.4], [0.9, -32],
    [0.9, -19], [-2, -13.2], [-8.6, -12.4]], 0.05, { clip: 'Carry', carry: ['Bucket', 'BucketR'], pace: 0.85 });
  walker(1, ROUTES[0], 0.62, { tint: [0.55, 0.75, 1.25] });
  walker(6, ROUTES[1], 0.3, { tint: [0.6, 1.0, 0.7] });
  walker(2, ROUTES[3], 0.12, { tint: [1.25, 1.05, 0.7], nightOwl: true });

  // ---- per-frame helpers
  const worldPos = (bone, out) => out.setFromMatrixPosition(bone.matrixWorld);

  function turnWorld(bone, q) { // rotate a bone by a world-space rotation
    bone.parent.getWorldQuaternion(q2);
    bone.quaternion.premultiply(q2).premultiply(q).premultiply(q2.invert());
    bone.updateMatrixWorld(true);
  }

  function legIK(p, side, target) {
    const thigh = p.bones[`thigh_${side}`], calf = p.bones[`calf_${side}`], foot = p.bones[`foot_${side}`];
    const root = worldPos(thigh, new THREE.Vector3()), mid = worldPos(calf, new THREE.Vector3()), tip = worldPos(foot, new THREE.Vector3());
    const footQ = foot.getWorldQuaternion(new THREE.Quaternion());
    const a = root.distanceTo(mid), b = mid.distanceTo(tip);
    const to = target.clone().sub(root);
    const d = Math.min(Math.max(to.length(), Math.abs(a - b) + 1e-3), a + b - 1e-3);
    to.normalize();
    const x = (a * a - b * b + d * d) / (2 * d);
    const side_ = v1.set(Math.sin(p.yaw), 0.4, Math.cos(p.yaw));
    side_.addScaledVector(to, -side_.dot(to)).normalize();
    const knee = root.clone().addScaledVector(to, x).addScaledVector(side_, Math.sqrt(Math.max(0, a * a - x * x)));
    turnWorld(thigh, q1.setFromUnitVectors(mid.sub(root).normalize(), knee.clone().sub(root).normalize()));
    worldPos(calf, mid); worldPos(foot, tip);
    const end = root.clone().addScaledVector(to, d);
    turnWorld(calf, q1.setFromUnitVectors(tip.sub(mid).normalize(), end.sub(mid).normalize()));
    foot.parent.getWorldQuaternion(q2);
    foot.quaternion.copy(q2.invert().multiply(footQ));
    foot.updateMatrixWorld(true);
  }

  function remember(p, ...names) {
    for (const n of names) p.saved.push(p.bones[n], p.bones[n].quaternion.clone());
  }

  function restore(p) { // undo last frame's look/IK so the mixer starts from its own pose
    for (let i = 0; i < p.saved.length; i += 2) p.saved[i].quaternion.copy(p.saved[i + 1]);
    p.saved.length = 0;
  }

  function seat(p) {
    // pelvis on the plank (0.45 m), feet flat on the ground in front
    p.rig.position.set(0, 0, 0);
    p.root.updateMatrixWorld(true);
    const hips = worldPos(p.bones.pelvis, new THREE.Vector3());
    const fx = Math.sin(p.yaw), fz = Math.cos(p.yaw);
    p.root.position.x += p.x - fx * 0.04 - hips.x;
    p.root.position.z += p.z - fz * 0.04 - hips.z;
    p.root.position.y += 0.45 + 0.1 * p.ratio - hips.y;
    p.root.updateMatrixWorld(true);
    remember(p, 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r');
    for (const [side, s] of [['l', 1], ['r', -1]]) {
      const reach = 0.4 * p.ratio + (side === 'l' ? 0.05 : -0.02);
      v2.set(p.x + fx * reach + fz * s * 0.13, heightAt(p.x, p.z) + 0.085, p.z + fz * reach - fx * s * 0.13);
      legIK(p, side, v2.clone());
    }
  }

  function lookAtKnight(p, knight, dt) {
    const dx = knight.x - p.x, dz = knight.z - p.z, d = Math.hypot(dx, dz);
    const angle = wrap(Math.atan2(dx, dz) - p.yaw);
    const want = d < 3 && Math.abs(angle) < 2.0 ? THREE.MathUtils.clamp(angle, -1.15, 1.15) : 0;
    p.look = smoothTo(p.look, want, 5, dt);
    if (Math.abs(p.look) < 0.01) return;
    remember(p, 'neck_01', 'head');
    for (const n of ['neck_01', 'head']) turnWorld(p.bones[n], q1.setFromAxisAngle(UP, p.look * 0.5));
  }

  // hand centre in world space
  const grip = (p, side, out) => worldPos(p.bones[`hand_${side}`], out)
    .lerp(worldPos(p.bones[`middle_01_${side}`], v3), 0.75);

  function placeTools(p) {
    const fx = Math.sin(p.yaw), fz = Math.cos(p.yaw);
    const { Hammer, Tongs, Broom, Bucket, BucketR, Basket } = p.tools;
    if (Hammer) {
      grip(p, 'r', Hammer.position);
      // shaft tips forward as the arm comes down, face leading the swing
      const h = THREE.MathUtils.clamp((Hammer.position.y - p.root.position.y - 0.92) / 0.6, 0, 1);
      const pitch = -0.22 + h * 2.2;
      const y = v1.set(fx * Math.cos(pitch) + fz * 0.25, Math.sin(pitch), fz * Math.cos(pitch) - fx * 0.25).normalize();
      const z = v2.set(fx * Math.sin(pitch), -Math.cos(pitch), fz * Math.sin(pitch));
      z.addScaledVector(y, -z.dot(y)).normalize();
      Hammer.quaternion.setFromRotationMatrix(m1.makeBasis(v3.crossVectors(y, z), y, z));
      grip(p, 'l', Tongs.position);
      v1.set(p.x + fx * 0.6, p.root.position.y + 0.79, p.z + fz * 0.6).sub(Tongs.position).normalize();
      Tongs.quaternion.setFromUnitVectors(UP, v1);
      Tongs.position.addScaledVector(v1, -0.06);
    }
    if (Broom) {
      grip(p, 'l', Broom.position);
      const low = grip(p, 'r', new THREE.Vector3());
      const dir = low.sub(Broom.position).normalize();
      Broom.quaternion.setFromUnitVectors(v2.set(0, -1, 0), dir);
      Broom.position.addScaledVector(dir, -0.1);
    }
    for (const [tool, side] of [[Bucket, 'l'], [BucketR, 'r'], [Basket, 'l']]) {
      if (!tool) continue;
      grip(p, side, tool.position);
      tool.rotation.set(0, p.yaw, 0);
    }
  }

  // ---- movement
  function turnToward(p, yaw, dt, rate = 4) {
    p.yaw = wrap(p.yaw + THREE.MathUtils.clamp(wrap(yaw - p.yaw), -rate * dt, rate * dt));
  }

  // walk toward (tx, tz), waiting for the knight and stepping round other people; returns distance left
  function walkTo(p, tx, tz, dt, knight) {
    const dx = tx - p.x, dz = tz - p.z, dist = Math.hypot(dx, dz);
    const fx = dist > 0.01 ? dx / dist : Math.sin(p.yaw), fz = dist > 0.01 ? dz / dist : Math.cos(p.yaw);
    let want = WALK_SPEED * (p.pace || 1), side = 0;
    const ahead = (ox, oz, len) => {
      const along = (ox - p.x) * fx + (oz - p.z) * fz, across = (ox - p.x) * fz - (oz - p.z) * fx;
      return along > 0 && along < len && Math.abs(across) < 0.62 ? { along, across } : null;
    };
    if (ahead(knight.x, knight.z, 1.5)) {
      want = 0;
      p.waited += dt;
      if (p.waited > 3.5) { want = 0.6; side = ahead(knight.x, knight.z, 1.5).across > 0 ? -0.95 : 0.95; }
    } else {
      p.waited = Math.max(0, p.waited - dt);
      for (const o of people) {
        if (o === p || o.state === 'indoors') continue;
        const hit = ahead(o.x, o.z, 1.6);
        if (!hit) continue;
        side = hit.across > -0.12 ? -0.8 : 0.8; // away from them; head-on, both keep right
        if (hit.along < 0.75 && people.indexOf(o) < people.indexOf(p)) want = 0.25;
      }
    }
    p.offset = smoothTo(p.offset, side, 2.2, dt);
    p.speed = smoothTo(p.speed, Math.min(want, dist * 2.5 + 0.35), 4, dt);
    // steer at the target, shifted sideways (positive = character's left)
    const gx = tx + fz * p.offset - p.x, gz = tz - fx * p.offset - p.z;
    if (Math.hypot(gx, gz) > 0.02) turnToward(p, Math.atan2(gx, gz), dt);
    const step = p.speed * dt;
    let nx = p.x + Math.sin(p.yaw) * step, nz = p.z + Math.cos(p.yaw) * step;
    for (const o of [knight, ...people]) { // never overlap anybody
      if (o === p || o.state === 'indoors') continue;
      const ox = nx - o.x, oz = nz - o.z, d = Math.hypot(ox, oz);
      if (d < 0.62 && d > 1e-3 && d < Math.hypot(p.x - o.x, p.z - o.z)) { nx = o.x + ox / d * 0.62; nz = o.z + oz / d * 0.62; }
    }
    if (walkable(nx, nz)) { p.x = nx; p.z = nz; } else if (walkable(nx, p.z)) p.x = nx; else p.z = nz;
    return dist;
  }

  function think(p, dt, ctx, night) {
    const knight = ctx.playerPosition;
    const goOut = night < 0.35, goIn = night > 0.6 && !p.nightOwl;
    if (goIn && (p.state === 'route' || p.state === 'work')) {
      const off = Math.abs(p.x - BRIDGE.x) < BRIDGE.width && p.z < BRIDGE.maxZ && p.z > BRIDGE.minZ
        ? { x: 0, z: p.z > canalMid ? BRIDGE.maxZ + 0.6 : BRIDGE.minZ - 0.6 } : null;
      const home = homeOf((off || p).x, (off || p).z);
      p.way = [...(off ? [off] : []), home.step, home];
      p.state = 'goHome';
    }
    if (goOut && p.state === 'indoors') p.state = 'return';

    if (p.state === 'goHome') {
      const left = walkTo(p, p.way[0].x, p.way[0].z, dt, knight);
      if (left < (p.way.length > 1 ? 0.6 : 0.3)) p.way.shift();
      if (!p.way.length) p.state = 'indoors';
    } else if (p.state === 'return') {
      // a sitter whose bench the knight has taken stands by until it is free
      const taken = p.kind === 'sit' && Math.hypot(knight.x - p.spotX, knight.z - p.spotZ) < 1;
      if (taken && Math.hypot(p.x - p.spotX, p.z - p.spotZ) < 1.8) p.speed = 0;
      else if (walkTo(p, p.spotX, p.spotZ, dt, knight) < 0.3) {
        p.state = p.kind === 'walk' ? 'route' : 'work';
        if (p.kind === 'walk') p.s = nearest(p);
      }
    } else if (p.state === 'route') {
      // aim a little ahead along the path; the index only advances as fast as the walker gets there
      let ahead = p.path[(p.s + 3) % p.path.length];
      for (let k = 0; k < 6 && Math.hypot(p.path[(p.s + 1) % p.path.length].x - p.x, p.path[(p.s + 1) % p.path.length].z - p.z) < 0.7; k++) {
        p.s = (p.s + 1) % p.path.length;
        ahead = p.path[(p.s + 3) % p.path.length];
      }
      walkTo(p, ahead.x, ahead.z, dt, knight);
    } else if (p.state === 'work') {
      p.speed = 0;
      if (p.kind === 'stand') turnToward(p, p.spotYaw, dt);
    }

    const moving = p.state === 'goHome' || p.state === 'return' || p.state === 'route';
    if (moving) {
      const gait = p.clip === 'Carry' ? 'Carry' : 'Walk';
      if (p.speed > 0.12) {
        p.play(gait);
        p.actions[gait].timeScale = p.speed / (refSpeed * p.ratio);
      } else if (gait === 'Carry') {
        if (p.current === 'Carry') p.actions.Carry.timeScale = 0; else p.play('Carry');
      } else p.play('Idle');
    } else if (p.state === 'work') {
      if (p.alt) p.play(((ctx.elapsed + p.phase * 5) % 17) < 10 ? p.clip : p.alt, 0.6);
      else p.play(p.clip);
    }
  }

  function nearest(p) {
    let best = 0, bd = Infinity;
    p.path.forEach((q, i) => { const d = (q.x - p.x) ** 2 + (q.z - p.z) ** 2; if (d < bd) { bd = d; best = i; } });
    return best;
  }

  let frame = 0, first = true;
  function update(dt, ctx) {
    frame++;
    const night = ctx.time?.night ?? 0;
    if (first && night > 0.6) for (const p of people) if (!p.nightOwl) p.state = 'indoors';
    first = false;
    const cam = ctx.camera.position;
    people.forEach((p, i) => {
      think(p, dt, ctx, night);
      const out = p.state !== 'indoors';
      const dist = Math.hypot(p.x - cam.x, p.z - cam.z);
      const shown = out && dist < 90;
      if (p.root.visible !== shown) {
        p.root.visible = shown;
        for (const t of Object.values(p.tools)) t.visible = shown;
      }
      if (!shown) return;
      const near = dist < 30;
      if (near !== p.shadows) {
        p.shadows = near;
        for (const m of p.meshes) m.castShadow = near && !/^(Eye|Brow|Lash)/.test(m.material.name);
        for (const t of Object.values(p.tools)) t.traverse((o) => { if (o.isMesh) o.castShadow = near; });
      }
      const sitting = p.kind === 'sit' && p.state === 'work';
      if (!sitting) p.root.position.set(p.x, heightAt(p.x, p.z), p.z);
      p.root.rotation.y = p.yaw;
      p.lag += dt;
      const every = near ? 1 : dist < 50 ? 3 : 6;
      if (p.current && (frame + i) % every && p.lag < 0.2) return;
      restore(p);
      p.mixer.update(p.lag);
      p.lag = 0;
      if (sitting) seat(p);
      p.root.updateMatrixWorld(true);
      if (near) lookAtKnight(p, ctx.playerPosition, dt * every);
      placeTools(p);
    });
  }

  return {
    update,
    people,
    dynamicColliders: () => people.filter((p) => p.state !== 'indoors').map((p) => ({ x: p.x, z: p.z, r: 0.3 })),
  };
}
