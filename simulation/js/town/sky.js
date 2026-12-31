// Day cycle: owns every light, the fog, the sky dome (sun, moon, stars, clouds), the environment map,
// the shadows that follow the player, and the castle on the northern hill.
import * as T from 'three';
import { makeFbm, dataTexture, loadTexture, rng, terrainHeight, smooth } from './env_util.js';

const DAY_SECONDS = 600;
const START_HOUR = 17;
const SHADOW_HALF = 24;
const CASTLE = { x: 34, z: -185, w: 84 };

const C = (r, g, b) => new T.Color().setRGB(r, g, b);   // linear HDR values
// keyed by sun elevation in degrees
const KEYS = [
  { el: -12, zenith: C(0.004, 0.008, 0.024), horizon: C(0.014, 0.024, 0.055), glow: C(0, 0, 0), cloudLit: C(0.04, 0.055, 0.1), cloudDark: C(0.006, 0.009, 0.022), sky: C(0.24, 0.34, 0.68), ground: C(0.15, 0.14, 0.17), hemi: 1.9, fill: C(0.5, 0.6, 0.95), fillI: 1.0, castle: C(0.11, 0.14, 0.27) },
  { el: -5, zenith: C(0.022, 0.035, 0.11), horizon: C(0.24, 0.11, 0.15), glow: C(0.45, 0.1, 0.06), cloudLit: C(0.42, 0.12, 0.12), cloudDark: C(0.028, 0.025, 0.065), sky: C(0.28, 0.28, 0.58), ground: C(0.12, 0.09, 0.09), hemi: 1.45, fill: C(0.55, 0.55, 0.85), fillI: 0.85, castle: C(0.24, 0.2, 0.28) },
  { el: 3, zenith: C(0.08, 0.1, 0.25), horizon: C(0.85, 0.3, 0.12), glow: C(1.6, 0.5, 0.1), cloudLit: C(1.5, 0.45, 0.16), cloudDark: C(0.11, 0.07, 0.14), sky: C(0.55, 0.45, 0.7), ground: C(0.3, 0.2, 0.13), hemi: 0.8, fill: C(0.85, 0.66, 0.66), fillI: 0.9, castle: C(0.95, 0.66, 0.6) },
  { el: 16, zenith: C(0.11, 0.18, 0.42), horizon: C(0.72, 0.48, 0.33), glow: C(1.3, 0.62, 0.18), cloudLit: C(1.75, 0.72, 0.3), cloudDark: C(0.16, 0.12, 0.24), sky: C(0.6, 0.62, 0.85), ground: C(0.42, 0.32, 0.2), hemi: 0.9, fill: C(0.92, 0.8, 0.76), fillI: 1.0, castle: C(0.8, 0.62, 0.6) },
  { el: 27, zenith: C(0.075, 0.14, 0.4), horizon: C(0.7, 0.45, 0.28), glow: C(1.1, 0.58, 0.2), cloudLit: C(1.6, 0.82, 0.38), cloudDark: C(0.17, 0.15, 0.29), sky: C(0.6, 0.65, 0.9), ground: C(0.44, 0.33, 0.21), hemi: 0.9, fill: C(0.93, 0.83, 0.77), fillI: 1.05, castle: C(0.66, 0.56, 0.58) },
  { el: 48, zenith: C(0.075, 0.2, 0.56), horizon: C(0.46, 0.62, 0.82), glow: C(0.35, 0.33, 0.28), cloudLit: C(1.1, 1.1, 1.12), cloudDark: C(0.42, 0.48, 0.6), sky: C(0.62, 0.74, 1.0), ground: C(0.42, 0.34, 0.24), hemi: 0.8, fill: C(0.86, 0.9, 1.0), fillI: 0.8, castle: C(1.25, 1.35, 1.55) },
];
const SUN_KEYS = [
  { el: -1.5, color: C(1.0, 0.34, 0.1), i: 0 },
  { el: 3, color: C(1.0, 0.45, 0.18), i: 2.3 },
  { el: 14, color: C(1.0, 0.7, 0.42), i: 3.5 },
  { el: 27, color: C(1.0, 0.78, 0.52), i: 3.6 },
  { el: 48, color: C(1.0, 0.93, 0.84), i: 3.4 },
];
const MOON = C(0.5, 0.65, 1.0);

function sample(keys, el, out) {
  let i = 0;
  while (i < keys.length - 2 && el > keys[i + 1].el) i++;
  const a = keys[i], b = keys[i + 1], k = T.MathUtils.clamp((el - a.el) / (b.el - a.el), 0, 1);
  for (const key in a) {
    if (a[key].isColor) (out[key] ||= new T.Color()).copy(a[key]).lerp(b[key], k);
    else out[key] = T.MathUtils.lerp(a[key], b[key], k);
  }
  return out;
}

const dir = (azDeg, elDeg, out) => {   // azimuth 0 = north (-Z), 90 = east (+X)
  const a = T.MathUtils.degToRad(azDeg), e = T.MathUtils.degToRad(elDeg);
  return out.set(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
};

const SKY_VERT = /* glsl */`
  varying vec3 vDir;
  void main() {
    vDir = position;
    gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
    gl_Position.z = gl_Position.w;   // always at the far plane
  }`;

const SKY_FRAG = /* glsl */`
  uniform vec3 uSunDir, uMoonDir, uZenith, uHorizon, uGlow, uCloudLit, uCloudDark, uHaze, uSunColor;
  uniform float uNight, uTime, uEnv;
  uniform sampler2D uNoise;
  varying vec3 vDir;
  float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  void main() {
    vec3 d = normalize(vDir);
    float y = d.y;
    float sunAmt = max(dot(d, uSunDir), 0.0);
    vec3 col = mix(uHorizon, uZenith, pow(clamp(y, 0.0, 1.0), 0.42));
    float low = 1.0 - smoothstep(0.0, 0.45, y);
    col += uGlow * (pow(sunAmt, 5.0) * 0.45 * low + pow(sunAmt, 40.0) * 0.6 + pow(sunAmt, 400.0) * 1.2);

    // stars and a faint milky way
    float starVis = uNight * smoothstep(0.02, 0.2, y) * (1.0 - uEnv);
    if (starVis > 0.0) {
      vec3 p = d * 230.0, cell = floor(p);
      float h = hash(cell);
      float s = step(0.9925, h) * smoothstep(0.42, 0.08, length(fract(p) - 0.5));
      s *= 0.35 + 4.0 * pow(fract(h * 91.7), 6.0);
      s *= 0.75 + 0.25 * sin(uTime * 2.5 + h * 900.0);
      float band = exp(-pow(dot(d, normalize(vec3(0.55, 0.35, -0.75))) * 3.2, 2.0));
      float dust = texture2D(uNoise, d.xz / (abs(y) + 0.6) * 0.9).b;
      col += starVis * (vec3(0.75, 0.82, 1.0) * s + vec3(0.025, 0.03, 0.05) * band * smoothstep(0.35, 0.75, dust));
    }

    // clouds: a lit layer and thin high streaks
    if (y > 0.0) {
      vec2 uv = d.xz / (y + 0.16);
      vec2 p = uv * 0.16 + vec2(uTime * 0.0016, uTime * 0.0007);
      vec4 a = texture2D(uNoise, p), b = texture2D(uNoise, p * 3.3 - uTime * 0.001);
      float n = a.r * 0.72 + b.g * 0.28;
      float cover = smoothstep(0.45, 0.66, n) * smoothstep(0.015, 0.16, y);
      vec2 toSun = normalize(uSunDir.xz + 1e-4) * 0.022;
      float n2 = texture2D(uNoise, p + toSun).r * 0.72 + texture2D(uNoise, (p + toSun) * 3.3 - uTime * 0.001).g * 0.28;
      float lit = clamp((n - n2) * 6.0 + 0.45, 0.0, 1.0);
      vec3 cc = mix(uCloudDark, uCloudLit, lit * (0.45 + 0.55 * sunAmt) + 0.6 * pow(sunAmt, 6.0));
      cc += uGlow * pow(sunAmt, 24.0) * (1.0 - cover) * 1.5;                 // silver lining
      cc *= 0.75 + 0.5 * b.r;
      col = mix(col, cc, cover * 0.94);
      float streak = texture2D(uNoise, uv * vec2(0.05, 0.32) + vec2(uTime * 0.0009, 0.3)).b;
      col = mix(col, uCloudLit, smoothstep(0.55, 0.85, streak) * smoothstep(0.05, 0.35, y) * 0.28);

      // sun and moon sit behind the clouds
      float clear = 1.0 - cover * 0.9;
      col += uSunColor * smoothstep(0.99986, 0.99993, dot(d, uSunDir)) * 14.0 * clear * (1.0 - uEnv);
      float md = dot(d, uMoonDir);
      if (uNight > 0.0 && md > 0.95) {
        vec3 mx = normalize(cross(uMoonDir, vec3(0.0, 1.0, 0.0))), my = cross(mx, uMoonDir);
        vec2 q = vec2(dot(d, mx), dot(d, my)) / 0.021;
        float r = length(q);
        float disc = smoothstep(1.0, 0.94, r);
        float maria = texture2D(uNoise, q * 0.23 + 0.5).g, pits = texture2D(uNoise, q * 0.7).a;
        float limb = sqrt(max(1.0 - r * r, 0.0));
        vec3 face = vec3(0.95, 0.96, 1.0) * (0.55 + 0.45 * limb) * (1.2 - smoothstep(0.4, 0.62, maria) * 0.75 - pits * 0.3);
        col = mix(col, face * 0.95, disc * uNight * clear);
        col += vec3(0.1, 0.14, 0.24) * pow(max(md, 0.0), 500.0) * uNight;
      }
    }
    col = mix(uHaze, col, smoothstep(-0.03, 0.09, y));
    gl_FragColor = vec4(col, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

async function makeCastle(renderer) {
  const map = await loadTexture(renderer, 'castle', true);
  map.wrapS = map.wrapT = T.ClampToEdgeWrapping;
  const IW = 808, IH = 760, w = CASTLE.w, h = (w * IH) / IW;
  const group = new T.Group();
  group.name = 'Castle';
  const bottom = terrainHeight(CASTLE.x, CASTLE.z) - h * 0.3;
  group.position.set(CASTLE.x, bottom, CASTLE.z);
  group.lookAt(0, bottom, -15);
  const mat = new T.MeshBasicMaterial({ map, transparent: true, depthWrite: false });
  const plane = new T.Mesh(new T.PlaneGeometry(w, h).translate(0, h / 2, 0), mat);
  group.add(plane);
  // lit windows, placed on the painting's walls (pixel coordinates of the texture)
  const r = rng(12), pos = [];
  for (const [x0, y0, x1, y1, n] of [[335, 345, 460, 440, 14], [500, 250, 580, 320, 6], [520, 370, 640, 430, 9], [480, 175, 560, 240, 5], [100, 440, 150, 520, 3], [185, 470, 240, 500, 3]]) {
    for (let i = 0; i < n; i++) pos.push((T.MathUtils.lerp(x0, x1, r()) / IW - 0.5) * w, (1 - T.MathUtils.lerp(y0, y1, r()) / IH) * h, 0.3);
  }
  const g = new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(pos, 3));
  const windows = new T.Points(g, new T.PointsMaterial({ color: C(3.2, 1.6, 0.5), size: 0.55, transparent: true, depthWrite: false, fog: false }));
  group.add(windows);
  return { group, mat, windows };
}

export async function create({ scene, renderer }) {
  const fbm = [makeFbm(1, 5, 6), makeFbm(2, 8, 5), makeFbm(3, 4, 6), makeFbm(4, 24, 3)];
  const noise = dataTexture(512, (u, v) => fbm.map((f) => f(u, v)));

  const sunDir = new T.Vector3(), moonDir = new T.Vector3(), sunAt = new T.Vector3();
  const time = { hour: START_HOUR, night: 0, sunDir: new T.Vector3(), sunColor: new T.Color() };

  const uniforms = {
    uSunDir: { value: sunAt }, uMoonDir: { value: moonDir }, uZenith: { value: new T.Color() }, uHorizon: { value: new T.Color() },
    uGlow: { value: new T.Color() }, uCloudLit: { value: new T.Color() }, uCloudDark: { value: new T.Color() },
    uHaze: { value: new T.Color() }, uSunColor: { value: new T.Color() }, uNight: { value: 0 }, uTime: { value: 0 },
    uNoise: { value: noise }, uEnv: { value: 0 },
  };
  const skyMat = new T.ShaderMaterial({ uniforms, vertexShader: SKY_VERT, fragmentShader: SKY_FRAG, side: T.BackSide, depthWrite: false });
  const dome = new T.Mesh(new T.SphereGeometry(1, 32, 16), skyMat);
  dome.name = 'Sky';
  dome.frustumCulled = false;
  dome.renderOrder = 1000;     // after the town, so covered sky pixels cost nothing
  scene.add(dome);
  scene.background = null;

  scene.fog = new T.FogExp2(0x000000, 0.0045);

  const sun = new T.DirectionalLight(0xffffff, 3);
  sun.name = 'Sun';
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -SHADOW_HALF, right: SHADOW_HALF, top: SHADOW_HALF, bottom: -SHADOW_HALF, near: 1, far: 140 });
  sun.shadow.bias = -0.0003;
  sun.shadow.normalBias = 0.03;
  sun.shadow.radius = 3;
  const fill = new T.DirectionalLight(0xffffff, 1);   // from the camera's shoulder: the side we look at is never black
  const hemi = new T.HemisphereLight(0xffffff, 0x444444, 1);
  scene.add(sun, sun.target, fill, fill.target, hemi);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;

  // environment: the sky (without the sun disc) plus a ground bounce, in a cube that three.js re-filters on demand
  const envScene = new T.Scene();
  const envDome = new T.Mesh(dome.geometry, new T.ShaderMaterial({
    uniforms: { ...uniforms, uEnv: { value: 1 } }, vertexShader: SKY_VERT, fragmentShader: SKY_FRAG, side: T.BackSide, depthWrite: false,
  }));
  envDome.frustumCulled = false;
  envDome.renderOrder = 1;
  const bounce = new T.MeshBasicMaterial();
  const floor = new T.Mesh(new T.CircleGeometry(60, 24).rotateX(-Math.PI / 2), bounce);
  floor.position.y = -2;
  envScene.add(envDome, floor);
  const cubeTarget = new T.WebGLCubeRenderTarget(128, { type: T.HalfFloatType });
  const cubeCamera = new T.CubeCamera(0.1, 200, cubeTarget);
  scene.environment = cubeTarget.texture;

  const castle = await makeCastle(renderer);
  scene.add(castle.group);

  const k = {}, s = {};
  let envHour = null;           // hour the environment map was last drawn at

  function apply() {
    const h = time.hour;
    const day = h >= 6 && h < 19;
    const nightT = ((h - 19 + 24) % 24) / 11;                       // 0 at sunset, 1 at sunrise
    const el = day ? Math.sin((Math.PI * (h - 6)) / 13) ** 1.4 * 56 : -Math.sin(Math.PI * nightT) * 35;
    dir(day ? 180 + ((h - 12.5) / 6.5) * 105 : 285 + nightT * 150, el, sunAt);
    dir(48 + T.MathUtils.clamp(nightT, 0, 1) * 90, 24 + 18 * Math.sin(Math.PI * T.MathUtils.clamp(nightT, 0, 1)), moonDir);

    sample(KEYS, el, k);
    sample(SUN_KEYS, el, s);
    time.night = 1 - smooth(el, -5, 10);

    const moonUp = el < -1.5;
    sunDir.copy(moonUp ? moonDir : sunAt);
    if (!moonUp && sunDir.y < 0.07) sunDir.setY(0.07).normalize();   // no endless shadows at the horizon
    sun.color.copy(moonUp ? MOON : s.color);
    sun.intensity = moonUp ? 1.1 * smooth(-el, 1.5, 9) : s.i * 1.1;
    time.sunDir.copy(sunDir);
    time.sunColor.copy(sun.color).multiplyScalar(sun.intensity / 3.3);

    hemi.color.copy(k.sky);
    hemi.groundColor.copy(k.ground);
    hemi.intensity = k.hemi;
    fill.color.copy(k.fill);
    fill.intensity = k.fillI * 0.75;

    uniforms.uZenith.value.copy(k.zenith);
    uniforms.uHorizon.value.copy(k.horizon);
    uniforms.uGlow.value.copy(k.glow);
    uniforms.uCloudLit.value.copy(k.cloudLit);
    uniforms.uCloudDark.value.copy(k.cloudDark);
    uniforms.uHaze.value.copy(k.horizon).lerp(k.zenith, 0.42).multiplyScalar(0.85);
    uniforms.uSunColor.value.copy(s.color).multiplyScalar(smooth(el, -2, 1));
    uniforms.uNight.value = time.night;
    scene.fog.color.copy(uniforms.uHaze.value);
    bounce.color.copy(k.ground).multiplyScalar(0.25 + 0.3 * smooth(el, -5, 30));
    castle.mat.color.copy(k.castle);
    castle.windows.material.opacity = smooth(time.night, 0.35, 0.9);
    castle.windows.visible = time.night > 0.35;
    scene.environmentIntensity = 0.6;

    const moved = envHour === null ? 24 : Math.abs(h - envHour);
    if (envHour === null || Math.min(moved, 24 - moved) > 0.3) {
      envHour = h;
      const shadows = renderer.shadowMap.autoUpdate;
      renderer.shadowMap.autoUpdate = false;
      cubeCamera.update(renderer, envScene);
      renderer.shadowMap.autoUpdate = shadows;
      cubeTarget.texture.needsPMREMUpdate = true;
    }
  }

  // shadow box follows the player, snapped to shadow texels so edges do not crawl
  const texel = (SHADOW_HALF * 2) / sun.shadow.mapSize.x;
  const right = new T.Vector3(), up = new T.Vector3(), snapped = new T.Vector3(), Y = new T.Vector3(0, 1, 0);
  function follow(p) {
    right.crossVectors(Y, sunDir).normalize();
    up.crossVectors(sunDir, right);
    snapped.set(0, 0, 0)
      .addScaledVector(right, Math.round(p.dot(right) / texel) * texel)
      .addScaledVector(up, Math.round(p.dot(up) / texel) * texel)
      .addScaledVector(sunDir, p.dot(sunDir));
    sun.target.position.copy(snapped);
    sun.position.copy(snapped).addScaledVector(sunDir, 60);
    sun.target.updateMatrixWorld();
  }

  apply();
  follow(new T.Vector3());

  return {
    time,
    setHour(h) {
      time.hour = ((h % 24) + 24) % 24;
      envHour = null;
      apply();
    },
    update(dt, ctx) {
      time.hour = (time.hour + (dt * 24) / DAY_SECONDS) % 24;
      uniforms.uTime.value = ctx.elapsed;
      apply();
      follow(ctx.playerPosition);
      const p = ctx.playerPosition, c = ctx.camera.position;
      fill.target.position.copy(p);
      fill.position.set(c.x - p.x, 0, c.z - p.z).normalize().applyAxisAngle(Y, 0.45).setY(0.55).add(p);
      fill.target.updateMatrixWorld();
    },
  };
}
