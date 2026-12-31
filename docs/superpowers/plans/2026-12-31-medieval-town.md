# Medieval Canal Town Implementation Plan

> **For agentic workers:** six agents work at the same time, one task each. Read the whole header, then your task.

**Goal:** turn the walled meadow into a living, realistic medieval canal town that runs on the web.

**Architecture:** plain ES modules on Three.js 0.170. `simulation/js/town/layout.js` says where everything is;
each feature is a module with the same `create()` signature; `world.js` composes them.

**Tech stack:** Three.js 0.170 (jsDelivr import map), Blender 5.3.1 in background mode, Draco + WebP.

**Spec:** `docs/superpowers/specs/2026-12-31-medieval-town-design.md`. Also read `agent.md` and `simulation/CONTRACT.md`
(its interfaces are history; this plan overrides it).

## Global Constraints

- 60 fps at 1080p on an RTX 3050 laptop 4 GB; first load under 40 MB; under 2.5 M triangles and 500 draw calls per frame.
- Metres, +Y up, models front +Z, scale applied. Static hosting, no build step, no new JS dependency.
- Realistic, never low-poly or flat colour. Textures 1K WebP (2K only for surfaces seen close), Draco meshes.
- Outside assets: CC0 or CC BY only. Each agent writes `docs/credits/<agent>.md` (name, author, URL, licence, changes).
- Own your files only. Never edit `layout.js`; ask the coordinator. Do not commit, push or switch branch.
- Stop only processes you started. A dev server already runs: `http://127.0.0.1:8000/simulation/` (root = project).
- Blender (background only, never the user's window or the blender MCP tools), from PowerShell:
  `Start-Process "$env:LOCALAPPDATA\Microsoft\WindowsApps\blender-launcher.exe" -ArgumentList '--background --factory-startup --python "<script.py>" -- <args>' -Wait`
  No stdout comes back: the script must write its own log file. 4 GB GPU is shared by six agents: preview with EEVEE or
  low-sample small renders.
- Downloads go in their own new folder under the scratchpad; keep your scripts elsewhere. Use a generic User-Agent.
- Browser checks: chrome-devtools `new_page` with your own `isolatedContext`, always pass your `pageId`, close it after.
  Timers may be throttled; drive frames with `__test.step(s)` or `__game.step(s)` and look at screenshots.
- Status: keep `<scratchpad>/status/<agent>.md` current (done / doing / next / blocked, under 10 lines), and update it
  at least every 10 minutes.

## Module interface (all of `js/town/*.js`)

```js
export async function create({ THREE, scene, renderer, loader, layout }) // loader: GLTFLoader with Draco
// resolves to, every field optional:
{ update(dt, ctx), colliders, dynamicColliders(), interactables, setHour(h), time, render(camera), resize(w, h), sound }
ctx          = { dt, elapsed, camera, playerPosition /*Vector3*/, playerSpeed, time }
time         = { hour /*0..24*/, night /*0 day .. 1 night, smooth*/, sunDir /*Vector3*/ }   // produced by sky.js
collider     = { x, z, r }  |  { minX, maxX, minZ, maxZ }
interactable = { x, z, radius, label /* 'Open door' */, onUse() }
```
House walls are not listed by `houses.js`: `collision.js` builds them from `layout.HOUSES`.
Test a module alone: `simulation/module-test.html?m=ground,canal&hour=20&x=0&z=-26&d=30`.

## Review Focus

- A module fails to load: the rest of the town still runs, with a console warning.
- Knight at canal edge, bridge ramp ends and parapets: never in the water, never snagged, never floating.
- Night: lamps and windows glow, the knight and faces stay readable.
- Camera in the narrow streets: never inside a house.
- A person or the knight blocked by the other: walker waits or steps round, nobody overlaps or gets stuck.

---

### Task 1: env (ground, canal, sky, lamps)

**Files:** create `js/town/{sky,ground,canal,lamps}.js`, `assets/town/textures/**`.
**Produces:** `sky.create()` returns `time`, `setHour(h)`; a full day is 600 s; starts at hour 17. It owns all
lights, fog, environment map (refreshed as the hour changes) and shadows that follow `ctx.playerPosition`.
- [ ] Cobbled streets and lane, grass/earth elsewhere (CC0 PBR, Poly Haven), following `layout`; leave the meadow
  to the existing `foliage.js`.
- [ ] Canal: stone walls, bed, flow-map water with sky reflection and bank foam; stone arched bridge whose deck
  matches `layout.heightAt` within 3 cm, parapets 0.9 m at the deck edges.
- [ ] Real sky (sun, moon, stars, clouds) replacing the painted wall; castle as a distant silhouette to the north
  (cut from the concept image) on hills that hide the world's edge.
- [ ] Lamp posts at `layout.LAMPS`, instanced; glow scales with `time.night`; at most 6 real point lights,
  moved to the lamps nearest the player.
- [ ] Verify in module-test at hours 6, 12, 18, 23: screenshots looked at, draw calls and triangles reported.

### Task 2: houses

**Files:** create `models/town/houses/**`, `assets/town/houses.glb`, `js/town/houses.js`.
**Consumes:** `layout.HOUSES`, `HOUSE_TYPES` (node names, footprints), `ctx.time.night`.
- [ ] Blender script builds the 4 types from shared modular pieces (stone base, plaster and timber, tiled or thatch
  roof, chimney, recessed windows, signs, ivy/flower boxes), CC0 textures, nodes `House_<Type>` with child `Door`
  (origin at the hinge), `Glass_*` materials, and `House_<Type>_LOD1` under 2 k triangles. No interiors; a dark
  recess behind each door.
- [ ] `houses.js`: 12 placements with `variant` 0..2 changing colours; LOD by distance; instanced where possible;
  windows glow at night; one `interactable` per door (opens, closes).
- [ ] Budget: houses under 500 k visible triangles, glb under 12 MB. Verify by screenshot, street level, day and night.

### Task 3: nature and props

**Files:** create `models/town/nature/**`, `assets/town/{nature,props}.glb`, `js/town/{nature,props,stones,ambient}.js`.
**Consumes:** `layout` (BOUNDS, TREE, MEADOW, SPOTS, BENCHES, HOUSES, ROUTES).
- [ ] `nature.js`: 3 realistic tree types behind and between houses and along the banks (LOD + far billboard),
  large rocks, bushes; instanced; colliders for trunks and large rocks.
- [ ] `props.js`: benches (seat height 0.45 m, at `BENCHES`), well, anvil and forge, market stall, cart, barrels,
  crates, tavern table, placed at `SPOTS`; colliders; nothing blocks `ROUTES` or doors.
- [ ] `stones.js`: ~80 small stones on street edges and banks, instanced; the knight's feet kick them, they roll,
  slow, and splash into the canal.
- [ ] `ambient.js`: chimney smoke on the houses, birds circling, fireflies at night.
- [ ] Budget: under 500 k visible triangles, glbs under 8 MB together.

### Task 4: people

**Files:** create `models/town/people/**`, `assets/town/people.glb`, `js/town/people.js`.
**Consumes:** `layout.SPOTS`, `ROUTES`, `BENCHES`, `heightAt`. **Produces:** `dynamicColliders()` circles r 0.3.
- [ ] MPFB2 / MakeHuman CC0 humans (at least 4 bodies/faces, men and women), modest period clothes, shared rig;
  clips `Idle, Walk (1.2 m/s), Hammer, Sweep, Sit, Talk, Carry`; feet do not slide.
- [ ] 12 people: smith, merchant, customer, sweeper, water carrier, 2 sitting on benches, chatting pair, 3 walkers.
  Heads turn to the knight within 3 m; walkers wait when he blocks them; at night most walkers go indoors.
- [ ] Cheaper animation update and no shadows beyond 30 m. Budget: under 300 k triangles visible, glb under 8 MB.

### Task 5: knight

**Files:** `models/knight/**`, `assets/knight.glb`, `assets/knight.json`.
**Produces:** existing clips and node names unchanged, plus clips `BenchSit`, `BenchIdle` (loop), `BenchStand`
for a 0.45 m seat (origin at the standing spot just in front of the bench, seat 0.35 m behind it, no root travel
left after `BenchStand`); `knight.json` adds `"benchSeatBack": 0.35`.
- [ ] Idle and Walk legs straighter (idle knee flex under 8°; feet still on the ground, no sliding).
- [ ] Smaller, closed pauldrons; white tab behind neck removed; worn steel (scratch and dirt roughness variation);
  cape with cloth texture and normal map that moves less stiffly.
- [ ] Merge meshes by material to under 30 skinned primitives; aim under 90 k triangles; glb under 6 MB.
- [ ] Verify mid-frames of every clip by screenshot; report knee angles, triangles, draw calls before and after.

### Task 6: player and integration

**Files:** `js/{world,main,character,hud}.js`, `js/town/{collision,sound}.js`, `index.html`, `README.md`.
**Consumes:** module interface; tree from `js/tree.js`, grass from `js/foliage.js` (limit it to `MEADOW`).
- [ ] `world.js` loads each town module with dynamic `import()` in try/catch, merges colliders and interactables,
  keeps bloom (stronger at night) and the old tree with its seat and leaning weapons.
- [ ] `collision.js`: `resolve(prev, next, radius, colliders) -> {x, z}` slides along walls, rejects
  `!layout.walkable`; knight y follows `layout.heightAt`. Add `simulation/test_collision.mjs`.
- [ ] Camera pulls in front of houses; default lower and closer (FOV 45, target 1.45 m).
- [ ] `E` uses the nearest interactable; sit on benches (skip if the Bench clips are absent); time slider and
  hour readout; mute button.
- [ ] `sound.js`: WebAudio, generated or CC0: water by distance, birds by day, crickets by night, hammer at the
  anvil, footsteps on cobble/grass. Starts on first input.
