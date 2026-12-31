"""Prepare the house textures.  python -P textures.py <download_dir> <out_dir>
<download_dir> holds ph/<asset>_{diff,nor_gl,arm}.jpg (Poly Haven 1k) and leafzip/t_2048-PNG.png
(ambientCG LeafSet023 preview, transparent). See docs/credits/houses.md."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)


def save(img, name, q=82):
    img.save(os.path.join(out, name + '.webp'), 'WEBP', quality=q, method=6)


# ---- PBR sets ----
SETS = {
    'stone': 'medieval_blocks_05', 'stonegrey': 'stone_wall_04', 'plaster': 'white_rough_plaster',
    'timber': 'rough_wood', 'planks': 'weathered_planks', 'tiles': 'clay_roof_tiles_03',
    'slate': 'roof_slates_02', 'thatch': 'reed_roof_04',
}
for name, asset in SETS.items():
    d = Image.open(f'{src}/ph/{asset}_diff.jpg').convert('RGB')
    a = np.asarray(d, np.float32)
    if name == 'plaster':  # calmer whitewash: keep the grain, tone the big peeled patches down
        a = a * 0.55 + np.array([214, 208, 194], np.float32) * 0.45
    if name == 'timber':   # dark oak
        a = a * np.array([0.60, 0.48, 0.38], np.float32)
    if name == 'planks':   # lift so per-variant paint tints stay readable
        a = np.clip(a * 1.45, 0, 255)
    if name == 'thatch':
        a = a * np.array([0.90, 0.82, 0.66], np.float32)
        a = a[:, :, :]
        a[:40] = a[40:80][::-1]  # the source has a grassy strip along the top edge
    if name == 'slate':
        a = a * np.array([0.60, 0.63, 0.68], np.float32)
    d = Image.fromarray(a.astype(np.uint8))
    size = 1024 if name in ('stone', 'plaster', 'tiles', 'stonegrey') else 512
    save(d.resize((size, size), Image.LANCZOS), name + '_diff', 80)
    n = Image.open(f'{src}/ph/{asset}_nor_gl.jpg').convert('RGB')
    save(n.resize((size if size == 512 else 768,) * 2, Image.LANCZOS), name + '_nor', 80)
    r = Image.open(f'{src}/ph/{asset}_arm.jpg').convert('RGB')
    save(r.resize((256, 256), Image.LANCZOS), name + '_arm', 80)

# ---- foliage atlas: ivy clump (left), flower clump (right) ----
sheet = Image.open(f'{src}/leafzip/t_2048-PNG.png').convert('RGBA')
al = np.asarray(sheet)[:, :, 3] > 40


def spans(mask):
    idx = np.flatnonzero(mask)
    cuts = np.flatnonzero(np.diff(idx) > 8)
    return list(zip(idx[np.r_[0, cuts + 1]], idx[np.r_[cuts, len(idx) - 1]] + 1))


leaves = []
for y0, y1 in spans(al.any(axis=1)):
    for x0, x1 in spans(al[y0:y1].any(axis=0)):
        if x1 - x0 > 100 and y1 - y0 > 100:
            leaves.append(sheet.crop((int(x0), int(y0), int(x1), int(y1))))
assert len(leaves) >= 4, f'found {len(leaves)} leaves'


def leaf(size, tint, angle):
    im = leaves[rng.integers(len(leaves))].copy()
    im.thumbnail((size, size), Image.LANCZOS)
    a = np.asarray(im, np.float32).copy()
    a[:, :, :3] *= np.array(tint, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').rotate(angle, expand=True, resample=Image.BICUBIC)


def clump(n, size, tint, radius):
    c = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    for i in range(n):
        ang = rng.uniform(0, 6.283)
        r = radius * np.sqrt(rng.uniform())
        k = 0.55 + 0.55 * i / n  # back leaves darker
        im = leaf(int(size * rng.uniform(0.7, 1.15)), [t * k for t in tint], rng.uniform(0, 360))
        x, y = int(256 + r * np.cos(ang) - im.width / 2), int(256 + r * np.sin(ang) - im.height / 2)
        c.alpha_composite(im, (max(0, min(x, 512 - im.width)), max(0, min(y, 512 - im.height))))
    return c


ivy = clump(190, 80, (0.30, 0.40, 0.24), 215)
flow = clump(85, 96, (0.40, 0.52, 0.30), 195)
big = flow.resize((2048, 2048), Image.NEAREST)
dr = ImageDraw.Draw(big)
COLS = [(196, 28, 34), (214, 62, 82), (232, 226, 214), (150, 34, 120), (222, 160, 36)]
for _ in range(46):
    ang, r = rng.uniform(0, 6.283), 780 * np.sqrt(rng.uniform())
    cx, cy = 1024 + r * np.cos(ang), 1024 + r * np.sin(ang)
    col = np.array(COLS[rng.integers(len(COLS)) if rng.uniform() < 0.3 else 0], float)
    for _f in range(rng.integers(5, 11)):
        fx, fy = cx + rng.normal(0, 55), cy + rng.normal(0, 55)
        rad, base = rng.uniform(34, 50), rng.uniform(0, 6.283)
        shade = rng.uniform(0.7, 1.12)
        for p in range(5):
            t = base + p * 1.2566
            px, py = fx + 0.55 * rad * np.cos(t), fy + 0.55 * rad * np.sin(t)
            dr.ellipse([px - rad * .55, py - rad * .55, px + rad * .55, py + rad * .55],
                       fill=tuple(int(min(255, v * shade * (0.92 if p % 2 else 1))) for v in col) + (255,))
        dr.ellipse([fx - 9, fy - 9, fx + 9, fy + 9], fill=(230, 190, 60, 255))
flow = big.resize((512, 512), Image.LANCZOS)
atlas = Image.new('RGBA', (1024, 512))
atlas.paste(ivy, (0, 0))
atlas.paste(flow, (512, 0))
# bleed colour into the transparent area so mipmaps do not get dark fringes
a = np.asarray(atlas).copy()
bleed = np.asarray(atlas.convert('RGBa').filter(ImageFilter.GaussianBlur(9)).convert('RGBA'))
empty = a[:, :, 3] < 8
a[empty, :3] = np.where(bleed[empty, 3:] > 0, bleed[empty, :3], (50, 70, 30))
Image.fromarray(a, 'RGBA').save(os.path.join(out, 'foliage.webp'), 'WEBP', quality=88, method=6, exact=True)


# ---- leaded glass (tiles 0.8 m) ----
def fnoise(n, cells):
    g = Image.fromarray((rng.uniform(0, 255, (cells, cells))).astype(np.uint8))
    g = Image.fromarray(np.tile(np.asarray(g), (3, 3))).resize((n * 3, n * 3), Image.BICUBIC)
    return np.asarray(g.crop((n, n, 2 * n, 2 * n)), np.float32) / 255


N = 512
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
P = 6  # diamonds across the tile
u, v = (xx + yy * 0.6666) * P, (xx - yy * 0.6666) * P
u, v = (xx * P + yy * P), (xx * P - yy * P)
lead = np.minimum(np.abs(u - np.round(u)), np.abs(v - np.round(v))) < 0.06
pane = (np.floor(u) * 37 + np.floor(v) * 91) % 17 / 16.0  # each quarrel a slightly different shade
n1, n2 = fnoise(N, 6), fnoise(N, 24)
glass = np.stack([22 + 16 * pane + 14 * n1, 32 + 20 * pane + 18 * n1, 40 + 24 * pane + 22 * n1], -1)
glass[lead] = (52, 50, 48)
save(Image.fromarray(glass.astype(np.uint8)), 'glass_diff', 85)
warm = np.clip(0.12 + 0.95 * fnoise(N, 3) + 0.08 * pane + 0.14 * n2, 0, 1)
emit = np.stack([255 * warm, 165 * warm ** 1.5, 62 * warm ** 2.2], -1)
emit[lead] = 0
save(Image.fromarray(emit.astype(np.uint8)).resize((256, 256), Image.LANCZOS), 'glass_emit', 85)

# forge interior seen through the barred opening: brick hearth, coals, flames, tools against the glow
M, H = 512, 320
yy, xx = np.mgrid[0:H, 0:M].astype(np.float32)
xx, yy = xx / M, yy / H
glow = np.clip(1.15 - np.hypot((xx - 0.42) * 1.9, (yy - 0.78) * 1.1) * 1.35, 0, 1)
brick = Image.open(f'{src}/ph/medieval_blocks_05_diff.jpg').convert('L').resize((M, M)).crop((0, 0, M, H))
brick = np.asarray(brick, np.float32) / 255
wall = glow ** 1.4 * brick
rgb = np.stack([12 + 235 * wall, 5 + 96 * wall ** 1.5, 2 + 22 * wall ** 2], -1)
# coal bed and flame tongues
flame = np.zeros_like(xx)
for cx, wdt, tall in ((0.34, 0.05, 0.30), (0.40, 0.07, 0.46), (0.47, 0.05, 0.36), (0.52, 0.035, 0.22)):
    up = (0.76 - yy) / tall
    bend = cx + 0.02 * np.sin(yy * 30 + cx * 40)
    flame = np.maximum(flame, np.clip(1 - np.abs(xx - bend) / (wdt * np.clip(1 - up, 0, 1) + 1e-4), 0, 1)
                       * ((up > 0) & (up < 1)))
rgb += flame[..., None] * np.array([230, 190, 70]) * (0.6 + 0.5 * fnoise(M, 28)[:H])[..., None]
coal = np.hypot((xx - 0.43) / 0.17, (yy - 0.78) / 0.05) < 1
hot = fnoise(M, 56)[:H]
rgb[coal] = np.stack([255 * hot ** 0.7, 120 * hot ** 2.2, 20 * hot ** 4], -1)[coal]
im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
ink = (10, 5, 3)
d.polygon([(120, 252), (320, 252), (345, 320), (95, 320)], fill=(34, 16, 9))              # hearth block
d.polygon([(140, 0), (300, 0), (270, 90), (170, 90)], fill=(16, 8, 5))                    # smoke hood
d.polygon([(350, 228), (480, 228), (480, 246), (440, 252), (432, 280), (456, 300), (372, 300), (396, 280),
           (388, 252), (325, 236)], fill=ink)                                             # anvil
for x, ln in ((36, 150), (62, 118), (88, 138), (452, 120), (482, 96)):                    # hanging tools
    d.line([x, 30, x + 2, ln], fill=ink, width=5)
    d.line([x - 9, ln, x + 11, ln + 26], fill=ink, width=5)
    d.line([x + 11, ln, x - 9, ln + 26], fill=ink, width=5)
d.line([20, 34, 110, 34], fill=ink, width=8)
d.line([430, 34, 500, 34], fill=ink, width=8)
for _ in range(70):
    x, y = rng.normal(215, 34), rng.uniform(80, 220)
    d.line([x, y, x + rng.uniform(-3, 3), y - rng.uniform(2, 7)], fill=(255, 190, 80), width=2)
save(im.filter(ImageFilter.GaussianBlur(0.6)), 'forge', 85)

# ---- painted signs: tankard (left), anvil (right) ----
wood = Image.open(f'{src}/ph/weathered_planks_diff.jpg').convert('RGB').resize((1024, 1024)).rotate(90)
sign = Image.new('RGB', (1024, 512))
for i, ground in enumerate([(92, 30, 22), (26, 44, 52)]):
    base = Image.blend(wood.crop((0, i * 512, 512, i * 512 + 512)), Image.new('RGB', (512, 512), ground), 0.62)
    d = ImageDraw.Draw(base)
    gold, dark = (206, 164, 74), (60, 40, 18)
    d.rounded_rectangle([18, 18, 493, 493], 36, outline=gold, width=14)
    if i == 0:  # tankard with foam
        d.arc([300, 210, 420, 370], -90, 90, fill=gold, width=30)
        d.rounded_rectangle([150, 180, 325, 420], 18, fill=gold, outline=dark, width=6)
        for y in (215, 385):
            d.rectangle([150, y, 325, y + 16], fill=dark)
        for x, y, r in [(170, 165, 38), (215, 140, 48), (272, 150, 44), (315, 172, 32), (245, 175, 40)]:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 230, 212))
    else:       # anvil and hammer
        d.polygon([(70, 250), (170, 222), (420, 222), (420, 272), (345, 285), (312, 330), (322, 372),
                   (392, 392), (392, 425), (140, 425), (140, 392), (210, 372), (218, 325), (185, 290), (110, 278)],
                  fill=(176, 178, 180), outline=(20, 20, 22))
        d.line([(180, 190), (330, 90)], fill=gold, width=22)
        d.polygon([(292, 62), (352, 40), (398, 108), (338, 132)], fill=(176, 178, 180), outline=(20, 20, 22))
    n = fnoise(512, 40)[..., None]
    base = Image.fromarray(np.clip(np.asarray(base, np.float32) * (0.78 + 0.4 * n), 0, 255).astype(np.uint8))
    sign.paste(base, (i * 512, 0))
save(sign.resize((512, 256), Image.LANCZOS), 'sign', 85)

total = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out))
print('textures', len(os.listdir(out)), 'files', round(total / 1e6, 2), 'MB')
