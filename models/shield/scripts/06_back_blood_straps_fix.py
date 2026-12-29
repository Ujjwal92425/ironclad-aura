"""shield_v05 -> v06: wooden back (no mirrored front art), splattered blood, flatter gold relief,
curved arm straps, baked export material.
Run: blender -b ../blend/shield_v05.blend --python 06_back_blood_straps_fix.py
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ASSET), "common"))
import assetfix as fx  # noqa: E402

objs = bpy.data.objects
body = objs["SM_KnightShield_Body"]
hero = [o for o in objs if o.type == "MESH" and o.get("hero")]

dg = bpy.context.evaluated_depsgraph_get()
tree = BVHTree.FromObject(body, dg)


def surface_y(x, z, from_back):
    """Body surface height at (x, z), looking from the back (+Y) or front (-Y)."""
    origin = Vector((x, 1.0 if from_back else -1.0, z))
    hit = tree.ray_cast(origin, Vector((0, -1 if from_back else 1, 0)))[0]
    return hit.y if hit else None


# --- gold scrollwork sat proud like tubes: press it towards the face
fil = objs["SM_KnightShield_Filigree"]
for v in fil.data.vertices:
    y = surface_y(v.co.x, v.co.z, False)
    if y is not None and v.co.y < y:
        v.co.y = y + (v.co.y - y) * 0.55
fil.data.update()

# --- straps: rebuild as curved leather arm bands with buckles and a padded forearm cushion
old = objs["SM_KnightShield_BackStraps"]
leather = bpy.data.materials["Mat_Shield_BackLeather"]
brass = bpy.data.materials["Mat_Shield_AntiqueGold"]
iron = bpy.data.materials["Mat_Shield_DarkIron"]
bm = bmesh.new()


def grid(nu, nv, point, mat):
    rows = [[bm.verts.new(point(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]))
            f.material_index = mat
            faces.append(f)
    return faces


def solid(faces, thickness):
    bm.normal_update()  # new faces have no normal yet, and solidify would add zero thickness
    res = bmesh.ops.solidify(bm, geom=faces, thickness=thickness)
    for e in res["geom"]:
        if isinstance(e, bmesh.types.BMFace):
            e.material_index = faces[0].material_index


def box(centre, size, mat):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=r["verts"])
    bmesh.ops.translate(bm, vec=centre, verts=r["verts"])
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = mat


def pad(u, v):  # quilted cushion that follows the curve of the back
    z = -0.155 + 0.31 * v
    x = (-0.085 + 0.17 * u) * math.sqrt(1 - 0.75 * abs(2 * v - 1) ** 5)  # rounded ends
    edge = min(1.0, 5 * min(u, 1 - u, v, 1 - v))
    quilt = 0.0035 * abs(math.sin(u * math.pi * 4) * math.sin(v * math.pi * 6))
    y = surface_y(x, z, True) or 0.0
    return Vector((x, y + 0.002 + edge * (0.009 + quilt), z))


solid(grid(12, 18, pad, 0), 0.003)
for zc in (0.085, -0.085):
    half = 0.105

    def band(u, v, zc=zc):
        x = -half + 2 * half * u
        z = zc - 0.022 + 0.044 * v
        y = (surface_y(x, z, True) or 0.0) + 0.004 + 0.052 * math.sin(math.pi * u) ** 0.6
        return Vector((x, y, z))

    solid(grid(16, 2, band, 0), 0.006)
    mid = band(0.68, 0.5)
    for dz in (-0.027, 0.027):
        box(mid + Vector((0, 0.004, dz)), (0.040, 0.007, 0.006), 1)
    for dx in (-0.020, 0.020, 0.0):
        box(mid + Vector((dx, 0.004, 0)), (0.006, 0.007, 0.058 if dx else 0.048), 1)
    for u in (0.015, 0.985):  # iron anchor plates and rivets
        a = band(u, 0.5)
        box(a, (0.026, 0.010, 0.058), 2)
        for dz in (-0.018, 0.018):
            r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.006)
            bmesh.ops.translate(bm, vec=a + Vector((0, 0.006, dz)), verts=r["verts"])
            for f in {f for v in r["verts"] for f in v.link_faces}:
                f.material_index = 1

bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for f in bm.faces:
    f.smooth = True
mesh = bpy.data.meshes.new("SM_KnightShield_BackStraps")
bm.to_mesh(mesh)
bm.free()
for m in (leather, brass, iron):
    mesh.materials.append(m)
mesh.set_sharp_from_angle(angle=math.radians(35))
mesh.uv_layers.new(name="UVMap")
old.data = mesh

# --- one clean atlas for all parts, then bake without the old blood
fx.select(hero)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.object.mode_set(mode="OBJECT")
for m in bpy.data.materials:
    if m.use_nodes and "Blood_Intensity" in m.node_tree.nodes:
        m.node_tree.nodes["Blood_Intensity"].outputs[0].default_value = 0.0

maps = fx.bake_pbr(hero)
pos, nrm, mask, owner = fx.raster(hero)
base, rough, metal, normal, ao = (maps[k] for k in ("base", "rough", "metal", "normal", "ao"))
names = [o.name for o in hero]

# --- back of the board: vertical oak planks instead of a mirror of the front painting
back = (owner == names.index("SM_KnightShield_Body")) & (nrm[..., 1] > 0.35)
x = pos[..., 0]
plank = np.floor((x + 0.4) / 0.085)
grain = fx.noise3(pos * np.array([10.0, 10.0, 0.9], np.float32), 14, 31, 4)
fine = fx.noise3(pos * np.array([10.0, 10.0, 0.6], np.float32), 70, 32, 3)
tone = 0.75 + 0.5 * fx.noise3(np.stack([plank, plank, plank], -1).astype(np.float32) * 0.37, 1.0, 33, 1)
oak = (np.array([0.13, 0.075, 0.040]) + (np.array([0.30, 0.19, 0.105]) - np.array([0.13, 0.075, 0.040]))
       * fx.smooth(0.3, 0.75, grain * 0.7 + fine * 0.3)[..., None]) * tone[..., None]
seam = 1 - fx.smooth(0.0010, 0.0028, np.abs(((x + 0.4) / 0.085) % 1.0 - 0.0) * 0.085)
seam = np.maximum(seam, 1 - fx.smooth(0.0010, 0.0028, (1 - ((x + 0.4) / 0.085) % 1.0) * 0.085))
oak = oak * (1 - 0.75 * seam[..., None])
base = np.where(back[..., None], oak.astype(np.float32), base)
rough = np.where(back, 0.62 + 0.25 * (1 - fine), rough)
metal = np.where(back, 0.0, metal)
height = (grain - 0.5) * 0.0012 + (fine - 0.5) * 0.0005 - seam * 0.0025  # metres


def slope(axis):  # texture-space gradient is the tangent-space slope; skip atlas island borders
    dh = np.roll(height, -1, axis) - np.roll(height, 1, axis)
    span = np.linalg.norm(np.roll(pos, -1, axis) - np.roll(pos, 1, axis), axis=-1)
    inside = np.roll(back, -1, axis) & np.roll(back, 1, axis) & (span < 0.01)
    return np.where(inside, dh / np.maximum(span, 1e-5), 0.0)


wood = np.stack([-slope(1), -slope(0), np.ones_like(height)], -1)
wood = (wood / np.linalg.norm(wood, axis=-1, keepdims=True) * 0.5 + 0.5).astype(np.float32)
normal = np.where(back[..., None], wood, normal)

# --- front: weathered steel, then battle blood
field = (owner == names.index("SM_KnightShield_Body")) & ~back
base = np.where(field[..., None], base * 0.78, base)
front = (0, -1, 0)
cover = fx.blood(pos, nrm, mask & ~back, [
    ((-0.15, -0.05, 0.19), front, (0.7, 0, -0.7), 0.105, 150),
    ((0.10, -0.06, -0.14), front, (0.5, 0, -0.85), 0.090, 130),
    ((-0.03, -0.06, -0.31), front, (-0.4, 0, -1), 0.070, 80),
    ((0.24, -0.04, 0.30), front, (0.8, 0, 0.5), 0.050, 45),
], seed=5)
base, rough, metal = fx.paint_blood(base, rough, metal, cover)

tex = os.path.join(ASSET, "textures")
mat = fx.pbr_material("Mat_Shield_Export", *fx.save_set(tex, "shield", base, rough, metal, normal, ao))
for o in hero:
    o.data.materials.clear()
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.material_index = 0

out = os.path.join(ASSET, "blend", "shield_v06.blend")
fx.save_blend(out)
fx.export_glb(os.path.join(ASSET, "final", "knight_kite_shield.glb"), hero)
wip = os.path.join(ASSET, "previews", "wip", "v06")
os.makedirs(wip, exist_ok=True)
fx.render(os.path.join(wip, "front.png"), fx.camera("c1", (-0.55, -1.9, 0.25), (0, 0, 0), 70))
fx.render(os.path.join(wip, "back.png"), fx.camera("c2", (0.75, 1.75, 0.3), (0, 0, 0), 70))
print("TRIS", fx.tri_count(hero))
