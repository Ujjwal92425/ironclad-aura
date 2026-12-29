"""Golden-hour scene: the knight seated in an L against the oak, sword and shield propped beside him.
Run: blender -b --factory-startup --python sit_under_tree.py
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.dirname(HERE)
MODELS = os.path.dirname(SCENES)
sys.path.insert(0, os.path.join(MODELS, "common"))
import assetfix as fx  # noqa: E402

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.fps = 30
rng = random.Random(2)
TEX = os.path.join(SCENES, "textures")
os.makedirs(TEX, exist_ok=True)
with open(os.path.join(MODELS, "knight", "final", "sit_setup.json")) as fh:
    SETUP = json.load(fh)
TRUNK_Y = SETUP["trunk_y"]
END = 135


def link(o, coll=None):
    (coll or sc.collection).objects.link(o)
    return o


def append(blend, want, actions=()):
    with bpy.data.libraries.load(os.path.join(MODELS, blend), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if want(n)]
        dst.actions = [n for n in src.actions if n in actions]
    for o in dst.objects:
        link(o)
    return list(dst.objects)


# ------------------------------------------------------------ knight
acts = ["Sit_L_Tree", "Sit_L_Tree__SM_Knight_Cape", "Sit_L_Tree__SM_Knight_WaistCloth"]
knight = append("knight/blend/knight_v09.blend",
                lambda n: n.startswith(("SM_Knight", "Armature_Knight")), acts)
arm = next(o for o in knight if o.type == "ARMATURE")
ad = arm.animation_data or arm.animation_data_create()
ad.action = bpy.data.actions["Sit_L_Tree"]
for o in knight:
    if o.type == "MESH" and o.data.shape_keys:
        keys = o.data.shape_keys
        kad = keys.animation_data or keys.animation_data_create()
        kad.action = bpy.data.actions[f"Sit_L_Tree__{o.name}"]
for o in knight:
    if o.type == "MESH" and o.name in ("SM_Knight_Underbody",):
        o.hide_render = False

# ------------------------------------------------------------ tree, with looping wind
tree = append("tree/blend/tree_v01.blend", lambda n: n.startswith("SM_Tree"))
for o in tree:
    o.location = (0, TRUNK_Y, 0)
    tr = o.data.shape_keys.animation_data.nla_tracks[0]
    tr.mute = False
    tr.strips[0].repeat = 3


# ------------------------------------------------------------ sword and shield propped on the trunk
def prop(blend, prefix, loc, rot):
    parts = append(blend, lambda n: n.startswith(prefix))
    root = link(bpy.data.objects.new(prefix + "_root", None))
    for p in parts:
        p.parent = root
    root.location = loc
    root.rotation_euler = [math.radians(a) for a in rot]


prop("sword/blend/sword_v07.blend", "SM_KnightLongsword", (-0.43, TRUNK_Y - 0.07, 0.885), (-7, 172, 8))
prop("shield/blend/shield_v06.blend", "SM_KnightShield", (0.56, TRUNK_Y - 0.17, 0.445), (-13, 4, 24))


# ------------------------------------------------------------ terrain with droplet erosion
def fbm2(x, y, scale, seed, octaves=5):
    p = np.stack([x * scale, y * scale, np.zeros_like(x)], -1).astype(np.float32)
    return fx.noise3(p, 1.0, seed, octaves)


N, SIZE = 257, 320.0
gx, gy = np.meshgrid(np.linspace(-SIZE / 2, SIZE / 2, N), np.linspace(-SIZE / 2 + 110, SIZE / 2 + 110, N))
dist = np.hypot(gx, gy)
hills = (fbm2(gx, gy, 0.022, 3) - 0.5) * 34
drop = -14 * fx.smooth(6, 60, dist)                  # the meadow falls away into a valley
ridge = 30 * fx.smooth(90, 210, dist) * fbm2(gx, gy, 0.015, 9)
H = (drop + hills * fx.smooth(9, 70, dist) + ridge).astype(np.float64)
H0 = H.copy()


def erode(h, drops=6000, rounds=6, steps=48, seed=1):
    """Vectorised droplet (hydraulic) erosion: water runs downhill, cuts fast slopes, fills slow ground."""
    r = np.random.default_rng(seed)
    n = h.shape[0]
    for _ in range(rounds):
        p = r.uniform(1, n - 2, (drops, 2))
        d = np.zeros((drops, 2))
        speed, water, sed = np.ones(drops), np.ones(drops), np.zeros(drops)
        for _ in range(steps):
            i = p.astype(int)
            f = p - i
            x, y = i[:, 0], i[:, 1]
            h00, h10, h01, h11 = h[y, x], h[y, x + 1], h[y + 1, x], h[y + 1, x + 1]
            g = np.stack([(h10 - h00) * (1 - f[:, 1]) + (h11 - h01) * f[:, 1],
                          (h01 - h00) * (1 - f[:, 0]) + (h11 - h10) * f[:, 0]], 1)
            d = d * 0.35 - g * 0.65
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            q = np.clip(p + d, 1, n - 2.001)
            j = q.astype(int)
            dh = h[j[:, 1], j[:, 0]] - h00
            cap = np.maximum(-dh, 0.01) * speed * water * 2.5
            dep = np.where((sed > cap) | (dh > 0), (sed - cap) * 0.25, -np.minimum((cap - sed) * 0.25, np.maximum(-dh, 0)))
            dep = np.clip(dep, -0.35, 0.35)
            for ox, oy, w in ((0, 0, (1 - f[:, 0]) * (1 - f[:, 1])), (1, 0, f[:, 0] * (1 - f[:, 1])),
                              (0, 1, (1 - f[:, 0]) * f[:, 1]), (1, 1, f[:, 0] * f[:, 1])):
                np.add.at(h, (y + oy, x + ox), dep * w * 0.25)
            sed = np.maximum(sed - dep, 0)
            speed = np.sqrt(np.maximum(speed ** 2 - dh * 4, 0.05))
            water *= 0.97
            p = q
    return h


H = erode(H)
H = np.where(dist < 8, H0, H)
print("EROSION mean_abs_change_m", round(float(np.abs(H - H0).mean()), 3))


def ground_z(x, y):
    u = (x + SIZE / 2) / SIZE * (N - 1)
    v = (y + SIZE / 2 - 110) / SIZE * (N - 1)
    i, j = int(min(max(u, 0), N - 2)), int(min(max(v, 0), N - 2))
    a, b = u - i, v - j
    return float(H[j, i] * (1 - a) * (1 - b) + H[j, i + 1] * a * (1 - b)
                 + H[j + 1, i] * (1 - a) * b + H[j + 1, i + 1] * a * b)


def mesh_from(name, verts, faces, mat, smooth=True, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), coll)


HAZE = (0.62, 0.27, 0.17)


def simple_mat(name, colour_a, colour_b, scale=1.0, rough=0.9, haze=False, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (*colour_a, 1)
    ramp.color_ramp.elements[1].position = 0.64
    ramp.color_ramp.elements[1].color = (*colour_b, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    if haze:  # aerial perspective: far ground fades into the sunset haze
        cam = nt.nodes.new("ShaderNodeCameraData")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 18
        mr.inputs["From Max"].default_value = 230
        mr.inputs["To Max"].default_value = 0.93
        nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*HAZE, 1)
        mix = nt.nodes.new("ShaderNodeMixShader")
        out = nt.nodes["Material Output"]
        nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
        nt.links.new(b.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


ground_mat = simple_mat("Mat_Ground", (0.035, 0.038, 0.008), (0.19, 0.115, 0.022), 0.6, haze=True)
V = [(float(gx[j, i]), float(gy[j, i]), float(H[j, i]) - 0.012) for j in range(N) for i in range(N)]
Fc = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)]
mesh_from("Terrain", V, Fc, ground_mat)

# ------------------------------------------------------------ grass and wildflowers (instanced, windblown)
lib = bpy.data.collections.new("Foliage_Source")
sc.collection.children.link(lib)


def add_wind(o, amp):
    co = np.array([v.co for v in o.data.vertices], np.float32)
    w = (np.clip(co[:, 2] / max(co[:, 2].max(), 1e-3), 0, 1) ** 2)[:, None]
    o.shape_key_add(name="Basis", from_mix=False)
    k = o.shape_key_add(name="Wind", from_mix=False)
    k.slider_min = -1
    k.data.foreach_set("co", (co + w * np.array([amp, amp * 0.4, -amp * 0.15], np.float32)).ravel())
    for f in range(1, END + 1, 5):
        k.value = math.sin(math.tau * f / 60)
        k.keyframe_insert("value", frame=f)


def blade(V, F, base, lean, height, width, segs=4):
    start = len(V)
    side = Vector((-lean.y, lean.x, 0)).normalized()
    for i in range(segs + 1):
        t = i / segs
        c = base + Vector((lean.x * t * t, lean.y * t * t, height * (t - 0.18 * t * t)))
        w = width * (1 - t) + 0.0006
        V.extend([c - side * w, c + side * w])
    for i in range(segs):
        a = start + i * 2
        F.append((a, a + 1, a + 3, a + 2))


grass_mats = [simple_mat(f"Mat_Grass{i}", a, b, 3.0, 0.7, emit=0.05) for i, (a, b) in enumerate(
    (((0.07, 0.095, 0.012), (0.30, 0.24, 0.035)), ((0.19, 0.12, 0.018), (0.55, 0.33, 0.06)),
     ((0.045, 0.07, 0.012), (0.16, 0.17, 0.03))))]
clumps = []
for k in range(6):
    V, F = [], []
    for _ in range(38):
        base = Vector((rng.gauss(0, 0.05), rng.gauss(0, 0.05), 0))
        lean = Vector((rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), 0))
        blade(V, F, base, lean, rng.uniform(0.10, 0.30), rng.uniform(0.003, 0.0065))
    o = mesh_from(f"Clump{k}", V, F, grass_mats[k % 3], coll=lib)
    add_wind(o, 0.04)
    clumps.append(o)

# chamomile: cream and muted blush petals round a gold centre
petal_cols = ((0.80, 0.74, 0.58), (0.86, 0.82, 0.70), (0.60, 0.34, 0.31), (0.72, 0.50, 0.44), (0.78, 0.68, 0.55))
gold = simple_mat("Mat_FlowerCentre", (0.45, 0.22, 0.02), (0.70, 0.40, 0.04), 60.0, 0.8)
flowers = []
for k, colr in enumerate(petal_cols):
    pm = simple_mat(f"Mat_Petal{k}", tuple(c * 0.75 for c in colr), colr, 40.0, 0.75, emit=0.015)
    V, F = [], []
    h = rng.uniform(0.17, 0.30)
    blade(V, F, Vector((0, 0, 0)), Vector((0.03, 0.01, 0)), h * 1.22, 0.0022)
    stem_faces = len(F)
    head = Vector((0.03, 0.01, h * 1.0))
    for p in range(11):
        a = math.tau * p / 11
        out = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-out.y, out.x, 0))
        s = len(V)
        V.extend([head + out * 0.005, head + out * 0.017 + side * 0.0045 + Vector((0, 0, 0.003)),
                  head + out * 0.027 + Vector((0, 0, 0.001)), head + out * 0.017 - side * 0.0045 + Vector((0, 0, 0.003))])
        F.append((s, s + 1, s + 2, s + 3))
    petal_faces = len(F)
    s = len(V)
    V.append(head + Vector((0, 0, 0.008)))
    V.extend(head + Vector((0.0075 * math.cos(math.tau * i / 7), 0.0075 * math.sin(math.tau * i / 7), 0.003))
             for i in range(7))
    F.extend((s, s + 1 + i, s + 1 + (i + 1) % 7) for i in range(7))
    o = mesh_from(f"Flower{k}", V, F, pm, coll=lib)
    o.data.materials.append(grass_mats[0])
    o.data.materials.append(gold)
    for i, p in enumerate(o.data.polygons):
        p.material_index = 1 if i < stem_faces else (0 if i < petal_faces else 2)
    add_wind(o, 0.05)
    flowers.append(o)
for o in lib.objects:
    o.location.z = -60  # sources stay out of sight below the terrain

field = bpy.data.collections.new("Meadow")
sc.collection.children.link(field)


def instancer(src, spots):
    """One point cloud per plant type; Geometry Nodes puts an instance of `src` on every point."""
    me = bpy.data.meshes.new(f"Points_{src.name}")
    me.from_pydata([p for p, _, _ in spots], [], [])
    for m in src.data.materials:  # instances bring their own; this keeps the holder from looking unassigned
        me.materials.append(m)
    me.attributes.new("turn", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for _, r, _ in spots for c in (0.0, 0.0, r)])
    me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", [z for _, _, z in spots])
    obj = link(bpy.data.objects.new(f"Meadow_{src.name}", me), field)
    nt = bpy.data.node_groups.new(f"Scatter_{src.name}", "GeometryNodeTree")
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gin, gout = nt.nodes.new("NodeGroupInput"), nt.nodes.new("NodeGroupOutput")
    info = nt.nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = src
    put = nt.nodes.new("GeometryNodeInstanceOnPoints")
    nt.links.new(gin.outputs[0], put.inputs["Points"])
    nt.links.new(info.outputs["Geometry"], put.inputs["Instance"])
    for attr, kind, socket in (("turn", "FLOAT_VECTOR", "Rotation"), ("size", "FLOAT", "Scale")):
        read = nt.nodes.new("GeometryNodeInputNamedAttribute")
        read.data_type = kind
        read.inputs["Name"].default_value = attr
        nt.links.new(read.outputs["Attribute"], put.inputs[socket])
    nt.links.new(put.outputs["Instances"], gout.inputs[0])
    obj.modifiers.new("Scatter", "NODES").node_group = nt


def scatter(sources, count, radius, scale, clearance):
    spots = {src: [] for src in sources}
    placed = 0
    while placed < count:
        r = radius * rng.random() ** 0.62
        a = rng.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if clearance(x, y):
            continue
        src = rng.choice(sources)
        turn = rng.uniform(0, math.tau)
        size = rng.uniform(*scale)
        if abs(x) < 0.8 and -1.9 < y < 0.9:
            size *= 0.45  # flattened where he sits
        spots[src].append(((x, y, ground_z(x, y) - 0.01), turn, size))
        placed += 1
    for src, pts in spots.items():
        instancer(src, pts)


def seat(x, y):
    on_body = abs(x) < 0.40 and -1.15 < y < 0.30
    on_trunk = math.hypot(x, y - TRUNK_Y) < 0.42
    return on_body or on_trunk


scatter(clumps, 14000, 17.0, (0.55, 1.15), seat)
scatter(flowers, 5200, 13.0, (0.7, 1.25), lambda x, y: seat(x, y) or (abs(x) < 0.55 and -1.4 < y < 0.4))


# ------------------------------------------------------------ particles: falling leaves and dust motes
def emitter(name, size, loc):
    sx, sy = size
    V = [(-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0)]
    o = mesh_from(name, V, [(0, 1, 2, 3)], ground_mat, smooth=False)
    o.location = loc
    return o


def particles(emit, instance, count, life, size, gravity, brownian, velocity_z, seed):
    emit.modifiers.new("fx", "PARTICLE_SYSTEM")
    ps = emit.particle_systems[-1]
    ps.seed = seed
    s = ps.settings
    s.count, s.lifetime, s.frame_start, s.frame_end = count, life, -110, END
    s.emit_from, s.physics_type = "FACE", "NEWTON"
    s.normal_factor = 0
    s.object_align_factor = (0, 0, velocity_z)
    s.effector_weights.gravity = gravity
    s.brownian_factor = brownian
    s.drag_factor = 0.15
    s.render_type = "OBJECT"
    s.instance_object = instance
    s.particle_size, s.size_random = size, 0.5
    s.use_rotations = True
    s.rotation_factor_random = 1.0
    s.use_dynamic_rotation = True
    s.angular_velocity_mode = "RAND"
    s.angular_velocity_factor = 1.2
    emit.show_instancer_for_render = False


leaf_mat = bpy.data.materials["Mat_Tree_Leaf"]
card = mesh_from("LeafFall", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], leaf_mat,
                 smooth=False, coll=lib)
uvl = card.data.uv_layers.new(name="UVMap")
for li, uvc in zip(card.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
    uvl.data[li].uv = uvc
card.location.z = -60
mote_mat = simple_mat("Mat_Mote", (1.0, 0.55, 0.18), (1.0, 0.72, 0.35), 5.0, emit=5.0)
mm = bpy.data.meshes.new("Mote")
mm.from_pydata([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [],
               [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
mm.materials.append(mote_mat)
mote = link(bpy.data.objects.new("Mote", mm), lib)
mote.location.z = -60
particles(emitter("LeafEmitter", (2.6, 2.0), (0.2, 0.1, 3.0)), card, 130, 180, 0.045, 0.035, 0.6, -0.25, 3)
particles(emitter("DustEmitter", (4.0, 3.0), (0, -0.2, 0.25)), mote, 280, 200, 0.0022, 0.0, 0.25, 0.07, 9)

# ------------------------------------------------------------ HDRI golden-hour sky
SUN = Vector((0.60, -0.80, math.tan(math.radians(14)))).normalized()
W, Ht = 2048, 1024
uu, vv = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(Ht) + 0.5) / Ht)
phi, th = -(uu - 0.5) * math.tau, (vv - 0.5) * math.pi
D = np.stack([np.cos(th) * np.cos(phi), np.cos(th) * np.sin(phi), np.sin(th)], -1).astype(np.float32)
up = D[..., 2]
glow = np.clip(D @ np.array(SUN, np.float32), 0, 1)


def lerp(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


horizon = lerp(np.array([0.75, 0.30, 0.19]), np.array([1.6, 0.62, 0.16]), glow ** 2)
sky = lerp(horizon, np.array([0.30, 0.17, 0.27]), fx.smooth(0.02, 0.26, up))
sky = lerp(sky, np.array([0.055, 0.085, 0.19]), fx.smooth(0.22, 0.85, up))
plane = np.stack([D[..., 0] / (np.abs(up) + 0.14), D[..., 1] / (np.abs(up) + 0.14), up * 0], -1)
puff = fx.noise3(plane * np.array([1.0, 1.0, 1], np.float32), 0.9, 5, 6)
clouds = fx.smooth(0.46, 0.70, puff) * fx.smooth(0.01, 0.12, up)
under = fx.smooth(0.50, 0.66, fx.noise3(plane, 0.9, 5, 3))
lit = lerp(np.array([0.20, 0.11, 0.19]), np.array([1.7, 0.55, 0.20]), np.clip(glow ** 1.5 + 0.55 * (1 - under), 0, 1))
sky = lerp(sky, lit, clouds * 0.92)
sky = sky + np.array([5.0, 2.2, 0.7]) * (glow ** 900)[..., None] + np.array([0.7, 0.28, 0.08]) * (glow ** 24)[..., None]
sky = lerp(sky, np.array([0.09, 0.055, 0.04]), fx.smooth(0.0, -0.08, up) if False else fx.smooth(0.0, 0.08, -up))
img = bpy.data.images.new("golden_sky", W, Ht, alpha=True, float_buffer=True)
rgba = np.ones((Ht, W, 4), np.float32)
rgba[..., :3] = sky
img.pixels.foreach_set(rgba.ravel())
sky_path = os.path.join(TEX, "golden_sky.exr")
fmt = sc.render.image_settings
fmt.file_format, fmt.color_depth, fmt.exr_codec = "OPEN_EXR", "16", "DWAA"  # half float, a few MB
img.save_render(sky_path, scene=sc)
fmt.file_format, fmt.color_depth = "PNG", "8"
bpy.data.images.remove(img)
img = bpy.data.images.load(sky_path)
back_px = np.empty(W * Ht * 4, np.float32)
img.pixels.foreach_get(back_px)
err = np.abs(back_px.reshape(Ht, W, 4)[..., :3] - sky)
print("SKY bytes", os.path.getsize(sky_path), "mean_error", round(float(err.mean()), 4), "max_value", round(float(back_px.max()), 2))
world = bpy.data.worlds.new("GoldenHour")
sc.world = world
world.use_nodes = True
nt = world.node_tree
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = img
bg = nt.nodes["Background"]
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.95

sun = bpy.data.lights.new("Sun", "SUN")
sun.color, sun.energy, sun.angle = (1.0, 0.58, 0.28), 6.5, math.radians(2.5)  # soft-edged shadows
so = link(bpy.data.objects.new("Sun", sun))
so.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
fill = bpy.data.lights.new("Fill", "AREA")
fill.color, fill.energy, fill.size = (1.0, 0.78, 0.60), 55.0, 2.2
fo = link(bpy.data.objects.new("Fill", fill))
fo.location = (-2.6, -2.2, 2.0)
fo.rotation_euler = (Vector((0, 0, 0.6)) - fo.location).to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------ volumetric haze (light shafts)
vol_mat = bpy.data.materials.new("Mat_Haze")
vol_mat.use_nodes = True
nt = vol_mat.node_tree
nt.nodes.remove(nt.nodes["Principled BSDF"])
vs = nt.nodes.new("ShaderNodeVolumeScatter")
vs.inputs["Color"].default_value = (1.0, 0.68, 0.42, 1)
vs.inputs["Density"].default_value = 0.014
vs.inputs["Anisotropy"].default_value = 0.55
nt.links.new(vs.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
c = [(x, y, z) for x in (-13, 13) for y in (-9, 17) for z in (-2.5, 6.5)]
mesh_from("Haze", c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
          vol_mat, smooth=False)

# ------------------------------------------------------------ cameras, bloom, render settings
hero_cam = fx.camera("Cam_Hero", (-1.95, -3.05, 0.98), (0.06, 0.02, 0.66), 46)
wide_cam = fx.camera("Cam_Wide", (-5.4, -8.4, 1.6), (0.25, 0.4, 2.45), 31)
hero_cam.data.dof.use_dof = True
hero_cam.data.dof.focus_distance = (hero_cam.location - Vector((0, 0, 0.8))).length
hero_cam.data.dof.aperture_fstop = 2.8
sc.camera = hero_cam

tree_c = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
sc.compositing_node_group = tree_c
tree_c.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = tree_c.nodes.new("CompositorNodeRLayers")
glare = tree_c.nodes.new("CompositorNodeGlare")
for key, val in (("Type", "Bloom"), ("Threshold", 1.6), ("Strength", 0.55), ("Size", 0.55)):
    try:
        glare.inputs[key].default_value = val
    except Exception as e:
        print("GLARE skipped", key, e)
out = tree_c.nodes.new("NodeGroupOutput")
tree_c.links.new(rl.outputs["Image"], glare.inputs["Image"])
tree_c.links.new(glare.outputs["Image"], out.inputs["Image"])

sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError as e:
    print("LOOK skipped", e)
sc.view_settings.exposure = 0.35
sc.frame_start, sc.frame_end = 1, END
sc.eevee.use_raytracing = True  # screen-space GI/AO for the realtime viewport
sc.eevee.use_volumetric_shadows = True
fx.gpu(96)
sc.cycles.volume_bounces = 1

fx.save_blend(os.path.join(SCENES, "sit_under_tree.blend"))
wip = os.path.join(SCENES, "renders")
os.makedirs(wip, exist_ok=True)
for f in range(1, END + 1):  # step so particle physics is simulated
    sc.frame_set(f)
fx.render(os.path.join(wip, "sit_hero.png"), hero_cam, (1600, 900), 110)
fx.render(os.path.join(wip, "sit_wide.png"), wide_cam, (1600, 900), 80)
