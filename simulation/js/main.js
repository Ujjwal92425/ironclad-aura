// Renderer, camera, input and the frame loop.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { createKnight, dampAngle } from './character.js';
import { createWorld } from './world.js';
import { cameraDistance, CAMERA_BOXES } from './town/collision.js';
import { BENCHES, heightAt } from './town/layout.js';
import { showError, progress, loaded, setPrompt, bindControls, showTime, showMute } from './hud.js';

const CAM = { yaw: 0, pitch: 0.16, dist: 3.4 };
const CAM_MIN_HEIGHT = 0.9;    // above the grass tips and the bridge deck
const LOOK_HEIGHT = 1.45;
const TIGHT = 1.4;             // less room than this behind him and the view swings round to an open side
const SWINGS = [0.5, -0.5, 1, -1, 1.5, -1.5, 2, -2];

async function start() {
  const renderer = new THREE.WebGLRenderer({ powerPreference: 'high-performance' }); // world's composer does the MSAA
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  document.body.prepend(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 1500);

  THREE.DefaultLoadingManager.onProgress = (url, done, total) => progress(done / Math.max(total, 4));
  const loader = new GLTFLoader();
  loader.setDRACOLoader(new DRACOLoader().setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/'));

  const [world, knight] = await Promise.all([
    createWorld({ THREE, scene, renderer, loader }),
    createKnight(loader, scene),
  ]);
  world.resize(innerWidth, innerHeight);

  // ---------- camera ----------
  const cam = { ...CAM, smoothDist: CAM.dist, clear: CAM.dist, seatYaw: null, swing: 0, target: new THREE.Vector3() };
  const goal = new THREE.Vector3(), dir = new THREE.Vector3();
  const resetCamera = () => {
    Object.assign(cam, CAM, { smoothDist: CAM.dist, clear: CAM.dist, seatYaw: null, swing: 0 });
    cam.target.set(knight.position.x, LOOK_HEIGHT, knight.position.z);
  };
  resetCamera();

  // the camera goes in front of tree trunks as it does of houses
  const cameraBoxes = CAMERA_BOXES.concat(world.colliders().filter((c) => c.tall)
    .map((c) => ({ minX: c.x - c.r, maxX: c.x + c.r, minZ: c.z - c.r, maxZ: c.z + c.r, height: 5, margin: 0.2 })));

  function updateCamera(dt) {
    if (cam.seatYaw !== null) cam.yaw = dampAngle(cam.yaw, cam.seatYaw, 2.5, dt); // show him seated, not what is behind him
    const low = knight.seated && knight.state !== 'standUp';
    goal.set(knight.position.x, knight.position.y + (low ? 0.85 : LOOK_HEIGHT), knight.position.z);
    cam.target.lerp(goal, 1 - Math.exp(-9 * dt));
    const want = cam.seatYaw !== null ? Math.min(cam.dist, 3.2) : cam.dist;
    cam.smoothDist += (want - cam.smoothDist) * (1 - Math.exp(-10 * dt));

    const aim = (yaw) => dir.set(Math.sin(yaw) * Math.cos(cam.pitch), Math.sin(cam.pitch), Math.cos(yaw) * Math.cos(cam.pitch));
    const room = (yaw) => cameraDistance(cam.target, aim(yaw), cam.smoothDist, cameraBoxes);
    // his back to a wall: look along it instead (cam.yaw, and so the move keys, stay as they were)
    const swing = room(cam.yaw) < TIGHT ? SWINGS.find((o) => room(cam.yaw + o) >= TIGHT) ?? 0 : 0;
    cam.swing += (swing - cam.swing) * (1 - Math.exp(-6 * dt));
    aim(cam.yaw + cam.swing);
    // pull in at once rather than pass through a house, ease back out
    const hit = cameraDistance(cam.target, dir, cam.smoothDist, cameraBoxes);
    cam.clear = hit < cam.clear ? hit : cam.clear + (hit - cam.clear) * (1 - Math.exp(-4 * dt));
    const d = Math.max(cam.clear, 0.05);
    camera.position.copy(cam.target).addScaledVector(dir, d);
    // and where no side is open, look down over his shoulder
    camera.position.y += Math.max(0, 1.2 - d) * 0.7;   // low enough to stay under the eaves
    camera.position.y = Math.max(camera.position.y, heightAt(camera.position.x, camera.position.z) + CAM_MIN_HEIGHT);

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

  // ---------- using things ----------
  // everything E can do from here; the nearest wins
  function usable() {
    if (knight.state === 'sit') return { label: 'Stand up', onUse: () => knight.stand() };
    if (knight.state !== 'loco' && knight.state !== 'hands') return null;
    const sit = (seat, yaw) => () => { if (knight.sit(seat)) cam.seatYaw = yaw; };
    const tree = world.tree.position;
    const list = [...world.interactables, {
      x: tree.x, z: tree.z, radius: knight.treeReach(world), label: 'Sit under the tree',
      onUse: sit(knight.treeSeat(world), world.tree.sitYaw + 0.55),
    }];
    if (knight.hasBench) {
      const people = world.dynamicColliders();
      for (const bench of BENCHES) {
        if (people.some((p) => Math.hypot(p.x - bench.x, p.z - bench.z) < 0.9)) continue;   // taken
        list.push({ x: bench.x, z: bench.z, radius: 1.9, label: 'Sit on the bench', onUse: sit(knight.benchSeat(bench), bench.yaw + 0.6) });
      }
    }
    let best = null, bestD = Infinity;
    for (const it of list) {
      const d = Math.hypot(it.x - knight.position.x, it.z - knight.position.z);
      if (d <= it.radius && d < bestD) { best = it; bestD = d; }
    }
    return best;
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
    if (name === 'use') {
      try {
        usable()?.onUse();
      } catch (err) {
        console.warn('interaction failed:', err);
      }
      return;
    }
    knight.act(name);
  }
  const hold = (name, source, down) => held[name][down ? 'add' : 'delete'](source);

  const stick = bindControls({
    onAction: action,
    onHold: (name, down) => hold(name, 'button', down),
    onHour: (h) => world.setHour(h),
    onMute: () => showMute(world.sound?.toggle()),
  });

  const KEY_ACTIONS = { KeyE: 'use', KeyF: 'attack', KeyH: 'hands', KeyR: 'reset' };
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
    cam.seatYaw = null;
    cam.yaw -= dx * 0.005;
    cam.pitch = THREE.MathUtils.clamp(cam.pitch + dy * 0.004, -0.1, 1.15);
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
    cam.dist = THREE.MathUtils.clamp(cam.dist * Math.exp(e.deltaY * 0.001), 1.6, 8);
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
    if (!knight.seated && knight.state !== 'toSit') cam.seatYaw = null;
    updateCamera(dt);
    world.update(dt, elapsed, knight.position, knight.speed, camera);
    world.render(camera);

    const can = usable()?.label;
    setPrompt(can ? `Press E to ${can[0].toLowerCase()}${can.slice(1)}` : '');
    showTime(world.time.hour);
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
