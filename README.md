# Ironclad Aura — The Knight 3D Models & Interactive Simulation

A collection of modular, game-ready 3D medieval assets built in **Blender 5.3+** for an upcoming interactive golden-hour simulation. Every solo model is presented under a **Clean Neutral Studio Lightbox** for true-color PBR inspection and lives inside its own folder under `models/` with a clean `final/` output directory.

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
  - Standard `.glb` (2K PBR WebP, MikkTSpace tangents): [`models/sword/final/knight_longsword.glb`](models/sword/final/knight_longsword.glb) (`1.67 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/sword/final/knight_longsword_draco.glb`](models/sword/final/knight_longsword_draco.glb) (`1.07 MB`)
- **Editable Blender Source:** [`models/sword/blend/sword_v06.blend`](models/sword/blend/sword_v06.blend)
- **Specs:** `1.052 m` total length · `0.235 m` crossguard span · `11,286` triangles · `0 FAIL / 0 WARN` audit
- **Highlights:** Acid-etched gothic Crusader Cross & fuller runes, chiseled dark-iron & bronze-patina hand guard, faceted ruby bezel, 4-layer cracked/oiled leather handle, realistic wet + dried blood stains (toggleable via `Blood_Intensity`).

---

### 02. Rajput-Infused Royal Medieval Kite Shield (`models/shield/final/`)

| Hero 3/4 View | Full Front View (0.937 m) | Center Crest & Diamond-Lattice Close-Up |
| :---: | :---: | :---: |
| ![Shield Hero 3/4 View](models/shield/final/renders/02_hero_3q_view.png) | ![Shield Front View](models/shield/final/renders/01_front_view.png) | ![Shield Center Crest Close-Up](models/shield/final/renders/03_center_crest_rajput_closeup.png) |

| Top *Dhal* Lotus Boss & Chevron Enamel Close-Up | Functional Back & Forearm Straps |
| :---: | :---: |
| ![Shield Top Boss Close-Up](models/shield/final/renders/04_rim_boss_koftgari_closeup.png) | ![Shield Back Straps View](models/shield/final/renders/05_back_straps_view.png) |

- **Ready-to-Use Exports:**
  - Standard `.glb` (2K PBR WebP, MikkTSpace tangents): [`models/shield/final/knight_kite_shield.glb`](models/shield/final/knight_kite_shield.glb) (`1.77 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/shield/final/knight_kite_shield_draco.glb`](models/shield/final/knight_kite_shield_draco.glb) (`1.09 MB`)
- **Editable Blender Source:** [`models/shield/blend/shield_v05.blend`](models/shield/blend/shield_v05.blend)
- **Specs:** `0.674 m` wide × `0.937 m` tall × `0.128 m` curved depth · `13,484` triangles · Origin at back forearm grip `(0, 0, 0)` · `0 FAIL / 0 WARN` audit
- **Highlights:** Riveted forged-iron vertical center spine strut, medieval sawtooth chevron border with aged crimson & slate-blue champlevé enamel, diagonal diamond-lattice + 16-petal Indian medieval Rajput *Padma* lotus *Koftgari* gold-on-steel damascening, 12-petal Rajput *Dhal* lotus bosses, winged sword & *Suryavanshi* sunburst crest, subtle crevice rust (`Rust_Intensity`), realistic battle blood (`Blood_Intensity`), and functional quilted leather forearm pad & buckled straps.

---

### 03. Rigged Royal Gothic Medieval Knight (`models/knight/final/`)

| Combat Stance (w/ Model 01 Sword & Model 02 Shield) | Hero 3/4 Turnaround (1.80 m) | Chestplate 2K Engraving, Blood & 4-in-1 Chainmail Macro |
| :---: | :---: | :---: |
| ![Knight Combat Stance with Sword and Shield](models/knight/final/renders/knight_06_combat_weapons.png) | ![Knight Hero 3/4 View](models/knight/final/renders/knight_02_hero34.png) | ![Knight Chest and Chainmail Macro](models/knight/final/renders/knight_05_chest_helmet_macro.png) |

| L-Shape Tree-Rest Sitting Pose | Front Turnaround | Side Profile | Rear View (Crimson Wool Cape) |
| :---: | :---: | :---: | :---: |
| ![Knight L-Shape Sitting Pose](models/knight/final/renders/knight_07_lshape_sit.png) | ![Knight Front View](models/knight/final/renders/knight_01_front.png) | ![Knight Side Profile](models/knight/final/renders/knight_03_side.png) | ![Knight Rear Cape View](models/knight/final/renders/knight_04_back.png) |

- **Ready-to-Use Exports:**
  - Rigged Game Engine `.fbx` (73 non-Mixamo deform bones, modular meshes + 4 attachment sockets): [`models/knight/final/medieval_knight.fbx`](models/knight/final/medieval_knight.fbx) (`5.70 MB`)
  - Real-Time Web `.glb` (rigged glTF 2.0 w/ live skins & embedded 2K PBR): [`models/knight/final/medieval_knight.glb`](models/knight/final/medieval_knight.glb) (`13.71 MB`)
  - Draco Web `.glb` (compressed lightweight web preview): [`models/knight/final/medieval_knight_draco.glb`](models/knight/final/medieval_knight_draco.glb) (`8.43 MB`)
- **Editable Blender Source:** [`models/knight/blend/knight_v08.blend`](models/knight/blend/knight_v08.blend) · **8-Phase Build Tracker:** [`models/knight/PROGRESS.md`](models/knight/PROGRESS.md)
- **Specs:** `1.80 m` height · `110,054` triangles · **32 independently selectable modular meshes** across 9 collections (`Character_Body`, `Character_Armor`, `Character_Helmet`, `Character_Chainmail`, `Character_Cloth`, `Character_Cape`, `Character_Armature`, `Character_Controls`, `Character_Attachments`) · **87 bones** (`73` deform + `14` `CTRL_*` IK/FK controls w/ custom widgets) · `0 FAIL / 0 WARN` audit
- **Highlights:** Closed gothic armet helmet with `-52°..0°` upward-pivoting visor, two-tier engraved baroque cuirass with overlapping V-cusp plackart & halo-free diagonal chest blood, circular sunburst-rosette pauldrons, 5-finger articulated armored gauntlets (30 finger bones), fluted hip tassets, beveled leather belts & chamfered gothic buckle, torn ivory Gothic Fleur-de-lis banners & crimson skirt, heavy blood-red woven wool cape with live Blender Cloth simulation (`Pin_Shoulders` + collision proxy) AND 12 real-time deform bones, 4 dedicated 2K PBR texture sets (31 maps incl. true 4-in-1 interlocking chainmail), and 9 stress-tested poses (including L-shape tree-rest sitting & live Model 01 Sword + Model 02 Shield socket integration).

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
├── models/                                         # All 3D models (one self-contained folder per model)
│   ├── sword/                                      # Model 01 — Ancient Bloodied Longsword (v06)
│   │   ├── PLAN.md
│   │   ├── final/                                  # knight_longsword*.glb + neutral studio renders/
│   │   ├── blend/                                  # sword_v06.blend + archive/ (v01–v05)
│   │   ├── scripts/                                # 01–06 reproducible Blender Python pipeline
│   │   ├── textures/                               # Baked 2K PBR maps + gothic etching masks
│   │   └── previews/wip/                           # Gate review history
│   ├── shield/                                     # Model 02 — Rajput Royal Kite Shield (v05)
│   │   ├── PLAN.md
│   │   ├── final/                                  # knight_kite_shield*.glb + neutral studio renders/
│   │   ├── blend/                                  # shield_v05.blend + archive/ (v01–v04)
│   │   ├── scripts/                                # 01–05 reproducible Blender Python pipeline
│   │   ├── textures/                               # Baked 2K PBR maps + Rajput/chevron masks
│   │   └── previews/wip/                           # Gate review history
│   └── knight/                                     # Model 03 — Rigged Royal Gothic Medieval Knight (v08)
│       ├── PLAN.md
│       ├── PROGRESS.md                             # 8-phase modular build timeline & verification log
│       ├── final/                                  # medieval_knight.fbx / .glb / _draco.glb + 7 studio renders/
│       ├── blend/                                  # knight_v08.blend + archive/ (v01–v07)
│       ├── scripts/                                # 01–08 reproducible Blender Python pipeline + ornament_maps.py
│       ├── textures/                               # 4 dedicated 2K PBR sets (31 maps: steel, chainmail, leather, fabric)
│       └── previews/wip/                           # Phase 1–8 review renders & 9-pose deformation tests
└── simulation/                                     # Upcoming interactive real-time simulation
    └── README.md                                   # Runtime architecture & model mount points
```

---

## Models Tracker

| # | Model | Folder | Status | Triangles | Final Output |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `models/sword/` | Complete (`v06`) | `11,286 tris` | [`models/sword/final/`](models/sword/final/) |
| 02 | **Rajput-Infused Royal Kite Shield** | `models/shield/` | Complete (`v05`) | `13,484 tris` | [`models/shield/final/`](models/shield/final/) |
| 03 | **Rigged Royal Gothic Medieval Knight** | `models/knight/` | Complete (`v08`) | `110,054 tris` | [`models/knight/final/`](models/knight/final/) |
| 04 | **Sunset Meadow, Eroded Terrain, Fractal Trees & Castle** | `models/environment/` | Planned | LOD-tiered | TBD |
| 05 | **Interactive Game Simulation** | `simulation/` | Planned | Merged runtime | WebGL2 / WebGPU |

---

## Quick Start

1. **Preview final renders:** Browse the Neutral Studio renders above or open `models/<name>/final/renders/`.
2. **Use in a game/web engine:** Load `models/<name>/final/*_draco.glb` (or standard `.glb`) into Three.js, Godot, Unity, or Unreal.
3. **Edit in Blender:** Open the latest `.blend` inside `models/<name>/blend/` in **Blender 5.3+** (Cycles OptiX GPU recommended). All texture links use portable relative paths (`//../textures/`).
