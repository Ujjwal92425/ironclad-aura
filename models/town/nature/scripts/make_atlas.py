"""Leaf-cluster atlas (1024x1024 RGBA) from Poly Haven island_tree_02 leaves (CC0).
usage: python make_atlas.py <dir holding island_tree_02/leaves_{diff.jpg,alpha.png}> <out.png>
cells (pixels): oak 0,0,512 | bush 512,0,512 | willow 0,512,256x512 and 256,512,256x512 | pine 512,512,512"""
import math, random, sys
from PIL import Image, ImageDraw, ImageEnhance

src, out = sys.argv[1], sys.argv[2]
rgb = Image.open(f'{src}/island_tree_02/leaves_diff.jpg').convert('RGB')
alpha = Image.open(f'{src}/island_tree_02/leaves_alpha.png').convert('L').resize(rgb.size)
W, H = rgb.size
# boxes of single leaves in the 1k sheet (fractions of the sheet)
BOXES = [(.00, .02, .15, .42), (.15, .02, .32, .39), (.34, .02, .47, .36), (.50, .02, .65, .38), (.67, .02, .81, .41),
         (.00, .56, .17, .99), (.20, .57, .36, .99), (.39, .58, .54, .99)]
LEAVES = []
for b in BOXES:
    box = (int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H))
    im = rgb.crop(box).convert('RGBA'); im.putalpha(alpha.crop(box))
    LEAVES.append(im.crop(im.getchannel('A').getbbox()))
random.seed(7)

def leaf(canvas, x, y, ang, length, width=1.0, bright=1.0, sat=1.0, hue=(1, 1, 1)):
    l = random.choice(LEAVES)
    h = max(int(length), 4); w = max(int(h * l.width / l.height * width), 3)
    l = l.resize((w, h), Image.LANCZOS)
    r, g, b, a = l.split()
    c = Image.merge('RGB', (r.point(lambda v: min(255, int(v * hue[0]))), g.point(lambda v: min(255, int(v * hue[1]))),
                            b.point(lambda v: min(255, int(v * hue[2])))))
    c = ImageEnhance.Color(ImageEnhance.Brightness(c).enhance(bright)).enhance(sat).convert('RGBA'); c.putalpha(a)
    # leaf tip points down in the sheet; stem end is at the bottom -> place stem at (x, y), tip toward `ang`
    pad = Image.new('RGBA', (w, h * 2)); pad.paste(c, (0, 0))       # stem (bottom of c) sits at the centre
    pad = pad.rotate(-math.degrees(ang), Image.BICUBIC, expand=True)
    canvas.alpha_composite(pad, (int(x - pad.width / 2), int(y - pad.height / 2)))

def twig(d, pts, w, col=(74, 58, 36, 255)):
    d.line(pts, fill=col, width=w, joint='curve')

def cluster(size, n_twigs, leaves_per, leaf_len, hue, flowers=0):
    c = Image.new('RGBA', (size, size)); d = ImageDraw.Draw(c)
    cx, cy = size / 2, size / 2
    tips = []
    for i in range(n_twigs):
        a = i / n_twigs * math.tau + random.uniform(-.3, .3)
        r = size * random.uniform(.24, .37)
        mid = (cx + math.sin(a + .25) * r * .5, cy - math.cos(a + .25) * r * .5)
        end = (cx + math.sin(a) * r, cy - math.cos(a) * r)
        twig(d, [(cx, cy), mid, end], 5)
        tips.append((a, mid, end))
    order = [(t, k) for t in tips for k in range(leaves_per)]
    random.shuffle(order)
    for j, ((a, mid, end), k) in enumerate(order):
        t = random.uniform(.0, 1.0)
        x, y = mid[0] + (end[0] - mid[0]) * t, mid[1] + (end[1] - mid[1]) * t
        if k % 4 == 0: x, y = cx + (mid[0] - cx) * t, cy + (mid[1] - cy) * t
        leaf(c, x, y, a + random.uniform(-1.4, 1.4), leaf_len * random.uniform(.75, 1.2), 1.15,
             bright=.6 + .7 * j / len(order) + random.uniform(-.08, .08), hue=hue)
    d = ImageDraw.Draw(c)
    for _ in range(flowers):
        a, r = random.uniform(0, math.tau), size * .36 * math.sqrt(random.random())
        x, y = cx + math.sin(a) * r, cy - math.cos(a) * r
        col = random.choice([(232, 226, 210), (226, 190, 70), (232, 226, 210)])
        for p in range(5):
            px, py = x + math.cos(p * 1.256) * 4, y + math.sin(p * 1.256) * 4
            d.ellipse([px - 3.5, py - 3.5, px + 3.5, py + 3.5], fill=col + (255,))
        d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=(150, 110, 30, 255))
    return c

def willow():
    c = Image.new('RGBA', (256, 512)); d = ImageDraw.Draw(c)
    for s in range(5):
        x = 40 + s * 44 + random.uniform(-10, 10)
        end = random.uniform(390, 490)
        pts = [(128 + (x - 128) * min(1, k / 4), 4 + (end - 4) * k / 14 + 0) for k in range(15)]
        pts = [(px + math.sin(k * .7 + s) * 6, py) for k, (px, py) in enumerate(pts)]
        twig(d, pts, 3, (112, 106, 48, 255))
        for (px, py) in pts[1:]:
            for side in (-1, 1):
                leaf(c, px, py + random.uniform(-12, 12), math.pi - side * random.uniform(.25, .75),
                     random.uniform(46, 70), .55, bright=random.uniform(1.0, 1.45), sat=1.05, hue=(1.08, 1.12, .8))
        d = ImageDraw.Draw(c)
    return c

def pine():
    c = Image.new('RGBA', (512, 512)); d = ImageDraw.Draw(c)
    def needles(x0, y0, x1, y1, ln):
        steps = int(math.hypot(x1 - x0, y1 - y0) / 2.4) + 1
        base = math.atan2(y1 - y0, x1 - x0)
        for i in range(steps):
            t = i / steps
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for side in (-1, 1):
                a = base + side * random.uniform(.5, 1.1)
                L = ln * random.uniform(.7, 1.15) * (1 - .35 * t)
                k = random.uniform(.55, 1.15)
                d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)],
                       fill=(int(52 * k), int(84 * k), int(50 * k), 255), width=3)
        d.line([(x0, y0), (x1, y1)], fill=(66, 48, 34, 255), width=4)
    # spine runs left (trunk) to right (tip)
    for i in range(9):
        x = 30 + i * 48
        reach = 190 * (1 - i / 11)
        for side in (-1, 1):
            needles(x, 256, x + 60 + random.uniform(-10, 20), 256 + side * reach * random.uniform(.75, 1.05), 26)
    needles(10, 256, 500, 256, 30)
    return c

parts = [(cluster(512, 9, 17, 92, (.95, 1.02, .9)), (0, 0)), (cluster(512, 11, 18, 70, (.82, .95, .85), 46), (512, 0)),
         (willow(), (0, 512)), (willow(), (256, 512)), (pine(), (512, 512))]
atlas = Image.new('RGBA', (1024, 1024))
for im, at in parts: atlas.alpha_composite(im, at)
# colour under the transparent pixels stays leaf-green so mipmaps get no dark halo
solid = Image.new('RGBA', atlas.size, (70, 86, 38, 255)); solid.alpha_composite(atlas)
solid.putalpha(atlas.getchannel('A'))
solid.save(out)
