"""Gate 1: Golden-Hour Lookdev Studio + Proportional Sword Blockout (1.05 m).

Builds the isolated `Hero_Sword` blockout and `Lookdev_Studio` (Cycles OptiX GPU,
AgX, Physical Golden-Hour Sky, Soft Shadows, GTAO/AO pass, Planar Reflection wet-slate
pedestal, radial-clamped World Volumetrics, Floating Dust Motes, Compositor Glare,
and 5 camera shots bound to timeline markers).
Saves `sword_v01.blend`.
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

# CHANGE: Resolve modular assets/sword/ paths dynamically (safe under both CLI and MCP exec)
ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\assets\sword"
)
BLEND_DIR = os.path.join(ASSET_DIR, "blend", "archive")


def clear_scene():
    """Remove all objects, child collections, timeline markers, and orphan datablocks cleanly."""
    # CHANGE: avoid read_factory_settings (blocked by MCP sandbox & resets user prefs); clear scene data directly
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    for col_attr in ("meshes", "materials", "cameras", "lights", "lightprobes", "worlds", "node_groups"):
        block_col = getattr(bpy.data, col_attr, None)
        if block_col:
            for item in list(block_col):
                if item.users == 0:
                    block_col.remove(item)


def get_or_create_collection(name, parent=None):
    """Create or fetch a collection and link it under parent (or Scene Collection)."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def link_only_to(obj, collection):
    """Ensure an object belongs exclusively to the specified collection."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)


def configure_render_and_compositor(scene):
    """Configure Cycles OptiX GPU, AgX, soft shadows, AO/GTAO pass, and Glare bloom."""
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.frame_start = 1
    scene.frame_end = 124
    scene.render.fps = 24

    # Enable Cycles on RTX 3050 OPTIX GPU
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        cp.compute_device_type = "OPTIX"
        cp.get_devices()
        for dev in cp.devices:
            dev.use = (dev.type == "OPTIX")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.volume_bounces = 1

    # Also configure EEVEE raytracing / GTAO / soft shadows for live viewport parity
    scene.eevee.use_raytracing = True
    scene.eevee.use_shadows = True
    scene.eevee.use_volumetric_shadows = True

    # Enable Ambient Occlusion render pass
    for vl in scene.view_layers:
        vl.use_pass_ambient_occlusion = True

    # Resolution: 1280x1280 square frames tall sword and wide hilt macros cleanly
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Color management: AgX with Medium High Contrast
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    # Compositor: subtle Fog Glow / Bloom glare (Blender 5.3.1 compositing_node_group)
    tree = bpy.data.node_groups.new("SwordLookdevCompositor", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.location = (-350, 0)

    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (0, 0)
    # Set Bloom / Fog Glow socket safely in Blender 5.3.1
    for candidate in ("Fog Glow", "Bloom"):
        try:
            glare.inputs["Type"].default_value = candidate
            break
        except Exception:
            pass
    try:
        glare.inputs["Quality"].default_value = "High"
    except Exception:
        pass
    glare.inputs["Threshold"].default_value = 1.6
    glare.inputs["Strength"].default_value = 0.28
    glare.inputs["Size"].default_value = 0.65

    out = tree.nodes.new("NodeGroupOutput")
    out.location = (320, 0)

    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], out.inputs["Image"])


def build_golden_hour_world(scene):
    """Build golden-hour physical sky HDRI + dark moody backdrop + radial volumetric haze."""
    world = bpy.data.worlds.new("GoldenHourWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    # Physical Multiple-Scattering Sky (Golden Hour sun for realistic steel reflections)
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-750, 260)
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = True
    sky.sun_size = math.radians(2.2)       # Soft golden-hour sun angular diameter
    sky.sun_intensity = 0.55
    sky.sun_elevation = math.radians(10.0) # Low golden-hour angle
    sky.sun_rotation = math.radians(125.0) # Raking from back-left to rim the blade
    sky.altitude = 450.0
    sky.air_density = 1.4
    sky.aerosol_density = 2.6              # Warm sunset atmospheric scatter
    sky.ozone_density = 1.8

    # Moody dark twilight-amber backdrop visible directly to camera (so steel edge pops!)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-980, -120)
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-780, -120)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-560, -120)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.014, 0.022, 1.0)   # Deep ground slate
    e_mid = ramp.color_ramp.elements.new(0.46)
    e_mid.color = (0.14, 0.055, 0.028, 1.0)                          # Warm golden-hour horizon glow
    e_hi = ramp.color_ramp.elements.new(0.62)
    e_hi.color = (0.032, 0.034, 0.058, 1.0)                          # Dusk violet-blue
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.012, 0.014, 0.028, 1.0)   # Deep night-slate zenith

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.location = (-680, -120)
    map_z.inputs["From Min"].default_value = -0.35
    map_z.inputs["From Max"].default_value = 0.55

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.location = (-260, 220)
    bg_refl.inputs["Strength"].default_value = 0.45

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.location = (-260, -60)
    bg_cam.inputs["Strength"].default_value = 1.15

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (-260, 380)

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (40, 140)

    # Distance-clamped World Volume for Volumetric Lighting without blocking distant sky or raycasts
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, -420)
    vec_len = nt.nodes.new("ShaderNodeVectorMath")
    vec_len.location = (-560, -420)
    vec_len.operation = "LENGTH"

    vol_falloff = nt.nodes.new("ShaderNodeMapRange")
    vol_falloff.location = (-360, -420)
    vol_falloff.clamp = True
    vol_falloff.inputs["From Min"].default_value = 1.8
    vol_falloff.inputs["From Max"].default_value = 4.2
    vol_falloff.inputs["To Min"].default_value = 0.012  # Subtle golden volumetric air near sword
    vol_falloff.inputs["To Max"].default_value = 0.0    # Zero beyond 4.2m so sky stays crisp

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.location = (-60, -340)
    vol.inputs["Color"].default_value = (1.0, 0.78, 0.56, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.62

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (320, 40)

    nt.links.new(sky.outputs["Color"], bg_refl.inputs["Color"])
    nt.links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    nt.links.new(geom.outputs["Position"], vec_len.inputs[0])
    nt.links.new(vec_len.outputs["Value"], vol_falloff.inputs["Value"])
    nt.links.new(vol_falloff.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])


def create_aimed_light(name, col, location, target, color, energy, size_x, size_y):
    """Create a soft rectangular Area light aimed cleanly at a target coordinate."""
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
    direction = Vector(target) - Vector(location)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def build_studio_lights_and_pedestal(studio_col):
    """Create golden-hour lighting rig, wet-slate planar reflection pedestal, and dust motes."""
    target = (0.0, 0.0, 0.36)

    # 1. Warm golden-hour key light (front-left raking across blade bevels and blood)
    create_aimed_light(
        "Key_GoldenHour", studio_col,
        location=(-1.65, -1.75, 1.15), target=target,
        color=(1.0, 0.72, 0.44), energy=175.0, size_x=0.85, size_y=1.55
    )

    # 2. Intense warm sunset rim light (back-right carving crisp silhouette along blade & filigree)
    create_aimed_light(
        "Rim_SunsetEdge", studio_col,
        location=(1.45, 1.55, 0.95), target=(0.0, 0.0, 0.38),
        color=(1.0, 0.56, 0.25), energy=260.0, size_x=0.35, size_y=1.70
    )

    # 3. Cool twilight fill (front-right lifting shadowed side of dark steel & leather)
    create_aimed_light(
        "Fill_TwilightSky", studio_col,
        location=(2.10, -1.35, 0.65), target=(0.0, 0.0, 0.25),
        color=(0.56, 0.70, 1.0), energy=65.0, size_x=1.8, size_y=1.8
    )

    # 4. Dedicated subtle hilt/ruby accent kicker so crossguard relief & ruby sparkle
    create_aimed_light(
        "Accent_HiltKicker", studio_col,
        location=(-0.75, -0.95, 0.12), target=(0.0, 0.0, 0.04),
        color=(1.0, 0.85, 0.68), energy=22.0, size_x=0.35, size_y=0.35
    )

    # 5. Wet-slate planar-reflective showcase ground slab (top at z = -0.145 m, safely below pommel -0.125 m)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(4.6, 4.6, 0.06), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -0.175), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=2, affect="EDGES")
    mesh = bpy.data.meshes.new("Studio_WetSlateFloor")
    bm.to_mesh(mesh)
    bm.free()

    floor_obj = bpy.data.objects.new("Studio_WetSlateFloor", mesh)
    studio_col.objects.link(floor_obj)

    # Wet dark slate material with glossy puddle patches for planar reflection + GTAO
    fmat = bpy.data.materials.new("Mat_StudioWetSlate")
    fmat.use_nodes = True
    nt = fmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    out.location = (440, 0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-600, 160)
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.62

    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.location = (-600, -140)
    n2.inputs["Scale"].default_value = 26.0
    n2.inputs["Detail"].default_value = 6.0

    # Puddle mask: wet mirror patches (roughness ~0.04) vs damp slate (~0.36)
    puddle_ramp = nt.nodes.new("ShaderNodeValToRGB")
    puddle_ramp.location = (-280, 160)
    puddle_ramp.color_ramp.elements[0].position = 0.44
    puddle_ramp.color_ramp.elements[0].color = (0.035, 0.035, 0.035, 1.0)
    puddle_ramp.color_ramp.elements[1].position = 0.62
    puddle_ramp.color_ramp.elements[1].color = (0.36, 0.36, 0.36, 1.0)

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.location = (-280, 380)
    col_ramp.color_ramp.elements[0].position = 0.3
    col_ramp.color_ramp.elements[0].color = (0.018, 0.020, 0.025, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.75
    col_ramp.color_ramp.elements[1].color = (0.048, 0.050, 0.058, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-280, 560)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.45

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (-60, 380)
    mix_ao.inputs["Factor"].default_value = 0.75

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -160)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.004

    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], puddle_ramp.inputs["Fac"])
    nt.links.new(n1.outputs["Fac"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(puddle_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    floor_obj.data.materials.append(fmat)

    # EEVEE Planar Light Probe aligned with wet slate surface for realtime planar reflections
    probe_data = bpy.data.lightprobes.new("Probe_WetSlatePlanar", type="PLANE")
    probe_data.influence_distance = 1.5
    probe_obj = bpy.data.objects.new("Probe_WetSlatePlanar", probe_data)
    studio_col.objects.link(probe_obj)
    probe_obj.location = (0.0, 0.0, -0.144)
    probe_obj.scale = (2.2, 2.2, 1.0)

    # 6. Floating golden-hour airborne dust motes (Particle-like instanced mesh cluster)
    rng = random.Random(42)
    bm_dust = bmesh.new()
    for _ in range(95):
        angle = rng.uniform(0.0, math.tau)
        radius = rng.uniform(0.28, 1.05)
        z = rng.uniform(-0.08, 1.02)
        pos = Vector((math.cos(angle) * radius, math.sin(angle) * radius, z))
        # Keep away from direct camera line-of-sight axis near front camera
        if abs(pos.x) < 0.14 and pos.y < -0.25:
            pos.y = abs(pos.y) + 0.25
        rad = rng.uniform(0.0014, 0.0032)
        res = bmesh.ops.create_icosphere(bm_dust, subdivisions=1, radius=rad)
        bmesh.ops.translate(bm_dust, vec=pos, verts=res["verts"])

    dust_mesh = bpy.data.meshes.new("Studio_DustMotes")
    bm_dust.to_mesh(dust_mesh)
    bm_dust.free()
    dust_obj = bpy.data.objects.new("Studio_DustMotes", dust_mesh)
    studio_col.objects.link(dust_obj)

    dmat = bpy.data.materials.new("Mat_GoldenDustMotes")
    dmat.use_nodes = True
    dnt = dmat.node_tree
    dbsdf = next(n for n in dnt.nodes if n.type == "BSDF_PRINCIPLED")
    dbsdf.inputs["Base Color"].default_value = (1.0, 0.82, 0.52, 1.0)
    dbsdf.inputs["Emission Color"].default_value = (1.0, 0.75, 0.38, 1.0)
    dbsdf.inputs["Emission Strength"].default_value = 3.2
    dbsdf.inputs["Alpha"].default_value = 0.55
    dust_obj.data.materials.append(dmat)
    # Prevent dust motes from casting harsh shadows on the blade
    dust_obj.visible_shadow = False


def build_camera_rig(scene, studio_col):
    """Create 5 review cameras bound to timeline markers (per PLAN.md shot list)."""
    shots_spec = [
        # (marker_name, frame, cam_name, loc, target, lens_mm, fstop)
        ("shot_01_front",      1,   "Cam_Front",      (0.00, -2.25, 0.40), (0.00, 0.00, 0.40), 65.0, 8.0),
        ("shot_02_side",       25,  "Cam_Side",       (2.25,  0.00, 0.40), (0.00, 0.00, 0.40), 65.0, 8.0),
        ("shot_03_hero34",     50,  "Cam_Hero34",     (-1.18, -1.52, 0.24), (0.00, 0.00, 0.38), 50.0, 4.0),
        ("shot_04_hilt_macro", 75,  "Cam_HiltMacro",  (-0.24, -0.62, 0.04), (0.00, 0.00, 0.01), 85.0, 4.5),
        ("shot_05_blade_blood",100, "Cam_BladeBlood", (-0.42, -0.82, 0.48), (0.00, 0.00, 0.56), 85.0, 4.5),
    ]

    for mname, frame, cname, loc, tgt, lens, fstop in shots_spec:
        tgt_empty = bpy.data.objects.new(f"Target_{cname}", None)
        tgt_empty.empty_display_type = "PLAIN_AXES"
        tgt_empty.empty_display_size = 0.05
        tgt_empty.location = Vector(tgt)
        studio_col.objects.link(tgt_empty)

        cdata = bpy.data.cameras.new(cname)
        cdata.lens = lens
        cdata.clip_start = 0.02
        cdata.clip_end = 100.0
        cdata.dof.use_dof = (fstop <= 4.5)
        cdata.dof.focus_object = tgt_empty
        cdata.dof.aperture_fstop = fstop

        cobj = bpy.data.objects.new(cname, cdata)
        cobj.location = Vector(loc)
        studio_col.objects.link(cobj)

        # Aim camera cleanly at target empty
        tr = cobj.constraints.new(type="TRACK_TO")
        tr.target = tgt_empty
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"

        marker = scene.timeline_markers.new(mname, frame=frame)
        marker.camera = cobj
        if frame == 50:
            scene.camera = cobj


def build_gate1_sword_blockout(hero_col):
    """Create exact 1.05 m proportional blockout placeholders for Gate 1 review."""
    mat = bpy.data.materials.new("Mat_BlockoutClay")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.35, 0.37, 0.40, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.38

    def add_box(name, size, center):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        bmesh.ops.translate(bm, vec=center, verts=bm.verts)
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        obj = bpy.data.objects.new(name, m)
        hero_col.objects.link(obj)
        obj.data.materials.append(mat)
        obj["hero"] = True
        return obj

    # Total height: -0.125 (pommel bottom) to +0.925 (blade tip) = 1.050 m exact
    add_box("SM_KnightLongsword_Blade",      (0.052, 0.008, 0.850), (0.0, 0.0, 0.500))
    add_box("SM_KnightLongsword_Crossguard", (0.215, 0.024, 0.026), (0.0, 0.0, 0.075))
    add_box("SM_KnightLongsword_Ruby",       (0.015, 0.028, 0.015), (0.0, 0.0, 0.075))
    add_box("SM_KnightLongsword_Grip",       (0.032, 0.023, 0.125), (0.0, 0.0, 0.000))
    add_box("SM_KnightLongsword_Pommel",     (0.046, 0.024, 0.062), (0.0, 0.0, -0.094))


def main():
    clear_scene()
    scene = bpy.context.scene
    hero_col = get_or_create_collection("Hero_Sword")
    studio_col = get_or_create_collection("Lookdev_Studio")

    configure_render_and_compositor(scene)
    build_golden_hour_world(scene)
    build_studio_lights_and_pedestal(studio_col)
    build_camera_rig(scene, studio_col)
    build_gate1_sword_blockout(hero_col)

    os.makedirs(BLEND_DIR, exist_ok=True)
    out_blend = os.path.join(BLEND_DIR, "sword_v01.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {
        "saved": out_blend,
        "hero_objects": [o.name for o in hero_col.objects],
        "studio_objects": [o.name for o in studio_col.objects],
        "markers": [(m.name, m.frame, m.camera.name if m.camera else None) for m in scene.timeline_markers],
    }


result = main()
