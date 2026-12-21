"""Исправление двигателя (коллекция blk) в сцене показа: детали, которые в eng.blend стоят матрицей объекта, съехали.

  python3 fix_blk_matrices.py <show.blend> <eng.blend> [<out.blend>]

Причина (найдено 21.12.2026 при постановке выпуска газа): load_scene.py и replace_engine.py ставили детали двигателя так:
  libraries.load(eng.blend) → o.matrix_world = T @ o.matrix_world
У объектов, только что взятых через libraries.load и ещё не включённых в сцену, matrix_world единичная (не пересчитана),
поэтому все детали, у которых в eng.blend место задано матрицей объекта (общие сетки: крышки головок, клапаны, болты,
турбокомпрессоры …), встали в точку T·(своя сетка): 2320 из 4543 деталей смещены на 0,05…1,73 м.

Исправление на месте (оптимизация сеток 1–2 и правка трубок водяного насоса сохраняются):
  мир сейчас = T · p_eng (матрица схлопнулась в T), верно = T · M_eng · p_eng
  ⇒ поправка слева C = T · M_eng · T⁻¹, новая матрица = C · M_тек.
Поправка ставится только деталям, чей центр вершин сейчас дальше 5 мм от верного (T · центр в eng.blend): детали, уже
стоящие верно (собранные в мировых координатах, переставленные позже), не трогаются. Проверка после правки: центр
вершин каждой детали ≤ 1 мм от верного (у перестроенных сеток — по рамке вершин ≤ 1 мм), иначе файл не сохраняется."""
import bpy, sys, json, os, tempfile, subprocess
import numpy as np
from mathutils import Matrix

args = [a for a in sys.argv if a.endswith(".blend")]
show, eng = args[-2] if len(args) == 2 else args[-3], args[-1] if len(args) == 2 else args[-2]
out = args[-1] if len(args) == 3 else show
T = np.array([[0, -1, 0, 0], [1, 0, 0, -3.11], [0, 0, 1, 1.7], [0, 0, 0, 1.0]])   # load_scene.py: сдвиг (0, −3,11, 1,7) · поворот 90° вокруг Z
Ti = np.linalg.inv(T)


def verts_world(o):
    V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    M = np.array(o.matrix_world); return V @ M[:3, :3].T + M[:3, 3]


# 1) матрицы, центры и рамки деталей в eng.blend
bpy.ops.wm.open_mainfile(filepath=eng)
E = {}
for o in bpy.data.objects:
    if o.type == "MESH" and len(o.data.vertices):
        W = verts_world(o); E[o.name] = (np.array(o.matrix_world), W.mean(0), W.min(0), W.max(0))
print("eng.blend: деталей", len(E))

# 2) сцена
bpy.ops.wm.open_mainfile(filepath=show); bpy.context.preferences.filepaths.save_version = 0
blk = [o for o in bpy.data.collections["blk"].objects if o.type == "MESH" and len(o.data.vertices)]
fixed, skip, miss = 0, 0, 0
for o in blk:
    if o.name not in E:
        miss += 1; continue
    Me, ce, lo, hi = E[o.name]
    want = (T @ np.append(ce, 1.0))[:3]
    cur = verts_world(o).mean(0)
    if np.linalg.norm(cur - want) <= 0.005:
        skip += 1; continue
    C = T @ Me @ Ti
    o.matrix_world = Matrix(C.tolist()) @ o.matrix_world
    fixed += 1
bpy.context.view_layer.update()
# 3) проверка по вершинам: рамка вершин в мире против T · рамки в eng.blend
worst, bad = 0.0, []
for o in blk:
    if o.name not in E:
        continue
    Me, ce, lo, hi = E[o.name]
    W = verts_world(o)
    cs = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ T.T
    elo, ehi = cs[:, :3].min(0), cs[:, :3].max(0)
    d = max(np.abs(W.min(0) - elo).max(), np.abs(W.max(0) - ehi).max())
    worst = max(worst, d)
    if d > 0.001:
        bad.append((o.name, round(d * 1000, 2)))
print("деталей blk %d: поправлено %d, уже стояли верно %d, нет в eng.blend %d" % (len(blk), fixed, skip, miss))
print("проверка рамок: наибольшее отклонение %.2f мм, деталей > 1 мм: %d" % (worst * 1000, len(bad)), bad[:10])
if bad:
    raise SystemExit("есть детали дальше 1 мм от места в eng.blend — сцену не сохраняю")
bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED", out)
