# Interactive Simulation (`simulation/`)

Walk the knight through a small canal town before the castle: cross the stone bridge, watch the townspeople
work, open doors, kick stones, sit on a bench or under the old tree. A full day passes in ten minutes.

## Run

Double-click `start.bat`, or from the **project root**:

```
python -m http.server 8000 --bind 127.0.0.1
```

then open http://127.0.0.1:8000/simulation/ . Three.js loads from jsDelivr, so an internet connection is
needed. Opening `index.html` directly from disk does not work.

## Controls

| Input | Action |
|---|---|
| `W` `A` `S` `D` / arrow keys | Walk, relative to the camera |
| `Shift` | Run |
| Mouse drag / wheel | Orbit / zoom the camera |
| `E` | Use what is nearest: a door, the well, a bench, the old tree. Seated: stand up (a move key does too) |
| `F` / left click | Sword attack |
| Hold `Q` / right mouse | Raise the shield |
| `H` | Hand movement |
| `R` | Start over |

The sword and shield stay in his hands; when he sits under the tree they rest against the trunk, and he takes
them up again as he stands. The slider (top right) sets the time of day; the button under it mutes the sound,
which starts with your first key press or click.

Every action also has an on-screen button. On touch screens a stick (bottom left) moves the knight; push it
to the rim to run, and drag anywhere else to look around.

## Layout

| Path | Contents |
|---|---|
| `index.html` | Page, styles, controls panel |
| `js/main.js` | Renderer, camera, input, what `E` does, frame loop |
| `js/character.js` | Knight loading, animation blending, movement and sit / attack / block states |
| `js/hud.js` | Loading screen, errors, buttons, clock, touch stick |
| `js/world.js` | Old tree, meadow, particles, bloom; loads the town modules |
| `js/town/layout.js` | Where everything is |
| `js/town/collision.js` | Houses, water, parapets, sliding and the camera's distance from walls |
| `js/town/*.js` | One module per feature: sky, ground, canal, lamps, houses, nature, props, stones, ambient, people, sound |
| `assets/` | Web assets; without `assets/knight.glb` the page uses `models/knight/final/medieval_knight_draco.glb` |

A town module that fails to load or throws is switched off with a console warning; the rest keeps running.
Try modules on their own with `module-test.html?m=ground,canal&hour=20&x=0&z=-26&d=30`.

Checks, from the project root: `node simulation/test_layout.mjs`, `node simulation/test_collision.mjs` and
`node simulation/test_stones.mjs`.
In the browser console, `__game` exposes position, clip, state, frame rate and `step(seconds)`.
`CONTRACT.md` records the earlier meadow-only interfaces.
