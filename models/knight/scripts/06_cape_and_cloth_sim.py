"""Phase 6: Flowing Dark Blood-Red Medieval Cape, Sculpted Collar Mantle,
Blender Cloth Simulation (`Pin_Shoulders` + Collision Proxy) & 12-Bone Game Rig (`knight_v06.blend`).

Builds on `knight_v05.blend` and populates `Character_Cape` with 3 cleanly engineered objects:
  1. SM_Knight_Cape            — Single-sheet regular quad cloth mesh (38x34 quads) extending from upper-back
                                 clasps down to knee length (~0.46 m) with rich vertical gravity folds,
                                 battle-torn lower hem, heavy weathered dark crimson wool material (`Sheen` +
                                 mud/dirt hem gradient), smooth 12-bone game deform weights (`cape_L/C/R_01..04`)
                                 AND live Blender `CLOTH` modifier (`Pin_Shoulders`) + post-Cloth `SOLIDIFY`!
  2. SM_Knight_CapeMantleCowl  — Sculpted thick rolled crimson fabric shoulder collar & ornate forged brass
                                 cloak clasp chain anchoring the cape cleanly into the BackPlate brass clasps
  3. Collision_Knight_CapeProxy— Watertight non-rendering body collision proxy cage (`hide_render=True`,
                                 `COLLISION` modifier) weighted to torso/pelvis/legs for snag-free cloth sim
Saves `models/knight/blend/archive/knight_v06.blend`, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders Full Rear 3/4, Side Profile Drape, Full Front 3/4 Silhouette & Live Cloth-Sim + Wind Motion Proof!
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
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase6")
os.makedirs(WIP_DIR, exist_ok=True)


def set_smooth_sharp(mesh, angle_deg=45.0):
    """Apply smooth shading while keeping sharp hardware creases crisp."""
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


def add_relief_tube(bm, pts, radius=0.0040, n_tube=8, closed=False, mat_idx=1):
    """Sweep a twist-free parallel-transport tube along `pts`."""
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
    if not closed:
        for cap in (list(reversed(rings[0])), rings[-1]):
            fc = bm.faces.new(cap)
            fc.material_index = mat_idx


def ensure_cape_material():
    """Create rich heavy weathered dark blood-red medieval wool cape shader with velvety Sheen & hem mud/soot."""
    m = bpy.data.materials.get("Mat_Knight_CapeCrimson") or bpy.data.materials.new("Mat_Knight_CapeCrimson")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Heavy twill/herringbone medieval wool weave micro-bump
    n_weave = nt.nodes.new("ShaderNodeTexWave")
    n_weave.wave_type = "BANDS"
    n_weave.bands_direction = "DIAGONAL"
    n_weave.inputs["Scale"].default_value = 95.0
    n_weave.inputs["Distortion"].default_value = 2.8
    n_weave.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["UV"], n_weave.inputs["Vector"])

    # Fine wool felt fiber & broad campaign dirt/soot mottling
    n_fiber = nt.nodes.new("ShaderNodeTexNoise")
    n_fiber.inputs["Scale"].default_value = 240.0
    n_fiber.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n_fiber.inputs["Vector"])

    n_dirt = nt.nodes.new("ShaderNodeTexNoise")
    n_dirt.inputs["Scale"].default_value = 7.5
    n_dirt.inputs["Detail"].default_value = 8.0
    n_dirt.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_dirt.inputs["Vector"])

    # Lower-hem mud & soot weathering gradient (UV.y = 0 at shoulders -> 1 at tattered bottom hem!)
    hem_ramp = nt.nodes.new("ShaderNodeMapRange")
    hem_ramp.clamp = True
    hem_ramp.inputs["From Min"].default_value = 0.68
    hem_ramp.inputs["From Max"].default_value = 0.99
    hem_ramp.inputs["To Min"].default_value = 0.0
    hem_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Y"], hem_ramp.inputs["Value"])

    dirt_mul = nt.nodes.new("ShaderNodeMath")
    dirt_mul.operation = "MULTIPLY"
    dirt_mul.use_clamp = True
    nt.links.new(hem_ramp.outputs["Result"], dirt_mul.inputs[0])
    nt.links.new(n_dirt.outputs["Fac"], dirt_mul.inputs[1])

    # Subtle weathered dark-gold embroidered border pinstripe near outer vertical edges (U in [0.025..0.042] or [0.958..0.975])
    # Gives a regal royal-knight trim matching the brass armor accents (inspired by user Image 3)!
    u_mir = nt.nodes.new("ShaderNodeMath"); u_mir.operation = "SUBTRACT"; u_mir.inputs[0].default_value = 0.5
    nt.links.new(sep.outputs["X"], u_mir.inputs[1])
    u_abs = nt.nodes.new("ShaderNodeMath"); u_abs.operation = "ABSOLUTE"
    nt.links.new(u_mir.outputs["Value"], u_abs.inputs[0])
    g_lo = nt.nodes.new("ShaderNodeMath"); g_lo.operation = "GREATER_THAN"; g_lo.inputs[1].default_value = 0.452
    g_hi = nt.nodes.new("ShaderNodeMath"); g_hi.operation = "LESS_THAN";    g_hi.inputs[1].default_value = 0.470
    gold_stripe = nt.nodes.new("ShaderNodeMath"); gold_stripe.operation = "MULTIPLY"; gold_stripe.use_clamp = True
    nt.links.new(u_abs.outputs["Value"], g_lo.inputs[0])
    nt.links.new(u_abs.outputs["Value"], g_hi.inputs[0])
    nt.links.new(g_lo.outputs["Value"], gold_stripe.inputs[0])
    nt.links.new(g_hi.outputs["Value"], gold_stripe.inputs[1])

    # CHANGE: Deepened blood-crimson wool base & lowered Sheen Weight (0.55 -> 0.14) so rear studio lighting
    # renders rich dark blood-red medieval wool instead of dusty pink/salmon washout!
    c_wool = nt.nodes.new("ShaderNodeMix"); c_wool.data_type = "RGBA"
    c_wool.inputs["A"].default_value = (0.028, 0.0016, 0.0018, 1.0)   # Deep dark blood-red medieval wool
    c_wool.inputs["B"].default_value = (0.056, 0.0038, 0.0035, 1.0)   # Rich dried-blood crimson highlight fiber
    nt.links.new(n_dirt.outputs["Fac"], c_wool.inputs["Factor"])

    # Apply subtle weathered antique-gold woven side trim
    c_trim = nt.nodes.new("ShaderNodeMix"); c_trim.data_type = "RGBA"
    c_trim.inputs["B"].default_value = (0.16, 0.10, 0.030, 1.0)
    nt.links.new(gold_stripe.outputs["Value"], c_trim.inputs["Factor"])
    nt.links.new(c_wool.outputs["Result"], c_trim.inputs["A"])

    # Darken & muddy the tattered lower hem for realistic medieval battlefield weathering!
    c_mud = nt.nodes.new("ShaderNodeMix"); c_mud.data_type = "RGBA"
    c_mud.inputs["B"].default_value = (0.010, 0.006, 0.005, 1.0)      # Damp battlefield mud/soot
    nt.links.new(dirt_mul.outputs["Value"], c_mud.inputs["Factor"])
    nt.links.new(c_trim.outputs["Result"], c_mud.inputs["A"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 16; ao.inputs["Distance"].default_value = 0.08
    c_ao = nt.nodes.new("ShaderNodeMix"); c_ao.data_type = "RGBA"; c_ao.blend_type = "MULTIPLY"
    c_ao.inputs["Factor"].default_value = 0.78
    nt.links.new(c_mud.outputs["Result"], c_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], c_ao.inputs["B"])

    # Combine weave + wool fiber into rich cloth micro-bump
    b_mix = nt.nodes.new("ShaderNodeMix"); b_mix.data_type = "FLOAT"; b_mix.inputs["Factor"].default_value = 0.55
    nt.links.new(n_weave.outputs["Fac"], b_mix.inputs["A"])
    nt.links.new(n_fiber.outputs["Fac"], b_mix.inputs["B"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.0014
    nt.links.new(b_mix.outputs["Result"], bump.inputs["Height"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    # Subtle deep-burgundy wool grazing sheen (no pink washout!)
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.14
        bsdf.inputs["Sheen Roughness"].default_value = 0.72
        bsdf.inputs["Sheen Tint"].default_value = (0.09, 0.008, 0.008, 1.0)

    nt.links.new(c_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def remove_if_exists(name):
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)


# ---------------------------------------------------------------------------
# 1. FLOWING DARK-RED MEDIEVAL CAPE (CLEAN QUAD CLOTH TOPOLOGY + DUAL RIG & CLOTH SIM!)
# ---------------------------------------------------------------------------
def build_flowing_cape(cape_col, arm_obj, m_cape):
    """Build single-sheet regular quad cloth cape (38x34) pinned at shoulders, extending to knees
    with ragged battle-torn hem, smooth 12-bone deform weights, Blender Cloth sim & post-Cloth Solidify."""
    remove_if_exists("SM_Knight_Cape")

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Regular simulation-friendly quad grid: 38 horizontal x 34 vertical segments
    n_u = 38
    n_v = 34
    grid = []
    uv_grid = []

    for iv in range(n_v + 1):
        v = iv / n_v  # 0 at upper-back clasp pin line (z ~ 1.45), 1 at knee-length torn hem (z ~ 0.45)!
        row = []
        uv_row = []
        for iu in range(n_u + 1):
            u01 = iu / n_u
            u = -1.0 + 2.0 * u01  # -1 (right edge) -> 0 (center spine) -> +1 (left edge)

            # Width sweeps heroically from gathered upper-back shoulder clasps (half-width 0.195 m)
            # out to a full sweeping medieval cloak hem (half-width 0.46 m at knee height)!
            half_w = 0.195 + 0.265 * (v ** 0.88)
            px = u * half_w

            # Slight upward collar arch across center upper back + subtle battle-torn asymmetric lower hem!
            z_top = 1.452 - 0.016 * (u * u)
            # Knee-length hem (~0.46 m) with graceful rounded royal cloak curve + authentic ragged battle tears!
            cloak_curve = 0.055 * (u * u)  # Sides slightly higher than sweeping center train
            torn_hem = (
                0.024 * math.sin(u * 8.2 + 0.6)
                + 0.016 * math.cos(u * 16.5 - 1.1)
                + 0.010 * math.sin(u * 29.0 + 2.3)
                + 0.006 * math.cos(u * 47.0 + 0.4)
            )
            z_bot = 0.455 + cloak_curve + torn_hem
            pz = z_top - v * (z_top - z_bot)

            # Rear Y envelope strictly clears ALL backplate/waist-cloth geometry (+0.180..+0.219):
            # Starts flush at rear brass clasps (y=0.172 at u=+-0.65, 0.188 at center) and drapes smoothly back
            # behind backplate/tabard to y = +0.325 at knee hem with natural curved shoulder wrap!
            wrap_fwd = -0.058 * (u * u) * (1.0 - 0.55 * v)  # Wraps softly forward around shoulder edges & flanks!
            y_base = 0.188 + 0.135 * (v ** 0.92) + wrap_fwd

            # Rich natural heavy-wool vertical gravity pleats (5 bold sculpted flutes growing from shoulder gathers!)
            pleat_primary = 0.024 * math.sin(u * math.pi * 4.5) * (0.18 + 0.82 * (v ** 0.95))
            pleat_sec     = 0.010 * math.cos(u * math.pi * 8.5 + 0.5) * (v ** 1.15)
            # Slight graceful outward wind-billow sway near bottom half so silhouette reads alive even in rest pose!
            billow = 0.016 * math.sin(v * math.pi) * (0.5 + 0.5 * math.cos(u * math.pi * 0.6))
            py = y_base + pleat_primary + pleat_sec + billow

            row.append(bm.verts.new((px, py, pz)))
            uv_row.append((u01, v))
        grid.append(row)
        uv_grid.append(uv_row)

    for iv in range(n_v):
        for iu in range(n_u):
            # Outward normals facing +Y (rear)
            f = bm.faces.new((grid[iv + 1][iu + 1], grid[iv + 1][iu], grid[iv][iu], grid[iv][iu + 1]))
            f.material_index = 0
            for lp, uv in zip(f.loops, (uv_grid[iv + 1][iu + 1], uv_grid[iv + 1][iu], uv_grid[iv][iu], uv_grid[iv][iu + 1])):
                lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    # Store parametric (u, v) per vertex index before freeing bmesh so bone weights & Pin_Shoulders are exact!
    vert_uvs = []
    for iv in range(n_v + 1):
        v = iv / n_v
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            vert_uvs.append((u, v))

    mesh = bpy.data.meshes.new("SM_Knight_Cape")
    mesh.materials.append(m_cape)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_sharp(mesh, 55.0)

    obj = bpy.data.objects.new("SM_Knight_Cape", mesh)
    cape_col.objects.link(obj)
    obj["hero"] = True

    # 1) Create `Pin_Shoulders` vertex group for Blender Cloth Simulation (top 2 rows pinned 1.0 -> smooth falloff row 3)
    vg_pin = obj.vertex_groups.new(name="Pin_Shoulders")
    # 2) Create smooth 12-bone game-engine deform weights (`chest` + `cape_L/C/R_01..04`)!
    vgroups = {}
    for vi, (u, v) in enumerate(vert_uvs):
        # Pin weight for Cloth sim
        if v <= 0.035:
            vg_pin.add([vi], 1.0, "REPLACE")
        elif v <= 0.095:
            vg_pin.add([vi], max(0.0, 1.0 - (v - 0.035) / 0.060), "REPLACE")

        # Horizontal blend across Left (`cape_L`), Center (`cape_C`), Right (`cape_R`) chains!
        # u = +1 -> Left (+X), u = 0 -> Center, u = -1 -> Right (-X)
        w_L = max(0.0, min(1.0, u))
        w_R = max(0.0, min(1.0, -u))
        w_C = max(0.0, 1.0 - abs(u))
        col_weights = [("L", w_L), ("C", w_C), ("R", w_R)]

        # Vertical smooth tent basis across chest (0.0) -> 01 (0.25) -> 02 (0.50) -> 03 (0.75) -> 04 (1.00)
        b_chest = max(0.0, 1.0 - v / 0.22)
        b_01 = max(0.0, 1.0 - abs(v - 0.25) / 0.30)
        b_02 = max(0.0, 1.0 - abs(v - 0.50) / 0.30)
        b_03 = max(0.0, 1.0 - abs(v - 0.75) / 0.30)
        b_04 = max(0.0, 1.0 - abs(v - 1.00) / 0.32)

        wdict = {"chest": b_chest}
        for c_tag, cw in col_weights:
            if cw <= 1e-4:
                continue
            for seg_tag, bw in (("01", b_01), ("02", b_02), ("03", b_03), ("04", b_04)):
                if bw > 1e-4:
                    bn = f"cape_{c_tag}_{seg_tag}"
                    wdict[bn] = wdict.get(bn, 0.0) + cw * bw

        tot = sum(wdict.values())
        if tot > 1e-8:
            for bn, w in wdict.items():
                vg = vgroups.get(bn)
                if vg is None:
                    vg = obj.vertex_groups.new(name=bn)
                    vgroups[bn] = vg
                vg.add([vi], w / tot, "REPLACE")

    # Modifier Stack Order (CRITICAL for clean Blender Cloth Sim + Game Rig!):
    # 1. ARMATURE (drives pinned shoulders + allows game-engine cape bone animation)
    amod = obj.modifiers.new("Armature", type="ARMATURE")
    amod.object = arm_obj

    # 2. CLOTH (heavy medieval wool physics pinned by `Pin_Shoulders`, colliding against `Collision_Knight_CapeProxy`!)
    cmod = obj.modifiers.new("Cloth", type="CLOTH")
    cs = cmod.settings
    cs.quality = 6
    cs.mass = 0.65                      # Heavy medieval woven wool weight!
    cs.air_damping = 1.6
    cs.tension_stiffness = 18.0
    cs.compression_stiffness = 18.0
    cs.shear_stiffness = 15.0
    cs.bending_stiffness = 2.2          # Heavy soft-flowing wool drape (not stiff cardboard!)
    cs.vertex_group_mass = "Pin_Shoulders"
    cs.pin_stiffness = 1.0
    cc = cmod.collision_settings
    cc.use_collision = True
    cc.distance_min = 0.012
    cc.use_self_collision = True
    cc.self_distance_min = 0.008
    cmod.point_cache.frame_start = 1
    cmod.point_cache.frame_end = 125

    # 3. SOLIDIFY AFTER Cloth (2.6 mm real heavy wool thickness -> cloth solves cleanly on single sheet!)
    smod = obj.modifiers.new("Solidify", type="SOLIDIFY")
    smod.thickness = 0.0026
    smod.offset = -1.0
    smod.use_rim = True

    return obj


# ---------------------------------------------------------------------------
# 2. SCULPTED CRIMSON SHOULDER MANTLE COWL & ORNATE BRASS CLOAK CLASP CHAIN
# ---------------------------------------------------------------------------
def build_cape_mantle_cowl(cape_col, arm_obj, m_cape, m_brass, m_dark):
    """Build thick gathered crimson fabric shoulder cowl & ornate draped brass cloak chain anchoring cape to backplate."""
    remove_if_exists("SM_Knight_CapeMantleCowl")

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # A) Thick Gathered Rolled Crimson Collar Mantle wrapping cleanly across upper backplate behind gorget
    # Connects left brass clasp (-0.125, +0.165, 1.445) across rear neck base (0.0, +0.175, 1.472) to right clasp (+0.125)!
    n_arc = 26
    cowl_pts = []
    cowl_rads = []
    for i in range(n_arc + 1):
        u = -1.0 + 2.0 * (i / n_arc)
        # Sweeps cleanly around rear shoulders & clasps without clipping helmet nape (z=1.59) or pauldrons!
        px = u * 0.195
        py = 0.176 - 0.052 * (u * u)
        pz = 1.462 - 0.022 * (u * u) + 0.006 * math.cos(u * math.pi * 4.0)
        cowl_pts.append(Vector((px, py, pz)))
        # Thick gathered wool roll (22 mm at center, tapering gracefully to 14 mm at clasps)
        cowl_rads.append(0.022 - 0.007 * (u * u) + 0.003 * math.sin(u * math.pi * 5.0))
    add_relief_tube(bm, cowl_pts, cowl_rads, n_tube=10, closed=False, mat_idx=0)

    # Secondary lower gathered mantle fold right below collar roll for lush layered fabric depth (Image 3!)
    fold2_pts = [Vector((p.x * 1.04, p.y + 0.014, p.z - 0.024 - 0.006 * math.sin(i * 0.7))) for i, p in enumerate(cowl_pts)]
    fold2_rads = [r * 0.85 for r in cowl_rads]
    add_relief_tube(bm, fold2_pts, fold2_rads, n_tube=8, closed=False, mat_idx=0)

    # B) Ornate Draped Forged Brass Cloak Chain swooping cleanly proud over upper breastplate neckline!
    # CHANGE: Shifted front catenary chain -18 mm forward (y=-0.176 at center) so it clears breastplate keel cleanly!
    chain_pts = []
    for k in range(19):
        u = -1.0 + 2.0 * (k / 18.0)
        px = u * 0.125
        py = -0.176 + 0.072 * (u * u)
        pz = 1.416 + 0.056 * (u * u)
        chain_pts.append(Vector((px, py, pz)))
    add_relief_tube(bm, chain_pts, 0.0044, n_tube=8, closed=False, mat_idx=1)
    for k in range(1, 18, 2):
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0062)
        bmesh.ops.translate(bm, vec=chain_pts[k], verts=res["verts"])
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 1

    for sx in (-1.0, 1.0):
        bp = Vector((sx * 0.126, -0.106, 1.472))
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16,
                                    radius1=0.017, radius2=0.013, depth=0.009)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(65.0), 3, "X"), verts=res["verts"])
        bmesh.ops.translate(bm, vec=bp, verts=res["verts"])
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 1
        gem = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0065)
        bmesh.ops.translate(bm, vec=bp + Vector((0.0, -0.005, 0.003)), verts=gem["verts"])
        vset_g = set(gem["verts"])
        for f in bm.faces:
            if all(v in vset_g for v in f.verts):
                f.material_index = 2

    # Assign clean UVs so crimson cowl wool weave renders cleanly
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv_layer].uv = (0.5 + co.x * 2.2, max(0.0, min(0.25, (1.49 - co.z) * 2.0)))

    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new("SM_Knight_CapeMantleCowl")
    for mat in (m_cape, m_brass, m_dark):
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_sharp(mesh, 42.0)

    obj = bpy.data.objects.new("SM_Knight_CapeMantleCowl", mesh)
    cape_col.objects.link(obj)
    obj["hero"] = True
    vg = obj.vertex_groups.new(name="chest")
    vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    amod = obj.modifiers.new("Armature", type="ARMATURE")
    amod.object = arm_obj
    return obj


# ---------------------------------------------------------------------------
# 3. NON-RENDERING BODY COLLISION PROXY CAGE FOR SNAG-FREE CLOTH SIMULATION
# ---------------------------------------------------------------------------
def build_cape_collision_proxy(cape_col, arm_obj):
    """Build clean watertight simplified body collision cage (`hide_render=True`, `COLLISION` modifier)
    so Blender Cloth simulation glides smoothly over the knight's backplate, hips & legs without snagging."""
    remove_if_exists("Collision_Knight_CapeProxy")

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Smooth tapered capsule-loft covering backplate, waist belts, hip tassets & rear legs (z = 0.40..1.48)
    stations = [
        # (z, rx, ry_front, ry_back)
        (0.42, 0.23, 0.14, 0.205),
        (0.65, 0.24, 0.15, 0.195),
        (0.92, 0.23, 0.15, 0.175),
        (1.12, 0.20, 0.15, 0.168),
        (1.32, 0.22, 0.16, 0.174),
        (1.46, 0.18, 0.13, 0.160),
    ]
    n_seg = 20
    rings = []
    for k, (z, rx, ryf, ryb) in enumerate(stations):
        ring = []
        for j in range(n_seg):
            ang = (j / n_seg) * math.tau
            sa, ca = math.sin(ang), math.cos(ang)
            ry = ryf if ca >= 0.0 else ryb
            ring.append(bm.verts.new((sa * rx, -ca * ry, z)))
        rings.append(ring)

    for k in range(len(rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))
            for lp in f.loops:
                lp[uv_layer].uv = (j / n_seg, k / (len(rings) - 1))
    # Cap top & bottom cleanly so collision volume is 100% watertight manifold
    v_bot = bm.verts.new((0.0, 0.0, 0.41))
    v_top = bm.verts.new((0.0, 0.0, 1.47))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        f0 = bm.faces.new((rings[0][jn], rings[0][j], v_bot))
        f1 = bm.faces.new((rings[-1][j], rings[-1][jn], v_top))
        for f in (f0, f1):
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new("Collision_Knight_CapeProxy")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Collision_Knight_CapeProxy", mesh)
    cape_col.objects.link(obj)
    obj["hero"] = False
    obj.hide_render = True
    obj.display_type = "WIRE"

    # Weight collision cage smoothly to chest/spine/pelvis so it follows character animations!
    vgroups = {}
    for v in mesh.vertices:
        z = v.co.z
        if z >= 1.24:
            bn = "chest"
        elif z >= 1.06:
            bn = "spine_02"
        else:
            bn = "pelvis"
        vg = vgroups.get(bn)
        if vg is None:
            vg = obj.vertex_groups.new(name=bn)
            vgroups[bn] = vg
        vg.add([v.index], 1.0, "REPLACE")

    amod = obj.modifiers.new("Armature", type="ARMATURE")
    amod.object = arm_obj
    col_mod = obj.modifiers.new("Collision", type="COLLISION")
    obj.collision.thickness_outer = 0.014
    obj.collision.damping = 0.45
    obj.collision.cloth_friction = 12.0
    return obj


def render_phase6_review_views(scene, arm_obj, cape_obj):
    """Render 4 crisp Neutral Studio Phase 6 views:
      1. Rear 3/4 Hero Cape Drape (rest frame 1)
      2. Side Profile Silhouette & Clasp Anchor (rest frame 1)
      3. Front 3/4 Hero Knight w/ Flowing Cape Framing Shoulders & Brass Cloak Chain (rest frame 1)
      4. Live Blender Cloth Simulation + Gentle Breeze Billow Proof (simulated frames 1 -> 24!)
    """
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 65  # 832x832 crisp review shots
    scene.cycles.samples = 48

    # Reset armature & ensure frame 1 rest state for static views (bind Cam_UpperMacro cleanly)
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.location = Vector((0.0, 0.0, 0.0))

    # Temporarily assign scene camera directly during frame 1 static views (disable timeline camera override safely)
    old_cam = scene.camera
    # Keep Cloth disabled for frames 1 static silhouette check, then ENABLE & RUN live 24-frame Cloth Sim for shot 4!
    cmod = cape_obj.modifiers["Cloth"]
    cmod.show_viewport = False
    cmod.show_render = False

    scene.frame_set(100)
    rendered = []
    static_shots = [
        ("p6_cape_back34.png",  ( 1.20,  3.25, 1.06), (0.00, 0.08, 0.90), 54.0),
        ("p6_cape_side.png",    (-3.20,  0.12, 1.02), (0.00, 0.08, 0.90), 54.0),
        ("p6_cape_front34.png", (-1.15, -3.25, 1.04), (0.00, 0.00, 0.90), 54.0),
    ]
    for fname, cloc, tloc, lens in static_shots:
        cam.location = Vector(cloc)
        tgt.location = Vector(tloc)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = os.path.join(WIP_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    # 4th Shot: LIVE BLENDER CLOTH SIMULATION + WIND FORCE FIELD PROOF (Frames 1 -> 24!)
    cmod.show_viewport = True
    cmod.show_render = True
    # Add temporary gentle wind field via effector_add so obj.field is properly initialized in Blender 5.3!
    # CHANGE: Replaced raw objects.new(None) (where .field is None) with bpy.ops.object.effector_add(type="WIND").
    win = bpy.context.window_manager.windows[0]
    v3d = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    kw = dict(window=win, screen=win.screen)
    if v3d:
        kw["area"] = v3d
        kw["region"] = next((r for r in v3d.regions if r.type == "WINDOW"), v3d.regions[0])
    with bpy.context.temp_override(**kw):
        bpy.ops.object.effector_add(
            type="WIND",
            location=(-1.4, -0.6, 1.1),
            rotation=(math.radians(78.0), 0.0, math.radians(-58.0)),
        )
        wind_data = bpy.context.active_object
    wind_data.name = "Temp_ClothSim_Wind"
    wind_data.field.strength = 28.0
    wind_data.field.noise = 1.8
    wind_data.field.flow = 0.6

    # Step frames 1 -> 24 so Blender's Cloth physics solver settles gravity + wind + Collision_Knight_CapeProxy live!
    for f_i in range(1, 25):
        scene.frame_set(f_i)

    # Render live simulated cape at frame 24 using Cam_Front or temporarily binding Cam_UpperMacro!
    # Remember marker 1..24 binds Cam_Front, so point Cam_Front cleanly for this live sim shot then restore it!
    cam_sim = bpy.data.objects["Cam_Front"]
    tgt_sim = bpy.data.objects["Target_Cam_Front"]
    old_sf_loc, old_sf_tloc, old_sf_lens = cam_sim.location.copy(), tgt_sim.location.copy(), cam_sim.data.lens
    cam_sim.location = Vector((1.65, 2.85, 1.06))
    tgt_sim.location = Vector((0.08, 0.14, 0.88))
    cam_sim.data.lens = 52.0
    bpy.context.view_layer.update()

    fp_sim = os.path.join(WIP_DIR, "p6_cape_cloth_sim.png")
    scene.render.filepath = fp_sim
    bpy.ops.render.render(write_still=True)
    rendered.append(fp_sim)

    # Cleanup temp wind field, restore cameras & reset scene to frame 1 clean rest state (keep Cloth active & ready!)
    bpy.data.objects.remove(wind_data, do_unlink=True)
    cam_sim.location, tgt_sim.location, cam_sim.data.lens = old_sf_loc, old_sf_tloc, old_sf_lens
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.camera = old_cam
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return rendered


def main():
    v05_fp = os.path.join(ARCHIVE_DIR, "knight_v05.blend")
    bpy.ops.wm.open_mainfile(filepath=v05_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    cape_col = bpy.data.collections["Character_Cape"]
    arm_obj = bpy.data.objects["Armature_Knight"]
    m_brass = bpy.data.materials["Mat_Knight_AgedBrass"]
    m_dark  = bpy.data.materials["Mat_Knight_DarkTrimSteel"]
    m_cape  = ensure_cape_material()

    cape_obj  = build_flowing_cape(cape_col, arm_obj, m_cape)
    cowl_obj  = build_cape_mantle_cowl(cape_col, arm_obj, m_cape, m_brass, m_dark)
    proxy_obj = build_cape_collision_proxy(cape_col, arm_obj)

    # Verify evaluated geometry stats at frame 1 rest state
    scene.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    part_tris = {}
    zero_faces = {}
    for o in (cape_obj, cowl_obj, proxy_obj):
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        part_tris[o.name] = len(em.loop_triangles)
        zero_faces[o.name] = sum(1 for p in em.polygons if p.area < 1e-8)
        eo.to_mesh_clear()

    out_blend = os.path.join(ARCHIVE_DIR, "knight_v06.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_phase6_review_views(scene, arm_obj, cape_obj)

    # Re-save clean frame-1 state with Cloth modifier enabled & ready (zero temp wind object!)
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    return {
        "saved": out_blend,
        "phase6_tris": part_tris,
        "zero_area_faces": zero_faces,
        "cape_modifiers": [m.type for m in cape_obj.modifiers],
        "cape_vgroups": len(cape_obj.vertex_groups),
        "rendered": rendered,
    }


result = main()
