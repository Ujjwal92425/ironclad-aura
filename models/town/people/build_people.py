"""Builds assets/town/people.glb: 8 MPFB2 (CC0) townspeople in period clothes, shared clips, tools.

blender --background --factory-startup --python build_people.py -- <mhassets> <tex> <ual.gltf> <out.glb> <log> [only]
  mhassets: unpacked MakeHuman CC0 system assets;  tex: output of textures.py
  ual.gltf: Quaternius Universal Animation Library (CC0)
"""
import math
import os
import random
import sys
import traceback

import addon_utils
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils import noise

ARGS = sys.argv[sys.argv.index('--') + 1:]
MH, TEX, UAL, OUT, LOG = ARGS[:5]
ONLY = ARGS[5] if len(ARGS) > 5 else ''
log_file = open(LOG, 'w')


def log(*a):
    log_file.write(' '.join(str(x) for x in a) + '\n')
    log_file.flush()


def lin(hexcol):
    """sRGB hex to linear rgb."""
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- materials
MATS = {}


def material(name, tex=None, normal=None, rough=0.8, metal=0.0, alpha=False, colour=None, vcol=True):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if colour:
        bsdf.inputs['Base Color'].default_value = (*colour, 1)
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(TEX, tex + '.png'), check_existing=True)
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
        if alpha:
            nt.links.new(t.outputs['Alpha'], bsdf.inputs['Alpha'])
    if normal:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(TEX, normal + '.png'), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        n = nt.nodes.new('ShaderNodeNormalMap')
        n.inputs['Strength'].default_value = 0.8
        nt.links.new(t.outputs['Color'], n.inputs['Color'])
        nt.links.new(n.outputs['Normal'], bsdf.inputs['Normal'])
    MATS[name] = m
    return m


def cloth():
    return material('Cloth', 'cloth', 'cloth_n', rough=0.92)


def leather():
    return material('Leather', 'leather', 'leather_n', rough=0.62)


def set_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0


def paint(obj, colour, dirt=0.0):
    """Vertex colour = dye, with grime toward the ground and soft mottling so cloth never looks flat."""
    me = obj.data
    if 'Col' in me.color_attributes:
        me.color_attributes.remove(me.color_attributes['Col'])
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        p = v.co
        k = 1.0
        if dirt:
            k *= 1 - dirt * (1 - smooth(0.05, 0.55, p.z))
            k *= 1 + 0.16 * dirt / 0.4 * noise.noise(p * 7.0)
            k *= 1 + 0.07 * noise.noise(p * 31.0)
        attr.data[i].color = (colour[0] * k, colour[1] * k, colour[2] * k, 1)
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = me.color_attributes.active_color_index


def box_uv(obj, metres=0.4):
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            u, v = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
            uv.data[li].uv = (u / metres, v / metres)


# ---------------------------------------------------------------- mesh helpers
def new_object(name, verts, faces, weights, rig):
    """verts: list of Vector; weights: list of {bone: w}."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    groups = {}
    for i, w in enumerate(weights):
        total = sum(w.values()) or 1
        for bone, val in w.items():
            if val / total < 0.001:
                continue
            g = groups.get(bone) or groups.setdefault(bone, ob.vertex_groups.new(name=bone))
            g.add([i], val / total, 'REPLACE')
    for p in me.polygons:
        p.use_smooth = True
    bind(ob, rig)
    return ob


def bind(ob, rig):
    ob.parent = rig
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    ob.modifiers.new('Armature', 'ARMATURE').object = rig


def dominant(ob, bones):
    names = {g.index: g.name for g in ob.vertex_groups}
    out = []
    for v in ob.data.vertices:
        best, bw = None, 0.0
        for g in v.groups:
            n = names[g.group]
            if n in bones and g.weight > bw:
                best, bw = n, g.weight
        out.append(best)
    return out


def members(ob, group):
    gi = ob.vertex_groups[group].index
    return {v.index for v in ob.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)}


def extract(src, name, face_ids, rig):
    ob = src.copy()
    ob.data = src.data.copy()
    ob.name = name
    bpy.context.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in face_ids], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True
    bind(ob, rig)
    return ob


def inflate(ob, offset, iterations=6, wrinkle=0.0):
    """Relax the skin-tight shape (no muscle detail showing through), then push it back outside the body."""
    me = ob.data
    orig = [v.co.copy() for v in me.vertices]
    normals = [v.normal.copy() for v in me.vertices]
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    free = [v for v in bm.verts if not v.is_boundary]
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm, verts=free, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(me)
    bm.free()
    for i, v in enumerate(me.vertices):
        d = (v.co - orig[i]).dot(normals[i])
        off = offset(orig[i]) if callable(offset) else offset
        w = wrinkle * noise.noise(Vector((orig[i].x * 22, orig[i].y * 22, orig[i].z * 48)))
        v.co += normals[i] * (max(0.0, off - d) + w)
    me.update()


# ---------------------------------------------------------------- body
TORSO = {'pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'}
ARMS = {'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r'}
LEGS = {'thigh_l', 'thigh_r', 'calf_l', 'calf_r'}
FINGERS = {f'{f}_0{i}_{s}' for f in ('index', 'middle', 'ring', 'pinky', 'thumb') for i in (1, 2, 3) for s in 'lr'}
HANDS = {'hand_l', 'hand_r'} | FINGERS


class Body:
    def __init__(self, spec, index):
        from bl_ext.user_default.mpfb.services.humanservice import HumanService
        from bl_ext.user_default.mpfb.services.targetservice import TargetService
        self.spec, self.i = spec, index
        d = TargetService.get_default_macro_info_dict()
        for k in ('gender', 'age', 'muscle', 'weight', 'height', 'proportions'):
            if k in spec:
                d[k] = spec[k]
        d['race'] = spec['race']
        base = HumanService.create_human(macro_detail_dict=d, feet_on_ground=True, scale=0.1)
        bake_shapes(base)
        rig = HumanService.add_builtin_rig(base, 'game_engine')
        self.base, self.rig = base, rig
        assets = {}

        def asset(key, rel, kind):
            if not rel:
                return
            before = set(bpy.data.objects)
            HumanService.add_mhclo_asset(os.path.join(MH, rel), base, asset_type=kind, subdiv_levels=0,
                                         material_type='NONE')
            assets[key] = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]

        asset('eyes', 'eyes/low-poly/low-poly.mhclo', 'Eyes')
        asset('brows', f"eyebrows/{spec['brow']}/{spec['brow']}.mhclo", 'Eyebrows')
        asset('lash', 'eyelashes/eyelashes01/eyelashes01.mhclo', 'Eyelashes')
        if spec.get('hair'):
            style = spec['hair'][0]
            asset('hair', f'hair/{style}/{style}.mhclo', 'Hair')
        asset('shoes', 'clothes/shoes01/shoes01.mhclo', 'Clothes')
        for o in assets.values():
            for k in list(o.data.shape_keys.key_blocks) if o.data.shape_keys else []:
                o.shape_key_remove(k)
        self.assets = assets
        straighten_legs(rig, [base, *assets.values()])

        bones = {b.name for b in rig.data.bones}
        self.dom = dominant(base, bones)
        self.head_z = rig.data.bones['head'].head_local.z
        self.waist = rig.data.bones['pelvis'].head_local.z + 0.09
        co = [v.co for v in base.data.vertices]
        body = members(base, 'body')
        self.body_faces = [p for p in base.data.polygons if all(v in body for v in p.vertices)]
        self.body_verts = sorted(body)
        tights = members(base, 'helper-tights')
        self.tight_faces = [p for p in base.data.polygons if all(v in tights for v in p.vertices)]
        self.co = co
        eyes = assets['eyes'].data.vertices
        self.eye_z = sum(v.co.z for v in eyes) / len(eyes)
        head = [co[i] for i in self.body_verts if self.dom[i] == 'head']
        self.top = max(p.z for p in head)
        near = [p for p in head if abs(p.z - (self.eye_z + 0.05)) < 0.02]
        self.cy = (max(p.y for p in near) + min(p.y for p in near)) / 2
        self.rx = max(abs(p.x) for p in near)
        self.ry = (max(p.y for p in near) - min(p.y for p in near)) / 2
        self.parts = []

    def add(self, ob, mat, colour=(1, 1, 1), dirt=0.0, uv=True):
        set_material(ob, mat)
        paint(ob, colour, dirt)
        if uv:
            box_uv(ob)
        self.parts.append(ob)
        return ob

    def faces_where(self, faces, test, every=True):
        fn = all if every else any
        return {p.index for p in faces if fn(test(v) for v in p.vertices)}

    # -------- skin
    def skin(self):
        neck_z = self.rig.data.bones['neck_01'].head_local.z
        rolled = self.spec.get('sleeve') == 'rolled'

        def keep(v):
            b, p = self.dom[v], self.co[v]
            if b in ('head', 'neck_01') or b in HANDS:
                return True
            if b in ('spine_03', 'clavicle_l', 'clavicle_r') and p.z > neck_z - 0.11 and abs(p.x) < 0.12:
                return True
            return rolled and b in ('lowerarm_l', 'lowerarm_r') and self.forearm_t(p) > 0.2

        ob = extract(self.base, 'skin', self.faces_where(self.body_faces, keep, every=False), self.rig)
        mat = material(f"Skin_{self.i}", 'skin_' + self.spec['skin'], rough=0.58, vcol=False)
        if self.spec.get('beard'):
            stubble(self, ob, mat, self.spec['beard'])
        self.skin_obj = self.add(ob, mat, uv=False)

    def forearm_t(self, p):
        b = self.rig.data.bones['lowerarm_l' if p.x > 0 else 'lowerarm_r']
        d = b.tail_local - b.head_local
        return (p - b.head_local).dot(d) / d.length_squared

    # -------- upper garment
    def torso(self, colour, offset=0.016, dirt=0.25, relax=6):
        rolled = self.spec.get('sleeve') == 'rolled'

        def keep(v):
            b, p = self.dom[v], self.co[v]
            if b in ('lowerarm_l', 'lowerarm_r'):
                return not rolled or self.forearm_t(p) < 0.3
            if b in ('upperarm_l', 'upperarm_r'):
                return True
            return (b in TORSO or b in LEGS) and p.z > self.waist - 0.07

        ob = extract(self.base, 'torso', self.faces_where(self.tight_faces, keep), self.rig)
        # sleeves hang looser toward the wrist
        inflate(ob, lambda p: offset + (0.014 * smooth(0.0, 0.9, self.forearm_t(p)) if abs(p.x) > 0.24 else 0),
                iterations=relax, wrinkle=0.005)
        return self.add(ob, cloth(), colour, dirt)

    def hose(self, colour, top):
        def keep(v):
            b, p = self.dom[v], self.co[v]
            return (b in LEGS or b == 'pelvis' or b == 'foot_l' or b == 'foot_r') and 0.09 < p.z < top  # higher up it would only poke through the tunic

        ob = extract(self.base, 'hose', self.faces_where(self.tight_faces, keep), self.rig)
        inflate(ob, 0.007, 3, wrinkle=0.003)
        return self.add(ob, cloth(), colour, 0.35)

    # -------- skirts and tunic skirts: our own drape so it fits every body
    def ring_radius(self, z, a, slab=0.035):
        d = Vector((math.sin(a), -math.cos(a)))
        best = 0.0
        for i in self.body_verts:
            p = self.co[i]
            if abs(p.z - z) < slab and self.dom[i] not in ARMS and self.dom[i] not in HANDS:
                best = max(best, p.x * d.x + (p.y - self.hip_y) * d.y)
        return best

    def drape(self, hem, flare, pleat, ofs=0.032, seg=48, rows=15):
        """Returns grid[row][seg] of points from the waist down to the hem."""
        hips = [self.co[i] for i in self.body_verts if abs(self.co[i].z - self.waist + 0.12) < 0.04
                and self.dom[i] not in ARMS and self.dom[i] not in HANDS]
        self.hip_y = (max(p.y for p in hips) + min(p.y for p in hips)) / 2
        grid, prev = [], [0.0] * seg
        self.folds = []
        for r in range(rows):
            t = r / (rows - 1)
            z = self.waist + 0.02 + (hem - self.waist - 0.02) * t
            ring = []
            for s in range(seg):
                a = 2 * math.pi * s / seg
                need = self.ring_radius(z, a) + ofs if z > self.waist - 0.3 else 0
                rad = max(need, prev[s] + (flare / (rows - 1) if r else 0))
                prev[s] = rad
                wave = pleat * (t ** 0.7) * (math.sin(a * 11 + self.i) + 0.5 * math.sin(a * 17 + 2 * self.i))
                rr = rad + wave + 0.004 * noise.noise(Vector((a * 3, z * 9, self.i)))
                self.folds.append(wave / max(pleat, 1e-4))
                ring.append(Vector((math.sin(a) * rr, self.hip_y - math.cos(a) * rr, z)))
            grid.append(ring)
        for _ in range(2):  # soften the hip contour
            grid = [[(g[s] * 2 + g[s - 1] + g[(s + 1) % seg]) / 4 for s in range(seg)] for g in grid]
        return grid

    def cloth_weights(self, p):
        depth = self.waist - p.z
        leg = 0.95 * smooth(0.0, 0.24, depth)
        left = smooth(-0.11, 0.11, p.x)  # +x is the character's left
        knee = self.rig.data.bones['calf_l'].head_local.z
        low = 0.6 * (1 - smooth(knee - 0.14, knee + 0.1, p.z))  # a long hem swings less than the shin
        return {'pelvis': 1 - leg, 'thigh_l': leg * left * (1 - low), 'thigh_r': leg * (1 - left) * (1 - low),
                'calf_l': leg * left * low, 'calf_r': leg * (1 - left) * low}

    def grid_object(self, name, grid, weights, closed=True):
        seg = len(grid[0])
        verts = [p for ring in grid for p in ring]
        faces = []
        for r in range(len(grid) - 1):
            for s in range(seg if closed else seg - 1):
                a, b = r * seg + s, r * seg + (s + 1) % seg
                faces.append((a, a + seg, b + seg, b))  # outward
        return new_object(name, verts, faces, [weights(p) for p in verts], self.rig)

    def skirt(self, colour, hem, flare=0.1, pleat=0.008, dirt=0.4):
        grid = self.drape(hem, flare, pleat)
        self.skirt_grid = grid
        ob = self.add(self.grid_object('skirt', grid, self.cloth_weights), cloth(), colour, dirt)
        for d, fold in zip(ob.data.color_attributes['Col'].data, self.folds):  # shade the folds
            k = 1 + 0.16 * max(-1.3, min(1.3, fold))
            d.color = (d.color[0] * k, d.color[1] * k, d.color[2] * k, 1)
        return ob

    def belt(self, colour=lin('3b2a1e')):
        top = self.skirt_grid[0]
        c = Vector((0, self.hip_y, 0))
        out = lambda p, z, k: Vector((p.x, p.y, z)) + (Vector((p.x, p.y - c.y, 0)).normalized() * k)
        rings = [[out(p, self.waist + z, k) for p in top] for z, k in ((0.035, 0.008), (0.025, 0.016),
                                                                       (-0.02, 0.016), (-0.03, 0.008))]
        ob = self.grid_object('belt', rings, lambda p: {'pelvis': 0.6, 'spine_01': 0.4})
        self.add(ob, leather(), colour)

    def apron(self, colour, mat, hem, bib=False):
        seg = len(self.skirt_grid[0])
        half = int(seg * 0.17)
        cols = [s % seg for s in range(-half, half + 1)]
        rows = []
        for ring in self.skirt_grid:
            if ring[0].z < hem:
                break
            rows.append([ring[s] + Vector((ring[s].x, ring[s].y - self.hip_y, 0)).normalized() * 0.014 for s in cols])
        self.add(self.grid_object('apron', rows, self.cloth_weights, closed=False), mat, colour, 0.3)
        if bib:
            def keep(v):
                p = self.co[v]
                return (self.dom[v] in TORSO and self.waist - 0.05 < p.z < self.waist + 0.33 and abs(p.x) < 0.14
                        and p.y < self.hip_y - 0.03)

            ob = extract(self.base, 'bib', self.faces_where(self.tight_faces, keep), self.rig)
            inflate(ob, 0.032, 6)
            self.add(ob, mat, colour, 0.3)

    def capelet(self, colour, low=0.2):
        neck_z = self.rig.data.bones['neck_01'].head_local.z

        def keep(v):
            p, b = self.co[v], self.dom[v]
            hem = neck_z - low + 0.025 * noise.noise(p * 9)
            return b in TORSO | ARMS | {'neck_01'} and p.z > hem and abs(p.x) < 0.3

        ob = extract(self.base, 'capelet', self.faces_where(self.tight_faces, keep), self.rig)
        inflate(ob, 0.036, 8, wrinkle=0.006)
        return self.add(ob, cloth(), colour, 0.2)

    # -------- heads
    def coif(self, colour, wimple=False):
        def keep(v):
            p = self.co[v]
            if self.dom[v] not in ('head', 'neck_01'):
                return False
            front = self.cy - p.y
            z = p.z - self.eye_z
            return (z > 0.052 or (front < 0.012 and z > -0.035) or (front < -0.035 and z > -0.085)
                    or (wimple and abs(p.x) > 0.062 and front < 0.045 and z > -0.12))

        ob = extract(self.base, 'coif', self.faces_where(self.body_faces, keep), self.rig)
        inflate(ob, 0.011, 2)
        return self.add(ob, cloth(), colour, 0.0)

    def veil(self, colour, length=0.3):
        seg, rows = 22, 9
        grid = []
        top = self.eye_z + 0.085
        for r in range(rows):
            t = r / (rows - 1)
            z = top - t * (top - self.head_z + length)
            ring = []
            for s in range(seg):
                a = math.radians(78 + (360 - 156) * s / (seg - 1))
                flare = 0.016 + 0.07 * t ** 1.5 + 0.008 * t * math.sin(a * 9)
                shrink = math.sqrt(max(0.05, 1 - (max(0, z - self.eye_z - 0.02) / (self.top - self.eye_z + 0.0)) ** 2))
                ring.append(Vector((math.sin(a) * (self.rx * shrink + flare),
                                    self.cy - math.cos(a) * (self.ry * shrink + flare), z)))
            grid.append(ring)

        def w(p):
            low = 1 - smooth(self.head_z - 0.16, self.head_z + 0.01, p.z)
            return {'head': 1 - low, 'spine_03': low}

        return self.add(self.grid_object('veil', grid, w, closed=False), cloth(), colour, 0.0)

    def hat(self, colour, brim=0.02, height=0.03, droop=0.0, base=0.055, name='cap'):
        seg = 28
        z0 = self.eye_z + base
        crown = self.top - z0 + height
        profile = [(brim + 0.012, -droop), (brim * 0.55 + 0.012, -droop * 0.3), (0.012, 0.0), (0.013, crown * 0.3),
                   (-0.004, crown * 0.66), (-0.03, crown * 0.9), (-0.065, crown), (-0.095, crown * 1.02)]
        grid = []
        for extra, dz in reversed(profile):
            ring = []
            for s in range(seg):
                a = 2 * math.pi * s / seg
                rx, ry = max(0.004, self.rx + extra), max(0.004, self.ry + extra)
                wob = 1 + 0.02 * noise.noise(Vector((a * 2, dz * 30, self.i)))
                ring.append(Vector((math.sin(a) * rx * wob, self.cy - math.cos(a) * ry * wob, z0 + dz)))
            grid.append(ring)
        ob = self.grid_object(name, grid, lambda p: {'head': 1})
        self.add(ob, cloth(), colour, 0.0)
        if 'hair' in self.assets:  # hair must not poke through the crown
            h = self.assets['hair']
            bm = bmesh.new()
            bm.from_mesh(h.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > z0 + 0.012], context='VERTS')
            bm.to_mesh(h.data)
            bm.free()
        return ob

    def face_assets(self):
        s = self.spec
        a = self.assets
        for key, mat in (('eyes', material('Eye_' + s['eyes'], 'eye_' + s['eyes'], rough=0.15, alpha=True)),
                         ('brows', material('Brow_' + s['brow'], s['brow'], alpha=True)),
                         ('lash', material('Lash', 'lash', alpha=True))):
            bind(a[key], self.rig)
            self.add(a[key], mat, uv=False)
        if 'hair' in a:
            style, colour = s['hair']
            bind(a['hair'], self.rig)
            self.add(a['hair'], material(f'Hair_{style}_{colour}', f'hair_{style}_{colour}', rough=0.6, alpha=True), uv=False)
        sh = a['shoes']
        bm = bmesh.new()  # the asset has socks; keep only the ankle boot
        bm.from_mesh(sh.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.135], context='VERTS')
        bm.to_mesh(sh.data)
        bm.free()
        bind(sh, self.rig)
        inflate(sh, 0.003, 1)
        self.add(sh, leather(), lin(s.get('shoe', '4a3324')), 0.3)

    def finish(self):
        bpy.data.objects.remove(self.base)
        a = self.assets
        for ob, ratio in ((self.skin_obj, 0.62), (a['shoes'], 0.36), (a.get('hair'), 0.55)):
            if ob:
                decimate(ob, ratio)
        log('parts', [(o.name.split('.')[0], sum(len(p.vertices) - 2 for p in o.data.polygons)) for o in self.parts])
        bpy.ops.object.select_all(action='DESELECT')
        for o in self.parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = f'Person{self.i}'
        keep = {b.name for b in self.rig.data.bones}
        for g in list(ob.vertex_groups):
            if g.name not in keep:
                ob.vertex_groups.remove(g)
        bpy.ops.object.vertex_group_limit_total(limit=4)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        bind(ob, self.rig)
        self.rig.name = f'Rig{self.i}'
        ob.data.calc_loop_triangles()
        log('person', self.i, self.spec['name'], 'tris', len(ob.data.loop_triangles),
            'height', round(self.top, 3), 'mats', [m.name for m in ob.data.materials])


def bake_shapes(ob):
    if not ob.data.shape_keys:
        return
    key = ob.shape_key_add(name='baked', from_mix=True)
    co = [d.co.copy() for d in key.data]
    for k in list(ob.data.shape_keys.key_blocks)[::-1]:
        ob.shape_key_remove(k)
    for v, c in zip(ob.data.vertices, co):
        v.co = c


def decimate(ob, ratio):
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new('thin', 'DECIMATE')
    mod.ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def straighten_legs(rig, meshes):
    """MakeHuman rests with feet apart; bring the legs under the hips so skirts and gait fit."""
    bpy.context.view_layer.objects.active = rig
    for side in ('l', 'r'):
        thigh, foot = rig.data.bones['thigh_' + side], rig.data.bones['foot_' + side]
        d = foot.head_local - thigh.head_local
        ang = math.atan2(d.x, -d.z) * 0.8
        for name, a in (('thigh_' + side, ang), ('foot_' + side, -ang)):
            pb = rig.pose.bones[name]
            m = rig.data.bones[name].matrix_local.to_quaternion()
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = m.inverted() @ Quaternion((0, 1, 0), a) @ m
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        hidden = [m for m in o.modifiers if m.type != 'ARMATURE']
        for m in hidden:
            o.modifiers.remove(m)
        if not any(m.type == 'ARMATURE' for m in o.modifiers):
            o.modifiers.new('Armature', 'ARMATURE').object = rig
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        ev = o.evaluated_get(dg)
        co = [v.co.copy() for v in ev.data.vertices]
        for v, c in zip(o.data.vertices, co):
            v.co = c
        o.data.update()
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    low = min(v.co.z for v in meshes[-1].data.vertices)  # shoes are last
    log('sole height', round(low, 3))


def stubble(body, skin_obj, mat, colour):
    """Paint a short beard into this person's skin map, from 3D position to UV."""
    img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE').copy()
    img.name = f'beard_{body.i}'
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    mask = np.zeros((h, w), np.float32)
    me = skin_obj.data
    uv = me.uv_layers.active.data

    def weight(p):
        front = body.cy - p.y
        z = p.z - body.eye_z
        lip = math.hypot(p.x / 0.03, (z + 0.072) / 0.009)
        return (1 - smooth(-0.064, -0.042, z)) * smooth(0.0, 0.035, front) \
            * smooth(-0.175, -0.15, z) * smooth(0.8, 1.5, lip)

    for poly in me.polygons:
        ids = list(poly.loop_indices)
        for k in range(1, len(ids) - 1):
            tri = (ids[0], ids[k], ids[k + 1])
            ws = [weight(me.vertices[me.loops[i].vertex_index].co) for i in tri]
            if max(ws) <= 0:
                continue
            t = np.array([[uv[i].uv.x * w, uv[i].uv.y * h] for i in tri])
            x0, y0 = np.floor(t.min(0)).astype(int)
            x1, y1 = np.ceil(t.max(0)).astype(int)
            xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, w)), np.arange(max(y0, 0), min(y1 + 1, h)))
            d = (t[1][1] - t[2][1]) * (t[0][0] - t[2][0]) + (t[2][0] - t[1][0]) * (t[0][1] - t[2][1])
            if abs(d) < 1e-9 or xs.size == 0:
                continue
            l0 = ((t[1][1] - t[2][1]) * (xs - t[2][0]) + (t[2][0] - t[1][0]) * (ys - t[2][1])) / d
            l1 = ((t[2][1] - t[0][1]) * (xs - t[2][0]) + (t[0][0] - t[2][0]) * (ys - t[2][1])) / d
            l2 = 1 - l0 - l1
            inside = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
            val = l0 * ws[0] + l1 * ws[1] + l2 * ws[2]
            mask[ys[inside], xs[inside]] = np.maximum(mask[ys[inside], xs[inside]], np.clip(val[inside], 0, 1))
    rng = np.random.default_rng(body.i)
    grain = rng.random((h, w), dtype=np.float32)
    grain = (grain + np.roll(grain, 1, 0)) / 2
    a = np.clip(mask * (0.45 + 0.75 * grain), 0, 0.93)[..., None]
    srgb = np.array([int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
    px[..., :3] = px[..., :3] * (1 - a) + srgb * a
    img.pixels = px.ravel()
    img.pack()
    next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE').image = img


# ---------------------------------------------------------------- outfits
def dress_man(b, c):
    b.skin()
    b.torso(lin(c['tunic']))
    b.hose(lin(c['hose']), c.get('hem', 0.52) + 0.2)
    b.skirt(lin(c['tunic']), c.get('hem', 0.52), flare=c.get('flare', 0.07), pleat=0.011, dirt=0.3)
    b.belt()


def smith(b):
    dress_man(b, {'tunic': '6b6256', 'hose': '43372b'})
    b.apron(lin('6a4a30'), leather(), 0.42, bib=True)


def merchant(b):
    dress_man(b, {'tunic': '6e2f2a', 'hose': '35302c', 'hem': 0.28, 'flare': 0.11})
    b.capelet(lin('33404a'), 0.17)
    b.hat(lin('2f3a2c'), brim=0.035, height=0.05)


def villager_youth(b):
    dress_man(b, {'tunic': '5d6b43', 'hose': '6e5a40'})
    b.capelet(lin('7a3d2c'), 0.2)


def carrier(b):
    dress_man(b, {'tunic': 'a08a62', 'hose': '4d5560'})
    b.hat(lin('c2a86a'), brim=0.13, height=0.035, droop=0.028, base=0.062, name='straw')


def elder(b):
    dress_man(b, {'tunic': '4c5a6b', 'hose': '4a4238', 'hem': 0.4})
    b.capelet(lin('8d8270'), 0.24)
    b.hat(lin('5a4230'), brim=0.025, height=0.025)


def woman(b, dress, over, head, apron_colour=None, head_colour='d8d0bc'):
    b.skin()
    b.torso(lin(dress), offset=0.013, dirt=0.15, relax=12)
    b.skirt(lin(dress), 0.075, flare=0.11, pleat=0.02)
    b.belt(lin(over))
    if apron_colour:
        b.apron(lin(apron_colour), cloth(), 0.3)
    if head == 'veil':
        b.coif(lin(head_colour))
        b.veil(lin(head_colour))
    elif head == 'wimple':
        b.coif(lin(head_colour), wimple=True)
        b.veil(lin(head_colour), length=0.2)


WHITE = {'asian': 0.02, 'caucasian': 0.96, 'african': 0.02}
BODIES = [
    dict(name='smith', gender=1.0, age=0.6, muscle=0.92, weight=0.62, race=WHITE, skin='middleage_caucasian_male',
         hair=('short04', 'brown'), brow='eyebrow006', eyes='brown', sleeve='rolled', beard='3a2a1e', outfit=smith),
    dict(name='merchant', gender=1.0, age=0.76, muscle=0.4, weight=0.82, race=WHITE, skin='old_caucasian_male',
         hair=('short02', 'grey'), brow='eyebrow001', eyes='blue', beard='8d867c', outfit=merchant, shoe='2a1d16'),
    dict(name='youth', gender=1.0, age=0.5, muscle=0.55, weight=0.42, race=WHITE, skin='young_caucasian_male',
         hair=('short01', 'brown'), brow='eyebrow006', eyes='green', outfit=villager_youth),
    dict(name='carrier', gender=1.0, age=0.54, muscle=0.75, weight=0.5,
         race={'asian': 0.03, 'caucasian': 0.05, 'african': 0.92}, skin='young_african_male', sleeve='rolled',
         hair=('short04', 'dark'), brow='eyebrow006', eyes='brown', outfit=carrier),
    dict(name='woman', gender=0.0, age=0.52, muscle=0.45, weight=0.48, race=WHITE, skin='young_caucasian_female',
         hair=None, brow='eyebrow001', eyes='blue',
         outfit=lambda b: woman(b, '4d6276', '6b4a2f', 'veil', 'd6cbb0')),
    dict(name='matron', gender=0.0, age=0.74, muscle=0.4, weight=0.68, race=WHITE, skin='old_caucasian_female',
         hair=None, brow='eyebrow001', eyes='brown',
         outfit=lambda b: woman(b, '6d4b36', '33261c', 'wimple', '9d9480', 'cfc6b0')),
    dict(name='maid', gender=0.0, age=0.48, muscle=0.45, weight=0.45,
         race={'asian': 0.75, 'caucasian': 0.22, 'african': 0.03}, skin='young_asian_female',
         hair=('long01', 'brown'), brow='eyebrow001', eyes='brown',
         outfit=lambda b: woman(b, '8a4a36', '3b2a1e', None)),
    dict(name='elder', gender=1.0, age=0.84, muscle=0.35, weight=0.52, race=WHITE, skin='old_caucasian_male',
         hair=('short02', 'grey'), brow='eyebrow001', eyes='blue', beard='b5afa4', outfit=elder),
]


# ---------------------------------------------------------------- animation
MAP = {'pelvis': 'DEF-hips', 'spine_01': 'DEF-spine.001', 'spine_02': 'DEF-spine.002', 'spine_03': 'DEF-spine.003',
       'neck_01': 'DEF-neck', 'head': 'DEF-head'}
for s, S in (('l', 'L'), ('r', 'R')):
    MAP.update({f'clavicle_{s}': f'DEF-shoulder.{S}', f'upperarm_{s}': f'DEF-upper_arm.{S}',
                f'lowerarm_{s}': f'DEF-forearm.{S}', f'hand_{s}': f'DEF-hand.{S}', f'thigh_{s}': f'DEF-thigh.{S}',
                f'calf_{s}': f'DEF-shin.{S}', f'foot_{s}': f'DEF-foot.{S}', f'ball_{s}': f'DEF-toe.{S}',
                f'thumb_01_{s}': f'DEF-thumb.01.{S}', f'thumb_02_{s}': f'DEF-thumb.02.{S}',
                f'thumb_03_{s}': f'DEF-thumb.03.{S}'})
    for f in ('index', 'middle', 'ring', 'pinky'):
        for i in (1, 2, 3):
            MAP[f'{f}_0{i}_{s}'] = f'DEF-f_{f}.0{i}.{S}'
# limbs copy the source direction; the rest copies only the change from rest
ALIGN = {f'{b}_{s}': c.format(s=s) for s in 'lr' for b, c in (
    ('upperarm', 'lowerarm_{s}'), ('lowerarm', 'hand_{s}'), ('hand', 'middle_01_{s}'), ('thigh', 'calf_{s}'),
    ('calf', 'foot_{s}'))}
for s in 'lr':
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        ALIGN[f'{f}_01_{s}'] = f'{f}_02_{s}'
        ALIGN[f'{f}_02_{s}'] = f'{f}_03_{s}'


class Retarget:
    def __init__(self, rig):
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=UAL)
        new = [o for o in bpy.data.objects if o not in before]
        self.src = next(o for o in new if o.type == 'ARMATURE')
        self.extra = new
        self.actions = [a for a in bpy.data.actions if a not in acts]
        log('actions', [a.name for a in self.actions][:60])
        self.rig = rig
        bones = rig.data.bones
        self.order = []

        def walk(b):
            self.order.append(b.name)
            for c in b.children:
                walk(c)

        walk(bones['Root'])
        self.rest = {b.name: b.matrix_local.to_quaternion() for b in bones}
        self.head = {b.name: b.head_local.copy() for b in bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in bones}
        mw = self.src.matrix_world
        sb = self.src.data.bones
        self.src_rest = {n: (mw @ sb[s].matrix_local).to_quaternion() for n, s in MAP.items()}
        self.src_head = {n: mw @ sb[s].head_local for n, s in MAP.items()}
        self.ratio = self.head['pelvis'].z / self.src_head['pelvis'].z
        log('leg ratio', round(self.ratio, 3))
        self.corr = {}
        for n, child in ALIGN.items():
            sd = self.src_head[child] - self.src_head[n]
            td = self.head[child] - self.head[n]
            self.corr[n] = td.rotation_difference(sd)
        for s in 'lr':  # fingertips follow their knuckle
            for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
                self.corr[f'{f}_03_{s}'] = self.corr[f'{f}_02_{s}']

    def action(self, name):
        return next(a for a in self.actions if a.name == name or a.name.startswith(name + '_'))

    def sample(self, name):
        """List of poses {bone: world quat}, plus 'pos' = pelvis position, one per 30 fps frame."""
        act = self.action(name)
        ad = self.src.animation_data or self.src.animation_data_create()
        for t in ad.nla_tracks:
            t.mute = True
        ad.action = act
        if act.slots:
            ad.action_slot = act.slots[0]
        a, b = (int(round(x)) for x in act.frame_range)
        frames = []
        for f in range(a, b + 1):
            bpy.context.scene.frame_set(f)
            mw = self.src.matrix_world
            pose = {}
            for n in self.order:
                p = self.parent[n]
                if n in MAP:
                    m = mw @ self.src.pose.bones[MAP[n]].matrix
                    delta = m.to_quaternion() @ self.src_rest[n].inverted()
                    pose[n] = delta @ self.corr.get(n, Quaternion()) @ self.rest[n]
                else:
                    pose[n] = (pose[p] @ self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n].copy()
            hips = (mw @ self.src.pose.bones['DEF-hips'].matrix).translation
            pose['pos'] = self.head['pelvis'] + (hips - self.src_head['pelvis']) * self.ratio
            frames.append(pose)
        log('clip', name, len(frames), 'frames')
        return frames

    # ---- forward kinematics and two-bone IK on sampled poses
    def fk(self, pose, name):
        chain = []
        n = name
        while n != 'pelvis':
            chain.append(n)
            n = self.parent[n]
        pos, at = pose['pos'].copy(), 'pelvis'
        for c in reversed(chain):
            pos += pose[at] @ (self.rest[at].inverted() @ (self.head[c] - self.head[at]))
            at = c
        return pos

    def descendants(self, name):
        out = [name]
        for n in self.order:
            if self.parent[n] in out:
                out.append(n)
        return out

    def turn(self, pose, name, q):
        for n in self.descendants(name):
            pose[n] = q @ pose[n]

    def ik(self, pose, upper, lower, end, target, pole):
        root = self.fk(pose, upper)
        mid, tip = self.fk(pose, lower), self.fk(pose, end)
        a, b = (mid - root).length, (tip - mid).length
        to = target - root
        d = max(abs(a - b) + 1e-3, min(to.length, a + b - 1e-3))
        to.normalize()
        x = (a * a - b * b + d * d) / (2 * d)
        side = pole - root
        side = (side - to * side.dot(to)).normalized()
        elbow = root + to * x + side * math.sqrt(max(0.0, a * a - x * x))
        self.turn(pose, upper, (mid - root).rotation_difference(elbow - root))
        mid, tip = self.fk(pose, lower), self.fk(pose, end)
        self.turn(pose, lower, (tip - mid).rotation_difference(root + to * d - mid))

    def point(self, pose, bone, child, direction):
        d = self.fk(pose, child) - self.fk(pose, bone)
        self.turn(pose, bone, d.rotation_difference(Vector(direction)))

    # ---- keyframes
    def write(self, clip, frames):
        rig = self.rig
        ad = rig.animation_data or rig.animation_data_create()
        act = bpy.data.actions.new('P_' + clip)
        ad.action = act
        last = {}
        for f, pose in enumerate(frames):
            for n in self.order:
                p = self.parent[n]
                rel = (self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n]
                q = rel.inverted() @ (pose[p].inverted() @ pose[n] if p else pose[n])
                if n in last:
                    q.make_compatible(last[n])
                last[n] = q
                pb = rig.pose.bones[n]
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = q
                pb.keyframe_insert('rotation_quaternion', frame=f)
                if n == 'pelvis':
                    pb.location = rig.data.bones[n].matrix_local.inverted() @ pose['pos']
                    pb.keyframe_insert('location', frame=f)
        ad.action = None
        track = ad.nla_tracks.new()
        track.name = clip
        track.strips.new(clip, 0, act).name = clip
        track.mute = True
        for pb in rig.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)

    # ---- clips
    def stand(self):
        """The rest pose, upright, as a starting point for hand-built motion."""
        pose = {n: q.copy() for n, q in self.rest.items()}
        pose['pos'] = self.head['pelvis'].copy()
        return pose

    def gait(self, cycle=1.1, speed=1.2, frames=33):
        """A townsperson's walk built from gait timing: heel strike, flat foot, heel-off, toe-off, swing.
        The stance foot moves back at exactly `speed`, so it never skates."""
        ankle0 = self.head['foot_l']
        ball0 = self.head['ball_l']
        heel = Vector((0, 0.055, -ankle0.z))  # from the ankle to the ground under the heel
        ball = Vector((0, ball0.y - ankle0.y, -ankle0.z + 0.0))
        stance, travel = 0.62, speed * cycle * 0.62
        y0 = -travel * 0.5

        def pitched(a):  # +a lifts the toes
            return Matrix.Rotation(-a, 3, 'X')

        def foot(s):
            """Ankle offset from its rest place and foot pitch at phase s of that leg."""
            if s < stance:
                y = y0 + speed * cycle * s
                if s < 0.1:  # roll down off the heel
                    a = 0.34 * (1 - smooth(0.0, 0.1, s))
                    pivot = heel
                elif s < 0.4:
                    a, pivot = 0.0, heel
                else:  # heel rises over the ball of the foot
                    a = -0.75 * smooth(0.4, stance, s) ** 1.4
                    pivot = ball
                return Vector((0, y, 0)) + pivot - pitched(a) @ pivot, a
            u = (s - stance) / (1 - stance)
            p0, a0 = foot(stance - 1e-6)
            p1, a1 = foot(0.0)
            m = speed * cycle * (1 - stance)  # leave and land at ground speed
            h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
            h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
            y = h00 * p0.y + h10 * m + h01 * p1.y + h11 * m
            z = p0.z + (p1.z - p0.z) * smooth(0, 1, u) + 0.055 * math.sin(math.pi * u) ** 1.5
            a = a0 + (a1 - a0) * smooth(0.0, 0.85, u)
            return Vector((0, y, z)), a

        out = []
        for i in range(frames + 1):
            ph = (i % frames) / frames
            pose = self.stand()
            legs = {'l': foot(ph), 'r': foot((ph + 0.5) % 1)}
            goal = {side: Vector((sx * 0.085, ankle0.y, ankle0.z)) + legs[side][0] for side, sx in (('l', 1), ('r', -1))}
            sway = 0.022 * math.sin(2 * math.pi * ph)  # over the standing leg
            bob = -0.028 + 0.016 * math.cos(4 * math.pi * (ph - 0.3))
            pose['pos'] = self.head['pelvis'] + Vector((sway, 0, bob))
            twist = 0.07 * math.cos(2 * math.pi * ph)
            self.turn(pose, 'pelvis', Quaternion((0, 0, 1), -twist))
            for side in 'lr':
                hip = self.fk(pose, f'thigh_{side}')
                leg = (self.head[f'calf_{side}'] - self.head[f'thigh_{side}']).length \
                    + (self.head[f'foot_{side}'] - self.head[f'calf_{side}']).length
                g = goal[side]
                reach = g.z + math.sqrt(max(0.0, (leg * 0.999) ** 2 - (hip.x - g.x) ** 2 - (hip.y - g.y) ** 2))
                if reach < hip.z:  # the hips sink just enough for the far foot to reach
                    pose['pos'].z -= min(hip.z - reach, 0.035)
            self.turn(pose, 'spine_01', Quaternion((0, 0, 1), twist))
            self.lean(pose, 0.035, twist * 0.9)
            self.turn(pose, 'neck_01', Quaternion((0, 0, 1), -twist * 0.9) @ Quaternion((1, 0, 0), -0.02))
            for side, sx in (('l', 1), ('r', -1)):
                g = goal[side]
                self.ik(pose, f'thigh_{side}', f'calf_{side}', f'foot_{side}', g, g + Vector((sx * 0.02, -1.2, 0.5)))
                a = legs[side][1]
                q = Quaternion((0, 0, 1), sx * 0.08) @ Quaternion((1, 0, 0), -a) @ self.rest[f'foot_{side}']
                self.turn(pose, f'foot_{side}', q @ pose[f'foot_{side}'].inverted())
                s = ph if side == 'l' else (ph + 0.5) % 1
                if a < 0 and s < stance + 0.05:  # toes stay on the ground while the heel lifts
                    self.turn(pose, f'ball_{side}', Quaternion((1, 0, 0), a))
                swing = -0.3 * math.cos(2 * math.pi * s)  # arm forward when the opposite leg is
                fore = swing + 0.22 + 0.2 * max(0.0, swing / 0.3)
                self.point(pose, f'upperarm_{side}', f'lowerarm_{side}',
                           (sx * 0.14, -math.sin(swing), -math.cos(swing)))
                self.point(pose, f'lowerarm_{side}', f'hand_{side}', (sx * 0.05, -math.sin(fore), -math.cos(fore)))
                self.point(pose, f'hand_{side}', f'middle_01_{side}', (0, -math.sin(fore), -math.cos(fore)))
                self.curl(pose, side, 0.45)
            out.append(pose)
        return out

    def arms_down(self, pose, spread=0.09):
        """Arms hang with a weight in each hand."""
        for s, sx in (('l', 1), ('r', -1)):
            self.point(pose, f'upperarm_{s}', f'lowerarm_{s}', (sx * (0.12 + spread), 0.0, -1))
            self.point(pose, f'lowerarm_{s}', f'hand_{s}', (sx * 0.05, -0.12, -1))
            self.point(pose, f'hand_{s}', f'middle_01_{s}', (0, -0.05, -1))
            self.curl(pose, s, 1.25)

    def curl(self, pose, s, amount):
        hand = self.fk(pose, f'hand_{s}')
        across = (self.fk(pose, f'pinky_01_{s}') - self.fk(pose, f'index_01_{s}')).normalized()
        along = (self.fk(pose, f'middle_01_{s}') - hand).normalized()
        palm = along.cross(across) * (1 if s == 'r' else -1)
        axis = along.cross(palm).normalized()
        for f in ('index', 'middle', 'ring', 'pinky'):
            for i in (1, 2):
                self.turn(pose, f'{f}_0{i}_{s}', Quaternion(axis, amount * 0.55))

    def lean(self, pose, angle, twist=0.0):
        for n, k in (('spine_01', 0.4), ('spine_02', 0.35), ('spine_03', 0.25)):
            self.turn(pose, n, Quaternion((0, 0, 1), twist * k) @ Quaternion((1, 0, 0), angle * k))

    def relax(self, frames, adduct=True):
        """Townsfolk, not heroes: open hands, elbows near the body."""
        deltas = {}
        if adduct:
            for s, sx in (('l', 1), ('r', -1)):
                d = Vector((0, 0, 0))
                for pose in frames:
                    d += (self.fk(pose, f'lowerarm_{s}') - self.fk(pose, f'upperarm_{s}')).normalized()
                d.normalize()
                want = Vector((sx * 0.16, d.y, d.z)).normalized()
                deltas[s] = d.rotation_difference(want)
        for pose in frames:
            for s in 'lr':
                if s in deltas:
                    self.turn(pose, f'upperarm_{s}', deltas[s])
                hand = f'hand_{s}'
                for n in self.descendants(hand)[1:]:
                    p = self.parent[n]
                    pose[n] = pose[p] @ self.rest[p].inverted() @ self.rest[n]
                self.curl(pose, s, 0.35)

    def narrow(self, frames, width=0.1):
        for i, f in enumerate(frames):
            pose = dict(f)
            mid = sum(self.fk(pose, f'foot_{s}').y for s in 'lr') / 2
            goal = {s: Vector((sx * width, mid + (-0.03 if s == 'l' else 0.03), self.head[f'foot_{s}'].z))
                    for s, sx in (('l', 1), ('r', -1))}
            lift = []  # stand tall: hips as high as the nearly straight legs allow
            for s in 'lr':
                hip = self.fk(pose, f'thigh_{s}')
                leg = (self.head[f'calf_{s}'] - self.head[f'thigh_{s}']).length \
                    + (self.head[f'foot_{s}'] - self.head[f'calf_{s}']).length
                flat = math.hypot(hip.x - goal[s].x, hip.y - goal[s].y)
                lift.append(goal[s].z + math.sqrt(max(0.0, (leg * 0.997) ** 2 - flat ** 2)) - hip.z)
            pose['pos'] = pose['pos'] + Vector((0, 0, min(lift)))
            self.lean(pose, -0.07)
            for s, sx in (('l', 1), ('r', -1)):
                target = goal[s]
                self.ik(pose, f'thigh_{s}', f'calf_{s}', f'foot_{s}', target, target + Vector((sx * 0.05, -1, 0.5)))
                q = Quaternion((0, 0, 1), sx * 0.12) @ self.rest[f'foot_{s}']
                delta = q @ pose[f'foot_{s}'].inverted()
                self.turn(pose, f'foot_{s}', delta)
            frames[i] = pose

    def planted(self, base, crouch, stagger=0.0):
        """A standing working stance: hips a little down, feet kept where they are."""
        pose = dict(base)
        feet = {s: (self.fk(pose, f'foot_{s}'), pose[f'foot_{s}'].copy()) for s in 'lr'}
        pose['pos'] = pose['pos'] + Vector((0, 0, -crouch))
        for s, sx in (('l', 1), ('r', -1)):
            target, q = feet[s]
            target = Vector((sx * 0.14, target.y + (-stagger if s == 'l' else stagger), target.z))
            self.ik(pose, f'thigh_{s}', f'calf_{s}', f'foot_{s}', target, target + Vector((sx * 0.1, -1, 0.5)))
            self.turn(pose, f'foot_{s}', q @ pose[f'foot_{s}'].inverted())
        return pose

    def hammer(self, idle):
        """Smith at the anvil: lift, strike, small bounce. Anvil face 0.80 m high, 0.55 m ahead."""
        out = []
        n = 42
        for i in range(n + 1):
            t = (i % n) / n
            lift = smooth(0.05, 0.55, t) * (1 - smooth(0.6, 0.72, t))
            bounce = math.sin(math.pi * smooth(0.72, 0.9, t)) * 0.12
            h = min(1.0, lift + bounce)
            pose = self.planted(idle[i % (len(idle) - 1)], 0.05, 0.14)
            self.lean(pose, 0.36 - 0.2 * lift, -0.18 * lift)
            low = Vector((-0.16, -0.39, 0.86))
            high = Vector((-0.36, -0.08, 1.56))
            hand = low.lerp(high, h) + Vector((0, -0.14 * math.sin(math.pi * h), 0))
            self.ik(pose, 'upperarm_r', 'lowerarm_r', 'hand_r', hand, Vector((-1.2, 0.4, 0.9)))
            self.point(pose, 'hand_r', 'middle_01_r', (0.25, -1.0, -0.15 + 0.6 * h))
            self.curl(pose, 'r', 1.3)
            self.ik(pose, 'upperarm_l', 'lowerarm_l', 'hand_l', Vector((0.2, -0.42, 0.90)), Vector((1.2, 0.3, 0.9)))
            self.point(pose, 'hand_l', 'middle_01_l', (-0.45, -1.0, -0.1))
            self.curl(pose, 'l', 1.3)
            out.append(pose)
        return out

    def sweep(self, idle):
        out = []
        n = 66
        for i in range(n + 1):
            ph = 2 * math.pi * (i % n) / n
            s = math.sin(ph)
            pose = self.planted(idle[i % (len(idle) - 1)], 0.06, 0.12)
            self.lean(pose, 0.34 + 0.05 * math.cos(ph), 0.28 * s)
            top = Vector((-0.02 + 0.07 * s, -0.26 - 0.04 * math.cos(ph), 1.17))
            low = Vector((-0.10 + 0.2 * s, -0.40 - 0.07 * math.cos(ph), 0.90))
            self.ik(pose, 'upperarm_l', 'lowerarm_l', 'hand_l', top, Vector((1.2, 0.2, 1.0)))
            self.point(pose, 'hand_l', 'middle_01_l', (-1.0, -0.35, -0.3))
            self.ik(pose, 'upperarm_r', 'lowerarm_r', 'hand_r', low, Vector((-1.2, 0.5, 1.0)))
            self.point(pose, 'hand_r', 'middle_01_r', (0.8, -0.5, -0.5))
            self.curl(pose, 'l', 1.3)
            self.curl(pose, 'r', 1.3)
            out.append(pose)
        return out

    def build(self):
        idle = self.sample('Idle_Loop')
        speed = 1.2
        walk = self.gait(speed=speed)
        carry = []
        for p in walk:
            q = dict(p)
            self.lean(q, 0.05)
            self.arms_down(q)
            carry.append(q)
        talk = self.sample('Idle_Talking_Loop')
        clips = {'Idle': idle, 'Walk': walk, 'Carry': carry, 'Talk': talk,
                 'Sit': self.sample('Sitting_Idle_Loop'), 'SitTalk': self.sample('Sitting_Talking_Loop'),
                 'Hammer': self.hammer(idle), 'Sweep': self.sweep(idle)}
        self.narrow(idle)
        self.narrow(talk)
        for name in ('Idle', 'Talk'):
            self.relax(clips[name])
        for name in ('Sit', 'SitTalk'):
            self.relax(clips[name], adduct=False)
            for pose in clips[name]:  # hands rest on top of the skirt or tunic, not inside it
                for side, sx in (('l', 1), ('r', -1)):
                    hand = self.fk(pose, f'hand_{side}')
                    if hand.z < pose['pos'].z + 0.2:
                        elbow = self.fk(pose, f'lowerarm_{side}') + Vector((sx * 0.3, 0.2, 0))
                        self.ik(pose, f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}',
                                hand + Vector((sx * 0.02, 0.02, 0.075)), elbow)
        for o in self.extra:
            bpy.data.objects.remove(o)
        for a in self.actions:
            bpy.data.actions.remove(a)
        for name, frames in clips.items():
            self.write(name, frames)
        self.rig['walkSpeed'] = speed


# ---------------------------------------------------------------- tools
def lathe(name, profile, seg, mat, colour, wobble=0.0):
    verts, faces = [], []
    for r, z in profile:
        for s in range(seg):
            a = 2 * math.pi * s / seg
            k = 1 + wobble * noise.noise(Vector((s * 1.7, z * 40, 0)))
            verts.append((math.cos(a) * r * k, math.sin(a) * r * k, z))
    for j in range(len(profile) - 1):
        for s in range(seg):
            a, b = j * seg + s, j * seg + (s + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    set_material(ob, mat)
    paint(ob, colour)
    box_uv(ob, 0.3)
    return ob


def joined(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = obs[0].data.name = name
    return obs[0]


def handle(name, pts, r, mat, colour):
    """A thin bent rod through pts."""
    verts, faces = [], []
    seg = 6
    for i, p in enumerate(pts):
        p = Vector(p)
        d = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        u = d.orthogonal().normalized()
        v = d.normalized().cross(u)
        for s in range(seg):
            a = 2 * math.pi * s / seg
            verts.append(tuple(p + (u * math.cos(a) + v * math.sin(a)) * r))
    for j in range(len(pts) - 1):
        for s in range(seg):
            a, b = j * seg + s, j * seg + (s + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    set_material(ob, mat)
    paint(ob, colour)
    box_uv(ob, 0.3)
    return ob


def tools():
    wood = material('Wood', 'leather', 'leather_n', rough=0.7)
    iron = material('Iron', colour=(0.09, 0.085, 0.08), rough=0.45, metal=0.85)
    brown, straw = lin('6e4a2c'), lin('b89a55')
    # hammer: grip at origin, shaft along +Z, striking face along -Y
    shaft = lathe('h0', [(0.0, -0.09), (0.018, -0.085), (0.016, 0.05), (0.019, 0.25), (0.0, 0.255)], 8, wood, brown)
    head = handle('h1', [(0, -0.075, 0.24), (0, -0.07, 0.24), (0, 0.055, 0.24), (0, 0.06, 0.24)], 0.033, iron, (1, 1, 1))
    joined('Tool_Hammer', [shaft, head])
    # tongs with a glowing-hot billet are a few rods
    a = handle('t0', [(0.012, 0, 0.0), (0.008, 0, 0.3), (-0.006, 0, 0.36), (-0.006, 0, 0.42)], 0.006, iron, (1, 1, 1))
    b = handle('t1', [(-0.012, 0, 0.0), (-0.008, 0, 0.3), (0.006, 0, 0.36), (0.006, 0, 0.42)], 0.006, iron, (1, 1, 1))
    hot = material('HotIron', colour=(0.3, 0.05, 0.01), rough=0.6)
    bsdf = next(n for n in hot.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.18, 0.02, 1)
    bsdf.inputs['Emission Strength'].default_value = 2.5
    bar = handle('t2', [(0, 0, 0.39), (0, 0, 0.55)], 0.012, hot, (1, 1, 1))
    joined('Tool_Tongs', [a, b, bar])
    # broom: top of the stick at origin, bristles 1.35 below
    stick = lathe('b0', [(0.0, 0.0), (0.016, -0.005), (0.018, -1.05)], 7, wood, lin('8a6a44'))
    tie = lathe('b1', [(0.028, -1.02), (0.035, -1.05), (0.03, -1.09)], 9, wood, lin('4a3320'))
    twigs = []
    rng = random.Random(5)
    for i in range(46):
        ang, rad = rng.uniform(0, 6.28), rng.uniform(0.3, 1.0)
        dx, dy = math.cos(ang) * rad, math.sin(ang) * rad
        twigs.append(handle(f'tw{i}', [(dx * 0.022, dy * 0.015, -1.06), (dx * 0.075, dy * 0.04, -1.2),
                                       (dx * 0.13, dy * 0.06, -1.36 + rng.uniform(-0.02, 0.03))], 0.0035, wood, straw))
    joined('Tool_Broom', [stick, tie, *twigs])
    # bucket hanging from its handle
    for n in ('Tool_Bucket', 'Tool_BucketR'):
        body = lathe('k0', [(0.0, -0.385), (0.11, -0.39), (0.118, -0.37), (0.142, -0.14), (0.128, -0.14),
                            (0.12, -0.19), (0.0, -0.19)], 16, wood, lin('7a5432'), wobble=0.03)
        hoops = [lathe(f'k{i}', [(r, z), (r + 0.006, z + 0.008), (r + 0.001, z + 0.028)], 16, iron, (1, 1, 1))
                 for i, (r, z) in enumerate(((0.117, -0.36), (0.139, -0.185)), 1)]
        water = lathe('k3', [(0.128, -0.165), (0.0, -0.163)], 16, material('Water', colour=(0.03, 0.06, 0.07), rough=0.05), (1, 1, 1))
        bail = handle('k4', [(-0.135, 0, -0.15), (-0.11, 0, -0.06), (-0.04, 0, -0.008), (0.04, 0, -0.008),
                             (0.11, 0, -0.06), (0.135, 0, -0.15)], 0.006, iron, (1, 1, 1))
        joined(n, [body, *hoops, water, bail])
    # market basket with bread
    weave = lathe('s0', [(0.0, -0.30), (0.11, -0.305), (0.145, -0.24), (0.17, -0.17), (0.18, -0.165), (0.16, -0.17),
                         (0.13, -0.22), (0.0, -0.23)], 20, wood, lin('a8803f'), wobble=0.09)
    bail = handle('s1', [(-0.17, 0, -0.17), (-0.13, 0, -0.05), (-0.04, 0, 0.0), (0.04, 0, 0.0), (0.13, 0, -0.05),
                         (0.17, 0, -0.17)], 0.011, wood, lin('8a6530'))
    loaves = []
    for i, (x, y) in enumerate(((-0.05, 0.02), (0.07, -0.03), (0.01, 0.07))):
        o = lathe(f's{i + 2}', [(0.0, 0.0), (0.045, 0.008), (0.06, 0.035), (0.04, 0.062), (0.0, 0.07)], 10,
                  cloth(), lin('b4773a'), wobble=0.12)
        for v in o.data.vertices:
            v.co += Vector((x, y, -0.215))
        loaves.append(o)
    joined('Tool_Basket', [weave, bail, *loaves])


def main():
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True, handle_error=None)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.context.scene.render.fps = 30
    bodies = []
    for i, spec in enumerate(BODIES):
        if ONLY and str(i) not in ONLY.split(','):
            continue
        body = Body(spec, i)
        spec['outfit'](body)
        body.face_assets()
        body.finish()
        bodies.append(body)
        for o in bpy.data.objects:
            o.select_set(False)
    ref = bodies[0].rig
    Retarget(ref).build()
    tools()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
        export_image_format='WEBP', export_image_quality=82,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12, export_draco_color_quantization=10,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_optimize_animation_size=True,
        export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_extras=True, export_morph=False)
    log('glb bytes', os.path.getsize(OUT))
    log('DONE')


try:
    main()
except Exception:
    log(traceback.format_exc())
