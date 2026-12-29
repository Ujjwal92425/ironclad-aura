"""Studio preview renders (1024 px) into <model>/final/renders, same shots as the originals.
Run once per model: blender -b <model blend> --python render_previews.py
"""
import json
import os
import sys

import bpy
from mathutils import Vector

COMMON = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.dirname(COMMON)
sys.path.insert(0, COMMON)
import assetfix as fx  # noqa: E402

NAME = os.path.splitext(os.path.basename(bpy.data.filepath))[0]


def shot(model, filename):
    sc = bpy.context.scene
    out = os.path.join(MODELS, model, "final", "renders", filename)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("SHOT", model, filename)


def unbind_markers():
    for m in bpy.context.scene.timeline_markers:
        m.camera = None


def use_camera(name):
    bpy.context.scene.camera = bpy.data.objects[name]


def sword():
    for filename, cam in (("01_front_view.png", "Cam_Front"), ("02_hero_3q_view.png", "Cam_Hero34"),
                          ("03_hilt_and_leather_closeup.png", "Cam_HiltMacro"),
                          ("04_blade_and_blood_closeup.png", "Cam_BladeBlood")):
        use_camera(cam)
        shot("sword", filename)
    use_camera("Cam_HiltMacro")
    bpy.data.objects["Cam_HiltMacro"].location = (-0.14, -0.52, 0.16)
    bpy.data.objects["Target_Cam_HiltMacro"].location = (0.0, 0.0, 0.14)
    shot("sword", "05_ancient_engraving_closeup.png")


def shield():
    for filename, cam in (("01_front_view.png", "Cam_Front"), ("02_hero_3q_view.png", "Cam_Hero34"),
                          ("03_center_crest_rajput_closeup.png", "Cam_CrestMacro"),
                          ("04_rim_boss_koftgari_closeup.png", "Cam_RimBossMacro"),
                          ("05_back_straps_view.png", "Cam_BackStraps")):
        use_camera(cam)
        shot("shield", filename)


def knight():
    sc = bpy.context.scene
    arm = bpy.data.objects["Armature_Knight"]
    cloth = {n: bpy.data.objects[n].data.shape_keys for n in ("SM_Knight_Cape", "SM_Knight_WaistCloth")}
    props = [bpy.data.objects[n] for n in ("Prop_Sword", "Prop_Shield")]

    def pose(clip=None, frame_no=1, armed=False):
        """A frame of one of the v10 clips (None = rest A-pose), with or without sword and shield."""
        for owner in [arm] + list(cloth.values()):
            owner.animation_data.action = None
            for track in owner.animation_data.nla_tracks:
                track.mute = True
        for keys in cloth.values():
            for key in keys.key_blocks:
                key.value = 0
        for bone in arm.pose.bones:
            bone.rotation_euler = (0, 0, 0)
            bone.location = (0, 0, 0)
        if clip:
            for owner, name in [(arm, clip)] + [(k, f"{clip}__{n}") for n, k in cloth.items()]:
                owner.animation_data.action = bpy.data.actions[name]
                if not owner.animation_data.action_slot:
                    owner.animation_data.action_slot = bpy.data.actions[name].slots[0]
        for prop in props:
            prop.hide_render = not armed
        sc.frame_set(frame_no)

    cam = bpy.data.objects["Cam_UpperMacro"]
    target = bpy.data.objects["Target_Cam_UpperMacro"]
    use_camera("Cam_UpperMacro")

    def frame(loc, at, lens):
        cam.location, target.location, cam.data.lens = Vector(loc), Vector(at), lens
        bpy.context.view_layer.update()

    pose()
    for filename, loc, at, lens in (
            ("knight_01_front.png", (0.00, -3.35, 1.02), (0, 0, 0.90), 54),
            ("knight_02_hero34.png", (-1.15, -3.22, 1.04), (0, 0, 0.90), 54),
            ("knight_03_side.png", (-3.30, 0.10, 1.02), (0, 0.06, 0.90), 54),
            ("knight_04_back.png", (0.85, 3.25, 1.06), (0, 0.06, 0.90), 54),
            ("knight_05_chest_helmet_macro.png", (-0.46, -1.06, 1.46), (0, -0.02, 1.47), 72)):
        frame(loc, at, lens)
        shot("knight", filename)

    pose("Attack", 18, armed=True)
    frame((-1.35, -3.15, 1.14), (0, -0.10, 0.96), 50)
    shot("knight", "knight_06_combat_weapons.png")

    pose("SitIdle")
    with open(os.path.join(MODELS, "..", "simulation", "assets", "knight.json")) as fh:
        back = json.load(fh)["sitBackDistance"]
    with bpy.data.libraries.load(os.path.join(MODELS, "tree", "blend", "tree_v01.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("SM_Tree")]
    for o in dst.objects:
        sc.collection.objects.link(o)
        o.location = (0, back + 0.29, 0)  # bark just behind him (oak trunk radius 0.29 m)
    frame((-2.25, -1.95, 0.78), (0, -0.18, 0.48), 52)
    shot("knight", "knight_07_lshape_sit.png")


def tree():
    """Same studio as the sword and shield: borrow the sword's, with the tree scaled to fit it."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(MODELS, "sword", "blend", "sword_v07.blend"))
    unbind_markers()
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name.startswith("SM_Knight"):
            bpy.data.objects.remove(o)
    with bpy.data.libraries.load(os.path.join(MODELS, "tree", "blend", "tree_v01.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("SM_Tree")]
    s, floor = 0.2, -0.145
    for o in dst.objects:
        sc.collection.objects.link(o)
        o.scale = (s, s, s)
        o.location = (0, 0, floor + 0.02 * s)
    cam = fx.camera("Cam_Preview", (0, -1, 0), (0, 0, 0), 70)
    sc.camera = cam
    top = floor + 5.0 * s
    mid = (floor + top) / 2
    for filename, loc, at, lens in (
            ("01_front_view.png", (0, -3.9, mid + 0.15), (0, 0, mid + 0.03), 70),
            ("02_hero_3q_view.png", (-2.5, -3.0, mid + 0.45), (0, 0, mid + 0.02), 70),
            ("03_bark_closeup.png", (-0.22, -0.62, floor + 0.24), (0, 0, floor + 0.2), 85),
            ("04_leaves_closeup.png", (-0.55, -1.05, top - 0.2), (0.0, 0, top - 0.2), 85),
            ("05_roots_seat_view.png", (-0.5, -0.8, floor + 0.34), (0, 0, floor + 0.08), 70)):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        shot("tree", filename)


unbind_markers()
fx.gpu(48)
{"sword_v07": sword, "shield_v06": shield, "knight_v10": knight, "tree_v01": tree}[NAME]()
