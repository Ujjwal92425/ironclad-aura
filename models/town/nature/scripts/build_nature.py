"""Builds simulation/assets/town/nature.glb: 3 tree types (LOD0, LOD1, billboard), bushes, rocks, kickable stones.
blender --background --factory-startup --python build_nature.py -- <project root> <download dir> <log> <preview.png>"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Matrix, Vector
import common as C

ROOT, DL, LOG, PREVIEW = C.ARGS
TEX = os.path.join(ROOT, 'models/town/nature/textures')
OUT = os.path.join(ROOT, 'simulation/assets/town/nature.glb')
UP = Vector((0, 0, 1))
# atlas cells as (u0, v0, u1, v1), see make_atlas.py
OAK, BUSH = (0, .5, .5, 1), (.5, .5, 1, 1)
WILLOW = ((0, 0, .25, .5), (.25, 0, .5, .5))
PINE = (.5, 0, 1, .5)


def rvec():
    return Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()


def card(m, centre, facing, up, w, h, cell, mat, crown, shade, bend=0.12):
    """A slightly folded leaf card. Normals point away from the crown so the canopy shades as one volume."""
    facing = facing.normalized()
    up = (up - facing * up.dot(facing)).normalized()
    right = up.cross(facing)
    u0, v0, u1, v1 = cell
    ids = []
    for j, fy in enumerate((-.5, .5)):
        for i, fx in enumerate((-.5, 0, .5)):
            p = centre + right * (fx * w) + up * (fy * h) + facing * (bend * w if i == 1 else 0)
            n = (p - crown).normalized() + UP * .35
            ids.append(m.vert(p, n, (shade,) * 3))
    um = (u0 + u1) / 2
    m.face((ids[0], ids[1], ids[4], ids[3]), ((u0, v0), (um, v0), (um, v1), (u0, v1)), mat)
    m.face((ids[1], ids[2], ids[5], ids[4]), ((um, v0), (u1, v0), (u1, v1), (um, v1)), mat)


def path(a, b, n, lift=0.0, wob=0.0):
    a, b = Vector(a), Vector(b)
    pts = []
    for i in range(n):
        t = i / (n - 1)
        p = a.lerp(b, t) + UP * lift * math.sin(math.pi * t)
        if 0 < i < n - 1:
            p += rvec() * wob
        pts.append(p)
    return pts


def taper(r0, r1, n):
    return [r0 + (r1 - r0) * i / (n - 1) for i in range(n)]


def at(pts, t):
    x = t * (len(pts) - 1)
    i = min(int(x), len(pts) - 2)
    return pts[i].lerp(pts[i + 1], x - i)


def ao(p, crown, radii):
    """Darker inside and underneath the crown."""
    q = p - crown
    d = math.sqrt((q.x / radii.x) ** 2 + (q.y / radii.y) ** 2 + (q.z / radii.z) ** 2)
    return min(1.0, max(.38, .25 + .62 * d + .16 * (q.z / radii.z)))


def shell(crown, radii, lo=.75, hi=1.02, zmin=-.75):
    while True:
        d = rvec()
        if d.z >= zmin:
            r = random.uniform(lo, hi)
            return crown + Vector((d.x * radii.x * r, d.y * radii.y * r, d.z * radii.z * r))


def limbs(m, lod, trunk_top, crown, radii, bark, n_limbs, n_sub, r0, lift):
    ends = []
    for i in range(n_limbs):
        a = i / n_limbs * math.tau + random.uniform(-.3, .3)
        target = crown + Vector((math.cos(a) * radii.x * .72, math.sin(a) * radii.y * .72,
                                 radii.z * random.uniform(-.15, .75)))
        if i == 0:
            target = crown + Vector((0, 0, radii.z * .85))
        start = trunk_top - UP * random.uniform(0, .6)
        main = path(start, target, 6, lift, .14)
        m.tube(main, taper(r0, .045, 6), 7 if not lod else 4, bark)
        ends.append(main)
        for _ in range(n_sub):
            s = at(main, random.uniform(.3, .85))
            sub = path(s, shell(crown, radii, .7, .95, -.5), 4, .15, .12)
            if not lod:
                m.tube(sub, taper(.07, .015, 4), 4, bark)
            ends.append(sub)
    return ends


def oak(lod, M):
    random.seed(11)
    m = C.Mesh()
    crown, radii = Vector((0, 0, 5.1)), Vector((3.3, 3.3, 2.35))
    trunk = [Vector(p) for p in ((0, 0, -.1), (0, 0, .25), (.04, -.02, 1.1), (.12, .03, 2.0), (.1, .05, 2.9))]
    m.tube(trunk, [.62, .42, .33, .29, .24], 11 if not lod else 6, M['oak'], 3, .6)
    for i in range(5 if not lod else 0):   # root flare
        a = i / 5 * math.tau + .4
        d = Vector((math.cos(a), math.sin(a), 0))
        m.tube([d * .12 + UP * .55, d * .45 + UP * .14, d * .85 - UP * .08], [.2, .13, .05], 5, M['oak'])
    branches = limbs(m, lod, trunk[-2], crown, radii, M['oak'], 7, 4, .2, .35)
    pts = [(at(b, random.uniform(.55, 1.0)) + rvec() * .35) for b in branches for _ in range(9)]
    pts += [shell(crown, radii) for _ in range(300)]
    pts += [shell(crown, radii, .3, .7) for _ in range(90)]
    for k, p in enumerate(pts):
        if lod and k % 4:
            continue
        s = random.uniform(.8, 1.15) * (1.75 if lod else 1)
        face = (p - crown).normalized() + rvec() * .8 + UP * .25
        card(m, p, face, rvec() + UP * .3, s, s, OAK, M['leaf'], crown, ao(p, crown, radii))
    return m


def willow(lod, M):
    """Leans toward -Y (model front): that side hangs low, over the water."""
    random.seed(23)
    m = C.Mesh()
    crown, radii = Vector((0, -.7, 4.7)), Vector((2.9, 2.9, 1.55))
    trunk = [Vector(p) for p in ((0, 0, -.1), (0, 0, .3), (.08, -.12, 1.2), (-.02, -.3, 2.1), (.05, -.45, 3.0))]
    m.tube(trunk, [.55, .4, .31, .27, .22], 11 if not lod else 6, M['willow'], 3, .6)
    branches = limbs(m, lod, trunk[-2], crown, radii, M['willow'], 7, 3, .17, .7)
    pts = [(at(b, random.uniform(.5, 1.0)) + rvec() * .3) for b in branches for _ in range(5)]
    pts += [shell(crown, radii, .8, 1.05, -.3) for _ in range(130)]
    for k, p in enumerate(pts):
        if lod and k % 3:
            continue
        floor = 1.5 if p.y < crown.y - .6 else 3.1      # clear head height on the land side
        h = min(random.uniform(1.5, 2.8), p.z + .25 - floor - random.uniform(-.25, .7))
        if h < .5:
            continue
        w = random.uniform(.55, .8) * (1.7 if lod else 1)
        out = Vector((p.x - crown.x, p.y - crown.y, 0)).normalized()
        face = out + rvec() * .7
        face.z *= .25
        c = p + Vector((0, 0, .25 - h / 2)) + out * .1
        card(m, c, face, UP, w, h, random.choice(WILLOW), M['leaf'], crown, ao(p, crown, radii), .18)
    for _ in range(90 if not lod else 30):      # leafy top
        p = shell(crown, radii, .55, .95, .1)
        s = random.uniform(.7, 1.0) * (1.6 if lod else 1)
        card(m, p, (p - crown).normalized() + rvec() * .6, rvec(), s, s, OAK, M['leaf_willow'], crown,
             ao(p, crown, radii))
    return m


def pine(lod, M):
    random.seed(37)
    m = C.Mesh()
    top = 10.6
    crown = Vector((0, 0, 5.0))
    trunk = [Vector((0, 0, -.1)), Vector((0, 0, .3)), Vector((.03, 0, 3.5)), Vector((0, .02, 7)), Vector((0, 0, top - .3))]
    m.tube(trunk, [.45, .3, .23, .13, .02], 9 if not lod else 5, M['pine'], 3, .6)
    z = 2.3
    whorl = 0
    while z < top - .5:
        t = (z - 2.3) / (top - 2.3)
        L = 2.7 * (1 - t) ** .8 + .55
        n = 7 if not lod else 5
        for i in range(n):
            a = i / n * math.tau + whorl * .9 + random.uniform(-.25, .25)
            d = Vector((math.cos(a), math.sin(a), random.uniform(-.28, -.05) + t * .5)).normalized()
            base = Vector((0, 0, z + random.uniform(-.15, .15)))
            l = L * random.uniform(.8, 1.12)
            c = base + d * (l * .5)
            flat = d.cross(UP).cross(d)                       # normal of the flat spray
            shade = .55 + .45 * min(1, t * .6 + .45 * random.random() + .2)
            for k, (w, roll) in enumerate(((l * .8, 0), (l * .5, 1.45))):
                face = Matrix.Rotation(roll + random.uniform(-.2, .2), 3, d) @ flat
                # atlas spine runs along u, so the card's "right" axis has to be the branch direction
                card(m, c, face, face.cross(d), l, w * (1.3 if lod else 1), PINE, M['leaf'], crown, shade, .06)
        z += .4 if not lod else .62
        whorl += 1
    for k in range(3):
        face = Matrix.Rotation(k * math.pi / 3, 3, 'Z') @ Vector((1, 0, 0))
        card(m, Vector((0, 0, top - .45)), face, face.cross(UP), 1.3, .8, PINE, M['leaf'], crown, .95)
    return m


def bush(M, cell, seed, n, radius, height):
    random.seed(seed)
    m = C.Mesh()
    crown = Vector((0, 0, height * .3))
    radii = Vector((radius, radius, height * .75))
    for _ in range(n):
        p = shell(crown, radii, .35, 1.0, -.25)
        p.z = max(p.z, .15)
        s = radius * random.uniform(.65, .95)
        card(m, p, (p - crown).normalized() + rvec() * .7, rvec() + UP, s, s, cell, M['leaf'], crown,
             min(1, .45 + .6 * p.z / height))
    return m


def billboard(ob, name, M, log):
    """Renders the tree flat-lit from the front and returns a crossed-quad stand-in carrying that picture."""
    scn = bpy.context.scene
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    w, h = (hi.x - lo.x) * 1.02, hi.z * 1.01
    cx = (hi.x + lo.x) / 2
    saved = list(ob.data.materials)
    for i, mat in enumerate(saved):
        e = bpy.data.materials.new('emit'); e.use_nodes = True
        nt = e.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        src = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = src.image
        col = nt.nodes.new('ShaderNodeAttribute'); col.attribute_name = 'Col'
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1
        nt.links.new(tex.outputs['Color'], mul.inputs['A']); nt.links.new(col.outputs['Color'], mul.inputs['B'])
        em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(mul.outputs['Result'], em.inputs['Color'])
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        if mat.name.startswith('M_Leaf'):
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .4
            nt.links.new(tex.outputs['Alpha'], gt.inputs[0])
            ms = nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(gt.outputs[0], ms.inputs['Fac'])
            nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
            nt.links.new(ms.outputs[0], out.inputs['Surface'])
        else:
            nt.links.new(em.outputs[0], out.inputs['Surface'])
        ob.data.materials[i] = e
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'
    cam.ortho_scale = max(w, h)
    co = bpy.data.objects.new('c', cam); scn.collection.objects.link(co)
    co.location = (cx, -40, h / 2); co.rotation_euler = (math.pi / 2, 0, 0)
    scn.camera = co
    for o in scn.objects:
        o.hide_render = o not in (ob, co)
    res = 640
    scn.render.resolution_x = max(16, int(res * w / max(w, h)) // 4 * 4)
    scn.render.resolution_y = max(16, int(res * h / max(w, h)) // 4 * 4)
    scn.render.film_transparent = True
    scn.view_settings.view_transform = 'Standard'
    scn.render.image_settings.file_format = 'PNG'
    scn.render.image_settings.color_mode = 'RGBA'
    png = os.path.join(TEX, f'far_{name}.png')
    scn.render.filepath = png
    bpy.ops.render.render(write_still=True)
    for i, mat in enumerate(saved):
        ob.data.materials[i] = mat
    bpy.data.objects.remove(co)

    mat = C.material(f'M_Far_{name}', C.image(png), alpha=True, rough=1.0)
    m = C.Mesh()
    for a in (0, math.pi / 2):
        right = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((cx if a == 0 else 0, 0, 0))
        ids = [m.vert(c + right * (sx * w / 2) + UP * z, right * sx * .5 + UP * .8)
               for sx, z in ((-1, 0), (1, 0), (1, h), (-1, h))]
        m.face(tuple(ids), ((0, 0), (1, 0), (1, 1), (0, 1)), mat)
    log('billboard', name, f'{w:.1f} x {h:.1f} m')
    return m.build(f'Tree_{name}_Far')


def rocks(M, log):
    objs = []
    meshes = C.import_gltf(os.path.join(DL, 'rock_moss_set_01/rock_moss_set_01.gltf'))
    meshes.sort(key=lambda o: o.name)
    log('rock set:', [(o.name, C.tris(o)) for o in meshes])
    mat = meshes[0].data.materials[0]
    mat.name = 'M_Rock'
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > 1024:
            n.image.scale(1024, 1024)
    stones = []
    for k, o in enumerate(meshes[:3]):
        s = o.copy(); s.data = o.data.copy(); bpy.context.scene.collection.objects.link(s)
        stones.append(s)
    for k, o in enumerate(meshes[:4]):
        C.weld(o)
        C.decimate(o, 700)
        size = C.ground_origin(o)
        o.data.transform(Matrix.Scale(2.0 / max(size.x, size.y), 4))   # unit radius, scaled in JS
        o.name = o.data.name = f'Rock_{k}'
        objs.append(o)
    for o in meshes[4:]:
        bpy.data.objects.remove(o)
    for k, o in enumerate(stones):
        C.weld(o)
        C.decimate(o, 90)
        C.ground_origin(o, centre=True)
        r = max(v.co.length for v in o.data.vertices)
        o.data.transform(Matrix.Scale(1.0 / r, 4))
        o.name = o.data.name = f'Stone_{k}'
        o.data.materials[0] = mat
        objs.append(o)
    boulder = C.import_gltf(os.path.join(DL, 'boulder_01/boulder_01.gltf'))[0]
    C.weld(boulder)
    C.decimate(boulder, 2200)
    size = C.ground_origin(boulder)
    boulder.data.transform(Matrix.Scale(2.0 / max(size.x, size.y), 4))
    boulder.name = boulder.data.name = 'Boulder'
    bm = boulder.data.materials[0]
    bm.name = 'M_Boulder'
    for n in bm.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > 512:
            n.image.scale(512, 512)
    objs.append(boulder)
    return objs


def preview(objs):
    scn = bpy.context.scene
    for o in scn.objects:
        o.hide_render = True
    x = 0
    shown = []
    for name in ('Tree_Oak', 'Tree_Oak_LOD1', 'Tree_Willow', 'Tree_Willow_LOD1', 'Tree_Pine', 'Tree_Pine_LOD1',
                 'Bush_Flower', 'Boulder', 'Rock_0', 'Rock_1'):
        o = next(o for o in objs if o.name == name)
        c = o.copy(); scn.collection.objects.link(c); c.hide_render = False
        r = 3.6 if name.startswith('Tree') else 1.1
        c.location.x = x + r
        x += r * 2
        shown.append(c)
    cam = bpy.data.cameras.new('p'); cam.type = 'ORTHO'; cam.ortho_scale = x + 1
    co = bpy.data.objects.new('p', cam); scn.collection.objects.link(co)
    co.location = (x / 2, -60, 5.5); co.rotation_euler = (math.radians(90), 0, 0); scn.camera = co
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 4; so = bpy.data.objects.new('s', sun)
    so.rotation_euler = (math.radians(45), math.radians(25), 0); scn.collection.objects.link(so)
    w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.45, .55, .7, 1)
    bg.inputs['Strength'].default_value = .9
    scn.render.film_transparent = False
    scn.view_settings.view_transform = 'AgX'
    scn.render.resolution_x, scn.render.resolution_y = 1800, int(1800 * 12 / (x + 1))
    scn.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)
    for o in shown + [co, so]:
        bpy.data.objects.remove(o)
    for o in scn.objects:
        o.hide_render = False


def main(log):
    scn = bpy.context.scene
    scn.render.engine = 'BLENDER_EEVEE'
    atlas = C.image(os.path.join(TEX, 'leaf_atlas.png'))
    M = {'leaf': C.material('M_Leaf', atlas, alpha=True, rough=.8),
         'leaf_willow': C.material('M_LeafLight', atlas, alpha=True, rough=.8, tint=(1.0, 1.0, .65))}
    for key, src in (('oak', 'bark_brown_02'), ('willow', 'bark_willow_02'), ('pine', 'pine_bark')):
        M[key] = C.material(f'M_Bark_{key}', C.image(os.path.join(DL, src, 'Diffuse.jpg'), 512),
                            C.image(os.path.join(DL, src, 'nor_gl.jpg'), 512, data=True), rough=.95)
    objs = []
    for name, fn in (('Oak', oak), ('Willow', willow), ('Pine', pine)):
        full = fn(0, M).build(f'Tree_{name}')
        objs += [full, fn(1, M).build(f'Tree_{name}_LOD1'), billboard(full, name, M, log)]
    objs.append(bush(M, BUSH, 5, 80, .75, 1.0).build('Bush_Flower'))
    objs.append(bush(M, OAK, 9, 110, .9, 1.35).build('Bush_Green'))
    objs += rocks(M, log)
    preview(objs)
    C.export(OUT, objs, log)


C.run(main, LOG)
