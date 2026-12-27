# Interactive Simulation (`simulation/`)

Reserved workspace for the upcoming real-time interactive simulation merging all hero `.glb` assets from `../assets/*/exports/`.

## Planned Runtime Mount Points
- **Weapon (`../assets/sword/exports/knight_longsword_draco.glb`):** Origin at `(0, 0, 0)` grip center, blade along `+Z`, `1.052 m` metric scale — snaps directly onto the Knight armature's right-hand weapon socket.
- **Character (`../assets/knight/exports/`):** `1.80 m` humanoid armature with IK/FK + action clips (Idle, Walk, Run, Guard, Slash, Block, Kneel).
- **World (`../assets/environment/exports/`):** Hydraulic-eroded meadow & castle hilltop terrain, instanced L-system fractal trees, alpha-masked wind-animated wildflowers, flow-mapped water/mist, planar reflections, GTAO, soft shadows, golden-hour HDRI sky, volumetric light shafts, aerial perspective, particles, and selective HDR bloom.
