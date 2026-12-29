# PLAN.md — Model 03: Production-Quality Rigged Medieval Knight (`1.80 m`)

## 1. Logline
A battle-scarred, 1.80 m European full-plate medieval knight built as a genuinely animation-ready production character — 20+ independent modular armor plates over an anatomical underbody and dark chainmail, articulated 5-finger gauntlets, pivoting helmet visor, torn ivory/blood-red fleur-de-lis tabards, cloth-simulated dark-red cape, full IK/FK humanoid rig supporting combat and L-shape seated rest poses, and socket integration for our existing longsword (`models/sword/`) and kite shield (`models/shield/`).

---

## 2. Art Bible & Reference Proportions
- **References:**
  - `../../references/knight/Armored Knight Reference Sheet-4.png` (primary production spec: 6 turnaround angles, front/side/back helmet, pauldron sunburst, waist/cloth/boot/backplate close-ups, 11 animation key poses including **Sitting**, rig checklist).
  - `../../references/knight/Knight Character Reference Sheet.png` & Sheets 1–3 (battle damage, blood-stained chestplate, skeleton alignment, gauntlet detail).
- **Color Palette (Hex):**
  - Weathered Forged Steel: `#8D949E` (darkened crevice steel `#252930`)
  - Dark Chainmail: `#2F343C`
  - Blood-Stained Chestplate & Scars: `#3B0608` (dried) / `#8A0B10` (fresh)
  - Ornate Sunburst & Trim Antique Brass/Gold Accent: `#9A7B4F`
  - Leather Belts, Straps & Padding: `#4A271B` (crevice `#1D0D08`)
  - Torn Ivory Waist Tabard + Fleur-de-Lis: `#D4C9B8` / `#18181A`
  - Dark Blood-Red Outer Waist Cloth & Flowing Cape: `#5A0E12` (weathered hem `#280709`)
- **Real-World Anatomical Proportions (`1.800 m` exact, feet flat at `z = 0.000 m`, facing `-Y`):**
  - `z = 0.000 m`: Ground / Sole of boots (`origin = (0, 0, 0)`)
  - `z = 0.085 m`: Ankle joint (`foot_L/R`)
  - `z = 0.500 m`: Knee joint (`shin_L/R`, slightly forward at `y = -0.015 m` for natural IK pole)
  - `z = 0.945 m`: Hip sockets (`thigh_L/R` at `x = ±0.105 m`)
  - `z = 0.960 m`: Pelvis / Hips center (`pelvis` — full independent tilt & 90° L-shape seated flexion)
  - `z = 1.060 m` → `1.180 m` → `1.310 m` → `1.445 m`: 4-segment articulated spine (`spine_01`, `spine_02`, `spine_03`, `chest`) for breathing, combat twist & relaxed tree-lean sitting
  - `z = 1.465 m`: Shoulder glenohumeral joint (`upperarm_L/R` at `x = ±0.205 m`), **A-Pose** arms angled down `~38°` below horizontal (`elbow` at `x = ±0.435, z = 1.275, y = +0.025`; `wrist` at `x = ±0.640, z = 1.095, y = +0.005`)
  - `z = 1.500 m` → `1.595 m` → `1.795 m`: Neck base → Head pivot → Crown of skull/helmet (`1.80 m` standing height)

---

## 3. Exact Blender Collection Architecture
- `Character_Body` — Deformation-ready anatomical underbody (head/skull base, neck, torso, arms, hands, legs, feet)
- `Character_Chainmail` — Dark interlocking steel mail covering neck aventail, shoulders/underarms, elbows, groin/waist & inner joints
- `Character_Helmet` — Separate `SM_Knight_HelmetShell`, movable pivoting `SM_Knight_Visor`, `SM_Knight_NeckGorget`, interior padding
- `Character_Armor` — 20+ independently selectable modular armor meshes (`ChestPlate`, `BackPlate`, `WaistFaulds`, `BeltsAndBuckles`, `Pauldron_L/R`, `UpperArm_L/R`, `ElbowGuard_L/R`, `Forearm_L/R`, `GauntletCuff_L/R`, individual `FingerPlates_L/R`, `ThighCuisse_L/R`, `KneePoleyn_L/R`, `ShinGreave_L/R`, `SabatonBoot_L/R`)
- `Character_Cloth` — Torn ivory fleur-de-lis front/back waist tabards + tattered dark-red waist skirt
- `Character_Cape` — Separate knee-length dark blood-red flowing cape (`Pin_Shoulders`, Cloth sim + collision proxy + real-time deform bones)
- `Character_Armature` — Clean humanoid deformation skeleton (A-Pose, standard non-Mixamo naming, visor bone, cape bones)
- `Character_Controls` — Full IK/FK arm & leg controls, elbow/knee pole targets, foot roll, finger curl, spine/hip/head controls, root motion
- `Character_Attachments` — Weapon/shield mount sockets (`Socket_RightHand_Sword`, `Socket_LeftForearm_Shield`, `Socket_Back_Weapon`, `Socket_Waist_Scabbard`)
- `Lookdev_Studio` — Clean Neutral Studio Lightbox (per `agent.md` solo-model standard) + marker-bound turnaround & close-up cameras

---

## 4. 8-Phase Modular Build Flow (Tracked in `PROGRESS.md`)
1. **Phase 1 (`knight_v01.blend`):** Master 1.80 m Armature, Attachment Sockets (verified against existing sword & shield `.glb`), Anatomical Underbody, Chainmail Suit & Neutral Studio.
2. **Phase 2 (`knight_v02.blend`):** Closed Medieval Helmet, Movable Pivoting Visor, Gorget & Interior Padding.
3. **Phase 3 (`knight_v03.blend`):** Chestplate, Backplate, Articulated Waist Faulds/Tassets, Leather Belts/Buckles & Torn Fleur-de-lis Waist Cloth.
4. **Phase 4 (`knight_v04.blend`):** Sunburst Pauldrons, Upper Arm, Winged Elbow Guards, Forearm Vambraces & 5-Finger Articulated Gauntlets.
5. **Phase 5 (`knight_v05.blend`):** Thigh Cuisses, Winged Knee Poleyns, Shin Greaves & Articulated Sabaton Boots.
6. **Phase 6 (`knight_v06.blend`):** Flowing Knee-Length Dark-Red Cape with Cloth Simulation, Collision Cage & Game Deform Bones.
7. **Phase 7 (`knight_v07.blend`):** 4 Separate 2K PBR Texture Sets (`Steel`, `Chainmail`, `Leather`, `Cloth_Cape`) + Battle Damage, Chest Blood & Engraving Bakes.
8. **Phase 8 (`knight_v08.blend` + `.fbx` + `.glb`):** Full IK/FK + Foot-Roll Control Rig, Rigid-Plate + Soft-Joint Skinning/Weighting, **9 Extreme Pose Stress Tests** (T-Pose, A-Pose, Deep Squat, Raised Arms, Full Elbow Bend, Full Knee Bend, Running Stride, Sword Attack w/ Weapon+Shield, **L-Shape Tree-Rest Sitting Pose**), and Final `.blend` / `.fbx` / `.glb` Exports.
