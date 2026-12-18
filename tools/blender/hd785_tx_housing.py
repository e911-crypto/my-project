"""Наружные корпуса гидротрансформатора и КПП HD785-7 по видам Shop Manual (версия 2).

Таблица размеров и источники: docs/measure/tc_transmission_unit.md (строки таблицы указаны в комментариях как «т.N»).
Чертежи: 9JB03529 (КПП: виды Y, K, Z, сзади; SRU05908-00 стр. 22), 9JB03517 (ГТР: спереди, сбоку, сзади; стр. 12),
9JY03181 (место на машине; стр. 6). Все размеры — ОЦЕНКА по чертежам без размеров (масштаб — по таблице, ±8…10 %).

Система координат узла (как модуль двигателя / hd785_transmission.py): X = u — назад вдоль оси от переднего торца корпуса КПП,
Y = v — вверх от оси, Z = w — влево. Перевод в машину — add_power (сцена) / hd785_transmission.T_UNIT.

Тела строятся «профилем по ступеням»: каждая ступень — участок u0…u1 с наружным контуром (объединение многоугольников,
звёздное относительно оси) и круглой полостью r_in. Соседние ступени сшиваются по общим углам вершин, поэтому каждое
тело — одна замкнутая сетка без внутренних граней (род = числу сквозных каналов).
"""
import math

import bmesh
from mathutils import Vector

from mlib import B

STEEL = 7850.0
CAST = 7200.0                  # чугун/литая сталь корпусов (ОЦЕНКА: материал корпусов в мануале не указан)
RUBBER = 1150.0


# ------------------------------------------------------------------ геометрия контуров (v, w)
def circle(cv, cw, r, n=48):
    return [(cv + r * math.cos(2 * math.pi * i / n), cw + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def box(v0, v1, w0, w1):
    return [(v0, w0), (v0, w1), (v1, w1), (v1, w0)]


def hull(pts):
    """Выпуклая оболочка точек (v, w) — монотонная цепь."""
    P = sorted(set((round(a, 9), round(b, 9)) for a, b in pts))
    if len(P) < 3:
        return P

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def hull_circles(cs, n=40):
    pts = []
    for (cv, cw, r) in cs:
        pts += circle(cv, cw, r, n)
    return hull(pts)


def _inside(poly, p):
    c = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > p[0]:
                c = not c
    return c


def _intervals(poly, th):
    """Отрезки луча из начала координат (направление th от +v к +w), лежащие внутри многоугольника."""
    d = (math.cos(th), math.sin(th))
    ts = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        e = (b[0] - a[0], b[1] - a[1])
        den = d[0] * (-e[1]) - d[1] * (-e[0])
        if abs(den) < 1e-14:
            continue
        rx, ry = a[0], a[1]
        t = (rx * (-e[1]) - ry * (-e[0])) / den
        s = (d[0] * ry - d[1] * rx) / den
        if t > 1e-12 and -1e-12 <= s <= 1 + 1e-12:
            ts.append(t)
    ts.sort()
    out = []
    k = 0
    if _inside(poly, (1e-9, 1e-9)):
        if ts:
            out.append((0.0, ts[0]))
            k = 1
    while k + 1 < len(ts):
        out.append((ts[k], ts[k + 1]))
        k += 2
    return out


def profile(pieces, n=120):
    """Контур ступени: (углы вершин, функция радиуса). pieces — многоугольники; объединение должно содержать ось
    и быть звёздным относительно неё."""
    angs = [2 * math.pi * i / n for i in range(n)]
    for poly in pieces:
        for (v, w) in poly:
            angs.append(math.atan2(w, v) % (2 * math.pi))

    def rad(th):
        iv = []
        for poly in pieces:
            iv += _intervals(poly, th)
        r = 0.0
        for _ in range(4):
            for (t0, t1) in iv:
                if t0 <= r + 1e-7:
                    r = max(r, t1)
        return r
    return angs, rad


def staged_solid(stages):
    """stages: [(u0, u1, (angs, rad), r_in)] по возрастанию u. Возвращает bmesh одного замкнутого тела."""
    angs = sorted({round(t % (2 * math.pi), 9) for (_, _, (aa, _f), _) in stages for t in aa})
    angs = [t for i, t in enumerate(angs) if i == 0 or t - angs[i - 1] > 1e-6]
    n = len(angs)
    bm = bmesh.new()
    cache = {}

    def V(x, i, r):
        k = (round(x, 6), i, round(r, 7))
        if k not in cache:
            th = angs[i]
            cache[k] = bm.verts.new(B(x, r * math.cos(th), r * math.sin(th)))
        return cache[k]

    def face(*vs):
        u = []
        for v in vs:
            if not u or u[-1] is not v:
                u.append(v)
        if len(u) > 1 and u[0] is u[-1]:
            u.pop()
        if len(u) >= 3 and len(set(u)) == len(u):
            bm.faces.new(u)

    ro = [[st[2][1](th) for th in angs] for st in stages]
    ri = [st[3] for st in stages]
    for k, (x0, x1, _, _) in enumerate(stages):
        for i in range(n):
            j = (i + 1) % n
            face(V(x0, i, ro[k][i]), V(x0, j, ro[k][j]), V(x1, j, ro[k][j]), V(x1, i, ro[k][i]))      # наружная стенка
            face(V(x0, j, ri[k]), V(x0, i, ri[k]), V(x1, i, ri[k]), V(x1, j, ri[k]))                  # полость
        if k + 1 < len(stages):
            for i in range(n):
                j = (i + 1) % n
                if not (abs(ro[k][i] - ro[k + 1][i]) < 1e-7 and abs(ro[k][j] - ro[k + 1][j]) < 1e-7):
                    face(V(x1, i, ro[k][i]), V(x1, j, ro[k][j]), V(x1, j, ro[k + 1][j]), V(x1, i, ro[k + 1][i]))
                if abs(ri[k] - ri[k + 1]) > 1e-7:
                    face(V(x1, j, ri[k]), V(x1, i, ri[k]), V(x1, i, ri[k + 1]), V(x1, j, ri[k + 1]))
    x0, x1 = stages[0][0], stages[-1][1]
    for i in range(n):
        j = (i + 1) % n
        face(V(x0, i, ri[0]), V(x0, j, ri[0]), V(x0, j, ro[0][j]), V(x0, i, ro[0][i]))
        face(V(x1, i, ro[-1][i]), V(x1, j, ro[-1][j]), V(x1, j, ri[-1]), V(x1, i, ri[-1]))
    return bm


def ring_x(bm, x0, x1, cv, cw, r0, r1, n=32):
    """Кольцо (проушина) с осью вдоль X в той же сетке: центр (cv, cw), радиусы r0 < r1."""
    o0, o1, i0, i1 = [], [], [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        o0.append(bm.verts.new(B(x0, cv + r1 * c, cw + r1 * s)))
        o1.append(bm.verts.new(B(x1, cv + r1 * c, cw + r1 * s)))
        i0.append(bm.verts.new(B(x0, cv + r0 * c, cw + r0 * s)))
        i1.append(bm.verts.new(B(x1, cv + r0 * c, cw + r0 * s)))
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((o0[k], o0[m], o1[m], o1[k]))
        bm.faces.new((i0[m], i0[k], i1[k], i1[m]))
        bm.faces.new((i0[k], i0[m], o0[m], o0[k]))
        bm.faces.new((o1[k], o1[m], i1[m], i1[k]))


def prism_uv(bm, poly_uv, w0, w1):
    """Призма: контур в плоскости (u, v), толщина по w от w0 до w1."""
    a = [bm.verts.new(B(u, v, w0)) for (u, v) in poly_uv]
    b = [bm.verts.new(B(u, v, w1)) for (u, v) in poly_uv]
    n = len(poly_uv)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def prism_uw(bm, poly_uw, v0, v1):
    a = [bm.verts.new(B(u, v0, w)) for (u, w) in poly_uw]
    b = [bm.verts.new(B(u, v1, w)) for (u, w) in poly_uw]
    n = len(poly_uw)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def prism_vw(bm, poly_vw, u0, u1):
    a = [bm.verts.new(B(u0, v, w)) for (v, w) in poly_vw]
    b = [bm.verts.new(B(u1, v, w)) for (v, w) in poly_vw]
    n = len(poly_vw)
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))


def tub(bm, u0, u1, w, v_top, v_bot0, v_bot1, t):
    """Поддон: открытая сверху коробка с наклонным дном (низ v_bot0 при u0, v_bot1 при u1), стенка t."""
    def corners(ua, ub, ww, vt, vb0, vb1):
        return [(ua, vt, -ww), (ub, vt, -ww), (ub, vt, ww), (ua, vt, ww),
                (ua, vb0, -ww), (ub, vb1, -ww), (ub, vb1, ww), (ua, vb0, ww)]
    sl = (v_bot1 - v_bot0) / (u1 - u0)
    O = [bm.verts.new(B(*p)) for p in corners(u0, u1, w, v_top, v_bot0, v_bot1)]
    I = [bm.verts.new(B(*p)) for p in corners(u0 + t, u1 - t, w - t, v_top, v_bot0 + t + sl * t, v_bot1 + t - sl * t)]
    # наружные: низ и 4 стенки
    bm.faces.new((O[4], O[5], O[6], O[7])[::-1])
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        bm.faces.new((O[a], O[b], O[b + 4], O[a + 4])[::-1])
    bm.faces.new((I[4], I[5], I[6], I[7]))
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        bm.faces.new((I[a], I[b], I[b + 4], I[a + 4]))
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):                      # кромка
        bm.faces.new((O[a], O[b], I[b], I[a]))


# ------------------------------------------------------------------ контуры КПП (т.3)
R_TOP = 0.295                  # дуга верха корпуса (верх срезан на v 0,28) — т.3 «верх корпуса»
V_TOP = 0.28
W_SIDE = 0.285                 # стенка бока; рёбра до 0,30 — т.3 «ширина корпуса»
V_BASE0, V_BASE1 = -0.313, -0.346   # нижний фланец под поддон — т.3
W_FOOT = 0.40                  # лапы и нижний фланец — т.3
V_GUS = -0.19                  # начало косынок на боку — т.3 «лапы»


def _arc_top(R, vtop, wside, n=40):
    """Верх корпуса: дуга R, срезанная по vtop, до боков ±wside (точки слева направо по w)."""
    out = []
    for i in range(n + 1):
        w = -wside + 2 * wside * i / n
        out.append((min(vtop, math.sqrt(max(R * R - w * w, 0.0))), w))
    return out


def case_core(off=0.0, pad_w=0.0):
    """Сечение корпуса КПП между рёбрами (off — выступ рёбер/фланцев наружу). pad_w > 0: верх ребра срезан до V_TOP
    в полосе |w| ≤ pad_w — площадка под верхнюю крышку 3EC-12-61350 (ребро u 0,19 проходило сквозь крышку: 36 см³)."""
    top = _arc_top(R_TOP + off, V_TOP + off, W_SIDE + off)
    if pad_w:
        top = [(min(v, V_TOP) if abs(w) <= pad_w else v, w) for (v, w) in top]
        top = sorted(top + [(V_TOP, -pad_w), (V_TOP, pad_w)], key=lambda p: p[1])
    return top + [(V_BASE0, W_SIDE + off), (V_BASE0, -(W_SIDE + off))]


def gussets(sgn_list=(1, -1)):
    return [[(V_GUS, s * W_SIDE), (V_BASE0, s * W_SIDE), (V_BASE0, s * W_FOOT)] for s in sgn_list]


def base_flange():
    return box(V_BASE1, V_BASE0 + 1e-4, -W_FOOT, W_FOOT)


def flange_front():
    """Передний фланец КПП (вид Z): контур корпуса с рёбрами + сплошные лапы (косая кромка до ±0,40)."""
    top = _arc_top(R_TOP + 0.015, V_TOP + 0.01, W_SIDE + 0.015)
    return [p for p in top] + [(V_GUS, W_SIDE + 0.015), (V_BASE0, W_FOOT), (V_BASE1, W_FOOT),
                               (V_BASE1, -W_FOOT), (V_BASE0, -W_FOOT), (V_GUS, -(W_SIDE + 0.015))]


def h_ribs():
    out = []
    for vc in (0.163, 0.0, -0.163):                     # т.3 «горизонтальные рёбра»
        wc = W_SIDE if vc < 0.076 else math.sqrt(R_TOP ** 2 - vc ** 2)
        out.append(box(vc - 0.006, vc + 0.006, -(wc + 0.015), wc + 0.015))
    return out


U_VRIB = (0.054, 0.19, 0.336, 0.445, 0.57)              # т.3 «вертикальные рёбра»
U_GUS = tuple(round(0.10 + 0.052 * k, 4) for k in range(11))   # т.3 «косынки внизу»
U_REAR0, U_REAR1 = 0.75, 0.80                           # т.3 «задний фланец»


def case_stages():
    st = [(0.0, 0.03, profile([flange_front()]), 0.212)]
    br = {0.03, U_REAR0}
    for u in U_VRIB:
        br |= {u - 0.006, u + 0.006}
    for u in U_GUS:
        br |= {u - 0.006, u + 0.006}
    br = sorted(br)
    for ua, ub in zip(br[:-1], br[1:]):
        um = 0.5 * (ua + ub)
        rib = any(abs(um - u) < 0.006 for u in U_VRIB)
        gus = any(abs(um - u) < 0.006 for u in U_GUS)
        pad = 0.105 if (rib and 0.10 <= um <= 0.30) else 0.0      # верхняя крышка: u 0,10…0,30, w ±0,10
        pieces = [case_core(0.015 if rib else 0.0, pad)] + h_ribs()
        if gus or rib:
            pieces += gussets()
        st.append((ua, ub, profile(pieces), 0.255))
    # т.3 «задний фланец» (вид сзади): круглый фланец R 0,307 + нижняя часть ±0,34 до лап + приливы к рым-проушинам
    rear = [circle(0, 0, 0.307, 96), box(V_BASE0, 0.10, -0.34, 0.34), base_flange()] + gussets()
    st.append((U_REAR0, U_REAR1, profile(rear), 0.10))
    return st


# ------------------------------------------------------------------ контуры ГТР (т.5)
def pto_pieces(ears=False, center=True):
    """Коробка отбора мощности спереди ГТР (вид спереди 9JB03517): лепестки насосов 3, 4, 5, центральная часть R 0,342 вокруг
    оси входа, плоский низ v −0,347 от лепестка 5 до дуги; между лепестками — вогнутости, как на чертеже.
    ВЕРСИЯ 4 (наложение на вид спереди, 966 пкс/м): контур справа снизу — дуга R 0,342 (подгонка 100 точек: центр в 3 мм от оси,
    СКО 1 пкс), низ — прямая y 888 пкс (v −0,347) по касательной к лепестку 5, скругление у w 0,08. Было: центр R 0,33 и
    отдельный прилив R 0,20 в (−0,15, 0,10) — выступал за контур до 42 мм, низ был выше на 20…25 мм."""
    import hd785_tc_internals as TCI
    lobes = []
    for (_pn, z, a, d) in TCI.pto_centres():           # ВЕРСИЯ 3: лепестки — вокруг осей шестерён (межосевые по модулю 3,4),
        r = TCI.R_LOBE108 if z == TCI.Z_PTO else TCI.R_LOBE91   # R 0,1945 / 0,165 — вид спереди (ВЕРСИЯ 4)
        lobes.append(circle(d * math.cos(a), d * math.sin(a), r, 96))
        if ears:                                       # приливы под болты крышек — только в передней стенке (резьба M10 на 16 мм)
            lobes += [circle(bv, bw, TCI.R_EAR, 24) for (bv, bw) in TCI.cover_bolts(z, (d * math.cos(a), d * math.sin(a)))]
    if not center:                                     # передняя зона (u −0,48…−0,418): только лепестки и прилив сальника у оси
        return lobes + [circle(0.0, 0.0, 0.112, 96)]
    v5, w5 = [(d * math.cos(a), d * math.sin(a)) for (_pn, z, a, d) in TCI.pto_centres() if z != TCI.Z_PTO][0]
    return lobes + [circle(0.0, 0.0, 0.342, 128), hull_circles([(v5, w5, TCI.R_LOBE91), (-0.332, 0.077, 0.015)]),
            hull_circles([(PUMPS[0][0], PUMPS[0][1], 0.10), (PUMPS[1][0], PUMPS[1][1], 0.10),
                          (0.312, -0.085, 0.015), (0.312, 0.080, 0.015)])]
    # перемычка верха (рамка «Y»): верх при w = 0 — v 0,327 по разрезу A-A (9JB03518, 1974 пкс/м: за кронштейном трубок, u −0,454…−0,42);
    # ширина площадки w −0,10…+0,095 — вид спереди (верх V-образного кронштейна y 205…207 пкс, x 360…545). Было (0,36, 0, 0,05) → верх 0,41
    # (на 83 мм выше разреза). Кронштейн трубок с 3 болтами (v 0,318 ×2, 0,261) — из трубопроводов КПП, не построен. За u −0,42 верх
    # на разрезе ≈ 0,31 (в модели 0,327 по всей длине) — ОЦЕНКА


U_TC0 = -0.48                  # передняя крышка ГТР — т.5
U_PTO1 = -0.318                # конец коробки отбора мощности — т.5 (вид сбоку −0,33 ± 0,03; ВЕРСИЯ 3: −0,318 — задняя стенка 12 мм за камерами шестерён)
U_NECK0, U_FL0 = -0.10, -0.035  # шейка и фланец ГТР — т.5
R_TC, R_NECK, R_FL = 0.31, 0.255, 0.30


U_RH1 = -0.085                 # задний корпус 561-13-83111: плита стыка с корпусом отбора мощности u −0,10…−0,085 (рис. 253; разрез 9JB03518: стык x 1185 → u −0,107)
R_RH_IN = 0.215                # расточка заднего корпуса


def pto_stages():
    """Корпус отбора мощности 561-13-71010 (рис. 254 поз. 1): лепестки насосов спереди и цилиндр вокруг ГТР до стыка u −0,10.
    Прилив сальника — отверстие R 0,0705 (манжета 07012-60125 и кольца 19M-13-21370 на шейке вала R 0,0625); передняя
    стенка — расточка R 0,100 под подшипник 711-23-11240 (hd785_tc_internals, т.6)."""
    import hd785_tc_internals as TCI
    P = profile(pto_pieces())
    return [(U_TC0 - 0.025, U_TC0, profile([circle(0, 0, 0.112)]), 0.0705),     # R прилива ≠ R расточки стенки и ≠ отверстию траверсы (0,115)
            (U_TC0, U_TC0 + 0.025, profile(pto_pieces(ears=True, center=False)), 0.0705),   # передние стенки лепестков (приливы под болты)
            (U_TC0 + 0.025, TCI.U_CW0, profile(pto_pieces(center=False)), 0.0705),           # лепестки (камеры — вычитанием) и прилив сальника
            # ВЕРСИЯ 4: при w = 0 передняя грань корпуса — центральная стенка (разрез A-A: S-образная стенка u −0,406…−0,391); вперёд до
            # −0,48 выходят только лепестки и прилив сальника. Было: весь контур вида спереди от −0,48 и выдуманная камера R 0,29
            (TCI.U_CW0, TCI.U_CW1, P, 0.100),                                    # центральная стенка: подшипник 711-23-11240 (SRU05950 рис. CJH12571)
            (TCI.U_CW1, U_PTO1, P, 0.29),                                        # камера шестерён
            (U_PTO1, U_NECK0, profile([circle(0, 0, R_TC)]), 0.29)]


def tc_stages():
    """Задний корпус 561-13-83111 (рис. 253 поз. 1): плита стыка, шейка, фланец к корпусу КПП."""
    import hd785_tc_internals as TCI
    pn, pf = profile([circle(0, 0, R_NECK)]), profile([circle(0, 0, R_FL)])
    return [(U_NECK0, U_RH1, profile([circle(0, 0, R_TC)]), R_RH_IN),
            (U_RH1, TCI.U_WEB0, pn, R_RH_IN),
            (TCI.U_WEB0, U_FL0, pn, TCI.R_WEB0),            # перемычка (центральная ступица под фланец вала статора) — в одном теле
            (U_FL0, TCI.U_WEB1, pf, TCI.R_WEB0),
            (TCI.U_WEB1, 0.0, pf, R_RH_IN)]


EYE_R = (0.030, 0.054)        # рым-болт 04530-13045 = DIN 580 M30: кольцо внутр. Ø 60, наруж. Ø 108 (сечение 24), бурт Ø 65, h 109 (верх кольца —
                              # опорная плоскость); вид спереди 9JB03517: Ø 59 / 108 мм (подгонка окружностей, СКО ≤ 0,8 пкс) — docs/measure/tc_internals.md
EYE_COLLAR = (0.0325, 0.020)  # бурт: R по DIN 580 (Ø 65); высота 20 мм — по виду спереди (блок под кольцом 21 пкс) — ОЦЕНКА
EYES_TC = [(0.448, 0.346), (0.448, -0.346)]  # рым-проушины корпуса отбора мощности (v, w): вид спереди 9JB03517, 966 пкс/м, центры колец
                                              # 0,4478…0,4485 / ±0,345…0,3475 (было (0,455, 0,332) и (0,459, −0,356) — ошибочная подгонка)
EYE_TC_R = EYE_R
def eye_tc_depth(v, w, d_max=0.034, wall=0.004, r=0.015):
    """Глубина резьбы M30 рым-болта корпуса отбора мощности: не глубже 34 мм и со стенкой ≥ 4 мм до камеры шестерни 108 з.
    под проушиной (по краю отверстия, ближнему к оси лепестка). Справа выходит ≈ 26 мм — меньше 45 мм по номеру (ОЦЕНКА)."""
    import hd785_tc_internals as TCI
    top = -1.0
    for (_pn, z, a, d) in TCI.pto_centres():
        if z != TCI.Z_PTO:
            continue
        vc, wc = d * math.cos(a), d * math.sin(a)
        for we in (w - r, w + r):
            if abs(we - wc) < TCI.R_CH108:
                top = max(top, vc + math.sqrt(TCI.R_CH108 ** 2 - (we - wc) ** 2))
    return min(d_max, (v - EYE_TC_R[1] + 0.004) - (top + wall))


EYE_TC_U = (-0.370, -0.346)                   # по u: вид сбоку 9JB03517 — центр кольца в 0,122 м за передней плоскостью (ОЦЕНКА ±0,02);
                                              # толщина = сечение кольца DIN 580 M30 (24 мм)
EYES_CASE = [(0.320, 0.266), (0.320, -0.266)]   # т.3 «рым-проушины» (центр поднят до касания фланца; 0,315 → 0,320 при кольце DIN 580 R 0,054)
PUMPS = [(0.2265, -0.2316), (0.2304, 0.2276), (-0.1820, -0.2345)]   # площадки насосов 3, 4, 5 = оси шестерён (hd785_tc_internals.pto_centres)


# ------------------------------------------------------------------ сборка тел
def _bm_vol(bm):
    v = 0.0
    for f in bm.faces:
        vs = [lp.vert.co for lp in f.loops]
        for k in range(1, len(vs) - 1):
            v += vs[0].dot(vs[k].cross(vs[k + 1]))
    return abs(v) / 6.0


def put(coll, tag, pn, fig, bm, mat, rho, smooth=False):
    import bpy
    mass = _bm_vol(bm) * rho
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(tag)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(tag, me)
    coll.objects.link(ob)
    ob.data.materials.append(mat)
    ob.name = "%s@%s@%s" % (tag, pn, fig)
    ob["mass"] = float(mass)
    return ob


def union_into(ob, bms):
    """Булево объединение (EXACT) тела ob с дополнительными оболочками bms (bmesh): одна замкнутая сетка без
    перекрывающихся оболочек — иначе объёмные проверки пересечений с этим телом дают ложные числа. Масса — заново по объёму."""
    import bpy
    tmp = []
    for k, bm in enumerate(bms):
        me = bpy.data.meshes.new("u%d" % k)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("u%d" % k, me)
        o.matrix_world = ob.matrix_world.copy()
        bpy.context.scene.collection.objects.link(o)
        tmp.append(o)
        m = ob.modifiers.new("u%d" % k, 'BOOLEAN')
        m.operation, m.solver, m.object = 'UNION', 'EXACT', o
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    for o in tmp:
        bpy.data.meshes.remove(o.data)
    bm = bmesh.new()
    bm.from_mesh(me)
    rho = ob["mass"] / max(ob.get("vol", 1e-12), 1e-12) if ob.get("vol") else None
    ob["mass"] = float(_bm_vol(bm) * (rho if rho else CAST))
    bm.free()
    return ob


def build_case_body(coll, M, fig):
    """Корпус КПП F3300-008018A поз. 1 (без номера): ступени + нижний фланец (отдельная оболочка) + 2 рым-проушины."""
    ob = put(coll, "case_shell", "(без номера) Case", fig, staged_solid(case_stages()), M["steel"], CAST)
    extra = []
    bm = bmesh.new()
    prism_vw(bm, box(V_BASE1, V_BASE0 + 0.002, -W_FOOT, W_FOOT), 0.03, U_REAR0)   # нижний фланец под поддон (т.3), врезан в тело на 2 мм
    extra.append(bm)
    for (v, w) in EYES_CASE:                                                # приливы под рым-болты (вертикальные бобышки)
        bm = bmesh.new()
        _cyl_v(bm, 0.5 * (U_REAR0 + U_REAR1), w, math.sqrt(0.307 ** 2 - w * w) - 0.02, v - EYE_R[1], 0.034)   # торец = опора бурта Ø 65
        extra.append(bm)
    return union_into(ob, extra)


def build_tc_body(coll, M):
    """Неподвижные корпуса ГТР: корпус отбора мощности 561-13-71010 (F3300-008005, «Housing Assembly», корпус поз. 1 — C1)
    и задний корпус 561-13-83111 (F3300-008004A) с центральной перемычкой под фланец вала статора и 4 окнами (рис. 253).
    ВЕРСИЯ 3: прежде весь картер был подписан 561-13-71211 — это вращающийся корпус привода (рис. 252 поз. 6), ошибка."""
    import hd785_tc_internals as TCI
    pto = put(coll, "pto_case", "561-13-71010", "F3300-008005", staged_solid(pto_stages()), M["steel"], CAST)
    cut = []                                                # лепестки: расточки под пояски крышек, камеры шестерён, отверстия ступиц
    for (_pn, z, a, d) in TCI.pto_centres():                # (площадки насосов — на крышках 711-28-44351 / 711-28-44450)
        c = (d * math.cos(a), d * math.sin(a))
        rlb, rch = (TCI.R_LB108, TCI.R_CH108) if z == TCI.Z_PTO else (TCI.R_LB91, TCI.R_CH91)
        cut.append(TCI.cyl(bmesh.new(), U_TC0 - 0.003, U_TC0 + 0.0255, rlb, c, 128, 0.0311))
        cut.append(TCI.cyl(bmesh.new(), U_TC0 + 0.0245, TCI.U_CW0 - 0.001, rch, c, 128))    # торцы камер — в 1 мм от уступов стенки
        cut.append(TCI.cyl(bmesh.new(), TCI.U_CW1 + 0.001, U_PTO1 - 0.012, rch, c, 128))    # (иначе тонкие «щепки» и вырожденные рёбра)
        cut.append(TCI.cyl(bmesh.new(), TCI.U_CW0 - 0.002, TCI.U_CW1 + 0.002, 0.052, c, 64))
    add = []
    for (v, w) in EYES_TC:                                  # приливы под рым-болты (вид спереди: блок под кольцом во всю его ширину)
        bm = bmesh.new()
        um = 0.5 * sum(EYE_TC_U)                            # наружная кромка |w| 0,378 (вид спереди: 0,3775 / 0,379); по u — под бурт Ø 65
        prism_vw(bm, box(0.33, v - EYE_TC_R[1], w - 0.032, w + 0.032), um - 0.035, um + 0.035)
        add.append(bm)
    for (v, w) in TR_BOLTS:                                 # бобышки под болты траверсы на передней стенке (ОЦЕНКА)
        bm = bmesh.new()
        _boss_x(bm, U_TR + TR_T / 2, TCI.U_CW0 + 0.002, v, w, 0.018, 32)   # до центральной стенки (передняя зона в центре — снаружи) — ОЦЕНКА
        add.append(bm)
    for (v, w) in EYES_TC:                                  # цековка Ø 70 под бурт Ø 65 рым-болта: дуга лепестка у оси проушины выше площадки
        bm = bmesh.new()                                    # (вид спереди: блок бурта врезан в дугу лепестка) — ОЦЕНКА
        _cyl_v(bm, 0.5 * sum(EYE_TC_U), w, v - EYE_TC_R[1], v - EYE_TC_R[1] + 0.06, 0.035, 48)
        cut.append(bm)
    union_into(pto, add)                                    # до вычитания камер: часть прилива внутри камеры вырезается
    diff_into(pto, cut)
    rh = put(coll, "rear_housing", "561-13-83111", "F3300-008004A", staged_solid(tc_stages()), M["steel"], CAST)
    win = bmesh.new()                                       # 8 окон перемычки (вид сзади 9JB03517): r 0,172…0,205, по 26° через 45° (ОЦЕНКА ±10 мм)
    for k in range(8):
        a0 = TCI.PHI0 + math.radians(45 * k - 13)
        sector_prism(win, TCI.U_WEB0 - 0.003, TCI.U_WEB1 + 0.003, 0.172, 0.205, a0, a0 + math.radians(26), 12)
    diff_into(rh, [win])
    rh["mass"] = float(_vol_ob(rh) * CAST)
    pto["mass"] = float(_vol_ob(pto) * CAST)
    return pto, rh


def sector_prism(bm, u0, u1, r0, r1, a0, a1, n):
    """Кольцевой сектор r0…r1, a0…a1, выдавленный по u (только четырёхугольные грани — для булевых операций)."""
    def V(u, r, a):
        return bm.verts.new(B(u, r * math.cos(a), r * math.sin(a)))
    angs = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    I0 = [V(u0, r0, a) for a in angs]; O0 = [V(u0, r1, a) for a in angs]
    I1 = [V(u1, r0, a) for a in angs]; O1 = [V(u1, r1, a) for a in angs]
    for i in range(n):
        j = i + 1
        bm.faces.new((I0[i], O0[i], O0[j], I0[j]))
        bm.faces.new((I1[j], O1[j], O1[i], I1[i]))
        bm.faces.new((O0[i], O1[i], O1[j], O0[j]))
        bm.faces.new((I0[j], I1[j], I1[i], I0[i]))
    bm.faces.new((I0[0], I1[0], O1[0], O0[0]))
    bm.faces.new((O0[n], O1[n], I1[n], I0[n]))
    return bm


def _vol_ob(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    v = _bm_vol(bm)
    bm.free()
    return v


def diff_into(ob, bms):
    """Булево вычитание (EXACT) оболочек bms из тела ob."""
    import bpy
    tmp = []
    for k, bm in enumerate(bms):
        me = bpy.data.meshes.new("d%d" % k)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("d%d" % k, me)
        o.matrix_world = ob.matrix_world.copy()
        bpy.context.scene.collection.objects.link(o)
        tmp.append(o)
        m = ob.modifiers.new("d%d" % k, 'BOOLEAN')
        m.operation, m.solver, m.object = 'DIFFERENCE', 'EXACT', o
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    for o in tmp:
        bpy.data.meshes.remove(o.data)
    return ob


def _cyl_v(bm, u, w, v0, v1, r, n=24):
    a = [bm.verts.new(B(u + r * math.cos(2 * math.pi * k / n), v0, w + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    b = [bm.verts.new(B(u + r * math.cos(2 * math.pi * k / n), v1, w + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((a[m], a[k], b[k], b[m]))


def _boss_x(bm, x0, x1, cv, cw, r, n=32):
    a = [bm.verts.new(B(x0, cv + r * math.cos(2 * math.pi * k / n), cw + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    b = [bm.verts.new(B(x1, cv + r * math.cos(2 * math.pi * k / n), cw + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((a[k], a[m], b[m], b[k]))


def build_pan(coll, M, fig):
    """Масляный поддон КПП (68) — номер НЕТ ДАННЫХ; т.4."""
    out = []
    bm = bmesh.new()
    tub(bm, 0.04, 0.68, 0.375, V_BASE1, -0.64, -0.60, 0.008)                       # верх касается нижнего фланца корпуса
    out.append(put(coll, "pan", "(НЕТ номера) Oil pan (68)", fig, bm, M["steel"], STEEL))
    return out


def build_pan_parts(coll, M, fig):
    out = []
    # крышки F на переднем торце поддона: (ширина, высота, центр w) — т.4
    for (a, h, wc, rh) in ((0.145, 0.145, -0.23, 0.05), (0.08, 0.106, 0.02, 0.03)):
        bm = bmesh.new()
        prism_vw(bm, box(-0.50 - h / 2, -0.50 + h / 2, wc - a / 2, wc + a / 2), 0.04 - 0.012, 0.04)
        out.append(put(coll, "pan_cover", "(НЕТ номера) Cover F", fig, bm, M["steel"], STEEL))
    # фланцы 4 фильтров на левом борту (+w) — т.4
    for k in range(4):
        uc = 0.12 + k * 0.143
        bm = bmesh.new()
        prism_uv(bm, [(uc - 0.065, -0.565), (uc + 0.065, -0.565), (uc + 0.065, -0.435), (uc - 0.065, -0.435)], 0.375, 0.39)
        out.append(put(coll, "filter_flange", "(НЕТ номера) Filter flange", fig, bm, M["steel"], STEEL))
    # пробка D на правом борту (−w)
    bm = bmesh.new()
    _cyl_w(bm, 0.40, -0.44, -0.375, -0.39, 0.016)
    out.append(put(coll, "drain_plug", "(НЕТ номера) Plug D", fig, bm, M["steel"], STEEL))
    return out


def _cyl_w(bm, u, v, w0, w1, r, n=16):
    a = [bm.verts.new(B(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n), w0)) for k in range(n)]
    b = [bm.verts.new(B(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n), w1)) for k in range(n)]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((a[k], a[m], b[m], b[k]))


# ------------------------------------------------------------------ рым-болты 04530-13045 (рис. 008005 поз. 8, рис. 267 поз. 14)
def eyebolt(coll, M, fig, u0, u1, v, w, r0=EYE_R[0], r1=EYE_R[1], shank=0.045, shank_r=0.0145):
    """Рым-болт 04530-13045 (DIN 580 M30): кольцо круглого сечения (тор, ось вдоль u, центр u = (u0 + u1)/2), бурт Ø 65 под кольцом
    на опорной плоскости v − r1 и резьбовой хвостовик M30 вниз в прилив. Резьба M30 по номеру ряда 04530-1ddLL (dd — резьба,
    LL — длина 45 мм; ОЦЕНКА по ряду номеров), размеры кольца и бурта — DIN 580."""
    um = 0.5 * (u0 + u1)
    R, rs = 0.5 * (r0 + r1), 0.5 * (r1 - r0)
    bm = bmesh.new()
    n, m = 48, 16
    vs = [[bm.verts.new(B(um + rs * math.sin(2 * math.pi * j / m),
                          v + (R + rs * math.cos(2 * math.pi * j / m)) * math.cos(2 * math.pi * i / n),
                          w + (R + rs * math.cos(2 * math.pi * j / m)) * math.sin(2 * math.pi * i / n))) for j in range(m)] for i in range(n)]
    for i in range(n):
        for j in range(m):
            bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % m], vs[i][(j + 1) % m]))
    ob = put(coll, "eyebolt", "04530-13045", fig, bm, M["steel"], STEEL)
    vb = v - r1
    c = bmesh.new(); _cyl_v(c, um, w, vb, vb + EYE_COLLAR[1], EYE_COLLAR[0], 48)             # бурт
    t = bmesh.new(); _cyl_v(t, um, w, vb - shank, vb + 0.004, shank_r, 32)               # хвостовик M30 (R 0,0145 ≈ ср. диаметр резьбы)
    union_into(ob, [c, t])
    ob["mass"] = float(_vol_ob(ob) * STEEL)
    return ob


# ------------------------------------------------------------------ опоры КПП F3300-008026 (рис. 273, план CWH13097)
FIG_MNT = "F3300-008026"
U_TR = -0.5175                 # ось траверсы: плита u −0,530…−0,505 — перед головками болтов крышек лепестков (−0,502) и между
                               # площадками насосов (план CWH13097: траверса сразу перед лепестками) — ОЦЕНКА. Было −0,53…−0,48: траверса
                               # сидела в крышках лепестков (пересечение 37 + 2 × 13,7 см³)
TR_T = 0.025                   # толщина плиты: болт M16×55 (01010-81655) = шайба 3 + плита 25 + резьба 27 мм (≥ 1,5 d) — ОЦЕНКА по длине болта
TR_BOLTS = [(0.008, -0.17), (0.008, -0.25), (0.008, 0.17), (0.008, 0.25)]   # (v, w) 4 болта траверсы (14 = 4 + 2 × 4 пластины + 2 хомута,
                               # рис. 273) — в просвете между крышками 3 и 5 (v −0,017…+0,034 при w −0,25) на бобышках R 0,018 корпуса — ОЦЕНКА
W_TR = 0.57                    # концы траверсы (опоры-головки 11): внутри лонжеронов |w| ≤ 0,66 — ОЦЕНКА по CWH13097
U_PIN, V_PIN = 0.855, 0.01     # пальцы задних опор B/C: на корпусе выхода, сбоку (вид сзади 9JB03529: площадки w 0,20…0,34)
W_RAIL = 0.67                  # внутренняя грань лонжерона (hd785_frame.XI)


def _poly_uv_notch(u0, u1, vb, vt, uc, vc, r, up=True, n=24):
    """Контур (u, v) прямоугольника u0…u1 × vb…vt с полукруглым вырезом радиуса r вокруг (uc, vc):
    up=True — вырез снизу (хомут над пальцем), False — сверху (ложемент под пальцем)."""
    if up:
        arc = [(uc - r * math.cos(math.pi * k / n), vc + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        return [(u0, vb), (uc - r, vb)] + arc[1:-1] + [(uc + r, vb), (u1, vb), (u1, vt), (u0, vt)]
    arc = [(uc + r * math.cos(math.pi * k / n), vc - r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return [(u0, vb), (u1, vb), (u1, vt), (uc + r, vt)] + arc[1:-1] + [(uc - r, vt), (u0, vt)]


def _tube_v(bm, u, w, v0, v1, ri, ro, n=32):
    """Втулка с осью вдоль v (вертикально в узле)."""
    O0 = [bm.verts.new(B(u + ro * math.cos(2 * math.pi * k / n), v0, w + ro * math.sin(2 * math.pi * k / n))) for k in range(n)]
    O1 = [bm.verts.new(B(u + ro * math.cos(2 * math.pi * k / n), v1, w + ro * math.sin(2 * math.pi * k / n))) for k in range(n)]
    I0 = [bm.verts.new(B(u + ri * math.cos(2 * math.pi * k / n), v0, w + ri * math.sin(2 * math.pi * k / n))) for k in range(n)]
    I1 = [bm.verts.new(B(u + ri * math.cos(2 * math.pi * k / n), v1, w + ri * math.sin(2 * math.pi * k / n))) for k in range(n)]
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((O0[m], O0[k], O1[k], O1[m]))
        bm.faces.new((I0[k], I0[m], I1[m], I1[k]))
        bm.faces.new((O0[k], O0[m], I0[m], I0[k]))
        bm.faces.new((O1[m], O1[k], I1[k], I1[m]))


def _tube_w(bm, u, v, w0, w1, ri, ro, n=32):
    """Втулка/палец с осью вдоль w (ri = 0 — сплошной)."""
    O0 = [bm.verts.new(B(u + ro * math.cos(2 * math.pi * k / n), v + ro * math.sin(2 * math.pi * k / n), w0)) for k in range(n)]
    O1 = [bm.verts.new(B(u + ro * math.cos(2 * math.pi * k / n), v + ro * math.sin(2 * math.pi * k / n), w1)) for k in range(n)]
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((O0[k], O0[m], O1[m], O1[k]))
    if ri <= 0:
        bm.faces.new(O0[::-1])
        bm.faces.new(O1)
        return
    I0 = [bm.verts.new(B(u + ri * math.cos(2 * math.pi * k / n), v + ri * math.sin(2 * math.pi * k / n), w0)) for k in range(n)]
    I1 = [bm.verts.new(B(u + ri * math.cos(2 * math.pi * k / n), v + ri * math.sin(2 * math.pi * k / n), w1)) for k in range(n)]
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((I0[m], I0[k], I1[k], I1[m]))
        bm.faces.new((O0[m], O0[k], I0[k], I0[m]))
        bm.faces.new((O1[k], O1[m], I1[m], I1[k]))


def _bolt_u(coll, M, pn, fig, u_face, v, w, sgn, r=0.012, h=0.010):
    """Головка болта на торце u_face (sgn = −1 — головка перед торцом, +1 — за ним) + шайба 3 мм."""
    out = []
    bm = bmesh.new()
    _boss_x(bm, min(u_face, u_face + sgn * 0.003), max(u_face, u_face + sgn * 0.003), v, w, r + 0.004, 24)
    out.append(put(coll, "washer", "01643-31645", fig, bm, M["steel"], STEEL))
    a, b = u_face + sgn * 0.003, u_face + sgn * (0.003 + h)
    bm = bmesh.new()
    _boss_x(bm, min(a, b), max(a, b), v, w, r, 6)
    out.append(put(coll, "bolt", pn, fig, bm, M["steel"], STEEL))
    return out


def _bolt_v(coll, M, pn, fig, u, v_face, w, r=0.012, h=0.010):
    """Болт сверху (ось v): шайба 01643-31645 и головка над плоскостью v_face."""
    out = []
    for tag, num, a, b, rr, n in (("washer", "01643-31645", v_face, v_face + 0.003, r + 0.004, 24),
                                  ("bolt", pn, v_face + 0.003, v_face + 0.003 + h, r, 6)):
        bm = bmesh.new()
        verts0 = [bm.verts.new(B(u + rr * math.cos(2 * math.pi * k / n), a, w + rr * math.sin(2 * math.pi * k / n))) for k in range(n)]
        verts1 = [bm.verts.new(B(u + rr * math.cos(2 * math.pi * k / n), b, w + rr * math.sin(2 * math.pi * k / n))) for k in range(n)]
        bm.faces.new(verts0)
        bm.faces.new(verts1[::-1])
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((verts0[m], verts0[k], verts1[k], verts1[m]))
        out.append(put(coll, tag, num, fig, bm, M["steel"], STEEL))
    return out


def build_mounts(coll, M):
    """Опоры КПП (рис. 273): передняя — траверса 10 на коробке отбора мощности, концы на головках 11 на кронштейнах рамы;
    задние B/C — пальцы 1/8 с подушками 2 в хомутах 7 на кронштейнах рамы. Размеры — ОЦЕНКА по рис. 273 и CWH13097;
    кронштейны рамы — часть сварной рамы J3100-118001 (на рис. 273 показаны), форма — ОЦЕНКА."""
    F = FIG_MNT
    out = []
    # --- траверса 10 (Trunnion 561-16-82111): плоская «гантель» с центральным кольцом вокруг входа и вертикальными бобышками на концах
    bm = bmesh.new()
    ring_r, ring_in = 0.17, 0.115
    plate = [circle(0, 0, ring_r, 64)] + [hull_circles([(0.0, 0.0, 0.07), (0.0, s * (W_TR - 0.13), 0.06)]) for s in (1, -1)]   # плечо входит в стенку бобышки, не в отверстие
    st = [(U_TR - TR_T / 2, U_TR + TR_T / 2, profile(plate, 160), ring_in)]
    tr = put(coll, "trunnion", "561-16-82111", F, staged_solid(st), M["steel"], STEEL)
    extra = []
    for s in (1, -1):
        bm = bmesh.new()
        _tube_v(bm, U_TR, s * W_TR, -0.06, 0.06, 0.065, 0.09)          # бобышка под головку 11 (ось вертикальна)
        extra.append(bm)
    union_into(tr, extra)
    tr["mass"] = tr["mass"] / CAST * STEEL
    out.append(tr)
    # маслёнка 12 на верхней бобышке траверсы (левая)
    bm = bmesh.new()
    _boss_x(bm, U_TR - 0.09 - 0.02, U_TR - 0.0895, 0.0, W_TR, 0.006, 12)     # на передней образующей левой бобышки
    out.append(put(coll, "grease_fitting", "07020-00000", F, bm, M["steel"], STEEL))
    # головки 11 (Head 515-50-11731) — резинометаллические опоры в бобышках: втулка R 0,065 и фланец сверху/снизу
    for s in (1, -1):
        bm = bmesh.new()
        _tube_v(bm, U_TR, s * W_TR, -0.06, 0.06, 0.02, 0.0649)
        _tube_v(bm, U_TR, s * W_TR, 0.06, 0.075, 0.02, 0.085)
        _tube_v(bm, U_TR, s * W_TR, -0.075, -0.06, 0.02, 0.085)
        out.append(put(coll, "head", "515-50-11731", F, bm, M["rubber"], RUBBER))
    # болты 9 ×4 (траверса → передняя стенка КПП/ГТР), головки на переднем торце траверсы
    for (v, w) in TR_BOLTS:
        out += _bolt_u(coll, M, "01010-81655", F, U_TR - TR_T / 2, v, w, -1)
    # кронштейны рамы под головками: полка + стенка к лонжерону + косынка (форма — ОЦЕНКА)
    for s in (1, -1):
        bm = bmesh.new()
        prism_uw(bm, [(U_TR - 0.10, s * (W_TR - 0.10)), (U_TR + 0.10, s * (W_TR - 0.10)), (U_TR + 0.10, s * W_RAIL), (U_TR - 0.10, s * W_RAIL)],
                 -0.095, -0.075)                                                                         # полка
        prism_uw(bm, [(U_TR - 0.10, s * (W_RAIL - 0.02)), (U_TR + 0.10, s * (W_RAIL - 0.02)), (U_TR + 0.10, s * W_RAIL), (U_TR - 0.10, s * W_RAIL)],
                 -0.28, -0.0951)                                                                         # стенка у лонжерона
        for uu in (U_TR - 0.10, U_TR + 0.08):
            prism_vw(bm, [(-0.0951, s * (W_TR - 0.10)), (-0.0951, s * (W_RAIL - 0.0201)), (-0.28, s * (W_RAIL - 0.0201))], uu, uu + 0.02)   # косынка
        out.append(put(coll, "frame_tx_bracket_front", "(рама) J3100-118001 кронштейн опоры КПП", F, bm, M["steel"], STEEL))
    # --- задние опоры B (+w, палец 1 561-16-82180) и C (−w, палец 8 561-16-82150)
    for s, pin_pn in ((1, "561-16-82180"), (-1, "561-16-82150")):
        # пластина с пальцем (поз. 1 / 8): плита на заднем фланце корпуса и палец Ø100 наружу
        bm = bmesh.new()
        pa, pb = sorted((s * 0.20, s * 0.34))
        prism_uv(bm, [(0.802, -0.09), (0.91, -0.09), (0.91, 0.115), (0.802, 0.115)], pa, pb)
        mp = put(coll, "mount_pin", pin_pn, F, bm, M["steel"], STEEL)
        bm = bmesh.new()
        pa, pb = sorted((s * 0.33, s * 0.58))
        _tube_w(bm, U_PIN, V_PIN, pa, pb, 0.0, 0.05)                    # палец до торца подушки (w 0,58), заходит в плиту на 10 мм
        union_into(mp, [bm])                                            # плита и палец — одна деталь (было 2 оболочки)
        mp["mass"] = float(_vol_ob(mp) * STEEL)
        out.append(mp)
        # подушка 2 (Cushion 569-14-41130): резиновая втулка на пальце
        bm = bmesh.new()
        w0, w1 = sorted((s * 0.44, s * 0.58))
        _tube_w(bm, U_PIN, V_PIN, w0, w1, 0.0501, 0.09)
        out.append(put(coll, "cushion", "569-14-41130", F, bm, M["rubber"], RUBBER))
        # шайба 3 (565-54-12841) и болт 5 (01010-81630) в торец пальца
        bm = bmesh.new()
        a, b = sorted((s * 0.58, s * 0.592))
        _tube_w(bm, U_PIN, V_PIN, a, b, 0.0, 0.06)
        out.append(put(coll, "washer", "565-54-12841", F, bm, M["steel"], STEEL))
        bm = bmesh.new()
        a, b = sorted((s * 0.592, s * 0.595))
        _tube_w(bm, U_PIN, V_PIN, a, b, 0.0, 0.016, 24)
        out.append(put(coll, "washer", "01643-31645", F, bm, M["steel"], STEEL))
        bm = bmesh.new()
        a, b = sorted((s * 0.595, s * 0.605))
        _tube_w(bm, U_PIN, V_PIN, a, b, 0.0, 0.012, 6)
        out.append(put(coll, "bolt", "01010-81630", F, bm, M["steel"], STEEL))
        # штифт 6 (04020-01842): пластина ↔ корпус (в стыке u 0,80)
        bm = bmesh.new()
        _boss_x(bm, 0.785, 0.82, 0.08, s * 0.30, 0.009, 16)
        out.append(put(coll, "dowel", "04020-01842", F, bm, M["steel"], STEEL))
        # болты 9 ×4 (пластина → задний фланец), головки на заднем торце пластины
        for v in (-0.06, 0.06):
            for ww in (0.23, 0.31):
                out += _bolt_u(coll, M, "01010-81655", F, 0.91, v, s * ww, 1)
        # хомут 7 (Bracket 561-16-62131) — верхняя половина вокруг подушки; ложемент и стенка — кронштейн рамы
        w0, w1 = sorted((s * 0.44, s * 0.58))
        bm = bmesh.new()
        prism_uv(bm, _poly_uv_notch(U_PIN - 0.13, U_PIN + 0.13, V_PIN, V_PIN + 0.12, U_PIN, V_PIN, 0.0905, True), w0, w1)
        out.append(put(coll, "clamp", "561-16-62131", F, bm, M["steel"], STEEL))
        out += _bolt_v(coll, M, "01010-81655", F, U_PIN + 0.11, V_PIN + 0.12, s * 0.51)
        bm = bmesh.new()
        prism_uv(bm, _poly_uv_notch(U_PIN - 0.13, U_PIN + 0.13, V_PIN - 0.14, V_PIN, U_PIN, V_PIN, 0.0905, False), w0, w1)   # ложемент
        wa, wb = sorted((s * 0.61, s * W_RAIL))
        prism_uv(bm, [(U_PIN - 0.13, V_PIN - 0.14), (U_PIN + 0.13, V_PIN - 0.14), (U_PIN + 0.13, V_PIN - 0.10), (U_PIN - 0.13, V_PIN - 0.10)],
                 *sorted((s * 0.58, s * 0.6101)))                     # перемычка ложемента к стенке (ниже торца пальца)
        prism_uv(bm, [(U_PIN - 0.13, V_PIN - 0.14), (U_PIN + 0.13, V_PIN - 0.14), (U_PIN + 0.13, 0.32), (U_PIN - 0.13, 0.32)], wa, wb)   # стенка до лонжерона
        out.append(put(coll, "frame_tx_bracket_rear", "(рама) J3100-118001 кронштейн опоры КПП", F, bm, M["steel"], STEEL))
    return out
