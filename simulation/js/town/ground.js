// Ground: cobbled streets and lane, worn earth and grass (splat-blended), kerb stones, and the wooded hills
// that hide the edge of the world. The meadow's blades are foliage.js; this is only the soil under them.
import * as T from 'three';
import {
  rng, smooth, makeFbm, dataTexture, pbrMaps, stoneMaterial, stoneBlock, merged, terrainHeight, CANAL_END,
} from './env_util.js';

const MASK = { x0: -64, z0: -64, w: 128, h: 96 };   // area the splat mask covers
const STREET_END = 45;                              // cobbles give way to a dirt road here

function makeMask(layout) {
  const { SOUTH_STREET: S, NORTH_STREET: N, LANE, HOUSES, HOUSE_TYPES, TREE, SPOTS, BENCHES } = layout;
  const edge = makeFbm(5, 48, 4), patch = makeFbm(6, 24, 4), damp = makeFbm(8, 20, 4);
  const box = (x, z, x0, x1, z0, z1) => {             // signed distance to a rectangle, negative inside
    const dx = Math.max(x0 - x, x - x1), dz = Math.max(z0 - z, z - z1);
    return Math.hypot(Math.max(dx, 0), Math.max(dz, 0)) + Math.min(Math.max(dx, dz), 0);
  };
  const disc = (x, z, c, r) => Math.hypot(x - c.x, z - c.z) - r;
  const inside = (d, soft) => 1 - smooth(d, -soft, soft);
  const yards = HOUSES.map((h) => {
    const t = HOUSE_TYPES[h.type];
    return [h.x - t.w / 2, h.x + t.w / 2, h.z - t.d / 2, h.z + t.d / 2];
  });

  const W = 1024, H = 768, data = new Uint8Array(W * H * 4);
  for (let j = 0, k = 0; j < H; j++) {
    const z = MASK.z0 + ((j + 0.5) / H) * MASK.h;
    for (let i = 0; i < W; i++, k += 4) {
      const x = MASK.x0 + ((i + 0.5) / W) * MASK.w;
      const wob = (edge(i / W, j / H) - 0.5) * 1.3;
      const street = Math.min(
        box(x, z, -STREET_END, STREET_END, S.minZ - 0.5, S.maxZ),
        box(x, z, -STREET_END, STREET_END, N.minZ, N.maxZ + 0.5),
      );
      const stone = Math.min(
        street,
        box(x, z, LANE.minX, LANE.maxX, LANE.minZ - 0.5, LANE.maxZ),
        disc(x, z, SPOTS.well, 2.6), disc(x, z, SPOTS.stall, 2.0),
        ...BENCHES.map((b) => disc(x, z, b, 1.3)),
      );
      let worn = inside(stone - 0.9 + wob * 1.4, 0.7);                              // trodden verge beside the stones
      for (const y of yards) worn = Math.max(worn, inside(box(x, z, ...y) - 1.3 + wob * 2, 0.8));
      worn = Math.max(worn,
        inside(disc(x, z, SPOTS.anvil, 3) + wob * 2, 1), inside(disc(x, z, SPOTS.tavernTable, 2.8) + wob * 2, 1),
        inside(disc(x, z, SPOTS.cart, 2.6) + wob * 2, 1), inside(disc(x, z, TREE, 1.5) + wob, 0.8),
        inside(box(x, z, STREET_END - 1, 64, S.minZ + 1, S.maxZ - 1.5) + wob, 1),
        inside(box(x, z, STREET_END - 1, 64, N.minZ + 1.5, N.maxZ - 1) + wob, 1),
        inside(box(x, z, -64, -STREET_END + 1, S.minZ + 1, S.maxZ - 1.5) + wob, 1),
        inside(box(x, z, -64, -STREET_END + 1, N.minZ + 1.5, N.maxZ - 1) + wob, 1),
        smooth(patch(i / W, j / H), 0.64, 0.8) * 0.6);
      data[k] = inside(stone + wob * 0.35, 0.28) * 255;
      data[k + 1] = worn * 255;
      data[k + 2] = smooth(damp(i / W, j / H), 0.56, 0.7) * 255;
      data[k + 3] = 255;
    }
  }
  const t = new T.DataTexture(data, W, H);
  t.magFilter = T.LinearFilter;
  t.minFilter = T.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

async function groundMaterial(renderer, layout) {
  const [cobble, grass, earth] = await Promise.all(['cobble', 'grass', 'earth'].map((n) => pbrMaps(renderer, n)));
  const nf = [makeFbm(21, 8, 5), makeFbm(22, 16, 4)];
  const noise = dataTexture(256, (u, v) => [nf[0](u, v), nf[1](u, v), 0]);
  const mat = new T.MeshStandardMaterial({
    map: grass.map, normalMap: grass.normalMap, roughnessMap: grass.arm, aoMap: grass.arm, roughness: 1, metalness: 0,
  });
  const uniforms = {
    uMask: { value: makeMask(layout) }, uNoise: { value: noise },
    uCobble: { value: cobble.map }, uCobbleN: { value: cobble.normalMap }, uCobbleA: { value: cobble.arm },
    uEarth: { value: earth.map }, uEarthN: { value: earth.normalMap }, uEarthA: { value: earth.arm },
  };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vW;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vW;
        uniform sampler2D uMask, uNoise, uCobble, uCobbleN, uCobbleA, uEarth, uEarthN, uEarthA;`)
      .replace('#include <map_fragment>', /* glsl */`
        vec2 wp = vW.xz;
        vec2 muv = (wp - vec2(${MASK.x0.toFixed(1)}, ${MASK.z0.toFixed(1)})) / vec2(${MASK.w.toFixed(1)}, ${MASK.h.toFixed(1)});
        float inMask = step(0.0, muv.x) * step(muv.x, 1.0) * step(0.0, muv.y) * step(muv.y, 1.0);
        vec3 mask = texture2D(uMask, muv).rgb * inMask;
        float n1 = texture2D(uNoise, wp * 0.031).r, n2 = texture2D(uNoise, wp * 0.137).g;

        vec2 cuv = wp / 1.9, euv = wp / 2.6, guv = wp / 2.8;
        vec3 cArm = texture2D(uCobbleA, cuv).rgb, eArm = texture2D(uEarthA, euv).rgb, gArm = texture2D(aoMap, guv).rgb;
        // stones keep their crowns while soil creeps up the joints
        float wc = smoothstep(0.38, 0.62, mask.r + (cArm.r - 0.82) * 1.1 * step(0.02, mask.r) * step(mask.r, 0.98));
        float we = smoothstep(0.3, 0.7, mask.g + (n2 - 0.5) * 0.9 * step(0.02, mask.g));

        vec3 gCol = texture2D(map, guv).rgb;
        gCol = mix(gCol, texture2D(map, guv * 0.23 + 0.37).rgb, 0.45);
        gCol *= mix(vec3(0.82, 0.96, 0.72), vec3(1.22, 1.05, 0.68), smoothstep(0.35, 0.72, n1));
        vec3 eCol = texture2D(uEarth, euv).rgb * vec3(0.82, 0.74, 0.64);
        vec3 cCol = texture2D(uCobble, cuv).rgb * mix(vec3(0.82, 0.8, 0.78), vec3(1.12, 1.06, 0.98), n1);
        cCol *= mix(1.0, 0.82 + 0.3 * n2, 0.8);
        vec3 col = mix(gCol, eCol, we);
        col = mix(col, cCol, wc);

        float wet = mask.b * wc;
        col *= 1.0 - 0.22 * wet;

        // the hills: deeper green, bare rock where steep
        float hill = smoothstep(0.5, 9.0, vW.y);
        float slope = 1.0 - abs(dot(normalize(cross(dFdx(vW), dFdy(vW))), vec3(0.0, 1.0, 0.0)));
        float woods = smoothstep(0.42, 0.62, texture2D(uNoise, wp * 0.0075 + 0.31).r);
        col = mix(col, col * mix(vec3(0.5, 0.64, 0.42), vec3(0.2, 0.3, 0.2), woods) * (0.6 + 0.8 * n2), hill);
        col = mix(col, texture2D(uEarth, wp / 9.0).rgb * vec3(0.85, 0.82, 0.78), smoothstep(0.16, 0.38, slope + (n2 - 0.5) * 0.3) * hill);
        diffuseColor.rgb *= col;
        vec3 arm = mix(mix(gArm, eArm, we), cArm, wc);
        arm.g = mix(arm.g, 0.3, wet);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * mix(max(arm.g, 0.96), arm.g, wc);')
      .replace('#include <normal_fragment_maps>', /* glsl */`
        vec3 mapN = texture2D(normalMap, guv).xyz;
        mapN = mix(mapN, texture2D(uEarthN, euv).xyz, we);
        mapN = mix(mapN, texture2D(uCobbleN, cuv).xyz, wc) * 2.0 - 1.0;
        mapN.xy *= mix(0.8, 1.35, wc);
        normal = normalize(tbn * mapN);`)
      .replace('#include <aomap_fragment>', /* glsl */`
        float ambientOcclusion = arm.r;
        reflectedLight.indirectDiffuse *= ambientOcclusion;
        reflectedLight.indirectSpecular *= ambientOcclusion * ambientOcclusion;`);
  };
  return mat;
}

function lines(...spans) {
  const out = [];
  for (const [a, b, step] of spans) {
    const n = Math.max(1, Math.round((b - a) / step));
    for (let i = 0; i < n; i++) out.push(a + ((b - a) * i) / n);
  }
  out.push(spans.at(-1)[1]);
  return out;
}

function terrainGeometry(layout) {
  const { CANAL } = layout;
  const xs = lines([-260, -130, 16], [-130, -CANAL_END, 6], [-CANAL_END, -49, 3], [-49, 49, 7], [49, CANAL_END, 3], [CANAL_END, 130, 6], [130, 260, 16]);
  const zs = lines([-300, -200, 16], [-200, -62, 5], [-62, -40, 2.5], [-40, CANAL.minZ, 5], [CANAL.minZ, CANAL.maxZ, 7], [CANAL.maxZ, -15, 4], [-15, 24, 6.5], [24, 80, 3], [80, 200, 12]);
  const pos = [], uv = [], index = [];
  for (const z of zs) for (const x of xs) { pos.push(x, terrainHeight(x, z), z); uv.push(x, z); }
  for (let j = 0; j < zs.length - 1; j++) {
    const inCanal = zs[j] >= CANAL.minZ - 1e-6 && zs[j + 1] <= CANAL.maxZ + 1e-6;
    for (let i = 0; i < xs.length - 1; i++) {
      if (inCanal && xs[i] >= -CANAL_END - 1e-6 && xs[i + 1] <= CANAL_END + 1e-6) continue;
      const a = j * xs.length + i, b = a + 1, c = a + xs.length, d = c + 1;
      index.push(a, c, b, b, c, d);
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

// edging stones along both sides of the streets and the lane
async function kerbs(renderer, layout) {
  const { SOUTH_STREET: S, NORTH_STREET: N, LANE } = layout;
  const r = rng(31), geos = [];
  const run = (ax, az, bx, bz, skip) => {
    const len = Math.hypot(bx - ax, bz - az), yaw = Math.atan2(-(bz - az), bx - ax);
    for (let d = 0; d < len;) {
      const w = 0.32 + r() * 0.3, t = (d + w / 2) / len, x = ax + (bx - ax) * t, z = az + (bz - az) * t;
      d += w + 0.015;
      if (skip?.(x, z) || r() < 0.03) continue;
      const g = stoneBlock(r, w, 0.14, 0.17 + r() * 0.05, { shade: 0.35 });
      g.rotateY(yaw + (r() - 0.5) * 0.08);
      g.translate(x, -0.035 + r() * 0.012, z + (r() - 0.5) * 0.02);
      geos.push(g);
    }
  };
  const gap = (x) => x > LANE.minX && x < LANE.maxX;
  run(-STREET_END, S.maxZ, STREET_END, S.maxZ, gap);
  run(-STREET_END, N.minZ, STREET_END, N.minZ);
  run(LANE.minX, LANE.maxZ, LANE.minX, S.maxZ);
  run(LANE.maxX, LANE.maxZ, LANE.maxX, S.maxZ);
  const mesh = new T.Mesh(merged(geos, 1.4), await stoneMaterial(renderer, 'stone', { color: 0xd8d0c4 }));
  mesh.name = 'Kerbs';
  mesh.receiveShadow = true;
  return mesh;
}

// painted leaf by leaf, clump over clump: a broadleaf crown and a fir, used only on the far hills
function treeTexture(conifer, seed) {
  const W = 256, H = 320, cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  const g = cv.getContext('2d'), r = rng(seed);
  const leaf = (x, y, light) => {
    g.fillStyle = `rgb(${14 + light * 66}, ${24 + light * 68}, ${16 + light * 26})`;
    g.beginPath();
    g.ellipse(x, y, 1.6 + r() * 2.6, 1 + r() * 1.8, r() * 3.14, 0, 6.283);
    g.fill();
  };
  const clumps = conifer ? 90 : 70;
  for (let c = 0; c < clumps; c++) {
    let cx, cy, rx, ry;
    const t = (c + r()) / clumps;               // painted from the top down, lower clumps in front
    if (conifer) {
      cy = 14 + t * (H - 40);
      cx = W / 2 + (r() - 0.5) * t * W * 0.62;
      rx = 6 + t * 30 * (0.6 + r() * 0.6); ry = 5 + t * 11;
    } else {
      const a = r() * 6.283, d = Math.sqrt(r());
      cx = W / 2 + Math.cos(a) * d * 92 * (0.8 + r() * 0.4);
      cy = H * 0.5 + Math.sin(a) * d * 122;
      rx = 16 + r() * 18; ry = 13 + r() * 13;
    }
    const sunny = Math.max(0, Math.min(1, 0.75 - (cx - W * 0.3) / W - (cy - H * 0.25) / H));
    for (let i = 0; i < 90; i++) {
      const a = r() * 6.283, d = Math.sqrt(r()) * (r() < 0.08 ? 1.45 : 1);
      const dy = Math.sin(a) * d;
      leaf(cx + Math.cos(a) * d * rx, cy + dy * ry + (conifer ? Math.abs(Math.cos(a)) * d * 5 : 0),
        Math.max(0, sunny * 0.75 - dy * 0.38 + r() * 0.2));
    }
  }
  const t = new T.CanvasTexture(cv);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

function forest() {
  const group = new T.Group();
  group.name = 'HillForest';
  const card = () => {                       // two crossed quads, both faces, lit from above
    const p = [], uv = [], n = [];
    const quad = (a, b) => {
      for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) {
        const s = (a ? u : 1 - u) - 0.5;
        p.push(b ? 0 : s, v, b ? s : 0); uv.push(a ? u : 1 - u, v); n.push(0, 1, 0);
      }
    };
    quad(true, false); quad(false, false); quad(true, true); quad(false, true);
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(p, 3));
    g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
    g.setAttribute('normal', new T.Float32BufferAttribute(n, 3));
    return g;
  };
  const r = rng(91), clump = makeFbm(92, 16, 4), m = new T.Matrix4(), q = new T.Quaternion(), c = new T.Color();
  const keepClear = (x, z) => Math.hypot(x - 34, z + 185) < 22
    || (z < -60 && z > -180 && Math.abs(x - 34 * ((-z - 40) / 145)) < 8);      // the view up to the castle
  [[false, 7, 2600], [true, 8, 1500]].forEach(([conifer, seed, count]) => {
    const spots = [];
    for (let tries = 0; spots.length < count && tries < 90000; tries++) {
      const x = (r() - 0.5) * 380, z = -30 + (r() - 0.5) * 390;
      const h = terrainHeight(x, z);
      const wood = clump(x / 300 + 0.5 + (conifer ? 0.13 : 0), z / 300 + 0.5);
      if (h < 1.2 || (wood < 0.5 && r() > 0.06) || keepClear(x, z)) continue;
      spots.push([x, h, z]);
    }
    const mesh = new T.InstancedMesh(card(), new T.MeshLambertMaterial({ map: treeTexture(conifer, seed), alphaTest: 0.45 }), spots.length);
    spots.forEach(([x, y, z], i) => {
      const s = 3.5 + r() * r() * 6, wide = (conifer ? 0.6 : 0.95) * (0.8 + r() * 0.4);
      m.compose(new T.Vector3(x, y - s * 0.16, z), q.setFromAxisAngle(new T.Vector3(0, 1, 0), r() * 3.14), new T.Vector3(s * wide, s * 1.2, s * wide));
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, c.setRGB(0.75 + r() * 0.75, 0.8 + r() * 0.4, 0.75 + r() * 0.35));
    });
    mesh.computeBoundingSphere();
    group.add(mesh);
  });
  return group;
}

export async function create({ scene, renderer, layout }) {
  const ground = new T.Mesh(terrainGeometry(layout), await groundMaterial(renderer, layout));
  ground.name = 'Ground';
  ground.receiveShadow = true;
  scene.add(ground, await kerbs(renderer, layout), forest());
  return {};
}
