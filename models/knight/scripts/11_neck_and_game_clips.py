"""knight_v09 -> v10:
  1. steel gorget and mail coif replaced by a human neck and jaw (skin texture set baked here)
     with a low leather / linen arming collar at the cuirass neckline
  2. sword and shield mounted as Prop_Sword / Prop_Shield, fingers solved around the grips
  3. game clips (Idle Walk Run SitDown SitIdle StandUp Attack Block Hands), legs and arms by IK,
     no foot sliding at 1.4 m/s (Walk) and 4.0 m/s (Run)
  4. exports simulation/assets/knight.glb + knight.json and models/knight/final/medieval_knight{,_draco}.glb + .fbx
Run: blender -b ../blend/knight_v09.blend --python 11_neck_and_game_clips.py
"""
import json
import struct
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
MODELS = os.path.dirname(ASSET)
REPO = os.path.dirname(MODELS)
TEX = os.path.join(ASSET, "textures")
sys.path.insert(0, os.path.join(MODELS, "common"))
import assetfix as fx  # noqa: E402

sc = bpy.context.scene
objs = bpy.data.objects
arm = objs["Armature_Knight"]
pbs = arm.pose.bones
for m in sc.timeline_markers:
    m.camera = None
sc.render.fps = 30
FPS = 30


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ease(t):
    return smooth(0.0, 1.0, t)


def link(o, collection):
    bpy.data.collections[collection].objects.link(o)


def skin_to_armature(o, weight_fn):
    """weight_fn(co) -> {bone: weight}"""
    groups = {}
    for v in o.data.vertices:
        for bone, w in weight_fn(v.co).items():
            if w > 1e-3:
                g = groups.get(bone) or groups.setdefault(bone, o.vertex_groups.new(name=bone))
                g.add([v.index], w, "REPLACE")
    o.modifiers.new("Armature", "ARMATURE").object = arm


# ---------------------------------------------------------------- weapons in
# imported before the skin material exists: the glTF importer must create its own "glTF Material Output" group
SWORD_GLB = os.path.join(MODELS, "sword", "final", "knight_longsword_draco.glb")
SHIELD_GLB = os.path.join(MODELS, "shield", "final", "knight_kite_shield_draco.glb")
GRIP_R = 0.017
if "Character_Weapons" not in bpy.data.collections:
    sc.collection.children.link(bpy.data.collections.new("Character_Weapons"))


def import_joined(path, name):
    before = set(objs)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in objs if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.context.view_layer.update()
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    fx.select(meshes)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    link(o, "Character_Weapons")
    o["hero"] = True
    return o


sword = import_joined(SWORD_GLB, "Prop_Sword")
shield = import_joined(SHIELD_GLB, "Prop_Shield")
for slot in sword.material_slots:                 # transmission makes three.js draw the scene twice
    for node in slot.material.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and "Ruby" in slot.material.name:
            node.inputs["Transmission Weight"].default_value = 0.0
            node.inputs["Roughness"].default_value = 0.06


# ====================================================================== 1. neck
# Cross-section profiles (z, radius) from the hidden base up to inside the helmet, per azimuth.
# Azimuth 0 = front (-Y), 180 = back. Columns correspond: 5/6 are under-jaw / jaw edge.
PROFILES = {
    0:   [(1.440, .080), (1.475, .064), (1.505, .056), (1.535, .056), (1.563, .059), (1.577, .074),
          (1.584, .089), (1.599, .096), (1.622, .093), (1.665, .094), (1.730, .066)],
    45:  [(1.440, .086), (1.478, .068), (1.510, .060), (1.545, .058), (1.575, .060), (1.592, .068),
          (1.601, .080), (1.616, .085), (1.632, .085), (1.668, .085), (1.730, .056)],
    90:  [(1.440, .112), (1.483, .088), (1.515, .067), (1.550, .061), (1.585, .060), (1.605, .063),
          (1.617, .071), (1.632, .073), (1.652, .072), (1.685, .071), (1.730, .052)],
    135: [(1.440, .130), (1.483, .108), (1.515, .080), (1.550, .064), (1.585, .061), (1.605, .063),
          (1.622, .067), (1.642, .071), (1.662, .072), (1.690, .068), (1.730, .048)],
    180: [(1.440, .108), (1.480, .089), (1.512, .069), (1.547, .061), (1.580, .060), (1.600, .061),
          (1.620, .066), (1.640, .070), (1.660, .072), (1.690, .068), (1.730, .048)],
}
NECK_CY = 0.000
SEG, SUB = 128, 9


def catmull(p0, p1, p2, p3, t):
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def spline(points, i, t):
    n = len(points)
    return catmull(points[max(i - 1, 0)], points[i], points[min(i + 1, n - 1)], points[min(i + 2, n - 1)], t)


def profile_at(theta):
    """Control points (z, r) at azimuth |theta| in degrees, cubic across azimuths."""
    keys = [0, 45, 90, 135, 180]
    a = min(abs(theta), 179.999)
    i = int(a // 45)
    t = (a - keys[i]) / 45.0
    cols = []
    for k in range(11):
        pts = [np.array(PROFILES[key][k]) for key in keys]
        mirrored = [pts[1]] + pts + [pts[3]]
        cols.append(catmull(mirrored[i], mirrored[i + 1], mirrored[i + 2], mirrored[i + 3], t))
    return cols


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.dot(ab)))
    return (p - a - ab * t).length, t


def gauss(x, s):
    return math.exp(-((x / s) ** 2))


def anatomy(theta, z):
    """Radial offset (m): muscles, larynx, mouth, nose. theta in degrees."""
    a = abs(theta)
    arc = a * math.pi / 180 * 0.062                        # metres round the neck from the front
    p = Vector((arc, z, 0))
    d = 0.0
    # sternocleidomastoid: behind the jaw angle down to the sternal notch, slightly S-shaped
    path = [Vector((0.104, 1.622, 0)), Vector((0.070, 1.570, 0)), Vector((0.040, 1.522, 0)), Vector((0.013, 1.478, 0))]
    best = 1e9
    along = 0.0
    for k in range(3):
        dist, t = seg_dist(p, path[k], path[k + 1])
        if dist < best:
            best, along = dist, (k + t) / 3
    d += 0.0058 * gauss(best, 0.0105) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, along * 0.85 + 0.08)))
    d -= 0.0042 * gauss(arc, 0.012) * gauss(z - 1.482, 0.012)             # sternal notch
    d += 0.0062 * gauss(arc, 0.0085) * gauss(z - 1.538, 0.0095)           # Adam's apple
    d -= 0.0018 * gauss(arc, 0.006) * gauss(z - 1.553, 0.004)             # thyroid notch
    d += 0.0020 * gauss(arc, 0.007) * smooth(1.49, 1.51, z) * (1 - smooth(1.515, 1.53, z))  # windpipe
    d -= 0.0022 * gauss(arc - 0.024, 0.010) * gauss(z - 1.522, 0.020)     # hollow beside it
    d += 0.0045 * gauss(a - 152, 16) * smooth(1.49, 1.52, z) * (1 - smooth(1.55, 1.62, z))  # trapezius cords
    d -= 0.0022 * gauss(a - 180, 16) * smooth(1.50, 1.54, z) * (1 - smooth(1.59, 1.62, z))  # nape furrow
    front = gauss(a, 24)
    d += 0.0040 * front * gauss(z - 1.6275, 0.0032)                       # upper lip
    d -= 0.0050 * gauss(a, 20) * gauss(z - 1.6228, 0.0016)                # mouth line
    d += 0.0036 * front * gauss(z - 1.6180, 0.0030)                       # lower lip
    d -= 0.0022 * front * gauss(z - 1.6115, 0.0030)                       # crease above the chin
    d += 0.0025 * gauss(a, 16) * gauss(z - 1.600, 0.007)                  # chin
    d += 0.0200 * gauss(a, 8.5) * gauss(z - 1.652, 0.011) * (1 - 0.35 * smooth(1.652, 1.668, z))  # nose
    d += 0.0055 * gauss(a - 11, 5) * gauss(z - 1.646, 0.0045)             # nostril wings
    return d


def build_neck():
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    columns = []
    for j in range(SEG):
        theta = -180 + 360 * j / SEG
        cps = profile_at(theta)
        col = []
        for k in range(10):
            for s in range(SUB):
                col.append(spline(cps, k, s / SUB))
        col.append(cps[10])
        verts = []
        th = math.radians(theta)
        for z, r in col:
            r = r + anatomy(theta, z)
            verts.append(bm.verts.new((r * math.sin(th), NECK_CY - r * math.cos(th), z)))
        columns.append(verts)
    rows = len(columns[0])
    front = columns[SEG // 2]
    v = [0.0]
    for i in range(1, rows):
        v.append(v[-1] + (front[i].co - front[i - 1].co).length)
    vmax = v[-1] / 0.96
    for j in range(SEG):
        a, b = columns[j], columns[(j + 1) % SEG]
        for i in range(rows - 1):
            f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
            for loop, uv in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                loop[uvl].uv = (uv[0] / SEG, v[uv[1]] / vmax)
            f.smooth = True
    for end, flip in ((rows - 1, False), (0, True)):
        ring = [c[end] for c in columns]
        f = bm.faces.new(ring[::-1] if flip else ring)
        for loop in f.loops:
            loop[uvl].uv = (0.5 + loop.vert.co.x * 0.1, 0.985 if end else 0.0)
    bm.normal_update()
    me = bpy.data.meshes.new("SM_Knight_Neck")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("SM_Knight_Neck", me)
    link(o, "Character_Body")
    o["hero"] = True
    return o


# ---------------------------------------------------------------- skin textures
SKIN_RES = 2048


def srgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


def mix(col, other, amount):
    return col + (other - col) * np.clip(amount, 0, 1)[..., None]


def skin_textures(neck):
    pos, _, mask, _ = fx.raster([neck], res=SKIN_RES)
    P = pos[mask]                                  # (N, 3)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    theta = np.abs(np.degrees(np.arctan2(x, -(y - NECK_CY))))
    sm = fx.smooth
    n = lambda scale, seed, octv=3: fx.noise3(P, scale, seed, octv)
    col = np.tile(srgb(176, 122, 96), (len(P), 1))
    col = mix(col, srgb(166, 92, 76), sm(0.46, 0.72, n(34, 101)) * 0.75)        # flushed patches
    col = mix(col, srgb(194, 150, 112), sm(0.50, 0.74, n(55, 102)) * 0.6)       # sallow patches
    col = mix(col, srgb(122, 98, 100), sm(0.55, 0.78, n(80, 103)) * 0.28)       # veins / cool undertone
    col *= (0.90 + 0.20 * n(230, 104))[:, None]
    col = mix(col, srgb(106, 62, 44), sm(0.73, 0.80, n(420, 105)) * 0.45)       # freckles
    col = mix(col, srgb(84, 44, 34), sm(0.80, 0.84, n(170, 106, 2)) * 0.8)      # a few moles
    # weather-darkened nape and sun redness above the collar
    col = mix(col, srgb(150, 84, 62), sm(60, 150, theta) * (1 - sm(1.56, 1.62, z)) * 0.35)
    # stubble: jaw, chin, upper lip and upper throat
    jawline = np.interp(theta, [0, 45, 90, 180], [1.555, 1.570, 1.590, 1.70])
    beard = sm(-0.022, 0.012, z - jawline + (n(120, 107) - 0.5) * 0.03) * (1 - sm(95, 120, theta))
    col = mix(col, srgb(108, 92, 88), beard * 0.45)                             # shadow under the skin
    dots = sm(0.60, 0.72, n(900, 108, 2))
    col = mix(col, srgb(62, 44, 36), beard * dots * 0.70)
    lips = np.exp(-((z - 1.6225) / 0.0062) ** 4) * (1 - sm(17, 25, theta))
    col = mix(col, srgb(142, 74, 66), lips * 0.85)
    col = mix(col, srgb(70, 36, 34), np.exp(-((z - 1.6228) / 0.0014) ** 2) * (1 - sm(18, 23, theta)))
    nostril = np.exp(-(((np.abs(x) - 0.0062) / 0.0032) ** 2 + ((z - 1.6412) / 0.0022) ** 2)) * (y < -0.09)
    col = mix(col, srgb(60, 28, 24), nostril)

    rough = 0.50 + 0.16 * (n(150, 110) - 0.5) + 0.07 * (n(600, 111, 2) - 0.5)
    rough = rough + beard * 0.10 - lips * 0.14

    # normal map: height field (m) -> slopes measured along the UV axes
    def height(Q):
        h = np.zeros(Q.shape[:-1], np.float32)
        pores = fx.noise3(Q, 850, 120, 2)
        h -= 0.00016 * sm(0.56, 0.75, pores)
        h += 0.00010 * (fx.noise3(Q, 420, 121, 2) - 0.5)
        h += 0.00050 * (fx.noise3(Q, 110, 122, 3) - 0.5)
        qz = Q[..., 2] + (fx.noise3(Q, 45, 123, 2) - 0.5) * 0.010 + np.abs(Q[..., 0]) * 0.10
        for level, depth, wid in ((1.522, 0.00042, 0.0014), (1.551, 0.00034, 0.0011), (1.497, 0.00025, 0.0016)):
            h -= depth * np.exp(-((qz - level) / wid) ** 2) * sm(0.02, 0.0, np.abs(Q[..., 0]) - 0.045)
        h += 0.00013 * sm(0.62, 0.72, fx.noise3(Q, 900, 108, 2)) * np.interp(Q[..., 2], [1.56, 1.59], [0, 1])
        return h

    full = np.zeros(mask.shape, np.float32)
    full[mask] = height(P)

    def slope(axis):
        hp, hm = np.roll(full, -1, axis), np.roll(full, 1, axis)
        pp, pm = np.roll(pos, -1, axis), np.roll(pos, 1, axis)
        ok = np.roll(mask, -1, axis) & np.roll(mask, 1, axis) & mask
        d = np.linalg.norm(pp - pm, axis=2)
        return np.where(ok & (d > 1e-6) & (d < 0.01), (hp - hm) / np.maximum(d, 1e-6), 0.0)

    nx, ny = -slope(1), -slope(0)
    nz = np.ones_like(nx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / length, ny / length, nz / length], -1) * 0.5 + 0.5

    def image(values, fill):
        out = np.empty(mask.shape + values.shape[1:], np.float32)
        out[...] = fill
        out[mask] = values
        return out

    base = image(col.astype(np.float32), srgb(170, 118, 94))
    base = fx.save_png(os.path.join(TEX, "knight_skin_basecolor.png"), base, True)
    nrm = fx.save_png(os.path.join(TEX, "knight_skin_normal.png"), normal, False)
    orm = np.stack([np.ones(mask.shape, np.float32), image(rough.astype(np.float32), 0.5),
                    np.zeros(mask.shape, np.float32)], -1)
    orm = fx.save_png(os.path.join(TEX, "knight_skin_orm.png"), orm, False)
    return base, orm, nrm, mask, pos


def bake_ao(o, res, samples=64):
    """Cycles AO of o (with everything around it) into an array."""
    fx.gpu(samples)
    img = bpy.data.images.new("ao_tmp", res, res, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    nt = o.data.materials[0].node_tree
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = img
    nt.nodes.active = node
    fx.select([o])
    sc.render.bake.margin = 8
    bpy.ops.object.bake(type="AO")
    a = np.empty(res * res * 4, np.float32)
    img.pixels.foreach_get(a)
    nt.nodes.remove(node)
    bpy.data.images.remove(img)
    return a.reshape(res, res, 4)[..., 0].copy()


def neck_weights(co):
    theta = abs(math.degrees(math.atan2(co.x, -(co.y - NECK_CY))))
    t = min(1.0, theta / 90)
    chest = 1 - smooth(1.478, 1.535, co.z)
    head = smooth(1.545 + 0.030 * t, 1.590 + 0.032 * t, co.z)
    return {"chest": chest, "head": head * (1 - chest), "neck": max(0.0, 1 - chest - head)}


# ---------------------------------------------------------------- arming collar
def neck_radius(theta, z):
    cps = profile_at(theta)
    pts = [spline(cps, k, s / 12) for k in range(10) for s in range(12)]
    return float(np.interp(z, [p[0] for p in pts], [p[1] for p in pts])) + anatomy(theta, z)


def build_collar():
    """Low standing band (quilted linen lining, leather face) and a leather yoke that tucks under the plates."""
    seg = 160

    def rings(theta):
        t = abs(theta) / 180.0
        top = float(np.interp(t, [0, 0.25, 0.5, 1.0], [1.498, 1.506, 1.524, 1.532]))
        base = top - 0.024
        quilt = 0.0011 * (abs(math.sin(math.radians(theta) * 18)) - 0.6)
        r_top = max(neck_radius(theta, top), 0.0)
        r_base = max(neck_radius(theta, base), 0.0)
        out_r = float(np.interp(t, [0, 0.25, 0.5, 0.75, 1.0], [0.146, 0.150, 0.150, 0.158, 0.152]))
        out_z = float(np.interp(t, [0, 0.25, 0.5, 0.75, 1.0], [1.438, 1.452, 1.470, 1.462, 1.450]))
        # (radius, z, material) from the lining inside the band outwards and down
        band = [(r_top - 0.006, top - 0.012, 0), (r_top + 0.0005, top - 0.001, 0),
                (r_top + 0.0040, top + 0.0022, 0), (r_top + 0.0078 + quilt, top + 0.0008, 0),
                (r_top + 0.0095 + quilt, top - 0.004, 1), (r_base + 0.0125 + quilt, base + 0.004, 1),
                (r_base + 0.0145, base - 0.001, 1), (r_base + 0.019, base - 0.005, 1)]
        r0, z0 = band[-1][0], band[-1][1]
        for f in (0.25, 0.5, 0.75, 1.0):
            sag = 0.010 * math.sin(math.pi * f)
            band.append((r0 + (out_r - r0) * f, z0 + (out_z - z0) * f + sag, 1))
        band.append((out_r - 0.004, out_z - 0.075, 1))
        return band

    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    cols = []
    for j in range(seg):
        theta = -180 + 360 * j / seg
        th = math.radians(theta)
        prof = rings(theta)
        cols.append(([bm.verts.new((r * math.sin(th), NECK_CY - r * math.cos(th), z)) for r, z, _ in prof], prof))
    for j in range(seg):
        (a, prof), (b, _) = cols[j], cols[(j + 1) % seg]
        length = [0.0]
        for i in range(1, len(a)):
            length.append(length[-1] + (a[i].co - a[i - 1].co).length)
        for i in range(len(a) - 1):
            f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
            f.material_index = prof[i][2]
            f.smooth = True
            for loop, (jj, ii) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                loop[uvl].uv = (jj / seg * 0.55 / 0.12, length[ii] / 0.12)

    # stitched piping on both edges of the leather face
    def piping(ring_index, radius, mat):
        path = [c[0][ring_index].co.copy() for c in cols]
        loops = []
        for j, p in enumerate(path):
            tangent = (path[(j + 1) % seg] - path[j - 1]).normalized()
            side = tangent.orthogonal().normalized()
            side = Vector((p.x, p.y, 0)).normalized()
            side = (side - tangent * side.dot(tangent)).normalized()
            up = tangent.cross(side)
            swell = 1 + 0.22 * math.sin(j * math.pi * 0.9)
            loops.append([bm.verts.new(p + (side * math.cos(k * math.tau / 6) + up * math.sin(k * math.tau / 6))
                                       * radius * swell) for k in range(6)])
        for j in range(seg):
            for k in range(6):
                f = bm.faces.new((loops[j][k], loops[(j + 1) % seg][k], loops[(j + 1) % seg][(k + 1) % 6],
                                  loops[j][(k + 1) % 6]))
                f.material_index = mat
                f.smooth = True
                for loop, (jj, kk) in zip(f.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))):
                    loop[uvl].uv = (jj * 0.03, kk * 0.01)

    piping(4, 0.0024, 1)
    piping(7, 0.0026, 1)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_Knight_ArmingCollar")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("SM_Knight_ArmingCollar", me)
    link(o, "Character_Body")
    o["hero"] = True

    linen = bpy.data.materials.new("Mat_Knight_ArmingLinen")
    linen.use_nodes = True
    res = 512
    yy, xx = np.meshgrid(np.arange(res), np.arange(res), indexing="ij")
    weave = 0.5 + 0.25 * np.sin(xx * math.tau / 6) * (((yy // 3) % 2) * 2 - 1)
    weave += 0.25 * np.sin(yy * math.tau / 6) * (((xx // 3) % 2) * 2 - 1)
    grid = np.stack([xx / res, yy / res, xx * 0.0], -1).astype(np.float32)
    dirt = fx.noise3(grid, 9, 131, 4)
    cloth = srgb(132, 112, 86) * (0.78 + 0.3 * weave + 0.5 * (dirt - 0.5))[..., None]
    lin_base = fx.save_png(os.path.join(TEX, "knight_linen_basecolor.png"), cloth.astype(np.float32), True)
    b = linen.node_tree.nodes["Principled BSDF"]
    t = linen.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = lin_base
    linen.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    me.materials.append(linen)
    me.materials.append(bpy.data.materials["Mat_Knight_StrapLeather"])

    def weights(co):
        r = math.hypot(co.x, co.y - NECK_CY)
        w = 0.45 * smooth(1.485, 1.53, co.z) * (1 - smooth(0.075, 0.095, r))
        return {"neck": w, "chest": 1 - w}

    skin_to_armature(o, weights)
    return o


def remove_faces(o, predicate):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    doomed = [f for f in bm.faces if any(predicate(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    return len(doomed)


def neck_stage():
    bpy.data.objects.remove(objs["SM_Knight_NeckGorget"])

    def under_collar(co):
        r = math.hypot(co.x, co.y - NECK_CY)
        return co.z > 1.462 and (r < 0.150 or (co.z > 1.56 and abs(co.x) < 0.2))

    print("REMOVED mail", remove_faces(objs["SM_Knight_ChainmailSuit"], under_collar),
          "body", remove_faces(objs["SM_Knight_Underbody"], under_collar))

    neck = build_neck()
    base, orm, nrm, mask, _ = skin_textures(neck)
    mat = fx.pbr_material("Mat_Knight_Skin", base, orm, nrm)
    neck.data.materials.append(mat)
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.subsurface_method = "RANDOM_WALK_SKIN"
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.22)
    b.inputs["Subsurface Scale"].default_value = 0.0045
    b.inputs["IOR"].default_value = 1.4
    skin_to_armature(neck, neck_weights)
    build_collar()

    # occlusion from helmet, collar and plates: into the ORM and gently into the colour
    ao = np.repeat(np.repeat(bake_ao(neck, SKIN_RES // 2, 32), 2, 0), 2, 1)
    ao = np.where(mask, ao, 1.0).astype(np.float32)
    col = fx.read_png(os.path.join(TEX, "knight_skin_basecolor.png"))[..., :3]
    col *= (0.62 + 0.38 * np.clip(ao * 1.25, 0, 1))[..., None]
    fx.save_png(os.path.join(TEX, "knight_skin_basecolor.png"), col, True)
    o3 = fx.read_png(os.path.join(TEX, "knight_skin_orm.png"))[..., :3]
    o3[..., 0] = np.clip(ao * 1.2, 0, 1)
    fx.save_png(os.path.join(TEX, "knight_skin_orm.png"), o3, False)
    print("NECK tris", len(neck.data.polygons) * 2)


neck_stage()

# the ivory back banner showed as a white patch under the flying cape: dye it the skirt's crimson
waist_me = objs["SM_Knight_WaistCloth"].data
slot_of = {m.name: i for i, m in enumerate(waist_me.materials)}
for poly in waist_me.polygons:
    if poly.material_index == slot_of["Mat_Knight_IvoryTabard"] and poly.center.y > 0:
        poly.material_index = slot_of["Mat_Knight_CrimsonCloth"]
        for li in poly.loop_indices:            # same cylindrical unwrap as the skirt
            co = waist_me.vertices[waist_me.loops[li].vertex_index].co
            waist_me.uv_layers.active.data[li].uv = (math.atan2(co.x, -co.y) / math.tau * 2.0,
                                                 min(0.995, (0.962 - co.z) / 0.545))  # no wrap past the hem

# ====================================================================== 2. rig maths
FINGERS = ("index", "middle", "ring", "pinky")
DIGITS = FINGERS + ("thumb",)
ORDER = sorted((b for b in arm.data.bones if not b.name.startswith("CTRL_")),
               key=lambda b: len(b.parent_recursive))
ORDER = [b.name for b in ORDER]
REST = {n: arm.data.bones[n].matrix_local.copy() for n in ORDER}
PARENT = {n: arm.data.bones[n].parent.name if arm.data.bones[n].parent else None for n in ORDER}
REL = {n: (REST[PARENT[n]].inverted() @ REST[n]) if PARENT[n] else REST[n].copy() for n in ORDER}
R3 = {n: REST[n].to_3x3() for n in ORDER}
HEAD = {n: arm.data.bones[n].head_local.copy() for n in ORDER}
LEN = {n: arm.data.bones[n].length for n in ORDER}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def frame(y, z):
    """Rotation whose Y column is y and whose Z column is as close to z as possible."""
    y = y.normalized()
    z = (z - y * z.dot(y)).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


def unit(v):
    return Vector(v).normalized()


class Pose:
    """Forward kinematics on rest matrices; basis holds each bone's local 4x4."""

    def __init__(self):
        self.basis = {}
        self.cache = {}

    def mat(self, n):
        m = self.cache.get(n)
        if m is None:
            p = PARENT[n]
            m = (self.mat(p) @ REL[n] if p else REL[n].copy()) @ self.basis.get(n, Matrix.Identity(4))
            self.cache[n] = m
        return m

    def origin(self, n):
        """Head position and parent-space rotation of bone n before its own basis."""
        p = PARENT[n]
        return (self.mat(p) @ REL[n]) if p else REL[n].copy()

    def set_basis(self, n, r, loc=None):
        m = r.to_4x4()
        if loc is not None:
            m.translation = loc
        self.basis[n] = m
        self.cache.clear()

    def set_world(self, n, world3):
        self.set_basis(n, self.origin(n).to_3x3().normalized().inverted() @ world3)

    def turn(self, n, *turns):
        """turns = (axis, degrees) about world axes of the rest pose."""
        m = Matrix.Identity(3)
        for axis, deg in turns:
            m = rot(axis, deg) @ m
        self.set_basis(n, R3[n].inverted() @ m @ R3[n])


def two_bone(root, target, l1, l2, pole):
    e = target - root
    d = e.length
    e.normalize()
    d = max(abs(l1 - l2) + 0.02, min(d, (l1 + l2) * 0.999))
    perp = (pole - e * pole.dot(e)).normalized()
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    mid = root + e * (l1 * c) + perp * (l1 * math.sqrt(max(0.0, 1 - c * c)))
    end = root + e * d
    return mid, end


# ---------------------------------------------------------------- legs
ANKLE = {s: HEAD[f"foot_{s}"] for s in "LR"}
STRETCH = []


def solve_leg(pose, s, ankle, pitch, toe_flat=True, pole=Vector((0, -1, 0.05)), yaw=0.0):
    th, sh, ft, toe = f"thigh_{s}", f"shin_{s}", f"foot_{s}", f"toe_{s}"
    hip = pose.origin(th).translation
    STRETCH.append((ankle - hip).length / (LEN[th] + LEN[sh]))
    knee, end = two_bone(hip, ankle, LEN[th], LEN[sh], pole)
    e = (end - hip).normalized()
    back = -(pole - e * pole.dot(e)).normalized()            # back of the knee, in the bend plane
    pose.set_world(th, frame(knee - hip, back))
    pose.set_world(sh, frame(end - knee, back))
    turned = rot(Z, yaw) @ rot(X, pitch)
    pose.set_world(ft, turned @ R3[ft])
    pose.set_world(toe, R3[toe] if (toe_flat and pitch > 0) else turned @ R3[toe])


# ---------------------------------------------------------------- arms
def rest_dir(a, b):
    return (HEAD[b] - HEAD[a]).normalized()


ARM_REST = {}
for s in "LR":
    u0 = rest_dir(f"upperarm_{s}", f"forearm_{s}")
    f0 = rest_dir(f"forearm_{s}", f"hand_{s}")
    n0 = u0.cross(f0).normalized()                          # elbow hinge
    dorsal = -R3[f"hand_{s}"].col[2]                        # back of the hand in the rest pose
    dorsal = (dorsal - f0 * dorsal.dot(f0)).normalized()
    ARM_REST[s] = dict(u0=u0, f0=f0, n0=n0, dorsal_local=R3[f"forearm_{s}"].inverted() @ dorsal)


def solve_arm(pose, s, wrist, pole, dorsal, hand=None):
    """Two-bone IK. dorsal = where the back of the forearm faces; hand = world rotation or None (straight)."""
    up, fo, tw, hd = f"upperarm_{s}", f"forearm_{s}", f"forearm_twist_{s}", f"hand_{s}"
    info = ARM_REST[s]
    shoulder = pose.origin(up).translation
    elbow, end = two_bone(shoulder, wrist, LEN[up], (HEAD[hd] - HEAD[fo]).length, pole)
    u, f = (elbow - shoulder).normalized(), (end - elbow).normalized()
    n = u.cross(f).normalized()
    pose.set_world(up, frame(u, n) @ frame(info["u0"], info["n0"]).inverted() @ R3[up])
    local = frame(Y, info["dorsal_local"])                  # forearm local: bone axis Y + dorsal direction
    pose.set_world(fo, frame(f, dorsal) @ local.inverted())
    pose.set_basis(tw, Matrix.Identity(3))
    pose.set_basis(hd, Matrix.Identity(3))
    if hand is None:
        return 0.0
    base = pose.mat(tw).to_3x3().normalized()
    rel_h = REL[hd].to_3x3()
    q = base.inverted() @ hand
    sign = 1 if s == "L" else -1
    z_lo, z_hi = (-25, 30) if sign > 0 else (-30, 25)
    best = None
    for phi in range(-85, 86, 1):
        e = (rel_h.inverted() @ rot(Y, -phi) @ q).to_euler("XYZ")
        ex, ey, ez = (math.degrees(a) for a in e)
        over = max(0, -70 - ex, ex - 80) + max(0, abs(ey) - 6) + max(0, z_lo - ez, ez - z_hi)
        cost = over * 10 + abs(ey) + abs(phi) * 0.02
        if best is None or cost < best[0]:
            best = (cost, phi, ex, ey, ez, over)
    _, phi, ex, ey, ez, over = best
    pose.set_basis(tw, rot(Y, phi))
    clamped = Euler((math.radians(max(-70, min(80, ex))), math.radians(max(-6, min(6, ey))),
                     math.radians(max(z_lo, min(z_hi, ez)))), "XYZ")
    pose.set_basis(hd, clamped.to_matrix())
    return over


# ====================================================================== 3. weapons
def grip_frame(s):
    """Palm point and grip axis (pinky -> index, tilted towards the fingers) in the rest pose."""
    h = f"hand_{s}"
    d, palm = R3[h].col[1].normalized(), R3[h].col[2].normalized()
    knuckle = sum((HEAD[f"{f}_01_{s}"] for f in FINGERS), Vector()) / 4
    across = HEAD[f"index_01_{s}"] - HEAD[f"pinky_01_{s}"]
    across = (across - d * across.dot(d)).normalized()
    g = (across + d * 0.55).normalized()
    centre = knuckle - d * 0.016 + palm * 0.031
    return centre, g, d, palm


def axis_dist(p, c, g):
    v = p - c
    return (v - g * v.dot(g)).length


def wrap_fingers(s):
    """Curl angles (degrees) that lay every finger on the grip cylinder."""
    c, g, _, _ = grip_frame(s)
    target = GRIP_R + 0.0095
    out = {}

    def joints(f, angles):
        names = [f"{f}_{i:02d}_{s}" for i in (1, 2, 3)]
        pts = [HEAD[names[0]]]
        r = Matrix.Identity(3)
        for k, n in enumerate(names):
            rest_vec = (HEAD[names[k + 1]] - HEAD[n]) if k < 2 else (arm.data.bones[n].tail_local - HEAD[n])
            x, _, z = angles[k]
            r = r @ R3[n] @ Euler((math.radians(x), 0, math.radians(z)), "XYZ").to_matrix() @ R3[n].inverted()
            pts.append(pts[-1] + r @ rest_vec)
        return pts

    def cost(pts):
        samples = [(pts[1], 0.4), ((pts[1] + pts[2]) / 2, 1.0), (pts[2], 0.8), ((pts[2] + pts[3]) / 2, 1.0),
                   (pts[3], 0.8)]
        total = 0.0
        for p, w in samples:
            e = axis_dist(p, c, g) - target
            total += w * e * e * (12 if e < -0.006 else 1)
        return total

    for f in FINGERS:
        best = min((cost(joints(f, [(a, 0, 0), (b, 0, 0), (b * 0.67, 0, 0)])), a, b)
                   for a in range(0, 91, 3) for b in range(10, 106, 3))
        _, a, b = best
        out[f] = [(a, 0, 0), (b, 0, 0), (b * 0.67, 0, 0)]
    best = None
    for x1 in range(-25, 56, 8):
        for z1 in range(-35, 36, 7):
            for x2 in range(0, 66, 11):
                for x3 in range(0, 81, 16):
                    pts = joints("thumb", [(x1, 0, z1), (x2, 0, 0), (x3, 0, 0)])
                    k = cost(pts)
                    if best is None or k < best[0]:
                        best = (k, x1, z1, x2, x3)
    _, x1, z1, x2, x3 = best
    out["thumb"] = [(x1, 0, z1), (x2, 0, 0), (x3, 0, 0)]
    for f in DIGITS:
        pts = joints(f, out[f])
        print("GRIP", s, f, out[f][0][0], out[f][1][0], "tip_dist", round(axis_dist(pts[3], c, g), 3),
              "mid", round(axis_dist(pts[2], c, g), 3))
    return out


GRIPS = {s: wrap_fingers(s) for s in "LR"}


def set_fingers(pose, s, angles):
    for f in DIGITS:
        for i in range(3):
            pose.set_basis(f"{f}_{i + 1:02d}_{s}",
                           Euler([math.radians(a) for a in angles[f][i]], "XYZ").to_matrix())


# sword: blade (+Z) along the grip axis, cutting edge (X) along the knuckles
centre, g_axis, finger_dir, _ = grip_frame("R")
edge = (finger_dir - g_axis * finger_dir.dot(g_axis)).normalized()
SWORD_REST = Matrix((edge, g_axis.cross(edge), g_axis)).transposed().to_4x4()
SWORD_REST.translation = centre
SWORD_IN_HAND = R3["hand_R"].inverted() @ SWORD_REST.to_3x3()

# shield mounted in forearm space: face = back of the forearm, its X axis runs hand -> elbow
FACE_L = ARM_REST["L"]["dorsal_local"].normalized()
FACE_L = (FACE_L - Y * FACE_L.y).normalized()
x_s, z_s = -Y, Y.cross(FACE_L)                               # in forearm local
y_s = z_s.cross(x_s)                                         # = -face
SHIELD_LOCAL = Matrix((x_s, y_s, z_s)).transposed()
WRIST_IN_SHIELD = Vector((-0.03, 0.065, 0.20))
forearm_len = (HEAD["hand_L"] - HEAD["forearm_L"]).length
SHIELD_IN_FOREARM = SHIELD_LOCAL.to_4x4()
SHIELD_IN_FOREARM.translation = Vector((0, forearm_len, 0)) - SHIELD_LOCAL @ WRIST_IN_SHIELD


def tube(bm, path, radius, mat, seg=10, flat=1.0, side=None):
    """Sweep a (possibly flattened) circle along path."""
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a = (side - t * side.dot(t)).normalized() if side else t.orthogonal().normalized()
        b = t.cross(a)
        rings.append([bm.verts.new(p + a * math.cos(k * math.tau / seg) * radius
                                   + b * math.sin(k * math.tau / seg) * radius * flat) for k in range(seg)])
    uvl = bm.loops.layers.uv.verify()
    for i in range(len(rings) - 1):
        for k in range(seg):
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % seg], rings[i][(k + 1) % seg]))
            f.material_index = mat
            f.smooth = True
            for loop, (ii, kk) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                loop[uvl].uv = (ii * 0.12, kk * 0.06)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(ring[::-1] if flip else ring)
        f.material_index = mat


def shield_hardware(shield):
    """Leather hand grip where the fist closes, and an arm strap over the vambrace."""
    centre_l, g_l, _, _ = grip_frame("L")
    # grip in shield space, with the forearm straight
    hand_in_fore = REST["forearm_L"].inverted() @ REST["hand_L"]
    to_shield = SHIELD_IN_FOREARM.inverted()
    wrist_local = Vector((0, forearm_len, 0))
    c_fore = wrist_local + hand_in_fore.to_3x3() @ (R3["hand_L"].inverted() @ (centre_l - HEAD["hand_L"]))
    g_fore = hand_in_fore.to_3x3() @ (R3["hand_L"].inverted() @ g_l)
    c_s = to_shield @ c_fore
    g_s = (to_shield.to_3x3() @ g_fore).normalized()
    print("SHIELD grip at", [round(v, 3) for v in c_s], "axis", [round(v, 2) for v in g_s])
    me = shield.data
    me.materials.append(bpy.data.materials["Mat_Knight_StrapLeather"])
    mat = len(me.materials) - 1
    bm = bmesh.new()
    bm.from_mesh(me)
    back = -0.055
    ends = [c_s + g_s * k for k in (-0.065, 0.065)]
    tube(bm, [Vector((ends[0].x, back, ends[0].z)), ends[0]] +
         [c_s + g_s * k for k in (-0.035, 0, 0.035)] + [ends[1], Vector((ends[1].x, back, ends[1].z))],
         0.0125, mat)
    axis = Vector((WRIST_IN_SHIELD.x + 0.20, WRIST_IN_SHIELD.y, WRIST_IN_SHIELD.z))
    arc = [Vector((axis.x, back, axis.z - 0.078))]
    for k in range(13):
        a = math.pi * k / 12
        arc.append(Vector((axis.x, axis.y + 0.066 * math.sin(a), axis.z - 0.068 * math.cos(a))))
    arc.append(Vector((axis.x, back, axis.z + 0.078)))
    tube(bm, arc, 0.024, mat, flat=0.17, side=Vector((1, 0, 0)))
    bm.to_mesh(me)
    bm.free()


shield_hardware(shield)
bpy.context.view_layer.update()
for prop, socket_name, rest in ((sword, "Socket_RightHand_Sword", SWORD_REST),
                                (shield, "Socket_LeftForearm_Shield", REST["forearm_L"] @ SHIELD_IN_FOREARM)):
    socket = objs[socket_name]
    socket.matrix_world = rest
    bpy.context.view_layer.update()
    prop.parent = socket
    prop.matrix_parent_inverse = Matrix.Identity(4)
    prop.matrix_basis = Matrix.Identity(4)


# ====================================================================== 4. clips
ARMS = {
    "idle": {"L": dict(wrist=(0.395, -0.225, 1.085), pole=(0.7, 0.7, -0.1), face=(0.80, -0.60, 0.04)),
             "R": dict(wrist=(-0.385, -0.070, 0.930), pole=(-0.6, 0.8, 0.0), blade=(-0.20, -0.86, -0.46))},
}


def vec(a, b=None, t=0.0):
    a = Vector(a)
    return a if b is None else a.lerp(Vector(b), t)


def solve(spec):
    """spec -> Pose. Arm targets are written for the resting chest and follow it."""
    pose = Pose()
    lean, roll, yaw = spec["hips"]
    pose.set_basis("pelvis", Matrix.Identity(3))
    m = rot(Z, yaw) @ rot(Y, roll) @ rot(X, lean)
    pose.set_basis("pelvis", R3["pelvis"].inverted() @ m @ R3["pelvis"],
                   R3["pelvis"].inverted() @ Vector(spec["pelvis"]))
    s_lean, s_roll, s_yaw = spec["torso"]
    for b in ("spine_01", "spine_02", "spine_03", "chest"):
        pose.turn(b, (X, s_lean / 4), (Y, s_roll / 4), (Z, s_yaw / 4))
    breathe = spec.get("breathe", 0.0)
    if breathe:
        pose.turn("chest", (X, s_lean / 4 + breathe), (Y, s_roll / 4), (Z, s_yaw / 4))
    h_yaw, h_nod = spec["head"]
    for b, f in (("neck", 0.45), ("head", 0.55)):
        pose.turn(b, (X, (h_nod - lean - s_lean) * f), (Y, -(roll + s_roll) * f), (Z, (h_yaw - yaw - s_yaw) * f))
    for s in "LR":
        ankle, pitch = spec["feet"][s]
        solve_leg(pose, s, ankle, pitch)

    chest = pose.mat("chest") @ REST["chest"].inverted()
    turn = chest.to_3x3()
    for s in "LR":
        a = spec["arms"][s]
        wrist = chest @ Vector(a["wrist"])
        pole = turn @ Vector(a["pole"])
        if s == "R":
            shoulder = pose.origin("upperarm_R").translation
            elbow, end = two_bone(shoulder, wrist, LEN["upperarm_R"],
                                  (HEAD["hand_R"] - HEAD["forearm_R"]).length, pole)
            f = (end - elbow).normalized()
            blade = (turn @ Vector(a["blade"])).normalized()
            edge = (f - blade * f.dot(blade)).normalized()
            hand = Matrix((edge, blade.cross(edge), blade)).transposed() @ SWORD_IN_HAND.inverted()
            back = -hand.col[2]
            spec["wrist_over"] = solve_arm(pose, s, wrist, pole, back - f * back.dot(f), hand)
        else:
            solve_arm(pose, s, wrist, pole, turn @ Vector(a["face"]))
        set_fingers(pose, s, GRIPS[s])

    pelvis_turn = (pose.mat("pelvis") @ REST["pelvis"].inverted()).to_3x3().inverted()
    swing = []
    for s in "LR":
        u = pelvis_turn @ (pose.mat(f"shin_{s}").translation - pose.mat(f"thigh_{s}").translation).normalized()
        swing.append(math.degrees(math.atan2(-u.y, -u.z)))
    fwd, back = max(0.0, *swing), max(0.0, *(-a for a in swing))
    pose.turn("tabard_front_01", (X, -0.80 * fwd))
    pose.turn("tabard_front_02", (X, 0.12 * fwd))
    pose.turn("tabard_back_01", (X, 0.75 * back))
    angles, wave, phase = spec["cape"]
    for i, c in enumerate("LCR"):
        for k in range(4):
            pose.turn(f"cape_{c}_{k + 1:02d}",
                      (X, angles[k] + wave * (0.4 + 0.2 * k) * math.sin(phase - k * 1.1 + i * 0.9)))
    return pose


HEEL, BALL, BALL_Z = 0.063, HEAD["toe_L"].y - HEAD["foot_L"].y, HEAD["toe_L"].z
ANKLE_Z = HEAD["foot_L"].z


def gait_foot(q, sx, V, T, beta, y_mid, strike, push, lift, tangent):
    def stance(qq):
        n = qq / beta
        y = y_mid - V * T * beta / 2 + V * T * qq
        pitch = -strike * (1 - smooth(0.0, 0.22, n)) + push * smooth(0.55, 1.0, n)
        flat = Vector((sx, y, ANKLE_Z))
        pivot = Vector((sx, y + HEEL, 0)) if pitch < 0 else Vector((sx, y + BALL, BALL_Z))
        return pivot + rot(X, pitch) @ (flat - pivot), pitch

    if q < beta:
        return stance(q)
    s = (q - beta) / (1 - beta)
    (a1, p1), (a0, p0) = stance(beta), stance(0.0)
    m = V * T * (1 - beta) * tangent
    s2, s3 = s * s, s * s * s
    y = (2 * s3 - 3 * s2 + 1) * a1.y + (s3 - 2 * s2 + s) * m + (-2 * s3 + 3 * s2) * a0.y + (s3 - s2) * m
    z = a1.z + (a0.z - a1.z) * ease(s) + lift * math.sin(math.pi * s ** 0.8)
    return Vector((sx, y, z)), p1 + (p0 - p1) * smooth(0.0, 0.8, s)


def idle_spec(p):
    w = math.tau * p
    a = ARMS["idle"]
    return dict(
        pelvis=(0.007 * math.sin(w), 0.0, -0.016 - 0.002 * math.sin(2 * w)),
        hips=(1.0, 0.0, 0.0), torso=(1.5, 0.6 * math.sin(w), 0.0), breathe=-1.3 * math.sin(w),
        head=(5.0 * math.sin(w), 1.0 + 1.0 * math.sin(2 * w)),
        feet={"L": (Vector((0.125, 0.012, ANKLE_Z)), 0.0), "R": (Vector((-0.125, 0.012, ANKLE_Z)), 0.0)},
        arms={"L": dict(a["L"], wrist=vec(a["L"]["wrist"]) + Vector((0, 0, 0.006 * math.sin(w - 0.6)))),
              "R": dict(a["R"], wrist=vec(a["R"]["wrist"]) + Vector((0, 0, 0.006 * math.sin(w - 0.9))))},
        cape=((2.0, 1.0, 0.0, 0.0), 1.2, w), wind=(0.22 * math.sin(w), 0.22 * math.cos(w)))


def walk_spec(p):
    w = math.tau * p
    c, s = math.cos(w), math.sin(math.tau * (p - 0.05))
    a = ARMS["idle"]
    feet = {side: gait_foot((p + off) % 1, sx, 1.4, 1.0, 0.60, -0.015, 15.0, 36.0, 0.085, 0.8)
            for side, off, sx in (("L", 0.0, 0.118), ("R", 0.5, -0.118))}
    return dict(
        pelvis=(0.030 * s, 0.0, -0.042 - 0.022 * math.cos(2 * math.tau * (p - 0.05))),
        hips=(3.0, -4.0 * s, -7.0 * c), torso=(3.5, 5.0 * s, 12.5 * c), head=(0.0, 3.0), feet=feet,
        arms={"L": dict(a["L"], wrist=vec(a["L"]["wrist"]) + Vector((0, 0.045 * c, 0.012 * math.cos(2 * w)))),
              "R": dict(a["R"], wrist=vec((-0.39, -0.08, 0.95)) + Vector((0, -0.12 * c, 0.02 * c)),
                        blade=(-0.20, -0.87, -0.42 + 0.12 * c))},
        cape=((7.0, 4.0, 2.0, 1.5), 3.5, 2 * w), wind=(0.35 * math.sin(2 * w), 0.35 * math.cos(2 * w)))


def run_spec(p):
    w = math.tau * p
    c, s = math.cos(w), math.sin(w)
    feet = {side: gait_foot((p + off) % 1, sx, 4.0, 2.0 / 3.0, 0.30, -0.02, 6.0, 42.0, 0.27, 0.45)
            for side, off, sx in (("L", 0.0, 0.105), ("R", 0.5, -0.105))}
    return dict(
        pelvis=(0.016 * s, -0.01, -0.072 - 0.036 * math.cos(2 * math.tau * (p - 0.15))),
        hips=(8.0, -4.0 * s, -9.0 * c), torso=(10.0, 4.0 * s, 17.0 * c), head=(0.0, 6.0), feet=feet,
        arms={"L": dict(wrist=(0.43, -0.20 + 0.075 * c, 1.13 + 0.025 * math.cos(2 * w)), pole=(0.8, 0.6, -0.1),
                        face=(0.95, -0.30, 0.05)),
              "R": dict(wrist=(-0.42, -0.09 - 0.17 * c, 1.07 + 0.05 * c), pole=(-0.7, 0.7, 0.1),
                        blade=(-0.30, -0.93, -0.10 + 0.22 * c))},
        cape=((17.0, 10.0, 6.0, 5.0), 6.0, 2 * w), wind=(0.8 * math.sin(2 * w), 0.8 * math.cos(2 * w)))


def keyed(keys, t):
    """keys: [(time, value tuple, easing)] ; easing applies to the segment arriving at that key."""
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    for (t0, v0, _), (t1, v1, kind) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            u = {"ease": ease(u), "in": u * u, "out": 1 - (1 - u) ** 2, "lin": u}[kind]
            return Vector(v0).lerp(Vector(v1), u)
    return Vector(keys[-1][1])


def action_spec(t, table, base):
    """Blend every channel of a keyed action; table[channel] = [(t, value, easing)]."""
    spec = idle_spec(0.0)
    spec.pop("breathe")
    g = {k: keyed(v, t) for k, v in table.items()}
    spec["pelvis"] = g["pelvis"]
    spec["hips"], spec["torso"] = g["hips"], g["torso"]
    spec["head"] = (g["head"].x, g["head"].y)
    spec["arms"] = {"L": dict(wrist=g["l_wrist"], pole=g["l_pole"], face=g["l_face"].normalized()),
                    "R": dict(wrist=g["r_wrist"], pole=g["r_pole"], blade=g["r_blade"].normalized())}
    spec["cape"] = ((2 + g["cape"].x, 1 + g["cape"].x * 0.6, g["cape"].x * 0.4, g["cape"].x * 0.3), 1.2, t * 7)
    spec["wind"] = (base * math.sin(t * math.tau), base * math.cos(t * math.tau) * ease(t * 4))
    return spec


def channels(rows):
    """rows: [(t, easing, {channel: value})], a channel missing from a row is not keyed there."""
    first = idle_spec(0.0)
    rest = {"pelvis": first["pelvis"], "hips": first["hips"], "torso": first["torso"],
            "head": (first["head"][0], first["head"][1], 0), "l_wrist": first["arms"]["L"]["wrist"],
            "l_pole": first["arms"]["L"]["pole"], "l_face": first["arms"]["L"]["face"],
            "r_wrist": first["arms"]["R"]["wrist"], "r_pole": first["arms"]["R"]["pole"],
            "r_blade": first["arms"]["R"]["blade"], "cape": (0, 0, 0)}
    table = {k: [(0.0, tuple(v), "ease")] for k, v in rest.items()}
    for t, kind, values in rows:
        for k in table:
            if values == "rest":
                table[k].append((t, table[k][0][1], kind))
            elif k in values:
                table[k].append((t, values[k], kind))
    return table


ATTACK = channels([
    (0.32, "ease", dict(pelvis=(-0.02, 0.02, -0.04), hips=(0, 0, -12), torso=(-6, 0, -26), head=(0, 0, 0),
                        r_wrist=(-0.42, 0.04, 1.60), r_pole=(-1.0, 0.2, -0.3), r_blade=(-0.15, 0.55, 0.82),
                        l_wrist=(0.44, -0.20, 1.11), cape=(3, 0, 0))),
    (0.46, "in", dict(pelvis=(0.0, -0.05, -0.06), hips=(5, 0, 2), torso=(6, 0, 2),
                      r_wrist=(-0.30, -0.50, 1.36), r_pole=(-1.0, 0.1, -0.5), r_blade=(-0.05, -0.88, 0.47),
                      l_wrist=(0.48, -0.12, 1.11), l_face=(0.98, -0.2, 0.0))),
    (0.58, "out", dict(pelvis=(0.02, -0.07, -0.08), hips=(8, 0, 12), torso=(14, 0, 24), head=(0, 6, 0),
                       r_wrist=(-0.10, -0.47, 1.06), r_pole=(-0.9, -0.1, -0.5), r_blade=(0.42, -0.80, -0.42),
                       l_wrist=(0.50, -0.05, 1.11), cape=(14, 0, 0))),
    (0.72, "out", dict(pelvis=(0.02, -0.07, -0.085), torso=(16, 0, 28),
                       r_wrist=(-0.08, -0.43, 0.99), r_blade=(0.50, -0.70, -0.50))),
    (1.00, "ease", "rest"),
])
BLOCK = channels([
    (0.30, "out", dict(pelvis=(0.0, 0.02, -0.075), hips=(5, 0, -6), torso=(8, 0, -8), head=(0, 9, 0),
                       l_wrist=(-0.03, -0.37, 1.43), l_pole=(0.9, 0.0, -0.45), l_face=(0.02, -1.0, 0.05),
                       r_wrist=(-0.43, -0.02, 1.08), r_blade=(-0.35, -0.72, 0.60), cape=(6, 0, 0))),
    (0.40, "ease", dict(pelvis=(0.0, 0.035, -0.082), torso=(9, 0, -9), l_wrist=(-0.03, -0.355, 1.40), cape=(3, 0, 0))),
    (0.50, "ease", dict(pelvis=(0.0, 0.032, -0.080))),
])


def apply_basis(basis):
    """Put a basis dict on the armature (pelvis goes through its control bone)."""
    for n in ORDER:
        if n in ("root", "visor"):
            continue
        pb = pbs["CTRL_Pelvis_COG" if n == "pelvis" else n]
        m = basis.get(n, Matrix.Identity(4))
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = m.to_euler("XYZ")
        if n == "pelvis":
            pb.location = m.translation
    pbs["CTRL_Root"].location = (0, 0, 0)


def mix_basis(a, b, t):
    out = {}
    for n in ORDER:
        ma, mb = a.get(n, Matrix.Identity(4)), b.get(n, Matrix.Identity(4))
        q = ma.to_quaternion().slerp(mb.to_quaternion(), t)
        m = q.to_matrix().to_4x4()
        m.translation = ma.translation.lerp(mb.translation, t)
        out[n] = m
    return out


# ---------------------------------------------------------------- sitting, authored in stages
SIT_LEN, UP_LEN = 2.8, 2.4
SIT_HANDOFF, UP_HANDOFF = 0.45, 1.85           # weapons go to the trunk / come back to his hands
RELAXED = {f: [(14 + 5 * k, 0, 0), (24 + 6 * k, 0, 0), ((24 + 6 * k) * 0.67, 0, 0)] for k, f in enumerate(FINGERS)}
RELAXED["thumb"] = [(10, 0, 0), (18, 0, 0), (10, 0, 0)]
FLAT = {f: [(3, 0, 0), (8, 0, 0), (5.4, 0, 0)] for f in FINGERS}
FLAT["thumb"] = [(0, 0, 0), (6, 0, 0), (6, 0, 0)]
IDLE0 = solve(idle_spec(0.0)).basis


def idle_channels():
    pose = Pose()
    pose.basis = dict(IDLE0)
    spec = idle_spec(0.0)
    c = {"pelvis": spec["pelvis"], "hips": spec["hips"], "torso": spec["torso"], "head": (0, spec["head"][1], 0),
         "foot_L": spec["feet"]["L"][0], "foot_R": spec["feet"]["R"][0], "pitch": (0, 0, 0)}
    for s in "LR":
        hand = pose.mat(f"hand_{s}")
        c[f"wrist_{s}"] = hand.translation
        c[f"elbow_{s}"] = spec["arms"][s]["pole"]
        c[f"fingers_{s}"] = hand.to_3x3().col[1]
        c[f"palm_{s}"] = hand.to_3x3().col[2]
        c[f"grip_{s}"] = (1, 0, 0)                  # weights of (grip, relaxed, flat)
    return {k: tuple(v) for k, v in c.items()}


START = idle_channels()
GRIP, LOOSE, OPEN = (1, 0, 0), (0, 1, 0), (0, 0, 1)
FL, FR = (0.125, 0.012, ANKLE_Z), (-0.125, 0.012, ANKLE_Z)
DOWN, BACK_L, BACK_R = (0, 0, -1), (0.445, 0.02, 0.93), (-0.415, 0.13, 0.89)


def smooth_keys(keys, t):
    """Monotone cubic through (time, tuple) keys: continuous motion, no overshoot, rests where values hold."""
    if t <= keys[0][0]:
        return Vector(keys[0][1])
    if t >= keys[-1][0]:
        return Vector(keys[-1][1])
    i = next(i for i in range(len(keys) - 1) if t <= keys[i + 1][0])
    (t0, a), (t1, b) = keys[i], keys[i + 1]
    h, u = t1 - t0, (t - t0) / (t1 - t0)

    def tangent(j, c):
        if j <= 0 or j >= len(keys) - 1:
            return 0.0
        d0 = (keys[j][1][c] - keys[j - 1][1][c]) / (keys[j][0] - keys[j - 1][0])
        d1 = (keys[j + 1][1][c] - keys[j][1][c]) / (keys[j + 1][0] - keys[j][0])
        return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)

    u2, u3 = u * u, u * u * u
    return Vector([(2 * u3 - 3 * u2 + 1) * a[c] + (u3 - 2 * u2 + u) * h * tangent(i, c)
                   + (-2 * u3 + 3 * u2) * b[c] + (u3 - u2) * h * tangent(i + 1, c) for c in range(3)])


def timeline_of(rows):
    """rows: [(t, {channel: value})]; a channel missing from a row has no key there."""
    return {name: [(t, tuple(v[name])) for t, v in rows if name in v] for name in START}


def solve_sit(c, breathe=0.0):
    """Like solve() but with the hands placed in the world (ground, thighs, the trunk)."""
    pose = Pose()
    lean, roll, yaw = c["hips"]
    pose.set_basis("pelvis", R3["pelvis"].inverted() @ rot(Z, yaw) @ rot(Y, roll) @ rot(X, lean) @ R3["pelvis"],
                   R3["pelvis"].inverted() @ c["pelvis"])
    s_lean, s_roll, s_yaw = c["torso"]
    for b in ("spine_01", "spine_02", "spine_03", "chest"):
        pose.turn(b, (X, s_lean / 4 + (breathe if b == "chest" else 0)), (Y, s_roll / 4), (Z, s_yaw / 4))
    h_yaw, h_nod = c["head"][0], c["head"][1]
    for b, f in (("neck", 0.45), ("head", 0.55)):
        pose.turn(b, (X, (h_nod - lean - s_lean - breathe) * f), (Y, -(roll + s_roll) * f),
                  (Z, (h_yaw - yaw - s_yaw) * f))
    pitch = c["pitch"]
    solve_leg(pose, "L", c["foot_L"], pitch[0], toe_flat=False, pole=Vector((0.10, -0.6, 0.8)), yaw=pitch[2])
    solve_leg(pose, "R", c["foot_R"], pitch[1], toe_flat=False, pole=Vector((-0.10, -0.6, 0.8)), yaw=-pitch[2])
    for s in "LR":
        fingers, palm = c[f"fingers_{s}"].normalized(), c[f"palm_{s}"].normalized()
        solve_arm(pose, s, c[f"wrist_{s}"], c[f"elbow_{s}"], fingers * 0.45 - palm, frame(fingers, palm))
        w = c[f"grip_{s}"]
        total = max(1e-6, sum(w))
        set_fingers(pose, s, {f: [tuple(sum(w[n] * src[f][i][a] for n, src in enumerate((GRIPS[s], RELAXED, FLAT)))
                                        / total for a in range(3)) for i in range(3)] for f in DIGITS})
    pelvis_turn = (pose.mat("pelvis") @ REST["pelvis"].inverted()).to_3x3().inverted()
    swing = []
    for s in "LR":
        u = pelvis_turn @ (pose.mat(f"shin_{s}").translation - pose.mat(f"thigh_{s}").translation).normalized()
        swing.append(math.degrees(math.atan2(-u.y, -u.z)))
    fwd = max(0.0, *swing)
    pose.turn("tabard_front_01", (X, -0.85 * fwd))
    pose.turn("tabard_front_02", (X, 0.10 * fwd))
    pose.turn("tabard_back_01", (X, 0.55 * min(fwd, 70)))   # sat on: the back banner trails behind him
    return pose


def lowest_and_back(pose):
    """Evaluated lowest point of seat and legs, and how far back the cuirass reaches."""
    apply_basis(pose.basis)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def points(names):
        for n in names:
            e = objs[n].evaluated_get(dg)
            me = e.to_mesh()
            yield from [v.co.copy() for v in me.vertices]
            e.to_mesh_clear()

    seat = min(p.z for p in points(["SM_Knight_ThighCuisse_L", "SM_Knight_ThighCuisse_R", "SM_Knight_WaistFaulds"]))
    heels = min(p.z for p in points(["SM_Knight_SabatonBoot_L", "SM_Knight_SabatonBoot_R"]))
    back = max(p.y for p in points(["SM_Knight_BackPlate", "SM_Knight_Pauldron_L", "SM_Knight_Pauldron_R",
                                    "SM_Knight_HelmetShell", "SM_Knight_WaistFaulds"]))
    return seat, heels, back


SEAT_Y = 0.13


def seated_channels(seat_z, heel_z):
    """The final L-shaped seat: back on the trunk, right leg straight, left knee slightly up."""
    return dict(pelvis=(0, SEAT_Y, seat_z), hips=(-5, 0, 0), torso=(-13, 0, 0), head=(0, 3, 0),
                foot_L=(0.165, -0.67, heel_z[0]), foot_R=(-0.135, -0.73, heel_z[1]), pitch=(-38, -52, 9),
                wrist_R=(-0.20, -0.17, seat_z + 0.945 + 0.13), elbow_R=(-0.8, 0.5, 0.2),
                fingers_R=(0.12, -1, -0.22), palm_R=(0.1, 0, -1), grip_R=LOOSE,
                wrist_L=(0.21, -0.20, seat_z + 0.945 + 0.145), elbow_L=(0.8, 0.5, 0.2),
                fingers_L=(-0.12, -1, -0.20), palm_L=(-0.1, 0, -1), grip_L=LOOSE)


seat_z, heel_z = -0.80, [0.10, 0.095]
for _ in range(4):                      # rest the seat plates and both heels on the ground
    probe = solve_sit({k: Vector(v) for k, v in seated_channels(seat_z, heel_z).items()})
    low, heels, SIT_BACK = lowest_and_back(probe)
    seat_z += 0.004 - low
    for i, s in enumerate("LR"):
        apply_basis(probe.basis)
        bpy.context.view_layer.update()
        e = objs[f"SM_Knight_SabatonBoot_{s}"].evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        heel_z[i] -= min(v.co.z for v in me.vertices) - 0.002
        e.to_mesh_clear()
SIT_BACK = round(SIT_BACK + 0.035, 3)   # room for the cape between plate and bark
SEATED = seated_channels(seat_z, heel_z)
print("SEAT pelvis_z", round(0.945 + seat_z, 3), "heels", [round(v, 3) for v in heel_z], "sit_back", SIT_BACK)


def hands(wr, fr, pr, gr, wl, fl, pl, gl, er=(-0.7, 0.7, 0.1), el=(0.7, 0.7, 0.1)):
    return dict(wrist_R=wr, fingers_R=fr, palm_R=pr, grip_R=gr, elbow_R=er,
                wrist_L=wl, fingers_L=fl, palm_L=pl, grip_L=gl, elbow_L=el)


HANG_R, HANG_L = ((0.0, 0.25, -1), (1, -0.2, 0)), ((0.0, 0.25, -1), (-1, -0.2, 0))
PALM_DOWN_R = ((-0.55, 0.55, -0.15), DOWN)


def body(pelvis, hips, torso, nod, foot_l=None, foot_r=None, pitch=None):
    out = dict(pelvis=pelvis, hips=hips, torso=torso, head=(0, nod, 0))
    for key, val in (("foot_L", foot_l), ("foot_R", foot_r), ("pitch", pitch)):
        if val is not None:
            out[key] = val
    return out


SIT_DOWN = timeline_of([
    (0.00, START),
    # 1. both hands go back to stand sword and shield against the trunk
    (SIT_HANDOFF, {**body((0, 0.035, -0.075), (8, 0, 0), (9, 0, 0), 9, FL, FR, (0, 0, 0)),
                   **hands(BACK_R, *HANG_R, GRIP, BACK_L, *HANG_L, GRIP)}),
    (0.68, {**body((0, 0.045, -0.15), (9, 0, 0), (14, 0, 0), 10, (0.13, -0.07, 0.155), FR, (6, 0, 2)),
            **hands((-0.38, 0.10, 0.82), *HANG_R, LOOSE, (0.38, 0.02, 0.86), *HANG_L, LOOSE)}),
    (0.88, {"foot_L": (0.14, -0.19, ANKLE_Z), "foot_R": FR, "pitch": (0, 0, 4)}),
    # 2. knees bend, right hand reaches down and back
    (1.08, {**body((-0.02, 0.085, -0.36), (12, 0, 0), (24, -6, 0), 12, (0.14, -0.20, ANKLE_Z), (-0.135, -0.07, 0.15)),
            **hands((-0.42, 0.20, 0.42), *PALM_DOWN_R, OPEN,
                    (0.20, -0.20, 0.72), (-0.2, -1, -0.5), DOWN, LOOSE, er=(-0.3, 1, 0.2))}),
    (1.26, {"foot_R": (-0.14, -0.22, ANKLE_Z), "foot_L": (0.14, -0.22, ANKLE_Z)}),
    # 3. hips go down on the supporting hand
    (1.48, {**body((-0.055, 0.115, -0.63), (8, -5, 0), (18, -15, 0), 8, (0.145, -0.34, ANKLE_Z),
                   (-0.14, -0.36, ANKLE_Z), (0, 0, 6)),
            **hands((-0.42, 0.25, 0.075), *PALM_DOWN_R, OPEN,
                    (0.22, -0.26, 0.58), (-0.2, -1, -0.5), DOWN, LOOSE, er=(-0.2, 1, 0.3))}),
    # 4. seated, knees up
    (1.82, {**body((0, SEAT_Y, seat_z), (-1, 0, 0), (7, -3, 0), 6, (0.15, -0.38, ANKLE_Z),
                   (-0.14, -0.40, ANKLE_Z), (0, 0, 8)),
            **hands((-0.36, 0.19, 0.12), *PALM_DOWN_R, OPEN,
                    (0.24, -0.24, 0.45), (-0.2, -1, -0.4), DOWN, LOOSE)}),
    # 5. lean back onto the trunk
    (2.24, {**body((0, SEAT_Y, seat_z), (-5, 0, 0), (-13, 0, 0), 7, (0.155, -0.42, ANKLE_Z),
                   (-0.14, -0.46, ANKLE_Z), (-6, -6, 8)),
            **hands((-0.24, -0.08, 0.40), (0.1, -1, -0.4), (0.3, 0, -1), LOOSE,
                    (0.24, -0.10, 0.42), (-0.1, -1, -0.4), (-0.3, 0, -1), LOOSE, er=(-0.8, 0.5, 0.2),
                    el=(0.8, 0.5, 0.2))}),
    # 6. legs stretch out into the L
    (SIT_LEN, SEATED),
])

STAND_UP = timeline_of([
    (0.00, SEATED),
    # draw the feet in, come off the trunk, plant the right hand
    (0.55, {**body((0, SEAT_Y - 0.01, seat_z), (6, -3, 0), (16, -8, 0), 8, (0.15, -0.34, ANKLE_Z),
                   (-0.145, -0.38, ANKLE_Z), (0, 0, 8)),
            **hands((-0.41, 0.23, 0.085), *PALM_DOWN_R, OPEN,
                    (0.22, -0.30, 0.50), (-0.2, -1, -0.5), DOWN, LOOSE, er=(-0.2, 1, 0.3))}),
    # push up
    (1.05, {**body((-0.03, 0.04, -0.53), (18, -4, 0), (27, -9, 0), 10, (0.14, -0.16, ANKLE_Z),
                   (-0.145, -0.30, ANKLE_Z), (0, 0, 5)),
            **hands((-0.42, 0.14, 0.24), *PALM_DOWN_R, OPEN,
                    (0.20, -0.22, 0.64), (-0.2, -1, -0.6), DOWN, LOOSE, er=(-0.2, 1, 0.3))}),
    (1.28, {"foot_L": (0.13, -0.05, 0.15)}),
    (1.45, {**body((0, 0.02, -0.24), (13, 0, 0), (18, -2, 0), 8, FL, (-0.145, -0.24, ANKLE_Z), (0, 0, 2)),
            **hands((-0.34, -0.06, 0.72), *HANG_R, LOOSE, (0.28, -0.12, 0.82), *HANG_L, LOOSE)}),
    (1.62, {"foot_R": (-0.135, -0.11, 0.155)}),
    # reach back for sword and shield
    (UP_HANDOFF, {**body((0, 0.035, -0.08), (7, 0, 0), (9, 0, 0), 8, FL, FR, (0, 0, 0)),
                  **hands(BACK_R, *HANG_R, GRIP, BACK_L, *HANG_L, GRIP)}),
    (UP_LEN, START),
])


def sit_pose(table, t):
    return solve_sit({name: smooth_keys(keys, t) for name, keys in table.items()}).basis


def sit_idle_pose(p):
    w = math.tau * p
    c = {k: Vector(v) for k, v in SEATED.items()}
    c["head"] = Vector((5.0 * math.sin(w), 3.0 + 1.5 * math.sin(w), 0))
    for s in "LR":
        c[f"wrist_{s}"] = c[f"wrist_{s}"] + Vector((0, 0, 0.004 * math.sin(w)))
    return solve_sit(c, breathe=-1.8 * math.sin(w)).basis


# ---------------------------------------------------------------- frames of every clip
def frame_count(seconds):
    return int(round(seconds * FPS)) + 1


CLIPS = {}      # name -> {"poses": [basis dict], "shapes": [{key: value}]}
for name, seconds, fn in (("Idle", 3.0, idle_spec), ("Walk", 1.0, walk_spec), ("Run", 2.0 / 3.0, run_spec)):
    n = frame_count(seconds)
    specs = [fn((i / (n - 1)) % 1.0) for i in range(n)]
    if name != "Idle":                                  # lower the hips where a leg would be overstretched
        need = []
        for sp in specs[:-1]:
            STRETCH.clear()
            probe = solve(dict(sp))
            worst = 0.0
            for s in "LR":
                hip = probe.mat(f"thigh_{s}").translation
                ankle = sp["feet"][s][0]
                reach = 0.988 * (LEN["thigh_L"] + LEN["shin_L"])
                flat = math.hypot(ankle.x - hip.x, ankle.y - hip.y)
                worst = max(worst, hip.z - (ankle.z + math.sqrt(max(0.0, reach ** 2 - flat ** 2))))
            need.append(worst)
        m = len(need)
        soft = [max(need[(i + d) % m] * (1 - abs(d) / 4) for d in range(-3, 4)) for i in range(m)]
        for i, sp in enumerate(specs):
            sp["pelvis"] = (sp["pelvis"][0], sp["pelvis"][1], sp["pelvis"][2] - soft[i % m])
        print("HIPS", name, "extra drop max", round(max(soft), 3))
    STRETCH.clear()
    over = 0.0
    poses = []
    for sp in specs:
        poses.append(solve(sp).basis)
        over = max(over, sp.get("wrist_over", 0.0))
    print("CLIP", name, "frames", n, "max_leg_stretch", round(max(STRETCH), 3), "wrist_over_limit_deg", round(over, 1))
    CLIPS[name] = dict(poses=poses, shapes=[{"Wind_A": sp["wind"][0], "Wind_B": sp["wind"][1]} for sp in specs])

for name, seconds, table in (("Attack", 1.0, ATTACK), ("Block", 0.5, BLOCK)):
    n = frame_count(seconds)
    specs = [action_spec(i / (n - 1) * seconds, table, 0.3 if name == "Attack" else 0.2) for i in range(n)]
    over, poses = 0.0, []
    for sp in specs:
        poses.append(solve(sp).basis)
        over = max(over, sp.get("wrist_over", 0.0))
    print("CLIP", name, "frames", n, "wrist_over_limit_deg", round(over, 1))
    CLIPS[name] = dict(poses=poses, shapes=[{"Wind_A": sp["wind"][0], "Wind_B": sp["wind"][1]} for sp in specs])

n_down = frame_count(SIT_LEN)
down_times = [i / (n_down - 1) * SIT_LEN for i in range(n_down)]
CLIPS["SitDown"] = dict(poses=[sit_pose(SIT_DOWN, t) for t in down_times])
n_up = frame_count(UP_LEN)
up_times = [i / (n_up - 1) * UP_LEN for i in range(n_up)]
CLIPS["StandUp"] = dict(poses=[sit_pose(STAND_UP, t) for t in up_times])
n_idle = frame_count(3.0)
CLIPS["SitIdle"] = dict(poses=[sit_idle_pose((i / (n_idle - 1)) % 1.0) for i in range(n_idle)])
# the sit starts and ends exactly on the Idle pose, and SitIdle exactly where SitDown ends
for i, t in enumerate(down_times):
    if t < 0.3:
        CLIPS["SitDown"]["poses"][i] = mix_basis(IDLE0, CLIPS["SitDown"]["poses"][i], ease(t / 0.3))
for i, t in enumerate(up_times):
    if t > UP_HANDOFF:
        CLIPS["StandUp"]["poses"][i] = mix_basis(CLIPS["StandUp"]["poses"][i], IDLE0,
                                                 ease((t - UP_HANDOFF) / (UP_LEN - UP_HANDOFF)))
CLIPS["SitIdle"]["poses"][0] = CLIPS["SitIdle"]["poses"][-1] = CLIPS["SitDown"]["poses"][-1]
CLIPS["StandUp"]["poses"][0] = CLIPS["SitDown"]["poses"][-1]


# ---------------------------------------------------------------- cloth for the new sit-down
def borrow(path, names, assigns):
    """Definitions from a sibling script, without running it."""
    import ast
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    tree.body = [node for node in tree.body
                 if (isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names)
                 or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in assigns)]
    ns = dict(bpy=bpy, np=np, math=math, KDTree=__import__("mathutils").kdtree.KDTree,
              Vector=Vector, sc=sc, arm=arm, pbs=pbs, objs=objs)
    exec(compile(tree, path, "exec"), ns)
    return ns


sim = borrow(os.path.join(HERE, "10_sit_hands_wind.py"), ("skin_matrices", "Cloth", "add_key"), ("CAPSULES",))
sim.update(TRUNK_R=6.0, TRUNK_Y=SIT_BACK + 6.0)          # a flat bark surface at sitBackDistance
cloth_objs = [objs["SM_Knight_Cape"], objs["SM_Knight_WaistCloth"]]
for o in [arm] + [c.data.shape_keys for c in cloth_objs]:
    o.animation_data.action = None
for c in cloth_objs:
    for k in c.data.shape_keys.key_blocks:
        k.value = 0.0

DOWN_KEYS = [f"Down_{f:03d}" for f in (10, 20, 28, 36, 44, 54, 68, n_down)]
UP_KEYS = [f"Up_{f:03d}" for f in (10, 20, 28, 36, 46, 58)]


def armour_profile(names, z0, z1):
    """How far back the armour reaches at each height of the rest pose."""
    pts = np.vstack([np.array([v.co for v in objs[n].data.vertices]) for n in names])
    pts = pts[(np.abs(pts[:, 0]) < 0.17) & (pts[:, 1] > 0)]
    zs = np.linspace(z0, z1, 16)
    return zs, np.array([pts[np.abs(pts[:, 2] - z) < 0.035, 1].max(initial=0.0) for z in zs]) + 0.016


BACK_ARMOUR = [("chest", *armour_profile(["SM_Knight_BackPlate"], 1.09, 1.47)),
               ("pelvis", *armour_profile(["SM_Knight_WaistFaulds", "SM_Knight_BeltsAndBuckles"], 0.72, 1.09))]


class Cape(sim["Cloth"]):
    """Capsules are round, the back plates are flat and wide: keep the cape behind them in bone space."""

    def collide(self, caps):
        super().collide(caps)
        for bone, zs, ys in BACK_ARMOUR:
            m = np.array(pbs[bone].matrix @ pbs[bone].bone.matrix_local.inverted())
            rot3, move = m[:3, :3], m[:3, 3]
            local = (self.x - move) @ rot3
            surface = np.interp(local[:, 2], zs, ys)
            hit = (~self.pin & (np.abs(local[:, 0]) < 0.24) & (local[:, 2] > zs[0]) & (local[:, 2] < zs[-1])
                   & (local[:, 1] < surface))
            local[hit, 1] = surface[hit]
            self.x[hit] = local[hit] @ rot3.T + move


for o in cloth_objs:              # glTF keeps 4 bone influences: the sim must inverse-skin with the same 4
    for v in o.data.vertices:
        ranked = sorted(((g.weight, g.group) for g in v.groups if o.vertex_groups[g.group].name in pbs), reverse=True)
        total = sum(w for w, _ in ranked[:4])
        for w, group in ranked[:4]:
            o.vertex_groups[group].add([v.index], w / total, "REPLACE")
        for _, group in ranked[4:]:
            o.vertex_groups[group].remove([v.index])
cloths = [Cape(cloth_objs[0]), sim["Cloth"](cloth_objs[1])]
drapes = {}


def simulate(basis, snapshot=None):
    apply_basis(basis)
    bpy.context.view_layer.update()
    caps = [(np.array(pbs[b].head, np.float64), np.array(pbs[b].tail, np.float64), ra, rb)
            for b, ra, rb in sim["CAPSULES"]]
    for c in cloths:
        target, mats = c.skinned()
        c.step(target, caps)
        if snapshot:
            pos = c.mesh_positions()
            h = np.c_[pos, np.ones(len(pos))]
            drapes[(c.obj.name, snapshot)] = np.linalg.solve(mats, h[..., None])[:, :3, 0]


down_at = {int(k[5:]): k for k in DOWN_KEYS[:-1]}
for f in range(1, n_down + 46):                          # the last key is the settled drape
    simulate(CLIPS["SitDown"]["poses"][min(f, n_down) - 1],
             DOWN_KEYS[-1] if f == n_down + 45 else down_at.get(f))
for f in range(1, n_up + 1):                             # the same cloth keeps going as he stands
    simulate(CLIPS["StandUp"]["poses"][f - 1], f"Up_{f:03d}" if f"Up_{f:03d}" in UP_KEYS else None)
for c in cloths:
    for key in DOWN_KEYS + UP_KEYS:
        sim["add_key"](c.obj, key, drapes[(c.obj.name, key)])
    print("CLOTH", c.obj.name, "simulated")


def morph_at(points, f):
    """points: [(frame, key or None)] -> cross-faded key weights at frame f."""
    for (f0, k0), (f1, k1) in zip(points, points[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0)
            out = {k0: 1 - t} if k0 else {}
            if k1:
                out[k1] = t
            return out
    return {points[-1][1]: 1.0} if points[-1][1] else {}


down_points = [(1, None)] + [(int(k[5:]), k) for k in DOWN_KEYS]
up_points = [(1, DOWN_KEYS[-1])] + [(int(k[3:]), k) for k in UP_KEYS] + [(n_up, None)]
CLIPS["SitDown"]["shapes"] = [morph_at(down_points, i + 1) for i in range(n_down)]
CLIPS["StandUp"]["shapes"] = [morph_at(up_points, i + 1) for i in range(n_up)]
CLIPS["SitIdle"]["shapes"] = [{DOWN_KEYS[-1]: 1.0} for _ in range(n_idle)]


# ---------------------------------------------------------------- actions + NLA tracks
def write_curve(act, owner, path, index, values):
    fc = act.fcurve_ensure_for_datablock(owner, path, index=index)
    fc.keyframe_points.add(len(values))
    co = np.empty(len(values) * 2, np.float32)
    co[0::2] = np.arange(1, len(values) + 1)
    co[1::2] = values
    fc.keyframe_points.foreach_set("co", co)
    fc.update()


def nla_strip(owner, name, action):
    ad = owner.animation_data
    track = ad.nla_tracks.new()
    track.name = name
    st = track.strips.new(name, 1, action)
    if not st.action_slot:
        st.action_slot = action.slots[0]
    track.mute = True


ALL_KEYS = ["Wind_A", "Wind_B"] + DOWN_KEYS + UP_KEYS + [f"Sit_{k:03d}" for k in (15, 30, 45, 60, 75, 135)]
for name, clip in CLIPS.items():
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    frames = len(clip["poses"])
    for n in ORDER:
        if n in ("root", "visor"):
            continue
        bone = "CTRL_Pelvis_COG" if n == "pelvis" else n
        prev = Euler((0, 0, 0), "XYZ")
        eulers = []
        for basis in clip["poses"]:
            prev = basis.get(n, Matrix.Identity(4)).to_quaternion().to_euler("XYZ", prev)
            eulers.append(prev)
        for i in range(3):
            write_curve(act, arm, f'pose.bones["{bone}"].rotation_euler', i, [e[i] for e in eulers])
        pbs[bone].rotation_mode = "XYZ"
    locs = [b.get("pelvis", Matrix.Identity(4)).translation for b in clip["poses"]]
    for i in range(3):
        write_curve(act, arm, 'pose.bones["CTRL_Pelvis_COG"].location', i, [v[i] for v in locs])
        write_curve(act, arm, 'pose.bones["CTRL_Root"].location', i, [0.0] * frames)
    arm.animation_data.action = None
    nla_strip(arm, name, act)
    for c in cloth_objs:
        keys = c.data.shape_keys
        act_k = bpy.data.actions.new(f"{name}__{c.name}")
        act_k.use_fake_user = True
        keys.animation_data.action = act_k
        for key in ALL_KEYS:
            write_curve(act_k, keys, f'key_blocks["{key}"].value', 0,
                        [clip["shapes"][i].get(key, 0.0) for i in range(frames)])
        keys.animation_data.action = None
        for k in keys.key_blocks:
            k.value = 0.0
        nla_strip(keys, name, act_k)


def rest_pose():
    arm.animation_data.action = None
    for c in cloth_objs:
        c.data.shape_keys.animation_data.action = None
        for k in c.data.shape_keys.key_blocks:
            k.value = 0.0
    for pb in pbs:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()


def play(name, frame_no=None):
    rest_pose()
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    if not arm.animation_data.action_slot:
        arm.animation_data.action_slot = act.slots[0]
    for c in cloth_objs:
        a = bpy.data.actions.get(f"{name}__{c.name}")
        if a:
            ad = c.data.shape_keys.animation_data
            ad.action = a
            if not ad.action_slot:
                ad.action_slot = a.slots[0]
    if frame_no is not None:
        sc.frame_set(frame_no)


# ====================================================================== 5. checks
def tree_of(o, dg):
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    mw = e.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(verts, tris), verts


def check(name, window=(0.0, 99.0)):
    body = [o for o in objs if o.type == "MESH" and o.name.startswith("SM_Knight")
            and o.name not in ("SM_Knight_Underbody", "SM_Knight_ChainmailSuit")]
    skip = {"Prop_Sword": {"SM_Knight_FingerPlates_R", "SM_Knight_GauntletCuff_R"},
            "Prop_Shield": {"SM_Knight_FingerPlates_L", "SM_Knight_GauntletCuff_L", "SM_Knight_Forearm_L",
                            "SM_Knight_ElbowGuard_L"}}
    hits, floor, tip = {}, 9.0, 9.0
    play(name)
    ground = 9.0
    for f in range(1, len(CLIPS[name]["poses"]) + 1):
        if not window[0] <= (f - 1) / FPS <= window[1]:
            continue
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {o.name: tree_of(o, dg) for o in body + [sword, shield]}
        for prop in ("Prop_Sword", "Prop_Shield"):
            for o in body:
                if o.name not in skip[prop] and trees[prop][0].overlap(trees[o.name][0]):
                    hits.setdefault(f"{prop[5:]}x{o.name[10:]}", []).append(f)
        if trees["Prop_Sword"][0].overlap(trees["Prop_Shield"][0]):
            hits.setdefault("SwordxShield", []).append(f)
        floor = min(floor, *(v.z for s in "LR" for v in trees[f"SM_Knight_SabatonBoot_{s}"][1]))
        ground = min(ground, *(v.z for n in ("SM_Knight_ThighCuisse_L", "SM_Knight_ThighCuisse_R", "SM_Knight_WaistFaulds",
                                             "SM_Knight_FingerPlates_R", "SM_Knight_GauntletCuff_R")
                               for v in trees[n][1]))
        tip = min(tip, *(v.z for v in trees["Prop_Sword"][1]))
    print("CHECK", name, "seat_hand_min_z", round(ground, 3), "boot_min_z", round(floor, 3), "sword_min_z", round(tip, 3),
          "overlaps", {k: (len(v), v[0], v[-1]) for k, v in hits.items()})


def stretch_check(name):
    """No cloth strips: longest edge stretch on cape and skirt over the whole clip."""
    def lengths():
        dg = bpy.context.evaluated_depsgraph_get()
        out = []
        for c in cloth_objs:
            e = c.evaluated_get(dg)
            me = e.to_mesh()
            co = np.array([v.co for v in me.vertices])
            edges = np.array([ed.vertices for ed in me.edges])
            out.append(np.linalg.norm(co[edges[:, 0]] - co[edges[:, 1]], axis=1))
            e.to_mesh_clear()
        return out

    rest_pose()
    base = lengths()
    play(name)
    worst = [[0.0, 0.0, 0] for _ in cloth_objs]           # longest edge (m), stretch p99.5, frame
    for f in range(1, len(CLIPS[name]["poses"]) + 1):
        sc.frame_set(f)
        for w, now, before in zip(worst, lengths(), base):
            grown = now - before
            if grown.max() > w[0]:
                w[0], w[2] = float(grown.max()), f
            long = before > 0.008
            w[1] = max(w[1], float(np.percentile(now[long] / before[long], 99.5)))
    print("STRETCH", name, {c.name[10:]: (round(w[0], 3), round(w[1], 2), w[2]) for c, w in zip(cloth_objs, worst)})


def slide_check(name, speed, beta):
    """Planted foot must travel backwards at exactly the ground speed."""
    n = len(CLIPS[name]["poses"])
    play(name)
    track = []
    for f in range(1, n + 1):
        sc.frame_set(f)
        track.append(pbs["foot_L"].head.copy())
    errors = []
    for i in range(n - 1):
        q0, q1 = i / (n - 1), (i + 1) / (n - 1)
        if q0 >= 0.23 * beta and q1 <= 0.55 * beta:      # sole flat on the ground
            errors.append(abs((track[i + 1].y - track[i].y) * FPS - speed))
            errors.append(abs(track[i + 1].z - track[i].z) * FPS)
    print("SLIDE", name, "flat frames", len(errors) // 2, "max_speed_error_m_s", round(max(errors), 4))


slide_check("Walk", 1.4, 0.60)
slide_check("Run", 4.0, 0.30)
for name in ("Idle", "Walk", "Run", "Attack", "Block"):
    check(name)
for name in ("Walk", "Run", "SitDown", "SitIdle", "StandUp"):
    stretch_check(name)
check("SitDown", (0.0, SIT_HANDOFF))
check("StandUp", (UP_HANDOFF, UP_LEN))
rest_pose()


# ====================================================================== 6. save + export
sc.frame_start, sc.frame_end = 1, frame_count(3.0)
fx.save_blend(os.path.join(ASSET, "blend", "knight_v10.blend"))
body_meshes = [o for o in objs if o.type == "MESH" and o.name.startswith("SM_Knight")]
sockets = [o for o in objs if o.type == "EMPTY" and o.name.startswith("Socket_")]
owners = [arm] + [c.data.shape_keys for c in cloth_objs]
GLB_ANIM = dict(export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True,
                export_morph=True, export_morph_normal=True, export_morph_tangent=False, export_def_bones=True)



def bake_morphs(path):
    """The glTF exporter samples shape keys while their NLA tracks are muted (frozen weights): write them per frame."""
    with open(path, "rb") as fh:
        raw = fh.read()
    size = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + size])
    blob = bytearray(raw[28 + size:])

    def accessor(values, kind, count, limits=False):
        data = np.asarray(values, "<f4").tobytes()
        gltf["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        acc = {"bufferView": len(gltf["bufferViews"]) - 1, "componentType": 5126, "count": count, "type": kind}
        if limits:
            acc.update(min=[float(min(values))], max=[float(max(values))])
        gltf["accessors"].append(acc)
        return len(gltf["accessors"]) - 1

    for anim in gltf["animations"]:
        for ch in anim["channels"]:
            if ch["target"]["path"] != "weights":
                continue
            node = gltf["nodes"][ch["target"]["node"]]
            act = bpy.data.actions[f"{anim['name']}__{node['name']}"]
            curves = {fc.data_path.split('"')[1]: fc for fc in act.layers[0].strips[0].channelbags[0].fcurves}
            names = gltf["meshes"][node["mesh"]]["extras"]["targetNames"]
            frames = range(1, int(act.frame_range[1]) + 1)
            values = [curves[n].evaluate(f) if n in curves else 0.0 for f in frames for n in names]
            times = [f / sc.render.fps for f in frames]
            anim["samplers"][ch["sampler"]] = {"input": accessor(times, "SCALAR", len(times), True),
                                               "output": accessor(values, "SCALAR", len(values)),
                                               "interpolation": "LINEAR"}
    gltf["buffers"][0]["byteLength"] = len(blob)
    head = json.dumps(gltf, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    blob.extend(b"\0" * (-len(blob) % 4))
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(blob)) + struct.pack("<I4s", len(head), b"JSON")
                 + head + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


export = [arm] + body_meshes + sockets
for o in export:
    o.hide_set(False)
fx.export_glb(os.path.join(ASSET, "final", "medieval_knight.glb"), export, **GLB_ANIM)
for suffix in (".glb", "_draco.glb"):
    bake_morphs(os.path.join(ASSET, "final", "medieval_knight" + suffix))

fx.select(export)
for owner in owners:                                     # the FBX exporter skips muted tracks
    for track in owner.animation_data.nla_tracks:
        track.mute = False
bpy.ops.export_scene.fbx(filepath=os.path.join(ASSET, "final", "medieval_knight.fbx"), use_selection=True,
                         add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False,
                         bake_anim_use_nla_strips=True, path_mode="RELATIVE", embed_textures=False)
for owner in owners:
    for track in owner.animation_data.nla_tracks:
        track.mute = True
rest_pose()

with open(os.path.join(REPO, "simulation", "assets", "knight.json"), "w") as fh:
    json.dump({"walkSpeed": 1.4, "runSpeed": 4.0, "sitDownHandoff": SIT_HANDOFF, "standUpHandoff": UP_HANDOFF,
               "sitBackDistance": SIT_BACK}, fh)

# web game file (v10 is already saved, so trim in memory): contract clips only, 1024 px textures
for owner in owners:
    for track in list(owner.animation_data.nla_tracks):
        if track.name in ("Sit_L_Tree", "Wind"):
            owner.animation_data.nla_tracks.remove(track)
for c in cloth_objs:
    for act in bpy.data.actions:
        if act.name.endswith(f"__{c.name}"):
            bag = act.layers[0].strips[0].channelbags[0]
            for fc in [fc for fc in bag.fcurves if '"Sit_' in fc.data_path]:
                bag.fcurves.remove(fc)
    for key in [k for k in c.data.shape_keys.key_blocks if k.name.startswith("Sit_")]:
        c.shape_key_remove(key)
game = export + [sword, shield]
used = {n.image for o in game if o.type == "MESH" for s in o.material_slots
        for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
for img in used:
    if max(img.size) > 1024:
        img.scale(1024, 1024)
out = os.path.join(REPO, "simulation", "assets", "knight.glb")
os.makedirs(os.path.dirname(out), exist_ok=True)
fx.select(game)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=False,
                          export_tangents=False, export_image_format="WEBP", export_image_quality=82,
                          export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=6, **GLB_ANIM)
bake_morphs(out)
print("EXPORTED", {os.path.basename(p): round(os.path.getsize(p) / 1e6, 2) for p in (
    out, os.path.join(ASSET, "final", "medieval_knight.glb"),
    os.path.join(ASSET, "final", "medieval_knight_draco.glb"),
    os.path.join(ASSET, "final", "medieval_knight.fbx"))})
