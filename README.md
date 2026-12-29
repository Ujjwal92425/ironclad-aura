# Ironclad Aura — The Knight 3D Models & Interactive Simulation

A collection of modular, game-ready 3D medieval assets built in **Blender 5.3+** for an upcoming interactive golden-hour simulation. Every solo model is presented under a **Clean Neutral Studio Lightbox** for true-color PBR inspection and lives inside its own folder under `models/` with a clean `final/` output directory, alongside composed golden-hour scenes in `models/scenes/`.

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

| Combat Stance (w/ Model 01 Sword & Model 02 Shield) | Hero 3/4 Turnaround (1.80 m) | Chestplate 2K Engraving, Blood & 4-in-1 Chainmail Macro |
| :---: | :---: | :---: |
| ![Knight Combat Stance with Sword and Shield](models/knight/final/renders/knight_06_combat_weapons.png) | ![Knight Hero 3/4 View](models/knight/final/renders/knight_02_hero34.png) | ![Knight Chest and Chainmail Macro](models/knight/final/renders/knight_05_chest_helmet_macro.png) |

| L-Shape Oak-Tree Resting Pose | Front Turnaround | Side Profile | Rear View (Torn Crimson Wool Cape) |
| :---: | :---: | :---: | :---: |
| ![Knight L-Shape Sitting Pose](models/knight/final/renders/knight_07_lshape_sit.png) | ![Knight Front View](models/knight/final/renders/knight_01_front.png) | ![Knight Side Profile](models/knight/final/renders/knight_03_side.png) | ![Knight Rear Cape View](models/knight/final/renders/knight_04_back.png) |

- **Ready-to-Use Exports:**
  - Rigged Game Engine `.fbx` (75 non-Mixamo deform bones, modular meshes, 4 attachment sockets + 3 baked NLA clips, relative textures): [`models/knight/final/medieval_knight.fbx`](models/knight/final/medieval_knight.fbx) (`7.86 MB`)
  - Real-Time Web `.glb` (rigged glTF 2.0 w/ live skins, PBD cloth morph targets, 3 NLA animation clips & embedded 2K PBR): [`models/knight/final/medieval_knight.glb`](models/knight/final/medieval_knight.glb) (`18.34 MB`)
  - Draco Web `.glb` (compressed lightweight web preview): [`models/knight/final/medieval_knight_draco.glb`](models/knight/final/medieval_knight_draco.glb) (`13.00 MB`)
  - Seating & Clip Config: [`models/knight/final/sit_setup.json`](models/knight/final/sit_setup.json)
- **Editable Blender Source:** [`models/knight/blend/knight_v09.blend`](models/knight/blend/knight_v09.blend) · **8-Phase Build Tracker:** [`models/knight/PROGRESS.md`](models/knight/PROGRESS.md)
- **Specs:** `1.80 m` height · `110,054` triangles · **32 independently selectable modular meshes** across 9 collections (`Character_Body`, `Character_Armor`, `Character_Helmet`, `Character_Chainmail`, `Character_Cloth`, `Character_Cape`, `Character_Armature`, `Character_Controls`, `Character_Attachments`) · **89 bones** (`75` deform incl. `forearm_twist_L/R` + `14` `CTRL_*` IK/FK controls)
- **Highlights:** Closed gothic armet helmet with `-52°..0°` upward-pivoting visor, darker forged-steel two-tier engraved baroque cuirass with 3D directional chest blood, circular sunburst-rosette pauldrons, 5-finger articulated gauntlets with palm-aligned curl axes, anatomical rotation limits, DIP tendon coupling (`v*0.67`), forearm twist bones & glove-leather underbody sleeves, fluted hip tassets, beveled leather belts, blood-splattered ivory Gothic Fleur-de-lis banner, battle-torn alpha-masked crimson cape & skirt (connected-component cleaned, zero floating scraps), and **3 production NLA animation clips** (`Sit_L_Tree`, `Hands`, `Wind`) with Position-Based Dynamics (PBD) cloth drape & looping wind morph targets.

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

---

### 05. Golden-Hour Scene — Knight Resting Under the Oak (`models/scenes/`)

| Hero Close-Up (`1600×900` Cycles AgX) | Wide Valley & Oak Canopy (`1600×900` Cycles AgX) |
| :---: | :---: |
| ![Golden-Hour Knight Resting Hero Shot](models/scenes/renders/sit_hero.png) | ![Golden-Hour Knight Resting Wide Shot](models/scenes/renders/sit_wide.png) |

- **Editable Scene Source:** [`models/scenes/sit_under_tree.blend`](models/scenes/sit_under_tree.blend) (`6.27 MB`) · **Generator Script:** [`models/scenes/scripts/sit_under_tree.py`](models/scenes/scripts/sit_under_tree.py)
- **Environment Assets:** Compressed 16-bit half-float `DWAA` procedural golden-hour HDRI sky ([`models/scenes/textures/golden_sky.exr`](models/scenes/textures/golden_sky.exr), `0.37 MB`)
- **Highlights:** Brings together all 4 models (`knight_v09` in `Sit_L_Tree` clip, `tree_v01` with looping wind, `sword_v07` planted beside the roots, `shield_v06` propped against the trunk) inside a `320 m` hydraulically eroded valley (`erode()`), Geometry Nodes instanced grass & 11-petal cream/blush chamomile wildflower meadow (`19,200` instances), falling oak leaf & glowing golden dust-mote particle systems, volumetric scatter light shafts (`Mat_Haze`), aerial-perspective mountain haze, depth of field (`f/2.8`), and AgX Medium High Contrast + Compositor Bloom.

---

## Repository Structure

```text
.
├── README.md                                       # Overview, final output showcase & model tracker
├── CREDITS.md                                      # Original asset credits & licensing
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
│   ├── knight/                                     # Model 03 — Rigged Royal Gothic Medieval Knight (v09)
│   │   ├── PLAN.md
│   │   ├── PROGRESS.md                             # 8-phase modular build timeline & verification log
│   │   ├── final/                                  # medieval_knight.fbx / .glb / _draco.glb, sit_setup.json + 7 renders/
│   │   ├── blend/                                  # knight_v09.blend, knight_v08.blend + archive/ (v01–v07)
│   │   ├── scripts/                                # 01–10 reproducible Blender Python pipeline + ornament_maps.py
│   │   ├── textures/                               # 4 dedicated 2K PBR sets + torn cape/skirt & bloodied tabard maps
│   │   └── previews/wip/                           # Phase 1–9 review renders, fist/hands & L-shape sit checks
│   ├── tree/                                       # Model 04 — Fractal Oak Tree (v01)
│   │   ├── final/                                  # oak_tree*.glb + 5 neutral studio renders/
│   │   ├── blend/                                  # tree_v01.blend
│   │   ├── scripts/                                # 01_fractal_tree.py procedural generator
│   │   └── textures/                               # Seamless 2K bark PBR maps + oak leaf cluster alpha sheet
│   └── scenes/                                     # Composed Golden-Hour Scenes
│       ├── sit_under_tree.blend                    # Knight resting under the oak in eroded wildflower meadow
│       ├── scripts/                                # sit_under_tree.py procedural scene assembler
│       ├── textures/                               # Compressed 16-bit DWAA golden_sky.exr HDRI
│       └── renders/                                # sit_hero.png & sit_wide.png (1600×900 Cycles renders)
└── simulation/                                     # Upcoming interactive real-time simulation
    └── README.md                                   # Runtime architecture & model mount points
```

---

## Models & Scenes Tracker

| # | Asset / Scene | Folder | Status | Details | Final Output |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `models/sword/` | Complete (`v07`) | `11,286 tris` · 3D dried blood + fuller wear | [`models/sword/final/`](models/sword/final/) |
| 02 | **Rajput-Infused Royal Kite Shield** | `models/shield/` | Complete (`v06`) | Oak plank back + curved straps + 3D blood | [`models/shield/final/`](models/shield/final/) |
| 03 | **Rigged Royal Gothic Medieval Knight** | `models/knight/` | Complete (`v09`) | `110,054 tris` · 89 bones · PBD cloth morphs · 3 NLA clips | [`models/knight/final/`](models/knight/final/) |
| 04 | **Fractal Oak Tree** | `models/tree/` | Complete (`v01`) | Recursive canopy · 2K displaced bark · Wind morphs | [`models/tree/final/`](models/tree/final/) |
| 05 | **Golden-Hour Resting Scene** | `models/scenes/` | Complete | Eroded terrain · GeoNodes meadow · Volumetrics · HDRI | [`models/scenes/renders/`](models/scenes/renders/) |
| 06 | **Interactive Game Simulation** | `simulation/` | Planned | Merged WebGL2 / WebGPU runtime | TBD |

---

## Quick Start

1. **Preview final renders:** Browse the renders above or open `models/<name>/final/renders/` and `models/scenes/renders/`.
2. **Use in a game/web engine:** Load `models/<name>/final/*_draco.glb` (or standard `.glb` / `.fbx`) into Three.js, Godot, Unity, or Unreal.
3. **Edit in Blender:** Open the latest `.blend` inside `models/<name>/blend/` or `models/scenes/sit_under_tree.blend` in **Blender 5.3+** (Cycles OptiX GPU recommended). All texture links use portable relative paths (`//../textures/`).
