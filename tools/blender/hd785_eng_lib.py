"""Навесные узлы ДВС SAA12V140E-3 (HD785-7): общая библиотека мелких деталей, 22.12.2026.

Все размеры — миллиметры, оси двигателя (x вдоль коленвала назад, y вверх, z влево), перевод в Blender — hd785_frame._bl.
Чтение номеров Komatsu (docs/measure/eng_lib.md):
  болт 01010 / 01011 / 01018 / 01020 — шестигранник, 01435 / 01436 / 01437 — с фланцем, 01252 — под внутренний шестигранник:
  последние четыре цифры — диаметр и длина (01010-81025 = M10 × 25); у 01011 длина больше на 100 мм (01011-81070 = M10 × 170);
  шайба 01643-3ddtt — болт dd, толщина tt / 10 (01643-31032 = M10, 3,2 мм); гайка 01580 / 01584 / 01597-0ddhh — диаметр и высота;
  скоба 04434-5DDbb — под Ø DD, болт bb; прокладка скобы 07095-30tDD — внутренний Ø DD.
Резьбовые отверстия в уже построенных деталях двигателя эта библиотека не режет: заявка на каждое пишется в REQ
(деталь, точка, ось внутрь, радиус, глубина) и попадает в docs/measure/eng_requests.md.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_fastener as FST  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_ext_lib as X  # noqa: E402

ST, CI, AL, RB, CU, PL = 7850.0, 7200.0, 2700.0, 1200.0, 8900.0, 1300.0
REQ = []                                            # заявки на отверстия: dict(fig, host, p, a, r, depth, note)
TAP = {6: 2.5, 8: 3.4, 10: 4.25, 12: 5.1, 14: 6.0, 16: 7.0, 18: 7.75, 20: 8.75, 24: 10.5}
V = lambda *p: np.array(p if len(p) > 1 else p[0], float)
nrm = lambda a: V(a) / np.linalg.norm(V(a))
mv = lambda p: Vector((float(p[0]) / 1e3, float(p[1]) / 1e3, float(p[2]) / 1e3))        # мм → м (оси двигателя)
bl = lambda p: HF._bl(mv(p))
dv = lambda a: Vector((float(a[0]), float(a[1]), float(a[2])))
db = lambda a: HF._bl(dv(a)).normalized()
E3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T                              # столбцы: оси двигателя в осях Blender


def perp(a):
    a = nrm(a); q = V(1, 0, 0) if abs(a[0]) < 0.9 else V(0, 1, 0)
    return nrm(q - a * (q @ a))


def frame(a, u=None):
    """Правая тройка (u, v, a)."""
    a = nrm(a); u = perp(a) if u is None else nrm(V(u) - a * (V(u) @ a))
    return u, np.cross(a, u), a


def rot(v, a, deg):
    a = nrm(a); v = V(v); t = math.radians(deg)
    return v * math.cos(t) + np.cross(a, v) * math.sin(t) + a * (a @ v) * (1 - math.cos(t))


# ------------------------------------------------------------------ номера
def parse(pn):
    h, t = pn.split("-")[:2]; c = t[-4:]
    if h in ("01010", "01011", "01018", "01020"):
        return "hex", int(c[:2]), int(c[2:]) + (100 if h == "01011" else 0)
    if h in ("01435", "01436", "01437"):
        return "fl", int(c[:2]), int(c[2:])
    if h == "01252":
        return "sock", int(c[:2]), int(c[2:])
    if h in ("01580", "01582", "01597"):
        return "nut", int(c[:2]), int(c[2:])
    if h == "01584":
        return "fnut", int(c[:2]), int(c[2:])
    if h in ("01643", "01640"):
        return "washer", int(c[:2]), int(c[2:]) / 10.0
    raise ValueError(pn)


# ------------------------------------------------------------------ тела
def rev(bm, c, a, prof, seg=32, closed=True, u=None):
    """Тело вращения: профиль [(r, t)] мм вокруг оси через c вдоль a; closed — кольцо, иначе концы на оси (r = 0) стягиваются в точку."""
    u, v, a = frame(a, u); c = V(c); cs = [(math.cos(2 * math.pi * k / seg), math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    rings = []
    for r, t in prof:
        if r < 1e-6:
            rings.append([bm.verts.new(bl(c + a * t))])
        else:
            rings.append([bm.verts.new(bl(c + a * t + (u * p + v * q) * r)) for p, q in cs])
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            l = (k + 1) % seg
            if len(A) == 1 and len(B) == 1:
                continue
            f = (A[0], B[l], B[k]) if len(A) == 1 else (A[k], A[l], B[0]) if len(B) == 1 else (A[k], A[l], B[l], B[k])
            bm.faces.new(f)
    return bm


def cyl(bm, p, a, r, L, seg=32):
    return rev(bm, p, a, [(0, 0), (r, 0), (r, L), (0, L)], seg, False)


def torus(bm, c, a, R, r, seg=40, m=10):
    return rev(bm, c, a, [(R + r * math.cos(2 * math.pi * k / m), r * math.sin(2 * math.pi * k / m)) for k in range(m)], seg, True)


def vol(bm):
    return HF._volume(bm) * 1e9


def cut(bm, holes, seg=32, op="DIFFERENCE"):
    """Отверстия [(точка, ось внутрь, r, глубина[, r2, глубина2])] вычитаются из тела (EXACT); проверка: объём не должен упасть больше чем на
    сумму вырезов + 1 %."""
    if not holes:
        return bm
    k = bmesh.new(); s = 0.0
    for h in holes:
        p, a, r, L = V(h[0]), nrm(h[1]), h[2], h[3]
        rev(k, p - a * 1.0, a, [(0, 0), (r, 0), (r, L + 1.0), (0, L + 1.0)], seg, False, rot(perp(a), a, 3.7)); s += math.pi * r * r * L
    bmesh.ops.recalc_face_normals(k, faces=k.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    v0 = abs(vol(bm)); SD.bool_bm(bm, k, op); k.free(); v1 = abs(vol(bm))
    if op == "DIFFERENCE" and (v1 < v0 - s * 1.05 - 0.01 * v0 or v1 > v0):
        raise RuntimeError("булево испортило тело: %.0f -> %.0f мм³ (вырезы %.0f)" % (v0, v1, s))
    return bm


def boolean(bm, other, op="UNION"):
    bmesh.ops.recalc_face_normals(other, faces=other.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    v0, vo = abs(vol(bm)), abs(vol(other)); SD.bool_bm(bm, other, op); other.free(); v1 = abs(vol(bm))
    lo, hi = {"UNION": (max(v0, vo) * 0.995, (v0 + vo) * 1.005), "DIFFERENCE": (max(0.0, v0 - vo) * 0.99, v0 * 1.001), "INTERSECT": (0, min(v0, vo) * 1.01)}[op]
    if not lo <= v1 <= hi:
        raise RuntimeError("булево %s: %.0f, %.0f -> %.0f мм³" % (op, v0, vo, v1))
    return bm


def plate(bm, o, eu, ev, en, poly, t, holes=(), r=0.4):
    """Лист: контур poly [(u, v)] мм, отверстия [(u, v, r)] или списки точек, толщина t вдоль en от плоскости o."""
    hs = [X.circ(h[0] / 1e3, h[1] / 1e3, h[2] / 1e3, 28 if h[2] > 3 else 18) if not isinstance(h, list) else [(a / 1e3, b / 1e3) for a, b in h] for h in holes]
    X.plate(bm, mv(o), dv(nrm(eu)), dv(nrm(ev)), dv(nrm(en)), [(a / 1e3, b / 1e3) for a, b in poly], t / 1e3, hs, r / 1e3)
    return bm


def rpoly(pts, r, n=5):
    return [(a * 1e3, b * 1e3) for a, b in X.rpoly([(a / 1e3, b / 1e3) for a, b in pts], [q / 1e3 for q in r] if isinstance(r, (list, tuple)) else r / 1e3, n)]


def strip(bm, line, rad, w, t, o, ea, eb, ev, holes=(), ends=(0.0, 0.0), outline=None, r=0.4, n=5):
    """Гнутая полоса: линия гиба line [(a, b)] мм в плоскости (o; ea, eb), радиусы rad по внутренней для толщины стороне, ширина w вдоль ev
    (−w/2…w/2), толщина t — влево от хода линии. holes — [(s, v, r)] по развёртке (s от начала линии по длине с дугами);
    outline — контур развёртки [(s, v)] вместо прямоугольника; ends — радиусы скругления углов концов. Возвращает длину развёртки."""
    P = X.path2([(a / 1e3, b / 1e3) for a, b in line], [q / 1e3 for q in rad] if isinstance(rad, (list, tuple)) else rad / 1e3, n); S = P[-1][0] * 1e3
    if outline is None:
        outline = [(0, -w / 2), (S, -w / 2), (S, w / 2), (0, w / 2)]
        q = [max(ends[0], 1e-3), max(ends[1], 1e-3), max(ends[1], 1e-3), max(ends[0], 1e-3)]
        outline = rpoly(outline, q) if max(ends) > 0.01 else outline
    else:
        outline = outline(S) if callable(outline) else outline
    hs = [X.circ(h[0] / 1e3 if h[0] >= 0 else (S + h[0]) / 1e3, h[1] / 1e3, h[2] / 1e3, 24) for h in holes]
    o, ea, eb, ev = mv(o), dv(nrm(ea)), dv(nrm(eb)), dv(nrm(ev))
    X.bent(bm, [(a / 1e3, b / 1e3) for a, b in outline], hs, t / 1e3, P, lambda a, b, v: o + ea * a + eb * b + ev * v, r / 1e3)
    return S


def fillet(pts, R, da=12.0):
    """Ломаная с дугами радиуса R (число или список по вершинам); прямые не дробятся. Короткий участок — радиус уменьшается, предупреждение."""
    pts = [V(p) for p in pts]; n = len(pts); Rs = list(R) if isinstance(R, (list, tuple)) else [R] * (n - 2); T = []
    for i in range(1, n - 1):
        d1, d2 = nrm(pts[i - 1] - pts[i]), nrm(pts[i + 1] - pts[i]); ang = math.acos(max(-1, min(1, d1 @ d2)))
        T.append(0.0 if math.pi - ang < 1e-3 else Rs[i - 1] / math.tan(ang / 2))
    for i in range(1, n):                                                                          # сумма касательных на участке не длиннее участка
        L = np.linalg.norm(pts[i] - pts[i - 1]); a = T[i - 2] if i >= 2 else 0.0; b = T[i - 1] if i <= n - 2 else 0.0
        if a + b > L + 1e-6:
            k = L / (a + b) * 0.999; print("ГИБ: участок %d длиной %.1f мм короче касательных %.1f — радиус × %.2f" % (i, L, a + b, k))
            if i >= 2:
                T[i - 2] *= k
            if i <= n - 2:
                T[i - 1] *= k
    out = [pts[0]]
    for i in range(1, n - 1):
        b = pts[i]; d1, d2 = nrm(pts[i - 1] - b), nrm(pts[i + 1] - b); ang = math.acos(max(-1, min(1, d1 @ d2))); t = T[i - 1]
        if t < 1e-6:
            out.append(b); continue
        r = t * math.tan(ang / 2); c = b + nrm(d1 + d2) * (r / math.sin(ang / 2)); p0, p1 = b + d1 * t - c, b + d2 * t - c
        w = math.pi - ang; k = max(2, int(math.ceil(math.degrees(w) / da))); ax = nrm(np.cross(p0, p1))
        out += [c + rot(p0, ax, math.degrees(w) * j / k) for j in range(k + 1)]
    out.append(pts[-1]); res = [out[0]]
    for p in out[1:]:
        if np.linalg.norm(p - res[-1]) > 1e-3:
            res.append(p)
    return res


def pipe(bm, P, ro, ri=0.0, seg=20):
    """Трубка (ri > 0) или пруток вдоль точек P (после fillet), рамка без скручивания."""
    P = [V(p) for p in P]; n = len(P); sg = [nrm(P[i + 1] - P[i]) for i in range(n - 1)]
    tg = [sg[0]] + [nrm(sg[i - 1] + sg[i]) for i in range(1, n - 1)] + [sg[-1]]; u = perp(tg[0]); Ro, Ri = [], []
    cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
    for i in range(n):
        u = nrm(u - tg[i] * (u @ tg[i])); v = np.cross(tg[i], u)
        Ro.append([bm.verts.new(bl(P[i] + (u * c + v * s) * ro)) for c, s in cs])
        if ri > 0:
            Ri.append([bm.verts.new(bl(P[i] + (u * c + v * s) * ri)) for c, s in cs])
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg; bm.faces.new((Ro[i][j], Ro[i][k], Ro[i + 1][k], Ro[i + 1][j]))
            if ri > 0:
                bm.faces.new((Ri[i][j], Ri[i + 1][j], Ri[i + 1][k], Ri[i][k]))
    if ri > 0:
        for j in range(seg):
            k = (j + 1) % seg; bm.faces.new((Ro[0][j], Ri[0][j], Ri[0][k], Ro[0][k])); bm.faces.new((Ro[-1][j], Ro[-1][k], Ri[-1][k], Ri[-1][j]))
    else:
        bm.faces.new(Ro[0][::-1]); bm.faces.new(Ro[-1])
    return bm


def sdf(lo, hi, step, fn, O=(0, 0, 0), E=None):
    """Тело из поля расстояний fn(P) (мм) в местных осях (O; столбцы E в осях двигателя); сетка сдвинута, чтобы узлы не лежали на плоскостях."""
    E = np.eye(3) if E is None else np.array(E, float)
    G = SD.Grid(V(O) @ E3.T / 1e3, E3 @ E, (V(lo) - 0.0371) / 1e3, V(hi) / 1e3, step / 1e3)
    return G.mesh(fn(G.P * 1e3) / 1e3)


JB = {10: dict(ro=8.5, T=10.0, L=22.0, w=(5.2, 8.0, 1.2), g=7.0), 12: dict(ro=9.75, T=11.0, L=26.0, w=(6.2, 9.0, 1.5), g=8.0),
      14: dict(ro=11.0, T=13.0, L=30.0, w=(7.2, 10.5, 1.5), g=9.1), 16: dict(ro=13.0, T=15.0, L=34.0, w=(8.2, 12.5, 1.5), g=10.6),
      20: dict(ro=16.0, T=20.0, L=44.0, w=(10.3, 15.5, 2.0), g=13.0), 6: dict(ro=6.0, T=7.0, L=15.0, w=(3.2, 5.6, 1.0), g=4.6)}


def eye(bm, c, a, dr, d, ro, neck=7.0):
    """Ухо банджо под болт d на трубку радиуса ro, выходящую вдоль dr: кольцо с внутренней канавкой, горловина, гнездо трубки.
    Возвращает точку начала трубки (внутри гнезда)."""
    j = JB[d]; c, a, dr = V(c), nrm(a), nrm(dr); ri = d / 2 + 0.25; T = j["T"]; g = j["g"]; h = ro * 0.68 + 0.4; e = 0.5
    k = bmesh.new(); rev(k, c - a * T / 2, a, [(ri, 0), (j["ro"] - e, 0), (j["ro"], e), (j["ro"], T - e), (j["ro"] - e, T), (ri, T), (ri, T / 2 + h), (g, T / 2 + h),
                                              (g, T / 2 - h), (ri, T / 2 - h)], 36, True, rot(perp(a), a, 7.3))
    rn = min(ro + 1.8, T / 2 - e - 0.25); s0 = math.sqrt(j["ro"] ** 2 - rn ** 2) - 0.12
    m = bmesh.new(); rev(m, c, dr, [(0, s0), (rn, s0), (rn, j["ro"] + neck * 0.5), (ro + (rn - ro) * 0.6, j["ro"] + neck), (0, j["ro"] + neck)], 28, False, rot(perp(dr), dr, 5.1))
    boolean(k, m, "UNION"); cut(k, [(c + dr * (j["ro"] + neck + 0.5), -dr, ro + 0.02, j["ro"] + neck + 0.5 - g - 0.4)], 28)
    cut(k, [(c + dr * (g + 1.0), -dr, ro * 0.68, 2.2)], 20)
    me = bpy.data.meshes.new("eye"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return c + dr * (g + 0.5)


def ring_groove(prof):
    return prof


class K:
    """Построитель деталей одного рисунка каталога: имена «метка@номер@рисунок», масса — по объёму и плотности."""

    def __init__(s, coll, M, fig, pre=""):
        s.c, s.M, s.fig, s.pre = coll, X.mats(M), fig, pre; s.log = []

    def ob(s, tag, pn, bm, mat="steel", rho=ST, joint=None):
        o = HF._obj(s.c, s.M, "%s%s@%s@%s" % (s.pre, tag, pn, s.fig), bm, mat, rho, True)
        if joint:
            X.joint(o, **joint)
        return o

    # ---------------- крепёж
    def need(s, host, p, a, r, depth, note=""):
        REQ.append(dict(fig=s.fig, host=host, p=[round(float(q), 2) for q in p], a=[round(float(q), 4) for q in nrm(a)], r=r, depth=round(float(depth), 1), note=note))

    def washer(s, pn, p, a, ro=None):
        k, d, t = parse(pn); bm = bmesh.new(); FST.ring_washer(bm, mv(p), dv(nrm(a)), (d / 2 + 0.6) / 1e3, (ro or d) / 1e3, t / 1e3, conv=HF._bl)
        s.ob("washer", pn, bm, "zinc"); return t

    def bolt(s, pn, p, a, w=None, into=None, grip=0.0, spin=0.0, cap=None):
        """p — опорная плоскость под шайбой (шайбами) / фланцем, a — наружу. into — имя детали двигателя, в которую входит резьба; grip — расстояние
        от p до поверхности этой детали (мм): записывается заявка на резьбовое отверстие. Возвращает точку конца стержня."""
        kind, d, L = parse(pn); a = nrm(a); p = V(p); t = 0.0
        for q in ([w] if isinstance(w, str) else (w or [])):
            t += s.washer(q, p + a * t, a)
        b = p + a * t; bm = bmesh.new(); D = d / 1e3
        if kind == "hex":
            FST.bolt(bm, mv(b), dv(a), D, L / 1e3, conv=HF._bl)
        elif kind == "fl":
            f = 0.16 * d
            FST.ring_washer(bm, mv(b), dv(a), D / 2 + 1e-4, 1.1 * D, f / 1e3, conv=HF._bl); FST.bolt(bm, mv(b + a * f), dv(a), D * 0.96, (L + f) / 1e3, conv=HF._bl)
        else:
            sock_bolt(bm, b, a, d, L)
        s.ob("bolt", pn, bm, "zinc")
        if into:
            s.need(into, b - a * (t + grip), -a, TAP[d], L - t - grip + 3.0, "резьба M%d под %s" % (d, pn))
            s.log.append((pn, d, L - t - grip))
        return b - a * L

    def nut(s, pn, p, a, w=None):
        kind, d, h = parse(pn); a = nrm(a); p = V(p)
        for q in ([w] if isinstance(w, str) else (w or [])):
            p = p + a * s.washer(q, p, a)
        bm = bmesh.new()
        if kind == "fnut":
            f = 0.16 * d; FST.nut(bm, mv(p + a * f), dv(a), d / 1e3, (h - f) / 1e3, conv=HF._bl)
            FST.ring_washer(bm, mv(p), dv(a), (d / 2 + 0.35) / 1e3, 1.1 * d / 1e3, (f - 0.02) / 1e3, conv=HF._bl)
        else:
            FST.nut(bm, mv(p), dv(a), d / 1e3, h / 1e3, conv=HF._bl)
        s.ob("nut", pn, bm, "zinc"); return p + a * h

    def oring(s, pn, c, a, R, r, mat="rubber"):
        bm = bmesh.new(); torus(bm, c, a, R, r); return s.ob("oring", pn, bm, mat, RB)

    def spacer(s, pn, p, a, ri, ro, L, tag="spacer", mat="steel", rho=ST):
        c = min(0.6, 0.2 * (ro - ri)); bm = bmesh.new(); rev(bm, p, a, [(ri, 0), (ro - c, 0), (ro, c), (ro, L - c), (ro - c, L), (ri, L)], 36); return s.ob(tag, pn, bm, mat, rho)

    # ---------------- трубки
    def tube(s, tag, pn, pts, ro, ri, R, ends=(None, None), mat="steel", seg=20):
        """Трубка по ломаной pts с гибами R; ends — ухо банджо на конце: (центр, ось, d болта) или None. Одна деталь — один объект."""
        bm = bmesh.new(); pts = [V(p) for p in pts]
        for i, e in ((0, ends[0]), (-1, ends[1])):
            if e:
                c, a, d = V(e[0]), nrm(e[1]), e[2]; q = pts[1] if i == 0 and len(pts) > 1 else pts[-2]
                near = pts[0] if i == 0 else pts[-1]; dr = near - c
                if np.linalg.norm(dr) < 1e-6:
                    dr = q - c
                dr = nrm(dr - a * (dr @ a)); st = eye(bm, c, a, dr, d, ro)
                if np.linalg.norm(near - c) < 1e-6:
                    pts[i] = st
                else:
                    pts = [st] + pts if i == 0 else pts + [st]
        P = fillet(pts, R); pipe(bm, P, ro, ri, seg); s.ob(tag, pn, bm, mat); return P

    def banjo(s, pn, wpn, c, a, d, n=1, host=None, gap=0.0):
        """Болт-штуцер с шайбами: c — центр уха (или середина стопки n ушей), a — наружу (к головке). Каналы: осевой и поперечный."""
        j = JB[d]; ri, ro, tw = j["w"]; a = nrm(a); c = V(c); H = n * j["T"] + (n - 1) * tw
        z = -H / 2 - tw
        for i in range(n + 1):
            bm = bmesh.new(); FST.ring_washer(bm, mv(c + a * (z + i * (j["T"] + tw))), dv(a), ri / 1e3, ro / 1e3, tw / 1e3, conv=HF._bl); s.ob("seal_washer", wpn, bm, "bronze", CU)
        base = c + a * (H / 2 + tw); L = j["L"] + (n - 1) * (j["T"] + tw); bm = bmesh.new(); FST.bolt(bm, mv(base), dv(a), d / 1e3, L / 1e3, conv=HF._bl)
        q = perp(a); hol = [(base - a * L, a, d * 0.25, L - (j["T"] / 2 + tw) + 2.0)]
        for i in range(n):
            hol.append((c + a * (-H / 2 + j["T"] / 2 + i * (j["T"] + tw)) + q * d * 0.6, -q, d * 0.17, d * 1.2))
        for h in hol:
            cut(bm, [h], 16)
        s.ob("joint_bolt", pn, bm, "zinc")
        if host:
            s.need(host, c - a * (H / 2 + tw), -a, TAP[d], L - H - 2 * tw + 3.0, "резьба M%d под %s и канал" % (d, pn))
        return c - a * (H / 2 + tw)

    # ---------------- скобы, прокладки, хомуты-половинки
    def pclip(s, pn, c, t, n, e, cushion=None, w=None, th=1.6, D=None, bore=None):
        """Скоба 04434-5DDbb: c — ось трубки, t — вдоль трубки, n — от опоры наружу (нормаль полки), e — куда уходит полка. Полки сложены вдвое,
        нижняя лежит на опоре: опора на c − n·(D/2 + th). Возвращает (точка под головкой болта, точка опоры под болтом)."""
        q = pn.split("-")[1]; D = D or int(q[1:3]); d = bore or int(q[3:5]) if int(q[3:5]) < 20 else 10; w = w or (20.0 if d >= 10 else 16.0)
        t, n = nrm(t), nrm(n); e = nrm(V(e) - t * (V(e) @ t)); e = nrm(e - n * (e @ n)); R = D / 2.0; L = R + max(d * 1.15 + 1.0, 9.0); Le = L + d * 1.0
        line = [(Le, -R), (-R, -R), (-R, R), (R, R), (R, -R + 0.02), (Le, -R + 0.02)]; bm = bmesh.new()
        S = strip(bm, line, [R - 1e-3, R - 1e-3, R - 1e-3, th + 1.0], w, th, V(c), e, n, t if np.cross(e, n) @ t > 0 else -t, ends=(3.0, 3.0), n=8)
        cut(bm, [(V(c) + e * L + n * (-R + th + 3.0), -n, d / 2 + 0.5, 2 * th + 6.0)], 24)
        s.ob("clip", pn, bm, "zinc")
        if cushion:
            cp, cd = cushion; r0, r1 = cd / 2.0 + 0.02, R - 0.02; hw = w / 2 + 0.2; bm = bmesh.new()
            rev(bm, V(c), t, [(r0, -hw - 1.5), (r1 + 1.4, -hw - 1.5), (r1 + 1.4, -hw), (r1, -hw), (r1, hw), (r1 + 1.4, hw), (r1 + 1.4, hw + 1.5), (r0, hw + 1.5)], 36)
            s.ob("cushion", cp, bm, "rubber", RB)
        return V(c) + e * L + n * (-R + th + 0.02), V(c) + e * L - n * (R + th)

    def half(s, pn, c, t, n, r, offs=(0.0,), h=9.0, W=None, Lt=16.0, bolt=0.0, d=6, lip=0.8, mat="black", rho=PL, mid=None):
        """Половина хомута: c — середина между половинами на оси болта, t — вдоль трубок, n — от плоскости стыка внутрь этой половины;
        offs — смещения трубок от болта поперёк (вдоль u = n × t), r — радиус трубки; lip — зазор между половинами; отверстие d под болт."""
        t, n = nrm(t), nrm(n); u = np.cross(n, t); pr = []; W = W or (min(offs + (0.0,)) - r - 3.0, max(offs + (0.0,)) + r + 3.0); g = lip / 2
        pts = [(W[0], g)]
        for o in sorted(offs):
            a0 = math.asin(g / r); m = 10
            pts += [(o - (r + 0.02) * math.cos(a0 + (math.pi - 2 * a0) * k / m), (r + 0.02) * math.sin(a0 + (math.pi - 2 * a0) * k / m)) for k in range(m + 1)]
        pts += [(W[1], g), (W[1], h - 1.0), (W[1] - 1.0, h), (W[0] + 1.0, h), (W[0], h - 1.0)]
        bm = bmesh.new(); plate(bm, V(c) - t * Lt / 2, u, n, t, pts, Lt, r=0.0)
        cut(bm, [(V(c) + u * bolt - n * 0.5, n, d / 2 + 0.4, h + 2.0)], 20)
        return s.ob("clamp", pn, bm, mat, rho)


def sock_bolt(bm, b, a, d, L):
    """Винт с цилиндрической головкой под внутренний шестигранник (ISO 4762): головка Ø 1,5 d, высота d, гнездо S ≈ 0,8 d, глубина 0,5 d."""
    a = nrm(a); b = V(b); D = d / 1e3
    FST.stud(bm, mv(b - a * L), dv(a), D, (L - 0.02) / 1e3, conv=HF._bl)
    u, v, a = frame(a); n = 36; M = FST._Mesh(bm, HF._bl); R = 0.75 * d; f = 0.08 * d; rh = 0.4 * d / math.cos(math.pi / 6)
    pt = lambda r, h, w: mv(b + a * h + (u * math.cos(w) + v * math.sin(w)) * r)
    rg = [[M.v((j, i), pt(r, h, 2 * math.pi * i / n)) for i in range(n)] for j, (r, h) in enumerate(((R - 0.3, 0.0), (R, 0.3), (R, d - f), (R - f, d)))]
    for j in range(3):
        for i in range(n):
            k = (i + 1) % n; M.f(rg[j][i], rg[j][k], rg[j + 1][k], rg[j + 1][i])
    FST._end_cap(M, rg[0], mv(b), "hc", True)
    h0 = [M.v(("h0", i), pt(rh, d, math.pi * i / 3)) for i in range(6)]; h1 = [M.v(("h1", i), pt(rh, d * 0.5, math.pi * i / 3)) for i in range(6)]
    FST._bridge(M, rg[3], h0, False)
    for i in range(6):
        k = (i + 1) % 6; M.f(h0[i], h0[k], h1[k], h1[i])
    FST._end_cap(M, h1, mv(b + a * d * 0.5), "hb", False)


def write_req(path, title):
    """Заявки на отверстия — таблицей в конец docs/measure/eng_requests.md."""
    L = ["", "## %s" % title, "", "| рисунок | деталь двигателя | точка входа (x; y; z), мм | ось внутрь | r | глубина | что |", "|---|---|---|---|---|---|---|"]
    for q in REQ:
        L.append("| %s | %s | %s | %s | %.2f | %.1f | %s |" % (q["fig"], q["host"], "; ".join("%.1f" % c for c in q["p"]), "; ".join("%.3f" % c for c in q["a"]), q["r"], q["depth"], q["note"]))
    open(path, "a", encoding="utf-8").write("\n".join(L) + "\n")
