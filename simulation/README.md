# Interactive Simulation (`simulation/`)

Walk the knight around a walled flower meadow before the castle, and rest under the old tree.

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
| `E` | Near the tree: sit under it. Seated: stand up (a move key also stands him up) |
| `F` / left click | Sword attack |
| Hold `Q` / right mouse | Raise the shield |
| `H` | Hand movement |
| `R` | Start over |

The sword and shield stay in his hands; when he sits they rest against the trunk, and he takes them up again
as he stands.

Every action also has an on-screen button. On touch screens a stick (bottom left) moves the knight; push it
to the rim to run, and drag anywhere else to look around.

## Layout

| Path | Contents |
|---|---|
| `index.html` | Page, styles, controls panel |
| `js/main.js` | Renderer, camera, input, frame loop |
| `js/character.js` | Knight loading, animation blending, movement and sit / attack / block states |
| `js/hud.js` | Loading screen, errors, buttons, touch stick |
| `js/world.js` | Environment |
| `assets/` | Web assets; without `assets/knight.glb` the page uses `models/knight/final/medieval_knight_draco.glb` |

`CONTRACT.md` describes how these pieces fit together. In the browser console, `__game` exposes the
current position, clip, state and frame rate.
