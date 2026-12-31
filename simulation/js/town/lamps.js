// Iron lantern posts at layout.LAMPS, instanced. Glass, halo and ground pool follow time.night;
// six real point lights hop to the lamps nearest the player.
import * as T from 'three';
import { rng, stoneMaterial, stoneBlock, merged } from './env_util.js';

const LIGHTS = 6;
const GLOW_Y = 2.98;
const WARM = new T.Color(1.0, 0.6, 0.26);

function ironwork() {
  const parts = [];
  const lathe = (profile, seg = 10) => parts.push(new T.LatheGeometry(profile.map(([r, y]) => new T.Vector2(r, y)), seg));
  lathe([[0.15, 0.3], [0.14, 0.38], [0.085, 0.46], [0.095, 0.52], [0.062, 0.6], [0.052, 1.5], [0.075, 1.54], [0.05, 1.6],
    [0.04, 2.55], [0.072, 2.6], [0.045, 2.65], [0.04, 2.72], [0.1, 2.76]]);
  const rod = (a, b, r) => {
    const from = new T.Vector3(...a), to = new T.Vector3(...b), v = to.clone().sub(from);
    const g = new T.CylinderGeometry(r, r, v.length(), 5);
    g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 1, 0), v.normalize()));
    g.translate(...from.add(to).multiplyScalar(0.5).toArray());
    parts.push(g);
  };
  // lantern: floor, four corner bars, two rims, roof and finial
  const lo = 0.125, hi = 0.185, y0 = 2.78, y1 = 3.2;
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) rod([sx * lo, y0, sz * lo], [sx * hi, y1, sz * hi], 0.014);
  for (const [w, y] of [[lo, y0], [hi, y1]]) {
    for (const s of [-1, 1]) { rod([-w, y, s * w], [w, y, s * w], 0.016); rod([s * w, y, -w], [s * w, y, w], 0.016); }
  }
  const box = (w, h, y) => parts.push(new T.BoxGeometry(w, h, w).translate(0, y, 0));
  box(0.27, 0.03, y0 - 0.01);
  parts.push(new T.ConeGeometry(0.33, 0.2, 4).rotateY(Math.PI / 4).translate(0, y1 + 0.11, 0));
  box(0.41, 0.028, y1 + 0.015);
  lathe([[0.001, 3.38], [0.05, 3.4], [0.03, 3.44], [0.045, 3.49], [0.001, 3.56]], 8);
  // ladder bar and its two curls
  rod([-0.28, 2.42, 0], [0.28, 2.42, 0], 0.018);
  for (const s of [-1, 1]) {
    parts.push(new T.TorusGeometry(0.085, 0.011, 5, 12, Math.PI * 1.5).rotateZ(s > 0 ? Math.PI * 0.5 : Math.PI * 1.0).translate(s * 0.13, 2.51, 0));
    parts.push(new T.SphereGeometry(0.026, 6, 4).translate(s * 0.28, 2.42, 0));
  }
  return merged(parts);
}

function halo() {
  const cv = document.createElement('canvas');
  cv.width = cv.height = 128;
  const g = cv.getContext('2d'), grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(0.18, 'rgba(255,255,255,0.35)');
  grad.addColorStop(0.5, 'rgba(255,255,255,0.08)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 128, 128);
  const t = new T.CanvasTexture(cv);
  t.colorSpace = T.SRGBColorSpace;
  return t;
}

export async function create({ scene, renderer, layout }) {
  const { LAMPS, CANAL } = layout;
  const n = LAMPS.length, r = rng(23), dummy = new T.Object3D();
  const group = new T.Group();
  group.name = 'Lamps';

  const instanced = (name, geo, mat, cast) => {
    const m = new T.InstancedMesh(geo, mat, n);
    m.name = name;
    m.castShadow = cast;
    m.receiveShadow = cast;
    LAMPS.forEach((l, i) => {
      dummy.position.set(l.x, 0, l.z);
      dummy.updateMatrix();
      m.setMatrixAt(i, dummy.matrix);
    });
    m.computeBoundingSphere();
    group.add(m);
    return m;
  };

  const plinth = merged([
    stoneBlock(r, 0.46, 0.14, 0.46, { bevel: 0.03 }).translate(0, 0.06, 0),
    stoneBlock(r, 0.32, 0.22, 0.32, { bevel: 0.04 }).translate(0, 0.22, 0),
  ], 0.9);
  instanced('LampPlinths', plinth, await stoneMaterial(renderer, 'stone', { color: 0xc8c0b4 }), true);
  instanced('LampIron', ironwork(), new T.MeshStandardMaterial({ color: 0x1d1a17, metalness: 0.75, roughness: 0.52 }), true);

  const glassMat = new T.MeshStandardMaterial({
    color: 0x5a4a30, emissive: WARM, emissiveIntensity: 0, roughness: 0.15, metalness: 0.1, transparent: true, opacity: 0.72, depthWrite: false,
  });
  const glass = new T.CylinderGeometry(0.245, 0.165, 0.4, 4, 1, true).rotateY(Math.PI / 4).translate(0, 2.99, 0);
  instanced('LampGlass', glass, glassMat, false);
  const flameMat = new T.MeshBasicMaterial({ color: 0x000000 });
  instanced('LampFlames', new T.SphereGeometry(0.042, 8, 6).scale(1, 1.9, 1).translate(0, 2.93, 0), flameMat, false);

  const haloTex = halo();
  const haloMat = new T.PointsMaterial({
    map: haloTex, color: WARM, size: 2.1, transparent: true, depthWrite: false, blending: T.AdditiveBlending, opacity: 0,
  });
  const halos = new T.Points(new T.BufferGeometry().setFromPoints(LAMPS.map((l) => new T.Vector3(l.x, GLOW_Y, l.z))), haloMat);
  halos.name = 'LampHalos';
  group.add(halos);

  // warm pool on the ground for the lamps that have no real light; fades out where one arrives
  const poolMat = new T.ShaderMaterial({
    transparent: true, depthWrite: false, blending: T.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2,
    uniforms: { uNight: { value: 0 } },
    vertexShader: /* glsl */`
      attribute float aFree; varying vec2 vUv; varying float vFree, vZ;
      void main() {
        vUv = uv; vFree = aFree;
        vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.0);
        vZ = w.z;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */`
      uniform float uNight; varying vec2 vUv; varying float vFree, vZ;
      void main() {
        if (vZ > ${CANAL.minZ.toFixed(1)} && vZ < ${CANAL.maxZ.toFixed(1)}) discard;
        float f = max(1.0 - length(vUv - 0.5) * 2.0, 0.0);
        gl_FragColor = vec4(vec3(1.0, 0.55, 0.2) * f * f * 0.09 * uNight * vFree, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const poolGeo = new T.PlaneGeometry(9, 9).rotateX(-Math.PI / 2).translate(0, 0.03, 0);
  const free = new T.InstancedBufferAttribute(new Float32Array(n).fill(1), 1);
  free.setUsage(T.DynamicDrawUsage);
  poolGeo.setAttribute('aFree', free);
  const pools = instanced('LampPools', poolGeo, poolMat, false);

  const lights = Array.from({ length: LIGHTS }, () => {
    const l = new T.PointLight(WARM, 0, 15, 1.8);
    group.add(l);
    return l;
  });
  scene.add(group);

  const order = LAMPS.map((l, i) => ({ l, i, d: 0 }));
  return {
    colliders: LAMPS.map((l) => ({ x: l.x, z: l.z, r: 0.22 })),
    update(dt, ctx) {
      const night = ctx.time.night, p = ctx.playerPosition;
      const on = T.MathUtils.smoothstep(night, 0.12, 0.75);
      glassMat.emissiveIntensity = on * 0.95;
      flameMat.color.copy(WARM).multiplyScalar(0.05 + on * 7);
      haloMat.opacity = on * 0.8;
      halos.visible = pools.visible = on > 0.01;
      poolMat.uniforms.uNight.value = on;

      for (const o of order) o.d = Math.hypot(o.l.x - p.x, o.l.z - p.z);
      order.sort((a, b) => a.d - b.d);
      const edge = order[LIGHTS].d;          // the first lamp left out: a light fades to nothing as it gets there
      free.array.fill(1);
      lights.forEach((light, k) => {
        const o = order[k];
        const w = T.MathUtils.clamp((edge - o.d) / 4, 0, 1);
        const flicker = 1 + 0.045 * Math.sin(ctx.elapsed * 9 + o.i * 2.1) * Math.sin(ctx.elapsed * 5.3 + o.i);
        light.position.set(o.l.x, GLOW_Y, o.l.z);
        light.intensity = on * 24 * w * flicker;
        free.array[o.i] = 1 - w;
      });
      free.needsUpdate = true;
    },
  };
}
