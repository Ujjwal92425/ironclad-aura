# Web game contract (three agents build against this; do not change it on your own)

## What the user asked for
A web page where they control the knight like a real game: walk, run, sit under a tree, sword and shield
actions, hand movement. The knight should feel he is inside a "room" whose front wall is the castle image
and whose back and side walls are copies of flower fields. Flowers sway, and bend as he moves through them.
The neck must look like real skin (helmet and cuirass are separate pieces with a human neck between them).

## Files and owners (edit only your own)
| Path | Owner |
|---|---|
| `simulation/index.html`, `simulation/js/main.js`, `js/character.js`, `js/hud.js`, `css` | player |
| `simulation/js/world.js`, `js/foliage.js`, `simulation/assets/backdrop_*`, `simulation/world-test.html` | world |
| `simulation/assets/knight.glb`, `models/knight/**` | knight |

## Runtime
- Plain ES modules, no build step. Three.js pinned from jsDelivr through an import map:
  `"three": "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"`,
  `"three/addons/": "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"`.
  Draco decoder path: `https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/`.
- Served from the **project root**: `python -m http.server <port> --bind 127.0.0.1`,
  page at `/simulation/`. All asset URLs are relative (`../models/...`, `./assets/...`).
- Units are metres, +Y up. The knight's origin is at his feet and in glTF he faces **+Z** at yaw 0.
- The walkable ground is flat at y = 0. The castle wall is toward **-Z**. The knight spawns at the origin
  facing -Z (yaw = PI), camera behind him on +Z, so the castle is the first thing seen.
- Target 60 fps on an RTX 3050 laptop (4 GB) at 1080p.

## `js/world.js` interface
```js
export async function createWorld({ THREE, scene, renderer, loader }) // loader: GLTFLoader with Draco set
// resolves to:
{
  update(dt, elapsed, playerPosition /* Vector3 */, playerSpeed /* m/s */),
  render(camera),            // does post-processing (restrained bloom); main.js calls this instead of renderer.render
  resize(width, height),
  bounds: { minX, maxX, minZ, maxZ },        // keep the knight inside
  tree: {
    position: Vector3,        // trunk centre on the ground
    trunkRadius: 0.32,
    sitPosition: Vector3,     // where the knight's origin goes when seated
    sitYaw: number            // knight yaw when seated, back against the trunk
  }
}
```
The sit animation was authored with the trunk centre **0.514 m behind** the knight's origin, so
`sitPosition = tree.position + 0.514 * (sin(sitYaw), 0, cos(sitYaw))`.
World owns lights, sky, fog, environment map, shadows setup, ground, grass, flowers, tree, particles, bloom.
Main owns renderer, camera, loader, input, the frame loop and the knight. Main enables `castShadow` on the knight.

## `assets/knight.glb`
Armature + knight meshes, plus the weapons already mounted in the hands as two nodes named exactly
`Prop_Sword` and `Prop_Shield` (the page hides them while sitting and during `Hands`).
Draco-compressed, textures WebP at most 1024 px, aim for 8 MB or less.
Animation clips, all in place (no root travel on the ground plane):

| Clip | Loop | Notes |
|---|---|---|
| `Idle` | yes | breathing, about 3 s |
| `Walk` | yes | stride matched to 1.4 m/s |
| `Run` | yes | stride matched to 4.0 m/s |
| `SitDown` | once, hold | stand to L-shaped sit, about 2.5 s |
| `SitIdle` | yes | seated breathing; starts exactly where SitDown ends |
| `StandUp` | once | seated to standing |
| `Attack` | once | sword slash, about 1 s |
| `Block` | once, hold | raise the shield |
| `Hands` | once | wrist and finger movement |

Until `assets/knight.glb` exists, the page must fall back to
`../models/knight/final/medieval_knight_draco.glb` (clips `Sit_L_Tree`, `Hands`, `Wind`; no props).

## Other assets (read only)
- `../models/tree/final/oak_tree_draco.glb` (clip `Wind`, morph animation; trunk radius about 0.29 m)
- `../models/sword/final/knight_longsword_draco.glb`, `../models/shield/final/knight_kite_shield_draco.glb`
- `../references/environment/sunset_castle_meadow_concept.png` (2618x1472; castle on the right, flower field below)

## Rules for every agent
- Do not commit or push. Do not stop any process you did not start: the user's own Blender window and
  `blender-mcp.exe` are running.
- Report honestly: what works, what you verified by looking, what you did not.

---

# CHANGES from the user (these override anything above that conflicts)

1. **Weapons stay visible.** `Prop_Sword` / `Prop_Shield` are in his hands in Idle, Walk, Run, Attack and Block,
   fingers wrapped round the grips, nothing passing through body or cloth. When he sits they are **not just
   hidden**: they are seen leaning against the tree trunk, and return to his hands when he stands.
   - knight writes `assets/knight.json`:
     `{"walkSpeed":1.4,"runSpeed":4.0,"sitDownHandoff":<s into SitDown>,"standUpHandoff":<s into StandUp>,"sitBackDistance":<m from origin to the trunk surface behind his back>}`
   - world adds `tree.setWeaponsLeaning(visible)` (its own sword and shield copies, leaning on the trunk within reach).
   - player calls it, and hides/shows the hand props, at the handoff times. Weapons stay hidden only during `Hands`.
2. **Walk and Run are real human gait:** knees bend, heel strikes, toe pushes off, hips drop and shift weight,
   opposite arm swings (within what carrying sword and shield allows), no foot sliding.
3. **Sit is animated from scratch**, not from the old `Sit_L_Tree` motion. SitDown in stages: bend the knees,
   one hand reaches down, lower the hips, sit, lean back onto the trunk, stretch the legs out into the L.
   SitIdle breathes. StandUp reverses it naturally (not a mechanical time reverse if that looks wrong).
4. **The tree is replaced.** Use `low_poly_big_old_tree_3d_model_free.glb` (project root) instead of the oak.
   world optimises it into `assets/tree.glb` (merge the 1500 leaf pieces, compress), adds leaf sway, fits the
   sitting spot to its trunk (`sitPosition` is `sitBackDistance` in front of the real bark surface, knight
   facing away from the trunk; default 0.214 until knight.json exists), and credits
   "Low poly big old tree 3d model free" by iGauravRajput, CC BY 4.0,
   https://sketchfab.com/3d-models/low-poly-big-old-tree-3d-model-free-0fa336169ce544cd9125cb8103cc228c
   in `CREDITS.md` (note that the model was modified). player shows the same credit in small text on the page.
5. **The neck must read as real skin** between helmet and cuirass.
6. **The knight looks too dark from behind: brighten him** (world: lighting and environment map).

**Testing bar:** check frames from the MIDDLE of walk, run, sit down, stand up and attack, not only end poses.
