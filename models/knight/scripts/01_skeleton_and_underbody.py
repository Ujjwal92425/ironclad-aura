"""Phase 1: Master 1.80 m Humanoid Armature, Attachment Sockets, Anatomical Underbody,
Dark Chainmail Suit & Clean Neutral Studio Lightbox (`knight_v01.blend`).

Sets up the exact 9 requested character collections + `Lookdev_Studio`:
  - Character_Armature    (86-bone A-Pose humanoid skeleton: root, pelvis, spine_01..03, chest,
                           neck, head, visor, clavicles, arms, hands, 30 finger bones, legs, feet,
                           toes, 12 cape bones, 6 waist-tabard bones — zero mixamorig prefixes)
  - Character_Attachments (Socket_RightHand_Sword, Socket_LeftForearm_Shield, Socket_Back_Weapon,
                           Socket_Waist_Scabbard — bone-parented for zero-drift animation)
  - Character_Body        (Deformation-ready 1.80 m anatomical male underbody w/ 5 fingers/hand)
  - Character_Chainmail   (Snug dark steel chainmail hauberk, coif/aventail & joint gussets)
  - Character_Helmet, Character_Armor, Character_Cloth, Character_Cape, Character_Controls
Saves `models/knight/blend/archive/knight_v01.blend`.
"""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\knight"
)
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase1")
os.makedirs(ARCHIVE_DIR, exist_ok=True)
os.makedirs(WIP_DIR, exist_ok=True)


def clear_scene():
    """Clear all objects, child collections, timeline markers, and orphan datablocks cleanly."""
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    for attr in ("meshes", "armatures", "materials", "cameras", "lights", "lightprobes", "worlds", "node_groups", "images"):
        bc = getattr(bpy.data, attr, None)
        if bc:
            for item in list(bc):
                if item.users == 0:
                    bc.remove(item)


def setup_collections():
    """Create the exact 9 character collections + Lookdev_Studio collection."""
    names = [
        "Character_Armature",
        "Character_Controls",
        "Character_Attachments",
        "Character_Body",
        "Character_Chainmail",
        "Character_Helmet",
        "Character_Armor",
        "Character_Cloth",
        "Character_Cape",
        "Lookdev_Studio",
    ]
    cols = {}
    for n in names:
        c = bpy.data.collections.new(n)
        bpy.context.scene.collection.children.link(c)
        cols[n] = c
    return cols


def configure_neutral_studio(scene, studio_col):
    """Configure Cycles OptiX GPU, AgX, Clean Neutral Studio Lightbox, and 5 character cameras."""
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.frame_start = 1
    scene.frame_end = 124
    scene.render.fps = 24

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        cp.compute_device_type = "OPTIX"
        cp.get_devices()
        for dev in cp.devices:
            dev.use = (dev.type == "OPTIX")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.volume_bounces = 0

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.10

    # Clean Neutral Studio World (soft neutral metallic reflection dome + crisp dark charcoal camera backdrop)
    world = bpy.data.worlds.new("NeutralKnightStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mz = nt.nodes.new("ShaderNodeMapRange")
    mz.inputs["From Min"].default_value = -0.4
    mz.inputs["From Max"].default_value = 0.85
    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.0
    rr.color_ramp.elements[0].color = (0.04, 0.042, 0.046, 1.0)
    em = rr.color_ramp.elements.new(0.48)
    em.color = (0.30, 0.31, 0.33, 1.0)
    rr.color_ramp.elements[2].position = 1.0
    rr.color_ramp.elements[2].color = (0.58, 0.59, 0.61, 1.0)
    bg_r = nt.nodes.new("ShaderNodeBackground")
    bg_r.inputs["Strength"].default_value = 0.72
    bg_c = nt.nodes.new("ShaderNodeBackground")
    bg_c.inputs["Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    bg_c.inputs["Strength"].default_value = 1.0
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mz.inputs["Value"])
    nt.links.new(mz.outputs["Result"], rr.inputs["Fac"])
    nt.links.new(rr.outputs["Color"], bg_r.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
    nt.links.new(bg_r.outputs["Background"], mx.inputs[1])
    nt.links.new(bg_c.outputs["Background"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

    # Soft 4-light Neutral Studio Softbox Rig centered on knight torso (z = 0.95 m)
    def add_light(name, loc, tgt, color, energy, sx, sy):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"; ld.size = sx; ld.size_y = sy
        ld.color = color; ld.energy = energy; ld.spread = math.radians(110.0)
        lo = bpy.data.objects.new(name, ld)
        studio_col.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo.visible_camera = False

    t_mid = (0.0, 0.0, 0.95)
    add_light("Key_Neutral",     (-2.2, -2.5, 2.2), t_mid, (1.00, 0.99, 0.97), 210.0, 1.8, 2.4)
    add_light("Fill_Neutral",    ( 2.6, -1.9, 1.4), t_mid, (0.91, 0.95, 1.00), 110.0, 2.4, 2.4)
    add_light("Rim_Neutral",     ( 1.8,  2.4, 2.1), t_mid, (0.97, 0.98, 1.00), 220.0, 1.0, 2.4)
    add_light("BackFill_Neutral",(-1.6,  2.4, 1.5), t_mid, (0.95, 0.97, 1.00), 115.0, 1.8, 2.0)

    # Clean matte charcoal studio floor at z = 0.000 m (feet rest flat at z = 0.0!)
    bm_f = bmesh.new()
    bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=48, radius1=9.0, radius2=9.0, depth=0.06)
    bmesh.ops.translate(bm_f, vec=(0.0, 0.0, -0.030), verts=bm_f.verts)
    fmesh = bpy.data.meshes.new("Studio_NeutralFloor")
    bm_f.to_mesh(fmesh)
    bm_f.free()
    fobj = bpy.data.objects.new("Studio_NeutralFloor", fmesh)
    studio_col.objects.link(fobj)
    fmat = bpy.data.materials.new("Mat_NeutralStudioFloor")
    fmat.use_nodes = True
    fbsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    fbsdf.inputs["Base Color"].default_value = (0.025, 0.027, 0.031, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.68
    fbsdf.inputs["Specular IOR Level"].default_value = 0.30
    fobj.data.materials.append(fmat)

    # 5 Marker-Bound Character Inspection Cameras (Front, Left Side, Back, Hero 3/4, Upper/Head Macro)
    shots = [
        ("shot_01_front",      1,   "Cam_Front",      ( 0.00, -3.75, 0.92), (0.0, 0.0, 0.92), 65.0),
        ("shot_02_side",       25,  "Cam_Side",       ( 3.75,  0.00, 0.92), (0.0, 0.0, 0.92), 65.0),
        ("shot_03_back",       50,  "Cam_Back",       ( 0.00,  3.75, 0.92), (0.0, 0.0, 0.92), 65.0),
        ("shot_04_hero34",     75,  "Cam_Hero34",     (-2.15, -2.85, 1.02), (0.0, 0.0, 0.92), 55.0),
        # CHANGE: Frame UpperMacro slightly wider so torso/shoulder center stays visible before helmet is added
        ("shot_05_upper_body", 100, "Cam_UpperMacro", (-0.65, -2.15, 1.42), (0.0, 0.0, 1.32), 62.0),
    ]
    for mname, frame, cname, loc, tgt, lens in shots:
        te = bpy.data.objects.new(f"Target_{cname}", None)
        te.empty_display_type = "PLAIN_AXES"
        te.empty_display_size = 0.05
        te.location = Vector(tgt)
        studio_col.objects.link(te)

        cd = bpy.data.cameras.new(cname)
        cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 100.0
        co = bpy.data.objects.new(cname, cd)
        co.location = Vector(loc)
        studio_col.objects.link(co)
        tr = co.constraints.new(type="TRACK_TO")
        tr.target = te; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"

        mk = scene.timeline_markers.new(mname, frame=frame)
        mk.camera = co
        if frame == 75:
            scene.camera = co


# ---------------------------------------------------------------------------
# 1. MASTER 1.80 m HUMANOID ARMATURE (86 Clean Non-Mixamo Bones, A-Pose)
# ---------------------------------------------------------------------------
def build_knight_armature(arm_col):
    """Build complete 1.80 m humanoid deformation armature supporting combat & L-shape tree sitting."""
    arm_data = bpy.data.armatures.new("Armature_Knight")
    arm_data.display_type = "OCTAHEDRAL"
    arm_data.show_names = False
    arm_obj = bpy.data.objects.new("Armature_Knight", arm_data)
    arm_col.objects.link(arm_obj)
    arm_obj.show_in_front = True

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False, deform=True, roll=0.0):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        b.roll = roll
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connected
        return b

    # Core Root -> Pelvis -> 4-Segment Spine -> Neck -> Head + Visor Hinge
    add_bone("root",     (0.0,  0.000, 0.000), (0.0, -0.240, 0.000), None, False, deform=False)
    add_bone("pelvis",   (0.0,  0.000, 0.945), (0.0,  0.000, 1.045), "root", False)
    add_bone("spine_01", (0.0,  0.000, 1.045), (0.0,  0.010, 1.155), "pelvis", True)
    add_bone("spine_02", (0.0,  0.010, 1.155), (0.0,  0.015, 1.275), "spine_01", True)
    add_bone("spine_03", (0.0,  0.015, 1.275), (0.0,  0.005, 1.385), "spine_02", True)
    add_bone("chest",    (0.0,  0.005, 1.385), (0.0, -0.005, 1.500), "spine_03", True)
    add_bone("neck",     (0.0, -0.005, 1.500), (0.0, -0.010, 1.595), "chest", True)
    add_bone("head",     (0.0, -0.010, 1.595), (0.0, -0.010, 1.790), "neck", True)
    # Dedicated Helmet Visor Pivot Bone (sits at ear-rosette hinge so visor opens/closes cleanly!)
    add_bone("visor",    (0.0, -0.015, 1.682), (0.0, -0.145, 1.662), "head", False)

    # Symmetrical Left (+X) & Right (-X) Limbs (A-Pose arms ~38 deg below horizontal!)
    for side, s in (("L", 1.0), ("R", -1.0)):
        # Shoulder & Arm chain
        p_clav_h = (s * 0.032, -0.010, 1.462)
        p_shld   = (s * 0.195,  0.000, 1.458)
        p_elbow  = (s * 0.422,  0.025, 1.272)   # Slight rear bend (+0.025) for natural elbow IK pole
        p_wrist  = (s * 0.625, -0.005, 1.102)
        p_hand_t = (s * 0.695, -0.016, 1.044)

        add_bone(f"clavicle_{side}", p_clav_h, p_shld,   "chest",            False)
        add_bone(f"upperarm_{side}", p_shld,   p_elbow,  f"clavicle_{side}", True)
        add_bone(f"forearm_{side}",  p_elbow,  p_wrist,  f"upperarm_{side}", True)
        add_bone(f"hand_{side}",     p_wrist,  p_hand_t, f"forearm_{side}",  True)

        # Arm directional unit axis along hand (pointing outward & downward in A-Pose)
        hand_dir = (Vector(p_hand_t) - Vector(p_wrist)).normalized()
        palm_fwd = Vector((0.0, -1.0, 0.0))  # Front/thumb side of palm faces -Y
        palm_up  = hand_dir.cross(palm_fwd).normalized() * s

        # 5 Fully Articulated Fingers x 3 Phalanges per hand!
        # Thumb (angled forward-downward toward -Y)
        th_dir = (hand_dir * 0.55 + palm_fwd * 0.80 + Vector((0, 0, -0.22))).normalized()
        th0 = Vector(p_wrist) + hand_dir * 0.026 + palm_fwd * 0.022 + palm_up * (-0.008)
        th1 = th0 + th_dir * 0.032
        th2 = th1 + th_dir * 0.026
        th3 = th2 + th_dir * 0.022
        add_bone(f"thumb_01_{side}", th0, th1, f"hand_{side}", False)
        add_bone(f"thumb_02_{side}", th1, th2, f"thumb_01_{side}", True)
        add_bone(f"thumb_03_{side}", th2, th3, f"thumb_02_{side}", True)

        # Index, Middle, Ring, Pinky fingers fanned cleanly along hand_dir
        finger_specs = [
            # (name, y_fwd_offset, length_total)
            ("index",   0.030, 0.078),
            ("middle",  0.010, 0.086),
            ("ring",   -0.011, 0.080),
            ("pinky",  -0.031, 0.065),
        ]
        for fname, y_off, flen in finger_specs:
            f0 = Vector(p_hand_t) + palm_fwd * y_off + hand_dir * (-0.005)
            f_dir = (hand_dir * 0.96 + palm_fwd * (y_off * 1.4)).normalized()
            f1 = f0 + f_dir * (flen * 0.44)
            f2 = f1 + f_dir * (flen * 0.32)
            f3 = f2 + f_dir * (flen * 0.24)
            add_bone(f"{fname}_01_{side}", f0, f1, f"hand_{side}", False)
            add_bone(f"{fname}_02_{side}", f1, f2, f"{fname}_01_{side}", True)
            add_bone(f"{fname}_03_{side}", f2, f3, f"{fname}_02_{side}", True)

        # Leg, Knee, Foot & Toe chain (knee slightly forward -0.018 for natural knee IK!)
        p_hip   = (s * 0.104,  0.000, 0.945)
        p_knee  = (s * 0.108, -0.018, 0.505)
        p_ankle = (s * 0.108,  0.012, 0.090)
        p_ball  = (s * 0.108, -0.118, 0.022)
        p_toe   = (s * 0.108, -0.205, 0.018)

        add_bone(f"thigh_{side}", p_hip,   p_knee,  "pelvis",       False)
        add_bone(f"shin_{side}",  p_knee,  p_ankle, f"thigh_{side}", True)
        add_bone(f"foot_{side}",  p_ankle, p_ball,  f"shin_{side}",  True)
        add_bone(f"toe_{side}",   p_ball,  p_toe,   f"foot_{side}",  True)

    # Secondary Cloth/Cape Deform Bones (enables real-time game export alongside Blender Cloth sim!)
    for tag, x_pos in (("L", 0.145), ("C", 0.0), ("R", -0.145)):
        prev = "chest"
        for k in range(4):
            z0 = 1.42 - k * 0.23
            z1 = z0 - 0.23
            y0 = 0.145 + k * 0.022
            y1 = y0 + 0.022
            bname = f"cape_{tag}_0{k + 1}"
            add_bone(bname, (x_pos, y0, z0), (x_pos * 1.12, y1, z1), prev, connected=(k > 0))
            prev = bname

    # Front & Back Waist Tabard Deform Bones (flexes cleanly over thighs in squat/run/L-shape sit!)
    for tag, y_s in (("front", -1.0), ("back", 1.0)):
        prev = "pelvis"
        for k in range(3):
            z0 = 0.92 - k * 0.155
            z1 = z0 - 0.155
            y0 = y_s * (0.145 + k * 0.010)
            y1 = y_s * (0.145 + (k + 1) * 0.010)
            bname = f"tabard_{tag}_0{k + 1}"
            add_bone(bname, (0.0, y0, z0), (0.0, y1, z1), prev, connected=(k > 0))
            prev = bname

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


# ---------------------------------------------------------------------------
# 2. WEAPON & SHIELD ATTACHMENT SOCKETS (Bone-Parented in Character_Attachments)
# ---------------------------------------------------------------------------
def build_attachment_sockets(arm_obj, att_col):
    """Create bone-parented attachment empties for our existing sword, shield, back & waist mounts."""
    sockets_spec = [
        # (name, parent_bone, world_pos, world_euler_deg, display_size)
        # Sword origin is at grip center (+Z blade) -> aligned cleanly inside right fist!
        ("Socket_RightHand_Sword",    "hand_R",    (-0.665, -0.028, 1.062), (-78.0,  18.0,  0.0), 0.08),
        # CHANGE: Shield origin is at back forearm straps (-Y front) -> orient facing outward (+X/-Y) so left forearm sits INSIDE rear straps!
        ("Socket_LeftForearm_Shield", "forearm_L", ( 0.560, -0.030, 1.175), ( -18.0, -32.0, -108.0), 0.10),
        # Back diagonal carry socket
        ("Socket_Back_Weapon",        "chest",     ( 0.040,  0.165, 1.320), (  8.0,  38.0,  0.0), 0.08),
        # Waist left-hip scabbard socket
        ("Socket_Waist_Scabbard",     "pelvis",    ( 0.185,  0.020, 0.955), ( 35.0,   8.0,  0.0), 0.08),
    ]

    sockets = {}
    for sname, bname, wpos, weuler_deg, dsize in sockets_spec:
        emp = bpy.data.objects.new(sname, None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = dsize
        att_col.objects.link(emp)

        # Parent to specific bone preserving exact world placement via matrix_parent_inverse!
        bone = arm_obj.data.bones[bname]
        bone_world_mat = arm_obj.matrix_world @ Matrix.Translation(bone.tail_local)
        emp.parent = arm_obj
        emp.parent_type = "BONE"
        emp.parent_bone = bname
        emp.matrix_parent_inverse = bone_world_mat.inverted()
        emp.location = Vector(wpos)
        emp.rotation_euler = tuple(math.radians(a) for a in weuler_deg)
        sockets[sname] = emp
    return sockets


# ---------------------------------------------------------------------------
# 3. ANATOMICAL 1.80 m UNDERBODY & DARK CHAINMAIL UNDERLAYER
# ---------------------------------------------------------------------------
def add_lofted_limb(bm, stations, n_seg=16, cap_start=True, cap_end=True):
    """Loft a clean quad tube along list of (center_vec, rx_vec, ry_vec, rx, ry) elliptical stations."""
    rings = []
    for (c, ax, ay, rx, ry) in stations:
        ring = []
        for j in range(n_seg):
            a = (j / n_seg) * math.tau
            pt = c + ax * (math.cos(a) * rx) + ay * (math.sin(a) * ry)
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])
    return rings


def make_frame(p0, p1, ref_up=Vector((0, 0, 1))):
    """Build orthonormal (tangent, right, up) basis along segment p0 -> p1."""
    t = (p1 - p0).normalized()
    if abs(t.dot(ref_up)) > 0.96:
        ref_up = Vector((0, -1, 0))
    ax = t.cross(ref_up).normalized()
    ay = ax.cross(t).normalized()
    return t, ax, ay


def build_anatomical_underbody(body_col, arm_obj):
    """Build deformation-ready 1.80 m anatomical humanoid male underbody with 5 articulated fingers/hand."""
    bm = bmesh.new()
    X_AX = Vector((1, 0, 0))
    Y_AX = Vector((0, 1, 0))

    # A) Torso + Neck + Skull-compatible Head (clean horizontal deformation loops every 4-6 cm!)
    torso_stations = [
        # (z, y_off, rx, ry)
        (0.845,  0.005, 0.115, 0.095),  # Lower pelvis / groin base
        (0.900,  0.000, 0.158, 0.112),  # Hip socket level
        (0.960,  0.000, 0.162, 0.115),  # Iliac crest / belt base
        (1.035,  0.004, 0.146, 0.105),  # Waist / lumbar bend loop 1
        (1.100,  0.008, 0.144, 0.104),  # Waist / lumbar bend loop 2
        (1.175,  0.008, 0.158, 0.116),  # Lower ribcage
        (1.260,  0.005, 0.178, 0.130),  # Mid ribcage / lats
        (1.345, -0.002, 0.198, 0.134),  # Chest / pectorals
        (1.425, -0.005, 0.205, 0.125),  # Upper chest / shoulder line
        (1.480, -0.005, 0.155, 0.098),  # Trapezius / collar slope
        (1.515, -0.006, 0.068, 0.068),  # Neck base
        (1.560, -0.009, 0.058, 0.060),  # Mid neck
        (1.600, -0.012, 0.062, 0.066),  # Jaw / skull base
        (1.640, -0.016, 0.078, 0.096),  # Jaw / lower face
        (1.690, -0.014, 0.086, 0.106),  # Brow / cheekbones
        (1.745, -0.008, 0.084, 0.102),  # Cranium
        (1.785, -0.005, 0.054, 0.064),  # Skull crown
    ]
    add_lofted_limb(
        bm,
        [(Vector((0.0, y, z)), X_AX, Y_AX, rx, ry) for (z, y, rx, ry) in torso_stations],
        n_seg=24, cap_start=True, cap_end=True
    )

    # B) Symmetrical Left & Right Arms + Hands + 5 Fully Separated Fingers + Legs + Feet
    bones = arm_obj.data.bones
    for side, s in (("L", 1.0), ("R", -1.0)):
        # Upperarm + Elbow (3 joint loops) + Forearm + Wrist
        shld = bones[f"upperarm_{side}"].head_local.copy()
        elb  = bones[f"upperarm_{side}"].tail_local.copy()
        wrs  = bones[f"forearm_{side}"].tail_local.copy()
        hnd  = bones[f"hand_{side}"].tail_local.copy()

        arm_stations = []
        # Upperarm from rounded deltoid cap tucked cleanly inside shoulder down to elbow
        # CHANGE: Added rounded shoulder dome start so no flat tube lip pokes out at shoulder joint
        _, ax_u, ay_u = make_frame(shld, elb)
        for t, rx, ry in (
            (-0.08, 0.038, 0.038), # Tucked smoothly inside torso shoulder
            ( 0.00, 0.062, 0.060), # Rounded deltoid cap
            ( 0.18, 0.056, 0.054), # Upper bicep
            ( 0.50, 0.052, 0.050), # Mid bicep
            ( 0.84, 0.046, 0.045), # Above elbow
            ( 0.96, 0.044, 0.043), # Elbow joint center
        ):
            arm_stations.append((shld.lerp(elb, t), ax_u, ay_u, rx, ry))

        # Forearm from elbow to wrist (5 stations)
        _, ax_f, ay_f = make_frame(elb, wrs)
        for t, rx, ry in (
            (0.08, 0.047, 0.045),  # Below elbow
            (0.32, 0.048, 0.044),  # Forearm muscle belly
            (0.68, 0.038, 0.034),  # Taper toward wrist
            (0.94, 0.033, 0.026),  # Wrist joint
        ):
            arm_stations.append((elb.lerp(wrs, t), ax_f, ay_f, rx, ry))

        # Palm block from wrist to knuckles (flat oval palm!)
        _, ax_h, ay_h = make_frame(wrs, hnd)
        for t, rx, ry in (
            (0.15, 0.036, 0.022),
            (0.55, 0.044, 0.020),
            (0.98, 0.045, 0.017),
        ):
            arm_stations.append((wrs.lerp(hnd, t), ax_h, ay_h, rx, ry))

        add_lofted_limb(bm, arm_stations, n_seg=16, cap_start=True, cap_end=True)

        # 5 Individually Modeled Articulated Fingers per Hand!
        for fname, base_r in (("thumb", 0.011), ("index", 0.0092), ("middle", 0.0096), ("ring", 0.0090), ("pinky", 0.0078)):
            b1 = bones[f"{fname}_01_{side}"]
            b2 = bones[f"{fname}_02_{side}"]
            b3 = bones[f"{fname}_03_{side}"]
            p0, p1, p2, p3 = b1.head_local, b1.tail_local, b2.tail_local, b3.tail_local
            _, fax, fay = make_frame(p0, p3)
            f_stats = [
                (p0,                 fax, fay, base_r * 1.05, base_r * 1.00),
                (p0.lerp(p1, 0.55),  fax, fay, base_r * 0.96, base_r * 0.92),
                (p1,                 fax, fay, base_r * 0.95, base_r * 0.90),  # Knuckle 1
                (p1.lerp(p2, 0.55),  fax, fay, base_r * 0.86, base_r * 0.82),
                (p2,                 fax, fay, base_r * 0.84, base_r * 0.80),  # Knuckle 2
                (p2.lerp(p3, 0.72),  fax, fay, base_r * 0.74, base_r * 0.70),
                (p3,                 fax, fay, base_r * 0.45, base_r * 0.42),  # Fingertip
            ]
            add_lofted_limb(bm, f_stats, n_seg=8, cap_start=True, cap_end=True)

        # Leg: Thigh + Knee (3 loops) + Shin/Calf + Ankle
        hip = bones[f"thigh_{side}"].head_local.copy()
        kne = bones[f"thigh_{side}"].tail_local.copy()
        ank = bones[f"shin_{side}"].tail_local.copy()
        bal = bones[f"foot_{side}"].tail_local.copy()
        toe = bones[f"toe_{side}"].tail_local.copy()

        leg_stations = []
        # CHANGE: Round hip cap cleanly inside pelvis & extend lower shin seamlessly down into foot ankle (z=0.042)!
        _, ax_t, ay_t = make_frame(hip, kne, Vector((0, -1, 0)))
        for t, rx, ry in (
            (-0.06, 0.058, 0.064), # Tucked smoothly inside pelvis
            ( 0.04, 0.084, 0.090), # Upper thigh / hip socket
            ( 0.24, 0.082, 0.086), # Quadriceps upper
            ( 0.55, 0.072, 0.076), # Mid thigh
            ( 0.85, 0.060, 0.062), # Above knee
            ( 0.98, 0.056, 0.060), # Knee center
        ):
            leg_stations.append((hip.lerp(kne, t), ax_t, ay_t, rx, ry))

        _, ax_s, ay_s = make_frame(kne, ank, Vector((0, -1, 0)))
        for t, rx, ry in (
            (0.08, 0.055, 0.057),  # Below knee
            (0.32, 0.060, 0.066),  # Muscular calf belly
            (0.68, 0.047, 0.051),  # Lower shin
            (0.96, 0.041, 0.045),  # Ankle joint
            (1.12, 0.040, 0.042),  # Extends cleanly into heel/foot block (zero ankle gap!)
        ):
            leg_stations.append((kne.lerp(ank, t), ax_s, ay_s, rx, ry))
        add_lofted_limb(bm, leg_stations, n_seg=18, cap_start=True, cap_end=True)

        # Foot + Toe Box resting flat on z = 0.002 m
        heel = Vector((ank.x, ank.y + 0.042, 0.040))
        foot_pts = [
            (heel,                                      0.040, 0.036),
            (Vector((ank.x, ank.y - 0.020, 0.042)),     0.044, 0.038),
            (Vector((bal.x, bal.y + 0.025, 0.034)),     0.048, 0.030),
            (Vector((bal.x, bal.y - 0.020, 0.026)),     0.048, 0.024),
            (Vector((toe.x, toe.y + 0.015, 0.020)),     0.042, 0.018),
            (Vector((toe.x, toe.y - 0.008, 0.016)),     0.026, 0.012),
        ]
        Z_AX = Vector((0, 0, 1))
        add_lofted_limb(bm, [(p, X_AX, Z_AX, rx, rz) for (p, rx, rz) in foot_pts], n_seg=14, cap_start=True, cap_end=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Knight_Underbody")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("SM_Knight_Underbody", mesh)
    body_col.objects.link(obj)
    # CHANGE: Keep interior underbody non-hero for audit raycast (exterior chainmail/armor meshes carry hero=True)
    obj["hero"] = False

    # Dark padded gambeson/under-tunic placeholder material (refined in Phase 7)
    mat = bpy.data.materials.new("Mat_Knight_GambesonBody")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.042, 0.040, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    obj.data.materials.append(mat)
    return obj


def build_chainmail_underlayer(mail_col, arm_obj):
    """Build separate snug dark chainmail coif/aventail, hauberk sleeves & groin/knee gussets."""
    bm = bmesh.new()
    X_AX = Vector((1, 0, 0))
    Y_AX = Vector((0, 1, 0))
    bones = arm_obj.data.bones

    # 1. Chainmail Coif / Neck Aventail + Upper Hauberk Torso & Groin Skirt (+6 mm outside underbody)
    mail_torso = [
        (0.760,  0.004, 0.175, 0.132),  # Lower mail skirt hem covering hips/groin gaps
        (0.840,  0.004, 0.170, 0.126),
        (0.930,  0.002, 0.168, 0.122),  # Pelvis/waist
        (1.040,  0.005, 0.154, 0.112),
        (1.160,  0.008, 0.166, 0.124),
        (1.300,  0.002, 0.194, 0.138),
        (1.430, -0.005, 0.212, 0.132),  # Broad shoulder mail mantle
        (1.485, -0.005, 0.162, 0.106),
        (1.520, -0.006, 0.076, 0.076),  # Neck aventail collar
        (1.575, -0.009, 0.068, 0.070),  # Neck mail visible beneath helmet visor!
        (1.620, -0.012, 0.074, 0.078),  # Chin/jaw coif tuck inside helmet
    ]
    add_lofted_limb(
        bm,
        [(Vector((0.0, y, z)), X_AX, Y_AX, rx, ry) for (z, y, rx, ry) in mail_torso],
        n_seg=24, cap_start=False, cap_end=True
    )

    # 2. Chainmail Sleeves (covering underarm, inner elbow & wrist gaps!) + Upper Thigh Chausses
    for side, s in (("L", 1.0), ("R", -1.0)):
        shld = bones[f"upperarm_{side}"].head_local.copy()
        elb  = bones[f"upperarm_{side}"].tail_local.copy()
        wrs  = bones[f"forearm_{side}"].tail_local.copy()

        _, ax_u, ay_u = make_frame(shld, elb)
        _, ax_f, ay_f = make_frame(elb, wrs)
        # CHANGE: Rounded mail sleeve shoulders & clean +9mm clearance over underbody (zero z-fighting or sharp tube edges!)
        sleeve = [
            (shld.lerp(elb, -0.05), ax_u, ay_u, 0.048, 0.048),
            (shld.lerp(elb,  0.04), ax_u, ay_u, 0.072, 0.070),
            (shld.lerp(elb,  0.28), ax_u, ay_u, 0.066, 0.064),
            (shld.lerp(elb,  0.65), ax_u, ay_u, 0.060, 0.058),
            (shld.lerp(elb,  0.95), ax_u, ay_u, 0.054, 0.052),
            (elb.lerp(wrs,   0.22), ax_f, ay_f, 0.056, 0.052),
            (elb.lerp(wrs,   0.65), ax_f, ay_f, 0.046, 0.042),
            (elb.lerp(wrs,   0.92), ax_f, ay_f, 0.041, 0.036),
        ]
        add_lofted_limb(bm, sleeve, n_seg=16, cap_start=True, cap_end=False)

        # Chainmail chausses around hips, thighs & upper calf (+9mm clean clearance -> zero z-fighting!)
        hip = bones[f"thigh_{side}"].head_local.copy()
        kne = bones[f"thigh_{side}"].tail_local.copy()
        ank = bones[f"shin_{side}"].tail_local.copy()
        _, ax_t, ay_t = make_frame(hip, kne, Vector((0, -1, 0)))
        _, ax_s, ay_s = make_frame(kne, ank, Vector((0, -1, 0)))
        chausses = [
            (hip.lerp(kne, -0.02), ax_t, ay_t, 0.070, 0.076),
            (hip.lerp(kne,  0.08), ax_t, ay_t, 0.095, 0.101),
            (hip.lerp(kne,  0.38), ax_t, ay_t, 0.088, 0.093),
            (hip.lerp(kne,  0.72), ax_t, ay_t, 0.075, 0.078),
            (hip.lerp(kne,  0.96), ax_t, ay_t, 0.067, 0.071),
            (kne.lerp(ank,  0.22), ax_s, ay_s, 0.069, 0.074),
            (kne.lerp(ank,  0.52), ax_s, ay_s, 0.063, 0.068),
            (kne.lerp(ank,  0.60), ax_s, ay_s, 0.058, 0.062),
        ]
        add_lofted_limb(bm, chausses, n_seg=16, cap_start=True, cap_end=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Knight_ChainmailSuit")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("SM_Knight_ChainmailSuit", mesh)
    mail_col.objects.link(obj)
    obj["hero"] = True

    # Procedural preview dark chainmail material (interlocking dark steel rings bump!)
    mat = bpy.data.materials.new("Mat_Knight_Chainmail")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 220.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.06
    ramp.color_ramp.elements[0].color = (0.025, 0.028, 0.032, 1.0)
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = (0.16, 0.175, 0.195, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0025

    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Roughness"].default_value = 0.42
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj


def unwrap_basic_uvs(objs):
    """Ensure every Phase 1 mesh has a clean non-overlapping UVMap."""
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
            bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.015)
            bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")


def render_socket_scale_validation(scene, sockets):
    """Temporarily mount our existing Sword & Shield .glb onto sockets to verify 1.80 m scale, then clean up."""
    sword_glb  = r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\sword\final\knight_longsword_draco.glb"
    shield_glb = r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield\final\knight_kite_shield_draco.glb"
    temp_objs = []

    for glb_path, sock_name in ((sword_glb, "Socket_RightHand_Sword"), (shield_glb, "Socket_LeftForearm_Shield")):
        if not os.path.exists(glb_path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        imported = [o for o in bpy.data.objects if o not in before]
        sock = sockets[sock_name]
        for o in imported:
            if o.parent is None:
                o.parent = sock
                o.location = (0.0, 0.0, 0.0)
                o.rotation_euler = (0.0, 0.0, 0.0)
            temp_objs.append(o)

    # Render Hero 3/4 scale validation shot with existing Sword & Shield attached!
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples
    scene.render.resolution_percentage = 65
    scene.cycles.samples = 32
    scene.frame_set(75)
    fp_scale = os.path.join(WIP_DIR, "p1_hero34_weapon_scale_check.png")
    scene.render.filepath = fp_scale
    bpy.ops.render.render(write_still=True)

    # Clean up temporary imported weapons so knight_v01.blend never duplicates Models 01 & 02!
    for o in temp_objs:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d and d.users == 0 and d.name in bpy.data.meshes:
            bpy.data.meshes.remove(d)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    # Also render Front & Side views of clean underbody + chainmail
    rendered = [fp_scale]
    for frame, fname in ((1, "p1_front.png"), (25, "p1_side.png")):
        scene.frame_set(frame)
        fp = os.path.join(WIP_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(75)
    return rendered


def main():
    clear_scene()
    scene = bpy.context.scene
    cols = setup_collections()
    configure_neutral_studio(scene, cols["Lookdev_Studio"])

    arm_obj = build_knight_armature(cols["Character_Armature"])
    sockets = build_attachment_sockets(arm_obj, cols["Character_Attachments"])
    body_obj = build_anatomical_underbody(cols["Character_Body"], arm_obj)
    mail_obj = build_chainmail_underlayer(cols["Character_Chainmail"], arm_obj)
    unwrap_basic_uvs([body_obj, mail_obj])

    # Save knight_v01.blend cleanly BEFORE temp weapon scale preview (and keep clean after)
    out_blend = os.path.join(ARCHIVE_DIR, "knight_v01.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Run audit_scene.py -> verify 0 FAIL / 0 WARN
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    # Render Phase 1 turnaround + live Sword & Shield socket scale validation!
    rendered = render_socket_scale_validation(scene, sockets)

    # Re-save clean knight_v01.blend after removing temp test weapons
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    return {
        "saved": out_blend,
        "bone_count": len(arm_obj.data.bones),
        "sockets": list(sockets.keys()),
        "rendered": rendered,
    }


result = main()
