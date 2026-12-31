# Medieval canal town: design

## Intent
Grow the knight simulation from a walled meadow into a small living medieval town that looks realistic
(not cartoonish), where townspeople work and relax and the knight wanders among them. Must run on the web.

## Goals
- Canal with flowing water, one stone bridge joining two banks.
- 12 houses of 4 types: cottage, timber-framed townhouse, stone smithy/workshop, tavern/shop.
- Stone streets with street lamps; more trees; small and large rocks.
- Townspeople doing ordinary things.
- Full day/night rotation.
- Detailed models and textures within web budgets.

## Non-goals (now)
Quests, dialogue, fighting townspeople, house interiors, swimming, jumping, weather.

## Anti-goals
Low-poly or flat-colour look; stutter; a first load so long people leave; breaking the live page.

## Approaches
| Option | Trade-off |
|---|---|
| **A. Grow the current Three.js page (chosen)** | Keeps knight and web link; town systems are ours to write |
| B. Ready-made town packs | Fast, but free ones mostly look stylized |
| C. Unity or Godot | Built-in physics and LOD; controls rebuilt, heavier web build |

## Design
**Layout** (about 80 x 60 m; the castle stays far to the north as a distant object):

                     castle (distant)
      [H][H][H]      smithy        [H][H][H]
      ======== north street + lamps + stalls ========
      ~~~~~~~~~~~~~~~~~ canal ~~|bridge|~~~~~~~~~~~~~~
      ======== south street + lamps + benches =======
      [H][H][H]      well          [H][H][H]
             meadow, old tree (existing seat)

**Knight first:** straighten idle legs, smaller shoulder plates, worn metal, textured cape, fix the neck
tab and the hovering leaning shield, lower camera, trim toward 65k triangles.

**Town:** modular house pieces built in Blender 5.3.1, CC0 textures (cobble, stone, plaster, timber,
roof), 4 types with colour and prop variations. Barrels, cart, market stall, well, chimney smoke, birds.

**Water:** flow-map shader with sky reflection and bank foam.

**Day/night:** one cycle is 10 minutes, with a time slider. Sun, sky and fog change; lamps and windows
light at dusk. A real sky replaces the painted wall.

**People:** about 12, from CC0 characters (MPFB/MakeHuman) with simple period clothes: smith hammering,
merchant, sweeper, water carrier, sitters, a chatting pair, walkers on fixed routes. They turn their
heads to the knight and do not overlap each other or him.

**Interaction:** open doors (onto a dark doorway), sit on benches, kick small stones.

**Movement:** collision with houses, walls, rails, props and people; walking over the bridge's slope.
Own capsule-and-box collision; no physics library.

**Sound:** water, birds, hammering, footsteps; CC0 or generated; mute button.

## Constraints and budgets
- 60 fps at 1080p on an RTX 3050 laptop.
- First load under 40 MB; under 2.5 million triangles and 500 draw calls per frame.
- Instancing, distance LOD, view culling, KTX2 or WebP textures at 1K (2K only for close surfaces), Draco.
- `agent.md` standards apply. Static hosting (GitHub Pages), no build step.
- Every outside asset is CC0 or CC BY and listed in `CREDITS.md`.

## Delivery
Work on a branch; the live page changes only when the user says publish. Built in the existing
`simulation/` folder. Show screenshots after each phase: knight, ground and canal, houses, nature and
water, day/night, people, optimisation.

## Left to the builder
File layout, exact house dimensions, colours, people's routes.

## Main risk
Realistic people are the hardest part. They should look good at street distance, not in film close-up.
