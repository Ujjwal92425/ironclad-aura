# CREDITS.md — "The Knight" Project Assets

## Shared Pipeline Utilities (`models/common/`)
- **Baking, 3D Blood Rasterizer & Studio Render Runner:** 100% original Python / NumPy / Blender API utilities (`models/common/assetfix.py`, `models/common/render_previews.py`).

## Model 01: Knight's Ancient Bloodied One-Handed Longsword (`models/sword/`)
- **Geometry (`SM_KnightLongsword_*`):** 100% original procedural `bmesh` geometry authored in Blender 5.3.1 (`models/sword/scripts/01_blockout_and_studio.py` – `07_blood_and_blade_fix.py`).
- **Materials & Textures (`models/sword/textures/`):** 100% original procedural Blender Shader Node PBR materials + NumPy gothic etching, forged fuller wear & 3D directional blood splatter baked to 2K PNG/WebP (`sword_basecolor.png`, `sword_normal.png`, `sword_orm.png`, `ancient_blade_etch.png`, `ancient_guard_filigree.png`).
- **Lighting / Environment:** Blender 5.3.1 Clean Neutral Studio Lightbox.
- **Third-Party Downloads:** None.
- **License:** Original project work — unrestricted for commercial/personal game, web, and film use.

## Model 02: Rajput-Infused Royal Medieval Kite Shield (`models/shield/`)
- **Geometry (`SM_KnightShield_*`):** 100% original procedural `bmesh` geometry including flattened gold filigree and curved quilted leather forearm straps & buckles authored in Blender 5.3.1 (`models/shield/scripts/01_blockout_and_studio.py` – `06_back_blood_straps_fix.py`).
- **Materials & Textures (`models/shield/textures/`):** 100% original procedural Blender Shader Node PBR materials + NumPy Rajput *Koftgari* / medieval chevron enamel chasing, tangent-space oak-plank back normals & 3D battle blood baked to 2K PNG/WebP (`shield_basecolor.png`, `shield_normal.png`, `shield_orm.png`, `rajput_koftgari_steel.png`, `rajput_rim_chasing.png`, `medieval_rim_enamel_mask.png`).
- **Lighting / Environment:** Blender 5.3.1 Clean Neutral Studio Lightbox.
- **Third-Party Downloads:** None.
- **License:** Original project work — unrestricted for commercial/personal game, web, and film use.

## Model 03: Rigged Royal Gothic Medieval Knight (`models/knight/`)
- **Geometry, Rig & Animations (`Armature_Knight`, `SM_Knight_*` — 32 modular meshes, 89 bones, 3 NLA clips):** 100% original procedural `bmesh` armor, anatomical underbody w/ glove-leather sleeves, PBD cloth morph targets, forearm twist & anatomical finger rig authored in Blender 5.3.1 (`models/knight/scripts/01_skeleton_and_underbody.py` – `10_sit_hands_wind.py`).
- **Materials & Textures (`models/knight/textures/`):** 100% original vectorized NumPy SDF repoussé engraving, heraldic Fleur-de-lis, 3D battle blood, connected-component torn cloth alpha masks & 4 dedicated 2K PBR texture sets (covering weathered engraved battle steel, 4-in-1 interlocking chainmail rings, pebbled saddle leather, torn crimson wool cape/skirt & bloodied ivory linen).
- **Lighting / Environment:** Blender 5.3.1 Clean Neutral Studio Lightbox.
- **Third-Party Downloads:** None.
- **License:** Original project work — unrestricted for commercial/personal game, web, and film use.

## Model 04: Fractal Oak Tree (`models/tree/`)
- **Geometry & Wind Morphs (`SM_Tree_Wood`, `SM_Tree_Leaves`):** 100% original recursive golden-angle branching generator, height-displaced bark trunk, root system, leaf cards & looping `Wind` morph targets authored in Blender 5.3.1 (`models/tree/scripts/01_fractal_tree.py`).
- **Materials & Textures (`models/tree/textures/`):** 100% original torus-seamless 2K procedural bark PBR maps (`bark_basecolor.png`, `bark_normal.png`, `bark_orm.png`) and procedural lobed oak leaf cluster alpha sheet (`leaf_cluster.png`).
- **Third-Party Downloads:** None.
- **License:** Original project work — unrestricted for commercial/personal game, web, and film use.

## Web Game Tree (`simulation/assets/tree.glb`)
- **Model:** "Low poly big old tree 3d model free" by **iGauravRajput**, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source: https://sketchfab.com/3d-models/low-poly-big-old-tree-3d-model-free-0fa336169ce544cd9125cb8103cc228c
- **Modified for this project** by `models/tree/scripts/02_web_game_tree.py`: 1501 leaf cards merged into one mesh with new canopy normals, rescaled, one side of the trunk and roots reshaped into a seat, textures resized and converted to WebP, roughness map removed, Draco-compressed. Leaf sway is added at runtime by `simulation/js/tree.js`.
- **License:** Third party, CC BY 4.0. Keep this attribution wherever the tree is redistributed.

## Scene 01: Golden-Hour Knight Resting Under the Oak (`models/scenes/`)
- **Scene Assembly, Terrain & Sky (`sit_under_tree.blend`):** 100% original procedural hydraulic-erosion terrain, Geometry Nodes chamomile & grass meadow, particle emitters, volumetric haze & 16-bit `DWAA` procedural golden-hour HDRI sky (`models/scenes/scripts/sit_under_tree.py`, `models/scenes/textures/golden_sky.exr`).
- **Third-Party Downloads:** None.
- **License:** Original project work — unrestricted for commercial/personal game, web, and film use.

## Medieval canal town (`simulation/`, `models/town/`)
Outside assets are CC0. Each file lists asset names, authors, sources and the changes made:

- [Ground, canal and sky](docs/credits/env.md) — Poly Haven textures; the castle is cut from the project's own concept painting
- [Houses](docs/credits/houses.md) — Poly Haven textures, one ambientCG leaf set
- [Trees, rocks and props](docs/credits/nature.md) — Poly Haven models and textures
- [Townspeople](docs/credits/people.md) — MakeHuman assets, Quaternius animation library, Poly Haven textures
- [Knight v11](docs/credits/knight.md) and [player code](docs/credits/player.md) — no outside assets
