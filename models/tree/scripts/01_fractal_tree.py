"""Fractal oak the knight leans on: recursive branching, height-map bark displacement,
alpha-masked leaf cards and looping wind morph targets.
Run: blender -b --factory-startup --python 01_fractal_tree.py
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ASSET), "common"))
import assetfix as fx  # noqa: E402

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
rng = random.Random(4)
TEX = os.path.join(ASSET, "textures")
for d in (TEX, os.path.join(ASSET, "blend"), os.path.join(ASSET, "final")):
    os.makedirs(d, exist_ok=True)

# ------------------------------------------------------------ bark maps (tile in both directions)
RES = 2048
v, u = np.meshgrid(np.linspace(0, 1, RES, endpoint=False, dtype=np.float32),
                   np.linspace(0, 1, RES, endpoint=False, dtype=np.float32), indexing="ij")


def ring_noise(scale_u, scale_v, seed, octaves=4):
    a, b = u * math.tau, v * math.tau  # torus mapping keeps it seamless
    p = np.stack([np.cos(a) * scale_u / math.tau + np.cos(b) * scale_v / math.tau,
                  np.sin(a) * scale_u / math.tau, np.sin(b) * scale_v / math.tau], -1)
    return fx.noise3(p, 1.0, seed, octaves)


warp = ring_noise(5, 5, 1) - 0.5
ridge = 1 - np.abs(ring_noise(20, 8, 2) * 2 - 1 + warp * 0.7)
crack = fx.smooth(0.72, 0.97, ridge)
plate = ring_noise(9, 9, 3)
fine = ring_noise(90, 60, 4, 3)
height = np.clip(0.55 - 0.5 * crack + 0.35 * (plate - 0.5) + 0.22 * (fine - 0.5), 0, 1)
dark, light = np.array([0.075, 0.052, 0.038]), np.array([0.33, 0.255, 0.18])
col = dark + (light - dark) * fx.smooth(0.2, 0.75, height)[..., None]
moss = fx.smooth(0.58, 0.75, ring_noise(7, 7, 5)) * (1 - crack)
col = col * (1 - 0.6 * moss[..., None]) + np.array([0.16, 0.19, 0.055]) * (0.6 * moss[..., None])
gx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
gy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
nrm = np.stack([-gx * 9, -gy * 9, np.ones_like(height)], -1)
nrm = nrm / np.linalg.norm(nrm, axis=2, keepdims=True) * 0.5 + 0.5
rough = np.clip(0.93 - 0.18 * height, 0, 1)
ao = np.clip(1 - 0.6 * crack, 0, 1)
bark_mat = fx.pbr_material("Mat_Tree_Bark", *fx.save_set(TEX, "bark", col.astype(np.float32), rough,
                                                        np.zeros_like(rough), nrm, ao))

# ------------------------------------------------------------ leaf cluster with alpha
bark_res, RES = RES, 1024
v, u = np.meshgrid(np.linspace(0, 1, RES, endpoint=False, dtype=np.float32),
                   np.linspace(0, 1, RES, endpoint=False, dtype=np.float32), indexing="ij")
rgba = np.zeros((RES, RES, 4), np.float32)
rgba[..., :3] = (0.30, 0.27, 0.06)
lr = np.random.default_rng(8)
tones = np.array([[0.20, 0.25, 0.05], [0.34, 0.31, 0.06], [0.52, 0.36, 0.07], [0.55, 0.24, 0.05],
                  [0.27, 0.30, 0.07]])
for i in range(46):
    r = math.sqrt(lr.random()) * 0.36
    a = lr.random() * math.tau
    cx, cy = 0.5 + r * math.cos(a), 0.5 + r * math.sin(a)
    ang = a + lr.normal(0, 0.6)
    ln, wd = lr.uniform(0.09, 0.15), lr.uniform(0.028, 0.045)
    du, dv = u - cx, v - cy
    s = du * math.cos(ang) + dv * math.sin(ang)
    t = -du * math.sin(ang) + dv * math.cos(ang)
    q = np.clip(s / ln + 0.5, 0, 1)
    lobes = 1 + 0.16 * np.sin(q * 19 + i)  # oak-like wavy margin
    inside = (np.abs(s) < ln / 2) & (np.abs(t) < wd * np.sin(q * math.pi) ** 0.7 * lobes)
    tone = tones[i % len(tones)] * lr.uniform(0.85, 1.15)
    vein = 1 + 0.35 * np.exp(-(t / 0.0022) ** 2)
    shade = (0.82 + 0.36 * q) * vein
    rgba[inside, :3] = np.clip(tone * shade[inside][:, None], 0, 1)
    rgba[inside, 3] = 1
leaf_img = fx.save_png(os.path.join(TEX, "leaf_cluster.png"), rgba, True)
leaf_mat = bpy.data.materials.new("Mat_Tree_Leaf")
leaf_mat.use_nodes = True
nt = leaf_mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage")
tx.image = leaf_img
nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
cut = nt.nodes.new("ShaderNodeMath")
cut.operation = "GREATER_THAN"
cut.inputs[1].default_value = 0.5
nt.links.new(tx.outputs["Alpha"], cut.inputs[0])
nt.links.new(cut.outputs[0], bsdf.inputs["Alpha"])
bsdf.inputs["Roughness"].default_value = 0.65
nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 0.06  # stands in for light through the leaf
leaf_mat.surface_render_method = "DITHERED"
leaf_mat.use_backface_culling = False

# ------------------------------------------------------------ recursive skeleton
verts, faces, uvs = [], [], []
leaf_spots = []


def tube(points, radii, sides, v0, displace):
    """Ring mesh along a polyline; optional height-map displacement of the bark."""
    start = len(verts)
    reps = max(1, round(math.tau * radii[0] / 0.55))
    vlen = v0
    frame = None
    for i, (p, r) in enumerate(zip(points, radii)):
        d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        if frame is None:
            side = d.orthogonal().normalized()
        else:
            side = (frame - d * frame.dot(d)).normalized()
        frame = side
        other = d.cross(side)
        if i:
            vlen += (p - points[i - 1]).length
        for k in range(sides + 1):
            a = math.tau * k / sides
            n = side * math.cos(a) + other * math.sin(a)
            uu, vv = k / sides * reps, vlen / 0.8
            rr = r
            if displace:
                h = height[int(vv % 1 * bark_res) % bark_res, int(uu % 1 * bark_res) % bark_res]
                rr += (float(h) - 0.5) * displace * min(1.0, r / 0.2)
            verts.append(p + n * rr)
            uvs.append((uu, vv))
    for i in range(len(points) - 1):
        for k in range(sides):
            a = start + i * (sides + 1) + k
            faces.append((a, a + 1, a + sides + 2, a + sides + 1))
    return vlen


def grow(start, direction, length, radius, depth, v0):
    nseg = 5 if depth else 4
    pts, radii = [start], [radius]
    d = direction.normalized()
    for i in range(1, nseg + 1):
        jitter = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.20
        d = (d + jitter + Vector((0, 0, 0.10))).normalized()  # reach for light
        pts.append(pts[-1] + d * (length / nseg))
        radii.append(radius * (1 - 0.38 * i / nseg))
    sides = max(5, min(20, int(radius * 90)))
    vlen = tube(pts, radii, sides, v0, 0.018 if radius > 0.06 else 0)
    if depth >= 4:
        for p in pts[2:]:
            leaf_spots.extend([p] * 3)
        return
    turn = rng.uniform(0, math.tau)
    for c in range(3):
        a = turn + c * 2.39996  # golden angle
        spread = math.radians(rng.uniform(32, 55))
        side = d.orthogonal().normalized()
        side.rotate(Matrix.Rotation(a, 3, d))
        child = d * math.cos(spread) + side * math.sin(spread)
        at = pts[-1] if c < 2 else pts[-2 - rng.randrange(2)]
        grow(at, child, length * rng.uniform(0.68, 0.82), radii[-1] * (0.74 if c < 2 else 0.6), depth + 1, vlen)
    if depth >= 2:
        leaf_spots.extend([pts[-1]] * 4)


# trunk: straight enough to lean on up to shoulder height, radius 0.29 where the knight sits
trunk_pts = [Vector((0, 0, z)) for z in np.linspace(-0.1, 1.3, 36)]
trunk_pts += [Vector((0.02, 0.03, 1.65)), Vector((0.05, 0.08, 2.05)), Vector((0.06, 0.12, 2.45)), Vector((0.06, 0.13, 2.72))]
trunk_r = [0.29 + 0.20 * max(0, 1 - (p.z + 0.1) / 0.22) ** 2 for p in trunk_pts[:36]] + [0.285, 0.27, 0.235, 0.03]
vend = tube(trunk_pts, trunk_r, 64, 0.0, 0.035)
top = trunk_pts[-3].lerp(trunk_pts[-2], 0.5)  # branches start inside the trunk
for i, (dx, dy, dz) in enumerate(((0.9, 0.2, 0.75), (-0.85, 0.35, 0.8), (0.1, 0.9, 0.9),
                                  (-0.2, -0.7, 1.0), (0.25, 0.15, 1.4))):
    grow(top - Vector((0, 0, 0.12 * (i % 2))), Vector((dx, dy, dz)), 1.5, 0.15, 1, vend)
for ang in (10, 75, 130, 190, 345):  # roots, leaving the front (-Y) free for the seat
    a = math.radians(ang)
    dirv = Vector((math.cos(a), math.sin(a), 0))
    pts = [dirv * r + Vector((0, 0, z)) for r, z in
           ((0.18, 0.30), (0.36, 0.11), (0.55, 0.04), (0.78, 0.005), (1.02, -0.05))]
    tube(pts, [0.13, 0.095, 0.065, 0.04, 0.012], 12, 0.0, 0.015)


def mesh_object(name, vs, fs, uv, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            layer.data[li].uv = uv[me.loops[li].vertex_index]
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o["hero"] = True
    return o


trunk = mesh_object("SM_Tree_Wood", verts, faces, uvs, bark_mat)

lv, lf, luv, phase = [], [], [], []
rng.shuffle(leaf_spots)
for spot in leaf_spots[:2600]:
    c = spot + Vector((rng.gauss(0, 0.14), rng.gauss(0, 0.14), rng.gauss(0, 0.12)))
    if c.z < 2.0:
        continue
    rot = Matrix.Rotation(rng.uniform(0, math.tau), 3, "Z") @ Matrix.Rotation(rng.uniform(-1.0, 1.0), 3, "X")
    size = rng.uniform(0.13, 0.21)
    base = len(lv)
    ph = rng.uniform(0, math.tau)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        lv.append(c + rot @ Vector((x * size, y * size, 0)))
        luv.append(((x + 1) / 2, (y + 1) / 2))
        phase.append(ph)
    lf.append((base, base + 1, base + 2, base + 3))
leaves = mesh_object("SM_Tree_Leaves", lv, lf, luv, leaf_mat, smooth=False)

# ------------------------------------------------------------ wind: two quadrature morphs, looped
sc = bpy.context.scene
sc.render.fps = 30
for o, flutter in ((trunk, 0.0), (leaves, 0.035)):
    co = np.array([vv.co for vv in o.data.vertices], np.float32)
    bend = (np.clip((co[:, 2] - 1.6) / 3.4, 0, 1) ** 1.8)[:, None]
    ph = np.array(phase if flutter else co[:, 0] * 0.9, np.float32)
    o.shape_key_add(name="Basis", from_mix=False)
    for name, fn in (("Wind_A", np.sin), ("Wind_B", np.cos)):
        d = np.zeros_like(co)
        d[:, 0] = 0.11 * bend[:, 0] * (1.0 if name == "Wind_A" else 0.35)
        d[:, 0] += flutter * fn(ph)
        d[:, 1] = 0.05 * bend[:, 0] * fn(ph * 0.5 + 1.0)
        d[:, 2] = flutter * 0.6 * fn(ph * 1.7)
        k = o.shape_key_add(name=name, from_mix=False)
        k.slider_min, k.slider_max = -1, 1
        k.data.foreach_set("co", (co + d).ravel())
    keys = o.data.shape_keys
    keys.animation_data_create()
    act = bpy.data.actions.new(f"Wind__{o.name}")
    act.use_fake_user = True
    keys.animation_data.action = act
    for f in range(1, 62, 2):
        p = math.tau * (f - 1) / 60
        for name, val in (("Wind_A", math.sin(p)), ("Wind_B", math.cos(p))):
            keys.key_blocks[name].value = val
            keys.key_blocks[name].keyframe_insert("value", frame=f)
    keys.animation_data.action = None
    tr = keys.animation_data.nla_tracks.new()
    tr.name = "Wind"
    tr.strips.new("Wind", 1, act)
    tr.mute = True
    for kb in keys.key_blocks[1:]:
        kb.value = 0
sc.frame_start, sc.frame_end = 1, 61

hero = [trunk, leaves]
print("TRIS", fx.tri_count(hero), "leaf_cards", len(lf))
sc.camera = fx.camera("Cam_Tree", (-7.0, -10.0, 2.2), (0, 0, 2.6), 45)
fx.save_blend(os.path.join(ASSET, "blend", "tree_v01.blend"))
fx.export_glb(os.path.join(ASSET, "final", "oak_tree.glb"), hero, export_animations=True,
              export_animation_mode="NLA_TRACKS", export_morph=True, export_morph_tangent=False)
