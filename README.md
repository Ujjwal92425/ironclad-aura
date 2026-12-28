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
│   └── shield/                                     # Model 02 — Rajput Royal Kite Shield (v05)
│       ├── PLAN.md
│       ├── final/                                  # knight_kite_shield*.glb + neutral studio renders/
│       ├── blend/                                  # shield_v05.blend + archive/ (v01–v04)
│       ├── scripts/                                # 01–05 reproducible Blender Python pipeline
│       ├── textures/                               # Baked 2K PBR maps + Rajput/chevron masks
│       └── previews/wip/                           # Gate review history
└── simulation/                                     # Upcoming interactive real-time simulation
    └── README.md                                   # Runtime architecture & model mount points
```

---

## Models Tracker

| # | Model | Folder | Status | Triangles | Final Output |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `models/sword/` | Complete (`v06`) | `11,286 tris` | [`models/sword/final/`](models/sword/final/) |
| 02 | **Rajput-Infused Royal Kite Shield** | `models/shield/` | Complete (`v05`) | `13,484 tris` | [`models/shield/final/`](models/shield/final/) |
| 03 | **Full Plate Knight + Rig** | `models/knight/` | Planned | `35k–65k` target | TBD |
| 04 | **Sunset Meadow, Eroded Terrain, Fractal Trees & Castle** | `models/environment/` | Planned | LOD-tiered | TBD |
| 05 | **Interactive Game Simulation** | `simulation/` | Planned | Merged runtime | WebGL2 / WebGPU |

---

## Quick Start

1. **Preview final renders:** Browse the Neutral Studio renders above or open `models/<name>/final/renders/`.
2. **Use in a game/web engine:** Load `models/<name>/final/*_draco.glb` (or standard `.glb`) into Three.js, Godot, Unity, or Unreal.
3. **Edit in Blender:** Open the latest `.blend` inside `models/<name>/blend/` in **Blender 5.3+** (Cycles OptiX GPU recommended). All texture links use portable relative paths (`//../textures/`).
