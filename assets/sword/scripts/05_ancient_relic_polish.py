"""Gate 5 (Surgical Edit): Ancient Medieval Knight Relic Texture & Realistic Weathered Leather Handle.

Upgrades `sword_v04.blend` -> `sword_v05.blend` without changing the lightweight 11,286-tri mesh:
  1. Synthesizes crisp procedural 2D Gothic Knight etching maps via NumPy:
     - `textures/sword/ancient_blade_etch.png` (crusader cross medallion, fuller diamond lattice,
       medieval chevron/runic border inscriptions mapped distortion-free in Object XZ coordinates)
     - `textures/sword/ancient_guard_filigree.png` (chiseled gothic scrollwork, cross-hatching,
       and hammered knightly relief motifs for crossguard, pommel & ferrules)
  2. Upgrades `Mat_Sword_BladeSteel`: recessed darkened acid-etched knight motifs, forged pitting,
     subtle dark iron-oxide/bronze age patina in crevices, preserving layered wet+dried blood on top.
  3. Upgrades `Mat_Sword_OrnateIron`: chiseled ancient filigree engraving, blackened forge-scale
     crevices, subtle antique bronze-oxide age patina, hammered micro-pitting & worn pewter edges.
  4. Upgrades `Mat_Sword_GripLeather`: authentic 4-layer aged leather hide (ultra-fine natural pores,
     organic stress crackle/creases, oil-darkened center palm patina, scuffed dry rib crests & sheen).
Runs `audit_scene.py` and saves `sword_v05.blend`.
"""
import math
import os
import numpy as np
import bpy

# CHANGE: Resolve modular assets/sword/ paths dynamically (safe under both CLI and MCP exec)
ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\assets\sword"
)
TEX_DIR = os.path.join(ASSET_DIR, "textures")
BLEND_DIR = os.path.join(ASSET_DIR, "blend")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(BLEND_DIR, exist_ok=True)


def save_grayscale_mask(arr_01, name, filepath):
    """Save a 2D float32 [0..1] NumPy array cleanly as a Blender Non-Color PNG image."""
    h, w = arr_01.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    clamped = np.clip(arr_01, 0.0, 1.0)
    rgba[:, :, 0] = clamped
    rgba[:, :, 1] = clamped
    rgba[:, :, 2] = clamped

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


def generate_ancient_blade_etch_map(size=1024):
    """Generate crisp gothic medieval knight blade etching height mask (mapped x in [-0.032,0.032], z in [0.07,0.62])."""
    # u = normalized X across blade (-1..+1), v = normalized Z along ricasso/fuller (0..1)
    xs = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    zs = np.linspace(0.0, 1.0, size, dtype=np.float32)
    U, V = np.meshgrid(xs, zs)
    aU = np.abs(U)

    etch = np.zeros((size, size), dtype=np.float32)

    # 1. Double incised border lines flanking the central fuller (|U| ~ 0.25 and 0.44, tapering slightly with Z)
    taper = 1.0 - 0.34 * V
    r_in = 0.23 * taper
    r_out = 0.45 * taper
    z_band = np.clip((V - 0.06) / 0.04, 0.0, 1.0) * np.clip((0.88 - V) / 0.14, 0.0, 1.0)

    line_in = np.exp(-((aU - r_in) / 0.011) ** 2)
    line_out = np.exp(-((aU - r_out) / 0.011) ** 2)
    etch = np.maximum(etch, np.maximum(line_in, line_out) * z_band * 0.92)

    # 2. Ancient gothic diamond-chevron lattice & medieval rune ticks inside the fuller border band
    in_band = (aU > r_in + 0.015) & (aU < r_out - 0.015)
    # Normalize coordinate inside the side band [0..1]
    band_u = np.clip((aU - r_in) / np.maximum(r_out - r_in, 1e-4), 0.0, 1.0)
    # Repeating gothic diamond criss-cross pattern along Z
    zv_rep = (V * 24.0) % 1.0
    d1 = np.abs(band_u - zv_rep)
    d2 = np.abs(band_u - (1.0 - zv_rep))
    lattice = np.maximum(np.exp(-(d1 / 0.085) ** 2), np.exp(-(d2 / 0.085) ** 2))
    # Tiny medieval rivet/quatrefoil punch dots centered in each diamond
    dot_d = np.hypot((band_u - 0.5) * 1.4, (zv_rep - 0.5))
    dots = np.exp(-(dot_d / 0.13) ** 2)
    etch = np.maximum(etch, np.where(in_band, np.maximum(lattice * 0.80, dots * 0.95), 0.0) * z_band)

    # 3. Ancient Knight's Gothic Cross & Arch Medallion etched on the Ricasso (V in [0.05..0.24])
    vc = (V - 0.145) / 0.085
    uc = U / 0.30
    # Pointed gothic lancet arch frame
    arch_r = np.hypot(uc * 0.95, vc * 0.88)
    arch_frame = np.exp(-((arch_r - 0.85) / 0.075) ** 2) * (np.abs(uc) < 1.1) * (np.abs(vc) < 1.1)
    # Crusader/Templar flared cross pattee inside the ricasso arch
    arm_v = (np.abs(uc) < (0.14 + 0.16 * np.abs(vc))) & (np.abs(vc) < 0.66)
    arm_h = (np.abs(vc) < (0.14 + 0.16 * np.abs(uc))) & (np.abs(uc) < 0.66)
    cross_mask = (arm_v | arm_h).astype(np.float32)
    # Hollow center ring in the cross
    cross_core = np.exp(-((np.hypot(uc, vc) - 0.18) / 0.06) ** 2)
    ricasso_motif = np.maximum(arch_frame * 0.95, np.maximum(cross_mask * 0.78, cross_core * 0.95))
    etch = np.maximum(etch, ricasso_motif)

    # 4. Crisp vertical medieval runic/inscribed fuller center-channel symbols (V in [0.28..0.78])
    in_fuller = (aU < r_in * 0.68) & (V > 0.27) & (V < 0.80)
    fu = U / np.maximum(r_in * 0.68, 1e-4)  # -1..1
    # Repeating ancient knightly spear-chevrons & cross-strokes inside fuller
    fv = (V * 18.0) % 1.0
    rune_stem = np.exp(-(np.abs(fu) / 0.12) ** 2) * (fv > 0.14) * (fv < 0.86)
    rune_chev = np.exp(-(np.abs(np.abs(fu) - (fv - 0.20) * 1.45) / 0.13) ** 2) * (fv > 0.20) * (fv < 0.72)
    rune_bar = np.exp(-(np.abs(fv - 0.50) / 0.07) ** 2) * (np.abs(fu) < 0.62)
    # Alternate rune strokes per segment so it reads like inscribed script rather than identical arrows
    seg_idx = np.floor(V * 18.0).astype(np.int32)
    alt_a = (seg_idx % 2 == 0).astype(np.float32)
    alt_b = (seg_idx % 3 == 0).astype(np.float32)
    runes = np.maximum(rune_stem * 0.85, np.maximum(rune_chev * (0.45 + 0.55 * alt_a), rune_bar * (0.35 + 0.65 * alt_b)))
    z_fuller_fade = np.clip((V - 0.27) / 0.04, 0.0, 1.0) * np.clip((0.80 - V) / 0.08, 0.0, 1.0)
    etch = np.maximum(etch, np.where(in_fuller, runes, 0.0) * z_fuller_fade * 0.90)

    # 5. Organic ancient wear breakup (so parts of the 400-year-old engraving look worn softer from battle!)
    rng = np.random.default_rng(77)
    coarse = rng.uniform(0.55, 1.0, (32, 32)).astype(np.float32)
    # Smooth bilinear upsample of wear mask
    yi = np.linspace(0, 31, size)
    xi = np.linspace(0, 31, size)
    y0 = np.floor(yi).astype(int)
    x0 = np.floor(xi).astype(int)
    y1 = np.minimum(y0 + 1, 31)
    x1 = np.minimum(x0 + 1, 31)
    wy = (yi - y0)[:, None]
    wx = (xi - x0)[None, :]
    wear = ((1 - wy) * ((1 - wx) * coarse[y0][:, x0] + wx * coarse[y0][:, x1])
            + wy * ((1 - wx) * coarse[y1][:, x0] + wx * coarse[y1][:, x1]))
    etch = np.clip(etch * wear, 0.0, 1.0)

    fp = os.path.join(TEX_DIR, "ancient_blade_etch.png")
    return save_grayscale_mask(etch, "Ancient_Blade_Etch", fp), fp


def generate_ancient_guard_filigree_map(size=1024):
    """Generate chiseled medieval knight scrollwork, diamond hatching & hammered border texture for hilt."""
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, dtype=np.float32)
    U, V = np.meshgrid(u, v)

    # Seamless tiling gothic knotwork + fine medieval chiseled cross-hatching + micro-scrolls
    tau = 2.0 * math.pi
    # Intertwined braided gothic vine wave
    w1 = np.sin((U * 6.0) * tau) * 0.14 + 0.5
    w2 = -np.sin((U * 6.0) * tau) * 0.14 + 0.5
    v_rep = (V * 4.0) % 1.0
    braid1 = np.exp(-((v_rep - w1) / 0.055) ** 2)
    braid2 = np.exp(-((v_rep - w2) / 0.055) ** 2)

    # Gothic trefoil/quatrefoil micro-crosslets centered inside braid loops
    u_cell = ((U * 6.0) % 1.0) - 0.5
    v_cell = v_rep - 0.5
    c_arm1 = np.exp(-(np.abs(u_cell) / 0.045) ** 2) * (np.abs(v_cell) < 0.18)
    c_arm2 = np.exp(-(np.abs(v_cell) / 0.045) ** 2) * (np.abs(u_cell) < 0.18)
    crosslet = np.maximum(c_arm1, c_arm2)

    # CHANGE: Keep pure medieval gothic braided knotwork & knightly crosslets clean (remove noisy uniform knurling hatch)
    # Subtle fine stipple texture inside recessed grooves only, never overpowering the forged steel flats
    filigree = np.maximum(np.maximum(braid1, braid2) * 0.90, crosslet * 0.92)
    fp = os.path.join(TEX_DIR, "ancient_guard_filigree.png")
    return save_grayscale_mask(filigree, "Ancient_Guard_Filigree", fp), fp


# ---------------------------------------------------------------------------
# 1. UPGRADE BLADE MATERIAL: Ancient Knight Etching + Patina + Blood Over Top
# ---------------------------------------------------------------------------
def upgrade_blade_ancient_relic(etch_img):
    """Add ancient knightly blade engravings, forged pitting & subtle bronze-iron patina under blood."""
    mat = bpy.data.materials.get("Mat_Sword_BladeSteel")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    # Locate key existing nodes cleanly from 04_polish_and_export.py
    tc = next(n for n in nodes if n.type == "TEX_COORD")
    final_col = nodes.get("OUT_BaseColor")
    final_met = nodes.get("OUT_Metallic")
    final_rough = nodes.get("OUT_Roughness")
    final_height = nodes.get("OUT_Height")
    bump = next(n for n in nodes if n.type == "BUMP")

    # Remove any prior ancient nodes if re-running cleanly
    for n in list(nodes):
        if n.name.startswith("ANC_"):
            nodes.remove(n)

    # Map Object (X, Z) -> UV (0..1, 0..1) cleanly onto blade faces (X in [-0.032, 0.032], Z in [0.075, 0.60])
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.name = "ANC_SepXZ"
    sep.location = (-1300, 1050)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    map_u = nodes.new("ShaderNodeMapRange")
    map_u.name = "ANC_MapU"
    map_u.clamp = True
    map_u.location = (-1060, 1180)
    map_u.inputs["From Min"].default_value = -0.030
    map_u.inputs["From Max"].default_value = 0.030
    map_u.inputs["To Min"].default_value = 0.0
    map_u.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["X"], map_u.inputs["Value"])

    map_v = nodes.new("ShaderNodeMapRange")
    map_v.name = "ANC_MapV"
    map_v.clamp = True
    map_v.location = (-1060, 960)
    map_v.inputs["From Min"].default_value = 0.075
    map_v.inputs["From Max"].default_value = 0.620
    map_v.inputs["To Min"].default_value = 0.0
    map_v.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Z"], map_v.inputs["Value"])

    comb = nodes.new("ShaderNodeCombineXYZ")
    comb.name = "ANC_CombUV"
    comb.location = (-820, 1080)
    links.new(map_u.outputs["Result"], comb.inputs["X"])
    links.new(map_v.outputs["Result"], comb.inputs["Y"])

    tex_etch = nodes.new("ShaderNodeTexImage")
    tex_etch.name = "ANC_TexEtch"
    tex_etch.image = etch_img
    tex_etch.extension = "CLIP"
    tex_etch.location = (-580, 1120)
    links.new(comb.outputs["Vector"], tex_etch.inputs["Vector"])

    # Ancient hammered & oxidized age patina noise (subtle dark bronze-iron oxidation in pits)
    n_age = nodes.new("ShaderNodeTexNoise")
    n_age.name = "ANC_AgePatina"
    n_age.location = (-580, 820)
    n_age.inputs["Scale"].default_value = 28.0
    n_age.inputs["Detail"].default_value = 12.0
    n_age.inputs["Roughness"].default_value = 0.72
    n_age.inputs["Distortion"].default_value = 0.6
    links.new(tc.outputs["Object"], n_age.inputs["Vector"])

    age_ramp = nodes.new("ShaderNodeValToRGB")
    age_ramp.name = "ANC_AgeRamp"
    age_ramp.location = (-320, 820)
    age_ramp.color_ramp.elements[0].position = 0.58
    age_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    age_ramp.color_ramp.elements[1].position = 0.74
    age_ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)
    links.new(n_age.outputs["Fac"], age_ramp.inputs["Fac"])

    # Intercept Steel Color input BEFORE Blood Mix (`final_col.inputs["A"]`) so blood sits OVER ancient etching!
    orig_steel_col = final_col.inputs["A"].links[0].from_socket

    # 1) Blend subtle dark warm iron-oxide age patina into aged steel pockets
    mix_age_col = nodes.new("ShaderNodeMix")
    mix_age_col.name = "ANC_MixAgeCol"
    mix_age_col.data_type = "RGBA"
    mix_age_col.location = (220, 760)
    mix_age_col.inputs["B"].default_value = (0.068, 0.052, 0.038, 1.0)  # Subtle antique bronze-oxide steel tarnish
    links.new(age_ramp.outputs["Color"], mix_age_col.inputs["Factor"])
    links.new(orig_steel_col, mix_age_col.inputs["A"])

    # 2) Darken recessed ancient engraved grooves (deep blackened acid-etched iron + faint warm antique inlay glint)
    mix_etch_col = nodes.new("ShaderNodeMix")
    mix_etch_col.name = "ANC_MixEtchCol"
    mix_etch_col.data_type = "RGBA"
    mix_etch_col.location = (430, 760)
    mix_etch_col.inputs["B"].default_value = (0.018, 0.016, 0.014, 1.0)  # Deep charred blackened engraving
    links.new(tex_etch.outputs["Color"], mix_etch_col.inputs["Factor"])
    links.new(mix_age_col.outputs["Result"], mix_etch_col.inputs["A"])

    links.new(mix_etch_col.outputs["Result"], final_col.inputs["A"])

    # Intercept Steel Roughness BEFORE Blood Mix (`final_rough.inputs["A"]`): etched grooves & oxide are rougher (0.68)
    orig_steel_r = final_rough.inputs["A"].links[0].from_socket
    etch_or_age = nodes.new("ShaderNodeMath")
    etch_or_age.name = "ANC_EtchOrAge"
    etch_or_age.operation = "MAXIMUM"
    etch_or_age.location = (180, 520)
    links.new(tex_etch.outputs["Color"], etch_or_age.inputs[0])
    links.new(age_ramp.outputs["Color"], etch_or_age.inputs[1])

    mix_etch_r = nodes.new("ShaderNodeMix")
    mix_etch_r.name = "ANC_MixEtchRough"
    mix_etch_r.data_type = "FLOAT"
    mix_etch_r.location = (410, 520)
    mix_etch_r.inputs["B"].default_value = 0.68
    links.new(etch_or_age.outputs["Value"], mix_etch_r.inputs["Factor"])
    links.new(orig_steel_r, mix_etch_r.inputs["A"])
    links.new(mix_etch_r.outputs["Result"], final_rough.inputs["A"])

    # Carve deep recessed etching + forged micro-pits into `OUT_Height` & Bump!
    orig_h_in0 = final_height.inputs[0].links[0].from_socket
    etch_carve = nodes.new("ShaderNodeMath")
    etch_carve.name = "ANC_EtchCarve"
    etch_carve.operation = "MULTIPLY"
    etch_carve.location = (220, -560)
    etch_carve.inputs[1].default_value = -0.85   # Crisp engraved groove depth
    links.new(tex_etch.outputs["Color"], etch_carve.inputs[0])

    h_with_etch = nodes.new("ShaderNodeMath")
    h_with_etch.name = "ANC_HeightWithEtch"
    h_with_etch.operation = "ADD"
    h_with_etch.location = (420, -480)
    links.new(orig_h_in0, h_with_etch.inputs[0])
    links.new(etch_carve.outputs["Value"], h_with_etch.inputs[1])
    links.new(h_with_etch.outputs["Value"], final_height.inputs[0])

    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.0014


# ---------------------------------------------------------------------------
# 2. UPGRADE HAND GUARD / POMMEL / FERRULES: Ancient Chiseled Knight Ironwork
# ---------------------------------------------------------------------------
def upgrade_ornate_iron_ancient_relic(filigree_img):
    """Add chiseled medieval filigree engravings, deep forge-scale crevices & antique bronze patina."""
    mat = bpy.data.materials.get("Mat_Sword_OrnateIron")
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    tc = next(n for n in nodes if n.type == "TEX_COORD")
    final_col = nodes.get("OUT_BaseColor")
    final_met = nodes.get("OUT_Metallic")
    final_rough = nodes.get("OUT_Roughness")
    final_height = nodes.get("OUT_Height")
    bump = next(n for n in nodes if n.type == "BUMP")

    for n in list(nodes):
        if n.name.startswith("ANC_"):
            nodes.remove(n)

    # Box-projected object-space filigree texture (scaled larger so gothic knotwork & crosslets read cleanly!)
    map_fil = nodes.new("ShaderNodeMapping")
    map_fil.name = "ANC_MapFil"
    map_fil.location = (-1080, 940)
    # CHANGE: Larger medieval motif scale (11.5 vs 19) so knotwork reads clearly as hand-chased iron, not fine mesh
    map_fil.inputs["Scale"].default_value = (11.5, 11.5, 11.5)
    links.new(tc.outputs["Object"], map_fil.inputs["Vector"])

    tex_fil = nodes.new("ShaderNodeTexImage")
    tex_fil.name = "ANC_TexFiligree"
    tex_fil.image = filigree_img
    tex_fil.projection = "BOX"
    tex_fil.projection_blend = 0.25
    tex_fil.location = (-820, 980)
    links.new(map_fil.outputs["Vector"], tex_fil.inputs["Vector"])

    # CHANGE: Mask engraving OFF sharp worn raised edges (centuries of handling polish ridges smooth!)
    geom_n = next((n for n in nodes if n.type == "NEW_GEOMETRY"), None)
    if geom_n is None:
        geom_n = nodes.new("ShaderNodeNewGeometry")
        geom_n.name = "ANC_Geom"
        geom_n.location = (-1080, 1180)
    edge_protect = nodes.new("ShaderNodeMapRange")
    edge_protect.name = "ANC_EdgeProtect"
    edge_protect.clamp = True
    edge_protect.location = (-820, 1200)
    edge_protect.inputs["From Min"].default_value = 0.505
    edge_protect.inputs["From Max"].default_value = 0.545
    edge_protect.inputs["To Min"].default_value = 1.0   # Flats & recessed panels get full ancient chasing
    edge_protect.inputs["To Max"].default_value = 0.10  # Raised worn edges stay smooth burnished ancient iron
    links.new(geom_n.outputs["Pointiness"], edge_protect.inputs["Value"])

    fil_worn = nodes.new("ShaderNodeMath")
    fil_worn.name = "ANC_FilWorn"
    fil_worn.operation = "MULTIPLY"
    fil_worn.location = (-540, 1020)
    links.new(tex_fil.outputs["Color"], fil_worn.inputs[0])
    links.new(edge_protect.outputs["Result"], fil_worn.inputs[1])

    # Ancient corrosion micro-pitting (sharp forged scale pockets)
    n_pit = nodes.new("ShaderNodeTexNoise")
    n_pit.name = "ANC_GuardPit"
    n_pit.location = (-820, 700)
    n_pit.inputs["Scale"].default_value = 115.0
    n_pit.inputs["Detail"].default_value = 14.0
    n_pit.inputs["Roughness"].default_value = 0.78
    links.new(tc.outputs["Object"], n_pit.inputs["Vector"])

    pit_ramp = nodes.new("ShaderNodeValToRGB")
    pit_ramp.name = "ANC_PitRamp"
    pit_ramp.location = (-560, 700)
    pit_ramp.color_ramp.elements[0].position = 0.64
    pit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pit_ramp.color_ramp.elements[1].position = 0.76
    pit_ramp.color_ramp.elements[1].color = (0.75, 0.75, 0.75, 1.0)
    links.new(n_pit.outputs["Fac"], pit_ramp.inputs["Fac"])

    # Antique tarnished bronze/gold patina noise along weathered handguard zones
    n_pat = nodes.new("ShaderNodeTexNoise")
    n_pat.name = "ANC_BronzePatina"
    n_pat.location = (-820, 460)
    n_pat.inputs["Scale"].default_value = 24.0
    n_pat.inputs["Detail"].default_value = 8.0
    n_pat.inputs["Distortion"].default_value = 0.5
    links.new(tc.outputs["Object"], n_pat.inputs["Vector"])

    pat_ramp = nodes.new("ShaderNodeValToRGB")
    pat_ramp.name = "ANC_PatinaRamp"
    pat_ramp.location = (-560, 460)
    pat_ramp.color_ramp.elements[0].position = 0.42
    pat_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    pat_ramp.color_ramp.elements[1].position = 0.70
    pat_ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)
    links.new(n_pat.outputs["Fac"], pat_ramp.inputs["Fac"])

    # Combine chiseled groove (worn off sharp ridges) + micro-pit recess mask
    recess_mask = nodes.new("ShaderNodeMath")
    recess_mask.name = "ANC_RecessMask"
    recess_mask.operation = "MAXIMUM"
    recess_mask.use_clamp = True
    recess_mask.location = (-260, 860)
    links.new(fil_worn.outputs["Value"], recess_mask.inputs[0])
    links.new(pit_ramp.outputs["Color"], recess_mask.inputs[1])

    # Intercept Iron Base Color BEFORE blood flecks (`final_col.inputs["A"]`)
    orig_col = final_col.inputs["A"].links[0].from_socket

    # CHANGE: Deepen base forged steel tone slightly so handguard & pommel read as heavy dark medieval knight iron
    darken_iron = nodes.new("ShaderNodeMix")
    darken_iron.name = "ANC_DarkenIron"
    darken_iron.data_type = "RGBA"
    darken_iron.blend_type = "MULTIPLY"
    darken_iron.location = (-180, 620)
    darken_iron.inputs["Factor"].default_value = 1.0
    darken_iron.inputs["B"].default_value = (0.62, 0.61, 0.60, 1.0)
    links.new(orig_col, darken_iron.inputs["A"])

    # 1) Add tarnished antique medieval bronze/aged-iron warmth
    mix_bronze = nodes.new("ShaderNodeMix")
    mix_bronze.name = "ANC_MixBronze"
    mix_bronze.data_type = "RGBA"
    mix_bronze.location = (-20, 620)
    mix_bronze.inputs["B"].default_value = (0.095, 0.072, 0.044, 1.0)  # Deep aged bronze-iron relic patina
    links.new(pat_ramp.outputs["Color"], mix_bronze.inputs["Factor"])
    links.new(darken_iron.outputs["Result"], mix_bronze.inputs["A"])

    # 2) Darken chiseled grooves & forge pits with deep blackened scale + dark oxide
    mix_recess_col = nodes.new("ShaderNodeMix")
    mix_recess_col.name = "ANC_MixRecessCol"
    mix_recess_col.data_type = "RGBA"
    mix_recess_col.location = (180, 620)
    mix_recess_col.inputs["B"].default_value = (0.008, 0.007, 0.006, 1.0)
    links.new(recess_mask.outputs["Value"], mix_recess_col.inputs["Factor"])
    links.new(mix_bronze.outputs["Result"], mix_recess_col.inputs["A"])
    links.new(mix_recess_col.outputs["Result"], final_col.inputs["A"])

    # Roughen chiseled crevices & pits (matte oxidized scale ~0.72) while worn crests stay burnished (~0.22)
    orig_r = final_rough.inputs["A"].links[0].from_socket
    mix_recess_r = nodes.new("ShaderNodeMix")
    mix_recess_r.name = "ANC_MixRecessRough"
    mix_recess_r.data_type = "FLOAT"
    mix_recess_r.location = (180, 380)
    mix_recess_r.inputs["B"].default_value = 0.72
    links.new(recess_mask.outputs["Value"], mix_recess_r.inputs["Factor"])
    links.new(orig_r, mix_recess_r.inputs["A"])
    links.new(mix_recess_r.outputs["Result"], final_rough.inputs["A"])

    # Drop metallic slightly inside deep oxidized forge-scale pits (0.45)
    orig_m = final_met.inputs["A"].links[0].from_socket
    mix_recess_m = nodes.new("ShaderNodeMix")
    mix_recess_m.name = "ANC_MixRecessMet"
    mix_recess_m.data_type = "FLOAT"
    mix_recess_m.location = (180, 180)
    mix_recess_m.inputs["B"].default_value = 0.45
    links.new(recess_mask.outputs["Value"], mix_recess_m.inputs["Factor"])
    links.new(orig_m, mix_recess_m.inputs["A"])
    links.new(mix_recess_m.outputs["Result"], final_met.inputs["A"])

    # Carve chiseled filigree + micro-pitting into `OUT_Height` & Bump!
    orig_h_in = final_height.outputs["Result"]
    inv_recess = nodes.new("ShaderNodeMath")
    inv_recess.name = "ANC_InvRecess"
    inv_recess.operation = "MULTIPLY"
    inv_recess.location = (180, -540)
    inv_recess.inputs[1].default_value = -0.68
    links.new(recess_mask.outputs["Value"], inv_recess.inputs[0])

    # Rename old height node and create new final OUT_Height combining hammered + chiseled relief
    final_height.name = "ANC_OldHammerHeight"
    new_height = nodes.new("ShaderNodeMath")
    new_height.name = "OUT_Height"
    new_height.operation = "ADD"
    new_height.location = (420, -440)
    links.new(orig_h_in, new_height.inputs[0])
    links.new(inv_recess.outputs["Value"], new_height.inputs[1])
    links.new(new_height.outputs["Value"], bump.inputs["Height"])

    # CHANGE: Keep bump crisp and noble (0.34) without harsh noisy scatter
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.0014


# ---------------------------------------------------------------------------
# 3. REBUILD HANDLE LEATHER: Authentic Multi-Scale Aged Hide, Crackle & Palm Patina
# ---------------------------------------------------------------------------
def rebuild_authentic_leather_material():
    """Rebuild grip leather with fine natural hide pores, dry crackle creases & oil-worn palm patina."""
    mat = bpy.data.materials.get("Mat_Sword_GripLeather")
    nt = mat.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 40)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1550, 0)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1320, 440)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # A) Palm Wear Zone: middle of grip (|Z| < 0.032) is oil-darkened & slightly burnished from gauntlet grip!
    abs_z = nodes.new("ShaderNodeMath")
    abs_z.operation = "ABSOLUTE"
    abs_z.location = (-1080, 460)
    links.new(sep.outputs["Z"], abs_z.inputs[0])

    palm_mask = nodes.new("ShaderNodeMapRange")
    palm_mask.clamp = True
    palm_mask.location = (-840, 460)
    palm_mask.inputs["From Min"].default_value = 0.012
    palm_mask.inputs["From Max"].default_value = 0.048
    palm_mask.inputs["To Min"].default_value = 1.0  # Center palm = 1.0 (oiled & darker)
    palm_mask.inputs["To Max"].default_value = 0.0  # Ends near ferrules = 0.0 (drier & lighter scuff)
    links.new(abs_z.outputs["Value"], palm_mask.inputs["Value"])

    # B) Tight Rib Wrap Crevice AO (grounds every helical strap overlap with real shadow!)
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-1080, 720)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.012

    ao_ramp = nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (-800, 720)
    ao_ramp.color_ramp.elements[0].position = 0.36
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.88
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # C) Layer 1: Ultra-fine natural cowhide grain pores (Scale 1350 — subtle real hide, NOT lumpy golfball!)
    vor_fine = nodes.new("ShaderNodeTexVoronoi")
    vor_fine.location = (-1260, -100)
    vor_fine.feature = "F1"
    vor_fine.inputs["Scale"].default_value = 1350.0
    links.new(tc.outputs["Object"], vor_fine.inputs["Vector"])

    # D) Layer 2: Organic aged leather crackle & flex wrinkles (Voronoi DISTANCE_TO_EDGE warped by fine noise!)
    n_warp = nodes.new("ShaderNodeTexNoise")
    n_warp.location = (-1320, -340)
    n_warp.inputs["Scale"].default_value = 90.0
    n_warp.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], n_warp.inputs["Vector"])

    mix_warp = nodes.new("ShaderNodeMix")
    mix_warp.data_type = "VECTOR"
    mix_warp.location = (-1080, -300)
    mix_warp.inputs["Factor"].default_value = 0.014
    links.new(tc.outputs["Object"], mix_warp.inputs["A"])
    links.new(n_warp.outputs["Color"], mix_warp.inputs["B"])

    vor_crack = nodes.new("ShaderNodeTexVoronoi")
    vor_crack.location = (-840, -300)
    vor_crack.feature = "DISTANCE_TO_EDGE"
    vor_crack.inputs["Scale"].default_value = 175.0
    links.new(mix_warp.outputs["Result"], vor_crack.inputs["Vector"])

    # Crisp recessed dark crease/crack lines (1.0 inside thin cracks, 0.0 on flat hide)
    crack_ramp = nodes.new("ShaderNodeValToRGB")
    crack_ramp.location = (-580, -300)
    crack_ramp.color_ramp.elements[0].position = 0.0
    crack_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    crack_ramp.color_ramp.elements[1].position = 0.085
    crack_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_crack.outputs["Distance"], crack_ramp.inputs["Fac"])

    # E) Layer 3: Broad natural leather blotchiness, grain scuffing & micro-scratches
    n_mottle = nodes.new("ShaderNodeTexNoise")
    n_mottle.location = (-1080, 140)
    n_mottle.inputs["Scale"].default_value = 48.0
    n_mottle.inputs["Detail"].default_value = 12.0
    n_mottle.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], n_mottle.inputs["Vector"])

    # Dry worn chestnut scuff variation along raised leather ribs
    base_hide = nodes.new("ShaderNodeValToRGB")
    base_hide.location = (-740, 140)
    base_hide.color_ramp.elements[0].position = 0.25
    base_hide.color_ramp.elements[0].color = (0.022, 0.007, 0.004, 1.0)  # Deep saddle oxblood
    e_mid = base_hide.color_ramp.elements.new(0.58)
    e_mid.color = (0.056, 0.019, 0.009, 1.0)                             # Aged warm chestnut leather
    base_hide.color_ramp.elements[2].position = 0.84
    base_hide.color_ramp.elements[2].color = (0.095, 0.038, 0.018, 1.0)  # Dry scuffed leather wear edge
    links.new(n_mottle.outputs["Fac"], base_hide.inputs["Fac"])

    # Darken center palm zone from years of oil/sweat/blood handling
    mix_palm = nodes.new("ShaderNodeMix")
    mix_palm.data_type = "RGBA"
    mix_palm.blend_type = "MULTIPLY"
    mix_palm.location = (-360, 260)
    mix_palm.inputs["B"].default_value = (0.48, 0.42, 0.38, 1.0)
    links.new(palm_mask.outputs["Result"], mix_palm.inputs["Factor"])
    links.new(base_hide.outputs["Color"], mix_palm.inputs["A"])

    # Darken fine stress cracks & creases (dark rawhide crack lines!)
    mix_cracks = nodes.new("ShaderNodeMix")
    mix_cracks.data_type = "RGBA"
    mix_cracks.location = (-100, 260)
    mix_cracks.inputs["B"].default_value = (0.008, 0.003, 0.002, 1.0)
    links.new(crack_ramp.outputs["Color"], mix_cracks.inputs["Factor"])
    links.new(mix_palm.outputs["Result"], mix_cracks.inputs["A"])

    # Deep dark wrap tuck crevices via AO
    final_col = nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.name = "OUT_BaseColor"
    final_col.location = (240, 280)
    final_col.inputs["A"].default_value = (0.005, 0.0018, 0.0010, 1.0)
    links.new(ao_ramp.outputs["Color"], final_col.inputs["Factor"])
    links.new(mix_cracks.outputs["Result"], final_col.inputs["B"])

    final_met = nodes.new("ShaderNodeValue")
    final_met.name = "OUT_Metallic"
    final_met.outputs[0].default_value = 0.0
    final_met.location = (240, 40)

    # Roughness: oiled center palm (~0.45) vs drier scuffed ends (~0.70) vs matte crevices & cracks (~0.88)
    palm_r = nodes.new("ShaderNodeMapRange")
    palm_r.clamp = True
    palm_r.location = (-360, -40)
    palm_r.inputs["From Min"].default_value = 0.0
    palm_r.inputs["From Max"].default_value = 1.0
    palm_r.inputs["To Min"].default_value = 0.70
    palm_r.inputs["To Max"].default_value = 0.44
    links.new(palm_mask.outputs["Result"], palm_r.inputs["Value"])

    # Add fine mottling to roughness so specular sheen breaks up organically like real leather!
    mottle_r = nodes.new("ShaderNodeMapRange")
    mottle_r.clamp = True
    mottle_r.location = (-360, -220)
    mottle_r.inputs["From Min"].default_value = 0.2
    mottle_r.inputs["From Max"].default_value = 0.8
    mottle_r.inputs["To Min"].default_value = -0.10
    mottle_r.inputs["To Max"].default_value = 0.14
    links.new(n_mottle.outputs["Fac"], mottle_r.inputs["Value"])

    r_sum = nodes.new("ShaderNodeMath")
    r_sum.operation = "ADD"
    r_sum.use_clamp = True
    r_sum.location = (-100, -80)
    links.new(palm_r.outputs["Result"], r_sum.inputs[0])
    links.new(mottle_r.outputs["Result"], r_sum.inputs[1])

    # Crevices & cracks stay matte ~0.88
    final_rough = nodes.new("ShaderNodeMix")
    final_rough.data_type = "FLOAT"
    final_rough.name = "OUT_Roughness"
    final_rough.location = (240, -140)
    final_rough.inputs["A"].default_value = 0.88
    links.new(ao_ramp.outputs["Color"], final_rough.inputs["Factor"])
    links.new(r_sum.outputs["Value"], final_rough.inputs["B"])

    # Multi-scale Leather Height: subtle fine hide pores (0.28) + organic broad grain (0.20) - recessed crackle (-0.55)
    h_pore = nodes.new("ShaderNodeMath")
    h_pore.operation = "MULTIPLY"
    h_pore.location = (-360, -460)
    h_pore.inputs[1].default_value = 0.28
    links.new(vor_fine.outputs["Distance"], h_pore.inputs[0])

    h_mot = nodes.new("ShaderNodeMath")
    h_mot.operation = "MULTIPLY"
    h_mot.location = (-360, -600)
    h_mot.inputs[1].default_value = 0.22
    links.new(n_mottle.outputs["Fac"], h_mot.inputs[0])

    h_base = nodes.new("ShaderNodeMath")
    h_base.operation = "ADD"
    h_base.location = (-100, -520)
    links.new(h_pore.outputs["Value"], h_base.inputs[0])
    links.new(h_mot.outputs["Value"], h_base.inputs[1])

    h_crack = nodes.new("ShaderNodeMath")
    h_crack.operation = "MULTIPLY"
    h_crack.location = (-100, -680)
    h_crack.inputs[1].default_value = -0.60
    links.new(crack_ramp.outputs["Color"], h_crack.inputs[0])

    final_height = nodes.new("ShaderNodeMath")
    final_height.operation = "ADD"
    final_height.name = "OUT_Height"
    final_height.location = (240, -460)
    links.new(h_base.outputs["Value"], final_height.inputs[0])
    links.new(h_crack.outputs["Value"], final_height.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (580, -420)
    bump.inputs["Strength"].default_value = 0.30   # Crisp, realistic fine hide & crease relief (never lumpy!)
    bump.inputs["Distance"].default_value = 0.0008
    links.new(final_height.outputs["Value"], bump.inputs["Height"])

    # Authentic dusty fibrous leather grazing sheen
    bsdf.inputs["Sheen Weight"].default_value = 0.30
    bsdf.inputs["Sheen Roughness"].default_value = 0.58
    bsdf.inputs["Sheen Tint"].default_value = (0.55, 0.38, 0.26, 1.0)

    links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(final_met.outputs[0], bsdf.inputs["Metallic"])
    links.new(final_rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def main():
    etch_img, etch_fp = generate_ancient_blade_etch_map(1024)
    fil_img, fil_fp = generate_ancient_guard_filigree_map(1024)

    upgrade_blade_ancient_relic(etch_img)
    upgrade_ornate_iron_ancient_relic(fil_img)
    rebuild_authentic_leather_material()

    # Save versioned sword_v05.blend
    out_blend = os.path.join(BLEND_DIR, "sword_v05.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)

    # Run audit_scene.py immediately to verify 0 FAIL / 0 WARN
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    return {
        "saved": out_blend,
        "generated_etch_maps": [etch_fp, fil_fp],
    }


result = main()
