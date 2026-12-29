"""knight_v09 animations:
  Sit_L_Tree  stand -> L-shaped seat against a trunk, cloth simulated (position-based dynamics)
              and stored as morph targets, hands settling on the thighs with spring motion
  Hands       wrist twist / flex / deviation and finger grip, driven through damped springs
  Wind        looping morph targets for cape, skirt and banners
Saves knight_v09.blend and exports GLB + FBX.
Run: blender -b ../blend/knight_v09.blend --python 10_sit_hands_wind.py
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ASSET), "common"))
import assetfix as fx  # noqa: E402

sc = bpy.context.scene
objs = bpy.data.objects
arm = objs["Armature_Knight"]
pbs = arm.pose.bones
hero = [o for o in objs if o.type == "MESH" and o.name.startswith("SM_Knight")]
cloth_objs = [objs["SM_Knight_Cape"], objs["SM_Knight_WaistCloth"]]
for m in sc.timeline_markers:
    m.camera = None
sc.render.fps = 30
SIT_END = 75          # frame where the sit is complete
SIM_END = 135         # cloth keeps settling until here
KEY_FRAMES = [15, 30, 45, 60, 75, 135]
F = ("index", "middle", "ring", "pinky")

# ------------------------------------------------------------ cloth weights: skirt follows thighs
waist = objs["SM_Knight_WaistCloth"]
skirt_mat = [s.material.name for s in waist.material_slots].index("Mat_Knight_CrimsonCloth")
skirt_verts = {v for p in waist.data.polygons if p.material_index == skirt_mat for v in p.vertices}
groups = {n: waist.vertex_groups.get(n) or waist.vertex_groups.new(name=n)
          for n in ("pelvis", "thigh_L", "thigh_R")}
for i in skirt_verts:
    co = waist.data.vertices[i].co
    t = max(0.0, min(1.0, (0.962 - co.z) / 0.42))
    front = max(0.0, min(1.0, (0.04 - co.y) / 0.10))
    w = (0.12 + 0.84 * front) * t * t * (3 - 2 * t)
    left = max(0.0, min(1.0, 0.5 + co.x / 0.08))
    for g in waist.vertex_groups:
        g.remove([i])
    groups["pelvis"].add([i], 1 - w, "REPLACE")
    groups["thigh_L"].add([i], w * left, "REPLACE")
    groups["thigh_R"].add([i], w * (1 - left), "REPLACE")

# the old Blender cloth modifier would deform a second time on top of the baked drape
for mod in objs["SM_Knight_Cape"].modifiers:
    if mod.type == "CLOTH":
        mod.show_viewport = mod.show_render = False


# ------------------------------------------------------------ poses
def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def reset():
    for pb in pbs:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for k in ("IK_Arm_L", "IK_Arm_R", "IK_Leg_L", "IK_Leg_R", "Head_Look_Influence"):
        pbs["CTRL_Root"][k] = 0.0


SIT = {  # degrees, bone local XYZ
    "pelvis": (-9, 0, 0), "spine_01": (2, 0, 0), "spine_02": (1, 0, 0), "spine_03": (0, 0, 0),
    "chest": (-1, 0, 0), "neck": (5, 0, 0), "head": (7, -7, 0),
    "thigh_L": (-84, -7, -5), "thigh_R": (-84, 7, 5),
    "shin_L": (3, 0, 0), "shin_R": (7, 0, 0), "foot_L": (6, 0, 0), "foot_R": (10, 0, 0),
    # arms hang relaxed with the gauntlets resting on the thighs
    "upperarm_L": (-30, 0, 17), "upperarm_R": (-30, 0, -17),
    "forearm_L": (0, 0, -38), "forearm_R": (0, 0, 38),
}
curl = {f"{f}_{i:02d}_{s}": (d, 0, 0) for s in "LR" for k, f in enumerate(F)
        for i, d in ((1, 14 + 5 * k), (2, 24 + 6 * k))}
curl.update({f"thumb_{i:02d}_{s}": (d, 0, 0) for s in "LR" for i, d in ((1, 10), (2, 18))})


def set_rot(name, deg):
    pbs[name].rotation_euler = [math.radians(a) for a in deg]


def evaluated_points(names):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in names:
        o = objs[n].evaluated_get(dg)
        m = o.to_mesh()
        a = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", a)
        pts.append(a.reshape(-1, 3))
        o.to_mesh_clear()
    return np.vstack(pts)


# how far the pelvis must drop so the seat and heels touch the ground
reset()
for n, d in SIT.items():
    set_rot(n, d)
bpy.context.view_layer.update()
low = evaluated_points(["SM_Knight_ThighCuisse_L", "SM_Knight_ThighCuisse_R", "SM_Knight_SabatonBoot_L",
                        "SM_Knight_SabatonBoot_R", "SM_Knight_WaistFaulds"])[:, 2].min()
DROP = -float(low)

def reach(s, sx):
    """Solve the arm so the wrist rests on top of the thigh (coordinate descent on 4 joint angles)."""
    knee, hip = pbs[f"thigh_{s}"].tail, pbs[f"thigh_{s}"].head
    goal = hip.lerp(knee, 0.62) + Vector((sx * 0.035, 0, 0.135))
    params = [(f"upperarm_{s}", 0), (f"upperarm_{s}", 2), (f"forearm_{s}", 2), (f"upperarm_{s}", 1)]
    val = [SIT[n][k] for n, k in params]

    def cost(v):
        for (n, k), a in zip(params, v):
            d = list(SIT[n])
            d[k] = a
            SIT[n] = tuple(d)
            set_rot(n, d)
        bpy.context.view_layer.update()
        stray = sum((a - b) ** 2 for a, b in zip(v, start_val)) * 2e-6
        return (pbs[f"hand_{s}"].head - goal).length_squared + stray

    start_val = list(val)
    best = cost(val)
    step = 16.0
    while step > 0.4:
        moved = False
        for i in range(len(val)):
            for d in (step, -step):
                trial = list(val)
                trial[i] += d
                c = cost(trial)
                if c < best:
                    best, val, moved = c, trial, True
                    break
        if not moved:
            step *= 0.5
    cost(val)
    print("REACH", s, "miss_m", round((pbs[f"hand_{s}"].head - goal).length, 3))


pbs["CTRL_Root"].location.z = DROP
bpy.context.view_layer.update()
for s, sx in (("L", 1.0), ("R", -1.0)):
    reach(s, sx)
    hand, tw = pbs[f"hand_{s}"], pbs[f"forearm_twist_{s}"]
    z = Vector((0, 0, -1))                       # palm normal (bone Z) faces the thigh
    y = Vector((-sx * 0.12, -1.0, -0.30)).normalized()
    y = (y - z * y.dot(z)).normalized()
    want = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    want.translation = hand.matrix.translation
    hand.matrix = want
    bpy.context.view_layer.update()
    q = hand.rotation_euler.to_quaternion()      # twist about the forearm goes to the twist bone
    twist = math.degrees(2 * math.atan2(q.y, q.w))
    twist = max(-85, min(85, (twist + 180) % 360 - 180))
    SIT[f"forearm_twist_{s}"] = (0, twist, 0)
    set_rot(f"forearm_twist_{s}", (0, twist, 0))
    bpy.context.view_layer.update()
    want.translation = hand.matrix.translation
    hand.matrix = want
    bpy.context.view_layer.update()
    ex, _, ez = (math.degrees(a) for a in hand.rotation_euler)
    ez_lo, ez_hi = (-25, 30) if s == "L" else (-30, 25)
    SIT[f"hand_{s}"] = (max(-70, min(80, ex)), 0, max(ez_lo, min(ez_hi, ez)))
    set_rot(f"hand_{s}", SIT[f"hand_{s}"])
    bpy.context.view_layer.update()
SIT.update(curl)


def spring(targets, omega=14.0, zeta=0.55, fps=30, sub=4):
    """Second-order damped spring: the joint lags, overshoots a little and settles."""
    x, v, out = targets[0], 0.0, []
    dt = 1.0 / (fps * sub)
    for t in targets:
        for _ in range(sub):
            v += (omega * omega * (t - x) - 2 * zeta * omega * v) * dt
            x += v * dt
        out.append(x)
    return out


def new_action(name):
    ad = arm.animation_data or arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    ad.action = act
    return act


def key_bones(tracks, frames):
    """tracks: {bone: [(x, y, z) in degrees per frame]}"""
    for name, values in tracks.items():
        pb = pbs[name]
        for f, deg in zip(frames, values):
            pb.rotation_euler = [math.radians(a) for a in deg]
            pb.keyframe_insert("rotation_euler", frame=f)


# ------------------------------------------------------------ Sit_L_Tree bone animation
sit_frames = list(range(1, SIM_END + 1))
LAG = ("hand_", "forearm_twist_", "thumb_", "head") + F
tracks = {}
for name, deg in SIT.items():
    raw = [[deg[k] * ease((f - 1) / (SIT_END - 1)) for f in sit_frames] for k in range(3)]
    if name.startswith(LAG):
        raw = [spring(c, omega=9 if name == "head" else 13) for c in raw]
    tracks[name] = list(zip(*raw))
reset()
sit_action = new_action("Sit_L_Tree")
key_bones(tracks, sit_frames)
root = pbs["CTRL_Root"]
for f in sit_frames:
    t = ease((f - 1) / (SIT_END - 1))
    root.location = (0, 0, DROP * t)
    root.keyframe_insert("location", frame=f)

# ------------------------------------------------------------ cloth simulation
sc.frame_set(SIT_END)
armour = evaluated_points(["SM_Knight_BackPlate", "SM_Knight_WaistFaulds", "SM_Knight_BeltsAndBuckles"])
TRUNK_R = 0.30
TRUNK_Y = float(armour[armour[:, 2] < 1.0 + DROP * 0][:, 1].max()) + 0.045 + TRUNK_R
print("SEAT drop", round(DROP, 3), "trunk_y", round(TRUNK_Y, 3))

# thigh tubes match the measured thigh plate (10.7 cm at the hip, 9.5 cm near the knee)
CAPSULES = [("thigh_L", 0.115, 0.103), ("thigh_R", 0.115, 0.103), ("shin_L", 0.075, 0.058),
            ("shin_R", 0.075, 0.058), ("pelvis", 0.135, 0.135), ("spine_02", 0.125, 0.135),
            ("spine_03", 0.14, 0.145), ("chest", 0.15, 0.14), ("upperarm_L", 0.07, 0.055),
            ("upperarm_R", 0.07, 0.055)]


def skin_matrices(obj, names):
    """Per-vertex blended deform matrix (object space = armature space, both at the origin)."""
    mats = {b.name: np.array(b.matrix @ b.bone.matrix_local.inverted(), np.float64) for b in pbs}
    out = np.zeros((len(obj.data.vertices), 4, 4))
    total = np.zeros(len(obj.data.vertices))
    idx = {g.index: g.name for g in obj.vertex_groups}
    for v in obj.data.vertices:
        for g in v.groups:
            n = idx[g.group]
            if n in mats and arm.data.bones[n].use_deform and g.weight > 0:
                out[v.index] += g.weight * mats[n]
                total[v.index] += g.weight
    out[total > 0] /= total[total > 0, None, None]
    out[total == 0] = np.eye(4)
    return out


class Cloth:
    def __init__(self, obj):
        self.obj = obj
        me = obj.data
        rest = np.array([v.co for v in me.vertices], np.float64)
        self.rest = rest
        # weld the solidified double layer into single particles
        tree = KDTree(len(rest))
        for i, co in enumerate(rest):
            tree.insert(co, i)
        tree.balance()
        owner = -np.ones(len(rest), int)
        centres = []
        for i, co in enumerate(rest):
            if owner[i] < 0:
                for _, j, _ in tree.find_range(co, 0.0042):
                    if owner[j] < 0:
                        owner[j] = len(centres)
                centres.append(i)
        self.owner, self.centres = owner, np.array(centres)
        n = len(centres)
        self.p_rest = np.zeros((n, 3))
        np.add.at(self.p_rest, owner, rest)
        count = np.bincount(owner, minlength=n)[:, None]
        self.p_rest /= count
        faces = [[owner[v] for v in p.vertices] for p in me.polygons]
        faces = [f for f in faces if len(set(f)) == len(f)]
        links = {}
        nbr = [set() for _ in range(n)]
        for f in faces:
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                links[(min(a, b), max(a, b))] = 1.0
                nbr[a].add(b)
                nbr[b].add(a)
            if len(f) == 4:
                for a, b in ((f[0], f[2]), (f[1], f[3])):
                    links[(min(a, b), max(a, b))] = 0.6
        for a in range(n):  # bending: two rings out
            for b in nbr[a]:
                for c in nbr[b]:
                    if c != a and c not in nbr[a]:
                        links.setdefault((min(a, c), max(a, c)), 0.12)
        self.e = np.array(list(links.keys()))
        self.k = np.array(list(links.values()))
        self.len = np.linalg.norm(self.p_rest[self.e[:, 0]] - self.p_rest[self.e[:, 1]], axis=1)
        self.valence = np.maximum(np.bincount(self.e.ravel(), minlength=n), 1)[:, None]
        z = self.p_rest[:, 2]
        top = 1.40 if "Cape" in obj.name else 0.915
        self.pin = z >= top
        self.faces = faces
        self.x = self.prev = None

    def skinned(self):
        m = skin_matrices(self.obj, None)
        h = np.c_[self.rest, np.ones(len(self.rest))]
        v = np.einsum("nij,nj->ni", m, h)[:, :3]
        p = np.zeros((len(self.p_rest), 3))
        np.add.at(p, self.owner, v)
        return p / np.bincount(self.owner, minlength=len(p))[:, None], m

    def step(self, target, caps, substeps=4, iterations=14):
        if self.x is None:
            self.x, self.prev = target.copy(), target.copy()
            self.start = target.copy()
        dt = 1.0 / (sc.render.fps * substeps)
        for s in range(substeps):
            pin = self.start[self.pin] + (target[self.pin] - self.start[self.pin]) * (s + 1) / substeps
            new = self.x + (self.x - self.prev) * 0.965 + np.array([0, 0, -9.81]) * dt * dt
            self.prev, self.x = self.x, new
            for it in range(iterations):
                d = self.x[self.e[:, 1]] - self.x[self.e[:, 0]]
                dist = np.linalg.norm(d, axis=1) + 1e-9
                corr = d * ((dist - self.len) / dist * 0.5 * self.k)[:, None]
                acc = np.zeros_like(self.x)
                np.add.at(acc, self.e[:, 0], corr)
                np.add.at(acc, self.e[:, 1], -corr)
                self.x += acc / self.valence * 1.7
                self.x[self.pin] = pin
                if it % 3 == 2 or it == iterations - 1:
                    self.collide(caps)
        self.start = target.copy()

    def collide(self, caps):
        free = ~self.pin
        x = self.x
        for a, b, ra, rb in caps:
            ab = b - a
            t = np.clip((x - a) @ ab / (ab @ ab), 0, 1)
            d = x - (a + ab * t[:, None])
            r = ra + (rb - ra) * t
            dist = np.linalg.norm(d, axis=1) + 1e-9
            hit = (dist < r) & free
            x[hit] += d[hit] / dist[hit, None] * (r[hit] - dist[hit])[:, None]
        # trunk (vertical cylinder) and ground with friction
        d = x[:, :2] - np.array([0.0, TRUNK_Y])
        dist = np.linalg.norm(d, axis=1) + 1e-9
        hit = (dist < TRUNK_R + 0.006) & free
        x[hit, :2] += d[hit] / dist[hit, None] * (TRUNK_R + 0.006 - dist[hit])[:, None]
        ground = (x[:, 2] < 0.008) & free
        x[ground, 2] = 0.008
        self.prev[ground, :2] = x[ground, :2] - (x[ground, :2] - self.prev[ground, :2]) * 0.3

    def mesh_positions(self):
        """Particle result back onto the double-layer mesh, keeping the layer offset along the normal."""
        def normals(p):
            n = np.zeros_like(p)
            for f in self.faces:
                q = p[f]
                fn = np.cross(q[2] - q[0], q[(3 % len(f))] - q[1]) if len(f) == 4 else np.cross(q[1] - q[0], q[2] - q[0])
                fn /= np.linalg.norm(fn) + 1e-12
                # the two welded layers wind opposite ways: align before summing
                for i in f:
                    n[i] += fn if n[i] @ fn >= 0 else -fn
            return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)

        n0, n1 = normals(self.p_rest), normals(self.x)
        off = self.rest - self.p_rest[self.owner]
        along = (off * n0[self.owner]).sum(1)
        return self.x[self.owner] + n1[self.owner] * along[:, None]


cloths = [Cloth(o) for o in cloth_objs]
drapes = {}
for frame in range(1, SIM_END + 1):
    sc.frame_set(frame)
    caps = [(np.array(pbs[n].head, np.float64), np.array(pbs[n].tail, np.float64), ra, rb)
            for n, ra, rb in CAPSULES]
    for c in cloths:
        target, mats = c.skinned()
        c.step(target, caps)
        if frame in KEY_FRAMES:
            pos = c.mesh_positions()
            h = np.c_[pos, np.ones(len(pos))]
            rest = np.linalg.solve(mats, h[..., None])[:, :3, 0]
            drapes[(c.obj.name, frame)] = (rest, pos)
for c in cloths:
    pos = drapes[(c.obj.name, SIM_END)][1]
    stretch = np.linalg.norm(c.x[c.e[:, 0]] - c.x[c.e[:, 1]], axis=1) / c.len
    print("CLOTH", c.obj.name, "particles", len(c.x), "lowest", round(float(pos[:, 2].min()), 3),
          "stretch_p99", round(float(np.percentile(stretch, 99)), 2))


# ------------------------------------------------------------ morph targets
def add_key(obj, name, coords):
    if not obj.data.shape_keys:
        obj.shape_key_add(name="Basis", from_mix=False)
    k = obj.shape_key_add(name=name, from_mix=False)
    k.slider_min, k.slider_max = -1.0, 1.0
    k.data.foreach_set("co", np.asarray(coords, np.float32).ravel())
    return k


def key_values(obj, name, curves, frames):
    """curves: {key_name: [value per frame]} stored as a named action on the mesh's shape keys."""
    keys = obj.data.shape_keys
    ad = keys.animation_data or keys.animation_data_create()
    act = bpy.data.actions.new(f"{name}__{obj.name}")
    act.use_fake_user = True
    ad.action = act
    for kname, values in curves.items():
        for f, v in zip(frames, values):
            keys.key_blocks[kname].value = v
            keys.key_blocks[kname].keyframe_insert("value", frame=f)
    ad.action = None
    for kb in keys.key_blocks[1:]:
        kb.value = 0.0
    return act


def hat(f, i):
    """Cross-fade weights between consecutive simulation snapshots."""
    prev = KEY_FRAMES[i - 1] if i else 1
    cur = KEY_FRAMES[i]
    nxt = KEY_FRAMES[i + 1] if i + 1 < len(KEY_FRAMES) else None
    if prev <= f <= cur:
        return (f - prev) / (cur - prev)
    if nxt and cur < f <= nxt:
        return 1 - (f - cur) / (nxt - cur)
    return 1.0 if (not nxt and f > cur) else 0.0


shape_actions = []
for o in cloth_objs:
    base = np.array([v.co for v in o.data.vertices])
    for fr in KEY_FRAMES:
        add_key(o, f"Sit_{fr:03d}", drapes[(o.name, fr)][0])
    # wind: two quadrature shapes, stronger the further from the pinned edge
    top = 1.40 if "Cape" in o.name else 0.915
    w = np.clip((top - base[:, 2]) / (top - base[:, 2].min()), 0, 1) ** 1.4
    amp = 0.085 if "Cape" in o.name else 0.022
    for name, fn in (("Wind_A", np.sin), ("Wind_B", np.cos)):
        d = np.zeros_like(base)
        phase = base[:, 2] * 9.0 + base[:, 0] * 7.0
        d[:, 1] = fn(phase) * amp * w * (1 if "Cape" in o.name else np.sign(base[:, 1]))
        d[:, 0] = fn(phase * 0.6 + 1.3) * amp * 0.45 * w
        if "Cape" in o.name:
            d[:, 1] += 0.5 * amp * w ** 2
        add_key(o, name, base + d)
    shape_actions.append(("Sit_L_Tree", o, key_values(
        o, "Sit_L_Tree", {f"Sit_{fr:03d}": [hat(f, i) for f in sit_frames]
                          for i, fr in enumerate(KEY_FRAMES)}, sit_frames)))

# ------------------------------------------------------------ Hands action
H_END = 150
h_frames = list(range(1, H_END + 1))


def timeline(points):
    out = []
    for f in h_frames:
        for (f0, v0), (f1, v1) in zip(points, points[1:]):
            if f0 <= f <= f1:
                out.append(v0 + (v1 - v0) * ease((f - f0) / (f1 - f0)))
                break
        else:
            out.append(points[-1][1])
    return out


hold = lambda deg: [deg] * H_END
tracks = {}
for s, sx in (("L", 1), ("R", -1)):
    tracks[f"upperarm_{s}"] = list(zip(hold(-38), hold(0), hold(10 * sx)))
    tracks[f"forearm_{s}"] = list(zip(hold(0), hold(0), hold(-62 * sx)))
    twist = spring(timeline([(1, 0), (25, 75 * sx), (55, -70 * sx), (80, 0), (150, 0)]), 11, 0.6)
    flex = spring(timeline([(1, 0), (80, 0), (95, 62), (110, -55), (124, 0), (150, 0)]), 13, 0.45)
    side = spring(timeline([(1, 0), (124, 0), (133, 22 * sx), (142, -18 * sx), (150, 0)]), 13, 0.45)
    tracks[f"forearm_twist_{s}"] = [(0, t, 0) for t in twist]
    tracks[f"hand_{s}"] = [(a, 0, b) for a, b in zip(flex, side)]
    for k, f in enumerate(F + ("thumb",)):
        lag = k * 3 if f != "thumb" else 6   # fingers close one after another
        for i, deg in ((1, 82), (2, 92)) if f != "thumb" else ((1, 38), (2, 48), (3, 40)):
            t = timeline([(1, 8), (8 + lag, 8), (30 + lag, deg), (58 + lag, deg), (76 + lag, 6),
                          (112, 10), (132, deg * 0.7), (150, 8)])
            tracks[f"{f}_{i:02d}_{s}"] = [(a, 0, 0) for a in spring(t, 17, 0.6)]
def rest_others(tracks, frames):
    for name in SIT:
        tracks.setdefault(name, [(0, 0, 0)] * len(frames))
    for f in (frames[0], frames[-1]):
        pbs["CTRL_Root"].location = (0, 0, 0)
        pbs["CTRL_Root"].keyframe_insert("location", frame=f)
    key_bones(tracks, frames)


reset()
new_action("Hands")
rest_others(tracks, h_frames)
hands_action = arm.animation_data.action

# ------------------------------------------------------------ Wind loop (breathing + cloth)
W_END = 61
w_frames = list(range(1, W_END + 1))
phase = [math.tau * (f - 1) / (W_END - 1) for f in w_frames]
reset()
new_action("Wind")
rest_others({"chest": [(-1.2 * math.sin(p), 0, 0) for p in phase],
             "head": [(0.6 * math.sin(p - 0.8), 1.5 * math.sin(p * 0.5), 0) for p in phase]}, w_frames)
wind_action = arm.animation_data.action
for o in cloth_objs:
    shape_actions.append(("Wind", o, key_values(
        o, "Wind", {"Wind_A": [math.sin(p) for p in phase], "Wind_B": [math.cos(p) for p in phase]},
        w_frames)))

# ------------------------------------------------------------ NLA tracks (one glTF clip per name)
arm.animation_data.action = None
reset()


def strip(owner, name, action):
    ad = owner.animation_data or owner.animation_data_create()
    tr = ad.nla_tracks.new()
    tr.name = name
    tr.strips.new(name, 1, action)
    tr.mute = True


for name, act in (("Sit_L_Tree", sit_action), ("Hands", hands_action), ("Wind", wind_action)):
    strip(arm, name, act)
for name, o, act in shape_actions:
    strip(o.data.shape_keys, name, act)

with open(os.path.join(ASSET, "final", "sit_setup.json"), "w") as fh:
    json.dump({"trunk_y": TRUNK_Y, "trunk_radius": TRUNK_R, "root_drop": DROP, "fps": 30,
               "sit_end_frame": SIT_END, "clips": ["Sit_L_Tree", "Hands", "Wind"]}, fh, indent=1)

sc.frame_start, sc.frame_end = 1, SIM_END
fx.save_blend(os.path.join(ASSET, "blend", "knight_v09.blend"))
sockets = [o for o in objs if o.type == "EMPTY" and o.name.startswith("Socket_")]
export = [arm] + hero + sockets
for o in export:
    o.hide_set(False)
fx.export_glb(os.path.join(ASSET, "final", "medieval_knight.glb"), export,
              export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True,
              export_morph=True, export_morph_normal=True, export_morph_tangent=False,
              export_def_bones=True)
fx.select(export)
# the FBX exporter skips muted tracks (glTF does not), so switch every clip on first
for owner in [arm] + [o.data.shape_keys for o in cloth_objs]:
    for track in owner.animation_data.nla_tracks:
        track.mute = False
bpy.ops.export_scene.fbx(filepath=os.path.join(ASSET, "final", "medieval_knight.fbx"), use_selection=True,
                         add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False,
                         bake_anim_use_nla_strips=True, path_mode="RELATIVE", embed_textures=False)
print("EXPORTED")

# ------------------------------------------------------------ check renders
wip = os.path.join(ASSET, "previews", "wip", "v09")


def play(name):
    reset()
    arm.animation_data.action = {"Sit_L_Tree": sit_action, "Hands": hands_action}[name]
    for n, o, act in shape_actions:
        o.data.shape_keys.animation_data.action = None
        for key in o.data.shape_keys.key_blocks:
            key.value = 0
    for n, o, act in shape_actions:
        if n == name:
            o.data.shape_keys.animation_data.action = act


play("Sit_L_Tree")
bm = bmesh.new()  # stand-in trunk, only for these checks
bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=TRUNK_R, radius2=TRUNK_R, depth=2.2)
me = bpy.data.meshes.new("trunk_proxy")
bm.to_mesh(me)
bm.free()
trunk = bpy.data.objects.new("trunk_proxy", me)
trunk.location = (0, TRUNK_Y, 1.1)
sc.collection.objects.link(trunk)
sc.frame_set(SIM_END)
fx.render(os.path.join(wip, "sit_side.png"), fx.camera("s1", (-3.3, -0.3, 0.75), (0, -0.2, 0.55), 62), (900, 900))
fx.render(os.path.join(wip, "sit_34.png"), fx.camera("s2", (-1.9, -2.5, 1.35), (0, -0.15, 0.5), 62), (900, 900))
play("Hands")
trunk.hide_render = True
cam = fx.camera("s3", (-0.25, -2.0, 1.25), (0, -0.15, 1.15), 55)
for f in (38, 100):
    sc.frame_set(f)
    fx.render(os.path.join(wip, f"hands_{f}.png"), cam, (900, 900), 32)
