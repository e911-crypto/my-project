"""Общие сетки для одинаковых деталей (оптимизация 1, решение заказчика 21.12.2026, CLAUDE.md «Ускорение работы и оптимизация»).

  python3 dedup_meshes.py <вход.blend> [<выход.blend>]        (без выхода — файл перезаписывается)

Модули строят каждую деталь своей сеткой прямо в мировых осях: 40 одинаковых болтов — 40 копий одной геометрии. Здесь копии
находятся и переводятся на одну сетку: у детали остаются имя, номер, свойства, коллекция; положение переходит из вершин в матрицу.
Условия, при которых деталь переводится на общую сетку (иначе остаётся как была):
  - та же метка (имя до «@»), тот же номер детали, та же коллекция, те же материалы, то же число вершин и граней и тот же порядок вершин в гранях;
  - вершины совпадают после жёсткого перемещения (поворот без отражения + сдвиг, метод Кабша): невязка ≤ 1 мкм.
Вид не меняется: координаты каждой вершины в мире те же с точностью 1 мкм.
Сценарии, которые правят сетку готовой детали (сверловка), перед правкой отделяют сетку (scene_drill.make_single)."""
import hashlib
import sys
import time

import bpy
import mathutils
import numpy as np

TOL = 1e-6


def _key(o):
    me = o.data
    pn = o.name.split("@")[1] if "@" in o.name else o.name.split(".")[0]
    coll = o.users_collection[0].name if o.users_collection else ""
    mats = tuple(m.name if m else "" for m in me.materials)
    return (_tag(o), pn, coll, mats, len(me.vertices), len(me.polygons))


def _tag(o):
    """Метка детали (имя до «@» без суффикса .001): по ней профиль рендера красит деталь — сетку делят только детали с одной меткой."""
    import re
    return re.sub(r"\.\d+$", "", o.name.split("@")[0])


def split_by_tag(log=print):
    """Общие сетки, которыми пользуются детали с разными метками, — разделить по меткам (для файлов, где dedup шёл без метки)."""
    n = 0
    users = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.users > 1:
            users.setdefault(o.data.name, []).append(o)
    for name, objs in users.items():
        tags = {}
        for o in objs:
            tags.setdefault(_tag(o), []).append(o)
        if len(tags) < 2:
            continue
        for t, g in list(tags.items())[1:]:
            me = g[0].data.copy()
            for o in g:
                o.data = me
            n += 1
    log("SPLIT: сеток разделено по меткам %d" % n)
    return n


def _topo(me):
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    return hashlib.sha1(lt.tobytes() + vi.tobytes()).hexdigest()


def _world(o):
    me = o.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    M = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def _kabsch(P, Q):
    """Жёсткое R, t: Q ≈ P @ R.T + t; невязка — наибольшее расстояние, м."""
    cp, cq = P.mean(0), Q.mean(0)
    H = (P - cp).T @ (Q - cq)
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    t = cq - cp @ R.T
    res = np.abs(P @ R.T + t - Q).max()
    return R, t, res, d


def dedup(objs=None, log=print):
    t0 = time.time()
    objs = [o for o in (objs or bpy.data.objects) if o.type == "MESH" and len(o.data.vertices) >= 4]
    stored0 = sum(len(m.polygons) for m in {o.data for o in objs})
    groups = {}
    for o in objs:
        groups.setdefault(_key(o), []).append(o)
    n_shared = 0
    moved = []                                             # [(деталь, прежняя сетка, прежняя матрица, мировые вершины)]
    for key, g in groups.items():
        if len(g) < 2:
            continue
        refs = []                                          # [(эталон, топология, мировые вершины)]
        for o in g:
            topo = _topo(o.data)
            W = _world(o)
            done = False
            for r, rt, RW in refs:
                if rt != topo or r.data is o.data:
                    continue
                R, t, res, d = _kabsch(RW, W)
                if d < 0 or res > TOL:
                    continue
                T = np.eye(4); T[:3, :3] = R; T[:3, 3] = t
                Mr = np.array(r.matrix_world)
                moved.append((o, o.data, o.matrix_world.copy(), W))
                o.data = r.data
                o.matrix_world = mathutils.Matrix((T @ Mr).tolist())   # 21.12: вложенный список Blender читает по столбцам — только Matrix
                n_shared += 1
                done = True
                break
            if not done:
                refs.append((o, topo, W))
    # проверка: мировые координаты каждой вершины перенесённой детали — те же (≤ 10 мкм), иначе откат (21.12.2026: матрица
    # записалась транспонированной — 2311 деталей ушли под машину; без этой проверки брак виден только на кадре)
    bad = 0
    for o, old, M0, W in moved:
        if np.abs(_world(o) - W).max() > 1e-5:
            o.data = old; o.matrix_world = M0; bad += 1; n_shared -= 1
    for name in {old.name for o, old, M0, W in moved}:                # одна прежняя сетка могла быть у нескольких деталей
        me = bpy.data.meshes.get(name)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    if bad:
        log("DEDUP: откат %d деталей — положение после переноса не совпало" % bad)
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    stored1 = sum(len(m.polygons) for m in {o.data for o in objs})
    log("DEDUP: деталей %d, переведено на общие сетки %d; сеток %d; граней в файле %.1f → %.1f млн (%.0f с)" % (
        len(objs), n_shared, len({o.data for o in objs}), stored0 / 1e6, stored1 / 1e6, time.time() - t0))
    return n_shared


if __name__ == "__main__":
    args = [a for a in sys.argv if a.endswith(".blend")]
    src = args[0]; dst = args[1] if len(args) > 1 else src
    bpy.ops.wm.open_mainfile(filepath=src)
    split_by_tag()
    dedup()
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("SAVED", dst)
