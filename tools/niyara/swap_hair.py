"""Причёска и брови из сборки головы в фигуру: объекты переносятся и сдвигаются вместе с головой фигуры (сдвиг — по вершинам головы,
шаги сборки фигуры опускают всё тело, чтобы стопы стояли на полу). python swap_hair.py -- fig.blend head.blend out.blend"""
import bpy, sys, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; names = ("hair", "hair_t", "brows", "lashes")
bpy.ops.wm.open_mainfile(filepath=a[1]); H = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices])
bpy.ops.wm.open_mainfile(filepath=a[0]); F = np.array([v.co[:] for v in bpy.data.objects["cm_reom"].data.vertices])
m = H[:, 2] > H[:, 2].max() - 0.13; d = (F - H)[m]; off = d.mean(0); print("сдвиг головы фигуры относительно сборки головы: %s мм, разброс %.3f мм" % ((off * 1e3).round(2), float(d.std(0).max() * 1e3)))
for nm in names:
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
with bpy.data.libraries.load(a[1], link=False) as (src, dst): dst.objects = [n for n in src.objects if n in names]
for ob in dst.objects:
    if ob is not None: bpy.context.scene.collection.objects.link(ob); ob.location = ob.location + Vector(off); print("перенесено:", ob.name)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a[2])
