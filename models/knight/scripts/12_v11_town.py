"""knight_v10 -> v11 (medieval town)
  1. straighter Idle / Walk legs, livelier cape
  2. smaller closed pauldrons, breastplate strap stubs (the white tabs behind the neck) removed
  3. worn steel and cloth textures (*_v11, v10's textures are untouched), cape folds, single-layer waist cloth
  4. new clips BenchSit / BenchIdle / BenchStand for a 0.45 m seat 0.35 m behind the origin
  5. game export: decimated, meshes merged by material, contact AO in vertex colours, quantised morph targets
Rig maths, gait and sit code are taken from 11_neck_and_game_clips.py and 10_sit_hands_wind.py.
Run: blender --background --factory-startup --python 12_v11_town.py -- <log file>
"""
import json
import math
import os
import struct
import sys
import traceback

LOG = open(sys.argv[sys.argv.index("--") + 1], "w", buffering=1)
sys.stdout = sys.stderr = LOG

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
MODELS = os.path.dirname(ASSET)
REPO = os.path.dirname(MODELS)
TEX = os.path.join(ASSET, "textures")
sys.path.insert(0, os.path.join(MODELS, "common"))
import assetfix as fx  # noqa: E402


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ease(t):
    return smooth(0.0, 1.0, t)


# ====================================================================== geometry
def shrink_and_close_pauldrons():
    """Scale each pauldron in round the shoulder joint and put a lid on the open neck end."""
    for side, sx in (("L", 1.0), ("R", -1.0)):
        o = objs[f"SM_Knight_Pauldron_{side}"]
        b = arm.data.bones[f"upperarm_{side}"]
        h = b.head_local.copy()
        t = (b.tail_local - h).normalized()
        fwd = Vector((0, -1, 0))
        d = (t.cross(fwd) if sx > 0 else fwd.cross(t)).normalized()
        if d.z < 0:
            d = -d
        f = (d.cross(t) if sx > 0 else t.cross(d)).normalized()
        if f.y > 0:
            f = -f
        centre = h + Vector((-sx * 0.012, 0.0, 0.010))

        def shrink(co):
            r = co - h
            along, up, front = r.dot(t), r.dot(d), r.dot(f)
            lame = smooth(0.07, 0.14, along)                 # the lames stay clear of the rerebrace
            radial = 0.80 + 0.10 * lame
            along = along * (0.66 if along < 0 else 0.90)
            return h + t * along + d * up * radial + f * front * (radial + 0.02)

        def rim(u):                                          # the cop's top edge (v = 1 in script 04)
            phi = u * math.radians(104.0)
            radius = 0.104 + 0.018 * math.sin(0.85 * math.pi) + 0.024 * abs(u) ** 1.3 * 0.46 - 0.014
            dome = math.cos(phi) * radius * (0.72 + 0.34 * math.sin(0.78 * math.pi)) + 0.015 * (1 - 0.55 * u * u)
            return centre - t * 0.066 + d * dome - f * math.sin(phi) * radius * 1.06

        for v in o.data.vertices:
            v.co = shrink(v.co)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uvl = bm.loops.layers.uv.verify()
        dvl = bm.verts.layers.deform.verify()
        gi = {g.name: g.index for g in o.vertex_groups}
        hub = centre - t * 0.035 + d * 0.004
        rows, cols = 6, 24
        grid = []
        for i in range(rows):
            k = i / rows
            row = []
            for j in range(cols + 1):
                p = rim(-1 + 2 * j / cols).lerp(hub, k) - t * 0.020 * math.sin(math.pi * k * 0.9)
                p = shrink(p)
                vert = bm.verts.new(p)
                vert[dvl][gi[f"clavicle_{side}"]] = 0.45
                vert[dvl][gi[f"upperarm_{side}"]] = 0.55
                row.append(vert)
            grid.append(row)
        tip = bm.verts.new(shrink(hub))
        tip[dvl][gi[f"clavicle_{side}"]] = 0.45
        tip[dvl][gi[f"upperarm_{side}"]] = 0.55

        def face(vs):
            face_ = bm.faces.new(vs)
            face_.material_index = 1
            face_.smooth = True
            face_.normal_update()
            if face_.normal.dot(face_.calc_center_median() - shrink(centre + t * 0.04)) < 0:
                face_.normal_flip()
            for loop in face_.loops:
                r = loop.vert.co - h
                loop[uvl].uv = (r.dot(f) * 2.5, r.dot(d) * 2.5 + r.dot(t))

        for i in range(rows - 1):
            for j in range(cols):
                face((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        for j in range(cols):
            face((grid[-1][j], grid[-1][j + 1], tip))
        # the two short sides of the half disc, down to the hub
        bm.to_mesh(o.data)
        bm.free()
        print("PAULDRON", side, "top z", round(max(v.co.z for v in o.data.vertices), 3),
              "outer x", round(max(abs(v.co.x) for v in o.data.vertices), 3))


def remove_strap_stubs():
    """The breastplate's shoulder straps end flat behind the collar and catch the sky: the white tabs."""
    o = objs["SM_Knight_ChestPlate"]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    doomed = [face for face in bm.faces
              if all(v.co.z > 1.452 and v.co.y > -0.045 and abs(v.co.x) > 0.075 for v in face.verts)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    print("STRAP STUBS removed faces", len(doomed))


def single_layer(o):
    """The waist cloth is a solidified double sheet: keep the outward face, the material is double sided."""
    me = o.data
    kd = __import__("mathutils").kdtree.KDTree(len(me.vertices))
    for i, v in enumerate(me.vertices):
        kd.insert(v.co, i)
    kd.balance()
    owner, n = [-1] * len(me.vertices), 0
    for i, v in enumerate(me.vertices):
        if owner[i] < 0:
            for _, j, _ in kd.find_range(v.co, 0.0042):
                if owner[j] < 0:
                    owner[j] = n
            n += 1
    best = {}
    for poly in me.polygons:
        key = frozenset(owner[v] for v in poly.vertices)
        if len(key) < len(poly.vertices):
            continue                                                  # rim strip between the two sheets
        out = Vector((poly.center.x, poly.center.y, 0)).normalized().dot(poly.normal)
        if key not in best or out > best[key][0]:
            best[key] = (out, poly.index)
    keep = {index for _, index in best.values()}
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[face for face in bm.faces if face.index not in keep], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    print("SINGLE LAYER", o.name, "verts", len(me.vertices))


def fold(u, v):
    return np.sin(u * math.tau * 3.5 + 0.6 + 0.8 * v) + 0.35 * np.sin(u * math.tau * 8.0 + 2.1 - 2.0 * v)


def cape_folds_and_wind(o):
    """Vertical pleats that open towards the hem, and new travelling-wave wind shapes."""
    me = o.data
    uv = np.zeros((len(me.vertices), 2))
    for loop, d in zip(me.loops, me.uv_layers.active.data):
        uv[loop.vertex_index] = d.uv
    base = np.array([v.co for v in me.vertices])
    u, v = uv[:, 0], uv[:, 1]
    amp = 0.022 * np.clip((v - 0.06) / 0.5, 0, 1)
    base[:, 1] += amp * (fold(u, v) + 1.0)
    for vert, co in zip(me.vertices, base):
        vert.co = co
    add_wind(o, base, 1.40, 0.085, 1.0)


def add_wind(o, base, top, amp, sign_back):
    w = np.clip((top - base[:, 2]) / (top - base[:, 2].min()), 0, 1) ** 1.4
    phase = base[:, 2] * 7.0 + base[:, 0] * 9.0
    o.shape_key_add(name="Basis", from_mix=False)
    for name, fn in (("Wind_A", np.sin), ("Wind_B", np.cos)):
        d = np.zeros_like(base)
        d[:, 1] = fn(phase) * amp * w * (1.0 if sign_back else np.sign(base[:, 1]))
        d[:, 0] = fn(phase * 0.6 + 1.3) * amp * 0.45 * w
        if sign_back:
            d[:, 1] += 0.45 * amp * np.abs(fn(phase * 0.5)) * w ** 2
        key = o.shape_key_add(name=name, from_mix=False)
        key.slider_min, key.slider_max = -1.0, 1.0
        key.data.foreach_set("co", np.asarray(base + d, np.float32).ravel())


def reset_cloth_keys():
    cape, waist = objs["SM_Knight_Cape"], objs["SM_Knight_WaistCloth"]
    for c in (cape, waist):
        c.shape_key_clear()
    single_layer(waist)
    cape_folds_and_wind(cape)
    add_wind(waist, np.array([v.co for v in waist.data.vertices]), 0.915, 0.022, 0.0)
    for c in (cape, waist):
        c.data.shape_keys.animation_data_create()


# ====================================================================== textures
def tile_noise(res, cells, seed, octaves=4):
    """Periodic value noise in 0..1."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((res, res), np.float32), 1.0, 0.0
    for o in range(octaves):
        n = cells * 2 ** o
        grid = rng.random((n, n)).astype(np.float32)
        x = np.arange(res) / res * n
        i = x.astype(int)
        t = x - i
        t = (t * t * (3 - 2 * t)).astype(np.float32)
        j = (i + 1) % n
        row0 = grid[i][:, i] * (1 - t) + grid[i][:, j] * t
        row1 = grid[j][:, i] * (1 - t) + grid[j][:, j] * t
        out += amp * (row0 * (1 - t[:, None]) + row1 * t[:, None])
        total += amp
        amp *= 0.55
    return out / total


def normal_from_height(h, texel):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * texel)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * texel)
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def steel_maps(res=1024):
    """Worn forged steel: hammer unevenness, long and short scratches, polished scuffs, grime and rust."""
    rng = np.random.default_rng(11)
    big = tile_noise(res, 4, 1, 5)
    mid = tile_noise(res, 14, 2, 4)
    fine = tile_noise(res, 96, 3, 3)
    scratch = np.zeros((res, res), np.float32)
    for count, lo, hi, strength in ((110, 80, 280, 1.0), (900, 8, 50, 0.7), (5000, 3, 9, 0.45)):
        for _ in range(count):
            x, y, a = rng.random() * res, rng.random() * res, rng.normal(0.5, 0.9)
            length = int(rng.uniform(lo, hi))
            s = np.arange(length)
            px = (x + np.cos(a) * s).astype(int) % res
            py = (y + np.sin(a) * s).astype(int) % res
            fade = np.sin(np.pi * (s + 0.5) / length) ** 0.5
            scratch[py, px] = np.maximum(scratch[py, px], fade * strength * rng.uniform(0.5, 1.0))
    scratch = np.maximum(scratch, 0.45 * (np.roll(scratch, 1, 0) + np.roll(scratch, -1, 0)) / 2)
    grime = np.clip((tile_noise(res, 6, 4, 5) - 0.50) * 4.5, 0, 1) * (0.5 + fine)
    rust = np.clip((tile_noise(res, 9, 5, 5) - 0.64) * 7, 0, 1) * np.clip((fine - 0.35) * 3, 0, 1)
    polish = np.clip((tile_noise(res, 7, 6, 4) - 0.55) * 4, 0, 1)

    col = mix(np.tile(rgb(112, 115, 119), (res, res, 1)), rgb(146, 146, 144), (big - 0.35) * 2.2)
    col = mix(col, rgb(94, 98, 104), (mid - 0.45) * 1.8)                      # fire scale
    col = col * (0.9 + 0.2 * fine)[..., None]
    col = mix(col, rgb(170, 170, 168), polish * 0.45 + scratch * 0.55)
    col = mix(col, rgb(70, 60, 50), grime * 0.65)
    col = mix(col, rgb(104, 62, 40), rust * 0.9) * 0.86
    rough = 0.52 + 0.24 * (big - 0.5) + 0.18 * (mid - 0.5) + 0.16 * (fine - 0.5)
    rough = rough - 0.12 * polish - 0.18 * scratch + 0.36 * grime + 0.32 * rust
    metal = 1.0 - 0.55 * grime - 0.75 * rust
    height = (0.0016 * tile_noise(res, 9, 7, 2) + 0.00018 * fine - 0.00030 * scratch + 0.00025 * rust)
    normal = normal_from_height(height, 0.45 / res)
    return (col.astype(np.float32), np.clip(rough, 0.16, 0.92).astype(np.float32),
            np.clip(metal, 0, 1).astype(np.float32), normal.astype(np.float32))


def save_maps(prefix, col, rough, metal, normal, alpha=None):
    if alpha is not None:
        col = np.dstack([col, alpha])
    orm = np.stack([np.ones_like(rough), rough, metal], -1)
    return (fx.save_png(os.path.join(TEX, f"{prefix}_basecolor_v11.png"), col, True),
            fx.save_png(os.path.join(TEX, f"{prefix}_orm_v11.png"), orm, False),
            fx.save_png(os.path.join(TEX, f"{prefix}_normal_v11.png"), normal * 0.5 + 0.5, False))


def half(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def read_half(name):
    a = fx.read_png(os.path.join(TEX, name))[..., :3]
    return half(a) if a.shape[0] == 2048 else a


def worn_engraved(prefix, steel, blood=False):
    """Keep the engraving, but as worn metal of the same steel instead of white line art on black."""
    scol, srough, smetal, snormal = steel
    col = read_half(f"knight_{prefix}_basecolor.png")
    orm = read_half(f"knight_{prefix}_orm.png")
    nrm = read_half(f"knight_{prefix}_normal.png") * 2 - 1
    lum = col.mean(2)
    line = np.clip((lum - np.median(lum)) * 3.0, 0, 1)
    out = mix(scol * 0.88, rgb(176, 160, 120), line * 0.62)
    rough = srough + 0.05 * line
    metal = smetal
    if blood:
        red = np.clip((col[..., 0] - col[..., 2] - 0.03) * 9, 0, 1)
        out = mix(out, col, red * 0.9)
        rough = rough * (1 - red) + orm[..., 1] * red
        metal = metal * (1 - red) + orm[..., 2] * red
    normal = np.dstack([nrm[..., 0] + snormal[..., 0], nrm[..., 1] + snormal[..., 1], nrm[..., 2]])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True) + 1e-9
    return save_maps(f"knight_{prefix}", out.astype(np.float32), rough.astype(np.float32),
                     metal.astype(np.float32), normal.astype(np.float32))


def cloth_maps(res=1024):
    """Heavy dyed wool: twill weave, hanging creases that follow the pleats, faded patches, muddy frayed hem."""
    vv, uu = np.meshgrid((np.arange(res) + 0.5) / res, (np.arange(res) + 0.5) / res, indexing="ij")
    yy, xx = np.meshgrid(np.arange(res), np.arange(res), indexing="ij")
    thread = 7.0 * res / 1024
    weave = np.sin((xx + yy) * math.tau / thread) * 0.6 + np.sin(xx * math.tau / (thread * 0.7)) * 0.4
    slub = tile_noise(res, 160, 21, 2)
    blotch = tile_noise(res, 5, 22, 5)
    speck = tile_noise(res, 48, 23, 3)
    crease = tile_noise(res, 24, 24, 3)
    streak = tile_noise(res, 32, 25, 3)
    streak = streak[(np.arange(res) // 6) % res]                        # stretched down the cloth
    pleat = fold(uu, vv) * np.clip((vv - 0.06) / 0.5, 0, 1)
    col = mix(np.tile(rgb(70, 23, 26), (res, res, 1)), rgb(92, 46, 38), (blotch - 0.45) * 2.4)   # sun faded
    col = mix(col, rgb(58, 16, 20), (0.52 - blotch) * 2.6)
    col = col * (1.0 + 0.13 * weave + 0.45 * (slub - 0.5) + 0.35 * (streak - 0.5) + 0.20 * pleat)[..., None]
    hem = np.clip((vv - 0.70) / 0.28 + (blotch - 0.5) * 1.6 + (speck - 0.5) * 0.8, 0, 1)
    col = mix(col, rgb(68, 54, 40), hem * 0.85)
    col = mix(col, rgb(44, 30, 26), np.clip((speck - 0.68) * 6, 0, 1) * 0.6)
    height = 0.00055 * weave + 0.0004 * slub + 0.0050 * (crease - 0.5) + 0.0070 * (streak - 0.5)
    normal = normal_from_height(height, 1.0 / res)
    rough = np.clip(0.93 - 0.10 * (speck - 0.5), 0.8, 1.0)
    return (np.clip(col, 0, 1).astype(np.float32), rough.astype(np.float32), np.zeros_like(rough, np.float32),
            normal.astype(np.float32))


def wire(name, maps, scale=1.0, tint=None, rough_add=0.0, metal=None):
    """Replace a material's node tree; keeps sheen and alpha masking as they were."""
    m = bpy.data.materials[name]
    nt = m.node_tree
    old = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    sheen = (old.inputs["Sheen Weight"].default_value, old.inputs["Sheen Roughness"].default_value,
             tuple(old.inputs["Sheen Tint"].default_value))
    masked = bool(old.inputs["Alpha"].links)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = sheen[:2]
    b.inputs["Sheen Tint"].default_value = sheen[2]
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    if scale != 1.0:
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, 1.0)
        nt.links.new(uv, mp.inputs["Vector"])
        uv = mp.outputs["Vector"]

    def tex(img):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        nt.links.new(uv, n.inputs["Vector"])
        return n

    def math_node(op, a, value):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = True
        nt.links.new(a, n.inputs[0])
        n.inputs[1].default_value = value
        return n.outputs[0]

    base, orm, normal = tex(maps[0]), tex(maps[1]), tex(maps[2])
    colour = base.outputs["Color"]
    if tint:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(colour, mx.inputs["A"])
        colour = mx.outputs["Result"]
    nt.links.new(colour, b.inputs["Base Color"])
    if masked:
        nt.links.new(math_node("GREATER_THAN", base.outputs["Alpha"], 0.5), b.inputs["Alpha"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm.outputs["Color"], sep.inputs["Color"])
    rough = sep.outputs["Green"]
    if rough_add:
        rough = math_node("ADD", rough, rough_add)
    nt.links.new(rough, b.inputs["Roughness"])
    if metal is None:
        nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    else:
        b.inputs["Metallic"].default_value = metal
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(normal.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])


def textures():
    steel = steel_maps()
    imgs = save_maps("knight_steel", *steel)
    wire("Mat_Knight_PlateSteel", imgs, 2.0)
    wire("Mat_Knight_DarkTrimSteel", imgs, 2.5, tint=(0.42, 0.40, 0.38), rough_add=0.10)
    wire("Mat_Knight_ReliefFiligree", imgs, 2.5, tint=(0.95, 0.92, 0.86))
    wire("Mat_Knight_AgedBrass", imgs, 2.5, tint=(0.72, 0.52, 0.26), rough_add=0.10)
    wire("Mat_Knight_EngravedCuirassSteel", worn_engraved("cuirass", steel))
    wire("Mat_Knight_ChestPlateBloodiedSteel", worn_engraved("chest_blood", steel, blood=True))
    wire("Mat_Knight_EngravedPauldronSteel", worn_engraved("pauldron", steel))
    col, rough, metal, normal = cloth_maps()
    for prefix, source, mat in (("knight_cape", "knight_cape_torn_basecolor.png", "Mat_Knight_CapeCrimson"),
                                ("knight_skirt", "knight_skirt_torn_basecolor.png", "Mat_Knight_CrimsonCloth")):
        alpha = fx.read_png(os.path.join(TEX, source))[..., 3]
        if alpha.shape[0] != col.shape[0]:
            alpha = half(alpha)
        wire(mat, save_maps(prefix, col, rough, metal, normal, alpha))
    print("TEXTURES done")


# ====================================================================== scripts 10 and 11, reused
S11 = open(os.path.join(HERE, "11_neck_and_game_clips.py"), encoding="utf-8").read()


def section(start, end, *swaps):
    code = S11[S11.index(start):S11.index(end)]
    for old, new in swaps:
        assert old in code, old
        code = code.replace(old, new)
    return code


WALK = '''def walk_spec(p):
    w = math.tau * p
    c, s = math.cos(w), math.sin(math.tau * (p - 0.05))
    a = ARMS["idle"]
    feet = {side: gait_foot((p + off) % 1, sx, 1.4, 1.0, 0.57, 0.09, 18.0, 55.0, 0.085, 0.8)
            for side, off, sx in (("L", 0.0, 0.118), ("R", 0.5, -0.118))}
    return dict(
        pelvis=(0.028 * s, 0.0, -0.010 - 0.007 * math.cos(2 * math.tau * (p - 0.05))),
        hips=(2.0, -3.5 * s, -7.0 * c), torso=(2.5, 4.5 * s, 12.0 * c), head=(0.0, 2.0), feet=feet,
        arms={"L": dict(a["L"], wrist=vec(a["L"]["wrist"]) + Vector((0, 0.045 * c, 0.012 * math.cos(2 * w)))),
              "R": dict(a["R"], wrist=vec((-0.39, -0.08, 0.95)) + Vector((0, -0.12 * c, 0.02 * c)),
                        blade=(-0.20, -0.87, -0.42 + 0.12 * c))},
        cape=((7.0, 4.0, 2.0, 1.5), 5.5, 2 * w), wind=(0.55 * math.sin(2 * w), 0.55 * math.cos(2 * w)))


'''


def rig_section():
    code = section("# ====================================================================== 2. rig maths",
                   "# ---------------------------------------------------------------- sitting, authored in stages",
                   ("pelvis=(0.007 * math.sin(w), 0.0, -0.016 - 0.002 * math.sin(2 * w))",
                    "pelvis=(0.004 * math.sin(w), 0.0, 0.0002 + 0.0004 * math.sin(2 * w))"),
                   ("cape=((2.0, 1.0, 0.0, 0.0), 1.2, w), wind=(0.22 * math.sin(w), 0.22 * math.cos(w)))",
                    "cape=((3.0, 1.5, 0.5, 0.0), 2.6, w), wind=(0.42 * math.sin(w), 0.42 * math.cos(w)))"),
                   # the cape also swings sideways, each column a little later than the one above
                   ("(X, angles[k] + wave * (0.4 + 0.2 * k) * math.sin(phase - k * 1.1 + i * 0.9)))",
                    "(X, angles[k] + wave * (0.4 + 0.2 * k) * math.sin(phase - k * 1.1 + i * 0.9)),\n"
                    "                      (Y, wave * 0.35 * (0.3 + 0.25 * k) * math.sin(phase - k * 0.8 + 1.7)))"),
                   # v10 already carries the shield grip and has both props on their sockets
                   ("shield_hardware(shield)\nbpy.context.view_layer.update()\n", "for_nothing = None\n"))
    a, b = code.index("for prop, socket_name, rest in"), code.index("# ====================================================================== 4. clips")
    code = code[:a] + code[b:]
    a, b = code.index("def walk_spec(p):"), code.index("def run_spec(p):")
    return code[:a] + WALK + code[b:]


def quantise_glb(path):
    """Morph targets as normalised shorts / bytes (KHR_mesh_quantization) and drop unreferenced data."""
    with open(path, "rb") as fh:
        raw = fh.read()
    size = struct.unpack_from("<I", raw, 12)[0]
    gltf = json.loads(raw[20:20 + size])
    blob = raw[28 + size:]
    views, accessors = gltf["bufferViews"], gltf["accessors"]
    new_blob, new_views, new_acc, view_map, acc_map = bytearray(), [], [], {}, {}

    def add_view(data, **extra):
        new_blob.extend(b"\0" * (-len(new_blob) % 4))
        new_views.append({"buffer": 0, "byteOffset": len(new_blob), "byteLength": len(data), **extra})
        new_blob.extend(data)
        return len(new_views) - 1

    def copy_view(i):
        if i not in view_map:
            v = views[i]
            start = v.get("byteOffset", 0)
            extra = {k: v[k] for k in ("byteStride", "target") if k in v}
            view_map[i] = add_view(blob[start:start + v["byteLength"]], **extra)
        return view_map[i]

    def keep(i):
        if i not in acc_map:
            a = dict(accessors[i])
            if "bufferView" in a:
                a["bufferView"] = copy_view(a["bufferView"])
            assert "sparse" not in a, "sparse accessor outside a morph target"
            new_acc.append(a)
            acc_map[i] = len(new_acc) - 1
        return acc_map[i]

    def floats(i):
        a = accessors[i]
        out = np.zeros((a["count"], 3), np.float32)
        if "bufferView" in a:
            v = views[a["bufferView"]]
            start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
            stride = v.get("byteStride", 12) // 4
            data = np.frombuffer(blob, "<f4", (a["count"] - 1) * stride + 3, start)
            out[:] = data[(np.arange(a["count"])[:, None] * stride + np.arange(3))]
        if "sparse" in a:
            s = a["sparse"]
            kind = {5121: "u1", 5123: "<u2", 5125: "<u4"}[s["indices"]["componentType"]]
            at = views[s["indices"]["bufferView"]].get("byteOffset", 0) + s["indices"].get("byteOffset", 0)
            idx = np.frombuffer(blob, kind, s["count"], at)
            at = views[s["values"]["bufferView"]].get("byteOffset", 0) + s["values"].get("byteOffset", 0)
            out[idx] = np.frombuffer(blob, "<f4", s["count"] * 3, at).reshape(-1, 3)
        return out

    def quantised(i, attribute):
        key = (i, attribute)
        if key not in acc_map:
            values = floats(i)
            short = attribute == "POSITION"
            top, kind, code, stride = (32767, "<i2", 5122, 8) if short else (127, "i1", 5120, 4)
            q = np.round(np.clip(values, -1, 1) * top).astype(kind)
            padded = np.zeros((len(q), 4), kind)
            padded[:, :3] = q
            a = {"bufferView": add_view(padded.tobytes(), byteStride=stride, target=34962), "componentType": code,
                 "normalized": True, "count": len(q), "type": "VEC3"}
            if short:
                a.update(min=q.min(0).tolist(), max=q.max(0).tolist())
            new_acc.append(a)
            acc_map[key] = len(new_acc) - 1
        return acc_map[key]

    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            prim["targets"] = [{k: quantised(v, k) for k, v in t.items()} for t in prim.get("targets", [])]
            if not prim["targets"]:
                del prim["targets"]
            prim["attributes"] = {k: keep(v) for k, v in prim["attributes"].items()}
            if "indices" in prim:
                prim["indices"] = keep(prim["indices"])
            draco = prim.get("extensions", {}).get("KHR_draco_mesh_compression")
            if draco:
                draco["bufferView"] = copy_view(draco["bufferView"])
    for skin in gltf.get("skins", []):
        skin["inverseBindMatrices"] = keep(skin["inverseBindMatrices"])
    for anim in gltf["animations"]:
        for s in anim["samplers"]:
            s["input"], s["output"] = keep(s["input"]), keep(s["output"])
    for image in gltf["images"]:
        image["bufferView"] = copy_view(image["bufferView"])
    gltf["accessors"], gltf["bufferViews"] = new_acc, new_views
    new_blob.extend(b"\0" * (-len(new_blob) % 4))
    gltf["buffers"][0]["byteLength"] = len(new_blob)
    for key in ("extensionsUsed", "extensionsRequired"):
        gltf.setdefault(key, []).append("KHR_mesh_quantization")
    head = json.dumps(gltf, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(new_blob))
                 + struct.pack("<I4s", len(head), b"JSON") + head
                 + struct.pack("<I4s", len(new_blob), b"BIN\0") + new_blob)


# ====================================================================== main
def main():
    global objs, arm, pbs, sc
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ASSET, "blend", "knight_v10.blend"))
    sc = bpy.context.scene
    objs = bpy.data.objects
    arm = objs["Armature_Knight"]
    pbs = arm.pose.bones
    for m in sc.timeline_markers:
        m.camera = None
    sc.render.fps = 30
    cloth_objs = [objs["SM_Knight_Cape"], objs["SM_Knight_WaistCloth"]]

    # clear the clips that are rebuilt below ('Hands' and the old studio clips stay)
    rebuilt = ["Idle", "Walk", "Run", "Attack", "Block", "SitDown", "StandUp", "SitIdle"]
    for owner in [arm] + [c.data.shape_keys for c in cloth_objs]:
        ad = owner.animation_data
        ad.action = None
        for track in list(ad.nla_tracks):
            ad.nla_tracks.remove(track)
    for act in list(bpy.data.actions):
        if act.name.split("__")[0] in rebuilt or "__" in act.name:
            bpy.data.actions.remove(act)
    for pb in pbs:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()
    # 'Hands' keeps its arm track
    hands_track = arm.animation_data.nla_tracks.new()
    hands_track.name = "Hands"
    strip = hands_track.strips.new("Hands", 1, bpy.data.actions["Hands"])
    if not strip.action_slot:
        strip.action_slot = bpy.data.actions["Hands"].slots[0]
    hands_track.mute = True

    shrink_and_close_pauldrons()
    remove_strap_stubs()
    reset_cloth_keys()
    textures()

    ns = dict(bpy=bpy, bmesh=bmesh, np=np, math=math, json=json, os=os, struct=struct, fx=fx, sc=sc, objs=objs,
              arm=arm, pbs=pbs, FPS=30, HERE=HERE, ASSET=ASSET, REPO=REPO, TEX=TEX, Euler=Euler, Matrix=Matrix,
              Quaternion=Quaternion, Vector=Vector, BVHTree=BVHTree, smooth=smooth, ease=ease, GRIP_R=0.017,
              sword=objs["Prop_Sword"], shield=objs["Prop_Shield"])
    exec(rig_section(), ns)
    exec(section("# ---------------------------------------------------------------- sitting, authored in stages",
                 "# ---------------------------------------------------------------- frames of every clip"), ns)
    exec(section("# ---------------------------------------------------------------- frames of every clip",
                 "# ---------------------------------------------------------------- actions + NLA tracks",
                 ("reach = 0.988 *", 'reach = (0.998 if name == "Walk" else 0.988) *')), ns)
    bench(ns)
    exec(section("# ---------------------------------------------------------------- actions + NLA tracks",
                 "# ====================================================================== 5. checks",
                 (' + [f"Sit_{k:03d}" for k in (15, 30, 45, 60, 75, 135)]', " + BENCH_KEYS")), ns)

    exec(section("# ====================================================================== 5. checks",
                 'slide_check("Walk", 1.4, 0.60)'), ns)
    ns["slide_check"]("Walk", 1.4, 0.57)
    ns["slide_check"]("Run", 4.0, 0.30)
    for name in ("Idle", "Walk", "Run", "Attack", "Block", "BenchSit", "BenchIdle", "BenchStand"):
        ns["check"](name)
    for name in ("Walk", "SitDown", "BenchSit", "BenchStand"):
        ns["stretch_check"](name)
    ns["rest_pose"]()

    sc.frame_start, sc.frame_end = 1, 91
    fx.save_blend(os.path.join(ASSET, "blend", "knight_v11.blend"))
    export(ns, cloth_objs)


def bench(ns):
    """BenchSit / BenchIdle / BenchStand. The weapons stay with him: sword point on the ground by his right foot,
    shield standing on edge beside his left thigh. Seat 0.45 m high, 0.35 m behind where he stood."""
    exec(BENCH, ns)


BENCH = '''
SEAT_BACK, SEAT_H = 0.35, 0.45


def bench_channels(seat_z):
    """Seated pose solved with world-space hand targets, returned as the channels solve_sit() reads."""
    spec = idle_spec(0.0)
    spec.pop("breathe")
    spec.update(pelvis=(0.0, SEAT_BACK, seat_z), hips=(-2.0, 0.0, 0.0), torso=(19.0, 0.0, 0.0), head=(0.0, 3.0))
    spec["feet"] = {"L": (Vector((0.135, -0.03, ANKLE_Z)), 0.0), "R": (Vector((-0.135, -0.03, ANKLE_Z)), 0.0)}
    chest = solve(dict(spec)).mat("chest") @ REST["chest"].inverted()
    local, turn = chest.inverted(), chest.to_3x3().inverted()
    wrists = {"L": Vector((0.37, -0.125, 0.845)), "R": Vector((-0.34, 0.02, 0.73))}
    poles = {"L": Vector((0.15, 0.45, -0.88)), "R": Vector((-0.8, 0.7, 0.0))}
    tip = Vector((-0.50, -0.56, 0.015))
    blade = (tip - wrists["R"] - Vector((0, -0.04, -0.05))).normalized()
    spec["arms"] = {"L": dict(wrist=local @ wrists["L"], pole=turn @ poles["L"], face=turn @ Vector((1.0, 0.04, 0.02))),
                    "R": dict(wrist=local @ wrists["R"], pole=turn @ poles["R"], blade=turn @ blade)}
    pose = solve(spec)
    c = {k: Vector(v) for k, v in START.items()}
    c.update(pelvis=Vector(spec["pelvis"]), hips=Vector(spec["hips"]), torso=Vector(spec["torso"]),
             head=Vector((0.0, spec["head"][1], 0.0)), foot_L=spec["feet"]["L"][0], foot_R=spec["feet"]["R"][0],
             pitch=Vector((0.0, 0.0, 7.0)))
    for s in "LR":
        hand = pose.mat(f"hand_{s}")
        c[f"wrist_{s}"] = hand.translation
        c[f"elbow_{s}"] = poles[s]
        c[f"fingers_{s}"] = hand.to_3x3().col[1].copy()
        c[f"palm_{s}"] = hand.to_3x3().col[2].copy()
    return {k: tuple(v) for k, v in c.items()}


def seat_height(pose):
    apply_basis(pose.basis)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    low = 9.0
    for n in ("SM_Knight_ThighCuisse_L", "SM_Knight_ThighCuisse_R", "SM_Knight_Underbody"):
        e = objs[n].evaluated_get(dg)
        me = e.to_mesh()
        low = min([low] + [v.co.z for v in me.vertices if v.co.y > SEAT_BACK - 0.12 and abs(v.co.x) < 0.2])
        e.to_mesh_clear()
    return low


seat_b = -0.38
for _ in range(3):
    ch = bench_channels(seat_b)
    seat_b += SEAT_H + 0.005 - seat_height(solve_sit({k: Vector(v) for k, v in ch.items()}))
BENCHED = bench_channels(seat_b)
apply_basis(solve_sit({k: Vector(v) for k, v in BENCHED.items()}).basis)
bpy.context.view_layer.update()
pts = [shield.matrix_world @ v.co for v in shield.data.vertices]
print("BENCH shield min_z", round(min(v.z for v in pts), 3), "max_y at plank height", round(max(v.y for v in pts if 0.38 < v.z < 0.47), 3),
      "(bench front edge", SEAT_BACK - 0.206, ")")
apply_basis(solve_sit({k: Vector(v) for k, v in BENCHED.items()}).basis)
bpy.context.view_layer.update()
print("BENCH arm", [round(x, 3) for n in ("upperarm_L", "forearm_L", "hand_L") for x in pbs[n].head])
print("BENCH pelvis_z", round(0.945 + seat_b, 3))


def between(t, **body_channels):
    """A transition key: hands eased between standing and seated, body as given."""
    out = {}
    for k in START:
        if k.startswith(("wrist_", "fingers_", "palm_", "elbow_", "grip_")):
            out[k] = tuple(Vector(START[k]).lerp(Vector(BENCHED[k]), t))
    out.update(body_channels)
    return out


def lifted(row, dz):
    for k in ("wrist_L", "wrist_R"):
        row[k] = (row[k][0], row[k][1], row[k][2] + dz)
    return row


BENCH_LEN, RISE_LEN = 1.7, 1.6
BENCH_SIT = timeline_of([
    (0.00, START),
    (0.50, lifted(between(0.35, pelvis=(0, 0.09, -0.085), hips=(16, 0, 0), torso=(20, 0, 0), head=(0, 9, 0)), 0.03)),
    (1.05, lifted(between(0.80, pelvis=(0, 0.29, seat_b + 0.075), hips=(10, 0, 0), torso=(25, 0, 0),
                          head=(0, 8, 0), pitch=(0, 0, 6)), 0.03)),
    (BENCH_LEN, BENCHED),
])
BENCH_RISE = timeline_of([
    (0.00, BENCHED),
    (0.50, lifted(between(0.85, pelvis=(0, 0.30, seat_b + 0.035), hips=(15, 0, 0), torso=(27, 0, 0),
                          head=(0, 2, 0), pitch=(0, 0, 6)), 0.04)),
    (1.00, lifted(between(0.40, pelvis=(0, 0.09, -0.10), hips=(14, 0, 0), torso=(18, 0, 0), head=(0, 5, 0)), 0.03)),
    (RISE_LEN, START),
])


def bench_idle_pose(p):
    w = math.tau * p
    c = {k: Vector(v) for k, v in BENCHED.items()}
    c["head"] = Vector((16.0 * math.sin(w) + 5.0 * math.sin(2 * w), 3.0 + 2.5 * math.sin(2 * w + 0.6), 0))
    c["torso"] = c["torso"] + Vector((0.6 * math.sin(w), 0, 1.5 * math.sin(w - 0.5)))
    return solve_sit(c, breathe=-1.6 * math.sin(2 * w)).basis


n_sit, n_rise, n_rest = frame_count(BENCH_LEN), frame_count(RISE_LEN), frame_count(5.0)
CLIPS["BenchSit"] = dict(poses=[sit_pose(BENCH_SIT, i / (n_sit - 1) * BENCH_LEN) for i in range(n_sit)])
CLIPS["BenchIdle"] = dict(poses=[bench_idle_pose((i / (n_rest - 1)) % 1.0) for i in range(n_rest)])
CLIPS["BenchStand"] = dict(poses=[sit_pose(BENCH_RISE, i / (n_rise - 1) * RISE_LEN) for i in range(n_rise)])
for i in range(n_sit):                       # ease out of / into Idle and BenchIdle exactly
    t = i / (n_sit - 1) * BENCH_LEN
    if t < 0.3:
        CLIPS["BenchSit"]["poses"][i] = mix_basis(IDLE0, CLIPS["BenchSit"]["poses"][i], ease(t / 0.3))
    if t > BENCH_LEN - 0.25:
        CLIPS["BenchSit"]["poses"][i] = mix_basis(CLIPS["BenchSit"]["poses"][i], CLIPS["BenchIdle"]["poses"][0],
                                                  ease((t - BENCH_LEN + 0.25) / 0.25))
for i in range(n_rise):
    t = i / (n_rise - 1) * RISE_LEN
    if t < 0.25:
        CLIPS["BenchStand"]["poses"][i] = mix_basis(CLIPS["BenchIdle"]["poses"][0], CLIPS["BenchStand"]["poses"][i],
                                                    ease(t / 0.25))
    if t > RISE_LEN - 0.35:
        CLIPS["BenchStand"]["poses"][i] = mix_basis(CLIPS["BenchStand"]["poses"][i], IDLE0,
                                                    ease((t - RISE_LEN + 0.35) / 0.35))


class BenchCloth:
    """Mixin: the bench is a box the cloth rests on or falls behind; no tree, no flat bark."""

    def collide(self, caps):
        super().collide(caps)
        x, free = self.x, ~self.pin
        front, back, top = SEAT_BACK - 0.206, SEAT_BACK + 0.215, SEAT_H + 0.008
        inside = free & (x[:, 2] < top) & (x[:, 2] > 0.37) & (x[:, 1] > front) & (x[:, 1] < back) & (np.abs(x[:, 0]) < 0.8)
        behind = inside & (x[:, 1] > SEAT_BACK + 0.02)
        x[behind, 1] = back
        x[inside & ~behind, 2] = top
        self.prev[inside] = x[inside]                         # no bounce: a push is not a velocity


sim["TRUNK_Y"] = 100.0
seat_cloths = [type("BenchCape", (BenchCloth, Cape), {})(cloth_objs[0]),
               type("BenchSkirt", (BenchCloth, sim["Cloth"]), {})(cloth_objs[1])]
SIT_KEYS = [f"BSit_{f:03d}" for f in (14, 24, 34, 44, n_sit)]
RISE_KEYS = [f"BUp_{f:03d}" for f in (12, 22, 32)]


def bench_sim(basis, snapshot=None):
    apply_basis(basis)
    bpy.context.view_layer.update()
    caps = [(np.array(pbs[b].head, np.float64), np.array(pbs[b].tail, np.float64), ra, rb)
            for b, ra, rb in sim["CAPSULES"]]
    lap = [(np.array(pbs["thigh_L"].head, np.float64) + np.array(pbs["thigh_R"].head, np.float64)) / 2,
           (np.array(pbs["shin_L"].head, np.float64) + np.array(pbs["shin_R"].head, np.float64)) / 2, 0.10, 0.085]
    for c in seat_cloths:
        target, mats = c.skinned()
        # the front panel drapes over the lap instead of being wrung out between the thighs
        c.step(target, caps if "Cape" in c.obj.name else caps + [tuple(lap)])
        if snapshot:
            pos = c.mesh_positions()
            h = np.c_[pos, np.ones(len(pos))]
            drapes[(c.obj.name, snapshot)] = np.linalg.solve(mats, h[..., None])[:, :3, 0]


sit_at = {int(k[5:]): k for k in SIT_KEYS[:-1]}
for f in range(1, n_sit + 40):
    bench_sim(CLIPS["BenchSit"]["poses"][min(f, n_sit) - 1], SIT_KEYS[-1] if f == n_sit + 39 else sit_at.get(f))
for f in range(1, n_rise + 1):
    bench_sim(CLIPS["BenchStand"]["poses"][f - 1], f"BUp_{f:03d}" if f"BUp_{f:03d}" in RISE_KEYS else None)
for c in seat_cloths:
    for key in SIT_KEYS + RISE_KEYS:
        sim["add_key"](c.obj, key, drapes[(c.obj.name, key)])
    print("BENCH CLOTH", c.obj.name, "simulated")

sit_points = [(1, None)] + [(int(k[5:]), k) for k in SIT_KEYS]
rise_points = [(1, SIT_KEYS[-1])] + [(int(k[4:]), k) for k in RISE_KEYS] + [(n_rise, None)]
CLIPS["BenchSit"]["shapes"] = [morph_at(sit_points, i + 1) for i in range(n_sit)]
CLIPS["BenchStand"]["shapes"] = [morph_at(rise_points, i + 1) for i in range(n_rise)]
CLIPS["BenchIdle"]["shapes"] = [{SIT_KEYS[-1]: 1.0} for _ in range(n_rest)]
BENCH_KEYS = SIT_KEYS + RISE_KEYS
'''


def export(ns, cloth_objs):
    """Game file: everything below happens in memory, v11.blend keeps the separate full-detail meshes."""
    cape, waist = cloth_objs
    body = [o for o in objs if o.type == "MESH" and o.name.startswith("SM_Knight") and o not in cloth_objs]
    sword, shield = objs["Prop_Sword"], objs["Prop_Shield"]
    ratios = {"Neck": 0.16, "ArmingCollar": 0.30, "Prop_Sword": 0.36, "Prop_Shield": 0.36, "Underbody": 0.8,
              "ChainmailSuit": 1.0, "HelmetShell": 0.8, "Visor": 0.8, "HelmetPadding": 0.6}
    for o in body + [sword, shield]:
        ratio = next((r for k, r in ratios.items() if k in o.name), 0.56)
        o.hide_set(False)
        fx.select([o])
        for mod in [m for m in o.modifiers if m.type != "ARMATURE"]:
            o.modifiers.remove(mod)
        if ratio < 1:
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if o.data.uv_layers and o.data.uv_layers[0].name != "UVMap":
            o.data.uv_layers[0].name = "UVMap"

    # one skinned mesh: the exporter then writes one primitive per material
    fx.select(body)
    bpy.context.view_layer.objects.active = objs["SM_Knight_ChestPlate"]
    bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = merged.data.name = "SM_Knight_Body"

    # contact shading where plates meet, stored per vertex
    hidden = [o for o in objs if o.type == "MESH" and o is not merged]
    state = [(o, o.hide_render) for o in hidden]
    for o in hidden:
        o.hide_render = True
    fx.gpu(64)
    if not sc.world:
        sc.world = bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 0.07
    ao = merged.data.color_attributes.new("AO", "FLOAT_COLOR", "POINT")
    merged.data.color_attributes.active_color = ao
    fx.select([merged])
    sc.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="AO")
    sc.render.bake.target = "IMAGE_TEXTURES"
    ao = merged.data.color_attributes["AO"]
    values = np.empty(len(ao.data) * 4, np.float32)
    ao.data.foreach_get("color", values)
    values = values.reshape(-1, 4)
    values[:, :3] = 0.42 + 0.58 * np.clip(values[:, :3] * 1.15, 0, 1)
    values[:, 3] = 1.0
    ao.data.foreach_set("color", values.ravel())
    print("AO mean", round(float(values[:, 0].mean()), 3))
    for o, was in state:
        o.hide_render = was

    owners = [arm] + [c.data.shape_keys for c in cloth_objs]
    sockets = [o for o in objs if o.type == "EMPTY" and o.name.startswith("Socket_")]
    game = [arm, merged, cape, waist, sword, shield] + sockets
    sizes = {"chainmail": 512, "skin": 512, "leather": 512, "linen": 256, "sword_orm": 512, "sword_normal": 512,
             "shield_orm": 512, "shield_normal": 512, "tabard_orm": 512, "tabard_normal": 512,
             "cape_orm": 256, "skirt_orm": 256, "skirt_normal": 512}
    used = {n.image for o in game if o.type == "MESH" for s in o.material_slots
            for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    for img in used:
        limit = next((v for k, v in sizes.items() if k in img.name), 1024)
        if max(img.size) > limit:
            img.scale(limit, limit)

    out = os.path.join(REPO, "simulation", "assets", "knight.glb")
    fx.select(game)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_apply=False,
                              export_tangents=False, export_image_format="WEBP", export_image_quality=80,
                              export_vertex_color="ACTIVE", export_draco_mesh_compression_enable=True,
                              export_draco_mesh_compression_level=6, export_animations=True,
                              export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_morph=True,
                              export_morph_normal=True, export_morph_tangent=False, export_def_bones=True)
    bake = dict(ns)
    exec(S11[S11.index("def bake_morphs"):S11.index("export = [arm] + body_meshes")], bake)
    bake["bake_morphs"](out)
    quantise_glb(out)
    with open(os.path.join(REPO, "simulation", "assets", "knight.json"), "w") as fh:
        json.dump({"walkSpeed": 1.4, "runSpeed": 4.0, "sitDownHandoff": ns["SIT_HANDOFF"],
                   "standUpHandoff": ns["UP_HANDOFF"], "sitBackDistance": ns["SIT_BACK"],
                   "benchSeatBack": 0.35}, fh)
    print("EXPORTED", round(os.path.getsize(out) / 1e6, 2), "MB")


try:
    main()
    print("DONE")
except Exception:
    traceback.print_exc(file=LOG)
