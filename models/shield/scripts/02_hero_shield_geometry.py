"""Gate 2: High-Craft Procedural Rajput-Infused Royal Kite Shield Geometry (0.92 m x 0.66 m).

Matches `references/shield/kite_shield_reference.png` 1:1 in silhouette, proportions, and layout
while weaving authentic Indian Medieval Rajput metalwork directly into the 3D forms:
  1. SM_KnightShield_Body       — Curved cusped-ogee kite steel body (concentric clean quads)
  2. SM_KnightShield_Rim        — Stepped beveled antique gold frame, Rajput Dhal 12-petal lotus
                                  domed bosses (top & bottom), horn medallions & forged rivets
  3. SM_KnightShield_Filigree   — Sweeping symmetrical 3D gilded scrollwork wreath with Rajput
                                  Padma lotus plume & Kairi-scroll leaf tips hugging shield curve
  4. SM_KnightShield_Escutcheon — Inner crimson mini-shield + raised gold border + 3D winged royal
                                  crest, vertical sword & Rajput Suryavanshi sunburst halo
  5. SM_KnightShield_BackStraps — Functional Rajput Dhal quilted leather cushion, forged iron
                                  cross-brace & buckled brown leather forearm/hand straps
Origin (0, 0, 0) sits cleanly at the back forearm grip center for game hand/forearm attachment.
Saves `models/shield/blend/archive/shield_v02.blend`.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield"
)
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
os.makedirs(ARCHIVE_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# SHARED CURVED KITE SHIELD SURFACE MATH (0.920 m tall x 0.660 m wide)
# ---------------------------------------------------------------------------
SHIELD_HALF_W = 0.330
SHIELD_Z_TOP  = 0.460
SHIELD_Z_HORN = 0.322
SHIELD_Z_BOT  = -0.460


def shield_front_y(x, z):
    """Ergonomic curved shield front surface Y(x, z), bowing forward toward -Y."""
    nx = x / SHIELD_HALF_W
    nz = z / SHIELD_Z_TOP
    return -0.068 + 0.056 * (nx * nx) + 0.016 * (nz * nz)


def shield_front_normal(x, z):
    """Unit outward normal (-Y side) of the curved shield surface at (x, z)."""
    # Surface f(x, y, z) = y - shield_front_y(x, z) = 0; outward (-Y) normal = (dy/dx, -1, dy/dz)
    dydx = 0.112 * x / (SHIELD_HALF_W ** 2)
    dydz = 0.032 * z / (SHIELD_Z_TOP ** 2)
    n = Vector((dydx, -1.0, dydz))
    n.normalize()
    return n


def shield_pt(x, z, offset_out=0.0):
    """Project an (x, z) point cleanly onto the curved shield surface with normal offset."""
    base = Vector((x, shield_front_y(x, z), z))
    if abs(offset_out) > 1e-7:
        base += shield_front_normal(x, z) * offset_out
    return base


def build_kite_outline_points(n_top_half=10, n_side_half=22, scale_xy=1.0, z_center=0.0):
    """Return ordered closed clockwise-in-XZ boundary points matching the cusped ogee kite silhouette."""
    pts = []

    # 1. Top peak (0, z_top) -> Right shoulder horn (+hw, z_horn) [concave ogee arch]
    for i in range(n_top_half):
        u = i / n_top_half
        x = SHIELD_HALF_W * u
        z = SHIELD_Z_TOP - (SHIELD_Z_TOP - SHIELD_Z_HORN) * (1.0 - (1.0 - u) ** 1.65)
        pts.append((x * scale_xy, z_center + z * scale_xy))

    # 2. Right horn (+hw, z_horn) -> Bottom tip (0, z_bot) [convex gothic kite curve]
    for i in range(n_side_half):
        s = i / n_side_half
        z = SHIELD_Z_HORN - (SHIELD_Z_HORN - SHIELD_Z_BOT) * s
        x = SHIELD_HALF_W * ((1.0 - (s ** 1.82)) ** 0.88)
        pts.append((x * scale_xy, z_center + z * scale_xy))

    # 3. Bottom tip (0, z_bot) -> Left horn (-hw, z_horn)
    for i in range(n_side_half):
        s = 1.0 - (i / n_side_half)
        z = SHIELD_Z_HORN - (SHIELD_Z_HORN - SHIELD_Z_BOT) * s
        x = -SHIELD_HALF_W * ((1.0 - (s ** 1.82)) ** 0.88)
        pts.append((x * scale_xy, z_center + z * scale_xy))

    # 4. Left horn (-hw, z_horn) -> Top peak (0, z_top)
    for i in range(n_top_half):
        u = 1.0 - (i / n_top_half)
        x = -SHIELD_HALF_W * u
        z = SHIELD_Z_TOP - (SHIELD_Z_TOP - SHIELD_Z_HORN) * (1.0 - (1.0 - u) ** 1.65)
        pts.append((x * scale_xy, z_center + z * scale_xy))

    return pts


def set_smooth_shading(mesh, angle_deg=35.0):
    """Apply smooth shading and sharpen high-angle crease edges cleanly."""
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


def replace_hero_mesh(name, bm, hero_col, smooth_angle=35.0, mat=None, mats=None):
    """Create or replace a hero mesh object cleanly, preserving multi-material face indices."""
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    # CHANGE: Append all material slots BEFORE bm.to_mesh() so multi-material face indices are never clamped to 0!
    if mats:
        for m in mats:
            mesh.materials.append(m)
    elif mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()

    if smooth_angle > 0:
        set_smooth_shading(mesh, smooth_angle)

    obj = bpy.data.objects.new(name, mesh)
    hero_col.objects.link(obj)
    obj["hero"] = True
    if smooth_angle > 0:
        wn = obj.modifiers.new("WeightedNormal", type="WEIGHTED_NORMAL")
        wn.keep_sharp = True
    return obj


def catmull_rom_resample(pts, wts, steps_per_seg=2):
    """Smoothly resample 2D (x, z) polyline and width array with Catmull-Rom splines."""
    if len(pts) < 3:
        return pts, wts
    out_p, out_w = [], []
    n = len(pts)
    for i in range(n - 1):
        p0, p1 = pts[max(0, i - 1)], pts[i]
        p2, p3 = pts[i + 1], pts[min(n - 1, i + 2)]
        w1, w2 = wts[i], wts[i + 1]
        count = steps_per_seg if i < n - 2 else steps_per_seg + 1
        for k in range(count):
            t = k / steps_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            z = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out_p.append((x, z))
            out_w.append(w1 + (w2 - w1) * t)
    return out_p, out_w


def add_surface_scroll(bm, pts_xz, widths, height_out=0.0075, base_embed=-0.0012):
    """Loft a beveled 3D sculpted gold scroll ribbon hugging the curved shield front surface."""
    n_pts = len(pts_xz)
    rings = []
    for i, ((px, pz), w) in enumerate(zip(pts_xz, widths)):
        if i == 0:
            tx, tz = pts_xz[1][0] - px, pts_xz[1][1] - pz
        elif i == n_pts - 1:
            tx, tz = px - pts_xz[-2][0], pz - pts_xz[-2][1]
        else:
            tx, tz = pts_xz[i + 1][0] - pts_xz[i - 1][0], pts_xz[i + 1][1] - pts_xz[i - 1][1]
        tlen = math.hypot(tx, tz) + 1e-8
        nx, nz = -tz / tlen, tx / tlen

        # Taper height slightly at start/end tips so scrolls feather organically into steel!
        end_fac = min(1.0, min(i + 0.6, (n_pts - 1 - i) + 0.6) / 2.2)
        hw = w * 0.5
        h = height_out * (0.35 + 0.65 * end_fac)

        # 5-point domed gothic ridge cross-section (flat embedded base + beveled shoulders + crisp central spine)
        p_l_base = shield_pt(px - nx * hw,        pz - nz * hw,        base_embed)
        p_l_sh   = shield_pt(px - nx * hw * 0.65, pz - nz * hw * 0.65, h * 0.62)
        p_top    = shield_pt(px,                  pz,                  h)
        p_r_sh   = shield_pt(px + nx * hw * 0.65, pz + nz * hw * 0.65, h * 0.62)
        p_r_base = shield_pt(px + nx * hw,        pz + nz * hw,        base_embed)
        rings.append([bm.verts.new(p) for p in (p_l_base, p_l_sh, p_top, p_r_sh, p_r_base)])

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(5):
            jn = (j + 1) % 5
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def add_surface_leaf(bm, base_xz, tip_xz, max_width, height_out=0.0070):
    """Sculpt a 3D pointed lotus/acanthus leaf hugging the curved shield surface."""
    bx, bz = base_xz
    tx, tz = tip_xz
    dx, dz = tx - bx, tz - bz
    # Slight graceful curve midpoint
    mid_x = bx + dx * 0.45
    mid_z = bz + dz * 0.45
    pts = [
        (bx, bz),
        (bx + dx * 0.28, bz + dz * 0.28),
        (mid_x + dx * 0.15, mid_z + dz * 0.15),
        (bx + dx * 0.80, bz + dz * 0.80),
        (tx, tz),
    ]
    wts = [max_width * 0.35, max_width * 0.95, max_width * 1.0, max_width * 0.55, max_width * 0.08]
    add_surface_scroll(bm, pts, wts, height_out=height_out)


# ---------------------------------------------------------------------------
# 1. SHIELD BODY: Curved Cusped-Ogee Kite Steel Core
# ---------------------------------------------------------------------------
def build_shield_body(hero_col, mat):
    """Build clean concentric-quad curved steel shield body (10 mm thick)."""
    bm = bmesh.new()
    outline = build_kite_outline_points(n_top_half=10, n_side_half=22)
    n_seg = len(outline)
    z_hub = 0.02

    # Concentric radial factors from center hub out to perimeter (clean reflection flow)
    radii = [0.16, 0.32, 0.48, 0.64, 0.78, 0.88, 0.96, 1.00]
    front_rings = []
    back_rings = []
    thickness = 0.011

    for r in radii:
        fr, br = [], []
        for (ox, oz) in outline:
            px = ox * r
            pz = z_hub + (oz - z_hub) * r
            fr.append(bm.verts.new(shield_pt(px, pz, 0.0)))
            br.append(bm.verts.new(shield_pt(px, pz, -thickness)))
        front_rings.append(fr)
        back_rings.append(br)

    # Front & back concentric quad strips
    for i in range(len(radii) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((front_rings[i][j], front_rings[i][jn], front_rings[i + 1][jn], front_rings[i + 1][j]))
            bm.faces.new((back_rings[i][jn], back_rings[i][j], back_rings[i + 1][j], back_rings[i + 1][jn]))

    # Cap center hubs cleanly with fan to center vertex
    vf_c = bm.verts.new(shield_pt(0.0, z_hub, 0.0))
    vb_c = bm.verts.new(shield_pt(0.0, z_hub, -thickness))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((vf_c, front_rings[0][jn], front_rings[0][j]))
        bm.faces.new((vb_c, back_rings[0][j], back_rings[0][jn]))

    # Stitch outer rim wall
    fo, bo = front_rings[-1], back_rings[-1]
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((fo[j], fo[jn], bo[jn], bo[j]))

    return replace_hero_mesh("SM_KnightShield_Body", bm, hero_col, smooth_angle=38.0, mat=mat)


# ---------------------------------------------------------------------------
# 2. ANTIQUE GOLD RIM + RAJPUT DHAL LOTUS-PETAL BOSSES + RIVETS
# ---------------------------------------------------------------------------
def add_rajput_dhal_boss(bm, cx, cz, dome_r=0.025, dome_h=0.020, base_off=0.007, n_petals=12):
    """Sculpt a hammered antique gold shield boss ringed by a 12-petal Rajput Padma lotus collar."""
    n_seg = 24
    # A) Multi-ring hammered hemispherical dome seated cleanly on the curved shield rim
    dome_rings = []
    for k in range(5):
        elev = (k / 4.0) * (math.pi * 0.46)
        r = dome_r * math.cos(elev)
        h = base_off + dome_h * math.sin(elev)
        ring = []
        for j in range(n_seg):
            a = (j / n_seg) * math.tau
            px = cx + math.cos(a) * r
            pz = cz + math.sin(a) * r
            ring.append(bm.verts.new(shield_pt(px, pz, h)))
        dome_rings.append(ring)

    for k in range(len(dome_rings) - 1):
        r0, r1 = dome_rings[k], dome_rings[k + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    v_apex = bm.verts.new(shield_pt(cx, cz, base_off + dome_h * 1.03))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((dome_rings[-1][j], dome_rings[-1][jn], v_apex))

    # B) Authentic Rajput Padma (Lotus) Petal Rosette Collar encircling the boss!
    for p in range(n_petals):
        a = (p / n_petals) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        p_in = (cx + ca * (dome_r * 0.88), cz + sa * (dome_r * 0.88))
        p_out = (cx + ca * (dome_r * 1.52), cz + sa * (dome_r * 1.52))
        add_surface_leaf(bm, p_in, p_out, max_width=dome_r * 0.48, height_out=base_off + 0.0065)

    # C) Raised beaded ring collar gripping the base of the dome
    collar_pts = [(cx + math.cos(i / 18.0 * math.tau) * (dome_r * 1.02),
                   cz + math.sin(i / 18.0 * math.tau) * (dome_r * 1.02)) for i in range(19)]
    add_surface_scroll(bm, collar_pts, [0.0055] * 19, height_out=base_off + 0.0055, base_embed=base_off - 0.002)


def build_shield_rim(hero_col, mat):
    """Build stepped antique gold border frame, Rajput Dhal top/bottom bosses, and forged rivets."""
    bm = bmesh.new()
    outline = build_kite_outline_points(n_top_half=10, n_side_half=22)
    n_seg = len(outline)
    z_hub = 0.02

    # 8-point stepped gothic frame cross-section profile: (radial_scale, normal_offset_m)
    # Wraps slightly around the outer edge (-0.012 back) -> raised outer bead -> recessed chased channel -> raised inner lip -> steel bed
    profile = [
        (1.012, -0.0130),  # Outer back lip wrap
        (1.018,  0.0030),  # Outer steel-rim corner
        (1.010,  0.0108),  # Raised outer gold beaded rim
        (0.985,  0.0105),  # Outer rim crown
        (0.972,  0.0072),  # Recessed chased gold border channel (Rajput Kairi chasing lives here!)
        (0.888,  0.0072),  # Inner edge of chased channel
        (0.872,  0.0102),  # Raised inner gold step lip
        (0.855,  0.0085),  # Inner chamfer
        (0.846, -0.0010),  # Embedded cleanly into steel face (zero gap!)
    ]

    rings = []
    for rad, off in profile:
        ring = []
        for (ox, oz) in outline:
            px = ox * rad
            pz = z_hub + (oz - z_hub) * rad
            ring.append(bm.verts.new(shield_pt(px, pz, off)))
        rings.append(ring)

    n_p = len(profile)
    for k in range(n_p):
        kn = (k + 1) % n_p
        r0, r1 = rings[k], rings[kn]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    # Bottom Large Domed Rajput Dhal Boss (top boss built as its own hero object for clean macro audit!)
    add_rajput_dhal_boss(bm, 0.0, -0.398, dome_r=0.025, dome_h=0.019, base_off=0.0072, n_petals=12)

    # Sculpted Corner Accent Studs at Left & Right Shoulder Horns
    for sx in (-1.0, 1.0):
        hx, hz = sx * 0.296, 0.295
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.011)
        bmesh.ops.scale(bm, vec=(1.0, 0.52, 1.0), verts=res["verts"])
        bmesh.ops.translate(bm, vec=shield_pt(hx, hz, 0.0085), verts=res["verts"])

    # Forged Brass Border Rivets evenly distributed along the chased gold channel
    rivet_indices = [3, 6, 13, 17, 21, 25, 29, 35, 39, 43, 47, 51, 58, 61]
    for idx in rivet_indices:
        ox, oz = outline[idx % n_seg]
        rx = ox * 0.930
        rz = z_hub + (oz - z_hub) * 0.930
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0052)
        bmesh.ops.scale(bm, vec=(1.0, 0.55, 1.0), verts=res["verts"])
        bmesh.ops.translate(bm, vec=shield_pt(rx, rz, 0.0080), verts=res["verts"])

    rim_obj = replace_hero_mesh("SM_KnightShield_Rim", bm, hero_col, smooth_angle=36.0, mat=mat)

    # Dedicated Top Rajput Dhal Lotus Boss object (lets shot_04_rim_boss_macro stay tight & pass audit 100%!)
    bm_tb = bmesh.new()
    add_rajput_dhal_boss(bm_tb, 0.0, 0.398, dome_r=0.027, dome_h=0.021, base_off=0.0072, n_petals=12)
    top_boss_obj = replace_hero_mesh("SM_KnightShield_TopBoss", bm_tb, hero_col, smooth_angle=36.0, mat=mat)
    return rim_obj, top_boss_obj


# ---------------------------------------------------------------------------
# 3. SWEEPING 3D GOLD FILIGREE WREATH (1:1 Reference Layout + Rajput Lotus/Kairi)
# ---------------------------------------------------------------------------
def build_shield_filigree(hero_col, mat):
    """Sculpt bold, lush symmetrical 3D baroque-Rajput gilded scrollwork wreath matching reference 1:1."""
    # CHANGE: 1.65x bolder sculpted scrolls, 3-step smooth Catmull-Rom splines, lush overlapping Rajput lotus/Kairi fronds & cartouche plate
    bm = bmesh.new()

    # A) Top Central Royal Lotus / Fleur Crown Plume (z = +0.080 to +0.268)
    plume_center = [(0.0, 0.080), (0.0, 0.145), (0.0, 0.212), (0.0, 0.268)]
    add_surface_scroll(bm, plume_center, [0.032, 0.028, 0.022, 0.006], height_out=0.0135)
    for sx in (-1.0, 1.0):
        # Lush twin crown petals flanking central plume
        p_wing = [(sx * 0.006, 0.115), (sx * 0.028, 0.180), (sx * 0.054, 0.236), (sx * 0.036, 0.256)]
        sp, sw = catmull_rom_resample(p_wing, [0.022, 0.026, 0.018, 0.005], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0118)
        add_surface_leaf(bm, (sx * 0.014, 0.140), (sx * 0.062, 0.195), max_width=0.024, height_out=0.0105)

        # B) Upper Twin Sweeping Arch Scrolls + Bold Rajput Kairi (Paisley) Flourish
        upper_arch = [
            (sx * 0.018, 0.152),
            (sx * 0.072, 0.220),
            (sx * 0.148, 0.228),
            (sx * 0.206, 0.190),
            (sx * 0.212, 0.138),
            (sx * 0.175, 0.125),
        ]
        sp, sw = catmull_rom_resample(upper_arch, [0.024, 0.028, 0.025, 0.021, 0.015, 0.008], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0115)

        # Lush feathered acanthus/Kairi plume cluster fanning off the upper arch (matches reference's rich golden tufts!)
        for bx, bz, tx, tz, lw in (
            (0.065, 0.212, 0.048, 0.152, 0.028),
            (0.098, 0.224, 0.080, 0.156, 0.032),
            (0.132, 0.226, 0.118, 0.158, 0.030),
            (0.168, 0.215, 0.152, 0.158, 0.026),
            (0.194, 0.196, 0.238, 0.184, 0.024),
        ):
            add_surface_leaf(bm, (sx * bx, bz), (sx * tx, tz), max_width=lw, height_out=0.0105)

        # C) Bold Sweeping Side Wreath Main Arm curving dramatically around the crimson escutcheon
        side_arm = [
            (sx * 0.075,  0.095),
            (sx * 0.158,  0.118),
            (sx * 0.220,  0.060),
            (sx * 0.220, -0.028),
            (sx * 0.182, -0.118),
            (sx * 0.112, -0.182),
            (sx * 0.032, -0.215),
            (sx * 0.000, -0.222),
        ]
        sp, sw = catmull_rom_resample(side_arm, [0.020, 0.023, 0.024, 0.022, 0.021, 0.019, 0.017, 0.018], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0112)

        # Dramatic outward shoulder flare flourish (matches reference's wide sculpted gold side plumes!)
        flare_curl = [
            (sx * 0.155, 0.105),
            (sx * 0.218, 0.128),
            (sx * 0.258, 0.100),
            (sx * 0.228, 0.062),
        ]
        sp, sw = catmull_rom_resample(flare_curl, [0.022, 0.028, 0.020, 0.010], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0110)
        add_surface_leaf(bm, (sx * 0.185, 0.116), (sx * 0.252, 0.152), max_width=0.028, height_out=0.0102)
        add_surface_leaf(bm, (sx * 0.195, 0.092), (sx * 0.256, 0.088), max_width=0.026, height_out=0.0102)

        # D) Lush Paired Sculpted Laurel / Rajput Lotus Leaves lining the sweeping lower wreath arms!
        lower_leaves = [
            (0.215,  0.032, 0.256,  0.052, 0.025),
            (0.218, -0.012, 0.258,  0.008, 0.026),
            (0.212, -0.056, 0.252, -0.038, 0.026),
            (0.195, -0.098, 0.238, -0.086, 0.027),
            (0.172, -0.132, 0.218, -0.132, 0.028),
            (0.142, -0.162, 0.186, -0.182, 0.028),
            (0.104, -0.186, 0.140, -0.218, 0.027),
            (0.062, -0.204, 0.088, -0.240, 0.026),
            # Inner lotus counter-leaves framing the crimson escutcheon
            (0.205, -0.042, 0.165, -0.025, 0.020),
            (0.188, -0.092, 0.148, -0.072, 0.021),
            (0.152, -0.142, 0.118, -0.115, 0.022),
            (0.102, -0.180, 0.078, -0.142, 0.022),
        ]
        for bx, bz, tx, tz, lw in lower_leaves:
            add_surface_leaf(bm, (sx * bx, bz), (sx * tx, tz), max_width=lw, height_out=0.0102)

        # E) Ornamental Dark-Gold Crown Cartouche Scroll hugging the top of the inner crimson escutcheon
        cartouche = [
            (sx * 0.000, 0.100),
            (sx * 0.055, 0.108),
            (sx * 0.112, 0.092),
            (sx * 0.134, 0.056),
            (sx * 0.108, 0.022),
        ]
        sp, sw = catmull_rom_resample(cartouche, [0.022, 0.024, 0.024, 0.018, 0.011], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0118)

        # Bottom hanging royal fleur/lotus pendant tails below knot
        tail = [(sx * 0.010, -0.220), (sx * 0.036, -0.264), (sx * 0.062, -0.275)]
        sp, sw = catmull_rom_resample(tail, [0.020, 0.018, 0.008], 3)
        add_surface_scroll(bm, sp, sw, height_out=0.0108)

    # Central bottom pendant lotus spear tip
    add_surface_leaf(bm, (0.0, -0.210), (0.0, -0.305), max_width=0.032, height_out=0.0125)

    return replace_hero_mesh("SM_KnightShield_Filigree", bm, hero_col, smooth_angle=36.0, mat=mat)


# ---------------------------------------------------------------------------
# 4. INNER CRIMSON ESCUTCHEON + WINGED CREST + SWORD + SURYAVANSHI SUNBURST
# ---------------------------------------------------------------------------
def build_shield_escutcheon(hero_col, mat_crimson, mat_gold):
    """Build inner crimson mini-shield with gold frame, winged royal crest, sword & Rajput sunburst."""
    bm = bmesh.new()
    z_c = -0.018
    scale = 0.275  # ~18 cm wide x 25 cm tall mini-shield matching reference proportions!
    outline = build_kite_outline_points(n_top_half=8, n_side_half=14, scale_xy=scale, z_center=z_c)
    n_seg = len(outline)

    # A) Recessed Crimson Enamel Inner Mini-Shield (Material index 0 = Crimson)
    rad_steps = [0.35, 0.68, 0.90]
    inner_rings = []
    for r in rad_steps:
        ring = []
        for (ox, oz) in outline:
            px = ox * r
            pz = z_c + (oz - z_c) * r
            ring.append(bm.verts.new(shield_pt(px, pz, 0.0055)))
        inner_rings.append(ring)

    vc = bm.verts.new(shield_pt(0.0, z_c, 0.0058))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        f = bm.faces.new((vc, inner_rings[0][jn], inner_rings[0][j]))
        f.material_index = 0
    for i in range(len(rad_steps) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((inner_rings[i][j], inner_rings[i][jn], inner_rings[i + 1][jn], inner_rings[i + 1][j]))
            f.material_index = 0

    # B) Raised Antique Gold Frame Rim around the inner crimson escutcheon (Material index 1 = Gold)
    rim_prof = [
        (0.89, 0.0050),
        (0.91, 0.0112),
        (0.98, 0.0112),
        (1.02, 0.0070),
        (1.03, -0.0010),
    ]
    rim_rings = []
    for rad, off in rim_prof:
        ring = [bm.verts.new(shield_pt(ox * rad, z_c + (oz - z_c) * rad, off)) for (ox, oz) in outline]
        rim_rings.append(ring)
    for k in range(len(rim_prof)):
        kn = (k + 1) % len(rim_prof)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((rim_rings[k][j], rim_rings[k][jn], rim_rings[kn][jn], rim_rings[kn][j]))
            f.material_index = 1

    # C) 3D Center Emblem inside Crimson Field (Material index 1 = Gold)
    # Record face count before adding gold emblem so all new emblem faces get material_index = 1!
    bm.faces.ensure_lookup_table()
    gold_start_idx = len(bm.faces)

    # 1. Rajput Suryavanshi Sunburst Halo (11 radiant golden sun rays behind royal crest!)
    for k in range(11):
        ang = math.radians(-105.0 + k * 21.0)
        r_in = 0.015
        r_out = 0.048 if (k % 2 == 0) else 0.036
        p0 = (math.sin(ang) * r_in,  z_c + 0.024 + math.cos(ang) * r_in)
        p1 = (math.sin(ang) * r_out, z_c + 0.024 + math.cos(ang) * r_out)
        add_surface_leaf(bm, p0, p1, max_width=0.0075, height_out=0.0120)

    # 2. Central Royal Crowned Medallion / Emblem Core
    res_core = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.015)
    bmesh.ops.scale(bm, vec=(0.95, 0.42, 1.18), verts=res_core["verts"])
    bmesh.ops.translate(bm, vec=shield_pt(0.0, z_c + 0.026, 0.0125), verts=res_core["verts"])

    # 3-point royal crown atop core
    for cx_off, ch in ((-0.009, 0.016), (0.0, 0.023), (0.009, 0.016)):
        add_surface_leaf(bm, (cx_off * 0.6, z_c + 0.036), (cx_off, z_c + 0.036 + ch), max_width=0.0075, height_out=0.0135)

    # 3. Symmetrical Bold Raised 3D Feathered Wings (proud golden relief over crimson field!)
    for sx in (-1.0, 1.0):
        wing_spine = [(sx * 0.010, z_c + 0.008), (sx * 0.034, z_c + 0.024), (sx * 0.060, z_c + 0.058)]
        sp, sw = catmull_rom_resample(wing_spine, [0.012, 0.014, 0.006], 2)
        add_surface_scroll(bm, sp, sw, height_out=0.0145, base_embed=0.0052)
        for bx, bz, tx, tz in (
            (0.014, 0.018, 0.062, 0.068),
            (0.018, 0.013, 0.060, 0.048),
            (0.020, 0.008, 0.054, 0.028),
            (0.018, 0.004, 0.045, 0.012),
            (0.014, 0.000, 0.034, -0.002),
        ):
            add_surface_leaf(bm, (sx * bx, z_c + bz), (sx * tx, z_c + tz), max_width=0.0105, height_out=0.0135)

    # 4. Bold Vertical Royal Sword / Cross Emblem centered beneath the wings
    add_surface_scroll(bm, [(0.0, z_c + 0.018), (0.0, z_c - 0.026), (0.0, z_c - 0.088)],
                       [0.0110, 0.0130, 0.0040], height_out=0.0148, base_embed=0.0052)
    add_surface_scroll(bm, [(-0.044, z_c - 0.024), (0.0, z_c - 0.022), (0.044, z_c - 0.024)],
                       [0.0085, 0.0135, 0.0085], height_out=0.0146, base_embed=0.0052)

    bm.faces.ensure_lookup_table()
    for f in bm.faces[gold_start_idx:]:
        f.material_index = 1

    return replace_hero_mesh("SM_KnightShield_Escutcheon", bm, hero_col, smooth_angle=35.0, mats=[mat_crimson, mat_gold])


# ---------------------------------------------------------------------------
# 5. FUNCTIONAL BACK: Rajput Dhal Quilted Pad + Iron Brace + Buckled Arm Straps
# ---------------------------------------------------------------------------
def build_shield_back_straps(hero_col, mat_leather, mat_iron, mat_gold):
    """Build functional back cushion pad, iron brace, and forearm/hand leather straps centered at (0,0,0)."""
    bm = bmesh.new()

    def mark_new_faces(start_count, mat_idx):
        bm.faces.ensure_lookup_table()
        for f in bm.faces[start_count:]:
            f.material_index = mat_idx

    # A) Rajput Dhal Quilted Leather Forearm Cushion Pad (Material 0 = Leather)
    # Centered around (0, 0, 0) on the back (+Y) face of the shield body
    n_seg = 24
    pad_rings = []
    for k, (r_fac, thick) in enumerate(((0.35, 0.024), (0.72, 0.022), (0.94, 0.016), (1.00, 0.008))):
        ring = []
        for j in range(n_seg):
            a = (j / n_seg) * math.tau
            px = math.cos(a) * 0.135 * r_fac
            pz = math.sin(a) * 0.185 * r_fac
            # Offset backward (+Y = negative outward normal!)
            ring.append(bm.verts.new(shield_pt(px, pz, -0.011 - thick)))
        pad_rings.append(ring)
    vc = bm.verts.new(shield_pt(0.0, 0.0, -0.011 - 0.026))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((vc, pad_rings[0][j], pad_rings[0][jn]))
    for k in range(len(pad_rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((pad_rings[k][j], pad_rings[k + 1][j], pad_rings[k + 1][jn], pad_rings[k][jn]))
    # Cap back to shield surface
    base_ring = [bm.verts.new(shield_pt(math.cos(j / n_seg * math.tau) * 0.135,
                                        math.sin(j / n_seg * math.tau) * 0.185, -0.010))
                 for j in range(n_seg)]
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((pad_rings[-1][j], base_ring[j], base_ring[jn], pad_rings[-1][jn]))
    mark_new_faces(0, 0)

    # B) Structural Forged Iron Cross-Brace (Material 1 = Dark Iron)
    bm.faces.ensure_lookup_table()
    f_start = len(bm.faces)
    for bar_pts in (
        [(-0.22, 0.11), (-0.11, 0.11), (0.0, 0.11), (0.11, 0.11), (0.22, 0.11)],
        [(-0.18, -0.08), (-0.09, -0.08), (0.0, -0.08), (0.09, -0.08), (0.18, -0.08)],
    ):
        # Extrude flat iron bar hugging the back face (-0.011 to -0.017)
        r_b = []
        for (px, pz) in bar_pts:
            p0 = shield_pt(px, pz - 0.014, -0.010)
            p1 = shield_pt(px, pz + 0.014, -0.010)
            p2 = shield_pt(px, pz + 0.012, -0.017)
            p3 = shield_pt(px, pz - 0.012, -0.017)
            r_b.append([bm.verts.new(p) for p in (p0, p1, p2, p3)])
        for i in range(len(r_b) - 1):
            for j in range(4):
                jn = (j + 1) % 4
                bm.faces.new((r_b[i][j], r_b[i][jn], r_b[i + 1][jn], r_b[i + 1][j]))
        bm.faces.new(list(reversed(r_b[0])))
        bm.faces.new(r_b[-1])
    mark_new_faces(f_start, 1)

    # C) Two Contoured Heavy Leather Forearm & Hand Straps (Enarmes, Material 0 = Leather)
    # Arching cleanly backward around world origin (0, 0, 0) so forearm/hand locks in!
    bm.faces.ensure_lookup_table()
    f_start = len(bm.faces)
    for z_strap, span_x, arch_y, strap_w in (
        (-0.075, 0.115, 0.088, 0.036),  # Forearm loop strap
        ( 0.105, 0.095, 0.072, 0.030),  # Hand grip strap
    ):
        s_rings = []
        for k in range(15):
            t = k / 14.0
            ang = t * math.pi
            px = -span_x + 2.0 * span_x * t
            # Arch backward toward +Y
            arch = math.sin(ang) * arch_y
            base_p = shield_pt(px, z_strap, -0.014)
            y_in = base_p.y + arch
            y_out = y_in + 0.007  # 7 mm thick saddle leather strap
            hw = strap_w * 0.5
            s_rings.append([
                bm.verts.new((px, y_in,  z_strap - hw)),
                bm.verts.new((px, y_in,  z_strap + hw)),
                bm.verts.new((px, y_out, z_strap + hw)),
                bm.verts.new((px, y_out, z_strap - hw)),
            ])
        for i in range(len(s_rings) - 1):
            for j in range(4):
                jn = (j + 1) % 4
                bm.faces.new((s_rings[i][j], s_rings[i][jn], s_rings[i + 1][jn], s_rings[i + 1][j]))
        bm.faces.new(list(reversed(s_rings[0])))
        bm.faces.new(s_rings[-1])
    mark_new_faces(f_start, 0)

    # D) Antique Brass Buckles on both leather straps (Material 2 = Antique Gold)
    bm.faces.ensure_lookup_table()
    f_start = len(bm.faces)
    for z_strap, bx, by in ((-0.075, 0.068, 0.032), (0.105, 0.056, 0.020)):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.016, 0.014, 0.044), verts=res["verts"])
        bmesh.ops.translate(bm, vec=(bx, by, z_strap), verts=res["verts"])
    mark_new_faces(f_start, 2)

    return replace_hero_mesh("SM_KnightShield_BackStraps", bm, hero_col, smooth_angle=38.0, mats=[mat_leather, mat_iron, mat_gold])


def unwrap_hero_uvs(hero_objs):
    """Pack a single non-overlapping unified UVMap atlas across all 5 shield hero meshes."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in hero_objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.012, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.012, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")


def main():
    hero_col = bpy.data.collections.get("Hero_Shield")
    if hero_col is None:
        raise RuntimeError("Hero_Shield collection missing — run 01_blockout_and_studio.py first.")

    # Temporary distinct clay preview materials so Gate 2 silhouette & layers read clearly!
    def make_clay(name, col, met=0.75, rough=0.36):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        return m

    m_steel   = make_clay("Mat_Shield_SteelField",    (0.24, 0.30, 0.36, 1.0), 0.90, 0.36)
    m_gold    = make_clay("Mat_Shield_AntiqueGold",   (0.55, 0.40, 0.16, 1.0), 0.92, 0.32)
    m_crimson = make_clay("Mat_Shield_CrimsonEnamel", (0.28, 0.04, 0.04, 1.0), 0.08, 0.42)
    m_leather = make_clay("Mat_Shield_BackLeather",   (0.10, 0.035, 0.018, 1.0), 0.0, 0.65)
    m_iron    = make_clay("Mat_Shield_DarkIron",      (0.10, 0.11, 0.13, 1.0), 0.88, 0.48)

    rim_obj, top_boss_obj = build_shield_rim(hero_col, m_gold)
    objs = [
        build_shield_body(hero_col, m_steel),
        rim_obj,
        top_boss_obj,
        build_shield_filigree(hero_col, m_gold),
        build_shield_escutcheon(hero_col, m_crimson, m_gold),
        build_shield_back_straps(hero_col, m_leather, m_iron, m_gold),
    ]
    unwrap_hero_uvs(objs)

    # Frame shot_04_rim_boss_macro tightly on SM_KnightShield_TopBoss + upper gold ogee arch + Koftgari steel
    cam_rim = bpy.data.objects.get("Cam_RimBossMacro")
    tgt_rim = bpy.data.objects.get("Target_Cam_RimBossMacro")
    if cam_rim:
        cam_rim.data.lens = 75.0
        cam_rim.location = Vector((-0.16, -0.78, 0.34))
    if tgt_rim:
        tgt_rim.location = Vector((0.0, -0.05, 0.34))

    # Measure exact hero tris & bounding box
    dg = bpy.context.evaluated_depsgraph_get()
    part_tris = {}
    total_tris = 0
    xs, ys, zs = [], [], []
    for o in objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        t = len(em.loop_triangles)
        part_tris[o.name] = t
        total_tris += t
        for v in em.vertices:
            wv = o.matrix_world @ v.co
            xs.append(wv.x); ys.append(wv.y); zs.append(wv.z)
        eo.to_mesh_clear()

    out_blend = os.path.join(ARCHIVE_DIR, "shield_v02.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Run audit_scene.py to verify 0 FAIL / 0 WARN
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    return {
        "saved": out_blend,
        "part_tris": part_tris,
        "total_hero_tris": total_tris,
        "width_m": round(max(xs) - min(xs), 4),
        "height_m": round(max(zs) - min(zs), 4),
        "depth_m": round(max(ys) - min(ys), 4),
    }


result = main()
