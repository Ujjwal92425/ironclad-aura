# PROGRESS.md — Model 03: Medieval Knight Build Timeline & Flow

Live milestone tracker for `models/knight/`. Updated after every phase gate so the entire character pipeline stays traceable across sessions.

| Phase | Milestone | Version File | Key Deliverables | Audit | Status |
|---|---|---|---|---|---|
| **Phase 1** | Master 1.80 m Skeleton, Sockets, Underbody & Chainmail | `blend/archive/knight_v01.blend` | `Character_Armature` (73-bone A-Pose: 4-segment spine + hips + 30 finger bones + visor + 12 cape + 6 tabard bones), `Character_Attachments` (sword & shield scale verified), `Character_Body`, `Character_Chainmail`, Neutral Studio | **PASS** (`0 FAIL / 0 WARN`) | **Complete** |
| **Phase 2** | Helmet, Movable Visor & Gorget | `blend/archive/knight_v02.blend` | `Character_Helmet` (`SM_Knight_HelmetShell`, hinged `SM_Knight_Visor` w/ 8 gothic breather slits & `-42°` upward pivot verified, `SM_Knight_HelmetPadding`, rolled-rim 2-lame `SM_Knight_NeckGorget`) | **PASS** (`0 FAIL / 0 WARN`, `13,002` tris) | **Complete** |
| **Phase 3** | Royal Gothic Engraved Cuirass, Fluted Tassets, Belts & Tabards | `blend/archive/knight_v03.blend` | Two-tier V-cusp `ChestPlate` & `BackPlate` w/ 3D panel moldings, boss rivets & 2K SDF baroque acanthus engraving; fluted scalloped `WaistFaulds`; beveled leather belt w/ chamfered buckle & brass chape tail; high-res draped `WaistCloth` w/ 1K Gothic Fleur-de-lis | **PASS** (`0 FAIL / 0 WARN`, `45,970` tris) | **Complete** |
| **Phase 4** | Engraved Royal Pauldrons, Arms & 5-Finger Gauntlets | `blend/archive/knight_v04.blend` | 12 modular L/R meshes: 2K sunburst-acanthus `Pauldron_L/R` (w/ brass borders & 3 lames), `UpperArm_L/R`, fluted heart-wing `ElbowGuard_L/R`, engraved brass-banded `Forearm_L/R`, hourglass `GauntletCuff_L/R` & 30-bone `FingerPlates_L/R` (live fist-curl verified) | **PASS** (`0 FAIL / 0 WARN`, `78,682` tris) | **Complete** |
| **Phase 5** | Engraved Legs, Winged Knees, Greaves & Sabaton Boots | `blend/archive/knight_v05.blend` | 8 modular L/R meshes: engraved `ThighCuisse_L/R`, fluted heart-wing `KneePoleyn_L/R` (cloth knee clearance verified), full-wrap engraved `ShinGreave_L/R` w/ brass collars, 5-lame articulated `SabatonBoot_L/R` dead-flat on `z = 0.000 m` | **PASS** (`0 FAIL / 0 WARN`, `102,634` tris) | **Complete** |
| **Phase 6** | Flowing Dark-Red Cape + Cloth Sim | `blend/archive/knight_v06.blend` | `Character_Cape`: single-sheet quad `SM_Knight_Cape` (`Pin_Shoulders`, live Blender `CLOTH` sim + wind verified, `SOLIDIFY`, 12 `cape_L/C/R` deform bones), `SM_Knight_CapeMantleCowl` w/ brass cloak chain, `Collision_Knight_CapeProxy` | **PASS** (`0 FAIL / 0 WARN`, `110,054` tris) | **Complete** |
| **Phase 7** | 4 Separate 2K PBR Texture Sets & Bakes | `blend/archive/knight_v07.blend` | 31 game-ready 2K PBR PNGs (`BaseColor`, `Normal`, `ORM`, `Height`) across 4 sets: Weathered Battle Steel (scratches, dents, rust, engravings & halo-free diagonal chest blood), True 4-in-1 Interlocking Chainmail, Pebbled Saddle Leather, Woven Crimson Wool & Distressed Ivory Fleur-de-lis Linen | **PASS** (`0 FAIL / 0 WARN`, `110,054` tris) | **Complete** |
| **Phase 8** | IK/FK Controls, Weighting, 9 Stress Poses & Exports | `blend/knight_v08.blend` + `final/` | Full IK/FK control rig (`87` total / `73` deform + `14` `CTRL_*` w/ custom widgets & switches), full underbody/chainmail capsule skinning, 9 stress poses verified (incl. L-shape tree sit & live Model 01 Sword + Model 02 Shield mount), `medieval_knight.fbx` (`5.70 MB`), `.glb` (`13.71 MB`), `_draco.glb` (`8.43 MB`) & 7 `1024×1024` Neutral Studio renders | **PASS** (`0 FAIL / 0 WARN`, `110,054` tris) | **Complete** |

---

## Core Design Locks (User-Confirmed)
- **Rest Pose & Naming:** A-Pose, clean standard humanoid bone names (no `mixamorig:` prefix).
- **Spine & Hips Articulation:** 4-segment articulated spine (`spine_01`–`03` + `chest`) + independent `pelvis` specifically engineered to bend cleanly into **L-shape seated rest poses** (e.g., leaning against a tree trunk) as well as combat stances.
- **Lookdev Lighting:** Clean Neutral Studio Lightbox for all solo renders (per `agent.md`).
- **Existing Weapons:** Mount `models/sword/final/knight_longsword.glb` and `models/shield/final/knight_kite_shield.glb` via `Character_Attachments` sockets — do not recreate them.
- **Quality Priority:** Full peak detailing on both 3D modular armor geometry and 2K PBR textures with clean, animation-ready deformation topology.
