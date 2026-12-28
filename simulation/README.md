# Interactive Simulation (`simulation/`)

Reserved workspace for the upcoming real-time interactive simulation merging all hero `.glb` models from `../models/*/final/`.

## Planned Runtime Mount Points
- **Weapon (`../models/sword/final/knight_longsword_draco.glb`):** Origin at `(0, 0, 0)` grip center, blade along `+Z`, `1.052 m` metric scale — snaps directly onto the Knight armature's right-hand weapon socket.
- **Shield (`../models/shield/final/knight_kite_shield_draco.glb`):** Origin at `(0, 0, 0)` back forearm grip center, front facing `-Y`, `0.674 m × 0.937 m` metric scale — snaps directly onto the Knight armature's left forearm socket.
- **Character (`../models/knight/final/`):** `1.80 m` humanoid armature with IK/FK + action clips (Idle, Walk, Run, Guard, Slash, Block, Kneel).
- **World (`../models/environment/final/`):** Hydraulic-eroded meadow & castle hilltop terrain, instanced L-system fractal trees, alpha-masked wind-animated wildflowers, flow-mapped water/mist, planar reflections, GTAO, soft shadows, golden-hour HDRI sky, volumetric light shafts, aerial perspective, particles, and selective HDR bloom.
