# PLAN.md — Hero Asset 01: Knight's Bloodied Longsword

## 1. Logline
A battle-forged medieval crusader longsword, scarred from combat and streaked with dried and fresh crimson blood, glinting against warm golden-hour light with gothic filigree, ribbed leather, a faceted ruby crossguard, and a sculpted fleur-de-lis pommel.

---

## 2. Art Bible
- **References:**
  1. `../../references/knight/Armored Knight Reference Sheet-4.png` — Section 3 Sword Details (primary spec: 105 cm total, 85 cm blade, ornate ruby crossguard, ribbed brown leather grip, fleur-de-lis teardrop pommel, distal taper, blood streaks).
  2. `../../references/knight/Bloodied Medieval Knight Reference Sheet-2.png` & `../../references/knight/Medieval Knight Reference Sheet-3.png` — weathered steel wear, dark recessed fuller, realistic crimson blood distribution.
  3. `../../references/environment/sunset_castle_meadow_concept.png` — golden-hour sunset lighting palette (warm amber key + cool violet-slate shadow atmosphere).
- **Color Palette (Hex):**
  - Forged Steel Base: `#8D949E`
  - Darkened Steel / Fuller Patina / Filigree Recess: `#2A2E35`
  - Dried Coagulated Blood: `#3B080A`
  - Fresh Arterial Blood: `#8E0D12`
  - Worn Grip Leather Brown: `#4A271B`
  - Subtle Antique Gold/Bronze Accent: `#9A7B4F`
  - Faceted Crossguard Ruby: `#B8111E` (subtle warm inner glow `#E01A28`)
- **Lighting & Mood:**
  - Time of day: Golden Hour (`~12°` sun elevation from front-left/side-back to rake across blade scratches, fuller, and ruby facets).
  - Key light: Warm golden sun (`~3400K`) casting soft shadows + warm rim highlight.
  - Fill: Cool twilight sky dome (`HDRI / physical sky`) + dark wet-slate planar-reflective showcase pedestal.
  - Atmosphere: Restrained volumetric haze + floating golden dust motes + subtle Compositor Glare bloom (`AgX - Medium High Contrast`).
- **Real-World Dimensions (Metric):**
  - Total Length: `1.050 m` (`105 cm`)
  - Blade Length: `0.850 m` (`85 cm`) — width `0.054 m` at ricasso tapering to `0.032 m` before tip (`0.13 m` spear point); spine thickness `0.0075 m` at guard tapering distally to `0.0022 m` near tip.
  - Central Fuller: length `0.560 m` (66% of blade), width `0.014 m` tapering to `0.007 m`, recessed `~0.0018 m` on both faces.
  - Crossguard Span: `0.215 m` wide, center gothic block `0.044 m × 0.036 m × 0.022 m`, arms tapering to flared gothic trefoil terminals; central bezel + faceted ruby (`0.015 m × 0.011 m`, front & back).
  - Leather Grip: `0.125 m` long, oval cross-section (`0.032 m × 0.023 m`) tapering gently toward pommel, 14–16 sculpted spiral/ribbed leather cord ridges + grooved steel ferrules at top & bottom.
  - Pommel: `0.056 m` tall × `0.046 m` wide × `0.024 m` thick gothic shield/teardrop contour with beveled outer filigree frame, raised 3D **fleur-de-lis** emblem on both faces, and bottom peen nut.
  - **Origin / Pivot:** `(0, 0, 0)` at the **grip center**, blade pointing along `+Z` (upright for clean inspection and easy right-hand bone socket rotation in-game), flat of blade facing `±Y`, cutting edges along `±X`.

---

## 3. Shot List (Bound to Timeline Markers)
| Shot ID | Frame | Lens | Angle / Move | Subject | Purpose |
|---|---|---|---|---|---|
| `shot_01_front` | 1 | 65 mm | Eye-level orthographic-like front (`-Y`) | Full 1.05 m sword | Verify silhouette, symmetry, blade taper, blood distribution vs. Sheet 4 |
| `shot_02_side` | 25 | 65 mm | Profile side (`+X`) | Full sword thickness | Verify distal taper, crossguard thickness, leather grip oval, ruby protrusion |
| `shot_03_hero34` | 50 | 50 mm | Dramatic low 3/4 hero angle | Sword angled over wet slate pedestal | Rate overall cinematic look, golden-hour reflections, soft shadows, bloom, dust |
| `shot_04_hilt_macro` | 75 | 85 mm | Tight macro 3/4 on crossguard, grip, pommel | Ruby, filigree, ribbed leather, fleur-de-lis pommel | Verify peak micro-detailing, displacement/bump, metallic roughness breakup |
| `shot_05_blade_blood` | 100 | 85 mm | Raking close-up on mid/lower blade & tip | Fuller, edge scratches, layered wet+dried blood | Verify realistic blood stains, metallic wear, and sharpness |

---

## 4. Asset List & Triangle Budget
| Asset | Role | Collection | Target Triangles | Source |
|---|---|---|---|---|
| `SM_KnightLongsword_Blade` | Hero (`hero=True`) | `Hero_Sword` | ~2,200 – 3,000 | Procedural `bmesh` |
| `SM_KnightLongsword_Crossguard` | Hero (`hero=True`) | `Hero_Sword` | ~2,400 – 3,600 | Procedural `bmesh` + bevel/filigree |
| `SM_KnightLongsword_Ruby` | Hero (`hero=True`) | `Hero_Sword` | ~180 – 320 | Procedural faceted diamond-cut gem |
| `SM_KnightLongsword_Grip` | Hero (`hero=True`) | `Hero_Sword` | ~1,600 – 2,400 | Procedural ribbed leather + ferrules |
| `SM_KnightLongsword_Pommel` | Hero (`hero=True`) | `Hero_Sword` | ~1,800 – 2,800 | Procedural teardrop shield + 3D fleur-de-lis |
| **Total Exportable Hero Sword** | **Combined / Parented** | `Hero_Sword` | **~8,000 – 12,000 tris** | **100% original procedural** |
| `Studio_WetSlatePedestal` | Supporting Lookdev | `Lookdev_Studio` | ~400 | Procedural beveled wet stone |
| `Studio_DustMotes` | Atmosphere Particles | `Lookdev_Studio` | ~600 (instanced) | Geometry Nodes / Particle System |

---

## 5. Export & Verification Deliverables
- `blend/sword_v05.blend` (Final Ancient Relic Edition) + `blend/archive/sword_v01–v04.blend`
- `textures/` — Baked `2048×2048` PBR maps (`sword_basecolor.png`, `sword_normal.png`, `sword_roughness.png`, `sword_metallic.png`, `sword_ao.png`, `sword_height.png`, `sword_orm.png`) + ancient etching masks
- `final/knight_longsword.glb` & `final/knight_longsword_draco.glb` — Lightweight game-ready exports (`11,286 tris`, baked 2K WebP PBR + MikkTSpace tangents)
- `final/renders/` — Final high-resolution Cycles OptiX showcase renders with clear human-readable filenames (plus `previews/wip/` gate history)
- `audit_scene.py` — **0 FAILs / 0 WARNs** verified
