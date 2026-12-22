"""Пересечения деталей узла по точкам (22.12.2026): для пар с пересекающимися рамками вершины одной детали проверяются внутри другой
по сумме знаков пересечений луча (верно и для перекрывающихся оболочек одной детали), глубина — расстояние до поверхности.
Запуск: python3 el_penetration.py файл.blend [глубина_мм=0.3] ; SKIP=regex — исключить детали, PAIR=regex — только пары с именем, NPT — точек на деталь; CROSS=приставка — только пары «узел × детали сцены с этой приставкой»; POSE="звено=значение,…" — проверить узел в заданном положении звеньев.
Резьбовые пары (болт/шпилька в гайке, бобышке с резьбой) дают глубину ≤ высоты профиля и печатаются отдельно."""
import os
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LIM = float(sys.argv[2]) / 1000 if len(sys.argv) > 2 else 0.0003
CROSS = os.environ.get("CROSS")
SKIP, PAIR, NPT = os.environ.get("SKIP"), os.environ.get("PAIR"), int(os.environ.get("NPT", "1500"))
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
if os.environ.get("POSE"):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import hd785_ext_lib as X
    X.pose([o for o in bpy.data.objects if o.type == "MESH"], {k: float(v) for k, v in (q.split("=") for q in os.environ["POSE"].split(","))}); bpy.context.view_layer.update()
O = [o for o in bpy.data.objects if o.type == "MESH" and not (SKIP and re.search(SKIP, o.name))]
D = []
for o in O:
    m = o.matrix_world; v = [m @ q.co for q in o.data.vertices]
    if not v:
        continue
    lo = Vector([min(q[i] for q in v) for i in range(3)]); hi = Vector([max(q[i] for q in v) for i in range(3)]); D.append([o.name, v, [tuple(p.vertices) for p in o.data.polygons], lo, hi, None])
RS = [Vector(q).normalized() for q in ((0.5123, 0.3391, 0.7889), (-0.2217, 0.8713, 0.4379), (0.3719, -0.5531, -0.7457))]


def tree(d):
    if d[5] is None:
        d[5] = BVHTree.FromPolygons(d[1], d[2], epsilon=0.0)
    return d[5]


def inside(t, p):
    """Внутри, если сумма (выходы − входы) > 0 по всем трём лучам (один луч ошибается на совпадающих гранях оболочек)."""
    for R in RS:
        n, q = 0, p.copy()
        for _ in range(300):
            h = t.ray_cast(q, R)
            if h[0] is None:
                break
            n += 1 if h[1].dot(R) > 0 else -1; q = h[0] + R * 1e-6
        if n <= 0:
            return False
    return True


res = []; D.sort(key=lambda d: d[3].x)
for i, a in enumerate(D):
    for b in D[i + 1:]:
        if b[3].x > a[4].x:
            break
        if any(a[3][k] > b[4][k] or b[3][k] > a[4][k] for k in (1, 2)):
            continue
        if CROSS and a[0].startswith(CROSS) == b[0].startswith(CROSS):
            continue
        if PAIR and not (re.search(PAIR, a[0]) or re.search(PAIR, b[0])):
            continue
        if not tree(a).overlap(tree(b)):
            s = a if (a[4] - a[3]).length < (b[4] - b[3]).length else b; g = b if s is a else a     # деталь целиком внутри другой
            if not inside(tree(g), s[1][0]):
                continue
        best = (0.0, None, 0)
        for s, g in ((a, b), (b, a)):
            c = [q for q in s[1] if all(g[3][k] - 1e-6 <= q[k] <= g[4][k] + 1e-6 for k in range(3))]; c = c[::max(1, len(c) // NPT)]; n = 0
            for q in c:
                h = tree(g).find_nearest(q)
                if h[0] is not None and h[3] > best[0] * 0.999 and h[3] > LIM and inside(tree(g), q):
                    n += 1; best = (h[3], q.copy(), best[2] + 1)
        if best[1] is not None:
            res.append((best[0], a[0], b[0], best[1]))
res.sort(key=lambda r: -r[0]); thr = re.compile(r"^(bolt|washer|nut)|bolt|stud|nut|thread|rod")
T = [r for r in res if thr.search(r[1]) and thr.search(r[2])]; Q = [r for r in res if r not in T]
print("ДЕТАЛЕЙ %d, ПАР С ПЕРЕСЕЧЕНИЕМ > %.2f мм: %d (резьбовых %d)" % (len(D), LIM * 1000, len(Q), len(T)))
for d, a, b, q in Q[:int(os.environ.get("TOP", "80"))]:
    print("%.2f мм  %s × %s  (%.3f; %.3f; %.3f)" % (d * 1000, a, b, q.x, q.z, -q.y))
if T:
    print("резьба: наибольшая глубина %.2f мм (%s × %s)" % (T[0][0] * 1000, T[0][1], T[0][2]))
