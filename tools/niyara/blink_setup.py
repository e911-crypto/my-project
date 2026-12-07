"""Подготовка к морганию: голова как плотная сетка (сглаживание и точная развёртка фото применены — при движении век фото не сползает),
только голова и шея (z > ZMIN); исходное тело скрыто в рендере. Пишет out.blend. python blink_setup.py -- in.blend out.blend"""
import bpy, bmesh, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene
bo = bpy.data.objects["body_hunter"]; sub = bo.modifiers["sub"]; sub.levels = sub.render_levels
dg = bpy.context.evaluated_depsgraph_get(); ev = bo.evaluated_get(dg)
me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); me.name = "head_dense"
bm = bmesh.new(); bm.from_mesh(me); kill = [v for v in bm.verts if v.co.z < E("ZMIN", 1.45)]; bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
hd = bpy.data.objects.new("head_dense", me); sc.collection.objects.link(hd); hd.matrix_world = bo.matrix_world.copy()
bo.hide_render = True; bo.hide_viewport = True
print("плотная голова: вершин %d, граней %d; UV: %s; атрибуты: %s" % (len(me.vertices), len(me.polygons), [u.name for u in me.uv_layers], sorted(at.name for at in me.attributes if not at.name.startswith("."))[:14]))
bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
