// The canal: stone quay walls and coping, pebble bed, flow-map water, and the arched stone bridge.
import * as T from 'three';
import {
  rng, smooth, makeFbm, dataTexture, loadTexture, pbrMaps, stoneMaterial, stoneBlock, merged, paint, terrainHeight, CANAL_END,
} from './env_util.js';

const PIER = 0.35;          // bridge abutments stand this far into the water
const HALF = 2.05;          // bridge half width including the parapets (deck is layout.BRIDGE.width)

function walls(layout) {
  const { CANAL } = layout, W = CANAL.waterY, r = rng(3);
  // height, shade: dark below the water, a green-black wet band just above it
  const rows = [[CANAL.bedY - 0.05, [0.28, 0.33, 0.26]], [W - 0.05, [0.3, 0.36, 0.24]], [W + 0.14, [0.34, 0.4, 0.26]],
    [W + 0.36, [0.82, 0.85, 0.74]], [null, [1, 0.98, 0.95]]];
  const pos = [], col = [], uv = [];
  const xs = [];
  for (let x = -CANAL_END; x < CANAL_END; x += 2) xs.push(x);
  xs.push(CANAL_END);
  const shade = xs.map(() => 0.86 + r() * 0.28);
  for (const [z, face] of [[CANAL.maxZ, -1], [CANAL.minZ, 1]]) {
    const at = (i, j) => [xs[i], rows[j][0] ?? terrainHeight(xs[i], z), z];
    for (let i = 0; i < xs.length - 1; i++) {
      for (let j = 0; j < rows.length - 1; j++) {
        const quad = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]];
        if (face < 0) quad.reverse();
        for (const [a, b] of quad) {
          const p = at(a, b);
          pos.push(...p);
          col.push(...rows[b][1].map((v) => v * shade[a]));
          uv.push((p[0] * face) / 2.4, p[1] / 2.4);
        }
      }
    }
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new T.Float32BufferAttribute(col, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.computeVertexNormals();
  return g;
}

function coping(layout, colliders) {
  const { CANAL } = layout, r = rng(17), geos = [];
  for (const [z, land] of [[CANAL.maxZ, 1], [CANAL.minZ, -1]]) {
    for (let x = -CANAL_END; x < CANAL_END - 1;) {
      const w = 0.6 + r() * 0.6, cx = x + w / 2;
      x += w + 0.012;
      if (Math.abs(cx) < HALF + w / 2 - 0.1) continue;
      const g = stoneBlock(r, w, 0.18, 0.5, { bevel: 0.035, shade: 0.3 });
      g.rotateY((r() - 0.5) * 0.025);
      g.translate(cx, -0.047 + r() * 0.012 + terrainHeight(cx, z), z + land * 0.11);
      geos.push(g);
    }
    // mooring posts
    for (let x = -33.5; x <= 35; x += 7.5) {       // spaced clear of the bridge and the benches
      if (Math.abs(x) < HALF + 0.3) continue;
      const bz = z + land * 0.2;
      const post = new T.CylinderGeometry(0.11, 0.15, 0.46, 9, 1);
      post.translate(x, 0.23, bz);
      const head = new T.SphereGeometry(0.13, 9, 5, 0, Math.PI * 2, 0, Math.PI / 2);
      head.translate(x, 0.46, bz);
      geos.push(paint(post, 0.75), paint(head, 0.8));
      colliders.push({ x, z: bz, r: 0.16 });
    }
  }
  return merged(geos, 1.6);
}

function bridgeStone(layout, colliders) {
  const { BRIDGE, CANAL, heightAt } = layout;
  const { minZ, maxZ } = BRIDGE;
  const h = (z) => heightAt(0, T.MathUtils.clamp(z, minZ + 1e-4, maxZ - 1e-4));
  const slope = (z) => Math.atan((h(z + 0.05) - h(z - 0.05)) / 0.1);
  const zc = (CANAL.minZ + CANAL.maxZ) / 2, a = (CANAL.maxZ - CANAL.minZ) / 2 - PIER, y0 = -1.1, b = 1.52;
  const r = rng(41), geos = [];

  // extrude a (z, y) outline across the bridge
  const slab = (points, width, x, shade) => {
    const g = new T.ExtrudeGeometry(new T.Shape(points.map(([z, y]) => new T.Vector2(z, y))), { depth: width, bevelEnabled: false });
    g.rotateY(-Math.PI / 2);
    g.translate(x + width / 2, 0, 0);
    geos.push(paint(g, shade, shade * 0.98, shade * 0.95));
  };
  const top = (lift, from = minZ, to = maxZ) => Array.from({ length: 41 }, (_, i) => {
    const z = from + ((to - from) * i) / 40;
    return [z, h(z) + lift];
  });
  const arch = Array.from({ length: 29 }, (_, i) => {
    const t = (Math.PI * i) / 28;
    return [zc + a * Math.cos(t), y0 + b * Math.sin(t)];
  });
  slab([[minZ, -0.15], ...top(-0.025), [maxZ, -0.15], [CANAL.maxZ, -0.15], [CANAL.maxZ, CANAL.bedY],
    [zc + a, CANAL.bedY], ...arch, [zc - a, CANAL.bedY], [CANAL.minZ, CANAL.bedY], [CANAL.minZ, -0.15]], HALF * 2, 0, 0.85);

  const block = (w, hh, d, x, y, z, rx, opts) => {
    const g = stoneBlock(r, w, hh, d, opts);
    g.rotateX(rx);
    g.translate(x, y, z);
    geos.push(g);
  };

  for (const side of [-1, 1]) {
    const x = side * HALF;
    // arch ring
    const N = 23;
    for (let i = 0; i < N; i++) {
      const t = (Math.PI * (i + 0.5)) / N;
      const nz = Math.cos(t) / a, ny = Math.sin(t) / b, len = Math.hypot(nz, ny);
      const arc = (Math.PI / N) * Math.hypot(a * Math.sin(t), b * Math.cos(t));
      const key = i === (N - 1) / 2, depth = key ? 0.5 : 0.36 + (i % 2) * 0.05;
      block(0.16, depth, arc - 0.015, x + side * (key ? 0.02 : 0),
        y0 + b * Math.sin(t) + (ny / len) * (depth / 2 - 0.04), zc + a * Math.cos(t) + (nz / len) * (depth / 2 - 0.04),
        Math.atan2(nz, ny), { shade: 0.35, bevel: 0.03 });
    }
    // string course under the parapet
    for (let z = minZ; z < maxZ - 0.05; z += 0.56) {
      const c = Math.min(z + 0.27, maxZ - 0.25);
      block(0.2, 0.13, 0.55, x, h(c) - 0.09, c, -slope(c), { shade: 0.18 });
    }
    // parapet: a core, three staggered courses, and coping stones
    const px = side * (HALF - 0.15);
    slab([...top(-0.05), ...top(0.74).reverse()], 0.22, px, 0.55);
    for (let course = 0; course < 4; course++) {
      const cap = course === 3;
      for (let z = minZ + 0.22; z < maxZ - 0.22;) {
        const len = Math.min(cap ? 0.75 : 0.34 + r() * 0.34, maxZ - 0.22 - z), c = z + len / 2;
        z += len + 0.008;
        block(cap ? 0.38 : 0.3, cap ? 0.15 : 0.245, len, px, h(c) + (cap ? 0.825 : 0.125 + course * 0.25), c, -slope(c),
          { shade: cap ? 0.2 : 0.34, bevel: cap ? 0.05 : 0.025 });
      }
    }
    for (const z of [minZ, maxZ]) {
      const zz = z + (z < zc ? 0.14 : -0.14);
      block(0.46, 1.12, 0.46, px, 0.52, zz, 0, { bevel: 0.05, shade: 0.12 });
      block(0.56, 0.16, 0.56, px, 1.15, zz, 0, { bevel: 0.06, shade: 0.12 });
      const ball = new T.SphereGeometry(0.15, 12, 8);
      ball.translate(px, 1.36, zz);
      geos.push(paint(ball, 0.9));
    }
    colliders.push({ minX: Math.min(side * 1.75, side * HALF), maxX: Math.max(side * 1.75, side * HALF), minZ, maxZ });
  }
  return merged(geos, 1.9);
}

function deck(layout) {
  const { BRIDGE, heightAt } = layout;
  const g = new T.PlaneGeometry(BRIDGE.width, BRIDGE.maxZ - BRIDGE.minZ, 4, 48);
  g.rotateX(-Math.PI / 2);
  g.translate(BRIDGE.x, 0, (BRIDGE.minZ + BRIDGE.maxZ) / 2);
  const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const z = p.getZ(i);
    p.setY(i, heightAt(BRIDGE.x, T.MathUtils.clamp(z, BRIDGE.minZ + 1e-4, BRIDGE.maxZ - 1e-4)) + 0.006);
    uv.setXY(i, p.getX(i) / 1.9, z / 1.9);
  }
  g.computeVertexNormals();
  return g;
}

// where the canal passes out under the town wall, which also closes the view down the water
function waterGates(layout) {
  const { CANAL } = layout, r = rng(71), geos = [];
  const zc = (CANAL.minZ + CANAL.maxZ) / 2, half = (CANAL.maxZ - CANAL.minZ) / 2, span = 2.7, spring = -0.2, top = 4.4;
  for (const side of [-1, 1]) {
    const x = side * CANAL_END;
    const block = (w, h, d, bx, y, z, rx = 0, shade = 0.34) => {
      const g = stoneBlock(r, w, h, d, { shade, bevel: 0.05, jitter: 0.02 });
      g.rotateX(rx);
      g.translate(bx, y, z);
      geos.push(g);
    };
    // coursed masonry around the arch
    for (let y = CANAL.bedY + 0.21, row = 0; y < top; y += 0.42, row++) {
      for (let z = -half - 4 - (row % 2) * 0.4; z < half + 4;) {
        const len = 0.65 + r() * 0.5, c = z + len / 2;
        z += len + 0.015;
        const open = y < spring + 0.2 ? span : Math.sqrt(Math.max(0, (span + 0.25) ** 2 - (y - spring) ** 2));
        if (open > 0 && Math.abs(c) - len / 2 < open) {
          const clipped = Math.abs(c) + len / 2 - open;       // trim the block that runs into the opening
          if (clipped > 0.2) block(0.9, 0.405, clipped, x, y, zc + Math.sign(c) * (open + clipped / 2));
          continue;
        }
        block(0.9, 0.405, len, x, y, zc + c);
      }
    }
    for (let i = 0; i < 19; i++) {
      const t = (Math.PI * (i + 0.5)) / 19;
      block(1.05, 0.55, (Math.PI * span) / 19 - 0.02, x, spring + Math.sin(t) * (span + 0.2), zc + Math.cos(t) * (span + 0.2),
        Math.atan2(Math.cos(t), Math.sin(t)), 0.3);
    }
    for (let z = -half - 4.1; z < half + 4; z += 1.5) {
      block(1.15, 0.22, 1.48, x, top + 0.08, zc + z + 0.75, 0, 0.2);
      block(1.0, 0.65, 0.75, x, top + 0.5, zc + z + 0.55, 0, 0.3);
    }
    const dark = new T.PlaneGeometry(span * 2 + 0.4, spring + span - CANAL.bedY + 0.2);
    dark.rotateY((-side * Math.PI) / 2);
    dark.translate(x + side * 0.4, (spring + span + CANAL.bedY) / 2, zc);
    geos.push(paint(dark, 0.015));
  }
  return merged(geos, 1.9);
}

/* ---------- water ---------- */
const FLOW = { x0: -48, w: 96 };

function flowMap(layout) {
  const { CANAL } = layout;
  const W = 1024, H = 64, data = new Uint8Array(W * H * 4), n = makeFbm(51, 32, 4);
  const d = CANAL.maxZ - CANAL.minZ;
  for (let j = 0, k = 0; j < H; j++) {
    const s = (j + 0.5) / H, z = CANAL.minZ + s * d;
    const bank = Math.min(s, 1 - s) * d, side = s < 0.5 ? 1 : -1;       // side points to the middle
    for (let i = 0; i < W; i++, k += 4) {
      const x = FLOW.x0 + ((i + 0.5) / W) * FLOW.w;
      const near = Math.exp(-(bank * bank) / 1.4);
      const up = Math.exp(-((x + HALF + 1) ** 2) / 1.6), down = Math.exp(-((x - HALF - 1.2) ** 2) / 3);
      const under = 1 - smooth(Math.abs(x), HALF, HALF + 2.5);
      const vx = (0.3 + 0.16 * under) * (0.3 + 0.7 * smooth(bank, 0, 1.8)) + (n(s * 0.5, i / W) - 0.5) * 0.14;
      const vz = side * near * (up - down) * 0.3 + (n(i / W, s * 0.5 + 0.3) - 0.5) * 0.12;
      // foam hugs the banks, the piers and the wake behind them
      const pier = Math.exp(-((Math.abs(x) - HALF - 0.1) ** 2) / 0.12) * (1 - smooth(bank, 0.35, 0.9));
      const wall = 1 - smooth(Math.abs(x) < HALF ? bank - PIER : bank, 0.02, 0.45);
      const wake = down * Math.exp(-((bank - 0.7) ** 2) / 0.25) * 0.8;
      data[k] = (vx * 0.5 + 0.5) * 255;
      data[k + 1] = (vz * 0.5 + 0.5) * 255;
      data[k + 2] = Math.min(1, Math.max(wall * (0.45 + n(i / W * 3, s) * 0.9 - 0.2), pier, wake)) * 255;
      data[k + 3] = 255;
    }
  }
  const t = new T.DataTexture(data, W, H);
  t.magFilter = t.minFilter = T.LinearFilter;
  t.needsUpdate = true;
  return t;
}

// ripple slopes in RG, speckle for the foam in B
function rippleMap() {
  const height = makeFbm(61, 8, 4), foam = makeFbm(62, 48, 3), e = 1 / 256;
  return dataTexture(256, (u, v) => {
    const h = height(u, v);
    return [0.5 + (height(u + e, v) - h) * 9, 0.5 + (height(u, v + e) - h) * 9, foam(u, v)];
  });
}

function water(layout, wallMap) {
  const { CANAL, LAMPS } = layout;
  const lamps = LAMPS.map((l) => new T.Vector3(l.x, 3.05, l.z));
  const uniforms = {
    ...T.UniformsUtils.clone(T.UniformsLib.fog),
    uTime: { value: 0 }, uFlow: { value: flowMap(layout) }, uRipple: { value: rippleMap() }, uWall: { value: wallMap },
    uSky: { value: null }, uHasSky: { value: 0 }, uSunDir: { value: new T.Vector3(0.5, 0.6, 0.3).normalize() },
    uSunColor: { value: new T.Color(1, 0.9, 0.8) }, uNight: { value: 0 }, uLamps: { value: lamps },
  };
  const material = new T.ShaderMaterial({
    uniforms, fog: true, transparent: true, depthWrite: false,
    vertexShader: /* glsl */`
      varying vec3 vW;
      #include <fog_pars_vertex>
      void main() {
        vW = (modelMatrix * vec4(position, 1.0)).xyz;
        vec4 mvPosition = viewMatrix * vec4(vW, 1.0);
        gl_Position = projectionMatrix * mvPosition;
        #include <fog_vertex>
      }`,
    fragmentShader: /* glsl */`
      uniform float uTime, uHasSky, uNight;
      uniform sampler2D uFlow, uRipple, uWall;
      uniform samplerCube uSky;
      uniform vec3 uSunDir, uSunColor, uLamps[${lamps.length}];
      varying vec3 vW;
      #include <fog_pars_fragment>
      void main() {
        vec2 fuv = vec2((vW.x - (${FLOW.x0.toFixed(1)})) / ${FLOW.w.toFixed(1)}, (vW.z - (${CANAL.minZ.toFixed(1)})) / ${(CANAL.maxZ - CANAL.minZ).toFixed(1)});
        vec4 flow = texture2D(uFlow, fuv);
        vec2 vel = flow.rg * 2.0 - 1.0;
        float p0 = fract(uTime * 0.4), p1 = fract(uTime * 0.4 + 0.5), w = abs(1.0 - 2.0 * p0);
        vec2 a = vW.xz - vel * p0 * 2.5, b = vW.xz - vel * p1 * 2.5 + 0.47;
        vec4 ra = mix(texture2D(uRipple, a / 3.4), texture2D(uRipple, b / 3.4), w);
        vec4 rb = mix(texture2D(uRipple, a / 1.15 + 0.13), texture2D(uRipple, b / 1.15 + 0.13), w);
        vec4 slow = texture2D(uRipple, vW.xz / 11.0 - vec2(uTime * 0.012, uTime * 0.004));
        vec2 slope = (ra.rg - 0.5) * 0.24 + (rb.rg - 0.5) * 0.13 + (slow.rg - 0.5) * 0.12;
        vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));

        vec3 V = normalize(cameraPosition - vW);
        vec3 R = reflect(-V, n);
        R.y = max(R.y, 0.02);
        float day = 1.0 - uNight * 0.9;

        // reflection: the sky, hidden by the far wall of the canal and by the houses behind it
        vec3 refl = mix(vec3(0.32, 0.38, 0.45), vec3(0.01, 0.02, 0.05), uNight);
        if (uHasSky > 0.5) refl = textureCube(uSky, R).rgb;
        float rz = abs(R.z) < 1e-4 ? 1e-4 : R.z;
        float t = ((rz > 0.0 ? ${CANAL.maxZ.toFixed(1)} : ${CANAL.minZ.toFixed(1)}) - vW.z) / rz;
        float yWall = vW.y + R.y * t, tTown = t + 8.0 / abs(rz), yTown = vW.y + R.y * tTown;
        float xTown = vW.x + R.x * tTown;
        float roof = 3.0 + 5.0 * texture2D(uRipple, vec2(xTown / 90.0, rz > 0.0 ? 0.3 : 0.7)).b;
        float town = (1.0 - smoothstep(roof - 0.5, roof + 0.3, yTown)) * step(abs(xTown), 40.0);
        refl = mix(refl, vec3(0.075, 0.055, 0.042) * day, town * 0.82);
        float window = step(0.72, texture2D(uRipple, vec2(floor(xTown * 1.1), floor(yTown * 0.8)) / 37.0).b);
        refl += vec3(1.6, 0.8, 0.25) * window * town * uNight * step(0.8, yTown) * step(yTown, 4.5);
        if (yWall < 0.05) {
          vec3 wall = texture2D(uWall, vec2(vW.x + R.x * t, yWall) / 2.4).rgb;
          refl = wall * vec3(0.55, 0.52, 0.46) * day * mix(0.35, 1.0, smoothstep(-1.0, -0.6, yWall));
        }

        float fres = 0.05 + 0.95 * pow(1.0 - clamp(dot(V, n), 0.0, 1.0), 3.5);
        vec3 deep = vec3(0.012, 0.032, 0.026) * (day + 0.1);
        refl += vec3(0.008, 0.014, 0.03) * uNight;                              // moonlit sky never quite black
        vec3 col = mix(deep, refl, clamp(fres * 1.25 + 0.08, 0.0, 1.0));
        col += uSunColor * pow(max(dot(R, uSunDir), 0.0), 240.0) * 3.0 * step(0.0, yWall - 0.05) * (1.0 - town);
        if (uNight > 0.01) {
          for (int i = 0; i < ${lamps.length}; i++) {
            vec3 L = uLamps[i] - vW;
            float d2 = dot(L, L);
            if (d2 < 900.0) col += vec3(3.2, 1.55, 0.45) * uNight * pow(max(dot(R, L * inversesqrt(d2)), 0.0), 500.0) / (1.0 + d2 * 0.006);
          }
        }
        float foam = flow.b * smoothstep(0.48, 0.7, ra.b * 0.55 + rb.b * 0.45);
        col = mix(col, vec3(0.55, 0.6, 0.55) * (day * 0.85 + 0.04), clamp(foam * 1.3, 0.0, 0.8));
        float alpha = clamp(mix(0.66, 1.0, fres * 1.6) + foam, 0.0, 1.0);
        gl_FragColor = vec4(col, alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  });
  const g = new T.PlaneGeometry(CANAL_END * 2, CANAL.maxZ - CANAL.minZ);
  g.rotateX(-Math.PI / 2);
  g.translate(0, CANAL.waterY, (CANAL.minZ + CANAL.maxZ) / 2);
  const mesh = new T.Mesh(g, material);
  mesh.name = 'Water';
  return { mesh, uniforms };
}

export async function create({ scene, renderer, layout }) {
  const { CANAL } = layout;
  const colliders = [];
  const [wallMat, stoneMat, cobble, bedMap, wallMap] = await Promise.all([
    stoneMaterial(renderer, 'wall', { color: new T.Color().setRGB(1.15, 1.08, 0.95) }),
    stoneMaterial(renderer, 'stone', { color: new T.Color().setRGB(1.75, 1.6, 1.4) }),
    pbrMaps(renderer, 'cobble'),
    loadTexture(renderer, 'bed_diff', true),
    loadTexture(renderer, 'wall_diff', true),
  ]);
  const group = new T.Group();
  group.name = 'Canal';
  const add = (name, geo, mat, cast = true) => {
    const m = new T.Mesh(geo, mat);
    m.name = name;
    m.receiveShadow = true;
    m.castShadow = cast;
    group.add(m);
    return m;
  };
  add('CanalWalls', walls(layout), wallMat, false);
  add('Coping', coping(layout, colliders), stoneMat);
  add('WaterGates', waterGates(layout), stoneMat);
  add('Bridge', bridgeStone(layout, colliders), stoneMat);
  add('BridgeDeck', deck(layout), new T.MeshStandardMaterial({
    map: cobble.map, normalMap: cobble.normalMap, roughnessMap: cobble.arm, aoMap: cobble.arm, color: 0xd9d2c8,
  }), false);
  const bed = new T.PlaneGeometry(CANAL_END * 2, CANAL.maxZ - CANAL.minZ);
  bed.rotateX(-Math.PI / 2);
  bed.translate(0, CANAL.bedY, (CANAL.minZ + CANAL.maxZ) / 2);
  const uv = bed.attributes.uv, p = bed.attributes.position;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / 2.2, p.getZ(i) / 2.2);
  add('CanalBed', bed, new T.MeshLambertMaterial({ map: bedMap, color: 0x6f7560 }), false);

  const w = water(layout, wallMap);
  group.add(w.mesh);
  scene.add(group);

  return {
    colliders,
    update(dt, ctx) {
      const u = w.uniforms;
      u.uTime.value = ctx.elapsed;
      u.uNight.value = ctx.time.night;
      u.uSunDir.value.copy(ctx.time.sunDir);
      if (ctx.time.sunColor) u.uSunColor.value.copy(ctx.time.sunColor);
      if (scene.environment?.isCubeTexture) {
        u.uSky.value = scene.environment;
        u.uHasSky.value = 1;
      }
    },
  };
}
