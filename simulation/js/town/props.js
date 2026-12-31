// Street furniture and work places: benches, well, forge and anvil, market stall, cart, barrels, washing lines.
// Templates: assets/town/props.glb (models/town/nature/scripts/build_props.py). Static copies are merged per
// material, so the whole town's clutter costs about one draw call per material.
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { loadGLB } from './nature.js';

const URL_GLB = new URL('../../assets/town/props.glb', import.meta.url).href;
const PI = Math.PI;

// [template, x, z, yaw, y, scale, tiltX, tiltZ]
function placements(layout) {
  const { BENCHES, SPOTS } = layout;
  const list = BENCHES.map((b) => ['Bench', b.x, b.z, b.yaw]);
  const { well, anvil, stall, cart } = SPOTS;
  list.push(
    ['Well', well.x, well.z, well.yaw], ['Bucket', well.x - 1.3, well.z + .45, .6], ['Sack', well.x + 1.35, well.z - .45, 1],
    ['Anvil', anvil.x, anvil.z, anvil.yaw], ['Sledge', anvil.x - .42, anvil.z, 0, 0, .85, 0, -.3],
    ['Forge', 3.6, -35.2, 0], ['Bucket', 4.7, -34.6, 0],
    ['Stall', stall.x, stall.z, stall.yaw],
    ['Basket_Apples', 7.95, -19.5, .1, .915], ['Basket_Pears', 8.38, -19.52, -.2, .915],
    ['Basket_Onions', 8.81, -19.5, .15, .915], ['Jug', 6.98, -19.47, 2.4, .915, .8],
    ['Barrel', 6.42, -19.38, .4, 0, .76], ['CheeseBox', 6.42, -19.38, 1, .76],
    ['Crate_B', 9.62, -19.34, PI / 2, 0, .62], ['Basket_Apples', 9.62, -19.34, 1.7, .28],
    ['Cart', cart.x, cart.z, cart.yaw], ['Barrel', 23.9, -31.7, 1],
    // tavern front
    ['Table', -12.2, -35.3, 0], ['Stool', -13.25, -35.3, .5], ['Stool', -12.55, -35.95, 2], ['Stool', -11.05, -35.25, 1],
    ['Jug', -11.75, -35.35, .8, .775, .9],
    ['Barrel', -7.1, -35.95, .2], ['Barrel', -6.25, -36.15, 2], ['Crate', -7.6, -36.1, .1, 0, .7],
    // alleys between the north houses
    ['Barrel', -25.9, -36.75, 0], ['Barrel', -25.05, -37.05, 1.3], ['Crate', -24.15, -36.6, 1.45], ['Sack', -25.5, -36.15, .5],
    ['Logs', -15.6, -37.0, 0],
    ['Crate', 5.45, -37.1, 0], ['Crate_B', 5.3, -37.05, .25, .55, .9], ['Sack', 6.25, -36.7, 0], ['Sack', 5.95, -36.3, 2, 0, .85],
    ['Barrel', 24.25, -36.85, 0], ['Barrel', 25.0, -37.25, 2], ['Crate_B', 24.55, -36.05, 1.2], ['Broom', 23.33, -36.9, PI / 2, -.02, 1, 0, .16],
    ['Barrel', -34.6, -36.5, .5], ['Logs', -35.4, -37.8, PI / 2],
    // south side
    ['Crate', -25.6, -15.9, .3], ['Crate_B', -25.55, -15.85, 1.2, .55, .85], ['Barrel', -25.1, -16.75, 0],
    ['Barrel', 4.35, -15.4, 0], ['Sack', 5.15, -15.75, .7], ['Sack', 4.95, -15.25, 2.4, 0, .9],
    ['Logs', 14.9, -15.7, PI], ['Stump', 14.8, -13.6, 0, 0, .55], ['Axe', 14.8, -13.6, .4, .22, 1, 0, .5],
    ['Barrel', 17.95, -17.05, 1], ['Barrel', 24.05, -17.05, 0], ['Crate', 24.95, -16.6, .1, 0, .8],
    ['Crate_B', 26.5, -15.8, .4], ['Barrel', 26.6, -16.7, 2],
    ['Stump', -37.6, -10.6, 2, 0, .6], ['Axe', -37.6, -10.6, -.6, .25, 1, 0, .5], ['Logs', -37.9, -9, PI / 2],
    ['Signpost', 3.9, -22.25, .3],
    ['Laundry', -23.5, -8.6, .08], ['Laundry', 31, -7.2, -.1],
  );
  return list;
}

// colliders, as footprints
const box = (x, z, w, d) => ({ minX: x - w / 2, maxX: x + w / 2, minZ: z - d / 2, maxZ: z + d / 2 });
const ROUND = { Barrel: .42, Sack: .25, Crate: .38, Crate_B: .35, Anvil: .4, Well: 1.08, Stool: .24, Stump: .4, Signpost: .1 };

export async function create({ THREE, scene, loader, layout }) {
  const gltf = await loadGLB(loader, URL_GLB);
  const root = new THREE.Group();
  root.name = 'town-props';
  scene.add(root);
  const colliders = [];
  const node = (name) => {
    const n = gltf.scene.getObjectByName(name);
    if (!n) throw new Error('props.glb has no node ' + name);
    return n;
  };

  // ---- static clutter, merged per material ----
  const buckets = new Map(), dummy = new THREE.Object3D();
  function add(name, x, z, yaw = 0, y = 0, s = 1, tiltX = 0, tiltZ = 0) {
    dummy.position.set(x, layout.heightAt(x, z) + y, z);
    dummy.rotation.set(tiltX, yaw, tiltZ, 'YXZ');
    dummy.scale.setScalar(s);
    dummy.updateMatrix();
    node(name).updateWorldMatrix(true, true);
    node(name).traverse((o) => {
      if (!o.isMesh) return;
      const g = new THREE.BufferGeometry();
      for (const a of ['position', 'normal', 'uv']) g.setAttribute(a, o.geometry.attributes[a].clone());
      g.setIndex(o.geometry.index.clone());
      g.applyMatrix4(o.matrixWorld).applyMatrix4(dummy.matrix);
      if (!buckets.has(o.material)) buckets.set(o.material, []);
      buckets.get(o.material).push(g);
    });
    if (y < .1) {
      if (ROUND[name]) colliders.push({ x, z, r: ROUND[name] * s });
      else if (name === 'Logs') colliders.push(Math.abs(Math.sin(yaw)) > .7 ? box(x, z, .65, 1.6) : box(x, z, 1.6, .65));
    }
  }
  const list = placements(layout);
  list.forEach((p) => add(...p));
  for (const [material, geos] of buckets) {
    const mesh = new THREE.Mesh(mergeGeometries(geos), material);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.name = 'props-' + material.name;
    if (material.name === 'M_Awning' || material.name.startsWith('M_Linen')) material.side = THREE.DoubleSide;
    if (material.map) material.map.anisotropy = 4;
    root.add(mesh);
    geos.forEach((g) => g.dispose());
  }
  for (const b of layout.BENCHES) colliders.push(box(b.x, b.z, 1.75, .44));
  const { stall, cart } = layout.SPOTS;
  colliders.push(
    box(stall.x, stall.z, 2.4, .36),                   // stays clear of the walkers' legs at z -20 and -18.5
    box(cart.x + .45, cart.z, 3.0, 1.6),
    box(3.42, -35.25, 2.85, 1.0),                      // forge with trough and bellows
    box(-12.2, -35.3, 1.55, .6),
    { x: -13.25, z: -35.3, r: .24 },
  );
  for (const x of [-23.5, 31]) for (const dx of [-2.07, 2.07]) colliders.push({ x: x + dx, z: x < 0 ? -8.6 - dx * .08 : -7.2 + dx * .1, r: .1 });

  // ---- washing that flaps ----
  const time = { value: 0 };
  const flapping = new Map();
  function flap(material) {
    if (flapping.has(material)) return flapping.get(material);
    const m = material.clone();
    m.side = THREE.DoubleSide;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = time;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\n uniform float uTime;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          {
            float hang = -position.y;
            vec4 w = modelMatrix * vec4(position, 1.0);
            transformed.z += hang * (.13 * sin(uTime * 1.6 + w.x * 1.9) + .04 * sin(uTime * 4.1 + w.x * 7.0 + hang * 5.0));
          }`);
    };
    m.customProgramCacheKey = () => 'flap';
    flapping.set(material, m);
    return m;
  }
  for (const [lx, lz, yaw] of [[-23.5, -8.6, .08], [31, -7.2, -.1]]) {
    const line = new THREE.Group();
    line.position.set(lx, 0, lz);
    line.rotation.y = yaw;
    for (const [name, x] of [['Cloth_A', -1.2], ['Cloth_B', -.15], ['Cloth_C', .62], ['Cloth_B', 1.45]]) {
      const c = node(name).clone();
      c.traverse((o) => { if (o.isMesh) { o.material = flap(o.material); o.castShadow = true; } });
      c.position.set(x, 1.95 - .16 * (1 - (x / 2.06) ** 2), 0);
      line.add(c);
    }
    root.add(line);
  }

  // ---- the well bucket can be drawn up ----
  const { well } = layout.SPOTS;
  const bucket = node('Bucket').clone(), rope = node('WellRope').clone();
  bucket.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  rope.position.set(well.x, 1.52, well.z);
  root.add(bucket, rope);
  let draw = 0;                                        // seconds left of the current pull
  const hang = (drop) => {
    const y = 1.0 - drop * .72;
    bucket.position.set(well.x, y, well.z);
    rope.scale.y = 1.52 - y - .36;
  };
  hang(0);

  const coals = [...buckets.keys()].find((m) => m.name === 'M_Coal');
  return {
    colliders,
    interactables: [{
      x: well.x, z: well.z, radius: 2.0, label: 'Draw water',
      onUse() { if (draw <= 0) draw = 5; },
    }],
    update(dt, ctx) {
      time.value = ctx.elapsed;
      if (draw > 0) {
        draw = Math.max(0, draw - dt);
        const k = 1 - draw / 5;
        hang(Math.sin(Math.PI * k) ** 2);
        bucket.rotation.y = Math.sin(k * 9) * .5;
      }
      if (coals) {
        const t = ctx.elapsed;
        coals.emissiveIntensity = 2.6 + Math.sin(t * 7.3) * .35 + Math.sin(t * 17.1) * .25 + (ctx.time?.night ?? 0);
      }
    },
  };
}
