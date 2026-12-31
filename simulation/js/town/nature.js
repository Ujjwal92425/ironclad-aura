// Trees (near mesh, mid mesh, far billboard), a forest ring past the edge of the world, bushes and large rocks.
// Models: assets/town/nature.glb, built by models/town/nature/scripts/build_nature.py (CC0 sources, see docs/credits).

const URL_GLB = new URL('../../assets/town/nature.glb', import.meta.url).href;
const cache = new Map();
/** One download per file, shared by nature, stones and props. */
export function loadGLB(loader, url = URL_GLB) {
  if (!cache.has(url)) cache.set(url, loader.loadAsync(url));
  return cache.get(url);
}

export function seeded(seed) {
  let s = seed >>> 0;
  return () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
}

const LOD_NEAR = 30, LOD_MID = 62;

// [x, z, scale]; willows lean their low side toward the water
const WILLOW = [
  [-33, -22.4, .82], [-24.5, -22.4, .9], [-8, -22.4, .78], [8.5, -22.4, .72], [24, -22.4, .9], [33.5, -22.4, .8],
  [-32, -30.6, .8], [-21.5, -30.6, .88], [-7, -30.6, .72], [9, -30.6, .76], [24, -30.6, .85], [35, -30.6, .8],
];
const OAK = [
  [-38, -33.5, .85], [38.5, -33.5, .8], [-37.5, -44, 1], [-25, -45, 1.05], [-6, -48, 1.1], [5.5, -42.5, .72],
  [18, -46, 1], [24.5, -43, .7], [39, -47, 1], [-15.5, -43, .75],
  [-37.5, -13.5, .75], [-15, -12.5, .8], [5.2, -11, .62], [14.8, -11.4, .65], [-20, -6, 1], [-33, -4.5, 1.15],
  [-24, 4, .9], [-37, 7, 1.05], [-19, 12.5, 1], [20.5, -5, .95], [35, -3, 1.2], [24, 6, 1.05], [31, 13, .95],
  [38.5, 5, .9], [-17.6, -1, .85], [17.8, 2.5, .9], [-30, 13.5, 1],
];
const PINE = [
  [-31, -48, 1], [-19, -49, .9], [-12, -47.5, 1.1], [1, -49, .85], [11, -48.5, 1.15], [29, -49, 1.05],
  [34, -45, .8], [15, -44, .75], [-35, -50, 1.2], [23, -50.5, .95],
  [-39, -6, .9], [-28, -7.5, .75], [-34, 12, 1.1], [27, -6.5, .8], [37, 13.5, 1.1], [39, -13, .85], [19, 13.5, .9],
];
export const TREES = { Willow: WILLOW, Oak: OAK, Pine: PINE };
const TRUNK = { Willow: .42, Oak: .45, Pine: .34 };

/** Is (x, z) free ground for a bush or rock: off streets, canal, lane, houses, work places and the old tree. */
export function openGround(layout, x, z, pad = .5) {
  const { SOUTH_STREET, NORTH_STREET, CANAL, LANE, HOUSES, HOUSE_TYPES, SPOTS, TREE, BRIDGE } = layout;
  if (z > NORTH_STREET.minZ - pad && z < SOUTH_STREET.maxZ + pad) {
    // the canal banks' very edge takes rocks and reeds, away from the bridge
    if (!(Math.abs(x - BRIDGE.x) > 4 && ((z > CANAL.maxZ && z < CANAL.maxZ + .9) || (z < CANAL.minZ && z > CANAL.minZ - .9)))) return false;
  }
  if (Math.abs(x) < LANE.maxX + pad && z > LANE.minZ - 1 && z < LANE.maxZ) return false;
  if (Math.hypot(x - TREE.x, z - TREE.z) < 4 + pad) return false;
  for (const s of Object.values(SPOTS)) if (Math.hypot(x - s.x, z - s.z) < 2.2 + pad) return false;
  for (const h of HOUSES) {
    const t = HOUSE_TYPES[h.type];
    if (Math.abs(x - h.x) < t.w / 2 + pad && Math.abs(z - h.z) < t.d / 2 + pad) return false;
  }
  return true;
}

export async function create({ THREE, scene, loader, layout }) {
  const gltf = await loadGLB(loader);
  const rnd = seeded(91);
  const root = new THREE.Group();
  root.name = 'town-nature';
  scene.add(root);
  const time = { value: 0 }, night = { value: 0 };
  const colliders = [];

  // ---- materials: cut-out leaves that sway and shade as one crown ----
  const patched = new Map();
  function prepare(src) {
    if (patched.has(src)) return patched.get(src);
    const m = src;
    const leaf = /Leaf/.test(m.name), far = /Far/.test(m.name);
    if (leaf || far) {
      Object.assign(m, { transparent: false, depthWrite: true, alphaTest: far ? .45 : .35, side: THREE.DoubleSide,
        roughness: .9, metalness: 0 });
      if (m.map) m.map.anisotropy = 4;
      if (far && m.map) m.map.wrapS = m.map.wrapT = THREE.ClampToEdgeWrapping;   // no bleed from the opposite edge
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uTime = time;
        sh.uniforms.uNight = night;
        if (leaf) {
          sh.vertexShader = sh.vertexShader
            .replace('#include <common>', '#include <common>\n uniform float uTime;')
            .replace('#include <begin_vertex>', `#include <begin_vertex>
              {
                float ph = instanceMatrix[3].x * 1.7 + instanceMatrix[3].z;
                float k = smoothstep(.3, 2.5, position.y);
                transformed.x += k * (sin(uTime * 1.3 + ph + position.y) * .045 + sin(uTime * 3.7 + position.x * 4. + position.z * 3.) * .014);
                transformed.z += k * cos(uTime * 1.1 + ph + position.x) * .035;
                transformed.y += k * sin(uTime * 2.9 + position.z * 5.) * .012;
              }`);
        }
        sh.fragmentShader = sh.fragmentShader
          .replace('#include <common>', '#include <common>\n uniform float uNight;')
          // leaves right in front of the lens dissolve, so a low branch never blinds the camera
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
            if (fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .0058)))) > smoothstep(.8, 2.6, length(vViewPosition))) discard;`)
          // both faces of a card keep the crown-shaped normal
          .replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= 1. - .45 * uNight;')
          .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;')
          // a little light through the leaves by day, none at night
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb * .14 * (1. - uNight);');
      };
      m.customProgramCacheKey = () => 'leaf' + (leaf ? 1 : 0);
    }
    patched.set(src, m);
    return m;
  }

  /** The primitives of a template node, in its own local space. */
  function parts(name) {
    const node = gltf.scene.getObjectByName(name);
    if (!node) throw new Error('nature.glb has no node ' + name);
    const out = [];
    node.traverse((o) => { if (o.isMesh) out.push(o); });
    return out.map((o) => ({ geometry: o.geometry, material: prepare(o.material) }));
  }

  function instanced(name, count, { cast = true, receive = true } = {}) {
    return parts(name).map(({ geometry, material }) => {
      const im = new THREE.InstancedMesh(geometry, material, count);
      im.castShadow = cast;
      im.receiveShadow = receive;
      im.count = 0;
      root.add(im);
      return im;
    });
  }

  const dummy = new THREE.Object3D(), tint = new THREE.Color();
  function matrixAt(x, y, z, yaw, sx, sy = sx, sz = sx) {
    dummy.position.set(x, y, z);
    dummy.rotation.set(0, yaw, 0);
    dummy.scale.set(sx, sy, sz);
    dummy.updateMatrix();
    return dummy.matrix.clone();
  }
  function fill(meshes, list) {
    for (const im of meshes) {
      list.forEach((it, i) => {
        im.setMatrixAt(i, it.matrix);
        im.setColorAt(i, it.color);
      });
      im.count = list.length;
      im.visible = list.length > 0;
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      if (list.length) im.computeBoundingSphere();
    }
  }
  const shade = () => tint.setHSL(.13 + rnd() * .12, .35, .82 + rnd() * .16).clone().lerp(new THREE.Color(1, 1, 1), .5);

  // ---- town trees with distance LOD ----
  const trees = [];
  for (const [type, list] of Object.entries(TREES)) {
    const items = list.map(([x, z, s]) => {
      const yaw = type === 'Willow' ? (z > layout.CANAL.maxZ ? Math.PI : 0) + (rnd() - .5) * .5 : rnd() * Math.PI * 2;
      colliders.push({ x, z, r: TRUNK[type] * s, tall: true });   // tall: the camera avoids it too
      return { x, z, matrix: matrixAt(x, -.02, z, yaw, s, s * (.92 + rnd() * .16), s), color: shade() };
    });
    trees.push({
      items,
      near: instanced(`Tree_${type}`, items.length),
      mid: instanced(`Tree_${type}_LOD1`, items.length),
      far: instanced(`Tree_${type}_Far`, items.length, { cast: false, receive: false }),
    });
  }

  // ---- forest ring past the walkable bounds: billboards only ----
  const B = layout.BOUNDS;
  const ring = { Oak: [], Pine: [], Willow: [] };
  for (let gx = B.minX - 22; gx <= B.maxX + 22; gx += 4.6) {
    for (let gz = B.minZ - 20; gz <= B.maxZ + 22; gz += 4.6) {
      const x = gx + (rnd() - .5) * 3.6, z = gz + (rnd() - .5) * 3.6;
      if (x > B.minX - 2 && x < B.maxX + 2 && z > B.minZ - 2.5 && z < B.maxZ + 2) continue;
      if (z > layout.CANAL.minZ - 2 && z < layout.CANAL.maxZ + 2) continue;    // the canal runs on out of town
      if (rnd() < .28 || (z < B.minZ && Math.abs(x) < 16 && rnd() < .6)) continue; // keep a view of the castle
      const type = rnd() < .55 ? 'Pine' : 'Oak', s = .8 + rnd() * .55;
      ring[type].push({ matrix: matrixAt(x, -.15, z, rnd() * Math.PI, s), color: shade().multiplyScalar(.8) });
    }
  }
  for (const [type, list] of Object.entries(ring)) {
    if (list.length) fill(instanced(`Tree_${type}_Far`, list.length, { cast: false, receive: false }), list);
  }

  // ---- bushes ----
  const bushes = { Bush_Green: [], Bush_Flower: [] };
  function bush(x, z, s, flower = rnd() < .3) {
    if (!openGround(layout, x, z, .35)) return;
    bushes[flower ? 'Bush_Flower' : 'Bush_Green'].push({
      matrix: matrixAt(x, -.08 * s, z, rnd() * 6.28, s, s * (.75 + rnd() * .5), s), color: shade(),
    });
  }
  for (const h of layout.HOUSES) {                       // along side and back walls
    const t = layout.HOUSE_TYPES[h.type];
    const back = h.yaw === 0 ? -1 : 1;
    for (let i = 0; i < 9; i++) {
      const side = rnd() < .5 ? -1 : 1;
      if (i < 5) bush(h.x + side * (t.w / 2 + .75 + rnd() * .5), h.z + back * (rnd() * t.d * .5), .55 + rnd() * .45);
      else bush(h.x + (rnd() - .5) * t.w, h.z + back * (t.d / 2 + .8 + rnd()), .6 + rnd() * .6);
    }
  }
  for (const [type, list] of Object.entries(TREES)) {
    if (type === 'Willow') continue;
    for (const [x, z] of list) for (let i = 0; i < 3; i++) bush(x + (rnd() - .5) * 4.5, z + (rnd() - .5) * 4.5, .5 + rnd() * .6);
  }
  for (let z = -8; z < 15; z += 1.3) {                   // ragged hedge line beside the meadow
    for (const side of [-1, 1]) if (rnd() < .65) bush(side * (16.3 + rnd() * 1.6), z + rnd(), .5 + rnd() * .65);
  }
  for (let i = 0; i < 130; i++) {                        // beyond the edge, to close the gaps under the far trees
    const x = B.minX - 10 + rnd() * (B.maxX - B.minX + 20), z = B.minZ - 8 + rnd() * (B.maxZ - B.minZ + 18);
    if (x > B.minX - .5 && x < B.maxX + .5 && z > B.minZ - .5 && z < B.maxZ + .5) continue;
    bush(x, z, 1 + rnd() * 1.1, false);
  }
  for (const [name, list] of Object.entries(bushes)) fill(instanced(name, list.length, { cast: true }), list);

  // ---- large rocks ----
  const rockNames = ['Rock_0', 'Rock_1', 'Rock_2', 'Rock_3', 'Boulder'];
  const rocks = Object.fromEntries(rockNames.map((n) => [n, []]));
  function rock(x, z, r, name = rockNames[(rnd() * 5) | 0]) {
    if (!openGround(layout, x, z, Math.min(r, .3))) return;
    rocks[name].push({ matrix: matrixAt(x, -r * .12, z, rnd() * 6.28, r, r * (.7 + rnd() * .5), r), color: tint.setScalar(.8 + rnd() * .2).clone() });
    const inBounds = x > B.minX && x < B.maxX && z > B.minZ && z < B.maxZ;
    if (r > .34 && inBounds) colliders.push({ x, z, r: r * .85 });
  }
  for (const [x, z, r, n] of [
    [-17.2, 3.5, .9, 'Boulder'], [17.3, -6, .75, 'Boulder'], [-16.8, 14, 1.1, 'Boulder'], [16.8, 11.5, .8],
    [-21, -7.8, .55], [22.5, -7.6, .6], [-38.8, -3, 1.2, 'Boulder'], [39, 8, 1.3, 'Boulder'], [-13.5, -10.4, .45],
    [-27, -46, 1.1, 'Boulder'], [8, -46.5, .9], [32, -47.5, 1.2, 'Boulder'], [-38.5, -49, 1.4, 'Boulder'],
  ]) {
    rock(x, z, r, n);
    for (let i = 0; i < 3; i++) rock(x + (rnd() - .5) * 2.4, z + (rnd() - .5) * 2.4, .14 + rnd() * .18);
  }
  for (let i = 0; i < 60; i++) {                          // water's edge, both banks
    const south = i % 2;
    const x = B.minX + 1 + rnd() * (B.maxX - B.minX - 2);
    if (layout.BENCHES.some((b) => Math.abs(x - b.x) < 1.6)) continue;
    rock(x, south ? layout.CANAL.maxZ + .2 + rnd() * .2 : layout.CANAL.minZ - .2 - rnd() * .2, .1 + rnd() * .17);
  }
  for (let i = 0; i < 70; i++) {
    const x = B.minX + rnd() * (B.maxX - B.minX), z = B.minZ + rnd() * (B.maxZ - B.minZ);
    if (Math.abs(x) > 15.5 || z < -37) rock(x, z, .12 + rnd() * .25);
  }
  for (const [name, list] of Object.entries(rocks)) if (list.length) fill(instanced(name, list.length), list);

  // ---- LOD ----
  const last = new THREE.Vector3(1e9, 0, 0);
  function relod(cam) {
    if (last.distanceToSquared(cam) < 2.25) return;
    last.copy(cam);
    for (const t of trees) {
      const sets = [[], [], []];
      for (const it of t.items) {
        const d = Math.hypot(it.x - cam.x, it.z - cam.z);
        sets[d < LOD_NEAR ? 0 : d < LOD_MID ? 1 : 2].push(it);
      }
      fill(t.near, sets[0]);
      fill(t.mid, sets[1]);
      fill(t.far, sets[2]);
    }
  }
  relod(new THREE.Vector3(0, 2, 5));

  return {
    colliders,
    update(dt, ctx) {
      time.value = ctx.elapsed;
      night.value = ctx.time?.night ?? 0;
      relod(ctx.camera.position);
    },
  };
}
