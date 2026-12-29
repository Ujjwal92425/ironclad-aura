// Instanced grass + wildflowers with gusting wind and a spring-loaded "push field" around the player.
// Foliage receives shadows but deliberately casts none (ponytail: add a depth material that reuses
// BEND_GLSL if plant-on-plant shadows are ever wanted).
import * as THREE from 'three';

const FIELD_N = 128;       // push field cells per side
const FIELD_SIZE = 34;     // metres covered, centred on the origin (walkable area is inside it)

function rng(seed) {
  let s = seed >>> 0;
  return () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
}
// cheap smooth value noise for colour / species patches
function vnoise(x, z) {
  const h = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
  const i = Math.floor(x), j = Math.floor(z);
  let fx = x - i, fz = z - j;
  fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz);
  return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fz) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fz;
}

/* ---------- push field: what bends the plants ---------- */
export function createPushField() {
  const n = FIELD_N * FIELD_N;
  const data = new Float32Array(n * 2), vel = new Float32Array(n * 2), hold = new Float32Array(n);
  const texture = new THREE.DataTexture(data, FIELD_N, FIELD_N, THREE.RGFormat, THREE.FloatType);
  texture.magFilter = texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  const cell = FIELD_SIZE / FIELD_N;
  let px = null, pz = 0;

  function update(dt, pos, speed) {
    dt = Math.min(dt, 1 / 30);
    let mx = 0, mz = 0;
    if (px !== null) {
      mx = pos.x - px; mz = pos.z - pz;
      const l = Math.hypot(mx, mz);
      if (l > 1e-5) { mx /= l; mz /= l; }
    }
    px = pos.x; pz = pos.z;
    const radius = 0.72 + 0.05 * Math.min(speed, 4);
    const press = 1 - Math.exp(-dt * 16);
    for (let j = 0, k = 0; j < FIELD_N; j++) {
      const cz = (j + 0.5) * cell - FIELD_SIZE / 2;
      for (let i = 0; i < FIELD_N; i++, k++) {
        const a = k * 2, b = a + 1;
        const rx = (i + 0.5) * cell - FIELD_SIZE / 2 - pos.x, rz = cz - pos.z;
        const d2 = rx * rx + rz * rz;
        if (d2 < radius * radius) {
          const d = Math.sqrt(d2) || 1e-3;
          let tx = rx / d + mx * 0.7, tz = rz / d + mz * 0.7;
          const s = Math.min(1, (1 - d / radius) * 2.2) / (Math.hypot(tx, tz) || 1);
          tx *= s; tz *= s;
          if (tx * tx + tz * tz >= (data[a] * data[a] + data[b] * data[b]) * 0.8) {
            data[a] += (tx - data[a]) * press; data[b] += (tz - data[b]) * press;
            vel[a] = vel[b] = 0;
            hold[k] = 2.4;               // trail lingers before springing back
          }
        } else if (hold[k] > 0) {
          hold[k] -= dt;
        } else if (data[a] || data[b] || vel[a] || vel[b]) {
          vel[a] += (-9 * data[a] - 2.4 * vel[a]) * dt; vel[b] += (-9 * data[b] - 2.4 * vel[b]) * dt;
          data[a] += vel[a] * dt; data[b] += vel[b] * dt;
          if (Math.abs(data[a]) + Math.abs(data[b]) + Math.abs(vel[a]) + Math.abs(vel[b]) < 0.004) {
            data[a] = data[b] = vel[a] = vel[b] = 0;
          }
        }
      }
    }
    texture.needsUpdate = true;
  }
  return { texture, update, data };
}

/* ---------- material ---------- */
const BEND_GLSL = /* glsl */`
  #include <begin_vertex>
  {
    mat3 m = mat3(instanceMatrix);
    vec3 base = instanceMatrix[3].xyz;
    vec3 wp = base + m * transformed;
    float h = max(wp.y - base.y, 0.0);
    vec2 wdir = vec2(0.83, 0.55);
    float g = sin(dot(base.xz, wdir) * 0.32 - uTime * 1.5) + 0.6 * sin(dot(base.xz, vec2(-0.5, 0.86)) * 0.75 - uTime * 2.3);
    float gust = smoothstep(0.1, 1.4, g);
    float flutter = sin(uTime * 4.7 + base.x * 7.0 + base.z * 11.0) * 0.06 + sin(uTime * 2.1 + base.x * 3.0) * 0.05;
    float w = aBend * aBend;
    vec3 off = vec3(0.0);
    vPress = 0.0;
    off.xz = wdir * (0.10 + 0.38 * gust + flutter) * h * w;
    off.y = -gust * gust * 0.07 * h * w;
    vec2 uvp = base.xz / ${FIELD_SIZE.toFixed(1)} + 0.5;
    if (uvp.x > 0.0 && uvp.x < 1.0 && uvp.y > 0.0 && uvp.y < 1.0) {
      vec2 push = texture2D(uPush, uvp).rg;
      float pl = length(push);
      if (pl > 1.0) { push /= pl; pl = 1.0; }
      off.xz += push * h * aBend * 1.15;
      off.y -= pl * h * aBend * 0.8;
      vPress = pl;
    }
    // world offset -> instance space
    transformed += vec3(dot(m[0], off) / dot(m[0], m[0]), dot(m[1], off) / dot(m[1], m[1]), dot(m[2], off) / dot(m[2], m[2]));
    vTip = aBend;
    vGust = gust;
    vWorldP = wp + off;
  }
`;

function foliageMaterial(uniforms, petals) {
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        uniform float uTime; uniform sampler2D uPush;
        attribute float aBend; ${petals ? 'attribute float aPetal;' : ''}
        varying float vTip; varying float vGust; varying float vPress; varying vec3 vWorldP;`)
      .replace('#include <begin_vertex>', BEND_GLSL);
    if (petals) {
      sh.vertexShader = sh.vertexShader.replace('#include <color_vertex>',
        'vColor = color * mix(vec3(1.0), instanceColor, aPetal);');
    }
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform vec3 uSunDir; uniform vec3 uSunColor;
        varying float vTip; varying float vGust; varying float vPress; varying vec3 vWorldP;`)
      // flattened grass catches more light, which is what makes a trail read
      .replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= 1.0 + 0.45 * clamp(vPress, 0.0, 1.0);')
      // keep the authored (mostly upward) normal on both faces, otherwise back faces go black
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal);')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float tip = clamp(vTip, 0.0, 1.0);
        float back = pow(max(dot(normalize(vWorldP - cameraPosition), uSunDir), 0.0), 3.0);
        totalEmissiveRadiance += clamp(diffuseColor.rgb, 0.0, 1.5) * uSunColor * tip * (${petals ? '0.16' : '0.04'} + back * 0.75 + vGust * ${petals ? '0.03' : '0.09'});`)
      // MSAA extrapolates varyings on sliver triangles; without this a stray pixel blooms into a white square
      .replace('#include <dithering_fragment>', '#include <dithering_fragment>\n gl_FragColor.rgb = clamp(gl_FragColor.rgb, 0.0, 2.2);');
  };
  mat.customProgramCacheKey = () => 'foliage' + petals;
  return mat;
}

/* ---------- geometry ---------- */
function builder() {
  const pos = [], nor = [], col = [], bend = [], petal = [], idx = [];
  return {
    v(x, y, z, c, b, p = 0, n = [0, 1, 0]) {
      pos.push(x, y, z); nor.push(...n); col.push(c.r, c.g, c.b); bend.push(b); petal.push(p);
      return pos.length / 3 - 1;
    },
    tri(a, b, c) { idx.push(a, b, c); },
    build() {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      g.setAttribute('aBend', new THREE.Float32BufferAttribute(bend, 1));
      g.setAttribute('aPetal', new THREE.Float32BufferAttribute(petal, 1));
      g.setIndex(idx);
      return g;
    },
  };
}
const C = (hex) => new THREE.Color(hex);

// curved, tapering blade; y in 0..h
function blade(g, x, z, yaw, h, lean, width, cBase, cTip, SEG = 3) {
  const dx = Math.cos(yaw), dz = Math.sin(yaw);
  const n = [dx * 0.45, 0.89, dz * 0.45];
  let prev = null;
  for (let s = 0; s <= SEG; s++) {
    const t = s / SEG;
    const cx = x + dx * lean * t * t, cz = z + dz * lean * t * t, y = h * (t - 0.18 * t * t * (lean / (h + 0.01)));
    const c = cBase.clone().lerp(cTip, Math.pow(t, 0.8));
    if (s < SEG) {
      const w = width * (1 - t * 0.7);
      const l = g.v(cx - dz * w, y, cz + dx * w, c, t, 0, n), r = g.v(cx + dz * w, y, cz - dx * w, c, t, 0, n);
      if (prev) { g.tri(prev[0], prev[1], r); g.tri(prev[0], r, l); }
      prev = [l, r];
    } else {
      const tip = g.v(cx, y, cz, c, 1, 0, n);
      g.tri(prev[0], prev[1], tip);
    }
  }
}

// unit-height tuft; instances scale y to the plant height
function grassTuft(seed, blades, radius, seedHeads, seg = 3) {
  const r = rng(seed), g = builder();
  const base = C(0x343a16), tip = C(0xd2b25c);
  for (let i = 0; i < blades; i++) {
    const a = r() * 6.283, d = Math.sqrt(r()) * radius;
    blade(g, Math.cos(a) * d, Math.sin(a) * d, a + (r() - 0.5) * 2, 0.55 + 0.45 * r(), 0.05 + 0.2 * r(),
      0.0095 + 0.006 * r(), base, tip.clone().offsetHSL((r() - 0.5) * 0.05, 0, (r() - 0.5) * 0.12), seg);
  }
  for (let i = 0; i < seedHeads; i++) {
    const a = r() * 6.283, d = r() * radius, h = 1.05 + 0.25 * r(), lean = 0.08 + 0.14 * r();
    const x = Math.cos(a) * d, z = Math.sin(a) * d, dx = Math.cos(a), dz = Math.sin(a);
    blade(g, x, z, a, h, lean, 0.004, base, C(0xb88c4a), seg);
    const hx = x + dx * lean, hz = z + dz * lean, hy = h - 0.18 * lean * h / (h + 0.01), c = C(0xc9a066);
    const p = [g.v(hx, hy - 0.04, hz, c, 1), g.v(hx - dz * 0.014, hy + 0.04, hz + dx * 0.014, c, 1),
      g.v(hx + dx * 0.02, hy + 0.13, hz + dz * 0.02, c, 1), g.v(hx + dz * 0.014, hy + 0.04, hz - dx * 0.014, c, 1)];
    g.tri(p[0], p[1], p[2]); g.tri(p[0], p[2], p[3]);
  }
  return g.build();
}

const STEM = C(0x4f5a1c), STEM_TIP = C(0x76792c);

// stem from the ground to (x, h, z), bend weight relative to nominal height H
function stem(g, x0, z0, x, h, z, H) {
  let prev = null;
  for (let s = 0; s <= 2; s++) {
    const t = s / 2, cx = x0 + (x - x0) * t * t, cz = z0 + (z - z0) * t * t, y = h * t, c = STEM.clone().lerp(STEM_TIP, t);
    const l = g.v(cx - 0.0035, y, cz, c, y / H), r = g.v(cx + 0.0035, y, cz, c, y / H);
    if (prev) { g.tri(prev[0], prev[1], r); g.tri(prev[0], r, l); }
    prev = [l, r];
  }
}

// ring of cupped petals around (x,y,z); tilt leans the whole head
function head(g, r, x, y, z, H, { petals, len, wid, cup, center, centerR, tilt }) {
  const ta = r() * 6.283, tx = Math.cos(ta) * tilt, tz = Math.sin(ta) * tilt;
  const lift = (px, pz) => y - (px * tx + pz * tz);
  const spin = r() * 6.283, b = y / H;
  const inner = C(0xbfb3ae), outer = C(0xffffff);
  for (let i = 0; i < petals; i++) {
    const a = spin + (i / petals) * 6.283, ca = Math.cos(a), sa = Math.sin(a);
    const pt = (rad, side, up, col) => {
      const px = ca * rad - sa * side, pz = sa * rad + ca * side;
      return g.v(x + px, lift(px, pz) + up, z + pz, col, b, 1, [tx + ca * 0.25, 0.93, tz + sa * 0.25]);
    };
    const p0 = pt(0.004, 0, 0, inner), p1 = pt(len * 0.62, -wid, cup * 0.6, outer), p2 = pt(len, -wid * 0.45, cup, outer),
      p3 = pt(len, wid * 0.45, cup, outer), p4 = pt(len * 0.62, wid, cup * 0.6, outer);
    g.tri(p0, p1, p4); g.tri(p1, p2, p4); g.tri(p2, p3, p4);
  }
  if (!centerR) return;
  const cc = C(center), mid = g.v(x, y + centerR * 0.9, z, cc, b);
  const ring = [];
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * 6.283, px = Math.cos(a) * centerR, pz = Math.sin(a) * centerR;
    ring.push(g.v(x + px, lift(px, pz) + 0.004, z + pz, cc, b));
  }
  for (let i = 0; i < 6; i++) g.tri(mid, ring[i], ring[(i + 1) % 6]);
}

// a little clump: several stems/heads plus a few leaves
function flowerClump(seed, kind) {
  const r = rng(seed), g = builder(), H = 0.4;
  const stems = kind === 'spike' ? 3 : kind === 'daisy' ? 5 : 4;
  for (let i = 0; i < stems; i++) {
    const a = r() * 6.283, d = 0.02 + r() * 0.11;
    const x = Math.cos(a) * d, z = Math.sin(a) * d, h = H * (0.62 + 0.45 * r());
    stem(g, x * 0.2, z * 0.2, x, h, z, H);
    if (kind === 'cosmos') {
      head(g, r, x, h, z, H, { petals: 6, len: 0.047 + r() * 0.012, wid: 0.025, cup: 0.016, center: 0xe0a21c, centerR: 0.011, tilt: 0.45 });
    } else if (kind === 'daisy') {
      head(g, r, x, h, z, H, { petals: 10, len: 0.031 + r() * 0.008, wid: 0.0085, cup: 0.004, center: 0xf2b01e, centerR: 0.01, tilt: 0.35 });
    } else {
      for (let k = 0; k < 9; k++) {
        const t = k / 9, fa = k * 2.4, fr = 0.02 * (1 - t);
        head(g, r, x + Math.cos(fa) * fr, h - 0.11 + t * 0.13, z + Math.sin(fa) * fr, H,
          { petals: 3, len: 0.021 * (1 - t * 0.5), wid: 0.01, cup: 0.007, center: 0, centerR: 0, tilt: 0.5 });
      }
    }
  }
  for (let i = 0; i < 6; i++) {
    const a = r() * 6.283;
    blade(g, Math.cos(a) * 0.02, Math.sin(a) * 0.02, a, H * (0.3 + 0.35 * r()), 0.09, 0.012, STEM, C(0x8a8a34));
  }
  return g.build();
}

/* ---------- placement ---------- */
// jittered grid over an annulus; returns [x, z, random()...]
function scatter(r, inner, outer, spacing, accept) {
  const out = [];
  for (let x = -outer; x < outer; x += spacing) {
    for (let z = -outer; z < outer; z += spacing) {
      const px = x + r() * spacing, pz = z + r() * spacing, d = Math.hypot(px, pz);
      if (d >= inner && d < outer && accept(px, pz, d)) out.push([px, pz]);
    }
  }
  return out;
}

// split into square chunks so the frustum can cull them
function addChunked(scene, geo, mat, items, chunk, place) {
  const groups = new Map();
  for (const it of items) {
    const key = Math.floor(it[0] / chunk) + ',' + Math.floor(it[1] / chunk);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(it);
  }
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), s = new THREE.Vector3(),
    up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
  for (const list of groups.values()) {
    const mesh = new THREE.InstancedMesh(geo, mat, list.length);
    list.forEach(([x, z], i) => {
      const yaw = place(x, z, p, s, col);
      mesh.setMatrixAt(i, m.compose(p, q.setFromAxisAngle(up, yaw), s));
      mesh.setColorAt(i, col);
    });
    mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    mesh.boundingSphere.radius += 0.6;
    scene.add(mesh);
  }
}

// clearing(x, z): 1 = open meadow, lower = shorter grass and no flowers, 0 = bare (tree trunk)
export function createFoliage({ scene, terrainHeight, clearing, sunDir, sunColor }) {
  const field = createPushField();
  const uniforms = {
    uTime: { value: 0 }, uPush: { value: field.texture },
    uSunDir: { value: sunDir }, uSunColor: { value: sunColor },
  };
  const grassMat = foliageMaterial(uniforms, false), flowerMat = foliageMaterial(uniforms, true);
  const r = rng(1234);
  const smooth = THREE.MathUtils.smoothstep;

  // grass tints: golden straw, warm olive, russet
  const tints = [new THREE.Color(1.08, 1.04, 0.92), new THREE.Color(0.66, 0.92, 0.7), new THREE.Color(1.1, 0.8, 0.66)];
  const tintAt = (x, z, out) => {
    const a = vnoise(x * 0.23, z * 0.23), b = vnoise(x * 0.31 + 40, z * 0.31 + 7);
    out.copy(tints[0]).lerp(tints[1], smooth(a, 0.42, 0.68)).lerp(tints[2], smooth(b, 0.56, 0.78));
    return out.multiplyScalar(0.85 + r() * 0.3);
  };
  // 1 behind and beside the player, 0 in front, where tall grass would hide the painted valley
  const sides = (x, z) => smooth(Math.abs(Math.atan2(x, -z) + 0.25), 0.8, 1.7);
  // ankle-to-shin where he walks so his legs stay visible; tall only in a ring beyond the bounds
  const ring = (x, z) => smooth(Math.max(Math.abs(x), Math.abs(z)), 13.3, 17);
  const grassPlacer = ([lowMin, lowMax], [tallMin, tallMax], widen) => (x, z, p, s, col) => {
    const t = ring(x, z), mix = vnoise(x * 0.6 + 3, z * 0.6) * 0.75 + r() * 0.25, L = THREE.MathUtils.lerp;
    const far = smooth(Math.hypot(x, z), 16, 24) * L(-0.4, 0.6, sides(x, z));   // shorter under the castle view
    const h = L(L(lowMin, lowMax, mix), L(tallMin, tallMax, mix) * (1 + far), t);
    p.set(x, terrainHeight(x, z) - 0.02, z);
    s.set(L(widen[0], widen[1], t), h * clearing(x, z), L(widen[0], widen[1], t));
    tintAt(x, z, col);
    return r() * 6.283;
  };

  addChunked(scene, grassTuft(1, 9, 0.2, 0), grassMat,
    scatter(r, 0, 19, 0.25, (x, z) => clearing(x, z) > 0), 13, grassPlacer([0.12, 0.24], [0.34, 0.7], [1, 1.3]));
  addChunked(scene, grassTuft(2, 9, 0.3, 0, 2), grassMat,
    scatter(r, 19, 33.7, 0.5, () => true), 17, grassPlacer([0.12, 0.24], [0.34, 0.7], [1.55, 1.55]));
  // seed-headed stalks in drifts
  addChunked(scene, grassTuft(3, 3, 0.16, 4), grassMat,
    scatter(r, 0, 19, 0.75, (x, z) => clearing(x, z) === 1 && vnoise(x * 0.35 + 11, z * 0.35) > 0.48), 19,
    grassPlacer([0.14, 0.2], [0.4, 0.65], [1, 1.2]));
  addChunked(scene, grassTuft(4, 4, 0.3, 5, 2), grassMat,
    scatter(r, 19, 33.7, 0.95, (x, z) => sides(x, z) > r()), 34, grassPlacer([0.14, 0.2], [0.45, 0.85], [1.5, 1.5]));

  const palette = {
    cosmos: [0xe8336a, 0xd62a2a, 0xf2792a, 0xf789ae, 0xc02f86],
    daisy: [0xf3e7d2, 0xf6c2c0, 0xffcf4d, 0xf3e7d2],
    spike: [0x4f68d6, 0x7a50c4, 0x5b8ae0],
  };
  const species = [
    { kind: 'cosmos', seed: 11, spacing: 0.62, thresh: 0.45, ofs: 0 },
    { kind: 'daisy', seed: 12, spacing: 0.72, thresh: 0.52, ofs: 19 },
    { kind: 'spike', seed: 13, spacing: 0.85, thresh: 0.58, ofs: 53 },
  ];
  for (const sp of species) {
    const items = scatter(r, 0.3, 32, sp.spacing, (x, z, d) => clearing(x, z) === 1 &&
      vnoise(x * 0.3 + sp.ofs, z * 0.3 + sp.ofs) + r() * 0.3 > sp.thresh + 0.12 + smooth(d, 17, 30) * 0.18);
    const cols = palette[sp.kind];
    addChunked(scene, flowerClump(sp.seed, sp.kind), flowerMat, items, 22, (x, z, p, s, col) => {
      const d = Math.hypot(x, z);
      const k = (0.75 + r() * 0.5) * (1 + 0.45 * smooth(d, 16, 26));
      p.set(x, terrainHeight(x, z) - 0.02, z);
      const tall = THREE.MathUtils.lerp(0.62, 1, ring(x, z));   // heads keep their size, stems shorten
      s.set(k * 0.95, k * tall, k * 0.95);
      const patch = Math.floor(vnoise(x * 0.2 + sp.ofs * 2, z * 0.2) * 1.6 * cols.length + (r() < 0.25 ? r() * 4 : 0));
      col.setHex(cols[patch % cols.length]).multiplyScalar(0.85 + r() * 0.3);
      return r() * 6.283;
    });
  }

  return {
    field,
    update(dt, elapsed, playerPosition, playerSpeed) {
      uniforms.uTime.value = elapsed;
      field.update(dt, playerPosition, playerSpeed);
    },
  };
}
