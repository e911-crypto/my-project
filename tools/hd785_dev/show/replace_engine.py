"""Заменить двигатель (коллекция blk) в собранной сцене показа свежей сборкой двигателя, без пересборки шасси.

  python3 replace_engine.py <show.blend> <eng.blend>

Из сцены удаляются все объекты коллекции blk; объекты eng.blend ставятся той же матрицей, что в load_scene.py
(сдвиг (0, −3,11, 1,7), поворот 90° вокруг Z). В конце печатается число деталей и масса блока цилиндров — проверка, что
отливка блока не пустая (20.12.2026 сцена несколько часов жила с пустым блоком).
"""
import bpy, os, sys, math
from mathutils import Matrix
show, eng = sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections["blk"]
old = list(C.objects); N_OLD = len(old)
bpy.data.batch_remove(old)          # по одной 4579 деталей удалялись 2 минуты
print("REMOVED", N_OLD)
with bpy.data.libraries.load(eng, link=False) as (src, dst):
    dst.objects = list(src.objects)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'blender'))
import hd785_engine_pose
T = hd785_engine_pose.matrix()               # место и наклон двигателя (22.12.2026, docs/measure/engine_pose.md)
k = 0; blk_mass = None
PAR = [p for p in [bpy.context.scene.collection] + list(bpy.data.collections) if C.name in p.children]
for p in PAR: p.children.unlink(C)               # пока группа вне сцены, привязка деталей не пересчитывает всю сцену каждый раз
for o in dst.objects:
    if o is None or o.type != 'MESH':
        continue
    o.matrix_world = T @ o.matrix_basis   # не matrix_world: у объекта из libraries.load она ещё единичная (21.12.2026: 2320 деталей двигателя стояли в одной точке)
    C.objects.link(o); o["coll"] = "blk"; o["hide"] = False; k += 1
    if o.name.startswith("cylinder_block"):
        blk_mass = o.get("mass")
for p in PAR: p.children.link(C)
print("ENGINE", k, "cylinder_block mass", blk_mass)
if not blk_mass or blk_mass < 500:
    raise SystemExit("блок цилиндров пустой или лёгкий — сцену не сохраняю")
bpy.data.batch_remove([m for m in bpy.data.meshes if m.users == 0])
def _blk_collapse_check(objs):
    """Проверка установки двигателя: две одинаковые детали (одно обозначение) в одной точке — признак схлопнутой матрицы."""
    import numpy as _np, collections as _c
    bpy.context.view_layer.update()
    seen = _c.Counter()
    for o in objs:
        if o.type != 'MESH' or not len(o.data.vertices) or o.name.startswith(("shim", "шайба регулировочная")):
            continue
        V = _np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        M = _np.array(o.matrix_world); c = (V @ M[:3, :3].T + M[:3, 3]).mean(0)
        seen[(o.name.split(".")[0], tuple(_np.round(c / 0.0005).astype(int)))] += 1
    dup = sum(v for v in seen.values() if v > 1)
    print("ПРОВЕРКА: деталей двигателя, совпадающих местами с такой же деталью:", dup)
    if dup:
        raise SystemExit("детали двигателя схлопнулись в одну точку — сцену не сохраняю")
_blk_collapse_check(list(bpy.data.collections["blk"].objects))
show = os.environ.get("OUT", show); bpy.ops.wm.save_as_mainfile(filepath=show, compress=True); print("SAVED", show)          # OUT — записать в другой файл, исходный не трогать
