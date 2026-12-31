// The knight: model loading, animation blending and the movement / action state machine.
import * as THREE from 'three';
import { heightAt } from './town/layout.js';
import { resolve, overlap } from './town/collision.js';

// overridden by assets/knight.json, written together with the model
const DEFAULTS = {
  walkSpeed: 1.4,         // m/s the Walk clip's stride is authored for
  runSpeed: 4.0,          // m/s the Run clip's stride is authored for
  sitDownHandoff: 0.5,    // s into SitDown when the weapons leave his hands for the trunk
  standUpHandoff: 2.0,    // s into StandUp when he takes them back
  benchSeatBack: 0.35,    // m from the standing spot back to the bench seat
};
export const BODY_RADIUS = 0.3;
const SIT_REACH = 1.8;              // minimum distance from trunk centre at which "sit" is offered
const ONCE = ['SitDown', 'StandUp', 'BenchSit', 'BenchStand', 'Attack', 'Block', 'Hands'];
const BENCH_CLIPS = ['BenchSit', 'BenchIdle', 'BenchStand'];
const SEATED = ['sitDown', 'sit', 'standUp'];
const FADE = { Idle: 0.25, Walk: 0.22, Run: 0.22, SitDown: 0.25, SitIdle: 0.15, StandUp: 0.15, Attack: 0.12, Block: 0.15, Hands: 0.3,
  BenchSit: 0.25, BenchIdle: 0.15, BenchStand: 0.15 };
// which clips each kind of seat plays
const SEAT_CLIPS = { tree: ['SitDown', 'SitIdle', 'StandUp'], bench: BENCH_CLIPS };

const wrapAngle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export const dampAngle = (from, to, rate, dt) => from + wrapAngle(to - from) * (1 - Math.exp(-rate * dt));

async function exists(url) {
  return (await fetch(url, { method: 'HEAD' })).ok;
}

// Fill in clips the older fallback model does not have.
function clipTable(animations) {
  const c = Object.fromEntries(animations.map((a) => [a.name, a]));
  const reversed = new Set();
  const copy = (name, src) => {
    if (c[name] || !src) return;
    c[name] = src.clone();
    c[name].name = name;
  };
  const sit = c.Sit_L_Tree;               // 30 fps, fully seated at frame 75
  if (sit && !c.SitDown) c.SitDown = THREE.AnimationUtils.subclip(sit, 'SitDown', 0, 76, 30);
  if (sit && !c.SitIdle) c.SitIdle = THREE.AnimationUtils.subclip(sit, 'SitIdle', 75, 136, 30);
  copy('Idle', c.Wind || animations[0]);
  copy('Walk', c.Idle);
  copy('Run', c.Walk);
  copy('Attack', c.Hands || c.Idle);
  copy('Block', c.Idle);
  copy('Hands', c.Idle);
  copy('SitDown', c.Idle);
  copy('SitIdle', c.Idle);
  if (!c.StandUp) {
    copy('StandUp', c.SitDown);
    reversed.add('StandUp');
  }
  return { clips: c, reversed };
}

export async function createKnight(loader, scene) {
  const own = './assets/knight.glb';
  const url = (await exists(own)) ? own : '../models/knight/final/medieval_knight_draco.glb';
  const [gltf, info] = await Promise.all([
    loader.loadAsync(url),
    fetch('./assets/knight.json').then((r) => (r.ok ? r.json() : {})),
  ]);
  const { walkSpeed, runSpeed, sitDownHandoff, standUpHandoff, benchSeatBack } = { ...DEFAULTS, ...info };

  const root = new THREE.Group();
  root.name = 'Knight';
  root.add(gltf.scene);
  scene.add(root);

  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    o.frustumCulled = false;   // skinned bounds are the bind pose, not the current one
    for (const m of [o.material].flat()) {
      if (m.alphaTest > 0 || m.transparent) m.side = THREE.DoubleSide;
    }
  });
  const props = ['Prop_Sword', 'Prop_Shield'].map((n) => gltf.scene.getObjectByName(n)).filter(Boolean);

  const { clips, reversed } = clipTable(gltf.animations);
  const mixer = new THREE.AnimationMixer(root);
  const actions = {};
  for (const name of Object.keys(FADE)) {
    if (!clips[name]) continue;                      // the bench clips are optional
    const a = mixer.clipAction(clips[name]);
    if (ONCE.includes(name)) {
      a.setLoop(THREE.LoopOnce, 1);
      a.clampWhenFinished = true;
    }
    a.userData = { name, w: 0 };
    actions[name] = a;
  }
  if (!gltf.animations.some((a) => a.name === 'SitIdle')) actions.SitIdle.setLoop(THREE.LoopPingPong, Infinity);

  let current = null;
  function play(name, restart = false) {
    const a = actions[name];
    if (a === current && !restart) return;
    const prev = current;
    if (restart || a.userData.w === 0) {
      a.reset();
      if (reversed.has(name)) {
        a.timeScale = -1;
        a.time = a.getClip().duration;
      }
      // keep the feet in phase across Walk <-> Run
      if (prev && (name === 'Run' || name === 'Walk') && (prev === actions.Walk || prev === actions.Run)) {
        a.time = (prev.time / prev.getClip().duration) * a.getClip().duration;
      }
    }
    a.play();
    current = a;
  }

  // Linear cross-fade with normalised weights, so interrupted fades never blend toward the bind pose.
  function blend(dt) {
    const step = dt / FADE[current.userData.name];
    let sum = 0;
    for (const a of Object.values(actions)) {
      const u = a.userData;
      u.w = THREE.MathUtils.clamp(u.w + (a === current ? step : -step), 0, 1);
      if (u.w === 0 && a !== current) a.stop();
      sum += u.w;
    }
    for (const a of Object.values(actions)) a.weight = a.userData.w / (sum || 1);
  }

  const k = {
    root,
    position: root.position,
    state: 'loco',
    yaw: Math.PI,
    speed: 0,
    t: 0,
    blocking: false,
    source: url,
    seat: null,               // where he is heading to sit, or sitting
    benchSeatBack,
    hasBench: BENCH_CLIPS.every((n) => actions[n]),
    get clip() { return current.userData.name; },
    get seated() { return SEATED.includes(k.state); },

    treeReach: (world) => Math.max(SIT_REACH, world.tree.trunkRadius + 1.5),


    // seats: { kind: 'tree' } from treeSeat(world), or benchSeat(bench)
    treeSeat(world) {
      const { sitPosition, sitYaw, position, trunkRadius } = world.tree;
      return {
        kind: 'tree', x: sitPosition.x, z: sitPosition.z, yaw: sitYaw,
        // if the trunk is in the way, aim for a point further round it
        via(p) {
          const mine = Math.atan2(p.x - position.x, p.z - position.z);
          const gap = wrapAngle(Math.atan2(sitPosition.x - position.x, sitPosition.z - position.z) - mine);
          if (Math.abs(gap) <= 0.9) return null;
          const a = mine + Math.sign(gap) * 0.8, r = Math.max(0.95, trunkRadius + 0.6);
          return { x: position.x + Math.sin(a) * r, z: position.z + Math.cos(a) * r };
        },
      };
    },

    // bench = a layout.BENCHES entry; he stands just in front of it and sits back
    benchSeat(bench) {
      const fx = Math.sin(bench.yaw), fz = Math.cos(bench.yaw);
      const end = (side) => ({ x: bench.x + fz * side + fx * benchSeatBack, z: bench.z - fx * side + fz * benchSeatBack });
      return {
        kind: 'bench', x: bench.x + fx * benchSeatBack, z: bench.z + fz * benchSeatBack, yaw: bench.yaw,
        front: false,
        // coming from behind: round the nearer end, or the other one if something stands there
        via(p, solids) {
          const dx = p.x - bench.x, dz = p.z - bench.z;
          if (this.front ||= dx * fx + dz * fz > 0.2) return null;
          const side = dx * fz - dz * fx < 0 ? -1.4 : 1.4, near = end(side);
          return solids.some((c) => overlap(c, near.x, near.z, BODY_RADIUS).depth > 0) ? end(-side) : near;
        },
      };
    },

    sit(seat) {
      if (k.state !== 'loco' && k.state !== 'hands') return false;
      k.seat = seat;
      k.state = 'toSit';
      k.t = 0;
      return true;
    },

    stand() {
      if (k.state === 'sit') enter('standUp', SEAT_CLIPS[k.seat.kind][2]);
      else if (k.state === 'toSit') k.state = 'loco';
    },

    // name: 'attack' | 'hands'
    act(name) {
      const s = k.state;
      if (name === 'attack' && ['loco', 'hands', 'block', 'toSit'].includes(s)) {
        enter('attack', 'Attack');
      } else if (name === 'hands' && (s === 'loco' || s === 'toSit')) {
        enter('hands', 'Hands');
      }
    },

    reset() {
      k.position.set(0, 0, 0);
      k.yaw = Math.PI;
      k.speed = 0;
      k.blocking = false;
      k.state = 'loco';
      k.seat = null;
      mixer.stopAllAction();
      for (const a of Object.values(actions)) a.userData.w = 0;
      current = null;
      play('Idle');
      actions.Idle.userData.w = 1;
      k.update(0);
    },

    // move: world-space direction on the ground (x, z), length 0..1
    update(dt, move = { x: 0, z: 0 }, run = false, world) {
      k.t += dt;
      const push = Math.min(1, Math.hypot(move.x, move.z));
      const moving = push > 0.1;
      const done = () => k.t >= actions[k.clip].getClip().duration;
      let target = 0;
      let face = null;

      if (k.state === 'hands' && (moving || done())) k.state = 'loco';
      if (k.state === 'attack' && done()) k.state = 'loco';
      if (k.state === 'sitDown' && done()) enter('sit', SEAT_CLIPS[k.seat.kind][1]);
      if (k.state === 'sit' && moving) k.stand();
      if (k.state === 'standUp' && done()) k.state = 'loco';
      if (k.blocking && (k.state === 'loco' || k.state === 'toSit')) enter('block', 'Block');
      if (k.state === 'block' && !k.blocking) k.state = 'loco';
      if (k.state === 'toSit' && (moving || k.t > 10)) k.state = 'loco';   // cancelled, or something is in the way

      if (k.state === 'loco' && moving) {
        face = Math.atan2(move.x, move.z);
        target = (run ? runSpeed : walkSpeed) * push;
      } else if (k.state === 'toSit') {
        ({ face, target } = approachSeat(dt, world));
      }

      if (face !== null) {
        const off = Math.abs(wrapAngle(face - k.yaw));
        k.yaw = dampAngle(k.yaw, face, 11, dt);
        target *= Math.max(0.15, Math.cos(Math.min(off, Math.PI / 2))); // slow down while turning hard
      }
      const rate = target > k.speed ? 7 : 11;
      k.speed += THREE.MathUtils.clamp(target - k.speed, -rate * dt, rate * dt);

      let travelled = 0;
      if (k.speed > 0 && world) {
        const { x, z } = k.position;
        const next = resolve(k.position, { x: x + Math.sin(k.yaw) * k.speed * dt, z: z + Math.cos(k.yaw) * k.speed * dt },
          BODY_RADIUS, solids(world));
        k.position.set(next.x, k.position.y, next.z);
        travelled = Math.hypot(next.x - x, next.z - z) / (dt || 1);
      }
      k.position.y = heightAt(k.position.x, k.position.z);
      root.rotation.y = k.yaw;

      if (k.state === 'loco' || k.state === 'toSit') {
        const turning = k.state === 'toSit' && face === null; // shuffling round to face away from the trunk
        if (travelled > (walkSpeed + runSpeed) / 2) play('Run');
        else if (travelled > 0.12 || turning) play('Walk');
        else play('Idle');
        // match playback to ground speed so the feet do not slide
        actions.Walk.timeScale = turning ? 0.7 : THREE.MathUtils.clamp(travelled / walkSpeed, 0.35, 1.8);
        actions.Run.timeScale = THREE.MathUtils.clamp(travelled / runSpeed, 0.65, 1.3);
      }

      // weapons are in his hands, except while they rest against the trunk or during the hand movement
      const leaning = k.seat?.kind === 'tree' && (k.state === 'sit'
        || (k.state === 'sitDown' && k.t >= sitDownHandoff)
        || (k.state === 'standUp' && k.t < standUpHandoff));
      for (const p of props) p.visible = !leaning && k.state !== 'hands';
      world?.tree.setWeaponsLeaning?.(leaning);

      blend(dt);
      mixer.update(dt);
    },
  };

  function enter(state, clip) {
    k.state = state;
    k.t = 0;
    play(clip, true);
  }

  function solids(world) {
    const list = world.colliders?.() ?? [];
    const seat = k.state === 'toSit' && k.seat;
    // once he is round in front of a bench, the bench itself must not keep him off his standing spot
    if (!seat?.front) return list;
    return list.filter((c) => overlap(c, seat.x, seat.z, BODY_RADIUS).depth <= 0);
  }

  // Walk to the seat, settle onto it, turn to face away from whatever is behind, then sit.
  function approachSeat(dt, world) {
    const seat = k.seat, p = k.position;
    const dist = Math.hypot(seat.x - p.x, seat.z - p.z);
    if (dist > 0.12) {
      const to = seat.via(p, world.colliders?.() ?? []) || seat;
      return { face: Math.atan2(to.x - p.x, to.z - p.z), target: Math.min(walkSpeed, 0.4 + dist * 2) };
    }
    const settle = 1 - Math.exp(-10 * dt);
    p.x += (seat.x - p.x) * settle;
    p.z += (seat.z - p.z) * settle;
    k.speed = 0;
    k.yaw = dampAngle(k.yaw, seat.yaw, 7, dt);
    if (Math.abs(wrapAngle(seat.yaw - k.yaw)) < 0.05 && Math.hypot(seat.x - p.x, seat.z - p.z) < 0.02) {
      p.x = seat.x;
      p.z = seat.z;
      k.yaw = seat.yaw;
      enter('sitDown', SEAT_CLIPS[seat.kind][0]);
    }
    return { face: null, target: 0 };
  }

  k.reset();
  return k;
}
