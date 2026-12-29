"""Shared helpers for the model fix scripts: bake, texel rasteriser, 3D blood, export, render."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gpu(samples=64):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU"
    except Exception as e:  # CPU still renders, only slower
        print("GPU unavailable:", e)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    return sc


def select(objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


# ---------------------------------------------------------------- image IO
def read_png(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4).copy()


def save_png(path, arr, srgb):
    """arr: (H, W, 3|4) in file space, row 0 = v 0. Returns the loaded image."""
    h, w, c = arr.shape
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :c] = np.clip(arr, 0, 1)
    name = os.path.basename(path)
    old = bpy.data.images.get(name)
    img = bpy.data.images.new(name + ".new", w, h, alpha=True)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    if old:  # keep every material that used the previous version wired up
        old.user_remap(img)
        bpy.data.images.remove(old)
    img.name = name
    return img


# ---------------------------------------------------------------- baking
def bake_pbr(objs, res=2048):
    """Bake whatever drives each material's Principled inputs into image arrays."""
    sc = bpy.context.scene
    gpu(8)
    sc.render.bake.margin = 8
    mats = list({s.material for o in objs for s in o.material_slots if s.material})
    select(objs)

    def bake(kind, socket=None, samples=8, srgb=False):
        img = bpy.data.images.new("bake_tmp", res, res, alpha=False)
        img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
        undo = []
        for m in mats:
            nt = m.node_tree
            target = nt.nodes.new("ShaderNodeTexImage")
            target.image = img
            for n in nt.nodes:
                n.select = False
            target.select = True
            nt.nodes.active = target
            temp = [target]
            if socket:
                bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
                em = nt.nodes.new("ShaderNodeEmission")
                temp.append(em)
                inp = bsdf.inputs[socket]
                if inp.links:
                    nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
                else:
                    v = inp.default_value
                    em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                nt.links.new(em.outputs[0], out.inputs["Surface"])
                undo.append((nt, temp, bsdf, out))
            else:
                undo.append((nt, temp, None, None))
        sc.cycles.samples = samples
        bpy.ops.object.bake(type="EMIT" if socket else kind)
        a = np.empty(res * res * 4, np.float32)
        img.pixels.foreach_get(a)
        for nt, temp, bsdf, out in undo:
            for n in temp:
                nt.nodes.remove(n)
            if bsdf:
                nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        bpy.data.images.remove(img)
        return a.reshape(res, res, 4)[..., :3].copy()

    return {
        "base": bake("EMIT", "Base Color", srgb=True),
        "rough": bake("EMIT", "Roughness")[..., 0],
        "metal": bake("EMIT", "Metallic")[..., 0],
        "normal": bake("NORMAL", samples=8),
        "ao": bake("AO", samples=32)[..., 0],
    }


# ---------------------------------------------------------------- texel positions
def raster(objs, res=2048, mat_names=None, min_uv_area=2e-7, keep=None):
    """Per-texel object-space position and normal for the UV atlas of objs."""
    pos = np.zeros((res, res, 3), np.float32)
    nrm = np.zeros((res, res, 3), np.float32)
    mask = np.zeros((res, res), bool)
    owner = np.full((res, res), -1, np.int16)
    for oi, o in enumerate(objs):
        me = o.data
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        mw = o.matrix_world
        normals = me.corner_normals
        for t in me.loop_triangles:
            if mat_names and o.material_slots[t.material_index].material.name not in mat_names:
                continue
            if keep and not keep(me.polygons[t.polygon_index].center):  # for faces sharing UV space
                continue
            u = np.array([uv[i].uv for i in t.loops], np.float32) * res - 0.5
            d = (u[1, 1] - u[2, 1]) * (u[0, 0] - u[2, 0]) + (u[2, 0] - u[1, 0]) * (u[0, 1] - u[2, 1])
            if abs(d) < min_uv_area * res * res:
                continue
            x0, y0 = np.clip(np.floor(u.min(0)).astype(int) - 1, 0, res - 1)
            x1, y1 = np.clip(np.ceil(u.max(0)).astype(int) + 1, 0, res - 1)
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            l0 = ((u[1, 1] - u[2, 1]) * (xs - u[2, 0]) + (u[2, 0] - u[1, 0]) * (ys - u[2, 1])) / d
            l1 = ((u[2, 1] - u[0, 1]) * (xs - u[2, 0]) + (u[0, 0] - u[2, 0]) * (ys - u[2, 1])) / d
            l2 = 1 - l0 - l1
            eps = 1.5 / math.sqrt(abs(d))  # about one texel of padding
            inside = (l0 >= -eps) & (l1 >= -eps) & (l2 >= -eps)
            inside &= ~mask[ys, xs] | ((l0 >= 0) & (l1 >= 0) & (l2 >= 0))
            if not inside.any():
                continue
            yy, xx = ys[inside], xs[inside]
            w = np.stack([l0[inside], l1[inside], l2[inside]], 1).astype(np.float32)
            p = np.array([mw @ me.vertices[me.loops[i].vertex_index].co for i in t.loops], np.float32)
            n = np.array([mw.to_3x3() @ normals[i].vector for i in t.loops], np.float32)
            pos[yy, xx] = w @ p
            nrm[yy, xx] = w @ n
            mask[yy, xx] = True
            owner[yy, xx] = oi
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-9
    return pos, nrm, mask, owner


# ---------------------------------------------------------------- procedural noise + blood
def _hash(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 1274126177 + seed * 1442695041) & 0x7FFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0x7FFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise3(p, scale, seed=0, octaves=4):
    out = np.zeros(p.shape[:-1], np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        q = p * scale * (2 ** o)
        i = np.floor(q).astype(np.int64)
        f = (q - i).astype(np.float32)
        f = f * f * (3 - 2 * f)
        v = 0.0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = ((f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1])
                         * (f[..., 2] if dz else 1 - f[..., 2]))
                    v = v + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed + o)
        out += amp * v
        total += amp
        amp *= 0.55
    return out / total


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blood(pos, nrm, mask, splashes, seed=7, drop=0.0026, smear_amount=0.75):
    """Splatter with drips in 3D. splash = (centre, facing, slash_dir, radius, droplets).
    Returns coverage in 0..1. Droplets are thrown along slash_dir; drips run down -Z."""
    rng = np.random.default_rng(seed)
    cover = np.zeros(mask.shape, np.float32)
    idx = np.nonzero(mask)
    P, N = pos[idx], nrm[idx]
    warp = np.stack([noise3(P, 70, seed + k, 3) - 0.5 for k in range(3)], 1)
    Pw = P + warp * 0.016  # ragged edges
    grain = noise3(P, 240, seed + 9, 3)
    for centre, facing, slash, radius, count in splashes:
        c = np.array(centre, np.float32)
        f = np.array(facing, np.float32) / np.linalg.norm(facing)
        s = np.array(slash, np.float32) / np.linalg.norm(slash)
        near = np.nonzero((np.linalg.norm(P - c, axis=1) < radius * 2.6) & (N @ f > 0.05))[0]
        if not len(near):
            continue
        Q = Pw[near]
        local = np.zeros(len(near), np.float32)
        side = np.cross(f, s)
        for k in range(count):
            along = rng.normal(0, radius * 0.75)
            across = rng.normal(0, radius * 0.22) * (1 + abs(along) / radius)
            d = c + s * along + side * across
            r = min(drop * (1 - rng.random()) ** -0.5, radius * 0.22)
            v = Q - d
            v = v - np.outer(v @ f, f) * 0.8          # ignore surface depth
            a = v @ s
            stretch = 1.0 + rng.random() * 2.2        # streaks along the swing
            dist = np.sqrt(np.maximum((v * v).sum(1) - a * a, 0) + (a / stretch) ** 2)
            local = np.maximum(local, (1 - smooth(r * 0.7, r * 1.15, dist)) * (0.7 + 0.3 * rng.random()))
            if r > 0.0065 and rng.random() < 0.55:    # drip
                length = rng.uniform(0.025, 0.11)
                down = np.clip(d[2] - Q[:, 2], 0, length)
                dx = v[:, 0] - (noise3(Q, 45, seed + k, 2) - 0.5) * 0.006
                dy = v[:, 1]
                width = r * 0.42 * (1 - 0.6 * down / length)
                run = (d[2] - Q[:, 2] > 0) & (d[2] - Q[:, 2] < length)
                thread = (1 - smooth(width * 0.6, width * 1.1, np.sqrt(dx * dx + dy * dy))) * run
                bead = 1 - smooth(r * 0.35, r * 0.6, np.linalg.norm(v + np.array([0, 0, length]), axis=1))
                local = np.maximum(local, np.maximum(thread * 0.9, bead))
        smear = smooth(0.55, 0.72, noise3(Q, 26, seed + 31, 4))
        smear *= 1 - smooth(radius * 0.25, radius * 0.95, np.linalg.norm(Q - c, axis=1))
        local = np.maximum(local, smear * smear_amount)
        mist = smooth(0.70, 0.76, noise3(Q, 300, seed + 57, 2))
        mist *= 1 - smooth(radius * 0.5, radius * 1.9, np.linalg.norm(Q - c, axis=1))
        local = np.maximum(local, mist * 0.6)
        # uneven thickness: dried blood pools, thins and flakes
        local *= (0.45 + 1.0 * noise3(Q, 85, seed + 71, 3)) * (0.82 + 0.3 * grain[near])
        cur = cover[idx[0][near], idx[1][near]]
        cover[idx[0][near], idx[1][near]] = np.maximum(cur, np.clip(local, 0, 1))
    return cover


def paint_blood(base, rough, metal, cover):
    """Dried blood: thin edges stay see-through and rusty, thick centres go near black-red."""
    thin = np.array([0.20, 0.028, 0.014], np.float32)
    thick = np.array([0.100, 0.004, 0.005], np.float32)
    t = smooth(0.35, 0.95, cover)[..., None]
    col = thin * (1 - t) + thick * t
    a = smooth(0.04, 0.7, cover)[..., None] * 0.95
    base = base * (1 - a) + col * a
    a1 = a[..., 0]
    rough = rough * (1 - a1) + (0.52 - 0.24 * t[..., 0]) * a1
    metal = metal * (1 - np.clip(a1 * 1.15, 0, 1))
    return base, rough, metal


# ---------------------------------------------------------------- export material / glb
def pbr_material(name, base, orm, normal, alpha=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])

    def tex(img):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        return n

    tb, to, tn = tex(base), tex(orm), tex(normal)
    nt.links.new(tb.outputs["Color"], b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    group = bpy.data.node_groups.get("glTF Material Output")
    if not group:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    occ = nt.nodes.new("ShaderNodeGroup")
    occ.node_tree = group
    nt.links.new(sep.outputs["Red"], occ.inputs["Occlusion"])
    if alpha:
        cut = nt.nodes.new("ShaderNodeMath")
        cut.operation = "GREATER_THAN"
        cut.inputs[1].default_value = 0.5
        nt.links.new(tb.outputs["Alpha"], cut.inputs[0])
        nt.links.new(cut.outputs[0], b.inputs["Alpha"])
    return m


def save_set(tex_dir, prefix, base, rough, metal, normal, ao):
    orm = np.stack([ao, rough, metal], -1)
    imgs = (save_png(os.path.join(tex_dir, f"{prefix}_basecolor.png"), base, True),
            save_png(os.path.join(tex_dir, f"{prefix}_orm.png"), orm, False),
            save_png(os.path.join(tex_dir, f"{prefix}_normal.png"), normal, False))
    return imgs


def export_glb(path, objs, **kw):
    select(objs)
    args = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=False,
                export_tangents=True, export_image_format="WEBP", export_image_quality=92)
    args.update(kw)
    bpy.ops.export_scene.gltf(**args)
    bpy.ops.export_scene.gltf(**{**args, "filepath": path.replace(".glb", "_draco.glb"),
                                 "export_draco_mesh_compression_enable": True})


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    if os.path.exists(path + "1"):
        os.remove(path + "1")


# ---------------------------------------------------------------- rendering
def camera(name, loc, target, lens):
    sc = bpy.context.scene
    c = bpy.data.cameras.new(name)
    c.lens = lens
    o = bpy.data.objects.new(name, c)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def render(path, cam, res=(900, 900), samples=48):
    sc = gpu(samples)
    old = sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath
    bound = [(m, m.camera) for m in sc.timeline_markers]
    for m, _ in bound:  # markers would override the camera we were given
        m.camera = None
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = old
    for m, c in bound:
        m.camera = c
    print("RENDER", path)


def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in objs:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        m.calc_loop_triangles()
        n += len(m.loop_triangles)
        e.to_mesh_clear()
    return n
