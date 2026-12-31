// The old tree, the seat against its trunk, and the sword and shield he leans beside him.
// Model: "Low poly big old tree 3d model free" by iGauravRajput, CC BY 4.0 (modified), see CREDITS.md.
import * as T from 'three';

const POSITION = new T.Vector3(-6.4, 0, -4.4);
// direction the seated knight faces; models/tree/scripts/02_web_game_tree.py carves the seat on this side
const FACING = new T.Vector3(0.96, 0, 0.28).normalize();
const RIGHT = new T.Vector3(-FACING.z, 0, FACING.x);          // the seated knight's right hand side
const TRUNK_RADIUS = 0.9;
const ASSET = (p) => new URL(p, import.meta.url).href;

// leaves flutter in the breeze; the same code drives their shadows
function addSway(material, time) {
  material.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = time;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\n uniform float uTime;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        {
          vec3 p = position;
          float t = uTime;
          transformed.x += sin(t * 1.7 + p.x * 1.3 + p.y * 0.9) * 0.05 + sin(t * 4.3 + p.z * 7.0 + p.x * 5.0) * 0.014;
          transformed.y += sin(t * 2.3 + p.z * 1.1 + p.x * 0.7) * 0.03 + sin(t * 5.1 + p.x * 6.0) * 0.008;
          transformed.z += cos(t * 1.4 + p.z * 1.2 + p.y) * 0.038;
        }`);
    // keep the canopy-shaped normal on back faces so the crown shades as one volume
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>',
      '#include <normal_fragment_begin>\n #ifndef DEPTH_PACKING\n normal = normalize(vNormal);\n #endif');
  };
  material.customProgramCacheKey = () => 'sway-' + material.type;
}

// Rest a weapon against the bark. `bottom` and `top` are the local y of the ends that touch ground and trunk;
// of the candidate sideways offsets the one where it stands on the lowest ground, most upright, wins.
function lean(object, surface, floor, { sides, halfWidth, bottom, top, gap, tipDown }) {
  const length = Math.abs(top - bottom);
  const across = (fn, side, v) => Math.max(...[-halfWidth, 0, halfWidth].map((o) => fn(side + o, v)));
  let best = null;
  for (const side of sides) {
    let run = 0.3, base = 0, fTop = 0;
    for (let i = 0; i < 3; i++) {
      const height = base + Math.sqrt(length * length - run * run);
      fTop = across(surface, side, height) + gap;
      let need = fTop + 0.24;
      for (let y = base + 0.3; y < height - 0.12; y += 0.1) {    // clear the bulges between the two ends
        const t = (y - base) / (height - base);
        need = Math.max(need, (across(surface, side, y) + gap - fTop * t) / (1 - t));
      }
      run = Math.min(need - fTop, length * 0.5);
      base = floor(side, fTop + run);                             // both weapons end in a point
    }
    if (!best || run + base * 3 < best.run + best.base * 3) best = { side, run, base, fTop };
  }
  const { side, run, base, fTop } = best;
  const at = (f, y) => POSITION.clone().addScaledVector(RIGHT, side).addScaledVector(FACING, f).setY(y);
  const low = at(fTop + run, base + 0.01), high = at(fTop, base + Math.sqrt(length * length - run * run));
  const up = high.clone().sub(low).normalize();
  const y = tipDown ? up.clone().negate() : up;
  const z = FACING.clone().addScaledVector(y, -FACING.dot(y)).normalize();
  object.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(new T.Vector3().crossVectors(y, z), y, z));
  object.position.copy(low).addScaledVector(y, -bottom);
}

export async function createTree(loader) {
  const [model, sword, shield, info] = await Promise.all([
    loader.loadAsync(ASSET('../assets/tree.glb')),
    loader.loadAsync(ASSET('../../models/sword/final/knight_longsword_draco.glb')),
    loader.loadAsync(ASSET('../../models/shield/final/knight_kite_shield_draco.glb')),
    fetch(ASSET('../assets/knight.json')).then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
  ]);

  const group = new T.Group();
  const time = { value: 0 };
  let trunk;
  model.scene.position.copy(POSITION);
  model.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = o.receiveShadow = true;
    const m = o.material;
    if (/leaf/i.test(m.name)) {
      Object.assign(m, { alphaTest: 0.28, alphaToCoverage: true, transparent: false, side: T.DoubleSide });
      m.emissive.set(0xffffff);                    // backlit leaves: lift them out of black
      m.emissiveMap = m.map;
      m.emissiveIntensity = 0.07;
      o.customDepthMaterial = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, map: m.map, alphaTest: 0.28, side: T.DoubleSide });
      addSway(m, time);
      addSway(o.customDepthMaterial, time);
      o.frustumCulled = false;
    } else {
      m.side = T.FrontSide;
      m.color.setRGB(0.78, 0.7, 0.62);             // the source bark is pale; warm it down to old oak
      trunk = o;
    }
  });
  group.add(model.scene);
  group.updateMatrixWorld(true);

  // distance of the real bark from the trunk centre, seen from the seat side, at a sideways offset and height
  const ray = new T.Raycaster(), inward = FACING.clone().negate();
  const surface = (side, height) => {
    ray.set(POSITION.clone().addScaledVector(RIGHT, side).addScaledVector(FACING, 6).setY(height), inward);
    const hit = ray.intersectObject(trunk, false)[0];
    return hit ? 6 - hit.distance : 0;
  };
  // height of whatever root lies under a spot (0 = bare ground)
  const down = new T.Vector3(0, -1, 0);
  const floor = (side, f) => {
    ray.set(POSITION.clone().addScaledVector(RIGHT, side).addScaledVector(FACING, f).setY(0.6), down);
    const hit = ray.intersectObject(trunk, false)[0];
    return hit ? Math.max(0, hit.point.y) : 0;
  };
  let back = 0;
  for (let y = 0.35; y <= 1.11; y += 0.15) {
    for (const s of [-0.16, 0, 0.16]) back = Math.max(back, surface(s, y));
  }
  const seat = back + (info.sitBackDistance ?? 0.214);

  // --- weapons resting on the trunk within reach: sword by his right hand, shield by his left
  const rest = new T.Group();
  rest.name = 'LeaningWeapons';
  rest.visible = false;
  for (const g of [sword.scene, shield.scene]) g.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  lean(sword.scene, surface, floor, { sides: [0.58, 0.66, 0.74, 0.82], halfWidth: 0.09, bottom: 0.927, top: -0.1, gap: 0.03, tipDown: true });
  lean(shield.scene, surface, floor, { sides: [-0.6, -0.68, -0.76, -0.84, -0.92, -1.0, -1.08, -1.16], halfWidth: 0.24, bottom: -0.465, top: 0.44, gap: 0.015, tipDown: false });
  rest.add(sword.scene, shield.scene);
  group.add(rest);

  const tree = {
    position: POSITION.clone(),
    trunkRadius: TRUNK_RADIUS,
    sitPosition: POSITION.clone().addScaledVector(FACING, seat),
    sitYaw: Math.atan2(FACING.x, FACING.z),
    setWeaponsLeaning(visible) { rest.visible = !!visible; },
  };

  // where the meadow has to make way: 1 = untouched, lower = short grass only, 0 = inside the trunk
  function clearing(x, z) {
    const dx = x - POSITION.x, dz = z - POSITION.z, d = Math.hypot(dx, dz);
    if (d < TRUNK_RADIUS) return 0;
    const f = dx * FACING.x + dz * FACING.z, s = dx * RIGHT.x + dz * RIGHT.z;
    if (f > 0 && f < seat + 1.7 && Math.abs(s) < (f < back + 0.9 ? 1.25 : 0.65)) return 0.3;
    return d < 2 ? 0.55 : 1;
  }

  return { group, tree, clearing, update(elapsed) { time.value = elapsed; } };
}
