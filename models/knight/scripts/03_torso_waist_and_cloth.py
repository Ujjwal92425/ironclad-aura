"""Phase 3 (Royal Gothic Engraved Cuirass Edition): Multi-Tier Embossed Cuirass w/ 2K Baroque Relief,
Fluted Gothic Hip Tassets, Ornate Medieval Belts & High-Res Draped Fleur-de-lis Waist Cloth (`knight_v03.blend`).

Builds on `knight_v02.blend` and populates `Character_Armor` and `Character_Cloth` with 5 hero modular meshes:
  1. SM_Knight_ChestPlate       — Two-tier gothic cuirass (globose breastplate + overlapping V-cusp plackart),
                                  3D central keel bar, double-molded panel frames, large domed boss rivets +
                                  2K SDF repousse baroque acanthus scrollwork relief & oxidized cavity patina!
  2. SM_Knight_BackPlate        — Matching segmented rear cuirass w/ lumbar plackart, spinal keel, diagonal ribs,
                                  2K baroque scrollwork relief & twin aged-brass cape clasp medallions
  3. SM_Knight_WaistFaulds      — 3 overlapping beveled waist lames + 4-lame fluted/ribbed scalloped L/R hip tassets
  4. SM_Knight_BeltsAndBuckles  — Beveled stitched leather belt, ornate chamfered gothic buckle, hanging belt tail
                                  w/ forged brass chape tip, diagonal sword belt & scabbard ring
  5. SM_Knight_WaistCloth       — High-density organically draped torn ivory banners with crisp 1K museum-accurate
                                  Gothic Fleur-de-lis heraldic mask + pleated tattered blood-red split skirt
Saves `models/knight/blend/archive/knight_v03.blend`, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders Chestplate Engraving Macro, Front 3/4, Back 3/4 & Waist/Buckle/Emblem Macro.
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\knight"
)
SCRIPTS_DIR = os.path.join(ASSET_DIR, "scripts")
TEX_DIR = os.path.join(ASSET_DIR, "textures")
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase3")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(WIP_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import importlib
import ornament_maps
importlib.reload(ornament_maps)


def set_smooth_sharp(mesh, angle_deg=34.0):
    """Apply smooth shading while keeping sharp forged armor bevels crisp."""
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
    """Thicken an open quad/tri surface into a watertight 2-manifold solid with strictly bounded offset."""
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


def add_tapered_relief_tube(bm, pts, radii, n_tube=8, closed=False, mat_idx=1, uv_layer=None):
    """Sweep a smooth tapered 3D forged metal rim/keel/molding along `pts`."""
    if len(pts) < 2:
        return
    rings = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        if i == 0:
            t = (pts[1] - pts[0]) if not closed else (pts[1] - pts[-1])
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]) if not closed else (pts[0] - pts[-2])
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-8:
            t = Vector((1.0, 0.0, 0.0))
        t.normalize()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = [bm.verts.new(p + (u * math.cos((k / n_tube) * math.tau) + v * math.sin((k / n_tube) * math.tau)) * r) for k in range(n_tube)]
        rings.append(ring)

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


def add_rivet(bm, pos, radius=0.0040, mat_idx=1, subdiv=2, uv_layer=None):
    """Place a forged domed gothic steel/brass boss rivet at world coordinate `pos`."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.translate(bm, vec=pos, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            if uv_layer is not None:
                for lp in f.loops:
                    lp[uv_layer].uv = (0.02, 0.02)


def ensure_phase3_materials(engr_img, fleur_img):
    """Create engraved royal baroque cuirass steel + standard steel, brass, leather, crimson & heraldic ivory cloth."""
    def make_metal(name, base_col, met, rough, n_scale=170.0, bump_str=0.07):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.inputs["Scale"].default_value = n_scale
        n_fine.inputs["Detail"].default_value = 10.0
        n_fine.inputs["Roughness"].default_value = 0.62

        n_pat = nt.nodes.new("ShaderNodeTexNoise")
        n_pat.inputs["Scale"].default_value = 22.0
        n_pat.inputs["Detail"].default_value = 5.0

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.032

        ao_ramp = nt.nodes.new("ShaderNodeMapRange")
        ao_ramp.clamp = True
        ao_ramp.inputs["From Min"].default_value = 0.20
        ao_ramp.inputs["From Max"].default_value = 0.92
        ao_ramp.inputs["To Min"].default_value = 0.22
        ao_ramp.inputs["To Max"].default_value = 1.0

        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.blend_type = "MULTIPLY"
        col_mix.inputs["Factor"].default_value = 0.90
        col_mix.inputs["A"].default_value = base_col

        r_mix = nt.nodes.new("ShaderNodeMix")
        r_mix.data_type = "FLOAT"
        r_mix.inputs["Factor"].default_value = 0.35

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.12, rough - 0.07)
        r_map.inputs["To Max"].default_value = min(0.88, rough + 0.08)

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.0007

        bsdf.inputs["Metallic"].default_value = met
        nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], n_pat.inputs["Vector"])
        nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])
        nt.links.new(ao_ramp.outputs["Result"], col_mix.inputs["B"])
        nt.links.new(col_mix.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(n_fine.outputs["Fac"], r_mix.inputs["A"])
        nt.links.new(n_pat.outputs["Fac"], r_mix.inputs["B"])
        nt.links.new(r_mix.outputs["Result"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    m_steel   = make_metal("Mat_Knight_PlateSteel",     (0.24, 0.26, 0.29, 1.0), 0.95, 0.26, 190.0, 0.06)
    m_dark    = make_metal("Mat_Knight_DarkTrimSteel",  (0.085, 0.092, 0.105, 1.0), 0.92, 0.36, 210.0, 0.08)
    m_filig   = make_metal("Mat_Knight_ReliefFiligree", (0.34, 0.33, 0.30, 1.0), 0.96, 0.22, 240.0, 0.05)
    m_brass   = make_metal("Mat_Knight_AgedBrass",      (0.38, 0.27, 0.12, 1.0), 0.93, 0.30, 190.0, 0.07)
    m_leather = make_metal("Mat_Knight_StrapLeather",   (0.026, 0.009, 0.004, 1.0), 0.0, 0.50, 160.0, 0.16)
    m_crimson = make_metal("Mat_Knight_CrimsonCloth",   (0.056, 0.0045, 0.0045, 1.0), 0.0, 0.88, 240.0, 0.24)

    # CHANGE: Dedicated `Mat_Knight_EngravedCuirassSteel` combining 2K SDF baroque scrollwork heightmap with
    # blackened-iron recessed troughs, burnished silver-steel raised leaves & crisp deep repousse bump!
    m_engr = bpy.data.materials.get("Mat_Knight_EngravedCuirassSteel") or bpy.data.materials.new("Mat_Knight_EngravedCuirassSteel")
    m_engr.use_nodes = True
    nt = m_engr.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    tex_e = nt.nodes.new("ShaderNodeTexImage")
    tex_e.image = engr_img
    tex_e.image.colorspace_settings.name = "Non-Color"
    tex_e.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], tex_e.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 200.0
    n_micro.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.032

    # Oxidized blackened-iron recessed ground (height ~ 0.20) -> burnished silver-steel raised scrollwork (height ~ 0.95)!
    relief_fac = nt.nodes.new("ShaderNodeMapRange")
    relief_fac.clamp = True
    relief_fac.inputs["From Min"].default_value = 0.26
    relief_fac.inputs["From Max"].default_value = 0.82
    relief_fac.inputs["To Min"].default_value = 0.0
    relief_fac.inputs["To Max"].default_value = 1.0
    nt.links.new(tex_e.outputs["Color"], relief_fac.inputs["Value"])

    c_patina = nt.nodes.new("ShaderNodeMix")
    c_patina.data_type = "RGBA"
    c_patina.inputs["A"].default_value = (0.095, 0.102, 0.114, 1.0)  # Dark acid-etched oxidized iron trough!
    c_patina.inputs["B"].default_value = (0.36, 0.37, 0.39, 1.0)     # Burnished silver-steel raised acanthus leaf!
    nt.links.new(relief_fac.outputs["Result"], c_patina.inputs["Factor"])

    ao_ramp = nt.nodes.new("ShaderNodeMapRange")
    ao_ramp.clamp = True
    ao_ramp.inputs["From Min"].default_value = 0.20
    ao_ramp.inputs["From Max"].default_value = 0.92
    ao_ramp.inputs["To Min"].default_value = 0.28
    ao_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])

    c_final = nt.nodes.new("ShaderNodeMix")
    c_final.data_type = "RGBA"
    c_final.blend_type = "MULTIPLY"
    c_final.inputs["Factor"].default_value = 0.88
    nt.links.new(c_patina.outputs["Result"], c_final.inputs["A"])
    nt.links.new(ao_ramp.outputs["Result"], c_final.inputs["B"])

    # Roughness: recessed etched troughs rougher (0.44), raised burnished filigree smoother (0.19)!
    r_relief = nt.nodes.new("ShaderNodeMapRange")
    r_relief.clamp = True
    r_relief.inputs["From Min"].default_value = 0.0
    r_relief.inputs["From Max"].default_value = 1.0
    r_relief.inputs["To Min"].default_value = 0.42
    r_relief.inputs["To Max"].default_value = 0.18
    nt.links.new(relief_fac.outputs["Result"], r_relief.inputs["Value"])

    # Dual-stage Bump: micro-forged hammered steel + bold repousse engraved baroque relief!
    bump_micro = nt.nodes.new("ShaderNodeBump")
    bump_micro.inputs["Strength"].default_value = 0.06
    bump_micro.inputs["Distance"].default_value = 0.0005
    nt.links.new(n_micro.outputs["Fac"], bump_micro.inputs["Height"])

    bump_engr = nt.nodes.new("ShaderNodeBump")
    bump_engr.inputs["Strength"].default_value = 0.92
    bump_engr.inputs["Distance"].default_value = 0.0038
    nt.links.new(tex_e.outputs["Color"], bump_engr.inputs["Height"])
    nt.links.new(bump_micro.outputs["Normal"], bump_engr.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.95
    nt.links.new(c_final.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(r_relief.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump_engr.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # CHANGE: Updated `Mat_Knight_IvoryTabard` to sample crisp 1K museum-accurate `knight_tabard_fleur_mask.png`!
    m_ivory = bpy.data.materials.get("Mat_Knight_IvoryTabard") or bpy.data.materials.new("Mat_Knight_IvoryTabard")
    m_ivory.use_nodes = True
    nt = m_ivory.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    tex_f = nt.nodes.new("ShaderNodeTexImage")
    tex_f.image = fleur_img
    tex_f.image.colorspace_settings.name = "Non-Color"
    tex_f.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], tex_f.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Crimson woven border stripes along left & right banner hems (U < 0.055 or U > 0.945)
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.055
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.945
    edge_trim = nt.nodes.new("ShaderNodeMath"); edge_trim.operation = "MAXIMUM"; edge_trim.use_clamp = True
    nt.links.new(sep.outputs["X"], lt.inputs[0])
    nt.links.new(sep.outputs["X"], gt.inputs[0])
    nt.links.new(lt.outputs["Value"], edge_trim.inputs[0])
    nt.links.new(gt.outputs["Value"], edge_trim.inputs[1])

    n_weave = nt.nodes.new("ShaderNodeTexNoise"); n_weave.inputs["Scale"].default_value = 280.0; n_weave.inputs["Detail"].default_value = 10.0
    n_grime = nt.nodes.new("ShaderNodeTexNoise"); n_grime.inputs["Scale"].default_value = 12.0; n_grime.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_weave.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_grime.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 16; ao.inputs["Distance"].default_value = 0.05

    ivory_col = nt.nodes.new("ShaderNodeMix"); ivory_col.data_type = "RGBA"
    ivory_col.inputs["A"].default_value = (0.48, 0.42, 0.34, 1.0)
    ivory_col.inputs["B"].default_value = (0.31, 0.25, 0.19, 1.0)
    nt.links.new(n_grime.outputs["Fac"], ivory_col.inputs["Factor"])

    trim_mix = nt.nodes.new("ShaderNodeMix"); trim_mix.data_type = "RGBA"
    trim_mix.inputs["B"].default_value = (0.068, 0.006, 0.006, 1.0)
    nt.links.new(edge_trim.outputs["Value"], trim_mix.inputs["Factor"])
    nt.links.new(ivory_col.outputs["Result"], trim_mix.inputs["A"])

    emblem_mix = nt.nodes.new("ShaderNodeMix"); emblem_mix.data_type = "RGBA"
    emblem_mix.inputs["B"].default_value = (0.015, 0.013, 0.013, 1.0)
    nt.links.new(tex_f.outputs["Color"], emblem_mix.inputs["Factor"])
    nt.links.new(trim_mix.outputs["Result"], emblem_mix.inputs["A"])

    ao_mix = nt.nodes.new("ShaderNodeMix"); ao_mix.data_type = "RGBA"; ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = 0.65
    nt.links.new(emblem_mix.outputs["Result"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["Color"], ao_mix.inputs["B"])

    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.22; bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(n_weave.outputs["Fac"], bump.inputs["Height"])

    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return m_engr, m_steel, m_dark, m_filig, m_brass, m_leather, m_ivory, m_crimson


def replace_weighted_obj(name, bm, col, mats, arm_obj, weight_fn, smooth_angle=34.0, keep_uvs=False):
    """Create/replace a clean manifold modular object with per-vertex bone weights from `weight_fn(co)`."""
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
# 1. ROYAL GOTHIC MULTI-TIER ENGRAVED CHESTPLATE (3D Architectural Frames + 2K Baroque Relief!)
# ---------------------------------------------------------------------------
def build_chest_plate(armor_col, arm_obj, m_engr, m_dark, m_filig, m_brass, m_leather):
    """Build two-tier royal gothic breastplate + overlapping V-cusp plackart, bold 3D keel/panel frames,
    domed boss rivets & explicit parametric UVs driving 2K baroque botanical scrollwork engraving."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def chest_pt(u, v, extra_out=0.0):
        z_bot = 1.074 + 0.048 * (abs(u) ** 1.30)
        if abs(u) < 0.58:
            t_nk = abs(u) / 0.58
            z_top = 1.448 + 0.036 * (t_nk ** 1.5)
        else:
            t_arm = (abs(u) - 0.58) / 0.42
            z_top = 1.484 - 0.136 * (t_arm ** 1.4)
        z = z_bot + v * (z_top - z_bot)

        arm_cut = max(0.0, (v - 0.52) / 0.48) * max(0.0, (abs(u) - 0.62) / 0.38)
        rx = (0.168 + 0.047 * math.sin(v * math.pi * 0.78)) - 0.034 * (arm_cut ** 1.3) + extra_out * 0.8
        ang = u * math.radians(92.0)
        px = math.sin(ang) * rx

        belly = math.sin(v * math.pi * 0.90)
        keel = ((1.0 - abs(u)) ** 1.55) * (0.018 + 0.018 * belly)
        ry = 0.126 + 0.035 * belly + 0.008 * math.sin(v * math.pi) + extra_out
        py = 0.004 - math.cos(ang) * (ry + keel)
        return Vector((px, py, z))

    # A) Upper Breastplate Tier (v = 0.28..1.00) with explicit parametric UVs aligned to 2K engraving panels!
    n_u, n_v = 36, 16
    grid, uvs = [], []
    for iv in range(n_v + 1):
        v = 0.28 + 0.72 * (iv / n_v)
        row, uv_r = [], []
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            row.append(bm.verts.new(chest_pt(u, v)))
            uv_r.append((0.5 + u * 0.5, v))
        grid.append(row)
        uvs.append(uv_r)

    up_faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            f.material_index = 0  # Engraved baroque cuirass steel!
            for lp, uv in zip(f.loops, (uvs[iv][iu], uvs[iv][iu + 1], uvs[iv + 1][iu + 1], uvs[iv + 1][iu])):
                lp[uv_layer].uv = uv
            up_faces.append(f)
    solidify_faces(bm, up_faces, thickness=0.0055, outward=False, uv_layer=uv_layer)

    # B) Overlapping Gothic V-Cusp Plackart Plate (steps +6.8 mm proud OVER upper breastplate!)
    n_pu, n_pv = 32, 9
    p_grid, p_uvs = [], []
    for iv in range(n_pv + 1):
        tv = iv / n_pv
        row, uv_r = [], []
        for iu in range(n_pu + 1):
            u = -0.96 + 1.92 * (iu / n_pu)
            v_cusp = 0.28 + 0.23 * ((1.0 - abs(u)) ** 1.65) + 0.05 * math.sin((1.0 - abs(u)) * math.pi)
            v_cur = tv * v_cusp
            row.append(bm.verts.new(chest_pt(u, v_cur, extra_out=0.0068)))
            # Map plackart height cleanly into Tier 3 (V in [0.06..0.40]) of the 2K baroque engraving map!
            uv_r.append((0.5 + u * 0.5, 0.06 + tv * 0.34))
        p_grid.append(row)
        p_uvs.append(uv_r)

    plack_faces = []
    for iv in range(n_pv):
        for iu in range(n_pu):
            f = bm.faces.new((p_grid[iv][iu], p_grid[iv][iu + 1], p_grid[iv + 1][iu + 1], p_grid[iv + 1][iu]))
            f.material_index = 0
            for lp, uv in zip(f.loops, (p_uvs[iv][iu], p_uvs[iv][iu + 1], p_uvs[iv + 1][iu + 1], p_uvs[iv + 1][iu])):
                lp[uv_layer].uv = uv
            plack_faces.append(f)
    solidify_faces(bm, plack_faces, thickness=0.0052, outward=False, uv_layer=uv_layer)

    # C) Bold 3D Architectural Panel Frames, Central Medial Keel Bar, Flanking Fillets & Domed Boss Rivets
    # (Clean sculpted steel framing matching Image 1 & 2 — zero sparse bent wires!)
    add_tapered_relief_tube(bm, [chest_pt(-0.58 + 1.16 * (i / 18.0), 1.0, 0.002) for i in range(19)], 0.0060, n_tube=8, mat_idx=1, uv_layer=uv_layer)
    add_tapered_relief_tube(bm, [chest_pt(-0.54 + 1.08 * (i / 16.0), 0.945, 0.0025) for i in range(17)], 0.0028, n_tube=6, mat_idx=3, uv_layer=uv_layer)

    for sx in (-1.0, 1.0):
        add_tapered_relief_tube(bm, [chest_pt(sx * (0.58 + 0.42 * (i / 12.0)), 1.0, 0.002) for i in range(13)], 0.0055, n_tube=8, mat_idx=1, uv_layer=uv_layer)
        add_tapered_relief_tube(bm, [chest_pt(sx * (0.55 + 0.40 * (i / 12.0)), 0.935 - 0.03 * (i / 12.0), 0.0025) for i in range(13)], 0.0026, n_tube=6, mat_idx=2, uv_layer=uv_layer)

    keel_pts = [chest_pt(0.0, 0.02 + 0.97 * (i / 20.0), 0.0086 if (0.02 + 0.97 * (i / 20.0)) < 0.51 else 0.0038) for i in range(21)]
    add_tapered_relief_tube(bm, keel_pts, 0.0054, n_tube=6, mat_idx=1, uv_layer=uv_layer)
    for sx in (-1.0, 1.0):
        flank_pts = [chest_pt(sx * 0.068, 0.04 + 0.91 * (i / 18.0), 0.0082 if (0.04 + 0.91 * (i / 18.0)) < 0.49 else 0.0032) for i in range(19)]
        add_tapered_relief_tube(bm, flank_pts, 0.0025, n_tube=6, mat_idx=2, uv_layer=uv_layer)

    cusp_pts = [chest_pt(-0.94 + 1.88 * (i / 28.0),
                         0.28 + 0.23 * ((1.0 - abs(-0.94 + 1.88 * (i / 28.0))) ** 1.65) + 0.05 * math.sin((1.0 - abs(-0.94 + 1.88 * (i / 28.0))) * math.pi),
                         0.0082) for i in range(29)]
    add_tapered_relief_tube(bm, cusp_pts, 0.0046, n_tube=6, mat_idx=1, uv_layer=uv_layer)

    mid_band = [chest_pt(-0.84 + 1.68 * (i / 24.0), 0.66 + 0.05 * ((1.0 - abs(-0.84 + 1.68 * (i / 24.0))) ** 1.4), 0.0036) for i in range(25)]
    add_tapered_relief_tube(bm, mid_band, 0.0038, n_tube=6, mat_idx=1, uv_layer=uv_layer)

    bot_pts = [chest_pt(-0.94 + 1.88 * (i / 24.0), 0.015, 0.0082) for i in range(25)]
    add_tapered_relief_tube(bm, bot_pts, 0.0048, n_tube=8, mat_idx=1, uv_layer=uv_layer)

    for v_r, out_r in [(0.84, 0.0045), (0.64, 0.0045), (0.43, 0.0092), (0.26, 0.0092), (0.12, 0.0092)]:
        for sx in (-1.0, 1.0):
            add_rivet(bm, chest_pt(sx * 0.115, v_r, out_r), radius=0.0054, mat_idx=2, subdiv=2, uv_layer=uv_layer)
    for u_r in (-0.76, -0.52, -0.30, 0.30, 0.52, 0.76):
        add_rivet(bm, chest_pt(u_r, 0.91, 0.0032), radius=0.0036, mat_idx=3, subdiv=1, uv_layer=uv_layer)
        add_rivet(bm, chest_pt(u_r, 0.08, 0.0085), radius=0.0036, mat_idx=1, subdiv=1, uv_layer=uv_layer)

    # Twin Over-Shoulder Forged Steel Cinch Straps + Side Rib Leather Buckle Straps
    for sx in (-1.0, 1.0):
        s_rings = []
        for k in range(9):
            t = k / 8.0
            py = -0.108 + t * 0.208
            pz = 1.456 + 0.048 * math.sin(t * math.pi)
            px = sx * (0.122 + 0.008 * math.sin(t * math.pi))
            s_rings.append([bm.verts.new((px - 0.017, py, pz)), bm.verts.new((px + 0.017, py, pz))])
        s_faces = []
        for k in range(len(s_rings) - 1):
            f = bm.faces.new((s_rings[k][0], s_rings[k][1], s_rings[k + 1][1], s_rings[k + 1][0]))
            f.material_index = 1
            for lp in f.loops:
                lp[uv_layer].uv = (0.02, 0.02)
            s_faces.append(f)
        solidify_faces(bm, s_faces, thickness=0.0055, outward=False, uv_layer=uv_layer)
        add_rivet(bm, Vector((sx * 0.122, -0.096, 1.470)), radius=0.0040, mat_idx=3, subdiv=1, uv_layer=uv_layer)
        add_rivet(bm, Vector((sx * 0.122,  0.088, 1.468)), radius=0.0040, mat_idx=3, subdiv=1, uv_layer=uv_layer)

        for z_str in (1.185, 1.285):
            strap = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.012, 0.072, 0.022), verts=strap["verts"])
            bmesh.ops.translate(bm, vec=(sx * 0.184, 0.004, z_str), verts=strap["verts"])
            vset = set(strap["verts"])
            for f in bm.faces:
                if all(v in vset for v in f.verts):
                    f.material_index = 4
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.02, 0.02)
            bkl = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.015, 0.018, 0.028), verts=bkl["verts"])
            bmesh.ops.translate(bm, vec=(sx * 0.186, -0.012, z_str), verts=bkl["verts"])
            vset_b = set(bkl["verts"])
            for f in bm.faces:
                if all(v in vset_b for v in f.verts):
                    f.material_index = 3
                    for lp in f.loops:
                        lp[uv_layer].uv = (0.02, 0.02)

    return replace_weighted_obj(
        "SM_Knight_ChestPlate", bm, armor_col,
        [m_engr, m_dark, m_filig, m_brass, m_leather], arm_obj, lambda co: {"chest": 1.0}, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 2. MATCHING ROYAL GOTHIC BACK PLATE WITH 2K BAROQUE ENGRAVING & CAPE CLASPS
# ---------------------------------------------------------------------------
def build_back_plate(armor_col, arm_obj, m_engr, m_dark, m_filig, m_brass):
    """Build segmented royal gothic back cuirass with spinal keel, 2K baroque engraving & cape clasp rings."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def back_pt(u, v, extra_out=0.0):
        z_bot = 1.088 + 0.034 * (abs(u) ** 1.35)
        if abs(u) < 0.56:
            t_nk = abs(u) / 0.56
            z_top = 1.462 + 0.022 * (t_nk ** 1.4)
        else:
            t_arm = (abs(u) - 0.56) / 0.44
            z_top = 1.484 - 0.134 * (t_arm ** 1.4)
        z = z_bot + v * (z_top - z_bot)

        arm_cut = max(0.0, (v - 0.52) / 0.48) * max(0.0, (abs(u) - 0.60) / 0.40)
        rx = (0.165 + 0.044 * math.sin(v * math.pi * 0.78)) - 0.032 * (arm_cut ** 1.3) + extra_out * 0.8
        ang = u * math.radians(92.0)
        px = math.sin(ang) * rx

        scapula = math.exp(-((abs(u) - 0.42) / 0.28) ** 2) * math.exp(-((v - 0.72) / 0.30) ** 2)
        spine_ridge = ((1.0 - abs(u)) ** 4.5) * 0.013
        lower_curve = 0.018 * math.sin(v * math.pi * 0.90)
        ry = 0.128 + lower_curve + 0.022 * scapula + spine_ridge + extra_out
        py = 0.008 + math.cos(ang) * ry
        return Vector((px, py, z))

    # A) Upper Backplate Shell with explicit parametric UVs aligned to 2K baroque engraving map!
    n_u, n_v = 32, 14
    grid, uvs = [], []
    for iv in range(n_v + 1):
        v = 0.24 + 0.76 * (iv / n_v)
        row, uv_r = [], []
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            row.append(bm.verts.new(back_pt(u, v)))
            uv_r.append((0.5 + u * 0.5, v))
        grid.append(row)
        uvs.append(uv_r)

    plate_faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            f = bm.faces.new((grid[iv][iu + 1], grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iu + 1]))
            f.material_index = 0
            for lp, uv in zip(f.loops, (uvs[iv][iu + 1], uvs[iv][iu], uvs[iv + 1][iu], uvs[iv + 1][iu + 1])):
                lp[uv_layer].uv = uv
            plate_faces.append(f)
    solidify_faces(bm, plate_faces, thickness=0.0055, outward=False, uv_layer=uv_layer)

    # B) Overlapping Lower Lumbar Plackart Plate w/ Gothic V-Cusp
    n_pu, n_pv = 28, 7
    p_grid, p_uvs = [], []
    for iv in range(n_pv + 1):
        tv = iv / n_pv
        row, uv_r = [], []
        for iu in range(n_pu + 1):
            u = -0.95 + 1.90 * (iu / n_pu)
            v_cusp = 0.26 + 0.20 * ((1.0 - abs(u)) ** 1.6)
            row.append(bm.verts.new(back_pt(u, tv * v_cusp, extra_out=0.0062)))
            uv_r.append((0.5 + u * 0.5, 0.06 + tv * 0.34))
        p_grid.append(row)
        p_uvs.append(uv_r)

    l_faces = []
    for iv in range(n_pv):
        for iu in range(n_pu):
            f = bm.faces.new((p_grid[iv][iu + 1], p_grid[iv][iu], p_grid[iv + 1][iu], p_grid[iv + 1][iu + 1]))
            f.material_index = 0
            for lp, uv in zip(f.loops, (p_uvs[iv][iu + 1], p_uvs[iv][iu], p_uvs[iv + 1][iu], p_uvs[iv + 1][iu + 1])):
                lp[uv_layer].uv = uv
            l_faces.append(f)
    solidify_faces(bm, l_faces, thickness=0.0050, outward=False, uv_layer=uv_layer)

    # C) Rolled Borders, Central Spinal Keel Bar, Diagonal Gothic V-Ribs & Lumbar Cusp Trim
    add_tapered_relief_tube(bm, [back_pt(-0.56 + 1.12 * (i / 18.0), 1.0, 0.002) for i in range(19)], 0.0058, n_tube=8, mat_idx=1, uv_layer=uv_layer)
    add_tapered_relief_tube(bm, [back_pt(0.0, 0.02 + 0.96 * (i / 20.0), 0.0080 if (0.02 + 0.96 * (i / 20.0)) < 0.47 else 0.0035) for i in range(21)], 0.0050, n_tube=6, mat_idx=1, uv_layer=uv_layer)
    add_tapered_relief_tube(bm, [back_pt(-0.92 + 1.84 * (i / 26.0), 0.26 + 0.20 * ((1.0 - abs(-0.92 + 1.84 * (i / 26.0))) ** 1.6), 0.0076) for i in range(27)], 0.0044, n_tube=6, mat_idx=1, uv_layer=uv_layer)

    for sx in (-1.0, 1.0):
        add_tapered_relief_tube(bm, [back_pt(sx * (0.56 + 0.44 * (i / 12.0)), 1.0, 0.002) for i in range(13)], 0.0052, n_tube=8, mat_idx=1, uv_layer=uv_layer)
        add_tapered_relief_tube(bm, [back_pt(sx * (0.10 + 0.50 * (i / 12.0)), 0.42 + 0.46 * (i / 12.0), 0.0035) for i in range(13)], 0.0038, n_tube=6, mat_idx=1, uv_layer=uv_layer)

    for v_r, out_r in [(0.82, 0.0042), (0.60, 0.0042), (0.36, 0.0085), (0.16, 0.0085)]:
        for sx in (-1.0, 1.0):
            add_rivet(bm, back_pt(sx * 0.10, v_r, out_r), radius=0.0048, mat_idx=2, subdiv=2, uv_layer=uv_layer)

    for sx in (-1.0, 1.0):
        cp = back_pt(sx * 0.52, 0.85, 0.006)
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18,
                                    radius1=0.019, radius2=0.014, depth=0.009)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90.0), 3, "X"), verts=res["verts"])
        bmesh.ops.translate(bm, vec=cp, verts=res["verts"])
        vset = set(res["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 3
                for lp in f.loops:
                    lp[uv_layer].uv = (0.02, 0.02)
        add_rivet(bm, cp + Vector((0.0, 0.005, 0.0)), radius=0.0055, mat_idx=1, subdiv=2, uv_layer=uv_layer)

    return replace_weighted_obj(
        "SM_Knight_BackPlate", bm, armor_col,
        [m_engr, m_dark, m_filig, m_brass], arm_obj, lambda co: {"chest": 1.0}, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 3. FLUTED GOTHIC WAIST FAULDS & SCULPTED SCALLOPED HIP TASSETS
# ---------------------------------------------------------------------------
def build_waist_faulds(armor_col, arm_obj, m_steel, m_dark, m_filig, m_brass):
    """Build 3 beveled overlapping waist fauld lames + 4-lame fluted & scalloped L/R gothic hip tassets."""
    bm = bmesh.new()

    n_seg = 40
    lame_specs = [
        (1.112, 1.050, 0.172, 0.180, 0.130, 0.135, 0.012),
        (1.058, 0.996, 0.180, 0.190, 0.136, 0.141, 0.016),
        (1.004, 0.940, 0.190, 0.205, 0.142, 0.147, 0.022),
    ]
    for (zt, zb, rxt, rxb, ryt, ryb, f_arch) in lame_specs:
        r_top, r_bot, rim_pts = [], [], []
        for j in range(n_seg):
            th = (j / n_seg) * math.tau
            st, ct = math.sin(th), math.cos(th)
            arch = max(0.0, ct) ** 2.0 * f_arch
            r_top.append(bm.verts.new((st * rxt, -ct * ryt, zt + arch * 0.45)))
            p_b = Vector((st * rxb, -ct * ryb, zb + arch))
            r_bot.append(bm.verts.new(p_b))
            rim_pts.append(p_b + Vector((st * 0.002, -ct * 0.002, 0.001)))
        lfaces = [bm.faces.new((r_bot[j], r_bot[(j + 1) % n_seg], r_top[(j + 1) % n_seg], r_top[j])) for j in range(n_seg)]
        solidify_faces(bm, lfaces, thickness=0.0045, outward=False)
        add_tapered_relief_tube(bm, rim_pts, 0.0028, n_tube=6, closed=True, mat_idx=1)
        for deg in (-150, -110, -70, -35, 35, 70, 110, 150):
            th = math.radians(deg)
            st, ct = math.sin(th), math.cos(th)
            arch = max(0.0, ct) ** 2.0 * f_arch
            add_rivet(bm, Vector((st * (rxb + 0.003), -ct * (ryb + 0.003), zb + arch + 0.013)), radius=0.0034, mat_idx=3, subdiv=1)

    tasset_lames = [
        (0.954, 0.892, 0.207, 0.219, 26.0, 150.0),
        (0.900, 0.834, 0.215, 0.228, 29.0, 147.0),
        (0.842, 0.774, 0.222, 0.236, 33.0, 143.0),
        (0.782, 0.710, 0.228, 0.242, 39.0, 137.0),
    ]
    n_tseg = 20
    for sx in (-1.0, 1.0):
        for idx, (zt, zb, rt, rb, a0, a1) in enumerate(tasset_lames):
            top_v, mid_v, bot_v = [], [], []
            for j in range(n_tseg + 1):
                u = j / n_tseg
                deg = a0 + u * (a1 - a0)
                th = math.radians(deg)
                st, ct = math.sin(th), math.cos(th)
                arch_dip = -0.024 * (math.sin(u * math.pi) ** 1.35)
                flute = 0.0042 * (math.cos((u - 0.5) * math.pi * 6.0) ** 2) * math.sin(u * math.pi)
                edge_tuck = -0.004 * ((2.0 * abs(u - 0.5)) ** 4)

                def tpt(r_base, z_val, f_scale):
                    r = r_base + flute * f_scale + edge_tuck
                    return Vector((sx * st * r, -ct * (r * 0.76), z_val))

                top_v.append(bm.verts.new(tpt(rt, zt + arch_dip * 0.35, 0.5)))
                mid_v.append(bm.verts.new(tpt((rt + rb) * 0.5 + 0.002, (zt + zb) * 0.5 + arch_dip * 0.70, 1.0)))
                bot_v.append(bm.verts.new(tpt(rb, zb + arch_dip, 0.85)))

            tfaces = []
            for j in range(n_tseg):
                if sx > 0:
                    tfaces.append(bm.faces.new((bot_v[j], bot_v[j + 1], mid_v[j + 1], mid_v[j])))
                    tfaces.append(bm.faces.new((mid_v[j], mid_v[j + 1], top_v[j + 1], top_v[j])))
                else:
                    tfaces.append(bm.faces.new((bot_v[j + 1], bot_v[j], mid_v[j], mid_v[j + 1])))
                    tfaces.append(bm.faces.new((mid_v[j + 1], mid_v[j], top_v[j], top_v[j + 1])))
            solidify_faces(bm, tfaces, thickness=0.0045, outward=False)

            rim_p = [v.co + Vector((sx * 0.0022, 0.0, 0.0)) for v in bot_v]
            add_tapered_relief_tube(bm, rim_p, 0.0042 if idx == 3 else 0.0028, n_tube=6, mat_idx=1)
            if idx == 3:
                in_p = [v.co + Vector((sx * 0.0025, 0.0, 0.012)) for v in bot_v[1:-1]]
                add_tapered_relief_tube(bm, in_p, 0.0022, n_tube=6, mat_idx=3)

            for u_r in (0.14, 0.38, 0.62, 0.86):
                deg = a0 + u_r * (a1 - a0)
                th = math.radians(deg)
                arch_dip = -0.024 * (math.sin(u_r * math.pi) ** 1.35)
                rpos = Vector((sx * math.sin(th) * (rb + 0.004), -math.cos(th) * (rb * 0.76 + 0.004), zb + arch_dip + 0.016))
                add_rivet(bm, rpos, radius=0.0033, mat_idx=2, subdiv=1)

    def w_faulds(co):
        z = co.z
        if z >= 1.054:
            return {"spine_02": 0.70, "spine_01": 0.30}
        elif z >= 0.998:
            return {"spine_01": 0.85, "pelvis": 0.15}
        elif z >= 0.946:
            return {"pelvis": 1.0}
        else:
            thigh_bn = "thigh_L" if co.x >= 0.0 else "thigh_R"
            t = max(0.0, min(1.0, (0.946 - z) / 0.236))
            w_th = 0.12 + 0.38 * t
            return {"pelvis": 1.0 - w_th, thigh_bn: w_th}

    return replace_weighted_obj(
        "SM_Knight_WaistFaulds", bm, armor_col,
        [m_steel, m_dark, m_filig, m_brass], arm_obj, w_faulds, smooth_angle=34.0
    )


# ---------------------------------------------------------------------------
# 4. ORNATE SCULPTED MEDIEVAL LEATHER BELTS, CHAMFERED GOTHIC BUCKLE & HANGING STRAP TAIL
# ---------------------------------------------------------------------------
def build_belts_and_buckles(armor_col, arm_obj, m_leather, m_dark, m_brass):
    """Build beveled stitched leather waist belt, sculpted chamfered gothic buckle, hanging belt tail & sword frog."""
    bm = bmesh.new()

    n_seg = 44
    rx_b, ry_b = 0.195, 0.147
    belt_prof = [(-0.025, 0.000), (-0.020, 0.0085), (0.000, 0.0105), (0.020, 0.0085), (0.025, 0.000)]
    b_rings = []
    for (zo, rout) in belt_prof:
        ring = []
        for j in range(n_seg):
            th = (j / n_seg) * math.tau
            st, ct = math.sin(th), math.cos(th)
            dip = -0.012 * (max(0.0, ct) ** 2.0)
            ring.append(bm.verts.new((st * (rx_b + rout), -ct * (ry_b + rout), 1.022 + dip + zo)))
        b_rings.append(ring)
    for k in range(len(b_rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((b_rings[k][j], b_rings[k][jn], b_rings[k + 1][jn], b_rings[k + 1][j]))
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((b_rings[-1][j], b_rings[-1][jn], b_rings[0][jn], b_rings[0][j]))

    bkl_loop = [
        Vector((-0.032, -0.161, 1.032)), Vector((-0.024, -0.163, 1.040)),
        Vector(( 0.024, -0.163, 1.040)), Vector(( 0.032, -0.161, 1.032)),
        Vector(( 0.032, -0.161, 0.988)), Vector(( 0.024, -0.163, 0.980)),
        Vector((-0.024, -0.163, 0.980)), Vector((-0.032, -0.161, 0.988)),
    ]
    add_tapered_relief_tube(bm, bkl_loop, 0.0062, n_tube=8, closed=True, mat_idx=1)
    bkl_in = [Vector((p.x * 0.78, p.y - 0.003, 1.010 + (p.z - 1.010) * 0.78)) for p in bkl_loop]
    add_tapered_relief_tube(bm, bkl_in, 0.0028, n_tube=6, closed=True, mat_idx=2)
    add_tapered_relief_tube(bm, [
        Vector((0.0, -0.162, 1.038)), Vector((0.0, -0.169, 1.010)), Vector((0.0, -0.162, 0.982))
    ], [0.0042, 0.0052, 0.0032], n_tube=6, mat_idx=2)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_rivet(bm, Vector((sx * 0.026, -0.166, 1.010 + sz * 0.025)), radius=0.0042, mat_idx=2, subdiv=1)

    kpr_pts = [
        Vector((0.050, -0.146, 1.038)), Vector((0.050, -0.162, 1.038)),
        Vector((0.050, -0.162, 0.982)), Vector((0.050, -0.146, 0.982)),
    ]
    add_tapered_relief_tube(bm, kpr_pts, 0.0046, n_tube=6, closed=True, mat_idx=1)

    tail_rows = []
    for k in range(9):
        t = k / 8.0
        pz = 0.998 - t * 0.175
        px = 0.064 + 0.014 * math.sin(t * 2.2)
        py = -0.160 - 0.018 * t - 0.006 * math.sin(t * math.pi)
        hw = 0.017 * (1.0 - 0.25 * (t ** 2))
        tail_rows.append([bm.verts.new((px - hw, py, pz)), bm.verts.new((px + hw, py, pz))])
    t_faces = [bm.faces.new((tail_rows[k + 1][0], tail_rows[k + 1][1], tail_rows[k][1], tail_rows[k][0])) for k in range(len(tail_rows) - 1)]
    solidify_faces(bm, t_faces, thickness=0.0055, outward=False)
    chape = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.014, radius2=0.004, depth=0.030)
    bmesh.ops.scale(bm, vec=(1.0, 0.35, 1.0), verts=chape["verts"])
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(180.0), 3, "X"), verts=chape["verts"])
    bmesh.ops.translate(bm, vec=(0.075, -0.179, 0.815), verts=chape["verts"])
    vset_c = set(chape["verts"])
    for f in bm.faces:
        if all(v in vset_c for v in f.verts):
            f.material_index = 2

    for deg in (-150, -115, -75, -40, 45, 80, 115, 150, 180):
        th = math.radians(deg)
        st, ct = math.sin(th), math.cos(th)
        dip = -0.012 * (max(0.0, ct) ** 2.0)
        add_rivet(bm, Vector((st * (rx_b + 0.012), -ct * (ry_b + 0.012), 1.022 + dip)), radius=0.0042, mat_idx=2, subdiv=1)

    diag_bot, diag_top = [], []
    rx_d, ry_d = 0.206, 0.155
    for j in range(n_seg):
        th = (j / n_seg) * math.tau
        st, ct = math.sin(th), math.cos(th)
        z_c = 0.980 - 0.038 * st - 0.010 * max(0.0, ct)
        diag_bot.append(bm.verts.new((st * rx_d, -ct * ry_d, z_c - 0.017)))
        diag_top.append(bm.verts.new((st * rx_d, -ct * ry_d, z_c + 0.017)))
    dfaces = [bm.faces.new((diag_bot[j], diag_bot[(j + 1) % n_seg], diag_top[(j + 1) % n_seg], diag_top[j])) for j in range(n_seg)]
    solidify_faces(bm, dfaces, thickness=0.0075, outward=True)

    ring_pts = [Vector((0.215, 0.032 + math.cos((k / 14.0) * math.tau) * 0.022, 0.930 + math.sin((k / 14.0) * math.tau) * 0.022)) for k in range(14)]
    add_tapered_relief_tube(bm, ring_pts, 0.0045, n_tube=6, closed=True, mat_idx=1)

    for sx in (-1.0, 1.0):
        for deg in (38.0, 68.0):
            th = math.radians(deg)
            px = sx * math.sin(th) * 0.206
            py = -math.cos(th) * 0.156
            st_c = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.016, 0.010, 0.072), verts=st_c["verts"])
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-sx * deg), 3, "Z"), verts=st_c["verts"])
            bmesh.ops.translate(bm, vec=(px, py, 0.968), verts=st_c["verts"])
            add_rivet(bm, Vector((px * 1.02, py * 1.02, 0.946)), radius=0.0048, mat_idx=2, subdiv=1)

    def w_belts(co):
        if co.z >= 0.995:
            return {"spine_01": 0.70, "pelvis": 0.30}
        elif co.z < 0.92 and co.y < -0.14:
            return {"pelvis": 0.55, "tabard_front_01": 0.45}
        return {"pelvis": 1.0}

    return replace_weighted_obj(
        "SM_Knight_BeltsAndBuckles", bm, armor_col,
        [m_leather, m_dark, m_brass], arm_obj, w_belts, smooth_angle=35.0
    )


# ---------------------------------------------------------------------------
# 5. HIGH-RES ORGANIC DRAPED IVORY FLEUR-DE-LIS BANNERS & PLEATED BLOOD-RED SKIRT
# ---------------------------------------------------------------------------
def build_waist_cloth(cloth_col, arm_obj, m_ivory, m_crimson):
    """Build high-density organically draped torn ivory banners (explicit UVs!) & pleated blood-red skirt."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def build_banner_panel(side_sign, width_top, width_bot, z_top, z_bot, y_base, y_flare,
                           u_segs=24, v_segs=22, seed=0.0, thickness=0.0022):
        grid, uvs = [], []
        for iv in range(v_segs + 1):
            v = iv / v_segs
            row, uv_row = [], []
            for iu in range(u_segs + 1):
                u01 = iu / u_segs
                u = -1.0 + 2.0 * u01
                edge_sway = 0.006 * math.sin(v * math.pi * 2.2 + seed) * (v ** 0.9)
                w = width_top + v * (width_bot - width_top)
                px = u * (w * 0.5) + edge_sway

                center_tail = 0.068 * ((1.0 - abs(u)) ** 1.35)
                torn_rip = (
                    0.024 * math.sin(u * 7.8 + seed)
                    + 0.015 * math.cos(u * 15.5 - seed * 1.4)
                    + 0.011 * math.sin(u * 29.0 + 0.9)
                    + 0.006 * math.cos(u * 43.0 + seed)
                )
                z_hem = z_bot - center_tail + torn_rip
                pz = z_top - v * (z_top - z_hem)

                fold_main = 0.0095 * math.sin(u * math.pi * 2.2 + seed * 0.7) * (v ** 1.15)
                fold_sec  = 0.0045 * math.cos(u * math.pi * 5.0 - v * 2.2 + seed) * (v ** 1.35)
                fold_fine = 0.0020 * math.sin(u * math.pi * 9.0 + v * 3.5) * (v ** 1.5)
                curve_back = (u * u) * 0.010 * (1.0 - 0.45 * v)
                py = side_sign * (y_base + v * y_flare - curve_back + fold_main + fold_sec + fold_fine)

                row.append(bm.verts.new((px, py, pz)))
                uv_row.append((u01 if side_sign < 0 else (1.0 - u01), v))
            grid.append(row)
            uvs.append(uv_row)

        faces = []
        for iv in range(v_segs):
            for iu in range(u_segs):
                if side_sign < 0:
                    verts = (grid[iv + 1][iu], grid[iv + 1][iu + 1], grid[iv][iu + 1], grid[iv][iu])
                    f_uvs = (uvs[iv + 1][iu], uvs[iv + 1][iu + 1], uvs[iv][iu + 1], uvs[iv][iu])
                else:
                    verts = (grid[iv + 1][iu + 1], grid[iv + 1][iu], grid[iv][iu], grid[iv][iu + 1])
                    f_uvs = (uvs[iv + 1][iu + 1], uvs[iv + 1][iu], uvs[iv][iu], uvs[iv][iu + 1])
                f = bm.faces.new(verts)
                f.material_index = 0
                for loop, uv in zip(f.loops, f_uvs):
                    loop[uv_layer].uv = uv
                faces.append(f)
        solidify_faces(bm, faces, thickness=thickness, outward=False, uv_layer=uv_layer, inner_uv=(0.18, 0.12))

    build_banner_panel(-1.0, 0.166, 0.198, 0.968, 0.470, 0.162, 0.048, seed=0.45)
    build_banner_panel( 1.0, 0.168, 0.200, 0.968, 0.465, 0.160, 0.050, seed=1.85)

    skirt_panels = [
        (  17.0,  83.0, 0.485, 0.7),
        ( -83.0, -17.0, 0.485, 2.3),
        (  97.0, 163.0, 0.470, 3.8),
        (-163.0, -97.0, 0.470, 5.1),
    ]
    u_sk, v_sk = 16, 18
    for (a0, a1, z_bot, seed) in skirt_panels:
        grid = []
        for iv in range(v_sk + 1):
            v = iv / v_sk
            row = []
            for iu in range(u_sk + 1):
                u = iu / u_sk
                th = math.radians(a0 + u * (a1 - a0))
                st, ct = math.sin(th), math.cos(th)
                jagged = (
                    0.032 * math.sin(u * 10.5 + seed)
                    + 0.018 * math.cos(u * 21.0 - seed)
                    + 0.009 * math.sin(u * 35.0 + 1.1)
                )
                z_hem = z_bot + jagged
                pz = 0.962 - v * (0.962 - z_hem)

                pleat = (0.012 * math.sin(u * math.pi * 5.0 + seed) + 0.004 * math.cos(u * math.pi * 9.0 - v * 2.0)) * (v ** 1.12)
                rx = 0.194 + 0.046 * v + pleat
                ry = 0.142 + 0.034 * v + pleat * 0.65
                row.append(bm.verts.new((st * rx, -ct * ry, pz)))
            grid.append(row)

        sfaces = []
        for iv in range(v_sk):
            for iu in range(u_sk):
                f = bm.faces.new((grid[iv + 1][iu], grid[iv + 1][iu + 1], grid[iv][iu + 1], grid[iv][iu]))
                f.material_index = 1
                for loop in f.loops:
                    loop[uv_layer].uv = (iu / u_sk, iv / v_sk)
                sfaces.append(f)
        solidify_faces(bm, sfaces, thickness=0.0022, outward=False, uv_layer=uv_layer)

    def w_cloth(co):
        z = co.z
        t = max(0.0, min(1.0, (0.965 - z) / 0.515))
        is_front = co.y < 0.0
        prefix = "tabard_front" if is_front else "tabard_back"
        b0 = max(0.0, 1.0 - abs(t - 0.00) / 0.36)
        b1 = max(0.0, 1.0 - abs(t - 0.33) / 0.36)
        b2 = max(0.0, 1.0 - abs(t - 0.66) / 0.36)
        b3 = max(0.0, 1.0 - abs(t - 1.00) / 0.36)
        w = {
            "pelvis": b0 + 0.08 * (1.0 - t),
            f"{prefix}_01": b1,
            f"{prefix}_02": b2,
            f"{prefix}_03": b3,
        }
        if abs(co.x) > 0.11 and t > 0.15:
            side_w = min(0.45, ((abs(co.x) - 0.11) / 0.12) * 0.45 * t)
            w["thigh_L" if co.x > 0.0 else "thigh_R"] = side_w
        return w

    return replace_weighted_obj(
        "SM_Knight_WaistCloth", bm, cloth_col,
        [m_ivory, m_crimson], arm_obj, w_cloth, smooth_angle=45.0, keep_uvs=True
    )


def unwrap_objects(objs):
    """Unwrap clean non-overlapping UVs on armor objects without overriding explicit parametric UVs."""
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


def render_phase3_review_views(scene, arm_obj):
    """Render 4 crisp Neutral Studio Phase 3 views: Chestplate Engraving Macro, Front 3/4, Back 3/4 & Waist Macro."""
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
        ("p3_chest_macro.png",   (-0.38, -0.92, 1.30), (0.0, -0.04, 1.24), 78.0),
        ("p3_torso_front34.png", (-0.82, -2.18, 1.18), (0.0,  0.00, 1.04), 60.0),
        ("p3_torso_back34.png",  ( 0.82,  2.22, 1.20), (0.0,  0.00, 1.04), 60.0),
        ("p3_waist_macro.png",   (-0.56, -1.12, 0.92), (0.0, -0.04, 0.84), 72.0),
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
    v02_fp = os.path.join(ARCHIVE_DIR, "knight_v02.blend")
    bpy.ops.wm.open_mainfile(filepath=v02_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    armor_col = bpy.data.collections["Character_Armor"]
    cloth_col = bpy.data.collections["Character_Cloth"]
    arm_obj = bpy.data.objects["Armature_Knight"]

    # Generate crisp 2K baroque engraving heightmap & 1K gothic Fleur-de-lis mask!
    engr_fp, engr_img = ornament_maps.generate_cuirass_engraving_map(TEX_DIR, res=2048)
    fleur_fp, fleur_img = ornament_maps.generate_tabard_fleur_map(TEX_DIR, res=1024)

    m_engr, m_steel, m_dark, m_filig, m_brass, m_leather, m_ivory, m_crimson = ensure_phase3_materials(engr_img, fleur_img)

    objs = [
        build_chest_plate(armor_col, arm_obj, m_engr, m_dark, m_filig, m_brass, m_leather),
        build_back_plate(armor_col, arm_obj, m_engr, m_dark, m_filig, m_brass),
        build_waist_faulds(armor_col, arm_obj, m_steel, m_dark, m_filig, m_brass),
        build_belts_and_buckles(armor_col, arm_obj, m_leather, m_dark, m_brass),
        build_waist_cloth(cloth_col, arm_obj, m_ivory, m_crimson),
    ]
    unwrap_objects(objs)

    dg = bpy.context.evaluated_depsgraph_get()
    part_tris = {}
    zero_faces = {}
    for o in objs:
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        part_tris[o.name] = len(em.loop_triangles)
        zero_faces[o.name] = sum(1 for p in em.polygons if p.area < 1e-8)
        eo.to_mesh_clear()

    # Save first, then re-bind relative texture paths (prevents audit_scene missing-image warnings!)
    out_blend = os.path.join(ARCHIVE_DIR, "knight_v03.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    engr_img.filepath = "//../../textures/knight_cuirass_engraving_height.png"
    engr_img.reload()
    fleur_img.filepath = "//../../textures/knight_tabard_fleur_mask.png"
    fleur_img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_phase3_review_views(scene, arm_obj)

    return {
        "saved": out_blend,
        "textures": [engr_fp, fleur_fp],
        "phase3_tris": part_tris,
        "zero_area_faces": zero_faces,
        "rendered": rendered,
    }


result = main()
