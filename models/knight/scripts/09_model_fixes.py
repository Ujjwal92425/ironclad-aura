"""knight_v08 -> v09 model fixes:
  1. collapsed UVs (one texel per quad) on armour and skirt
  2. darker forged steel, splattered blood, torn alpha-cut cape and skirt
  3. wrist/hand rig: forearm twist bone, curl axes, anatomical limits, DIP coupling
Run: blender -b ../blend/knight_v08.blend --python 09_model_fixes.py
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
TEX = os.path.join(ASSET, "textures")
sys.path.insert(0, os.path.join(os.path.dirname(ASSET), "common"))
import assetfix as fx  # noqa: E402

objs = bpy.data.objects
arm = objs["Armature_Knight"]
knight = [o for o in objs if o.type == "MESH" and o.name.startswith("SM_Knight")]

# ------------------------------------------------------------------ 1. UVs
ENGRAVED = {"Mat_Knight_EngravedCuirassSteel", "Mat_Knight_ChestPlateBloodiedSteel",
            "Mat_Knight_EngravedPauldronSteel", "Mat_Knight_IvoryTabard"}


def uv_area(uv, loops):
    pts = [uv[i].uv for i in loops]
    return abs(sum(pts[i - 1].x * pts[i].y - pts[i].x * pts[i - 1].y for i in range(len(pts)))) / 2


def box_uv(co, n):
    ax = max(range(3), key=lambda i: abs(n[i]))
    return (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))


fixed = {}
for o in knight:
    me = o.data
    uv = me.uv_layers.active.data
    for p in me.polygons:
        mat = o.material_slots[p.material_index].material.name if o.material_slots else ""
        if mat == "Mat_Knight_CrimsonCloth":  # skirt: proper cylindrical unwrap, v runs top -> hem
            ref = math.atan2(p.center.x, -p.center.y)
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                a = math.atan2(co.x, -co.y)
                a += math.tau * round((ref - a) / math.tau)
                uv[li].uv = (a / math.tau * 2.0, (0.962 - co.z) / 0.545)  # stay below v=1 so the hem never wraps to the top
            continue
        if uv_area(uv, p.loop_indices) > 1e-9 or p.area < 1e-7:
            continue
        for li in p.loop_indices:
            u, v = box_uv(me.vertices[me.loops[li].vertex_index].co, p.normal)
            if mat in ENGRAVED:  # keep the plain look, but give the tangent basis real area
                uv[li].uv = (0.18 + u * 0.05, 0.12 + v * 0.05)
            else:
                uv[li].uv = (u / 0.6, v / 0.6)
        fixed[o.name] = fixed.get(o.name, 0) + 1
    me.update()
print("UV_FIXED", sum(fixed.values()), "faces on", len(fixed), "meshes")


# ------------------------------------------------------------------ 2. materials
def bsdf_of(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def tint(mat_name, rgb, rough_add=0.0):
    """Multiply nodes export to glTF as material factors."""
    m = bpy.data.materials[mat_name]
    nt, b = m.node_tree, bsdf_of(m)
    for sock, val in (("Base Color", rgb), ("Roughness", rough_add)):
        inp = b.inputs[sock]
        if not inp.links or (sock == "Roughness" and not val):
            continue
        src = inp.links[0].from_socket
        if sock == "Base Color":
            n = nt.nodes.new("ShaderNodeMix")
            n.data_type, n.blend_type = "RGBA", "MULTIPLY"
            n.inputs["Factor"].default_value = 1.0
            n.inputs["B"].default_value = (*val, 1)
            nt.links.new(src, n.inputs["A"])
            nt.links.new(n.outputs["Result"], inp)
        else:
            n = nt.nodes.new("ShaderNodeMath")
            n.operation, n.use_clamp = "ADD", True
            n.inputs[1].default_value = val
            nt.links.new(src, n.inputs[0])
            nt.links.new(n.outputs[0], inp)


STEEL_TINT = (0.50, 0.50, 0.53)
for name in ("Mat_Knight_PlateSteel", "Mat_Knight_EngravedCuirassSteel", "Mat_Knight_EngravedPauldronSteel",
             "Mat_Knight_ChestPlateBloodiedSteel"):
    tint(name, (1, 1, 1) if "Blood" in name else STEEL_TINT, 0.06)


def image_node(mat_name, suffix):
    return next(n for n in bpy.data.materials[mat_name].node_tree.nodes
                if n.type == "TEX_IMAGE" and n.image and n.image.name.split(".")[0].endswith(suffix))


def texture(name):
    return fx.read_png(os.path.join(TEX, name + ".png"))


# chest: clean engraved steel + 3D splatter
chest = objs["SM_Knight_ChestPlate"]
pos, nrm, mask, _ = fx.raster([chest], mat_names={"Mat_Knight_ChestPlateBloodiedSteel"})
# material tints are linear; the PNG is sRGB, hence the 1/2.2
base = texture("knight_cuirass_basecolor")[..., :3] * np.array(STEEL_TINT, np.float32) ** (1 / 2.2)
orm = texture("knight_cuirass_orm")[..., :3]
front = (0, -1, 0)
cover = fx.blood(pos, nrm, mask, [
    ((-0.11, -0.17, 1.40), front, (0.75, 0, -0.66), 0.135, 230),
    ((0.05, -0.20, 1.27), front, (0.6, 0, -0.8), 0.10, 150),
    ((0.12, -0.14, 1.17), front, (0.3, 0, -1), 0.060, 60),
], seed=13)
b2, r2, m2 = fx.paint_blood(base, orm[..., 1], orm[..., 2], cover)
chest_col = image_node("Mat_Knight_ChestPlateBloodiedSteel", "_basecolor")
chest_orm = image_node("Mat_Knight_ChestPlateBloodiedSteel", "_orm")
chest_col.image = fx.save_png(
    os.path.join(TEX, "knight_chest_blood_basecolor.png"), b2, True)
chest_orm.image = fx.save_png(
    os.path.join(TEX, "knight_chest_blood_orm.png"), np.stack([orm[..., 0], r2, m2], -1), False)

# ivory banner: splashes
cloth = objs["SM_Knight_WaistCloth"]
# front and back banner share one UV square, so place the splashes on the front one
pos, nrm, mask, _ = fx.raster([cloth], mat_names={"Mat_Knight_IvoryTabard"}, keep=lambda c: c.y < 0)
base = texture("knight_tabard_basecolor")[..., :3]
nrm = np.broadcast_to(np.array(front, np.float32), pos.shape)
cover = fx.blood(pos, nrm, mask, [
    ((-0.05, -0.19, 0.80), front, (0.5, 0, -1), 0.070, 90),
    ((0.05, -0.20, 0.55), front, (-0.3, 0, -1), 0.060, 60),
], seed=17)
dummy = np.zeros(mask.shape, np.float32)
b2 = fx.paint_blood(base, dummy, dummy, cover)[0]
tab_col = image_node("Mat_Knight_IvoryTabard", "_basecolor")
tab_col.image = fx.save_png(
    os.path.join(TEX, "knight_tabard_blood_basecolor.png"), b2, True)

# cape and skirt: deeper red, frayed hem and tears in the alpha channel
RES = 2048
vv, uu = np.meshgrid(np.linspace(0, 1, RES, dtype=np.float32), np.linspace(0, 1, RES, dtype=np.float32),
                     indexing="ij")


def torn_alpha(tile_u, hem, seed, holes):
    ang = uu * math.tau * tile_u  # noise on a cylinder, so the texture still wraps in u
    p = np.stack([np.cos(ang) * 0.16, np.sin(ang) * 0.16, vv * 0.9], -1)
    edge = hem - 0.11 * fx.smooth(0.35, 0.75, fx.noise3(p * np.array([1, 1, 0.12], np.float32), 38, seed, 3))
    edge -= 0.035 * fx.noise3(p * np.array([1, 1, 0.05], np.float32), 190, seed + 1, 2)
    a = (vv < edge).astype(np.float32)
    if holes:
        h = fx.noise3(p * np.array([1, 1, 0.55], np.float32), 26, seed + 2, 4)
        a *= 1 - (h > 0.735) * (vv > 0.55)
    return a


def attached_only(a, wrap):
    """Keep only cloth that still hangs from the top edge (v=0); drop floating scraps."""
    reach = np.zeros(a.shape, bool)
    reach[0] = a[0] > 0
    before = -1
    while reach.sum() != before:
        before = reach.sum()
        for rows, step in ((range(1, len(a)), -1), (range(len(a) - 2, -1, -1), 1)):
            for r in rows:
                solid = a[r] > 0
                run = np.cumsum(solid & ~np.concatenate(([False], solid[:-1])))
                if wrap and solid[0] and solid[-1]:
                    run[run == run[-1]] = run[0]
                hit = solid & (reach[r] | reach[r + step])
                reach[r] = solid & np.isin(run, run[hit])
    return reach.astype(np.float32)


for mat_name, src, out, tile, hem, seed in (
        ("Mat_Knight_CapeCrimson", "knight_cape_basecolor", "knight_cape_torn_basecolor", 1, 0.985, 41),
        ("Mat_Knight_CrimsonCloth", "knight_skirt_basecolor", "knight_skirt_torn_basecolor", 1, 0.965, 51)):
    rgb = texture(src)[..., :3].copy()
    column = rgb.mean(0)
    trim = np.nonzero(column[:, 1] > column[:, 0] * 0.3)[0]  # orange stripes painted near the side edges
    if len(trim):
        cols = np.unique(np.clip(trim[:, None] + np.arange(-6, 7), 0, RES - 1))
        rgb[:, cols] = rgb[:, np.where(cols < RES // 2, cols + 90, cols - 90)]
    print("TRIM", mat_name, len(trim))
    rgb = rgb * np.array([1.12, 0.80, 0.80], np.float32)
    rgb *= (0.8 + 0.4 * fx.noise3(np.stack([uu, vv, vv * 0], -1), 11, seed + 3, 4))[..., None]
    rgba = np.dstack([np.clip(rgb, 0, 1), attached_only(torn_alpha(tile, hem, seed, mat_name.endswith("CapeCrimson")),
                                                              mat_name.endswith("CrimsonCloth"))])
    img = fx.save_png(os.path.join(TEX, out + ".png"), rgba, True)
    m = bpy.data.materials[mat_name]
    node = image_node(mat_name, "_basecolor")
    node.image = img
    nt, b = m.node_tree, bsdf_of(m)
    cut = nt.nodes.new("ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    nt.links.new(node.outputs["Alpha"], cut.inputs[0])
    nt.links.new(cut.outputs[0], b.inputs["Alpha"])
    m.surface_render_method = "DITHERED"
    b.inputs["Sheen Weight"].default_value = 0.08

# ------------------------------------------------------------------ 3. hands and wrists
sockets = [o for o in objs if o.type == "EMPTY" and o.parent == arm and o.name.startswith("Socket_")]
bpy.context.view_layer.update()
keep = {o.name: o.matrix_world.copy() for o in sockets}

for o in bpy.context.view_layer.objects:
    o.select_set(False)
arm.hide_set(False)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
for s, sx in (("L", 1.0), ("R", -1.0)):
    hand, fore = eb[f"hand_{s}"], eb[f"forearm_{s}"]
    d = (eb[f"middle_03_{s}"].tail - hand.head).normalized()
    k = eb[f"index_01_{s}"].head - eb[f"pinky_01_{s}"].head
    palm = d.cross(k).normalized()
    if palm.x * sx > 0:  # in the A-pose the palms face the body
        palm = -palm
    hand.align_roll(palm)  # +X rotation now curls towards the palm on every hand bone
    for f in FINGERS:
        for i in (1, 2, 3):
            eb[f"{f}_{i:02d}_{s}"].align_roll(palm)
    tw = eb.new(f"forearm_twist_{s}")
    tw.head, tw.tail = fore.head.lerp(fore.tail, 0.5), fore.tail.copy()
    tw.roll = fore.roll
    tw.parent = fore
    tw.use_deform = True
    hand.use_connect = False
    hand.parent = tw
    arm.data.edit_bones.active = tw
bpy.ops.object.mode_set(mode="OBJECT")
bc = arm.data.collections.get("Deform_Humanoid")
for s in "LR":
    if bc:
        bc.assign(arm.data.bones[f"forearm_twist_{s}"])
bpy.context.view_layer.update()
for o in sockets:
    o.matrix_world = keep[o.name]


# the leather palm was one egg-shaped blob, wider than the steel plate over it
for s in "LR":
    o = objs[f"SM_Knight_GauntletCuff_{s}"]
    li = [i for i, sl in enumerate(o.material_slots) if sl.material.name == "Mat_Knight_StrapLeather"][0]
    ids = sorted({v for p in o.data.polygons if p.material_index == li for v in p.vertices})
    co = np.array([o.data.vertices[i].co for i in ids])
    centre = (co.max(0) + co.min(0)) / 2
    _, _, axes = np.linalg.svd(co - centre, full_matrices=False)  # long, wide, thin
    new = centre + ((co - centre) @ axes.T * np.array([0.90, 0.78, 0.70])) @ axes
    for i, c in zip(ids, new):
        o.data.vertices[i].co = c

# hidden body: slimmer hands, and leather wherever an armour gap can show it (hands, ankles)
body = objs["SM_Knight_Underbody"]
group_name = {g.index: g.name for g in body.vertex_groups}
leather = bpy.data.materials.new("Mat_Knight_GloveLeather")
leather.use_nodes = True
bsdf = leather.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.035, 0.018, 0.010, 1)
bsdf.inputs["Roughness"].default_value = 0.72
body.data.materials.append(leather)
covered = set()
for v in body.data.vertices:
    if not v.groups:
        continue
    n = group_name[max(v.groups, key=lambda g: g.weight).group]
    if n.startswith(("hand_", "thumb_", "index_", "middle_", "ring_", "pinky_")):
        bone = arm.data.bones[n]
        a, d = bone.head_local, bone.tail_local - bone.head_local
        q = a + d * max(0.0, min(1.0, (v.co - a).dot(d) / d.length_squared))
        v.co = q + (v.co - q) * 0.72
        covered.add(v.index)
    elif v.co.z < 0.22:
        covered.add(v.index)
for p in body.data.polygons:
    if any(i in covered for i in p.vertices):
        p.material_index = len(body.data.materials) - 1
print("BODY leather_verts", len(covered))


def move_weight(obj, src, dst, amount):
    """Move amount(co) of each vertex's `src` weight to `dst`."""
    a = obj.vertex_groups.get(src)
    if a is None:
        return
    b = obj.vertex_groups.get(dst) or obj.vertex_groups.new(name=dst)
    for v in obj.data.vertices:
        w = next((g.weight for g in v.groups if g.group == a.index), 0.0)
        t = amount(v.co)
        if w > 0 and t > 0:
            b.add([v.index], w * t, "ADD")
            a.add([v.index], w * (1 - t), "REPLACE")


for s in "LR":
    bone = arm.data.bones[f"forearm_{s}"]
    h, ax = bone.head_local.copy(), bone.tail_local - bone.head_local

    def along(co, h=h, ax=ax):
        t = max(0.0, min(1.0, ((co - h).dot(ax) / ax.length_squared - 0.35) / 0.6))
        return t * t * (3 - 2 * t)

    move_weight(objs[f"SM_Knight_GauntletCuff_{s}"], f"forearm_{s}", f"forearm_twist_{s}", lambda co: 1.0)
    for n in ("SM_Knight_Underbody", "SM_Knight_ChainmailSuit"):
        move_weight(objs[n], f"forearm_{s}", f"forearm_twist_{s}", along)

# anatomical joint ranges (degrees): flex = X, twist = Y, side bend = Z
LIMITS = {"hand": ((-70, 80), (-6, 6), (-25, 30)), "forearm_twist": ((0, 0), (-85, 85), (0, 0))}
for f in FINGERS[1:]:
    LIMITS.update({f"{f}_01": ((-15, 90), (0, 0), (-14, 14)), f"{f}_02": ((0, 105), (0, 0), (0, 0)),
                   f"{f}_03": ((0, 75), (0, 0), (0, 0))})
LIMITS.update({"thumb_01": ((-25, 55), (-15, 15), (-35, 35)), "thumb_02": ((0, 65), (0, 0), (0, 0)),
               "thumb_03": ((0, 80), (0, 0), (0, 0))})
for s in "LR":
    for key, rng in LIMITS.items():
        pb = arm.pose.bones[f"{key}_{s}"]
        pb.rotation_mode = "XYZ"
        c = pb.constraints.new("LIMIT_ROTATION")
        c.name = "Anatomy"
        c.owner_space = "LOCAL"
        c.use_transform_limit = True
        for ax, (lo, hi) in zip("xyz", rng):
            lo_, hi_ = (lo, hi) if (s == "L" or ax == "x") else (-hi, -lo)
            setattr(c, f"use_limit_{ax}", True)
            setattr(c, f"min_{ax}", math.radians(lo_))
            setattr(c, f"max_{ax}", math.radians(hi_))
    for f in FINGERS[1:]:  # fingertip joint follows the middle joint, like a real tendon
        drv = arm.pose.bones[f"{f}_03_{s}"].driver_add("rotation_euler", 0).driver
        var = drv.variables.new()
        var.name = "v"
        var.targets[0].id = arm
        var.targets[0].data_path = f'pose.bones["{f}_02_{s}"].rotation_euler[0]'
        drv.expression = "v*0.67"

fx.save_blend(os.path.join(ASSET, "blend", "knight_v09.blend"))
print("BONES", len(arm.data.bones), "TRIS", fx.tri_count([o for o in knight if o.get("hero")]))

# ------------------------------------------------------------------ checks
wip = os.path.join(ASSET, "previews", "wip", "v09")
os.makedirs(wip, exist_ok=True)
for m in bpy.context.scene.timeline_markers:
    m.camera = None
fx.render(os.path.join(wip, "front.png"), fx.camera("k1", (-1.7, -2.9, 1.25), (0, 0, 0.93), 60), (900, 900))
fx.render(os.path.join(wip, "skirt.png"), fx.camera("k2", (-0.55, -1.5, 0.75), (-0.05, 0, 0.7), 70), (900, 900))
for s, sg in (("L", 1), ("R", -1)):
    for f in ("index", "middle", "ring", "pinky"):
        arm.pose.bones[f"{f}_01_{s}"].rotation_euler.x = math.radians(75)
        arm.pose.bones[f"{f}_02_{s}"].rotation_euler.x = math.radians(90)
    arm.pose.bones[f"thumb_01_{s}"].rotation_euler.x = math.radians(35)
    arm.pose.bones[f"thumb_02_{s}"].rotation_euler.x = math.radians(45)
bpy.context.view_layer.update()
fx.render(os.path.join(wip, "fist.png"), fx.camera("k3", (-1.0, -0.75, 1.2), (-0.68, -0.02, 1.04), 85), (900, 900))
