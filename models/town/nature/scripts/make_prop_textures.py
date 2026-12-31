"""Small procedural textures for the props: striped awning, laundry linen, log end grain, bread crust, coals.
usage: python make_prop_textures.py <download dir> <out dir>"""
import math, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

src, out = sys.argv[1], sys.argv[2]
random.seed(3)
linen = ImageOps.grayscale(Image.open(f'{src}/rough_linen/Diffuse.jpg')).resize((512, 512))
linen = ImageOps.autocontrast(linen, 1).point(lambda v: 150 + v * 105 // 255)


def noise(size, cells):
    n = Image.new('L', (cells, cells))
    n.putdata([random.randrange(256) for _ in range(cells * cells)])
    return n.resize((size, size), Image.BICUBIC)


stripes = Image.new('RGB', (512, 512))
d = ImageDraw.Draw(stripes)
for i in range(8):
    d.rectangle([i * 64, 0, i * 64 + 63, 511], fill=(146, 44, 34) if i % 2 == 0 else (214, 196, 160))
dirt = noise(512, 9).point(lambda v: 190 + v * 65 // 255)
ImageChops.multiply(ImageChops.multiply(stripes, linen.convert('RGB')), dirt.convert('RGB')).save(f'{out}/awning.jpg')
ImageChops.multiply(linen.convert('RGB'), dirt.point(lambda v: min(255, v + 25)).convert('RGB')).save(f'{out}/linen.jpg')

end = Image.new('RGB', (256, 256), (150, 112, 70))
d = ImageDraw.Draw(end)
r = 140.0
k = 0
while r > 3:
    c = (158, 118, 74) if k % 2 else (112, 80, 48)
    d.ellipse([128 - r, 128 - r * .96, 128 + r, 128 + r * .96], fill=c)
    r -= random.uniform(3, 8) if k % 2 else random.uniform(1.5, 3)
    k += 1
for _ in range(7):
    a = random.uniform(0, math.tau)
    d.line([(128, 128), (128 + math.cos(a) * random.uniform(40, 110), 128 + math.sin(a) * 90)], fill=(70, 48, 28), width=2)
d.ellipse([4, 4, 251, 251], outline=(62, 44, 30), width=14)
ImageChops.multiply(end, noise(256, 64).point(lambda v: 190 + v * 65 // 255).convert('RGB')).save(f'{out}/endgrain.jpg')

crust = Image.merge('RGB', [noise(256, 24).point(lambda v, lo=lo, hi=hi: lo + v * (hi - lo) // 255)
                            for lo, hi in ((128, 205), (72, 140), (28, 74))])
flour = noise(256, 40).point(lambda v: max(0, v - 185) * 2)
Image.composite(Image.new('RGB', (256, 256), (226, 204, 160)), crust, flour).save(f'{out}/bread.jpg')

coal = noise(256, 30).point(lambda v: max(0, v - 118) * 3)
Image.merge('RGB', (coal, coal.point(lambda v: int(v * .38)), coal.point(lambda v: int(v * .05)))).save(f'{out}/coals.jpg')
