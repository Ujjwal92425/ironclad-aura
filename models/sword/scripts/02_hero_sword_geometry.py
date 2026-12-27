"""Gate 2: High-Craft Procedural Hero Longsword Geometry (1.050 m exact) + Studio Calibration.

Replaces Gate 1 blockout meshes with detailed procedural bmesh geometry matching
`Armored Knight Reference Sheet-4.png`:
  - Double-edged tapered blade (85 cm) with concave fuller, central midrib, distal taper & edge nicks
  - Gothic cruciform crossguard (~22 cm span) with langet, recessed arms, trefoil finials, filigree & bezel
  - Faceted marquise-lozenge ruby gemstones (front & back)
  - Ergonomic oval grip with 16 sculpted helical leather-wrap ridges & grooved steel ferrules
  - Gothic teardrop/shield pommel with stepped border, peen cap & raised 3D fleur-de-lis on both faces
Also applies Gate 1 studio exposure/sky/volume/dust calibrations and clean UV unwrapping.
Saves `sword_v02.blend`.
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

# CHANGE: Resolve modular assets/sword/ paths dynamically (safe under both CLI and MCP exec)
ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\assets\sword"
)
BLEND_DIR = os.path.join(ASSET_DIR, "blend", "archive")


def set_smooth_shading(mesh, angle_deg=35.0):
    """Apply smooth shading to polygons and sharpen high-angle creases cleanly."""
    for poly in mesh.polygons:
        poly.use_smooth = True
    # Use bmesh edge angle check to mark crease edges sharp where needed for clean specular breaks
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) > thresh:
                e.smooth = False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def add_weighted_normal(obj):
    """Add WeightedNormal modifier so beveled metal flats never show shading gradients."""
    mod = obj.modifiers.new("WeightedNormal", type="WEIGHTED_NORMAL")
    mod.keep_sharp = True
    mod.weight = 50


def replace_hero_mesh(name, bm, hero_col, smooth_angle=38.0, use_weighted_normal=True):
    """Create or replace a hero mesh object cleanly at world origin with applied transforms."""
    old = bpy.data.objects.get(name)
    old_mats = list(old.data.materials) if (old and old.type == "MESH") else []
    if old is not None:
        old_mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    if smooth_angle > 0:
        set_smooth_shading(mesh, angle_deg=smooth_angle)
    else:
        for p in mesh.polygons:
            p.use_smooth = False

    obj = bpy.data.objects.new(name, mesh)
    hero_col.objects.link(obj)
    for m in old_mats:
        obj.data.materials.append(m)
    obj["hero"] = True
    if use_weighted_normal and smooth_angle > 0:
        add_weighted_normal(obj)
    return obj


def clamp01(v):
    return max(0.0, min(1.0, v))


def smoothstep(edge0, edge1, x):
    t = clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 1. BLADE: 0.850 m (z = +0.075 to +0.925) with concave fuller, midrib, bevels
# ---------------------------------------------------------------------------
def build_blade(hero_col):
    """Build tapered double-edged longsword blade with concave fuller and spear tip."""
    bm = bmesh.new()
    z_start = 0.075
    z_len = 0.850

    # Non-uniform t-stations: denser around ricasso, fuller fadeout, and tip curve
    t_vals = sorted(set(
        [round(i / 36.0, 5) for i in range(37)]
        + [0.008, 0.018, 0.032, 0.048, 0.065, 0.58, 0.62, 0.65, 0.68, 0.72,
           0.84, 0.87, 0.90, 0.925, 0.945, 0.962, 0.976, 0.988, 0.996]
    ))

    # Subtle authentic combat edge nicks: (t_center, side_sign, depth_m, half_span_t)
    nicks = [
        (0.34,  1.0, 0.00075, 0.009),
        (0.57, -1.0, 0.00090, 0.011),
        (0.76,  1.0, 0.00065, 0.008),
    ]

    rings = []
    for t in t_vals:
        z = z_start + t * z_len

        # Blade half-width profile (5.6 cm at ricasso -> 3.3 cm at 82% -> sharp ogive tip)
        if t < 0.05:
            hw = 0.0285 - 0.0020 * (t / 0.05)
        elif t < 0.82:
            u = (t - 0.05) / 0.77
            hw = 0.0265 * (1.0 - 0.36 * u - 0.03 * u * u)
        else:
            u = (t - 0.82) / 0.18
            hw = 0.01617 * max(0.004, (1.0 - u ** 1.62))

        # Distal spine half-thickness taper (4.2 mm at guard -> 2.1 mm at 82% -> 0.2 mm tip)
        if t < 0.82:
            ht = 0.0042 * (1.0 - 0.48 * (t / 0.82))
        else:
            u = (t - 0.82) / 0.18
            ht = 0.00218 * max(0.05, (1.0 - u ** 1.35))

        # Concave fuller strength: starts cleanly just above langet, tapers out by 66%
        fuller_in = smoothstep(0.018, 0.055, t)
        fuller_out = 1.0 - smoothstep(0.58, 0.68, t)
        fuller_fac = fuller_in * fuller_out
        fuller_hw = min(hw * 0.34, 0.0072 * (1.0 - 0.42 * t))
        fuller_depth = ht * 0.50 * fuller_fac

        # Edge micro-nick modulation on left/right edges
        nick_pos = 0.0
        nick_neg = 0.0
        for nt_c, side, depth, span in nicks:
            dt = abs(t - nt_c)
            if dt < span:
                w = math.cos((dt / span) * (math.pi * 0.5)) ** 2
                if side > 0:
                    nick_pos += depth * w
                else:
                    nick_neg += depth * w

        hw_r = max(0.00025, hw - nick_pos)
        hw_l = max(0.00025, hw - nick_neg)

        # Build 16-vertex closed cross-section ring around perimeter (counter-clockwise in XY)
        # Positive X edge -> Back (+Y) -> Negative X edge -> Front (-Y)
        edge_t = max(0.00012, ht * 0.045)
        bevel_x_r = hw_r * 0.84
        bevel_x_l = hw_l * 0.84
        bevel_y = ht * 0.36
        shoulder_x = max(fuller_hw, hw * 0.28)
        shoulder_y = ht * (0.94 if fuller_fac > 0.05 else 0.72)
        mid_f_x = shoulder_x * 0.50
        mid_f_y = ht - fuller_depth * 0.72 if fuller_fac > 0.05 else ht * 0.88
        center_y = ht - fuller_depth if fuller_fac > 0.05 else ht * 1.05

        pts = [
            # Right cutting edge (+X)
            ( hw_r,        -edge_t),
            ( hw_r,         edge_t),
            # Back face (+Y), right to left
            ( bevel_x_r,    bevel_y),
            ( shoulder_x,   shoulder_y),
            ( mid_f_x,      mid_f_y),
            ( 0.0,          center_y),
            (-mid_f_x,      mid_f_y),
            (-shoulder_x,   shoulder_y),
            (-bevel_x_l,    bevel_y),
            # Left cutting edge (-X)
            (-hw_l,         edge_t),
            (-hw_l,        -edge_t),
            # Front face (-Y), left to right
            (-bevel_x_l,   -bevel_y),
            (-shoulder_x,  -shoulder_y),
            (-mid_f_x,     -mid_f_y),
            ( 0.0,         -center_y),
            ( mid_f_x,     -mid_f_y),
            ( shoulder_x,  -shoulder_y),
            ( bevel_x_r,   -bevel_y),
        ]
        ring = [bm.verts.new((px, py, z)) for (px, py) in pts]
        rings.append(ring)

    n_ring = len(rings[0])
    # Stitch loft quads between consecutive rings
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_ring):
            jn = (j + 1) % n_ring
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # Cap base cleanly (hidden inside crossguard slot) and weld razor spear tip
    bm.faces.new(list(reversed(rings[0])))
    tip_v = bm.verts.new((0.0, 0.0, z_start + z_len + 0.002))
    top_ring = rings[-1]
    for j in range(n_ring):
        jn = (j + 1) % n_ring
        bm.faces.new((top_ring[j], top_ring[jn], tip_v))

    return replace_hero_mesh("SM_KnightLongsword_Blade", bm, hero_col, smooth_angle=32.0)


# ---------------------------------------------------------------------------
# 2. CROSSGUARD: Gothic cruciform quillons + langet + trefoil finials + filigree
# ---------------------------------------------------------------------------
def add_lofted_tube(bm, profile_fn, t_samples, closed_ends=True):
    """Helper: loft a closed 2D profile loop along a parametric function returning list of Vectors."""
    rings = []
    for t in t_samples:
        pts = profile_fn(t)
        rings.append([bm.verts.new(p) for p in pts])
    n = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n):
            jn = (j + 1) % n
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if closed_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return rings


def add_beveled_prism(bm, poly_xz, y_front, y_back, bevel_w=0.0018, bevel_d=0.0020):
    """Helper: extrude an XZ polygon cleanly between y_front and y_back with chamfered front/back rims."""
    cx = sum(p[0] for p in poly_xz) / len(poly_xz)
    cz = sum(p[1] for p in poly_xz) / len(poly_xz)

    def inset_pt(px, pz, amt):
        vx, vz = px - cx, pz - cz
        dist = math.hypot(vx, vz)
        if dist < 1e-6:
            return (px, pz)
        s = max(0.15, (dist - amt) / dist)
        return (cx + vx * s, cz + vz * s)

    inner = [inset_pt(px, pz, bevel_w) for (px, pz) in poly_xz]
    # 4 rings in Y: front face -> front bevel -> back bevel -> back face
    r_f_in  = [bm.verts.new((p[0], y_front,            p[1])) for p in inner]
    r_f_out = [bm.verts.new((p[0], y_front + bevel_d,  p[1])) for p in poly_xz]
    r_b_out = [bm.verts.new((p[0], y_back  - bevel_d,  p[1])) for p in poly_xz]
    r_b_in  = [bm.verts.new((p[0], y_back,             p[1])) for p in inner]

    n = len(poly_xz)
    for ra, rb in ((r_f_in, r_f_out), (r_f_out, r_b_out), (r_b_out, r_b_in)):
        for j in range(n):
            jn = (j + 1) % n
            bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))

    # Cap front and back polygons cleanly via fan to center vertex (quad-friendly, no concave n-gon issues)
    cf = bm.verts.new((cx, y_front, cz))
    cb = bm.verts.new((cx, y_back, cz))
    for j in range(n):
        jn = (j + 1) % n
        bm.faces.new((cf, r_f_in[jn], r_f_in[j]))
        bm.faces.new((cb, r_b_in[j], r_b_in[jn]))


def add_curved_scroll(bm, points_xz, widths, y_center, y_half_thick, y_sign=None):
    """Loft a smooth sculpted 3D gothic scroll/filigree ribbon along an XZ spline."""
    # CHANGE: Added curved 3D scroll loft helper so crossguard finials & filigree flow organically instead of blocky wedges
    n_pts = len(points_xz)
    rings = []
    for i, ((px, pz), w) in enumerate(zip(points_xz, widths)):
        if i == 0:
            tx, tz = points_xz[1][0] - px, points_xz[1][1] - pz
        elif i == n_pts - 1:
            tx, tz = px - points_xz[-2][0], pz - points_xz[-2][1]
        else:
            tx, tz = points_xz[i + 1][0] - points_xz[i - 1][0], points_xz[i + 1][1] - points_xz[i - 1][1]
        tlen = math.hypot(tx, tz) + 1e-8
        nx, nz = -tz / tlen, tx / tlen  # Perpendicular in XZ plane
        # 6-vertex beveled hexagonal cross-section for crisp forged-metal highlights
        hw = w * 0.5
        ht = y_half_thick
        if y_sign is not None:
            # Surface-mounted relief scroll (flat back embedded slightly, domed beveled front)
            yb = y_center
            ym = y_center + y_sign * (ht * 0.65)
            yt = y_center + y_sign * ht
            pts = [
                (px + nx * hw,        yb, pz + nz * hw),
                (px + nx * hw * 0.72, ym, pz + nz * hw * 0.72),
                (px,                  yt, pz),
                (px - nx * hw * 0.72, ym, pz - nz * hw * 0.72),
                (px - nx * hw,        yb, pz - nz * hw),
                (px,                  yb, pz),
            ]
            if y_sign < 0:
                pts = list(reversed(pts))
        else:
            # Symmetric full-thickness finial scroll
            pts = [
                (px + nx * hw,        y_center,            pz + nz * hw),
                (px + nx * hw * 0.62, y_center + ht,       pz + nz * hw * 0.62),
                (px - nx * hw * 0.62, y_center + ht,       pz - nz * hw * 0.62),
                (px - nx * hw,        y_center,            pz - nz * hw),
                (px - nx * hw * 0.62, y_center - ht,       pz - nz * hw * 0.62),
                (px + nx * hw * 0.62, y_center - ht,       pz + nz * hw * 0.62),
            ]
        rings.append([bm.verts.new(p) for p in pts])

    n_seg = len(rings[0])
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def build_crossguard(hero_col):
    """Build ornate gothic crossguard matching Sheet 4 (quillon arms, flowing trefoil finials, filigree, bezel)."""
    bm = bmesh.new()
    z_c = 0.075

    # A) Central gothic diamond escutcheon + sharp upper/lower langet points
    center_poly = [
        ( 0.000, z_c + 0.036),  # Sharp gothic langet peak clasping blade fuller
        ( 0.012, z_c + 0.023),
        ( 0.024, z_c + 0.015),
        ( 0.031, z_c + 0.000),
        ( 0.024, z_c - 0.014),
        ( 0.012, z_c - 0.021),
        ( 0.000, z_c - 0.028),  # Lower point meeting grip ferrule
        (-0.012, z_c - 0.021),
        (-0.024, z_c - 0.014),
        (-0.031, z_c + 0.000),
        (-0.024, z_c + 0.015),
        (-0.012, z_c + 0.023),
    ]
    add_beveled_prism(bm, center_poly, y_front=-0.0135, y_back=0.0135, bevel_w=0.0026, bevel_d=0.0030)

    # Recessed/stepped gothic inner frame diamond + sculpted corner arches on front & back
    inner_diamond = [
        ( 0.000, z_c + 0.026),
        ( 0.016, z_c + 0.011),
        ( 0.022, z_c + 0.000),
        ( 0.016, z_c - 0.011),
        ( 0.000, z_c - 0.020),
        (-0.016, z_c - 0.011),
        (-0.022, z_c + 0.000),
        (-0.016, z_c + 0.011),
    ]
    for sign in (-1.0, 1.0):
        y0 = sign * 0.0125
        y1 = sign * 0.0154
        add_beveled_prism(bm, inner_diamond, min(y0, y1), max(y0, y1), bevel_w=0.0015, bevel_d=0.0010)

        # Raised gothic scrollwork arches flanking the ruby on the central diamond
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                arch_pts = [
                    (sx * 0.003, z_c + sz * 0.0205),
                    (sx * 0.009, z_c + sz * 0.0145),
                    (sx * 0.014, z_c + sz * 0.0075),
                    (sx * 0.017, z_c + sz * 0.0025),
                ]
                if sx < 0:
                    arch_pts = list(reversed(arch_pts))
                add_curved_scroll(bm, arch_pts, [0.0020, 0.0026, 0.0024, 0.0018],
                                  y_center=sign * 0.0145, y_half_thick=0.0016, y_sign=sign)

    # B) Symmetrical Quillon Arms (+X and -X) with recessed fuller channel & raised collars
    arm_t = [i / 22.0 for i in range(23)]
    for side in (-1.0, 1.0):
        def arm_profile(t, s=side):
            x = s * (0.021 + t * 0.080)  # Reaches x = +-0.101 m
            z_off = -0.0016 * math.sin(t * math.pi) + 0.0012 * (t ** 2)
            # Crisp turned gothic collar rings at t=0.14, t=0.52, and t=0.92
            collar = (
                1.0
                + 0.14 * math.exp(-((t - 0.14) / 0.045) ** 2)
                + 0.16 * math.exp(-((t - 0.52) / 0.045) ** 2)
                + 0.22 * math.exp(-((t - 0.92) / 0.055) ** 2)
            )
            hz = (0.0106 * (1.0 - 0.30 * t)) * collar
            hy = (0.0102 * (1.0 - 0.26 * t)) * collar
            groove = hy * 0.26 * (1.0 - 0.65 * (collar - 1.0))
            yz = [
                ( hy * 0.72,  hz),
                ( hy,         hz * 0.62),
                ( hy - groove, hz * 0.25),
                ( hy - groove,-hz * 0.25),
                ( hy,        -hz * 0.62),
                ( hy * 0.72, -hz),
                (-hy * 0.72, -hz),
                (-hy,        -hz * 0.62),
                (-(hy - groove), -hz * 0.25),
                (-(hy - groove),  hz * 0.25),
                (-hy,         hz * 0.62),
                (-hy * 0.72,  hz),
            ]
            if s < 0:
                yz = list(reversed(yz))
            return [Vector((x, py, z_c + z_off + pz)) for (py, pz) in yz]

        add_lofted_tube(bm, arm_profile, arm_t, closed_ends=True)

        # Flowing S-curve raised filigree vine along the front & back channel of each arm
        # CHANGE: Replaced isolated round rivets with continuous sculpted gothic filigree scrollwork
        for y_s in (-1.0, 1.0):
            vine_pts = []
            vine_w = []
            for k in range(11):
                kt = k / 10.0
                vx = side * (0.028 + kt * 0.068)
                vz = z_c - 0.0012 * math.sin(kt * math.pi) + 0.0024 * math.sin(kt * math.tau * 1.5)
                vine_pts.append((vx, vz))
                vine_w.append(0.0024 * (1.0 - 0.25 * kt))
            if side < 0:
                vine_pts = list(reversed(vine_pts))
                vine_w = list(reversed(vine_w))
            add_curved_scroll(bm, vine_pts, vine_w, y_center=y_s * 0.0074, y_half_thick=0.0022, y_sign=y_s)

        # C) Flowing Sculpted Gothic Fleur-de-Lis / Trefoil Finial Tips at x = +-0.098..0.118 m
        # CHANGE: Replaced angular wedge leaves with continuous S-curved gothic finial scrolls
        tx = side * 0.097
        # Smooth spear-leaf central finial lobe
        tip_poly = [
            (tx - side * 0.002,   z_c + 0.0068),
            (tx + side * 0.0075,  z_c + 0.0060),
            (tx + side * 0.0145,  z_c + 0.0032),
            (tx + side * 0.0205,  z_c + 0.0003),
            (tx + side * 0.0145,  z_c - 0.0030),
            (tx + side * 0.0075,  z_c - 0.0058),
            (tx - side * 0.002,   z_c - 0.0065),
        ]
        if side < 0:
            tip_poly = list(reversed(tip_poly))
        add_beveled_prism(bm, tip_poly, -0.0072, 0.0072, bevel_w=0.0015, bevel_d=0.0020)

        # Upper and lower flowing curved gothic C-scroll petals emerging seamlessly from collar
        for v_sign in (-1.0, 1.0):
            curl_pts = [
                (tx - side * 0.004, z_c + v_sign * 0.0042),
                (tx + side * 0.001, z_c + v_sign * 0.0098),
                (tx + side * 0.006, z_c + v_sign * 0.0145),
                (tx + side * 0.011, z_c + v_sign * 0.0140),
                (tx + side * 0.012, z_c + v_sign * 0.0102),
                (tx + side * 0.008, z_c + v_sign * 0.0085),
            ]
            curl_w = [0.0054, 0.0050, 0.0044, 0.0038, 0.0030, 0.0022]
            if side < 0:
                curl_pts = list(reversed(curl_pts))
                curl_w = list(reversed(curl_w))
            add_curved_scroll(bm, curl_pts, curl_w, y_center=0.0, y_half_thick=0.0052, y_sign=None)

    # D) Raised Oval/Lozenge Ruby Bezel Setting + 4 Claw Prongs (Front & Back!)
    for y_s in (-1.0, 1.0):
        segs = 16
        r_outer_x, r_outer_z = 0.0090, 0.0116
        r_inner_x, r_inner_z = 0.0058, 0.0080
        y_base = y_s * 0.0138
        y_top  = y_s * 0.0178

        ring_bo, ring_to, ring_ti, ring_bi = [], [], [], []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            ring_bo.append(bm.verts.new((ca * r_outer_x, y_base, z_c + sa * r_outer_z)))
            ring_to.append(bm.verts.new((ca * (r_outer_x * 0.88), y_top, z_c + sa * (r_outer_z * 0.88))))
            ring_ti.append(bm.verts.new((ca * r_inner_x, y_top, z_c + sa * r_inner_z)))
            ring_bi.append(bm.verts.new((ca * r_inner_x, y_base, z_c + sa * r_inner_z)))

        for i in range(segs):
            inext = (i + 1) % segs
            if y_s > 0:
                bm.faces.new((ring_bo[i], ring_bo[inext], ring_to[inext], ring_to[i]))
                bm.faces.new((ring_to[i], ring_to[inext], ring_ti[inext], ring_ti[i]))
                bm.faces.new((ring_ti[i], ring_ti[inext], ring_bi[inext], ring_bi[i]))
            else:
                bm.faces.new((ring_bo[inext], ring_bo[i], ring_to[i], ring_to[inext]))
                bm.faces.new((ring_to[inext], ring_to[i], ring_ti[i], ring_ti[inext]))
                bm.faces.new((ring_ti[inext], ring_ti[i], ring_bi[i], ring_bi[inext]))

        # 4 sculpted filigree prongs holding the ruby
        for deg in (0, 90, 180, 270):
            ang = math.radians(deg)
            px = math.cos(ang) * 0.0074
            pz = z_c + math.sin(ang) * 0.0098
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0020)
            bmesh.ops.translate(bm, vec=(px, y_s * 0.0176, pz), verts=res["verts"])

    return replace_hero_mesh("SM_KnightLongsword_Crossguard", bm, hero_col, smooth_angle=35.0)


# ---------------------------------------------------------------------------
# 3. RUBY GEMSTONE: Faceted oval-lozenge gem on front & back of crossguard
# ---------------------------------------------------------------------------
def build_ruby(hero_col):
    """Build crisp faceted ruby gemstones seated inside front and back crossguard bezels."""
    bm = bmesh.new()
    z_c = 0.075
    segs = 12
    rx, rz = 0.0064, 0.0086

    for y_s in (-1.0, 1.0):
        y_girdle = y_s * 0.0156
        y_crown  = y_s * 0.0196
        y_pav    = y_s * 0.0115

        girdle = []
        table = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            girdle.append(bm.verts.new((ca * rx, y_girdle, z_c + sa * rz)))
            table.append(bm.verts.new((ca * rx * 0.56, y_crown, z_c + sa * rz * 0.56)))

        v_pav = bm.verts.new((0.0, y_pav, z_c))
        v_top = bm.verts.new((0.0, y_crown + y_s * 0.0005, z_c))

        for i in range(segs):
            inext = (i + 1) % segs
            if y_s > 0:
                bm.faces.new((girdle[i], girdle[inext], table[inext], table[i]))
                bm.faces.new((table[i], table[inext], v_top))
                bm.faces.new((girdle[inext], girdle[i], v_pav))
            else:
                bm.faces.new((girdle[inext], girdle[i], table[i], table[inext]))
                bm.faces.new((table[inext], table[i], v_top))
                bm.faces.new((girdle[i], girdle[inext], v_pav))

    # Flat shading so diamond/ruby facets sparkle cleanly!
    return replace_hero_mesh("SM_KnightLongsword_Ruby", bm, hero_col, smooth_angle=0.0, use_weighted_normal=False)


# ---------------------------------------------------------------------------
# 4. GRIP: Ergonomic oval core with 16 3D ribbed leather wraps + steel ferrules
# ---------------------------------------------------------------------------
def build_grip(hero_col):
    """Build ribbed brown leather-wrapped oval grip with grooved steel upper & lower ferrules."""
    bm = bmesh.new()

    # A) Leather wrap section (z = -0.055 to +0.051, 16 crisp overlapping ribs!)
    z_bot, z_top = -0.055, 0.051
    n_rings = 65   # ~4 rings per rib for smooth rounded ridge + tight dark crevice
    n_seg = 24
    num_ribs = 15.0

    rings = []
    for i in range(n_rings):
        t = i / (n_rings - 1)
        z = z_bot + t * (z_top - z_bot)
        # Ergonomic swell in middle, slightly wider near guard, narrower near pommel
        swell = 1.0 + 0.11 * math.sin(t * math.pi) + 0.06 * (t - 0.5)
        rx_base = 0.0156 * swell
        ry_base = 0.0114 * swell

        ring = []
        for j in range(n_seg):
            ang = (j / n_seg) * math.tau
            # Helical wrap pitch: slight spiral offset around circumference like real leather cord!
            phase = (t * num_ribs + (j / n_seg) * 0.45) * math.tau
            # Rounded asymmetric leather ridge profile with sharp tuck crevice
            rib = 0.5 + 0.5 * math.cos(phase)
            rib_shaped = (rib ** 0.58)
            # Taper rib depth smoothly at top/bottom ferrule junctions
            end_fade = smoothstep(0.0, 0.06, t) * smoothstep(0.0, 0.06, 1.0 - t)
            bump = 0.00145 * rib_shaped * end_fade
            # Subtle vertical leather seam tuck on +X side
            seam = -0.00045 * math.exp(-((ang - 0.0) / 0.14) ** 2) * end_fade

            px = math.cos(ang) * (rx_base + bump + seam)
            py = math.sin(ang) * (ry_base + bump)
            ring.append(bm.verts.new((px, py, z)))
        rings.append(ring)

    for i in range(n_rings - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    # B) Grooved metal ferrules/collars clamping top and bottom of leather grip
    for is_top in (True, False):
        f_z0 = 0.049 if is_top else -0.065
        f_z1 = 0.063 if is_top else -0.053
        f_profile = [
            (0.00, 1.04),
            (0.15, 1.14),
            (0.32, 1.14),
            (0.45, 1.03),  # Decorative turned groove
            (0.58, 1.15),
            (0.82, 1.17 if is_top else 1.12),
            (1.00, 1.06),
        ]
        f_rings = []
        rx0 = 0.0168 if is_top else 0.0154
        ry0 = 0.0124 if is_top else 0.0114
        for ft, rad_mul in f_profile:
            z = f_z0 + ft * (f_z1 - f_z0)
            r = [bm.verts.new((math.cos(j / n_seg * math.tau) * rx0 * rad_mul,
                               math.sin(j / n_seg * math.tau) * ry0 * rad_mul, z))
                 for j in range(n_seg)]
            f_rings.append(r)
        for i in range(len(f_rings) - 1):
            r0, r1 = f_rings[i], f_rings[i + 1]
            for j in range(n_seg):
                jn = (j + 1) % n_seg
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
        bm.faces.new(list(reversed(f_rings[0])))
        bm.faces.new(f_rings[-1])

    return replace_hero_mesh("SM_KnightLongsword_Grip", bm, hero_col, smooth_angle=42.0)


# ---------------------------------------------------------------------------
# 5. POMMEL: Gothic teardrop/shield pommel + stepped frame + 3D Fleur-de-lis
# ---------------------------------------------------------------------------
def add_fleur_de_lis_relief(bm, z_center, y_surface, y_sign, scale=1.0):
    """Sculpt a true 3D raised gothic fleur-de-lis emblem on a pommel face."""
    depth = 0.0028 * scale
    y_a = y_surface
    y_b = y_surface + y_sign * depth
    yf, yb = min(y_a, y_b), max(y_a, y_b)

    # 1. Central spear petal
    center_petal = [
        ( 0.0000,  0.0155),
        ( 0.0034,  0.0095),
        ( 0.0040,  0.0020),
        ( 0.0022, -0.0040),
        ( 0.0038, -0.0105),
        ( 0.0000, -0.0140),
        (-0.0038, -0.0105),
        (-0.0022, -0.0040),
        (-0.0040,  0.0020),
        (-0.0034,  0.0095),
    ]
    poly_c = [(x * scale, z_center + z * scale) for (x, z) in center_petal]
    add_beveled_prism(bm, poly_c, yf, yb, bevel_w=0.0009 * scale, bevel_d=0.0012 * scale)

    # 2. Left & right curling side petals
    for sx in (-1.0, 1.0):
        side_petal = [
            (sx * 0.0025, -0.0025),
            (sx * 0.0055,  0.0055),
            (sx * 0.0105,  0.0085),
            (sx * 0.0138,  0.0052),
            (sx * 0.0132, -0.0005),
            (sx * 0.0100, -0.0032),
            (sx * 0.0092,  0.0012),
            (sx * 0.0072,  0.0030),
            (sx * 0.0048, -0.0028),
        ]
        poly_s = [(x * scale, z_center + z * scale) for (x, z) in side_petal]
        if sx < 0:
            poly_s = list(reversed(poly_s))
        add_beveled_prism(bm, poly_s, yf, yb, bevel_w=0.0007 * scale, bevel_d=0.0011 * scale)

        # Lower side flare feet below the tie bar
        foot_petal = [
            (sx * 0.0022, -0.0052),
            (sx * 0.0072, -0.0068),
            (sx * 0.0088, -0.0110),
            (sx * 0.0056, -0.0118),
            (sx * 0.0024, -0.0082),
        ]
        poly_f = [(x * scale, z_center + z * scale) for (x, z) in foot_petal]
        if sx < 0:
            poly_f = list(reversed(poly_f))
        add_beveled_prism(bm, poly_f, yf, yb, bevel_w=0.0006 * scale, bevel_d=0.0010 * scale)

    # 3. Horizontal cinch tie band across waist of fleur-de-lis
    band = [
        (-0.0088, -0.0026),
        ( 0.0088, -0.0026),
        ( 0.0082, -0.0056),
        (-0.0082, -0.0056),
    ]
    poly_b = [(x * scale, z_center + z * scale) for (x, z) in band]
    y_b2 = y_surface + y_sign * (depth * 1.18)
    add_beveled_prism(bm, poly_b, min(y_a, y_b2), max(y_a, y_b2), bevel_w=0.0006 * scale, bevel_d=0.0010 * scale)


def build_pommel(hero_col):
    """Build gothic teardrop/shield pommel matching Sheet 4 closeup with 3D fleur-de-lis relief."""
    bm = bmesh.new()

    # A) Main gothic teardrop/shield pommel body lofted smoothly from neck (z=-0.062) to apex (z=-0.121)
    # Inverted gothic shield silhouette: narrow neck -> wide rounded gothic shoulders -> pointed bottom!
    profile_z = [
        # (z, half_x, half_y, flat_basin_depth)
        (-0.0620, 0.0145, 0.0112, 0.0000),
        (-0.0675, 0.0138, 0.0108, 0.0000),  # Fluted waist constriction
        (-0.0730, 0.0185, 0.0135, 0.0005),
        (-0.0805, 0.0235, 0.0148, 0.0018),  # Broad upper gothic shoulders
        (-0.0890, 0.0248, 0.0152, 0.0022),  # Widest shield point
        (-0.0985, 0.0226, 0.0145, 0.0020),
        (-0.1075, 0.0175, 0.0126, 0.0012),
        (-0.1145, 0.0108, 0.0095, 0.0002),
        (-0.1195, 0.0055, 0.0055, 0.0000),
    ]

    n_seg = 24
    rings = []
    for z, hx, hy, recess in profile_z:
        ring = []
        for j in range(n_seg):
            a = (j / n_seg) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            # Flatten front/back center slightly into a framed recessed basin for the fleur-de-lis!
            # Rim sits around |cos(a)| > 0.55; basin sits in middle |cos(a)| < 0.55
            basin_w = max(0.0, 1.0 - (abs(ca) / 0.68) ** 2)
            px = ca * hx
            py = sa * (hy - recess * basin_w)
            # Add subtle gothic edge chamfer ridge along side seams (|ca| ~ 1)
            if abs(ca) > 0.88:
                px *= 1.03
            ring.append(bm.verts.new((px, py, z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))

    # Cap bottom into sculpted octagonal peen block (reaches exact z = -0.125 m!)
    peen_ring1 = [bm.verts.new((math.cos(j / n_seg * math.tau) * 0.0068,
                                math.sin(j / n_seg * math.tau) * 0.0068, -0.1225))
                  for j in range(n_seg)]
    peen_ring2 = [bm.verts.new((math.cos(j / n_seg * math.tau) * 0.0042,
                                math.sin(j / n_seg * math.tau) * 0.0042, -0.1250))
                  for j in range(n_seg)]
    for ra, rb in ((rings[-1], peen_ring1), (peen_ring1, peen_ring2)):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
    bm.faces.new(peen_ring2)

    # B) Raised gothic shield border frame + bold 3D Fleur-de-lis on front & back faces
    # CHANGE: Replaced 5 tiny dots with a continuous raised gothic border crest & bolder 1.18x fleur-de-lis matching Sheet 4
    for y_s in (-1.0, 1.0):
        # Bold 3D Fleur-de-lis centered inside pommel shield basin (z = -0.091 m)
        add_fleur_de_lis_relief(bm, z_center=-0.0910, y_surface=y_s * 0.0124, y_sign=y_s, scale=1.18)

        # Continuous raised gothic shield border molding tracing left & right shoulders down to apex
        for sx in (-1.0, 1.0):
            rim_pts = [
                (sx * 0.002, -0.0715),
                (sx * 0.013, -0.0745),
                (sx * 0.020, -0.0815),
                (sx * 0.021, -0.0905),
                (sx * 0.018, -0.1005),
                (sx * 0.011, -0.1095),
                (sx * 0.002, -0.1155),
            ]
            rim_w = [0.0032, 0.0036, 0.0038, 0.0036, 0.0032, 0.0028, 0.0026]
            if sx < 0:
                rim_pts = list(reversed(rim_pts))
                rim_w = list(reversed(rim_w))
            add_curved_scroll(bm, rim_pts, rim_w, y_center=y_s * 0.0118, y_half_thick=0.0028, y_sign=y_s)

    return replace_hero_mesh("SM_KnightLongsword_Pommel", bm, hero_col, smooth_angle=36.0)


# ---------------------------------------------------------------------------
# 6. CLEAN UV UNWRAP FOR ALL HERO PARTS (non-overlapping, uniform texel density)
# ---------------------------------------------------------------------------
def unwrap_hero_uvs(hero_objs):
    """Apply clean Smart UV Project across all hero sword objects for crisp baking & glTF export."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in hero_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]

    # Unwrap each object individually to its own clean UV map (each has its own material/texture slot
    # or shared atlas; individual unwrap first, then we also verify UV layer presence)
    for obj in hero_objs:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.015, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")


# ---------------------------------------------------------------------------
# 7. CALIBRATE GATE 1 STUDIO (Fixes caught from inspecting Gate 1 renders!)
# ---------------------------------------------------------------------------
def calibrate_lookdev_studio(scene):
    """Apply Gate 1 visual review fixes: balanced sky/exposure, crisp subtle volume, dreamy bokeh dust."""
    # Exposure & faster volume stepping on RTX 3050
    scene.view_settings.exposure = -0.35
    scene.cycles.volume_step_rate = 2.5
    scene.cycles.volume_max_steps = 24
    scene.cycles.samples = 96

    # Calibrate World sky reflection strength & volume density (prevents washed-out floor/fog!)
    world = scene.world
    if world and world.use_nodes:
        nt = world.node_tree
        for n in nt.nodes:
            if n.type == "TEX_SKY":
                n.sun_intensity = 0.22
                n.sun_elevation = math.radians(9.0)
                n.aerosol_density = 2.2
            elif n.type == "BACKGROUND":
                # Distinguish reflection background (linked from sky) vs camera backdrop
                if any(l.from_node.type == "TEX_SKY" for l in n.inputs["Color"].links):
                    n.inputs["Strength"].default_value = 0.08
                else:
                    n.inputs["Strength"].default_value = 0.90
            elif n.type == "MAP_RANGE" and abs(n.inputs["To Min"].default_value - 0.012) < 0.01:
                n.inputs["To Min"].default_value = 0.0022  # Silky barely-there volumetric air
            elif n.type == "VALTORGB":
                # Rich dark twilight slate + subtle golden horizon line so steel blade pops!
                elems = n.color_ramp.elements
                if len(elems) >= 4:
                    elems[0].color = (0.008, 0.009, 0.014, 1.0)
                    elems[1].color = (0.095, 0.036, 0.016, 1.0)
                    elems[2].color = (0.016, 0.019, 0.034, 1.0)
                    elems[3].color = (0.007, 0.009, 0.018, 1.0)

    # Calibrate soft golden-hour area lights for rich metallic contrast without clipping
    light_energies = {
        "Key_GoldenHour": 68.0,
        "Rim_SunsetEdge": 145.0,
        "Fill_TwilightSky": 22.0,
        "Accent_HiltKicker": 14.0,
    }
    for lname, energy in light_energies.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.type == "LIGHT":
            lobj.data.energy = energy

    # Replace oversized foreground dust dots with tiny sparse backlit golden bokeh motes
    dust_obj = bpy.data.objects.get("Studio_DustMotes")
    if dust_obj and dust_obj.type == "MESH":
        rng = random.Random(108)
        bm_d = bmesh.new()
        for _ in range(38):
            x = rng.uniform(-0.85, 0.85)
            y = rng.uniform(0.25, 1.35)   # Behind the sword so they sit in soft DOF bokeh!
            z = rng.uniform(-0.05, 0.98)
            rad = rng.uniform(0.0008, 0.0017)
            res = bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=rad)
            bmesh.ops.translate(bm_d, vec=(x, y, z), verts=res["verts"])
        bm_d.to_mesh(dust_obj.data)
        bm_d.free()
        dust_obj.data.update()

    dmat = bpy.data.materials.get("Mat_GoldenDustMotes")
    if dmat and dmat.use_nodes:
        bsdf = next(n for n in dmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Emission Strength"].default_value = 1.4
        bsdf.inputs["Alpha"].default_value = 0.40

    # Refine wet slate floor roughness so reflection is dramatic obsidian-wet, never pale
    fmat = bpy.data.materials.get("Mat_StudioWetSlate")
    if fmat and fmat.use_nodes:
        for n in fmat.node_tree.nodes:
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                c0 = n.color_ramp.elements[0].color
                if c0[0] < 0.03:
                    n.color_ramp.elements[0].color = (0.006, 0.007, 0.010, 1.0)
                    n.color_ramp.elements[1].color = (0.018, 0.020, 0.026, 1.0)

    # Replace square floor with large seamless circular wet-slate disc so no corner cuts behind hero34!
    # CHANGE: Seamless 14m circular horizon disc + reposition Rim_SunsetEdge so it doesn't blow out floor reflection
    floor_obj = bpy.data.objects.get("Studio_WetSlateFloor")
    if floor_obj and floor_obj.type == "MESH":
        bm_f = bmesh.new()
        bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=48, radius1=7.5, radius2=7.5, depth=0.05)
        bmesh.ops.translate(bm_f, vec=(0.0, 0.0, -0.170), verts=bm_f.verts)
        bm_f.to_mesh(floor_obj.data)
        bm_f.free()
        floor_obj.data.update()

    rim_obj = bpy.data.objects.get("Rim_SunsetEdge")
    if rim_obj and rim_obj.type == "LIGHT":
        rim_obj.location = Vector((1.55, 1.35, 1.35))
        rim_obj.rotation_euler = (Vector((0.0, 0.0, 0.42)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()
        rim_obj.data.energy = 110.0

    # Fine-tune Hilt Macro and Blade Blood camera framing so full pommel + crossguard sit comfortably inside frame
    cam_tweaks = {
        "Cam_Hero34":     ((-1.02, -1.32, 0.22), (0.0, 0.0, 0.36)),
        "Cam_HiltMacro":  ((-0.12, -0.68, -0.01), (0.0, 0.0, -0.015)),
        "Cam_BladeBlood": ((-0.32, -0.68, 0.46), (0.0, 0.0, 0.54)),
    }
    for cname, (cloc, tloc) in cam_tweaks.items():
        cobj = bpy.data.objects.get(cname)
        tobj = bpy.data.objects.get(f"Target_{cname}")
        if cobj:
            cobj.location = Vector(cloc)
        if tobj:
            tobj.location = Vector(tloc)


def main():
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Sword")
    if hero_col is None:
        raise RuntimeError("Hero_Sword collection missing — run 01_blockout_and_studio.py first.")

    calibrate_lookdev_studio(scene)

    objs = [
        build_blade(hero_col),
        build_crossguard(hero_col),
        build_ruby(hero_col),
        build_grip(hero_col),
        build_pommel(hero_col),
    ]
    unwrap_hero_uvs(objs)

    # Calculate exact per-part and total triangle counts & bounding dimensions
    dg = bpy.context.evaluated_depsgraph_get()
    part_stats = {}
    total_tris = 0
    z_min, z_max, x_min, x_max = 1e9, -1e9, 1e9, -1e9
    for o in objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        tris = len(em.loop_triangles)
        part_stats[o.name] = tris
        total_tris += tris
        for v in em.vertices:
            wv = o.matrix_world @ v.co
            z_min = min(z_min, wv.z)
            z_max = max(z_max, wv.z)
            x_min = min(x_min, wv.x)
            x_max = max(x_max, wv.x)
        eo.to_mesh_clear()

    os.makedirs(BLEND_DIR, exist_ok=True)
    out_blend = os.path.join(BLEND_DIR, "sword_v02.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {
        "saved": out_blend,
        "part_tris": part_stats,
        "total_hero_tris": total_tris,
        "total_length_m": round(z_max - z_min, 4),
        "crossguard_span_m": round(x_max - x_min, 4),
        "z_range": [round(z_min, 4), round(z_max, 4)],
    }


result = main()
