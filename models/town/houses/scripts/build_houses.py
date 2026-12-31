"""Build the four town houses and export assets/town/houses.glb.

blender --background --factory-startup --python build_houses.py -- [--preview out.png] [--log build.log]
Run textures.py first. All geometry is written in glTF axes (x right, y up, z = front) and
converted to Blender's Z-up only when the mesh is made.
"""
import math
import os
import random
import sys
import traceback

import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
TEX = os.path.join(HERE, '..', 'textures')
BLEND = os.path.join(HERE, '..', 'blend', 'houses.blend')
GLB = os.path.join(ROOT, 'simulation', 'assets', 'town', 'houses.glb')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


LOG = open(arg('--log', os.path.join(HERE, 'build.log')), 'w')


def log(*a):
    print(*a, file=LOG, flush=True)


UP = Vector((0, 1, 0))
V = Vector
# metres covered by one texture tile
TILE = {'Stone': 1.7, 'StoneGrey': 1.9, 'Plaster': 2.2, 'Timber': 1.1, 'Wood': 1.5, 'Shutter': 1.5,
        'Tiles': 2.6, 'Slate': 2.4, 'Thatch': 2.0, 'Iron': 1.0, 'Dark': 1.0, 'Glass_Lit': 0.8, 'Glass_Dim': 0.8}


class Mesh:
    """Polygon soup grouped by material. Smooth faces share vertices."""

    def __init__(self):
        self.faces = []  # (mat, [Vector], [uv], smooth)

    def poly(self, mat, pts, uvs=None, smooth=False):
        pts = [V(p) for p in pts]
        if uvs is None:
            n = V((0, 0, 0))
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                n += V(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            ax = max(range(3), key=lambda i: abs(n[i]))
            s = TILE.get(mat, 1.0)
            if ax == 1:
                uvs = [(p.x / s, p.z / s) for p in pts]
            elif ax == 0:
                uvs = [(p.z / s, p.y / s) for p in pts]
            else:
                uvs = [(p.x / s, p.y / s) for p in pts]
        self.faces.append((mat, pts, uvs, smooth))

    def quad(self, mat, a, b, c, d, **kw):
        self.poly(mat, [a, b, c, d], **kw)

    def tris(self):
        return sum(len(f[1]) - 2 for f in self.faces)

    def block(self, mat, c, ax, ay, az, jit=0.0, skip=()):
        """Box from centre and three half-axis vectors (right handed). UVs: v along the longest axis."""
        c, ax, ay, az = V(c), V(ax), V(ay), V(az)
        k = {}
        for i in (-1, 1):
            for j in (-1, 1):
                for l in (-1, 1):
                    k[i, j, l] = c + ax * i + ay * j + az * l + V((rnd(-jit, jit), rnd(-jit, jit), rnd(-jit, jit)))
        axes = [ax, ay, az]
        long = max(range(3), key=lambda i: axes[i].length)
        s = TILE.get(mat, 1.0)
        off = rnd(0, 1)
        sides = {'+x': (0, 1), '-x': (0, -1), '+y': (1, 1), '-y': (1, -1), '+z': (2, 1), '-z': (2, -1)}
        for name, (a, sgn) in sides.items():
            if name in skip:
                continue
            b, d = (a + 1) % 3, (a + 2) % 3
            keys = []
            for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                t = [0, 0, 0]
                t[a], t[b], t[d] = sgn, u, w
                keys.append(tuple(t))
            if sgn < 0:
                keys.reverse()
            v_ax = long if a != long else b
            u_ax = 3 - a - v_ax
            uvs = [(off + key[u_ax] * axes[u_ax].length / s, key[v_ax] * axes[v_ax].length / s) for key in keys]
            self.poly(mat, [k[key] for key in keys], uvs)

    def box(self, mat, x0, x1, y0, y1, z0, z1, jit=0.0, skip=()):
        self.block(mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                   ((x1 - x0) / 2, 0, 0), (0, (y1 - y0) / 2, 0), (0, 0, (z1 - z0) / 2), jit, skip)

    def beam(self, p0, p1, w, d, n, mat='Timber', jit=0.006):
        """Beam from p0 to p1, w wide in the wall plane, d deep along the wall normal n."""
        p0, p1, n = V(p0), V(p1), V(n).normalized()
        axis = p1 - p0
        side = n.cross(axis).normalized()
        self.block(mat, (p0 + p1) / 2, axis / 2, side * (w / 2), axis.normalized().cross(side) * (d / 2), jit)

    def cyl(self, mat, c, r0, r1, h, n=10, axis=(0, 1, 0), caps=True, smooth=True):
        c, a = V(c), V(axis).normalized()
        u = a.orthogonal().normalized()
        w = a.cross(u)
        ring = lambda r, t: [c + a * t + (u * math.cos(i * math.tau / n) + w * math.sin(i * math.tau / n)) * r
                             for i in range(n)]
        lo, hi = ring(r0, 0), ring(r1, h)
        for i in range(n):
            j = (i + 1) % n
            s = TILE.get(mat, 1.0)
            u0, u1 = i / n * math.tau * r0 / s, (i + 1) / n * math.tau * r0 / s
            self.poly(mat, [lo[i], lo[j], hi[j], hi[i]], [(u0, 0), (u1, 0), (u1, h / s), (u0, h / s)], smooth)
        if caps:
            self.poly(mat, hi)
            self.poly(mat, lo[::-1])


R = random.Random()


def rnd(a, b):
    return R.uniform(a, b)


class Face:
    """A vertical wall plane: origin at the left end on the ground, n outwards, r to the right."""

    def __init__(self, cx, cz, n, half, inward=0.0):
        self.n = V(n)
        self.r = UP.cross(self.n)
        self.o = V((cx, 0, cz)) - self.r * half
        self.w = half * 2

    def p(self, s, t, off=0.0):
        return self.o + self.r * s + UP * t + self.n * off


def faces_of(x, z0, z1):
    """front, back, left, right wall planes of the box x=+-x, z=z0..z1"""
    cz = (z0 + z1) / 2
    hz = (z1 - z0) / 2
    return {'f': Face(0, z1, (0, 0, 1), x), 'b': Face(0, z0, (0, 0, -1), x),
            'l': Face(-x, cz, (-1, 0, 0), hz), 'r': Face(x, cz, (1, 0, 0), hz)}


class House:
    def __init__(self, name, lod, seed):
        self.name, self.lod = name, lod
        self.m = Mesh()
        self.door = Mesh()
        self.hinge = V((0, 0, 0))
        self.chimneys = []
        self.holes = {}  # face -> [(s0, s1, t0, t1)]
        R.seed(seed)

    # ---- walls ----
    def wall(self, f, t0, t1, mat, holes=(), s0=0.0, s1=None, off=0.0, cell=0.55):
        s1 = f.w if s1 is None else s1
        cell = 99 if self.lod else cell
        holes = [] if self.lod else holes
        xs, ys = {s0, s1}, {t0, t1}
        for h in holes:
            xs |= {min(max(h[0], s0), s1), min(max(h[1], s0), s1)}
            ys |= {min(max(h[2], t0), t1), min(max(h[3], t0), t1)}

        def fill(vals):
            vals = sorted(vals)
            out = [vals[0]]
            for a, b in zip(vals, vals[1:]):
                k = max(1, math.ceil((b - a) / cell - 0.05))
                out += [a + (b - a) * i / k for i in range(1, k + 1)]
            return out

        xs, ys = fill(xs), fill(ys)
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                if b - a < 1e-4 or d - c < 1e-4:
                    continue
                mx, my = (a + b) / 2, (c + d) / 2
                if any(h[0] < mx < h[1] and h[2] < my < h[3] for h in holes):
                    continue
                self.m.quad(mat, f.p(a, c, off), f.p(b, c, off), f.p(b, d, off), f.p(a, d, off))

    def gable(self, f, base, rise, mat, holes=(), cell=0.55):
        """Triangle on top of a wall, apex above the middle."""
        cell = 99 if self.lod else cell
        holes = [] if self.lod else holes
        w = f.w
        nx = 2 if self.lod else max(2, math.ceil(w / cell))
        xs = sorted({w * i / nx for i in range(nx + 1)} | {h[k] for h in holes for k in (0, 1)})
        ny = 1 if self.lod else max(1, math.ceil(rise / cell))
        ys = sorted({base + rise * i / ny for i in range(ny + 1)} | {h[k] for h in holes for k in (2, 3)})

        def clip(poly, inside, cross):
            out = []
            for i, a in enumerate(poly):
                b = poly[(i + 1) % len(poly)]
                if inside(a):
                    out.append(a)
                if inside(a) != inside(b):
                    out.append(cross(a, b))
            return out

        k = rise / (w / 2)
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                mx, my = (a + b) / 2, (c + d) / 2
                if any(h[0] < mx < h[1] and h[2] < my < h[3] for h in holes):
                    continue
                poly = [(a, c), (b, c), (b, d), (a, d)]
                for g in (lambda p: base + p[0] * k - p[1], lambda p: base + (w - p[0]) * k - p[1]):
                    def cross(p, q, g=g):
                        t = g(p) / (g(p) - g(q))
                        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                    poly = clip(poly, lambda p, g=g: g(p) >= -1e-6, cross)
                    if not poly:
                        break
                pts = []
                for p in poly:
                    if not pts or (V((p[0], p[1])) - V((pts[-1][0], pts[-1][1]))).length > 1e-4:
                        pts.append(p)
                if len(pts) >= 3 and abs((V((pts[0][0], pts[0][1]))
                                          - V((pts[-1][0], pts[-1][1]))).length) < 1e-4:
                    pts.pop()
                if len(pts) >= 3:
                    self.m.poly(mat, [f.p(s, t) for s, t in pts])

    def reveal(self, f, h, depth, mat):
        s0, s1, t0, t1 = h
        q = self.m.quad
        q(mat, f.p(s0, t0), f.p(s0, t0, -depth), f.p(s0, t1, -depth), f.p(s0, t1))
        q(mat, f.p(s1, t0, -depth), f.p(s1, t0), f.p(s1, t1), f.p(s1, t1, -depth))
        q(mat, f.p(s1, t0), f.p(s1, t0, -depth), f.p(s0, t0, -depth), f.p(s0, t0))
        q(mat, f.p(s1, t1, -depth), f.p(s1, t1), f.p(s0, t1), f.p(s0, t1, -depth))

    # ---- openings ----
    def window(self, f, x, t0, w, h, reveal='Plaster', lit=None, shutters=False, box=False, depth=0.17,
               stone=False):
        """x = centre along the face. Returns the hole for the wall."""
        s0, s1, t1 = x - w / 2, x + w / 2, t0 + h
        lit = (R.random() < 0.6) if lit is None else lit
        glass = 'Glass_Lit' if lit else 'Glass_Dim'
        m = self.m
        frame = 'Timber'
        if self.lod:
            m.quad(glass, f.p(s0, t0, 0.02), f.p(s1, t0, 0.02), f.p(s1, t1, 0.02), f.p(s0, t1, 0.02))
            if shutters:
                for a, b in ((s0 - w / 2, s0), (s1, s1 + w / 2)):
                    m.quad('Shutter', f.p(a, t0, 0.05), f.p(b, t0, 0.05), f.p(b, t1, 0.05), f.p(a, t1, 0.05))
            return (s0, s1, t0, t1)
        self.reveal(f, (s0, s1, t0, t1), depth, reveal)
        uv0 = rnd(0, 1)
        m.quad(glass, f.p(s0, t0, -depth), f.p(s1, t0, -depth), f.p(s1, t1, -depth), f.p(s0, t1, -depth),
               uvs=[(uv0, 0), (uv0 + w / 0.8, 0), (uv0 + w / 0.8, h / 0.8), (uv0, h / 0.8)])
        d = -depth + 0.035
        for a, b in (((s0, t0 + 0.035), (s1, t0 + 0.035)), ((s0, t1 - 0.035), (s1, t1 - 0.035)),
                     ((s0 + 0.035, t0), (s0 + 0.035, t1)), ((s1 - 0.035, t0), (s1 - 0.035, t1))):
            m.beam(f.p(*a, d), f.p(*b, d), 0.07, 0.07, f.n, frame)
        lights = 3 if w > 1.6 else 2
        for i in range(1, lights):
            s = s0 + w * i / lights
            m.beam(f.p(s, t0, d), f.p(s, t1, d), 0.055, 0.08, f.n, frame)
        if h > 0.8:
            m.beam(f.p(s0, t0 + h * 0.62, d), f.p(s1, t0 + h * 0.62, d), 0.04, 0.05, f.n, frame)
        # sill and lintel
        sill = 'StoneGrey' if stone else 'Timber'
        m.beam(f.p(s0 - 0.11, t0 - 0.05, 0.03), f.p(s1 + 0.11, t0 - 0.05, 0.03), 0.1, 0.13, f.n, sill)
        m.beam(f.p(s0 - 0.13, t1 + 0.07, 0.025), f.p(s1 + 0.13, t1 + 0.07, 0.025), 0.14, 0.07, f.n, sill)
        if shutters:
            for hinge, sign in ((s0 - 0.02, -1), (s1 + 0.02, 1)):
                a = math.radians(rnd(5, 24))
                out = f.r * (sign * math.cos(a)) + f.n * math.sin(a)
                nrm = f.n * math.cos(a) - f.r * (sign * math.sin(a))
                base = f.p(hinge, t0, 0.06)
                pw = w / 2
                c = base + out * (pw / 2) + UP * (h / 2)
                m.block('Shutter', c, UP.cross(nrm) * (pw / 2), UP * (h / 2),
                        nrm * 0.022, 0.004)
                for tt in (0.17, 0.83):
                    m.beam(base + UP * h * tt + nrm * 0.028, base + out * pw * 0.92 + UP * h * tt + nrm * 0.028,
                           0.05, 0.012, nrm, 'Iron', 0.002)
                m.beam(base + out * 0.05 + UP * h * 0.19 + nrm * 0.025,
                       base + out * pw * 0.9 + UP * h * 0.8 + nrm * 0.025, 0.07, 0.018, nrm, 'Shutter', 0.002)
        if box:
            y = t0 - 0.24
            m.block('Wood', f.p(x, y, 0.15), f.r * (w / 2 + 0.05), UP * 0.085, f.n * 0.1, 0.006)
            for s in (s0 + 0.08, s1 - 0.08):
                m.beam(f.p(s, y - 0.22, 0.02), f.p(s, y - 0.08, 0.2), 0.04, 0.03, f.r, 'Iron', 0.0)
            for i in range(int(w * 7) + 2):
                self.card(f.p(rnd(s0, s1), y + rnd(0.1, 0.19), rnd(0.12, 0.25)), rnd(0.3, 0.44), f.n, 1,
                          rnd(-0.5, 0.5), rnd(-0.4, 0.5))
        return (s0, s1, t0, t1)

    def card(self, c, size, n, atlas, roll, tilt):
        """Alpha-cut foliage card. atlas 0 = ivy, 1 = flowers."""
        n = V(n).normalized()
        r = UP.cross(n).normalized()
        u = n.cross(r)
        r, u = r * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - r * math.sin(roll)
        u = (u * math.cos(tilt) + n * math.sin(tilt)).normalized()
        a, b = r * (size / 2), u * (size / 2)
        x0 = atlas * 0.5
        self.m.poly('Foliage', [c - a - b, c + a - b, c + a + b, c - a + b],
                    [(x0, 0), (x0 + 0.5, 0), (x0 + 0.5, 1), (x0, 1)])

    def ivy(self, f, x, spread, top, count, holes=()):
        def leaf(s, t, size):
            if any(h[0] - 0.1 < s < h[1] + 0.1 and h[2] - 0.1 < t < h[3] + 0.1 for h in holes):
                return
            if 0.1 < s < f.w - 0.1 and t < top + 0.3:
                self.card(f.p(s, t + 0.08, rnd(0.04, 0.13)), size, f.n, 0, rnd(-3.14, 3.14), rnd(-0.4, 0.4))

        if self.lod:
            for _ in range(count // 14):
                leaf(x + rnd(-spread, spread) * 0.5, rnd(0.2, top * 0.7), rnd(0.8, 1.2))
            return
        for stem in range(6):  # climbing shoots, thick at the root and thinning out
            s, t = x + rnd(-spread, spread) * 0.5, 0.0
            reach = top * rnd(0.4, 1.05)
            drift = rnd(-0.35, 0.35) * spread
            while t < reach:
                k = 1 - 0.55 * t / reach
                for _ in range(max(1, round(count / 34 * k))):
                    leaf(s + rnd(-0.24, 0.24) * k * (1 + spread * 0.5), t + rnd(-0.14, 0.14), rnd(0.2, 0.36) * k + 0.06)
                t += 0.17
                s += drift * 0.13 + rnd(-0.07, 0.07)

    def doorway(self, f, x, w, h, mat, interactive=True, arch=0.22):
        """Arched plank door with a dark recess. Returns the hole."""
        s0, s1 = x - w / 2, x + w / 2
        spring = h - arch
        curve = lambda s: spring + arch * math.sqrt(max(0.0, 1 - ((s - x) / (w / 2)) ** 2))
        n = 3 if self.lod else 8
        xs = [x - math.cos(i / n * math.pi) * w / 2 for i in range(n + 1)]
        m = self.m
        if self.lod:
            m.poly('Wood', [f.p(s0, 0, 0.07), f.p(s1, 0, 0.07)] + [f.p(s, curve(s), 0.07) for s in reversed(xs)])
            return (s0, s1, 0, h)
        # spandrels above the arch, arch reveal, jamb reveals
        depth = 0.2
        for a, b in zip(xs, xs[1:]):
            m.quad(mat, f.p(a, curve(a)), f.p(b, curve(b)), f.p(b, h), f.p(a, h))
            m.quad('StoneGrey', f.p(a, curve(a)), f.p(a, curve(a), -depth), f.p(b, curve(b), -depth),
                   f.p(b, curve(b)))
        for s, rev in ((s0, True), (s1, False)):
            q = [f.p(s, 0, -depth), f.p(s, 0), f.p(s, spring), f.p(s, spring, -depth)]
            m.poly('StoneGrey', q[::-1] if rev else q)
        # dressed stone surround
        for s in (s0 - 0.09, s1 + 0.09):
            y = 0.0
            i = 0
            while y < spring - 0.05:
                bh = min(rnd(0.26, 0.4), spring - y)
                bw = 0.2 + (0.08 if i % 2 else 0)
                cs = s + (-(bw - 0.18) / 2 if s < x else (bw - 0.18) / 2)
                m.block('StoneGrey', f.p(cs, y + bh / 2, 0.015), f.r * (bw / 2), UP * (bh / 2 - 0.008),
                        f.n * 0.05, 0.008)
                y += bh
                i += 1
        k = 9
        ring = []
        for i in range(k + 1):
            a = math.pi - i / k * math.pi
            ring.append((x + math.cos(a) * w / 2, spring + math.sin(a) * arch,
                         x + math.cos(a) * (w / 2 + 0.2), spring + math.sin(a) * (arch + 0.22)))
        for (ia, ib, oa, ob), (ic, id_, oc, od) in zip(ring, ring[1:]):
            pts = [(ia, ib), (oa, ob), (oc, od), (ic, id_)]
            front = [f.p(s, t, 0.055) for s, t in pts]
            back = [f.p(s, t, -0.02) for s, t in pts]
            m.poly('StoneGrey', front[::-1])
            for j in range(4):
                jj = (j + 1) % 4
                m.quad('StoneGrey', front[j], front[jj], back[jj], back[j])
        # dark recess (wider than the hole so the opened leaf stays in sight)
        a, b, z0, z1 = s0 - 0.12, s1 + 0.12, -depth, -1.6
        d = 'Dark'
        m.quad(d, f.p(a, 0.015, z1), f.p(b, 0.015, z1), f.p(b, h, z1), f.p(a, h, z1))
        m.quad(d, f.p(a, 0.015, z0), f.p(a, 0.015, z1), f.p(a, h, z1), f.p(a, h, z0))
        m.quad(d, f.p(b, 0.015, z1), f.p(b, 0.015, z0), f.p(b, h, z0), f.p(b, h, z1))
        m.quad(d, f.p(a, 0.015, z0), f.p(b, 0.015, z0), f.p(b, 0.015, z1), f.p(a, 0.015, z1))
        m.quad(d, f.p(a, h, z1), f.p(b, h, z1), f.p(b, h, z0), f.p(a, h, z0))
        # step
        m.block('StoneGrey', f.p(x, 0.05, 0.17), f.r * (w / 2 + 0.25), UP * 0.06, f.n * 0.2, 0.012)
        # the leaf, built around its hinge
        dm = self.door if interactive else m
        hinge = f.p(s0 + 0.01, 0.0, -depth + 0.075)
        if interactive:
            self.hinge = hinge
        o = V((0, 0, 0)) if interactive else hinge
        r, u, nv = f.r, UP, f.n
        P = lambda s, t, z: o + r * (s - s0 - 0.01) + u * t + nv * z
        leaf = lambda z: [P(s0 + 0.012, 0.11, z), P(s1 - 0.012, 0.11, z)] + \
                         [P(min(max(s, s0 + 0.012), s1 - 0.012), curve(s) - 0.012, z) for s in reversed(xs)]
        front, back = leaf(0.0), leaf(-0.07)
        dm.poly('Wood', front)
        dm.poly('Wood', back[::-1])
        for j in range(len(front)):
            jj = (j + 1) % len(front)
            dm.quad('Wood', front[jj], front[j], back[j], back[jj])
        for t in (0.42, spring - 0.3):
            dm.beam(P(s0 + 0.02, t, 0.014), P(s1 - 0.28, t, 0.014), 0.075, 0.022, nv, 'Iron', 0.002)
            for i in range(4):
                dm.block('Iron', P(s0 + 0.12 + i * (w - 0.45) / 3, t, 0.032), r * 0.018, u * 0.018, nv * 0.012)
        for i in range(12):
            a1, a2 = i / 12 * math.tau, (i + 1) / 12 * math.tau
            c = lambda a: P(s1 - 0.17 + math.cos(a) * 0.065, 1.03 + math.sin(a) * 0.065, 0.035)
            dm.beam(c(a1), c(a2), 0.02, 0.02, nv, 'Iron', 0.0)
        dm.block('Iron', P(s1 - 0.17, 1.12, 0.012), r * 0.05, u * 0.05, nv * 0.012)
        for i in range(1, int(w / 0.22)):  # plank joints
            s = s0 + i * w / int(w / 0.22)
            dm.beam(P(s, 0.14, 0.004), P(s, curve(s) - 0.05, 0.004), 0.012, 0.008, nv, 'Dark', 0.0)
        return (s0, s1, 0, h)

    # ---- framing ----
    def timber(self, p0, p1, w, d, n):
        if not self.lod:
            return self.m.beam(p0, p1, w, d, n)
        side = n.cross(p1 - p0).normalized() * (w / 2)
        lift = n * (d / 2)
        self.m.quad('Timber', p0 - side + lift, p1 - side + lift, p1 + side + lift, p0 + side + lift)

    def frame(self, f, t0, t1, holes=(), bay=1.25, brace=True, s0=0.0, s1=None):
        """Oak framing over a plaster field: sill and top plates, posts, mid rail, braces."""
        s1 = f.w if s1 is None else s1
        m, o = self.m, 0.012
        holes = [h for h in holes if h[3] > t0 + 0.05 and h[2] < t1 - 0.05 and h[1] > h[0]]
        rail = lambda a, b, t, w: b - a > 0.05 and self.timber(f.p(a, t, o), f.p(b, t, o), w, 0.075, f.n)
        rail(s0 - 0.02, s1 + 0.02, t0 + 0.08, 0.16)
        rail(s0 - 0.02, s1 + 0.02, t1 - 0.08, 0.17)
        marks = {s0 + 0.09, s1 - 0.09}
        for h in holes:
            marks |= {h[0] - 0.07, h[1] + 0.07}
        marks = sorted(x for x in marks if s0 + 0.08 <= x <= s1 - 0.08)
        posts = []
        for a, b in zip(marks, marks[1:]):
            posts.append(a)
            if not any(h[0] - 0.1 < (a + b) / 2 < h[1] + 0.1 for h in holes):
                k = max(1, round((b - a) / bay))
                posts += [a + (b - a) * i / k for i in range(1, k)]
        posts.append(marks[-1])
        kept = []
        for x in posts:
            if kept and x - kept[-1] < 0.17:
                continue
            kept.append(x)
            self.timber(f.p(x, t0 + 0.1, o), f.p(x + rnd(-0.015, 0.015), t1 - 0.1, o), 0.14 if x in (marks[0], marks[-1])
                   else 0.11, 0.07, f.n)
        mid = t0 + (t1 - t0) * 0.45
        for i, (a, b) in enumerate(zip(kept, kept[1:])):
            c = (a + b) / 2
            cover = [h for h in holes if h[0] - 0.1 < c < h[1] + 0.1]
            if cover:
                for h in cover:  # short studs above and below the window
                    for lo, hi in ((t0 + 0.16, h[2] - 0.12), (h[3] + 0.16, t1 - 0.16)):
                        if hi - lo > 0.2:
                            self.timber(f.p(c, lo, o), f.p(c, hi, o), 0.09, 0.06, f.n)
                continue
            if b - a < 0.25:
                continue
            rail(a + 0.05, b - 0.05, mid + rnd(-0.03, 0.03), 0.09)
            if brace and (i % 2 == 0 or i == len(kept) - 2):
                up = i == 0
                self.timber(f.p(a + 0.04, (mid if up else t0 + 0.14), o - 0.008),
                       f.p(b - 0.04, (t1 - 0.14 if up else mid), o - 0.008), 0.11, 0.06, f.n)

    def gable_frame(self, f, base, rise, holes=()):
        m, o, w = self.m, 0.014, f.w
        k = rise / (w / 2)
        top = lambda s: base + min(s, w - s) * k
        self.timber(f.p(0, base + 0.06, o), f.p(w, base + 0.06, o), 0.17, 0.09, f.n)
        for x in (w * 0.2, w * 0.35, w * 0.5, w * 0.65, w * 0.8):
            lo = base + 0.1
            for h in holes:
                if h[0] - 0.05 < x < h[1] + 0.05:
                    lo = h[3] + 0.14
            if top(x) - 0.12 - lo > 0.2:
                self.timber(f.p(x, lo, o), f.p(x, top(x) - 0.08, o), 0.11, 0.07, f.n)
        collar = base + rise * 0.56
        if not any(h[2] < collar < h[3] for h in holes):
            inset = (collar - base) / k
            self.timber(f.p(inset, collar, o), f.p(w - inset, collar, o), 0.13, 0.08, f.n)
        for a, b in ((w * 0.06, w * 0.2), (w * 0.94, w * 0.8)):
            self.timber(f.p(a, base + 0.1, o - 0.008), f.p(b, top(b) - 0.3, o - 0.008), 0.1, 0.06, f.n)

    def quoins(self, x, z0, z1, t1, t0=0.0):
        if self.lod:
            return
        for cx, cz, dx, dz in ((-x, z1, -1, 1), (x, z1, 1, 1), (-x, z0, -1, -1), (x, z0, 1, -1)):
            y, i = t0, 0
            while y < t1 - 0.1:
                h = min(rnd(0.24, 0.34), t1 - y)
                lx, lz = (0.46, 0.28) if i % 2 else (0.28, 0.46)
                self.m.block('StoneGrey', (cx - dx * (lx / 2 - 0.022), y + h / 2, cz - dz * (lz / 2 - 0.022)),
                             (lx / 2, 0, 0), (0, h / 2 - 0.008, 0), (0, 0, lz / 2), 0.011)
                y += h
                i += 1

    def plinth(self, x, z0, z1, h, mat, faces, holes):
        for k, f in faces.items():
            self.wall(f, 0, h, mat, holes.get(k, ()), off=0.05, cell=0.55)
            if self.lod:
                continue
            gaps = sorted((q[0] - 0.12, q[1] + 0.12) for q in holes.get(k, ()) if q[2] < h)
            a = -0.05
            for g0, g1 in gaps + [(f.w + 0.05, f.w + 0.05)]:
                if g0 > a:
                    self.m.quad(mat, f.p(a, h, 0.05), f.p(g0, h, 0.05), f.p(g0, h, 0), f.p(a, h, 0))
                a = g1

    # ---- roof ----
    def roof(self, axis, centre, half, H, pitch, over, ends, mat, course=0.325, sag=0.09, barge=True,
             ridge=True):
        """Gable roof. axis 'x' or 'z' = ridge direction; centre = across-ridge middle; half = wall half span;
        ends = (lo, hi) along the ridge."""
        m = self.m
        A = V((1, 0, 0)) if axis == 'x' else V((0, 0, 1))
        S = V((0, 0, 1)) if axis == 'x' else V((1, 0, 0))
        C = S * centre
        tan, cos, sin = math.tan(pitch), math.cos(pitch), math.sin(pitch)
        L = (half + over) / cos
        lo, hi = ends
        seg = 99 if self.lod else 0.55
        nu = max(1, math.ceil((hi - lo) / seg))
        us = [lo + (hi - lo) * i / nu for i in range(nu + 1)]
        nc = 1 if self.lod else max(2, round(L / course))
        c = L / nc
        ridge_y = H + half * tan
        for side in (1, -1):
            up = V((0, sin, 0)) - S * (side * cos)          # up the slope
            nrm = V((0, cos, 0)) + S * (side * sin)
            eave = C + S * (side * (half + over)) + V((0, H - over * tan, 0))

            def P(u, d, lift=0.0):
                t = (u - lo) / (hi - lo)
                k = d / L
                dip = sag * math.sin(math.pi * t) * k
                return eave + A * u + up * d + nrm * (0.13 + lift) + V((0, -dip, 0))

            flip = (axis == 'x') == (side < 0)

            def q(mat_, a, b, cc, d, uvs):
                pts, uv = [a, b, cc, d], list(uvs)
                if flip:
                    pts.reverse()
                    uv.reverse()
                m.poly(mat_, pts, uv)

            s = TILE[mat]
            for i in range(nc):
                d0, d1 = i * c, (i + 1) * c + (0.0 if i == nc - 1 else 0.03)
                shift = rnd(0, 1)
                lifts = [(0 if self.lod else 0.038 + rnd(-0.011, 0.014)) for _ in us]
                drops = [(0 if self.lod else rnd(-0.015, 0.02)) for _ in us]
                for j, (u0, u1) in enumerate(zip(us, us[1:])):
                    a, b = P(u0, d0 + drops[j], lifts[j]), P(u1, d0 + drops[j + 1], lifts[j + 1])
                    e, f_ = P(u1, d1), P(u0, d1)
                    uv = [(shift + u0 / s, d0 / s), (shift + u1 / s, d0 / s), (shift + u1 / s, d1 / s),
                          (shift + u0 / s, d1 / s)]
                    q(mat, a, b, e, f_, uv)
                    if not self.lod:  # butt end of the course
                        q(mat, P(u0, d0 + drops[j], -0.004), P(u1, d0 + drops[j + 1], -0.004), b, a,
                          [(u0 / s, 0), (u1 / s, 0), (u1 / s, 0.015), (u0 / s, 0.015)])
            # boarded underside
            for j, (u0, u1) in enumerate(zip(us, us[1:])):
                q('Wood', P(u0, L, -0.09), P(u1, L, -0.09), P(u1, 0, -0.09), P(u0, 0, -0.09),
                  [(u0, L), (u1, L), (u1, 0), (u0, 0)])
                if not self.lod:
                    q('Timber', P(u0, 0, -0.09), P(u1, 0, -0.09), P(u1, 0.0, 0.0), P(u0, 0.0, 0.0),
                      [(0, u0), (0, u1), (0.1, u1), (0.1, u0)])
            if not self.lod:  # rafter tails
                u = lo + 0.25
                while u < hi - 0.15:
                    m.beam(P(u, 0.02, -0.14), P(u, over / cos + 0.1, -0.14), 0.09, 0.1, nrm)
                    u += 0.6
            if barge:
                for u in (lo + 0.02, hi - 0.02):
                    pts = [P(u, L * k / (1 if self.lod else 4), -0.03) for k in range((1 if self.lod else 4) + 1)]
                    for a, b in zip(pts, pts[1:]):
                        m.beam(a, b, 0.2, 0.09, A, 'Timber')
        if ridge and not self.lod:
            u = lo
            top = ridge_y + 0.13 / cos + 0.01
            while u < hi - 0.05:
                t = (u + 0.2 - lo) / (hi - lo)
                c0 = C + A * u + V((0, top - 0.09 - sag * math.sin(math.pi * min(t, 1)), 0))
                m.cyl(mat, c0, 0.14, 0.125, min(0.42, hi - u + 0.02), 8, axis=A + V((0, rnd(-0.03, 0.05), 0)),
                      caps=False)
                u += 0.38
        return ridge_y

    def thatch(self, centre, half, H, pitch, over, ends):
        """Thick rounded thatch with a ridge along x."""
        m = self.m
        tan = math.tan(pitch)
        ry = H + half * tan
        ey = H - over * tan
        h = half + over
        T = 0.34
        # cross-section (z from centre, y), front to back
        prof = [(half - 0.05, H - 0.02), (h - 0.12, ey - 0.02), (h - 0.01, ey + 0.05), (h + 0.02, ey + 0.2),
                (h - 0.09, ey + 0.36)]
        for k in ((0.6,) if self.lod else (0.16, 0.34, 0.52, 0.7, 0.86)):
            prof.append(((h - 0.09) * (1 - k), ey + 0.36 + (ry + T - ey - 0.36) * k))
        prof += [(0.17, ry + T - 0.05), (0, ry + T + 0.03)]
        full = prof + [(-z, y) for z, y in reversed(prof[:-1])]
        lo, hi = ends
        nu = 2 if self.lod else math.ceil((hi - lo) / 0.3)
        us = [lo + (hi - lo) * i / nu for i in range(nu + 1)]
        rows = []
        for j, u in enumerate(us):
            t = j / nu
            row = []
            for i, (z, y) in enumerate(full):
                nz = noise.noise(V((u * 1.7, i * 0.9, 3.1))) if not self.lod else 0
                edge = 1.0 if i in (1, 2, len(full) - 2, len(full) - 3) else 0.5
                dip = 0.11 * math.sin(math.pi * t) * min(1, max(0, (y - ey) / (ry - ey)))
                inner = i in (0, len(full) - 1)
                row.append(V((u + (0 if inner else 0.05 * nz), y + (0 if inner else 0.09 * nz * edge) - dip,
                              centre + z + (0 if inner else 0.04 * nz))))
            rows.append(row)
        acc = [0.0]
        for a, b in zip(full, full[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        s = TILE['Thatch']
        for j in range(nu):
            for i in range(len(full) - 1):
                half_i = (len(full) - 1) / 2
                vv = lambda k: (acc[k] if k <= half_i else acc[-1] - acc[k]) / s
                pts = [rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]]
                m.poly('Thatch', pts, [(us[j] / s, vv(i)), (us[j + 1] / s, vv(i)), (us[j + 1] / s, vv(i + 1)),
                                       (us[j] / s, vv(i + 1))], smooth=True)
        # cut ends: only the thickness of the thatch, down to the line of the gable wall
        n = len(full)
        mid = (n - 1) // 2
        for j in (0, nu):
            row = rows[j]
            u = us[j]
            under = lambda p: V((u, min(p.y - 0.02, H + (half - abs(p.z - centre)) * tan), p.z))
            for i in range(n - 1):
                a, b = row[i], row[i + 1]
                if max(abs(a.z - centre), abs(b.z - centre)) > half + 0.001:
                    k = 0 if i < mid else n - 1  # eave nose: fan from the underside point
                    pts = [row[k], a, b]
                    if (a - row[k]).length < 1e-4 or (b - row[k]).length < 1e-4:
                        continue
                else:
                    pts = [under(a), a, b, under(b)]
                if (pts[1] - pts[0]).cross(pts[2] - pts[0]).x * (1 if j else -1) < 0:
                    pts = pts[::-1]
                m.poly('Thatch', pts)
        for side in (1, -1):  # soffit seen under the overhang
            pts = [V((lo, H - 0.02, centre + side * half)), V((hi, H - 0.02, centre + side * half)),
                   V((hi, ry - 0.02, centre)), V((lo, ry - 0.02, centre))]
            m.poly('Wood', pts[::-1] if side > 0 else pts)
        if self.lod:
            return ry + T
        # ridge cap with scalloped edge and hazel spars
        cy = ry + T + 0.07
        step = (hi - lo) / nu
        for j in range(nu):
            u0, u1 = us[j], us[j + 1]
            um = (u0 + u1) / 2
            dip = lambda u: 0.11 * math.sin(math.pi * (u - lo) / (hi - lo))
            for side in (1, -1):
                d = 0.62 + (0.16 if j % 2 else 0)
                a = V((u0, cy - dip(u0), centre))
                b = V((u1, cy - dip(u1), centre))
                e = V((u1, cy - 0.62 * tan - dip(u1) - 0.02, centre + side * 0.62))
                f_ = V((um, cy - d * tan - dip(um) - 0.02, centre + side * d))
                g = V((u0, cy - 0.62 * tan - dip(u0) - 0.02, centre + side * 0.62))
                pts = [a, g, f_, e, b]
                m.poly('Thatch', pts if side > 0 else pts[::-1],
                       None, smooth=False)
                for k in (0.14, 0.45):
                    y = lambda u: cy - k * tan - dip(u) + 0.02
                    p0, p1 = V((u0, y(u0), centre + side * k)), V((u1, y(u1), centre + side * k))
                    m.beam(p0, p1, 0.035, 0.035, (0, 1, side), 'Timber', 0.004)
                m.beam((u0, cy - 0.16 * tan - dip(u0) + 0.035, centre + side * 0.16),
                       (u1, cy - 0.43 * tan - dip(u1) + 0.035, centre + side * 0.43), 0.025, 0.025, (0, 1, side),
                       'Timber', 0.0)
        return ry + T

    # ---- extras ----
    def chimney(self, x, z, w, d, y0, y1, mat='Stone', pots=2):
        m = self.m
        n = 1 if self.lod else max(1, round((y1 - y0) / 0.6))
        for i in range(n):
            m.box(mat, x - w / 2, x + w / 2, y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n, z - d / 2,
                  z + d / 2, skip=('+y', '-y'))
        m.box('StoneGrey', x - w / 2 - 0.08, x + w / 2 + 0.08, y1, y1 + 0.12, z - d / 2 - 0.08, z + d / 2 + 0.08,
              0.012)
        top = y1 + 0.12
        if not self.lod:
            for i in range(pots):
                px = x + (i - (pots - 1) / 2) * w * 0.45
                m.cyl('Tiles', (px, top, z), 0.12, 0.09, 0.34, 8, caps=False)
                m.cyl('Dark', (px, top, z), 0.085, 0.085, 0.3, 8)
        self.chimneys.append((x, top + 0.34, z))

    def sign(self, f, s, t, panel, reach=0.85):
        m = self.m
        if self.lod:
            return
        m.beam(f.p(s, t + 0.62, 0.0), f.p(s, t + 0.62, reach + 0.1), 0.05, 0.05, f.r, 'Iron', 0.0)
        m.beam(f.p(s, t + 0.2, 0.0), f.p(s, t + 0.6, reach * 0.6), 0.035, 0.035, f.r, 'Iron', 0.0)
        for off in (0.28, reach - 0.08):
            m.beam(f.p(s, t + 0.5, off), f.p(s, t + 0.62, off), 0.02, 0.02, f.r, 'Iron', 0.0)
        c = f.p(s, t + 0.2, (reach + 0.2) / 2)
        hx, hy = f.n * 0.31, UP * 0.31
        m.block('Wood', c, hx, hy, f.r * 0.025, 0.004)
        for side in (1, -1):
            o = c + f.r * (side * 0.029)
            a = hx * (-side)
            pts = [o - a - hy, o + a - hy, o + a + hy, o - a + hy]
            x0 = panel * 0.5
            uv = [(x0, 0), (x0 + 0.5, 0), (x0 + 0.5, 1), (x0, 1)]
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if n.dot(f.r * side) < 0:
                pts.reverse()
                uv.reverse()
            m.poly('Sign', pts, uv)

    def lantern(self, f, s, t):
        m = self.m
        if self.lod:
            m.block('Glass_Lit', f.p(s, t, 0.2), f.r * 0.09, UP * 0.13, f.n * 0.09)
            return
        m.beam(f.p(s, t + 0.3, 0.0), f.p(s, t + 0.3, 0.24), 0.03, 0.03, f.r, 'Iron', 0.0)
        c = f.p(s, t, 0.22)
        m.cyl('Glass_Lit', c - UP * 0.14, 0.075, 0.11, 0.26, 6, caps=True, smooth=False)
        m.cyl('Iron', c + UP * 0.12, 0.15, 0.02, 0.12, 6, smooth=False)
        m.cyl('Iron', c - UP * 0.19, 0.04, 0.085, 0.05, 6, smooth=False)
        for i in range(6):
            a = i / 6 * math.tau
            d = V((math.cos(a), 0, math.sin(a)))
            # ponytail: thin square bars, not wrought scrollwork; fine at street distance
            m.beam(c + d * 0.08 - UP * 0.15, c + d * 0.115 + UP * 0.13, 0.016, 0.016, d, 'Iron', 0.0)

    def barrel(self, x, z, r=0.32, h=0.9):
        m = self.m
        if self.lod:
            m.cyl('Wood', (x, 0, z), r, r, h, 6)
            return
        for y0, y1, r0, r1 in ((0, h * .3, r * .84, r), (h * .3, h * .7, r, r), (h * .7, h, r, r * .84)):
            m.cyl('Wood', (x, y0, z), r0, r1, y1 - y0, 14, caps=False)
        m.cyl('Wood', (x, h - 0.06, z), r * .8, r * .8, 0.02, 14)
        for y, rr in ((0.06, r * .88), (h * .3, r * 1.01), (h * .7, r * 1.01), (h - 0.1, r * .9)):
            m.cyl('Iron', (x, y, z), rr + 0.008, rr + 0.008, 0.05, 14, caps=False)


# ======================================================================================= the four types
def cottage(b):
    X, z0, Z, H = 3.12, -2.7, 2.85, 2.95
    F = faces_of(X, z0, Z)
    f, bk, l, r = F['f'], F['b'], F['l'], F['r']
    holes = {k: [] for k in F}
    cx = f.w / 2
    door = b.doorway(f, cx - 0.55, 1.1, 2.15, 'Plaster')
    holes['f'] = [door, b.window(f, cx + 1.6, 0.95, 1.05, 1.0, shutters=True, box=True, lit=True),
                  b.window(f, cx - 2.2, 1.05, 0.72, 0.85, shutters=True)]
    holes['b'] = [b.window(bk, cx - 1.55, 1.0, 0.95, 0.95, shutters=True),
                  b.window(bk, cx + 1.55, 1.0, 0.95, 0.95, box=True)]
    holes['r'] = [b.window(r, r.w / 2, 1.0, 0.8, 0.9, shutters=True)]
    holes['l'] = []
    b.plinth(X, z0, Z, 0.55, 'Stone', F, holes)
    pitch = math.radians(48)
    cz, half = (z0 + Z) / 2, (Z - z0) / 2
    rise = half * math.tan(pitch)
    for k, face in F.items():
        b.wall(face, 0.55, H, 'Plaster', holes[k])
        b.frame(face, 0.55, H, holes[k])
    for k, face in (('l', l), ('r', r)):
        gh = [b.window(face, face.w / 2, H + 0.45, 0.6, 0.65)] if k == 'r' else []
        b.gable(face, H, rise, 'Plaster', gh)
        b.gable_frame(face, H, rise, gh)
    b.thatch(cz, half, H, pitch, 0.42, (-X - 0.36, X + 0.36))
    # outside stone chimney on the left gable
    b.m.box('Stone', -X - 0.34, -X + 0.02, 0, 2.3, -0.75, 0.55, 0.01)
    b.m.box('StoneGrey', -X - 0.36, -X + 0.04, 2.3, 2.45, -0.78, 0.58, 0.01)
    b.chimney(-X - 0.14, -0.1, 0.42, 0.66, 2.45, 6.25, pots=1)
    b.ivy(f, f.w - 0.15, 0.7, 2.3, 90, holes['f'])
    b.ivy(bk, 0.7, 1.0, 2.6, 110, holes['b'])
    if not b.lod:  # leaning tools and a water butt
        b.barrel(X - 0.3, z0 - 0.27, 0.27, 0.8)
        b.m.beam((2.65, 0.02, Z + 0.34), (2.78, 1.5, Z + 0.06), 0.035, 0.035, (0, 0, 1), 'Timber', 0.0)


def jetty(b, F_up, H1, x_g, z_g1, x_u, z_u1, z_u0, z_g0):
    """Joist ends and corner braces under an overhanging upper floor, plus its soffit."""
    m = b.m
    m.quad('Wood', (-x_u, H1, z_u0), (x_u, H1, z_u0), (x_u, H1, z_u1), (-x_u, H1, z_u1))
    if b.lod:
        return
    f = F_up['f']
    s = 0.12
    while s < f.w:
        x = -x_u + s
        m.beam((x, H1 - 0.08, z_g1 - 0.15), (x, H1 - 0.08, z_u1 + 0.02), 0.13, 0.14, (0, 1, 0))
        s += 0.52
    m.beam((-x_u - 0.02, H1 + 0.03, z_u1 - 0.02), (x_u + 0.02, H1 + 0.03, z_u1 - 0.02), 0.2, 0.14, (0, 0, 1))
    for sx in (-1, 1):
        x = sx * (x_g - 0.02)
        pts = [V((x, H1 - 0.75, z_g1 + 0.04)), V((x, H1 - 0.48, z_g1 + 0.09)), V((x, H1 - 0.28, z_g1 + 0.19)),
               V((x, H1 - 0.14, z_u1 - 0.04))]
        for a, c in zip(pts, pts[1:]):
            m.beam(a, c, 0.11, 0.13, (1, 0, 0))


def townhouse(b):
    xg, zg0, zg1, H1 = 3.1, -3.35, 3.35, 2.95
    xu, zu0, zu1, H2 = 3.25, -3.42, 3.68, 5.6
    G, U = faces_of(xg, zg0, zg1), faces_of(xu, zu0, zu1)
    cx = G['f'].w / 2
    hg = {
        'f': [b.doorway(G['f'], cx + 1.75, 1.1, 2.3, 'Stone'),
              b.window(G['f'], cx - 0.85, 1.0, 2.3, 1.2, reveal='Stone', stone=True, lit=True)],
        'b': [b.doorway(G['b'], cx - 1.6, 1.0, 2.15, 'Stone', interactive=False),
              b.window(G['b'], cx + 1.2, 1.05, 1.0, 1.0, reveal='Stone', stone=True)],
        'l': [b.window(G['l'], G['l'].w / 2 + 0.9, 1.15, 0.75, 0.9, reveal='Stone', stone=True)],
        'r': [b.window(G['r'], G['r'].w / 2 - 0.9, 1.15, 0.75, 0.9, reveal='Stone', stone=True)],
    }
    for k, face in G.items():
        b.wall(face, 0, H1, 'Stone', hg[k], cell=0.5)
    b.quoins(xg, zg0, zg1, H1 - 0.05)
    if not b.lod:  # shop counter let down below the window, with wares
        f = G['f']
        b.m.block('Wood', f.p(cx - 0.85, 0.86, 0.22), f.r * 1.2, UP * 0.03, f.n * 0.22, 0.006)
        for s in (-1.9, 0.2):
            b.m.beam(f.p(cx + s, 0.5, 0.01), f.p(cx + s, 0.84, 0.36), 0.05, 0.05, f.r, 'Timber', 0.0)
        for i in range(9):
            s = cx - 1.85 + i * 0.25
            if i % 3 == 2:
                b.m.block('Wood', f.p(s, 0.97, 0.2), f.r * 0.09, UP * 0.08, f.n * 0.11, 0.01)
            else:
                b.m.cyl('Tiles', f.p(s, 0.89, 0.2 + rnd(-.07, .07)), 0.085, 0.05, rnd(.14, .24), 8)
    jetty(b, U, H1, xg, zg1, xu, zu1, zu0, zg0)
    cu = U['f'].w / 2
    hu = {
        'f': [b.window(U['f'], cu - 1.5, 3.7, 1.0, 1.25, shutters=True, box=True),
              b.window(U['f'], cu + 1.5, 3.7, 1.0, 1.25, shutters=True, box=True)],
        'b': [b.window(U['b'], cu - 1.4, 3.75, 0.95, 1.15, shutters=True),
              b.window(U['b'], cu + 1.4, 3.75, 0.95, 1.15)],
        'l': [b.window(U['l'], U['l'].w / 2 - 1.5, 3.8, 0.85, 1.05, shutters=True),
              b.window(U['l'], U['l'].w / 2 + 1.5, 3.8, 0.85, 1.05)],
        'r': [b.window(U['r'], U['r'].w / 2, 3.8, 0.85, 1.05, shutters=True)],
    }
    for k, face in U.items():
        b.wall(face, H1, H2, 'Plaster', hu[k])
        b.frame(face, H1, H2, hu[k], bay=1.05)
    pitch = math.radians(50)
    rise = xu * math.tan(pitch)
    for k in ('f', 'b'):
        face = U[k]
        gh = [b.window(face, face.w / 2, H2 + 0.65, 0.95, 1.05, shutters=(k == 'f'), lit=(k == 'f'))]
        b.gable(face, H2, rise, 'Plaster', gh)
        b.gable_frame(face, H2, rise, gh)
    ry = b.roof('z', 0, xu, H2, pitch, 0.27, (zu0 - 0.22, zu1 + 0.22), 'Tiles')
    if not b.lod:  # hoist beam, rope and hook
        y = ry - 0.95
        b.m.beam((0, y, zu1 - 0.1), (0, y, zu1 + 0.62), 0.16, 0.16, (1, 0, 0))
        b.m.beam((0, y - 0.6, zu1 + 0.05), (0, y - 0.06, zu1 + 0.45), 0.08, 0.08, (1, 0, 0))
        b.m.beam((0, y - 1.15, zu1 + 0.55), (0, y - 0.08, zu1 + 0.55), 0.028, 0.028, (1, 0, 0), 'Wood', 0.0)
        b.m.block('Iron', (0, y - 1.2, zu1 + 0.55), (0.05, 0, 0), (0, 0.07, 0), (0, 0, 0.03))
    b.chimney(-1.9, -1.5, 0.75, 0.6, H2 + 0.8, ry + 0.55)
    b.ivy(G['r'], G['r'].w - 0.5, 1.1, 3.0, 100, hg['r'])
    b.ivy(G['b'], G['b'].w - 0.6, 0.9, 2.8, 70, hg['b'])


def smithy(b):
    X, z0, z1, H = 4.2, -3.35, 3.35, 3.3
    F = faces_of(X, z0, z1)
    f = F['f']
    cx = f.w / 2
    door = b.doorway(f, cx - 2.45, 1.4, 2.5, 'StoneGrey', arch=0.4)
    forge = (cx - 0.35, cx + 2.45, 0.95, 2.45)
    holes = {
        'f': [door, forge],
        'b': [b.window(F['b'], cx - 2.0, 1.2, 0.9, 1.0, reveal='StoneGrey', stone=True),
              b.window(F['b'], cx + 2.0, 1.2, 0.9, 1.0, reveal='StoneGrey', stone=True)],
        'l': [b.window(F['l'], F['l'].w / 2, 1.2, 0.95, 1.05, reveal='StoneGrey', stone=True, shutters=True)],
        'r': [b.window(F['r'], F['r'].w / 2 - 1.1, 1.3, 0.8, 0.9, reveal='StoneGrey', stone=True)],
    }
    for k, face in F.items():
        b.wall(face, 0, H, 'StoneGrey', holes[k], cell=0.5)
    b.quoins(X, z0, z1, H)
    s0, s1, t0, t1 = forge
    m = b.m
    if b.lod:
        m.quad('Glass_Forge', f.p(s0, t0, 0.02), f.p(s1, t0, 0.02), f.p(s1, t1, 0.02), f.p(s0, t1, 0.02),
               uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    else:
        b.reveal(f, forge, 0.4, 'StoneGrey')
        m.quad('Glass_Forge', f.p(s0, t0, -0.4), f.p(s1, t0, -0.4), f.p(s1, t1, -0.4), f.p(s0, t1, -0.4),
               uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        m.beam(f.p(s0 - 0.15, t0 - 0.06, 0.02), f.p(s1 + 0.15, t0 - 0.06, 0.02), 0.13, 0.2, f.n, 'Stone')
        m.beam(f.p(s0 - 0.25, t1 + 0.12, 0.03), f.p(s1 + 0.25, t1 + 0.12, 0.03), 0.26, 0.14, f.n, 'Timber')
        for i in range(1, 7):
            s = s0 + (s1 - s0) * i / 7
            m.beam(f.p(s, t0, -0.1), f.p(s, t1, -0.1), 0.028, 0.028, f.n, 'Iron', 0.0)
        for t in (t0 + 0.5, t1 - 0.4):
            m.beam(f.p(s0, t, -0.1), f.p(s1, t, -0.1), 0.028, 0.028, f.n, 'Iron', 0.0)
    # lean-to roof over the forge window on timber brackets
    yb, yf, reach = 3.12, 2.74, 0.85
    xa, xb = -1.1, 3.0
    n = 1 if b.lod else 3
    for i in range(n):
        a0, a1 = i / n, (i + 1) / n + (0 if b.lod or i == n - 1 else 0.08)
        lift = 0 if b.lod else 0.035
        P = lambda x, a, l=0.0: V((x, yf + (yb - yf) * a + l, z1 + reach * (1 - a)))
        m.quad('Slate', P(xa, a0, lift), P(xb, a0, lift), P(xb, a1), P(xa, a1),
               uvs=[(xa / 2.4, a0 * 0.5), (xb / 2.4, a0 * 0.5), (xb / 2.4, a1 * 0.5), (xa / 2.4, a1 * 0.5)])
    m.quad('Wood', (xa, yb - 0.05, z1), (xb, yb - 0.05, z1), (xb, yf - 0.05, z1 + reach), (xa, yf - 0.05, z1 + reach))
    if not b.lod:
        for x in (xa + 0.1, (xa + xb) / 2, xb - 0.1):
            m.beam((x, yf - 0.11, z1 + reach - 0.05), (x, yb - 0.11, z1), 0.1, 0.11, (1, 0, 0))
        for x in (xa + 0.1, xb - 0.1):
            m.beam((x, 2.05, z1 + 0.02), (x, yf - 0.1, z1 + 0.58), 0.1, 0.1, (1, 0, 0))
        m.beam((xa, yf - 0.07, z1 + reach - 0.05), (xb, yf - 0.07, z1 + reach - 0.05), 0.11, 0.11, (0, 0, 1))
        # horseshoes, hanging tools, grindstone, split logs
        for i in range(5):
            s = cx - 1.55 + (i % 2) * 0.34
            t = 2.25 - i * 0.24
            for j in range(7):
                a0, a1 = math.radians(-40 + j * 37), math.radians(-40 + (j + 1) * 37)
                m.beam(f.p(s + 0.085 * math.cos(a0), t + 0.085 * math.sin(a0), 0.03),
                       f.p(s + 0.085 * math.cos(a1), t + 0.085 * math.sin(a1), 0.03), 0.028, 0.018, f.n, 'Iron', 0)
        m.beam(f.p(cx + 2.8, 2.05, 0.05), f.p(cx + 3.95, 2.05, 0.05), 0.07, 0.04, f.n, 'Timber')
        for i, ln in enumerate((0.75, 0.6, 0.85, 0.55)):
            s = cx + 2.95 + i * 0.29
            m.beam(f.p(s, 2.02, 0.09), f.p(s + 0.02, 2.02 - ln, 0.09), 0.03, 0.025, f.n, 'Timber', 0)
            m.block('Iron', f.p(s + 0.02, 2.02 - ln, 0.09), f.r * (0.09 if i % 2 else 0.05), UP * 0.05,
                    f.n * 0.035, 0.004)
        gx, gz = 3.5, z1 + 0.28
        m.cyl('StoneGrey', (gx - 0.07, 0.68, gz), 0.36, 0.36, 0.14, 18, axis=(1, 0, 0), smooth=False)
        for sx in (-0.16, 0.16):
            for sz in (-0.24, 0.24):
                m.beam((gx + sx, 0, gz + sz), (gx + sx, 0.72, gz + sz * 0.2), 0.07, 0.07, (1, 0, 0))
        m.beam((gx - 0.25, 0.68, gz), (gx + 0.3, 0.68, gz), 0.04, 0.04, (0, 0, 1), 'Iron', 0)
    for row in range(1 if b.lod else 4):
        for i in range(0 if b.lod else 7 - row):
            z = -1.4 + i * 0.22 + row * 0.11
            m.cyl('Timber', (X + 0.01, 0.1 + row * 0.19, z), 0.105, 0.1, 0.27 + rnd(-0.03, 0.02), 8, axis=(1, 0, 0),
                  smooth=False)
    pitch = math.radians(40)
    half = (z1 - z0) / 2
    cz = (z0 + z1) / 2
    rise = half * math.tan(pitch)
    for k in ('l', 'r'):
        face = F[k]
        gh = [b.window(face, face.w / 2, H + 0.5, 0.7, 0.75)]
        b.gable(face, H, rise, 'Plaster', gh)
        b.gable_frame(face, H, rise, gh)
    ry = b.roof('x', cz, half, H, pitch, 0.34, (-X - 0.26, X + 0.26), 'Slate', course=0.34)
    b.chimney(1.7, -1.9, 1.05, 0.85, H - 0.1, ry + 1.35)
    b.sign(f, 0.28, 2.15, 1)
    b.ivy(F['b'], F['b'].w - 0.8, 1.3, 2.9, 90, holes['b'])


def tavern(b):
    xg, zg0, zg1, H1 = 4.2, -3.82, 3.82, 3.05
    xu, zu0, zu1, H2 = 4.35, -3.92, 4.12, 5.75
    G, U = faces_of(xg, zg0, zg1), faces_of(xu, zu0, zu1)
    f = G['f']
    cx = f.w / 2
    hg = {
        'f': [b.doorway(f, cx, 1.4, 2.5, 'Stone', arch=0.35),
              b.window(f, cx - 2.35, 0.95, 1.6, 1.3, reveal='Stone', stone=True, lit=True),
              b.window(f, cx + 2.35, 0.95, 1.6, 1.3, reveal='Stone', stone=True, lit=True)],
        'b': [b.doorway(G['b'], cx + 2.0, 1.1, 2.25, 'Stone', interactive=False),
              b.window(G['b'], cx - 2.2, 1.1, 1.1, 1.1, reveal='Stone', stone=True),
              b.window(G['b'], cx, 1.1, 1.1, 1.1, reveal='Stone', stone=True)],
        'l': [b.window(G['l'], G['l'].w / 2 - 1.2, 1.1, 0.95, 1.1, reveal='Stone', stone=True),
              b.window(G['l'], G['l'].w / 2 + 1.4, 1.1, 0.95, 1.1, reveal='Stone', stone=True)],
        'r': [b.window(G['r'], G['r'].w / 2, 1.1, 0.95, 1.1, reveal='Stone', stone=True)],
    }
    for k, face in G.items():
        b.wall(face, 0, H1, 'Stone', hg[k], cell=0.5)
    b.quoins(xg, zg0, zg1, H1 - 0.05)
    jetty(b, U, H1, xg, zg1, xu, zu1, zu0, zg0)
    cu = U['f'].w / 2
    hu = {
        'f': [b.window(U['f'], cu + x, 3.85, 0.95, 1.2, shutters=True, box=abs(x) < 2)
              for x in (-3.05, -1.05, 1.05, 3.05)],
        'b': [b.window(U['b'], cu + x, 3.9, 0.95, 1.15, shutters=(x < 0)) for x in (-2.6, 0.0, 2.6)],
        'l': [b.window(U['l'], U['l'].w / 2 + x, 3.9, 0.9, 1.15, shutters=True) for x in (-1.7, 1.7)],
        'r': [b.window(U['r'], U['r'].w / 2 + x, 3.9, 0.9, 1.15, shutters=True) for x in (-1.7, 1.7)],
    }
    for k, face in U.items():
        b.wall(face, H1, H2, 'Plaster', hu[k])
        b.frame(face, H1, H2, hu[k], bay=1.0)
    pitch = math.radians(47)
    half = (zu1 - zu0) / 2
    cz = (zu0 + zu1) / 2
    rise = half * math.tan(pitch)
    for k in ('l', 'r'):
        face = U[k]
        gh = [b.window(face, face.w / 2, H2 + 0.75, 1.0, 1.1, shutters=True)]
        b.gable(face, H2, rise, 'Plaster', gh)
        b.gable_frame(face, H2, rise, gh)
    ry = b.roof('x', cz, half, H2, pitch, 0.3, (-xu - 0.15, xu + 0.15), 'Tiles')
    # dormers
    for x in (-2.0, 2.0):
        zf, w, y0, y1 = cz + 3.3, 0.68, 6.45, 7.72
        face = Face(x, zf, (0, 0, 1), w)
        hole = b.window(face, w, y0 + 0.36, 0.8, 0.76, lit=(x < 0))
        b.wall(face, y0, y1, 'Plaster', [hole])
        dp = math.radians(48)
        dr = w * math.tan(dp)
        b.gable(face, y1, dr, 'Plaster')
        back = lambda y: cz + (ry - y) / math.tan(pitch) - 0.1
        for sx in (-1, 1):
            pts = [V((x + sx * w, y0 - 0.3, zf)), V((x + sx * w, y0 - 0.3, back(y0 - 0.3))),
                   V((x + sx * w, y1, back(y1))), V((x + sx * w, y1, zf))]
            b.m.poly('Plaster', pts if sx > 0 else pts[::-1])
        if not b.lod:
            for sx in (-1, 1):
                b.m.beam(face.p(w + sx * (w - 0.05), y0 - 0.1, 0.012), face.p(w + sx * (w - 0.05), y1, 0.012),
                         0.1, 0.07, face.n)
            b.m.beam(face.p(0, y1, 0.014), face.p(w * 2, y1, 0.014), 0.11, 0.08, face.n)
        b.roof('z', x, w, y1, dp, 0.17, (back(y1 + dr * 0.75), zf + 0.22), 'Tiles', sag=0.0)
    for x in (-3.0, 3.0):
        b.chimney(x, -1.2, 0.8, 0.65, H2 + 1.5, ry + 0.65)
    b.lantern(f, cx - 1.12, 2.05)
    b.lantern(f, cx + 1.12, 2.05)
    b.sign(f, f.w - 0.32, 2.15, 0, reach=0.8)
    b.barrel(-3.75, zg1 + 0.27, 0.3, 0.88)
    b.barrel(-3.1, zg1 + 0.23, 0.26, 0.75)
    b.ivy(G['l'], G['l'].w - 0.4, 1.0, 3.0, 80, hg['l'])
    b.ivy(G['b'], 0.7, 1.1, 3.0, 90, hg['b'])


TYPES = {'Cottage': cottage, 'Townhouse': townhouse, 'Smithy': smithy, 'Tavern': tavern}


# ======================================================================================= Blender side
def image(name, data=False):
    img = bpy.data.images.load(os.path.join(TEX, name + '.webp'))
    if data:
        img.colorspace_settings.name = 'Non-Color'
    return img


def material(name, diff=None, nor=None, arm=None, rough=0.9, metal=0.0, colour=(1, 1, 1), emit=None,
             alpha=False, double=False, nstr=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Base Color'].default_value = (*colour, 1)

    def tex(img):
        node = nt.nodes.new('ShaderNodeTexImage')
        node.image = img
        return node

    if diff:
        t = tex(image(diff))
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
        if alpha:
            clip = nt.nodes.new('ShaderNodeMath')
            clip.operation = 'GREATER_THAN'
            clip.inputs[1].default_value = 0.5
            nt.links.new(t.outputs['Alpha'], clip.inputs[0])
            nt.links.new(clip.outputs[0], bsdf.inputs['Alpha'])
    if nor:
        t = tex(image(nor, True))
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = nstr
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if arm:
        t = tex(image(arm, True))
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], sep.inputs['Color'])
        nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    if emit:
        t = tex(image(emit))
        nt.links.new(t.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not double
    return m


def materials():
    pbr = lambda n, t, **kw: material(n, t + '_diff', t + '_nor', t + '_arm', **kw)
    mats = [
        pbr('Stone', 'stone', nstr=1.2), pbr('StoneGrey', 'stonegrey', nstr=1.2),
        pbr('Plaster', 'plaster', nstr=0.7), pbr('Timber', 'timber'), pbr('Wood', 'planks'),
        pbr('Shutter', 'planks'), pbr('Tiles', 'tiles', nstr=1.2), pbr('Slate', 'slate'),
        pbr('Thatch', 'thatch', nstr=1.4),
        material('Iron', rough=0.48, metal=0.85, colour=(0.035, 0.032, 0.03)),
        material('Dark', rough=1.0, colour=(0.004, 0.003, 0.002)),
        material('Glass_Lit', 'glass_diff', rough=0.12, emit='glass_emit'),
        material('Glass_Dim', 'glass_diff', rough=0.12, emit='glass_emit'),
        material('Glass_Forge', rough=0.9, colour=(0.02, 0.012, 0.008), emit='forge'),
        material('Sign', 'sign', rough=0.65),
        material('Foliage', 'foliage', rough=0.75, alpha=True, double=True),
    ]
    return {m.name: m for m in mats}


to_b = lambda p: Vector((p.x, -p.z, p.y))


def hemisphere(n):
    g = math.pi * (3 - math.sqrt(5))
    out = []
    for i in range(n):
        r = math.sqrt((i + 0.5) / n)
        out.append((r * math.cos(i * g), r * math.sin(i * g), math.sqrt(1 - r * r)))
    return out


RAYS = hemisphere(20)


def bake(meshes):
    """Per-corner ambient occlusion plus grime, in glTF space. meshes: [(Mesh, offset)]"""
    verts, polys = [], []
    for mesh, off in meshes:
        for mat, pts, _, _ in mesh.faces:
            if mat in ('Foliage', 'Dark'):
                continue
            polys.append(list(range(len(verts), len(verts) + len(pts))))
            verts += [p + off for p in pts]
    e = 30.0
    polys.append(list(range(len(verts), len(verts) + 4)))
    verts += [V((-e, -0.01, -e)), V((-e, -0.01, e)), V((e, -0.01, e)), V((e, -0.01, -e))]
    bvh = BVHTree.FromPolygons(verts, polys)
    cache = {}
    result = []
    for mesh, off in meshes:
        cols = []
        for mat, pts, _, _ in mesh.faces:
            c = sum(pts, V((0, 0, 0))) / len(pts) + off
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if n.length < 1e-9 and len(pts) > 3:
                n = (pts[2] - pts[0]).cross(pts[3] - pts[0])
            n = n.normalized() if n.length > 1e-12 else UP
            u = n.orthogonal().normalized()
            w = n.cross(u)
            face = []
            for p in pts:
                p = p + off
                key = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                ao = cache.get(key)
                if ao is None:
                    o = p.lerp(c, 0.12) + n * 0.012
                    occ = 0.0
                    for dx, dy, dz in RAYS:
                        hit = bvh.ray_cast(o, u * dx + w * dy + n * dz, 1.3)
                        if hit[3] is not None:
                            occ += 1 - 0.6 * hit[3] / 1.3
                    ao = cache[key] = 1 - 0.72 * occ / len(RAYS)
                k = ao
                if mat in ('Foliage',):
                    k = 0.75 + 0.35 * noise.noise(p * 2.3)
                elif mat.startswith('Glass') or mat == 'Sign':
                    k = max(k, 0.8)
                elif mat == 'Dark':
                    k = 1.0
                else:
                    # rising damp, moss tone near the ground, blotchy weathering
                    g = min(1.0, max(0.0, (p.y - 0.05) / 0.9 + 0.3 * noise.noise(p * 1.9)))
                    k *= 0.66 + 0.34 * g
                    k *= 1.0 + 0.11 * noise.noise(p * 0.75 + V((7, 3, 1)))
                col = (k, k, k)
                if mat not in ('Foliage', 'Dark', 'Sign') and not mat.startswith('Glass'):
                    moss = max(0.0, noise.noise(p * 1.1 + V((2, 9, 4))) - 0.12)
                    if p.y < 0.7 and mat in ('Stone', 'StoneGrey', 'Plaster'):
                        moss *= 1.6 * (1 - p.y / 0.7)
                    elif mat in ('Thatch', 'Tiles', 'Slate'):
                        moss *= 0.9
                    else:
                        moss = 0.0
                    col = (k * (1 - 0.55 * moss), k * (1 - 0.15 * moss), k * (1 - 0.6 * moss))
                face.append(col)
            cols.append(face)
        result.append(cols)
    return result


def to_object(name, mesh, cols, mats):
    names = sorted({f[0] for f in mesh.faces})
    verts, faces, midx, uvs, colours, smooth = [], [], [], [], [], []
    shared = {}
    for (mat, pts, uv, sm), col in zip(mesh.faces, cols):
        ids = []
        for p in pts:
            if sm:
                key = (mat, round(p.x, 4), round(p.y, 4), round(p.z, 4))
                if key not in shared:
                    shared[key] = len(verts)
                    verts.append(to_b(p))
                ids.append(shared[key])
            else:
                ids.append(len(verts))
                verts.append(to_b(p))
        if len(set(ids)) < len(ids):
            continue
        faces.append(ids)
        midx.append(names.index(mat))
        uvs += uv
        colours += col
        smooth.append(sm)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for n in names:
        me.materials.append(mats[n])
    me.polygons.foreach_set('material_index', midx)
    me.polygons.foreach_set('use_smooth', smooth)
    layer = me.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', [c for uv in uvs for c in uv])
    attr = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    attr.data.foreach_set('color', [c for col in colours for c in (*col, 1.0)])
    me.color_attributes.active_color = attr
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob['hero'] = True
    return ob


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials()
    roots = {}
    for i, (kind, fn) in enumerate(TYPES.items()):
        for lod in (0, 1):
            b = House(kind, lod, 100 + i)
            fn(b)
            if lod:
                (cols,) = bake([(b.m, V((0, 0, 0)))])
                root = to_object(f'House_{kind}_LOD1', b.m, cols, mats)
                log(kind, 'LOD1 tris', b.m.tris())
                assert b.m.tris() < 2000, f'{kind} LOD1 over budget: {b.m.tris()}'
            else:
                cols, dcols = bake([(b.m, V((0, 0, 0))), (b.door, b.hinge)])
                root = to_object(f'House_{kind}', b.m, cols, mats)
                door = to_object(f'Door_{kind}', b.door, dcols, mats)
                door.parent = root
                door.location = to_b(b.hinge)
                for j, c in enumerate(b.chimneys):
                    e = bpy.data.objects.new(f'Chimney_{kind}_{j}', None)
                    bpy.context.scene.collection.objects.link(e)
                    e.parent = root
                    e.location = to_b(V(c))
                pts = [p for f in b.m.faces for p in f[1]]
                lo = [round(min(p[k] for p in pts), 2) for k in range(3)]
                hi = [round(max(p[k] for p in pts), 2) for k in range(3)]
                log(kind, 'LOD0 tris', b.m.tris(), '+ door', b.door.tris(), 'bounds', lo, hi,
                    'hinge', [round(v, 2) for v in b.hinge], 'chimneys',
                    [[round(v, 2) for v in c] for c in b.chimneys])
            roots[root.name] = root
    return roots


def export():
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=GLB, export_format='GLB', export_yup=True, export_apply=False,
        export_image_format='WEBP', export_image_quality=80,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_texcoord_quantization=12,
        export_draco_color_quantization=8, export_vertex_color='ACTIVE',
        export_active_vertex_color_when_no_material=True, export_extras=False, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    log('glb', round(os.path.getsize(GLB) / 1e6, 2), 'MB')


VIEWS = (('all', 40, (7, -33, 9), (0, 0, 4)),
         ('back', 40, (-13, 17, 5), (-7, 0, 3)))


def preview(path, roots):
    sc = bpy.context.scene
    for name, x, y in (('House_Cottage', -14, 0), ('House_Townhouse', -5, 0), ('House_Smithy', 5, 0),
                       ('House_Tavern', 15.5, 0)):
        roots[name].location = (x, y, 0)
        roots[name + '_LOD1'].location = (x, 60, 0)
    bpy.ops.mesh.primitive_plane_add(size=80)
    g = bpy.data.materials.new('ground')
    g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.11, 0.09, 1)
    bpy.context.object.data.materials.append(g)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.color, sun.data.angle = 4.0, (1.0, 0.9, 0.75), 0.03
    sun.rotation_euler = (math.radians(52), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.48, 0.75, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.75
    sc.world = w
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 760
    sc.eevee.taa_render_samples = 32
    sc.view_settings.view_transform = 'AgX'
    for tag, lens, at, to in VIEWS:
        cam.data.lens = lens
        cam.location = at
        cam.rotation_euler = (V(to) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = path.replace('.png', f'_{tag}.png')
        bpy.ops.render.render(write_still=True)
    log('preview', path)

try:
    roots = build()
    export()
    if arg('--preview'):
        preview(arg('--preview'), roots)
    log('DONE')
except Exception:
    log(traceback.format_exc())
    raise
