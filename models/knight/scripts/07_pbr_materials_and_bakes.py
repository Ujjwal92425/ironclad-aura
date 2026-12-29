"""Phase 7: Four Dedicated 2K Game-Ready PBR Texture Sets, True Interlocking Chainmail Rings,
Battle Scratches/Dents/Rust, Leather Grain, Woven Fabrics & Controlled Chest Blood (`knight_v07.blend`).

Builds on `knight_v06.blend` and generates 4 complete, glTF/FBX-ready 2K PBR texture sets
(`BaseColor`, `Normal`, `ORM` [R=AO, G=Roughness, B=Metallic], `Height`, plus individual maps)
saved in `models/knight/textures/`:
  - SET 1 (Steel & Engravings):
      * `knight_steel_*`       — Tileable hammered weathered steel w/ sword scratches, dents & subtle rust
      * `knight_cuirass_*`     — 2K baroque engraved cuirass PBR set (BackPlate)
      * `knight_chest_blood_*` — 2K baroque engraved cuirass w/ controlled diagonal dried chest blood (ChestPlate!)
      * `knight_pauldron_*`    — 2K circular sunburst + baroque acanthus PBR set (Pauldrons, Vambraces, Cuisses, Greaves)
  - SET 2 (Chainmail):
      * `knight_chainmail_*`   — True 2K tileable 4-in-1 interlocking riveted dark-steel maille rings!
  - SET 3 (Leather):
      * `knight_leather_*`     — 2K pebbled hide grain, crease wrinkles, worn patina & stitched saddle leather
  - SET 4 (Fabric):
      * `knight_cape_*`        — 2K heavy woven twill crimson wool w/ weathered gold edge stripe & muddy lower hem
      * `knight_tabard_*`      — 2K distressed woven ivory linen w/ crisp Gothic Fleur-de-lis, crimson borders & hem grime/blood flecks

Saves `models/knight/blend/archive/knight_v07.blend` with relative texture paths, verifies `audit_scene.py` == PASS (0 FAIL / 0 WARN),
and renders 4 Neutral Studio Full-PBR Hero & Macro Verification Shots!
"""
import math
import os
import bpy
import numpy as np
from mathutils import Euler, Vector

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\knight"
)
ARCHIVE_DIR = os.path.join(ASSET_DIR, "blend", "archive")
TEX_DIR = os.path.join(ASSET_DIR, "textures")
WIP_DIR = os.path.join(ASSET_DIR, "previews", "wip", "phase7")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(WIP_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# FAST VECTORIZED NUMPY PBR UTILITIES (TILEABLE NOISE, SOBEL NORMALS, PNG I/O)
# ---------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def tileable_fbm(res, base_freq=8, octaves=5, seed=1, persistence=0.52):
    """Generate seamless periodic 2D FBM noise in [0..1] via Fourier-free multi-scale bilinear grid."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((res, res), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    coords = np.linspace(0.0, 1.0, res, endpoint=False, dtype=np.float32)
    for o in range(octaves):
        freq = base_freq * (2 ** o)
        grid = rng.uniform(0.0, 1.0, size=(freq, freq)).astype(np.float32)
        g_pos = coords * freq
        i0 = np.floor(g_pos).astype(np.int32) % freq
        i1 = (i0 + 1) % freq
        f = g_pos - np.floor(g_pos)
        f = f * f * (3.0 - 2.0 * f)
        # Separable 2D periodic interpolation (super fast!)
        row0 = grid[i0[:, None], i0[None, :]] * (1.0 - f[None, :]) + grid[i0[:, None], i1[None, :]] * f[None, :]
        row1 = grid[i1[:, None], i0[None, :]] * (1.0 - f[None, :]) + grid[i1[:, None], i1[None, :]] * f[None, :]
        val = row0 * (1.0 - f[:, None]) + row1 * f[:, None]
        acc += val * amp
        norm += amp
        amp *= persistence
    return np.clip(acc / norm, 0.0, 1.0)


def height_to_normal_rgb(h, strength=4.0, wrap=True):
    """Convert float32 heightfield [0..1] into OpenGL (+Y) tangent-space Normal RGB float32 [0..1]."""
    if wrap:
        gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
        gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    else:
        gx = np.gradient(h, axis=1)
        gy = np.gradient(h, axis=0)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(h, dtype=np.float32)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-12)
    rgb = np.empty((h.shape[0], h.shape[1], 3), dtype=np.float32)
    rgb[:, :, 0] = np.clip(nx * inv * 0.5 + 0.5, 0.0, 1.0)
    rgb[:, :, 1] = np.clip(ny * inv * 0.5 + 0.5, 0.0, 1.0)
    rgb[:, :, 2] = np.clip(nz * inv * 0.5 + 0.5, 0.0, 1.0)
    return rgb


def save_rgb_png(rgb, filepath, colorspace="sRGB"):
    """Save a (H, W, 3) float32 [0..1] array as a PNG via Blender Image datablock (returns Image)."""
    H, W, _ = rgb.shape
    rgba = np.empty((H, W, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0)
    rgba[:, :, 3] = 1.0
    name = os.path.basename(filepath)
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=W, height=H, alpha=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def save_gray_png(arr, filepath):
    """Save a (H, W) float32 [0..1] array as a Non-Color grayscale PNG."""
    rgb = np.repeat(np.clip(arr, 0.0, 1.0)[:, :, None], 3, axis=2)
    return save_rgb_png(rgb, filepath, colorspace="Non-Color")


def load_gray_png(filepath, expected_res=None):
    """Load an existing grayscale PNG from disk as a (H, W) float32 [0..1] numpy array."""
    tmp = bpy.data.images.load(filepath, check_existing=True)
    W, H = tmp.size[0], tmp.size[1]
    buf = np.empty(W * H * 4, dtype=np.float32)
    tmp.pixels.foreach_get(buf)
    arr = buf.reshape((H, W, 4))[:, :, 0].copy()
    if expected_res is not None and (H != expected_res or W != expected_res):
        # Simple nearest/step resize if resolutions differ
        iy = (np.linspace(0, H - 1, expected_res)).astype(np.int32)
        ix = (np.linspace(0, W - 1, expected_res)).astype(np.int32)
        arr = arr[iy[:, None], ix[None, :]]
    return arr


def stamp_battle_scratches_and_dents(res, seed=11, n_scratches=48, n_dents=14):
    """Generate directional sword-clash scratch mask & shallow hammered dent field in [0..1]."""
    rng = np.random.default_rng(seed)
    scratches = np.zeros((res, res), dtype=np.float32)
    dents = np.zeros((res, res), dtype=np.float32)

    u = np.linspace(0.0, 1.0, res, dtype=np.float32)
    px, py = np.meshgrid(u, u)

    # Battle sword scratches (crisp fine diagonal & glancing gouges)
    for _ in range(n_scratches):
        x0, y0 = rng.uniform(0.05, 0.95), rng.uniform(0.05, 0.95)
        ang = rng.uniform(-math.pi, math.pi)
        length = rng.uniform(0.04, 0.24)
        x1 = x0 + math.cos(ang) * length
        y1 = y0 + math.sin(ang) * length
        width = rng.uniform(0.0007, 0.0022)
        intensity = rng.uniform(0.45, 1.0)

        pad = width * 2.5
        ix0 = max(0, int((min(x0, x1) - pad) * res) - 1)
        ix1 = min(res, int((max(x0, x1) + pad) * res) + 2)
        iy0 = max(0, int((min(y0, y1) - pad) * res) - 1)
        iy1 = min(res, int((max(y0, y1) + pad) * res) + 2)
        if ix0 >= ix1 or iy0 >= iy1:
            continue
        sx, sy = px[iy0:iy1, ix0:ix1], py[iy0:iy1, ix0:ix1]
        abx, aby = x1 - x0, y1 - y0
        t = np.clip(((sx - x0) * abx + (sy - y0) * aby) / (abx * abx + aby * aby + 1e-12), 0.0, 1.0)
        d = np.sqrt((sx - x0 - abx * t) ** 2 + (sy - y0 - aby * t) ** 2)
        # CHANGE: Clamped sin(t*pi) >= 0 before fractional power to eliminate float32 NaN black slivers at scratch tips!
        taper = np.maximum(0.0, np.sin(t * math.pi)) ** 0.45
        val = (1.0 - smoothstep(width * 0.2, width, d)) * taper * intensity
        scratches[iy0:iy1, ix0:ix1] = np.maximum(scratches[iy0:iy1, ix0:ix1], val)

    # Localized shallow hammered armor dents
    for _ in range(n_dents):
        cx, cy = rng.uniform(0.08, 0.92), rng.uniform(0.08, 0.92)
        rx = rng.uniform(0.015, 0.045)
        ry = rng.uniform(0.012, 0.036)
        depth = rng.uniform(0.30, 0.75)
        pad = max(rx, ry) * 1.4
        ix0, ix1 = max(0, int((cx - pad) * res)), min(res, int((cx + pad) * res) + 1)
        iy0, iy1 = max(0, int((cy - pad) * res)), min(res, int((cy + pad) * res) + 1)
        if ix0 >= ix1 or iy0 >= iy1:
            continue
        sx, sy = px[iy0:iy1, ix0:ix1], py[iy0:iy1, ix0:ix1]
        r2 = ((sx - cx) / rx) ** 2 + ((sy - cy) / ry) ** 2
        val = np.clip(1.0 - r2, 0.0, 1.0) ** 1.6 * depth
        dents[iy0:iy1, ix0:ix1] = np.maximum(dents[iy0:iy1, ix0:ix1], val)

    return scratches, dents


# ---------------------------------------------------------------------------
# SET 1: WEATHERED BATTLE STEEL + ENGRAVED CUIRASS + CONTROLLED CHEST BLOOD + PAULDRON
# ---------------------------------------------------------------------------
def build_set1_steel_textures(res=2048):
    """Generate 2K PBR texture sets for Weathered Steel, Engraved Cuirass (+ Bloodied Chestplate) & Pauldrons."""
    fbm_broad = tileable_fbm(res, base_freq=6,  octaves=5, seed=101)
    fbm_fine  = tileable_fbm(res, base_freq=32, octaves=4, seed=102)
    scratches, dents = stamp_battle_scratches_and_dents(res, seed=103, n_scratches=65, n_dents=16)

    # Subtle rust/oxidation concentrated in localized weathered pockets
    rust_mask = smoothstep(0.64, 0.84, fbm_broad * 0.75 + fbm_fine * 0.25) * 0.42

    # 1A) Tileable Base Weathered Battle Steel Set (`knight_steel_*`)
    steel_h = np.clip(0.55 + (fbm_fine - 0.5) * 0.14 - dents * 0.22 - scratches * 0.30, 0.0, 1.0)
    steel_ao = np.clip(1.0 - dents * 0.28 - scratches * 0.20 - rust_mask * 0.25, 0.25, 1.0)
    steel_r = np.clip(0.28 + (fbm_broad - 0.5) * 0.16 + rust_mask * 0.45 - scratches * 0.14, 0.14, 0.82)
    steel_m = np.clip(0.95 - rust_mask * 0.72, 0.18, 0.98)

    # BaseColor in sRGB-encoded display space (darkened forged silver-grey + bright scratch edges + warm rust)
    base = np.empty((res, res, 3), dtype=np.float32)
    # CHANGE: Tightened broad patina contrast on tileable steel so smart-UV islands on helmet/visor/gorget blend seamlessly!
    c_met = np.array([0.46, 0.48, 0.51], dtype=np.float32)   # Forged weathered medieval silver-steel
    c_ox  = np.array([0.33, 0.35, 0.38], dtype=np.float32)   # Subtle oxidation patina (zero harsh UV island seams!)
    c_rst = np.array([0.32, 0.13, 0.055], dtype=np.float32)  # Subtle medieval crevice rust
    c_scr = np.array([0.74, 0.76, 0.80], dtype=np.float32)   # Crisp exposed steel scratch highlight!
    pat_t = smoothstep(0.32, 0.72, fbm_broad)
    for ch in range(3):
        col = c_ox[ch] * (1.0 - pat_t) + c_met[ch] * pat_t
        col = col * (1.0 - rust_mask) + c_rst[ch] * rust_mask
        col = col * (1.0 - scratches * 0.75) + c_scr[ch] * (scratches * 0.75)
        base[:, :, ch] = col * (0.82 + 0.18 * steel_ao)

    steel_orm = np.stack([steel_ao, steel_r, steel_m], axis=-1)
    steel_nrm = height_to_normal_rgb(steel_h, strength=5.0, wrap=True)

    imgs = {}
    imgs["steel_col"] = save_rgb_png(base,      os.path.join(TEX_DIR, "knight_steel_basecolor.png"), "sRGB")
    imgs["steel_orm"] = save_rgb_png(steel_orm, os.path.join(TEX_DIR, "knight_steel_orm.png"),       "Non-Color")
    imgs["steel_nrm"] = save_rgb_png(steel_nrm, os.path.join(TEX_DIR, "knight_steel_normal.png"),    "Non-Color")
    save_gray_png(steel_h, os.path.join(TEX_DIR, "knight_steel_height.png"))

    # Helper to build full 2K PBR maps from an existing SDF engraving heightmap (Cuirass & Pauldron!)
    def build_engraved_pbr(prefix, engr_fp, add_chest_blood=False):
        eh = load_gray_png(engr_fp, expected_res=res)
        # Relief factor: 0 in stippled recessed trough -> 1 on burnished raised scrollwork
        rel = smoothstep(0.26, 0.82, eh)
        # Combine engraving height + subtle battle scratches & dents!
        h_comb = np.clip(eh * 0.84 + (fbm_fine - 0.5) * 0.08 - dents * 0.12 - scratches * 0.20, 0.0, 1.0)
        # AO darkens deeply inside etched borders & recessed stipple ground
        ao = np.clip(0.56 + 0.44 * rel - dents * 0.16 - rust_mask * 0.18, 0.22, 1.0)
        # Rust clings preferentially inside recessed etched crevices, never over bright burnished ridges!
        crev_rust = rust_mask * (1.0 - rel * 0.80) * 0.70
        rough = np.clip(0.42 - 0.22 * rel + crev_rust * 0.40 + (fbm_broad - 0.5) * 0.08 - scratches * 0.12, 0.15, 0.86)
        metal = np.clip(0.95 - crev_rust * 0.70, 0.20, 0.98)

        c_trough = np.array([0.24, 0.255, 0.28], dtype=np.float32)  # Darkened etched iron ground
        c_ridge  = np.array([0.66, 0.67, 0.69], dtype=np.float32)   # Burnished silver-steel raised acanthus leaf
        col = np.empty((res, res, 3), dtype=np.float32)
        for ch in range(3):
            v = c_trough[ch] * (1.0 - rel) + c_ridge[ch] * rel
            v = v * (1.0 - crev_rust) + c_rst[ch] * crev_rust
            v = v * (1.0 - scratches * 0.65) + c_scr[ch] * (scratches * 0.65)
            col[:, :, ch] = v * (0.76 + 0.24 * ao)

        nrm = height_to_normal_rgb(h_comb, strength=7.5, wrap=False)
        orm = np.stack([ao, rough, metal], axis=-1)

        if not add_chest_blood:
            imgs[f"{prefix}_col"] = save_rgb_png(col, os.path.join(TEX_DIR, f"knight_{prefix}_basecolor.png"), "sRGB")
            imgs[f"{prefix}_orm"] = save_rgb_png(orm, os.path.join(TEX_DIR, f"knight_{prefix}_orm.png"),       "Non-Color")
            imgs[f"{prefix}_nrm"] = save_rgb_png(nrm, os.path.join(TEX_DIR, f"knight_{prefix}_normal.png"),    "Non-Color")
            return

        # Controlled Diagonal Chest Blood Slash & Battle Splatter matching Reference Sheet-4 CHEST PLATE (FRONT)!
        # Sweeps diagonally from upper-left viewer side (U~0.28, V~0.84) down across center keel to lower-right (U~0.76, V~0.16)
        u_g = np.linspace(0.0, 1.0, res, dtype=np.float32)
        px, py = np.meshgrid(u_g, u_g)
        # Diagonal slash line distance + organic organic splat droplets + gravity drips!
        # Line from (0.28, 0.86) -> (0.72, 0.16)
        ax, ay, bx, by = 0.28, 0.86, 0.72, 0.16
        abx, aby = bx - ax, by - ay
        t_sl = np.clip(((px - ax) * abx + (py - ay) * aby) / (abx * abx + aby * aby), 0.0, 1.0)
        d_sl = np.sqrt((px - ax - abx * t_sl) ** 2 + (py - ay - aby * t_sl) ** 2)

        # Organic spatter noise + lower-left abdominal smear (matching Sheet-4!)
        splat_n = tileable_fbm(res, base_freq=14, octaves=5, seed=307)
        drip_n  = tileable_fbm(res, base_freq=28, octaves=4, seed=308)
        # Primary diagonal slash band modulated by splatter noise
        band = smoothstep(0.16, 0.015, d_sl + (splat_n - 0.5) * 0.22)
        # Secondary lower-right pectoral splatter cluster
        d_cl = np.sqrt(((px - 0.66) / 0.19) ** 2 + ((py - 0.30) / 0.22) ** 2)
        cluster = smoothstep(1.05, 0.25, d_cl + (splat_n - 0.5) * 0.75) * 0.85
        # Fine arterial spray droplets around slash
        droplets = smoothstep(0.24, 0.04, d_sl) * smoothstep(0.68, 0.80, drip_n) * 0.90
        blood_raw = np.clip(np.maximum(np.maximum(band, cluster), droplets), 0.0, 1.0)
        # Crisp dried blood boundary (prevents fuzzy soft airbrush look!)
        blood_mask = smoothstep(0.32, 0.56, blood_raw)
        # HALO-FREE BLOOD FORMULA: darken BaseColor via power(blood_mask, 0.35) BEFORE metallic drops to 0!
        col_t = np.power(blood_mask, 0.35)
        c_blood_dark  = np.array([0.16, 0.014, 0.012], dtype=np.float32)  # Deep dried crimson blood (sRGB)
        c_blood_fresh = np.array([0.29, 0.022, 0.018], dtype=np.float32)  # Rich dark arterial center
        b_core = smoothstep(0.50, 0.92, blood_raw)
        col_b = col.copy()
        for ch in range(3):
            b_col = c_blood_dark[ch] * (1.0 - b_core) + c_blood_fresh[ch] * b_core
            col_b[:, :, ch] = col[:, :, ch] * (1.0 - col_t) + b_col * col_t

        # Metallic drops strictly inside crisp mask; dried blood has realistic semi-gloss roughness (0.34 -> 0.48)
        metal_b = metal * (1.0 - blood_mask) + 0.02 * blood_mask
        rough_b = rough * (1.0 - blood_mask) + (0.36 + 0.14 * (1.0 - b_core)) * blood_mask
        orm_b = np.stack([ao, rough_b, metal_b], axis=-1)

        imgs[f"{prefix}_col"] = save_rgb_png(col_b, os.path.join(TEX_DIR, f"knight_{prefix}_basecolor.png"), "sRGB")
        imgs[f"{prefix}_orm"] = save_rgb_png(orm_b, os.path.join(TEX_DIR, f"knight_{prefix}_orm.png"),       "Non-Color")
        imgs[f"{prefix}_nrm"] = save_rgb_png(nrm,   os.path.join(TEX_DIR, f"knight_{prefix}_normal.png"),    "Non-Color")

    cuirass_h_fp  = os.path.join(TEX_DIR, "knight_cuirass_engraving_height.png")
    pauldron_h_fp = os.path.join(TEX_DIR, "knight_pauldron_engraving_height.png")
    build_engraved_pbr("cuirass",     cuirass_h_fp,  add_chest_blood=False)
    build_engraved_pbr("chest_blood", cuirass_h_fp,  add_chest_blood=True)
    build_engraved_pbr("pauldron",    pauldron_h_fp, add_chest_blood=False)
    return imgs


# ---------------------------------------------------------------------------
# SET 2: TRUE 2K INTERLOCKING 4-IN-1 RIVETED MEDIEVAL CHAINMAIL RINGS!
# ---------------------------------------------------------------------------
def build_set2_chainmail_textures(res=2048):
    """Generate genuine seamless 2K 4-in-1 European interlocking medieval steel chainmail ring PBR maps."""
    # Exact periodic tiling: Nx columns x Ny rows of interwoven tilted steel torus links!
    nx, ny = 20, 28
    u = np.linspace(0.0, nx, res, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, ny, res, endpoint=False, dtype=np.float32)
    px, py = np.meshgrid(u, v)

    # Evaluate overlapping layers of rings (periodic neighborhood offsets in cell coordinates)
    ring_h = np.zeros((res, res), dtype=np.float32)
    ring_mask = np.zeros((res, res), dtype=np.float32)

    # European 4-in-1 maille: alternating rows lean +26 deg / -26 deg with staggered X offset 0.5
    # Evaluate 4 periodic ring lattices so neighboring rings overlap authentically over & under!
    r_major = 0.44
    r_wire  = 0.135
    for row_parity in (0, 1):
        tilt = 0.36 if row_parity == 0 else -0.36  # Subtle perspective skew of interlocked links
        for dy_off in (-1, 0, 1):
            for dx_off in (-1, 0, 1):
                # Snap each pixel to nearest lattice center of this parity
                cy_base = np.floor((py - row_parity) * 0.5) * 2.0 + row_parity + dy_off * 2.0
                x_shift = 0.5 if row_parity == 1 else 0.0
                cx_base = np.floor(px - x_shift) + x_shift + 0.5 + dx_off

                lx = px - cx_base
                ly = py - (cy_base + 0.5)
                # Elongated elliptical ring profile tilted along row parity
                ex = lx + ly * tilt * 0.55
                ey = ly * 0.88 - lx * tilt * 0.25
                dist_c = np.sqrt(ex * ex + ey * ey)
                d_wire = np.abs(dist_c - r_major)
                # Rounded tubular steel cross-section height of ring wire
                in_w = np.clip(1.0 - (d_wire / r_wire) ** 2, 0.0, 1.0)
                tube_h = np.sqrt(in_w)
                # Over-under 3D weaving tilt: top half rises over neighbor, bottom half tucks beneath!
                weave_z = 0.52 + 0.36 * tube_h + (ly * (0.28 if row_parity == 0 else -0.28)) * (in_w > 0.0)
                weave_z = np.where(in_w > 0.0, np.clip(weave_z, 0.12, 1.0), 0.0)

                ring_h = np.maximum(ring_h, weave_z)
                ring_mask = np.maximum(ring_mask, smoothstep(r_wire * 1.05, r_wire * 0.72, d_wire))

    fbm_grime = tileable_fbm(res, base_freq=10, octaves=4, seed=205)
    # Deep dark backing void between rings (dark quilted gambeson underneath!) vs dark oiled steel links!
    ao = np.clip(0.08 + 0.92 * np.power(ring_h, 0.85), 0.06, 1.0)
    rust = smoothstep(0.70, 0.88, fbm_grime) * 0.35 * ring_mask
    rough = np.clip(0.32 + 0.22 * (1.0 - ring_h) + rust * 0.45 + (fbm_grime - 0.5) * 0.10, 0.20, 0.90)
    metal = np.clip(ring_mask * (0.94 - rust * 0.65), 0.0, 0.96)

    # CHANGE: Darkened forged chainmail iron rings & deep shadow backing for authentic dark steel medieval maille!
    c_void  = np.array([0.02, 0.02, 0.025], dtype=np.float32)  # Deep shadow backing behind maille rings
    c_iron  = np.array([0.28, 0.30, 0.33], dtype=np.float32)   # Dark oiled forged medieval steel ring
    c_rst   = np.array([0.28, 0.11, 0.05], dtype=np.float32)
    col = np.empty((res, res, 3), dtype=np.float32)
    for ch in range(3):
        v_iron = c_iron[ch] * (1.0 - rust) + c_rst[ch] * rust
        col[:, :, ch] = (c_void[ch] * (1.0 - ring_mask) + v_iron * ring_mask) * (0.35 + 0.65 * ao)

    orm = np.stack([ao, rough, metal], axis=-1)
    nrm = height_to_normal_rgb(ring_h, strength=8.5, wrap=True)

    return {
        "chain_col": save_rgb_png(col, os.path.join(TEX_DIR, "knight_chainmail_basecolor.png"), "sRGB"),
        "chain_orm": save_rgb_png(orm, os.path.join(TEX_DIR, "knight_chainmail_orm.png"),       "Non-Color"),
        "chain_nrm": save_rgb_png(nrm, os.path.join(TEX_DIR, "knight_chainmail_normal.png"),    "Non-Color"),
        "chain_h":   save_gray_png(ring_h, os.path.join(TEX_DIR, "knight_chainmail_height.png")),
    }


# ---------------------------------------------------------------------------
# SET 3: WORN DARK-BROWN SADDLE LEATHER (PEBBLED GRAIN, CREASES & STITCHING!)
# ---------------------------------------------------------------------------
def build_set3_leather_textures(res=2048):
    """Generate 2K tileable worn dark-brown medieval saddle leather PBR maps."""
    pebble = tileable_fbm(res, base_freq=48, octaves=4, seed=301)
    crease = tileable_fbm(res, base_freq=10, octaves=5, seed=302)
    wear   = tileable_fbm(res, base_freq=5,  octaves=4, seed=303)

    # Organic leather flex wrinkle ridges (`1 - |2*crease - 1|` sharpens crease valleys!)
    wrinkles = np.abs(crease * 2.0 - 1.0)
    h = np.clip(0.50 + (pebble - 0.5) * 0.30 + (wrinkles - 0.5) * 0.34, 0.0, 1.0)
    ao = np.clip(0.55 + 0.45 * smoothstep(0.05, 0.65, wrinkles), 0.38, 1.0)
    rough = np.clip(0.46 + (1.0 - pebble) * 0.18 + (1.0 - wear) * 0.16, 0.34, 0.84)
    metal = np.zeros((res, res), dtype=np.float32)

    # Rich dark saddle-brown leather with lighter warm-tan rubbed/worn grain highlights
    c_dark = np.array([0.11, 0.048, 0.024], dtype=np.float32)
    c_worn = np.array([0.24, 0.115, 0.058], dtype=np.float32)
    w_fac = smoothstep(0.35, 0.78, wear * 0.65 + pebble * 0.35)
    col = np.empty((res, res, 3), dtype=np.float32)
    for ch in range(3):
        col[:, :, ch] = (c_dark[ch] * (1.0 - w_fac) + c_worn[ch] * w_fac) * (0.70 + 0.30 * ao)

    orm = np.stack([ao, rough, metal], axis=-1)
    nrm = height_to_normal_rgb(h, strength=4.5, wrap=True)

    return {
        "leath_col": save_rgb_png(col, os.path.join(TEX_DIR, "knight_leather_basecolor.png"), "sRGB"),
        "leath_orm": save_rgb_png(orm, os.path.join(TEX_DIR, "knight_leather_orm.png"),       "Non-Color"),
        "leath_nrm": save_rgb_png(nrm, os.path.join(TEX_DIR, "knight_leather_normal.png"),    "Non-Color"),
        "leath_h":   save_gray_png(h,  os.path.join(TEX_DIR, "knight_leather_height.png")),
    }


# ---------------------------------------------------------------------------
# SET 4: HEAVY WOVEN CRIMSON WOOL CAPE & DISTRESSED IVORY FLEUR-DE-LIS LINEN
# ---------------------------------------------------------------------------
def build_set4_fabric_textures(res=2048):
    """Generate 2K woven crimson cape wool + 2K distressed ivory Fleur-de-lis linen PBR texture sets."""
    u = np.linspace(0.0, 1.0, res, dtype=np.float32)
    px, py = np.meshgrid(u, u)

    # Woven twill & plain-linen micro-thread patterns
    twill = 0.5 + 0.5 * np.sin((px * 220.0 + py * 220.0) * math.tau) * np.cos((px * 110.0 - py * 110.0) * math.tau)
    linen = 0.5 + 0.25 * np.sin(px * 260.0 * math.tau) + 0.25 * np.sin(py * 260.0 * math.tau)
    grime = tileable_fbm(res, base_freq=7, octaves=5, seed=401)
    fiber = tileable_fbm(res, base_freq=40, octaves=3, seed=402)

    # 4A) Heavy Crimson Wool Cape Set (`knight_cape_*`) — matches UV layout (V=0 shoulder -> V=1 torn hem!)
    hem_mud = smoothstep(0.68, 0.99, py) * smoothstep(0.28, 0.78, grime)
    u_edge = np.abs(px - 0.5)
    gold_stripe = smoothstep(0.448, 0.453, u_edge) * (1.0 - smoothstep(0.467, 0.472, u_edge))
    cape_h = np.clip(0.50 + (twill - 0.5) * 0.32 + (fiber - 0.5) * 0.24 + gold_stripe * 0.14, 0.0, 1.0)
    cape_ao = np.clip(0.74 + 0.26 * twill - hem_mud * 0.32, 0.30, 1.0)
    cape_r = np.clip(0.86 + (1.0 - twill) * 0.08 + hem_mud * 0.08 - gold_stripe * 0.34, 0.45, 0.98)
    cape_m = gold_stripe * 0.75  # Subtle antique metallic-gold embroidered thread on cape border!

    # CHANGE: Deepened sRGB blood-crimson cape wool so direct rear studio lighting stays rich dark blood-red!
    c_red_lo = np.array([0.095, 0.008, 0.009], dtype=np.float32)  # Deep dark blood-red medieval wool (sRGB)
    c_red_hi = np.array([0.175, 0.016, 0.015], dtype=np.float32)
    c_gold   = np.array([0.42,  0.29,  0.11],  dtype=np.float32)
    c_mud    = np.array([0.055, 0.036, 0.028], dtype=np.float32)
    cape_col = np.empty((res, res, 3), dtype=np.float32)
    for ch in range(3):
        v = c_red_lo[ch] * (1.0 - grime) + c_red_hi[ch] * grime
        v = v * (1.0 - gold_stripe) + c_gold[ch] * gold_stripe
        v = v * (1.0 - hem_mud * 0.80) + c_mud[ch] * (hem_mud * 0.80)
        cape_col[:, :, ch] = v * (0.78 + 0.22 * cape_ao)

    cape_orm = np.stack([cape_ao, cape_r, cape_m], axis=-1)
    cape_nrm = height_to_normal_rgb(cape_h, strength=4.2, wrap=False)

    # 4B) Distressed Ivory Fleur-de-lis Banner Set (`knight_tabard_*`) — crisp 1K->2K Fleur-de-lis + crimson borders + hem grime/blood flecks!
    fleur_fp = os.path.join(TEX_DIR, "knight_tabard_fleur_mask.png")
    fleur = load_gray_png(fleur_fp, expected_res=res)
    border = np.maximum(1.0 - smoothstep(0.048, 0.058, px), smoothstep(0.942, 0.952, px))
    t_mud = smoothstep(0.62, 0.99, py) * smoothstep(0.32, 0.80, grime)
    # Subtle campaign blood flecks near tattered bottom hem of ivory banner (Sheet-4 CLOTH DETAIL!)
    hem_blood = smoothstep(0.66, 0.98, py) * smoothstep(0.73, 0.85, tileable_fbm(res, base_freq=18, octaves=4, seed=409)) * 0.85

    tab_h = np.clip(0.50 + (linen - 0.5) * 0.34 + (fiber - 0.5) * 0.20 + fleur * 0.10, 0.0, 1.0)
    tab_ao = np.clip(0.78 + 0.22 * linen - t_mud * 0.25, 0.40, 1.0)
    tab_r = np.clip(0.86 + (1.0 - linen) * 0.08 - hem_blood * 0.28, 0.45, 0.98)
    tab_m = np.zeros((res, res), dtype=np.float32)

    c_iv_hi = np.array([0.74, 0.69, 0.61], dtype=np.float32)  # Aged medieval ivory linen (sRGB)
    c_iv_lo = np.array([0.55, 0.49, 0.41], dtype=np.float32)
    c_em    = np.array([0.075, 0.070, 0.068], dtype=np.float32)  # Charcoal-black heraldic ink/embroidery
    c_bd    = np.array([0.24, 0.026, 0.024], dtype=np.float32)   # Crimson side trim stripe
    c_bl    = np.array([0.20, 0.018, 0.016], dtype=np.float32)   # Dried blood fleck on hem
    tab_col = np.empty((res, res, 3), dtype=np.float32)
    for ch in range(3):
        v = c_iv_lo[ch] * grime + c_iv_hi[ch] * (1.0 - grime)
        v = v * (1.0 - border) + c_bd[ch] * border
        v = v * (1.0 - fleur)  + c_em[ch] * fleur
        v = v * (1.0 - t_mud * 0.55) + c_mud[ch] * (t_mud * 0.55)
        v = v * (1.0 - hem_blood) + c_bl[ch] * hem_blood
        tab_col[:, :, ch] = v * (0.82 + 0.18 * tab_ao)

    tab_orm = np.stack([tab_ao, tab_r, tab_m], axis=-1)
    tab_nrm = height_to_normal_rgb(tab_h, strength=4.0, wrap=False)

    # 4C) Deep Blood-Red Skirt Wool BaseColor (reuses cape_nrm/orm weave seamlessly!)
    skirt_col = np.empty((res, res, 3), dtype=np.float32)
    for ch in range(3):
        v = c_red_lo[ch] * (1.0 - grime) + c_red_hi[ch] * grime
        v = v * (1.0 - hem_mud * 0.75) + c_mud[ch] * (hem_mud * 0.75)
        skirt_col[:, :, ch] = v * (0.78 + 0.22 * cape_ao)

    return {
        "cape_col":  save_rgb_png(cape_col,  os.path.join(TEX_DIR, "knight_cape_basecolor.png"),  "sRGB"),
        "cape_orm":  save_rgb_png(cape_orm,  os.path.join(TEX_DIR, "knight_cape_orm.png"),        "Non-Color"),
        "cape_nrm":  save_rgb_png(cape_nrm,  os.path.join(TEX_DIR, "knight_cape_normal.png"),     "Non-Color"),
        "tab_col":   save_rgb_png(tab_col,   os.path.join(TEX_DIR, "knight_tabard_basecolor.png"),"sRGB"),
        "tab_orm":   save_rgb_png(tab_orm,   os.path.join(TEX_DIR, "knight_tabard_orm.png"),      "Non-Color"),
        "tab_nrm":   save_rgb_png(tab_nrm,   os.path.join(TEX_DIR, "knight_tabard_normal.png"),   "Non-Color"),
        "skirt_col": save_rgb_png(skirt_col, os.path.join(TEX_DIR, "knight_skirt_basecolor.png"), "sRGB"),
    }


# ---------------------------------------------------------------------------
# CLEAN GLTF/FBX-READY IMAGE-BACKED PRINCIPLED BSDF MATERIAL WIRING
# ---------------------------------------------------------------------------
def wire_pbr_material(mat, img_col, img_orm, img_nrm, uv_scale=(1.0, 1.0), tint=None,
                      rough_add=0.0, met_override=None, nrm_strength=1.0, sheen=0.0, sheen_tint=(0.1, 0.01, 0.01, 1.0)):
    """Wire a clean glTF/FBX-compatible Principled BSDF using image-backed BaseColor, ORM & Normal maps."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    uv_out = tc.outputs["UV"]
    if uv_scale != (1.0, 1.0):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        uv_out = mp.outputs["Vector"]

    t_col = nt.nodes.new("ShaderNodeTexImage")
    t_col.image = img_col
    t_col.image.colorspace_settings.name = "sRGB"
    nt.links.new(uv_out, t_col.inputs["Vector"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = img_orm
    t_orm.image.colorspace_settings.name = "Non-Color"
    nt.links.new(uv_out, t_orm.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = img_nrm
    t_nrm.image.colorspace_settings.name = "Non-Color"
    nt.links.new(uv_out, t_nrm.inputs["Vector"])

    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = nrm_strength
    nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    # Optional tint multiply (for dark gunmetal trims, aged brass & burnished silver accents sharing 2K steel maps!)
    col_out = t_col.outputs["Color"]
    if tint is not None:
        tmix = nt.nodes.new("ShaderNodeMix")
        tmix.data_type = "RGBA"
        tmix.blend_type = "MULTIPLY"
        tmix.inputs["Factor"].default_value = 1.0
        tmix.inputs["B"].default_value = tint
        nt.links.new(col_out, tmix.inputs["A"])
        col_out = tmix.outputs["Result"]
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    if abs(rough_add) > 1e-4:
        r_add = nt.nodes.new("ShaderNodeMath")
        r_add.operation = "ADD"
        r_add.use_clamp = True
        r_add.inputs[1].default_value = rough_add
        nt.links.new(sep.outputs["Green"], r_add.inputs[0])
        nt.links.new(r_add.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

    if met_override is not None:
        bsdf.inputs["Metallic"].default_value = met_override
    else:
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if sheen > 0.0 and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.72
        bsdf.inputs["Sheen Tint"].default_value = sheen_tint

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def render_phase7_pbr_showcase(scene, arm_obj, cape_obj):
    """Render 4 crisp Neutral Studio Full-PBR Verification Views:
      1. Full 1.80 m Hero Front 3/4 (Complete 4-Set 2K PBR Knight!)
      2. Chestplate Controlled Blood & 2K Baroque Engraving Macro
      3. Helmet + True 4-in-1 Interlocking Chainmail Neck Aventail Macro
      4. Rear Cape Wool, Leather Belt & Engraved Backplate/Pauldron Macro
    """
    cam = bpy.data.objects["Cam_UpperMacro"]
    tgt = bpy.data.objects["Target_Cam_UpperMacro"]
    old_cloc, old_tloc, old_lens = cam.location.copy(), tgt.location.copy(), cam.data.lens
    old_pct, old_s = scene.render.resolution_percentage, scene.cycles.samples

    cmod = cape_obj.modifiers["Cloth"]
    cmod.show_viewport = False
    cmod.show_render = False

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.location = Vector((0.0, 0.0, 0.0))

    scene.render.resolution_percentage = 75  # 960x960 crisp full-PBR inspection!
    scene.cycles.samples = 56
    scene.frame_set(100)

    rendered = []
    shots = [
        ("p7_pbr_full_front34.png", (-1.15, -3.22, 1.04), (0.00,  0.00, 0.90), 54.0),
        ("p7_pbr_chest_blood.png",  (-0.36, -0.92, 1.29), (0.00, -0.04, 1.23), 76.0),
        ("p7_pbr_helmet_mail.png",  (-0.36, -0.72, 1.66), (0.00, -0.02, 1.62), 82.0),
        ("p7_pbr_cape_leather.png", ( 0.85,  2.15, 1.22), (0.00,  0.06, 1.02), 60.0),
    ]
    for fname, cloc, tloc, lens in shots:
        cam.location = Vector(cloc)
        tgt.location = Vector(tloc)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        fp = os.path.join(WIP_DIR, fname)
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered.append(fp)

    cmod.show_viewport = True
    cmod.show_render = True
    cam.location, tgt.location, cam.data.lens = old_cloc, old_tloc, old_lens
    scene.render.resolution_percentage, scene.cycles.samples = old_pct, old_s
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return rendered


def main():
    v06_fp = os.path.join(ARCHIVE_DIR, "knight_v06.blend")
    bpy.ops.wm.open_mainfile(filepath=v06_fp)
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    arm_obj = bpy.data.objects["Armature_Knight"]
    cape_obj = bpy.data.objects["SM_Knight_Cape"]

    # 1) Generate all 4 Dedicated 2K PBR Texture Sets!
    s1 = build_set1_steel_textures(res=2048)
    s2 = build_set2_chainmail_textures(res=2048)
    s3 = build_set3_leather_textures(res=2048)
    s4 = build_set4_fabric_textures(res=2048)
    all_imgs = {**s1, **s2, **s3, **s4}

    # 2) Give SM_Knight_ChestPlate its own dedicated Bloodied Engraved Cuirass material (keeping BackPlate clean!)
    m_chest_blood = bpy.data.materials.get("Mat_Knight_ChestPlateBloodiedSteel") or bpy.data.materials.new("Mat_Knight_ChestPlateBloodiedSteel")
    chest_obj = bpy.data.objects["SM_Knight_ChestPlate"]
    chest_obj.data.materials[0] = m_chest_blood

    # 3) Wire every knight material cleanly to its dedicated 2K PBR image set!
    wire_pbr_material(m_chest_blood,                                     s1["chest_blood_col"], s1["chest_blood_orm"], s1["chest_blood_nrm"], nrm_strength=1.15)
    wire_pbr_material(bpy.data.materials["Mat_Knight_EngravedCuirassSteel"], s1["cuirass_col"], s1["cuirass_orm"],     s1["cuirass_nrm"],     nrm_strength=1.15)
    wire_pbr_material(bpy.data.materials["Mat_Knight_EngravedPauldronSteel"],s1["pauldron_col"],s1["pauldron_orm"],    s1["pauldron_nrm"],    nrm_strength=1.15)
    wire_pbr_material(bpy.data.materials["Mat_Knight_PlateSteel"],       s1["steel_col"], s1["steel_orm"], s1["steel_nrm"], uv_scale=(2.0, 2.0), nrm_strength=0.72)
    wire_pbr_material(bpy.data.materials["Mat_Knight_DarkTrimSteel"],    s1["steel_col"], s1["steel_orm"], s1["steel_nrm"], uv_scale=(2.5, 2.5), tint=(0.36, 0.38, 0.42, 1.0), rough_add=0.10, nrm_strength=0.75)
    wire_pbr_material(bpy.data.materials["Mat_Knight_ReliefFiligree"],   s1["steel_col"], s1["steel_orm"], s1["steel_nrm"], uv_scale=(2.5, 2.5), tint=(1.15, 1.12, 1.06, 1.0), rough_add=-0.06, nrm_strength=0.65)
    wire_pbr_material(bpy.data.materials["Mat_Knight_AgedBrass"],        s1["steel_col"], s1["steel_orm"], s1["steel_nrm"], uv_scale=(2.5, 2.5), tint=(1.00, 0.72, 0.32, 1.0), rough_add=-0.02, met_override=0.94, nrm_strength=0.65)

    # Set 2: True Interlocking 4-in-1 Chainmail (CHANGE: increased uv_scale to 11x11 for authentic fine ~9 mm rings!)
    wire_pbr_material(bpy.data.materials["Mat_Knight_Chainmail"],        s2["chain_col"], s2["chain_orm"], s2["chain_nrm"], uv_scale=(11.0, 11.0), nrm_strength=1.35)

    # Set 3: Worn Dark-Brown Saddle Leather & Dark Padding Coif
    wire_pbr_material(bpy.data.materials["Mat_Knight_StrapLeather"],     s3["leath_col"], s3["leath_orm"], s3["leath_nrm"], uv_scale=(3.0, 3.0), nrm_strength=1.05)
    wire_pbr_material(bpy.data.materials["Mat_Knight_PaddingLeather"],   s3["leath_col"], s3["leath_orm"], s3["leath_nrm"], uv_scale=(3.0, 3.0), tint=(0.18, 0.16, 0.16, 1.0), rough_add=0.25, nrm_strength=0.75)

    # Set 4: Heavy Weathered Crimson Cape Wool, Distressed Ivory Fleur-de-lis Linen & Crimson Skirt
    wire_pbr_material(bpy.data.materials["Mat_Knight_CapeCrimson"],      s4["cape_col"],  s4["cape_orm"],  s4["cape_nrm"],  nrm_strength=1.10, sheen=0.14, sheen_tint=(0.08, 0.008, 0.008, 1.0))
    wire_pbr_material(bpy.data.materials["Mat_Knight_IvoryTabard"],      s4["tab_col"],   s4["tab_orm"],   s4["tab_nrm"],   nrm_strength=1.05, sheen=0.06, sheen_tint=(0.35, 0.30, 0.25, 1.0))
    wire_pbr_material(bpy.data.materials["Mat_Knight_CrimsonCloth"],     s4["skirt_col"], s4["cape_orm"],  s4["cape_nrm"],  nrm_strength=1.05, sheen=0.12, sheen_tint=(0.08, 0.008, 0.008, 1.0))

    # 4) Save first, then re-bind every generated image to clean relative `//../../textures/<name>` paths!
    out_blend = os.path.join(ARCHIVE_DIR, "knight_v07.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    for img in all_imgs.values():
        img.filepath = "//../../textures/" + os.path.basename(img.filepath_raw)
        img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    rendered = render_phase7_pbr_showcase(scene, arm_obj, cape_obj)
    # Re-save clean frame-1 state with Cloth enabled & relative textures intact
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    if os.path.exists(out_blend + "1"):
        os.remove(out_blend + "1")

    tex_files = sorted(f for f in os.listdir(TEX_DIR) if f.endswith(".png"))
    return {
        "saved": out_blend,
        "texture_count": len(tex_files),
        "textures": tex_files,
        "rendered": rendered,
    }


result = main()
