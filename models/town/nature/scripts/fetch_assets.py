"""Downloads the CC0 Poly Haven sources the build scripts read.  usage: python fetch_assets.py <empty download dir>"""
import json
import os
import sys
import urllib.request

MODELS = ('rock_moss_set_01 boulder_01 wine_barrel_01 wooden_crate_01 wooden_crate_02 wooden_bucket_01 '
          'wicker_basket_01 wooden_stool_01 food_apple_01 yellow_onion food_pears_asian_01 jug_01 CheeseBox_01 '
          'sledgehammer_01 wooden_axe wooden_broom tree_stump_01').split()
MAPS = {'island_tree_02': 'leaves_diff leaves_alpha', 'bark_brown_02': 'Diffuse nor_gl', 'bark_willow_02': 'Diffuse nor_gl',
        'pine_bark': 'Diffuse nor_gl', 'medieval_wood': 'Diffuse nor_gl', 'stacked_stone_wall': 'Diffuse nor_gl',
        'rough_linen': 'Diffuse', 'rusty_metal_02': 'Diffuse', 'hessian_230': 'Diffuse nor_gl'}
root = os.path.abspath(sys.argv[1])


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=300).read()


def save(rel, url):
    path = os.path.abspath(os.path.join(root, rel))
    assert path.startswith(root + os.sep), path
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = get(url)
        open(path, 'wb').write(data)


for asset in MODELS + list(MAPS):
    files = json.loads(get('https://api.polyhaven.com/files/' + asset))
    if asset in MAPS:
        for name in MAPS[asset].split():
            ext = 'png' if 'alpha' in name else 'jpg'
            save(f'{asset}/{name}.{ext}', files[name]['1k'][ext]['url'])
    else:
        gltf = files['gltf']['1k']['gltf']
        save(f'{asset}/{asset}.gltf', gltf['url'])
        for rel, f in gltf['include'].items():
            save(f'{asset}/{rel}', f['url'])
    print(asset, flush=True)
