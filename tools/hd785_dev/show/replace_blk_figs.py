"""Заменить в сцене показа детали двигателя заданных рисунков деталями из eng.blend (без замены всего двигателя), 22.12.2026.

  [SKIP=префикс] python3 replace_blk_figs.py <show.blend> <eng.blend> <рисунок,рисунок…>

Удаляются объекты коллекции blk, у которых третье поле имени — один из рисунков (кроме имён на префикс-исключение); из eng.blend
берутся объекты тех же рисунков и ставятся матрицей T (как в replace_engine.py) через matrix_basis. Печать: удалено / добавлено.
"""
import bpy, sys, math, re, os
from mathutils import Matrix
show, eng, figs = sys.argv[-3:]
skip = os.environ.get("SKIP")
figs = set(figs.split(","))
fig = lambda n: re.sub(r"\.\d{3}$", "", n).split("@")[2] if n.count("@") >= 2 else ""
pick = lambda n: fig(n) in figs and not (skip and n.startswith(skip))
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections["blk"]
old = [o for o in C.objects if pick(o.name)]
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
print("REMOVED", len(old))
with bpy.data.libraries.load(eng, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if pick(n)]
T = Matrix.Translation((0, -3.11, 1.7)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
k = 0
for o in dst.objects:
    if o is None or o.type != 'MESH':
        continue
    o.matrix_world = T @ o.matrix_basis
    C.objects.link(o); o["coll"] = "blk"; o["hide"] = False; k += 1
print("ADDED", k)
for m in list(bpy.data.meshes):
    if m.users == 0:
        bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=show); print("SAVED", show)
