"""Gate 1: Golden-Hour Lookdev Studio + Proportional Curved Kite Shield Blockout (0.92 m x 0.66 m).

Sets up `Hero_Shield` blockout and `Lookdev_Studio` (Cycles OptiX GPU, AgX, Physical Golden-Hour Sky,
Soft Shadows, GTAO/AO pass, seamless wet-slate Planar Reflection disc, fast homogeneous volumetric
horizon haze, golden bokeh dust motes, Compositor Glare, and 5 marker-bound review cameras).
Saves `models/shield/blend/archive/shield_v01.blend`.
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield"
)
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
os.makedirs(ARCHIVE_DIR, exist_ok=True)


def clear_scene():
    """Remove all scene objects, child collections, timeline markers, and orphan datablocks safely."""
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    for attr in ("meshes", "materials", "cameras", "lights", "lightprobes", "worlds", "node_groups", "images"):
        bc = getattr(bpy.data, attr, None)
        if bc:
            for item in list(bc):
                if item.users == 0:
                    bc.remove(item)


def get_or_create_collection(name):
    """Create or fetch a top-level scene collection."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def configure_render_and_compositor(scene):
    """Configure Cycles OPTIX GPU, AgX, soft shadows, AO pass, and subtle Fog Glow glare."""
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
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 0

    scene.eevee.use_raytracing = True
    scene.eevee.use_shadows = True
    scene.eevee.use_volumetric_shadows = True

    for vl in scene.view_layers:
        vl.use_pass_ambient_occlusion = True

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35

    # Compositor Glare (Blender 5.3.1 compositing_node_group)
    tree = bpy.data.node_groups.new("ShieldLookdevCompositor", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.location = (-350, 0)
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    for cand in ("Fog Glow", "Bloom"):
        try:
            glare.inputs["Type"].default_value = cand
            break
        except Exception:
            pass
    try:
        glare.inputs["Quality"].default_value = "High"
    except Exception:
        pass
    glare.inputs["Threshold"].default_value = 1.65
    glare.inputs["Strength"].default_value = 0.24
    glare.inputs["Size"].default_value = 0.65

    out = tree.nodes.new("NodeGroupOutput")
    out.location = (320, 0)
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], out.inputs["Image"])


def build_golden_hour_world(scene):
    """Build calibrated golden-hour physical sky HDRI + dark twilight backdrop."""
    world = bpy.data.worlds.new("GoldenHourShieldWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-760, 260)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(2.2)
    sky.sun_intensity = 0.22
    sky.sun_elevation = math.radians(10.0)
    sky.sun_rotation = math.radians(125.0)
    sky.altitude = 450.0
    sky.air_density = 1.4
    sky.aerosol_density = 2.2
    sky.ozone_density = 1.8

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, -120)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-780, -120)
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.location = (-600, -120)
    map_z.inputs["From Min"].default_value = -0.35
    map_z.inputs["From Max"].default_value = 0.55

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-380, -120)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.008, 0.009, 0.014, 1.0)
    e1 = ramp.color_ramp.elements.new(0.46)
    e1.color = (0.095, 0.036, 0.016, 1.0)
    e2 = ramp.color_ramp.elements.new(0.62)
    e2.color = (0.016, 0.019, 0.034, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.007, 0.009, 0.018, 1.0)

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.location = (-160, 220)
    bg_refl.inputs["Strength"].default_value = 0.08

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (-160, -60)
    bg_cam.inputs["Strength"].default_value = 0.90

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-160, 380)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (120, 120)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (360, 120)

    nt.links.new(sky.outputs["Color"], bg_refl.inputs["Color"])
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def create_aimed_light(name, col, location, target, color, energy, size_x, size_y, hide_cam=True):
    """Create a soft rectangular Area light aimed at target."""
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.shape = "RECTANGLE"
    ldata.size = size_x
    ldata.size_y = size_y
    ldata.color = color
    ldata.energy = energy
    ldata.spread = math.radians(105.0)
    lobj = bpy.data.objects.new(name, ldata)
    col.objects.link(lobj)
    lobj.location = Vector(location)
    lobj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    if hide_cam:
        lobj.visible_camera = False
        lobj.visible_volume_scatter = False
    return lobj


def build_studio_props(studio_col):
    """Create golden-hour lights, wet-slate planar reflection disc, backdrop haze & bokeh dust."""
    target = (0.0, -0.04, 0.02)
    # 1. Warm golden key raking from upper front-left across antique gold filigree & steel scratches
    create_aimed_light("Key_GoldenHour", studio_col, (-1.65, -1.85, 0.95), target,
                       (1.0, 0.74, 0.46), energy=82.0, size_x=1.0, size_y=1.4)
    # 2. Warm sunset rim tracing top ogee arch & boss edge
    create_aimed_light("Rim_SunsetEdge", studio_col, (1.45, 1.35, 1.15), (0.0, 0.0, 0.08),
                       (1.0, 0.56, 0.24), energy=120.0, size_x=0.45, size_y=1.5)
    # 3. Cool twilight fill lifting right flank of weathered blue-grey steel
    create_aimed_light("Fill_TwilightSky", studio_col, (1.95, -1.35, 0.35), target,
                       (0.54, 0.70, 1.0), energy=32.0, size_x=1.8, size_y=1.8)
    # 4. Soft rear fill so shot_05_back_straps shows the Rajput leather pad & arm straps clearly
    create_aimed_light("Fill_BackStraps", studio_col, (-1.20, 1.85, 0.55), (0.0, 0.02, 0.0),
                       (1.0, 0.80, 0.62), energy=55.0, size_x=1.1, size_y=1.1)

    # Smooth invisible radial golden sunset glow illuminating the backdrop volume
    gdata = bpy.data.lights.new("Glow_SunsetHorizon", type="POINT")
    gdata.color = (1.0, 0.52, 0.18)
    gdata.energy = 360.0
    gdata.shadow_soft_size = 0.85
    gobj = bpy.data.objects.new("Glow_SunsetHorizon", gdata)
    studio_col.objects.link(gobj)
    gobj.location = Vector((0.85, 3.20, 0.35))
    gobj.visible_camera = False
    gobj.visible_glossy = False

    # Seamless 15m wet-slate planar reflection floor (top at z = -0.495 m, below shield tip -0.460 m)
    bm_f = bmesh.new()
    bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=48, radius1=7.5, radius2=7.5, depth=0.05)
    bmesh.ops.translate(bm_f, vec=(0.0, 0.0, -0.520), verts=bm_f.verts)
    fmesh = bpy.data.meshes.new("Studio_WetSlateFloor")
    bm_f.to_mesh(fmesh)
    bm_f.free()
    floor_obj = bpy.data.objects.new("Studio_WetSlateFloor", fmesh)
    studio_col.objects.link(floor_obj)

    fmat = bpy.data.materials.new("Mat_StudioWetSlate")
    fmat.use_nodes = True
    nt = fmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.62
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 26.0
    n2.inputs["Detail"].default_value = 6.0

    puddle_r = nt.nodes.new("ShaderNodeValToRGB")
    puddle_r.color_ramp.elements[0].position = 0.44
    puddle_r.color_ramp.elements[0].color = (0.035, 0.035, 0.035, 1.0)
    puddle_r.color_ramp.elements[1].position = 0.62
    puddle_r.color_ramp.elements[1].color = (0.36, 0.36, 0.36, 1.0)

    col_r = nt.nodes.new("ShaderNodeValToRGB")
    col_r.color_ramp.elements[0].position = 0.3
    col_r.color_ramp.elements[0].color = (0.006, 0.007, 0.010, 1.0)
    col_r.color_ramp.elements[1].position = 0.75
    col_r.color_ramp.elements[1].color = (0.018, 0.020, 0.026, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.45
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.75
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.004
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], puddle_r.inputs["Fac"])
    nt.links.new(n1.outputs["Fac"], col_r.inputs["Fac"])
    nt.links.new(col_r.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(puddle_r.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    floor_obj.data.materials.append(fmat)

    # EEVEE Planar Light Probe aligned with wet-slate top surface
    pdata = bpy.data.lightprobes.new("Probe_WetSlatePlanar", type="PLANE")
    pdata.influence_distance = 1.5
    pobj = bpy.data.objects.new("Probe_WetSlatePlanar", pdata)
    studio_col.objects.link(pobj)
    pobj.location = (0.0, 0.0, -0.494)
    pobj.scale = (2.5, 2.5, 1.0)

    # Fast homogeneous volumetric golden-hour haze curtain cleanly BEHIND all cameras (y = +2.6..+5.0)
    bm_v = bmesh.new()
    bmesh.ops.create_cube(bm_v, size=1.0)
    bmesh.ops.scale(bm_v, vec=(7.0, 2.4, 4.0), verts=bm_v.verts)
    bmesh.ops.translate(bm_v, vec=(0.0, 3.8, 1.2), verts=bm_v.verts)
    vmesh = bpy.data.meshes.new("Studio_GoldenHazeVolume")
    bm_v.to_mesh(vmesh)
    bm_v.free()
    vobj = bpy.data.objects.new("Studio_GoldenHazeVolume", vmesh)
    studio_col.objects.link(vobj)
    vobj.display_type = "WIRE"
    vobj.visible_shadow = False

    vmat = bpy.data.materials.new("Mat_GoldenHazeVolume")
    vmat.use_nodes = True
    vnt = vmat.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vvol = vnt.nodes.new("ShaderNodeVolumePrincipled")
    vvol.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1.0)
    vvol.inputs["Density"].default_value = 0.016
    vvol.inputs["Anisotropy"].default_value = 0.65
    vvol.inputs["Emission Color"].default_value = (1.0, 0.56, 0.22, 1.0)
    vvol.inputs["Emission Strength"].default_value = 0.0020
    vnt.links.new(vvol.outputs["Volume"], vout.inputs["Volume"])
    vobj.data.materials.append(vmat)

    # Subtle backlit golden dust motes (placed between y=+0.45 and y=+1.15, clear of all cameras!)
    rng = random.Random(2026)
    bm_d = bmesh.new()
    for _ in range(36):
        x = rng.uniform(-0.95, 0.95)
        y = rng.uniform(0.45, 1.10)
        z = rng.uniform(-0.38, 0.58)
        rad = rng.uniform(0.0009, 0.0018)
        res = bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=rad)
        bmesh.ops.translate(bm_d, vec=(x, y, z), verts=res["verts"])
    dmesh = bpy.data.meshes.new("Studio_DustMotes")
    bm_d.to_mesh(dmesh)
    bm_d.free()
    dobj = bpy.data.objects.new("Studio_DustMotes", dmesh)
    studio_col.objects.link(dobj)
    dobj.visible_shadow = False

    dmat = bpy.data.materials.new("Mat_GoldenDustMotes")
    dmat.use_nodes = True
    dbsdf = next(n for n in dmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    dbsdf.inputs["Base Color"].default_value = (1.0, 0.82, 0.52, 1.0)
    dbsdf.inputs["Emission Color"].default_value = (1.0, 0.75, 0.38, 1.0)
    dbsdf.inputs["Emission Strength"].default_value = 1.4
    dbsdf.inputs["Alpha"].default_value = 0.40
    dobj.data.materials.append(dmat)


def build_camera_rig(scene, studio_col):
    """Create 5 review cameras bound to timeline markers (all well clear of floor & volume)."""
    shots_spec = [
        # (marker_name, frame, cam_name, loc, target, lens_mm, fstop)
        ("shot_01_front",          1,   "Cam_Front",        ( 0.00, -2.05,  0.00), (0.00, -0.04,  0.00), 65.0, 8.0),
        ("shot_02_hero34",         25,  "Cam_Hero34",       (-0.92, -1.48, -0.06), (0.00, -0.04,  0.00), 50.0, 4.5),
        ("shot_03_crest_macro",    50,  "Cam_CrestMacro",   (-0.10, -0.95,  0.06), (0.00, -0.06,  0.04), 85.0, 4.5),
        ("shot_04_rim_boss_macro", 75,  "Cam_RimBossMacro", (-0.18, -0.82,  0.34), (0.00, -0.05,  0.32), 85.0, 4.5),
        ("shot_05_back_straps",    100, "Cam_BackStraps",   ( 0.58,  1.65,  0.08), (0.00,  0.02,  0.00), 55.0, 5.6),
    ]

    for mname, frame, cname, loc, tgt, lens, fstop in shots_spec:
        tgt_e = bpy.data.objects.new(f"Target_{cname}", None)
        tgt_e.empty_display_type = "PLAIN_AXES"
        tgt_e.empty_display_size = 0.05
        tgt_e.location = Vector(tgt)
        studio_col.objects.link(tgt_e)

        cdata = bpy.data.cameras.new(cname)
        cdata.lens = lens
        cdata.clip_start = 0.02
        cdata.clip_end = 100.0
        cdata.dof.use_dof = (fstop <= 4.5)
        cdata.dof.focus_object = tgt_e
        cdata.dof.aperture_fstop = fstop

        cobj = bpy.data.objects.new(cname, cdata)
        cobj.location = Vector(loc)
        studio_col.objects.link(cobj)

        tr = cobj.constraints.new(type="TRACK_TO")
        tr.target = tgt_e
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"

        marker = scene.timeline_markers.new(mname, frame=frame)
        marker.camera = cobj
        if frame == 25:
            scene.camera = cobj


def build_gate1_blockout(hero_col):
    """Create exact 0.92 m x 0.66 m proportional shield placeholder for Gate 1 check."""
    mat = bpy.data.materials.new("Mat_BlockoutClay")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.30, 0.34, 0.39, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.42

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.66, 0.05, 0.92), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, -0.04, 0.0), verts=bm.verts)
    mesh = bpy.data.meshes.new("SM_KnightShield_Body")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("SM_KnightShield_Body", mesh)
    hero_col.objects.link(obj)
    obj.data.materials.append(mat)
    obj["hero"] = True


def main():
    clear_scene()
    scene = bpy.context.scene
    hero_col = get_or_create_collection("Hero_Shield")
    studio_col = get_or_create_collection("Lookdev_Studio")

    configure_render_and_compositor(scene)
    build_golden_hour_world(scene)
    build_studio_props(studio_col)
    build_camera_rig(scene, studio_col)
    build_gate1_blockout(hero_col)

    out_blend = os.path.join(ARCHIVE_DIR, "shield_v01.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Audit immediately
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    return {
        "saved": out_blend,
        "markers": [(m.name, m.frame, m.camera.name) for m in scene.timeline_markers],
    }


result = main()
