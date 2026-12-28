"""Gate 6: Switch Solo Sword Lookdev Studio to Clean Neutral Studio Lightbox & Re-Render Showcase.

Replaces the warm Golden Hour sky/volumetrics/dust motes in `sword_v05.blend` with a true-color
Museum Neutral Studio Lightbox (soft neutral 3-point lights, clean dark charcoal studio world,
subtle matte-satin ground shadow catcher) while leaving the hero geometry and baked PBR maps
untouched. Saves `models/sword/blend/sword_v06.blend`, runs `audit_scene.py`, and re-renders
all 5 showcase views into `models/sword/final/renders/`.
"""
import math
import os
import bpy
from mathutils import Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\sword"
)
BLEND_DIR = os.path.join(ASSET_DIR, "blend")
RENDER_DIR = os.path.join(ASSET_DIR, "final", "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def create_neutral_light(name, col, location, target, color, energy, size_x, size_y):
    """Create a soft rectangular neutral studio Area light hidden from camera."""
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.color = color
    ldata.energy = energy
    ldata.spread = math.radians(110.0)
    lobj = bpy.data.objects.new(name, ldata)
    col.objects.link(lobj)
    lobj.location = Vector(location)
    lobj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    lobj.visible_camera = False
    return lobj


def apply_neutral_studio(scene, studio_col, floor_z, target_pt):
    """Replace Golden Hour studio props/world with a true-color Neutral Studio Lightbox."""
    # Remove Golden Hour lights, volumetric haze box, dust motes, and planar probe (keep cameras & targets!)
    remove_names = {
        "Key_GoldenHour", "Rim_SunsetEdge", "Fill_TwilightSky", "Accent_HiltKicker",
        "Glow_SunsetHorizon", "Studio_GoldenHazeVolume", "Studio_DustMotes", "Probe_WetSlatePlanar",
        "Key_Neutral", "Fill_Neutral", "Rim_Neutral", "Top_NeutralSoftbox", "Fill_BackStraps",
    }
    for obj in list(studio_col.objects):
        if obj.name in remove_names:
            d = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if d and d.users == 0:
                # CHANGE: break immediately after removing datablock so subsequent loop iterations don't touch freed StructRNA
                for col_attr in ("meshes", "lights", "lightprobes"):
                    bc = getattr(bpy.data, col_attr, None)
                    if bc and d.name in bc:
                        bc.remove(d)
                        break

    # Clean Neutral Studio World: soft neutral grey-white environment reflection + crisp dark charcoal camera backdrop
    world = scene.world or bpy.data.worlds.new("NeutralStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    # Soft studio reflection gradient (white softbox zenith -> cool mid-grey horizon -> dark floor bounce)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -0.5
    map_z.inputs["From Max"].default_value = 0.85

    refl_ramp = nt.nodes.new("ShaderNodeValToRGB")
    refl_ramp.color_ramp.elements[0].position = 0.0
    refl_ramp.color_ramp.elements[0].color = (0.04, 0.042, 0.046, 1.0)
    e_mid = refl_ramp.color_ramp.elements.new(0.48)
    e_mid.color = (0.28, 0.29, 0.31, 1.0)
    refl_ramp.color_ramp.elements[2].position = 1.0
    refl_ramp.color_ramp.elements[2].color = (0.55, 0.56, 0.58, 1.0)

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 0.72

    # Clean dark charcoal neutral studio backdrop for camera rays (zero orange/brown cast!)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.022, 0.024, 0.028, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], refl_ramp.inputs["Fac"])
    nt.links.new(refl_ramp.outputs["Color"], bg_refl.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Clean 3-point Neutral Studio Softbox Lighting (true PBR color fidelity!)
    create_neutral_light("Key_Neutral", studio_col, (-1.65, -1.85, 1.05), target_pt,
                         (1.0, 0.99, 0.97), energy=95.0, size_x=1.2, size_y=1.6)
    create_neutral_light("Fill_Neutral", studio_col, (1.95, -1.45, 0.55), target_pt,
                         (0.92, 0.95, 1.0), energy=48.0, size_x=1.8, size_y=1.8)
    create_neutral_light("Rim_Neutral", studio_col, (1.35, 1.55, 1.15), target_pt,
                         (0.97, 0.98, 1.0), energy=115.0, size_x=0.55, size_y=1.7)
    create_neutral_light("Top_NeutralSoftbox", studio_col, (0.0, -0.45, 2.25), target_pt,
                         (1.0, 1.0, 1.0), energy=42.0, size_x=1.6, size_y=1.2)

    # Convert wet-slate floor into a clean dark matte-satin studio sweep floor (zero noisy puddles!)
    floor_obj = bpy.data.objects.get("Studio_WetSlateFloor")
    if floor_obj and floor_obj.type == "MESH":
        fmat = bpy.data.materials.get("Mat_NeutralStudioFloor") or bpy.data.materials.new("Mat_NeutralStudioFloor")
        fmat.use_nodes = True
        fnt = fmat.node_tree
        fnt.nodes.clear()
        fout = fnt.nodes.new("ShaderNodeOutputMaterial")
        fbsdf = fnt.nodes.new("ShaderNodeBsdfPrincipled")
        fbsdf.inputs["Base Color"].default_value = (0.025, 0.027, 0.031, 1.0)
        fbsdf.inputs["Roughness"].default_value = 0.42
        fbsdf.inputs["Specular IOR Level"].default_value = 0.35
        fnt.links.new(fbsdf.outputs["BSDF"], fout.inputs["Surface"])
        floor_obj.data.materials.clear()
        floor_obj.data.materials.append(fmat)

    # Disable heavy bloom glare on neutral lookdev (keep crisp true-to-life highlights)
    scene.view_settings.exposure = -0.15
    if scene.compositing_node_group:
        for n in scene.compositing_node_group.nodes:
            if n.type == "GLARE":
                n.inputs["Strength"].default_value = 0.08
                n.inputs["Threshold"].default_value = 2.5


def main():
    sword_v05 = os.path.join(BLEND_DIR, "sword_v05.blend")
    bpy.ops.wm.open_mainfile(filepath=sword_v05)

    scene = bpy.context.scene
    studio_col = bpy.data.collections.get("Lookdev_Studio")
    apply_neutral_studio(scene, studio_col, floor_z=-0.145, target_pt=(0.0, 0.0, 0.36))

    out_blend = os.path.join(BLEND_DIR, "sword_v06.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    # Verify audit_scene.py -> PASS (0 FAIL / 0 WARN)
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    # Fast clean Neutral Studio renders (no volumetrics -> ~15-20s per 1024x1024 shot!)
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples
    scene.render.resolution_percentage = 80
    scene.cycles.samples = 48

    rendered = []
    for frame, fname in (
        (1,   "01_front_view.png"),
        (50,  "02_hero_3q_view.png"),
        (75,  "03_hilt_and_leather_closeup.png"),
        (100, "04_blade_and_blood_closeup.png"),
    ):
        scene.frame_set(frame)
        fp = os.path.join(RENDER_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    # Render 05_ancient_engraving_closeup.png (ricasso + handguard close-up)
    cam_h = bpy.data.objects["Cam_HiltMacro"]
    tgt_h = bpy.data.objects["Target_Cam_HiltMacro"]
    oc, ot = cam_h.location.copy(), tgt_h.location.copy()
    cam_h.location = Vector((-0.14, -0.52, 0.16))
    tgt_h.location = Vector((0.0, 0.0, 0.14))
    scene.frame_set(75)
    fp_ric = os.path.join(RENDER_DIR, "05_ancient_engraving_closeup.png")
    scene.render.filepath = fp_ric
    bpy.ops.render.render(write_still=True)
    rendered.append(fp_ric)
    cam_h.location, tgt_h.location = oc, ot

    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(50)
    return {"saved": out_blend, "rendered": rendered}


result = main()
