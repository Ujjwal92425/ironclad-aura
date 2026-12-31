"""Shared helpers for the town nature / prop build scripts (Blender 5.x, background mode)."""
import math
import sys
import traceback

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:]


def run(main, log_path):
    """No stdout comes back from blender-launcher, so everything goes into a log file."""
    lines = []
    def log(*a):
        lines.append(' '.join(str(x) for x in a))
        open(log_path, 'w').write('\n'.join(lines) + '\n')
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        main(log)
        log('OK')
    except Exception:
        log(traceback.format_exc())


def image(path, size=None, data=False):
    im = bpy.data.images.load(path)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    if size and max(im.size) > size:
        k = size / max(im.size)
        im.scale(int(im.size[0] * k), int(im.size[1] * k))
    im.pack()
    return im


def material(name, color=None, normal=None, rough=0.9, metal=0.0, alpha=False, tint=None, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if color:
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = color
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if alpha:
            nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    if tint:
        if color:   # glTF exports this as baseColorFactor x texture
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            mix.inputs['B'].default_value = (*tint, 1)
            nt.links.new(tex.outputs['Color'], mix.inputs['A'])
            nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
        else:
            bsdf.inputs['Base Color'].default_value = (*tint, 1)
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = normal
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(t.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*emit[0], 1)
        bsdf.inputs['Emission Strength'].default_value = emit[1]
    return m


class Mesh:
    """Accumulates faces with per-corner UVs, per-vertex normal override and colour, several materials."""

    def __init__(self):
        self.v, self.f, self.uv, self.mi, self.mats, self.n, self.c, self.smooth = [], [], [], [], [], {}, {}, []

    def vert(self, p, normal=None, shade=None):
        self.v.append(Vector(p))
        i = len(self.v) - 1
        if normal is not None:
            self.n[i] = Vector(normal).normalized()
        if shade is not None:
            self.c[i] = shade
        return i

    def face(self, ids, uvs, mat, smooth=True):
        if mat not in self.mats:
            self.mats.append(mat)
        self.f.append(ids); self.uv.append(uvs); self.mi.append(self.mats.index(mat)); self.smooth.append(smooth)

    def tube(self, pts, radii, sides, mat, uscale=2.0, vscale=0.5, cap=False, shade=1.0):
        pts = [Vector(p) for p in pts]
        rings, v, side = [], 0.0, None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.orthogonal().normalized()
            side = (side - d * side.dot(d)).normalized()
            other = d.cross(side)
            if i:
                v += (p - pts[i - 1]).length
            ring = []
            for s in range(sides + 1):
                a = s / sides * math.tau
                ring.append(self.vert(p + (side * math.cos(a) + other * math.sin(a)) * radii[i], shade=(shade,) * 3))
            rings.append((ring, v * vscale))
        for (a, va), (b, vb) in zip(rings, rings[1:]):
            for s in range(sides):
                u0, u1 = s / sides * uscale, (s + 1) / sides * uscale
                self.face((a[s], a[s + 1], b[s + 1], b[s]), ((u0, va), (u1, va), (u1, vb), (u0, vb)), mat)
        if cap:
            for ring, order in ((rings[-1][0], 1), (rings[0][0], -1)):
                ids = ring[:sides][::order]
                self.face(tuple(ids), [(0.5 + 0.5 * math.cos(k / sides * math.tau),
                                        0.5 + 0.5 * math.sin(k / sides * math.tau)) for k in range(sides)], mat, False)

    def box(self, c, size, mat, rot=None, scale_uv=1.0, taper=1.0):
        """Box with cube-projected (tiling, metre-scale) UVs. rot is a mathutils Matrix 3x3."""
        c = Vector(c); hx, hy, hz = (s / 2 for s in size)
        corners = []
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    k = taper if z > 0 else 1.0
                    p = Vector((x * hx * k, y * hy * k, z * hz))
                    corners.append(c + (rot @ p if rot else p))
        faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
        axes = ((1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1))
        for f, (a, b) in zip(faces, axes):
            ids = [self.vert(corners[i]) for i in f]
            # the plank texture's grain runs along v: turn it down the longer side of each face.
            # Stone keeps u horizontal so its courses stay level.
            if mat.name.startswith('M_Wood') and size[a] > size[b]:
                a, b = b, a
            uvs = []
            for i in f:
                bits = ((i >> 2) & 1, (i >> 1) & 1, i & 1)
                uvs.append((bits[a] * size[a] * scale_uv, bits[b] * size[b] * scale_uv))
            self.face(tuple(ids), uvs, mat, False)

    def build(self, name, collection=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        uvl = me.uv_layers.new(name='UVMap')
        for poly, uvs in zip(me.polygons, self.uv):
            poly.material_index = self.mi[poly.index]
            poly.use_smooth = self.smooth[poly.index]
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
        for m in self.mats:
            me.materials.append(m)
        if self.c:
            col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i in range(len(self.v)):
                col.data[i].color = (*self.c.get(i, (1, 1, 1)), 1)
            me.color_attributes.active_color = col
        me.update()
        if self.n:
            normals = [self.n.get(i, me.vertices[i].normal.copy()) for i in range(len(self.v))]
            me.normals_split_custom_set_from_vertices(normals)
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def export(path, objects, log, quality=78, colors='ACTIVE'):
    for o in bpy.context.scene.objects:
        o.select_set(o in objects)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
        export_image_format='WEBP', export_image_quality=quality, export_vertex_color=colors,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_texcoord_quantization=12,
        export_animations=False, export_cameras=False, export_lights=False)
    for o in objects:
        log(f'  {o.name}: {tris(o)} tris')
    import os
    log(f'exported {path}: {os.path.getsize(path) / 1e6:.2f} MB')


def weld(ob, dist=0.002):
    """Scans come split along UV seams, which stops the decimator far above its target."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(ob.data); bm.free()


def decimate(ob, target):
    n = tris(ob)
    if n > target:
        mod = ob.modifiers.new('dec', 'DECIMATE')
        mod.ratio = target / n
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def import_gltf(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:   # bake the node transform into the mesh, drop the importer's empties
        mw = o.matrix_world.copy()
        o.parent = None
        o.data.transform(mw)
        o.matrix_world.identity()
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
    return meshes


def ground_origin(ob, centre=False):
    """Move geometry so the origin is at the middle of the footprint (or the middle of the volume)."""
    pts = [v.co for v in ob.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid = (lo + hi) / 2
    if not centre:
        mid.z = lo.z
    ob.data.transform(__import__('mathutils').Matrix.Translation(-mid))
    return hi - lo
