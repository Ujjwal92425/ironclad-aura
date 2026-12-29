"""Turn the third-party old tree into the web game's simulation/assets/tree.glb.

Source (never modified): low_poly_big_old_tree_3d_model_free.glb in the project root,
"Low poly big old tree 3d model free" by iGauravRajput, CC BY 4.0.
Changes: 1501 leaf cards merged into one mesh with dome-shaped normals, scaled to metres, trunk
centred on the origin, one side of the trunk and its roots flattened into a seat for the knight,
textures shrunk, roughness map dropped, Draco + WebP.

Run headless:  blender -b --factory-startup --python 02_web_game_tree.py
"""
import math
import os

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.path.join(ROOT, "low_poly_big_old_tree_3d_model_free.glb")
OUT = os.path.join(ROOT, "simulation", "assets", "tree.glb")

SCALE = 11.5                       # about 6 m tall, 11 m across, beside a 1.8 m man
BURY = 0.012                       # source units of root underside left below ground
# direction the seated knight faces (three.js x, z); must match SIT_FACING in simulation/js/world.js
FACE = np.array([0.96, -0.28])     # in Blender coordinates (x, y) = (three x, -three z)
FACE /= np.linalg.norm(FACE)


def coords(obj):
    co = np.empty(len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def put(obj, co):
    obj.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
    obj.data.update()


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(scene.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)

trunk = [o for o in scene.objects if o.data.materials[0].name.startswith("Material.002")][0]
cards = [o for o in scene.objects if o != trunk]
bpy.ops.object.select_all(action="DESELECT")
for o in cards:
    o.select_set(True)
bpy.context.view_layer.objects.active = cards[0]
bpy.ops.object.join()
leaves = bpy.context.view_layer.objects.active
leaves.name = leaves.data.name = "Tree_Leaves"
trunk.name = trunk.data.name = "Tree_Trunk"
leaves.data.materials[0].name = "Tree_Leaf"
trunk.data.materials[0].name = "Tree_Bark"

# --- ground level, centre, scale
T, L = coords(trunk), coords(leaves)
ground = T[:, 2].min() + BURY
waist = T[(T[:, 2] > ground + 0.08) & (T[:, 2] < ground + 0.11)]
centre = np.array([(waist[:, 0].min() + waist[:, 0].max()) / 2, (waist[:, 1].min() + waist[:, 1].max()) / 2, ground])
T, L = (T - centre) * SCALE, (L - centre) * SCALE

# --- choose the side of the trunk that is smoothest to lean on, then turn it to face FACE
bands = np.arange(0.3, 1.2, 0.15)


def profile(angle):
    f = T[:, 0] * math.cos(angle) + T[:, 1] * math.sin(angle)
    s = -T[:, 0] * math.sin(angle) + T[:, 1] * math.cos(angle)
    front = (np.abs(s) < 0.3) & (f > 0)
    depth = [f[front & (T[:, 2] >= z) & (T[:, 2] < z + 0.15)] for z in bands]
    if any(len(d) == 0 for d in depth):
        return None
    depth = np.array([d.max() for d in depth])
    plane = float(np.median(depth))
    zone = (np.abs(s) < 0.7) & (f > plane + 0.3) & (f < plane + 1.7)
    roots = np.clip(T[zone, 2], 0, None).sum()
    return depth.std() * 40 + roots * 0.05 + plane * 3


angles = [a for a in np.linspace(0, 2 * math.pi, 144, endpoint=False) if profile(a) is not None]
best = min(angles, key=profile)
turn = math.atan2(FACE[1], FACE[0]) - best
R = np.array([[math.cos(turn), -math.sin(turn), 0], [math.sin(turn), math.cos(turn), 0], [0, 0, 1]])
T, L = T @ R.T, L @ R.T

# --- the seat: a near-vertical backrest, and no roots where his hips and legs go
side = np.array([-FACE[1], FACE[0]])
f = T[:, :2] @ FACE
s = T[:, :2] @ side
near = (np.abs(s) < 0.3) & (f > 0) & (T[:, 2] > 0.3) & (T[:, 2] < 1.2)
depth = [f[near & (T[:, 2] >= z) & (T[:, 2] < z + 0.15)].max() for z in bands]
plane = float(np.median(depth))
width = 1 - smooth(0.6, 1.0, np.abs(s))

# trunk bulges above the hips are pressed back to the plane
bulge = np.clip(f - plane, 0, None)
upper = width * smooth(0.12, 0.3, T[:, 2]) * (1 - smooth(1.35, 1.75, T[:, 2])) * (f > 0)
f_new = f - bulge * 0.92 * upper
# shallow hollows right behind the spine are filled so his back has something to touch
hollow = np.clip(plane - f_new, 0, None) * (f_new > plane - 0.25)
spine = (1 - smooth(0.18, 0.35, np.abs(s))) * smooth(0.2, 0.35, T[:, 2]) * (1 - smooth(1.05, 1.3, T[:, 2]))
f_new = f_new + hollow * 0.7 * spine
T[:, :2] += np.outer(f_new - f, FACE)
# roots in front of the seat sink into the soil
roots = width * smooth(plane + 0.02, plane + 0.3, f_new) * (1 - smooth(plane + 1.8, plane + 2.3, f_new))
low = 1 - smooth(1.0, 1.4, T[:, 2])
T[:, 2] += (np.minimum(T[:, 2], T[:, 2] * 0.12 - 0.04) - T[:, 2]) * roots * low

put(trunk, T)
put(leaves, L)
for o in (trunk, leaves):
    o.data.update()

# --- leaves shade like one canopy instead of 1501 flat cards
canopy = L.mean(0) - np.array([0, 0, 1.6])
normals = L - canopy
normals /= np.linalg.norm(normals, axis=1, keepdims=True)
normals = normals * 0.8 + np.array([0, 0, 0.45])
normals /= np.linalg.norm(normals, axis=1, keepdims=True)
for poly in leaves.data.polygons:
    poly.use_smooth = True
leaves.data.normals_split_custom_set_from_vertices(normals.tolist())

# --- materials: colour + bark normal only
for mat in (trunk.data.materials[0], leaves.data.materials[0]):
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    for name, value in (("Roughness", 0.9), ("Metallic", 0.0)):
        for link in list(bsdf.inputs[name].links):
            tree.links.remove(link)
        bsdf.inputs[name].default_value = value
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, 1024)

bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", export_yup=True, export_apply=False,
    export_image_format="WEBP", export_image_quality=82,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14, export_draco_texcoord_quantization=12,
    export_animations=False, export_extras=False,
)

trunk_now = np.hypot(T[:, 0], T[:, 1])
for z in (0.1, 0.4, 0.8, 1.2):
    sel = (T[:, 2] > z - 0.06) & (T[:, 2] < z + 0.06)
    print("radius at", z, "median-outline",
          round(float(np.median([trunk_now[sel & (np.floor(np.degrees(np.arctan2(T[:, 1], T[:, 0])) / 30) == k)].max()
                                 for k in range(-6, 6)
                                 if (sel & (np.floor(np.degrees(np.arctan2(T[:, 1], T[:, 0])) / 30) == k)).any()])), 3))
print("backrest plane", round(plane, 3), "height", round(float(max(T[:, 2].max(), L[:, 2].max())), 2),
      "canopy bottom", round(float(np.percentile(L[:, 2], 1)), 2), "spread", np.ptp(L[:, :2], axis=0).round(2))
print("tris", sum(len(p.vertices) - 2 for o in (trunk, leaves) for p in o.data.polygons),
      "bytes", os.path.getsize(OUT))
