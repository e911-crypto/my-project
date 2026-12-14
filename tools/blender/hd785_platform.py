"""Платформа, поручни, воздухоочистители и защита HD785-7 (узел platform) — каталог LinkOne, группа L3100, вариант «086».

Рисунки: L3100-086001 (платформа L.H.), 086005 (платформа R.H.), 086002 (детали воздухоочистителя, внутренние),
086003 (детали воздухоочистителя), 086004A (детали платформы), 086006 (брызговик), 086007 (поручень, 21 позиция),
086008 (защита носка R.H.). НЕ моделируются: 086009, 086010, 086011 (ЦСС — другой агент); варианты 040 и прочие
исполнения (080, 061, 067, 082) в узел не входят.

Запуск: PYTHONPATH=<scratchpad>/bpy_site:<scratchpad>/mp_site python3 tools/blender/hd785_platform.py -- <папка_вывода>
Выход: platform.glb.parts.json (габариты и масса каждой детали — для check_node.py) и platform_detail.glb (по деталям).
Состав — только по каталогу: каждая строка рисунка с номером детали — отдельный объект «метка@номер@рисунок».
Количество объектов по каждому номеру равно сумме количеств строк каталога (с учётом вложенности, сверка check_node.py).

Геометрия (система Godot: x — левый борт, y — вверх, z — вперёд; y = 0 — грунт):
  • палуба — по существующему hd785.py (верх 3,20 м, z 1,87…4,48, x −2,75…3,18). Граница левой и правой платформ
    x = 0,0 — ОЦЕНКА; источника по стыку нет (НЕТ ДАННЫХ). Лист 6 мм и обечайка 80 мм — ОЦЕНКА.
  • поручни: трубка Ø 27 мм, стенка 2,5 мм (диаметр — по заданию 0,025–0,028 м); гнутьё R 0,12 — ОЦЕНКА.
    Положение стоек по периметру — ОЦЕНКА по рисунку 642 и фото (2_left, 1_front, 4_right); какая позиция на какой
    стороне и где точки крепления — НЕТ ДАННЫХ.
  • воздухоочистители (3 шт.): ось вдоль z, Ø 540 мм, длина 950 мм — ОЦЕНКА по рисунку 633 (размеров в источниках нет).
    Место на правой платформе: x = −2,25; −1,62; −0,99 — ОЦЕНКА (НЕТ ДАННЫХ по точной схеме установки).
  • брызговик (рисунок 641) и защита носка (рисунок 643): длины, наклон и положение — ОЦЕНКА; сторона — НЕТ ДАННЫХ.
  • крепёж: обозначение Komatsu 01010-XXYYY = болт M{XX}×{YYY} мм (81230 → M12×30); шайбы и гайки — по номеру и ISO
    (шайба ISO 7089, гайка ISO 4032, головка ISO 4017, шаг резьбы ISO: M8 1,25; M10 1,5; M12 1,75; M16 2,0; M20 2,5).
    Размер для номеров без обозначения (6643-11-4641, 6143-…, 561-…) — ОЦЕНКА. Точные точки установки крепежа —
    НЕТ ДАННЫХ: крепёж стоит на поверхности, шпилька проходит в отверстие основания (отверстие вырезано булевой операцией).

Масса (o["mass"], кг): объём модели × плотность — металл 7850, резина/пластик/фильтр 1150 (фильтрующий элемент —
ОЦЕНКА: бумага/фильтр приближён по правилу). Трубы поручней моделируются сплошными, а вес берётся по стенке 2,5 мм.
Вес узла по мануалу не найден (поиск по тексту SRU-мануала HD785-7 — без результатов), поэтому везде объём × ρ.
"""
import sys, os, math, json
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
from mlib import B, reset, std_mats, collection, tube, cut, join, write_parts, export_detail_glb

STEEL, RUBBER = 7850.0, 1150.0

# ---- палуба (hd785.py) ----
DECK = 3.20
PL = 0.006                      # лист, ОЦЕНКА
SKH = 0.080                     # обечайка, ОЦЕНКА
DZ0, DZ1 = 1.87, 4.48
DXR, XS, DW = -2.75, 0.0, 3.18  # правая −2,75…0; левая 0…3,18 (стык — ОЦЕНКА)
RXR, RXL, RZF = -2.70, 3.13, 4.43
ZA, ZM = 2.00, 3.20
ZB = 3.60                       # место раскоса на среднем поручне
TR, TW = 0.0135, 0.0025         # труба Ø27 × 2,5
CLT = 0.005                     # толщина опорного зажима
Y0 = DECK + CLT + TR            # низ стойки (касание зажима)
H1, H2 = DECK + 1.00, DECK + 0.50
HF = 1.0 - ((TR - TW) / TR) ** 2   # доля материала трубы (масса по стенке)
ZC, YC = 3.62, DECK + 0.37      # воздухоочистители: центр по z, высота оси
AC_X = (-2.25, -1.62, -0.99)

# ---- крепёж (мм): AF, высота головки k, шаг резьбы, номинальный диаметр ----
BOLT = {8: (13.0, 5.3, 1.25), 10: (16.0, 6.4, 1.5), 12: (18.0, 7.5, 1.75), 16: (24.0, 10.0, 2.0), 20: (30.0, 12.5, 2.5)}
WASH = {10: (10.5, 20.0, 2.0), 12: (13.0, 24.0, 2.5), 16: (17.0, 30.0, 3.0), 20: (21.0, 37.0, 3.0)}  # ID, OD, t
NUT = {10: (16.0, 8.0), 12: (18.0, 10.8)}   # AF, высота (ISO 4032)
AX = {'y': ((0, 1, 0), (1, 0, 0), (0, 0, 1)), 'z': ((0, 0, 1), (1, 0, 0), (0, 1, 0)), 'x': ((1, 0, 0), (0, 1, 0), (0, 0, 1))}
REG = Counter()
MAT = {}


# ================= примитивы (bmesh, координаты Godot) =================
def _bv(bm, p):
    return bm.verts.new(B(*p))


def ap_rev(bm, poly, c, axis='y', n=16):
    """Тело вращения: замкнутый контур poly из (радиус, координата вдоль оси от точки c)."""
    d, u, v = AX[axis]
    rings = []
    for (r, a) in poly:
        if r < 1e-9:
            rings.append([_bv(bm, [c[i] + a * d[i] for i in range(3)])] * n)
        else:
            rings.append([_bv(bm, [c[i] + a * d[i] + r * (math.cos(2 * math.pi * k / n) * u[i] + math.sin(2 * math.pi * k / n) * v[i])
                                   for i in range(3)]) for k in range(n)])
    P = len(poly)
    for i in range(P):
        j = (i + 1) % P
        for k in range(n):
            k2 = (k + 1) % n
            q = (rings[i][k], rings[i][k2], rings[j][k2], rings[j][k])
            if len(set(q)) == 4:
                try:
                    bm.faces.new(q)
                except ValueError:
                    pass


def ap_prism(bm, pts2d, c, axis='y', L=0.01):
    """Призма: многоугольник pts2d (в плоскости u,v оси axis), длина L вдоль оси, центр c."""
    d, u, v = AX[axis]
    bot = [_bv(bm, [c[i] - d[i] * L / 2 + s * u[i] + t * v[i] for i in range(3)]) for (s, t) in pts2d]
    top = [_bv(bm, [c[i] + d[i] * L / 2 + s * u[i] + t * v[i] for i in range(3)]) for (s, t) in pts2d]
    n = len(pts2d)
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))


def hexp(af):
    rc = af / math.sqrt(3.0)
    return [(rc * math.cos(math.radians(60 * k)), rc * math.sin(math.radians(60 * k))) for k in range(6)]


def ap_obb(bm, c, half, tilt=0.0):
    """Параллелепипед: центр c, полуразмеры half = (вдоль x, толщина, вдоль z'); tilt — наклон вокруг оси x."""
    Yp = (0.0, math.cos(tilt), math.sin(tilt))
    Zp = (0.0, -math.sin(tilt), math.cos(tilt))
    P = []
    for ix in (-1, 1):
        for iy in (-1, 1):
            for iz in (-1, 1):
                P.append(_bv(bm, [c[i] + ix * half[0] * (1.0 if i == 0 else 0.0) + iy * half[1] * Yp[i] + iz * half[2] * Zp[i]
                                  for i in range(3)]))
    # порядок вершин: индекс = 4*(ix>0) + 2*(iy>0) + (iz>0)
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        try:
            bm.faces.new([P[k] for k in q])
        except ValueError:
            pass


def ap_oval_ring(bm, outer, inner, c, L):
    """Кольцо между двумя контурами одинаковой длины (в плоскости x,z), высота L по y (окантовка люка)."""
    n = len(outer)
    ob = [_bv(bm, [c[0] + s, c[1] - L / 2, c[2] + t]) for (s, t) in outer]
    ot = [_bv(bm, [c[0] + s, c[1] + L / 2, c[2] + t]) for (s, t) in outer]
    ib = [_bv(bm, [c[0] + s, c[1] - L / 2, c[2] + t]) for (s, t) in inner]
    it = [_bv(bm, [c[0] + s, c[1] + L / 2, c[2] + t]) for (s, t) in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ib[i], it[i], it[j], ib[j]))
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))


def dome_poly(a_r, h, t, n=10):
    """Колпак: тонкая сферическая шапка, основание радиуса a_r на a = 0, высота h, толщина t (контур (r, a))."""
    Rs = (a_r * a_r + h * h) / (2 * h)
    ac = h - Rs
    tm = math.asin(a_r / Rs)
    outer = [(Rs * math.sin(tm * k / (n - 1)), ac + Rs * math.cos(tm * k / (n - 1))) for k in range(n)]
    Ri = Rs - t
    inner = [(Ri * math.sin(tm * k / (n - 1)), ac + Ri * math.cos(tm * k / (n - 1))) for k in reversed(range(n))]
    return outer + inner


def rounded(pts, R, n=8):
    """Скругление углов трубы: квадратичная дуга в каждом изломе; R = 0 — без скругления."""
    if R <= 0:
        return [tuple(p) for p in pts]
    out = [tuple(pts[0])]
    for i in range(1, len(pts) - 1):
        P = Vector(pts[i]); A = Vector(pts[i - 1]); Bq = Vector(pts[i + 1])
        d1 = A - P; d2 = Bq - P
        t = min(R, 0.45 * d1.length, 0.45 * d2.length)
        if t <= 1e-6:
            out.append(tuple(P))
            continue
        q0 = P + d1.normalized() * t
        q2 = P + d2.normalized() * t
        for k in range(n + 1):
            s = k / n
            out.append(tuple((1 - s) ** 2 * q0 + 2 * (1 - s) * s * P + s * s * q2))
    out.append(tuple(pts[-1]))
    return out


def mk(coll, name, fn, material):
    """Объект из bmesh: fn(bm) добавляет геометрию в мировых координатах Godot."""
    bm = bmesh.new()
    fn(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if material is not None:
        ob.data.materials.append(material)
    return ob


def drill(coll, ob, pts, r, y0, y1):
    """Отверстия радиуса r вдоль y в детали ob по точкам (x, z): вырез булевой операцией."""
    for (x, z) in pts:
        cu = mk(coll, "cutter", lambda bm: ap_rev(bm, [(0.0, y0), (r, y0), (r, y1), (0.0, y1)], (x, 0.0, z), 'y', 12), None)
        cut(ob, cu)


def _vol(o):
    me = o.data
    v = 0.0
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            v += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
    return abs(v)


def reg(coll, fig, pn, tag, comps, rho):
    """Одна позиция каталога = один объект (части склеиваются). comps — [(объект, доля материала)].
    Имя «метка@номер@рисунок»; без номера каталога — «метка@(без номера) Название@рисунок». Масса = Σ объём·доля·ρ."""
    m = sum(_vol(o) * f for o, f in comps) * rho
    ob = comps[0][0] if len(comps) == 1 else join(coll, "tmp", [o for o, _ in comps])
    ob.name = "%s@%s@%s" % (tag, pn, fig)
    ob["mass"] = round(m, 4)
    REG[(fig, pn)] += 1
    return ob


# ================= крепёж =================
def washer(coll, d, x, y0, z):
    idd, od, t = WASH[d]
    return mk(coll, "washer", lambda bm: ap_rev(bm, [(idd / 2000, y0), (od / 2000, y0), (od / 2000, y0 + t / 1000),
                                                    (idd / 2000, y0 + t / 1000)], (x, 0.0, z), 'y', 20), MAT["zinc"])


def bolt(coll, d, x, y_low, y_top, z):
    """Болт с головкой вверх: шпилька от y_low до y_top, головка ISO 4017 над ней."""
    af, k, _ = BOLT[d]
    rs = d / 2000.0                 # радиус шпильки (d — номинальный диаметр, мм)
    def fn(bm):
        ap_rev(bm, [(0.0, y_low), (rs, y_low), (rs, y_top), (0.0, y_top)], (x, 0.0, z), 'y', 12)
        ap_prism(bm, hexp(af / 1000.0), (x, y_top + k / 2000.0, z), 'y', k / 1000.0)
    ob = mk(coll, "bolt", fn, MAT["zinc"])
    ob["thread_pitch_mm"] = BOLT[d][2]        # шаг резьбы (оборот = шаг вдоль оси, механика в игре)
    return ob


def nut(coll, d, x, y0, z, bore=True):
    af, m = NUT[d]
    ob = mk(coll, "nut", lambda bm: ap_prism(bm, hexp(af / 1000.0), (x, y0 + m / 2000.0, z), 'y', m / 1000.0), MAT["zinc"])
    ob["thread_pitch_mm"] = BOLT[d][2]
    if bore:
        drill(coll, ob, [(x, z)], d / 2000.0 + 0.0005, y0 - 0.001, y0 + m / 1000.0 + 0.001)
    return ob


def bw(C, F, x, z, d, y_low, y_wash, bpn, btag, wpn, wtag):
    """Болт с шайбой: шайба на высоте y_wash, шпилька от y_low (проходит отверстие основания), головка сверху."""
    t = WASH[d][2] / 1000.0
    w = washer(C, d, x, y_wash, z)
    reg(C, F, wpn, wtag, [(w, 1.0)], STEEL)
    b = bolt(C, d, x, y_low, y_wash + t, z)
    reg(C, F, bpn, btag, [(b, 1.0)], STEEL)


def nut_stack(C, F, x, z, bpn, btag, wlo, wlo_tag, npn, ntag, whi, whi_tag):
    """Стопор на поверхности (M12): шайба, гайка, шайба, болт сверху (шпилька в отверстии гайки)."""
    t = WASH[12][2] / 1000.0
    m = NUT[12][1] / 1000.0
    w1 = washer(C, 12, x, DECK, z); reg(C, F, wlo, wlo_tag, [(w1, 1.0)], STEEL)
    n1 = nut(C, 12, x, DECK + t, z, bore=True); reg(C, F, npn, ntag, [(n1, 1.0)], STEEL)
    w2 = washer(C, 12, x, DECK + t + m, z); reg(C, F, whi, whi_tag, [(w2, 1.0)], STEEL)
    b = bolt(C, 12, x, DECK + t, DECK + 2 * t + m, z); reg(C, F, bpn, btag, [(b, 1.0)], STEEL)


# ================= платформа =================
def plate_obj(coll, x0, x1):
    cx, hx = (x0 + x1) / 2, (x1 - x0) / 2
    cz, hz = (DZ0 + DZ1) / 2, (DZ1 - DZ0) / 2
    hs = SKH - PL
    yc = DECK - PL - hs / 2
    def fn(bm):
        ap_obb(bm, (cx, DECK - PL / 2, cz), (hx, PL / 2, hz))
        ap_obb(bm, (x1 - 0.003, yc, cz), (0.003, hs / 2, hz))
        ap_obb(bm, (x0 + 0.003, yc, cz), (0.003, hs / 2, hz))
        ap_obb(bm, (cx, yc, DZ0 + 0.003), (hx, hs / 2, 0.003))
        ap_obb(bm, (cx, yc, DZ1 - 0.003), (hx, hs / 2, 0.003))
    return mk(coll, "plate", fn, MAT["yellow"])


def clamp_obj(coll, x, z, along):
    """Опорный зажим поручня: пластина на платформе с двумя отверстиями под болты M16."""
    hx, hz = (0.025, 0.05) if along == 'z' else (0.05, 0.025)
    ob = mk(coll, "clamp", lambda bm: ap_obb(bm, (x, DECK + CLT / 2, z), (hx, CLT / 2, hz)), MAT["steel"])
    holes = [(x, z + 0.035), (x, z - 0.035)] if along == 'z' else [(x + 0.035, z), (x - 0.035, z)]
    drill(coll, ob, holes, 0.0085, DECK - 0.001, DECK + CLT + 0.001)
    return ob, holes


def rail(coll, pts, R=0.12):
    return tube(coll, "rail", rounded(pts, R), TR, MAT["black"], seg=10)


def build_platform(C, M):
    MAT.update({"yellow": M["yellow"], "black": M["black"], "zinc": M["zinc"], "steel": M["steel"], "rubber": M["rubber"]})
    REG.clear()
    rub = MAT["rubber"]
    st = MAT["steel"]

    # ---------- 086001 / 086005: платформа L.H. и R.H. ----------
    reg(C, 'L3100-086001', '561-98-8A140', 'Платформа L.H.', [(plate_obj(C, XS, DW), 1.0)], STEEL)
    reg(C, 'L3100-086005', '561-85-8A151', 'Платформа R.H.', [(plate_obj(C, DXR, XS), 1.0)], STEEL)

    # ---------- 086002: внутренние детали воздухоочистителя (3 шт.) ----------
    F = 'L3100-086002'
    for xi in AC_X:
        body = mk(C, "body", lambda bm, xi=xi: (
            ap_rev(bm, [(0.268, -0.475), (0.27, -0.475), (0.27, 0.475), (0.268, 0.475)], (xi, YC, ZC), 'z', 28),
            ap_rev(bm, [(0.12, 0.471), (0.268, 0.471), (0.268, 0.475), (0.12, 0.475)], (xi, YC, ZC), 'z', 28)), st)
        reg(C, F, '6217-81-7112', 'Корпус воздухоочистителя', [(body, 1.0)], STEEL)
        oring = mk(C, "oring", lambda bm, xi=xi: ap_rev(bm, [(0.262 + 0.005 * math.cos(2 * math.pi * k / 12),
                                                              -0.470 + 0.005 * math.sin(2 * math.pi * k / 12)) for k in range(12)],
                                                       (xi, YC, ZC), 'z', 24), rub)
        reg(C, F, '600-184-1671', 'Кольцо уплотнительное', [(oring, 1.0)], RUBBER)
        elem = mk(C, "element", lambda bm, xi=xi: ap_rev(bm, [(0.19, -0.35), (0.20, -0.35), (0.20, 0.35), (0.19, 0.35)],
                                                        (xi, YC, ZC - 0.110), 'z', 28), rub)
        reg(C, F, '600-185-6110', 'Фильтрующий элемент', [(elem, 1.0)], RUBBER)
        c1 = mk(C, "element_safe", lambda bm, xi=xi: ap_rev(bm, [(0.115, -0.30), (0.12, -0.30), (0.12, 0.30), (0.115, 0.30)],
                                                           (xi, YC, ZC), 'z', 24), rub)
        reg(C, F, '(без номера) Element', 'Элемент безопасности', [(c1, 1.0)], RUBBER)
        cov = mk(C, "cover", lambda bm, xi=xi: ap_rev(bm, [(0.05, -0.478), (0.27, -0.478), (0.27, -0.475), (0.05, -0.475)],
                                                     (xi, YC, ZC), 'z', 28), st)
        reg(C, F, '600-184-1611', 'Крышка воздухоочистителя', [(cov, 1.0)], STEEL)
        vlv = mk(C, "valve", lambda bm, xi=xi: ap_rev(bm, [(0.0, -0.02), (0.02, -0.02), (0.02, 0.02), (0.0, 0.02)],
                                                     (xi, YC - 0.25, ZC - 0.498), 'z', 16), rub)
        reg(C, F, '600-184-1350', 'Клапан вакуумный', [(vlv, 1.0)], RUBBER)

    # ---------- 086003: детали воздухоочистителя ----------
    F = 'L3100-086003'
    for xi in AC_X:
        cap = mk(C, "cap", lambda bm, xi=xi: ap_rev(bm, dome_poly(0.30, 0.12, 0.003), (xi, YC, ZC + 0.475), 'z', 24), rub)
        reg(C, F, '600-181-3960', 'Колпак воздухоочистителя', [(cap, 1.0)], RUBBER)
    for xi in AC_X:
        for zb in (ZC - 0.355, ZC + 0.325):
            band = mk(C, "band", lambda bm, xi=xi, zb=zb: ap_rev(bm, [(0.2715, -0.015), (0.273, -0.015), (0.273, 0.015),
                                                                   (0.2715, 0.015)], (xi, YC, zb), 'z', 40), st)
            reg(C, F, '6151-11-9970', 'Хомут', [(band, 1.0)], STEEL)
            hb = mk(C, "band_bolt", lambda bm, xi=xi, zb=zb: ap_prism(bm, hexp(13.0 / 1000.0), (xi, YC + 0.273 + 0.0053, zb), 'y', 0.0053),
                    MAT["zinc"])
            reg(C, F, '6643-11-4641', 'Болт хомута', [(hb, 1.0)], STEEL)
    # кронштейны: экран (лист 3 мм), 2 стойки, 2 лапы с отверстиями под болты M12
    bracket_bolts = [[25, 25, 30, 30], [25, 25, 30, 30], [30, 30, 30, 30]]
    for bi, xi in enumerate(AC_X):
        xf = (xi - 0.16, xi + 0.16)
        def br(bm, xi=xi, xf=xf):
            ap_obb(bm, (xi, DECK + 0.0985, ZC), (0.18, 0.0015, 0.15))
            for x_f in xf:
                ap_obb(bm, (x_f, DECK + 0.0505, ZC), (0.002, 0.0465, 0.02))
                ap_obb(bm, (x_f, DECK + 0.002, ZC), (0.03, 0.002, 0.02))
        bo = mk(C, "bracket", br, st)
        holes = [(x_f + s * 0.015, ZC) for x_f in xf for s in (-1, 1)]
        drill(C, bo, holes, 0.0065, DECK - 0.001, DECK + 0.005)
        reg(C, F, '561-98-81520', 'Кронштейн экрана', [(bo, 1.0)], STEEL)
        for hi, (x, z) in enumerate(holes):
            L = bracket_bolts[bi][hi]
            pn = '01010-81225' if L == 25 else '01010-81230'
            bw(C, F, x, z, 12, DECK, DECK + 0.004, pn, 'Болт M12x%d' % L, '01643-31232', 'Шайба M12')
    grom = mk(C, "grommet", lambda bm: ap_rev(bm, [(0.0, DECK), (0.03, DECK), (0.03, DECK + 0.012), (0.0, DECK + 0.012)],
                                             (-0.25, 0.0, 1.95), 'y', 24), rub)
    reg(C, F, '08037-02512', 'Втулка резиновая', [(grom, 1.0)], RUBBER)
    for zz in (2.45, 3.70):
        k24 = range(24)
        outer = [(0.07 * math.cos(2 * math.pi * k / 24), 0.035 * math.sin(2 * math.pi * k / 24)) for k in k24]
        inner = [(0.055 * math.cos(2 * math.pi * k / 24), 0.022 * math.sin(2 * math.pi * k / 24)) for k in k24]
        fin = mk(C, "finisher", lambda bm, zz=zz: ap_oval_ring(bm, outer, inner, (-0.50, DECK + 0.003, zz), 0.006), rub)
        reg(C, F, '22T-46-23240', 'Окантовка люка', [(fin, 1.0)], RUBBER)

    # ---------- 086004A: детали платформы (крепёж, крышки, скоба) ----------
    F = 'L3100-086004A'
    for (x, z) in [(-2.40, 2.05), (-2.40, 4.30), (-0.30, 2.05), (-0.30, 4.30), (1.00, 1.98), (2.90, 4.30)]:
        bw(C, F, x, z, 20, DECK, DECK, '01010-82045', 'Болт M20x45', '01643-32060', 'Шайба M20')
        top = DECK + 0.003 + 12.5 / 1000.0
        cap = mk(C, "cap20", lambda bm, x=x, z=z, top=top: ap_rev(bm, dome_poly(0.0185, 0.008, 0.0015), (x, top, z), 'y', 16), rub)
        reg(C, F, '09415-05016', 'Колпачок болта', [(cap, 1.0)], RUBBER)
    for (x, z) in [(-1.36, 2.22), (-1.04, 2.22), (-1.36, 2.38), (-1.04, 2.38), (0.50, 4.43), (0.70, 4.43), (0.90, 4.43), (1.10, 4.43)]:
        bw(C, F, x, z, 12, DECK + 0.003, DECK + 0.003, '01010-81235', 'Болт M12x35', '01643-31232', 'Шайба M12')
    cov6 = mk(C, "cover6", lambda bm: ap_obb(bm, (-1.20, DECK + 0.0015, 2.30), (0.22, 0.0015, 0.15)), st)
    reg(C, F, '561-54-86542', 'Крышка платформы', [(cov6, 1.0)], STEEL)
    for (x, z) in [(-1.62, 2.60), (-0.99, 2.60)]:
        clip = mk(C, "clip", lambda bm, x=x, z=z: ap_rev(bm, [(0.017, DECK), (0.02, DECK), (0.02, DECK + 0.012), (0.017, DECK + 0.012)],
                                                       (x, 0.0, z), 'y', 20), st)
        reg(C, F, '07283-33442', 'Скоба трубная', [(clip, 1.0)], STEEL)
    for x in (1.30, 1.50, 1.70, 1.86):
        w = washer(C, 10, x, DECK + 0.003, 4.43)
        reg(C, F, '01643-31032', 'Шайба M10', [(w, 1.0)], STEEL)
        n_ = nut(C, 10, x, DECK + 0.005, 4.43, bore=False)
        reg(C, F, '01597-01009', 'Гайка M10', [(n_, 1.0)], STEEL)
    cov10 = mk(C, "cover10", lambda bm: ap_obb(bm, (1.15, DECK + 0.0015, 4.43), (0.75, 0.0015, 0.03)), st)
    reg(C, F, '561-54-8A991', 'Крышка носка', [(cov10, 1.0)], STEEL)
    for k in range(6):
        x = 0.50 + 0.22 * k
        bw(C, F, x, 4.36, 10, DECK, DECK, '01010-81025', 'Болт M10x25', '01643-31032', 'Шайба M10')

    # ---------- 086006: брызговик ----------
    F = 'L3100-086006'
    th = math.atan2(0.30, 0.22)
    cg = (-2.06, DECK - 0.18, 4.51)     # сдвиг от боковой решётки радиатора (grille_side, x до −1,56)
    gd = mk(C, "guard_mud", lambda bm: ap_obb(bm, cg, (0.425, 0.0015, 0.186), th), MAT["yellow"])
    reg(C, F, '561-54-67160', 'Брызговик', [(gd, 1.0)], STEEL)
    off = -0.003
    cp = (cg[0], cg[1] + off * math.cos(th), cg[2] + off * math.sin(th))
    pl = mk(C, "plate_mud", lambda bm: ap_obb(bm, cp, (0.36, 0.0015, 0.14), th), MAT["steel"])
    reg(C, F, '561-54-81560', 'Накладка брызговика', [(pl, 1.0)], STEEL)
    for k in range(7):
        bw(C, F, -2.40 + 0.15 * k, 4.36, 12, DECK, DECK, '01010-D1235', 'Болт M12x35', '01643-71232', 'Шайба M12')

    # ---------- 086007: поручень (21 позиция) ----------
    F = 'L3100-086007'
    # 1: U-образное ограждение у переднего края (две стойки) + средний поручень
    g1a = rail(C, [(-1.45, Y0, RZF), (-1.45, H1, RZF), (-0.45, H1, RZF), (-0.45, Y0, RZF)], 0.12)
    g1b = rail(C, [(-1.45, H2, RZF), (-0.45, H2, RZF)], 0)
    reg(C, F, '561-54-81784', 'Ограждение (передний)', [(g1a, HF), (g1b, HF)], STEEL)
    # 2: рама правого борта (U, средний поручень, средняя стойка)
    g2a = rail(C, [(RXR, Y0, ZA), (RXR, H1, ZA), (RXR, H1, RZF), (RXR, Y0, RZF)], 0.12)
    g2b = rail(C, [(RXR, H2, ZA), (RXR, H2, RZF)], 0)
    g2c = rail(C, [(RXR, Y0, ZM), (RXR, H1, ZM)], 0)
    reg(C, F, '561-54-81754', 'Ограждение (правый борт)', [(g2a, HF), (g2b, HF), (g2c, HF)], STEEL)
    # 3: поручень левого борта (гнутьё у кабины)
    g3 = rail(C, [(RXL, Y0, ZA), (RXL, H1, ZA), (RXL, H1, RZF), (RXL, H2, RZF)], 0.12)
    reg(C, F, '561-54-81792', 'Ограждение (левый борт)', [(g3, HF)], STEEL)
    # 13: раскос от среднего поручня к лапе на платформе
    stay = rail(C, [(RXR + 0.0335, H2, ZB), (RXR + 0.14, Y0, ZB)], 0)
    foot = mk(C, "stay_foot", lambda bm: ap_obb(bm, (RXR + 0.14, DECK + 0.002, ZB), (0.035, 0.002, 0.045)), st)
    drill(C, foot, [(RXR + 0.14 + sx * 0.022, ZB + sz * 0.028) for sx in (-1, 1) for sz in (-1, 1)], 0.0065, DECK - 0.001, DECK + 0.005)
    reg(C, F, '561-54-86981', 'Раскос', [(stay, HF), (foot, 1.0)], STEEL)
    # 18: распорная втулка на среднем поручне
    sl = mk(C, "sleeve", lambda bm: ap_rev(bm, [(TR + 0.0002, -0.02), (0.02, -0.02), (0.02, 0.02), (TR + 0.0002, 0.02)],
                                           (RXR, H2, ZB), 'z', 20), st)
    reg(C, F, '6143-11-5630', 'Втулка распорная', [(sl, 1.0)], STEEL)
    # 21: резиновая заглушка на платформе
    gm = mk(C, "grommet_h", lambda bm: ap_rev(bm, [(0.0, DECK), (0.03, DECK), (0.03, DECK + 0.010), (0.0, DECK + 0.010)],
                                             (1.80, 0.0, 2.00), 'y', 20), rub)
    reg(C, F, '08037-03614', 'Заглушка резиновая', [(gm, 1.0)], RUBBER)
    # 8 и 9/10: опорные зажимы (6) с болтами M16 и шайбами
    clamps = [(-1.45, RZF, 'x'), (-0.45, RZF, 'x'), (RXR, ZA, 'z'), (RXR, ZM, 'z'), (RXR, RZF, 'z'), (RXL, ZA, 'z')]
    for (x, z, al) in clamps:
        cl, holes = clamp_obj(C, x, z, al)
        reg(C, F, '561-54-61910', 'Зажим поручня', [(cl, 1.0)], STEEL)
        for (hx_, hz_) in holes:
            bw(C, F, hx_, hz_, 16, DECK, DECK + CLT, '01010-81635', 'Болт M16x35', '01643-31645', 'Шайба M16')
    # 4–7: стопоры у правого края (болт, гайка, 2 шайбы)
    for (x, z) in [(3.01, 3.05), (3.01, 3.90), (3.01, 4.20)]:
        nut_stack(C, F, x, z, '01010-81245', 'Болт M12x45', '01643-31232', 'Шайба M12', '01580-11210', 'Гайка M12',
                  '01643-31232', 'Шайба M12')
    # 14–17: стопоры у левого края
    for (x, z) in [(-2.45, 2.95), (-1.90, 2.95)]:
        nut_stack(C, F, x, z, '01010-81245', 'Болт M12x45', '01643-31232', 'Шайба M12', '01580-11210', 'Гайка M12',
                  '01643-31232', 'Шайба M12')
    # 11–12: два болта к опоре G3
    for (x, z) in [(3.01, 2.60), (3.01, 2.90)]:
        bw(C, F, x, z, 12, DECK, DECK, '01010-81230', 'Болт M12x30', '01643-31232', 'Шайба M12')
    # 19–20: четыре болта лапы раскоса
    for sx in (-1, 1):
        for sz in (-1, 1):
            bw(C, F, RXR + 0.14 + sx * 0.022, ZB + sz * 0.028, 12, DECK, DECK + 0.004, '01010-81230', 'Болт M12x30',
               '01643-31232', 'Шайба M12')

    # ---------- 086008: защита носка R.H. (три листа на заднем крае правой платформы) ----------
    F = 'L3100-086008'
    for (cx, pn) in [(-2.30, '561-54-87930'), (-1.45, '561-54-87920'), (-0.60, '561-54-87891')]:
        def toe(bm, cx=cx):
            ap_obb(bm, (cx, DECK + 0.03, 1.92), (0.40, 0.03, 0.002))
            ap_obb(bm, (cx, DECK + 0.002, 1.9335), (0.40, 0.002, 0.0125))
        tg = mk(C, "toe", toe, MAT["yellow"])
        reg(C, F, pn, 'Защита носка', [(tg, 1.0)], STEEL)
        for dx in (-0.25, 0.25):
            bw(C, F, cx + dx, 1.90, 10, DECK, DECK, '01010-81025', 'Болт M10x25', '01643-31032', 'Шайба M10')
    return REG


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_platform'
    os.makedirs(OUT, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("platform")
    build_platform(C, M)
    objs = [o for o in C.objects if o.type == 'MESH']
    write_parts(objs, os.path.join(OUT, "platform.glb.parts.json"))
    threads = [{"name": o.name, "pitch_mm": o["thread_pitch_mm"]} for o in objs if "thread_pitch_mm" in o.keys()]
    with open(os.path.join(OUT, "platform.threads.json"), "w", encoding="utf-8") as f:
        json.dump(threads, f, ensure_ascii=False)
    export_detail_glb(C, os.path.join(OUT, "platform_detail.glb"))
    print("PLATFORM OK объектов:", len(objs), "позиций:", sum(REG.values()), flush=True)
