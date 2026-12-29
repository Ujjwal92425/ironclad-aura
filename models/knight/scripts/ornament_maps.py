"""Vectorized NumPy SDF Ornament & Heraldry Map Generator for Model 03 (Medieval Knight).

Generates crisp, smoothly beveled 3D repousse heightmaps & heraldic fabric masks saved to
`models/knight/textures/` (zero external dependencies beyond Blender's built-in NumPy + bpy):
  1. `knight_cuirass_engraving_height.png` (2048x2048) — Symmetrical 3-tier royal baroque acanthus
     scrollwork, logarithmic volute spirals, gothic leaf fronds, rosette blossoms & punched stipple
     background aligned to the exact parametric (U, V) panels of SM_Knight_ChestPlate & BackPlate.
  2. `knight_tabard_fleur_mask.png` (1024x1024) — Museum-accurate medieval gothic Fleur-de-lis
     heraldic crest + crimson edge border stripes aligned to SM_Knight_WaistCloth banner UVs.
"""
import math
import os
import bpy
import numpy as np


def _smoothstep(edge0, edge1, x):
    """Smooth Hermite interpolation in [0..1]."""
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _dist_seg(px, py, ax, ay, bx, by):
    """Exact vectorized distance from 2D grid (px, py) to segment (a->b) plus parameter t in [0..1]."""
    abx, aby = bx - ax, by - ay
    apx, apy = px - ax, py - ay
    denom = abx * abx + aby * aby + 1e-12
    t = np.clip((apx * abx + apy * aby) / denom, 0.0, 1.0)
    dx = apx - abx * t
    dy = apy - aby * t
    return np.sqrt(dx * dx + dy * dy), t


def _draw_polyline_relief(height, px, py, pts, r_start, r_mid, r_end, amp=1.0, dome=True):
    """Stamp a smooth tapered rounded-profile repousse rib/vine along `pts` into `height`."""
    n = len(pts) - 1
    if n < 1:
        return
    # Compute bounding box padded by max radius so we only touch local pixels (10x faster!)
    r_max = max(r_start, r_mid, r_end) * 1.45
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs) - r_max, max(xs) + r_max
    y0, y1 = min(ys) - r_max, max(ys) + r_max

    H, W = height.shape
    ix0 = max(0, int(x0 * W) - 1)
    ix1 = min(W, int(x1 * W) + 2)
    iy0 = max(0, int(y0 * H) - 1)
    iy1 = min(H, int(y1 * H) + 2)
    if ix0 >= ix1 or iy0 >= iy1:
        return

    sub_x = px[iy0:iy1, ix0:ix1]
    sub_y = py[iy0:iy1, ix0:ix1]
    best = np.zeros_like(sub_x)

    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        d, t_seg = _dist_seg(sub_x, sub_y, ax, ay, bx, by)
        t_tot = (i + t_seg) / n
        # Smooth bell taper: r_start -> r_mid -> r_end
        s = np.sin(t_tot * math.pi)
        r = (r_start * (1.0 - t_tot) + r_end * t_tot) * (1.0 - 0.5 * s) + r_mid * (0.5 * s) + 0.0005
        # Soft dome profile: rounded metallic ridge catching crisp grazing specular highlights!
        if dome:
            u = np.clip(1.0 - (d / r) ** 2, 0.0, 1.0)
            val = np.sqrt(u) * amp
        else:
            val = (1.0 - _smoothstep(r * 0.65, r, d)) * amp
        best = np.maximum(best, val)

    height[iy0:iy1, ix0:ix1] = np.maximum(height[iy0:iy1, ix0:ix1], best)


def _draw_acanthus_leaf(height, px, py, origin, angle, length, width, bend=0.35, amp=0.92):
    """Stamp a graceful curved gothic acanthus leaf frond with central vein & rounded lobes."""
    ox, oy = origin
    steps = 10
    pts = []
    for k in range(steps + 1):
        t = k / steps
        ang = angle + bend * (t ** 1.35)
        dist = length * t
        pts.append((ox + math.cos(ang) * dist, oy + math.sin(ang) * dist))
    _draw_polyline_relief(height, px, py, pts, width * 0.55, width, width * 0.14, amp=amp, dome=True)


def _draw_spiral_volute(height, px, py, center, r_outer, r_inner, a_start, a_sweep, thickness, leaves=True, amp=0.96):
    """Stamp a baroque spiral vine volute with optional branching acanthus leaf fronds."""
    cx, cy = center
    steps = 22
    pts = []
    for k in range(steps + 1):
        t = k / steps
        ang = a_start + a_sweep * t
        # Logarithmic-feel spiral curl
        r = r_outer * ((1.0 - t) ** 0.85) + r_inner * (t ** 0.85)
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    _draw_polyline_relief(height, px, py, pts, thickness * 0.95, thickness * 1.10, thickness * 0.35, amp=amp, dome=True)

    # Central floral berry dot inside spiral eye
    _draw_polyline_relief(height, px, py, [(cx, cy), (cx + 1e-4, cy)], thickness * 1.15, thickness * 1.15, thickness * 1.15, amp=amp * 0.95)

    if leaves:
        sign = 1.0 if a_sweep > 0 else -1.0
        for t_leaf, l_scale, side in [(0.16, 1.0, 1.0), (0.34, 0.88, -1.0), (0.52, 0.72, 1.0), (0.70, 0.56, -1.0)]:
            idx = int(t_leaf * steps)
            p0 = pts[idx]
            p1 = pts[min(steps, idx + 1)]
            tang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            leaf_ang = tang + side * sign * 0.52
            _draw_acanthus_leaf(
                height, px, py, p0, leaf_ang,
                length=r_outer * 0.55 * l_scale,
                width=thickness * 1.25 * l_scale,
                bend=side * sign * 0.42,
                amp=amp * 0.88,
            )


def _draw_rosette(height, px, py, center, radius, petals=6, amp=0.95):
    """Stamp a carved gothic floral rosette medallion."""
    cx, cy = center
    for k in range(petals):
        ang = (k / petals) * math.tau
        _draw_acanthus_leaf(height, px, py, (cx, cy), ang, radius, radius * 0.34, bend=0.08, amp=amp * 0.88)
    _draw_polyline_relief(height, px, py, [(cx, cy), (cx + 1e-4, cy)], radius * 0.30, radius * 0.30, radius * 0.30, amp=amp)


def _save_grayscale_png(arr_01, filepath):
    """Save a 2D float32 [0..1] array cleanly as an RGBA PNG via Blender's native Image datablock."""
    H, W = arr_01.shape
    rgba = np.empty((H, W, 4), dtype=np.float32)
    # Blender Image pixels are bottom-to-top (row 0 = V=0) — arr_01 already matches V in [0..1]!
    rgba[:, :, 0] = arr_01
    rgba[:, :, 1] = arr_01
    rgba[:, :, 2] = arr_01
    rgba[:, :, 3] = 1.0

    img_name = os.path.basename(filepath)
    old = bpy.data.images.get(img_name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(img_name, width=W, height=H, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def generate_cuirass_engraving_map(tex_dir, res=2048):
    """Generate 2048x2048 symmetrical royal baroque acanthus engraving heightmap for ChestPlate & BackPlate.

    UV layout matches exact parametric cuirass coordinates:
      U in [0..1] -> left (-1) to right (+1), center keel at U = 0.50!
      V in [0..1] -> waist bottom (0.0) to neckline top (1.0):
        - Tier 1 (Upper Pectoral Panels):  V in [0.69..0.93], |U - 0.5| in [0.06..0.41]
        - Tier 2 (Mid Thoracic Panels):    V in [0.44..0.65], |U - 0.5| in [0.06..0.42]
        - Tier 3 (Lower Plackart Panels):  V in [0.07..0.41], |U - 0.5| in [0.06..0.41]
    """
    os.makedirs(tex_dir, exist_ok=True)
    fp = os.path.join(tex_dir, "knight_cuirass_engraving_height.png")

    # Build HALF-width (right side U in [0.5..1.0]) then mirror symmetrically across U=0.5 -> 2x faster & 100% symmetric!
    half_w = res // 2
    u_half = np.linspace(0.5, 1.0, half_w, dtype=np.float32)
    v_full = np.linspace(0.0, 1.0, res, dtype=np.float32)
    px, py = np.meshgrid(u_half, v_full)

    # Coordinate remap for helper functions (local x in [0..1] = half-panel, y in [0..1] = full height)
    # Use x_norm = (px - 0.5) * 2.0 in [0..1] so circles stay visually round!
    # Wait: chestplate physical aspect is ~0.42m wide (half=0.21m) x 0.40m tall -> half_w : full_h ≈ 0.52 : 1.0!
    # So px directly in [0.5..1.0] (span 0.5) vs py in [0..1.0] (span 1.0) ALREADY has true 1:1 physical aspect ratio!
    # We pass normalized array coords `x_arr = (px - 0.5) * 2.0` ONLY for indexing; let's work directly in `(gx, gy)`
    # where `gx in [0.0..0.5]` (distance from center keel) and `gy in [0.0..1.0]`!
    gx = px - 0.5  # [0.0..0.5] exact physical aspect!
    gy = py        # [0.0..1.0]

    # Helper wrapper mapping physical (gx, gy) into array indices [0..half_w, 0..res]
    def stamp_poly(pts_g, r0, r1, r2, amp=1.0):
        pts_u = [(p[0] * 2.0, p[1]) for p in pts_g]
        # Scale x-coord to [0..1] index grid but compute true isotropic physical distance!
        r_max = max(r0, r1, r2) * 1.5
        xs = [p[0] for p in pts_g]
        ys = [p[1] for p in pts_g]
        ix0 = max(0, int((min(xs) - r_max) * 2.0 * half_w) - 1)
        ix1 = min(half_w, int((max(xs) + r_max) * 2.0 * half_w) + 2)
        iy0 = max(0, int((min(ys) - r_max) * res) - 1)
        iy1 = min(res, int((max(ys) + r_max) * res) + 2)
        if ix0 >= ix1 or iy0 >= iy1:
            return
        sx = gx[iy0:iy1, ix0:ix1]
        sy = gy[iy0:iy1, ix0:ix1]
        best = np.zeros_like(sx)
        n = len(pts_g) - 1
        for i in range(n):
            ax, ay = pts_g[i]
            bx, by = pts_g[i + 1]
            d, ts = _dist_seg(sx, sy, ax, ay, bx, by)
            tt = (i + ts) / n
            s = np.sin(tt * math.pi)
            r = (r0 * (1.0 - tt) + r2 * tt) * (1.0 - 0.5 * s) + r1 * (0.5 * s) + 0.0004
            u = np.clip(1.0 - (d / r) ** 2, 0.0, 1.0)
            best = np.maximum(best, np.sqrt(u) * amp)
        h_half[iy0:iy1, ix0:ix1] = np.maximum(h_half[iy0:iy1, ix0:ix1], best)

    def stamp_leaf(origin, angle, length, width, bend=0.35, amp=0.90):
        ox, oy = origin
        pts = [(ox + math.cos(angle + bend * (k / 9.0) ** 1.3) * length * (k / 9.0),
                oy + math.sin(angle + bend * (k / 9.0) ** 1.3) * length * (k / 9.0)) for k in range(10)]
        stamp_poly(pts, width * 0.52, width, width * 0.14, amp=amp)

    def stamp_spiral(center, r_out, r_in, a0, sweep, thick, leaves=True, amp=0.96):
        cx, cy = center
        steps = 22
        pts = []
        for k in range(steps + 1):
            t = k / steps
            ang = a0 + sweep * t
            r = r_out * ((1.0 - t) ** 0.84) + r_in * (t ** 0.84)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        stamp_poly(pts, thick * 0.90, thick * 1.05, thick * 0.34, amp=amp)
        stamp_poly([(cx, cy), (cx + 1e-4, cy)], thick * 1.05, thick * 1.05, thick * 1.05, amp=amp * 0.92)
        if leaves:
            sgn = 1.0 if sweep > 0 else -1.0
            for tl, ls, sd in [(0.14, 1.0, 1.0), (0.30, 0.88, -1.0), (0.48, 0.74, 1.0), (0.66, 0.58, -1.0)]:
                idx = int(tl * steps)
                p0, p1 = pts[idx], pts[min(steps, idx + 1)]
                tang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
                stamp_leaf(p0, tang + sd * sgn * 0.54, r_out * 0.58 * ls, thick * 1.25 * ls, bend=sd * sgn * 0.44, amp=amp * 0.88)

    def stamp_rosette(center, rad, petals=6, amp=0.94):
        cx, cy = center
        for k in range(petals):
            stamp_leaf((cx, cy), (k / petals) * math.tau, rad, rad * 0.34, bend=0.06, amp=amp * 0.88)
        stamp_poly([(cx, cy), (cx + 1e-4, cy)], rad * 0.28, rad * 0.28, rad * 0.28, amp=amp)

    # Start with subtle hammered/stippled recessed ground at 0.22 (raised relief reaches 0.98!)
    rng = np.random.default_rng(42)
    stipple = rng.normal(0.0, 0.025, size=(res, half_w)).astype(np.float32)
    h_half = np.clip(0.20 + stipple, 0.12, 0.28)

    # Fine engraved inner panel border frames (double hairline framing each thoracic tier!)
    for (x0, x1, y0, y1) in [
        (0.072, 0.395, 0.710, 0.915),  # Tier 1: Upper Pectoral Panel
        (0.072, 0.405, 0.460, 0.650),  # Tier 2: Mid Thoracic Panel
        (0.072, 0.395, 0.075, 0.380),  # Tier 3: Lower Plackart Panel
    ]:
        rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        stamp_poly(rect, 0.0042, 0.0042, 0.0042, amp=0.82)

    # ---- TIER 1: UPPER PECTORAL ROYAL BAROQUE ACANTHUS & ROSE PANEL (gy in [0.71..0.91]) ----
    stamp_rosette((0.235, 0.815), 0.036, petals=8, amp=0.98)
    stamp_spiral((0.145, 0.835), 0.066, 0.008, -0.4,  4.8, 0.0068, leaves=True, amp=0.96)
    stamp_spiral((0.325, 0.815), 0.064, 0.008,  2.8, -4.8, 0.0066, leaves=True, amp=0.96)
    stamp_spiral((0.210, 0.748), 0.042, 0.006,  0.3, -4.2, 0.0052, leaves=True, amp=0.90)
    stamp_spiral((0.355, 0.875), 0.034, 0.005,  1.2,  4.0, 0.0048, leaves=True, amp=0.88)
    # Flowing S-vine connecting the pectoral scrolls seamlessly
    stamp_poly([(0.095, 0.735), (0.155, 0.775), (0.235, 0.815), (0.315, 0.855), (0.375, 0.885)], 0.0055, 0.0072, 0.0042, amp=0.94)
    stamp_leaf((0.115, 0.895), -0.35, 0.055, 0.008, bend=-0.35, amp=0.88)
    stamp_leaf((0.365, 0.740),  2.55, 0.052, 0.008, bend= 0.35, amp=0.88)

    # ---- TIER 2: MID THORACIC SCROLLWORK PANEL (gy in [0.46..0.65]) ----
    stamp_rosette((0.245, 0.555), 0.034, petals=6, amp=0.96)
    stamp_spiral((0.145, 0.560), 0.062, 0.008,  0.5, -4.9, 0.0064, leaves=True, amp=0.95)
    stamp_spiral((0.335, 0.545), 0.062, 0.008,  3.5,  4.9, 0.0064, leaves=True, amp=0.95)
    stamp_spiral((0.235, 0.495), 0.038, 0.006, -1.2,  4.0, 0.0050, leaves=True, amp=0.90)
    stamp_poly([(0.095, 0.625), (0.175, 0.585), (0.245, 0.555), (0.325, 0.520), (0.385, 0.485)], 0.0052, 0.0070, 0.0042, amp=0.94)
    stamp_leaf((0.115, 0.480),  0.42, 0.054, 0.008, bend= 0.30, amp=0.88)
    stamp_leaf((0.365, 0.620), -2.45, 0.054, 0.008, bend=-0.30, amp=0.88)

    # ---- TIER 3: LOWER PLACKART BAROQUE VINE & ROYAL FLOURISH PANEL (gy in [0.08..0.38]) ----
    stamp_rosette((0.225, 0.225), 0.038, petals=8, amp=0.97)
    stamp_spiral((0.145, 0.275), 0.064, 0.008, -0.8,  5.0, 0.0066, leaves=True, amp=0.95)
    stamp_spiral((0.315, 0.210), 0.064, 0.008,  2.2, -5.0, 0.0066, leaves=True, amp=0.95)
    stamp_spiral((0.165, 0.135), 0.046, 0.006,  1.0, -4.4, 0.0056, leaves=True, amp=0.92)
    stamp_spiral((0.335, 0.125), 0.042, 0.006,  3.8,  4.2, 0.0052, leaves=True, amp=0.90)
    stamp_poly([(0.095, 0.345), (0.160, 0.285), (0.225, 0.225), (0.295, 0.165), (0.365, 0.105)], 0.0055, 0.0072, 0.0044, amp=0.94)
    # Corner gothic acanthus flourishes filling the outer flank cleanly
    stamp_leaf((0.105, 0.105),  0.65, 0.055, 0.0085, bend=-0.35, amp=0.88)
    stamp_leaf((0.360, 0.310), -2.35, 0.055, 0.0085, bend= 0.35, amp=0.88)

    # Mirror left half cleanly from right half so cuirass engraving is 100% royal symmetrical!
    full = np.concatenate([h_half[:, ::-1], h_half], axis=1)
    img = _save_grayscale_png(np.clip(full, 0.0, 1.0), fp)
    return fp, img


def generate_tabard_fleur_map(tex_dir, res=1024):
    """Generate crisp 1024x1024 museum-accurate Medieval Gothic Fleur-de-lis & border mask for ivory banners.

    UV layout on SM_Knight_WaistCloth: U in [0..1] left-to-right, V in [0..1] top waist (0) to torn hem (1).
    We draw the emblem centered at (U=0.50, V=0.46) with graceful curved gothic petals & sharp lance tip!
    """
    os.makedirs(tex_dir, exist_ok=True)
    fp = os.path.join(tex_dir, "knight_tabard_fleur_mask.png")

    u = np.linspace(0.0, 1.0, res, dtype=np.float32)
    v = np.linspace(0.0, 1.0, res, dtype=np.float32)
    px, py = np.meshgrid(u, v)

    # Center coordinates: x in [-1..+1], y in [-1..+1] (+y = UP toward waist belt, matching banner aspect 1:2.6!)
    # Because banner is ~0.18m wide x 0.48m tall (aspect 1 : 2.65), scaling dy by 2.55 keeps the fleur-de-lis 1:1 round!
    ax = np.abs(px - 0.50) * 2.0        # [0..1] from center line
    dy = (0.48 - py) * 2.55             # +dy UP toward belt, -dy DOWN toward torn hem!

    mask = np.zeros((res, res), dtype=np.float32)

    # 1) Tall Graceful Central Gothic Lance Petal (dy in [-0.14..+0.78]): pointed spearhead with swelling belly & narrow waist
    t_c = (dy + 0.14) / 0.92
    # Gothic teardrop width profile: pinches tight at tie-bar (t=0.08), swells gracefully at t=0.48, tapers to razor tip (t=1.0)
    w_c = np.where((t_c >= 0.0) & (t_c <= 1.0),
                   0.135 * (np.maximum(0.0, np.sin(np.clip(t_c, 0.0, 1.0) * math.pi)) ** 0.72) * (0.45 + 0.85 * np.maximum(0.0, np.sin(np.clip(t_c, 0.0, 1.0) * math.pi * 0.82))),
                   0.0)
    mask = np.maximum(mask, (1.0 - _smoothstep(w_c - 0.012, w_c + 0.008, ax)) * ((t_c >= 0.0) & (t_c <= 1.0)))

    # 2) Twin Sweeping Gothic S-Curved Side Petals (Bezier spine sweeping up-outward and curling gracefully down to pointed tips!)
    # Parametric curve in (ax, dy) coordinates -> drawn with crisp anti-aliased tapered ribbon!
    def draw_bezier_petal(p0, p1, p2, p3, w0, w_mid, w1, steps=28):
        nonlocal mask
        pts = []
        for k in range(steps + 1):
            t = k / steps
            mt = 1.0 - t
            bx = mt**3 * p0[0] + 3*mt**2*t * p1[0] + 3*mt*t**2 * p2[0] + t**3 * p3[0]
            by = mt**3 * p0[1] + 3*mt**2*t * p1[1] + 3*mt*t**2 * p2[1] + t**3 * p3[1]
            pts.append((bx, by))
        for i in range(steps):
            a_pt, b_pt = pts[i], pts[i + 1]
            d, ts = _dist_seg(ax, dy, a_pt[0], a_pt[1], b_pt[0], b_pt[1])
            tt = (i + ts) / steps
            s = np.sin(tt * math.pi)
            w = (w0 * (1.0 - tt) + w1 * tt) * (1.0 - 0.55 * s) + w_mid * (0.55 * s)
            mask = np.maximum(mask, 1.0 - _smoothstep(w - 0.010, w + 0.008, d))

    # Upper graceful curved side petal arching high beside central lance then curling outward & down to gothic point!
    draw_bezier_petal((0.06, -0.08), (0.14, 0.56), (0.64, 0.60), (0.52, 0.08), 0.055, 0.115, 0.012, steps=32)
    # Inner curled barb hook at tip of side petal
    draw_bezier_petal((0.52, 0.08), (0.46, 0.00), (0.36, 0.06), (0.40, 0.16), 0.020, 0.026, 0.010, steps=12)

    # 3) Sculpted Double-Flanged Horizontal Heraldic Tie-Band (dy in [-0.17..-0.05], ax <= 0.34)
    in_bar = (dy >= -0.175) & (dy <= -0.055)
    bar_w = 0.35 - 0.06 * np.abs((dy + 0.115) / 0.06)
    mask = np.maximum(mask, (1.0 - _smoothstep(bar_w - 0.012, bar_w + 0.008, ax)) * in_bar)
    # Decorative raised end-caps on tie band
    d_cap = np.sqrt((ax - 0.34) ** 2 + (dy + 0.115) ** 2)
    mask = np.maximum(mask, 1.0 - _smoothstep(0.055, 0.072, d_cap))

    # 4) Lower Tri-Pointed Gothic Root Finials (central lower spearhead + twin gracefully curling lower roots!)
    t_lc = (-0.16 - dy) / 0.44
    w_lc = np.where((t_lc >= 0.0) & (t_lc <= 1.0), 0.115 * (np.maximum(0.0, np.sin(np.clip(t_lc, 0.0, 1.0) * math.pi)) ** 0.75), 0.0)
    mask = np.maximum(mask, (1.0 - _smoothstep(w_lc - 0.012, w_lc + 0.008, ax)) * ((t_lc >= 0.0) & (t_lc <= 1.0)))
    draw_bezier_petal((0.06, -0.16), (0.12, -0.34), (0.38, -0.44), (0.44, -0.26), 0.045, 0.074, 0.010, steps=22)

    # Subtle weathered fabric Distress / cracked paint wear along edges so it feels battle-worn!
    rng = np.random.default_rng(77)
    wear = rng.uniform(0.0, 1.0, size=(res, res)).astype(np.float32)
    # Tiny crisp wear specks only near very faint threshold
    mask = np.clip(mask - (wear > 0.965).astype(np.float32) * 0.28, 0.0, 1.0)

    img = _save_grayscale_png(mask, fp)
    return fp, img


# CHANGE: Added 2K symmetrical Pauldron Sunburst Medallion & Baroque Acanthus Engraving map for Phase 4 shoulders & vambraces.
def generate_pauldron_engraving_map(tex_dir, res=2048):
    """Generate 2048x2048 SDF repousse engraving heightmap for Pauldrons, Elbow Couters & Vambraces.

    UV layout [0..1]x[0..1]:
      - Center (0.50, 0.54): Ornate circular sunburst/rosette medallion (matching Sheet-4 SHOULDER ARMOR
        & user's engraved armor references) framed by concentric beaded rings.
      - Flanking wings (U in [0.08..0.92], V in [0.10..0.92]): Symmetrical curling baroque acanthus
        volutes, gothic leaf fronds & double-line border moldings on stippled oxidized iron ground.
    """
    os.makedirs(tex_dir, exist_ok=True)
    fp = os.path.join(tex_dir, "knight_pauldron_engraving_height.png")

    u = np.linspace(0.0, 1.0, res, dtype=np.float32)
    v = np.linspace(0.0, 1.0, res, dtype=np.float32)
    px, py = np.meshgrid(u, v)

    rng = np.random.default_rng(108)
    stipple = rng.normal(0.0, 0.025, size=(res, res)).astype(np.float32)
    height = np.clip(0.20 + stipple, 0.12, 0.28)

    # Outer double-line engraved border frame
    for pad, w in [(0.06, 0.0085), (0.09, 0.0045)]:
        rect = [(pad, pad), (1.0 - pad, pad), (1.0 - pad, 1.0 - pad), (pad, 1.0 - pad), (pad, pad)]
        _draw_polyline_relief(height, px, py, rect, w, w, w, amp=0.84)

    # Grand Central Circular Sunburst / Rosette Shoulder Medallion at (0.50, 0.54)
    cx, cy = 0.50, 0.54
    for rad, thick, amp in [(0.235, 0.011, 0.96), (0.195, 0.006, 0.88), (0.088, 0.007, 0.94)]:
        ring = [(cx + math.cos((k / 48.0) * math.tau) * rad, cy + math.sin((k / 48.0) * math.tau) * rad) for k in range(49)]
        _draw_polyline_relief(height, px, py, ring, thick, thick, thick, amp=amp)

    # 16 Decorative Perimeter Beads between concentric rings + 12 Radiating Gothic Sunburst Rays!
    for k in range(16):
        ang = (k / 16.0) * math.tau
        bx, by = cx + math.cos(ang) * 0.215, cy + math.sin(ang) * 0.215
        _draw_polyline_relief(height, px, py, [(bx, by), (bx + 1e-4, by)], 0.0085, 0.0085, 0.0085, amp=0.95)
    for k in range(12):
        ang = (k / 12.0) * math.tau
        _draw_acanthus_leaf(height, px, py, (cx + math.cos(ang) * 0.092, cy + math.sin(ang) * 0.092),
                            ang, length=0.098, width=0.013, bend=0.14 if (k % 2 == 0) else -0.14, amp=0.93)
    # Central 8-petal Royal Gothic Rose Boss inside medallion
    _draw_rosette(height, px, py, (cx, cy), radius=0.072, petals=8, amp=0.99)

    # Symmetrical Flanking Baroque Acanthus Scrollwork & Spiral Volutes around the medallion!
    for sx in (-1.0, 1.0):
        # Upper flank grand spiral volutes
        _draw_spiral_volute(height, px, py, (0.50 + sx * 0.30, 0.78), 0.095, 0.012,
                            0.4 if sx > 0 else (math.pi - 0.4), sx * -4.8, 0.010, leaves=True, amp=0.95)
        # Mid-outer sweeping scrollwork
        _draw_spiral_volute(height, px, py, (0.50 + sx * 0.34, 0.48), 0.092, 0.012,
                            -0.6 if sx > 0 else (math.pi + 0.6), sx * 4.8, 0.010, leaves=True, amp=0.95)
        # Lower apron scrollwork curls
        _draw_spiral_volute(height, px, py, (0.50 + sx * 0.24, 0.22), 0.088, 0.010,
                            1.1 if sx > 0 else (math.pi - 1.1), sx * -4.6, 0.0095, leaves=True, amp=0.94)
        # Connecting S-vine tying upper/mid/lower scrollwork gracefully around the medallion
        vine = [
            (0.50 + sx * 0.14, 0.86), (0.50 + sx * 0.26, 0.78), (0.50 + sx * 0.36, 0.62),
            (0.50 + sx * 0.34, 0.42), (0.50 + sx * 0.26, 0.24), (0.50 + sx * 0.10, 0.16),
        ]
        _draw_polyline_relief(height, px, py, vine, 0.008, 0.011, 0.006, amp=0.92)

    # Top & bottom crown fleur-accents on centerline
    _draw_rosette(height, px, py, (0.50, 0.855), radius=0.042, petals=6, amp=0.94)
    _draw_rosette(height, px, py, (0.50, 0.195), radius=0.048, petals=6, amp=0.94)

    img = _save_grayscale_png(np.clip(height, 0.0, 1.0), fp)
    return fp, img

