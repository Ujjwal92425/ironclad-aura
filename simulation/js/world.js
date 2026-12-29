// The "room": painted 360 surround, meadow floor, old tree, golden-hour lights, particles, bloom.
import * as T from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createFoliage } from './foliage.js';
import { createTree } from './tree.js';

const WALL_R = 34, TEX_Y0 = -4, TEX_Y1 = 32;   // must match the backdrop_wall.jpg layout
const ASSET = (p) => new URL(p, import.meta.url).href;
const smooth = T.MathUtils.smoothstep;
const Y_UP = new T.Vector3(0, 1, 0);
// azimuth: 0 = toward the castle (-Z), positive = toward +X
const dirFrom = (azDeg, elDeg) => {
  const a = T.MathUtils.degToRad(azDeg), e = T.MathUtils.degToRad(elDeg);
  return new T.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e));
};

// flat where the knight walks, rising toward the flower-hill walls, low under the castle view
export function terrainHeight(x, z) {
  const r = Math.hypot(x, z);
  const off = Math.abs(Math.atan2(x, -z) + 0.25);
  return smooth(r, 19, 33) * T.MathUtils.lerp(0.1, 1.7, smooth(off, 0.8, 1.7));
}

function skyMaterial(tex, hazeColor) {
  return new T.ShaderMaterial({
    side: T.DoubleSide, depthWrite: true,
    uniforms: { uMap: { value: tex }, uHaze: { value: hazeColor }, uExposure: { value: 1 } },
    vertexShader: /* glsl */`
      varying vec3 vP;
      void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap; uniform vec3 uHaze; uniform float uExposure; varying vec3 vP;
      // undo the renderer's ACES so the painting reaches the screen as painted
      vec3 invACES(vec3 c) {
        const mat3 IN = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
        const mat3 OUT = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
        vec3 y = clamp(inverse(OUT) * min(c, vec3(0.93)), 0.0, 0.97);
        vec3 A = 1.0 - 0.983729 * y, B = 0.0245786 - 0.4329510 * y, C = -(0.000090537 + 0.238081 * y);
        vec3 v = (-B + sqrt(B * B - 4.0 * A * C)) / (2.0 * A);
        return max(inverse(IN) * v, 0.0) * 0.6 / uExposure;
      }
      void main() {
        float u = atan(vP.x, -vP.z) / 6.28318530718 + 0.5;
        float v = clamp((vP.y - (${TEX_Y0.toFixed(1)})) / ${(TEX_Y1 - TEX_Y0).toFixed(1)}, 0.002, 0.995);
        vec3 c = texture2D(uMap, vec2(u, v)).rgb;
        c = mix(c, vec3(0.135, 0.100, 0.135), smoothstep(26.0, 48.0, vP.y));   // zenith violet-slate
        c = invACES(c);
        c = mix(c, uHaze, 0.75 * (1.0 - smoothstep(-0.2, 2.6, vP.y)));
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
}

function groundTexture() {
  const S = 512, cv = document.createElement('canvas');
  cv.width = cv.height = S;
  const g = cv.getContext('2d');
  g.fillStyle = '#41401c'; g.fillRect(0, 0, S, S);
  const cols = ['#2a2a10', '#5c5a24', '#86742e', '#4c521e', '#a48c3c', '#343814', '#705026'];
  let s = 9;
  const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 5200; i++) {
    const x = r() * S, y = r() * S, a = r() * 6.283, l = 6 + r() * 20;
    g.strokeStyle = cols[(r() * cols.length) | 0];
    g.lineWidth = 1 + r() * 2.5;
    for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {   // wrap so it tiles
      g.beginPath(); g.moveTo(x + ox, y + oy); g.lineTo(x + ox + Math.cos(a) * l, y + oy + Math.sin(a) * l); g.stroke();
    }
  }
  const t = new T.CanvasTexture(cv);
  t.colorSpace = T.SRGBColorSpace;
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.repeat.set(30, 30);
  t.anisotropy = 8;
  return t;
}

function makeGround() {
  const geo = new T.RingGeometry(0.001, WALL_R + 0.3, 160, 56);
  geo.rotateX(-Math.PI / 2);
  const p = geo.attributes.position, col = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i);
    p.setY(i, terrainHeight(x, z));
    const n = 0.5 + 0.25 * Math.sin(x * 0.7 + Math.sin(z * 0.45) * 2) + 0.25 * Math.sin(z * 0.9 - x * 0.33);
    col.set([1.05 + n * 0.6, 1.05 + n * 0.55, 0.9 + n * 0.35], i * 3);
  }
  geo.setAttribute('color', new T.BufferAttribute(col, 3));
  geo.computeVertexNormals();
  const mesh = new T.Mesh(geo, new T.MeshLambertMaterial({ map: groundTexture(), vertexColors: true }));
  mesh.receiveShadow = true;
  return mesh;
}

// dark steel needs something to reflect: the painted room plus soft warm / cool panels
function makeEnvironment(renderer, skyMesh) {
  const env = new T.Scene();
  env.add(new T.Mesh(skyMesh.geometry, skyMesh.material));
  const floor = new T.Mesh(new T.CircleGeometry(WALL_R, 32), new T.MeshBasicMaterial({ color: 0x4a3216 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.5;
  env.add(floor);
  const panel = (az, el, w, h, color, k) => {
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(color).multiplyScalar(k), side: T.DoubleSide }));
    m.position.copy(dirFrom(az, el)).multiplyScalar(20);
    m.lookAt(0, 0, 0);
    env.add(m);
  };
  panel(70, 25, 9, 7, 0xffc080, 7);     // key
  panel(-115, 30, 14, 9, 0x8c98d8, 2);  // cool sky fill
  panel(180, 22, 24, 14, 0xf0d0c0, 2.6); // big soft bounce behind the player
  panel(125, 18, 6, 14, 0xffd0a8, 3);   // two upright strips that draw edges on the armour
  panel(-140, 18, 6, 14, 0xb8c0f0, 3);
  panel(10, 9, 14, 3, 0xff8840, 5);     // sunset strip
  const pmrem = new T.PMREMGenerator(renderer);
  const rt = pmrem.fromScene(env, 0.03, 0.1, 120);
  pmrem.dispose();
  return rt.texture;
}

// dark steel mostly shows what it reflects, so give the knight alone a stronger environment
// (scene.environment ignores envMapIntensity, hence the per-material envMap)
function boostReflections(root, envMap) {
  if (!root) return false;
  root.traverse((o) => {
    for (const m of o.isMesh ? [o.material].flat() : []) {
      if (!m.isMeshStandardMaterial) continue;
      Object.assign(m, { envMap, envMapIntensity: 3.0, needsUpdate: true });
      // any transmissive material (the sword's ruby) makes three.js draw the whole meadow a second time
      if (m.transmission > 0) m.transmission = 0;
    }
  });
  return true;
}

// pollen (points) and falling petals (instanced), animated wholly on the GPU
function makeParticles(treePos) {
  const group = new T.Group();
  const uniforms = { uTime: { value: 0 }, uCentre: { value: new T.Vector3() }, uTree: { value: treePos }, uScale: { value: 1 } };

  const N = 650, seeds = new Float32Array(N * 3);
  for (let i = 0; i < N * 3; i++) seeds[i] = Math.random();
  const pg = new T.BufferGeometry();
  pg.setAttribute('position', new T.BufferAttribute(seeds, 3));
  const pollen = new T.Points(pg, new T.ShaderMaterial({
    uniforms, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
    vertexShader: /* glsl */`
      uniform float uTime, uScale; uniform vec3 uCentre; varying float vA;
      void main() {
        const vec3 box = vec3(24.0, 3.6, 24.0);
        vec3 p = position * box + vec3(uTime * 0.28, sin(uTime * 0.4 + position.x * 40.0) * 0.25, uTime * 0.17);
        p.x = mod(p.x - uCentre.x, box.x) - box.x * 0.5 + uCentre.x;
        p.z = mod(p.z - uCentre.z, box.z) - box.z * 0.5 + uCentre.z;
        p.y += 0.15 + sin(uTime * 0.9 + position.z * 60.0) * 0.12;
        vec4 mv = viewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = min(uScale * (9.0 + 14.0 * position.y) / -mv.z, 7.0 * uScale);
        vA = (0.35 + 0.65 * pow(0.5 + 0.5 * sin(uTime * 1.7 + position.x * 90.0), 2.0)) * smoothstep(0.6, 2.0, -mv.z);
      }`,
    fragmentShader: /* glsl */`
      varying float vA;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        gl_FragColor = vec4(vec3(1.0, 0.72, 0.36) * 1.1, smoothstep(0.5, 0.05, d) * vA * 0.7);
      }`,
  }));
  pollen.frustumCulled = false;

  const M = 220, a = new Float32Array(M * 4);
  for (let i = 0; i < M * 4; i++) a[i] = Math.random();
  const petalGeo = new T.InstancedBufferGeometry();
  petalGeo.setAttribute('position', new T.Float32BufferAttribute(   // cupped oval, not a card
    [0, 0, -0.026, 0.013, 0.003, -0.012, 0.015, 0.005, 0.01, 0, 0.008, 0.027, -0.015, 0.005, 0.01, -0.013, 0.003, -0.012], 3));
  petalGeo.setIndex([0, 1, 5, 1, 4, 5, 1, 2, 4, 2, 3, 4]);
  petalGeo.setAttribute('aSeed', new T.InstancedBufferAttribute(a, 4));
  petalGeo.instanceCount = M;
  const petals = new T.Mesh(petalGeo, new T.ShaderMaterial({
    uniforms, side: T.DoubleSide,
    vertexShader: /* glsl */`
      uniform float uTime; uniform vec3 uCentre, uTree; attribute vec4 aSeed; varying vec3 vC;
      vec3 rot(vec3 p, float a, float b) {
        p.yz = mat2(cos(a), sin(a), -sin(a), cos(a)) * p.yz;
        p.xz = mat2(cos(b), sin(b), -sin(b), cos(b)) * p.xz;
        return p;
      }
      void main() {
        float t = uTime * (0.6 + aSeed.w * 0.6);
        float fall = fract(aSeed.y - t * 0.07);
        vec3 c;
        if (gl_InstanceID < 90) {            // leaves shed from the tree
          c = uTree + vec3((aSeed.x - 0.5) * 9.0 + (1.0 - fall) * 2.0, 0.1 + fall * 4.6, (aSeed.z - 0.5) * 9.0 + (1.0 - fall) * 1.3);
          vC = mix(vec3(0.3, 0.08, 0.015), vec3(0.55, 0.26, 0.03), aSeed.w);
        } else {                             // meadow petals on the breeze
          vec2 p = (aSeed.xz * 28.0 + vec2(uTime * 0.55, uTime * 0.36));
          c.xz = mod(p - uCentre.xz, 28.0) - 14.0 + uCentre.xz;
          c.y = 0.15 + fall * 2.6;
          vC = mix(vec3(0.85, 0.16, 0.3), vec3(0.95, 0.62, 0.55), step(0.55, aSeed.w));
        }
        c.x += sin(t * 2.0 + aSeed.x * 20.0) * 0.25;
        c.z += cos(t * 1.6 + aSeed.z * 20.0) * 0.25;
        float near = smoothstep(1.5, 4.0, distance(c, cameraPosition));   // never a big flake in the lens
        vec3 p = c + rot(position, t * 3.0 + aSeed.x * 6.28, t * 1.7 + aSeed.z * 6.28) * near;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: 'varying vec3 vC; void main() { gl_FragColor = vec4(vC * 1.1, 1.0); }',
  }));
  petals.frustumCulled = false;

  group.add(pollen, petals);
  return { group, uniforms };
}

export async function createWorld({ THREE, scene, renderer, loader }) {
  const [backdrop, oldTree] = await Promise.all([
    new T.TextureLoader().loadAsync(ASSET('../assets/backdrop_wall.jpg')),
    createTree(loader),
  ]);
  const { tree, clearing } = oldTree;
  const treePosition = tree.position;

  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1;
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.25);
  renderer.setPixelRatio(pixelRatio);

  backdrop.colorSpace = T.SRGBColorSpace;
  backdrop.wrapS = T.RepeatWrapping;
  backdrop.generateMipmaps = false;               // atan() seam would otherwise pick the smallest mip
  backdrop.minFilter = T.LinearFilter;

  const haze = new T.Color().setRGB(0.36, 0.17, 0.13);
  scene.fog = new T.Fog(haze, 15, 68);
  scene.background = haze;

  const profile = [[WALL_R, TEX_Y0], [WALL_R, TEX_Y1], [WALL_R * 0.93, 40], [WALL_R * 0.7, 49], [WALL_R * 0.38, 55], [0.01, 57]];
  const sky = new T.Mesh(new T.LatheGeometry(profile.map(([x, y]) => new T.Vector2(x, y)), 128), skyMaterial(backdrop, haze));
  scene.add(sky, makeGround());

  scene.environment = makeEnvironment(renderer, sky);
  scene.environmentIntensity = 1.15;

  // --- lights
  const sunDir = dirFrom(68, 27);
  const sun = new T.DirectionalLight(0xffc083, 3.3);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  const S = 14;
  Object.assign(sun.shadow.camera, { left: -S, right: S, top: S, bottom: -S, near: 5, far: 75 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.025;
  sun.shadow.radius = 3;
  const rim = new T.DirectionalLight(0xff8448, 1.6);   // from the painted sunset
  rim.position.copy(dirFrom(22, 16));
  const fill = new T.DirectionalLight(0xe4c4c0, 1.7); // follows the camera (see render) so the side we look at is never black
    const hemi = new T.HemisphereLight(0x9c92c8, 0x80683a, 1.45);
  scene.add(sun, sun.target, rim, fill, fill.target, hemi);

  scene.add(oldTree.group);
  boostReflections(oldTree.group.getObjectByName('LeaningWeapons'), scene.environment);

  const sunTint = new T.Color(1.0, 0.62, 0.3);
  const foliage = createFoliage({ scene, terrainHeight, clearing, sunDir: dirFrom(30, 10), sunColor: sunTint });

  const particles = makeParticles(treePosition);
  scene.add(particles.group);

  // --- post
  const size = renderer.getSize(new T.Vector2());
  const target = new T.WebGLRenderTarget(size.x * pixelRatio, size.y * pixelRatio, { type: T.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const renderPass = new RenderPass(scene, null);
  const bloom = new UnrealBloomPass(size.clone(), 0.2, 0.55, 1.25);
  composer.addPass(renderPass);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  function resize(width, height) {
    renderer.setPixelRatio(pixelRatio);
    composer.setPixelRatio(pixelRatio);
    composer.setSize(width, height);
    particles.uniforms.uScale.value = (height * pixelRatio) / 900;
  }
  resize(size.x, size.y);

  const texel = (S * 2) / sun.shadow.mapSize.x;
  const right = new T.Vector3().crossVectors(new T.Vector3(0, 1, 0), sunDir).normalize();
  const up = new T.Vector3().crossVectors(sunDir, right);
  const snapped = new T.Vector3();

  function update(dt, elapsed, playerPosition, playerSpeed = 0) {
    oldTree.update(elapsed);
    foliage.update(dt, elapsed, playerPosition, playerSpeed);
    fill.target.position.copy(playerPosition);
    particles.uniforms.uTime.value = elapsed;
    particles.uniforms.uCentre.value.copy(playerPosition);
    // shadow box follows the player, snapped to shadow texels so edges do not crawl
    snapped.set(0, 0, 0)
      .addScaledVector(right, Math.round(playerPosition.dot(right) / texel) * texel)
      .addScaledVector(up, Math.round(playerPosition.dot(up) / texel) * texel)
      .addScaledVector(sunDir, playerPosition.dot(sunDir));
    sun.target.position.copy(snapped);
    sun.position.copy(snapped).addScaledVector(sunDir, 35);
  }
  let knightLit = false;
  update(0, 0, new T.Vector3(), 0);

  return {
    update,
    render(camera) {
      if (!knightLit) knightLit = boostReflections(scene.getObjectByName('Knight'), scene.environment);
      // from just off the camera's shoulder, a little above
      fill.position.set(camera.position.x - fill.target.position.x, 0, camera.position.z - fill.target.position.z)
        .normalize().applyAxisAngle(Y_UP, 0.45).setY(0.5).add(fill.target.position);
      renderPass.camera = camera;
      composer.render();
    },
    resize,
    bounds: { minX: -13, maxX: 13, minZ: -13, maxZ: 13 },
    tree,
  };
}
