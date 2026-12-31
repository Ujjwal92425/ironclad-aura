"""Shrink the CC0 source maps used by build_people.py.
usage: python textures.py <makehuman_system_assets dir> <polyhaven jpg dir> <out dir>"""
import glob
import os
import sys

from PIL import Image, ImageEnhance, ImageOps

X, PH, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)


def save(img, name, size):
    img.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name + '.png'))


def one(pattern):
    return Image.open(sorted(glob.glob(os.path.join(X, pattern)))[0])


for skin in ('middleage_caucasian_male', 'old_caucasian_male', 'young_caucasian_male', 'young_african_male',
             'young_caucasian_female', 'middleage_caucasian_female', 'old_caucasian_female', 'young_asian_female'):
    save(one(f'skins/{skin}/*diffuse*.png').convert('RGB'), 'skin_' + skin, 1024)

for eye in ('brown', 'blue', 'green'):
    save(one(f'eyes/materials/{eye}_eye.png').convert('RGBA'), 'eye_' + eye, 256)
for brow in ('eyebrow001', 'eyebrow006'):
    save(one(f'eyebrows/{brow}/*.png').convert('RGBA'), brow, 256)
save(one('eyelashes/eyelashes01/*.png').convert('RGBA'), 'lash', 256)

# hair: grey-scale the source once, then tint it (covers grey-haired elders too)
TINTS = {'brown': (112, 82, 55), 'dark': (58, 45, 36), 'grey': (175, 170, 162)}
HAIR = {'short01': ['brown'], 'short02': ['grey'], 'short03': ['dark'], 'short04': ['dark', 'brown'],
        'long01': ['brown']}
for style, colours in HAIR.items():
    src = one(f'hair/{style}/*diffuse*.png').convert('RGBA')
    grey = ImageOps.grayscale(src)
    opaque = [p for p, a in zip(grey.getdata(), src.getchannel('A').getdata()) if a > 128]
    gain = 0.5 / max(sum(opaque) / len(opaque) / 255, 0.02)
    grey = grey.point(lambda v, g=gain: min(255, int(v * g)))
    for c in colours:
        rgb = [grey.point(lambda v, k=k: min(255, int(v * k / 128))) for k in TINTS[c]]
        save(Image.merge('RGBA', (*rgb, src.getchannel('A'))), f'hair_{style}_{c}', 512)

# linen: near-white weave, so vertex colour alone decides the dye
linen = ImageOps.grayscale(Image.open(os.path.join(PH, 'rough_linen_Diffuse.jpg')))
mean = sum(linen.getdata()) / (linen.width * linen.height)
linen = linen.point(lambda v: max(0, min(255, int(225 + (v - mean) * 1.3))))
save(linen.convert('RGB'), 'cloth', 1024)
save(Image.open(os.path.join(PH, 'rough_linen_nor_gl.jpg')), 'cloth_n', 512)
leather = ImageOps.grayscale(Image.open(os.path.join(PH, 'brown_leather_Diffuse.jpg')))
mean = sum(leather.getdata()) / (leather.width * leather.height)
leather = leather.point(lambda v: max(0, min(255, int(215 + (v - mean) * 1.4))))
save(leather.convert('RGB'), 'leather', 512)
save(Image.open(os.path.join(PH, 'brown_leather_nor_gl.jpg')), 'leather_n', 512)
print('textures done')
