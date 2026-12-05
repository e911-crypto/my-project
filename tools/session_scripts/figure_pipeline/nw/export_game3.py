"""Повторная выгрузка сидящей фигуры из заготовки figure_sit_game.blend с поправкой цвета под игру (game_look.py)."""
import bpy, os, sys
S = "/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/"; sys.path.insert(0, S + "nw")
import game_look
bpy.ops.wm.open_mainfile(filepath=S + "nw/figure_sit_game.blend")
OUT = "/home/user/my-project/game/assets/heads/figure_sit.glb"
game_look.apply(bpy, S + "nw/game_tex/")
import game_hair; game_hair.add_uv(bpy.data.objects["hair_mesh"])
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = False; o.hide_set(False)
kw = dict(export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_normals=True, export_tangents=True, export_materials='EXPORT',
          export_image_format='AUTO', export_skins=False, export_animations=False, export_morph=False, export_cameras=False, export_lights=False)
bpy.ops.object.select_all(action='DESELECT'); objs = [o for o in bpy.data.objects if o.name != "chair" and (o.type == 'MESH' or o.name == "Figure")]
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(filepath=OUT, export_vertex_color='MATERIAL', **kw); print("EXPORT_OK", OUT, os.path.getsize(OUT) // 1024, "KB")
