# Ironclad Aura — The Knight 3D Models & Interactive Simulation

![The knight at the edge of the canal town](simulation/previews/town-entrance.jpg)

**[▶ Play it in the browser](https://ujjwal92425.github.io/ironclad-aura/simulation/)**

A collection of modular, game-ready 3D medieval assets built in **Blender 5.3+** alongside a playable **Three.js** simulation: walk the knight through a living medieval canal town. Every solo model is presented under a **Clean Neutral Studio Lightbox** for true-color PBR inspection and lives inside its own folder under `models/` with a clean `final/` output directory, alongside composed golden-hour scenes in `models/scenes/`.

---

## Final Outputs Showcase

### 01. Ancient Bloodied Longsword (`models/sword/final/`)

| Hero 3/4 View | Hilt, Ruby & Cracked Leather Close-Up | Ancient Ricasso Engraving Close-Up |
| :---: | :---: | :---: |
| ![Sword Hero 3/4 View](models/sword/final/renders/02_hero_3q_view.png) | ![Sword Hilt and Leather Close-Up](models/sword/final/renders/03_hilt_and_leather_closeup.png) | ![Sword Ancient Engraving Close-Up](models/sword/final/renders/05_ancient_engraving_closeup.png) |

| Front View (Full 1.052 m) | Blade & Blood Close-Up |
| :---: | :---: |
| ![Sword Front View](models/sword/final/renders/01_front_view.png) | ![Sword Blade and Blood Close-Up](models/sword/final/renders/04_blade_and_blood_closeup.png) |

- **Ready-to-Use Exports:**
  - Standard `.glb` (2K PBR WebP, MikkTSpace tangents): [`models/sword/final/knight_longsword.glb`](models/sword/final/knight_longsword.glb) (`1.45 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/sword/final/knight_longsword_draco.glb`](models/sword/final/knight_longsword_draco.glb) (`1.13 MB`)
- **Editable Blender Source:** [`models/sword/blend/sword_v07.blend`](models/sword/blend/sword_v07.blend)
- **Specs:** `1.052 m` total length · `0.235 m` crossguard span · `11,286` triangles · Single baked 2K PBR export atlas (`Mat_Sword_Export`) + emissive ruby bezel (`0.35`)
- **Highlights:** Forged-steel fuller streaks & bright edge nicks, acid-etched gothic Crusader Cross & fuller runes, chiseled dark-iron & bronze-patina hand guard, faceted ruby bezel with subtle bloom-ready emission, 4-layer cracked/oiled leather handle, and directional 3D dried blood splatter with fine droplets.

---

### 02. Rajput-Infused Royal Medieval Kite Shield (`models/shield/final/`)

| Hero 3/4 View | Full Front View (0.937 m) | Center Crest & Diamond-Lattice Close-Up |
| :---: | :---: | :---: |
| ![Shield Hero 3/4 View](models/shield/final/renders/02_hero_3q_view.png) | ![Shield Front View](models/shield/final/renders/01_front_view.png) | ![Shield Center Crest Close-Up](models/shield/final/renders/03_center_crest_rajput_closeup.png) |

| Top *Dhal* Lotus Boss & Chevron Enamel Close-Up | Oak Plank Back & Curved Forearm Straps |
| :---: | :---: |
| ![Shield Top Boss Close-Up](models/shield/final/renders/04_rim_boss_koftgari_closeup.png) | ![Shield Back Straps View](models/shield/final/renders/05_back_straps_view.png) |

- **Ready-to-Use Exports:**
  - Standard `.glb` (2K PBR WebP, MikkTSpace tangents): [`models/shield/final/knight_kite_shield.glb`](models/shield/final/knight_kite_shield.glb) (`2.01 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/shield/final/knight_kite_shield_draco.glb`](models/shield/final/knight_kite_shield_draco.glb) (`1.52 MB`)
- **Editable Blender Source:** [`models/shield/blend/shield_v06.blend`](models/shield/blend/shield_v06.blend)
- **Specs:** `0.674 m` wide × `0.937 m` tall × `0.128 m` curved depth · Origin at back forearm grip `(0, 0, 0)` · Single baked 2K PBR export atlas (`Mat_Shield_Export`)
- **Highlights:** Riveted forged-iron vertical center spine strut, medieval sawtooth chevron border with aged crimson & slate-blue champlevé enamel, lowered gold filigree scrollwork pressed cleanly onto the face, diagonal diamond-lattice + 16-petal Rajput *Padma* lotus *Koftgari* damascening, 12-petal *Dhal* lotus bosses, weathered directional battle blood, vertical oak-plank backing with tangent-space grain/seam normal relief, and curved quilted leather forearm pad & buckled straps with iron anchor rivets.

---

### 03. Rigged Royal Gothic Medieval Knight (`models/knight/final/`)

| Combat Attack Stance (w/ Mounted Sword & Shield) | Hero 3/4 Turnaround (1.80 m) | Human Neck, Arming Collar & Engraved Cuirass Macro |
| :---: | :---: | :---: |
| ![Knight Combat Stance with Sword and Shield](models/knight/final/renders/knight_06_combat_weapons.png) | ![Knight Hero 3/4 View](models/knight/final/renders/knight_02_hero34.png) | ![Knight Chest and Neck Macro](models/knight/final/renders/knight_05_chest_helmet_macro.png) |

| L-Shape Oak-Tree Resting Pose | Front Turnaround | Side Profile | Rear View (Torn Crimson Wool Cape) |
| :---: | :---: | :---: | :---: |
| ![Knight L-Shape Sitting Pose](models/knight/final/renders/knight_07_lshape_sit.png) | ![Knight Front View](models/knight/final/renders/knight_01_front.png) | ![Knight Side Profile](models/knight/final/renders/knight_03_side.png) | ![Knight Rear Cape View](models/knight/final/renders/knight_04_back.png) |

- **Ready-to-Use Exports:**
  - Rigged Game Engine `.fbx` (75 non-Mixamo deform bones, modular meshes, mounted weapons + 9 baked NLA clips, relative textures): [`models/knight/final/medieval_knight.fbx`](models/knight/final/medieval_knight.fbx) (`12.31 MB`)
  - Real-Time Web `.glb` (rigged glTF 2.0 w/ live skins, PBD cloth morphs, 9 game animation clips & embedded 2K PBR): [`models/knight/final/medieval_knight.glb`](models/knight/final/medieval_knight.glb) (`24.79 MB`)
  - Draco Web `.glb` (full 2K compressed preview): [`models/knight/final/medieval_knight_draco.glb`](models/knight/final/medieval_knight_draco.glb) (`18.51 MB`)
  - Web Game Runtime `.glb` (Draco + 1024 px WebP, `Prop_Sword` & `Prop_Shield` mounted in hands): [`simulation/assets/knight.glb`](simulation/assets/knight.glb) (`5.64 MB`) · [`simulation/assets/knight.json`](simulation/assets/knight.json)
- **Knight v11 (used by the web simulation):** straighter legs (idle knee bend `5-7°`), smaller closed pauldrons, worn steel, pleated cape, `77,117` triangles in `22` primitives, and three bench clips (`BenchSit`, `BenchIdle`, `BenchStand`) on top of the 9 above. Source: [`models/knight/blend/knight_v11.blend`](models/knight/blend/knight_v11.blend) via [`12_v11_town.py`](models/knight/scripts/12_v11_town.py). The `final/` exports and renders shown here are still v10.
- **Editable Blender Source:** [`models/knight/blend/knight_v10.blend`](models/knight/blend/knight_v10.blend) · **8-Phase Build Tracker:** [`models/knight/PROGRESS.md`](models/knight/PROGRESS.md)
- **Specs:** `1.80 m` height · **32+ modular meshes** incl. `Prop_Sword` & `Prop_Shield` across 10 collections · **89 bones** (`75` deform incl. `forearm_twist_L/R` + `14` `CTRL_*` IK/FK controls) · **9 in-place game clips** (`Idle`, `Walk`, `Run`, `SitDown`, `SitIdle`, `StandUp`, `Attack`, `Block`, `Hands`)
- **Highlights:** Anatomically sculpted human neck & jaw (baked 2K skin albedo/normal/ORM with pores & stubble) + low leather & linen arming collar separating helmet and cuirass, darker forged-steel two-tier engraved baroque cuirass with 3D directional chest blood, 5-finger articulated gauntlets solved around sword & shield grips (forearm twist + anatomical limits + DIP tendon coupling), battle-torn alpha-masked crimson cape & skirt (zero floating scraps), and zero foot-sliding IK human gait (`1.4 m/s` walk, `4.0 m/s` run) with staged sit-down/stand-up & weapon handoff timing.

---

### 04. Fractal Oak Tree (`models/tree/final/`)

| Hero 3/4 View | Full Front View | 2K Displaced Bark Close-Up |
| :---: | :---: | :---: |
| ![Oak Tree Hero 3/4 View](models/tree/final/renders/02_hero_3q_view.png) | ![Oak Tree Front View](models/tree/final/renders/01_front_view.png) | ![Oak Tree Bark Close-Up](models/tree/final/renders/03_bark_closeup.png) |

| Alpha-Masked Autumn Leaf Canopy | Flared Roots & Knight Seat Clearance |
| :---: | :---: |
| ![Oak Tree Leaves Close-Up](models/tree/final/renders/04_leaves_closeup.png) | ![Oak Tree Roots Seat View](models/tree/final/renders/05_roots_seat_view.png) |

- **Ready-to-Use Exports:**
  - Standard `.glb` (2K seamless bark PBR, alpha-masked leaf cards & looping `Wind` NLA morph targets): [`models/tree/final/oak_tree.glb`](models/tree/final/oak_tree.glb) (`2.45 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/tree/final/oak_tree_draco.glb`](models/tree/final/oak_tree_draco.glb) (`1.80 MB`)
- **Editable Blender Source:** [`models/tree/blend/tree_v01.blend`](models/tree/blend/tree_v01.blend)
- **Specs:** Recursive golden-angle branching skeleton · `0.29 m` lower-trunk radius shaped for L-shape seating · Front `-Y` root clearance · Looping 60-frame `Wind_A`/`Wind_B` canopy & leaf flutter morphs
- **Highlights:** Torus-seamless procedural 2K bark maps (`bark_basecolor.png`, `bark_normal.png`, `bark_orm.png`) with mossy ridge crevices and vertex height displacement, 46-leaf procedural lobed oak cluster alpha sheet (`leaf_cluster.png`) with subtle backlit transmission glow, and flared surface roots positioned cleanly around the knight's resting spot.
- **Web Game Sitting Tree (`simulation/assets/tree.glb`, `0.68 MB`):** For the playable web simulation (`simulation/`), the procedural oak above is replaced with a modified CC BY 4.0 old tree processed by [`models/tree/scripts/02_web_game_tree.py`](models/tree/scripts/02_web_game_tree.py) (1,501 merged leaf cards with dome normals, carved backrest seat, Draco + WebP). To re-run that script locally, place the third-party source `.glb` (`low_poly_big_old_tree_3d_model_free.glb`, ignored in git — see [`CREDITS.md`](CREDITS.md) for the Sketchfab link & attribution) in the project root.

---

### 05. Golden-Hour Scene — Knight Resting Under the Oak (`models/scenes/`)

| Hero Close-Up (`1600×900` Cycles AgX) | Wide Valley & Oak Canopy (`1600×900` Cycles AgX) |
| :---: | :---: |
| ![Golden-Hour Knight Resting Hero Shot](models/scenes/renders/sit_hero.png) | ![Golden-Hour Knight Resting Wide Shot](models/scenes/renders/sit_wide.png) |

- **Editable Scene Source:** [`models/scenes/sit_under_tree.blend`](models/scenes/sit_under_tree.blend) (`6.27 MB`) · **Generator Script:** [`models/scenes/scripts/sit_under_tree.py`](models/scenes/scripts/sit_under_tree.py)
- **Environment Assets:** Compressed 16-bit half-float `DWAA` procedural golden-hour HDRI sky ([`models/scenes/textures/golden_sky.exr`](models/scenes/textures/golden_sky.exr), `0.37 MB`)
- **Highlights:** Brings together all 4 models (`knight_v09` in `Sit_L_Tree` clip, `tree_v01` with looping wind, `sword_v07` planted beside the roots, `shield_v06` propped against the trunk) inside a `320 m` hydraulically eroded valley (`erode()`), Geometry Nodes instanced grass & 11-petal cream/blush chamomile wildflower meadow (`19,200` instances), falling oak leaf & glowing golden dust-mote particle systems, volumetric scatter light shafts (`Mat_Haze`), aerial-perspective mountain haze, depth of field (`f/2.8`), and AgX Medium High Contrast + Compositor Bloom.

---

### 06. Playable Interactive 3D Web Simulation (`simulation/`)

A zero-build **Three.js** web experience where you walk the knight through a small canal town before the castle, sit on its benches and rest beneath the old tree. These pictures are captured from the running game.

| The town from above | Stone bridge over the canal |
| :---: | :---: |
| ![Town overview with 12 houses, canal and meadow](simulation/previews/town-overview.jpg) | ![Arched stone bridge over the canal](simulation/previews/town-canal.jpg) |

| The smith at work | Night: lamps and lit windows |
| :---: | :---: |
| ![Smith hammering at the anvil beside the forge](simulation/previews/town-smithy.jpg) | ![Canal street at night](simulation/previews/town-night.jpg) |

| Resting under the old tree |
| :---: |
| ![Knight seated against the tree with sword and shield beside him](simulation/previews/town-tree.jpg) |

- **Launch:** Double-click [`simulation/start.bat`](simulation/start.bat), or run `python -m http.server 8000 --bind 127.0.0.1` from the project root and open `http://127.0.0.1:8000/simulation/`.
- **Controls:** `WASD` / arrows (camera-relative walk), `Shift` (run), mouse drag / wheel (orbit & zoom, pulling in front of houses and the trunk), `E` (open doors, use the well, sit on a bench or under the tree, where sword & shield lean against the trunk), `F` / left-click (sword attack), hold `Q` / right-click (shield block), `H` (hand articulation), `R` (reset), plus full touch-stick & on-screen button support.
- **Tech Highlights:**
  - **Interactive Foliage Push Field (`simulation/js/foliage.js`):** Chunked `InstancedMesh` grass & 3 wildflower species (`cosmos`, `daisy`, `spike`) driven by gusting wind shaders + a `128×128` spring-loaded Float `DataTexture` push field that bends plants underfoot and leaves a recovering trail.
  - **Optimized Game Tree (`simulation/js/tree.js`, [`simulation/assets/tree.glb`](simulation/assets/tree.glb) `0.68 MB`):** Processed via [`models/tree/scripts/02_web_game_tree.py`](models/tree/scripts/02_web_game_tree.py) (1,501 leaf cards merged with dome normals, carved backrest seat, Draco + WebP), runtime leaf-sway vertex & shadow shader, and raycasted bark/root leaning weapon placement (CC BY 4.0 attribution in [`CREDITS.md`](CREDITS.md)).
  - **Canal Town (`simulation/js/town/`):** streets, canal and stone bridge, 12 houses, lamps, trees, props and townspeople, with a 10-minute day/night cycle, own collision (no physics library), doors, benches and synthesised sound.
  - **Lighting & Post-Processing (`simulation/js/town/sky.js`, `simulation/js/world.js`):** procedural sky with sun, moon, stars and clouds, sky-driven environment reflections, texel-snapped PCFSoft shadows, GPU pollen & falling petals, and HalfFloat MSAA `EffectComposer` + `UnrealBloomPass`.
- **Docs & Test Harness:** [`simulation/README.md`](simulation/README.md) · [`simulation/CONTRACT.md`](simulation/CONTRACT.md) · [`simulation/world-test.html`](simulation/world-test.html)

---

## Repository Structure

```text
.
├── README.md                                       # Overview, final output showcase & model tracker
├── CREDITS.md                                      # Original & CC BY 4.0 third-party asset credits
├── docs/                                           # Town design, build plan & asset credits
├── references/                                     # Concept art & turnaround sheets
│   ├── knight/                                     # Armor, weapon, pose & skeleton sheets
│   ├── shield/                                     # Royal kite shield & medieval engraving references
│   └── environment/                                # Golden-hour meadow & castle concept art
├── models/                                         # All 3D models & composed scenes
│   ├── common/                                     # Shared bake/blood/export helpers & studio render runner
│   ├── sword/                                      # Model 01 — Ancient Bloodied Longsword (v07)
│   │   ├── PLAN.md
│   │   ├── final/                                  # knight_longsword*.glb + neutral studio renders/
│   │   ├── blend/                                  # sword_v07.blend, sword_v06.blend + archive/ (v01–v05)
│   │   ├── scripts/                                # 01–07 reproducible Blender Python pipeline
│   │   ├── textures/                               # Baked 2K PBR maps + gothic etching masks
│   │   └── previews/wip/                           # Gate review history (incl. v07)
│   ├── shield/                                     # Model 02 — Rajput Royal Kite Shield (v06)
│   │   ├── PLAN.md
│   │   ├── final/                                  # knight_kite_shield*.glb + neutral studio renders/
│   │   ├── blend/                                  # shield_v06.blend, shield_v05.blend + archive/ (v01–v04)
│   │   ├── scripts/                                # 01–06 reproducible Blender Python pipeline
│   │   ├── textures/                               # Baked 2K PBR maps + Rajput/chevron masks
│   │   └── previews/wip/                           # Gate review history (incl. v06)
│   ├── knight/                                     # Model 03 — Rigged Royal Gothic Medieval Knight (v11)
│   │   ├── PLAN.md
│   │   ├── PROGRESS.md                             # 8-phase modular build timeline & verification log
│   │   ├── final/                                  # medieval_knight.fbx / .glb / _draco.glb, sit_setup.json + 7 renders/
│   │   ├── blend/                                  # knight_v11.blend, knight_v10.blend, knight_v09.blend, knight_v08.blend + archive/
│   │   ├── scripts/                                # 01–12 reproducible Blender Python pipeline + ornament_maps.py
│   │   ├── textures/                               # 2K PBR armor/cloth sets + sculpted human skin & arming collar maps
│   │   └── previews/wip/                           # Phase 1–9 review renders, fist/hands & L-shape sit checks
│   ├── tree/                                       # Model 04 — Fractal Oak Tree & Web Game Tree Pipeline
│   │   ├── final/                                  # oak_tree*.glb + 5 neutral studio renders/
│   │   ├── blend/                                  # tree_v01.blend
│   │   ├── scripts/                                # 01_fractal_tree.py & 02_web_game_tree.py
│   │   └── textures/                               # Seamless 2K bark PBR maps + oak leaf cluster alpha sheet
│   ├── town/                                       # Canal town sources: houses, nature & props, people
│   └── scenes/                                     # Composed Golden-Hour Scenes
│       ├── sit_under_tree.blend                    # Knight resting under the oak in eroded wildflower meadow
│       ├── scripts/                                # sit_under_tree.py procedural scene assembler
│       ├── textures/                               # Compressed 16-bit DWAA golden_sky.exr HDRI
│       └── renders/                                # sit_hero.png & sit_wide.png (1600×900 Cycles renders)
└── simulation/                                     # Playable Three.js Interactive Web Simulation
    ├── index.html                                  # Main game page, HUD & controls
    ├── world-test.html                             # World camera/foliage/seating diagnostic harness
    ├── start.bat                                   # One-click local HTTP server launcher
    ├── README.md                                   # Controls & layout guide
    ├── CONTRACT.md                                 # Runtime & animation clip specification
    ├── module-test.html                            # Loads single town modules
    ├── test_*.mjs                                  # Layout, collision & kickable-stone checks (node)
    ├── js/                                         # main.js, character.js, world.js, foliage.js, tree.js, hud.js
    │   └── town/                                   # layout, sky, ground, canal, houses, nature, props, people, sound ...
    ├── previews/                                   # Town screenshots used in this README
    └── assets/                                     # knight.glb, knight.json, tree.glb, town/
```

---

## Models & Scenes Tracker

| # | Asset / Scene | Folder | Status | Details | Final Output |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `models/sword/` | Complete (`v07`) | `11,286 tris` · 3D dried blood + fuller wear | [`models/sword/final/`](models/sword/final/) |
| 02 | **Rajput-Infused Royal Kite Shield** | `models/shield/` | Complete (`v06`) | Oak plank back + curved straps + 3D blood | [`models/shield/final/`](models/shield/final/) |
| 03 | **Rigged Royal Gothic Medieval Knight** | `models/knight/` | Complete (`v11` in web, `v10` exports) | 89 bones · Human neck · Mounted weapons · 12 web clips | [`models/knight/final/`](models/knight/final/) |
| 04 | **Fractal Oak Tree & Web Tree** | `models/tree/` | Complete (`v01`/`02`) | Procedural oak (`oak_tree*.glb`) + `0.68 MB` web game tree | [`models/tree/final/`](models/tree/final/) |
| 05 | **Golden-Hour Resting Scene** | `models/scenes/` | Complete | Eroded terrain · GeoNodes meadow · Volumetrics · HDRI | [`models/scenes/renders/`](models/scenes/renders/) |
| 06 | **Interactive Web Simulation** | `simulation/` | Complete | Three.js · Canal town · 12 houses · 12 townspeople · Day/night | [`simulation/index.html`](simulation/index.html) |

---

## Quick Start

1. **Play the interactive web simulation:** Double-click [`simulation/start.bat`](simulation/start.bat) (or run `python -m http.server 8000 --bind 127.0.0.1` from the project root and visit `http://127.0.0.1:8000/simulation/`).
2. **Preview final renders:** Browse the renders above or open `models/<name>/final/renders/` and `models/scenes/renders/`.
3. **Use in a game/web engine:** Load `models/<name>/final/*_draco.glb` (or `simulation/assets/knight.glb`, standard `.glb` / `.fbx`) into Three.js, Godot, Unity, or Unreal.
4. **Edit in Blender:** Open the latest `.blend` inside `models/<name>/blend/` or `models/scenes/sit_under_tree.blend` in **Blender 5.3+** (Cycles OptiX GPU recommended). All texture links use portable relative paths (`//../textures/`).
