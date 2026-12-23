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
import json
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
        return "fl", int(c[:2]), int(c[2:]) + (100 if h == "01436" else 0)            # 01436-010LL: 100 + LL (рис. 67, 71); 01437-012LL — просто LL (рис. 66: 45, 80)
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); v0 = abs(vol(bm)); src = bm.copy(); n0 = open_edges(bm)
    for t, ph in enumerate((3.7, 11.3, 18.1, 24.7, 31.9, 40.3)):                              # вырожденное касание рёбер лечится поворотом граней резца
        k = bmesh.new(); s = 0.0
        for h in holes:
            p, a, r, L = V(h[0]), nrm(h[1]), h[2] * (1.0 + 2e-4 * t), h[3]
            rev(k, p - a * 1.0, a, [(0, 0), (r, 0), (r, L + 1.0), (0, L + 1.0)], seg, False, rot(perp(a), a, ph)); s += math.pi * r * r * L
        bmesh.ops.recalc_face_normals(k, faces=k.faces[:])
        if t:
            _reset(bm, src)
        SD.bool_bm(bm, k, op); k.free(); v1 = abs(vol(bm))
        bad = op == "DIFFERENCE" and (v1 < v0 - s * 1.05 - 0.01 * v0 or v1 > v0)
        if not bad and open_edges(bm) <= n0:
            src.free(); return bm
    src.free()
    raise RuntimeError("булево не дало замкнутого тела: %.0f -> %.0f мм³ (вырезы %.0f), открытых рёбер %d" % (v0, v1, s, open_edges(bm)))


def open_edges(bm):
    """Число незамкнутых рёбер; перед счётом убираются осколки EXACT-булева (совпавшие до 0,3 мкм вершины, вырожденные грани)."""
    n = sum(not e.is_manifold for e in bm.edges)
    for d in (3e-7, 1e-6, 3e-6):
        if not n:
            break
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d); bmesh.ops.dissolve_degenerate(bm, dist=d, edges=bm.edges[:])
        for e in [e for e in bm.edges if not e.link_faces]:
            bm.edges.remove(e)
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        n = sum(not e.is_manifold for e in bm.edges)
    return n


def _reset(bm, src):
    me = bpy.data.meshes.new("src"); src.to_mesh(me); bm.clear(); bm.from_mesh(me); bpy.data.meshes.remove(me)


def boolean(bm, other, op="UNION"):
    bmesh.ops.recalc_face_normals(other, faces=other.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    v0, vo = abs(vol(bm)), abs(vol(other)); SD.bool_bm(bm, other, op); other.free(); v1 = abs(vol(bm))
    lo, hi = {"UNION": (max(v0, vo) * 0.995, (v0 + vo) * 1.005), "DIFFERENCE": (max(0.0, v0 - vo) * 0.99, v0 * 1.001), "INTERSECT": (0, min(v0, vo) * 1.01)}[op]
    if not lo <= v1 <= hi:
        raise RuntimeError("булево %s: %.0f, %.0f -> %.0f мм³" % (op, v0, vo, v1))
    return bm


def cut_rev(bm, c, a, prof, seg=48, closed=True, op="DIFFERENCE", tries=8):
    """Булево с телом вращения: если остаются незамкнутые рёбра — повтор с другим поворотом граней тела (совпадения с рёбрами заготовки)."""
    src = bm.copy(); u0 = perp(a)
    for i in range(tries):
        o = bmesh.new(); rev(o, c, a, prof, seg, closed, rot(u0, a, 360.0 / seg * i * 0.137)); boolean(bm, o, op)
        if open_edges(bm) == 0:
            src.free(); return bm
        _reset(bm, src)
    raise RuntimeError("cut_rev: незамкнутые рёбра после %d попыток" % tries)


def slice_(bm, p, n):
    """Срез плоскостью (точка p, мм; нормаль n): остаётся сторона +n, срез закрывается (кольцевое сечение — с отверстием)."""
    g = list(bm.verts) + list(bm.edges) + list(bm.faces); bmesh.ops.bisect_plane(bm, geom=g, dist=1e-7, plane_co=bl(p), plane_no=db(n), clear_inner=True)
    e = [q for q in bm.edges if q.is_boundary]; bmesh.ops.triangle_fill(bm, use_beauty=True, edges=e); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return bm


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


def flex(P, pins=(), lam=32.0, step=2.0, hold=9.0, ends=8.0, rmin=0.0, dmax=14.0):
    """Естественная линия кабеля: из линии P (после fillet) — кривая наименьшего изгиба. Держат её только концы (ends мм по касательной) и скобы pins (точка или
    (точка, направление), ± hold мм), между ними линия мягко притянута к P: lam — длина, на которой сглаживается угол. Там, где радиус меньше rmin, притяжение к P
    ослабляется, пока линия не выпрямится (но не дальше dmax от P). Замечание заказчика 23.12.2026: кабели не должны быть угловатыми."""
    P = [V(p) for p in P]; d = np.concatenate([[0.0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])]); n = max(8, int(round(d[-1] / step))); T = np.linspace(0, d[-1], n + 1); h = d[-1] / n
    A = np.array(P); X = np.stack([np.interp(T, d, A[:, k]) for k in range(3)], 1); X0 = X.copy(); w = np.ones(n + 1); fix = (T < ends) | (T > d[-1] - ends); w[fix] = 1e4
    for q in pins:
        c, t = (V(q[0]), V(q[1])) if isinstance(q, tuple) else (V(q), None); r = np.linalg.norm(X0 - c, axis=1); i = int(r.argmin())
        if r[i] > 10.0 or T[i] < ends + 4.0 or T[i] > d[-1] - ends - 4.0: continue
        z = min([hold] + [0.16 * float(np.linalg.norm(V(o[0] if isinstance(o, tuple) else o) - c)) for o in pins if 1.0 < np.linalg.norm(V(o[0] if isinstance(o, tuple) else o) - c) < 3 * hold])   # соседняя скоба рядом — короче прямой участок
        m = (np.abs(T - T[i]) < z) & ~fix; g = X0[min(i + 3, n)] - X0[max(i - 3, 0)]
        if t is not None and abs(nrm(t) @ nrm(g)) > 0.5: t = nrm(t) * (1.0 if t @ g > 0 else -1.0); X[m] = c + t * (T[m] - T[i])[:, None]
        w[m] = 1e4; fix |= m
    D = np.zeros((n - 1, n + 1)); j = np.arange(n - 1); D[j, j] = 1; D[j, j + 1] = -2; D[j, j + 2] = 1; B = (lam / h) ** 4 * (D.T @ D)
    for _ in range(40 if rmin else 1):
        Y = np.linalg.solve(B + np.diag(w), w[:, None] * X); a, b = Y[1:-1] - Y[:-2], Y[2:] - Y[1:-1]; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        r = 0.5 * (la + lb) / np.maximum(np.arccos(np.clip((a * b).sum(1) / (la * lb), -1, 1)), 1e-6); bad = np.zeros(n + 1, bool); bad[1:-1] = r < rmin
        if not bad.any(): break
        k = max(2, int(rmin / h)); bad = np.convolve(bad, np.ones(2 * k + 1), "same") > 0; bad &= ~fix & (np.linalg.norm(Y - X0, axis=1) < dmax); w[bad] *= 0.6
        if not bad.any(): break
    Y[0], Y[-1] = X0[0], X0[-1]
    if rmin and bend(Y)[0] < rmin: Y[fix] = X[fix]; Y = rod(Y, X0, fix, rmin)
    return [V(y) for y in Y]


def rod(Y, X0, fix, rmin, dead=5.0, kt=2e-4, kh=4.0, it=400):
    """Кабель как упругий стержень: наименьшая энергия изгиба ∫κ²ds при радиусе не меньше rmin; длина свободна (в тесном повороте линия выходит петлёй наружу), точки fix
    стоят, от исходной трассы X0 линию удерживает слабая пружина за зоной dead мм."""
    from scipy.optimize import minimize
    Y = np.array(Y, float); X0 = np.array(X0, float); mv_ = ~np.array(fix); sh = (int(mv_.sum()), 3)

    def f(v):
        x = Y.copy(); x[mv_] = v.reshape(sh); u = x[1:] - x[:-1]; l = np.maximum(np.linalg.norm(u, axis=1), 1e-6); t = u / l[:, None]; lm = 0.5 * (l[:-1] + l[1:]); c = (t[:-1] * t[1:]).sum(1); b = 2 * (1 - c)
        q = b / lm ** 2 * rmin ** 2; ex = np.maximum(q - 1.0, 0.0); ls = l.mean(); E = rmin * (b / lm).sum() + kh * (lm * ex ** 2).sum()
        dq = 2 * kh * lm * ex; dc = -2 * rmin / lm - dq * 2 / lm ** 2 * rmin ** 2; dlm = -rmin * b / lm ** 2 + kh * ex ** 2 - dq * 2 * q / lm
        gt = np.zeros_like(t); gt[:-1] += dc[:, None] * t[1:]; gt[1:] += dc[:, None] * t[:-1]; gl = np.zeros_like(l); gl[:-1] += 0.5 * dlm; gl[1:] += 0.5 * dlm
        dl = l[1:] - l[:-1]; E += 2.0 * (dl ** 2).sum() / ls; gl[1:] += 4.0 * dl / ls; gl[:-1] -= 4.0 * dl / ls
        gu = (gt - (gt * t).sum(1)[:, None] * t) / l[:, None] + gl[:, None] * t; g = np.zeros_like(x); g[1:] += gu; g[:-1] -= gu
        w = x - X0; r = np.linalg.norm(w, axis=1); e = np.maximum(r - dead, 0.0); E += kt * ls * (e ** 2).sum() * 10; g += (kt * ls * 20 * e / np.maximum(r, 1e-9))[:, None] * w
        return E, g[mv_].ravel()

    m = minimize(f, Y[mv_].ravel(), jac=True, method="L-BFGS-B", options=dict(maxiter=it, maxcor=20)); Y[mv_] = m.x.reshape(sh); return Y


def shift(G, moves, s=26.0, pins=()):
    """Плавный отвод линии от соседа: moves = [(место, вектор мм)], влияние убывает на длине s; у скоб pins и на концах линия остаётся на месте.
    Места и векторы — из проверки касаний tools/blender/qa/cable_push.py."""
    A = np.array(G, float); D = np.zeros_like(A); H = np.ones(len(A))
    for c, v in moves:
        D += np.exp(-((A - V(c)) ** 2).sum(1) / s ** 2)[:, None] * V(v)
    for c in [q[0] if isinstance(q, tuple) and len(q) == 2 else q for q in pins]:
        r2 = ((A - V(c)) ** 2).sum(1)
        if r2.min() < 36.0: H *= 1 - np.exp(-r2 / 100.0)
    for c in (A[0], A[-1]): H *= 1 - np.exp(-((A - c) ** 2).sum(1) / 64.0)
    return [V(p) for p in A + D * H[:, None]]


def moves(key, path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cable_moves.json")):
    """Отводы кабелей узла key (hs_, hm_, …), записанные cable_push.py."""
    return [(c, v) for c, v in json.load(open(path)).get(key, [])] if os.path.exists(path) else []


LINES, _DUMP = {}, []


def lay(key, G, r, pins=()):
    """Готовая линия кабеля узла key с учётом соседей: равновесие упругой линии с зазором до деталей (tools/hd785_dev/engine/cable_relax.py → data/cable_lines.json).
    Линия узнаётся по радиусу и концам (± 14 мм); если конец ветви с тех пор сдвинулся вместе со стволом, он подтягивается плавно. CABLE_DUMP=<файл> — записать исходные линии."""
    P = [V(q[0] if isinstance(q, tuple) and len(q) == 2 else q) for q in pins]; A = np.array(G, float); f = os.environ.get("CABLE_DUMP")
    if f: _DUMP.append(dict(key=key, r=float(r), G=A.round(2).tolist(), pins=np.array(P).round(2).tolist())); json.dump(_DUMP, open(f, "w"))
    if not LINES: p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cable_lines.json"); LINES.update(json.load(open(p)) if os.path.exists(p) else {"": []})
    if os.environ.get("CABLE_RAW"): return G
    c = [(max(np.linalg.norm(A[0] - q["a"]), np.linalg.norm(A[-1] - q["b"])), q) for q in LINES.get(key, []) if abs(q["r"] - r) < 0.05]; d, q = min(c, key=lambda t: t[0]) if c else (99.0, None)
    if d > 14.0: return G
    X = np.array(q["X"], float); t = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); X += np.exp(-t / 25.0)[:, None] * (A[0] - X[0]); X += np.exp(-(t[-1] - t) / 25.0)[:, None] * (A[-1] - X[-1]); X[0], X[-1] = A[0], A[-1]; return [V(p) for p in X]


def off(G, P):
    """Наибольшее удаление линии G от ломаной P."""
    A = np.array(P, float); a, u = A[:-1], A[1:] - A[:-1]; l = np.maximum((u * u).sum(1), 1e-9)
    return max(float(np.linalg.norm(a + u * np.clip(((g - a) * u).sum(1) / l, 0, 1)[:, None] - g, axis=1).min()) for g in np.array(G, float)[::3])


def bend(P):
    """Наименьший радиус изгиба линии и его место."""
    A = np.array(P); a, b = A[1:-1] - A[:-2], A[2:] - A[1:-1]; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1); c = np.clip((a * b).sum(1) / (la * lb), -1, 1); t = np.arccos(c); r = 0.5 * (la + lb) / np.maximum(t, 1e-6); i = int(r.argmin())
    return float(r[i]), A[i + 1]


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
    return G.mesh_fn(fn, 1e3)                                       # поле считается блоками только у поверхности (без полного массива точек)


def fcyl(P, p, a, r, h0, h1):
    """Поле цилиндра радиуса r вдоль оси a через точку p от h0 до h1 (мм) — для расточек в литых деталях (вычитать в поле, не булевым)."""
    q = P - V(p); a = nrm(a); t = q @ a; return np.maximum(np.linalg.norm(q - t[:, None] * a, axis=1) - r, np.maximum(h0 - t, t - h1))


def fsub(P, d, holes):
    """Вычесть из поля d отверстия [(точка, ось внутрь, r, глубина)]; точки и оси — в системе поля."""
    for p, a, r, L in holes:
        d = np.maximum(d, -fcyl(P, p, a, r, -3.0, L))
    return d


JB = {10: dict(ro=8.5, T=10.0, L=22.0, w=(5.2, 8.0, 1.2), g=7.0), 12: dict(ro=9.75, T=11.0, L=26.0, w=(6.2, 9.0, 1.5), g=8.0),
      14: dict(ro=11.0, T=13.0, L=30.0, w=(7.2, 10.5, 1.5), g=9.1), 16: dict(ro=13.0, T=15.0, L=34.0, w=(8.2, 12.5, 1.5), g=10.6),
      8: dict(ro=9.0, T=11.0, L=22.4, w=(4.3, 8.8, 1.2), g=6.3), 20: dict(ro=16.0, T=20.0, L=44.0, w=(10.3, 15.5, 2.0), g=13.0), 6: dict(ro=6.0, T=7.0, L=15.0, w=(3.2, 5.6, 1.0), g=4.6)}


def eye(bm, c, a, dr, d, ro, neck=7.0):
    """Ухо банджо под болт d на трубку радиуса ro, выходящую вдоль dr (или на несколько трубок — список направлений): кольцо с внутренней канавкой,
    горловины, гнёзда трубок. Возвращает точку начала трубки внутри гнезда (или список)."""
    many = isinstance(dr, (list, tuple)) and not np.isscalar(dr[0]); D = [nrm(q) for q in (dr if many else [dr])]
    j = JB[d]; c, a = V(c), nrm(a); ri = d / 2 + 0.25; T = j["T"]; g = j["g"]; h = ro * 0.68 + 0.4; e = 0.5
    k = bmesh.new(); rev(k, c - a * T / 2, a, [(ri, 0), (j["ro"] - e, 0), (j["ro"], e), (j["ro"], T - e), (j["ro"] - e, T), (ri, T), (ri, T / 2 + h), (g, T / 2 + h),
                                              (g, T / 2 - h), (ri, T / 2 - h)], 36, True, rot(perp(a), a, 7.3))
    rn = min(ro + 1.8, T / 2 - e - 0.25); s0 = math.sqrt(j["ro"] ** 2 - rn ** 2) - 0.12
    for q in D:
        src = k.copy()
        for t, ph in enumerate((5.1, 9.7, 13.3, 2.3, 7.9)):
            if t:
                _reset(k, src)
            m = bmesh.new(); rev(m, c, q, [(0, s0), (rn, s0), (rn, j["ro"] + neck * 0.5), (ro + (rn - ro) * 0.6, j["ro"] + neck), (0, j["ro"] + neck)], 28, False, rot(perp(q), q, ph))
            boolean(k, m, "UNION")
            if not open_edges(k):
                break
        src.free()
    for q in D:
        cut(k, [(c + q * (j["ro"] + neck + 0.5), -q, ro + 0.02, j["ro"] + neck + 0.5 - g - 0.4)], 28); cut(k, [(c + q * (g + 1.0), -q, ro * 0.68, 2.2)], 20)
    me = bpy.data.meshes.new("eye"); k.to_mesh(me); k.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    st = [c + q * (g + 0.5) for q in D]
    return st if many else st[0]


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
    def need(s, host, p, a, r, depth, note="", boss=None):
        """boss = (радиус, глубина): сначала прилив-цилиндр от точки p внутрь на глубину, затем отверстие (hd785_eng_req.apply)."""
        q = dict(fig=s.fig, host=host, p=[round(float(q), 2) for q in p], a=[round(float(q), 4) for q in nrm(a)], r=r, depth=round(float(depth), 1), note=note)
        if boss:
            q["boss"] = [float(b) for b in boss]
        REQ.append(q)

    def shift(s, host, near, vec, note=""):
        """Сдвиг уже построенной детали: host — часть имени, near — точка рядом с её серединой, vec — на сколько (мм)."""
        REQ.append(dict(fig=s.fig, host=host, p=[round(float(q), 2) for q in near], a=[0.0, 0.0, 0.0], r=0.0, depth=0.0, note=note, move=[round(float(q), 3) for q in vec]))

    def washer(s, pn, p, a, ro=None):
        k, d, t = parse(pn); bm = bmesh.new(); FST.ring_washer(bm, mv(p), dv(nrm(a)), (d / 2 + 0.6) / 1e3, (ro or d) / 1e3, t / 1e3, conv=HF._bl)
        s.ob("washer", pn, bm, "zinc"); return t

    def bolt(s, pn, p, a, w=None, into=None, grip=0.0, spin=0.0, cap=None, boss=None):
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
            s.need(into, b - a * (t + grip), -a, TAP[d], L - t - grip + 3.0, "резьба M%d под %s" % (d, pn), boss)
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

    def banjo(s, pn, wpn, c, a, d, n=1, host=None, gap=0.0, T=None):
        """Болт-штуцер с шайбами: c — центр уха (или середина стопки n ушей), a — наружу (к головке). Каналы: осевой и поперечный."""
        j = dict(JB[d]); j.update(dict(T=T, L=JB[d]["L"] + T - JB[d]["T"]) if T else {}); ri, ro, tw = j["w"]; a = nrm(a); c = V(c); H = n * j["T"] + (n - 1) * tw
        z = -H / 2 - tw
        for i in range(n + 1):
            bm = bmesh.new(); FST.ring_washer(bm, mv(c + a * (z + i * (j["T"] + tw))), dv(a), ri / 1e3, ro / 1e3, tw / 1e3, conv=HF._bl); s.ob("seal_washer", wpn, bm, "bronze", CU)
        base = c + a * (H / 2 + tw); L = j["L"] + (n - 1) * (j["T"] + tw); D = d / 1e3
        # головка; гладкий стержень внутри ушей с осевым каналом и поперечными отверстиями; полый резьбовой конец (канал — без булева по виткам)
        Ls = H + 2 * tw + 0.6; rs, rb = d * 0.45, d * 0.25; bm = bmesh.new(); dp = tw + j["T"] / 2 - d * 0.2          # канал не доходит до головки
        rev(bm, base - a * Ls, a, [(rb, 0), (rs, 0), (rs, Ls - 0.01), (0, Ls - 0.01), (0, Ls - dp), (rb, Ls - dp)], 28, False)
        for f_ in [e for e in bm.edges if e.is_boundary][:1]:                                  # замкнуть кольцо у нижнего торца стержня
            bmesh.ops.bridge_loops(bm, edges=[e for e in bm.edges if e.is_boundary])
        q = perp(a); cut(bm, [(c + a * (-H / 2 + j["T"] / 2 + i * (j["T"] + tw)) + q * d * 0.6, -q, d * 0.17, d * 1.2) for i in range(n)], 14)
        FST.hex_body(bm, mv(base), dv(a), D, 0.7 * D, conv=HF._bl)
        FST.threaded_sleeve(bm, mv(base - a * L), dv(a), (L - Ls - 0.02) / 1e3, D, FST.pitch(D), rb / 1e3, external=True, n=24, conv=HF._bl)
        s.ob("joint_bolt", pn, bm, "zinc")
        if host:
            s.need(host, c - a * (H / 2 + tw), -a, TAP[d], L - H - 2 * tw + 3.0, "резьба M%d под %s и канал" % (d, pn))
        return c - a * (H / 2 + tw)

    # ---------------- скобы, прокладки, хомуты-половинки
    def pclip(s, pn, c, t, n, e, cushion=None, w=None, th=1.6, D=None, bore=None, tail=None):
        """Скоба 04434-5DDbb: c — ось трубки, t — вдоль трубки, n — от опоры наружу (нормаль полки), e — куда уходит полка. Полки сложены вдвое,
        нижняя лежит на опоре: опора на c − n·(D/2 + th). Возвращает (точка под головкой болта, точка опоры под болтом)."""
        q = pn.split("-")[1]; D = D or int(q[1:3]); d = bore or int(q[3:5]) if int(q[3:5]) < 20 else 10; w = w or (20.0 if d >= 10 else 16.0)
        t, n = nrm(t), nrm(n); e = nrm(V(e) - t * (V(e) @ t)); e = nrm(e - n * (e @ n)); R = D / 2.0; L = R + max(d * 1.15 + 1.0, 9.0); Le = L + (tail or d * 1.0)
        line = [(Le, -R), (-R, -R), (-R, R), (R, R), (R, -R + 0.02), (Le, -R + 0.02)]; bm = bmesh.new()
        S = strip(bm, line, [R - 1e-3, R - 1e-3, R - 1e-3, th + 1.0], w, th, V(c), e, n, t if np.cross(e, n) @ t > 0 else -t, ends=(3.0, 3.0), n=8)
        cut(bm, [(V(c) + e * L + n * (-R + th + 3.0), -n, d / 2 + 0.5, 2 * th + 6.0)], 24)
        s.ob("clip", pn, bm, "zinc")
        if cushion:
            cp, cd = cushion; r0, r1 = cd / 2.0 + 0.02, R - 0.02; hw = w / 2 + 0.2; bm = bmesh.new()
            rev(bm, V(c), t, [(r0, -hw - 1.5), (r1 + 1.4, -hw - 1.5), (r1 + 1.4, -hw), (r1, -hw), (r1, hw), (r1 + 1.4, hw), (r1 + 1.4, hw + 1.5), (r0, hw + 1.5)], 36)
            s.ob("cushion", cp, bm, "rubber", RB)
        return V(c) + e * L + n * (-R + th + 0.02), V(c) + e * L - n * (R + th)

    def half(s, pn, c, t, n, r, offs=(0.0,), h=9.0, W=None, Lt=16.0, bolt=0.0, d=6, lip=0.8, mat="black", rho=PL, mid=None, nuts=False):
        """Половина хомута: c — середина между половинами на оси болта, t — вдоль трубок, n — от плоскости стыка внутрь этой половины;
        offs — смещения трубок от болта поперёк (вдоль u = n × t), r — радиус трубки; lip — зазор между половинами; отверстие d под болт
        (bolt — смещение болта или несколько); nuts — гайки, залитые в половину снаружи (в каталоге отдельно не показаны — ОЦЕНКА)."""
        t, n = nrm(t), nrm(n); u = np.cross(n, t); bs = bolt if isinstance(bolt, (tuple, list)) else (bolt,); W = W or (min(offs + (0.0,)) - r - 3.0, max(offs + (0.0,)) + r + 3.0); g = lip / 2
        pts = [(W[0], g)]
        for o in sorted(offs):
            a0 = math.asin(g / r); m = 10
            pts += [(o - (r + 0.02) * math.cos(a0 + (math.pi - 2 * a0) * k / m), (r + 0.02) * math.sin(a0 + (math.pi - 2 * a0) * k / m)) for k in range(m + 1)]
        pts += [(W[1], g), (W[1], h - 1.0), (W[1] - 1.0, h), (W[0] + 1.0, h), (W[0], h - 1.0)]
        bm = bmesh.new(); plate(bm, V(c) - t * Lt / 2, u, n, t, pts, Lt, r=0.0)
        cut(bm, [(V(c) + u * b - n * 0.5, n, d / 2 + 0.4, h + 2.0) for b in bs], 20)
        if nuts:
            for b in bs:
                FST.nut(bm, mv(V(c) + u * b + n * (h + 0.02)), dv(n), d / 1e3, 0.8 * d / 1e3, conv=HF._bl)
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


def drop(coll, *pats):
    """Убрать из коллекции детали прежних построек, которые этот узел заменяет: каждая строка pats — части имени через «|» (все должны входить)."""
    n = 0
    for o in list(coll.objects):
        if any(all(q in o.name for q in p.split("|")) for p in pats):
            bpy.data.objects.remove(o, do_unlink=True); n += 1
    purge(); return n


def plug(k, pn, opn, p, a, d=16, L=11.0, mat="zinc"):
    """Резьбовая пробка с шестигранной головкой и буртом, кольцо в фаске гнезда (6215-81-9510 и подобные): p — плоскость под буртом, a — наружу."""
    a = nrm(a); p = V(p); bm = bmesh.new(); R = 0.75 * d; FST.stud(bm, mv(p - a * L), dv(a), d / 1e3, (L - 0.02) / 1e3, conv=HF._bl)
    rev(bm, p, a, [(0, 0), (R - 0.4, 0), (R, 0.4), (R, 2.6), (R - 0.4, 3.0), (0, 3.0)], 40, False); FST.hex_body(bm, mv(p + a * 3.02), dv(a), d / 1.5e3, 0.5 * d / 1e3, conv=HF._bl)
    k.ob("plug", pn, bm, mat); k.oring(opn, p - a * 1.0, a, d / 2 + 1.05, 0.95)


def purge():
    """Убрать сетки без пользователей (остаются после булевых операций): вызывать между шагами длинной сборки — память машины общая."""
    k = [m for m in bpy.data.meshes if m.users == 0]
    for m in k:
        bpy.data.meshes.remove(m)
    return len(k)


def write_req(path, title):
    """Заявки на отверстия — таблицей в конец docs/measure/eng_requests.md."""
    L = ["", "## %s" % title, "", "| рисунок | деталь двигателя | точка входа (x; y; z), мм | ось внутрь | r | глубина | что |", "|---|---|---|---|---|---|---|"]
    for q in REQ:
        if "move" in q:
            L.append("| %s | %s | %s | сдвиг %s | — | — | %s |" % (q["fig"], q["host"], "; ".join("%.1f" % c for c in q["p"]), "; ".join("%.2f" % c for c in q["move"]), q["note"])); continue
        L.append("| %s | %s | %s | %s | %.2f | %.1f | %s |" % (q["fig"], q["host"], "; ".join("%.1f" % c for c in q["p"]), "; ".join("%.3f" % c for c in q["a"]), q["r"], q["depth"], q["note"] + (" + прилив Ø%.0f × %.0f" % (2 * q["boss"][0], q["boss"][1]) if "boss" in q else "")))
    open(path, "a", encoding="utf-8").write("\n".join(L) + "\n")
