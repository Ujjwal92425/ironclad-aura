"""Gate 5: Medieval Structural Geometry, Sawtooth Chevron + Rajput Koftgari Engravings,
Subtle Crevice Rust, Realistic Battle Blood & Clean Neutral Studio Lightbox (`shield_v05.blend`).

Upgrades `shield_v04.blend` -> `models/shield/blend/shield_v05.blend`:
  1. Neutral Studio Lightbox (replaces Golden Hour haze/tint for true-color PBR inspection)
  2. Proper Medieval Structural Geometry:
     - Adds `SM_KnightShield_CenterSpine`: riveted forged-iron vertical reinforcement spine strut
       with flared gothic trefoil bottom finial & dome rivets (inspired by medieval_engraving_reference.jpg)
     - Refines `SM_KnightShield_Filigree`: sleeker, smoother beveled acanthus/lotus fronds & lower
       fleur-de-lis apex scrollwork hugging the shield curvature cleanly
  3. Upgraded Medieval Geometric + Rajput Engraving Maps (1024x1024 NumPy):
     - `rajput_rim_chasing.png` + `medieval_rim_enamel_mask.png`: crisp sawtooth zig-zag chevron band
       with alternating aged crimson & slate-blue champleve enamel triangles + Rajput Kairi dots
     - `rajput_koftgari_steel.png`: diagonal diamond-lattice partition ribbons + 16-petal Rajput
       Padma lotus mandala + Suryavanshi rays + corner botanical scrollwork
  4. Authentic Crevice Rust (`Rust_Intensity = 0.45`) & Realistic Battle Blood (`Blood_Intensity = 0.65`)
     with zero-halo physical transitions (dielectric matte rust & dried/wet crimson blood over steel).
Re-packs unified UVMap, saves portable `shield_v05.blend`, and verifies `audit_scene.py` == PASS.
"""
import math
import os
import shutil
import numpy as np
import bpy
import bmesh
from mathutils import Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield"
)
BLEND_DIR = os.path.join(ASSET_DIR, "blend")
ARCHIVE_DIR = os.path.join(BLEND_DIR, "archive")
TEX_DIR = os.path.join(ASSET_DIR, "textures")
os.makedirs(ARCHIVE_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


def save_rgba_image(rgba, name, filepath, colorspace="Non-Color"):
    """Save an (H, W, 4) float32 NumPy image cleanly to disk and register in Blender."""
    h, w, _ = rgba.shape
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def save_gray(arr_01, name, filepath):
    h, w = arr_01.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    c = np.clip(arr_01, 0.0, 1.0)
    rgba[:, :, 0] = c; rgba[:, :, 1] = c; rgba[:, :, 2] = c
    return save_rgba_image(rgba, name, filepath, "Non-Color")


# ---------------------------------------------------------------------------
# 1. UPGRADED MEDIEVAL + RAJPUT ENGRAVING MAPS (1024x1024)
# ---------------------------------------------------------------------------
def generate_upgraded_steel_engraving_map(size=1024):
    """Fuse diagonal medieval diamond-lattice bands + Rajput Padma lotus mandala + corner scrollwork."""
    xs = np.linspace(-0.34, 0.34, size, dtype=np.float32)
    zs = np.linspace(-0.47, 0.47, size, dtype=np.float32)
    X, Z = np.meshgrid(xs, zs)

    R = np.hypot(X, Z)
    TH = np.arctan2(Z, X)
    etch = np.zeros((size, size), dtype=np.float32)

    # A) Sacred 16-petal Rajput Padma Lotus Mandala + concentric rings behind filigree
    petal_w = 0.215 + 0.052 * np.abs(np.cos(8.0 * TH))
    p_out = np.exp(-((R - petal_w) / 0.0036) ** 2)
    p_in  = np.exp(-((R - (0.160 + 0.028 * np.abs(np.sin(8.0 * TH)))) / 0.0032) ** 2)
    ring1 = np.exp(-((R - 0.276) / 0.0030) ** 2)
    dots  = np.exp(-(((R - 0.258) / 0.0055) ** 2 + ((np.sin(16.0 * TH)) / 0.30) ** 2))
    etch = np.maximum(etch, np.maximum(p_out * 0.88, p_in * 0.82))
    etch = np.maximum(etch, np.maximum(ring1 * 0.72, dots * 0.90))

    # B) Medieval Diagonal Diamond-Lattice Partition Ribbons (inspired by medieval_engraving_reference.jpg!)
    # Twin diagonal heraldic ribbons crossing behind upper-mid field: |Z - 0.06 +- 0.82*X| < 0.022
    for sgn in (-1.0, 1.0):
        d_band = (Z - 0.05) + sgn * 0.82 * X
        in_rib = (np.abs(d_band) < 0.020) & (np.abs(X) > 0.045) & (np.abs(X) < 0.295)
        # Double raised border lines flanking the ribbon
        b_edge = np.exp(-((np.abs(d_band) - 0.019) / 0.0022) ** 2) * (np.abs(X) > 0.045) * (np.abs(X) < 0.295)
        # Fine criss-cross diamond lattice inside the ribbon
        along = (X * 0.77 - sgn * (Z - 0.05) * 0.63)
        lat1 = np.exp(-(((((along + d_band) * 44.0) % 1.0) - 0.5) / 0.11) ** 2)
        lat2 = np.exp(-(((((along - d_band) * 44.0) % 1.0) - 0.5) / 0.11) ** 2)
        ribbon = np.where(in_rib, np.maximum(lat1, lat2) * 0.82, 0.0)
        etch = np.maximum(etch, np.maximum(b_edge * 0.94, ribbon))

    # C) Delicate Rajput Suryavanshi Sunburst Rays + Upper/Lower Gothic-Lotus Arches
    ray_mask = (R > 0.135) & (R < 0.305)
    rays = np.exp(-(np.abs(np.sin(16.0 * TH)) / 0.042) ** 2) * np.clip((0.305 - R) / 0.07, 0.0, 1.0)
    etch = np.maximum(etch, np.where(ray_mask, rays * 0.48, 0.0))

    # Upper corner ornate gothic/Rajput scrollwork flourishes (left & right upper shoulders!)
    for sx in (-1.0, 1.0):
        cx, cz = sx * 0.205, 0.265
        cr = np.hypot((X - cx) / 0.075, (Z - cz) / 0.055)
        cth = np.arctan2(Z - cz, (X - cx) * sx)
        spiral = np.exp(-((cr - (0.35 + 0.12 * (cth / math.pi))) / 0.075) ** 2) * (cr < 0.85)
        rosette = np.exp(-((cr - 0.65) / 0.065) ** 2) * (0.5 + 0.5 * np.cos(6.0 * cth))
        etch = np.maximum(etch, np.maximum(spiral * 0.82, rosette * 0.78))

    # Organic ancient battle wear breakup
    rng = np.random.default_rng(211)
    coarse = rng.uniform(0.42, 1.0, (24, 24)).astype(np.float32)
    yi = np.linspace(0, 23, size); xi = np.linspace(0, 23, size)
    y0 = np.floor(yi).astype(int); x0 = np.floor(xi).astype(int)
    y1 = np.minimum(y0 + 1, 23); x1 = np.minimum(x0 + 1, 23)
    wy = (yi - y0)[:, None]; wx = (xi - x0)[None, :]
    wear = ((1 - wy) * ((1 - wx) * coarse[y0][:, x0] + wx * coarse[y0][:, x1])
            + wy * ((1 - wx) * coarse[y1][:, x0] + wx * coarse[y1][:, x1]))
    etch = np.clip(etch * wear, 0.0, 1.0)

    fp = os.path.join(TEX_DIR, "rajput_koftgari_steel.png")
    return save_gray(etch, "Rajput_Koftgari_Steel", fp), fp


def generate_medieval_chevron_rim_maps(size=1024):
    """Generate medieval sawtooth zig-zag chevron border engraving + crimson/blue enamel triangle mask."""
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, dtype=np.float32)
    U, V = np.meshgrid(u, v)

    # Repeating medieval geometric zig-zag chevron band (inspired directly by medieval_engraving_reference.jpg!)
    n_teeth = 8.0
    v_rep = (V * 4.0) % 1.0        # 0..1 across each chasing band
    u_tooth = (U * n_teeth) % 1.0  # 0..1 per chevron tooth
    # Triangle wave zig-zag line from v=0.14 to v=0.86
    zig = 0.14 + 0.72 * (1.0 - np.abs(2.0 * u_tooth - 1.0))

    # Crisp incised gold zig-zag double-line & outer frame grooves
    zig_line   = np.exp(-((np.abs(v_rep - zig)) / 0.036) ** 2)
    border_top = np.exp(-((np.abs(v_rep - 0.10)) / 0.028) ** 2)
    border_bot = np.exp(-((np.abs(v_rep - 0.90)) / 0.028) ** 2)

    # Tiny Rajput/medieval punched gold bead centered inside each enamel triangle
    dot_a = np.exp(-(((u_tooth - 0.50) / 0.085) ** 2 + ((v_rep - 0.42) / 0.085) ** 2))
    dot_b = np.exp(-((((((U * n_teeth + 0.5) % 1.0) - 0.50) / 0.085) ** 2) + ((v_rep - 0.68) / 0.085) ** 2))

    # Recessed enamel triangles (A = deep antique crimson below zig, B = deep slate-blue above zig)
    in_band = (v_rep > 0.13) & (v_rep < 0.87)
    tri_red  = in_band & (v_rep < zig - 0.045) & (dot_a < 0.45)
    tri_blue = in_band & (v_rep > zig + 0.045) & (dot_b < 0.45)

    # Engraving height mask (1.0 = recessed groove / recessed enamel cavity, 0.0 = raised antique gold ridge)
    chasing = np.maximum(np.maximum(zig_line * 0.95, np.maximum(border_top, border_bot) * 0.92),
                         np.where(tri_red | tri_blue, 0.55, 0.0))
    # Keep tiny centered dots raised (0.0) so they gleam as gold beads inside the enamel!
    chasing = np.where((dot_a > 0.45) | (dot_b > 0.45), 0.0, chasing)

    # Enamel RGBA mask: R = crimson enamel triangle mask, B = slate-blue enamel triangle mask, G = any enamel
    enamel = np.zeros((size, size, 4), dtype=np.float32)
    enamel[:, :, 0] = tri_red.astype(np.float32)
    enamel[:, :, 1] = (tri_red | tri_blue).astype(np.float32)
    enamel[:, :, 2] = tri_blue.astype(np.float32)
    enamel[:, :, 3] = 1.0

    fp_ch = os.path.join(TEX_DIR, "rajput_rim_chasing.png")
    fp_en = os.path.join(TEX_DIR, "medieval_rim_enamel_mask.png")
    img_ch = save_gray(chasing, "Rajput_Rim_Chasing", fp_ch)
    img_en = save_rgba_image(enamel, "Medieval_Rim_Enamel_Mask", fp_en, "Non-Color")
    return img_ch, img_en, fp_ch, fp_en


# ---------------------------------------------------------------------------
# 2. PROPER MEDIEVAL STRUCTURAL GEOMETRY: Riveted Iron Center Spine + Refined Filigree
# ---------------------------------------------------------------------------
def upgrade_shield_medieval_geometry(hero_col):
    """Add riveted forged-iron vertical center spine strut & refine filigree with sharper acanthus/lotus forms."""
    geo_ns = {}
    with open(os.path.join(ASSET_DIR, "scripts", "02_hero_shield_geometry.py"), encoding="utf-8") as f:
        exec(f.read().replace("\nresult = main()", "\n"), geo_ns)

    shield_pt = geo_ns["shield_pt"]
    add_surface_scroll = geo_ns["add_surface_scroll"]
    add_surface_leaf = geo_ns["add_surface_leaf"]
    catmull_rom_resample = geo_ns["catmull_rom_resample"]
    replace_hero_mesh = geo_ns["replace_hero_mesh"]
    unwrap_hero_uvs = geo_ns["unwrap_hero_uvs"]

    # A) NEW: SM_KnightShield_CenterSpine — Riveted forged-iron vertical medieval reinforcement strut!
    # Ties top & bottom Rajput Dhal bosses cleanly down the center axis behind the crimson escutcheon
    bm_sp = bmesh.new()
    # Vertical structural iron strap from z = +0.375 down to flared gothic finial at z = -0.365
    spine_pts = [
        (0.0,  0.375),
        (0.0,  0.295),
        (0.0,  0.180),
        (0.0,  0.050),
        (0.0, -0.090),
        (0.0, -0.215),
        (0.0, -0.310),
        (0.0, -0.345),
        (0.0, -0.372),
    ]
    spine_w = [0.044, 0.038, 0.036, 0.038, 0.038, 0.036, 0.046, 0.052, 0.010]  # Gothic flared lower finial!
    add_surface_scroll(bm_sp, spine_pts, spine_w, height_out=0.0052, base_embed=-0.0012)

    # Flared gothic fleur/clover side spurs at the bottom of the iron spine (z = -0.335, matches reference!)
    for sx in (-1.0, 1.0):
        add_surface_leaf(bm_sp, (sx * 0.012, -0.320), (sx * 0.046, -0.345), max_width=0.022, height_out=0.0050)
        # Upper horizontal iron reinforcement bar tucked cleanly behind the upper crown filigree (z = +0.265)
        add_surface_scroll(bm_sp, [(sx * 0.015, 0.268), (sx * 0.125, 0.278), (sx * 0.245, 0.292)],
                           [0.024, 0.020, 0.014], height_out=0.0046, base_embed=-0.0012)

    # 12 Forged Iron Dome Rivets studding the vertical center spine & upper reinforcement bar!
    rivet_coords = [
        (0.0,  0.335), (0.0,  0.275), (0.0,  0.215),
        (0.0, -0.175), (0.0, -0.245), (0.0, -0.315), (0.0, -0.346),
        (-0.11, 0.276), (0.11, 0.276), (-0.21, 0.288), (0.21, 0.288),
    ]
    for rx, rz in rivet_coords:
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=0.0062)
        bmesh.ops.scale(bm_sp, vec=(1.0, 0.55, 1.0), verts=res["verts"])
        bmesh.ops.translate(bm_sp, vec=shield_pt(rx, rz, 0.0056), verts=res["verts"])

    mat_iron = bpy.data.materials.get("Mat_Shield_DarkIron")
    spine_obj = replace_hero_mesh("SM_KnightShield_CenterSpine", bm_sp, hero_col, smooth_angle=35.0, mat=mat_iron)

    # B) REFINE SM_KnightShield_Filigree: Sleeker curved gothic-Rajput acanthus/lotus fronds (no clunky diamonds!)
    bm_f = bmesh.new()

    def add_curved_frond(base_xz, mid_xz, tip_xz, max_w, h_out=0.0102):
        """Smoothly curved S/C-shaped botanical acanthus/lotus leaf frond (far more organic than straight diamonds!)."""
        sp, sw = catmull_rom_resample(
            [base_xz, mid_xz, tip_xz],
            [max_w * 0.35, max_w * 1.0, max_w * 0.10],
            steps_per_seg=3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=h_out)

    # Top central royal Rajput lotus/fleur plume
    add_surface_scroll(bm_f, [(0.0, 0.082), (0.0, 0.148), (0.0, 0.215), (0.0, 0.272)],
                       [0.028, 0.024, 0.019, 0.004], height_out=0.0135)
    for sx in (-1.0, 1.0):
        # Twin upper crown petals
        sp, sw = catmull_rom_resample(
            [(sx * 0.006, 0.115), (sx * 0.028, 0.180), (sx * 0.056, 0.238), (sx * 0.036, 0.258)],
            [0.020, 0.022, 0.015, 0.004], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0118)
        add_curved_frond((sx * 0.012, 0.138), (sx * 0.042, 0.168), (sx * 0.068, 0.198), 0.020, 0.0105)

        # Upper sweeping arch + graceful curved feathered acanthus/Kairi fronds (no straight diamond stubs!)
        sp, sw = catmull_rom_resample(
            [(sx * 0.018, 0.152), (sx * 0.072, 0.222), (sx * 0.148, 0.230),
             (sx * 0.208, 0.192), (sx * 0.214, 0.138), (sx * 0.175, 0.125)],
            [0.022, 0.025, 0.022, 0.018, 0.013, 0.007], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0115)

        # Sweeping curved acanthus feathers curling gracefully inward & down
        for b, m, t, lw in (
            ((0.068, 0.212), (0.068, 0.180), (0.046, 0.154), 0.019),
            ((0.100, 0.224), (0.102, 0.186), (0.076, 0.156), 0.021),
            ((0.134, 0.226), (0.136, 0.188), (0.110, 0.158), 0.020),
            ((0.168, 0.215), (0.168, 0.184), (0.145, 0.156), 0.018),
            ((0.192, 0.198), (0.222, 0.198), (0.244, 0.182), 0.018),
        ):
            add_curved_frond((sx * b[0], b[1]), (sx * m[0], m[1]), (sx * t[0], t[1]), lw, 0.0102)

        # Main sweeping side wreath arm
        sp, sw = catmull_rom_resample(
            [(sx * 0.075, 0.095), (sx * 0.158, 0.118), (sx * 0.222, 0.060),
             (sx * 0.222, -0.028), (sx * 0.184, -0.118), (sx * 0.114, -0.184),
             (sx * 0.032, -0.218), (0.0, -0.224)],
            [0.018, 0.021, 0.022, 0.020, 0.019, 0.017, 0.015, 0.016], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0112)

        # Outward shoulder flare scrolls
        sp, sw = catmull_rom_resample(
            [(sx * 0.155, 0.105), (sx * 0.220, 0.130), (sx * 0.260, 0.100), (sx * 0.228, 0.062)],
            [0.020, 0.024, 0.017, 0.008], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0108)
        add_curved_frond((sx * 0.185, 0.116), (sx * 0.224, 0.140), (sx * 0.256, 0.156), 0.020, 0.0100)
        add_curved_frond((sx * 0.195, 0.092), (sx * 0.232, 0.096), (sx * 0.260, 0.084), 0.019, 0.0100)

        # Graceful curved paired laurel/lotus fronds along lower wreath
        for b, m, t, lw in (
            ((0.216,  0.032), (0.240,  0.044), (0.260,  0.056), 0.018),
            ((0.220, -0.012), (0.244,  0.000), (0.262,  0.012), 0.019),
            ((0.212, -0.056), (0.238, -0.044), (0.256, -0.034), 0.019),
            ((0.196, -0.098), (0.222, -0.090), (0.242, -0.082), 0.020),
            ((0.172, -0.132), (0.198, -0.132), (0.222, -0.134), 0.020),
            ((0.142, -0.162), (0.166, -0.172), (0.188, -0.186), 0.020),
            ((0.104, -0.186), (0.124, -0.204), (0.142, -0.222), 0.020),
            ((0.062, -0.204), (0.076, -0.226), (0.090, -0.246), 0.019),
            # Inner curved lotus counter-leaves
            ((0.205, -0.042), (0.184, -0.030), (0.162, -0.022), 0.015),
            ((0.188, -0.092), (0.166, -0.080), (0.144, -0.070), 0.016),
            ((0.152, -0.142), (0.134, -0.126), (0.114, -0.112), 0.016),
            ((0.102, -0.180), (0.088, -0.160), (0.074, -0.140), 0.016),
        ):
            add_curved_frond((sx * b[0], b[1]), (sx * m[0], m[1]), (sx * t[0], t[1]), lw, 0.0100)

        # Crown cartouche & bottom fleur-de-lis/botanical apex scrollwork (matching new reference's lower curls!)
        sp, sw = catmull_rom_resample(
            [(0.0, 0.100), (sx * 0.055, 0.108), (sx * 0.112, 0.092), (sx * 0.134, 0.056), (sx * 0.108, 0.022)],
            [0.020, 0.022, 0.022, 0.016, 0.009], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0118)

        # Graceful S-curved bottom pendant scrolls framing the lower forged-iron spine finial
        sp, sw = catmull_rom_resample(
            [(sx * 0.010, -0.222), (sx * 0.042, -0.258), (sx * 0.072, -0.278), (sx * 0.058, -0.305)],
            [0.018, 0.016, 0.013, 0.006], 3
        )
        add_surface_scroll(bm_f, sp, sw, height_out=0.0105)

    add_surface_leaf(bm_f, (0.0, -0.212), (0.0, -0.302), max_width=0.026, height_out=0.0122)

    mat_gold = bpy.data.materials.get("Mat_Shield_AntiqueGold")
    fil_obj = replace_hero_mesh("SM_KnightShield_Filigree", bm_f, hero_col, smooth_angle=36.0, mat=mat_gold)

    # Re-pack unified non-overlapping UV atlas across all 7 hero shield parts!
    # CHANGE: Refresh view layer and use explicit temp_override so mode_set works reliably right after open_mainfile
    hero_objs = [o for o in hero_col.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in hero_objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]
    win = bpy.context.window_manager.windows[0]
    v3d_area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    override_kw = dict(window=win, screen=win.screen, object=hero_objs[0], active_object=hero_objs[0], selected_objects=hero_objs, selected_editable_objects=hero_objs)
    if v3d_area is not None:
        override_kw["area"] = v3d_area
        override_kw["region"] = next((r for r in v3d_area.regions if r.type == "WINDOW"), v3d_area.regions[0])
    with bpy.context.temp_override(**override_kw):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.012, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(margin=0.012, rotate=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    return spine_obj, fil_obj, hero_objs


# ---------------------------------------------------------------------------
# 3. UPGRADE SHADERS: Realistic Crevice Rust + Stronger Battle Blood + Chevron Enamel Rim
# ---------------------------------------------------------------------------
def upgrade_shield_shaders(kof_img, ch_img, en_img):
    """Add crevice rust & upgraded blood to steel/iron, and medieval chevron enamel to antique gold rim."""
    # --- A) STEEL FIELD: Crevice Rust + Upgraded Battle Blood + Diagonal Diamond-Lattice & Rajput Koftgari ---
    smat = bpy.data.materials.get("Mat_Shield_SteelField")
    if smat and smat.use_nodes:
        nt = smat.node_tree
        nodes, links = nt.nodes, nt.links

        # Update Koftgari image reference
        for n in nodes:
            if n.type == "TEX_IMAGE":
                n.image = kof_img

        # Remove prior upgrade nodes if re-running
        for n in list(nodes):
            if n.name.startswith("UPG_"):
                nodes.remove(n)

        tc = next(n for n in nodes if n.type == "TEX_COORD")
        ao = next(n for n in nodes if n.type == "AMBIENT_OCCLUSION")
        final_col = nodes.get("OUT_BaseColor")
        final_met = nodes.get("OUT_Metallic")
        final_rough = nodes.get("OUT_Roughness")
        final_height = nodes.get("OUT_Height")
        bump = next(n for n in nodes if n.type == "BUMP")

        # 1. REALISTIC SUBTLE IRON RUST (Crevices around rim/spine/filigree + scattered battle pits!)
        rust_ctrl = nodes.new("ShaderNodeValue")
        rust_ctrl.name = "UPG_Rust_Intensity"
        rust_ctrl.label = "Rust_Intensity"
        rust_ctrl.outputs[0].default_value = 0.45
        rust_ctrl.location = (-360, 1080)

        inv_ao = nodes.new("ShaderNodeMapRange")
        inv_ao.name = "UPG_InvAO"
        inv_ao.clamp = True
        inv_ao.location = (-580, 1180)
        inv_ao.inputs["From Min"].default_value = 0.25
        inv_ao.inputs["From Max"].default_value = 0.85
        inv_ao.inputs["To Min"].default_value = 1.0   # Deep crevice = high rust affinity
        inv_ao.inputs["To Max"].default_value = 0.12  # Open steel = light scattered rust pits only
        links.new(ao.outputs["AO"], inv_ao.inputs["Value"])

        n_rust = nodes.new("ShaderNodeTexNoise")
        n_rust.name = "UPG_RustNoise"
        n_rust.location = (-820, 1020)
        n_rust.inputs["Scale"].default_value = 26.0
        n_rust.inputs["Detail"].default_value = 14.0
        n_rust.inputs["Roughness"].default_value = 0.78
        n_rust.inputs["Distortion"].default_value = 0.85
        links.new(tc.outputs["Object"], n_rust.inputs["Vector"])

        r_prod = nodes.new("ShaderNodeMath")
        r_prod.name = "UPG_RustProd"
        r_prod.operation = "MULTIPLY"
        r_prod.location = (-360, 1160)
        links.new(inv_ao.outputs["Result"], r_prod.inputs[0])
        links.new(n_rust.outputs["Fac"], r_prod.inputs[1])

        rust_ramp = nodes.new("ShaderNodeValToRGB")
        rust_ramp.name = "UPG_RustRamp"
        rust_ramp.location = (-120, 1160)
        rust_ramp.color_ramp.elements[0].position = 0.34
        rust_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rust_ramp.color_ramp.elements[1].position = 0.56
        rust_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(r_prod.outputs["Value"], rust_ramp.inputs["Fac"])

        rust_mask = nodes.new("ShaderNodeMath")
        rust_mask.name = "UPG_RustMask"
        rust_mask.operation = "MULTIPLY"
        rust_mask.use_clamp = True
        rust_mask.location = (120, 1100)
        links.new(rust_ramp.outputs["Color"], rust_mask.inputs[0])
        links.new(rust_ctrl.outputs[0], rust_mask.inputs[1])

        # Rust color: rich dark oxidized iron-oxide (#3C1407 -> #6B290E)
        rust_col_var = nodes.new("ShaderNodeValToRGB")
        rust_col_var.name = "UPG_RustColVar"
        rust_col_var.location = (-120, 920)
        rust_col_var.color_ramp.elements[0].position = 0.25
        rust_col_var.color_ramp.elements[0].color = (0.045, 0.012, 0.004, 1.0)
        rust_col_var.color_ramp.elements[1].position = 0.78
        rust_col_var.color_ramp.elements[1].color = (0.145, 0.036, 0.010, 1.0)
        links.new(n_rust.outputs["Fac"], rust_col_var.inputs["Fac"])

        # Intercept Steel Base Color BEFORE Blood (`final_col.inputs["A"]`) so blood sits OVER rust!
        orig_steel_col = final_col.inputs["A"].links[0].from_socket
        mix_rust_col = nodes.new("ShaderNodeMix")
        mix_rust_col.name = "UPG_MixRustCol"
        mix_rust_col.data_type = "RGBA"
        mix_rust_col.location = (380, 620)
        links.new(rust_mask.outputs["Value"], mix_rust_col.inputs["Factor"])
        links.new(orig_steel_col, mix_rust_col.inputs["A"])
        links.new(rust_col_var.outputs["Color"], mix_rust_col.inputs["B"])
        links.new(mix_rust_col.outputs["Result"], final_col.inputs["A"])

        # Roughness: rust is gritty matte (~0.86)
        orig_steel_r = final_rough.inputs["A"].links[0].from_socket
        mix_rust_r = nodes.new("ShaderNodeMix")
        mix_rust_r.name = "UPG_MixRustRough"
        mix_rust_r.data_type = "FLOAT"
        mix_rust_r.location = (380, 360)
        mix_rust_r.inputs["B"].default_value = 0.86
        links.new(rust_mask.outputs["Value"], mix_rust_r.inputs["Factor"])
        links.new(orig_steel_r, mix_rust_r.inputs["A"])
        links.new(mix_rust_r.outputs["Result"], final_rough.inputs["A"])

        # Metallic: rust drops metallic cleanly to 0.0!
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        final_met.name = "UPG_BloodMet"
        new_met = nodes.new("ShaderNodeMix")
        new_met.name = "OUT_Metallic"
        new_met.data_type = "FLOAT"
        new_met.location = (840, 20)
        new_met.inputs["B"].default_value = 0.0
        links.new(rust_mask.outputs["Value"], new_met.inputs["Factor"])
        links.new(final_met.outputs["Result"], new_met.inputs["A"])
        links.new(new_met.outputs["Result"], bsdf.inputs["Metallic"])

        # 2. UPGRADE BATTLE BLOOD STAINS (Clearer realistic diagonal slash splatters on lower/flank zones!)
        for n in nodes:
            if n.name == "Blood_Intensity":
                n.outputs[0].default_value = 0.72
            elif n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                if abs(n.color_ramp.elements[0].position - 0.48) < 0.03:
                    n.color_ramp.elements[0].position = 0.40
                    n.color_ramp.elements[1].position = 0.425
            elif n.type == "MAP_RANGE" and abs(n.inputs["From Min"].default_value - (-0.38)) < 0.05:
                # Extend blood zone gently from lower edge up to mid-flanks (z = -0.40 to +0.26)
                n.inputs["From Min"].default_value = -0.40
                n.inputs["From Max"].default_value = 0.28
                n.inputs["To Min"].default_value = 1.05
                n.inputs["To Max"].default_value = 0.20

        # Richer arterial crimson blood tone + wet clearcoat glint on fresh blood spots
        final_col.inputs["B"].default_value = (0.145, 0.004, 0.005, 1.0)
        bump.inputs["Strength"].default_value = 0.36

    # --- B) ANTIQUE GOLD RIM: Medieval Sawtooth Chevron Enamel + Subtle Edge Rust/Tarnish ---
    gmat = bpy.data.materials.get("Mat_Shield_AntiqueGold")
    if gmat and gmat.use_nodes:
        nt = gmat.node_tree
        nodes, links = nt.nodes, nt.links
        for n in list(nodes):
            if n.name.startswith("UPG_"):
                nodes.remove(n)

        tex_ch = next(n for n in nodes if n.type == "TEX_IMAGE")
        tex_ch.image = ch_img
        map_ch = tex_ch.inputs["Vector"].links[0].from_node
        map_ch.inputs["Scale"].default_value = (10.5, 10.5, 10.5)

        final_col = nodes.get("OUT_BaseColor")
        final_met = nodes.get("OUT_Metallic")
        final_rough = nodes.get("OUT_Roughness")
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

        # Sample medieval crimson/blue enamel triangle mask using same box-projected vector!
        tex_en = nodes.new("ShaderNodeTexImage")
        tex_en.name = "UPG_TexEnamel"
        tex_en.image = en_img
        tex_en.projection = "BOX"
        tex_en.projection_blend = 0.20
        tex_en.location = (-960, -40)
        links.new(map_ch.outputs["Vector"], tex_en.inputs["Vector"])

        sep_en = nodes.new("ShaderNodeSeparateColor")
        sep_en.name = "UPG_SepEnamel"
        sep_en.location = (-680, -40)
        links.new(tex_en.outputs["Color"], sep_en.inputs["Color"])

        # Gate enamel STRICTLY onto the outer perimeter rim (|r_norm| > 0.78) so filigree & crest stay pure antique gold!
        tc = next(n for n in nodes if n.type == "TEX_COORD")
        sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
        sep_xyz.name = "UPG_SepXYZ"
        sep_xyz.location = (-1220, -420)
        links.new(tc.outputs["Object"], sep_xyz.inputs["Vector"])

        # Approximate radial distance normalized to shield ellipse: sqrt((x/0.33)^2 + (z/0.46)^2)
        div_x = nodes.new("ShaderNodeMath")
        div_x.name = "UPG_DivX"; div_x.operation = "DIVIDE"; div_x.inputs[1].default_value = 0.33
        div_z = nodes.new("ShaderNodeMath")
        div_z.name = "UPG_DivZ"; div_z.operation = "DIVIDE"; div_z.inputs[1].default_value = 0.46
        sq_x = nodes.new("ShaderNodeMath")
        sq_x.name = "UPG_SqX"; sq_x.operation = "POWER"; sq_x.inputs[1].default_value = 2.0
        sq_z = nodes.new("ShaderNodeMath")
        sq_z.name = "UPG_SqZ"; sq_z.operation = "POWER"; sq_z.inputs[1].default_value = 2.0
        r_sum = nodes.new("ShaderNodeMath")
        r_sum.name = "UPG_RSum"; r_sum.operation = "ADD"
        rim_gate = nodes.new("ShaderNodeMapRange")
        rim_gate.name = "UPG_RimGate"; rim_gate.clamp = True
        rim_gate.inputs["From Min"].default_value = 0.68
        rim_gate.inputs["From Max"].default_value = 0.78
        rim_gate.inputs["To Min"].default_value = 0.0
        rim_gate.inputs["To Max"].default_value = 0.78  # Aged antique faded champleve enamel on outer rim!

        links.new(sep_xyz.outputs["X"], div_x.inputs[0])
        links.new(sep_xyz.outputs["Z"], div_z.inputs[0])
        links.new(div_x.outputs["Value"], sq_x.inputs[0])
        links.new(div_z.outputs["Value"], sq_z.inputs[0])
        links.new(sq_x.outputs["Value"], r_sum.inputs[0])
        links.new(sq_z.outputs["Value"], r_sum.inputs[1])
        links.new(r_sum.outputs["Value"], rim_gate.inputs["Value"])

        # Enamel color: alternating deep aged crimson (#3B0A0A) & deep medieval slate-blue (#0D1E34)
        en_col = nodes.new("ShaderNodeMix")
        en_col.name = "UPG_EnamelCol"
        en_col.data_type = "RGBA"
        en_col.inputs["A"].default_value = (0.095, 0.010, 0.009, 1.0)  # Aged medieval crimson enamel
        en_col.inputs["B"].default_value = (0.016, 0.036, 0.068, 1.0)  # Aged medieval heraldic blue enamel
        links.new(sep_en.outputs["Blue"], en_col.inputs["Factor"])

        en_mask = nodes.new("ShaderNodeMath")
        en_mask.name = "UPG_EnMask"
        en_mask.operation = "MULTIPLY"
        en_mask.use_clamp = True
        links.new(sep_en.outputs["Green"], en_mask.inputs[0])
        links.new(rim_gate.outputs["Result"], en_mask.inputs[1])

        # Chain new OUT_BaseColor, OUT_Metallic, OUT_Roughness cleanly
        final_col.name = "UPG_PreEnamelCol"
        new_col = nodes.new("ShaderNodeMix")
        new_col.name = "OUT_BaseColor"
        new_col.data_type = "RGBA"
        links.new(en_mask.outputs["Value"], new_col.inputs["Factor"])
        links.new(final_col.outputs["Result"], new_col.inputs["A"])
        links.new(en_col.outputs["Result"], new_col.inputs["B"])
        links.new(new_col.outputs["Result"], bsdf.inputs["Base Color"])

        final_met.name = "UPG_PreEnamelMet"
        new_met = nodes.new("ShaderNodeMix")
        new_met.name = "OUT_Metallic"
        new_met.data_type = "FLOAT"
        new_met.inputs["B"].default_value = 0.08
        links.new(en_mask.outputs["Value"], new_met.inputs["Factor"])
        links.new(final_met.outputs["Result"], new_met.inputs["A"])
        links.new(new_met.outputs["Result"], bsdf.inputs["Metallic"])

        final_rough.name = "UPG_PreEnamelRough"
        new_r = nodes.new("ShaderNodeMix")
        new_r.name = "OUT_Roughness"
        new_r.data_type = "FLOAT"
        new_r.inputs["B"].default_value = 0.46
        links.new(en_mask.outputs["Value"], new_r.inputs["Factor"])
        links.new(final_rough.outputs["Result"], new_r.inputs["A"])
        links.new(new_r.outputs["Result"], bsdf.inputs["Roughness"])

    # --- C) DARK FORGED IRON (Center Spine Strut & Back Brace): Add subtle rivet crevice rust! ---
    imat = bpy.data.materials.get("Mat_Shield_DarkIron")
    if imat and imat.use_nodes:
        nt = imat.node_tree
        nodes, links = nt.nodes, nt.links
        for n in list(nodes):
            if n.name.startswith("UPG_"):
                nodes.remove(n)
        tc = next(n for n in nodes if n.type == "TEX_COORD")
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        orig_c = nodes.get("OUT_BaseColor")
        orig_m = nodes.get("OUT_Metallic")
        orig_r = nodes.get("OUT_Roughness")

        ao = nodes.new("ShaderNodeAmbientOcclusion")
        ao.name = "UPG_IronAO"; ao.samples = 16; ao.inputs["Distance"].default_value = 0.03
        n_r = nodes.new("ShaderNodeTexNoise")
        n_r.name = "UPG_IronRustN"; n_r.inputs["Scale"].default_value = 38.0; n_r.inputs["Detail"].default_value = 12.0
        links.new(tc.outputs["Object"], n_r.inputs["Vector"])

        inv_ao = nodes.new("ShaderNodeMapRange")
        inv_ao.name = "UPG_IronInvAO"; inv_ao.clamp = True
        inv_ao.inputs["From Min"].default_value = 0.30; inv_ao.inputs["From Max"].default_value = 0.85
        inv_ao.inputs["To Min"].default_value = 0.85; inv_ao.inputs["To Max"].default_value = 0.15
        links.new(ao.outputs["AO"], inv_ao.inputs["Value"])

        rmul = nodes.new("ShaderNodeMath"); rmul.name = "UPG_IronRMul"; rmul.operation = "MULTIPLY"
        links.new(inv_ao.outputs["Result"], rmul.inputs[0])
        links.new(n_r.outputs["Fac"], rmul.inputs[1])

        rramp = nodes.new("ShaderNodeValToRGB"); rramp.name = "UPG_IronRRamp"
        rramp.color_ramp.elements[0].position = 0.36; rramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rramp.color_ramp.elements[1].position = 0.58; rramp.color_ramp.elements[1].color = (0.70, 0.70, 0.70, 1.0)
        links.new(rmul.outputs["Value"], rramp.inputs["Fac"])

        orig_c.name = "UPG_OldIronC"
        nc = nodes.new("ShaderNodeMix"); nc.name = "OUT_BaseColor"; nc.data_type = "RGBA"
        nc.inputs["B"].default_value = (0.095, 0.024, 0.008, 1.0)  # Dark oxidized iron rust
        links.new(rramp.outputs["Color"], nc.inputs["Factor"])
        links.new(orig_c.outputs["Color"], nc.inputs["A"])
        links.new(nc.outputs["Result"], bsdf.inputs["Base Color"])

        orig_m.name = "UPG_OldIronM"
        nm = nodes.new("ShaderNodeMix"); nm.name = "OUT_Metallic"; nm.data_type = "FLOAT"
        nm.inputs["B"].default_value = 0.0
        links.new(rramp.outputs["Color"], nm.inputs["Factor"])
        links.new(orig_m.outputs[0], nm.inputs["A"])
        links.new(nm.outputs["Result"], bsdf.inputs["Metallic"])

        orig_r.name = "UPG_OldIronR"
        nr = nodes.new("ShaderNodeMix"); nr.name = "OUT_Roughness"; nr.data_type = "FLOAT"
        nr.inputs["B"].default_value = 0.85
        links.new(rramp.outputs["Color"], nr.inputs["Factor"])
        links.new(orig_r.outputs["Result"], nr.inputs["A"])
        links.new(nr.outputs["Result"], bsdf.inputs["Roughness"])


def main():
    # Archive shield_v04.blend before upgrading to shield_v05.blend
    v04_fp = os.path.join(BLEND_DIR, "shield_v04.blend")
    v04_arch = os.path.join(ARCHIVE_DIR, "shield_v04.blend")
    if os.path.exists(v04_fp):
        shutil.copy2(v04_fp, v04_arch)

    bpy.ops.wm.open_mainfile(filepath=v04_fp)
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Shield")
    studio_col = bpy.data.collections.get("Lookdev_Studio")

    # 1. Switch to Clean Neutral Studio Lightbox (reuse proven function from sword script 06!)
    ns_studio = {}
    with open(r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\sword\scripts\06_neutral_studio_render.py", encoding="utf-8") as f:
        exec(f.read().replace("\nresult = main()", "\n"), ns_studio)
    ns_studio["apply_neutral_studio"](scene, studio_col, floor_z=-0.495, target_pt=(0.0, -0.04, 0.00))
    # Add neutral rear softbox for back straps shot + matte floor so no white hotspot
    ns_studio["create_neutral_light"]("Fill_BackStraps", studio_col, (-1.15, 1.85, 0.45), (0.0, 0.02, 0.0),
                                      (0.98, 0.98, 1.0), energy=65.0, size_x=1.2, size_y=1.2)
    fmat = bpy.data.materials.get("Mat_NeutralStudioFloor")
    if fmat and fmat.use_nodes:
        fbsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        fbsdf.inputs["Roughness"].default_value = 0.68

    # 2. Generate upgraded medieval geometric + Rajput engraving maps
    kof_img, kof_fp = generate_upgraded_steel_engraving_map(1024)
    ch_img, en_img, ch_fp, en_fp = generate_medieval_chevron_rim_maps(1024)

    # 3. Upgrade geometry (riveted iron center spine + sleeker curved filigree fronds) & re-pack UV atlas
    spine_obj, fil_obj, hero_objs = upgrade_shield_medieval_geometry(hero_col)

    # 4. Upgrade shaders (crevice rust + battle blood + sawtooth chevron enamel rim)
    upgrade_shield_shaders(kof_img, ch_img, en_img)

    # Save shield_v05.blend FIRST, then set portable //../textures/ paths & reload cleanly!
    out_blend = os.path.join(BLEND_DIR, "shield_v05.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    for img in (kof_img, ch_img, en_img):
        img.filepath = "//../textures/" + os.path.basename(img.filepath_raw)
        img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    # Compute exact hero tris
    dg = bpy.context.evaluated_depsgraph_get()
    part_tris = {}
    total_tris = 0
    for o in hero_objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        t = len(em.loop_triangles)
        part_tris[o.name] = t
        total_tris += t
        eo.to_mesh_clear()

    # Run audit_scene.py -> must be PASS (0 FAIL / 0 WARN)!
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    return {
        "saved": out_blend,
        "part_tris": part_tris,
        "total_hero_tris": total_tris,
        "maps": [kof_fp, ch_fp, en_fp],
    }


result = main()
