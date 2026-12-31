// All sound is synthesised with WebAudio, so there is nothing to download or credit.
// Water by distance, birds by day, crickets by night, the smith's hammer, footsteps on stone or grass.
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const rand = (a, b) => a + Math.random() * (b - a);

export async function create({ layout }) {
  const { CANAL, SOUTH_STREET, NORTH_STREET, LANE, BRIDGE, SPOTS } = layout;
  let ac = null, master, water, white;
  let muted = false;
  const next = { bird: 0, cricket: 0, hammer: 0 };
  let strikes = 0, walked = 0, last = null;

  const gainNode = (value, to) => {
    const g = ac.createGain();
    g.gain.value = value;
    g.connect(to);
    return g;
  };
  const filter = (type, frequency, q, to) => {
    const f = ac.createBiquadFilter();
    Object.assign(f, { type });
    f.frequency.value = frequency;
    f.Q.value = q;
    f.connect(to);
    return f;
  };
  // a gain that jumps to `peak` and dies away, panned left (-1) or right (1)
  const envelope = (peak, when, decay, pan = 0) => {
    const p = ac.createStereoPanner();
    p.pan.value = pan;
    p.connect(master);
    const g = gainNode(0, p);
    g.gain.setValueAtTime(0, when);
    g.gain.linearRampToValueAtTime(peak, when + 0.004);
    g.gain.exponentialRampToValueAtTime(peak * 0.001, when + decay);
    return g;
  };
  const tone = (from, to, peak, when, decay, pan) => {
    const o = ac.createOscillator();
    o.frequency.setValueAtTime(from, when);
    o.frequency.exponentialRampToValueAtTime(to, when + decay);
    o.connect(envelope(peak, when, decay, pan));
    o.start(when);
    o.stop(when + decay);
  };
  const noise = (type, frequency, q, peak, when, decay, pan) => {
    const s = ac.createBufferSource();
    s.buffer = white;
    s.connect(filter(type, frequency, q, envelope(peak, when, decay, pan)));
    s.start(when, Math.random());
    s.stop(when + decay);
  };

  function start() {
    if (ac) { ac.resume(); return; }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    ac = new Ctx();
    master = gainNode(muted ? 0 : 0.8, ac.destination);
    white = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate);
    const w = white.getChannelData(0);
    for (let i = 0; i < w.length; i++) w[i] = Math.random() * 2 - 1;

    // running water: low rumble of brown noise plus a little high trickle, slowly wavering
    const brown = ac.createBuffer(1, ac.sampleRate * 4, ac.sampleRate);
    const b = brown.getChannelData(0);
    for (let i = 0, v = 0; i < b.length; i++) b[i] = (v = (v + 0.02 * (Math.random() * 2 - 1)) / 1.02) * 3.5;
    water = gainNode(0, master);
    const low = filter('lowpass', 750, 0.5, water);
    const trickle = filter('bandpass', 2600, 0.8, gainNode(0.07, water));
    for (const [buffer, to] of [[brown, low], [white, trickle]]) {
      const s = ac.createBufferSource();
      s.buffer = buffer;
      s.loop = true;
      s.connect(to);
      s.start();
    }
    const lfo = ac.createOscillator(), depth = ac.createGain();
    lfo.frequency.value = 0.35;
    depth.gain.value = 180;
    lfo.connect(depth).connect(low.frequency);
    lfo.start();
  }
  for (const e of ['pointerdown', 'keydown', 'touchend']) addEventListener(e, start);

  const paved = (x, z) => (z > SOUTH_STREET.minZ && z < SOUTH_STREET.maxZ) || (z > NORTH_STREET.minZ && z < NORTH_STREET.maxZ)
    || (x > LANE.minX && x < LANE.maxX && z > LANE.minZ && z < LANE.maxZ) || (z > BRIDGE.minZ && z < BRIDGE.maxZ);

  function footsteps(p, speed, t) {
    const moved = last ? Math.hypot(p.x - last.x, p.z - last.z) : 0;
    last = { x: p.x, z: p.z };
    if (speed < 0.2 || moved > 1) return;               // standing, or teleported by Reset
    walked += moved;
    if (walked < (speed > 2.5 ? 1.15 : 0.7)) return;
    walked = 0;
    const loud = speed > 2.5 ? 1.5 : 1;
    if (paved(p.x, p.z)) {
      noise('bandpass', rand(1500, 2100), 1.4, 0.16 * loud, t, 0.07);
      noise('lowpass', 260, 0.7, 0.3 * loud, t, 0.1);
    } else {
      noise('lowpass', rand(600, 900), 0.6, 0.14 * loud, t, 0.16);
    }
  }

  function update(dt, ctx) {
    if (!ac || ac.state !== 'running' || muted) return;
    const t = ac.currentTime, p = ctx.playerPosition, night = ctx.time?.night ?? 0;
    const toWater = Math.max(0, CANAL.minZ - p.z, p.z - CANAL.maxZ);
    water.gain.setTargetAtTime(0.04 + 0.4 * clamp01(1 - toWater / 16) ** 2, t, 0.3);
    footsteps(p, ctx.playerSpeed, t);

    if (night < 0.6 && t > next.bird) {
      const f = rand(2400, 4600), pan = rand(-0.8, 0.8), n = 2 + Math.floor(rand(0, 4));
      for (let i = 0; i < n; i++) tone(f * rand(0.85, 1.15), f * rand(0.7, 1.4), 0.045 * (1 - night), t + i * 0.11, 0.09, pan);
      next.bird = t + rand(0.7, 3.5);
    }
    if (night > 0.4 && t > next.cricket) {
      for (let i = 0; i < 4; i++) tone(4300, 4250, 0.022 * night, t + i * 0.045, 0.035, rand(-0.6, 0.6));
      next.cricket = t + rand(0.45, 0.9);
    }
    // the smith works by day, three blows and a rest
    if (night < 0.5 && t > next.hammer) {
      const dx = SPOTS.anvil.x - p.x, dz = SPOTS.anvil.z - p.z, d = Math.hypot(dx, dz);
      const level = 0.2 * clamp01(1 - d / 28) ** 2;
      const right = ctx.camera?.matrixWorld.elements;
      const pan = right && d > 0.5 ? clamp01((dx * right[0] + dz * right[2]) / d / 2 + 0.5) * 2 - 1 : 0;
      if (level > 0.002) {
        for (const [f, k] of [[830, 1], [1940, 0.7], [3120, 0.45]]) tone(f, f * 0.995, level * k, t, 0.45, pan);
        noise('highpass', 2500, 0.7, level, t, 0.03, pan);
      }
      next.hammer = t + (++strikes % 3 ? 0.75 : 2.4);
    }
  }

  return {
    update,
    sound: {
      get muted() { return muted; },
      toggle() {
        muted = !muted;
        if (master) master.gain.value = muted ? 0 : 0.8;
        return muted;
      },
    },
  };
}
