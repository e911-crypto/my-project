"""Заменить двигатель (коллекция blk) в собранной сцене показа свежей сборкой двигателя, без пересборки шасси.

  python3 replace_engine.py <show.blend> <eng.blend>

Из сцены удаляются все объекты коллекции blk; объекты eng.blend ставятся той же матрицей, что в load_scene.py
(сдвиг (0, −3,11, 1,7), поворот 90° вокруг Z). В конце печатается число деталей и масса блока цилиндров — проверка, что
отливка блока не пустая (20.12.2026 сцена несколько часов жила с пустым блоком).
"""
import bpy, sys, math
from mathutils import Matrix
show, eng = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections["blk"]
old = list(C.objects)
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
print("REMOVED", len(old))
with bpy.data.libraries.load(eng, link=False) as (src, dst):
    dst.objects = list(src.objects)
T = Matrix.Translation((0, -3.11, 1.7)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
k = 0; blk_mass = None
for o in dst.objects:
    if o is None or o.type != 'MESH':
        continue
    o.matrix_world = T @ o.matrix_world; C.objects.link(o); o["coll"] = "blk"; o["hide"] = False; k += 1
    if o.name.startswith("cylinder_block"):
        blk_mass = o.get("mass")
print("ENGINE", k, "cylinder_block mass", blk_mass)
if not blk_mass or blk_mass < 500:
    raise SystemExit("блок цилиндров пустой или лёгкий — сцену не сохраняю")
for m in list(bpy.data.meshes):
    if m.users == 0:
        bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=show); print("SAVED", show)
