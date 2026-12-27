"""Gate 4: Director-Critique Polish, 2K PBR Re-Bake, ORM Packing, Audit & Lightweight .glb Export.

Fixes all 6 issues identified in Gate 3 visual inspection & audit:
  1. Eliminates chalky pale halo & ring artifacts around blade blood (crisp warped blood mask,
     color-before-metallic transition, jagged arterial splatters, richer mid-to-tip coverage)
  2. Deepens grip leather to authentic dark weathered oxblood-brown (matte-satin roughness 0.54-0.86)
  3. Restores sparkling dark pigeon-blood ruby crystal refraction (lower emission 0.16, dark core)
  4. Hides rectangular Rim_SunsetEdge light card from camera/volume and adds smooth radial sunset glow
  5. Replaces uniform horizontal blade scratches with clustered multi-angle combat clash scratches,
     smooths crossguard finial scroll curves to 14-point Catmull-Rom splines, deepens antiqued iron
  6. Raises Cam_HiltMacro to z=+0.035 m (>0.15 m floor clearance) for 0 FAILs on audit_scene.py

Re-bakes 2K PBR maps + packs single ORM (R=AO, G=Roughness, B=Metallic) texture, exports lightweight
`exports/knight_longsword.glb` and `exports/knight_longsword_web_draco.glb`, saves `sword_v04.blend`,
runs `audit_scene.py`, and renders all 5 final 1280x1280 Cycles OPTIX showcase shots.
"""
import math
import os
import numpy as np
import bpy
import bmesh
from mathutils import Vector

# CHANGE: Resolve modular assets/sword/ paths dynamically (safe under both CLI and MCP exec)
ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\assets\sword"
)
TEX_DIR = os.path.join(ASSET_DIR, "textures")
EXPORT_DIR = os.path.join(ASSET_DIR, "exports")
BLEND_DIR = os.path.join(ASSET_DIR, "blend", "archive")
FINAL_PREVIEW_DIR = os.path.join(ASSET_DIR, "previews", "wip", "final")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(FINAL_PREVIEW_DIR, exist_ok=True)


def catmull_rom_resample(pts, wts, steps_per_seg=3):
    """Smoothly resample 2D polyline points and widths using Catmull-Rom interpolation."""
    if len(pts) < 3:
        return pts, wts
    out_p, out_w = [], []
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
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


def rebuild_smooth_crossguard(hero_col):
    """Rebuild crossguard with Catmull-Rom smoothed gothic finial scrolls & dark bezel backing."""
    # Import shared geometry helpers cleanly from 02_hero_sword_geometry.py
    geo_ns = {}
    with open(os.path.join(ASSET_DIR, "scripts", "02_hero_sword_geometry.py"), encoding="utf-8") as f:
        src = f.read().replace("\nresult = main()", "\n# skipped auto-run")
    exec(src, geo_ns)

    add_beveled_prism = geo_ns["add_beveled_prism"]
    add_lofted_tube = geo_ns["add_lofted_tube"]
    add_curved_scroll = geo_ns["add_curved_scroll"]
    replace_hero_mesh = geo_ns["replace_hero_mesh"]

    bm = bmesh.new()
    z_c = 0.075

    # Central gothic diamond escutcheon + upper/lower langet points
    center_poly = [
        ( 0.000, z_c + 0.036),
        ( 0.012, z_c + 0.023),
        ( 0.024, z_c + 0.015),
        ( 0.031, z_c + 0.000),
        ( 0.024, z_c - 0.014),
        ( 0.012, z_c - 0.021),
        ( 0.000, z_c - 0.028),
        (-0.012, z_c - 0.021),
        (-0.024, z_c - 0.014),
        (-0.031, z_c + 0.000),
        (-0.024, z_c + 0.015),
        (-0.012, z_c + 0.023),
    ]
    add_beveled_prism(bm, center_poly, y_front=-0.0135, y_back=0.0135, bevel_w=0.0026, bevel_d=0.0030)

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
        y0, y1 = sign * 0.0125, sign * 0.0154
        add_beveled_prism(bm, inner_diamond, min(y0, y1), max(y0, y1), bevel_w=0.0015, bevel_d=0.0010)
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                arch_pts = [
                    (sx * 0.003, z_c + sz * 0.0205),
                    (sx * 0.009, z_c + sz * 0.0145),
                    (sx * 0.014, z_c + sz * 0.0075),
                    (sx * 0.017, z_c + sz * 0.0025),
                ]
                arch_w = [0.0020, 0.0026, 0.0024, 0.0018]
                if sx < 0:
                    arch_pts, arch_w = list(reversed(arch_pts)), list(reversed(arch_w))
                sp, sw = catmull_rom_resample(arch_pts, arch_w, steps_per_seg=2)
                add_curved_scroll(bm, sp, sw, y_center=sign * 0.0145, y_half_thick=0.0016, y_sign=sign)

    # Quillon arms + smooth S-curve filigree + Catmull-Rom smoothed gothic finial C-scrolls
    arm_t = [i / 22.0 for i in range(23)]
    for side in (-1.0, 1.0):
        def arm_profile(t, s=side):
            x = s * (0.021 + t * 0.080)
            z_off = -0.0016 * math.sin(t * math.pi) + 0.0012 * (t ** 2)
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
                ( hy * 0.72,  hz), ( hy, hz * 0.62), ( hy - groove, hz * 0.25),
                ( hy - groove, -hz * 0.25), ( hy, -hz * 0.62), ( hy * 0.72, -hz),
                (-hy * 0.72, -hz), (-hy, -hz * 0.62), (-(hy - groove), -hz * 0.25),
                (-(hy - groove), hz * 0.25), (-hy, hz * 0.62), (-hy * 0.72, hz),
            ]
            if s < 0:
                yz = list(reversed(yz))
            return [Vector((x, py, z_c + z_off + pz)) for (py, pz) in yz]

        add_lofted_tube(bm, arm_profile, arm_t, closed_ends=True)

        for y_s in (-1.0, 1.0):
            vine_pts = [
                (side * (0.028 + (k / 14.0) * 0.068),
                 z_c - 0.0012 * math.sin((k / 14.0) * math.pi) + 0.0024 * math.sin((k / 14.0) * math.tau * 1.5))
                for k in range(15)
            ]
            vine_w = [0.0024 * (1.0 - 0.25 * (k / 14.0)) for k in range(15)]
            if side < 0:
                vine_pts, vine_w = list(reversed(vine_pts)), list(reversed(vine_w))
            add_curved_scroll(bm, vine_pts, vine_w, y_center=y_s * 0.0074, y_half_thick=0.0022, y_sign=y_s)

        # Spear-leaf central finial lobe
        tx = side * 0.097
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

        # CHANGE: Smooth 16-point Catmull-Rom gothic C-scroll finial petals (eliminates polygonal kinks!)
        for v_sign in (-1.0, 1.0):
            raw_pts = [
                (tx - side * 0.004, z_c + v_sign * 0.0042),
                (tx + side * 0.001, z_c + v_sign * 0.0102),
                (tx + side * 0.0065, z_c + v_sign * 0.0146),
                (tx + side * 0.0112, z_c + v_sign * 0.0138),
                (tx + side * 0.0118, z_c + v_sign * 0.0102),
                (tx + side * 0.0085, z_c + v_sign * 0.0086),
            ]
            raw_w = [0.0052, 0.0048, 0.0041, 0.0035, 0.0028, 0.0022]
            if side < 0:
                raw_pts, raw_w = list(reversed(raw_pts)), list(reversed(raw_w))
            sp, sw = catmull_rom_resample(raw_pts, raw_w, steps_per_seg=3)
            add_curved_scroll(bm, sp, sw, y_center=0.0, y_half_thick=0.0052, y_sign=None)

    # Raised Oval/Lozenge Ruby Bezel Setting + 4 Claw Prongs
    for y_s in (-1.0, 1.0):
        segs = 16
        r_outer_x, r_outer_z = 0.0090, 0.0116
        r_inner_x, r_inner_z = 0.0058, 0.0080
        y_base, y_top = y_s * 0.0138, y_s * 0.0178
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
        for deg in (0, 90, 180, 270):
            ang = math.radians(deg)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0020)
            bmesh.ops.translate(bm, vec=(math.cos(ang) * 0.0074, y_s * 0.0176, z_c + math.sin(ang) * 0.0098), verts=res["verts"])

    return replace_hero_mesh("SM_KnightLongsword_Crossguard", bm, hero_col, smooth_angle=35.0)


# ---------------------------------------------------------------------------
# POLISHED PBR MATERIALS (Fixes 1, 2, 3, 5)
# ---------------------------------------------------------------------------
def build_polished_blade_material():
    """Rebuild blade shader: zero white blood halo, jagged organic arterial splatters, realistic clash scratches."""
    mat = bpy.data.materials.get("Mat_Sword_BladeSteel") or bpy.data.materials.new("Mat_Sword_BladeSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1500, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1080, 40)
    bsdf.inputs["Anisotropic"].default_value = 0.35
    bsdf.inputs["Anisotropic Rotation"].default_value = 0.25

    blood_ctrl = nodes.new("ShaderNodeValue")
    blood_ctrl.name = "Blood_Intensity"
    blood_ctrl.label = "Blood_Intensity"
    blood_ctrl.outputs[0].default_value = 1.0
    blood_ctrl.location = (-360, -520)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1850, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1600, 320)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # --- A) Forged Directional Grind Grain + Micro-Pitting ---
    map_grain = nodes.new("ShaderNodeMapping")
    map_grain.location = (-1600, 80)
    map_grain.inputs["Scale"].default_value = (42.0, 42.0, 2.2)
    links.new(tc.outputs["Object"], map_grain.inputs["Vector"])

    n_grain = nodes.new("ShaderNodeTexNoise")
    n_grain.location = (-1360, 80)
    n_grain.inputs["Scale"].default_value = 12.0
    n_grain.inputs["Detail"].default_value = 10.0
    n_grain.inputs["Roughness"].default_value = 0.65
    links.new(map_grain.outputs["Vector"], n_grain.inputs["Vector"])

    n_pit = nodes.new("ShaderNodeTexNoise")
    n_pit.location = (-1360, 280)
    n_pit.inputs["Scale"].default_value = 95.0
    n_pit.inputs["Detail"].default_value = 12.0
    n_pit.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], n_pit.inputs["Vector"])

    # --- B) CHANGE: Clustered Multi-Angle Battle Clash Scratches (no uniform birch-bark dashes!) ---
    map_sc1 = nodes.new("ShaderNodeMapping")
    map_sc1.location = (-1600, -160)
    map_sc1.inputs["Rotation"].default_value = (0.0, math.radians(32.0), 0.0)
    map_sc1.inputs["Scale"].default_value = (2.8, 2.8, 68.0)
    links.new(tc.outputs["Object"], map_sc1.inputs["Vector"])

    n_sc1 = nodes.new("ShaderNodeTexNoise")
    n_sc1.location = (-1360, -160)
    n_sc1.inputs["Scale"].default_value = 10.0
    n_sc1.inputs["Detail"].default_value = 6.0
    n_sc1.inputs["Distortion"].default_value = 0.45
    links.new(map_sc1.outputs["Vector"], n_sc1.inputs["Vector"])

    sc_ramp = nodes.new("ShaderNodeValToRGB")
    sc_ramp.location = (-1120, -160)
    sc_ramp.color_ramp.elements[0].position = 0.71
    sc_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    sc_ramp.color_ramp.elements[1].position = 0.77
    sc_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_sc1.outputs["Fac"], sc_ramp.inputs["Fac"])

    # Cluster gate so battle scratches appear organically in sparse combat impact patches
    n_sc_gate = nodes.new("ShaderNodeTexNoise")
    n_sc_gate.location = (-1360, -340)
    n_sc_gate.inputs["Scale"].default_value = 7.0
    n_sc_gate.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], n_sc_gate.inputs["Vector"])

    sc_gate_ramp = nodes.new("ShaderNodeValToRGB")
    sc_gate_ramp.location = (-1120, -340)
    sc_gate_ramp.color_ramp.elements[0].position = 0.54
    sc_gate_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    sc_gate_ramp.color_ramp.elements[1].position = 0.68
    sc_gate_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_sc_gate.outputs["Fac"], sc_gate_ramp.inputs["Fac"])

    sc_masked = nodes.new("ShaderNodeMath")
    sc_masked.operation = "MULTIPLY"
    sc_masked.location = (-860, -220)
    links.new(sc_ramp.outputs["Color"], sc_masked.inputs[0])
    links.new(sc_gate_ramp.outputs["Color"], sc_masked.inputs[1])

    # --- C) Fuller Patina & Honed Cutting Edge ---
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1360, 500)
    links.new(sep.outputs["X"], abs_x.inputs[0])

    fuller_x = nodes.new("ShaderNodeMapRange")
    fuller_x.location = (-1120, 580)
    fuller_x.clamp = True
    fuller_x.inputs["From Min"].default_value = 0.004
    fuller_x.inputs["From Max"].default_value = 0.011
    fuller_x.inputs["To Min"].default_value = 1.0
    fuller_x.inputs["To Max"].default_value = 0.0
    links.new(abs_x.outputs["Value"], fuller_x.inputs["Value"])

    fuller_z = nodes.new("ShaderNodeMapRange")
    fuller_z.location = (-1120, 400)
    fuller_z.clamp = True
    fuller_z.inputs["From Min"].default_value = 0.54
    fuller_z.inputs["From Max"].default_value = 0.68
    fuller_z.inputs["To Min"].default_value = 1.0
    fuller_z.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Z"], fuller_z.inputs["Value"])

    fuller_mask = nodes.new("ShaderNodeMath")
    fuller_mask.operation = "MULTIPLY"
    fuller_mask.location = (-880, 500)
    links.new(fuller_x.outputs["Result"], fuller_mask.inputs[0])
    links.new(fuller_z.outputs["Result"], fuller_mask.inputs[1])

    edge_mask = nodes.new("ShaderNodeMapRange")
    edge_mask.location = (-1120, 760)
    edge_mask.clamp = True
    edge_mask.inputs["From Min"].default_value = 0.013
    edge_mask.inputs["From Max"].default_value = 0.023
    edge_mask.inputs["To Min"].default_value = 0.0
    edge_mask.inputs["To Max"].default_value = 1.0
    links.new(abs_x.outputs["Value"], edge_mask.inputs["Value"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-880, 720)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.045

    steel_base_ramp = nodes.new("ShaderNodeValToRGB")
    steel_base_ramp.location = (-880, 140)
    steel_base_ramp.color_ramp.elements[0].position = 0.22
    steel_base_ramp.color_ramp.elements[0].color = (0.16, 0.18, 0.21, 1.0)
    steel_base_ramp.color_ramp.elements[1].position = 0.80
    steel_base_ramp.color_ramp.elements[1].color = (0.42, 0.45, 0.50, 1.0)
    links.new(n_grain.outputs["Fac"], steel_base_ramp.inputs["Fac"])

    mix_fuller_col = nodes.new("ShaderNodeMix")
    mix_fuller_col.data_type = "RGBA"
    mix_fuller_col.location = (-580, 260)
    mix_fuller_col.inputs["B"].default_value = (0.055, 0.060, 0.072, 1.0)
    links.new(fuller_mask.outputs["Value"], mix_fuller_col.inputs["Factor"])
    links.new(steel_base_ramp.outputs["Color"], mix_fuller_col.inputs["A"])

    mix_edge_col = nodes.new("ShaderNodeMix")
    mix_edge_col.data_type = "RGBA"
    mix_edge_col.location = (-320, 260)
    mix_edge_col.inputs["B"].default_value = (0.58, 0.61, 0.66, 1.0)
    links.new(edge_mask.outputs["Result"], mix_edge_col.inputs["Factor"])
    links.new(mix_fuller_col.outputs["Result"], mix_edge_col.inputs["A"])

    mix_sc_col = nodes.new("ShaderNodeMix")
    mix_sc_col.data_type = "RGBA"
    mix_sc_col.location = (-60, 260)
    mix_sc_col.inputs["B"].default_value = (0.72, 0.75, 0.79, 1.0)
    sc_fac = nodes.new("ShaderNodeMath")
    sc_fac.operation = "MULTIPLY"
    sc_fac.location = (-320, 20)
    sc_fac.inputs[1].default_value = 0.45
    links.new(sc_masked.outputs["Value"], sc_fac.inputs[0])
    links.new(sc_fac.outputs["Value"], mix_sc_col.inputs["Factor"])
    links.new(mix_edge_col.outputs["Result"], mix_sc_col.inputs["A"])

    mix_steel_ao = nodes.new("ShaderNodeMix")
    mix_steel_ao.data_type = "RGBA"
    mix_steel_ao.blend_type = "MULTIPLY"
    mix_steel_ao.location = (200, 260)
    mix_steel_ao.inputs["Factor"].default_value = 0.72
    links.new(mix_sc_col.outputs["Result"], mix_steel_ao.inputs["A"])
    links.new(ao.outputs["Color"], mix_steel_ao.inputs["B"])

    steel_rough = nodes.new("ShaderNodeMapRange")
    steel_rough.location = (-580, 20)
    steel_rough.clamp = True
    steel_rough.inputs["From Min"].default_value = 0.2
    steel_rough.inputs["From Max"].default_value = 0.8
    steel_rough.inputs["To Min"].default_value = 0.20
    steel_rough.inputs["To Max"].default_value = 0.36
    links.new(n_grain.outputs["Fac"], steel_rough.inputs["Value"])

    mix_fuller_r = nodes.new("ShaderNodeMix")
    mix_fuller_r.data_type = "FLOAT"
    mix_fuller_r.location = (-280, -80)
    mix_fuller_r.inputs["B"].default_value = 0.54
    links.new(fuller_mask.outputs["Value"], mix_fuller_r.inputs["Factor"])
    links.new(steel_rough.outputs["Result"], mix_fuller_r.inputs["A"])

    mix_edge_r = nodes.new("ShaderNodeMix")
    mix_edge_r.data_type = "FLOAT"
    mix_edge_r.location = (-20, -80)
    mix_edge_r.inputs["B"].default_value = 0.14
    links.new(edge_mask.outputs["Result"], mix_edge_r.inputs["Factor"])
    links.new(mix_fuller_r.outputs["Result"], mix_edge_r.inputs["A"])

    # --- D) CHANGE: PHOTOREALISTIC BLOOD STAINS (Zero White Halo + Jagged Splatters + Mid-to-Tip Smears!) ---
    # Stronger coverage along mid-to-tip blade (z=0.26..0.93) matching Sheet 4's combat streaks
    z_blood_grad = nodes.new("ShaderNodeMapRange")
    z_blood_grad.location = (-1360, -560)
    z_blood_grad.clamp = True
    z_blood_grad.inputs["From Min"].default_value = 0.12
    z_blood_grad.inputs["From Max"].default_value = 0.86
    z_blood_grad.inputs["To Min"].default_value = 0.42
    z_blood_grad.inputs["To Max"].default_value = 1.15
    links.new(sep.outputs["Z"], z_blood_grad.inputs["Value"])

    # Diagonal slash smear pattern (warped along blade length)
    map_smear = nodes.new("ShaderNodeMapping")
    map_smear.location = (-1600, -780)
    map_smear.inputs["Rotation"].default_value = (0.0, math.radians(16.0), 0.0)
    map_smear.inputs["Scale"].default_value = (14.0, 14.0, 3.4)
    links.new(tc.outputs["Object"], map_smear.inputs["Vector"])

    n_smear = nodes.new("ShaderNodeTexNoise")
    n_smear.location = (-1360, -780)
    n_smear.inputs["Scale"].default_value = 3.2
    n_smear.inputs["Detail"].default_value = 14.0
    n_smear.inputs["Roughness"].default_value = 0.74
    n_smear.inputs["Distortion"].default_value = 1.65
    links.new(map_smear.outputs["Vector"], n_smear.inputs["Vector"])

    # Jagged irregular arterial splatter flecks via high-detail distorted Noise (NO circular Voronoi eyeballs!)
    map_splat = nodes.new("ShaderNodeMapping")
    map_splat.location = (-1600, -1040)
    map_splat.inputs["Rotation"].default_value = (0.0, math.radians(-12.0), 0.0)
    map_splat.inputs["Scale"].default_value = (24.0, 24.0, 11.0)
    links.new(tc.outputs["Object"], map_splat.inputs["Vector"])

    n_splat = nodes.new("ShaderNodeTexNoise")
    n_splat.location = (-1360, -1040)
    n_splat.inputs["Scale"].default_value = 6.5
    n_splat.inputs["Detail"].default_value = 12.0
    n_splat.inputs["Roughness"].default_value = 0.78
    n_splat.inputs["Distortion"].default_value = 2.2
    links.new(map_splat.outputs["Vector"], n_splat.inputs["Vector"])

    splat_ramp = nodes.new("ShaderNodeValToRGB")
    splat_ramp.location = (-1100, -1040)
    splat_ramp.color_ramp.elements[0].position = 0.65
    splat_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    splat_ramp.color_ramp.elements[1].position = 0.685   # Razor-crisp jagged splatter edges!
    splat_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_splat.outputs["Fac"], splat_ramp.inputs["Fac"])

    # Combine smear * z_grad
    smear_z = nodes.new("ShaderNodeMath")
    smear_z.operation = "MULTIPLY"
    smear_z.location = (-1080, -720)
    links.new(n_smear.outputs["Fac"], smear_z.inputs[0])
    links.new(z_blood_grad.outputs["Result"], smear_z.inputs[1])

    # Crisp dried outer mask (razor-tight capillary threshold: 0.43 -> 0.455 eliminates grey chalk halo!)
    smear_dried = nodes.new("ShaderNodeValToRGB")
    smear_dried.location = (-820, -680)
    smear_dried.color_ramp.elements[0].position = 0.43
    smear_dried.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    smear_dried.color_ramp.elements[1].position = 0.455
    smear_dried.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(smear_z.outputs["Value"], smear_dried.inputs["Fac"])

    # Combine crisp smear + crisp jagged splatters (gate splatters lightly near lower ricasso)
    splat_z = nodes.new("ShaderNodeMath")
    splat_z.operation = "MULTIPLY"
    splat_z.location = (-820, -980)
    links.new(splat_ramp.outputs["Color"], splat_z.inputs[0])
    links.new(z_blood_grad.outputs["Result"], splat_z.inputs[1])

    blood_union = nodes.new("ShaderNodeMath")
    blood_union.operation = "MAXIMUM"
    blood_union.use_clamp = True
    blood_union.location = (-560, -720)
    links.new(smear_dried.outputs["Color"], blood_union.inputs[0])
    links.new(splat_z.outputs["Value"], blood_union.inputs[1])

    # Fresh wet inner blood core (0.52 -> 0.62 inside smear_z, plus fresh splatter centers)
    wet_ramp = nodes.new("ShaderNodeValToRGB")
    wet_ramp.location = (-560, -960)
    wet_ramp.color_ramp.elements[0].position = 0.51
    wet_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    wet_ramp.color_ramp.elements[1].position = 0.61
    wet_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(smear_z.outputs["Value"], wet_ramp.inputs["Fac"])

    blood_mask = nodes.new("ShaderNodeMath")
    blood_mask.operation = "MULTIPLY"
    blood_mask.use_clamp = True
    blood_mask.location = (-240, -680)
    links.new(blood_union.outputs["Value"], blood_mask.inputs[0])
    links.new(blood_ctrl.outputs[0], blood_mask.inputs[1])

    wet_mask = nodes.new("ShaderNodeMath")
    wet_mask.operation = "MULTIPLY"
    wet_mask.use_clamp = True
    wet_mask.location = (-240, -920)
    links.new(wet_ramp.outputs["Color"], wet_mask.inputs[0])
    links.new(blood_ctrl.outputs[0], wet_mask.inputs[1])

    # KEY ANTI-HALO FIX: Color transitions aggressively (power 0.35), Metallic drops AFTER color is already dark crimson!
    col_blood_fac = nodes.new("ShaderNodeMath")
    col_blood_fac.operation = "POWER"
    col_blood_fac.use_clamp = True
    col_blood_fac.location = (40, -560)
    col_blood_fac.inputs[1].default_value = 0.35
    links.new(blood_mask.outputs["Value"], col_blood_fac.inputs[0])

    met_blood_fac = nodes.new("ShaderNodeMapRange")
    met_blood_fac.location = (40, -760)
    met_blood_fac.clamp = True
    met_blood_fac.inputs["From Min"].default_value = 0.45
    met_blood_fac.inputs["From Max"].default_value = 0.85
    met_blood_fac.inputs["To Min"].default_value = 1.0
    met_blood_fac.inputs["To Max"].default_value = 0.0
    links.new(blood_mask.outputs["Value"], met_blood_fac.inputs["Value"])

    # Blood Color: deep oxidized dark-maroon crust -> rich fresh dark arterial crimson
    blood_col_mix = nodes.new("ShaderNodeMix")
    blood_col_mix.data_type = "RGBA"
    blood_col_mix.location = (280, -640)
    blood_col_mix.inputs["A"].default_value = (0.045, 0.002, 0.002, 1.0)  # Deep coagulated dried blood
    blood_col_mix.inputs["B"].default_value = (0.195, 0.004, 0.006, 1.0)  # Rich wet crimson blood
    links.new(wet_mask.outputs["Value"], blood_col_mix.inputs["Factor"])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (620, 220)
    links.new(col_blood_fac.outputs["Value"], final_col.inputs["Factor"])
    links.new(mix_steel_ao.outputs["Result"], final_col.inputs["A"])
    links.new(blood_col_mix.outputs["Result"], final_col.inputs["B"])

    final_met = nodes.new("ShaderNodeMath")
    final_met.operation = "ADD"
    final_met.use_clamp = True
    final_met.name = "OUT_Metallic"
    final_met.location = (620, 20)
    final_met.inputs[1].default_value = 0.0
    links.new(met_blood_fac.outputs["Result"], final_met.inputs[0])

    # Blood roughness: dried crust ~0.44, wet arterial sheen ~0.08
    blood_rough_mix = nodes.new("ShaderNodeMix")
    blood_rough_mix.data_type = "FLOAT"
    blood_rough_mix.location = (280, -420)
    blood_rough_mix.inputs["A"].default_value = 0.44
    blood_rough_mix.inputs["B"].default_value = 0.08
    links.new(wet_mask.outputs["Value"], blood_rough_mix.inputs["Factor"])

    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (620, -180)
    links.new(blood_mask.outputs["Value"], final_rough.inputs["Factor"])
    links.new(mix_edge_r.outputs["Result"], final_rough.inputs["A"])
    links.new(blood_rough_mix.outputs["Result"], final_rough.inputs["B"])

    links.new(wet_mask.outputs["Value"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    # Micro-relief height (forging pit + subtle combat scratches + raised dried blood crust)
    h_pit = nodes.new("ShaderNodeMath")
    h_pit.operation = "MULTIPLY"
    h_pit.location = (40, -300)
    h_pit.inputs[1].default_value = 0.22
    links.new(n_pit.outputs["Fac"], h_pit.inputs[0])

    h_sc = nodes.new("ShaderNodeMath")
    h_sc.operation = "MULTIPLY"
    h_sc.location = (40, -420)
    h_sc.inputs[1].default_value = -0.25
    links.new(sc_masked.outputs["Value"], h_sc.inputs[0])

    h_metal = nodes.new("ShaderNodeMath")
    h_metal.operation = "ADD"
    h_metal.location = (280, -280)
    links.new(h_pit.outputs["Value"], h_metal.inputs[0])
    links.new(h_sc.outputs["Value"], h_metal.inputs[1])

    h_blood = nodes.new("ShaderNodeMath")
    h_blood.operation = "MULTIPLY"
    h_blood.location = (280, -880)
    h_blood.inputs[1].default_value = 0.35
    links.new(blood_mask.outputs["Value"], h_blood.inputs[0])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "ADD"
    final_height.name = "OUT_Height"
    final_height.location = (620, -380)
    links.new(h_metal.outputs["Value"], final_height.inputs[0])
    links.new(h_blood.outputs["Value"], final_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (840, -340)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0010
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs["Value"], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def polish_leather_ruby_and_iron():
    """Deepen leather to dark weathered oxblood-brown, restore ruby crystal sparkle, deepen ornate iron."""
    # 1. Leather: deep weathered dark chocolate/oxblood brown, natural matte-satin roughness (0.54-0.86)
    lmat = bpy.data.materials.get("Mat_Sword_GripLeather")
    if lmat and lmat.use_nodes:
        nt = lmat.node_tree
        for n in nt.nodes:
            if n.type == "TEX_VORONOI":
                n.inputs["Scale"].default_value = 420.0
            elif n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                # Identify leather color variation ramp (non-grayscale)
                c1 = n.color_ramp.elements[1].color
                if c1[0] > c1[2] * 1.5:
                    n.color_ramp.elements[0].color = (0.018, 0.005, 0.003, 1.0)
                    n.color_ramp.elements[1].color = (0.056, 0.016, 0.008, 1.0)
            elif n.name == "OUT_BaseColor":
                n.inputs["A"].default_value = (0.006, 0.002, 0.001, 1.0)
            elif n.name == "OUT_Roughness":
                n.inputs["To Min"].default_value = 0.86
                n.inputs["To Max"].default_value = 0.54
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.48

    # 2. Ruby: rich dark faceted crystal with restrained inner spark (no flat matte red glow)
    rmat = bpy.data.materials.get("Mat_Sword_Ruby")
    if rmat and rmat.use_nodes:
        nt = rmat.node_tree
        for n in nt.nodes:
            if n.name == "OUT_BaseColor":
                n.outputs[0].default_value = (0.30, 0.003, 0.008, 1.0)
            elif n.name == "OUT_Roughness":
                n.outputs[0].default_value = 0.02
            elif n.type == "BSDF_PRINCIPLED":
                n.inputs["Transmission Weight"].default_value = 0.92
                n.inputs["Emission Color"].default_value = (0.95, 0.025, 0.04, 1.0)
                n.inputs["Emission Strength"].default_value = 0.16

    # 3. Ornate Iron: deeper antique blackened crevices + bolder hammered steel relief
    imat = bpy.data.materials.get("Mat_Sword_OrnateIron")
    if imat and imat.use_nodes:
        nt = imat.node_tree
        for n in nt.nodes:
            if n.type == "MIX" and n.data_type == "RGBA" and n.name != "OUT_BaseColor":
                # Deepen cavity dark iron vs burnished steel
                a_col = n.inputs["A"].default_value
                if a_col[0] < 0.05:
                    n.inputs["A"].default_value = (0.014, 0.016, 0.020, 1.0)
                    n.inputs["B"].default_value = (0.145, 0.160, 0.185, 1.0)
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.34


def polish_studio_and_fix_audit(scene):
    """Hide visible Rim_SunsetEdge rectangle in sky, add smooth radial horizon haze, fix Cam_HiltMacro clearance."""
    # Hide Rim_SunsetEdge card from camera & volume scatter so no bright orange doorway floats behind sword!
    rim = bpy.data.objects.get("Rim_SunsetEdge")
    if rim:
        rim.visible_camera = False
        rim.visible_volume_scatter = False
        rim.data.energy = 125.0

    key = bpy.data.objects.get("Key_GoldenHour")
    if key:
        key.visible_camera = False
        key.visible_volume_scatter = False

    # Add a soft invisible radial golden backlight point to illuminate the volumetric haze smoothly
    studio_col = bpy.data.collections.get("Lookdev_Studio")
    glow_name = "Glow_SunsetHorizon"
    old_g = bpy.data.objects.get(glow_name)
    if old_g:
        d = old_g.data
        bpy.data.objects.remove(old_g, do_unlink=True)
        if d and d.users == 0:
            bpy.data.lights.remove(d)
    gdata = bpy.data.lights.new(glow_name, type="POINT")
    gdata.color = (1.0, 0.52, 0.18)
    gdata.energy = 320.0
    gdata.shadow_soft_size = 0.75
    gobj = bpy.data.objects.new(glow_name, gdata)
    if studio_col:
        studio_col.objects.link(gobj)
    gobj.location = Vector((0.85, 2.35, 0.65))
    gobj.visible_camera = False
    gobj.visible_glossy = False  # Prevents bright round blob reflecting on wet slate floor

    # AUDIT FIX: Raise Cam_HiltMacro to z=+0.035 m (0.18 m above floor at z=-0.145 -> clears 0.15 m audit check!)
    cam_hilt = bpy.data.objects.get("Cam_HiltMacro")
    tgt_hilt = bpy.data.objects.get("Target_Cam_HiltMacro")
    if cam_hilt:
        cam_hilt.location = Vector((-0.12, -0.68, 0.035))
    if tgt_hilt:
        tgt_hilt.location = Vector((0.0, 0.0, -0.012))

    # Frame Cam_BladeBlood slightly wider so both bloodied spear-tip & mid-blade fuller transition shine
    cam_bb = bpy.data.objects.get("Cam_BladeBlood")
    tgt_bb = bpy.data.objects.get("Target_Cam_BladeBlood")
    if cam_bb:
        cam_bb.location = Vector((-0.34, -0.78, 0.50))
    if tgt_bb:
        tgt_bb.location = Vector((0.0, 0.0, 0.58))


def pack_orm_texture(ao_fp, rough_fp, met_fp, out_orm_fp):
    """Pack AO (R), Roughness (G), Metallic (B) into a single glTF-standard 2K ORM PNG texture."""
    img_ao = bpy.data.images.load(ao_fp, check_existing=False)
    img_r  = bpy.data.images.load(rough_fp, check_existing=False)
    img_m  = bpy.data.images.load(met_fp, check_existing=False)

    w, h = img_ao.size[0], img_ao.size[1]
    px_ao = np.array(img_ao.pixels[:], dtype=np.float32).reshape((h, w, 4))
    px_r  = np.array(img_r.pixels[:],  dtype=np.float32).reshape((h, w, 4))
    px_m  = np.array(img_m.pixels[:],  dtype=np.float32).reshape((h, w, 4))

    orm = np.ones((h, w, 4), dtype=np.float32)
    orm[:, :, 0] = px_ao[:, :, 0]  # Red   = Ambient Occlusion (GTAO/AO)
    orm[:, :, 1] = px_r[:, :, 0]   # Green = Roughness
    orm[:, :, 2] = px_m[:, :, 0]   # Blue  = Metallic

    img_orm = bpy.data.images.new("Sword_ORM_2K", width=w, height=h, alpha=False, float_buffer=False)
    img_orm.colorspace_settings.name = "Non-Color"
    img_orm.pixels.foreach_set(orm.ravel())
    img_orm.filepath_raw = out_orm_fp
    img_orm.file_format = "PNG"
    img_orm.save()

    for tmp in (img_ao, img_r, img_m):
        bpy.data.images.remove(tmp)
    return img_orm


def export_lightweight_glb(scene, hero_objs, base_fp, norm_fp, orm_fp):
    """Create a clean temporary merged export copy with baked PBR+ORM material and export lightweight .glb files."""
    # Duplicate all 5 hero meshes, apply modifiers, join into single lightweight 1-draw-call game mesh!
    dup_objs = []
    for o in hero_objs:
        dup = o.copy()
        dup.data = o.data.copy()
        scene.collection.objects.link(dup)
        dup_objs.append(dup)

    bpy.ops.object.select_all(action="DESELECT")
    for d in dup_objs:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dup_objs[0]
    bpy.ops.object.convert(target="MESH")  # Apply WeightedNormal cleanly
    bpy.ops.object.join()

    export_obj = bpy.context.view_layer.objects.active
    export_obj.name = "SM_KnightLongsword"
    export_obj.data.name = "SM_KnightLongsword"
    export_obj.location = (0.0, 0.0, 0.0)
    export_obj.rotation_euler = (0.0, 0.0, 0.0)
    export_obj.scale = (1.0, 1.0, 1.0)
    # CHANGE: Triangulate temporary export mesh so glTF exports clean MikkTSpace tangents with zero warnings
    bm_tri = bmesh.new()
    bm_tri.from_mesh(export_obj.data)
    bmesh.ops.triangulate(bm_tri, faces=bm_tri.faces[:])
    bm_tri.to_mesh(export_obj.data)
    bm_tri.free()
    export_obj.data.update()

    # Build clean glTF-native Principled BSDF + packed ORM + Normal + AO material (zero procedural nodes!)
    emat = bpy.data.materials.new("Mat_KnightLongsword_BakedPBR")
    emat.use_nodes = True
    nt = emat.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)
    out.location = (680, 0)

    tex_base = nodes.new("ShaderNodeTexImage")
    tex_base.image = bpy.data.images.load(base_fp, check_existing=True)
    tex_base.image.colorspace_settings.name = "sRGB"
    tex_base.location = (-360, 260)

    tex_orm = nodes.new("ShaderNodeTexImage")
    tex_orm.image = bpy.data.images.load(orm_fp, check_existing=True)
    tex_orm.image.colorspace_settings.name = "Non-Color"
    tex_orm.location = (-360, -20)

    sep_orm = nodes.new("ShaderNodeSeparateColor")
    sep_orm.location = (-40, -20)

    tex_norm = nodes.new("ShaderNodeTexImage")
    tex_norm.image = bpy.data.images.load(norm_fp, check_existing=True)
    tex_norm.image.colorspace_settings.name = "Non-Color"
    tex_norm.location = (-360, -320)

    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.location = (40, -320)
    nmap.inputs["Strength"].default_value = 1.0

    # glTF Settings node group so glTF exporter writes ORM Red channel as official material.occlusionTexture!
    gltf_grp = bpy.data.node_groups.get("glTF Material Output")
    if gltf_grp is None:
        gltf_grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        gltf_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_node = nodes.new("ShaderNodeGroup")
    gltf_node.node_tree = gltf_grp
    gltf_node.location = (340, -280)

    links.new(tex_base.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
    links.new(sep_orm.outputs["Red"], gltf_node.inputs["Occlusion"])
    links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])
    links.new(tex_norm.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    export_obj.data.materials.clear()
    export_obj.data.materials.append(emat)

    bpy.ops.object.select_all(action="DESELECT")
    export_obj.select_set(True)
    bpy.context.view_layer.objects.active = export_obj

    # 1) Universal lightweight .glb (WebP quality 90 -> crisp 2K PBR at ~1-2 MB!)
    glb_std = os.path.join(EXPORT_DIR, "knight_longsword.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_std,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=90,
        export_draco_mesh_compression_enable=False,
    )

    # 2) Ultra-lightweight Draco + WebP .glb for Three.js / WebGPU interactive simulation
    glb_draco = os.path.join(EXPORT_DIR, "knight_longsword_draco.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_draco,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=88,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )

    # Clean up temporary export object & material so sword_v04.blend stays spotless
    emesh = export_obj.data
    bpy.data.objects.remove(export_obj, do_unlink=True)
    if emesh and emesh.users == 0:
        bpy.data.meshes.remove(emesh)
    if emat and emat.users == 0:
        bpy.data.materials.remove(emat)

    return {
        "glb_standard": glb_std,
        "glb_standard_kb": round(os.path.getsize(glb_std) / 1024.0, 1),
        "glb_draco": glb_draco,
        "glb_draco_kb": round(os.path.getsize(glb_draco) / 1024.0, 1),
    }


def main():
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Sword")
    if hero_col is None:
        raise RuntimeError("Hero_Sword collection missing.")

    # 1. Smooth crossguard finial curls + rebuild polished blade shader + polish leather/ruby/iron + studio
    rebuild_smooth_crossguard(hero_col)
    build_polished_blade_material()
    polish_leather_ruby_and_iron()
    polish_studio_and_fix_audit(scene)

    # Re-bake all 6 2K PBR maps using 03's bake routine
    bake_ns = {}
    with open(os.path.join(ASSET_DIR, "scripts", "03_pbr_materials_and_bake.py"), encoding="utf-8") as f:
        bsrc = f.read().replace("\nresult = main()", "\n# skipped auto-run")
    exec(bsrc, bake_ns)

    hero_objs = [o for o in hero_col.objects if o.type == "MESH"]
    baked = bake_ns["create_bake_atlas_and_bake"](scene, hero_objs)

    # Pack ORM texture (R=AO, G=Roughness, B=Metallic)
    orm_fp = os.path.join(TEX_DIR, "sword_orm.png")
    pack_orm_texture(baked["ao"], baked["roughness"], baked["metallic"], orm_fp)
    baked["orm"] = orm_fp

    # Export lightweight .glb files
    exports = export_lightweight_glb(scene, hero_objs, baked["basecolor"], baked["normal"], orm_fp)

    # Compute exact final hero triangle count
    dg = bpy.context.evaluated_depsgraph_get()
    total_hero_tris = 0
    for o in hero_objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        total_hero_tris += len(em.loop_triangles)
        eo.to_mesh_clear()

    # Save versioned sword_v04.blend
    out_blend = os.path.join(BLEND_DIR, "sword_v04.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Run audit_scene.py (must be PASS with 0 FAILs!)
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    # Render all 5 FINAL 1280x1280 Cycles OPTIX showcase shots
    old_pct = scene.render.resolution_percentage
    old_s = scene.cycles.samples
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 64

    final_renders = []
    for frame, fname in (
        (1,   "01_front.png"),
        (25,  "02_side.png"),
        (50,  "03_hero34.png"),
        (75,  "04_hilt_macro.png"),
        (100, "05_blade_blood.png"),
    ):
        scene.frame_set(frame)
        fp = os.path.join(FINAL_PREVIEW_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        final_renders.append(fp)

    scene.render.resolution_percentage = old_pct
    scene.cycles.samples = old_s
    scene.frame_set(50)

    return {
        "saved": out_blend,
        "total_hero_tris": total_hero_tris,
        "baked_maps": baked,
        "exports": exports,
        "final_renders": final_renders,
    }


result = main()
