"""Печать на наклейках и табличках двигателя: настоящий текст и знаки вместо полосок (замечание заказчика 23.12.2026, IMG_2718).

Источники: 6217-71-9331 «Plate, Warning» (A9810-007001) — цвета и раскладка по фото двигателя (жёлтое поле с чёрным рисунком струи, красная шапка, пять строк; наклейка
на фото 57 пкс, слова не читаются); формулировка — раздел Komatsu «Precautions with high-pressure fuel» руководства по эксплуатации — ОЦЕНКА. 09817-A1103 «Plate, Warning,
High Temperature» (рис. 18, U0100-044002 поз. 22) — рисунок таблички в каталоге пустой; знак «горячая поверхность» (ISO 7010 W017) и слова — ОЦЕНКА."""
import math
import os

import bmesh
import bpy
import numpy as np

import hd785_frame as HF
import hd785_eng_lib as L

V, nrm, mv = L.V, L.nrm, L.mv
FD = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"; UP = 0.02


def text(bm, s, o, u, v, n, h, bold=True, align="LEFT", width=None, z=0.0, cap=0.729, fn=None):
    """Строка s высотой прописных h мм от точки o (базовая линия) по u; width — предельная ширина (строка сжимается, как узкий шрифт)."""
    f = FD % ("Bold" if bold else "Regular"); cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = h / cap; cu.align_x = align; cu.resolution_u = 4; cu.extrude = 0.02
    if os.path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    xs = [q.co.x for q in b.verts]; w = max(xs) - min(xs); k = min(1.0, width / w) if width else 1.0
    fn = fn or (lambda x, y, h: HF._bl(mv(V(o) + V(u) * x + V(v) * y + V(n) * h)))                      # fn — своя поверхность (цилиндр, кольцо): (x, y, высота) → точка Blender
    for q in b.verts: q.co = fn(q.co.x * k, q.co.y, z + UP + q.co.z)
    m2 = bpy.data.meshes.new("t2"); b.to_mesh(m2); bm.from_mesh(m2); b.free(); bpy.data.objects.remove(ob, do_unlink=True)
    for m in (m2, me): bpy.data.meshes.remove(m)
    bpy.data.curves.remove(cu); return w * k


def shape(bm, P, o, u, v, n, z=0.0, holes=(), t=0.04):
    """Плоская фигура P (мм в осях u, v) толщиной t."""
    A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])); L.plate(bm, V(o) + V(n) * z, V(u), V(v), V(n), P if A > 0 else P[::-1], t, holes, r=0.0)


def box(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def line(P, w):
    """Полоса шириной w вдоль ломаной P."""
    P = np.array(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]] * w / 2; return [tuple(q) for q in P + N] + [tuple(q) for q in (P - N)[::-1]]


def triangle(bm, bl, c, s, o, u, v, n, z):
    """Предупреждающий знак: чёрный треугольник со стороной s, жёлтая середина (bm — жёлтое, bl — чёрное)."""
    q = lambda a: L.rpoly([(c[0] - a / 2, c[1] - a * .2887), (c[0] + a / 2, c[1] - a * .2887), (c[0], c[1] + a * .5774)], a * .06, 5); shape(bl, q(s), o, u, v, n, z); shape(bm, q(s * .80), o, u, v, n, z + 0.05)


def high_pressure(k, pn, o, u, v, n):
    """6217-71-9331, 107 × 45 мм: o — середина лицевой стороны, u — вправо, v — вверх."""
    W, H = 53.5, 22.5; ye, rd, bl, wh = (bmesh.new() for _ in range(4)); xs = -W + 31.0; t0 = o
    shape(ye, box(-W + 0.8, xs - 1.0, -H + 0.8, H - 0.8), o, u, v, n); shape(rd, box(xs, W - 0.8, H - 8.6, H - 0.8), o, u, v, n)
    # рисунок: трубка высокого давления с трещиной, струя веером и капли (на фото — чёрная косая струя с каплями над чертой)
    shape(bl, box(-W + 3.0, xs - 3.2, -H + 9.0, -H + 13.4), o, u, v, n, 0.05); shape(bl, box(-W + 5.0, -W + 10.0, -H + 7.6, -H + 14.8), o, u, v, n, 0.10); p = np.array([-W + 13.6, -H + 14.4])
    for i, a in enumerate(np.radians([62, 48, 34, 20])):
        d = np.array([math.cos(a), math.sin(a)]); e = np.array([-d[1], d[0]]); l = (14.5, 16.5, 15.5, 12.5)[i]; q = [p + d * 1.0 - e * 0.25, p + d * l - e * 0.95, p + d * (l + 1.0), p + d * l + e * 0.95, p + d * 1.0 + e * 0.25]; shape(bl, [tuple(x) for x in q], o, u, v, n, 0.05)
        for j in (0, 1): c = p + d * (l + 3.4 + 2.6 * j) + e * (0.7 - 1.4 * j); r = 0.85 - 0.25 * j; shape(bl, [(c[0] + r * math.cos(x), c[1] + r * math.sin(x)) for x in np.linspace(0, 2 * math.pi, 14)[:-1]], o, u, v, n, 0.05) if c[0] < xs - 2.2 and c[1] < H - 2.2 else None
    P = lambda x, y: V(o) + V(u) * x + V(v) * y
    # шапка: знак «!» и слово
    c = (xs + 8.0, H - 5.5); triangle(rd, wh, c, 7.0, o, u, v, n, 0.05); text(wh, "!", P(c[0], c[1] - 1.45), u, v, n, 3.3, align="CENTER", z=0.13); text(wh, "WARNING", P(xs + 14.0, H - 7.2), u, v, n, 5.0, width=44.0, z=0.05)
    for j, s in enumerate(("When the engine is running, high pressure", "is generated in the engine fuel piping.", "Before inspection or maintenance, stop the", "engine and wait at least 30 seconds for the", "internal pressure to go down.")):
        text(bl, s, P(xs + 1.8, H - 13.8 - 5.7 * j), u, v, n, 3.45, bold=False, width=W - 2.4 - xs - 1.6, z=0.0)
    text(bl, "6217-71-9331", P(W - 1.8, -H + 1.3), u, v, n, 1.5, bold=False, align="RIGHT")
    for tag, b, m in (("yellow", ye, "ext_lab_yellow"), ("red", rd, "ext_lab_red"), ("mark", wh, "ext_label"), ("text", bl, "ext_label_black")): k.ob("warning_plate_" + tag, pn, b, m, 1400.0)


def hot(k, pn, o, up, n, a, b):
    """09817-A1103 «High Temperature»: o — середина лицевой стороны, up — куда смотрит верх надписи; a × b — размер таблички. Поля 9 мм по высоте свободны под заклёпки."""
    n = nrm(V(n)); v = nrm(V(up) - n * (V(up) @ n)); u = np.cross(v, n); ye, bl = bmesh.new(), bmesh.new(); X, Y = a / 2 - 3.0, b / 2 - 10.0; P = lambda x, y: V(o) + V(u) * x + V(v) * y
    shape(ye, box(-X, X, -Y, Y), o, u, v, n); shape(bl, box(-X, X, -Y, -Y + 14.0), o, u, v, n, 0.05); s = min(2 * Y - 18.0, 2 * X * .8) / .866; c = (0.0, -Y + 16.5 + s * .2887); triangle(ye, bl, c, s, o, u, v, n, 0.05)
    shape(bl, box(c[0] - s * .26, c[0] + s * .26, c[1] - s * .185, c[1] - s * .13), o, u, v, n, 0.11)          # горячая поверхность и три волны тепла
    for i in (-1, 0, 1):
        h = s * (.30 if i == 0 else .20); t = np.linspace(0, 1, 15); shape(bl, line(np.c_[c[0] + i * s * .13 + s * .026 * np.sin(2 * np.pi * t), c[1] - s * .095 + h * t], s * .040), o, u, v, n, 0.11)
    text(ye, "HIGH TEMPERATURE", P(0, -Y + 7.9), u, v, n, 4.0, align="CENTER", width=2 * X - 5.0, z=0.10); text(ye, "Never touch when hot", P(0, -Y + 2.4), u, v, n, 3.0, align="CENTER", width=2 * X - 8.0, z=0.10)          # строка — над чёрной полосой (верх 0,09): при z 0,05 сливалась с ней
    k.ob("shield_label_yellow", pn, ye, "ext_lab_yellow", L.PL); k.ob("shield_label_text", pn, bl, "ext_label_black", L.PL)


def on_ring(c, ax, up, R, s=1.0):
    """Поверхность кольца или шайбы (нормаль ax): строка идёт дугой радиуса R, середина — сверху (s = 1) или снизу (s = −1, читается не вверх ногами)."""
    ax, up = nrm(V(ax)), nrm(V(up)); r = np.cross(up, ax); c = V(c)

    def f(x, y, h): q = x / R; d = up * math.cos(q) * s + r * math.sin(q) ; return HF._bl(mv(c + d * (R + s * y) + ax * h))
    return f


def on_cyl(c, ax, up, R):
    """Поверхность цилиндра радиуса R: строка идёт вдоль оси ax, верх букв — по окружности; середина — в направлении up от точки c."""
    ax, up = nrm(V(ax)), nrm(V(up)); w = np.cross(up, ax); c = V(c)
    return lambda x, y, h: HF._bl(mv(c + ax * x + (up * math.cos(y / R) + w * math.sin(y / R)) * (R + h)))
