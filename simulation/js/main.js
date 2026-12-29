// Renderer, camera, input and the frame loop.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { createKnight, dampAngle } from './character.js';
import { createWorld } from './world.js';
import { showError, progress, loaded, setPrompt, bindControls } from './hud.js';

const CAM_WALL_MARGIN = 4;     // how far past the walkable bounds the camera may go (still well inside the walls)
const CAM_MIN_HEIGHT = 0.95;   // above the grass tips and the terrain that rises toward the walls

async function start() {
  const renderer = new THREE.WebGLRenderer({ powerPreference: 'high-performance' }); // world's composer does the MSAA
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  document.body.prepend(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 500);

  THREE.DefaultLoadingManager.onProgress = (url, done, total) => progress(done / Math.max(total, 4));
  const loader = new GLTFLoader();
  loader.setDRACOLoader(new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/'));

  const [world, knight] = await Promise.all([
    createWorld({ THREE, scene, renderer, loader }),
    createKnight(loader, scene),
  ]);
  world.resize(innerWidth, innerHeight);

  // ---------- camera ----------
  const cam = { yaw: 0, pitch: 0.2, dist: 4.2, smoothDist: 4.2, frameSeat: false, target: new THREE.Vector3() };
  const goal = new THREE.Vector3();
  const resetCamera = () => {
    Object.assign(cam, { yaw: 0, pitch: 0.2, dist: 4.2, smoothDist: 4.2, frameSeat: false });
    cam.target.set(knight.position.x, 1.35, knight.position.z);
  };
  resetCamera();

  function updateCamera(dt) {
    if (cam.frameSeat) cam.yaw = dampAngle(cam.yaw, world.tree.sitYaw + 0.55, 2.5, dt); // show him seated, not the trunk
    goal.set(knight.position.x, knight.seated && knight.state !== 'standUp' ? 0.8 : 1.35, knight.position.z);
    cam.target.lerp(goal, 1 - Math.exp(-9 * dt));
    const want = cam.frameSeat ? Math.min(cam.dist, 3.2) : cam.dist; // closer while he rests
    cam.smoothDist += (want - cam.smoothDist) * (1 - Math.exp(-10 * dt));

    const dx = Math.sin(cam.yaw) * Math.cos(cam.pitch);
    const dy = Math.sin(cam.pitch);
    const dz = Math.cos(cam.yaw) * Math.cos(cam.pitch);
    // pull in rather than pass through a wall
    const b = world.bounds;
    let d = cam.smoothDist;
    if (dx) d = Math.min(d, ((dx > 0 ? b.maxX + CAM_WALL_MARGIN : b.minX - CAM_WALL_MARGIN) - cam.target.x) / dx);
    if (dz) d = Math.min(d, ((dz > 0 ? b.maxZ + CAM_WALL_MARGIN : b.minZ - CAM_WALL_MARGIN) - cam.target.z) / dz);
    d = Math.max(d, 0.7);
    camera.position.set(cam.target.x + dx * d, Math.max(CAM_MIN_HEIGHT, cam.target.y + dy * d), cam.target.z + dz * d);

    // and keep it out of the trunk
    const t = world.tree.position;
    const min = world.tree.trunkRadius + 0.25;
    const px = camera.position.x - t.x;
    const pz = camera.position.z - t.z;
    const r = Math.hypot(px, pz);
    if (r < min && r > 1e-3 && camera.position.y < 3) {
      camera.position.x = t.x + (px / r) * min;
      camera.position.z = t.z + (pz / r) * min;
    }
    camera.lookAt(cam.target);
  }

  // ---------- input ----------
  const keys = new Set();
  const held = { block: new Set(), run: new Set() };

  function action(name) {
    if (name === 'reset') {
      knight.reset();
      resetCamera();
      return;
    }
    const before = knight.state;
    knight.act(name, world);
    if (name === 'sit' && knight.state === 'toSit' && before !== 'toSit') cam.frameSeat = true;
  }
  const hold = (name, source, down) => held[name][down ? 'add' : 'delete'](source);

  const stick = bindControls({ onAction: action, onHold: (name, down) => hold(name, 'button', down) });

  const KEY_ACTIONS = { KeyE: 'sit', KeyF: 'attack', KeyH: 'hands', KeyR: 'reset' };
  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.code.startsWith('Arrow')) e.preventDefault();
    keys.add(e.code);
    if (e.repeat) return;
    if (KEY_ACTIONS[e.code]) action(KEY_ACTIONS[e.code]);
    if (e.code === 'KeyQ') hold('block', 'key', true);
  });
  addEventListener('keyup', (e) => {
    keys.delete(e.code);
    if (e.code === 'KeyQ') hold('block', 'key', false);
  });
  addEventListener('blur', () => {
    keys.clear();
    held.block.clear();
    held.run.clear();
  });

  const canvas = renderer.domElement;
  const pointers = new Map(); // id -> { x, y, travel, time, button }
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetic events have no active pointer */ }
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, travel: 0, time: e.timeStamp, button: e.button });
    if (e.button === 2) hold('block', 'mouse', true);
  });
  canvas.addEventListener('pointermove', (e) => {
    const p = pointers.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p.x;
    const dy = e.clientY - p.y;
    p.x = e.clientX;
    p.y = e.clientY;
    p.travel += Math.abs(dx) + Math.abs(dy);
    if (p.travel < 6) return;
    cam.frameSeat = false;
    cam.yaw -= dx * 0.005;
    cam.pitch = THREE.MathUtils.clamp(cam.pitch + dy * 0.004, -0.05, 1.15);
  });
  const release = (e) => {
    const p = pointers.get(e.pointerId);
    if (!p) return;
    pointers.delete(e.pointerId);
    if (p.button === 2) hold('block', 'mouse', false);
    if (e.type === 'pointerup' && p.button === 0 && e.pointerType === 'mouse' && p.travel < 6 && e.timeStamp - p.time < 400) {
      action('attack');
    }
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    cam.dist = THREE.MathUtils.clamp(cam.dist * Math.exp(e.deltaY * 0.001), 1.8, 7);
  }, { passive: false });

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    world.resize(innerWidth, innerHeight);
  });

  // ---------- loop ----------
  const move = { x: 0, z: 0 };
  const axis = (plus, minus) => (plus.some((c) => keys.has(c)) ? 1 : 0) - (minus.some((c) => keys.has(c)) ? 1 : 0);
  let elapsed = 0;
  let fps = 60;

  function frame(dt) {
    elapsed += dt;
    // camera-relative movement
    let ix = axis(['KeyD', 'ArrowRight'], ['KeyA', 'ArrowLeft']) + stick.x;
    let iz = axis(['KeyW', 'ArrowUp'], ['KeyS', 'ArrowDown']) - stick.y;
    const len = Math.hypot(ix, iz);
    if (len > 1) { ix /= len; iz /= len; }
    const s = Math.sin(cam.yaw);
    const c = Math.cos(cam.yaw);
    move.x = ix * c - iz * s;
    move.z = -ix * s - iz * c;
    const run = keys.has('ShiftLeft') || keys.has('ShiftRight') || held.run.size > 0 || Math.hypot(stick.x, stick.y) > 0.95;

    knight.blocking = held.block.size > 0;
    knight.update(dt, move, run, world);
    if (!knight.seated && knight.state !== 'toSit') cam.frameSeat = false;
    updateCamera(dt);
    world.update(dt, elapsed, knight.position, knight.speed);
    world.render(camera);

    if (knight.state === 'sit') setPrompt('Press E to stand');
    else if (knight.state === 'loco' && knight.nearTree(world)) setPrompt('Press E to sit');
    else setPrompt('');
  }

  const clock = new THREE.Clock();
  renderer.setAnimationLoop(() => {
    const dt = clock.getDelta();
    if (dt > 0) fps += (1 / dt - fps) * 0.05;
    frame(Math.min(dt, 0.05));
  });
  loaded();

  // test / debug handle
  window.__game = {
    knight, world, camera, cam, renderer, scene, action,
    get position() { return knight.position.toArray(); },
    get clip() { return knight.clip; },
    get state() { return knight.state; },
    get fps() { return Math.round(fps); },
    step(seconds) { for (let t = 0; t < seconds; t += 1 / 60) frame(1 / 60); }, // works even if the tab is throttled
  };
}

start().catch((err) => showError(err, 'The scene could not be loaded'));
addEventListener('error', (e) => showError(e.error || e.message));
addEventListener('unhandledrejection', (e) => showError(e.reason));
