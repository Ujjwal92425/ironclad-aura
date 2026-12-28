"""Gate 3: Indian Medieval Rajput Koftgari Art, Battle-Worn PBR Materials, Subtle Blood & 2K Baking.

Synthesizes crisp NumPy Indian Medieval Rajput engraving/chasing maps:
  - `textures/rajput_koftgari_steel.png` — 16-petal Padma lotus mandala, Suryavanshi radiant rays &
                                           Rajput geometric star-vine border etched into steel field
  - `textures/rajput_rim_chasing.png`    — Rajput Kairi (paisley) & lotus vine chasing for antique gold rim
Authors 5 museum-grade procedural PBR materials:
  1. Mat_Shield_SteelField    — Weathered blue-grey forged steel (#5C6D7E), battle scratches, subtle
                                Rajput Koftgari gold-bronze damascene inlay & restrained battle blood
  2. Mat_Shield_AntiqueGold   — Tarnished antique gold/brass with AO crevices, worn burnished edges &
                                recessed Rajput Kairi/lotus chasing
  3. Mat_Shield_CrimsonEnamel — Aged weathered oxblood-crimson enamel/lacquer with fine crackle & AO
  4. Mat_Shield_BackLeather   — Diamond-quilted Rajput Dhal cushion & cracked aged brown arm straps
  5. Mat_Shield_DarkIron      — Hammered blackened forged iron back brace
Bakes 6 unified 2K PBR maps + glTF-packed ORM (`shield_orm.png`) and saves `shield_v03.blend`.
"""
import math
import os
import numpy as np
import bpy

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield"
)
TEX_DIR = os.path.join(ASSET_DIR, "textures")
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(ARCHIVE_DIR, exist_ok=True)


def save_grayscale_mask(arr_01, name, filepath):
    """Save a 2D [0..1] float32 NumPy array as a Blender Non-Color PNG image."""
    h, w = arr_01.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    c = np.clip(arr_01, 0.0, 1.0)
    rgba[:, :, 0] = c
    rgba[:, :, 1] = c
    rgba[:, :, 2] = c
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def generate_rajput_koftgari_steel_map(size=1024):
    """Synthesize Rajput Padma Lotus Mandala + Suryavanshi Rays + Jali border etching for steel field."""
    # Maps Object X in [-0.34, +0.34], Z in [-0.47, +0.47]
    xs = np.linspace(-0.34, 0.34, size, dtype=np.float32)
    zs = np.linspace(-0.47, 0.47, size, dtype=np.float32)
    X, Z = np.meshgrid(xs, zs)

    # Polar coordinates centered on the shield heart (0, 0.00)
    Zc = Z - 0.00
    R = np.hypot(X, Zc)
    TH = np.arctan2(Zc, X)

    etch = np.zeros((size, size), dtype=np.float32)

    # 1. Sacred 16-Petal Rajput Padma Lotus Mandala ring radiating behind the central wreath (r = 0.12..0.28)
    petal_wave = 0.215 + 0.055 * np.abs(np.cos(8.0 * TH))
    petal_outline = np.exp(-((R - petal_wave) / 0.0042) ** 2)
    inner_petal = 0.165 + 0.032 * np.abs(np.sin(8.0 * TH))
    inner_outline = np.exp(-((R - inner_petal) / 0.0038) ** 2)
    # Concentric mandala rings & beaded dots
    ring1 = np.exp(-((R - 0.275) / 0.0035) ** 2)
    ring2 = np.exp(-((R - 0.135) / 0.0035) ** 2)
    dots = np.exp(-(((R - 0.258) / 0.006) ** 2 + ((np.sin(16.0 * TH)) / 0.32) ** 2))
    etch = np.maximum(etch, np.maximum(petal_outline * 0.90, inner_outline * 0.85))
    etch = np.maximum(etch, np.maximum(ring1 * 0.78, np.maximum(ring2 * 0.75, dots * 0.92)))

    # 2. Rajput Suryavanshi Radiant Sunburst Rays (32 alternating long/short etched sunbeams)
    ray_mask = (R > 0.135) & (R < 0.315)
    ray_ang = np.abs(np.sin(16.0 * TH))
    rays = np.exp(-(ray_ang / 0.045) ** 2) * np.clip((0.315 - R) / 0.08, 0.0, 1.0)
    etch = np.maximum(etch, np.where(ray_mask, rays * 0.55, 0.0))

    # 3. Upper & Lower Rajput Lotus-Arch Finial Flourishes tucked neatly under top & above bottom bosses!
    for z_pos, flip in ((0.318, -1.0), (-0.315, 1.0)):
        dx = X / 0.11
        dz = (Z - z_pos) / 0.075
        arch_r = np.hypot(dx, dz)
        arch = np.exp(-((arch_r - 0.75) / 0.065) ** 2) * (dz * flip > -0.2)
        trefoil = np.exp(-((np.hypot(dx * 1.4, dz * 1.4) - 0.35) / 0.07) ** 2)
        etch = np.maximum(etch, np.maximum(arch * 0.85, trefoil * 0.88))

    # 4. Organic ancient battle-wear fade so the 400-year-old Koftgari inlay feels authentic & worn
    rng = np.random.default_rng(108)
    coarse = rng.uniform(0.35, 1.0, (24, 24)).astype(np.float32)
    yi = np.linspace(0, 23, size); xi = np.linspace(0, 23, size)
    y0 = np.floor(yi).astype(int); x0 = np.floor(xi).astype(int)
    y1 = np.minimum(y0 + 1, 23); x1 = np.minimum(x0 + 1, 23)
    wy = (yi - y0)[:, None]; wx = (xi - x0)[None, :]
    wear = ((1 - wy) * ((1 - wx) * coarse[y0][:, x0] + wx * coarse[y0][:, x1])
            + wy * ((1 - wx) * coarse[y1][:, x0] + wx * coarse[y1][:, x1]))
    etch = np.clip(etch * wear, 0.0, 1.0)

    fp = os.path.join(TEX_DIR, "rajput_koftgari_steel.png")
    return save_grayscale_mask(etch, "Rajput_Koftgari_Steel", fp), fp


def generate_rajput_rim_chasing_map(size=1024):
    """Synthesize seamless Indian Medieval Rajput Kairi (paisley) & Padma lotus vine chasing for antique gold."""
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, dtype=np.float32)
    U, V = np.meshgrid(u, v)
    tau = 2.0 * math.pi

    # Flowing Rajput vine scroll wave
    vine1 = np.exp(-((((V * 4.0) % 1.0) - (0.5 + 0.22 * np.sin(U * 4.0 * tau))) / 0.055) ** 2)
    vine2 = np.exp(-((((V * 4.0) % 1.0) - (0.5 - 0.22 * np.sin(U * 4.0 * tau))) / 0.055) ** 2)

    # Stylized Rajput Kairi (paisley teardrop) / lotus-bud motifs nestled inside every vine wave
    cu = ((U * 4.0) % 1.0) - 0.5
    cv = ((V * 4.0) % 1.0) - 0.5
    # Teardrop Kairi curve
    kr = np.hypot(cu * 1.6, (cv - 0.08 * np.sin(cu * 8.0)) * 1.9)
    kairi_ring = np.exp(-((kr - 0.28) / 0.055) ** 2)
    kairi_dot  = np.exp(-(kr / 0.09) ** 2)

    # Fine beaded Rajput border dots along edges of each chasing band
    bead_line = np.exp(-((np.abs(cv) - 0.42) / 0.032) ** 2) * (0.5 + 0.5 * np.cos(U * 24.0 * tau))

    chasing = np.maximum(np.maximum(vine1, vine2) * 0.88, np.maximum(kairi_ring * 0.92, np.maximum(kairi_dot * 0.85, bead_line * 0.78)))
    fp = os.path.join(TEX_DIR, "rajput_rim_chasing.png")
    return save_grayscale_mask(chasing, "Rajput_Rim_Chasing", fp), fp


def clear_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m


# ---------------------------------------------------------------------------
# 1. WEATHERED BLUE-GREY STEEL + RAJPUT KOFTGARI + SUBTLE BATTLE BLOOD
# ---------------------------------------------------------------------------
def build_steel_field_material(koftgari_img):
    """Author hammered blue-grey weathered steel with Rajput Koftgari inlay, scratches & subtle blood."""
    mat = clear_mat("Mat_Shield_SteelField")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1550, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1140, 40)

    # Toggleable subtle blood control (user requested "less blood", default 0.30!)
    blood_ctrl = nodes.new("ShaderNodeValue")
    blood_ctrl.name = "Blood_Intensity"
    blood_ctrl.label = "Blood_Intensity"
    blood_ctrl.outputs[0].default_value = 0.30
    blood_ctrl.location = (-360, -560)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1850, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1600, 420)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Map Object (X, Z) -> UV for Rajput Koftgari mandala etching
    map_u = nodes.new("ShaderNodeMapRange")
    map_u.clamp = True
    map_u.location = (-1320, 620)
    map_u.inputs["From Min"].default_value = -0.34
    map_u.inputs["From Max"].default_value = 0.34
    links.new(sep.outputs["X"], map_u.inputs["Value"])

    map_v = nodes.new("ShaderNodeMapRange")
    map_v.clamp = True
    map_v.location = (-1320, 420)
    map_v.inputs["From Min"].default_value = -0.47
    map_v.inputs["From Max"].default_value = 0.47
    links.new(sep.outputs["Z"], map_v.inputs["Value"])

    comb = nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-1060, 520)
    links.new(map_u.outputs["Result"], comb.inputs["X"])
    links.new(map_v.outputs["Result"], comb.inputs["Y"])

    tex_kof = nodes.new("ShaderNodeTexImage")
    tex_kof.image = koftgari_img
    tex_kof.extension = "CLIP"
    tex_kof.location = (-820, 560)
    links.new(comb.outputs["Vector"], tex_kof.inputs["Vector"])

    # Cool blue-grey weathered steel base variation (matches reference's #5C6D7E mottled blue steel!)
    n_steel = nodes.new("ShaderNodeTexNoise")
    n_steel.location = (-1320, 120)
    n_steel.inputs["Scale"].default_value = 9.0
    n_steel.inputs["Detail"].default_value = 12.0
    n_steel.inputs["Roughness"].default_value = 0.72
    n_steel.inputs["Distortion"].default_value = 0.45
    links.new(tc.outputs["Object"], n_steel.inputs["Vector"])

    steel_ramp = nodes.new("ShaderNodeValToRGB")
    steel_ramp.location = (-1020, 120)
    steel_ramp.color_ramp.elements[0].position = 0.22
    steel_ramp.color_ramp.elements[0].color = (0.048, 0.068, 0.088, 1.0)  # Deep slate blue-iron
    e_mid = steel_ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.145, 0.195, 0.245, 1.0)                             # Reference blue-grey forged steel
    steel_ramp.color_ramp.elements[2].position = 0.85
    steel_ramp.color_ramp.elements[2].color = (0.285, 0.340, 0.395, 1.0) # Burnished steel wear patches
    links.new(n_steel.outputs["Fac"], steel_ramp.inputs["Fac"])

    # Warm rust-bronze age tarnish specks near edges/pits (matches warm mottled flecks in reference!)
    n_tarn = nodes.new("ShaderNodeTexNoise")
    n_tarn.location = (-1320, -100)
    n_tarn.inputs["Scale"].default_value = 18.0
    n_tarn.inputs["Detail"].default_value = 10.0
    n_tarn.inputs["Distortion"].default_value = 0.8
    links.new(tc.outputs["Object"], n_tarn.inputs["Vector"])

    tarn_ramp = nodes.new("ShaderNodeValToRGB")
    tarn_ramp.location = (-1020, -100)
    tarn_ramp.color_ramp.elements[0].position = 0.58
    tarn_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    tarn_ramp.color_ramp.elements[1].position = 0.76
    tarn_ramp.color_ramp.elements[1].color = (0.48, 0.48, 0.48, 1.0)
    links.new(n_tarn.outputs["Fac"], tarn_ramp.inputs["Fac"])

    # Vertical & diagonal battle scratches (authentic sword-clash marks matching reference!)
    map_sc = nodes.new("ShaderNodeMapping")
    map_sc.location = (-1560, -320)
    map_sc.inputs["Rotation"].default_value = (0.0, math.radians(12.0), 0.0)
    map_sc.inputs["Scale"].default_value = (42.0, 42.0, 3.2)
    links.new(tc.outputs["Object"], map_sc.inputs["Vector"])

    n_sc = nodes.new("ShaderNodeTexNoise")
    n_sc.location = (-1320, -320)
    n_sc.inputs["Scale"].default_value = 9.0
    n_sc.inputs["Detail"].default_value = 8.0
    n_sc.inputs["Distortion"].default_value = 0.4
    links.new(map_sc.outputs["Vector"], n_sc.inputs["Vector"])

    sc_ramp = nodes.new("ShaderNodeValToRGB")
    sc_ramp.location = (-1020, -320)
    sc_ramp.color_ramp.elements[0].position = 0.68
    sc_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    sc_ramp.color_ramp.elements[1].position = 0.76
    sc_ramp.color_ramp.elements[1].color = (0.65, 0.65, 0.65, 1.0)
    links.new(n_sc.outputs["Fac"], sc_ramp.inputs["Fac"])

    # Ambient Occlusion grounding every gold filigree scroll & rim border onto the steel!
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-820, 820)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.055

    # Mix Steel -> Bronze Tarnish -> Subtle Rajput Koftgari Gold-Inlay Etching -> Battle Scratches -> AO
    mix_tarn = nodes.new("ShaderNodeMix")
    mix_tarn.data_type = "RGBA"
    mix_tarn.location = (-520, 180)
    mix_tarn.inputs["B"].default_value = (0.11, 0.072, 0.042, 1.0)  # Aged bronze-oxide tarnish
    links.new(tarn_ramp.outputs["Color"], mix_tarn.inputs["Factor"])
    links.new(steel_ramp.outputs["Color"], mix_tarn.inputs["A"])

    # Rajput Koftgari gold-wire damascene inlay (warm antique gold glint subtly recessed into blue steel!)
    kof_fac = nodes.new("ShaderNodeMath")
    kof_fac.operation = "MULTIPLY"
    kof_fac.location = (-520, 480)
    kof_fac.inputs[1].default_value = 0.58
    links.new(tex_kof.outputs["Color"], kof_fac.inputs[0])

    mix_kof = nodes.new("ShaderNodeMix")
    mix_kof.data_type = "RGBA"
    mix_kof.location = (-260, 260)
    mix_kof.inputs["B"].default_value = (0.34, 0.24, 0.10, 1.0)  # Aged Koftgari gold inlay
    links.new(kof_fac.outputs["Value"], mix_kof.inputs["Factor"])
    links.new(mix_tarn.outputs["Result"], mix_kof.inputs["A"])

    mix_sc = nodes.new("ShaderNodeMix")
    mix_sc.data_type = "RGBA"
    mix_sc.location = (-20, 260)
    mix_sc.inputs["B"].default_value = (0.58, 0.62, 0.66, 1.0)
    links.new(sc_ramp.outputs["Color"], mix_sc.inputs["Factor"])
    links.new(mix_kof.outputs["Result"], mix_sc.inputs["A"])

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (220, 260)
    mix_ao.inputs["Factor"].default_value = 0.80
    links.new(mix_sc.outputs["Result"], mix_ao.inputs["A"])
    links.new(ao.outputs["Color"], mix_ao.inputs["B"])

    # Steel roughness: weathered matte-satin (0.30–0.56), crisp bright scratches (0.18)
    steel_r = nodes.new("ShaderNodeMapRange")
    steel_r.clamp = True
    steel_r.location = (-520, -40)
    steel_r.inputs["From Min"].default_value = 0.2
    steel_r.inputs["From Max"].default_value = 0.8
    steel_r.inputs["To Min"].default_value = 0.28
    steel_r.inputs["To Max"].default_value = 0.56
    links.new(n_steel.outputs["Fac"], steel_r.inputs["Value"])

    # --- SUBTLE RESTRAINED BATTLE BLOOD (Lower-flank combat spatter only, ZERO white halo!) ---
    # Concentrates lightly along lower shield flanks (z < -0.05) so center Rajput art stays clean!
    z_low = nodes.new("ShaderNodeMapRange")
    z_low.clamp = True
    z_low.location = (-1320, -640)
    z_low.inputs["From Min"].default_value = -0.38
    z_low.inputs["From Max"].default_value = 0.08
    z_low.inputs["To Min"].default_value = 1.0
    z_low.inputs["To Max"].default_value = 0.05
    links.new(sep.outputs["Z"], z_low.inputs["Value"])

    n_blood = nodes.new("ShaderNodeTexNoise")
    n_blood.location = (-1320, -860)
    n_blood.inputs["Scale"].default_value = 14.0
    n_blood.inputs["Detail"].default_value = 12.0
    n_blood.inputs["Roughness"].default_value = 0.78
    n_blood.inputs["Distortion"].default_value = 2.0
    links.new(tc.outputs["Object"], n_blood.inputs["Vector"])

    b_prod = nodes.new("ShaderNodeMath")
    b_prod.operation = "MULTIPLY"
    b_prod.location = (-1040, -760)
    links.new(n_blood.outputs["Fac"], b_prod.inputs[0])
    links.new(z_low.outputs["Result"], b_prod.inputs[1])

    # Tight razor-crisp spatter threshold (only top ~12% peaks -> restrained realistic battle flecks!)
    b_ramp = nodes.new("ShaderNodeValToRGB")
    b_ramp.location = (-780, -760)
    b_ramp.color_ramp.elements[0].position = 0.56
    b_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    b_ramp.color_ramp.elements[1].position = 0.585
    b_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(b_prod.outputs["Value"], b_ramp.inputs["Fac"])

    blood_mask = nodes.new("ShaderNodeMath")
    blood_mask.operation = "MULTIPLY"
    blood_mask.use_clamp = True
    blood_mask.location = (-240, -720)
    links.new(b_ramp.outputs["Color"], blood_mask.inputs[0])
    links.new(blood_ctrl.outputs[0], blood_mask.inputs[1])

    # Color-before-metallic anti-halo transition
    col_b_fac = nodes.new("ShaderNodeMath")
    col_b_fac.operation = "POWER"
    col_b_fac.use_clamp = True
    col_b_fac.location = (60, -640)
    col_b_fac.inputs[1].default_value = 0.35
    links.new(blood_mask.outputs["Value"], col_b_fac.inputs[0])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (620, 220)
    final_col.inputs["B"].default_value = (0.085, 0.004, 0.005, 1.0)  # Dark dried crimson blood flecks
    links.new(col_b_fac.outputs["Value"], final_col.inputs["Factor"])
    links.new(mix_ao.outputs["Result"], final_col.inputs["A"])

    final_met = nodes.new("ShaderNodeMapRange")
    final_met.name = "OUT_Metallic"
    final_met.clamp = True
    final_met.location = (620, 20)
    final_met.inputs["From Min"].default_value = 0.35
    final_met.inputs["From Max"].default_value = 0.85
    final_met.inputs["To Min"].default_value = 0.90
    final_met.inputs["To Max"].default_value = 0.0
    links.new(blood_mask.outputs["Value"], final_met.inputs["Value"])

    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (620, -180)
    final_rough.inputs["B"].default_value = 0.24
    links.new(blood_mask.outputs["Value"], final_rough.inputs["Factor"])
    links.new(steel_r.outputs["Result"], final_rough.inputs["A"])

    # Micro-relief height: hammered steel + scratches + recessed Rajput Koftgari engraving
    vor_ham = nodes.new("ShaderNodeTexVoronoi")
    vor_ham.feature = "SMOOTH_F1"
    vor_ham.location = (-820, -480)
    vor_ham.inputs["Scale"].default_value = 48.0
    links.new(tc.outputs["Object"], vor_ham.inputs["Vector"])

    h_kof = nodes.new("ShaderNodeMath")
    h_kof.operation = "MULTIPLY"
    h_kof.location = (60, -420)
    h_kof.inputs[1].default_value = -0.55
    links.new(tex_kof.outputs["Color"], h_kof.inputs[0])

    h_ham = nodes.new("ShaderNodeMath")
    h_ham.operation = "MULTIPLY"
    h_ham.location = (60, -280)
    h_ham.inputs[1].default_value = 0.35
    links.new(vor_ham.outputs["Distance"], h_ham.inputs[0])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "ADD"
    final_height.name = "OUT_Height"
    final_height.location = (620, -380)
    links.new(h_ham.outputs["Value"], final_height.inputs[0])
    links.new(h_kof.outputs["Value"], final_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (880, -340)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0014
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs["Result"], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 2. TARNISHED ANTIQUE GOLD + RAJPUT KAIRI CHASING (Rim, Bosses, Filigree, Crest)
# ---------------------------------------------------------------------------
def build_antique_gold_material(chasing_img):
    """Author tarnished medieval antique gold with AO oxidation, worn burnished edges & Rajput Kairi chasing."""
    mat = clear_mat("Mat_Shield_AntiqueGold")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1500, 0)
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1500, 460)

    # Box-projected Rajput Kairi (paisley) & lotus vine chasing masked off sharp worn raised ridges!
    map_ch = nodes.new("ShaderNodeMapping")
    map_ch.location = (-1220, 220)
    map_ch.inputs["Scale"].default_value = (12.0, 12.0, 12.0)
    links.new(tc.outputs["Object"], map_ch.inputs["Vector"])

    tex_ch = nodes.new("ShaderNodeTexImage")
    tex_ch.image = chasing_img
    tex_ch.projection = "BOX"
    tex_ch.projection_blend = 0.25
    tex_ch.location = (-960, 260)
    links.new(map_ch.outputs["Vector"], tex_ch.inputs["Vector"])

    # Protect sharp raised ridges from chasing (centuries of handling polish crests smooth!)
    edge_protect = nodes.new("ShaderNodeMapRange")
    edge_protect.clamp = True
    edge_protect.location = (-960, 520)
    edge_protect.inputs["From Min"].default_value = 0.505
    edge_protect.inputs["From Max"].default_value = 0.550
    edge_protect.inputs["To Min"].default_value = 1.0
    edge_protect.inputs["To Max"].default_value = 0.12
    links.new(geom.outputs["Pointiness"], edge_protect.inputs["Value"])

    chasing_worn = nodes.new("ShaderNodeMath")
    chasing_worn.operation = "MULTIPLY"
    chasing_worn.location = (-660, 340)
    links.new(tex_ch.outputs["Color"], chasing_worn.inputs[0])
    links.new(edge_protect.outputs["Result"], chasing_worn.inputs[1])

    # Ambient Occlusion for rich blackened bronze/gold crevice depth
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-960, 760)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.032

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-660, 760)
    ao_ramp.color_ramp.elements[0].position = 0.25
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.85
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # Hammered antique bronze mottling + fine pitting
    n_age = nodes.new("ShaderNodeTexNoise")
    n_age.location = (-960, -80)
    n_age.inputs["Scale"].default_value = 26.0
    n_age.inputs["Detail"].default_value = 12.0
    n_age.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], n_age.inputs["Vector"])

    vor_ham = nodes.new("ShaderNodeTexVoronoi")
    vor_ham.feature = "SMOOTH_F1"
    vor_ham.location = (-960, -320)
    vor_ham.inputs["Scale"].default_value = 95.0
    links.new(tc.outputs["Object"], vor_ham.inputs["Vector"])

    # Antique gold color ramp (tarnished aged bronze -> rich royal burnished medieval gold!)
    gold_var = nodes.new("ShaderNodeValToRGB")
    gold_var.location = (-660, -40)
    gold_var.color_ramp.elements[0].position = 0.25
    gold_var.color_ramp.elements[0].color = (0.145, 0.095, 0.032, 1.0)  # Dark aged antique bronze
    gold_var.color_ramp.elements[1].position = 0.78
    gold_var.color_ramp.elements[1].color = (0.560, 0.390, 0.140, 1.0)  # Warm burnished royal gold
    links.new(n_age.outputs["Fac"], gold_var.inputs["Fac"])

    # Darken recessed AO cavities
    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.location = (-260, 260)
    mix_ao.inputs["A"].default_value = (0.025, 0.017, 0.007, 1.0)  # Deep oxidized bronze-black crevice
    links.new(ao_ramp.outputs["Color"], mix_ao.inputs["Factor"])
    links.new(gold_var.outputs["Color"], mix_ao.inputs["B"])

    # Darken recessed Rajput Kairi chased grooves
    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (220, 260)
    final_col.inputs["B"].default_value = (0.018, 0.012, 0.005, 1.0)
    links.new(chasing_worn.outputs["Value"], final_col.inputs["Factor"])
    links.new(mix_ao.outputs["Result"], final_col.inputs["A"])

    # Metallic: 0.96 on gold, 0.55 inside deeply oxidized chased grooves
    final_met = nodes.new("ShaderNodeMix")
    final_met.data_type = "FLOAT"
    final_met.name = "OUT_Metallic"
    final_met.location = (220, 40)
    final_met.inputs["A"].default_value = 0.96
    final_met.inputs["B"].default_value = 0.52
    links.new(chasing_worn.outputs["Value"], final_met.inputs["Factor"])

    # Roughness: 0.22–0.36 burnished gold crests, 0.68 inside dark AO & chased recesses
    r_ao = nodes.new("ShaderNodeMapRange")
    r_ao.clamp = True
    r_ao.location = (-260, -140)
    r_ao.inputs["To Min"].default_value = 0.66
    r_ao.inputs["To Max"].default_value = 0.24
    links.new(ao_ramp.outputs["Color"], r_ao.inputs["Value"])

    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (220, -160)
    final_rough.inputs["B"].default_value = 0.68
    links.new(chasing_worn.outputs["Value"], final_rough.inputs["Factor"])
    links.new(r_ao.outputs["Result"], final_rough.inputs["A"])

    # Hammered + chiseled Rajput Kairi height
    h_ch = nodes.new("ShaderNodeMath")
    h_ch.operation = "MULTIPLY"
    h_ch.location = (-260, -380)
    h_ch.inputs[1].default_value = -0.65
    links.new(chasing_worn.outputs["Value"], h_ch.inputs[0])

    h_ham = nodes.new("ShaderNodeMath")
    h_ham.operation = "MULTIPLY"
    h_ham.location = (-260, -520)
    h_ham.inputs[1].default_value = 0.35
    links.new(vor_ham.outputs["Distance"], h_ham.inputs[0])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "ADD"
    final_height.name = "OUT_Height"
    final_height.location = (220, -400)
    links.new(h_ham.outputs["Value"], final_height.inputs[0])
    links.new(h_ch.outputs["Value"], final_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (580, -340)
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.0014
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs["Result"], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. AGED ROYAL CRIMSON ENAMEL (Inner Escutcheon Field)
# ---------------------------------------------------------------------------
def build_crimson_enamel_material():
    """Author weathered royal Rajput oxblood-crimson enamel/lacquer with subtle crackle & AO."""
    mat = clear_mat("Mat_Shield_CrimsonEnamel")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)

    n_pat = nodes.new("ShaderNodeTexNoise")
    n_pat.location = (-760, 120)
    n_pat.inputs["Scale"].default_value = 28.0
    n_pat.inputs["Detail"].default_value = 10.0
    n_pat.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], n_pat.inputs["Vector"])

    vor_cr = nodes.new("ShaderNodeTexVoronoi")
    vor_cr.feature = "DISTANCE_TO_EDGE"
    vor_cr.location = (-760, -160)
    vor_cr.inputs["Scale"].default_value = 160.0
    links.new(tc.outputs["Object"], vor_cr.inputs["Vector"])

    cr_ramp = nodes.new("ShaderNodeValToRGB")
    cr_ramp.location = (-500, -160)
    cr_ramp.color_ramp.elements[0].position = 0.0
    cr_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_ramp.color_ramp.elements[1].position = 0.06
    cr_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_cr.outputs["Distance"], cr_ramp.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-760, 380)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.035

    col_var = nodes.new("ShaderNodeValToRGB")
    col_var.location = (-480, 140)
    col_var.color_ramp.elements[0].position = 0.25
    col_var.color_ramp.elements[0].color = (0.085, 0.012, 0.011, 1.0)  # Deep aged oxblood
    col_var.color_ramp.elements[1].position = 0.78
    col_var.color_ramp.elements[1].color = (0.215, 0.032, 0.028, 1.0)  # Muted antique crimson matching reference
    links.new(n_pat.outputs["Fac"], col_var.inputs["Fac"])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.blend_type = "MULTIPLY"
    final_col.name = "OUT_BaseColor"
    final_col.location = (180, 240)
    final_col.inputs["Factor"].default_value = 0.85
    links.new(col_var.outputs["Color"], final_col.inputs["A"])
    links.new(ao.outputs["Color"], final_col.inputs["B"])

    final_met = nodes.new("ShaderNodeValue")
    final_met.name = "OUT_Metallic"
    final_met.outputs[0].default_value = 0.05
    final_met.location = (180, 20)

    final_rough = nodes.new("ShaderNodeMapRange")
    final_rough.name = "OUT_Roughness"
    final_rough.clamp = True
    final_rough.location = (180, -140)
    final_rough.inputs["To Min"].default_value = 0.42
    final_rough.inputs["To Max"].default_value = 0.68
    links.new(n_pat.outputs["Fac"], final_rough.inputs["Value"])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "MULTIPLY"
    final_height.name = "OUT_Height"
    final_height.location = (180, -340)
    final_height.inputs[1].default_value = -0.35
    links.new(cr_ramp.outputs["Color"], final_height.inputs[0])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (420, -320)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.0008
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.32

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs[0], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 4. BACK LEATHER (Rajput Quilted Cushion & Cracked Aged Forearm Straps)
# ---------------------------------------------------------------------------
def build_back_leather_material():
    """Author cracked aged dark-brown saddle leather with subtle diamond quilting on back pad."""
    mat = clear_mat("Mat_Shield_BackLeather")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1100, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (740, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1180, 0)

    vor_cr = nodes.new("ShaderNodeTexVoronoi")
    vor_cr.feature = "DISTANCE_TO_EDGE"
    vor_cr.location = (-860, -180)
    vor_cr.inputs["Scale"].default_value = 130.0
    links.new(tc.outputs["Object"], vor_cr.inputs["Vector"])

    cr_ramp = nodes.new("ShaderNodeValToRGB")
    cr_ramp.location = (-580, -180)
    cr_ramp.color_ramp.elements[0].position = 0.0
    cr_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cr_ramp.color_ramp.elements[1].position = 0.08
    cr_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_cr.outputs["Distance"], cr_ramp.inputs["Fac"])

    n_mot = nodes.new("ShaderNodeTexNoise")
    n_mot.location = (-860, 120)
    n_mot.inputs["Scale"].default_value = 34.0
    n_mot.inputs["Detail"].default_value = 10.0
    links.new(tc.outputs["Object"], n_mot.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-860, 380)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.045

    col_v = nodes.new("ShaderNodeValToRGB")
    col_v.location = (-560, 120)
    col_v.color_ramp.elements[0].position = 0.25
    col_v.color_ramp.elements[0].color = (0.024, 0.008, 0.004, 1.0)
    col_v.color_ramp.elements[1].position = 0.80
    col_v.color_ramp.elements[1].color = (0.072, 0.025, 0.012, 1.0)
    links.new(n_mot.outputs["Fac"], col_v.inputs["Fac"])

    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.blend_type = "MULTIPLY"
    final_col.name = "OUT_BaseColor"
    final_col.location = (200, 240)
    final_col.inputs["Factor"].default_value = 0.80
    links.new(col_v.outputs["Color"], final_col.inputs["A"])
    links.new(ao.outputs["Color"], final_col.inputs["B"])

    final_met = nodes.new("ShaderNodeValue")
    final_met.name = "OUT_Metallic"
    final_met.outputs[0].default_value = 0.0
    final_met.location = (200, 20)

    final_rough = nodes.new("ShaderNodeMapRange")
    final_rough.name = "OUT_Roughness"
    final_rough.clamp = True
    final_rough.location = (200, -140)
    final_rough.inputs["To Min"].default_value = 0.56
    final_rough.inputs["To Max"].default_value = 0.84
    links.new(n_mot.outputs["Fac"], final_rough.inputs["Value"])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "MULTIPLY"
    final_height.name = "OUT_Height"
    final_height.location = (200, -340)
    final_height.inputs[1].default_value = -0.55
    links.new(cr_ramp.outputs["Color"], final_height.inputs[0])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (480, -320)
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.0010
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    bsdf.inputs["Sheen Weight"].default_value = 0.25
    bsdf.inputs["Sheen Roughness"].default_value = 0.58

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs[0], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 5. BACK STRUCTURAL DARK FORGED IRON
# ---------------------------------------------------------------------------
def build_dark_iron_material():
    """Author blackened hand-forged medieval iron for rear cross-brace."""
    mat = clear_mat("Mat_Shield_DarkIron")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tc = nodes.new("ShaderNodeTexCoord")
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 32.0
    n.inputs["Detail"].default_value = 10.0
    links.new(tc.outputs["Object"], n.inputs["Vector"])

    c = nodes.new("ShaderNodeValToRGB")
    c.name = "OUT_BaseColor"
    c.color_ramp.elements[0].color = (0.025, 0.028, 0.032, 1.0)
    c.color_ramp.elements[1].color = (0.095, 0.105, 0.120, 1.0)
    links.new(n.outputs["Fac"], c.inputs["Fac"])

    met = nodes.new("ShaderNodeValue")
    met.name = "OUT_Metallic"
    met.outputs[0].default_value = 0.90

    r = nodes.new("ShaderNodeMapRange")
    r.name = "OUT_Roughness"
    r.clamp = True
    r.inputs["To Min"].default_value = 0.38
    r.inputs["To Max"].default_value = 0.62
    links.new(n.outputs["Fac"], r.inputs["Value"])

    h = nodes.new("ShaderNodeMath")
    h.name = "OUT_Height"
    h.operation = "MULTIPLY"
    h.inputs[1].default_value = 0.35
    links.new(n.outputs["Fac"], h.inputs[0])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0012
    links.new(h.outputs["Value"], bump.inputs["Height"])

    links.new(c.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(met.outputs[0], bsdf.inputs["Metallic"])
    links.new(r.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 6. UNIFIED 2K PBR BAKING + ORM PACKING
# ---------------------------------------------------------------------------
def bake_shield_pbr_maps(scene, hero_objs):
    """Bake 6 unified 2K PBR maps (BaseColor, Metallic, Roughness, Height, Normal, AO) + packed ORM."""
    bpy.context.view_layer.update()
    old_samples = scene.cycles.samples
    old_margin = scene.render.bake.margin
    scene.render.bake.margin = 16
    scene.render.bake.use_clear = True

    res = 2048
    mats = list({s.material for o in hero_objs for s in o.material_slots if s.material})

    def ensure_img(name, cs):
        img = bpy.data.images.get(name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(name, width=res, height=res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = cs
        return img

    def attach_target(img):
        bns = []
        for m in mats:
            nt = m.node_tree
            for n in nt.nodes:
                n.select = False
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            tn.select = True
            nt.nodes.active = tn
            bns.append((nt, tn))
        return bns

    def detach_target(bns):
        for nt, tn in bns:
            nt.nodes.remove(tn)

    def bake_emit_channel(node_name, img_name, fname, cs):
        img = ensure_img(img_name, cs)
        saved, temps = [], []
        for m in mats:
            nt = m.node_tree
            out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            src_n = nt.nodes.get(node_name)
            if out_n.inputs["Surface"].links:
                saved.append((nt, out_n.inputs["Surface"].links[0].from_socket, out_n.inputs["Surface"]))
                nt.links.remove(out_n.inputs["Surface"].links[0])
            em = nt.nodes.new("ShaderNodeEmission")
            if src_n is not None:
                sock = next((src_n.outputs[k] for k in ("Result", "Color", "Value")
                             if k in src_n.outputs and src_n.outputs[k].enabled), src_n.outputs[0])
                nt.links.new(sock, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1.0)
            nt.links.new(em.outputs["Emission"], out_n.inputs["Surface"])
            temps.append((nt, em))

        bns = attach_target(img)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        fp = os.path.join(TEX_DIR, fname)
        img.filepath_raw = fp
        img.file_format = "PNG"
        img.save()

        detach_target(bns)
        for nt, em in temps:
            nt.nodes.remove(em)
        for nt, orig_from, surf_in in saved:
            nt.links.new(orig_from, surf_in)
        return fp

    bpy.ops.object.select_all(action="DESELECT")
    for o in hero_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hero_objs[0]

    baked = {
        "basecolor": bake_emit_channel("OUT_BaseColor", "Shield_BaseColor_2K", "shield_basecolor.png", "sRGB"),
        "metallic":  bake_emit_channel("OUT_Metallic",  "Shield_Metallic_2K",  "shield_metallic.png",  "Non-Color"),
        "roughness": bake_emit_channel("OUT_Roughness", "Shield_Roughness_2K", "shield_roughness.png", "Non-Color"),
        "height":    bake_emit_channel("OUT_Height",    "Shield_Height_2K",    "shield_height.png",    "Non-Color"),
    }

    img_n = ensure_img("Shield_Normal_2K", "Non-Color")
    bns = attach_target(img_n)
    scene.cycles.samples = 8
    bpy.ops.object.bake(type="NORMAL")
    fp_n = os.path.join(TEX_DIR, "shield_normal.png")
    img_n.filepath_raw = fp_n; img_n.file_format = "PNG"; img_n.save()
    detach_target(bns)
    baked["normal"] = fp_n

    img_ao = ensure_img("Shield_AO_2K", "Non-Color")
    bns = attach_target(img_ao)
    scene.cycles.samples = 24
    bpy.ops.object.bake(type="AO")
    fp_ao = os.path.join(TEX_DIR, "shield_ao.png")
    img_ao.filepath_raw = fp_ao; img_ao.file_format = "PNG"; img_ao.save()
    detach_target(bns)
    baked["ao"] = fp_ao

    # Pack ORM (R=AO, G=Roughness, B=Metallic)
    i_ao = bpy.data.images.load(fp_ao, check_existing=False)
    i_r  = bpy.data.images.load(baked["roughness"], check_existing=False)
    i_m  = bpy.data.images.load(baked["metallic"], check_existing=False)
    w, h = i_ao.size[0], i_ao.size[1]
    orm = np.ones((h, w, 4), dtype=np.float32)
    orm[:, :, 0] = np.array(i_ao.pixels[:], dtype=np.float32).reshape((h, w, 4))[:, :, 0]
    orm[:, :, 1] = np.array(i_r.pixels[:],  dtype=np.float32).reshape((h, w, 4))[:, :, 0]
    orm[:, :, 2] = np.array(i_m.pixels[:],  dtype=np.float32).reshape((h, w, 4))[:, :, 0]
    img_orm = ensure_img("Shield_ORM_2K", "Non-Color")
    img_orm.pixels.foreach_set(orm.ravel())
    fp_orm = os.path.join(TEX_DIR, "shield_orm.png")
    img_orm.filepath_raw = fp_orm; img_orm.file_format = "PNG"; img_orm.save()
    for tmp in (i_ao, i_r, i_m):
        bpy.data.images.remove(tmp)
    baked["orm"] = fp_orm

    scene.cycles.samples = old_samples
    scene.render.bake.margin = old_margin
    bpy.ops.object.select_all(action="DESELECT")
    return baked


def main():
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Shield")
    if hero_col is None:
        raise RuntimeError("Hero_Shield collection missing.")

    kof_img, kof_fp = generate_rajput_koftgari_steel_map(1024)
    ch_img, ch_fp   = generate_rajput_rim_chasing_map(1024)

    build_steel_field_material(kof_img)
    build_antique_gold_material(ch_img)
    build_crimson_enamel_material()
    build_back_leather_material()
    build_dark_iron_material()

    hero_objs = [o for o in hero_col.objects if o.type == "MESH"]
    baked = bake_shield_pbr_maps(scene, hero_objs)

    # Make external etching links relative before saving
    for img in (kof_img, ch_img):
        img.filepath = "//../../textures/" + os.path.basename(img.filepath_raw)

    out_blend = os.path.join(ARCHIVE_DIR, "shield_v03.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return {
        "saved": out_blend,
        "rajput_maps": [kof_fp, ch_fp],
        "baked": baked,
    }


result = main()
