"""Скрытая геометрия в эксплуатационной копии (оптимизация 3, решение заказчика 21.12.2026).

  python3 strip_hidden.py <show_oper.blend> [<выход.blend>]      PREFIX=… — только детали с этими метками (по умолчанию крепёж)

Грань детали удаляется, если все её вершины лежат внутри одной и той же соседней детали (луч, чётность пересечений, 5 направлений
общего положения, «внутри» при 4 из 5 — как qa/inside_pts.py): резьба болта в отверстии, конец шпильки в корпусе, хвостовик в
расточке. Снаружи такую грань не видно ни под каким углом. Полная модель не меняется — только эта копия.
Если сетка общая для нескольких деталей (dedup_meshes.py), удаляются только грани, скрытые у ВСЕХ деталей этой сетки.
Деталь, у которой скрыто больше 90 % граней, не трогается: это признак пересечения, а не посадки — её надо исправлять в модели."""
import os
import re
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIRS = [Vector(d).normalized() for d in ((0.731, 0.412, 0.544), (-0.377, 0.823, 0.425), (0.291, -0.518, 0.804),
                                         (-0.642, -0.335, -0.690), (0.517, 0.683, -0.516))]
FAST = re.compile(r"(^|_)(bolt|stud|screw|nut|bolt\w*|stud\w*)(\d*|_\w+)?$")


def _inside(t, p):
    v = 0
    for d in DIRS:
        n = 0; q = p
        for _ in range(64):
            h = t.ray_cast(q + d * 1e-6, d)
            if h[0] is None:
                break
            n += 1; q = h[0]
        v += n % 2
    return v >= 4


def main():
    args = [a for a in sys.argv if a.endswith(".blend")]
    src = args[0]; dst = args[1] if len(args) > 1 else src
    bpy.ops.wm.open_mainfile(filepath=src)
    t0 = time.time()
    pref = tuple(p for p in os.environ.get("PREFIX", "").split(",") if p)
    objs = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons) > 0]

    def tag(o):
        return re.sub(r"\.\d+$", "", o.name.split("@")[0])
    cand = [o for o in objs if (o.name.startswith(pref) if pref else FAST.search(tag(o)))]
    BB = {}
    for o in objs:
        P = [o.matrix_world @ Vector(c) for c in o.bound_box]
        BB[o.name] = (Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)]))
    trees = {}

    def tree(o):
        if o.name not in trees:
            mw = o.matrix_world; me = o.data
            trees[o.name] = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        return trees[o.name]

    # соседи по габаритам: сетка ячеек 0,5 м
    cell = 0.5
    grid = {}
    for o in objs:
        lo, hi = BB[o.name]
        for i in range(int(lo.x // cell), int(hi.x // cell) + 1):
            for j in range(int(lo.y // cell), int(hi.y // cell) + 1):
                for k in range(int(lo.z // cell), int(hi.z // cell) + 1):
                    grid.setdefault((i, j, k), []).append(o)
    hidden_by_mesh = {}                                    # имя сетки → множество скрытых граней (пересечение по деталям)
    users = {}
    for o in cand:
        users.setdefault(o.data.name, []).append(o)
    n_obj = 0
    for mname, olist in users.items():
        me = bpy.data.meshes[mname]
        if len(olist) < me.users:                          # сеткой пользуются и не-кандидаты — не трогать
            continue
        common = None
        for o in olist:
            lo, hi = BB[o.name]
            near = {}
            for i in range(int(lo.x // cell), int(hi.x // cell) + 1):
                for j in range(int(lo.y // cell), int(hi.y // cell) + 1):
                    for k in range(int(lo.z // cell), int(hi.z // cell) + 1):
                        for q in grid.get((i, j, k), ()):
                            if q is o or q.data is o.data:
                                continue
                            ql, qh = BB[q.name]
                            if all(ql[a] <= hi[a] and qh[a] >= lo[a] for a in range(3)):
                                near[q.name] = q
            mw = o.matrix_world
            W = [mw @ v.co for v in me.vertices]
            hid_v = {}                                     # вершина → множество соседей, внутри которых она лежит
            for q in near.values():
                t = tree(q)
                ql, qh = BB[q.name]
                for vi, p in enumerate(W):
                    if all(ql[a] - 1e-4 <= p[a] <= qh[a] + 1e-4 for a in range(3)) and _inside(t, p):
                        hid_v.setdefault(vi, set()).add(q.name)
            hf = set()
            for f in me.polygons:
                s = None
                for vi in f.vertices:
                    s = hid_v.get(vi, set()) if s is None else (s & hid_v.get(vi, set()))
                    if not s:
                        break
                if s:
                    hf.add(f.index)
            common = hf if common is None else (common & hf)
            n_obj += 1
            if not common:
                break
        if common and len(common) <= 0.9 * len(me.polygons):
            hidden_by_mesh[mname] = common
    nf = 0
    for mname, hf in hidden_by_mesh.items():
        me = bpy.data.meshes[mname]
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in hf], context="FACES")
        bm.to_mesh(me); bm.free(); me.update()
        nf += len(hf)
    print("STRIP: проверено деталей %d (сеток %d), удалено скрытых граней %.2f млн в %d сетках (%.0f с)" % (
        n_obj, len(users), nf / 1e6, len(hidden_by_mesh), time.time() - t0))
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("SAVED", dst)


if __name__ == "__main__":
    main()
