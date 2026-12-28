# PLAN.md — Model 02: Rajput-Infused Royal Medieval Kite Shield

## 1. Logline
A battle-scarred royal kite shield uniting a cusped medieval gothic silhouette with Indian medieval Rajput *Koftgari* gold-on-steel artistry — hammered blue-grey steel etched with subtle lotus-mandala damascening, tarnished antique gold borders with *Dhal* lotus-petal bosses, sweeping 3D gilded scrollwork, a crimson inner escutcheon bearing a winged sword & *Suryavanshi* sunburst crest, and restrained battle blood specks.

---

## 2. Art Bible
- **References:**
  1. `../../references/shield/kite_shield_reference.png` — primary 1:1 silhouette, color palette, domed top/bottom bosses, sweeping gold filigree wreath, crimson inner escutcheon with winged crest & sword.
  2. Indian Medieval Rajput Arms & Armor (*Dhal* lotus-petal shield bosses, *Koftgari* gold-on-steel geometric damascening, *Suryavanshi* radiant sunburst, *Padma* lotus & *Kairi* paisley vine chasing).
  3. `../../references/environment/sunset_castle_meadow_concept.png` — golden-hour sunset lighting palette matching Model 01 (`models/sword/`).
- **Color Palette (Hex):**
  - Weathered Blue-Grey Forged Steel: `#5C6D7E` (recessed patina `#252E38`)
  - Tarnished Antique Gold / Aged Brass: `#A88446` (oxidized crevice `#362610`)
  - Deep Crimson Inner Escutcheon: `#6E2422` (aged darkened edge `#330D0C`)
  - Restrained Dried/Fresh Battle Blood: `#3B0608` / `#7C0A0E` (subtle accents only)
  - Back Quilted Leather Pad & Forearm Straps: `#3A1B12` / `#22100B`
- **Real-World Dimensions (Metric — scaled for our 1.80 m Knight):**
  - Height: `0.920 m` (`92 cm`, `z = -0.460` bottom tip to `z = +0.460` top ogee peak)
  - Max Width (at upper shoulder horns `z ≈ +0.30 m`): `0.660 m` (`66 cm`, `x = ±0.330 m`)
  - Ergonomic Front Curvature: `~0.082 m` cylindrical/dome bow toward `-Y` (front face faces `-Y`, back straps face `+Y`, matching our Knight & Sword coordinate convention!)
  - Rim Width: `~0.048 m` stepped antique gold frame; top & bottom *Dhal* bosses diameter `~0.064 m`
  - **Origin / Pivot:** `(0, 0, 0)` at the **back forearm grip center** (ready to snap cleanly onto the Knight's left forearm bone in the interactive simulation!).

---

## 3. Shot List (Bound to Timeline Markers)
| Shot ID | Frame | Lens | Angle | Subject | Purpose |
|---|---|---|---|---|---|
| `shot_01_front` | 1 | 65 mm | Direct front (`-Y`) | Full 0.92 m shield | Verify 1:1 silhouette, proportions, filigree symmetry & palette vs. reference |
| `shot_02_hero34` | 25 | 50 mm | Dramatic low 3/4 golden-hour angle | Curved shield over wet-slate floor | Verify 3D curvature, specular gold/steel contrast, volumetric glow & reflection |
| `shot_03_crest_macro` | 50 | 85 mm | Tight macro on center crimson escutcheon & wreath | Winged crest, sword, *Suryavanshi* sunburst, 3D gold scrolls | Verify peak artistic detail & Rajput fusion craft |
| `shot_04_rim_boss_macro` | 75 | 85 mm | Raking close-up on top ogee peak, boss & steel field | *Dhal* lotus-petal boss, *Kairi* border chasing, *Koftgari* steel & subtle blood | Verify micro-engraving crispness & weathered steel patina |
| `shot_05_back_straps` | 100 | 55 mm | Rear 3/4 (`+Y`) | Quilted Rajput leather pad, iron brace & buckled arm straps | Verify game-ready functional back & clean origin |

---

## 4. Asset List & Triangle Budget
| Asset | Role | Collection | Target Triangles | Source |
|---|---|---|---|---|
| `SM_KnightShield_Body` | Hero (`hero=True`) | `Hero_Shield` | ~1,800 – 2,400 | Procedural curved `bmesh` |
| `SM_KnightShield_Rim` | Hero (`hero=True`) | `Hero_Shield` | ~2,600 – 3,600 | Stepped gold frame + Rajput lotus bosses + rivets |
| `SM_KnightShield_Filigree` | Hero (`hero=True`) | `Hero_Shield` | ~3,200 – 4,500 | Sculpted 3D symmetrical gold scrollwork wreath |
| `SM_KnightShield_Escutcheon` | Hero (`hero=True`) | `Hero_Shield` | ~1,400 – 2,200 | Inner crimson mini-shield + winged crest + sword + sunburst |
| `SM_KnightShield_BackStraps` | Hero (`hero=True`) | `Hero_Shield` | ~1,200 – 1,800 | Quilted pad, iron cross-brace, leather straps & buckles |
| **Total Exportable Hero Shield** | **Combined on Export** | `Hero_Shield` | **~10,000 – 14,500 tris** | **100% original procedural** |

---

## 5. Export & Verification Deliverables
- `blend/shield_v05.blend` (Final Neutral Studio + Medieval Spine & Enamel/Rust/Blood Edition) + `blend/archive/shield_v01–v04.blend`
- `textures/` — Baked `2048×2048` PBR maps (`shield_basecolor.png`, `shield_normal.png`, `shield_roughness.png`, `shield_metallic.png`, `shield_ao.png`, `shield_height.png`, `shield_orm.png`) + Rajput *Koftgari* & medieval chevron enamel masks
- `final/knight_kite_shield.glb` & `final/knight_kite_shield_draco.glb` — Lightweight triangulated glTF 2.0 exports (`13,484 tris`, baked 2K WebP PBR + MikkTSpace tangents)
- `final/renders/` — All 5 human-readable Cycles OptiX Neutral Studio showcase renders
- `audit_scene.py` — **0 FAILs / 0 WARNs** verified
