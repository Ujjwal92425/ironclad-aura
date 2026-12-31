// Composes the town: the old tree and meadow live here, everything else is a module in js/town/ that
// may be missing or broken without taking the rest down.
import * as T from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createFoliage } from './foliage.js';
import { createTree } from './tree.js';
import * as layout from './town/layout.js';
import { HOUSE_BOXES, WATER_BOXES } from './town/collision.js';
import { BODY_RADIUS } from './character.js';

// sky first (lights, fog, environment map); the rest load together
const MODULES = ['sky', 'ground', 'canal', 'lamps', 'houses', 'nature', 'props', 'stones', 'ambient', 'people', 'sound'];
const smooth = T.MathUtils.smoothstep;

// dark steel mostly shows what it reflects, so give the knight alone a stronger environment
// (scene.environment ignores envMapIntensity, hence the per-material envMap)
function boostReflections(root, envMap) {
  if (!root) return false;
  root.traverse((o) => {
    for (const m of o.isMesh ? [o.material].flat() : []) {
      if (!m.isMeshStandardMaterial) continue;
      Object.assign(m, { envMap, envMapIntensity: 2.2, needsUpdate: true });
      // any transmissive material (the sword's ruby) makes three.js draw the whole meadow a second time
      if (m.transmission > 0) m.transmission = 0;
    }
  });
  return true;
}

// pollen (points) and falling petals (instanced), animated wholly on the GPU
function makeParticles(treePos) {
  const group = new T.Group();
  const uniforms = { uTime: { value: 0 }, uCentre: { value: new T.Vector3() }, uTree: { value: treePos }, uScale: { value: 1 }, uDay: { value: 1 } };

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
      uniform float uDay; varying float vA;
      void main() {
        float d = length(gl_PointCoord - 0.5);
        gl_FragColor = vec4(vec3(1.0, 0.72, 0.36) * 1.1, smoothstep(0.5, 0.05, d) * vA * 0.7 * uDay);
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
    fragmentShader: 'uniform float uDay; varying vec3 vC; void main() { gl_FragColor = vec4(vC * (0.1 + uDay), 1.0); }',
  }));
  petals.frustumCulled = false;

  group.add(pollen, petals);
  return { group, uniforms };
}

// stand-in lights for when sky.js is not there
function fallbackSky(scene, renderer) {
  const sun = new T.DirectionalLight(0xffc88a, 3), hemi = new T.HemisphereLight(0xaab4e0, 0x80683a, 1.6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 5, far: 75 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.025;
  scene.add(sun, sun.target, hemi);
  const day = new T.Color(0x9fb4c8), dark = new T.Color(0x0a0e1a);
  scene.background = day.clone();
  scene.fog = new T.Fog(day.clone(), 30, 110);
  const pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  const time = { hour: 17, night: 0, sunDir: new T.Vector3(0.7, 0.45, 0.4).normalize() };
  function setHour(h) {
    time.hour = ((h % 24) + 24) % 24;
    time.night = 1 - smooth(time.hour, 5, 7) * (1 - smooth(time.hour, 18, 20));
    sun.intensity = 3 * (1 - time.night) + 0.25;
    hemi.intensity = 1.6 * (1 - time.night) + 0.35;
    scene.environmentIntensity = 0.6 * (1 - time.night) + 0.12;
    scene.background.copy(day).lerp(dark, time.night);
    scene.fog.color.copy(scene.background);
  }
  setHour(time.hour);
  return {
    time,
    setHour,
    update(dt, ctx) {
      sun.target.position.copy(ctx.playerPosition);
      sun.position.copy(ctx.playerPosition).addScaledVector(time.sunDir, 35);
    },
  };
}

// plain stand-ins so the knight never walks on nothing while ground.js or canal.js is missing
function fallbackGround(scene, needGround, needCanal) {
  const { BOUNDS: B, CANAL: C, BRIDGE } = layout;
  const strip = (minZ, maxZ, y, color) => {
    const m = new T.Mesh(new T.PlaneGeometry(B.maxX - B.minX + 20, maxZ - minZ), new T.MeshStandardMaterial({ color, roughness: 1 }));
    m.rotation.x = -Math.PI / 2;
    m.position.set((B.minX + B.maxX) / 2, y, (minZ + maxZ) / 2);
    m.receiveShadow = true;
    scene.add(m);
  };
  if (needGround) {
    strip(B.minZ - 10, C.minZ, -0.03, 0x6b6248);
    strip(C.maxZ, B.maxZ + 10, -0.03, 0x6b6248);
  }
  if (needCanal) {
    strip(C.minZ, C.maxZ, C.waterY, 0x1c3440);
    const length = BRIDGE.maxZ - BRIDGE.minZ, mid = (BRIDGE.minZ + BRIDGE.maxZ) / 2;
    const geo = new T.PlaneGeometry(BRIDGE.width, length, 1, 32).rotateX(-Math.PI / 2).translate(BRIDGE.x, 0, mid);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, layout.heightAt(BRIDGE.x, p.getZ(i)) - 0.01);
    geo.computeVertexNormals();
    scene.add(new T.Mesh(geo, new T.MeshStandardMaterial({ color: 0x8a8378, roughness: 1, side: T.DoubleSide })));
  }
}

export async function createWorld({ THREE, scene, renderer, loader }) {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.25);
  renderer.setPixelRatio(pixelRatio);

  const args = { THREE, scene, renderer, loader, layout };
  async function load(name) {
    try {
      const module = await import(`./town/${name}.js`);
      return { name, api: await module.create(args) || {}, broken: new Set() };
    } catch (err) {
      console.warn(`town module "${name}" is off:`, err);
      return null;
    }
  }
  // a module that throws while running is switched off for that hook only
  function call(m, hook, ...params) {
    if (!m?.api[hook] || m.broken.has(hook)) return undefined;
    try {
      return m.api[hook](...params);
    } catch (err) {
      m.broken.add(hook);
      console.warn(`town module "${m.name}": ${hook}() failed and is off`, err);
      return undefined;
    }
  }

  const treeLoad = createTree(loader);
  const sky = await load('sky');
  const mods = [sky, ...await Promise.all(MODULES.slice(1).map(load))].filter(Boolean);
  const has = (name) => mods.some((m) => m.name === name);
  if (!sky) mods.unshift({ name: 'fallback sky', api: fallbackSky(scene, renderer), broken: new Set() });
  const lightSource = mods[0];
  const chimneys = mods.find((m) => m.name === 'houses')?.api.chimneys ?? [];   // world positions, for smoke
  fallbackGround(scene, !has('ground'), !has('canal'));
  const spare = { hour: 17, night: 0, sunDir: new T.Vector3(0.7, 0.45, 0.4).normalize() };
  const time = () => lightSource.api.time ?? spare;

  const oldTree = await treeLoad;
  const { tree, clearing } = oldTree;
  scene.add(oldTree.group);
  const leaves = [];
  oldTree.group.traverse((o) => { if (o.material?.emissiveMap) leaves.push([o.material, o.material.emissiveIntensity]); });

  const sunDir = new T.Vector3(), sunColor = new T.Color(), gold = new T.Color(1, 0.62, 0.3);
  const foliage = createFoliage({ scene, terrainHeight: () => 0, clearing, sunDir, sunColor });
  const particles = makeParticles(tree.position);
  scene.add(particles.group);

  // at night a soft lamp on the camera's side of the knight, so he stays readable
  const knightLight = new T.PointLight(0xffdcb8, 0, 7, 1.6);
  scene.add(knightLight);

  // --- post
  const size = renderer.getSize(new T.Vector2());
  const target = new T.WebGLRenderTarget(size.x * pixelRatio, size.y * pixelRatio, { type: T.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const renderPass = new RenderPass(scene, null);
  const bloom = new UnrealBloomPass(size.clone(), 0.2, 0.55, 1.25);
  composer.addPass(renderPass);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  let scale = pixelRatio, frameMs = 16.7, lastFrame = 0, settle = 5;
  function resize(width, height) {
    renderer.setPixelRatio(scale);
    composer.setPixelRatio(scale);
    composer.setSize(width, height);
    particles.uniforms.uScale.value = (height * scale) / 900;
    for (const m of mods) call(m, 'resize', width, height);
  }
  // on a slow GPU (or on battery) render fewer pixels
  // ponytail: only steps down, a reload restores full sharpness; add stepping up if people ask for it
  function adapt() {
    const now = performance.now(), ms = now - lastFrame;
    lastFrame = now;
    if (ms > 200) return;                             // hidden tab or first frame
    frameMs += (ms - frameMs) * 0.05;
    settle -= ms / 1000;
    const floor = Math.min(0.85, pixelRatio);
    if (settle > 0 || frameMs < 19 || scale <= floor) return;
    scale = Math.max(floor, scale - 0.2);
    settle = 3;
    resize(window.innerWidth, window.innerHeight);
  }

  // static and moving solids, gathered fresh so a module may change its own list at any time
  const { sitPosition: seat, position: trunk } = tree;
  const trunkDist = Math.min(tree.trunkRadius + 0.18, Math.hypot(seat.x - trunk.x, seat.z - trunk.z) - 0.01);
  const fixed = [...HOUSE_BOXES, ...WATER_BOXES, { x: trunk.x, z: trunk.z, r: trunkDist - BODY_RADIUS }];
  const moving = () => mods.flatMap((m) => call(m, 'dynamicColliders') ?? []);
  const colliders = () => fixed.concat(mods.flatMap((m) => m.api.colliders ?? []), moving());

  const spareCamera = new T.PerspectiveCamera();
  const ctx = { dt: 0, elapsed: 0, camera: spareCamera, playerPosition: new T.Vector3(), playerSpeed: 0, time: spare, chimneys };

  function update(dt, elapsed, playerPosition, playerSpeed = 0, camera = spareCamera) {
    Object.assign(ctx, { dt, elapsed, camera, playerSpeed, time: time() });
    ctx.playerPosition.copy(playerPosition);
    for (const m of mods) {
      call(m, 'update', dt, ctx);
      ctx.time = time();                            // the sky runs first and moves the clock
    }
    const { night, sunDir: sun } = ctx.time;
    oldTree.update(elapsed);
    foliage.update(dt, elapsed, playerPosition, playerSpeed);
    sunDir.copy(sun);
    if (ctx.time.sunColor) sunColor.copy(ctx.time.sunColor);
    else sunColor.copy(gold).multiplyScalar(1 - night);
    for (const [material, glow] of leaves) material.emissiveIntensity = glow * (1 - night);
    particles.uniforms.uTime.value = elapsed;
    particles.uniforms.uCentre.value.copy(playerPosition);
    particles.uniforms.uDay.value = 1 - night;
    bloom.strength = 0.18 + 0.3 * night;
    bloom.threshold = 1.25 - 0.3 * night;
    knightLight.intensity = 14 * night;
  }

  let litEnv = null;
  const offset = new T.Vector3();
  function render(camera) {
    adapt();
    // the sky swaps the environment map as the hours pass
    if (scene.environment !== litEnv && boostReflections(scene.getObjectByName('Knight'), scene.environment)) {
      litEnv = scene.environment;
      boostReflections(oldTree.group.getObjectByName('LeaningWeapons'), litEnv);
    }
    offset.copy(camera.position).sub(ctx.playerPosition).setY(0).normalize().multiplyScalar(1.6);
    knightLight.position.copy(ctx.playerPosition).add(offset).y += 2.3;
    for (const m of mods) call(m, 'render', camera);
    renderPass.camera = camera;
    composer.render();
  }

  resize(size.x, size.y);
  update(0, 0, new T.Vector3());

  return {
    update,
    render,
    resize,
    tree,
    bounds: layout.BOUNDS,
    colliders,
    dynamicColliders: moving,
    get interactables() { return mods.flatMap((m) => m.api.interactables ?? []); },
    get time() { return time(); },
    setHour(h) { for (const m of mods) call(m, 'setHour', h); },
    sound: mods.find((m) => m.name === 'sound')?.api.sound,
    modules: mods.map((m) => m.name),
  };
}
