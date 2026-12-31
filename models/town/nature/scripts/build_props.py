"""Builds simulation/assets/town/props.glb. Every object is a template at the origin: ground centre, front = -Y.
blender --background --factory-startup --python build_props.py -- <project root> <download dir> <log> <preview.png>"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Matrix, Vector
import common as C

ROOT, DL, LOG, PREVIEW = C.ARGS
TEX = os.path.join(ROOT, 'models/town/nature/textures')
OUT = os.path.join(ROOT, 'simulation/assets/town/props.glb')
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
M = {}


def rot(angle, axis):
    return Matrix.Rotation(angle, 3, axis)


def rod(m, a, b, r, mat, sides=8, r1=None, cap=True):
    m.tube([a, b], [r, r if r1 is None else r1], sides, mat, max(1, round(r * 6)), 1.0, cap)


def blob(m, centre, radii, mat, seed, lumps=.12, segs=10, rings=7, pinch=0.0, turn=0.0):
    """A lumpy ellipsoid: sacks, bread loaves, coals."""
    random.seed(seed)
    c = Vector(centre)
    rows = []
    for j in range(rings + 1):
        v = j / rings
        a = (v - .5) * math.pi
        row = []
        wob = [random.uniform(1 - lumps, 1 + lumps) for _ in range(segs)]
        for i in range(segs + 1):
            b = i / segs * math.tau
            k = wob[i % segs] * (1 - pinch * max(0, v - .6) * 2.2)
            p = Vector((math.cos(a) * math.cos(b) * radii[0] * k, math.cos(a) * math.sin(b) * radii[1] * k,
                        math.sin(a) * radii[2]))
            if p.z < -radii[2] * .7:
                p.z = -radii[2] * .7 + (p.z + radii[2] * .7) * .2
            row.append(m.vert(c + rot(turn, 'Z') @ p))
        rows.append(row)
    for j in range(rings):
        for i in range(segs):
            u0, u1, v0, v1 = i / segs * 2, (i + 1) / segs * 2, j / rings, (j + 1) / rings
            m.face((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]),
                   ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), mat)


def ring_wall(m, r_in, r_out, z0, z1, sides, mat):
    for i in range(sides):
        a0, a1 = i / sides * math.tau, (i + 1) / sides * math.tau
        p = lambda r, a, z: m.vert((math.cos(a) * r, math.sin(a) * r, z))
        u0, u1 = a0 * r_out, a1 * r_out
        m.face((p(r_out, a0, z0), p(r_out, a1, z0), p(r_out, a1, z1), p(r_out, a0, z1)),
               ((u0, z0), (u1, z0), (u1, z1), (u0, z1)), mat)
        m.face((p(r_in, a1, z0), p(r_in, a0, z0), p(r_in, a0, z1), p(r_in, a1, z1)),
               ((u1, z0), (u0, z0), (u0, z1), (u1, z1)), mat)
        m.face((p(r_out, a0, z1), p(r_out, a1, z1), p(r_in, a1, z1), p(r_in, a0, z1)),
               ((u0, 0), (u1, 0), (u1, r_out - r_in), (u0, r_out - r_in)), mat)


def bench():
    m = C.Mesh()
    for i, y in enumerate((-.14, 0, .14)):          # three planks, seat top at 0.45 m
        m.box((0, y, .425), (1.72 - .02 * (i % 2), .132, .05), M['wood'])
    for x in (-.66, .66):
        for s in (-1, 1):
            rod(m, (x, s * .2, 0), (x, s * .1, .4), .042, M['wood'], 7)
        m.box((x, 0, .38), (.13, .38, .045), M['wood'])
    m.box((0, 0, .2), (1.3, .05, .06), M['wood'])
    return m.build('Bench')


def well():
    m = C.Mesh()
    ring_wall(m, .66, .9, 0, .78, 20, M['stone'])
    ring_wall(m, .62, .97, .78, .88, 20, M['stone_cap'])
    ids = [m.vert((math.cos(a) * .68, math.sin(a) * .68, .3)) for a in (i / 20 * math.tau for i in range(20))]
    m.face(tuple(ids), [(0, 0)] * 20, M['water'], False)
    for x in (-.86, .86):
        m.box((x, 0, 1.15), (.13, .13, 2.3), M['wood'])
    rod(m, (-.98, 0, 1.6), (.98, 0, 1.6), .075, M['wood'], 10)        # windlass
    for i in range(7):
        rod(m, (-.2 + i * .03, 0, 1.6), (-.2 + i * .03 + .028, 0, 1.6), .095, M['rope'], 10, cap=False)
    rod(m, (.98, 0, 1.6), (1.12, 0, 1.6), .025, M['iron'])
    rod(m, (1.12, 0, 1.6), (1.12, -.2, 1.45), .025, M['iron'])
    rod(m, (1.12, -.2, 1.45), (1.26, -.2, 1.45), .025, M['wood'])
    for s in (-1, 1):                                                 # shingled roof
        tilt = rot(s * .62, 'X')
        for row in range(5):
            p = Vector((0, 0, 2.62)) + tilt @ Vector((0, -s * (.09 + row * .16), 0))
            for i in range(8):
                m.box(p + Vector((-.91 + i * .26 + (row % 2) * .05, 0, row * -.004)), (.25, .22, .035), M['wood_dark'], tilt)
    rod(m, (-1.08, 0, 2.66), (1.08, 0, 2.66), .05, M['wood'], 6)
    for x in (-.86, .86):
        for s in (-1, 1):
            rod(m, (x, s * .5, 2.3), (x, 0, 2.57), .035, M['wood'], 5)
    return m.build('Well')


def rope():
    """Unit rope hanging from z = 0 down to -1; the module scales it."""
    m = C.Mesh()
    rod(m, (0, 0, 0), (0, 0, -1), .012, M['rope'], 5, cap=False)
    return m.build('WellRope')


def anvil():
    m = C.Mesh()
    random.seed(4)
    n = 14
    for z0, z1, r0, r1 in ((0, .12, .36, .29), (.12, .46, .29, .27)):   # oak stump
        m.tube([(0, 0, z0), (0, 0, z1)], [r0, r1], n, M['bark'], 3, 1.2)
    m.face(tuple(m.vert((math.cos(a) * .27, math.sin(a) * .27, .46)) for a in (i / n * math.tau for i in range(n))),
           [(.5 + .5 * math.cos(i / n * math.tau), .5 + .5 * math.sin(i / n * math.tau)) for i in range(n)], M['end'], False)
    iron = M['iron']
    m.box((0, 0, .49), (.34, .24, .06), iron, taper=.85)
    m.box((0, 0, .545), (.2, .15, .06), iron, taper=.8)
    m.box((0, 0, .61), (.17, .13, .08), iron, taper=1.35)
    m.box((.02, 0, .71), (.46, .17, .12), iron)                        # face, top at 0.77
    m.tube([(-.21, 0, .718), (-.34, 0, .725), (-.47, 0, .745)], [.076, .05, .008], 9, iron, 1, 1)  # horn
    m.box((.29, 0, .73), (.09, .15, .08), iron)                        # heel
    # tongs and a hammer lying on the stump
    for s in (-1, 1):
        rod(m, (.22, s * .03, .1), (.33, s * .01, .5), .012, iron, 5)
    rod(m, (-.06, -.02, .79), (.2, .02, .79), .018, M['wood'], 6)
    m.box((-.09, -.025, .8), (.07, .14, .065), iron)
    return m.build('Anvil')


def forge():
    m = C.Mesh()
    random.seed(8)
    m.box((0, 0, .38), (1.3, .95, .76), M['stone'])
    for x, y, w, d in ((0, -.42, 1.36, .14), (0, .42, 1.36, .14), (-.61, 0, .14, .7), (.61, 0, .14, .7)):
        m.box((x, y, .81), (w, d, .11), M['stone_cap'])
    m.box((0, 0, .765), (1.06, .7, .02), M['coal'])
    for i in range(34):
        blob(m, (random.gauss(0, .2), random.gauss(0, .13), .8), (.055, .05, .04), M['coal'], i, .3, 6, 4)
    for x in (-.62, .62):
        for y in (.44,):
            m.box((x, y, 1.3), (.09, .09, 1.0), M['iron'])
    m.box((0, .34, 1.3), (1.34, .2, 1.0), M['stone'])                   # back wall
    m.box((0, .06, 2.02), (1.45, .98, .5), M['stone'], taper=.55)       # hood
    m.box((0, .06, 2.66), (.52, .46, .8), M['stone'])
    m.box((0, .06, 3.11), (.62, .56, .1), M['stone_cap'])
    # bellows on the right side
    m.box((.98, .05, .7), (.55, .36, .06), M['wood'], rot(.14, 'Y'))
    m.box((.98, .05, .84), (.55, .36, .06), M['wood'], rot(-.12, 'Y'))
    m.box((.99, .05, .77), (.45, .3, .13), M['leather'])
    rod(m, (.72, .05, .77), (.6, .05, .8), .03, M['iron'])
    for x in (.8, 1.18):
        m.box((x, .05, .34), (.08, .3, .68), M['wood'])
    # quenching trough in front left
    for x, y, w, d in ((0, -.19, .8, .06), (0, .19, .8, .06), (-.37, 0, .06, .32), (.37, 0, .06, .32)):
        m.box((-1.2 + x, y - .1, .27), (w, d, .46), M['wood'])
    m.box((-1.2, -.1, .05), (.8, .44, .08), M['wood'])
    m.box((-1.2, -.1, .42), (.7, .32, .01), M['water'])
    return m.build('Forge')


def stall():
    m = C.Mesh()
    random.seed(12)
    for x in (-1.12, 1.12):
        m.box((x, -.2, 1.05), (.09, .09, 2.1), M['wood'])
        m.box((x, .24, 1.22), (.09, .09, 2.44), M['wood'])
    for i in range(3):                                                 # counter top and plank front
        m.box((0, -.16 + i * .165, .89), (2.34, .16, .05), M['wood'])
    for i in range(12):
        m.box((-1.02 + i * .186, -.2, .45), (.176, .035, .84), M['wood_dark'])
    for x in (-1.12, 1.12):
        m.box((x, .02, .75), (.05, .4, .09), M['wood'])
    # striped awning, sagging a little between its frame, with a scalloped valance
    nx, ny = 12, 5
    grid = [[None] * (nx + 1) for _ in range(ny + 1)]
    for j in range(ny + 1):
        t = j / ny
        for i in range(nx + 1):
            s = i / nx
            z = 2.08 + t * .42 - .07 * math.sin(math.pi * t) - .025 * abs(math.sin(math.pi * s * 4))
            grid[j][i] = m.vert((-1.3 + 2.6 * s, -.62 + 1.02 * t, z))
    for j in range(ny):
        for i in range(nx):
            m.face((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]),
                   ((i / nx, j / ny), ((i + 1) / nx, j / ny), ((i + 1) / nx, (j + 1) / ny), (i / nx, (j + 1) / ny)),
                   M['awning'])
    for i in range(24):
        a, b = -1.3 + 2.6 * i / 24, -1.3 + 2.6 * (i + 1) / 24
        za, zb = (2.08 - .025 * abs(math.sin(math.pi * (k / 24) * 4)) for k in (i, i + 1))
        v = (m.vert((a, -.62, za)), m.vert((b, -.62, zb)), m.vert((b, -.63, zb - .11)),
             m.vert(((a + b) / 2, -.635, (za + zb) / 2 - .19)), m.vert((a, -.63, za - .11)))
        m.face((v[0], v[4], v[3], v[2], v[1]), [(i / 24, 1), (i / 24, .5), ((i + .5) / 24, 0),
                                               ((i + 1) / 24, .5), ((i + 1) / 24, 1)], M['awning'], False)
    for y, z in ((-.58, 2.07), (.36, 2.45)):
        rod(m, (-1.24, y, z), (1.24, y, z), .03, M['wood'], 6)
    # bread on a cloth, and two hanging sausages
    m.box((.66, -.03, .918), (.7, .4, .008), M['linen'])
    for i, (x, y, t) in enumerate(((.46, -.1, .2), (.66, -.08, -.3), (.88, -.06, .1), (.56, .08, 1.4), (.8, .1, 1.7))):
        blob(m, (x, y, .965), (.12, .078, .062), M['bread'], 30 + i, .06, 10, 6, turn=t)
    for x in (-.5, -.34, -.18):
        rod(m, (x, -.57, 2.05), (x, -.57, 1.88), .004, M['rope'], 3, cap=False)
        m.tube([(x, -.57, 1.89), (x + .01, -.57, 1.78), (x, -.57, 1.66), (x - .012, -.57, 1.6)],
               [.012, .032, .03, .01], 7, M['leather'], 1, 3, True)
    return m.build('Stall')


def wheel(m, centre, r):
    c = Vector(centre)
    n = 20
    pts = [c + Vector((0, math.cos(a) * r, math.sin(a) * r)) for a in (i / n * math.tau for i in range(n + 1))]
    inner = [c + (p - c) * .87 for p in pts]
    m.tube(pts, [.035] * len(pts), 6, M['iron'], 1, 1)
    m.tube(inner, [.045] * len(inner), 6, M['wood'], 1, 1)
    rod(m, c - X * .12, c + X * .12, .09, M['wood'], 10)
    rod(m, c - X * .15, c + X * .15, .03, M['iron'], 8)
    for i in range(10):
        a = i / 10 * math.tau
        rod(m, c, c + Vector((0, math.cos(a), math.sin(a))) * r * .86, .03, M['wood'], 5, cap=False)


def cart():
    """Length runs along Y, shafts toward -Y resting on the ground."""
    m = C.Mesh()
    tilt = rot(.085, 'X')
    o = Vector((0, .1, .74))
    def box(p, size, mat):
        m.box(o + tilt @ Vector(p), size, mat, tilt)
    for i in range(6):
        box((-.45 + i * .18, 0, 0), (.17, 1.9, .05), M['wood'])
    for x in (-.55, .55):
        for z in (.14, .34):
            box((x, 0, z), (.045, 1.92, .13), M['wood'])
        for y in (-.9, 0, .9):
            box((x * 1.06, y, .2), (.05, .07, .48), M['wood_dark'])
        box((x * .75, -1.35, -.03), (.08, 1.0, .09), M['wood'])
    box((0, .95, .2), (1.1, .045, .32), M['wood'])
    for x in (-.69, .69):
        wheel(m, (x, .22, .6), .6)
    rod(m, (-.7, .22, .6), (.7, .22, .6), .045, M['iron'], 8)
    box((0, -.88, -.3), (.08, .08, .6), M['wood'])
    for i, (x, y, z, t) in enumerate(((-.2, .55, .27, .3), (.22, .45, .27, -.5), (.02, .5, .55, 1.2))):
        blob(m, o + tilt @ Vector((x, y, z)), (.27, .22, .25), M['hessian'], 50 + i, .1, 10, 7, .55, t)
    return m.build('Cart')


def table():
    m = C.Mesh()
    for y in (-.21, -.07, .07, .21):
        m.box((0, y, .75), (1.5, .135, .05), M['wood'])
    for x in (-.55, .55):
        for s in (-1, 1):
            m.box((x, 0, .37), (.08, .07, .86), M['wood_dark'], rot(s * .5, 'X'))
        m.box((x, 0, .71), (.1, .5, .05), M['wood_dark'])
    m.box((0, 0, .37), (1.15, .06, .08), M['wood_dark'])
    blob(m, (-.05, .03, .82), (.14, .09, .065), M['bread'], 71, .06, turn=.5)
    m.box((-.05, .03, .778), (.36, .24, .008), M['linen'])
    for x, y in ((-.5, -.12), (.42, .1), (.55, -.14)):              # wooden tankards
        rod(m, (x, y, .775), (x, y, .92), .05, M['wood_dark'], 10, .045)
        for z in (.8, .895):
            rod(m, (x, y, z), (x, y, z + .012), .053, M['iron'], 10, cap=False)
    return m.build('Table')


def sack():
    m = C.Mesh()
    blob(m, (0, 0, .25), (.25, .21, .32), M['hessian'], 5, .1, 12, 9, .6)
    m.tube([(0, 0, .53), (.01, 0, .6), (.05, 0, .65)], [.07, .05, .085], 9, M['hessian'], 1, 2)
    rod(m, (0, 0, .565), (.004, 0, .585), .06, M['rope'], 9, cap=False)
    return m.build('Sack')


def logs():
    """Stacked firewood between two stakes, ends facing -Y."""
    m = C.Mesh()
    random.seed(15)
    n = 9
    for row in range(5):
        x = -.62 + row * .09
        while x < .62 - row * .09:
            r = random.uniform(.07, .1)
            z = .085 + row * .15 + random.uniform(-.01, .01)
            y0, y1 = -.3 + random.uniform(-.05, .05), .3 + random.uniform(-.05, .05)
            m.tube([(x + r, y0, z), (x + r, y1, z)], [r, r], n, M['bark'], 1, 1.5)
            for y, order in ((y0, 1), (y1, -1)):
                ids = [m.vert((x + r + math.cos(a) * r, y, z + math.sin(a) * r))
                       for a in (i / n * math.tau for i in range(n))]
                m.face(tuple(ids[::order]), [(.5 + .5 * math.cos(i / n * math.tau), .5 + .5 * math.sin(i / n * math.tau))
                                             for i in range(n)][::order], M['end'], False)
            x += 2 * r + .005
    for x in (-.74, .74):
        m.box((x, 0, .45), (.08, .08, .9), M['wood'])
    return m.build('Logs')


def laundry():
    """Two posts and a line; the cloths are separate so they can flap."""
    m = C.Mesh()
    for x in (-2.1, 2.1):
        rod(m, (x, 0, 0), (x * .98, 0, 2.0), .06, M['wood'], 8, .05)
    pts = [(x, 0, 1.95 - .16 * (1 - (x / 2.06) ** 2)) for x in (-2.06, -1.4, -.7, 0, .7, 1.4, 2.06)]
    m.tube(pts, [.01] * 7, 4, M['rope'], 1, 1)
    return m.build('Laundry')


def cloth(name, w, h, tint_key):
    m = C.Mesh()
    nx, ny = 6, 6
    g = [[m.vert(((i / nx - .5) * w * (1 + .06 * math.sin(j)), .03 * math.sin(i * 2.1) * (j / ny), -j / ny * h))
          for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            m.face((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]),
                   ((i / nx, 1 - j / ny), (i / nx, 1 - (j + 1) / ny), ((i + 1) / nx, 1 - (j + 1) / ny), ((i + 1) / nx, 1 - j / ny)),
                   M[tint_key])
    return m.build(name)


def signpost():
    m = C.Mesh()
    rod(m, (0, 0, 0), (0, 0, 2.35), .07, M['wood_dark'], 8, .06)
    for z, a in ((2.15, .1), (1.86, math.pi - .2), (1.57, 1.8)):
        r = rot(a, 'Z')
        m.box(r @ Vector((.36, 0, z)), (.66, .04, .2), M['wood'], r)
        m.box(r @ Vector((.72, 0, z)), (.14, .038, .14), M['wood'], r @ rot(math.pi / 4, 'Y'))
    return m.build('Signpost')


# ---- scanned Poly Haven models (CC0) --------------------------------------------------------------
def scan(asset, name, target, tex, size=None, keep_normal=True):
    """Imports, joins, decimates and re-materials a scan with a smaller diffuse (+ normal) texture."""
    meshes = C.import_gltf(os.path.join(DL, asset, asset + '.gltf'))
    if len(meshes) > 1:
        for o in bpy.context.scene.objects:
            o.select_set(o in meshes)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    ob = meshes[0]
    C.weld(ob, .0005)
    C.decimate(ob, target)
    dims = C.ground_origin(ob)
    if size:
        ob.data.transform(Matrix.Scale(size / dims.z, 4))
    d = os.path.join(DL, asset, 'textures')
    files = sorted(os.listdir(d))
    mats = {}
    for i, old in enumerate(ob.data.materials):
        tag = old.name.replace(asset, '').strip('_')
        diffs = [f for f in files if '_diff' in f]
        diff = next((f for f in diffs if tag and tag in f), diffs[0])
        nor = diff.replace('_diff', '_nor_gl')
        if diff not in mats:
            mats[diff] = C.material(f'M_{name}_{i}', C.image(os.path.join(d, diff), tex),
                                    C.image(os.path.join(d, nor), tex, data=True) if keep_normal and nor in files else None,
                                    rough=.75)
        ob.data.materials[i] = mats[diff]
    ob.name = ob.data.name = name
    return ob


def apples_in_basket(basket, food, name, n, seed):
    """A filled basket as one mesh: the scan plus a heap of fruit on top."""
    random.seed(seed)
    bpy.context.view_layer.update()
    b = basket.copy(); b.data = basket.data.copy(); bpy.context.scene.collection.objects.link(b)
    top = max(v.co.z for v in b.data.vertices)
    rx = max(v.co.x for v in b.data.vertices) * .72
    ry = max(v.co.y for v in b.data.vertices) * .72
    rim = min(top, .2)
    parts = [b]
    for k in range(n):
        f = food.copy(); f.data = food.data.copy(); bpy.context.scene.collection.objects.link(f)
        a, r = k * 2.39996, math.sqrt((k + .5) / n)
        f.data.transform(Matrix.Translation((math.cos(a) * r * rx, math.sin(a) * r * ry,
                                             rim - .03 + .07 * (1 - r * r) + random.uniform(-.01, .01)))
                         @ Matrix.Rotation(random.uniform(0, 6.3), 4, 'Z'))
        parts.append(f)
    for o in bpy.context.scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = b
    bpy.ops.object.join()
    b.name = b.data.name = name
    return b


def preview(objs):
    scn = bpy.context.scene
    for o in scn.objects:
        o.hide_render = True
    cols = 7
    shown = []
    names = [o.name for o in objs]
    for i, o in enumerate(objs):
        c = o.copy(); scn.collection.objects.link(c); c.hide_render = False
        c.location = ((i % cols) * 3.4, -(i // cols) * 4.6, 0)
        if o.name.startswith('Cloth'):
            c.location.z = 1.6
        c.rotation_euler.z = .45
        shown.append(c)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(10, -8, -.001))
    floor = bpy.context.object; floor.data.materials.append(C.material('floor', tint=(.3, .28, .25)))
    cam = bpy.data.cameras.new('p'); cam.type = 'ORTHO'; cam.ortho_scale = cols * 3.4 + .5
    co = bpy.data.objects.new('p', cam); scn.collection.objects.link(co)
    rows = (len(names) + cols - 1) // cols
    target = Vector(((cols - 1) * 1.7, -(rows - 1) * 2.3, .6))
    d = Vector((0, -1, .75)).normalized()
    co.location = target + d * 60
    co.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); scn.camera = co
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 4; sun.angle = .05
    so = bpy.data.objects.new('s', sun); so.rotation_euler = (math.radians(40), math.radians(30), 0)
    scn.collection.objects.link(so)
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.5, .6, .75, 1)
    bg.inputs['Strength'].default_value = .8
    scn.render.resolution_x, scn.render.resolution_y = 1900, int(1900 * rows * 3.4 / (cols * 3.4))
    scn.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
    for o in shown + [co, so, floor]:
        bpy.data.objects.remove(o)
    for o in scn.objects:
        o.hide_render = False


def main(log):
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'
    img = lambda *p, size=512, data=False: C.image(os.path.join(DL, *p), size, data)
    own = lambda n: C.image(os.path.join(TEX, n))
    wood = img('medieval_wood', 'Diffuse.jpg', size=1024)
    wood_n = img('medieval_wood', 'nor_gl.jpg', size=1024, data=True)
    stone = img('stacked_stone_wall', 'Diffuse.jpg', size=1024)
    stone_n = img('stacked_stone_wall', 'nor_gl.jpg', size=1024, data=True)
    hess = img('hessian_230', 'Diffuse.jpg')
    hess_n = img('hessian_230', 'nor_gl.jpg', data=True)
    iron = img('rusty_metal_02', 'Diffuse.jpg')
    coals, linen = own('coals.jpg'), own('linen.jpg')
    M.update(
        wood=C.material('M_Wood', wood, wood_n, rough=.82),
        wood_dark=C.material('M_WoodDark', wood, wood_n, rough=.85, tint=(.5, .4, .32)),
        stone=C.material('M_Stone', stone, stone_n, rough=.95, tint=(.72, .8, .9)),
        stone_cap=C.material('M_StoneCap', stone, stone_n, rough=.9, tint=(.6, .68, .78)),
        iron=C.material('M_Iron', iron, rough=.45, metal=.8, tint=(.16, .15, .15)),
        water=C.material('M_WellWater', tint=(.012, .022, .022), rough=.04),
        rope=C.material('M_Rope', hess, rough=1, tint=(.95, .8, .55)),
        hessian=C.material('M_Hessian', hess, hess_n, rough=1),
        leather=C.material('M_Leather', hess, rough=.6, tint=(.28, .12, .07)),
        bark=C.material('M_BarkProp', img('bark_brown_02', 'Diffuse.jpg'), img('bark_brown_02', 'nor_gl.jpg', data=True)),
        end=C.material('M_EndGrain', own('endgrain.jpg'), rough=.85),
        coal=C.material('M_Coal', coals, rough=1, tint=(.25, .2, .18)),
        awning=C.material('M_Awning', own('awning.jpg'), rough=.95),
        linen=C.material('M_Linen', linen, rough=.95),
        linen_blue=C.material('M_LinenBlue', linen, rough=.95, tint=(.22, .34, .55)),
        linen_red=C.material('M_LinenRed', linen, rough=.95, tint=(.55, .17, .12)),
        bread=C.material('M_Bread', own('bread.jpg'), rough=.7),
    )
    # coals glow: emission from the same picture
    coal = M['coal']
    bsdf = coal.node_tree.nodes['Principled BSDF']
    tex = next(n for n in coal.node_tree.nodes if n.type == 'TEX_IMAGE')
    coal.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 3.0

    objs = [bench(), well(), rope(), anvil(), forge(), stall(), cart(), table(), sack(), logs(), laundry(),
            cloth('Cloth_A', 1.05, .95, 'linen'), cloth('Cloth_B', .6, .85, 'linen_blue'),
            cloth('Cloth_C', .75, .6, 'linen_red'), signpost()]
    barrel = scan('wine_barrel_01', 'Barrel', 1500, 512, 1.0)
    crate = scan('wooden_crate_01', 'Crate', 700, 512, .55)
    crate2 = scan('wooden_crate_02', 'Crate_B', 700, 512, .45)
    bucket = scan('wooden_bucket_01', 'Bucket', 800, 256, .36)
    stool = scan('wooden_stool_01', 'Stool', 700, 256, .46)
    basket = scan('wicker_basket_01', 'Basket', 1100, 256)
    apple = scan('food_apple_01', 'Apple', 110, 256, keep_normal=False)
    onion = scan('yellow_onion', 'Onion', 110, 256, keep_normal=False)
    pear = scan('food_pears_asian_01', 'Pear', 110, 256, keep_normal=False)
    fruit = [apples_in_basket(basket, f, f'Basket_{n}', 17, s) for n, f, s in
             (('Apples', apple, 1), ('Onions', onion, 2), ('Pears', pear, 3))]
    jug = scan('jug_01', 'Jug', 500, 256, .32)
    cheese = scan('CheeseBox_01', 'CheeseBox', 500, 256)
    sledge = scan('sledgehammer_01', 'Sledge', 500, 256)
    axe = scan('wooden_axe', 'Axe', 500, 256)
    broom = scan('wooden_broom', 'Broom', 900, 256)
    stump = scan('tree_stump_01', 'Stump', 1200, 512)
    scans = [barrel, crate, crate2, bucket, stool, basket] + fruit + [jug, cheese, sledge, axe, broom, stump]
    for o in scans:
        d = C.ground_origin(o)
        log(f'  scan {o.name}: {d.x:.2f} x {d.y:.2f} x {d.z:.2f} m, mats {[m.name for m in o.data.materials]}')
    for o in (apple, onion, pear):
        bpy.data.objects.remove(o)
    objs += scans
    preview(objs)
    C.export(OUT, objs, log, quality=74, colors='NONE')


C.run(main, LOG)
