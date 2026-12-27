"""Gate 3: Photorealistic PBR Materials, Procedural Textures, Displacement, Blood Stains & 2K Baking.

Builds 4 rich procedural PBR materials on the hero longsword:
  1. Mat_Sword_BladeSteel  — forged steel, fuller patina, directional grind/battle scratches,
                             micro-displacement/bump, and multi-layer wet + dried realistic blood
                             (with toggleable `Blood_Intensity` input, default 1.0)
  2. Mat_Sword_OrnateIron  — blackened antiqued iron with AO crevices, hammered displacement,
                             burnished steel + subtle antique gold edge highlights & fine blood flecks
  3. Mat_Sword_Ruby        — deep pigeon-blood faceted ruby (IOR 1.77, transmission + subtle glow)
  4. Mat_Sword_GripLeather — dark reddish-brown ribbed leather with pebble grain, AO crevices & wear
Also optimizes volumetric studio lighting (fast homogeneous background scatter for rapid OPTIX renders),
packs a clean unified UV atlas, and bakes 2K PBR maps (BaseColor, Normal, Roughness, Metallic, AO, Height)
to `textures/sword/` for lightweight `.glb` export.
Saves `sword_v03.blend`.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

# CHANGE: Resolve modular models/sword/ paths dynamically (safe under both CLI and MCP exec)
ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\sword"
)
TEX_DIR = os.path.join(ASSET_DIR, "textures")
BLEND_DIR = os.path.join(ASSET_DIR, "blend", "archive")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


def get_or_replace_material(name):
    """Create a fresh node-enabled material, replacing any existing one of the same name."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def optimize_world_volumetrics_for_speed(scene):
    """Switch slow infinite heterogeneous world volume to fast backdrop volumetric scatter + crisp mist."""
    # Unlink heterogeneous world volume so Cycles OPTIX renders 10x faster without infinite ray-marching
    world = scene.world
    if world and world.use_nodes:
        nt = world.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        if out and out.inputs["Volume"].links:
            for lk in list(out.inputs["Volume"].links):
                nt.links.remove(lk)

    scene.cycles.volume_bounces = 0
    scene.cycles.max_bounces = 8
    scene.cycles.samples = 96

    # Ensure OPTIX GPU is actively enabled
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cp = prefs.preferences
        cp.compute_device_type = "OPTIX"
        cp.get_devices()
        for dev in cp.devices:
            dev.use = (dev.type == "OPTIX")
    scene.cycles.device = "GPU"

    # Add a fast homogeneous volumetric light-shaft haze curtain strictly BEHIND the sword (y = +0.55..+3.2)
    # Never blocks camera-to-sword rays (audit_scene.py ray_cast stays 100% unobstructed!)
    studio_col = bpy.data.collections.get("Lookdev_Studio")
    vol_name = "Studio_GoldenHazeVolume"
    old_vol = bpy.data.objects.get(vol_name)
    if old_vol:
        m = old_vol.data
        bpy.data.objects.remove(old_vol, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(6.0, 2.8, 3.6), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 2.0, 1.5), verts=bm.verts)
    vmesh = bpy.data.meshes.new(vol_name)
    bm.to_mesh(vmesh)
    bm.free()

    vobj = bpy.data.objects.new(vol_name, vmesh)
    if studio_col:
        studio_col.objects.link(vobj)
    vobj.display_type = "WIRE"
    vobj.visible_shadow = False

    vmat = get_or_replace_material("Mat_GoldenHazeVolume")
    vnt = vmat.node_tree
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vvol = vnt.nodes.new("ShaderNodeVolumePrincipled")
    vvol.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1.0)
    vvol.inputs["Density"].default_value = 0.018
    vvol.inputs["Anisotropy"].default_value = 0.68
    vvol.inputs["Emission Color"].default_value = (1.0, 0.56, 0.22, 1.0)
    vvol.inputs["Emission Strength"].default_value = 0.0025
    vnt.links.new(vvol.outputs["Volume"], vout.inputs["Volume"])
    vobj.data.materials.append(vmat)


# ---------------------------------------------------------------------------
# 1. BLADE MATERIAL: Forged Steel + Fuller Patina + Scratches + Realistic Blood
# ---------------------------------------------------------------------------
def build_blade_material():
    """Author procedural battle-worn forged steel + multi-layer wet & dried realistic blood."""
    mat = get_or_replace_material("Mat_Sword_BladeSteel")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1350, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (950, 40)
    bsdf.inputs["Anisotropic"].default_value = 0.35
    bsdf.inputs["Anisotropic Rotation"].default_value = 0.25

    # Toggleable Blood Intensity control (0.0 = clean forged steel, 1.0 = battle-bloodied Sheet 4)
    blood_ctrl = nodes.new("ShaderNodeValue")
    blood_ctrl.name = "Blood_Intensity"
    blood_ctrl.label = "Blood_Intensity"
    blood_ctrl.outputs[0].default_value = 1.0
    blood_ctrl.location = (-300, -520)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1650, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1420, 260)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # --- A) Directional Forged Grind Grain + Micro-Pitting + Cross Scratches ---
    map_grain = nodes.new("ShaderNodeMapping")
    map_grain.location = (-1420, 60)
    map_grain.inputs["Scale"].default_value = (38.0, 38.0, 2.5)  # Fine vertical grind streaks along blade
    links.new(tc.outputs["Object"], map_grain.inputs["Vector"])

    n_grain = nodes.new("ShaderNodeTexNoise")
    n_grain.location = (-1180, 60)
    n_grain.inputs["Scale"].default_value = 10.0
    n_grain.inputs["Detail"].default_value = 10.0
    n_grain.inputs["Roughness"].default_value = 0.65
    links.new(map_grain.outputs["Vector"], n_grain.inputs["Vector"])

    # Diagonal combat clash scratches across blade edges
    map_scratch = nodes.new("ShaderNodeMapping")
    map_scratch.location = (-1420, -180)
    map_scratch.inputs["Rotation"].default_value = (0.0, math.radians(38.0), 0.0)
    map_scratch.inputs["Scale"].default_value = (4.0, 4.0, 52.0)
    links.new(tc.outputs["Object"], map_scratch.inputs["Vector"])

    n_scratch = nodes.new("ShaderNodeTexNoise")
    n_scratch.location = (-1180, -180)
    n_scratch.inputs["Scale"].default_value = 14.0
    n_scratch.inputs["Detail"].default_value = 8.0
    n_scratch.inputs["Distortion"].default_value = 0.6
    links.new(map_scratch.outputs["Vector"], n_scratch.inputs["Vector"])

    scratch_ramp = nodes.new("ShaderNodeValToRGB")
    scratch_ramp.location = (-940, -180)
    scratch_ramp.color_ramp.elements[0].position = 0.62
    scratch_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    scratch_ramp.color_ramp.elements[1].position = 0.72
    scratch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_scratch.outputs["Fac"], scratch_ramp.inputs["Fac"])

    # Forged micro-pitting noise
    n_pit = nodes.new("ShaderNodeTexNoise")
    n_pit.location = (-1180, 260)
    n_pit.inputs["Scale"].default_value = 85.0
    n_pit.inputs["Detail"].default_value = 12.0
    n_pit.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], n_pit.inputs["Vector"])

    # --- B) Fuller & Ricasso Patina Mask + Honed Edge Brightness ---
    abs_x = nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-1180, 480)
    links.new(sep.outputs["X"], abs_x.inputs[0])

    # Fuller zone: |x| < 0.0085 and z < 0.64
    fuller_x = nodes.new("ShaderNodeMapRange")
    fuller_x.location = (-960, 560)
    fuller_x.clamp = True
    fuller_x.inputs["From Min"].default_value = 0.004
    fuller_x.inputs["From Max"].default_value = 0.011
    fuller_x.inputs["To Min"].default_value = 1.0
    fuller_x.inputs["To Max"].default_value = 0.0
    links.new(abs_x.outputs["Value"], fuller_x.inputs["Value"])

    fuller_z = nodes.new("ShaderNodeMapRange")
    fuller_z.location = (-960, 380)
    fuller_z.clamp = True
    fuller_z.inputs["From Min"].default_value = 0.54
    fuller_z.inputs["From Max"].default_value = 0.68
    fuller_z.inputs["To Min"].default_value = 1.0
    fuller_z.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Z"], fuller_z.inputs["Value"])

    fuller_mask = nodes.new("ShaderNodeMath")
    fuller_mask.operation = "MULTIPLY"
    fuller_mask.location = (-740, 480)
    links.new(fuller_x.outputs["Result"], fuller_mask.inputs[0])
    links.new(fuller_z.outputs["Result"], fuller_mask.inputs[1])

    # Edge gleaming bevel mask (|x| > 0.015 brighter honed edge)
    edge_mask = nodes.new("ShaderNodeMapRange")
    edge_mask.location = (-960, 740)
    edge_mask.clamp = True
    edge_mask.inputs["From Min"].default_value = 0.013
    edge_mask.inputs["From Max"].default_value = 0.022
    edge_mask.inputs["To Min"].default_value = 0.0
    edge_mask.inputs["To Max"].default_value = 1.0
    links.new(abs_x.outputs["Value"], edge_mask.inputs["Value"])

    # AO node for genuine contact darkening inside fuller and near crossguard langet
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-740, 700)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.045

    # Steel color mix: Forged mid-dark steel -> dark patina inside fuller -> bright honed bevel & scratches
    steel_base_ramp = nodes.new("ShaderNodeValToRGB")
    steel_base_ramp.location = (-740, 140)
    steel_base_ramp.color_ramp.elements[0].position = 0.25
    steel_base_ramp.color_ramp.elements[0].color = (0.20, 0.22, 0.25, 1.0)
    steel_base_ramp.color_ramp.elements[1].position = 0.78
    steel_base_ramp.color_ramp.elements[1].color = (0.48, 0.51, 0.56, 1.0)
    links.new(n_grain.outputs["Fac"], steel_base_ramp.inputs["Fac"])

    # Darken fuller patina
    mix_fuller_col = nodes.new("ShaderNodeMix")
    mix_fuller_col.data_type = "RGBA"
    mix_fuller_col.location = (-460, 260)
    mix_fuller_col.inputs["B"].default_value = (0.075, 0.082, 0.095, 1.0)
    links.new(fuller_mask.outputs["Value"], mix_fuller_col.inputs["Factor"])
    links.new(steel_base_ramp.outputs["Color"], mix_fuller_col.inputs["A"])

    # Brighten honed cutting edge
    mix_edge_col = nodes.new("ShaderNodeMix")
    mix_edge_col.data_type = "RGBA"
    mix_edge_col.location = (-220, 260)
    mix_edge_col.inputs["B"].default_value = (0.64, 0.67, 0.72, 1.0)
    links.new(edge_mask.outputs["Result"], mix_edge_col.inputs["Factor"])
    links.new(mix_fuller_col.outputs["Result"], mix_edge_col.inputs["A"])

    # Add fine bright battle scratches
    mix_scratch_col = nodes.new("ShaderNodeMix")
    mix_scratch_col.data_type = "RGBA"
    mix_scratch_col.location = (20, 260)
    mix_scratch_col.inputs["B"].default_value = (0.76, 0.78, 0.82, 1.0)
    sc_fac = nodes.new("ShaderNodeMath")
    sc_fac.operation = "MULTIPLY"
    sc_fac.location = (-220, 20)
    sc_fac.inputs[1].default_value = 0.45
    links.new(scratch_ramp.outputs["Color"], sc_fac.inputs[0])
    links.new(sc_fac.outputs["Value"], mix_scratch_col.inputs["Factor"])
    links.new(mix_edge_col.outputs["Result"], mix_scratch_col.inputs["A"])

    # Multiply subtle AO into steel color
    mix_steel_ao = nodes.new("ShaderNodeMix")
    mix_steel_ao.data_type = "RGBA"
    mix_steel_ao.blend_type = "MULTIPLY"
    mix_steel_ao.location = (240, 260)
    mix_steel_ao.inputs["Factor"].default_value = 0.65
    links.new(mix_scratch_col.outputs["Result"], mix_steel_ao.inputs["A"])
    links.new(ao.outputs["Color"], mix_steel_ao.inputs["B"])

    # Steel roughness: 0.22–0.38 general, 0.52 fuller patina, 0.14 honed edges
    steel_rough = nodes.new("ShaderNodeMapRange")
    steel_rough.location = (-460, 40)
    steel_rough.clamp = True
    steel_rough.inputs["From Min"].default_value = 0.2
    steel_rough.inputs["From Max"].default_value = 0.8
    steel_rough.inputs["To Min"].default_value = 0.20
    steel_rough.inputs["To Max"].default_value = 0.38
    links.new(n_grain.outputs["Fac"], steel_rough.inputs["Value"])

    mix_fuller_r = nodes.new("ShaderNodeMix")
    mix_fuller_r.data_type = "FLOAT"
    mix_fuller_r.location = (-180, -80)
    mix_fuller_r.inputs["B"].default_value = 0.52
    links.new(fuller_mask.outputs["Value"], mix_fuller_r.inputs["Factor"])
    links.new(steel_rough.outputs["Result"], mix_fuller_r.inputs["A"])

    mix_edge_r = nodes.new("ShaderNodeMix")
    mix_edge_r.data_type = "FLOAT"
    mix_edge_r.location = (60, -80)
    mix_edge_r.inputs["B"].default_value = 0.14
    links.new(edge_mask.outputs["Result"], mix_edge_r.inputs["Factor"])
    links.new(mix_fuller_r.outputs["Result"], mix_edge_r.inputs["A"])

    # --- C) MULTI-LAYER REALISTIC BLOOD STAINS (Smears + Splatters + Wet Core / Dried Halo) ---
    # Vertical distribution matching Sheet 4: heaviest on upper half & tip (z=0.45..0.93),
    # mid-blade battle smear (z=0.22..0.52), light droplets near ricasso (z=0.09..0.24)
    z_tip_grad = nodes.new("ShaderNodeMapRange")
    z_tip_grad.location = (-1180, -460)
    z_tip_grad.clamp = True
    z_tip_grad.inputs["From Min"].default_value = 0.16
    z_tip_grad.inputs["From Max"].default_value = 0.88
    z_tip_grad.inputs["To Min"].default_value = 0.22
    z_tip_grad.inputs["To Max"].default_value = 1.05
    links.new(sep.outputs["Z"], z_tip_grad.inputs["Value"])

    # Broad arterial slash smear noise (stretched diagonally along blade length)
    map_smear = nodes.new("ShaderNodeMapping")
    map_smear.location = (-1420, -680)
    map_smear.inputs["Rotation"].default_value = (0.0, math.radians(14.0), 0.0)
    map_smear.inputs["Scale"].default_value = (13.0, 13.0, 3.6)
    links.new(tc.outputs["Object"], map_smear.inputs["Vector"])

    n_smear = nodes.new("ShaderNodeTexNoise")
    n_smear.location = (-1180, -680)
    n_smear.inputs["Scale"].default_value = 2.8
    n_smear.inputs["Detail"].default_value = 12.0
    n_smear.inputs["Roughness"].default_value = 0.68
    n_smear.inputs["Distortion"].default_value = 1.35
    links.new(map_smear.outputs["Vector"], n_smear.inputs["Vector"])

    # Fine blood splatter droplets via Voronoi F1
    vor_drop = nodes.new("ShaderNodeTexVoronoi")
    vor_drop.location = (-1180, -940)
    vor_drop.feature = "F1"
    vor_drop.inputs["Scale"].default_value = 46.0
    vor_drop.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Object"], vor_drop.inputs["Vector"])

    drop_ramp = nodes.new("ShaderNodeValToRGB")
    drop_ramp.location = (-940, -940)
    drop_ramp.color_ramp.elements[0].position = 0.0
    drop_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    drop_ramp.color_ramp.elements[1].position = 0.24
    drop_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_drop.outputs["Distance"], drop_ramp.inputs["Fac"])

    # Cluster gate so droplets cluster naturally near smears rather than polka-dotting evenly
    n_cluster = nodes.new("ShaderNodeTexNoise")
    n_cluster.location = (-1180, -1140)
    n_cluster.inputs["Scale"].default_value = 6.5
    n_cluster.inputs["Detail"].default_value = 5.0
    links.new(tc.outputs["Object"], n_cluster.inputs["Vector"])

    cluster_ramp = nodes.new("ShaderNodeValToRGB")
    cluster_ramp.location = (-940, -1140)
    cluster_ramp.color_ramp.elements[0].position = 0.48
    cluster_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cluster_ramp.color_ramp.elements[1].position = 0.66
    cluster_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_cluster.outputs["Fac"], cluster_ramp.inputs["Fac"])

    drop_masked = nodes.new("ShaderNodeMath")
    drop_masked.operation = "MULTIPLY"
    drop_masked.location = (-720, -980)
    links.new(drop_ramp.outputs["Color"], drop_masked.inputs[0])
    links.new(cluster_ramp.outputs["Color"], drop_masked.inputs[1])

    # Combine smear * z_gradient
    smear_z = nodes.new("ShaderNodeMath")
    smear_z.operation = "MULTIPLY"
    smear_z.location = (-920, -640)
    links.new(n_smear.outputs["Fac"], smear_z.inputs[0])
    links.new(z_tip_grad.outputs["Result"], smear_z.inputs[1])

    # Add localized splatters into raw blood density field
    blood_raw = nodes.new("ShaderNodeMath")
    blood_raw.operation = "MAXIMUM"
    blood_raw.location = (-520, -680)
    links.new(smear_z.outputs["Value"], blood_raw.inputs[0])
    drop_scaled = nodes.new("ShaderNodeMath")
    drop_scaled.operation = "MULTIPLY"
    drop_scaled.location = (-600, -900)
    drop_scaled.inputs[1].default_value = 0.62
    links.new(drop_masked.outputs["Value"], drop_scaled.inputs[0])
    links.new(drop_scaled.outputs["Value"], blood_raw.inputs[1])

    # Outer Dried Coagulated Blood Mask (threshold 0.34 -> 0.44)
    dried_ramp = nodes.new("ShaderNodeValToRGB")
    dried_ramp.location = (-280, -660)
    dried_ramp.color_ramp.elements[0].position = 0.34
    dried_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    dried_ramp.color_ramp.elements[1].position = 0.45
    dried_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(blood_raw.outputs["Value"], dried_ramp.inputs["Fac"])

    # Inner Wet Arterial Fresh Blood Mask (threshold 0.47 -> 0.58)
    wet_ramp = nodes.new("ShaderNodeValToRGB")
    wet_ramp.location = (-280, -900)
    wet_ramp.color_ramp.elements[0].position = 0.47
    wet_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    wet_ramp.color_ramp.elements[1].position = 0.59
    wet_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(blood_raw.outputs["Value"], wet_ramp.inputs["Fac"])

    # Gate both masks by toggleable Blood_Intensity
    blood_mask = nodes.new("ShaderNodeMath")
    blood_mask.operation = "MULTIPLY"
    blood_mask.use_clamp = True
    blood_mask.location = (-20, -660)
    links.new(dried_ramp.outputs["Color"], blood_mask.inputs[0])
    links.new(blood_ctrl.outputs[0], blood_mask.inputs[1])

    wet_mask = nodes.new("ShaderNodeMath")
    wet_mask.operation = "MULTIPLY"
    wet_mask.use_clamp = True
    wet_mask.location = (-20, -880)
    links.new(wet_ramp.outputs["Color"], wet_mask.inputs[0])
    links.new(blood_ctrl.outputs[0], wet_mask.inputs[1])

    # Blood Color: dark coagulated maroon-brown outer -> rich deep arterial crimson core
    blood_col_mix = nodes.new("ShaderNodeMix")
    blood_col_mix.data_type = "RGBA"
    blood_col_mix.location = (240, -660)
    blood_col_mix.inputs["A"].default_value = (0.042, 0.004, 0.004, 1.0)  # Oxidized dried blood
    blood_col_mix.inputs["B"].default_value = (0.210, 0.006, 0.008, 1.0)  # Fresh rich crimson
    links.new(wet_mask.outputs["Value"], blood_col_mix.inputs["Factor"])

    # Final Base Color: Steel -> Blood
    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (560, 220)
    links.new(blood_mask.outputs["Value"], final_col.inputs["Factor"])
    links.new(mix_steel_ao.outputs["Result"], final_col.inputs["A"])
    links.new(blood_col_mix.outputs["Result"], final_col.inputs["B"])

    # Final Metallic: 1.0 on steel -> 0.0 where blood covers steel!
    final_met = nodes.new("ShaderNodeMath")
    final_met.operation = "SUBTRACT"
    final_met.use_clamp = True
    final_met.name = "OUT_Metallic"
    final_met.location = (560, 20)
    final_met.inputs[0].default_value = 1.0
    links.new(blood_mask.outputs["Value"], final_met.inputs[1])

    # Blood Roughness: dried outer ~0.52, fresh wet core ~0.09
    blood_rough_mix = nodes.new("ShaderNodeMix")
    blood_rough_mix.data_type = "FLOAT"
    blood_rough_mix.location = (240, -440)
    blood_rough_mix.inputs["A"].default_value = 0.50
    blood_rough_mix.inputs["B"].default_value = 0.09
    links.new(wet_mask.outputs["Value"], blood_rough_mix.inputs["Factor"])

    # Final Roughness: Steel -> Blood
    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (560, -180)
    links.new(blood_mask.outputs["Value"], final_rough.inputs["Factor"])
    links.new(mix_edge_r.outputs["Result"], final_rough.inputs["A"])
    links.new(blood_rough_mix.outputs["Result"], final_rough.inputs["B"])

    # Wet glossy clearcoat specifically on fresh blood smears
    links.new(wet_mask.outputs["Value"], bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.04

    # --- D) Combined Displacement / Micro-Relief Height (Grind + Pitting - Scratches + Dried Blood Thickness) ---
    h_pit = nodes.new("ShaderNodeMath")
    h_pit.operation = "MULTIPLY"
    h_pit.location = (20, -340)
    h_pit.inputs[1].default_value = 0.25
    links.new(n_pit.outputs["Fac"], h_pit.inputs[0])

    h_sc = nodes.new("ShaderNodeMath")
    h_sc.operation = "MULTIPLY"
    h_sc.location = (20, -480)
    h_sc.inputs[1].default_value = -0.35
    links.new(scratch_ramp.outputs["Color"], h_sc.inputs[0])

    h_metal = nodes.new("ShaderNodeMath")
    h_metal.operation = "ADD"
    h_metal.location = (240, -300)
    links.new(h_pit.outputs["Value"], h_metal.inputs[0])
    links.new(h_sc.outputs["Value"], h_metal.inputs[1])

    # Raised dried blood film thickness
    h_blood = nodes.new("ShaderNodeMath")
    h_blood.operation = "MULTIPLY"
    h_blood.location = (240, -860)
    h_blood.inputs[1].default_value = 0.45
    links.new(blood_mask.outputs["Value"], h_blood.inputs[0])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "ADD"
    final_height.name = "OUT_Height"
    final_height.location = (560, -380)
    links.new(h_metal.outputs["Value"], final_height.inputs[0])
    links.new(h_blood.outputs["Value"], final_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (760, -340)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.0012
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    disp = nodes.new("ShaderNodeDisplacement")
    disp.location = (960, -340)
    disp.inputs["Scale"].default_value = 0.0005
    disp.inputs["Midlevel"].default_value = 0.25
    links.new(final_height.outputs["Value"], disp.inputs["Height"])

    # Wire Principled BSDF -> Output
    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs["Value"], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
    mat.displacement_method = "BUMP"  # Bump-only keeps sharp blade edges artifact-free while preserving height map!
    return mat


# ---------------------------------------------------------------------------
# 2. ORNATE IRON MATERIAL: Crossguard, Pommel & Grip Ferrules
# ---------------------------------------------------------------------------
def build_ornate_iron_material():
    """Author hammered dark blackened iron with burnished steel/antique-gold edge wear & blood flecks."""
    mat = get_or_replace_material("Mat_Sword_OrnateIron")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1200, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1350, 0)
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1350, 380)

    # Edge wear mask from geometry pointiness + ambient occlusion
    point_ramp = nodes.new("ShaderNodeValToRGB")
    point_ramp.location = (-1040, 380)
    point_ramp.color_ramp.elements[0].position = 0.49
    point_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    point_ramp.color_ramp.elements[1].position = 0.56
    point_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(geom.outputs["Pointiness"], point_ramp.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-1040, 620)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.025

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-780, 620)
    ao_ramp.color_ramp.elements[0].position = 0.30
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # Hammered hand-forged dimples + fine grain
    vor_ham = nodes.new("ShaderNodeTexVoronoi")
    vor_ham.location = (-1040, -140)
    vor_ham.feature = "SMOOTH_F1"
    vor_ham.inputs["Scale"].default_value = 140.0
    vor_ham.inputs["Smoothness"].default_value = 0.65
    links.new(tc.outputs["Object"], vor_ham.inputs["Vector"])

    n_micro = nodes.new("ShaderNodeTexNoise")
    n_micro.location = (-1040, 80)
    n_micro.inputs["Scale"].default_value = 65.0
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Color layers: deep blackened crevice patina -> gunmetal dark steel -> burnished silver-bronze edge wear
    mix_cavity = nodes.new("ShaderNodeMix")
    mix_cavity.data_type = "RGBA"
    mix_cavity.location = (-440, 320)
    mix_cavity.inputs["A"].default_value = (0.028, 0.030, 0.036, 1.0)  # Deep oxidized iron crevice
    mix_cavity.inputs["B"].default_value = (0.19, 0.21, 0.24, 1.0)     # Forged dark steel body
    links.new(ao_ramp.outputs["Color"], mix_cavity.inputs["Factor"])

    # Subtle burnished steel + antique bronze accent on sharp beveled crests & fleur-de-lis relief
    mix_edge_wear = nodes.new("ShaderNodeMix")
    mix_edge_wear.data_type = "RGBA"
    mix_edge_wear.location = (-160, 320)
    mix_edge_wear.inputs["B"].default_value = (0.56, 0.53, 0.47, 1.0)  # Warm burnished steel / antique gold kiss
    edge_mul = nodes.new("ShaderNodeMath")
    edge_mul.operation = "MULTIPLY"
    edge_mul.location = (-440, 520)
    links.new(point_ramp.outputs["Color"], edge_mul.inputs[0])
    links.new(ao_ramp.outputs["Color"], edge_mul.inputs[1])
    links.new(edge_mul.outputs["Value"], mix_edge_wear.inputs["Factor"])
    links.new(mix_cavity.outputs["Result"], mix_edge_wear.inputs["A"])

    # Faint dried blood spatter flecks on upper guard area (z > 0.04)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1040, -420)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])
    guard_z = nodes.new("ShaderNodeMapRange")
    guard_z.location = (-820, -420)
    guard_z.clamp = True
    guard_z.inputs["From Min"].default_value = 0.045
    guard_z.inputs["From Max"].default_value = 0.095
    guard_z.inputs["To Min"].default_value = 0.0
    guard_z.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Z"], guard_z.inputs["Value"])

    n_fleck = nodes.new("ShaderNodeTexNoise")
    n_fleck.location = (-820, -640)
    n_fleck.inputs["Scale"].default_value = 34.0
    n_fleck.inputs["Detail"].default_value = 8.0
    n_fleck.inputs["Distortion"].default_value = 0.9
    links.new(tc.outputs["Object"], n_fleck.inputs["Vector"])

    fleck_ramp = nodes.new("ShaderNodeValToRGB")
    fleck_ramp.location = (-580, -640)
    fleck_ramp.color_ramp.elements[0].position = 0.67
    fleck_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    fleck_ramp.color_ramp.elements[1].position = 0.74
    fleck_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(n_fleck.outputs["Fac"], fleck_ramp.inputs["Fac"])

    fleck_mask = nodes.new("ShaderNodeMath")
    fleck_mask.operation = "MULTIPLY"
    fleck_mask.location = (-320, -540)
    links.new(guard_z.outputs["Result"], fleck_mask.inputs[0])
    links.new(fleck_ramp.outputs["Color"], fleck_mask.inputs[1])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (380, 260)
    final_col.inputs["B"].default_value = (0.085, 0.005, 0.006, 1.0)
    links.new(fleck_mask.outputs["Value"], final_col.inputs["Factor"])
    links.new(mix_edge_wear.outputs["Result"], final_col.inputs["A"])

    # Metallic: 0.96 on iron, dropping in deep soot cavities (~0.65) and blood flecks (0.0)
    met_ao = nodes.new("ShaderNodeMapRange")
    met_ao.location = (-160, 40)
    met_ao.clamp = True
    met_ao.inputs["From Min"].default_value = 0.0
    met_ao.inputs["From Max"].default_value = 1.0
    met_ao.inputs["To Min"].default_value = 0.62
    met_ao.inputs["To Max"].default_value = 0.98
    links.new(ao_ramp.outputs["Color"], met_ao.inputs["Value"])

    final_met = nodes.new("ShaderNodeMix")
    final_met.data_type = "FLOAT"
    final_met.name = "OUT_Metallic"
    final_met.location = (380, 40)
    final_met.inputs["B"].default_value = 0.0
    links.new(fleck_mask.outputs["Value"], final_met.inputs["Factor"])
    links.new(met_ao.outputs["Result"], final_met.inputs["A"])

    # Roughness: 0.62 in dark crevices -> 0.24 on burnished highlights
    rough_ao = nodes.new("ShaderNodeMapRange")
    rough_ao.location = (-160, -180)
    rough_ao.clamp = True
    rough_ao.inputs["From Min"].default_value = 0.0
    rough_ao.inputs["From Max"].default_value = 1.0
    rough_ao.inputs["To Min"].default_value = 0.64
    rough_ao.inputs["To Max"].default_value = 0.26
    links.new(ao_ramp.outputs["Color"], rough_ao.inputs["Value"])

    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (380, -180)
    final_rough.inputs["B"].default_value = 0.20
    links.new(edge_mul.outputs["Value"], final_rough.inputs["Factor"])
    links.new(rough_ao.outputs["Result"], final_rough.inputs["A"])

    # Hammered + micro-pitting displacement height
    final_height = nodes.new("ShaderNodeMix")
    final_height.data_type = "FLOAT"
    final_height.name = "OUT_Height"
    final_height.location = (380, -380)
    final_height.inputs["Factor"].default_value = 0.45
    links.new(vor_ham.outputs["Distance"], final_height.inputs["A"])
    links.new(n_micro.outputs["Fac"], final_height.inputs["B"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (600, -340)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0014
    links.new(final_height.outputs["Result"], bump.inputs["Height"])

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs["Result"], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. RUBY GEMSTONE MATERIAL: Faceted Pigeon-Blood Ruby + Subtle Bloom Spark
# ---------------------------------------------------------------------------
def build_ruby_material():
    """Author faceted pigeon-blood ruby with true corundum IOR 1.77 and subtle inner glow."""
    mat = get_or_replace_material("Mat_Sword_Ruby")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    col_node = nodes.new("ShaderNodeRGB")
    col_node.name = "OUT_BaseColor"
    col_node.outputs[0].default_value = (0.48, 0.012, 0.025, 1.0)
    col_node.location = (-80, 220)

    met_node = nodes.new("ShaderNodeValue")
    met_node.name = "OUT_Metallic"
    met_node.outputs[0].default_value = 0.05
    met_node.location = (-80, 40)

    rough_node = nodes.new("ShaderNodeValue")
    rough_node.name = "OUT_Roughness"
    rough_node.outputs[0].default_value = 0.045
    rough_node.location = (-80, -80)

    h_node = nodes.new("ShaderNodeValue")
    h_node.name = "OUT_Height"
    h_node.outputs[0].default_value = 0.5
    h_node.location = (-80, -200)

    bsdf.inputs["IOR"].default_value = 1.77
    bsdf.inputs["Transmission Weight"].default_value = 0.82
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Emission Color"].default_value = (0.85, 0.04, 0.06, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.65  # Triggers subtle golden-hour ruby glint!

    links.new(col_node.outputs[0], bsdf.inputs["Base Color"])
    links.new(met_node.outputs[0], bsdf.inputs["Metallic"])
    links.new(rough_node.outputs[0], bsdf.inputs["Roughness"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 4. RIBBED LEATHER GRIP MATERIAL: Pebble Grain + Oiled Wear + AO Crevices
# ---------------------------------------------------------------------------
def build_leather_material():
    """Author worn reddish-brown wrapped leather grip with pebble pores, AO crevices & palm patina."""
    mat = get_or_replace_material("Mat_Sword_GripLeather")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (720, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1180, 0)

    # Leather pebble pores (Voronoi F1) + macro age mottling (Noise)
    vor_pore = nodes.new("ShaderNodeTexVoronoi")
    vor_pore.location = (-880, -140)
    vor_pore.feature = "F1"
    vor_pore.inputs["Scale"].default_value = 280.0
    links.new(tc.outputs["Object"], vor_pore.inputs["Vector"])

    n_wear = nodes.new("ShaderNodeTexNoise")
    n_wear.location = (-880, 120)
    n_wear.inputs["Scale"].default_value = 22.0
    n_wear.inputs["Detail"].default_value = 9.0
    n_wear.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["Object"], n_wear.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-880, 380)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.014

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-600, 380)
    ao_ramp.color_ramp.elements[0].position = 0.35
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.88
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # Leather base tone: dark oiled mahogany crevice -> warm worn reddish-brown ridge crown
    col_var = nodes.new("ShaderNodeValToRGB")
    col_var.location = (-600, 120)
    col_var.color_ramp.elements[0].position = 0.25
    col_var.color_ramp.elements[0].color = (0.062, 0.019, 0.011, 1.0)
    col_var.color_ramp.elements[1].position = 0.78
    col_var.color_ramp.elements[1].color = (0.155, 0.052, 0.028, 1.0)
    links.new(n_wear.outputs["Fac"], col_var.inputs["Fac"])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (240, 260)
    final_col.inputs["A"].default_value = (0.016, 0.005, 0.003, 1.0)  # Tight wrap crevice shadow
    links.new(ao_ramp.outputs["Color"], final_col.inputs["Factor"])
    links.new(col_var.outputs["Color"], final_col.inputs["B"])

    final_met = nodes.new("ShaderNodeValue")
    final_met.name = "OUT_Metallic"
    final_met.outputs[0].default_value = 0.0
    final_met.location = (240, 40)

    # Roughness: worn palm sheen on raised leather ribs (~0.38) vs matte crevices (~0.78)
    final_rough = nodes.new("ShaderNodeMapRange")
    final_rough.name = "OUT_Roughness"
    final_rough.location = (240, -140)
    final_rough.clamp = True
    final_rough.inputs["From Min"].default_value = 0.0
    final_rough.inputs["From Max"].default_value = 1.0
    final_rough.inputs["To Min"].default_value = 0.78
    final_rough.inputs["To Max"].default_value = 0.36
    links.new(ao_ramp.outputs["Color"], final_rough.inputs["Value"])

    # Pebble grain + fine creases height
    final_height = nodes.new("ShaderNodeMix")
    final_height.data_type = "FLOAT"
    final_height.name = "OUT_Height"
    final_height.location = (240, -340)
    final_height.inputs["Factor"].default_value = 0.35
    links.new(vor_pore.outputs["Distance"], final_height.inputs["A"])
    links.new(n_wear.outputs["Fac"], final_height.inputs["B"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (480, -320)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.0010
    links.new(final_height.outputs["Result"], bump.inputs["Height"])

    bsdf.inputs["Sheen Weight"].default_value = 0.15
    bsdf.inputs["Sheen Roughness"].default_value = 0.55

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs[0], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_materials(mat_blade, mat_iron, mat_ruby, mat_leather):
    """Assign procedural PBR materials cleanly across all 5 hero sword objects."""
    assign_map = {
        "SM_KnightLongsword_Blade":      [mat_blade],
        "SM_KnightLongsword_Crossguard": [mat_iron],
        "SM_KnightLongsword_Ruby":       [mat_ruby],
        "SM_KnightLongsword_Pommel":     [mat_iron],
    }
    for oname, mats in assign_map.items():
        obj = bpy.data.objects.get(oname)
        if obj and obj.type == "MESH":
            obj.data.materials.clear()
            for m in mats:
                obj.data.materials.append(m)

    # Multi-material split on SM_KnightLongsword_Grip: leather wrap center vs steel ferrules top/bottom
    grip = bpy.data.objects.get("SM_KnightLongsword_Grip")
    if grip and grip.type == "MESH":
        grip.data.materials.clear()
        grip.data.materials.append(mat_leather)  # slot 0
        grip.data.materials.append(mat_iron)     # slot 1
        for poly in grip.data.polygons:
            cz = poly.center.z
            poly.material_index = 1 if (cz > 0.0505 or cz < -0.0545) else 0


# ---------------------------------------------------------------------------
# 5. UNIFIED 2K PBR TEXTURE BAKING (for Lightweight Real-Time .glb Export!)
# ---------------------------------------------------------------------------
def create_bake_atlas_and_bake(scene, hero_objs):
    """Pack a single non-overlapping 2K UV atlas across all sword parts and bake 6 PBR maps."""
    # Select all 5 hero meshes and pack their UVs jointly into one unified 0..1 atlas (UVMap)
    bpy.ops.object.select_all(action="DESELECT")
    for o in hero_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55.0), island_margin=0.012, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.012, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Configure bake engine cleanly (Cycles GPU)
    old_samples = scene.cycles.samples
    old_margin = scene.render.bake.margin
    scene.render.bake.margin = 16
    scene.render.bake.use_clear = True

    res = 2048
    mats = list({s.material for o in hero_objs for s in o.material_slots if s.material})

    def ensure_bake_image(name, colorspace):
        img = bpy.data.images.get(name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(name, width=res, height=res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        return img

    def set_active_image_node(img):
        """Attach an isolated Image Texture bake target node to every hero material."""
        bake_nodes = []
        for m in mats:
            nt = m.node_tree
            for n in nt.nodes:
                n.select = False
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            tn.select = True
            nt.nodes.active = tn
            bake_nodes.append((nt, tn))
        return bake_nodes

    def cleanup_bake_nodes(bake_nodes):
        for nt, tn in bake_nodes:
            nt.nodes.remove(tn)

    def bake_channel_via_emit(out_node_name, img_name, filename, colorspace):
        """Temporarily pipe a named PBR channel into Emission and bake cleanly (works on 100% metals!)."""
        img = ensure_bake_image(img_name, colorspace)
        saved_links = []
        temp_emits = []
        for m in mats:
            nt = m.node_tree
            out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            src_n = nt.nodes.get(out_node_name)
            if out_n.inputs["Surface"].links:
                orig_from = out_n.inputs["Surface"].links[0].from_socket
                saved_links.append((nt, orig_from, out_n.inputs["Surface"]))
                nt.links.remove(out_n.inputs["Surface"].links[0])
            em = nt.nodes.new("ShaderNodeEmission")
            if src_n is not None:
                # Pick active output socket (Result, Value, Color, or socket 0)
                out_sock = None
                for cand in ("Result", "Color", "Value"):
                    if cand in src_n.outputs and src_n.outputs[cand].enabled:
                        out_sock = src_n.outputs[cand]
                        break
                if out_sock is None:
                    out_sock = src_n.outputs[0]
                nt.links.new(out_sock, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1.0)
            nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
            temp_emits.append((nt, em))

        bn = set_active_image_node(img)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        fp = os.path.join(TEX_DIR, filename)
        img.filepath_raw = fp
        img.file_format = "PNG"
        img.save()

        # Restore original material surface links cleanly
        cleanup_bake_nodes(bn)
        for nt, em in temp_emits:
            nt.nodes.remove(em)
        for nt, orig_from, surf_in in saved_links:
            nt.links.new(orig_from, surf_in)
        return fp

    # Select all hero objects for multi-object atlas baking
    bpy.ops.object.select_all(action="DESELECT")
    for o in hero_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]

    baked = {}
    baked["basecolor"] = bake_channel_via_emit("OUT_BaseColor", "Sword_BaseColor_2K", "sword_basecolor.png", "sRGB")
    baked["metallic"]  = bake_channel_via_emit("OUT_Metallic",  "Sword_Metallic_2K",  "sword_metallic.png",  "Non-Color")
    baked["roughness"] = bake_channel_via_emit("OUT_Roughness", "Sword_Roughness_2K", "sword_roughness.png", "Non-Color")
    baked["height"]    = bake_channel_via_emit("OUT_Height",    "Sword_Height_2K",    "sword_height.png",    "Non-Color")

    # Native Cycles Tangent-Space Normal Map bake (captures bump/micro-relief + smooth/bevel normals!)
    img_n = ensure_bake_image("Sword_Normal_2K", "Non-Color")
    bn = set_active_image_node(img_n)
    scene.cycles.samples = 8
    bpy.ops.object.bake(type="NORMAL")
    fp_n = os.path.join(TEX_DIR, "sword_normal.png")
    img_n.filepath_raw = fp_n
    img_n.file_format = "PNG"
    img_n.save()
    cleanup_bake_nodes(bn)
    baked["normal"] = fp_n

    # Native Cycles Ambient Occlusion bake (GTAO / contact crevices for realtime engines!)
    img_ao = ensure_bake_image("Sword_AO_2K", "Non-Color")
    bn = set_active_image_node(img_ao)
    scene.cycles.samples = 32
    bpy.ops.object.bake(type="AO")
    fp_ao = os.path.join(TEX_DIR, "sword_ao.png")
    img_ao.filepath_raw = fp_ao
    img_ao.file_format = "PNG"
    img_ao.save()
    cleanup_bake_nodes(bn)
    baked["ao"] = fp_ao

    scene.cycles.samples = old_samples
    scene.render.bake.margin = old_margin
    bpy.ops.object.select_all(action="DESELECT")
    return baked


def main():
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Sword")
    if hero_col is None:
        raise RuntimeError("Hero_Sword collection missing.")

    optimize_world_volumetrics_for_speed(scene)

    mat_blade   = build_blade_material()
    mat_iron    = build_ornate_iron_material()
    mat_ruby    = build_ruby_material()
    mat_leather = build_leather_material()
    assign_materials(mat_blade, mat_iron, mat_ruby, mat_leather)

    hero_objs = [o for o in hero_col.objects if o.type == "MESH"]
    baked_maps = create_bake_atlas_and_bake(scene, hero_objs)

    out_blend = os.path.join(BLEND_DIR, "sword_v03.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {
        "saved": out_blend,
        "baked_maps": baked_maps,
        "materials": [mat_blade.name, mat_iron.name, mat_ruby.name, mat_leather.name],
    }


result = main()
