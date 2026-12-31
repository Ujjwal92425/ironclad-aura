// The small things that make the town breathe: chimney smoke, birds, butterflies, fireflies after dark,
// and leaves riding the canal current. Everything is procedural and animated cheaply.
import { seeded } from './nature.js';

// chimney tops in house-local metres, from the Chimney_* nodes of houses.glb
const CHIMNEYS = {
  cottage: [[-3.26, 6.71, -.1]],
  townhouse: [[-1.9, 10.48, -1.5]],
  smithy: [[1.7, 7.92, -1.9]],
  tavern: [[-3, 11.17, -1.2], [3, 11.17, -1.2]],
};

export async function create({ THREE, scene, layout }) {
  const rnd = seeded(17);
  const root = new THREE.Group();
  root.name = 'town-ambient';
  scene.add(root);
  const time = { value: 0 }, night = { value: 0 };

  // ---- chimney smoke: camera-facing puffs rising and drifting on the breeze ----
  const sources = [[3.6, 3.2, -35.26]];          // the outdoor forge
  layout.HOUSES.forEach((h, i) => {
    if (i % 5 === 4) return;                     // not every hearth is lit
    const c = Math.cos(h.yaw), s = Math.sin(h.yaw);
    for (const [x, y, z] of CHIMNEYS[h.type]) sources.push([h.x + x * c + z * s, y, h.z - x * s + z * c]);
  });
  const PUFFS = 14, n = sources.length * PUFFS;
  const origin = new Float32Array(n * 3), seed = new Float32Array(n);
  let k = 0;
  for (const src of sources) {
    const phase = rnd();
    for (let i = 0; i < PUFFS; i++, k++) {
      origin.set(src, k * 3);
      seed[k] = phase + (i + rnd() * .4) / PUFFS;
    }
  }
  const smokeGeo = new THREE.InstancedBufferGeometry();
  const quad = new THREE.PlaneGeometry(1, 1);
  smokeGeo.index = quad.index;
  smokeGeo.setAttribute('position', quad.attributes.position);
  smokeGeo.setAttribute('uv', quad.attributes.uv);
  smokeGeo.setAttribute('aOrigin', new THREE.InstancedBufferAttribute(origin, 3));
  smokeGeo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 1));
  smokeGeo.instanceCount = n;
  const smoke = new THREE.Mesh(smokeGeo, new THREE.ShaderMaterial({
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uTime: time, uNight: night },
    transparent: true, depthWrite: false, fog: true,
    vertexShader: /* glsl */`
      uniform float uTime; attribute vec3 aOrigin; attribute float aSeed;
      varying vec2 vUv; varying float vA, vSeed;
      #include <fog_pars_vertex>
      void main() {
        float age = fract(uTime * 0.085 + aSeed);
        vec3 c = aOrigin + vec3(0.0, age * 4.2, 0.0);
        c.x += age * age * 2.6 + sin(uTime * 0.7 + aSeed * 31.0) * 0.25 * age;
        c.z += age * age * 0.9 + cos(uTime * 0.6 + aSeed * 17.0) * 0.25 * age;
        float a = aSeed * 40.0 + age * 1.6;
        vec2 p = mat2(cos(a), sin(a), -sin(a), cos(a)) * position.xy * (0.28 + age * 1.5);
        vec4 mvPosition = viewMatrix * vec4(c, 1.0);
        mvPosition.xy += p;
        gl_Position = projectionMatrix * mvPosition;
        vUv = uv; vSeed = aSeed;
        vA = smoothstep(0.0, 0.08, age) * (1.0 - age) * smoothstep(0.8, 3.0, -mvPosition.z);
        #include <fog_vertex>
      }`,
    fragmentShader: /* glsl */`
      uniform float uNight; varying vec2 vUv; varying float vA, vSeed;
      #include <fog_pars_fragment>
      float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.0), f.x), f.y); }
      void main() {
        vec2 q = vUv * 3.5 + vSeed * 19.0;
        float n = noise(q) * 0.65 + noise(q * 2.3) * 0.35;
        float d = smoothstep(0.5, 0.08, length(vUv - 0.5) + (n - 0.5) * 0.3);
        float a = d * vA * (0.35 + n * 0.45);
        if (a < 0.004) discard;
        vec3 col = mix(vec3(0.55, 0.53, 0.51), vec3(0.05, 0.055, 0.075), uNight) * (0.85 + n * 0.3);
        gl_FragColor = vec4(col, a * (1.0 - uNight * 0.4));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`,
  }));
  smoke.frustumCulled = false;
  root.add(smoke);

  // ---- birds over the roofs and butterflies over the meadow: the same flapping pair of wings ----
  function flyers(count, color, size, rate) {
    const g = new THREE.BufferGeometry();
    // body diamond and two wings; |x| says how far a vertex swings when the wing beats
    g.setAttribute('position', new THREE.Float32BufferAttribute([
      0, 0, .5, -.09, 0, 0, .09, 0, 0, -.09, 0, 0, 0, 0, -.55, .09, 0, 0,
      -.07, 0, .14, -1, 0, -.18, -.07, 0, -.16,
      .07, 0, .14, .07, 0, -.16, 1, 0, -.18,
    ], 3));
    const m = new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide });
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = time;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\n uniform float uTime;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          {
            float ph = float(gl_InstanceID) * 2.39;
            float glide = smoothstep(-.2, .5, sin(uTime * .7 + ph * 3.0));
            transformed.y += abs(position.x) * sin(uTime * ${rate.toFixed(1)} + ph) * .55 * (.25 + .75 * glide);
          }`);
    };
    m.customProgramCacheKey = () => 'wings' + rate;
    const im = new THREE.InstancedMesh(g, m, count);
    im.frustumCulled = false;
    im.userData.size = size;
    root.add(im);
    return im;
  }
  const birds = flyers(16, 0x1b1a1c, .28, 9);
  const flock = Array.from({ length: 16 }, (_, i) => ({
    cx: i < 10 ? -12 : 18, cz: i < 10 ? -34 : -18, r: 9 + rnd() * 12, h: 13 + rnd() * 7,
    w: (.16 + rnd() * .1) * (i < 10 ? 1 : -1), a: rnd() * 6.28, s: .8 + rnd() * .4,
  }));
  const flies = flyers(14, 0xffffff, .055, 16);
  const tints = [0xf2e6c8, 0xe8a13a, 0x8fb4e8, 0xf4f1ea];
  const swarm = Array.from({ length: 14 }, (_, i) => {
    flies.setColorAt(i, new THREE.Color(tints[i % 4]));
    const side = i % 2 ? 1 : -1;
    return { x: side * (5 + rnd() * 11), z: -7 + rnd() * 20, a: rnd() * 6.28, w: .35 + rnd() * .5, r: .5 + rnd() * 1.4 };
  });
  const dummy = new THREE.Object3D();
  function fly(t) {
    flock.forEach((b, i) => {
      const a = b.a + t * b.w, r = b.r + Math.sin(t * .23 + i) * 2;
      dummy.position.set(b.cx + Math.cos(a) * r, b.h + Math.sin(t * .5 + i * 2) * .8, b.cz + Math.sin(a) * r * .7);
      // face along the direction of travel
      dummy.rotation.set(0, Math.atan2(-Math.sin(a) * Math.sign(b.w), Math.cos(a) * .7 * Math.sign(b.w)), -.2 * Math.sign(b.w));
      dummy.scale.setScalar(birds.userData.size * b.s);
      dummy.updateMatrix();
      birds.setMatrixAt(i, dummy.matrix);
    });
    swarm.forEach((f, i) => {
      const a = f.a + t * f.w;
      dummy.position.set(f.x + Math.sin(a) * f.r + Math.sin(a * 2.7) * .5,
        .7 + Math.sin(a * 3.3 + i) * .28 + Math.sin(t * 5 + i) * .05,
        f.z + Math.cos(a * .8) * f.r + Math.cos(a * 2.1) * .5);
      dummy.rotation.set(0, a + Math.sin(a * 2.7), 0);
      dummy.scale.setScalar(flies.userData.size);
      dummy.updateMatrix();
      flies.setMatrixAt(i, dummy.matrix);
    });
    birds.instanceMatrix.needsUpdate = flies.instanceMatrix.needsUpdate = true;
  }
  fly(0);

  // ---- fireflies: meadow edges, gardens behind the houses and the water's edge ----
  const F = 170, fpos = new Float32Array(F * 3), fseed = new Float32Array(F);
  const { CANAL, MEADOW } = layout;
  for (let i = 0; i < F; i++) {
    let x = (rnd() - .5) * 72, z;
    if (i % 3 === 0) z = CANAL.maxZ - rnd() * (CANAL.maxZ - CANAL.minZ);
    else if (i % 3 === 1) { x = (rnd() < .5 ? -1 : 1) * (7 + rnd() * 14); z = MEADOW.minZ + rnd() * (MEADOW.maxZ - MEADOW.minZ); }
    else z = rnd() < .6 ? -8 + rnd() * 22 : -44 - rnd() * 6;
    fpos.set([x, (i % 3 === 0 ? -.5 : .35) + rnd() * 1.5, z], i * 3);
    fseed[i] = rnd();
  }
  const fgeo = new THREE.BufferGeometry();
  fgeo.setAttribute('position', new THREE.BufferAttribute(fpos, 3));
  fgeo.setAttribute('aSeed', new THREE.BufferAttribute(fseed, 1));
  const fireflies = new THREE.Points(fgeo, new THREE.ShaderMaterial({
    uniforms: { uTime: time, uNight: night, uScale: { value: 1 } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */`
      uniform float uTime, uScale; attribute float aSeed; varying float vA;
      void main() {
        float t = uTime * (0.35 + aSeed * 0.4) + aSeed * 60.0;
        vec3 p = position + vec3(sin(t) + sin(t * 2.3) * 0.4, sin(t * 1.7) * 0.35, cos(t * 0.8) + cos(t * 2.9) * 0.3) * 0.7;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = clamp(uScale * 120.0 / -mv.z, 4.0, 26.0);
        vA = smoothstep(0.1, 0.8, sin(uTime * (0.9 + aSeed) + aSeed * 90.0));
      }`,
    fragmentShader: /* glsl */`
      uniform float uNight; varying float vA;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        float glow = smoothstep(0.5, 0.05, d) * 0.35 + smoothstep(0.22, 0.04, d);    // halo + bright body
        gl_FragColor = vec4(vec3(1.0, 0.86, 0.32) * 2.2, glow * vA * uNight);
      }`,
  }));
  fireflies.frustumCulled = false;
  root.add(fireflies);

  // ---- leaves riding the current ----
  const L = 70;
  const leafGeo = new THREE.CircleGeometry(1, 6).rotateX(-Math.PI / 2).scale(.085, 1, .036);
  const leaves = new THREE.InstancedMesh(leafGeo, new THREE.MeshLambertMaterial({ color: 0xffffff }), L);
  leaves.frustumCulled = false;
  const drift = Array.from({ length: L }, (_, i) => {
    leaves.setColorAt(i, new THREE.Color().setHSL(.07 + rnd() * .13, .6, .11 + rnd() * .12));
    return { x: rnd() * 84 - 42, z: CANAL.minZ + .5 + rnd() * (CANAL.maxZ - CANAL.minZ - 1),
      v: .25 + rnd() * .2, a: rnd() * 6.28, s: .7 + rnd() * .7 };
  });
  root.add(leaves);
  function float(t) {
    drift.forEach((l, i) => {
      const x = ((l.x + t * l.v + 42) % 84) - 42;
      dummy.position.set(x, CANAL.waterY + .012, l.z + Math.sin(t * .3 + l.a) * .25);
      dummy.rotation.set(0, l.a + Math.sin(t * .4 + i) * 1.2, 0);
      dummy.scale.set(l.s, 1, l.s);
      dummy.updateMatrix();
      leaves.setMatrixAt(i, dummy.matrix);
    });
    leaves.instanceMatrix.needsUpdate = true;
  }
  float(0);

  return {
    update(dt, ctx) {
      time.value = ctx.elapsed;
      night.value = ctx.time?.night ?? 0;
      const day = night.value < .55;
      birds.visible = flies.visible = day;
      if (day) fly(ctx.elapsed);
      fireflies.visible = night.value > .05;
      const h = ctx.camera.userData.viewHeight ?? globalThis.innerHeight ?? 900;
      fireflies.material.uniforms.uScale.value = h / 900;
      float(ctx.elapsed);
    },
  };
}
