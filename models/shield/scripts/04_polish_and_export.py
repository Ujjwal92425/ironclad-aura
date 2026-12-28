"""Gate 4: Director-Critique Polish, 2K PBR Re-Bake, Audit & Triangulated Lightweight .glb Export.

Applies all 3 visual critique refinements on `shield_v03.blend` -> `models/shield/blend/shield_v04.blend`:
  1. Deepens inner escutcheon to rich weathered dark oxblood-crimson matching reference
  2. Deepens weathered blue-grey steel contrast & battle grit, making Rajput Koftgari gold inlay pop,
     and tunes restrained lower-flank battle blood flecks (toggleable Blood_Intensity = 0.38)
  3. Deepens tarnished antique gold & balances Key_GoldenHour (58 W) to eliminate hot left-rim clipping
Re-bakes all 6 2K PBR maps + packed ORM, exports triangulated MikkTSpace-tangent
`models/shield/final/knight_kite_shield.glb` and `knight_kite_shield_draco.glb`, saves portable
`models/shield/blend/shield_v04.blend`, and runs `audit_scene.py`.
"""
import os
import bpy
import bmesh

ASSET_DIR = (
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "__file__" in globals()
    else r"C:\Users\Ujjwal\Desktop\Test\The Knight\models\shield"
)
TEX_DIR = os.path.join(ASSET_DIR, "textures")
BLEND_DIR = os.path.join(ASSET_DIR, "blend")
FINAL_DIR = os.path.join(ASSET_DIR, "final")
os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(FINAL_DIR, exist_ok=True)


def polish_materials_and_lighting():
    """Apply director-review color, tarnish, steel grit, blood balance, and key-light refinements."""
    # 1. Deepen crimson inner escutcheon to dark regal oxblood-maroon (no bright coral pink!)
    cmat = bpy.data.materials.get("Mat_Shield_CrimsonEnamel")
    if cmat and cmat.use_nodes:
        for n in cmat.node_tree.nodes:
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                if n.color_ramp.elements[1].color[0] > 0.15 and n.color_ramp.elements[1].color[2] < 0.05:
                    n.color_ramp.elements[0].color = (0.028, 0.003, 0.003, 1.0)
                    n.color_ramp.elements[1].color = (0.105, 0.011, 0.009, 1.0)

    # 2. Deepen blue-grey weathered steel + boost hammered grit + subtle lower-edge battle blood
    smat = bpy.data.materials.get("Mat_Shield_SteelField")
    if smat and smat.use_nodes:
        for n in smat.node_tree.nodes:
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 3:
                n.color_ramp.elements[0].color = (0.022, 0.032, 0.044, 1.0)
                n.color_ramp.elements[1].color = (0.092, 0.128, 0.165, 1.0)
                n.color_ramp.elements[2].color = (0.205, 0.250, 0.295, 1.0)
            elif n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                # Subtle blood spatter ramp (positioned at 0.56..0.585 -> tune to 0.48..0.505 for tasteful flecks)
                if abs(n.color_ramp.elements[0].position - 0.56) < 0.02:
                    n.color_ramp.elements[0].position = 0.48
                    n.color_ramp.elements[1].position = 0.505
            elif n.name == "Blood_Intensity":
                n.outputs[0].default_value = 0.38
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.34

    # 3. Deepen tarnished antique gold & eliminate hot rim highlight clipping
    gmat = bpy.data.materials.get("Mat_Shield_AntiqueGold")
    if gmat and gmat.use_nodes:
        for n in gmat.node_tree.nodes:
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 2:
                c1 = n.color_ramp.elements[1].color
                if c1[0] > 0.45 and c1[1] > 0.30 and c1[2] < 0.20:
                    n.color_ramp.elements[0].color = (0.085, 0.052, 0.015, 1.0)
                    n.color_ramp.elements[1].color = (0.420, 0.285, 0.088, 1.0)
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.40

    key = bpy.data.objects.get("Key_GoldenHour")
    if key and key.type == "LIGHT":
        key.data.energy = 58.0


def export_lightweight_shield_glb(scene, hero_objs, base_fp, norm_fp, orm_fp):
    """Join a temporary triangulated export mesh with baked 2K WebP PBR+ORM and export .glb files."""
    dups = []
    for o in hero_objs:
        d = o.copy()
        d.data = o.data.copy()
        scene.collection.objects.link(d)
        dups.append(d)

    bpy.ops.object.select_all(action="DESELECT")
    for d in dups:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()

    exp_obj = bpy.context.view_layer.objects.active
    exp_obj.name = "SM_KnightKiteShield"
    exp_obj.data.name = "SM_KnightKiteShield"
    exp_obj.location = (0.0, 0.0, 0.0)
    exp_obj.rotation_euler = (0.0, 0.0, 0.0)
    exp_obj.scale = (1.0, 1.0, 1.0)

    # Triangulate for clean MikkTSpace tangents with zero glTF warnings
    bm_t = bmesh.new()
    bm_t.from_mesh(exp_obj.data)
    bmesh.ops.triangulate(bm_t, faces=bm_t.faces[:])
    bm_t.to_mesh(exp_obj.data)
    bm_t.free()
    exp_obj.data.update()

    emat = bpy.data.materials.new("Mat_KnightKiteShield_BakedPBR")
    emat.use_nodes = True
    nt = emat.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")

    t_base = nodes.new("ShaderNodeTexImage")
    t_base.image = bpy.data.images.load(base_fp, check_existing=True)
    t_base.image.colorspace_settings.name = "sRGB"

    t_orm = nodes.new("ShaderNodeTexImage")
    t_orm.image = bpy.data.images.load(orm_fp, check_existing=True)
    t_orm.image.colorspace_settings.name = "Non-Color"
    sep_orm = nodes.new("ShaderNodeSeparateColor")

    t_norm = nodes.new("ShaderNodeTexImage")
    t_norm.image = bpy.data.images.load(norm_fp, check_existing=True)
    t_norm.image.colorspace_settings.name = "Non-Color"
    nmap = nodes.new("ShaderNodeNormalMap")

    gltf_grp = bpy.data.node_groups.get("glTF Material Output")
    if gltf_grp is None:
        gltf_grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        gltf_grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_node = nodes.new("ShaderNodeGroup")
    gltf_node.node_tree = gltf_grp

    links.new(t_base.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(t_orm.outputs["Color"], sep_orm.inputs["Color"])
    links.new(sep_orm.outputs["Red"], gltf_node.inputs["Occlusion"])
    links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])
    links.new(t_norm.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    exp_obj.data.materials.clear()
    exp_obj.data.materials.append(emat)

    bpy.ops.object.select_all(action="DESELECT")
    exp_obj.select_set(True)
    bpy.context.view_layer.objects.active = exp_obj

    glb_std = os.path.join(FINAL_DIR, "knight_kite_shield.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_std,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=90,
        export_draco_mesh_compression_enable=False,
    )

    glb_draco = os.path.join(FINAL_DIR, "knight_kite_shield_draco.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_draco,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=88,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )

    # Clean up temporary export datablocks
    em = exp_obj.data
    bpy.data.objects.remove(exp_obj, do_unlink=True)
    if em and em.users == 0:
        bpy.data.meshes.remove(em)
    if emat and emat.users == 0:
        bpy.data.materials.remove(emat)

    return {
        "glb_standard": glb_std,
        "glb_standard_kb": round(os.path.getsize(glb_std) / 1024.0, 1),
        "glb_draco": glb_draco,
        "glb_draco_kb": round(os.path.getsize(glb_draco) / 1024.0, 1),
    }


def main():
    scene = bpy.context.scene
    hero_col = bpy.data.collections.get("Hero_Shield")
    if hero_col is None:
        raise RuntimeError("Hero_Shield collection missing.")

    polish_materials_and_lighting()

    # Re-bake 2K PBR + ORM using 03's bake routine
    bake_ns = {}
    with open(os.path.join(ASSET_DIR, "scripts", "03_pbr_rajput_materials_and_bake.py"), encoding="utf-8") as f:
        exec(f.read().replace("\nresult = main()", "\n"), bake_ns)

    hero_objs = [o for o in hero_col.objects if o.type == "MESH"]
    baked = bake_ns["bake_shield_pbr_maps"](scene, hero_objs)
    exports = export_lightweight_shield_glb(scene, hero_objs, baked["basecolor"], baked["normal"], baked["orm"])

    # Ensure external Rajput engraving links are portable relative paths from models/shield/blend/shield_v04.blend
    for img in bpy.data.images:
        if img.source == "FILE":
            base = os.path.basename(bpy.path.abspath(img.filepath)) if img.filepath else ""
            if base and os.path.exists(os.path.join(TEX_DIR, base)):
                img.filepath = "//../textures/" + base
                img.reload()

    out_blend = os.path.join(BLEND_DIR, "shield_v04.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    b1 = out_blend + "1"
    if os.path.exists(b1):
        os.remove(b1)

    # Run audit_scene.py (must be PASS with 0 FAIL / 0 WARN!)
    audit_ns = {}
    exec(open(r"C:\Users\Ujjwal\.agents\skills\blender-cinematic\scripts\audit_scene.py", encoding="utf-8").read(), audit_ns)

    return {"saved": out_blend, "exports": exports}


result = main()
