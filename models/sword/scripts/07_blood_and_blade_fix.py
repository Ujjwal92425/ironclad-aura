"""sword_v06 -> v07: splattered dried blood instead of flat paint, blade wear, baked export material.
Run: blender -b ../blend/sword_v06.blend --python 07_blood_and_blade_fix.py
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ASSET), "common"))
import assetfix as fx  # noqa: E402

hero = [o for o in bpy.data.objects if o.type == "MESH" and o.get("hero")]
for m in bpy.data.materials:
    if m.use_nodes and "Blood_Intensity" in m.node_tree.nodes:
        m.node_tree.nodes["Blood_Intensity"].outputs[0].default_value = 0.0

maps = fx.bake_pbr(hero)
pos, nrm, mask, owner = fx.raster(hero)
base, rough, metal = maps["base"], maps["rough"], maps["metal"]

# blade wear: dirt held in the fuller, bright nicks on the cutting edges, grind streaks
blade = owner == [o.name for o in hero].index("SM_KnightLongsword_Blade")
x, z = pos[..., 0], pos[..., 2]
grime = fx.noise3(pos * np.array([3.0, 3.0, 0.7], np.float32), 90, 3) * blade  # streaked along the blade
fuller = (1 - fx.smooth(0.002, 0.006, np.abs(x))) * blade
dirt = fx.smooth(0.50, 0.72, grime) * (0.10 + 0.90 * fuller)
base = base * (1 - 0.45 * dirt[..., None])
rough = np.clip(rough + 0.22 * dirt, 0, 1)
streak = fx.noise3(pos * np.array([9.0, 9.0, 0.35], np.float32), 60, 5, 3)
rough = np.where(blade, np.clip(rough + (streak - 0.5) * 0.28, 0.08, 1), rough)
nick = fx.smooth(0.70, 0.80, fx.noise3(pos, 260, 11, 2)) * fx.smooth(0.019, 0.025, np.abs(x)) * blade
base = base * (1 - nick[..., None]) + 0.78 * nick[..., None]
rough = rough * (1 - nick) + 0.18 * nick

# forged steel, not chrome
base = np.where(blade[..., None], base * np.array([0.74, 0.76, 0.79], np.float32), base)
rough = np.where(blade, np.clip(rough + 0.07, 0, 1), rough)

front, back = (0, -1, 0), (0, 1, 0)
splashes = []
for face, sx in ((front, 1.0), (back, -1.0)):
    splashes += [((0.004 * sx, 0, 0.83), face, (0.25 * sx, 0, -1), 0.075, 80),
                 ((-0.008 * sx, 0, 0.60), face, (0.5 * sx, 0, -1), 0.050, 40),
                 ((0.006 * sx, 0, 0.22), face, (0.3 * sx, 0, 1), 0.028, 16)]
cover = fx.blood(pos, nrm, blade, splashes, seed=21, drop=0.0012, smear_amount=0.15)
base, rough, metal = fx.paint_blood(base, rough, metal, cover)

tex = os.path.join(ASSET, "textures")
imgs = fx.save_set(tex, "sword", base, rough, metal, maps["normal"], maps["ao"])
mat = fx.pbr_material("Mat_Sword_Export", *imgs)
ruby = bpy.data.materials.get("Mat_Sword_Ruby")
if ruby:  # restrained emissive core so bloom can pick it up
    b = next(n for n in ruby.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (0.6, 0.0, 0.02, 1)
    b.inputs["Emission Strength"].default_value = 0.35
for o in hero:
    for s in o.material_slots:
        if s.material != ruby:
            s.material = mat

out = os.path.join(ASSET, "blend", "sword_v07.blend")
fx.save_blend(out)
fx.export_glb(os.path.join(ASSET, "final", "knight_longsword.glb"), hero)
wip = os.path.join(ASSET, "previews", "wip", "v07")
os.makedirs(wip, exist_ok=True)
fx.render(os.path.join(wip, "hero.png"), fx.camera("c1", (-0.75, -1.55, 0.6), (0, 0, 0.4), 62))
fx.render(os.path.join(wip, "blade.png"), fx.camera("c2", (-0.12, -0.62, 0.74), (0, 0, 0.72), 80))
print("TRIS", fx.tri_count(hero), "BLOOD_TEXELS", int((cover > 0.3).sum()))
