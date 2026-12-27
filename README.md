# Ironclad Aura — The Knight 3D Models & Interactive Simulation

A collection of modular, game-ready 3D medieval assets built in **Blender 5.3+** for an upcoming interactive golden-hour simulation. Every model lives inside its own folder under `models/` with a clean `final/` output folder containing the ready-to-use `.glb` files and rendered showcase images.

---

## Final Outputs Showcase

### 01. Ancient Bloodied Longsword (`models/sword/final/`)

| Hero 3/4 View | Hilt, Ruby & Leather Close-Up | Ancient Engraving Close-Up |
| :---: | :---: | :---: |
| ![Hero 3/4 View](models/sword/final/renders/02_hero_3q_view.png) | ![Hilt and Leather Close-Up](models/sword/final/renders/03_hilt_and_leather_closeup.png) | ![Ancient Engraving Close-Up](models/sword/final/renders/05_ancient_engraving_closeup.png) |

| Front View (Full 1.052 m) | Blade & Blood Close-Up |
| :---: | :---: |
| ![Front View](models/sword/final/renders/01_front_view.png) | ![Blade and Blood Close-Up](models/sword/final/renders/04_blade_and_blood_closeup.png) |

- **Ready-to-Use Exports:**
  - Standard `.glb` (2K PBR WebP, MikkTSpace tangents): [`models/sword/final/knight_longsword.glb`](models/sword/final/knight_longsword.glb) (`1.67 MB`)
  - Draco Web `.glb` (compressed for fast web loading): [`models/sword/final/knight_longsword_draco.glb`](models/sword/final/knight_longsword_draco.glb) (`1.07 MB`)
- **Editable Blender Source:** [`models/sword/blend/sword_v05.blend`](models/sword/blend/sword_v05.blend)
- **Specs:** `1.052 m` total length · `0.235 m` crossguard span · `11,286` triangles · `0 FAIL / 0 WARN` audit
- **Key Features:** Acid-etched gothic Crusader Cross & fuller runes, chiseled dark-iron & bronze-patina hand guard, faceted ruby bezel, 4-layer cracked/oiled leather handle, realistic wet + dried blood stains (toggleable via `Blood_Intensity` in Blender).

---

## Repository Structure

```text
.
├── README.md                                       # Overview, final output showcase & model tracker
├── CREDITS.md                                      # Original asset credits & licensing
├── references/                                     # Concept art & turnaround sheets
│   ├── knight/                                     # Armor, weapon, pose & skeleton sheets
│   └── environment/                                # Golden-hour meadow & castle concept art
├── models/                                         # All 3D models (one self-contained folder per model)
│   └── sword/                                      # Model 01 — Ancient Bloodied Longsword (v05)
│       ├── PLAN.md                                 # Dimensions, palette, shots & triangle budget
│       ├── final/                                  # Final outputs only (easy to grab & preview)
│       │   ├── knight_longsword.glb                # Standard glTF 2.0 export (1.67 MB)
│       │   ├── knight_longsword_draco.glb          # Draco-compressed glTF export (1.07 MB)
│       │   └── renders/                            # Clear human-readable showcase PNGs
│       │       ├── 01_front_view.png
│       │       ├── 02_hero_3q_view.png
│       │       ├── 03_hilt_and_leather_closeup.png
│       │       ├── 04_blade_and_blood_closeup.png
│       │       └── 05_ancient_engraving_closeup.png
│       ├── blend/                                  # Latest editable .blend + archive/ (v01–v04)
│       ├── scripts/                                # Reproducible Blender Python build pipeline
│       ├── textures/                               # Baked 2K PBR maps + ancient etching masks
│       └── previews/
│           └── wip/                                # Earlier gate1–gate3 & v04 review history
└── simulation/                                     # Upcoming interactive real-time simulation
    └── README.md                                   # Runtime architecture & model mount points
```

---

## Models Tracker

| # | Model | Folder | Status | Triangles | Final Output |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `models/sword/` | Complete (`v05`) | `11,286 tris` | [`models/sword/final/`](models/sword/final/) |
| 02 | **Waist Scabbard / Kite Shield** | `models/shield/` | Planned | `4k–8k` target | TBD |
| 03 | **Full Plate Knight + Rig** | `models/knight/` | Planned | `35k–65k` target | TBD |
| 04 | **Sunset Meadow, Eroded Terrain, Fractal Trees & Castle** | `models/environment/` | Planned | LOD-tiered | TBD |
| 05 | **Interactive Game Simulation** | `simulation/` | Planned | Merged runtime | WebGL2 / WebGPU |

---

## Quick Start

1. **Preview final renders:** Open `models/sword/final/renders/` (or view them directly above).
2. **Use in a game/web engine:** Load `models/sword/final/knight_longsword_draco.glb` (or `knight_longsword.glb`) into Three.js, Godot, Unity, or Unreal.
3. **Edit in Blender:** Open `models/sword/blend/sword_v05.blend` in **Blender 5.3+** (Cycles OptiX GPU recommended). All texture links use portable relative paths (`//../textures/`).
