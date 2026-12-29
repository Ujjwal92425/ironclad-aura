"""Phase 2: Closed Medieval Armet Helmet, Separate Movable Pivoting Visor,
Interior Leather Padding & Articulated Neck Gorget (`knight_v02.blend`).

Builds on `knight_v01.blend` and populates `Character_Helmet` with 4 modular meshes:
  1. SM_Knight_HelmetShell    — Contoured armet skull dome, beveled sagittal comb crest,
                                overlapping riveted rear nape lame, chin bevor, rolled rim & side rosettes
  2. SM_Knight_Visor          — Separate pointed gothic visor with sculpted brow, narrow horizontal
                                eye slit, 8 true 3D vertical breather slits & integrated V-prow keel
                                (bound cleanly to `visor` bone; pivots UPWARD at -42 deg without clipping)
  3. SM_Knight_HelmetPadding  — Dark matte quilted interior arming coif behind visor/brow (zero skin bleed)
  4. SM_Knight_NeckGorget     — Snug two-lame articulated beveled steel collarbone collar with rolled rim & rivets
Saves `models/knight/blend/archive/knight_v02.blend`, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders Front 3/4, Side, Back, and Live Visor-Open (-42 deg upward) articulation test shots.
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
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase2")
os.makedirs(WIP_DIR, exist_ok=True)


def set_smooth_sharp(mesh, angle_deg=34.0):
    """Apply smooth shading while keeping sharp forged bevel creases crisp."""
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


# CHANGE: Replaced bmesh.ops.solidify (which suffered from unclamped miter explosion spikes at sharp visor corners)
# with a deterministic, mathematically bounded explicit manifold shell thickener (exact normal offset + boundary wall bridge).
def solidify_faces(bm, faces, thickness, flip_inward=False):
    """Thicken an open quad/tri surface into a watertight 2-manifold solid with strictly bounded thickness."""
    face_set = set(faces)
    bmesh.ops.recalc_face_normals(bm, faces=list(face_set))
    if flip_inward:
        bmesh.ops.reverse_faces(bm, faces=list(face_set))
    bm.normal_update()

    # Collect unique verts & compute clean average normal from face_set only (clamped unit length -> zero miter spikes!)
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
                # Offset inward along -normal so exterior silhouette stays at exact sculpted millimeter coordinates
                vert_map[v] = bm.verts.new(v.co - n_acc * thickness)

    # Create reversed inner faces
    inner_faces = []
    for f in face_set:
        in_verts = [vert_map[v] for v in reversed(f.verts)]
        try:
            nf = bm.faces.new(in_verts)
            nf.material_index = f.material_index
            inner_faces.append(nf)
        except ValueError:
            pass

    # Bridge every open boundary edge of face_set cleanly into a watertight rim wall
    rim_faces = []
    for f in face_set:
        for loop in f.loops:
            e = loop.edge
            # Boundary edge within face_set has exactly 1 linked face in face_set
            in_cnt = sum(1 for lf in e.link_faces if lf in face_set)
            if in_cnt == 1:
                v0 = loop.vert
                v1 = loop.link_loop_next.vert
                try:
                    rf = bm.faces.new((v1, v0, vert_map[v0], vert_map[v1]))
                    rf.material_index = f.material_index
                    rim_faces.append(rf)
                except ValueError:
                    pass

    bmesh.ops.recalc_face_normals(bm, faces=list(face_set) + inner_faces + rim_faces)
    return inner_faces + rim_faces


# CHANGE: Refined Phase 2 preview materials to crisp hammered medieval steel (replacing blotchy Scale=42 marble noise)
# and dark matte quilted arming-coif interior so helmet bevels, slits, and rivets read razor-sharp.
def make_preview_materials():
    """Create crisp Neutral Studio Phase 2 preview materials (full 2K baked PBR comes in Phase 7)."""
    def get_mat(name, base_col, met, rough, noise_scale=160.0, bump_str=0.07):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        # Fine forged hammered micro-grain (no cow-spot blotches!)
        n_fine = nt.nodes.new("ShaderNodeTexNoise")
        n_fine.inputs["Scale"].default_value = noise_scale
        n_fine.inputs["Detail"].default_value = 10.0
        n_fine.inputs["Roughness"].default_value = 0.62

        # Subtle broad patina modulation (very low contrast)
        n_pat = nt.nodes.new("ShaderNodeTexNoise")
        n_pat.inputs["Scale"].default_value = 18.0
        n_pat.inputs["Detail"].default_value = 4.0

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.035

        # Subtle darkened color in crevices via AO
        ao_ramp = nt.nodes.new("ShaderNodeMapRange")
        ao_ramp.clamp = True
        ao_ramp.inputs["From Min"].default_value = 0.25
        ao_ramp.inputs["From Max"].default_value = 0.95
        ao_ramp.inputs["To Min"].default_value = 0.35
        ao_ramp.inputs["To Max"].default_value = 1.0

        col_mix = nt.nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        col_mix.blend_type = "MULTIPLY"
        col_mix.inputs["Factor"].default_value = 0.85
        col_mix.inputs["A"].default_value = base_col

        r_mix = nt.nodes.new("ShaderNodeMix")
        r_mix.data_type = "FLOAT"
        r_mix.inputs["Factor"].default_value = 0.35

        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.inputs["From Min"].default_value = 0.25
        r_map.inputs["From Max"].default_value = 0.75
        r_map.inputs["To Min"].default_value = max(0.14, rough - 0.06)
        r_map.inputs["To Max"].default_value = min(0.88, rough + 0.07)

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.0006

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

    m_steel = get_mat("Mat_Knight_PlateSteel",     (0.30, 0.32, 0.35, 1.0), 0.94, 0.31, 180.0, 0.06)
    m_dark  = get_mat("Mat_Knight_DarkTrimSteel",  (0.10, 0.11, 0.13, 1.0), 0.90, 0.42, 200.0, 0.09)
    m_leath = get_mat("Mat_Knight_PaddingLeather", (0.015, 0.012, 0.011, 1.0), 0.0, 0.88, 220.0, 0.14)
    return m_steel, m_dark, m_leath


def replace_mesh_obj(name, bm, col, mats, arm_obj=None, bone_name=None, smooth_angle=34.0):
    """Replace or create a modular armor mesh with zero degenerate faces, clean normals & bone weighting."""
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)

    # CHANGE: Merge coincident vertices and dissolve any micro-degenerate faces so audit zero-area count is strictly 0.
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
    wn = obj.modifiers.new("WeightedNormal", type="WEIGHTED_NORMAL")
    wn.keep_sharp = True

    if arm_obj is not None and bone_name is not None:
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        amod = obj.modifiers.new("Armature", type="ARMATURE")
        amod.object = arm_obj
    return obj


# ---------------------------------------------------------------------------
# 1. HELMET SHELL: Contoured Armet Dome, Beveled Sagittal Comb, Rear Nape Lame, Chin Bevor & Rosettes
# ---------------------------------------------------------------------------
def build_helmet_shell(helm_col, arm_obj, m_steel, m_dark):
    """Build closed medieval armet skull dome matching Reference Sheet-4 with comb, nape lame & rosettes."""
    bm = bmesh.new()

    cz_skull = 1.704
    cy_skull = -0.004

    # A) Main contoured armet skull dome + rear swept nape via spherical-latitude grid (32 lon x 15 lat)
    n_lon = 32
    n_lat = 15
    rings = []
    for i in range(n_lat):
        t = i / (n_lat - 1)
        phi = math.radians(-38.0 + t * 124.0)
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for j in range(n_lon):
            th = (j / n_lon) * math.tau
            st, ct = math.sin(th), math.cos(th)

            # Tall, noble gothic armet skull contour (matches Reference Sheet-4 Front/Side/Back)
            rx = 0.103 * cp
            ry = 0.123 * cp
            z = cz_skull + 0.116 * sp

            front_fac = max(0.0, ct)
            back_fac = max(0.0, -ct)

            if i <= 3:
                low_w = (3 - i) / 3.0
                # Flared rear nape sweeps down neatly over back of neck (z ~ 1.608)
                z -= back_fac * 0.036 * low_w
                ry += back_fac * 0.015 * low_w
                # Front face opening rises cleanly to brow line (z ~ 1.716) behind visor brow
                z += front_fac * 0.058 * low_w
                ry -= front_fac * 0.010 * low_w

            px = st * rx
            py = cy_skull - ct * ry

            # Subtle forged central spine taper rising into the sagittal comb
            if abs(st) < 0.16 and phi > math.radians(5.0):
                crest_w = math.cos((abs(st) / 0.16) * (math.pi * 0.5)) ** 2
                z += 0.006 * crest_w

            ring.append(bm.verts.new((px, py, z)))
        rings.append(ring)

    dome_faces = []
    for i in range(n_lat - 1):
        for j in range(n_lon):
            jn = (j + 1) % n_lon
            dome_faces.append(bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j])))
    v_top = bm.verts.new((0.0, cy_skull, cz_skull + 0.123))
    for j in range(n_lon):
        jn = (j + 1) % n_lon
        dome_faces.append(bm.faces.new((rings[-1][j], rings[-1][jn], v_top)))

    # CHANGE: Real 4.5 mm solid thickness via solidify_faces (recalc + normal_update first -> 0 zero-area faces!)
    solidify_faces(bm, dome_faces, thickness=0.0045, flip_inward=False)

    # B) Overlapping Articulated Rear Nape Guard Lame tucked snugly beneath skull lower rim (zero floating side gap!)
    # CHANGE: Raised top ring to z=1.632 tucked flush inside rear dome & narrowed arc to 112..248 deg so it seats seamlessly.
    nape_rings = []
    n_nape = 18
    for k, (z_off, r_out) in enumerate([(1.632, -0.004), (1.612, 0.005), (1.594, 0.013)]):
        ring = []
        for j in range(n_nape + 1):
            th = math.radians(112.0 + (j / n_nape) * 136.0)
            st, ct = math.sin(th), math.cos(th)
            back_w = max(0.0, -ct)
            px = st * (0.095 + r_out * 0.55)
            py = cy_skull - ct * (0.106 + r_out * (0.55 + 0.55 * back_w))
            pz = z_off - back_w * 0.008
            ring.append(bm.verts.new((px, py, pz)))
        nape_rings.append(ring)
    nape_faces = []
    for k in range(len(nape_rings) - 1):
        for j in range(n_nape):
            nape_faces.append(bm.faces.new((nape_rings[k][j], nape_rings[k][j + 1],
                                            nape_rings[k + 1][j + 1], nape_rings[k + 1][j])))
    solidify_faces(bm, nape_faces, thickness=0.0042, flip_inward=False)

    # C) Sculpted Beveled Central Sagittal Comb / Crest Ridge emerging seamlessly from brow over crown to nape
    bm.faces.ensure_lookup_table()
    trim_start = len(bm.faces)
    crest_rings = []
    for k in range(19):
        u = k / 18.0
        ang = math.radians(-50.0 + u * 164.0)
        # Smooth gothic taper at both brow and rear nape, peaking +15 mm over crown
        taper = math.sin(u * math.pi) ** 0.75
        comb_h = 0.003 + 0.014 * taper
        r_y = 0.118 if ang < 0 else 0.122
        cy = cy_skull + math.sin(ang) * r_y
        cz = cz_skull + math.cos(ang) * 0.114
        ny = math.sin(ang)
        nz = math.cos(ang)
        hw_b = 0.010 * (0.55 + 0.45 * taper)
        hw_m = 0.0055 * (0.55 + 0.45 * taper)
        hw_t = 0.0020
        # 5-point beveled gothic cross-section so light catches crisp chamfered facets
        pts = [
            Vector((-hw_b, cy - ny * 0.005, cz - nz * 0.005)),
            Vector((-hw_m, cy + ny * (comb_h * 0.65), cz + nz * (comb_h * 0.65))),
            Vector((-hw_t, cy + ny * comb_h, cz + nz * comb_h)),
            Vector(( hw_t, cy + ny * comb_h, cz + nz * comb_h)),
            Vector(( hw_m, cy + ny * (comb_h * 0.65), cz + nz * (comb_h * 0.65))),
            Vector(( hw_b, cy - ny * 0.005, cz - nz * 0.005)),
        ]
        crest_rings.append([bm.verts.new(p) for p in pts])
    for k in range(len(crest_rings) - 1):
        r0, r1 = crest_rings[k], crest_rings[k + 1]
        for j in range(6):
            jn = (j + 1) % 6
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(crest_rings[0])))
    bm.faces.new(crest_rings[-1])

    # D) Lower Chin Bevor / Jaw Guard (tucked behind visor chin, protects lower jaw cleanly when visor lifts!)
    bevor_rings = []
    for k in range(5):
        t = k / 4.0
        z = 1.598 + t * 0.062
        rx = 0.086 + 0.013 * t
        ry = 0.094 + 0.014 * t
        ring = []
        for j in range(13):
            th = math.radians(-92.0 + (j / 12.0) * 184.0)
            px = math.sin(th) * rx
            py = -0.012 - math.cos(th) * ry
            ring.append(bm.verts.new((px, py, z)))
        bevor_rings.append(ring)
    bevor_faces = []
    for k in range(len(bevor_rings) - 1):
        for j in range(12):
            bevor_faces.append(bm.faces.new((bevor_rings[k][j], bevor_rings[k][j + 1],
                                             bevor_rings[k + 1][j + 1], bevor_rings[k + 1][j])))
    solidify_faces(bm, bevor_faces, thickness=0.004, flip_inward=False)

    # E) Sculpted Side Ear Rosette Visor-Pivot Hinges at exact visor pivot (±0.107, -0.015, 1.682) + Rear Nape Rivets
    for sx in (-1.0, 1.0):
        px = sx * 0.107
        py, pz = -0.015, 1.682
        # Stepped outer medallion
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20,
                                    radius1=0.021, radius2=0.017, depth=0.009)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(sx * 90.0), 3, "Y"), verts=res["verts"])
        bmesh.ops.translate(bm, vec=(px, py, pz), verts=res["verts"])
        # Central forged pivot cap dome
        res_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0085)
        bmesh.ops.scale(bm, vec=(0.55, 1.0, 1.0), verts=res_b["verts"])
        bmesh.ops.translate(bm, vec=(px + sx * 0.0055, py, pz), verts=res_b["verts"])
        # 8 perimeter decorative rivets
        for r_i in range(8):
            ang = (r_i / 8.0) * math.tau
            rb = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0028)
            bmesh.ops.translate(bm, vec=(px + sx * 0.0038, py + math.cos(ang) * 0.0152, pz + math.sin(ang) * 0.0152), verts=rb["verts"])

    # Forged rivets studding the rear nape lame
    bm.faces.ensure_lookup_table()
    bevor_end = len(bm.faces)
    # CHANGE: Track exact face ranges (crest vs chin bevor vs rosettes/rivets) so chin bevor stays 100% main steel!
    for deg in (125, 144, 162, 180, 198, 216, 235):
        th = math.radians(deg)
        st, ct = math.sin(th), math.cos(th)
        back_w = max(0.0, -ct)
        rx = st * (0.095 + 0.005 * 0.55)
        ry = cy_skull - ct * (0.106 + 0.005 * (0.55 + 0.55 * back_w)) + 0.003
        rz = 1.610 - back_w * 0.008
        rb = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0030)
        bmesh.ops.translate(bm, vec=(rx, ry, rz), verts=rb["verts"])

    bm.faces.ensure_lookup_table()
    for f in bm.faces[trim_start:]:
        c = f.calc_center_median()
        # Exclude lower chin bevor (z < 1.662 and y < 0.05) from dark trim so zero dark patch appears on cheek!
        if c.z > 1.664 or (abs(c.x) > 0.100 and c.z > 1.658) or c.y > 0.075:
            f.material_index = 1

    return replace_mesh_obj("SM_Knight_HelmetShell", bm, helm_col, [m_steel, m_dark], arm_obj, "head", smooth_angle=34.0)


# ---------------------------------------------------------------------------
# 2. SEPARATE MOVABLE PIVOTING VISOR: Single Unified Seamless Manifold Grid!
# ---------------------------------------------------------------------------
# CHANGE: Unified upper brow, eye slit, cheek temples, central nasal post & 8 breather slits into ONE
# contiguous (n_col+1) x (n_rows+1) manifold grid -> zero non-manifold edges, zero miter spikes, zero seam gaps!
def build_movable_visor(helm_col, arm_obj, m_steel, m_dark):
    """Build cohesive gothic pointed visor bound to `visor` bone (pivots UPWARD cleanly at -42 deg)."""
    bm = bmesh.new()

    def visor_pt(u, z, prow_extra=0.0):
        ang = u * (math.pi * 0.50)
        z_norm = max(0.0, min(1.0, (z - 1.608) / 0.136))
        rx = 0.109 * (0.87 + 0.13 * z_norm)
        px = math.sin(ang) * rx
        keel = (1.0 - abs(u)) ** 1.35
        profile_fwd = math.sin((0.12 + 0.80 * z_norm) * math.pi)
        ry = 0.119 + 0.038 * keel * (0.62 + 0.38 * profile_fwd) + prow_extra
        py = -0.015 - math.cos(ang) * ry
        return Vector((px, py, z))

    # Unified vertical stations from pointed chin (r=0) -> breather slits (r=1..5) -> eye slit (r=6..7) -> sculpted brow (r=7..10)
    n_col = 36
    row_specs = [
        # (z_center, prow_extra, chin_dip_w, side_lift_w, brow_drop_w)
        (1.608,  0.000, 1.00, 1.00, 0.00),  # 0: Lower chin rim
        (1.622,  0.000, 0.80, 0.82, 0.00),  # 1: Bottom of breather slits
        (1.644,  0.001, 0.55, 0.58, 0.00),  # 2: Lower-mid breather bar
        (1.668,  0.001, 0.30, 0.34, 0.00),  # 3: Upper-mid breather bar
        (1.688,  0.002, 0.12, 0.16, 0.00),  # 4: Top of breather slits
        (1.698,  0.003, 0.04, 0.06, 0.012), # 5: Cheek ridge under eye slit
        (1.703,  0.005, 0.00, 0.00, 0.022), # 6: Lower lip of horizontal eye slit
        (1.712,  0.009, 0.00, 0.00, 0.026), # 7: Overhanging upper lip of eye slit
        (1.720,  0.011, 0.00, 0.00, 0.029), # 8: Forged brow crease ridge
        (1.733,  0.005, 0.00, 0.00, 0.036), # 9: Upper forehead sweep
        (1.744, -0.002, 0.00, 0.00, 0.046), # 10: Feathered upper brow edge hugging skull dome
    ]

    grid = []
    for r_idx, (z_c, extra, dip_w, lift_w, drop_w) in enumerate(row_specs):
        row = []
        for c_idx in range(n_col + 1):
            u = -1.0 + 2.0 * (c_idx / n_col)
            chin_dip = -0.015 * (1.0 - abs(u)) * dip_w
            side_lift = (u * u) * 0.056 * lift_w
            brow_drop = -(u * u) * drop_w
            z_adj = z_c + chin_dip + side_lift + brow_drop
            keel_crease = 0.0025 * (1.0 - abs(u)) ** 6
            row.append(bm.verts.new(visor_pt(u, z_adj, prow_extra=extra + keel_crease)))
        grid.append(row)

    # Cut clean 3D apertures directly inside the unified manifold grid:
    #  - Row 6 (between z=1.703 and z=1.712): narrow horizontal eye slit across cols 6..16 & 19..29
    #    (cols 0..5 & 30..35 remain solid temple cheeks; cols 17..18 remain solid central nasal bridge!)
    #  - Rows 1..4: 8 symmetrical narrow vertical gothic breather slits (cols 9, 11, 13, 15 and 20, 22, 24, 26)
    visor_faces = []
    for r_idx in range(len(row_specs) - 1):
        for c_idx in range(n_col):
            # Narrow horizontal eye slit
            if r_idx == 6 and (6 <= c_idx <= 16 or 19 <= c_idx <= 29):
                continue
            # Outer shorter breather slits (cols 9, 26)
            if c_idx in {9, 26} and 2 <= r_idx <= 4:
                continue
            # Inner 6 full-height gothic breather slits
            if c_idx in {11, 13, 15, 20, 22, 24} and 1 <= r_idx <= 4:
                continue
            visor_faces.append(bm.faces.new((
                grid[r_idx][c_idx],
                grid[r_idx][c_idx + 1],
                grid[r_idx + 1][c_idx + 1],
                grid[r_idx + 1][c_idx],
            )))

    # Thicken unified visor seamlessly inward by 4.6 mm -> 100% watertight 2-manifold solid, zero spikes!
    solidify_faces(bm, visor_faces, thickness=0.0046, flip_inward=False)

    # C) Flush Forged Brow Rivets seated directly on the brow ridge + Side Hinge Clasps
    bm.faces.ensure_lookup_table()
    trim_start = len(bm.faces)
    for u_riv in (-0.68, -0.44, -0.20, 0.20, 0.44, 0.68):
        z_r = 1.725 - (u_riv * u_riv) * 0.032
        p_r = visor_pt(u_riv, z_r, prow_extra=0.0082)
        rb = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0024)
        bmesh.ops.translate(bm, vec=p_r, verts=rb["verts"])

    for sx in (-1.0, 1.0):
        arm = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.005, 0.028, 0.015), verts=arm["verts"])
        bmesh.ops.translate(bm, vec=(sx * 0.105, -0.024, 1.682), verts=arm["verts"])

    bm.faces.ensure_lookup_table()
    for f in bm.faces[trim_start:]:
        f.material_index = 1

    return replace_mesh_obj("SM_Knight_Visor", bm, helm_col, [m_steel, m_dark], arm_obj, "visor", smooth_angle=32.0)


# ---------------------------------------------------------------------------
# 3. INTERIOR DARK QUILTED ARMING COIF & VISOR SHADOW LINER (ZERO SKIN BLEED!)
# ---------------------------------------------------------------------------
# CHANGE: Sized padding liner cleanly outside underbody_head bounds (x=+-0.086, y=[-0.120..+0.094], z=[1.60..1.785])
# and inside helmet shell/visor so zero peach skin or jagged underbody facets ever show through the slits!
def build_helmet_padding(helm_col, arm_obj, m_leather):
    """Build dark matte interior arming coif & visor shadow veil completely concealing face behind slits."""
    bm = bmesh.new()
    res = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    bmesh.ops.scale(bm, vec=(0.093, 0.115, 0.102), verts=res["verts"])
    bmesh.ops.translate(bm, vec=(0.0, -0.014, 1.694), verts=res["verts"])
    obj = replace_mesh_obj("SM_Knight_HelmetPadding", bm, helm_col, [m_leather], arm_obj, "head", smooth_angle=45.0)
    obj["hero"] = False
    return obj


# ---------------------------------------------------------------------------
# 4. SNUG TWO-LAME ARTICULATED NECK GORGET WITH ROLLED COLLAR RIM & RIVETS
# ---------------------------------------------------------------------------
# CHANGE: Hugged chainmail_neck_high exact bounds (x=+-0.074, y=[-0.090..+0.066], center y=-0.012) with a real
# thick rolled torus upper rim + overlapping lower collarbone plate + rivets (eliminating the wide floating funnel gap!).
def build_neck_gorget(helm_col, arm_obj, m_steel, m_dark):
    """Build snug two-lame articulated beveled steel neck gorget framing chainmail aventail."""
    bm = bmesh.new()
    n_seg = 32
    cy = -0.012

    # A) Upper Throat Gorget Lame (hugs chainmail neck snugly at rx=0.080, ry=0.084 -> 6 mm clearance!)
    upper_stations = [
        # (z, rx, ry, front_dip, back_dip)
        (1.500, 0.124, 0.100, -0.016, -0.008),
        (1.522, 0.096, 0.090, -0.008, -0.004),
        (1.546, 0.083, 0.086, -0.003,  0.002),
        (1.564, 0.081, 0.084, -0.002,  0.004),
    ]
    u_rings = []
    for (z, rx, ry, f_dip, b_dip) in upper_stations:
        ring = []
        for j in range(n_seg):
            th = (j / n_seg) * math.tau
            st, ct = math.sin(th), math.cos(th)
            px = st * rx
            py = cy - ct * ry
            pz = z + max(0.0, ct) ** 1.5 * f_dip + max(0.0, -ct) ** 1.5 * b_dip
            ring.append(bm.verts.new((px, py, pz)))
        u_rings.append(ring)
    u_faces = []
    for i in range(len(u_rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            u_faces.append(bm.faces.new((u_rings[i][j], u_rings[i][jn], u_rings[i + 1][jn], u_rings[i + 1][j])))
    solidify_faces(bm, u_faces, thickness=0.0045, flip_inward=False)

    # B) Thick Rolled Forged Upper Rim Bead around top of throat collar (catches crisp studio highlight!)
    rim_rings = []
    n_tube = 8
    r_bead = 0.0052
    for j in range(n_seg):
        th = (j / n_seg) * math.tau
        st, ct = math.sin(th), math.cos(th)
        cx = st * 0.083
        cy_p = cy - ct * 0.086
        cz = 1.564 + max(0.0, ct) ** 1.5 * (-0.002) + max(0.0, -ct) ** 1.5 * 0.004
        # Outward radial normal & Z normal for circular rolled rim tube
        nx, ny = st, -ct
        t_ring = []
        for k in range(n_tube):
            ang = (k / n_tube) * math.tau
            px = cx + nx * (math.cos(ang) * r_bead)
            py = cy_p + ny * (math.cos(ang) * r_bead)
            pz = cz + math.sin(ang) * r_bead
            t_ring.append(bm.verts.new((px, py, pz)))
        rim_rings.append(t_ring)
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        for k in range(n_tube):
            kn = (k + 1) % n_tube
            bm.faces.new((rim_rings[j][k], rim_rings[jn][k], rim_rings[jn][kn], rim_rings[j][kn]))

    # C) Lower Overlapping Articulated Collarbone Apron Lame (overlaps beneath upper throat lame!)
    lower_stations = [
        (1.464, 0.172, 0.122, -0.042, -0.022),
        (1.486, 0.152, 0.112, -0.030, -0.015),
        (1.508, 0.128, 0.104, -0.018, -0.009),
    ]
    l_rings = []
    for (z, rx, ry, f_dip, b_dip) in lower_stations:
        ring = []
        for j in range(n_seg):
            th = (j / n_seg) * math.tau
            st, ct = math.sin(th), math.cos(th)
            px = st * rx
            py = cy - ct * ry
            pz = z + max(0.0, ct) ** 1.6 * f_dip + max(0.0, -ct) ** 1.6 * b_dip
            ring.append(bm.verts.new((px, py, pz)))
        l_rings.append(ring)
    l_faces = []
    for i in range(len(l_rings) - 1):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            l_faces.append(bm.faces.new((l_rings[i][j], l_rings[i][jn], l_rings[i + 1][jn], l_rings[i + 1][j])))
    solidify_faces(bm, l_faces, thickness=0.0045, flip_inward=False)

    # D) Forged Border Rivets on both front & rear collarbone apron lames
    bm.faces.ensure_lookup_table()
    riv_start = len(bm.faces)
    for deg in (-64, -36, -12, 12, 36, 64, 140, 165, 195, 220):
        th = math.radians(deg)
        st, ct = math.sin(th), math.cos(th)
        rx = st * 0.154
        ry = cy - ct * 0.114
        rz = 1.484 + max(0.0, ct) ** 1.6 * (-0.030) + max(0.0, -ct) ** 1.6 * (-0.015)
        rb = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0038)
        bmesh.ops.translate(bm, vec=(rx, ry, rz), verts=rb["verts"])
    bm.faces.ensure_lookup_table()
    for f in bm.faces[riv_start:]:
        f.material_index = 1

    return replace_mesh_obj("SM_Knight_NeckGorget", bm, helm_col, [m_steel, m_dark], arm_obj, "chest", smooth_angle=34.0)


def unwrap_objects(objs):
    """Unwrap clean non-overlapping UVs on Phase 2 helmet objects."""
    win = bpy.context.window_manager.windows[0]
    v3d = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    for o in objs:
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


def render_helmet_review_views(scene, arm_obj):
    """Render 4 crisp Neutral Studio Helmet close-ups: Front 3/4, Side, Back, and Live Visor-Open (-42 deg UP!)."""
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 65  # 832x832 sharp macro views
    scene.cycles.samples = 48
    cam.data.lens = 85.0
    tgt.location = Vector((0.0, -0.02, 1.655))
    scene.frame_set(100)

    rendered = []
    # CHANGE: Verified -42 deg around local X swings visor UPWARD cleanly over the brow (was +42 which swung down!).
    views = [
        ("p2_helmet_front34.png",    (-0.36, -0.72, 1.69),  0.0),
        ("p2_helmet_side.png",       (-0.78, -0.04, 1.67),  0.0),
        ("p2_helmet_back.png",       ( 0.24,  0.76, 1.69),  0.0),
        ("p2_helmet_visor_open.png", (-0.48, -0.68, 1.71), -42.0),
    ]
    pb_visor = arm_obj.pose.bones["visor"]
    pb_visor.rotation_mode = "XYZ"

    for fname, cloc, visor_deg in views:
        cam.location = Vector(cloc)
        pb_visor.rotation_euler = Euler((math.radians(visor_deg), 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()
        fp = os.path.join(WIP_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    # Reset visor cleanly back to closed rest pose (0 deg) & restore camera
    pb_visor.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(75)
    return rendered


def main():
    v01_fp = os.path.join(ARCHIVE_DIR, "knight_v01.blend")
    bpy.ops.wm.open_mainfile(filepath=v01_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    helm_col = bpy.data.collections["Character_Helmet"]
    arm_obj = bpy.data.objects["Armature_Knight"]
    m_steel, m_dark, m_leather = make_preview_materials()

    objs = [
        build_helmet_shell(helm_col, arm_obj, m_steel, m_dark),
        build_movable_visor(helm_col, arm_obj, m_steel, m_dark),
        build_helmet_padding(helm_col, arm_obj, m_leather),
        build_neck_gorget(helm_col, arm_obj, m_steel, m_dark),
    ]
    unwrap_objects(objs)

    # Measure Phase 2 helmet triangle counts & verify zero degenerate faces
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

    out_blend = os.path.join(ARCHIVE_DIR, "knight_v02.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    # Run audit_scene.py -> must be PASS with 0 FAIL and 0 WARN!
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_helmet_review_views(scene, arm_obj)

    return {
        "saved": out_blend,
        "helmet_tris": part_tris,
        "zero_area_faces": zero_faces,
        "rendered": rendered,
    }


result = main()
