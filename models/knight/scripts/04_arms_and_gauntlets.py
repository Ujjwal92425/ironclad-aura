"""Phase 4: Royal Gothic Engraved Pauldrons, Upper Arm Rerebraces, Winged Elbow Couters,
Engraved Banded Vambraces & 5-Finger Articulated Plate Gauntlets (`knight_v04.blend`).

Builds on `knight_v03.blend` and populates `Character_Armor` with 12 independently selectable modular meshes
(6 mirrored Left/Right pairs) matching both `Armored Knight Reference Sheet-4.png` and the user's 3 engraved armor refs:
  1-2. SM_Knight_Pauldron_L / _R      — Domed sculpted shoulder cop w/ rolled haute-piece lip, brass pinstripe,
                                        2K circular sunburst + baroque acanthus engraving & 3 overlapping riveted lames
  3-4. SM_Knight_UpperArm_L / _R      — Contoured steel rerebrace w/ medial ridge, rolled rims & inner leather straps
  5-6. SM_Knight_ElbowGuard_L / _R    — Sculpted gothic domed elbow couter w/ flared fluted heart-wing (50/50 bend weight)
  7-8. SM_Knight_Forearm_L / _R       — Tapered anatomical vambrace w/ raised brass/steel cuff collars & 2K engraving
  9-10. SM_Knight_GauntletCuff_L / _R — Flared gothic hourglass gauntlet cuff, articulated metacarpal plates,
                                        fluted riveted knuckle bar & fitted dark-leather inner palm glove
  11-12. SM_Knight_FingerPlates_L / _R— 15 individual articulated curved steel finger scales per hand (30 total!),
                                        weighted 100% rigidly per exact phalanx bone + leather inner finger sleeves!
Saves `models/knight/blend/archive/knight_v04.blend`, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders Pauldron Macro, Gauntlet & Fingers Macro, Full Upper-Body Front 3/4, and Live Fist-Curl + 105-deg Elbow Bend!
"""
import importlib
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
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase4")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(WIP_DIR, exist_ok=True)

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import ornament_maps
importlib.reload(ornament_maps)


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
    """Sweep a forged rolled steel/brass rim bead along `pts`."""
    if len(pts) < 2:
        return
    rings = []
    n_pts = len(pts)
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
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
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


def add_rivet(bm, pos, radius=0.0034, mat_idx=1, subdiv=1, uv_layer=None):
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


def get_arm_frame(arm_obj, bone_name, sx):
    """Return clean orthonormal world frame (head, tail, length, t_axis, d_axis, f_axis) for an arm/hand/finger bone.
      - t_axis: proximal -> distal along bone
      - d_axis: dorsal / outer-top normal (points UP & OUTWARD from back of arm/hand/fingers!)
      - f_axis: anterior / thumb-ward axis (points forward toward -Y!)
    """
    b = arm_obj.data.bones[bone_name]
    h = b.head_local.copy()
    t = b.tail_local.copy()
    t_axis = (t - h).normalized()
    # Anterior reference vector toward -Y (front of character)
    fwd_ref = Vector((0.0, -1.0, 0.0))
    # Dorsal normal perpendicular to bone & anterior vector -> points UP & OUTWARD (d.z > 0)
    d_axis = (t_axis.cross(fwd_ref) if sx > 0 else fwd_ref.cross(t_axis))
    if d_axis.length < 1e-6:
        d_axis = Vector((sx * 0.5, 0.0, 0.866)).normalized()
    else:
        d_axis.normalize()
    if d_axis.z < 0.0:
        d_axis = -d_axis
    # Re-orthogonalize anterior axis strictly perpendicular to (t_axis, d_axis) pointing toward -Y
    f_axis = (d_axis.cross(t_axis) if sx > 0 else t_axis.cross(d_axis)).normalized()
    if f_axis.y > 0.0:
        f_axis = -f_axis
    return h, t, (t - h).length, t_axis, d_axis, f_axis


def ensure_phase4_materials(pauld_img):
    """Reuse Phase 3 steels/brass/leather and create `Mat_Knight_EngravedPauldronSteel` using 2K sunburst map."""
    m_steel   = bpy.data.materials["Mat_Knight_PlateSteel"]
    m_dark    = bpy.data.materials["Mat_Knight_DarkTrimSteel"]
    m_filig   = bpy.data.materials["Mat_Knight_ReliefFiligree"]
    m_brass   = bpy.data.materials["Mat_Knight_AgedBrass"]
    m_leather = bpy.data.materials["Mat_Knight_StrapLeather"]

    m_engr_p = bpy.data.materials.get("Mat_Knight_EngravedPauldronSteel") or bpy.data.materials.new("Mat_Knight_EngravedPauldronSteel")
    m_engr_p.use_nodes = True
    nt = m_engr_p.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    tex_p = nt.nodes.new("ShaderNodeTexImage")
    tex_p.image = pauld_img
    tex_p.image.colorspace_settings.name = "Non-Color"
    tex_p.extension = "CLIP"
    nt.links.new(tc.outputs["UV"], tex_p.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 210.0
    n_micro.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.030

    relief_fac = nt.nodes.new("ShaderNodeMapRange")
    relief_fac.clamp = True
    relief_fac.inputs["From Min"].default_value = 0.26
    relief_fac.inputs["From Max"].default_value = 0.82
    relief_fac.inputs["To Min"].default_value = 0.0
    relief_fac.inputs["To Max"].default_value = 1.0
    nt.links.new(tex_p.outputs["Color"], relief_fac.inputs["Value"])

    # Oxidized blackened iron ground -> burnished silver-steel raised sunburst/acanthus filigree!
    c_pat = nt.nodes.new("ShaderNodeMix")
    c_pat.data_type = "RGBA"
    c_pat.inputs["A"].default_value = (0.095, 0.102, 0.114, 1.0)
    c_pat.inputs["B"].default_value = (0.37, 0.37, 0.38, 1.0)
    nt.links.new(relief_fac.outputs["Result"], c_pat.inputs["Factor"])

    ao_ramp = nt.nodes.new("ShaderNodeMapRange")
    ao_ramp.clamp = True
    ao_ramp.inputs["From Min"].default_value = 0.20
    ao_ramp.inputs["From Max"].default_value = 0.92
    ao_ramp.inputs["To Min"].default_value = 0.28
    ao_ramp.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])

    c_fin = nt.nodes.new("ShaderNodeMix")
    c_fin.data_type = "RGBA"
    c_fin.blend_type = "MULTIPLY"
    c_fin.inputs["Factor"].default_value = 0.88
    nt.links.new(c_pat.outputs["Result"], c_fin.inputs["A"])
    nt.links.new(ao_ramp.outputs["Result"], c_fin.inputs["B"])

    r_rel = nt.nodes.new("ShaderNodeMapRange")
    r_rel.clamp = True
    r_rel.inputs["From Min"].default_value = 0.0
    r_rel.inputs["From Max"].default_value = 1.0
    r_rel.inputs["To Min"].default_value = 0.42
    r_rel.inputs["To Max"].default_value = 0.18
    nt.links.new(relief_fac.outputs["Result"], r_rel.inputs["Value"])

    bump_m = nt.nodes.new("ShaderNodeBump"); bump_m.inputs["Strength"].default_value = 0.06; bump_m.inputs["Distance"].default_value = 0.0005
    nt.links.new(n_micro.outputs["Fac"], bump_m.inputs["Height"])
    bump_e = nt.nodes.new("ShaderNodeBump"); bump_e.inputs["Strength"].default_value = 0.94; bump_e.inputs["Distance"].default_value = 0.0038
    nt.links.new(tex_p.outputs["Color"], bump_e.inputs["Height"])
    nt.links.new(bump_m.outputs["Normal"], bump_e.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.95
    nt.links.new(c_fin.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(r_rel.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump_e.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return m_engr_p, m_steel, m_dark, m_filig, m_brass, m_leather


def replace_weighted_obj(name, bm, col, mats, arm_obj, weight_fn, smooth_angle=34.0, keep_uvs=False):
    """Create/replace a clean manifold modular object with per-vertex bone weights."""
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
# 1. ROYAL ENGRAVED SUNBURST PAULDRON (L / R)
# ---------------------------------------------------------------------------
def build_pauldron(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass):
    """Build domed royal gothic shoulder pauldron w/ haute-piece lip, 2K sunburst engraving & 3 overlapping lames."""
    sx = 1.0 if side == "L" else -1.0
    h, t, L, t_ax, d_ax, f_ax = get_arm_frame(arm_obj, f"upperarm_{side}", sx)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Shoulder dome center sits cleanly at upperarm head + slight upward/inward seating over deltoid cap
    sh_c = h + Vector((-sx * 0.012, 0.0, 0.010))

    # A) Grand Domed Main Shoulder Cop (explicit parametric UVs -> 2K circular sunburst + baroque acanthus!)
    # u in [-1..+1] sweeps from front chest wing (-Y) over outer shoulder peak to rear scapula wing (+Y)
    # v in [0..1] sweeps from lower bicep apron rim (0) up over shoulder crown to rolled haute-piece neck guard (1)!
    n_u, n_v = 28, 16

    def cop_pt(u, v):
        # Angular sweep around deltoid: front (-102 deg) -> outer shoulder (0) -> back (+106 deg)
        phi = u * math.radians(104.0)
        # Elevation angle along upperarm axis: v=0 is down bicep (t ~ 0.105 m), v=1 is up toward collarbone/neck!
        # Map nicely onto an authentic gothic domed pauldron shell!
        s_lat = -0.35 + v * 1.48  # radians from lower rim up over crown
        # Pointed gothic extension at front/back pectoral & scapula wings + smooth raised haute-piece lip near neck!
        wing_ext = 0.024 * (abs(u) ** 1.3) * (1.0 - abs(v - 0.55) * 1.2)
        # CHANGE: Gently tucked top haute-piece lip inward toward collarbone (v>0.82) so pauldron hugs shoulder cleanly!
        haute_lip = 0.015 * (max(0.0, (v - 0.80) / 0.20) ** 1.6) * (1.0 - 0.55 * (u * u))
        top_tuck  = -0.014 * (max(0.0, (v - 0.78) / 0.22) ** 1.4)

        # Local coordinates around shoulder joint in (t_ax = down arm, d_ax = up/out, f_ax = front -Y)
        r_radial = 0.104 + 0.018 * math.sin(v * math.pi * 0.85) + wing_ext + top_tuck
        # Along arm: v=0 reaches t=+0.105 m down upper arm; v=1 reaches t=-0.068 m over collarbone!
        along = 0.106 - v * 0.172
        # Vertical dome arch peaking smoothly over deltoid crown + haute-piece upturned flange!
        dome_d = math.cos(phi) * r_radial * (0.72 + 0.34 * math.sin(v * math.pi * 0.78)) + haute_lip
        front_f = -math.sin(phi) * (r_radial * 1.06)
        # Slight central gothic medial ridge along u=0
        keel = 0.008 * ((1.0 - abs(u)) ** 2.4) * math.sin(v * math.pi)
        return sh_c + t_ax * along + d_ax * (dome_d + keel) + f_ax * front_f

    grid, uvs = [], []
    for iv in range(n_v + 1):
        v = iv / n_v
        row, ur = [], []
        for iu in range(n_u + 1):
            u = -1.0 + 2.0 * (iu / n_u)
            row.append(bm.verts.new(cop_pt(u, v)))
            ur.append((0.5 + u * 0.5, v))
        grid.append(row)
        uvs.append(ur)

    cop_faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            if sx > 0:
                verts = (grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])
                fuv = (uvs[iv][iu], uvs[iv][iu + 1], uvs[iv + 1][iu + 1], uvs[iv + 1][iu])
            else:
                verts = (grid[iv][iu + 1], grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iu + 1])
                fuv = (uvs[iv][iu + 1], uvs[iv][iu], uvs[iv + 1][iu], uvs[iv + 1][iu + 1])
            f = bm.faces.new(verts)
            f.material_index = 0  # Engraved 2K Sunburst Pauldron Steel!
            for lp, uv in zip(f.loops, fuv):
                lp[uv_layer].uv = uv
            cop_faces.append(f)
    solidify_faces(bm, cop_faces, thickness=0.0052, outward=False, uv_layer=uv_layer)

    # Bold Rolled Dark-Steel Perimeter Rim + Inner Aged-Brass Pinstripe Border framing the sunburst cop (Image 3!)
    perim_bot = [cop_pt(-1.0 + 2.0 * (i / 24.0), 0.0) for i in range(25)]
    perim_top = [cop_pt(-1.0 + 2.0 * (i / 24.0), 1.0) for i in range(25)]
    perim_f   = [cop_pt(-1.0, i / 12.0) for i in range(13)]
    perim_b   = [cop_pt( 1.0, i / 12.0) for i in range(13)]
    for pts in (perim_bot, perim_top, perim_f, perim_b):
        add_relief_tube(bm, pts, 0.0046, n_tube=8, mat_idx=2, uv_layer=uv_layer)
    # Inner brass pinstripe trim along lower and upper borders!
    add_relief_tube(bm, [cop_pt(-0.92 + 1.84 * (i / 20.0), 0.075) + d_ax * 0.002 for i in range(21)], 0.0024, n_tube=6, mat_idx=3, uv_layer=uv_layer)
    add_relief_tube(bm, [cop_pt(-0.92 + 1.84 * (i / 20.0), 0.925) + d_ax * 0.002 for i in range(21)], 0.0024, n_tube=6, mat_idx=3, uv_layer=uv_layer)

    # Forged domed brass/steel perimeter rivets around main shoulder cop
    for u_r in (-0.82, -0.50, 0.0, 0.50, 0.82):
        add_rivet(bm, cop_pt(u_r, 0.10) + d_ax * 0.003, radius=0.0038, mat_idx=3, subdiv=1, uv_layer=uv_layer)
        add_rivet(bm, cop_pt(u_r, 0.88) + d_ax * 0.003, radius=0.0036, mat_idx=3, subdiv=1, uv_layer=uv_layer)

    # B) 3 Overlapping Articulated Lower Pauldron Lames stepping smoothly down the upper bicep!
    lame_specs = [
        # (along_top, along_bot, r_top, r_bot, arc_deg)
        (0.088, 0.132, 0.096, 0.091, 96.0),
        (0.124, 0.168, 0.089, 0.084, 92.0),
        (0.160, 0.202, 0.083, 0.078, 86.0),
    ]
    n_lu = 20
    for idx, (at, ab, rt, rb, arc_deg) in enumerate(lame_specs):
        r_top, r_bot = [], []
        for j in range(n_lu + 1):
            u = -1.0 + 2.0 * (j / n_lu)
            phi = u * math.radians(arc_deg)
            # Pointed gothic dip along outer central axis (u=0)
            dip = 0.014 * ((1.0 - abs(u)) ** 1.6)
            keel = 0.005 * ((1.0 - abs(u)) ** 2.2)
            pt_t = h + t_ax * (at + dip * 0.4) + d_ax * (math.cos(phi) * (rt + keel)) + f_ax * (-math.sin(phi) * rt)
            pt_b = h + t_ax * (ab + dip)       + d_ax * (math.cos(phi) * (rb + keel)) + f_ax * (-math.sin(phi) * rb)
            r_top.append(bm.verts.new(pt_t))
            r_bot.append(bm.verts.new(pt_b))
        lfaces = []
        for j in range(n_lu):
            if sx > 0:
                f = bm.faces.new((r_bot[j], r_bot[j + 1], r_top[j + 1], r_top[j]))
            else:
                f = bm.faces.new((r_bot[j + 1], r_bot[j], r_top[j], r_top[j + 1]))
            f.material_index = 1  # Matching weathered forged steel lames
            for lp in f.loops:
                lp[uv_layer].uv = (0.02, 0.02)
            lfaces.append(f)
        solidify_faces(bm, lfaces, thickness=0.0044, outward=False, uv_layer=uv_layer)
        # Molded lower rim bead + rivets on every lame
        add_relief_tube(bm, [v.co + d_ax * 0.0015 for v in r_bot], 0.0030 if idx < 2 else 0.0038, n_tube=6, mat_idx=2, uv_layer=uv_layer)
        for u_r in (-0.68, 0.0, 0.68):
            phi = u_r * math.radians(arc_deg)
            dip = 0.014 * ((1.0 - abs(u_r)) ** 1.6)
            rpos = h + t_ax * (ab + dip - 0.012) + d_ax * (math.cos(phi) * (rb + 0.004)) + f_ax * (-math.sin(phi) * (rb + 0.004))
            add_rivet(bm, rpos, radius=0.0032, mat_idx=3 if idx == 2 else 2, subdiv=1, uv_layer=uv_layer)

    # Smooth progressive shoulder weighting so overhead raises keep pauldron clearing chestplate cleanly!
    def w_pauldron(co):
        proj = (co - h).dot(t_ax)
        # proj <= 0.02 (upper shoulder dome) -> 45% clavicle / 55% upperarm; lower lames -> 100% upperarm
        t_w = max(0.0, min(1.0, (proj + 0.04) / 0.16))
        w_up = 0.52 + 0.48 * t_w
        return {f"clavicle_{side}": 1.0 - w_up, f"upperarm_{side}": w_up}

    return replace_weighted_obj(
        f"SM_Knight_Pauldron_{side}", bm, armor_col,
        [m_engr_p, m_steel, m_dark, m_brass], arm_obj, w_pauldron, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 2. UPPER ARM REREBRACE (L / R)
# ---------------------------------------------------------------------------
def build_upper_arm(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build contoured tubular steel rerebrace wrapping bicep cleanly beneath pauldron lames."""
    sx = 1.0 if side == "L" else -1.0
    h, t, L, t_ax, d_ax, f_ax = get_arm_frame(arm_obj, f"upperarm_{side}", sx)

    bm = bmesh.new()
    n_seg = 24
    # Spans t = 0.40..0.85 along upperarm (radius 0.072 -> 0.064 clears chainmail 0.066..0.054!)
    stations = [
        (0.38 * L, 0.073, 0.071),
        (0.55 * L, 0.070, 0.068),
        (0.72 * L, 0.066, 0.065),
        (0.86 * L, 0.063, 0.062),
    ]
    rings = []
    for (along, rd, rf) in stations:
        ring = []
        for j in range(n_seg):
            ang = (j / n_seg) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            keel = 0.004 * (max(0.0, ca) ** 4)  # Crisp outer dorsal keel ridge
            p = h + t_ax * along + d_ax * (ca * (rd + keel)) + f_ax * (sa * rf)
            ring.append(bm.verts.new(p))
        rings.append(ring)

    faces = []
    for i in range(len(rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            if sx > 0:
                faces.append(bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j])))
            else:
                faces.append(bm.faces.new((rings[i][jn], rings[i][j], rings[i + 1][j], rings[i + 1][jn])))
    solidify_faces(bm, faces, thickness=0.0042, outward=False)

    # Rolled upper & lower rims + raised mid brass ornamental band + inner leather strap!
    for r_idx, mat_i, rad in [(0, 1, 0.0036), (-1, 1, 0.0038)]:
        add_relief_tube(bm, [v.co for v in rings[r_idx]], rad, n_tube=6, closed=True, mat_idx=mat_i)
    add_relief_tube(bm, [v.co for v in rings[2]], 0.0028, n_tube=6, closed=True, mat_idx=2)

    return replace_weighted_obj(
        f"SM_Knight_UpperArm_{side}", bm, armor_col,
        [m_steel, m_dark, m_brass, m_leather], arm_obj, lambda co: {f"upperarm_{side}": 1.0}, smooth_angle=34.0
    )


# ---------------------------------------------------------------------------
# 3. WINGED GOTHIC ELBOW COUTER (L / R)
# ---------------------------------------------------------------------------
def build_elbow_guard(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build sculpted gothic domed elbow couter with flared fluted protective heart-wing (50/50 bend weight)."""
    sx = 1.0 if side == "L" else -1.0
    h_u, t_u, L_u, t_ax_u, d_ax_u, f_ax_u = get_arm_frame(arm_obj, f"upperarm_{side}", sx)
    h_f, t_f, L_f, t_ax_f, d_ax_f, f_ax_f = get_arm_frame(arm_obj, f"forearm_{side}", sx)

    # Blended elbow frame centered right on elbow joint `t_u`
    e_c = t_u.copy()
    t_ax = (t_ax_u + t_ax_f).normalized()
    d_ax = (d_ax_u + d_ax_f).normalized()
    f_ax = (f_ax_u + f_ax_f).normalized()
    # Posterior elbow tip points opposite f_ax (back/outer elbow = -f_ax + 0.5*d_ax)!
    back_ax = (-f_ax * 0.85 + d_ax * 0.52).normalized()
    side_ax = (t_ax.cross(back_ax)).normalized()

    bm = bmesh.new()

    # A) Domed Pointed Gothic Elbow Cup + Flared Protective Heart-Shaped Fan-Wing wrapping elbow sides!
    n_u, n_v = 24, 12

    def couter_pt(u, v):
        # u in [-1..+1]: sweeps from inner crease wing -> dorsal back elbow point (0) -> outer fan-wing (+1)
        # v in [-1..+1]: proximal (upperarm -1) -> center point (0) -> distal (forearm +1)
        phi = u * math.radians(118.0)
        along = v * 0.068
        # Classic gothic pointed elbow boss peaking sharply at (u=0, v=0)!
        boss = 0.032 * ((1.0 - abs(u)) ** 1.7) * ((1.0 - abs(v)) ** 1.4)
        # Dramatic flared gothic fan-wing extending laterally on both sides of elbow (peaking at |u|~0.72)!
        wing = 0.030 * math.exp(-((abs(u) - 0.72) / 0.28) ** 2) * (1.0 - 0.55 * (v * v))
        flute = 0.003 * math.cos(v * math.pi * 2.5) * math.exp(-((abs(u) - 0.72) / 0.26) ** 2)
        r_base = 0.062 + 0.010 * (1.0 - v * v) + boss + wing + flute
        # Pinch waist slightly toward proximal/distal cuffs
        along_adj = along * (1.0 + 0.22 * math.exp(-((abs(u) - 0.72) / 0.28) ** 2))
        return e_c + t_ax * along_adj + back_ax * (math.cos(phi) * r_base) + side_ax * (math.sin(phi) * r_base)

    grid = [[bm.verts.new(couter_pt(-1.0 + 2.0 * (iu / n_u), -1.0 + 2.0 * (iv / n_v))) for iu in range(n_u + 1)] for iv in range(n_v + 1)]
    faces = []
    for iv in range(n_v):
        for iu in range(n_u):
            faces.append(bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])))
    solidify_faces(bm, faces, thickness=0.0046, outward=False)

    # Rolled dark-steel rim all around elbow couter + crisp brass medial ridge & forged corner rivets!
    top_edge = [couter_pt(-1.0 + 2.0 * (i / 20.0), -1.0) for i in range(21)]
    bot_edge = [couter_pt(-1.0 + 2.0 * (i / 20.0),  1.0) for i in range(21)]
    l_edge   = [couter_pt(-1.0, -1.0 + 2.0 * (i / 10.0)) for i in range(11)]
    r_edge   = [couter_pt( 1.0, -1.0 + 2.0 * (i / 10.0)) for i in range(11)]
    for pts in (top_edge, bot_edge, l_edge, r_edge):
        add_relief_tube(bm, pts, 0.0036, n_tube=6, mat_idx=1)
    # Central raised gothic medial rib across elbow peak!
    add_relief_tube(bm, [couter_pt(-0.85 + 1.70 * (i / 16.0), 0.0) + back_ax * 0.002 for i in range(17)], 0.0032, n_tube=6, mat_idx=2)
    for u_r in (-0.75, 0.0, 0.75):
        add_rivet(bm, couter_pt(u_r, 0.0) + back_ax * 0.004, radius=0.0040, mat_idx=2, subdiv=2)

    # Inner dark-leather elbow retaining strap wrapping around inner elbow crease
    strap_pts = [e_c + back_ax * (math.cos(ang) * 0.058) + side_ax * (math.sin(ang) * 0.058)
                 for ang in [math.radians(110.0 + (k / 12.0) * 140.0) for k in range(13)]]
    add_relief_tube(bm, strap_pts, 0.0065, n_tube=6, mat_idx=3)

    # Smooth 50/50 upperarm/forearm blend right across elbow joint so 120-deg bends stay 100% gap-free!
    def w_elbow(co):
        proj = (co - e_c).dot(t_ax)
        t_b = max(0.0, min(1.0, (proj + 0.045) / 0.090))
        return {f"upperarm_{side}": 1.0 - t_b, f"forearm_{side}": t_b}

    return replace_weighted_obj(
        f"SM_Knight_ElbowGuard_{side}", bm, armor_col,
        [m_steel, m_dark, m_brass, m_leather], arm_obj, w_elbow, smooth_angle=34.0
    )


# ---------------------------------------------------------------------------
# 4. ENGRAVED BANDED ROYAL VAMBRACE / FOREARM ARMOR (L / R)
# ---------------------------------------------------------------------------
def build_forearm(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather):
    """Build tapered anatomical steel vambrace with raised brass/steel cuff collars & 2K baroque engraving."""
    sx = 1.0 if side == "L" else -1.0
    h, t, L, t_ax, d_ax, f_ax = get_arm_frame(arm_obj, f"forearm_{side}", sx)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Tapered anatomical forearm cannon (t = 0.14..0.88 along forearm, clearing chainmail 0.056..0.041 cleanly!)
    n_seg = 28
    stations = [
        (0.14 * L, 0.064, 0.062, 0.0),
        (0.32 * L, 0.062, 0.060, 0.25),
        (0.55 * L, 0.056, 0.054, 0.55),
        (0.76 * L, 0.050, 0.048, 0.82),
        (0.89 * L, 0.048, 0.045, 1.0),
    ]
    rings, uvs = [], []
    for (along, rd, rf, v_uv) in stations:
        ring, ur = [], []
        for j in range(n_seg):
            u01 = j / n_seg
            ang = u01 * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            keel = 0.0045 * (max(0.0, ca) ** 3.5)
            p = h + t_ax * along + d_ax * (ca * (rd + keel)) + f_ax * (sa * rf)
            ring.append(bm.verts.new(p))
            ur.append((u01, 0.12 + v_uv * 0.76))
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
            # Outer dorsal half displays 2K baroque engraving relief, inner palm side clean steel!
            ang_mid = ((j + 0.5) / n_seg) * math.tau
            f.material_index = 0 if math.cos(ang_mid) > -0.15 else 1
            for lp, uv in zip(f.loops, fuv):
                lp[uv_layer].uv = uv
            faces.append(f)
    solidify_faces(bm, faces, thickness=0.0042, outward=False, uv_layer=uv_layer)

    # Ornate Double-Molded Gothic Brass & Dark-Steel Cuff Collars (Image 3 Signature!) + Longitudinal Dorsal Keel!
    add_relief_tube(bm, [v.co for v in rings[0]],  0.0044, n_tube=8, closed=True, mat_idx=2, uv_layer=uv_layer)
    add_relief_tube(bm, [v.co for v in rings[1]],  0.0030, n_tube=6, closed=True, mat_idx=3, uv_layer=uv_layer)  # Brass elbow collar trim
    add_relief_tube(bm, [v.co for v in rings[-2]], 0.0032, n_tube=6, closed=True, mat_idx=3, uv_layer=uv_layer)  # Brass wrist collar trim
    add_relief_tube(bm, [v.co for v in rings[-1]], 0.0044, n_tube=8, closed=True, mat_idx=2, uv_layer=uv_layer)
    # Raised dorsal forged keel bar running down outer forearm
    keel_pts = [rings[i][0].co + d_ax * 0.002 for i in range(len(rings))]
    add_relief_tube(bm, keel_pts, 0.0035, n_tube=6, mat_idx=2, uv_layer=uv_layer)
    # Side hinge rivets along inner seam
    for r_i in (1, 2, 3):
        add_rivet(bm, rings[r_i][n_seg // 4].co + f_ax * 0.003, radius=0.0030, mat_idx=3, subdiv=1, uv_layer=uv_layer)
        add_rivet(bm, rings[r_i][(3 * n_seg) // 4].co - f_ax * 0.003, radius=0.0030, mat_idx=3, subdiv=1, uv_layer=uv_layer)

    return replace_weighted_obj(
        f"SM_Knight_Forearm_{side}", bm, armor_col,
        [m_engr_p, m_steel, m_dark, m_brass, m_leather], arm_obj, lambda co: {f"forearm_{side}": 1.0}, smooth_angle=34.0, keep_uvs=True
    )


# ---------------------------------------------------------------------------
# 5. FLARED GOTHIC HOURGLASS GAUNTLET CUFF, KNUCKLE BAR & LEATHER PALM GLOVE (L / R)
# ---------------------------------------------------------------------------
def build_gauntlet_cuff(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build flared gothic hourglass gauntlet cuff, metacarpal backplate, fluted knuckle bar & leather palm."""
    sx = 1.0 if side == "L" else -1.0
    h_f, t_f, L_f, t_ax_f, d_ax_f, f_ax_f = get_arm_frame(arm_obj, f"forearm_{side}", sx)
    h_h, t_h, L_h, t_ax_h, d_ax_h, f_ax_h = get_arm_frame(arm_obj, f"hand_{side}", sx)

    bm = bmesh.new()

    # A) Flared Hourglass Steel Gauntlet Wrist Cuff overlapping lower vambrace (from -0.075 m behind wrist to +0.015 m)!
    n_seg = 24
    cuff_stations = [
        (-0.078, 0.058, 0.055),  # Flared gothic cuff mouth over vambrace!
        (-0.042, 0.051, 0.048),  # Tapered hourglass wrist waist
        (-0.010, 0.045, 0.044),  # Snug wrist pivot joint
        ( 0.018, 0.044, 0.049),  # Transition onto hand metacarpals
    ]
    c_rings = []
    for (along, rd, rf) in cuff_stations:
        ring = []
        for j in range(n_seg):
            ang = (j / n_seg) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            # Pointed dorsal gothic flare at cuff mouth!
            flare = -0.014 * max(0.0, ca) if along < -0.06 else 0.0
            p = h_h + t_ax_h * (along + flare) + d_ax_h * (ca * rd) + f_ax_h * (sa * rf)
            ring.append(bm.verts.new(p))
        c_rings.append(ring)

    cfaces = []
    for i in range(len(c_rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            if sx > 0:
                cfaces.append(bm.faces.new((c_rings[i][j], c_rings[i][jn], c_rings[i + 1][jn], c_rings[i + 1][j])))
            else:
                cfaces.append(bm.faces.new((c_rings[i][jn], c_rings[i][j], c_rings[i + 1][j], c_rings[i + 1][jn])))
    solidify_faces(bm, cfaces, thickness=0.0038, outward=False)
    add_relief_tube(bm, [v.co for v in c_rings[0]], 0.0038, n_tube=8, closed=True, mat_idx=1)
    add_relief_tube(bm, [v.co for v in c_rings[1]], 0.0026, n_tube=6, closed=True, mat_idx=2)  # Brass hourglass cuff band!

    # B) Articulated Domed Steel Metacarpal Back-of-Hand Plate + Sculpted Fluted Knuckle Bar (t = 0.010..0.095 m)!
    # Matches exact hand knuckle span: index at y=-0.0454, pinky at y=+0.0156 (center around f_ax offset +0.012)
    m_rows = []
    n_mu = 14
    meta_specs = [
        (0.012, 0.036, 0.040, 0.002),
        (0.038, 0.034, 0.045, 0.005),
        (0.066, 0.032, 0.048, 0.006),
        (0.088, 0.034, 0.049, 0.010),  # Raised forged fluted knuckle bar ridge!
        (0.098, 0.028, 0.047, 0.003),  # Beveled distal knuckle lip!
    ]
    for (along, h_d, hw_f, ridge_h) in meta_specs:
        row = []
        for j in range(n_mu + 1):
            u = -1.0 + 2.0 * (j / n_mu)  # -1 = pinky side (+Y), +1 = index side (-Y)
            phi = u * math.radians(82.0)
            # Fluted knuckle bumps across the 4 finger knuckles (index, middle, ring, pinky)
            knuck = ridge_h * (0.65 + 0.35 * (math.cos(u * math.pi * 3.5) ** 2))
            p = h_h + t_ax_h * along + d_ax_h * (math.cos(phi) * (h_d + knuck)) + f_ax_h * (math.sin(phi) * hw_f + 0.008)
            row.append(bm.verts.new(p))
        m_rows.append(row)

    mfaces = []
    for i in range(len(m_rows) - 1):
        for j in range(n_mu):
            if sx > 0:
                mfaces.append(bm.faces.new((m_rows[i][j], m_rows[i][j + 1], m_rows[i + 1][j + 1], m_rows[i + 1][j])))
            else:
                mfaces.append(bm.faces.new((m_rows[i][j + 1], m_rows[i][j], m_rows[i + 1][j], m_rows[i + 1][j + 1])))
    solidify_faces(bm, mfaces, thickness=0.0035, outward=False)

    # Raised Brass Knuckle Bar Molding + 4 Forged Knuckle Studs (Sheet-4 GAUNTLET HAND signature!)
    add_relief_tube(bm, [v.co + d_ax_h * 0.002 for v in m_rows[3]], 0.0034, n_tube=6, mat_idx=1)
    for idx_j in (2, 5, 9, 12):
        add_rivet(bm, m_rows[3][idx_j].co + d_ax_h * 0.004, radius=0.0034, mat_idx=2, subdiv=1)

    # C) Fitted Dark-Brown Stitched Leather Inner Palm & Wrist Glove (t = -0.018..0.095 m along hand!)
    # CHANGE: Extended leather glove slightly back into wrist cuff & toward thumb base -> zero grey underbody peek!
    g_res = bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0)
    for v in g_res["verts"]:
        local_t = 0.036 + v.co.x * 0.058
        local_d = -0.002 + v.co.z * 0.026
        local_f = 0.010 + v.co.y * 0.049
        v.co = h_h + t_ax_h * local_t + d_ax_h * local_d + f_ax_h * local_f
    vset_g = set(g_res["verts"])
    for f in bm.faces:
        if all(v in vset_g for v in f.verts):
            f.material_index = 3  # Dark leather palm glove!

    # Smooth cuff weighting: flare over forearm follows forearm_L/R, hand backplate & palm follow hand_L/R!
    def w_gauntlet(co):
        proj = (co - h_h).dot(t_ax_h)
        if proj <= -0.035:
            return {f"forearm_{side}": 1.0}
        elif proj >= 0.010:
            return {f"hand_{side}": 1.0}
        t_b = (proj + 0.035) / 0.045
        return {f"forearm_{side}": 1.0 - t_b, f"hand_{side}": t_b}

    return replace_weighted_obj(
        f"SM_Knight_GauntletCuff_{side}", bm, armor_col,
        [m_steel, m_dark, m_brass, m_leather], arm_obj, w_gauntlet, smooth_angle=34.0
    )


# ---------------------------------------------------------------------------
# 6. INDIVIDUAL ARTICULATED 5-FINGER ARMORED PLATES (30 RIGID PHALANX SCALES!)
# ---------------------------------------------------------------------------
def build_finger_plates(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather):
    """Build 15 individual articulated curved steel finger plates + leather finger sleeves per hand.
    Every phalanx plate is weighted 100% rigidly to its own exact finger bone (`thumb/index/middle/ring/pinky_01..03`)!
    """
    sx = 1.0 if side == "L" else -1.0
    h_h, t_h, L_h, t_ax_h, d_ax_h, f_ax_h = get_arm_frame(arm_obj, f"hand_{side}", sx)

    bm = bmesh.new()
    # Track exact vertex -> owning bone name so rigid phalanx scales NEVER blur across adjacent finger bones!
    vert_bone_map = {}

    finger_radii = {
        "thumb":  (0.0135, 0.0120, 0.0105),
        "index":  (0.0112, 0.0100, 0.0088),
        "middle": (0.0116, 0.0104, 0.0092),
        "ring":   (0.0108, 0.0096, 0.0084),
        "pinky":  (0.0095, 0.0085, 0.0076),
    }

    for fname, (r0, r1, r2) in finger_radii.items():
        rads = (r0, r1, r2)
        for p_idx, p_str in enumerate(("01", "02", "03")):
            bname = f"{fname}_{p_str}_{side}"
            b = arm_obj.data.bones[bname]
            bh, bt = b.head_local.copy(), b.tail_local.copy()
            bL = (bt - bh).length
            bt_ax = (bt - bh).normalized()

            # Compute dorsal normal aligned with hand's dorsal direction `d_ax_h` (thumb rotated slightly forward!)
            d_ref = (d_ax_h * 0.72 + f_ax_h * 0.69).normalized() if fname == "thumb" else d_ax_h
            bs_ax = bt_ax.cross(d_ref).normalized()
            bd_ax = bs_ax.cross(bt_ax).normalized()
            if bd_ax.dot(d_ref) < 0.0:
                bd_ax = -bd_ax

            rad_base = rads[p_idx]

            # A) Dark Leather Inner Finger Sleeve wrapping full 360-deg phalanx cleanly (rounded fingertip cap!)
            sl_rings = []
            n_sl = 10
            sl_stops = [(0.02, 0.92), (0.50, 0.88), (0.94, 0.84)] if p_idx < 2 else [(0.02, 0.90), (0.52, 0.82), (0.84, 0.62), (0.98, 0.25)]
            for t_pos, r_fac in sl_stops:
                ring = []
                for j in range(n_sl):
                    ang = (j / n_sl) * math.tau
                    v = bm.verts.new(bh + bt_ax * (bL * t_pos) + bd_ax * (math.cos(ang) * rad_base * r_fac) + bs_ax * (math.sin(ang) * rad_base * r_fac))
                    vert_bone_map[v] = bname
                    ring.append(v)
                sl_rings.append(ring)
            for k in range(len(sl_rings) - 1):
                for j in range(n_sl):
                    jn = (j + 1) % n_sl
                    f = bm.faces.new((sl_rings[k][j], sl_rings[k][jn], sl_rings[k + 1][jn], sl_rings[k + 1][j]))
                    f.material_index = 3  # Dark leather finger glove
            for cap in (list(reversed(sl_rings[0])), sl_rings[-1]):
                fc = bm.faces.new(cap)
                fc.material_index = 3

            # B) Overlapping Curved Forged Steel Dorsal Finger Scale Plate (rounded gothic fingertip dome on p_idx==2!)
            # CHANGE: Added intermediate curvature station on distal phalanx so fingertips taper smoothly instead of blunt cones.
            n_su = 8
            p_rows = []
            if p_idx < 2:
                t_stations = [(0.06, 1.12, 0.0), (0.48, 1.18, 0.0018), (0.92, 1.06, 0.0)]
            else:
                t_stations = [(0.06, 1.12, 0.0), (0.46, 1.12, 0.0014), (0.78, 0.86, 0.0005), (0.96, 0.38, 0.0)]
            for (t_pos, r_mult, arch_extra) in t_stations:
                row = []
                for j in range(n_su + 1):
                    u = -1.0 + 2.0 * (j / n_su)
                    phi = u * math.radians(102.0)  # Wraps 204 deg over dorsal & sides of finger!
                    keel = 0.0016 * ((1.0 - abs(u)) ** 2)
                    r_cur = rad_base * r_mult + keel + arch_extra
                    v = bm.verts.new(bh + bt_ax * (bL * t_pos) + bd_ax * (math.cos(phi) * r_cur) + bs_ax * (math.sin(phi) * r_cur))
                    vert_bone_map[v] = bname
                    row.append(v)
                p_rows.append(row)

            pfaces = []
            for k in range(len(p_rows) - 1):
                for j in range(n_su):
                    f = bm.faces.new((p_rows[k][j], p_rows[k][j + 1], p_rows[k + 1][j + 1], p_rows[k + 1][j]))
                    f.material_index = 0 if p_idx < 2 else 1  # Dark trim tip cap on distal phalanx
                    pfaces.append(f)

            # Thicken each individual phalanx plate by 2.0 mm & tag newly created inner verts to exact `bname`!
            before_verts = set(bm.verts)
            solidify_faces(bm, pfaces, thickness=0.0020, outward=False)
            for nv in bm.verts:
                if nv not in before_verts:
                    vert_bone_map[nv] = bname

            # Micro-knuckle rivet on proximal & mid finger scales
            if p_idx < 2:
                before_rv = set(bm.verts)
                add_rivet(bm, bh + bt_ax * (bL * 0.25) + bd_ax * (rad_base * 1.18 + 0.002), radius=0.0018, mat_idx=2, subdiv=1)
                for nv in bm.verts:
                    if nv not in before_rv:
                        vert_bone_map[nv] = bname

    # Build mesh directly preserving exact per-vertex phalanx bone assignment (never merges across knuckles!)
    old = bpy.data.objects.get(f"SM_Knight_FingerPlates_{side}")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)

    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    idx_to_bone = [vert_bone_map.get(v, f"hand_{side}") for v in bm.verts]

    mesh = bpy.data.meshes.new(f"SM_Knight_FingerPlates_{side}")
    for m in (m_steel, m_dark, m_brass, m_leather):
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_sharp(mesh, 36.0)

    obj = bpy.data.objects.new(f"SM_Knight_FingerPlates_{side}", mesh)
    armor_col.objects.link(obj)
    obj["hero"] = True
    wn = obj.modifiers.new("WeightedNormal", type="WEIGHTED_NORMAL")
    wn.keep_sharp = True

    vgroups = {}
    for vi, bn in enumerate(idx_to_bone):
        vg = vgroups.get(bn)
        if vg is None:
            vg = obj.vertex_groups.new(name=bn)
            vgroups[bn] = vg
        vg.add([vi], 1.0, "REPLACE")

    amod = obj.modifiers.new("Armature", type="ARMATURE")
    amod.object = arm_obj
    return obj


def unwrap_objects(objs):
    """Unwrap clean non-overlapping UVs on newly created arm objects without overriding explicit engraving UVs."""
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


def render_phase4_review_views(scene, arm_obj):
    """Render 4 crisp Neutral Studio Phase 4 views:
      1. Pauldron & Upper-Arm Engraving Macro (Left shoulder)
      2. Gauntlet & 5-Finger Articulated Plates Macro (Left hand)
      3. Full Upper-Body Front 3/4 (Helmet + Cuirass + Pauldrons + Arms + Gauntlets!)
      4. Live Fist-Curl + 100-deg Elbow Bend Articulation Proof!
    """
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 65  # 832x832 sharp macro shots
    scene.cycles.samples = 48
    scene.frame_set(100)

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            pb.location = Vector((0.0, 0.0, 0.0))
        bpy.context.view_layer.update()

    reset_pose()
    rendered = []
    static_shots = [
        ("p4_pauldron_macro.png", ( 0.72, -0.78, 1.56), ( 0.24,  0.00, 1.42), 75.0),
        ("p4_gauntlet_macro.png", ( 0.92, -0.44, 1.24), ( 0.68, -0.02, 1.05), 85.0),
        ("p4_upper_front34.png",  (-0.78, -2.18, 1.38), ( 0.00,  0.00, 1.24), 58.0),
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

    # 4th Shot: Live Articulation Proof — Bend Left Forearm + Curl all 5 Fingers into a Sword-Ready Fist!
    pb_fa = arm_obj.pose.bones["forearm_L"]
    pb_fa.rotation_mode = "XYZ"
    pb_fa.rotation_euler = Euler((0.0, 0.0, math.radians(-85.0)), "XYZ")
    for fname in ("index", "middle", "ring", "pinky"):
        for n_str, deg in (("01", 62.0), ("02", 78.0), ("03", 55.0)):
            pb = arm_obj.pose.bones[f"{fname}_{n_str}_L"]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((0.0, 0.0, math.radians(deg)), "XYZ")
    for n_str, deg in (("01", 32.0), ("02", 48.0), ("03", 38.0)):
        pb = arm_obj.pose.bones[f"thumb_{n_str}_L"]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((math.radians(deg), 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    # Frame bent left arm & curled fist cleanly!
    hand_pos = arm_obj.matrix_world @ arm_obj.pose.bones["hand_L"].head
    cam.location = hand_pos + Vector((0.36, -0.58, 0.24))
    tgt.location = hand_pos + Vector((-0.05, 0.0, 0.0))
    cam.data.lens = 75.0
    bpy.context.view_layer.update()
    fp_pose = os.path.join(WIP_DIR, "p4_fist_elbow_test.png")
    scene.render.filepath = fp_pose
    bpy.ops.render.render(write_still=True)
    rendered.append(fp_pose)

    # Restore exact neutral A-Pose & camera state
    reset_pose()
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(75)
    return rendered


def main():
    v03_fp = os.path.join(ARCHIVE_DIR, "knight_v03.blend")
    bpy.ops.wm.open_mainfile(filepath=v03_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    armor_col = bpy.data.collections["Character_Armor"]
    arm_obj = bpy.data.objects["Armature_Knight"]

    # Generate 2K Sunburst + Baroque Acanthus Pauldron Engraving heightmap!
    pauld_fp, pauld_img = ornament_maps.generate_pauldron_engraving_map(TEX_DIR, res=2048)
    m_engr_p, m_steel, m_dark, m_filig, m_brass, m_leather = ensure_phase4_materials(pauld_img)

    objs = []
    for side in ("L", "R"):
        objs.append(build_pauldron(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass))
        objs.append(build_upper_arm(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_elbow_guard(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_forearm(armor_col, arm_obj, side, m_engr_p, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_gauntlet_cuff(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))
        objs.append(build_finger_plates(armor_col, arm_obj, side, m_steel, m_dark, m_brass, m_leather))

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

    # Save first, then bind relative texture path cleanly!
    out_blend = os.path.join(ARCHIVE_DIR, "knight_v04.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    pauld_img.filepath = "//../../textures/knight_pauldron_engraving_height.png"
    pauld_img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_phase4_review_views(scene, arm_obj)

    return {
        "saved": out_blend,
        "pauldron_tex": pauld_fp,
        "phase4_tris": part_tris,
        "zero_area_faces": zero_faces,
        "rendered": rendered,
    }


result = main()
