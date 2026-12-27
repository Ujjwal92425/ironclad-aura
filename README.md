# The Knight — Modular 3D Assets & Interactive Simulation

A procedural Blender 5.3+ 3D asset suite and upcoming interactive real-time simulation set in a golden-hour dark-fantasy medieval world. Every hero model is built modularly with clean real-world metric scale, procedural PBR shaders, baked 2K textures, and lightweight `.glb` exports ready to merge into a playable simulation.

---

## Repository Structure

```text
.
├── README.md                              # Project overview & asset status tracker
├── CREDITS.md                             # Original asset credits & licensing
├── references/                            # Concept art & orthographic turnaround sheets
│   ├── knight/                            # Full knight armor, weapon, pose & rig sheets
│   └── environment/                       # Golden-hour wildflower meadow & castle concept
├── assets/                                # Self-contained modular 3D assets
│   └── sword/                             # Asset 01 — Ancient Bloodied Longsword (v05)
│       ├── PLAN.md                        # Art bible, exact dimensions & shot list
│       ├── blend/                         # Latest .blend + archive/ build history (v01–v04)
│       ├── scripts/                       # Reproducible bpy/bmesh build & bake pipeline
│       ├── textures/                      # Baked 2K PBR maps (BaseColor, Normal, ORM, AO, Height)
│       ├── exports/                       # Lightweight .glb & Draco-compressed .glb
│       └── previews/                      # Cycles OptiX renders (v05/ + wip/ gate history)
└── simulation/                            # Interactive real-time simulation (upcoming merge)
    └── README.md                          # Runtime architecture & asset mount conventions
```

---

## Asset Pipeline Tracker

| # | Asset | Folder | Status | Triangles | Export Size (Draco `.glb`) |
|---|---|---|---|---|---|
| 01 | **Ancient Bloodied Longsword** | `assets/sword/` | Complete (`v05`) | `11,286 tris` | `1.07 MB` (`1.67 MB` standard) |
| 02 | **Waist Scabbard / Kite Shield** | `assets/shield/` | Planned | `4k–8k` target | TBD |
| 03 | **Full Plate Knight + Armature** | `assets/knight/` | Planned | `35k–65k` target | TBD |
| 04 | **Sunset Meadow, Eroded Terrain, Fractal Trees & Castle** | `assets/environment/` | Planned | LOD-tiered | TBD |
| 05 | **Interactive Game Simulation** | `simulation/` | Planned | Merged runtime | WebGL2 / WebGPU |

---

## Visual & Technical Pillars

- **Asset Craft:** Procedural `bmesh` modeling, PBR materials, procedural textures baked to 2K PNG/WebP + packed ORM (`R=AO, G=Roughness, B=Metallic`), displacement/normal micro-relief, alpha masking for cloth/foliage, and clean MikkTSpace tangents.
- **Lookdev & World:** Golden-hour physical HDRI sky, soft shadows, GTAO ambient occlusion, planar reflections, volumetric lighting, emissive + bloom glare, particle systems, aerial perspective, hydraulic-eroded terrain, fractal trees, flow maps, and wind animation.

---

## Inspecting or Rebuilding Asset 01 (`assets/sword/`)

1. Open `assets/sword/blend/sword_v05.blend` in **Blender 5.3+** (Cycles OptiX GPU recommended).
2. View final showcase renders in `assets/sword/previews/v05/`.
3. Load `assets/sword/exports/knight_longsword.glb` (or `knight_longsword_draco.glb`) in any glTF 2.0 viewer or Three.js / WebGPU scene.
