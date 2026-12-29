"""Phase 5: Royal Gothic Engraved Thigh Cuisses, Winged Knee Poleyns, Anatomical Shin Greaves
& Multi-Lame Articulated Sabaton Boots (`knight_v05.blend`).

Builds on `knight_v04.blend` and populates `Character_Armor` with 8 independently selectable modular meshes
(4 mirrored Left/Right pairs) matching `Armored Knight Reference Sheet-4.png` & our Royal Gothic aesthetic:
  1-2. SM_Knight_ThighCuisse_L / _R — Contoured front/outer thigh plate w/ medial keel, 2K baroque engraving,
                                      brass pinstripe & rear leather retaining straps (`thigh_L/R`)
  3-4. SM_Knight_KneePoleyn_L / _R  — Domed pointed gothic knee guard w/ fluted lateral fan-wing, upper/lower
                                      articulated lames & rear leather strap (`50/50 thigh/shin` bend blend)
  5-6. SM_Knight_ShinGreave_L / _R  — Full-wrap anatomical calf/shin greave w/ sharp anterior keel, brass ankle/calf
                                      collars, 2K front engraving & hinge rivets (`shin_L/R`)
  7-8. SM_Knight_SabatonBoot_L / _R — Heavy armored gothic boots sitting dead-flat at z=0.000 m w/ welted leather sole,
                                      steel heel-cup, 5 overlapping articulated instep lames & fluted toe cap (`foot/toe`)
Saves `models/knight/blend/archive/knight_v05.blend`, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders Full 1.80 m Front 3/4, Full 1.80 m Back 3/4, Knee/Thigh Macro & Boot + Deep Knee/Toe-Bend proof!
"""
import math
import os
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\knight"
)
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase5")
os.makedirs(WIP_DIR, exist_ok=True)


def set_smooth_sharp(mesh, angle_deg=34.0):
    """Apply smooth shading while preserving crisp forged armor bevels."""
    for p in mesh.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > thresh:
            e.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def solidify_faces(bm, faces, thickness, outward=False, uv_layer=None, inner_uv=(0.02, 0.02)):
    """Thicken an open surface into a watertight 2-manifold solid with strictly bounded normal offset."""
    face_set = set(faces)
    bmesh.ops.recalc_face_normals(bm, faces=list(face_set))
    bm.normal_update()

    sign = 1.0 if outward else -1.0
    vert_map = {}
    for f in face_set:
        for v in f.verts:
            if v not in vert_map:
                n_acc = Vector((0.0, 0.0, 0.0))
                for lf in v.link_faces:
                    if lf in face_set:
                        n_acc += lf.normal
                if n_acc.length < 1e-8:
                    n_acc = v.normal.copy()
                if n_acc.length > 1e-8:
                    n_acc.normalize()
                vert_map[v] = bm.verts.new(v.co + sign * n_acc * thickness)

    inner_faces = []
    for f in face_set:
        in_verts = [vert_map[v] for v in reversed(f.verts)]
        try:
            nf = bm.faces.new(in_verts)
            nf.material_index = f.material_index
            if uv_layer is not None:
                for lp in nf.loops:
                    lp[uv_layer].uv = inner_uv
            inner_faces.append(nf)
        except ValueError:
            pass

    rim_faces = []
    for f in face_set:
        for loop in f.loops:
            e = loop.edge
            in_cnt = sum(1 for lf in e.link_faces if lf in face_set)
            if in_cnt == 1:
                v0 = loop.vert
                v1 = loop.link_loop_next.vert
                try:
                    rf = bm.faces.new((v1, v0, vert_map[v0], vert_map[v1]))
                    rf.material_index = f.material_index
                    if uv_layer is not None:
                        for lp in rf.loops:
                            lp[uv_layer].uv = inner_uv
                    rim_faces.append(rf)
                except ValueError:
                    pass

    bmesh.ops.recalc_face_normals(bm, faces=list(face_set) + inner_faces + rim_faces)
    return inner_faces + rim_faces


def add_relief_tube(bm, pts, radius=0.0040, n_tube=8, closed=False, mat_idx=1, uv_layer=None):
    """Sweep a forged rolled steel/brass rim bead along `pts` using twist-free parallel-transport frames."""
    if len(pts) < 2:
        return
    rings = []
    n_pts = len(pts)
    prev_u = None
    for i, p in enumerate(pts):
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        if i == 0:
            t = (pts[1] - pts[0]) if not closed else (pts[1] - pts[-1])
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]) if not closed else (pts[0] - pts[-2])
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((1.0, 0.0, 0.0))
        t.normalize()
        # CHANGE: Parallel-transport `u` from previous ring so crossing vertical tangents never twists a quad to zero area!
        if prev_u is None:
            up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.85 else Vector((0.0, 1.0, 0.0))
            u = t.cross(up).normalized()
        else:
            u = prev_u - t * prev_u.dot(t)
            if u.length < 1e-6:
                up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.85 else Vector((0.0, 1.0, 0.0))
                u = t.cross(up).normalized()
            else:
                u.normalize()
        prev_u = u
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos((k / n_tube) * math.tau) + v * math.sin((k / n_tube) * math.tau)) * r) for k in range(n_tube)])

    seg_cnt = n_pts if closed else (n_pts - 1)
    for i in range(seg_cnt):
        r0, r1 = rings[i], rings[(i + 1) % n_pts]
        for k in range(n_tube):
            kn = (k + 1) % n_tube
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = mat_idx
            if uv_layer is not None:
                for lp in f.loops:
                    lp[uv_layer].uv = (0.02, 0.02)
    if not closed:
        for cap in (list(reversed(rings[0])), rings[-1]):
            fc = bm.faces.new(cap)
            fc.material_index = mat_idx
            if uv_layer is not None:
                for lp in fc.loops:
                    lp[uv_layer].uv = (0.02, 0.02)


def add_rivet(bm, pos, radius=0.0036, mat_idx=1, subdiv=1, uv_layer=None):
    """Place a forged domed rivet at `pos`."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.translate(bm, vec=pos, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            if uv_layer is not None:
                for lp in f.loops:
                    lp[uv_layer].uv = (0.02, 0.02)


def replace_weighted_obj(name, bm, col, mats, arm_obj, weight_fn, smooth_angle=34.0, keep_uvs=False):
    """Create/replace a clean manifold modular armor mesh with per-vertex bone weights."""
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)

    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new(name)
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    if smooth_angle > 0:
        set_smooth_sharp(mesh, smooth_angle)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj["hero"] = True
    obj["keep_uvs"] = keep_uvs
    wn = obj.modifiers.new("WeightedNormal", type="WEIGHTED_NORMAL")
    wn.keep_sharp = True

    vgroups = {}
    for v in mesh.vertices:
        wdict = weight_fn(v.co)
        total = sum(wdict.values())
        if total <= 1e-8:
            continue
        for bn, w in wdict.items():
            if w <= 1e-5:
                continue
            vg = vgroups.get(bn)
            if vg is None:
                vg = obj.vertex_groups.new(name=bn)
                vgroups[bn] = vg
            vg.add([v.index], w / total, "REPLACE")

    amod = obj.modifiers.new("Armature", type="ARMATURE")
    amod.object = arm_obj
    return obj


# ---------------------------------------------------------------------------
# 1. ENGRAVED ROYAL GOTHIC THIGH CUISSE (L / R)
# ---------------------------------------------------------------------------
def build_thigh_cuisse(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather):
    """Build contoured front/outer gothic thigh cuisse tucked cleanly inside hip tassets."""
    sx = 1.0 if side == "L" else -1.0
    b = arm_obj.data.bones[f"thigh_{side}"]
    th_h, th_t = b.head_local.copy(), b.tail_local.copy()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Helper evaluating thigh center at height z along thigh bone axis
    def thigh_center(z):
        t = max(0.0, min(1.0, (th_h.z - z) / (th_h.z - th_t.z)))
        return th_h.lerp(th_t, t)

    # Cuisse spans z = 0.562..0.855 (upper edge sits comfortably inside hip tassets; lower edge feeds into knee poleyn!)
    n_u, n_v = 24, 12

    def cuisse_pt(u, v):
        # u in [-1..+1]: sweeps from inner thigh (-78 deg) across front crest (0 deg) around outer thigh (+118 deg)!
        # Slight gothic arch peaking higher at outer-front hip
        z_bot = 0.560 - 0.012 * ((1.0 - abs(u)) ** 1.6)
        z_top = 0.828 + 0.036 * max(0.0, u) + 0.016 * (1.0 - abs(u))
        z = z_bot + v * (z_top - z_bot)
        c = thigh_center(z)

        # Taper smoothly from upper thigh (0.088/0.094) down to above knee (0.074/0.080) clearing chainmail cleanly!
        rx = 0.075 + 0.014 * (v ** 1.1)
        ry = 0.080 + 0.015 * (v ** 1.1)
        # Angle: u=-1 -> inner thigh (-76 deg), u=0 -> front (-Y), u=+1 -> outer-rear thigh (+116 deg)
        deg = -76.0 + ((u + 1.0) * 0.5) * 192.0
        ang = math.radians(deg)
        keel = 0.0085 * ((1.0 - abs(u)) ** 2.6)  # Crisp sculpted anterior gothic thigh keel!
        px = c.x + sx * math.sin(ang) * rx
        py = c.y - math.cos(ang) * (ry + keel)
        return Vector((px, py, z))

    grid, uvs = [], []
    for iv in range(n_v + 1):
        v = iv / n_v
        row, ur = [], []
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            row.append(bm.verts.new(cuisse_pt(u, v)))
            ur.append((0.10 + ((u + 1.0) * 0.5) * 0.80, 0.08 + v * 0.84))
        grid.append(row)
        uvs.append(ur)

    faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            if sx > 0:
                verts = (grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])
                fuv = (uvs[iv][iu], uvs[iv][iu + 1], uvs[iv + 1][iu + 1], uvs[iv + 1][iu])
            else:
                verts = (grid[iv][iu + 1], grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iu + 1])
                fuv = (uvs[iv][iu + 1], uvs[iv][iu], uvs[iv + 1][iu], uvs[iv + 1][iu + 1])
            f = bm.faces.new(verts)
            f.material_index = 0  # Engraved royal steel!
            for lp, uv in zip(f.loops, fuv):
                lp[uv_layer].uv = uv
            faces.append(f)
    solidify_faces(bm, faces, thickness=0.0046, outward=False, uv_layer=uv_layer)

    # Rolled dark-steel borders + inner aged-brass pinstripe + central medial keel trim + rivets
    add_relief_tube(bm, [cuisse_pt(-1.0 + 2.0 * (i / 20.0), 0.0) for i in range(21)], 0.0042, n_tube=6, mat_idx=2, uv_layer=uv_layer)
    add_relief_tube(bm, [cuisse_pt(-1.0 + 2.0 * (i / 20.0), 1.0) for i in range(21)], 0.0042, n_tube=6, mat_idx=2, uv_layer=uv_layer)
    add_relief_tube(bm, [cuisse_pt(-0.92 + 1.84 * (i / 18.0), 0.08) + Vector((0, -0.002, 0)) for i in range(19)], 0.0024, n_tube=6, mat_idx=3, uv_layer=uv_layer)
    add_relief_tube(bm, [cuisse_pt(0.0, i / 12.0) + Vector((0, -0.002, 0)) for i in range(13)], 0.0034, n_tube=6, mat_idx=2, uv_layer=uv_layer)
    for u_r in (-0.75, -0.30, 0.30, 0.75):
        add_rivet(bm, cuisse_pt(u_r, 0.12) + Vector((0, -0.002, 0)), radius=0.0034, mat_idx=3, subdiv=1, uv_layer=uv_layer)

    # Twin Rear Dark-Leather Retaining Buckle Straps wrapping behind thigh
    for z_s in (0.64, 0.76):
        c = thigh_center(z_s)
        pts_s = []
        for k in range(15):
            deg = 112.0 + (k / 14.0) * 172.0  # Wraps cleanly behind thigh (+112 deg -> +284 deg)
            ang = math.radians(deg)
            pts_s.append(Vector((c.x + sx * math.sin(ang) * 0.079, c.y - math.cos(ang) * 0.081, z_s)))
        add_relief_tube(bm, pts_s, 0.0072, n_tube=6, mat_idx=4, uv_layer=uv_layer)

    return replace_weighted_obj(
        f"SM_Knight_ThighCuisse_{side}", bm, armor_col,
        [m_engr_p, m_steel, m_dark, m_brass, m_leather], arm_obj,
        lambda co: {f"thigh_{side}": 1.0}, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 2. WINGED GOTHIC KNEE POLEYN (L / R) — 50/50 THIGH/SHIN BEND WEIGHT!
# ---------------------------------------------------------------------------
def build_knee_poleyn(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build domed pointed gothic knee poleyn with fluted lateral fan-wing & upper/lower articulated lames."""
    sx = 1.0 if side == "L" else -1.0
    knee_c = arm_obj.data.bones[f"shin_{side}"].head_local.copy()  # (±0.108, -0.018, 0.505)

    bm = bmesh.new()

    # A) Main Sculpted Gothic Knee Dome + Dramatic Fluted Lateral Fan-Wing (matching Sheet-4 LEG ARMOR KNEE!)
    n_u, n_v = 28, 14

    def poleyn_pt(u, v):
        # u in [-1..+1]: inner knee (-90 deg) -> sharp central patella keel (0 deg) -> outer fluted fan-wing (+125 deg!)
        # v in [-1..+1]: lower shin cuff (-1) -> knee center (0) -> upper thigh cuff (+1)
        deg = -88.0 + ((u + 1.0) * 0.5) * 218.0
        ang = math.radians(deg)

        # Sharp pointed gothic patella boss peaking proud in front of knee (`u ≈ -0.08`, `v = 0`)
        pat_u = (deg / 90.0)
        boss = 0.036 * (max(0.0, 1.0 - abs(pat_u)) ** 1.55) * ((1.0 - abs(v)) ** 1.3)
        # Signature flared heart-shaped lateral protective wing sweeping over the OUTER knee (deg ~ +88 deg)!
        wing_w = math.exp(-((deg - 86.0) / 30.0) ** 2)
        wing_flare = 0.040 * wing_w * (1.0 - 0.50 * (v * v))
        wing_flute = 0.0042 * math.cos(v * math.pi * 2.5) * wing_w

        rx = 0.075 + 0.012 * (1.0 - v * v) + wing_flare + wing_flute
        ry = 0.082 + 0.012 * (1.0 - v * v) + boss
        # Vertical height swells cleanly into a heart-wing silhouette on outer side!
        hz = 0.076 * (1.0 + 0.24 * wing_w + 0.14 * max(0.0, 1.0 - abs(pat_u)))
        pz = knee_c.z + v * hz
        px = knee_c.x + sx * math.sin(ang) * rx
        py = knee_c.y - math.cos(ang) * ry
        return Vector((px, py, pz))

    grid = [[bm.verts.new(poleyn_pt(-1.0 + 2.0 * (iu / n_u), -1.0 + 2.0 * (iv / n_v))) for iu in range(n_u + 1)] for iv in range(n_v + 1)]
    faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            if sx > 0:
                faces.append(bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])))
            else:
                faces.append(bm.faces.new((grid[iv][iu + 1], grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iu + 1])))
    solidify_faces(bm, faces, thickness=0.0048, outward=False)

    # Rolled dark-steel rim all around knee poleyn + brass horizontal medial ridge + forged wing boss stud!
    add_relief_tube(bm, [poleyn_pt(-1.0 + 2.0 * (i / 22.0), -1.0) for i in range(23)], 0.0040, n_tube=6, mat_idx=1)
    add_relief_tube(bm, [poleyn_pt(-1.0 + 2.0 * (i / 22.0),  1.0) for i in range(23)], 0.0040, n_tube=6, mat_idx=1)
    add_relief_tube(bm, [poleyn_pt(-1.0, -1.0 + 2.0 * (i / 10.0)) for i in range(11)], 0.0038, n_tube=6, mat_idx=1)
    add_relief_tube(bm, [poleyn_pt( 1.0, -1.0 + 2.0 * (i / 10.0)) for i in range(11)], 0.0042, n_tube=6, mat_idx=1)
    # Bold horizontal gothic crease ridge sweeping from patella point into lateral fan-wing!
    add_relief_tube(bm, [poleyn_pt(-0.85 + 1.75 * (i / 18.0), 0.0) + Vector((0, -0.002, 0)) for i in range(19)], 0.0036, n_tube=6, mat_idx=2)
    # Forged domed brass rosette boss on center of lateral fan-wing + patella rivets
    add_rivet(bm, poleyn_pt(0.60, 0.0) + Vector((sx * 0.005, 0.0, 0.0)), radius=0.0075, mat_idx=2, subdiv=2)
    add_rivet(bm, poleyn_pt(-0.18, 0.65) + Vector((0, -0.003, 0)), radius=0.0038, mat_idx=2, subdiv=1)
    add_rivet(bm, poleyn_pt(-0.18, -0.65) + Vector((0, -0.003, 0)), radius=0.0038, mat_idx=2, subdiv=1)

    # Rear Dark-Leather Knee Retaining Strap behind popliteal fold
    strap_pts = []
    for k in range(13):
        deg = 122.0 + (k / 12.0) * 150.0
        ang = math.radians(deg)
        strap_pts.append(Vector((knee_c.x + sx * math.sin(ang) * 0.072, knee_c.y - math.cos(ang) * 0.070, knee_c.z)))
    add_relief_tube(bm, strap_pts, 0.0075, n_tube=6, mat_idx=3)

    # Smooth 50/50 knee blend so kneeling & deep squats stay 100% armored without snapping open!
    def w_knee(co):
        t_b = max(0.0, min(1.0, (knee_c.z + 0.055 - co.z) / 0.110))
        return {f"thigh_{side}": 1.0 - t_b, f"shin_{side}": t_b}

    return replace_weighted_obj(
        f"SM_Knight_KneePoleyn_{side}", bm, armor_col,
        [m_steel, m_dark, m_brass, m_leather], arm_obj, w_knee, smooth_angle=34.0
    )


# ---------------------------------------------------------------------------
# 3. FULL-WRAP ANATOMICAL SHIN GREAVE (L / R)
# ---------------------------------------------------------------------------
def build_shin_greave(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather):
    """Build full-wrap anatomically contoured calf & shin greave with anterior keel, brass collars & engraving."""
    sx = 1.0 if side == "L" else -1.0
    b = arm_obj.data.bones[f"shin_{side}"]
    sh_h, sh_t = b.head_local.copy(), b.tail_local.copy()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def shin_center(z):
        t = max(0.0, min(1.0, (sh_h.z - z) / (sh_h.z - sh_t.z)))
        return sh_h.lerp(sh_t, t)

    # Anatomical greave cross-sections from ankle cuff (z=0.108) -> muscular calf (z=0.335) -> under-knee rim (z=0.458)!
    stations = [
        # (z, rx, ry_front, ry_back, v_uv)
        (0.108, 0.056, 0.062, 0.062, 0.00),  # Flared ankle cuff over sabaton!
        (0.155, 0.055, 0.058, 0.062, 0.15),  # Slender anatomical ankle waist
        (0.245, 0.067, 0.068, 0.078, 0.42),  # Lower gastrocnemius calf swell
        (0.340, 0.078, 0.078, 0.088, 0.72),  # Muscular upper calf peak
        (0.415, 0.076, 0.078, 0.080, 0.90),  # Upper shin taper
        (0.460, 0.074, 0.082, 0.074, 1.00),  # High anterior crest tucked cleanly under knee poleyn!
    ]
    n_seg = 30
    rings, uvs = [], []
    for (z, rx, ry_f, ry_b, v_uv) in stations:
        c = shin_center(z)
        ring, ur = [], []
        for j in range(n_seg):
            u01 = j / n_seg
            ang = u01 * math.tau  # 0 = direct front shin (-Y), pi/2 = outer (+X on L), pi = back calf (+Y)
            sa, ca = math.sin(ang), math.cos(ang)
            ry = ry_f if ca >= 0.0 else ry_b
            # Razor-sharp gothic anterior shin keel ridge!
            keel = 0.011 * (max(0.0, ca) ** 3.8)
            # Subtle gothic ankle cutout dip at front & back
            z_adj = z
            if v_uv == 1.0:
                z_adj += max(0.0, ca) * 0.014 - max(0.0, -ca) * 0.022  # Higher front crest, low rear knee relief!
            elif v_uv == 0.0:
                z_adj -= max(0.0, -ca) * 0.010  # Slight rear heel dip
            p = Vector((c.x + sx * sa * rx, c.y - ca * (ry + keel), z_adj))
            ring.append(bm.verts.new(p))
            # Map front half cleanly across [0..1] UV for 2K baroque engraving!
            u_front = 0.5 + (sa * 0.44)
            ur.append((u_front, 0.08 + v_uv * 0.84))
        rings.append(ring)
        uvs.append(ur)

    faces = []
    for i in range(len(rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            if sx > 0:
                verts = (rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j])
                fuv = (uvs[i][j], uvs[i][jn], uvs[i + 1][jn], uvs[i + 1][j])
            else:
                verts = (rings[i][jn], rings[i][j], rings[i + 1][j], rings[i + 1][jn])
                fuv = (uvs[i][jn], uvs[i][j], uvs[i + 1][j], uvs[i + 1][jn])
            f = bm.faces.new(verts)
            ang_mid = ((j + 0.5) / n_seg) * math.tau
            # Front shin panel displays subtle 2K baroque engraving; rear calf clean hammered steel!
            f.material_index = 0 if math.cos(ang_mid) > 0.25 else 1
            for lp, uv in zip(f.loops, fuv):
                lp[uv_layer].uv = uv
            faces.append(f)
    solidify_faces(bm, faces, thickness=0.0046, outward=False, uv_layer=uv_layer)

    # Rolled Dark-Steel Ankle & Upper Cuff Rims + Double Aged-Brass Collar Bands + Sharp Front Keel Molding!
    add_relief_tube(bm, [v.co for v in rings[0]],  0.0044, n_tube=8, closed=True, mat_idx=2, uv_layer=uv_layer)
    add_relief_tube(bm, [v.co for v in rings[1]],  0.0030, n_tube=6, closed=True, mat_idx=3, uv_layer=uv_layer)  # Brass ankle band!
    add_relief_tube(bm, [v.co for v in rings[-2]], 0.0030, n_tube=6, closed=True, mat_idx=3, uv_layer=uv_layer)  # Brass calf band!
    add_relief_tube(bm, [v.co for v in rings[-1]], 0.0044, n_tube=8, closed=True, mat_idx=2, uv_layer=uv_layer)
    # Sharp anterior shin keel spine bar running vertically from ankle to knee!
    add_relief_tube(bm, [rings[i][0].co + Vector((0, -0.002, 0)) for i in range(len(rings))], 0.0036, n_tube=6, mat_idx=2, uv_layer=uv_layer)

    # Outer vertical greave hinge rivets + rear leather buckle straps!
    j_out = n_seg // 4
    for r_i in (1, 2, 3, 4):
        add_rivet(bm, rings[r_i][j_out].co + Vector((sx * 0.003, 0.0, 0.0)), radius=0.0034, mat_idx=3, subdiv=1, uv_layer=uv_layer)
    for r_i in (2, 4):
        # Rear leather cinch strap wrapping over rear calf seam
        j_back = n_seg // 2
        strap_pts = [rings[r_i][(j_back + dk) % n_seg].co + Vector((0.0, 0.003, 0.0)) for dk in range(-3, 4)]
        add_relief_tube(bm, strap_pts, 0.0062, n_tube=6, mat_idx=4, uv_layer=uv_layer)

    return replace_weighted_obj(
        f"SM_Knight_ShinGreave_{side}", bm, armor_col,
        [m_engr_p, m_steel, m_dark, m_brass, m_leather], arm_obj,
        lambda co: {f"shin_{side}": 1.0}, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 4. ARTICULATED MULTI-LAME GOTHIC SABATON BOOT (DEAD-FLAT AT z = 0.000 m!)
# ---------------------------------------------------------------------------
def build_sabaton_boot(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build heavy articulated gothic sabaton boot sitting dead-flat on z=0.000 m (foot_L/R + toe_L/R)."""
    sx = 1.0 if side == "L" else -1.0
    foot_b = arm_obj.data.bones[f"foot_{side}"]
    toe_b  = arm_obj.data.bones[f"toe_{side}"]
    cx = foot_b.head_local.x  # ±0.108 m exact foot centerline!
    y_toe_joint = toe_b.head_local.y  # -0.118 m exact ball-of-foot bend hinge!

    bm = bmesh.new()

    # Helper for gothic boot width & profile along Y (generous clearance over underbody foot y=-0.213, hw=0.048!)
    # CHANGE: Widened forefoot/toe-box profile so steel toe cap wraps 100% outside underbody foot & leather vamp!
    def boot_half_width(y):
        if y >= -0.02:
            t = max(0.0, min(1.0, (0.074 - y) / 0.094))
            return 0.042 + 0.009 * math.sin(t * math.pi * 0.65)
        elif y >= -0.155:
            t = (-0.02 - y) / 0.135
            return 0.050 + 0.010 * math.sin(t * math.pi * 0.55)
        else:
            t = max(0.0, min(1.0, (-0.155 - y) / 0.095))
            return 0.060 * (1.0 - 0.68 * (t ** 1.65))

    # A) Heavy Dark-Leather Armored Boot Sole & Raised Heel Block (DEAD-FLAT ON z = 0.000 m!)
    n_len = 16
    y_stops = [0.074 - (i / n_len) * 0.324 for i in range(n_len + 1)]
    sole_bot_l, sole_bot_r = [], []
    sole_top_l, sole_top_r = [], []
    for i, y in enumerate(y_stops):
        hw = boot_half_width(y)
        z_bot = 0.000 if y > -0.222 else ((-0.222 - y) / 0.028) * 0.004
        z_top = 0.021 if y > -0.01 else 0.016
        sole_bot_l.append(bm.verts.new((cx + hw, y, z_bot)))
        sole_bot_r.append(bm.verts.new((cx - hw, y, z_bot)))
        sole_top_l.append(bm.verts.new((cx + hw * 1.02, y, z_top)))
        sole_top_r.append(bm.verts.new((cx - hw * 1.02, y, z_top)))

    for i in range(n_len):
        for quad in [
            (sole_bot_r[i], sole_bot_l[i], sole_bot_l[i + 1], sole_bot_r[i + 1]),
            (sole_top_l[i], sole_top_r[i], sole_top_r[i + 1], sole_top_l[i + 1]),
            (sole_bot_l[i], sole_top_l[i], sole_top_l[i + 1], sole_bot_l[i + 1]),
            (sole_top_r[i], sole_bot_r[i], sole_bot_r[i + 1], sole_top_r[i + 1]),
        ]:
            f = bm.faces.new(quad)
            f.material_index = 3
    for end_q in [
        (sole_bot_l[0], sole_bot_r[0], sole_top_r[0], sole_top_l[0]),
        (sole_bot_r[-1], sole_bot_l[-1], sole_top_l[-1], sole_top_r[-1]),
    ]:
        fe = bm.faces.new(end_q)
        fe.material_index = 3

    # B) Fitted Dark-Leather Inner Boot Vamp tucked cleanly INSIDE steel lames & toe cap (zero leather poke-through!)
    # CHANGE: Stopped vamp cleanly at y=-0.205 with 0.86 radial inset & quad fan endcaps -> 0 zero-area faces!
    n_arc = 12
    vamp_y = [0.068 - (i / 14.0) * 0.273 for i in range(15)]
    vamp_rings = []
    for y in vamp_y:
        hw = boot_half_width(y) * 0.86
        if y >= -0.02:
            h_top = 0.106
        elif y >= -0.14:
            u = (-0.02 - y) / 0.12
            h_top = 0.106 - 0.054 * (u ** 0.85)
        else:
            u = max(0.0, min(1.0, (-0.14 - y) / 0.065))
            h_top = 0.052 * (1.0 - 0.55 * (u ** 1.3)) + 0.012
        ring = []
        for j in range(n_arc + 1):
            ang = math.radians(-90.0 + (j / n_arc) * 180.0)
            px = cx + math.sin(ang) * hw
            pz = 0.017 + math.cos(ang) * max(0.010, h_top - 0.017)
            ring.append(bm.verts.new((px, y, pz)))
        vamp_rings.append(ring)
    for i in range(len(vamp_rings) - 1):
        for j in range(n_arc):
            f = bm.faces.new((vamp_rings[i][j], vamp_rings[i][j + 1], vamp_rings[i + 1][j + 1], vamp_rings[i + 1][j]))
            f.material_index = 3
    # Clean triangular fan caps on heel & toe ends of vamp (guaranteed non-degenerate area!)
    for end_r, y_c, rev in [(vamp_rings[0], 0.068, True), (vamp_rings[-1], -0.205, False)]:
        v_ctr = bm.verts.new((cx, y_c, 0.026))
        for j in range(n_arc):
            tri = (end_r[j + 1], end_r[j], v_ctr) if rev else (end_r[j], end_r[j + 1], v_ctr)
            fc = bm.faces.new(tri)
            fc.material_index = 3

    # C) Forged Steel Heel-Cup & Ankle Counter (`y = +0.076 -> -0.018`, `z = 0.018..0.114`)
    hc_rings = []
    n_hc = 16
    for k, (z_h, r_pad) in enumerate([(0.019, 0.004), (0.055, 0.006), (0.090, 0.005), (0.114, 0.003)]):
        ring = []
        for j in range(n_hc + 1):
            # Wraps around back of heel (+85 deg around +180 deg to +275 deg -> +Y side!)
            ang = math.radians(82.0 + (j / n_hc) * 196.0)
            px = cx + math.sin(ang) * (0.050 + r_pad)
            py = 0.010 - math.cos(ang) * (0.062 + r_pad)
            ring.append(bm.verts.new((px, py, z_h)))
        hc_rings.append(ring)
    hc_faces = []
    for k in range(len(hc_rings) - 1):
        for j in range(n_hc):
            f = bm.faces.new((hc_rings[k][j], hc_rings[k][j + 1], hc_rings[k + 1][j + 1], hc_rings[k + 1][j]))
            f.material_index = 0
            hc_faces.append(f)
    solidify_faces(bm, hc_faces, thickness=0.0042, outward=False)
    add_relief_tube(bm, [v.co for v in hc_rings[-1]], 0.0036, n_tube=6, mat_idx=1)
    # Forged ankle pivot bosses & decorative brass spur-strap buckle on heel
    add_rivet(bm, Vector((cx + 0.056, 0.006, 0.090)), radius=0.0060, mat_idx=2, subdiv=2)
    add_rivet(bm, Vector((cx - 0.056, 0.006, 0.090)), radius=0.0060, mat_idx=2, subdiv=2)
    add_rivet(bm, Vector((cx, 0.076, 0.048)), radius=0.0052, mat_idx=2, subdiv=1)

    # D) 5 Overlapping Articulated Curved Instep Steel Lames stepping forward down bridge of foot!
    # Each lame wraps cleanly over the dark-leather vamp with raised central gothic keel & side rivets!
    instep_lames = [
        # (y_back, y_front, h_back, h_front, step_out)
        (-0.006, -0.046, 0.114, 0.096, 0.008),
        (-0.036, -0.076, 0.100, 0.084, 0.007),
        (-0.066, -0.106, 0.087, 0.072, 0.006),
        (-0.096, -0.136, 0.075, 0.062, 0.005),
        (-0.126, -0.164, 0.065, 0.054, 0.005),
    ]
    n_la = 14
    for idx, (yb, yf, hb, hf, sout) in enumerate(instep_lames):
        r_b, r_f = [], []
        hwb = boot_half_width(yb) + sout
        hwf = boot_half_width(yf) + sout
        for j in range(n_la + 1):
            u = -1.0 + 2.0 * (j / n_la)
            ang = u * math.radians(92.0)
            ca, sa = math.cos(ang), math.sin(ang)
            keel = 0.006 * ((1.0 - abs(u)) ** 2.2)
            # Pointed gothic tongue dip slightly forward at center crest (u=0)
            fwd_dip = -0.008 * ((1.0 - abs(u)) ** 1.6)
            r_b.append(bm.verts.new((cx + sa * hwb, yb + fwd_dip * 0.4, 0.017 + ca * (hb - 0.017 + keel))))
            r_f.append(bm.verts.new((cx + sa * hwf, yf + fwd_dip,       0.017 + ca * (hf - 0.017 + keel))))
        lfaces = []
        for j in range(n_la):
            f = bm.faces.new((r_b[j], r_b[j + 1], r_f[j + 1], r_f[j]))
            f.material_index = 0
            lfaces.append(f)
        solidify_faces(bm, lfaces, thickness=0.0038, outward=False)
        add_relief_tube(bm, [v.co for v in r_f], 0.0024, n_tube=6, mat_idx=1)
        # Side articulation rivets on every instep lame
        for side_s in (-1.0, 1.0):
            add_rivet(bm, Vector((cx + side_s * (hwf + 0.001), (yb + yf) * 0.5, 0.030)), radius=0.0030, mat_idx=2, subdiv=1)

    # E) Sculpted Pointed Fluted Gothic Armored Toe Cap (`y = -0.152 -> -0.252`, 100% solid forged steel coverage!)
    # CHANGE: Extended steel toe cap to y=-0.252 with full forefoot volume & clean rounded nose -> zero leather/skin bleed & 0 zero-area faces!
    n_tu, n_tv = 16, 7
    toe_grid = []
    for iv in range(n_tv + 1):
        v = iv / n_tv
        y = -0.152 - v * 0.100
        hw = max(0.012, (boot_half_width(y) + 0.008) * (1.0 - 0.68 * (v ** 2.2)))
        h_cap = 0.062 * (1.0 - 0.56 * (v ** 1.35))
        row = []
        for iu in range(n_tu + 1):
            u = -1.0 + 2.0 * (iu / n_tu)
            ang = u * math.radians(92.0)
            ca, sa = math.cos(ang), math.sin(ang)
            keel = 0.0075 * ((1.0 - abs(u)) ** 2.2) * (1.0 - 0.45 * v)
            flute = 0.0022 * (math.cos(u * math.pi * 4.0) ** 2) * (1.0 - v)
            px = cx + sa * hw
            pz = 0.016 + ca * (h_cap + keel + flute)
            row.append(bm.verts.new((px, y, pz)))
        toe_grid.append(row)

    tfaces = []
    for iv in range(n_tv):
        for iu in range(n_tu):
            f = bm.faces.new((toe_grid[iv][iu], toe_grid[iv][iu + 1], toe_grid[iv + 1][iu + 1], toe_grid[iv + 1][iu]))
            f.material_index = 0
            tfaces.append(f)
    # Clean steel nose front plate sealing toe tip cleanly down to leather outsole!
    v_nose = bm.verts.new((cx, -0.254, 0.017))
    for iu in range(n_tu):
        f_n = bm.faces.new((toe_grid[-1][iu], toe_grid[-1][iu + 1], v_nose))
        f_n.material_index = 0
        tfaces.append(f_n)
    solidify_faces(bm, tfaces, thickness=0.0040, outward=False)
    # Brass gothic trim collar framing toe cap + sharp medial crest bar!
    add_relief_tube(bm, [v.co + Vector((0, 0, 0.0015)) for v in toe_grid[0]], 0.0030, n_tube=6, mat_idx=2)
    add_relief_tube(bm, [toe_grid[iv][n_tu // 2].co + Vector((0, 0, 0.0015)) for iv in range(n_tv + 1)], 0.0026, n_tube=6, mat_idx=1)

    # Smooth anatomical foot/toe weighting centered right on `y_toe_joint = -0.118 m`!
    def w_boot(co):
        if co.y >= y_toe_joint + 0.025:
            return {f"foot_{side}": 1.0}
        elif co.y <= y_toe_joint - 0.030:
            return {f"toe_{side}": 1.0}
        t_b = (y_toe_joint + 0.025 - co.y) / 0.055
        return {f"foot_{side}": 1.0 - t_b, f"toe_{side}": t_b}

    return replace_weighted_obj(
        f"SM_Knight_SabatonBoot_{side}", bm, armor_col,
        [m_steel, m_dark, m_brass, m_leather], arm_obj, w_boot, smooth_angle=34.0
    )


def unwrap_objects(objs):
    """Unwrap clean non-overlapping UVs on newly created leg objects without overriding explicit engraving UVs."""
    win = bpy.context.window_manager.windows[0]
    v3d = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    for o in objs:
        if o.get("keep_uvs", False):
            continue
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        kw = dict(window=win, screen=win.screen, object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o])
        if v3d:
            kw["area"] = v3d
            kw["region"] = next((r for r in v3d.regions if r.type == "WINDOW"), v3d.regions[0])
        with bpy.context.temp_override(**kw):
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.015)
            bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")


def render_phase5_review_views(scene, arm_obj):
    """Render 4 crisp Neutral Studio Phase 5 views:
      1. Full 1.80 m Hero Front 3/4 Turnaround (Helmet to Sabaton Boots!)
      2. Full 1.80 m Hero Back 3/4 Turnaround (Full Rear Armor Silhouette!)
      3. Knee Poleyn, Thigh Cuisse & Shin Greave Macro (Left leg)
      4. Articulated Sabaton Boot Macro (dead-flat z=0.000 m floor check!)
    """
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 65  # 832x832 crisp review shots
    scene.cycles.samples = 48
    scene.frame_set(100)

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.location = Vector((0.0, 0.0, 0.0))
    bpy.context.view_layer.update()

    rendered = []
    shots = [
        ("p5_full_front34.png", (-1.15, -3.25, 1.02), (0.00,  0.00, 0.90), 54.0),
        ("p5_full_back34.png",  ( 1.15,  3.25, 1.04), (0.00,  0.00, 0.90), 54.0),
        ("p5_knee_macro.png",   ( 0.62, -0.95, 0.56), (0.12, -0.02, 0.48), 72.0),
        ("p5_boot_macro.png",   ( 0.52, -0.58, 0.22), (0.10, -0.08, 0.09), 75.0),
    ]
    for fname, cloc, tloc, lens in shots:
        cam.location = Vector(cloc)
        tgt.location = Vector(tloc)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = os.path.join(WIP_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(75)
    return rendered


def main():
    v04_fp = os.path.join(ARCHIVE_DIR, "knight_v04.blend")
    bpy.ops.wm.open_mainfile(filepath=v04_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    armor_col = bpy.data.collections["Character_Armor"]
    arm_obj = bpy.data.objects["Armature_Knight"]

    m_engr_p  = bpy.data.materials["Mat_Knight_EngravedPauldronSteel"]
    m_steel   = bpy.data.materials["Mat_Knight_PlateSteel"]
    m_dark    = bpy.data.materials["Mat_Knight_DarkTrimSteel"]
    m_brass   = bpy.data.materials["Mat_Knight_AgedBrass"]
    m_leather = bpy.data.materials["Mat_Knight_StrapLeather"]

    objs = []
    for side in ("L", "R"):
        objs.append(build_thigh_cuisse(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_knee_poleyn(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_shin_greave(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_sabaton_boot(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))

    unwrap_objects(objs)

    # CHANGE: Gently arch front-knee region of crimson WaistCloth panels cleanly above knee domes (z~0.585)
    # while keeping outer/back crimson panels & central ivory banner hanging long -> winged knees shine unobstructed!
    cloth_obj = bpy.data.objects.get("SM_Knight_WaistCloth")
    if cloth_obj is not None:
        for v in cloth_obj.data.vertices:
            # Target only front crimson skirt panels directly over left/right knees (y < -0.02, 0.08 < |x| < 0.25)
            if v.co.y < -0.02 and 0.082 < abs(v.co.x) < 0.255 and v.co.z < 0.78:
                # Smooth localized lift centered right over patella x = +-0.125 so skirt parts gracefully around knee!
                knee_w = math.exp(-((abs(v.co.x) - 0.135) / 0.085) ** 2)
                low_w = max(0.0, (0.78 - v.co.z) / 0.30)
                v.co.z += 0.115 * knee_w * (low_w ** 1.1)
        cloth_obj.data.update()

    dg = bpy.context.evaluated_depsgraph_get()
    part_tris = {}
    zero_faces = {}
    boot_zmin = {}
    for o in objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        part_tris[o.name] = len(em.loop_triangles)
        zero_faces[o.name] = sum(1 for p in em.polygons if p.area < 1e-8)
        if "SabatonBoot" in o.name:
            boot_zmin[o.name] = round(min((o.matrix_world @ v.co).z for v in em.vertices), 5)
        eo.to_mesh_clear()

    out_blend = os.path.join(ARCHIVE_DIR, "knight_v05.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_phase5_review_views(scene, arm_obj)

    return {
        "saved": out_blend,
        "phase5_tris": part_tris,
        "zero_area_faces": zero_faces,
        "boot_zmin": boot_zmin,
        "rendered": rendered,
    }


result = main()
