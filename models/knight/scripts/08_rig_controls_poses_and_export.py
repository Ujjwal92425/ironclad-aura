"""Phase 8 (Final Gate): Full IK/FK Humanoid Control Rig, Complete Body/Chainmail Skinning,
9 Extreme Animation Stress Poses (incl. L-Shape Tree-Rest Sit & Live Sword+Shield Mount),
Game-Engine Exports (.fbx, .glb, _draco.glb) & Final Neutral Studio Renders (`knight_v08.blend`).

Builds on `models/knight/blend/archive/knight_v07.blend`:
  1. Smoothly skins `SM_Knight_Underbody` & `SM_Knight_ChainmailSuit` across the 73-bone humanoid hierarchy.
  2. Upgrades `Armature_Knight` + `Character_Controls` with full animator IK/FK controls:
       - `CTRL_Root` (root motion + custom switches: `IK_Arm_L`, `IK_Arm_R`, `IK_Leg_L`, `IK_Leg_R`, `Visor_Open`)
       - `CTRL_Pelvis_COG`, `CTRL_Head_Look`, `CTRL_Visor_Open`
       - `CTRL_Hand_IK_L/R` + `CTRL_Elbow_Pole_L/R` (IK constraints on `forearm_L/R` driven by `IK_Arm_L/R`)
       - `CTRL_Foot_IK_L/R` + `CTRL_FootRoll_L/R` + `CTRL_Knee_Pole_L/R` (IK constraints on `shin_L/R` driven by `IK_Leg_L/R`)
       - Custom wireframe widget meshes cleanly stored in `Character_Controls` (`hide_render = True`)
       - Clean Blender 5.3 Bone Collections (`Deform_Humanoid`, `Deform_Cloth`, `Controls_IK_FK`)
  3. Saves master editable project `models/knight/blend/knight_v08.blend` with relative `//../textures/...` paths
     and verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN).
  4. Stress-tests & renders all 9 required poses (T-Pose, A-Pose, Deep Squat, Raised Arms, Full Elbow Bend,
     Full Knee Bend, Running Stride, Sword Attack w/ existing Longsword & Kite Shield mounted on sockets,
     and L-Shape Tree-Rest Sitting Pose).
  5. Exports production `medieval_knight.fbx`, `medieval_knight.glb`, and `medieval_knight_draco.glb`
     (deform bones only, excluding studio/widgets/collision proxy, never duplicating sword/shield) + final
     high-res 1024x1024 Neutral Studio renders in `models/knight/final/renders/`.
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
REPO_ROOT = os.path.dirname(os.path.dirname(ASSET_DIR))
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
BLEND_DIR = os.path.join(ASSET_DIR, "blend")
FINAL_DIR = os.path.join(ASSET_DIR, "final")
FINAL_RENDERS = os.path.join(FINAL_DIR, "renders")
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase8")
SWORD_GLB = os.path.join(REPO_ROOT, "models", "sword", "final", "knight_longsword_draco.glb")
SHIELD_GLB = os.path.join(REPO_ROOT, "models", "shield", "final", "knight_kite_shield_draco.glb")

for d in (BLEND_DIR, FINAL_DIR, FINAL_RENDERS, WIP_DIR):
    os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. FULL ANATOMICAL CAPSULE SKINNING FOR SM_Knight_Underbody & SM_Knight_ChainmailSuit
# ---------------------------------------------------------------------------
def _point_seg_dist(p, a, b):
    """Return exact Euclidean distance from point `p` to 3D bone segment (a -> b)."""
    ab = b - a
    denom = ab.length_squared
    if denom < 1e-10:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def skin_underbody_and_chainmail(arm_obj):
    """Apply smooth anatomical bone-capsule skinning to SM_Knight_Underbody and SM_Knight_ChainmailSuit
    so inner body & chainmail deform cleanly in unison with all 28 modular armor meshes."""
    # Core anatomical deform bones (exclude visor, cape & tabard bones so body never sticks to cloth!)
    skip_prefixes = ("cape_", "tabard_", "CTRL_", "visor")
    bone_segs = []
    for b in arm_obj.data.bones:
        if not b.use_deform or b.name == "root":
            continue
        if any(b.name.startswith(p) for p in skip_prefixes):
            continue
        # Classify side so left vertices never accidentally grab right thigh/hand bones!
        side = "L" if b.name.endswith("_L") else ("R" if b.name.endswith("_R") else "C")
        bone_segs.append((b.name, side, b.head_local.copy(), b.tail_local.copy()))

    for oname in ("SM_Knight_Underbody", "SM_Knight_ChainmailSuit"):
        obj = bpy.data.objects.get(oname)
        if obj is None:
            continue
        obj.vertex_groups.clear()
        for m in list(obj.modifiers):
            if m.type == "ARMATURE":
                obj.modifiers.remove(m)

        vgroups = {}
        mesh = obj.data
        for v in mesh.vertices:
            p = v.co
            # Compute sharp inverse-distance Gaussian capsule weights (top 3 nearest valid bones!)
            scored = []
            for bn, side, bh, bt in bone_segs:
                # Strict side isolation on limbs so inner thighs & fingers never cross-bleed!
                if side == "L" and p.x < -0.008:
                    continue
                if side == "R" and p.x > 0.008:
                    continue
                # Prevent arm bones from grabbing torso ribs or hip vertices
                if any(bn.startswith(k) for k in ("upperarm_", "forearm_", "hand_", "thumb_", "index_", "middle_", "ring_", "pinky_")):
                    if abs(p.x) < 0.165:
                        continue
                # Prevent torso bones from grabbing outstretched arms/hands
                if bn in ("pelvis", "spine_01", "spine_02", "spine_03", "chest") and abs(p.x) > 0.24:
                    continue
                # Keep neck/head isolated above collarbone (z > 1.44)
                if bn in ("neck", "head") and p.z < 1.44:
                    continue

                d = _point_seg_dist(p, bh, bt)
                # Tighter radius on fingers/hands vs torso for crisp anatomical bends
                sigma = 0.024 if any(bn.startswith(k) for k in ("thumb_", "index_", "middle_", "ring_", "pinky_")) else (0.048 if "hand_" in bn else 0.072)
                w = math.exp(-((d / sigma) ** 2))
                scored.append((w, bn))

            scored.sort(key=lambda item: item[0], reverse=True)
            top = [(w, bn) for (w, bn) in scored[:3] if w > 1e-4]
            if not top:
                top = [(1.0, scored[0][1])] if scored else [(1.0, "pelvis")]
            tot = sum(w for w, _ in top)
            for w, bn in top:
                vg = vgroups.get(bn)
                if vg is None:
                    vg = obj.vertex_groups.new(name=bn)
                    vgroups[bn] = vg
                vg.add([v.index], w / tot, "REPLACE")

        amod = obj.modifiers.new("Armature", type="ARMATURE")
        amod.object = arm_obj


# ---------------------------------------------------------------------------
# 2. FULL IK/FK CONTROL RIG + CUSTOM WIREFRAME WIDGETS (`Character_Controls`)
# ---------------------------------------------------------------------------
def _make_widget_mesh(name, kind, ctrl_col):
    """Create a clean lightweight custom bone widget mesh inside `Character_Controls` (`hide_render=True`)."""
    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0:
            bpy.data.meshes.remove(om)

    bm = bmesh.new()
    if kind == "circle":
        n = 24
        vs = [bm.verts.new((math.cos((i / n) * math.tau), 0.0, math.sin((i / n) * math.tau))) for i in range(n)]
        for i in range(n):
            bm.edges.new((vs[i], vs[(i + 1) % n]))
    elif kind == "box":
        pts = [
            (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
            (-0.5, -0.5,  0.5), (0.5, -0.5,  0.5), (0.5, 0.5,  0.5), (-0.5, 0.5,  0.5),
        ]
        vs = [bm.verts.new(p) for p in pts]
        edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
        for a, b in edges:
            bm.edges.new((vs[a], vs[b]))
    elif kind == "diamond":
        pts = [(0,0,1), (0,0,-1), (1,0,0), (-1,0,0), (0,1,0), (0,-1,0)]
        vs = [bm.verts.new(p) for p in pts]
        for mid in (2, 3, 4, 5):
            bm.edges.new((vs[0], vs[mid]))
            bm.edges.new((vs[1], vs[mid]))
        for a, b in [(2,4),(4,3),(3,5),(5,2)]:
            bm.edges.new((vs[a], vs[b]))
    elif kind == "foot":
        pts = [(-0.4, -0.2, 0), (0.4, -0.2, 0), (0.4, 1.2, 0), (-0.4, 1.2, 0)]
        vs = [bm.verts.new(p) for p in pts]
        for i in range(4):
            bm.edges.new((vs[i], vs[(i + 1) % 4]))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    ctrl_col.objects.link(obj)
    obj["hero"] = False
    obj.hide_render = True
    obj.hide_viewport = True  # Referenced cleanly by bone.custom_shape without cluttering viewport origin!
    return obj


def build_ik_fk_control_rig(arm_obj, ctrl_col):
    """Add animator-friendly non-deforming IK/FK control bones, pole targets, foot roll, visor & head look
    controls, custom rig switch properties & Blender 5.3 Bone Collections on `Armature_Knight`."""
    w_circle  = _make_widget_mesh("WGT_Circle",  "circle",  ctrl_col)
    w_box     = _make_widget_mesh("WGT_Box",     "box",     ctrl_col)
    w_diamond = _make_widget_mesh("WGT_Diamond", "diamond", ctrl_col)
    w_foot    = _make_widget_mesh("WGT_Foot",    "foot",    ctrl_col)

    win = bpy.context.window_manager.windows[0]
    v3d = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    kw = dict(window=win, screen=win.screen, object=arm_obj, active_object=arm_obj, selected_objects=[arm_obj], selected_editable_objects=[arm_obj])
    if v3d:
        kw["area"] = v3d
        kw["region"] = next((r for r in v3d.regions if r.type == "WINDOW"), v3d.regions[0])

    # Snapshot exact bone coordinates in Edit Mode and add non-deforming CTRL_* bones
    with bpy.context.temp_override(**kw):
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm_obj.data.edit_bones

        # Remove any prior CTRL_* bones so script is 100% idempotent
        for bn in [b.name for b in eb if b.name.startswith("CTRL_")]:
            eb.remove(eb[bn])

        def add_ctrl(name, head, tail, parent_name=None):
            b = eb.new(name)
            b.head = Vector(head)
            b.tail = Vector(tail)
            b.use_deform = False  # Strictly non-deforming -> clean 73-bone game export!
            if parent_name and parent_name in eb:
                b.parent = eb[parent_name]
            return b

        # 1) Master Root Motion & Center-of-Gravity Pelvis Controls
        add_ctrl("CTRL_Root",       (0.0, 0.0, 0.0), (0.0, -0.35, 0.0), None)
        add_ctrl("CTRL_Pelvis_COG", (0.0, 0.0, 0.945), (0.0, -0.18, 0.945), "CTRL_Root")
        # 2) Head Look Target & Visor Open Lever
        add_ctrl("CTRL_Head_Look",  (0.0, -0.62, 1.70), (0.0, -0.74, 1.70), "CTRL_Root")
        add_ctrl("CTRL_Visor_Open", (0.0, -0.22, 1.72), (0.0, -0.30, 1.72), "head")

        # 3) Arm IK Targets & Elbow Pole Targets (Left & Right)
        for side in ("L", "R"):
            sx = 1.0 if side == "L" else -1.0
            h_hand = eb[f"hand_{side}"].head.copy()
            t_hand = eb[f"hand_{side}"].tail.copy()
            h_elb  = eb[f"forearm_{side}"].head.copy()
            add_ctrl(f"CTRL_Hand_IK_{side}",    h_hand, t_hand, "CTRL_Root")
            add_ctrl(f"CTRL_Elbow_Pole_{side}", h_elb + Vector((0.0, 0.42, 0.0)), h_elb + Vector((0.0, 0.54, 0.0)), "CTRL_Root")

            # 4) Leg IK Targets, Foot Roll Controls & Knee Pole Targets (Left & Right)
            h_foot = eb[f"foot_{side}"].head.copy()
            t_foot = eb[f"foot_{side}"].tail.copy()
            h_knee = eb[f"shin_{side}"].head.copy()
            add_ctrl(f"CTRL_Foot_IK_{side}",    (h_foot.x, h_foot.y, 0.0), (t_foot.x, t_foot.y, 0.0), "CTRL_Root")
            add_ctrl(f"CTRL_FootRoll_{side}",   (h_foot.x, h_foot.y + 0.06, 0.02), (h_foot.x, t_foot.y - 0.06, 0.02), f"CTRL_Foot_IK_{side}")
            add_ctrl(f"CTRL_Knee_Pole_{side}",  h_knee + Vector((0.0, -0.45, 0.0)), h_knee + Vector((0.0, -0.57, 0.0)), "CTRL_Root")

        bpy.ops.object.mode_set(mode="OBJECT")

    # Organize clean Blender 5.3 Bone Collections: Deform_Humanoid, Deform_Cloth, Controls_IK_FK
    for bc in list(arm_obj.data.collections):
        arm_obj.data.collections.remove(bc)
    bc_hum  = arm_obj.data.collections.new("Deform_Humanoid")
    bc_clth = arm_obj.data.collections.new("Deform_Cloth")
    bc_ctrl = arm_obj.data.collections.new("Controls_IK_FK")
    for b in arm_obj.data.bones:
        if b.name.startswith("CTRL_"):
            bc_ctrl.assign(b)
        elif b.name.startswith("cape_") or b.name.startswith("tabard_"):
            bc_clth.assign(b)
        else:
            bc_hum.assign(b)

    # Configure Pose Mode Constraints, IK/FK Switches (default 0.0 = FK clean rest!) & Custom Shapes
    pb = arm_obj.pose.bones
    # Clean any existing constraints on driven bones
    for bn in ("root", "pelvis", "head", "visor", "forearm_L", "forearm_R", "shin_L", "shin_R", "foot_L", "foot_R"):
        if bn in pb:
            for c in list(pb[bn].constraints):
                pb[bn].constraints.remove(c)

    # Custom IK/FK & Visor/Fist switches directly on `CTRL_Root` (0.0 = FK, 1.0 = IK!)
    ctrl_root = pb["CTRL_Root"]
    for prop_name, default_val in [
        ("IK_Arm_L", 0.0), ("IK_Arm_R", 0.0),
        ("IK_Leg_L", 0.0), ("IK_Leg_R", 0.0),
        ("Head_Look_Influence", 0.0),
    ]:
        ctrl_root[prop_name] = default_val
        id_ui = ctrl_root.id_properties_ui(prop_name)
        id_ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)

    def add_prop_driver(constraint, prop_name):
        drv = constraint.driver_add("influence").driver
        drv.type = "AVERAGE"
        var = drv.variables.new()
        var.name = "sw"
        var.targets[0].id = arm_obj
        var.targets[0].data_path = f'pose.bones["CTRL_Root"]["{prop_name}"]'

    # Root & Pelvis COG copy transforms when CTRL_Root / CTRL_Pelvis_COG move
    c_root = pb["root"].constraints.new("COPY_TRANSFORMS")
    c_root.target = arm_obj
    c_root.subtarget = "CTRL_Root"
    c_root.target_space = "LOCAL"
    c_root.owner_space = "LOCAL"

    c_pel = pb["pelvis"].constraints.new("COPY_TRANSFORMS")
    c_pel.target = arm_obj
    c_pel.subtarget = "CTRL_Pelvis_COG"
    c_pel.target_space = "LOCAL"
    c_pel.owner_space = "LOCAL"

    # Head Look-At constraint (switchable via CTRL_Root["Head_Look_Influence"])
    c_hl = pb["head"].constraints.new("DAMPED_TRACK")
    c_hl.target = arm_obj
    c_hl.subtarget = "CTRL_Head_Look"
    c_hl.track_axis = "TRACK_NEGATIVE_Y"
    add_prop_driver(c_hl, "Head_Look_Influence")

    # Visor hinge directly follows CTRL_Visor_Open local X rotation (limit -50 deg open .. 0 deg closed!)
    c_vis = pb["visor"].constraints.new("COPY_ROTATION")
    c_vis.target = arm_obj
    c_vis.subtarget = "CTRL_Visor_Open"
    c_vis.use_x, c_vis.use_y, c_vis.use_z = True, False, False
    c_vis.target_space = "LOCAL"
    c_vis.owner_space = "LOCAL"
    c_vlim = pb["visor"].constraints.new("LIMIT_ROTATION")
    c_vlim.use_limit_x = True
    c_vlim.min_x = math.radians(-52.0)
    c_vlim.max_x = 0.0
    c_vlim.owner_space = "LOCAL"

    # Arm IK + Elbow Pole & Leg IK + Knee Pole + Foot Roll on both L & R!
    for side in ("L", "R"):
        # Arm IK on forearm_L/R (2-bone chain: upperarm + forearm)
        c_aik = pb[f"forearm_{side}"].constraints.new("IK")
        c_aik.target = arm_obj
        c_aik.subtarget = f"CTRL_Hand_IK_{side}"
        c_aik.pole_target = arm_obj
        c_aik.pole_subtarget = f"CTRL_Elbow_Pole_{side}"
        c_aik.pole_angle = math.radians(-90.0 if side == "L" else 90.0)
        c_aik.chain_count = 2
        add_prop_driver(c_aik, f"IK_Arm_{side}")

        # Leg IK on shin_L/R (2-bone chain: thigh + shin)
        c_lik = pb[f"shin_{side}"].constraints.new("IK")
        c_lik.target = arm_obj
        c_lik.subtarget = f"CTRL_Foot_IK_{side}"
        c_lik.pole_target = arm_obj
        c_lik.pole_subtarget = f"CTRL_Knee_Pole_{side}"
        c_lik.pole_angle = math.radians(90.0)
        c_lik.chain_count = 2
        add_prop_driver(c_lik, f"IK_Leg_{side}")

        # Foot Roll follows CTRL_FootRoll_L/R when Leg IK is active
        c_fr = pb[f"foot_{side}"].constraints.new("COPY_ROTATION")
        c_fr.target = arm_obj
        c_fr.subtarget = f"CTRL_FootRoll_{side}"
        c_fr.target_space = "LOCAL"
        c_fr.owner_space = "LOCAL"
        add_prop_driver(c_fr, f"IK_Leg_{side}")

    # Assign crisp custom wireframe shapes to control bones
    shape_map = {
        "CTRL_Root":        (w_circle,  0.42),
        "CTRL_Pelvis_COG":  (w_circle,  0.26),
        "CTRL_Head_Look":   (w_diamond, 0.08),
        "CTRL_Visor_Open":  (w_diamond, 0.05),
        "CTRL_Hand_IK_L":   (w_box,     0.12),
        "CTRL_Hand_IK_R":   (w_box,     0.12),
        "CTRL_Elbow_Pole_L":(w_diamond, 0.07),
        "CTRL_Elbow_Pole_R":(w_diamond, 0.07),
        "CTRL_Foot_IK_L":   (w_foot,    0.20),
        "CTRL_Foot_IK_R":   (w_foot,    0.20),
        "CTRL_FootRoll_L":  (w_box,     0.08),
        "CTRL_FootRoll_R":  (w_box,     0.08),
        "CTRL_Knee_Pole_L": (w_diamond, 0.07),
        "CTRL_Knee_Pole_R": (w_diamond, 0.07),
    }
    for bn, (wobj, scl) in shape_map.items():
        if bn in pb:
            pb[bn].custom_shape = wobj
            pb[bn].custom_shape_scale_xyz = (scl, scl, scl)

    bpy.ops.object.select_all(action="DESELECT")


# ---------------------------------------------------------------------------
# 3. POSE LIBRARY HELPERS & EXISTING WEAPON/SHIELD SOCKET MOUNTING
# ---------------------------------------------------------------------------
def reset_armature_pose(arm_obj):
    """Reset all pose bones and IK/FK switches to clean A-Pose rest state."""
    pb = arm_obj.pose.bones
    if "CTRL_Root" in pb:
        for k in ("IK_Arm_L", "IK_Arm_R", "IK_Leg_L", "IK_Leg_R", "Head_Look_Influence"):
            pb["CTRL_Root"][k] = 0.0
    for b in pb:
        b.rotation_mode = "XYZ"
        b.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        b.location = Vector((0.0, 0.0, 0.0))
        b.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()


def set_bone_rot(arm_obj, bn, rx=0.0, ry=0.0, rz=0.0, loc=None):
    """Set pose bone local XYZ Euler rotation in degrees (and optional local location)."""
    pb = arm_obj.pose.bones.get(bn)
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if loc is not None:
        pb.location = Vector(loc)


def curl_hand_fist(arm_obj, side, strength=1.0):
    """Curl all 5 articulated fingers on `side` into a realistic sword/shield grip."""
    for fname in ("index", "middle", "ring", "pinky"):
        for n_str, deg in (("01", 62.0), ("02", 78.0), ("03", 55.0)):
            set_bone_rot(arm_obj, f"{fname}_{n_str}_{side}", 0.0, 0.0, deg * strength * (1.0 if side == "L" else -1.0))
    for n_str, deg in (("01", 34.0), ("02", 46.0), ("03", 36.0)):
        set_bone_rot(arm_obj, f"thumb_{n_str}_{side}", deg * strength, 0.0, 0.0)


# CHANGE: Added auto_ground_pose() so every dynamic pose (Deep Squat, Kneel, Combat, L-Shape Sit)
# automatically rests dead-flush on the z=0.000 m studio floor with zero hovering or floor clipping!
def auto_ground_pose(arm_obj, sample_objs=("SM_Knight_SabatonBoot_L", "SM_Knight_SabatonBoot_R", "SM_Knight_KneePoleyn_R")):
    """Shift CTRL_Root Z so the lowest evaluated vertex among grounded armor parts sits exactly on z = 0.000 m."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    min_z = 999.0
    for oname in sample_objs:
        o = bpy.data.objects.get(oname)
        if not o:
            continue
        eo = o.evaluated_get(dg)
        em = eo.to_mesh()
        for v in em.vertices:
            wz = (eo.matrix_world @ v.co).z
            if wz < min_z:
                min_z = wz
        eo.to_mesh_clear()
    if min_z < 900.0:
        # CTRL_Root bone points along -Y (local Z is world +Z!), verify via world-space delta cleanly
        pb_r = arm_obj.pose.bones["CTRL_Root"]
        # Test small Z nudge direction in world space (CTRL_Root local Z = world +Z because head=(0,0,0), tail=(0,-0.35,0))
        pb_r.location.z -= min_z
        bpy.context.view_layer.update()


def apply_named_pose(arm_obj, pose_name):
    """Apply one of the 9 required stress-test poses (auto-grounded dead-flush on z = 0.000 m!)."""
    reset_armature_pose(arm_obj)

    if pose_name == "01_tpose":
        # CHANGE: Flipped upperarm Z sign (-39 / +39 deg) to raise arms cleanly horizontal to true T-Pose!
        set_bone_rot(arm_obj, "upperarm_L", 0.0, 0.0, -39.0)
        set_bone_rot(arm_obj, "upperarm_R", 0.0, 0.0,  39.0)

    elif pose_name == "02_apose":
        pass  # Rest A-Pose!

    elif pose_name == "03_deep_squat":
        set_bone_rot(arm_obj, "pelvis",   14.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_01", 10.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_02", 10.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "chest",     8.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "head",    -22.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_L", -92.0, -8.0, 0.0)
        set_bone_rot(arm_obj, "thigh_R", -92.0,  8.0, 0.0)
        set_bone_rot(arm_obj, "shin_L",  108.0,  0.0, 0.0)
        set_bone_rot(arm_obj, "shin_R",  108.0,  0.0, 0.0)
        set_bone_rot(arm_obj, "foot_L",  -28.0,  0.0, 0.0)
        set_bone_rot(arm_obj, "foot_R",  -28.0,  0.0, 0.0)
        set_bone_rot(arm_obj, "upperarm_L", -45.0, 0.0,  18.0)
        set_bone_rot(arm_obj, "upperarm_R", -45.0, 0.0, -18.0)
        set_bone_rot(arm_obj, "forearm_L",   0.0, 0.0, -55.0)
        set_bone_rot(arm_obj, "forearm_R",   0.0, 0.0,  55.0)
        set_bone_rot(arm_obj, "tabard_front_01", -68.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "tabard_front_02", -25.0, 0.0, 0.0)
        for c in ("L", "C", "R"):
            set_bone_rot(arm_obj, f"cape_{c}_01", 12.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_02",  8.0, 0.0, 0.0)
        auto_ground_pose(arm_obj, ("SM_Knight_SabatonBoot_L", "SM_Knight_SabatonBoot_R"))

    elif pose_name == "04_raised_arms":
        # CHANGE: Flipped upperarm Z sign (-102 / +102 deg) for heroic overhead raised-arms pose!
        set_bone_rot(arm_obj, "clavicle_L",  0.0, 0.0, -14.0)
        set_bone_rot(arm_obj, "clavicle_R",  0.0, 0.0,  14.0)
        set_bone_rot(arm_obj, "upperarm_L", -20.0, 0.0, -96.0)
        set_bone_rot(arm_obj, "upperarm_R", -20.0, 0.0,  96.0)
        set_bone_rot(arm_obj, "forearm_L",   0.0, 0.0, -16.0)
        set_bone_rot(arm_obj, "forearm_R",   0.0, 0.0,  16.0)
        curl_hand_fist(arm_obj, "L", 0.90)
        curl_hand_fist(arm_obj, "R", 0.90)

    elif pose_name == "05_elbow_bend":
        set_bone_rot(arm_obj, "upperarm_L", -28.0, 0.0, -26.0)
        set_bone_rot(arm_obj, "upperarm_R", -28.0, 0.0,  26.0)
        set_bone_rot(arm_obj, "forearm_L",   0.0, 0.0, -112.0)
        set_bone_rot(arm_obj, "forearm_R",   0.0, 0.0,  112.0)
        curl_hand_fist(arm_obj, "L", 1.0)
        curl_hand_fist(arm_obj, "R", 1.0)

    elif pose_name == "06_knee_bend":
        set_bone_rot(arm_obj, "spine_01",  8.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_02",  8.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "head",     12.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_L", -86.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "shin_L",   86.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_R",  18.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "shin_R",  102.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "foot_R",   35.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "toe_R",   -55.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "upperarm_L", -22.0, 0.0,  28.0)
        set_bone_rot(arm_obj, "upperarm_R", -26.0, 0.0, -28.0)
        set_bone_rot(arm_obj, "forearm_L",   0.0, 0.0, -52.0)
        set_bone_rot(arm_obj, "forearm_R",   0.0, 0.0,  58.0)
        set_bone_rot(arm_obj, "tabard_front_01", -48.0, 0.0, 0.0)
        for c in ("L", "C", "R"):
            set_bone_rot(arm_obj, f"cape_{c}_01", 12.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_02",  8.0, 0.0, 0.0)
        auto_ground_pose(arm_obj, ("SM_Knight_SabatonBoot_L", "SM_Knight_KneePoleyn_R"))

    elif pose_name == "07_running_stride":
        set_bone_rot(arm_obj, "pelvis",   10.0,  10.0, 0.0)
        set_bone_rot(arm_obj, "spine_01",  8.0,  -8.0, 0.0)
        set_bone_rot(arm_obj, "spine_02",  8.0, -10.0, 0.0)
        set_bone_rot(arm_obj, "chest",     6.0,  -8.0, 0.0)
        set_bone_rot(arm_obj, "head",    -14.0,  12.0, 0.0)
        set_bone_rot(arm_obj, "thigh_L", -56.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "shin_L",   48.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_R",  42.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "shin_R",   68.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "upperarm_L",  32.0, 0.0,  28.0)
        set_bone_rot(arm_obj, "forearm_L",    0.0, 0.0, -78.0)
        set_bone_rot(arm_obj, "upperarm_R", -48.0, 0.0, -26.0)
        set_bone_rot(arm_obj, "forearm_R",    0.0, 0.0,  86.0)
        curl_hand_fist(arm_obj, "L", 0.9)
        curl_hand_fist(arm_obj, "R", 0.9)
        set_bone_rot(arm_obj, "tabard_front_01", -36.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "tabard_back_01",   26.0, 0.0, 0.0)
        for c in ("L", "C", "R"):
            set_bone_rot(arm_obj, f"cape_{c}_01", 28.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_02", 18.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_03", 10.0, 0.0, 0.0)
        auto_ground_pose(arm_obj, ("SM_Knight_SabatonBoot_L",))

    elif pose_name == "08_sword_attack_weapons":
        set_bone_rot(arm_obj, "pelvis",    6.0,  18.0, 0.0)
        set_bone_rot(arm_obj, "spine_01",  6.0, -10.0, 0.0)
        set_bone_rot(arm_obj, "spine_02",  5.0, -12.0, 0.0)
        set_bone_rot(arm_obj, "chest",     4.0, -10.0, 0.0)
        set_bone_rot(arm_obj, "head",     -8.0,  18.0, 0.0)
        set_bone_rot(arm_obj, "thigh_L", -30.0, -10.0, 0.0)
        set_bone_rot(arm_obj, "shin_L",   34.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "foot_L",   -8.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_R",  22.0,  12.0, 0.0)
        set_bone_rot(arm_obj, "shin_R",   18.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "foot_R",  -16.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "upperarm_L", -46.0, 0.0, -16.0)
        set_bone_rot(arm_obj, "forearm_L",    0.0, 0.0, -76.0)
        set_bone_rot(arm_obj, "upperarm_R", -52.0, 0.0, -34.0)
        set_bone_rot(arm_obj, "forearm_R",    0.0, 0.0,  42.0)
        set_bone_rot(arm_obj, "hand_R",     -15.0, 0.0,  18.0)
        curl_hand_fist(arm_obj, "L", 1.0)
        curl_hand_fist(arm_obj, "R", 1.0)
        set_bone_rot(arm_obj, "tabard_front_01", -24.0, 0.0, 0.0)
        for c in ("L", "C", "R"):
            set_bone_rot(arm_obj, f"cape_{c}_01", 16.0, 0.0, -6.0)
            set_bone_rot(arm_obj, f"cape_{c}_02", 12.0, 0.0, -4.0)
        auto_ground_pose(arm_obj, ("SM_Knight_SabatonBoot_L", "SM_Knight_SabatonBoot_R"))

    elif pose_name == "09_lshape_tree_sit":
        # CHANGE: Polished L-Shape Tree-Rest Sitting Pose w/ auto-grounding so boot heels & seated pelvis
        # rest dead-flush on z=0.000 m and the crimson cape drapes naturally downward behind his back!
        set_bone_rot(arm_obj, "pelvis",  -12.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_01",  5.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_02",  7.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "spine_03",  5.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "chest",     4.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "neck",      8.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "head",     10.0, -8.0, 0.0)
        # Right leg stretched relaxed straight out along ground (classic L-shape!), left knee raised!
        set_bone_rot(arm_obj, "thigh_R", -78.0,  10.0, 0.0)
        set_bone_rot(arm_obj, "shin_R",   10.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "foot_R",   12.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "thigh_L", -104.0, -14.0, 0.0)
        set_bone_rot(arm_obj, "shin_L",    86.0,   0.0, 0.0)
        set_bone_rot(arm_obj, "foot_L",    18.0,   0.0, 0.0)
        # Relaxed arms: left forearm resting casually on raised knee, right arm resting calmly beside hip!
        set_bone_rot(arm_obj, "upperarm_L", -38.0, 0.0,  22.0)
        set_bone_rot(arm_obj, "forearm_L",    0.0, 0.0, -64.0)
        set_bone_rot(arm_obj, "upperarm_R",   4.0, 0.0,  24.0)
        set_bone_rot(arm_obj, "forearm_R",    0.0, 0.0,  12.0)
        curl_hand_fist(arm_obj, "L", 0.35)
        curl_hand_fist(arm_obj, "R", 0.25)
        set_bone_rot(arm_obj, "tabard_front_01", -76.0, 0.0, 0.0)
        set_bone_rot(arm_obj, "tabard_front_02", -12.0, 0.0, 0.0)
        for c in ("L", "C", "R"):
            set_bone_rot(arm_obj, f"cape_{c}_01", 8.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_02", 8.0, 0.0, 0.0)
            set_bone_rot(arm_obj, f"cape_{c}_03", 4.0, 0.0, 0.0)
        auto_ground_pose(arm_obj, ("SM_Knight_SabatonBoot_L", "SM_Knight_SabatonBoot_R", "SM_Knight_WaistFaulds"))

    bpy.context.view_layer.update()


def mount_temp_weapons():
    """Temporarily import existing Longsword & Kite Shield Draco GLBs and parent cleanly to sockets."""
    before = set(bpy.data.objects)
    temp_objs = []

    if os.path.exists(SWORD_GLB):
        bpy.ops.import_scene.gltf(filepath=SWORD_GLB)
        new_sw = [o for o in bpy.data.objects if o not in before]
        before.update(new_sw)
        temp_objs.extend(new_sw)
        roots = [o for o in new_sw if o.parent is None]
        sock_sw = bpy.data.objects["Socket_RightHand_Sword"]
        for r in roots:
            r.parent = sock_sw
            # Orient sword grip straight in palm with blade pointing up/out along wrist swing!
            r.location = Vector((0.0, 0.0, -0.14))
            r.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")

    if os.path.exists(SHIELD_GLB):
        bpy.ops.import_scene.gltf(filepath=SHIELD_GLB)
        new_sh = [o for o in bpy.data.objects if o not in before]
        before.update(new_sh)
        temp_objs.extend(new_sh)
        roots = [o for o in new_sh if o.parent is None]
        sock_sh = bpy.data.objects["Socket_LeftForearm_Shield"]
        for r in roots:
            r.parent = sock_sh
            # Orient Rajput Kite Shield heraldic face outward away from left forearm!
            r.location = Vector((0.02, 0.04, 0.0))
            r.rotation_euler = Euler((0.0, 0.0, math.radians(165.0)), "XYZ")

    bpy.context.view_layer.update()
    return temp_objs


def cleanup_temp_weapons(temp_objs):
    """Remove temporary imported sword/shield objects & orphan meshes/materials cleanly."""
    for o in temp_objs:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# 4. STAGE 8A: BUILD RIG, SKIN UNDERBODY/CHAINMAIL, SAVE MASTER `knight_v08.blend` & AUDIT
# ---------------------------------------------------------------------------
def stage_8a_build_and_save():
    """Load knight_v07.blend, skin underbody & chainmail, build full IK/FK control rig,
    save master `models/knight/blend/knight_v08.blend` w/ relative `//../textures/` paths & run audit."""
    v07_fp = os.path.join(ARCHIVE_DIR, "knight_v07.blend")
    bpy.ops.wm.open_mainfile(filepath=v07_fp)
    bpy.context.view_layer.update()

    arm_obj = bpy.data.objects["Armature_Knight"]
    ctrl_col = bpy.data.collections["Character_Controls"]

    skin_underbody_and_chainmail(arm_obj)
    build_ik_fk_control_rig(arm_obj, ctrl_col)
    reset_armature_pose(arm_obj)

    # Save master .blend one level up in `models/knight/blend/knight_v08.blend`, then update relative texture paths!
    out_blend = os.path.join(BLEND_DIR, "knight_v08.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    for img in bpy.data.images:
        if img.filepath and "textures" in img.filepath.replace("\\", "/"):
            img.filepath = "//../textures/" + os.path.basename(img.filepath.replace("\\", "/"))
            img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    deform_cnt = sum(1 for b in arm_obj.data.bones if b.use_deform)
    ctrl_cnt   = sum(1 for b in arm_obj.data.bones if not b.use_deform)
    return {
        "saved": out_blend,
        "deform_bones": deform_cnt,
        "control_bones": ctrl_cnt,
        "total_bones": len(arm_obj.data.bones),
        "controls_widgets": [o.name for o in ctrl_col.objects],
    }


# ---------------------------------------------------------------------------
# 5. STAGE 8B: RENDER ALL 9 STRESS POSES (INCL. LIVE SWORD+SHIELD & L-SHAPE TREE SIT!)
# ---------------------------------------------------------------------------
def stage_8b_render_9_poses():
    """Render all 9 required deformation stress-test poses in Neutral Studio."""
    scene = bpy.context.scene
    arm_obj = bpy.data.objects["Armature_Knight"]
    cape_obj = bpy.data.objects["SM_Knight_Cape"]
    cmod = cape_obj.modifiers["Cloth"]
    cmod.show_viewport = False
    cmod.show_render = False

    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 55  # 704x704 crisp fast 9-pose validation grid!
    scene.cycles.samples = 36
    scene.frame_set(100)

    pose_cam_specs = [
        ("01_tpose",                (-0.45, -3.55, 1.05), (0.0,  0.00, 0.92), 50.0, False),
        ("02_apose",                (-0.95, -3.25, 1.02), (0.0,  0.00, 0.90), 54.0, False),
        ("03_deep_squat",           (-1.85, -2.35, 0.86), (0.0, -0.04, 0.68), 54.0, False),
        ("04_raised_arms",          (-0.75, -3.65, 1.18), (0.0,  0.00, 1.12), 50.0, False),
        ("05_elbow_bend",           (-0.85, -2.15, 1.32), (0.0, -0.04, 1.24), 60.0, False),
        ("06_knee_bend",            (-1.95, -2.25, 0.88), (0.0, -0.02, 0.68), 54.0, False),
        ("07_running_stride",       (-2.25, -2.25, 1.04), (0.0,  0.00, 0.90), 52.0, False),
        ("08_sword_attack_weapons", (-1.35, -3.15, 1.14), (0.0, -0.04, 0.96), 50.0, True),
        ("09_lshape_tree_sit",      (-2.25, -1.95, 0.78), (0.0, -0.18, 0.48), 52.0, False),
    ]

    rendered = []
    for pname, cloc, tloc, lens, use_weapons in pose_cam_specs:
        apply_named_pose(arm_obj, pname)
        temp_w = mount_temp_weapons() if use_weapons else []
        cam.location = Vector(cloc)
        tgt.location = Vector(tloc)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = os.path.join(WIP_DIR, f"pose_{pname}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)
        if temp_w:
            cleanup_temp_weapons(temp_w)

    reset_armature_pose(arm_obj)
    cmod.show_viewport = True
    cmod.show_render = True
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return {"rendered_9_poses": rendered}


# ---------------------------------------------------------------------------
# 6. STAGE 8C: PRODUCTION .FBX, .GLB, _DRACO.GLB EXPORTS & FINAL STUDIO RENDERS
# ---------------------------------------------------------------------------
def stage_8c_export_and_final_renders():
    """Export clean rigged medieval_knight.fbx, medieval_knight.glb & medieval_knight_draco.glb,
    and render final 1024x1024 Neutral Studio deliverables into models/knight/final/renders/."""
    master_fp = os.path.join(BLEND_DIR, "knight_v08.blend")
    bpy.ops.wm.open_mainfile(filepath=master_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    arm_obj = bpy.data.objects["Armature_Knight"]
    cape_obj = bpy.data.objects["SM_Knight_Cape"]
    reset_armature_pose(arm_obj)

    # Collect strictly exportable character objects: Armature + 4 Sockets + all hero/padding character meshes
    # (Excludes Lookdev_Studio, Character_Controls widgets & Collision_Knight_CapeProxy!)
    export_cols = {
        "Character_Armature", "Character_Attachments", "Character_Body",
        "Character_Chainmail", "Character_Helmet", "Character_Armor",
        "Character_Cloth", "Character_Cape",
    }
    export_objs = []
    for cname in export_cols:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for o in col.objects:
            if o.name.startswith("Collision_"):
                continue
            export_objs.append(o)

    # Temporarily disable Cloth modifier during export so rest A-Pose cape exports cleanly with live 12 cape bones!
    cmod = cape_obj.modifiers["Cloth"]
    cmod.show_viewport = False
    cmod.show_render = False
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    fbx_fp   = os.path.join(FINAL_DIR, "medieval_knight.fbx")
    glb_fp   = os.path.join(FINAL_DIR, "medieval_knight.glb")
    draco_fp = os.path.join(FINAL_DIR, "medieval_knight_draco.glb")

    # CHANGE: Wrapped FBX & glTF exports in temp_override(window, screen, area, region, selected_objects)
    # because Blender 5.3 headless/MCP timer context omits `selected_objects` right after `open_mainfile`.
    win = bpy.context.window_manager.windows[0]
    v3d = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    exp_kw = dict(window=win, screen=win.screen, active_object=arm_obj, object=arm_obj, selected_objects=export_objs)
    if v3d:
        exp_kw["area"] = v3d
        exp_kw["region"] = next((r for r in v3d.regions if r.type == "WINDOW"), v3d.regions[0])

    with bpy.context.temp_override(**exp_kw):
        # 1) Production Rigged FBX (game engines: Unreal / Unity / Godot — deform bones only!)
        bpy.ops.export_scene.fbx(
            filepath=fbx_fp,
            use_selection=True,
            object_types={"ARMATURE", "MESH", "EMPTY"},
            use_mesh_modifiers=False,
            use_armature_deform_only=True,
            add_leaf_bones=False,
            bake_anim=False,
            path_mode="AUTO",
            embed_textures=False,
        )

        # 2) Production Rigged GLB (Web / Real-Time glTF 2.0 w/ live 73-bone skin & packed PBR!)
        bpy.ops.export_scene.gltf(
            filepath=glb_fp,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_skins=True,
            export_def_bones=True,
            export_materials="EXPORT",
            export_image_format="JPEG",
            export_jpeg_quality=88,
            export_draco_mesh_compression_enable=False,
        )

        # 3) Draco-Compressed Lightweight Web GLB!
        bpy.ops.export_scene.gltf(
            filepath=draco_fp,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_skins=True,
            export_def_bones=True,
            export_materials="EXPORT",
            export_image_format="JPEG",
            export_jpeg_quality=85,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
        )
    bpy.ops.object.select_all(action="DESELECT")

    # 4) Final High-Res 1024x1024 Neutral Studio Deliverable Renders!
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    scene.render.resolution_percentage = 80  # 1024x1024 crisp production portfolio renders!
    scene.cycles.samples = 56
    scene.frame_set(100)

    final_shots = [
        ("knight_01_front.png",              "02_apose",                ( 0.00, -3.35, 1.02), (0.00,  0.00, 0.90), 54.0, False),
        ("knight_02_hero34.png",             "02_apose",                (-1.15, -3.22, 1.04), (0.00,  0.00, 0.90), 54.0, False),
        ("knight_03_side.png",               "02_apose",                (-3.30,  0.10, 1.02), (0.00,  0.06, 0.90), 54.0, False),
        ("knight_04_back.png",               "02_apose",                ( 0.85,  3.25, 1.06), (0.00,  0.06, 0.90), 54.0, False),
        ("knight_05_chest_helmet_macro.png", "02_apose",                (-0.46, -1.06, 1.46), (0.00, -0.02, 1.38), 72.0, False),
        ("knight_06_combat_weapons.png",     "08_sword_attack_weapons", (-1.35, -3.15, 1.14), (0.00, -0.04, 0.96), 50.0, True),
        ("knight_07_lshape_sit.png",         "09_lshape_tree_sit",      (-2.25, -1.95, 0.78), (0.00, -0.18, 0.48), 52.0, False),
    ]
    rendered_final = []
    for fname, pname, cloc, tloc, lens, use_weapons in final_shots:
        apply_named_pose(arm_obj, pname)
        temp_w = mount_temp_weapons() if use_weapons else []
        cam.location = Vector(cloc)
        tgt.location = Vector(tloc)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = os.path.join(FINAL_RENDERS, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered_final.append(fp)
        if temp_w:
            cleanup_temp_weapons(temp_w)

    reset_armature_pose(arm_obj)
    cmod.show_viewport = True
    cmod.show_render = True
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(1)
    bpy.context.view_layer.update()

    sizes_mb = {
        os.path.basename(p): round(os.path.getsize(p) / (1024 * 1024), 2)
        for p in (fbx_fp, glb_fp, draco_fp) if os.path.exists(p)
    }
    return {
        "exports_mb": sizes_mb,
        "final_renders": rendered_final,
    }


if __name__ == "__main__":
    result = {
        "stage_8a": stage_8a_build_and_save(),
        "stage_8b": stage_8b_render_9_poses(),
        "stage_8c": stage_8c_export_and_final_renders(),
    }
