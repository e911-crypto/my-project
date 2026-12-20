"""Замена деталей одного узла в готовой сборке двигателя без пересборки (20.12.2026).

  python3 replace_parts.py <eng.blend> <префикс имён> <модуль>:<функция>
  пример: python3 replace_parts.py eng.blend of_ hd785_oilfilter:build

Удаляются объекты коллекции blk с именем на <префикс>, затем модуль строит узел заново в ту же коллекцию. Блок цилиндров не
трогается (если узел меняет отверстия блока — нужна правка блока, см. patch_oilfilter.py). Печатается число деталей до / после.
"""
import importlib
import os
import sys

os.environ["NORENDER"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import bpy  # noqa: E402

eng, prefix, target = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=eng); bpy.context.preferences.filepaths.save_version = 0
import mlib  # noqa: E402
for m in bpy.data.materials:
    mlib._MATS[m.name] = m
M = mlib.std_mats()
c = bpy.data.collections["blk"]
old = [o for o in c.objects if o.name.startswith(prefix)]
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
mod, fn = target.split(":")
n0 = len(c.objects)
getattr(importlib.import_module(mod), fn)(c, M)
print("REPLACED", prefix, "removed", len(old), "built", len(c.objects) - n0, "PARTS", len(c.objects))
blk = next(o for o in c.objects if o.name.startswith("cylinder_block"))
print("BLOCK mass", round(blk["mass"], 1))
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
bpy.ops.wm.save_as_mainfile(filepath=eng); print("SAVED", eng)
