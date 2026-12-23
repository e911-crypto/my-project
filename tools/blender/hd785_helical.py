"""Косозубые цилиндрические шестерни переднего привода SAA12V140E-3 — общий построитель.

Модуль торцевой 3,75 (по центрам осей рис. 28 / 81 и числам зубьев с фото Komatsu), угол наклона 21° (нормальный модуль 3,5 — ОЦЕНКА по фото),
профиль эвольвентный: угол зацепления нормальный 20°. Одна замкнутая сетка без булевых операций: зубчатая поверхность слоями вдоль оси,
торцы — застёжкой между венцом и телом вращения (обод → диск → ступица → расточка). Отверстия режутся потом.
Оси двигателя: x — назад вдоль коленвала, y — вверх, z — влево; угол отсчитывается от +y к +z. Размеры в мм, сетка в метрах Blender (x, −z, y).
"""
import math

import bmesh
from mathutils import Vector

import hd785_wheel as HW

MT, BETA = 3.75, math.radians(21.0)
MN = MT * math.cos(BETA)
AT = math.atan(math.tan(math.radians(20.0)) / math.cos(BETA))        # торцевой угол зацепления
HA, HD = MN, 1.25 * MN                                              # головка и ножка зуба
THIN = 0.05                                                         # уменьшение полутолщины зуба на сторону, мм (боковой зазор пары 0,2)
inv = lambda a: math.tan(a) - a


def rp(N):
    return N * MT / 2.0


def phase(cA, NA, phA, cB, NB):
    """Фаза венца B (центр зуба), зацепленного с венцом A, в одном поперечном сечении; c = (y, z)."""
    th = math.atan2(cB[1] - cA[1], cB[0] - cA[0]); aA = math.remainder(phA - th, 2 * math.pi / NA)
    return th + math.pi - aA * NA / NB + math.pi / NB


def section(N, ph, rmax=None):
    """Торцевое сечение венца: список (радиус, угол) по возрастанию угла; rmax — срез вершин (фаска торца)."""
    R = rp(N); rb, rt, rf = R * math.cos(AT), R + HA, R - HD; rtc = min(rt, rmax or rt)
    half = lambda r: math.pi / (2 * N) - THIN / R + inv(AT) - inv(math.acos(min(1.0, rb / max(r, rb))))
    r0 = max(rf + 0.9, rb + 0.02) if rb > rf + 0.9 else rf + 0.9
    fl = [(rf, min(half(r0) + 1.0 / rf, math.pi / N - 0.15 / rf))]
    if r0 - rf > 1.3: fl.append((rf + 0.9, half(r0) + 0.10 / rf))
    fl += [(min(r0 + (rt - r0) * t, rtc), half(r0 + (rt - r0) * t)) for t in (0.0, 0.22, 0.45, 0.70, 1.0)]
    out = []
    for k in range(N):
        a = ph + 2 * math.pi * k / N
        out += [(r, a - h) for r, h in fl] + [(r, a + h) for r, h in fl[::-1]]
    return out


def rnd(P, rad, n=3):
    """Скругление вершин открытой ломаной (r, x): rad = {номер вершины: радиус}."""
    out = []
    for i, p in enumerate(P):
        if i not in rad: out.append(p); continue
        b = Vector(p); u, v = (Vector(P[i - 1]) - b), (Vector(P[i + 1]) - b); t = min(rad[i], 0.45 * u.length, 0.45 * v.length)
        a, c = b + u.normalized() * t, b + v.normalized() * t
        out += [tuple((a * (1 - s) + b * s) * (1 - s) + (b * (1 - s) + c * s) * s) for s in [k / n for k in range(n + 1)]]
    return out


def gear(N, hand, ph, xr, xf, xb, c, body, nseg=96, cham=1.2):
    """Шестерня: hand +1 — правая, −1 — левая; ph — фаза в сечении xr; xf / xb — передний и задний торец венца; c = (y, z) ось, мм.
    body — ломаная (r, x) от переднего торца через ступицу и расточку к заднему торцу (первая точка на xf, последняя на xb)."""
    bm = bmesh.new(); cy, cz = c; tw = hand * math.tan(BETA) / rp(N); rt = rp(N) + HA
    V = lambda r, a, x: bm.verts.new((x / 1e3, -(cz + r * math.sin(a)) / 1e3, (cy + r * math.cos(a)) / 1e3))
    n = max(4, int(abs(xb - xf) / 6.0) + 1)
    xs = [xf, xf + cham] + [xf + cham + (xb - xf - 2 * cham) * k / n for k in range(1, n)] + [xb - cham, xb]
    L = [(x, section(N, ph + tw * (x - xr), rt - cham if x in (xf, xb) else None)) for x in xs]
    G = [[V(r, a, x) for r, a in s] for x, s in L]; m = len(G[0])
    for A, B in zip(G, G[1:]):
        for i in range(m): bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]))
    a0 = L[0][1][0][1]; T = [a0 + 2 * math.pi * k / nseg for k in range(nseg)]
    B = [[V(r, a, x) for a in T] for r, x in body]
    for A, D in zip(B, B[1:]):
        for i in range(nseg): bm.faces.new((A[i], A[(i + 1) % nseg], D[(i + 1) % nseg], D[i]))
    HW._zipper(bm, G[0], HW._unwrap(L[0][1]), B[0], HW._unwrap([(0, a) for a in T]))
    s = L[-1][1]; k = min(range(len(s)), key=lambda i: abs(math.remainder(s[i][1] - a0, 2 * math.pi)))
    ring = G[-1][k:] + G[-1][:k]; sr = s[k:] + s[:k]; d = 2 * math.pi * round((sr[0][1] - a0) / (2 * math.pi))
    HW._zipper(bm, ring, HW._unwrap([(r, a - d) for r, a in sr]), B[-1], HW._unwrap([(0, a) for a in T]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def ring_body(bore, xf, xb, rr, ch=1.0):
    """Тело простого кольца: торцы от венца до расточки с фасками."""
    d = 1 if xb > xf else -1
    return [(rr, xf), (bore + ch, xf), (bore, xf + d * ch), (bore, xb - d * ch), (bore + ch, xb), (rr, xb)]
