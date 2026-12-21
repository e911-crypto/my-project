"""Трубы водяного насоса 6219-61-7130 / 7120 / 7410 / 7420 (рис. 107) — пересборка после исправления единиц в
hd785_waterpump._path (21.12.2026: шаг 0,02 мм вместо 20 мм, 0,8…4,0 млн граней на трубу, складки от наложения колец).

  python3 fix_wp_tubes.py <файл.blend>        (show.blend или eng.blend; файл перезаписывается)

Строится только узел труб (hd785_waterpump.build_tubes) во временную коллекцию; у деталей wp_tube1 / 5 / 14 / 18 в файле
заменяется сетка (имя, номер, свойства, матрица детали остаются). Проверка: рамка новой трубы в мировых осях совпадает со старой
(≤ 1 мм по каждой оси), иначе замена не делается и сценарий останавливается."""
import os
import sys

import bpy

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "..", "blender"))
import numpy as np  # noqa: E402
import mlib  # noqa: E402
import hd785_waterpump as HWP  # noqa: E402

dst = [a for a in sys.argv if a.endswith(".blend")][-1]
bpy.ops.wm.open_mainfile(filepath=dst)
bpy.context.view_layer.update()


def wbox(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world)
    W = co @ M[:3, :3].T + M[:3, 3]
    return W.min(0), W.max(0)


tmp = bpy.data.collections.new("tmp_wp_tubes"); bpy.context.scene.collection.children.link(tmp)
HWP.build_tubes(tmp, mlib.std_mats())
bpy.context.view_layer.update()


def wpts(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


# Двигатель в сцене стоит со своим переносом (модуль строит в осях двигателя): перенос — по неизменным деталям того же вызова
# (прокладки 3 и 6), точки совпадают по порядку — Кабш; невязка ≤ 0,01 мм, иначе остановка.
A, B = [], []
for tag in ("wp_gasket3", "wp_gasket6"):
    n = [o for o in tmp.objects if o.name.split("@")[0] == tag]
    o = [o for o in bpy.data.objects if o.name.split("@")[0] == tag and o.users_collection and o.users_collection[0] is not tmp]
    assert len(n) == 1 and len(o) == 1 and len(n[0].data.vertices) == len(o[0].data.vertices), tag
    A.append(wpts(n[0])); B.append(wpts(o[0]))
A = np.vstack(A); B = np.vstack(B)
ca, cb = A.mean(0), B.mean(0)
U, _s, Vt = np.linalg.svd((A - ca).T @ (B - cb))
D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
Rm = Vt.T @ D @ U.T; tv = cb - Rm @ ca
res = float(np.max(np.linalg.norm(A @ Rm.T + tv - B, axis=1))) * 1000.0
print("ПЕРЕНОС двигателя: невязка по прокладкам %.4f мм, сдвиг %s" % (res, np.round(tv, 4)), flush=True)
assert res <= 0.01
from mathutils import Matrix  # noqa: E402
TM = Matrix(((Rm[0, 0], Rm[0, 1], Rm[0, 2], tv[0]), (Rm[1, 0], Rm[1, 1], Rm[1, 2], tv[1]), (Rm[2, 0], Rm[2, 1], Rm[2, 2], tv[2]), (0, 0, 0, 1)))
for ob in tmp.objects:
    ob.matrix_world = TM @ ob.matrix_world
bpy.context.view_layer.update()
done = 0
for tag in ("wp_tube1", "wp_tube5", "wp_tube14", "wp_tube18"):
    new = [o for o in tmp.objects if o.name.split("@")[0] == tag]
    old = [o for o in bpy.data.objects if o.name.split("@")[0] == tag and o.users_collection and o.users_collection[0] is not tmp]
    assert len(new) == 1 and len(old) == 1, (tag, len(new), len(old))
    n, o = new[0], old[0]
    l0, h0 = wbox(o); l1, h1 = wbox(n)
    dev = float(np.max(np.abs(np.r_[l0 - l1, h0 - h1]))) * 1000.0
    print("TUBE %-10s граней %8d → %6d, рамка: расхождение %.3f мм" % (tag, len(o.data.polygons), len(n.data.polygons), dev), flush=True)
    assert dev <= 1.0, "рамка новой трубы не совпадает со старой — замена не делается"
    me = n.data.copy()
    me.transform(o.matrix_world.inverted() @ n.matrix_world)       # в оси старой детали
    old_me = o.data; o.data = me; me.name = old_me.name
    if old_me.users == 0:
        bpy.data.meshes.remove(old_me)
    done += 1
for ob in list(tmp.objects):
    me = ob.data; bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
bpy.data.collections.remove(tmp)
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("SAVED", dst, "труб заменено", done)
