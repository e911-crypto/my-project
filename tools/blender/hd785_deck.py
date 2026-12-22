"""Komatsu HD785-7 — задние опоры J3210-009001 и правая палуба L3100-086001…008: платформы 561-98-8A140 (внутренняя, с тремя
воздухоочистителями) и 561-85-8A151 (наружная, с поручнями), брызговик, бортики, крышки, весь крепёж.
Таблица размеров — docs/measure/deck_R_L3100.md (константы ниже ссылаются на её строки в квадратных скобках).

Каталог LinkOne: J3210-009001 (рис. 444), L3100-086001 (632), 086002 (633), 086003 (635), 086004A (637), 086005 (638),
086006 (641), 086007 (642), 086008 (643). Места: GEN00119-01 стр. 50 и 85, чертёж SRU05900 стр. 70, фото 4_right_IMG_1619.
Не входит (следующие узлы): насос автосмазки L3100-086009…011, зеркала 561-54-80900 (L3320), трубы впуска от выходов
очистителей (B0000-015010 рис. 162, J3410-002001 рис. 494), кабина K0200 на задних вязких опорах.

Оси машины: x — влево (+), y — вверх от грунта, z — вперёд; Blender X = x, Y = −z, Z = y (hd785_frame._bl).
Проба отдельно:  PYTHONPATH=<scratchpad>/bpy_site python3 tools/blender/hd785_deck.py -- <папка>
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Quaternion
import hd785_frame as F
import hd785_fastener as FST
import hd785_frame_dims as FD                 # стыки рамы v3
from hd785_frame import _bl, _prism_zy, _prism_uv, _prism_xz, _circ, _rev
from hd785_front_support import box, rev, bolt_w, hexa

STEEL, RUBBER, PLASTIC, PAPER = 7850.0, 1150.0, 1200.0, 350.0
G444, G01, G02, G03, G04, G05, G06, G07, G08 = ("J3210-009001", "L3100-086001", "L3100-086002", "L3100-086003", "L3100-086004A",
                                                "L3100-086005", "L3100-086006", "L3100-086007", "L3100-086008")

# ---- задние опоры  [«Задняя опора L.H. 8A780», «Задняя опора R.H. 81795», «Задние вязкие опоры кабины»] ----
ZC, YC, FLW = FD.FL_ZC, FD.FL_YC, 2 * FD.FL_HALF   # рама v3 (22.12.2026): 2,027; 2,925; было 1,9975; 2,987
                                            # прежняя запись:           # центр и сторона фланцев поперечины рамы ([Р]); 21.12.2026: было 2,1755 — короб
                                            # поперечины был 0,82 м по z (фланцы съехали вперёд на 0,178); по мануалу [М] стр. 159
                                            # фланец z 1,77…2,23 (patch_topcross.py, docs/measure/exhaust_J3510.md)
BZ = (ZC - 0.15, ZC + 0.15)                 # ширина балок по z — внутри кольца болтов фланца
RL = dict(x0=FD.FL_L_X, x1=FD.FL_L_X + 0.046, xe=2.70, y0=2.80, ye=2.945, y1=3.14, t=0.012, tt=0.025)   # y0 / ye — низ балки у фланца и у конца: рис. 444, балка сужается наружу (было 2,84 постоянно)
#    # фланец 46 мм: конец болта М24×75 вровень с тылом
                                                                                 # фланца рамы (за ним стенка портала 22 мм — проверка 20.12.2026)
SLOT_ZC, SLOT_XC, SLOT_L, SLOT_W = 1.9775, -1.965, 0.660, 0.19   # рис. 444: 0,6 длины швеллера; было x −1,7275, длина 1,125 при фланце на −1,155
#    # прорезь опоры R.H. под трубу выпуска (x −1,165…−2,29: у фланца открыта —
                                                                 # верх трубы Ø203 выходит в прорезь сразу за фланцем) — ОЦЕНКА по рис. 444
EXH_PLATE_BOLTS = [(-2.135, 1.866), (-1.985, 1.866), (-1.795, 1.866), (-1.645, 1.866)]   # = hd785_exhaust_pipe.PLATE_BOLTS
RR = dict(x0=FD.FL_R_X, x1=FD.FL_R_X - 0.020, xe=-2.70, y1=3.02, yb0=2.78, yb1=2.90, t=0.010)
CAB_MX = (1.225, 2.55)
# ---- платформы  [«Палуба», «Платформа 8A151», «Платформа 8A140», «Рёбра платформ»] ----
DECK_B, DECK_T, TS, LIP = 3.02, 3.10, 0.006, 0.040
ZFD, XJ = 4.505, -1.565                     # передняя кромка и стык платформ: по IMG_1612 × IMG_1591 (хомуты стоек z 4,506…4,552) и рис. 642
                                            # (масштаб по стойкам x −2,243 и −1,686); 22.12.2026, было 4,62 и −1,70
PO = [(-2.72, 2.18), (-2.57, 2.03), (XJ, 2.03), (XJ, ZFD), (-2.72, ZFD)]
PI = [(XJ, 2.03), (-1.16, 2.03), (-1.16, 2.22), (-0.95, 2.22), (-0.95, 3.78), (-1.15, 3.78), (-1.15, ZFD), (XJ, ZFD)]
# вырез 8A140 в заднем внутреннем углу — по [К] 632 ≈ 0,21 × 0,19 м (x −1,16…−0,95, z 2,03…2,22), над кронштейном 561-46-81980 — проход трубы
# выпуска J3510 к кузову; 21.12.2026: был 0,24 × 0,59 (до z 2,62), чтобы обойти слишком глубокую поперечину рамы
RIB_O, RIB_I = (2.72, 3.40, 4.05), (3.00, 3.45, 4.20)
M20_I = [(-1.30, 4.38), (-1.50, 4.38), (-1.35, 2.09), (-1.50, 2.09)]     # [«Болты М20×45 платформ»]; задние — в швеллер опоры R.H.
                                                                         # (z 1,85…2,15 после переноса фланцев; было 2,18)
M20_O = [(-2.50, 4.38), (-2.45, 2.09)]
JOINT_Z, JOINT_Y = (2.20, 2.55, 2.90, 3.25, 3.60, 3.95, 4.20, 4.42), 3.058   # [«Болты М12×35 между платформами»]
# ---- воздухоочистители  [«Воздухоочиститель», «Очистители: z центров», «Ложемент», «Вход очистителя и колпак»] ----
AC_Z = (2.46, 2.88, 3.30)                   # 22.12.2026: по отметке заказчика IMG_2642 (торец переднего очистителя: пкс 399…427 × 510) — было 2,70 / 3,12 / 3,54
AC_XI, AC_XC, AC_R, AC_Y = -1.24, -1.515, 0.185, 3.365     # наружный торец x −1,72 (было −1,55), верх y 3,49 (было 3,57)
IN_X, IN_DZ, IN_R = -1.53, 0.08, 0.082
OVAL = (-1.09, 2.42, 0.14, 0.05)            # овальное окно с окантовкой 22T-46-23240 ×2 (под шланги насоса автосмазки — ОЦЕНКА)
GROM_I = (-1.48, 3.72)                      # втулка 08037-02512
# ---- поручни, бортики, брызговик, крышки  [«Стойки поручня 81754» … «Брызговик 086006»] ----
RP = 0.017                                  # труба Ø 34 (замер IMG_1612: 26,7…35 мм; было Ø 42,7 — ОЦЕНКА)
XP, ZPF = -2.72 - RP, ZFD + RP             # оси стоек у наружного и переднего борта
POSTS = (2.42, 3.07, 3.72, 4.35)             # IMG_1591: хомуты z 2,58 / 3,12 / 3,79 / 4,40 (лучи одной камеры) — ОЦЕНКА ±0,05
Y_TOP, Y_MID, Y_PB = 4.18, 3.68, 3.03
G1_X, G1_STUB = (-2.243, -1.690), 4.41
G3_STUB, G3_FOOT = 2.335, (-1.80, 2.12)
BR_TOP, BR_FOOT = (3.95, 4.38), (-2.32, 4.40)
J_Y = (4.02, 3.62)                          # стыки 81784 ↔ 81754 (верх, середина); 81792 ↔ 81754 — на 4,02
TOE = {"561-54-87930": ("z", ZFD - 0.015, (-2.40, -1.80)), "561-54-87920": ("x", -2.708, (3.58, 4.455)), "561-54-87891": ("x", -2.708, (2.26, 3.17))}
TOE_B = {"561-54-87930": [(-2.36, ZFD - 0.035), (-1.84, ZFD - 0.035)], "561-54-87920": [(-2.68, 3.62), (-2.68, 4.41)], "561-54-87891": [(-2.68, 2.30), (-2.68, 3.13)]}
MG_X, MG_Z = -2.69, [2.78 + k / 6.0 for k in range(7)]
CV10_X = [-2.62 + k * 0.19 for k in range(6)]
MAST_B = (-2.600, -2.500)                    # болты М12 опоры мачты KOMTRAX в переднем борту (IMG_1591) — ОЦЕНКА шага
GROM_O = (-1.78, 2.32)


# ================================================================ помощники
def _area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))


def inset(poly, d):
    """Смещение контура (x, z) внутрь на d (углы — по биссектрисе)."""
    s = 1.0 if _area(poly) > 0 else -1.0
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-e1.y, e1.x)) * s, Vector((-e2.y, e2.x)) * s
        out.append(tuple(p1 + (n1 + n2) * (d / (1.0 + n1.dot(n2)))))
    return out


def _span(poly, zc):
    """Пары x пересечения контура с прямой z = zc."""
    xs = []
    n = len(poly)
    for i in range(n):
        (xa, za), (xb, zb) = poly[i], poly[(i + 1) % n]
        if (za - zc) * (zb - zc) < 0:
            xs.append(xa + (xb - xa) * (zc - za) / (zb - za))
    xs.sort()
    return [(xs[k], xs[k + 1]) for k in range(0, len(xs) - 1, 2)]


def wnut(bm, p, a, d, t):
    FST.nut(bm, Vector(p), Vector(a), d, t, conv=_bl)


def pipe(bm, pts, r, bend=0.10, seg=20):
    """Труба (сплошное сечение) по ломаной с гибами радиуса bend; торцы закрыты."""
    P = [Vector(p) for p in pts]
    path = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        d1, d2 = b - a, c - b
        l1, l2 = d1.length, d2.length
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        d1.normalize(); d2.normalize()
        ang = d1.angle(d2)
        if ang < 1e-3 or bend <= 0.0:
            path.append(b); continue
        tl = min(bend * math.tan(ang / 2), l1 * 0.45, l2 * 0.45)
        p1, p2 = b - d1 * tl, b + d2 * tl
        for k in range(9):
            t = k / 8.0
            path.append((1 - t) ** 2 * p1 + 2 * (1 - t) * t * b + t * t * p2)
    path.append(P[-1])
    q = [path[0]]
    for p in path[1:]:
        if (p - q[-1]).length > 1e-5:
            q.append(p)
    path = q
    T = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = (ref - T[0] * ref.dot(T[0])).normalized()
    rings = []
    for i, p in enumerate(path):
        if i > 0:
            ax = T[i - 1].cross(T[i])
            if ax.length > 1e-9:
                N = Quaternion(ax.normalized(), T[i - 1].angle(T[i])) @ N
            N = (N - T[i] * N.dot(T[i])).normalized()
        B = T[i].cross(N)
        rings.append([bm.verts.new(_bl(p + (N * math.cos(2 * math.pi * j / seg) + B * math.sin(2 * math.pi * j / seg)) * r)) for j in range(seg)])
    for i in range(len(rings) - 1):
        A, Bq = rings[i], rings[i + 1]
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((A[j], A[k], Bq[k], Bq[j]))
    for ring, p in ((rings[0], path[0]), (rings[-1], path[-1])):
        c = bm.verts.new(_bl(p))
        for j in range(seg):
            bm.faces.new((ring[j], ring[(j + 1) % seg], c))
    return math.pi * r * r * sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))


def hollow(o, vol, r, t=0.0032):
    """Поручень в сетке — сплошное сечение (видимая форма); масса — по кольцу трубы r × t: вычесть заполнение."""
    k = ((r - t) / r) ** 2
    o["mass"] = float(o["mass"] - vol * k * STEEL)
    return o


def plate_uv(bm, o, eu, ev, ew, w, h, t, holes=()):
    """Прямоугольная плита w × h в плоскости (o; eu, ev) толщиной t вдоль ew; holes — [(u, v, r)]."""
    _prism_uv(bm, o, eu, ev, ew, [(0, 0), (w, 0), (w, h), (0, h)], t, [_circ(u, v, r, 16)[::-1] for u, v, r in holes])


def sector_zy(c, r0, r1, a0, a1, n=24):
    """Кольцевой сектор в плоскости (z, y) вокруг c = (z, y); угол от низа (0 — вниз)."""
    out = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        out.append((c[0] + r1 * math.sin(a), c[1] - r1 * math.cos(a)))
    for k in range(n, -1, -1):
        a = a0 + (a1 - a0) * k / n
        out.append((c[0] + r0 * math.sin(a), c[1] - r0 * math.cos(a)))
    return out


def stadium(ca, cb, L, W, n=10):
    """Овал (a, b): длина L вдоль b, ширина W вдоль a."""
    r = W / 2.0
    h = L / 2.0 - r
    out = []
    for k in range(n + 1):
        t = math.pi * k / n
        out.append((ca + r * math.cos(t), cb + h + r * math.sin(t)))
    for k in range(n + 1):
        t = math.pi + math.pi * k / n
        out.append((ca + r * math.cos(t), cb - h + r * math.sin(t)))
    return out


def half_stadium(ca, cb, L, W, s, n=8):
    """Половина контура овала (сторона s по a): от верхней точки через бок к нижней (для U-профиля окантовки)."""
    r = W / 2.0
    h = L / 2.0 - r
    out = [(ca + s * r * math.cos(math.pi / 2 * (1 - k / n)), cb + h + r * math.sin(math.pi / 2 * (1 - k / n))) for k in range(n + 1)]
    out += [(ca + s * r * math.cos(-math.pi / 2 * k / n), cb - h + r * math.sin(-math.pi / 2 * k / n)) for k in range(n + 1)]
    return out


# ================================================================ задние опоры J3210-009001
def _holes18():
    return [(ZC + dz, YC + dy) for dz in (-0.17, -0.102, -0.034, 0.034, 0.102, 0.17) for dy in (-0.185, 0.185)] + \
           [(ZC + dz, YC + dy) for dz in (-0.185, 0.185) for dy in (-0.09, 0.0, 0.09)]


def _holes7():
    return [(ZC + dz, YC + dy) for dz, dy in ((-0.17, 0.185), (0.0, 0.185), (0.17, 0.185), (-0.185, 0.0), (0.185, 0.0), (-0.17, -0.185), (0.17, -0.185))]


def _outl():
    return [(ZC - FLW / 2, YC - FLW / 2), (ZC + FLW / 2, YC - FLW / 2), (ZC + FLW / 2, YC + FLW / 2), (ZC - FLW / 2, YC + FLW / 2)]


def _win():
    return [(ZC - 0.11, YC - 0.12), (ZC - 0.11, YC + 0.12), (ZC + 0.11, YC + 0.12), (ZC + 0.11, YC - 0.12)]


def side_tab(bm, x, y, z, s):
    """Скоба-уголок на боковой стенке (рис. 444: мелкие скобы под хомуты шлангов и жгутов): 50 × 40 × 6, отв. Ø11 — ОЦЕНКА."""
    plate_uv(bm, (x - 0.025, y - 0.02, z), (1, 0, 0), (0, 1, 0), (0, 0, s), 0.05, 0.04, 0.006)
    plate_uv(bm, (x - 0.025, y + 0.014, z + s * 0.006), (1, 0, 0), (0, 0, s), (0, 1, 0), 0.05, 0.034, 0.006, [(0.025, 0.02, 0.0055)])


def rear_supports(coll, M):
    out = []
    # --- L.H. 561-46-8A780: фланец 36 мм, коробчатая балка 0,30 × 0,30 (листы 12, верх 25 с окнами банок и резьбой М20), торец, скобы
    bm = bmesh.new()
    x0, x1, xe, y0, y1, t, tt = RL["x0"], RL["x1"], RL["xe"], RL["y0"], RL["y1"], RL["t"], RL["tt"]
    _prism_zy(bm, _outl(), x0, x1, [_win()] + [_circ(z, y, 0.013, 16)[::-1] for z, y in _holes18()])
    z0, z1 = BZ
    hp = []
    for mx in CAB_MX:
        hp += [_circ(mx, ZC, 0.066, 32)[::-1]] + [_circ(mx + dx, ZC + dz, 0.00875, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)]
    _prism_xz(bm, [(x1, z0), (x1, z1), (xe, z1), (xe, z0)], y1 - tt, y1, hp)
    ye = RL["ye"]; yb = lambda x: y0 + (ye - y0) * (x - x1) / (xe - x1)              # низ балки: наклон по рис. 444
    side = lambda za, zb, q: _prism_uv(bm, (0, 0, za), (1, 0, 0), (0, 1, 0), (0, 0, 1), q, zb - za)
    side(z0, z1, [(x1, yb(x1)), (xe, yb(xe)), (xe, yb(xe) + t), (x1, yb(x1) + t)])
    for za in (z0, z1 - t):
        side(za, za + t, [(x1, yb(x1) + t), (xe, yb(xe) + t), (xe, y1 - tt), (x1, y1 - tt)])
    box(bm, xe - t, xe, yb(xe) + t, y1 - tt, z0 + t, z1 - t)
    for xg in (1.60, 2.05):                                                   # диафрагмы между опорами кабины — ОЦЕНКА
        box(bm, xg, xg + 0.010, yb(xg + 0.010) + t, y1 - tt, z0 + t, z1 - t)
    for xs, s in ((1.45, -1), (2.00, -1), (1.75, 1), (2.30, 1), (2.62, 1)):  # 5 скоб по рис. 444: 2 спереди, 3 сзади
        side_tab(bm, xs, y1 - 0.06, z0 if s < 0 else z1, s)
    out.append(F._obj(coll, M, "support@561-46-8A780@%s" % G444, bm, "black", STEEL, True))
    for z, y in _holes18():
        out += bolt_w(coll, M, G444, "01010-82475", "01643-32460", 0.024, 0.075, Vector((x1, y, z)), (1, 0, 0), 0.004, 0.048)
    # --- R.H. 561-46-81795: фланец 20 мм (7 отв. Ø20), швеллер полками вниз (у фланца глубже), окно сверху, 4 скобы, гайки М20 снизу
    bm = bmesh.new()
    x0, x1, xe, y1, t = RR["x0"], RR["x1"], RR["xe"], RR["y1"], RR["t"]
    # 21.12.2026 (выпуск газа J3510, docs/measure/exhaust_J3510.md): фланец — буквой «П», снизу проём под трубу 1 ([Г0280], рис. 444);
    # прорезь верхней полки — длинная, от фланца (рис. 444: ≈ 0,6 длины швеллера; было 0,55 × 0,14 у конца — ОЦЕНКА), в неё выходит
    # верх трубы 1 (Ø203, ось y 2,92) и плоский короб подъёма; 4 резьбовых отверстия М12 под плиту трубы 1 (болты 5 J3510)
    pw = 0.125
    outl_pi = [(ZC - FLW / 2, YC - FLW / 2), (ZC - pw, YC - FLW / 2), (ZC - pw, 3.11), (ZC + pw, 3.11), (ZC + pw, YC - FLW / 2),
               (ZC + FLW / 2, YC - FLW / 2), (ZC + FLW / 2, YC + FLW / 2), (ZC - FLW / 2, YC + FLW / 2)]
    _prism_zy(bm, outl_pi, x1, x0, [_circ(z, y, 0.010, 16)[::-1] for z, y in _holes7()])
    ov = [(b, a) for (a, b) in stadium(SLOT_ZC, SLOT_XC, SLOT_L, SLOT_W)]
    pts_m20 = [(x, z) for x, z in M20_I + M20_O if z < 2.4]
    _prism_xz(bm, [(xe, z0), (xe, z1), (x1, z1), (x1, z0)], y1 - t, y1, [ov[::-1]] + [_circ(x, z, 0.011, 16)[::-1] for x, z in pts_m20]
              + [_circ(x, z, 0.0051, 12)[::-1] for x, z in EXH_PLATE_BOLTS])
    Lc = abs(xe - x1)
    for zw in (z0, z1 - t):
        _prism_uv(bm, (x1, y1 - t, zw), (-1, 0, 0), (0, -1, 0), (0, 0, 1),
                  [(0, 0), (Lc, 0), (Lc, y1 - t - RR["yb1"]), (0.22, y1 - t - RR["yb0"]), (0, y1 - t - RR["yb0"])], t)
    box(bm, xe, xe + t, RR["yb1"], y1 - t, z0 + t, z1 - t)
    for xs in (-1.90, -2.45):
        for zz, s in ((z0, -1), (z1, 1)):
            side_tab(bm, xs, y1 - 0.06, zz, s)
    for x, z in pts_m20:
        wnut(bm, (x, y1 - t, z), (0, -1, 0), 0.020, 0.016)                  # приварные гайки М20 под болты платформ
    out.append(F._obj(coll, M, "support@561-46-81795@%s" % G444, bm, "black", STEEL, True))
    for z, y in _holes7():
        out += bolt_w(coll, M, G444, "01010-81850", "01643-31845", 0.018, 0.050, Vector((x1, y, z)), (-1, 0, 0), 0.004, 0.036)
    out += cab_mount(coll, M, CAB_MX[0], "569-54-82373")
    out += cab_mount(coll, M, CAB_MX[1], "561-54-82373")
    return out


def cab_mount(coll, M, x, pn):
    """Задняя вязкая опора кабины (как передняя J3220): фланец 150 × 16 на 4 болтах М20×75 01010-82075 (шайбы 01643-32060)
    в резьбу верхнего листа балки, банка Ø120 вниз в окно; кронштейн кабины 561-54-8H151, шайба 01643-33080, гайка 01596-03024
    стоят на шпильке опоры до установки кабины."""
    out = []
    y_seat, z = RL["y1"], ZC
    bm = bmesh.new()
    _prism_xz(bm, [(x - 0.075, z - 0.075), (x + 0.075, z - 0.075), (x + 0.075, z + 0.075), (x - 0.075, z + 0.075)], y_seat, y_seat + 0.016,
              [_circ(x + dx, z + dz, 0.0105, 12)[::-1] for dx in (-0.055, 0.055) for dz in (-0.055, 0.055)])
    rev(bm, Vector((x, y_seat - 0.100, z)), (0, 1, 0), [(0.0001, 0.0), (0.056, 0.0), (0.060, 0.006), (0.060, 0.100), (0.0001, 0.100)], 48)
    rev(bm, Vector((x, y_seat + 0.016, z)), (0, 1, 0), [(0.0001, 0.0), (0.040, 0.0), (0.040, 0.012), (0.030, 0.024), (0.0001, 0.024)], 48)
    out.append(F._obj(coll, M, "viscous_mount@%s@%s" % (pn, G444), bm, "black", STEEL, True))
    bm = bmesh.new(); FST.stud(bm, Vector((x, y_seat + 0.040, z)), (0, 1, 0), 0.030, 0.075, conv=_bl)
    out.append(F._obj(coll, M, "stud@%s@%s" % (pn, G444), bm, "zinc", STEEL, True))
    for dx in (-0.055, 0.055):
        for dz in (-0.055, 0.055):
            out += bolt_w(coll, M, G444, "01010-82075", "01643-32060", 0.020, 0.075, Vector((x + dx, y_seat + 0.016, z + dz)), (0, 1, 0), 0.004, 0.040)
    yb = y_seat + 0.040
    bm = bmesh.new()
    _prism_xz(bm, [(x - 0.10, z - 0.08), (x - 0.10, z + 0.08), (x + 0.10, z + 0.08), (x + 0.10, z - 0.08)], yb, yb + 0.025,
              [_circ(x, z, 0.0165, 24)[::-1]] + [_circ(x + dx, z + dz, 0.0105, 12)[::-1] for dx in (-0.08, 0.08) for dz in (-0.055, 0.055)])
    rev(bm, Vector((x, yb + 0.025, z)), (0, 1, 0), [(0.0165, 0.0), (0.035, 0.0), (0.035, 0.012), (0.0165, 0.012)], 32)
    out.append(F._obj(coll, M, "bracket@561-54-8H151@%s" % G444, bm, "black", STEEL, True))
    bm = bmesh.new(); FST.ring_washer(bm, Vector((x, yb + 0.037, z)), (0, 1, 0), 0.0155, 0.028, 0.004, conv=_bl)
    out.append(F._obj(coll, M, "washer@01643-33080@%s" % G444, bm, "zinc", STEEL, True))
    bm = bmesh.new(); FST.nut(bm, Vector((x, yb + 0.041, z)), (0, 1, 0), 0.030, 0.024, conv=_bl)
    rev(bm, Vector((x, yb + 0.041, z)), (0, 1, 0), [(0.0155, 0.0), (0.030, 0.0), (0.030, 0.004), (0.0155, 0.004)], 32)
    out.append(F._obj(coll, M, "nut@01596-03024@%s" % G444, bm, "zinc", STEEL, True))
    return out


# ================================================================ платформы: сварной короб (верхний лист, борта, отбортовка низа, рёбра)
def platform(bm, poly, ribs, top_holes, seats, skirt_holes, lip_holes):
    """top_holes — контуры; seats — [(x, z)] стаканы болтов М20 (опорная плита 12 мм вровень с низом и стакан до верхнего листа);
    skirt_holes — [(x, y, z, r)] на бортах; lip_holes — [(x, z, r)] в отбортовке низа."""
    _prism_xz(bm, poly, DECK_T - TS, DECK_T, list(top_holes) + [_circ(x, z, 0.025, 24)[::-1] for x, z in seats])
    n = len(poly)
    s = 1.0 if _area(poly) > 0 else -1.0
    H = DECK_T - TS - DECK_B
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = b - a; L = e.length; e.normalize()
        nin = Vector((-e.y, e.x)) * s
        hl = []
        for x, y, z, r in skirt_holes:
            q = Vector((x, z)) - a
            if abs(q.dot(nin)) < 1e-4 and -1e-4 < q.dot(e) < L + 1e-4:
                hl.append((q.dot(e), y - DECK_B, r))
        plate_uv(bm, (a.x, DECK_B, a.y), (e.x, 0, e.y), (0, 1, 0), (nin.x, 0, nin.y), L, H, TS, hl)
    i1, i2 = inset(poly, TS), inset(poly, TS + LIP)
    _prism_xz(bm, i1, DECK_B, DECK_B + TS, [i2[::-1]] + [_circ(x, z, r, 16)[::-1] for x, z, r in lip_holes])
    for zc in ribs:
        for xa, xb in _span(i1, zc):
            box(bm, xa, xb, DECK_B + 0.010, DECK_T - TS, zc - 0.003, zc + 0.003)
    for x, z in seats:
        _prism_xz(bm, [(x - 0.04, z - 0.04), (x + 0.04, z - 0.04), (x + 0.04, z + 0.04), (x - 0.04, z + 0.04)], DECK_B, DECK_B + 0.012,
                  [_circ(x, z, 0.011, 16)[::-1]])
        rev(bm, Vector((x, DECK_B + 0.012, z)), (0, 1, 0), [(0.025, 0.0), (0.030, 0.0), (0.030, H - 0.012), (0.025, H - 0.012)], 32)


def gp_nuts():
    """Точки приварных гаек М10 под болты насоса автосмазки (hd785_greasepump.platform_nuts): (8A140, 8A151)."""
    import hd785_greasepump as GP
    return GP.platform_nuts()


def toe_feet():
    return [p for v in TOE_B.values() for p in v]


def platform_outer(coll, M):
    top = [_circ(x, z, 0.0055, 12)[::-1] for x, z in toe_feet()]
    top += [_circ(G3_FOOT[0] + dx, G3_FOOT[1], 0.0065, 12)[::-1] for dx in (-0.04, 0.04)]
    top += [_circ(BR_FOOT[0] + dx, BR_FOOT[1] + dz, 0.0065, 12)[::-1] for dx in (-0.035, 0.035) for dz in (-0.035, 0.035)]
    top += [_circ(GROM_O[0], GROM_O[1], 0.018, 24)[::-1]]
    gp_o = gp_nuts()[1]                                                  # кронштейн 12 жгута насоса автосмазки (L3100-086011)
    top += [_circ(x, z, 0.0055, 12)[::-1] for x, z in gp_o]
    sk = [(-2.72, 3.06, zp + dz, 0.009) for zp in POSTS for dz in (-0.05, 0.05)]
    sk += [(xp + dx, 3.06, ZFD, 0.009) for xp in G1_X for dx in (-0.05, 0.05)]
    sk += [(XJ, JOINT_Y, z, 0.0065) for z in JOINT_Z]
    sk += [(x, 3.06, ZFD, 0.0065) for x in MAST_B]
    lip = [(MG_X, z, 0.0065) for z in MG_Z] + [(x, ZFD - 0.026, 0.0055) for x in CV10_X]
    bm = bmesh.new()
    platform(bm, PO, RIB_O, top, M20_O, sk, lip)
    for zp in POSTS:
        for dz in (-0.05, 0.05):
            wnut(bm, (-2.714, 3.06, zp + dz), (1, 0, 0), 0.016, 0.013)
    for xp in G1_X:
        for dx in (-0.05, 0.05):
            wnut(bm, (xp + dx, 3.06, ZFD - 0.006), (0, 0, -1), 0.016, 0.013)
    for z in MG_Z:
        wnut(bm, (MG_X, DECK_B + TS, z), (0, 1, 0), 0.012, 0.010)
    for x in CV10_X:
        wnut(bm, (x, DECK_B + TS, ZFD - 0.026), (0, 1, 0), 0.010, 0.008)
    for x in MAST_B:
        wnut(bm, (x, 3.06, ZFD - 0.006), (0, 0, -1), 0.012, 0.010)
    for x, z in toe_feet():
        wnut(bm, (x, DECK_T - TS, z), (0, -1, 0), 0.010, 0.008)
    for dx in (-0.04, 0.04):
        wnut(bm, (G3_FOOT[0] + dx, DECK_T - TS, G3_FOOT[1]), (0, -1, 0), 0.012, 0.010)
    for dx in (-0.035, 0.035):
        for dz in (-0.035, 0.035):
            wnut(bm, (BR_FOOT[0] + dx, DECK_T - TS, BR_FOOT[1] + dz), (0, -1, 0), 0.012, 0.010)
    for x, z in gp_o:
        wnut(bm, (x, DECK_T - TS, z), (0, -1, 0), 0.010, 0.008)
    return F._obj(coll, M, "platform@561-85-8A151@%s" % G05, bm, "yellow", STEEL, True)


def ac_bolts():
    return [(AC_XC + dx, c + dz) for c in AC_Z for dx in (-0.035, 0.035) for dz in (-0.18, 0.18)]


def platform_inner(coll, M):
    top = [_circ(x, z, 0.0065, 12)[::-1] for x, z in ac_bolts()]
    top += [stadium(OVAL[0], OVAL[1], OVAL[2], OVAL[3])[::-1], _circ(GROM_I[0], GROM_I[1], 0.0125, 20)[::-1]]
    gp_i = gp_nuts()[0]                                                  # бак насоса автосмазки и проставки хомутов (L3100-086011)
    top += [_circ(x, z, 0.0055, 12)[::-1] for x, z in gp_i]
    sk = [(XJ, JOINT_Y, z, 0.0065) for z in JOINT_Z]
    bm = bmesh.new()
    platform(bm, PI, RIB_I, top, M20_I, sk, [])
    for x, z in ac_bolts():
        wnut(bm, (x, DECK_T - TS, z), (0, -1, 0), 0.012, 0.010)
    for x, z in gp_i:
        wnut(bm, (x, DECK_T - TS, z), (0, -1, 0), 0.010, 0.008)
    for z in JOINT_Z:
        wnut(bm, (XJ + 0.006, JOINT_Y, z), (1, 0, 0), 0.012, 0.010)
    import hd785_reservoir as RS                                           # бобышки M10 клипс рукавов бачка на внутреннем борту (рис. 193 поз. 16) — места ОЦЕНКА
    for y, z in ((RS.C1B.y - 0.030, RS.C1B.z), (RS.C2.y + 0.0212, RS.C2.z + 0.0212), (RS.C22.y, RS.C22.z + 0.030)):
        RS.weld_boss(bm, Vector((RS.X_PL, y, z)), Vector((1, 0, 0)), RS.BOSS_H)
    return F._obj(coll, M, "platform@561-98-8A140@%s" % G01, bm, "yellow", STEEL, True)


def platform_fasteners(coll, M):
    """086004A: 6 болтов М20×45 с шайбами и колпачками 09415-05016 (в отверстиях Ø50 верхнего листа), 8 болтов М12×35 между
    платформами (головки внутри наружной платформы, гайки приварены внутри внутренней)."""
    out = []
    for x, z in M20_I + M20_O:
        out += bolt_w(coll, M, G04, "01010-82045", "01643-32060", 0.020, 0.045, Vector((x, DECK_B + 0.012, z)), (0, 1, 0), 0.004, 0.037)
        bm = bmesh.new()
        rev(bm, Vector((x, DECK_T - TS - 0.010, z)), (0, 1, 0), [(0.0001, 0.0), (0.0235, 0.0), (0.0235, 0.010), (0.0249, 0.010), (0.0249, 0.016),
                                                               (0.030, 0.016), (0.030, 0.019), (0.0001, 0.019)], 32)
        out.append(F._obj(coll, M, "cap@09415-05016@%s" % G04, bm, "rubber", RUBBER, True))
    for z in JOINT_Z:
        out += bolt_w(coll, M, G04, "01010-81235", "01643-31232", 0.012, 0.035, Vector((XJ - 0.006, JOINT_Y, z)), (-1, 0, 0), 0.0023, 0.024)
    return out


# ================================================================ воздухоочистители 086002 / 086003
def air_cleaner(coll, M, c):
    out = []
    ax = Vector((-1, 0, 0))
    p0 = Vector((AC_XI, AC_Y, c))
    # корпус 6217-81-7112: торец с выходом Ø144, обечайка Ø370 × 3 с 2 зигами, буртик под крышку; вход — врезной патрубок сверху
    prof = [(0.072, 0.000), (0.170, 0.000), (0.185, 0.015), (0.185, 0.030), (0.191, 0.036), (0.191, 0.044), (0.185, 0.050),
            (0.185, 0.445), (0.191, 0.451), (0.191, 0.459), (0.185, 0.465), (0.185, 0.475), (0.190, 0.475), (0.190, 0.480),
            (0.182, 0.480), (0.182, 0.017), (0.168, 0.003), (0.072, 0.003)]
    bm = bmesh.new(); _rev(bm, p0, ax, prof, 64)
    o = F._obj(coll, M, "body@6217-81-7112@%s" % G02, bm, "black", STEEL, True)
    F._drill(o, [(Vector((IN_X, AC_Y + 0.10, c + IN_DZ)), (0, 1, 0), IN_R - 0.003, 0.12)])   # окно входа в обечайке (одна оболочка)
    bm = bmesh.new(); bm.from_mesh(o.data)
    _rev(bm, p0 + ax * 0.0015, -ax, [(0.072, 0.0), (0.075, 0.0), (0.075, 0.052), (0.079, 0.055), (0.079, 0.060), (0.072, 0.060)], 48)
    seg = 40

    def ring(r, ytop):
        out_ = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            dx, dz = r * math.cos(a), r * math.sin(a)
            zz = IN_DZ + dz
            y = AC_Y + math.sqrt(max(0.1835 ** 2 - zz ** 2, 0.0)) if ytop is None else ytop
            out_.append(bm.verts.new(_bl((IN_X + dx, y, c + zz))))
        return out_
    Ob, Ot, Ib, It = ring(IN_R, None), ring(IN_R, 3.60), ring(IN_R - 0.003, None), ring(IN_R - 0.003, 3.60)
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((Ob[j], Ob[k], Ot[k], Ot[j])); bm.faces.new((It[j], It[k], Ib[k], Ib[j]))
        bm.faces.new((Ot[j], Ot[k], It[k], It[j])); bm.faces.new((Ib[j], Ib[k], Ob[k], Ob[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o["mass"] = float(F._volume_of(o) * STEEL)
    out.append(o)
    # элемент 600-185-6100: наружный 600-185-6110, внутренний (C1 — отдельно не поставляется), кольцо 600-184-1671
    bm = bmesh.new(); _rev(bm, p0, ax, [(0.110, 0.010), (0.170, 0.010), (0.170, 0.470), (0.110, 0.470)], 48)
    out.append(F._obj(coll, M, "element@600-185-6110@%s" % G02, bm, "white", PAPER, True))
    bm = bmesh.new(); _rev(bm, p0, ax, [(0.080, 0.003), (0.105, 0.003), (0.105, 0.450), (0.080, 0.450)], 48)   # торцом на торец корпуса
    out.append(F._obj(coll, M, "element@C1@%s" % G02, bm, "white", PAPER, True))
    bm = bmesh.new(); _rev(bm, p0, ax, [(0.140 + 0.0025 * math.cos(2 * math.pi * i / 10), 0.0065 + 0.0025 * math.sin(2 * math.pi * i / 10)) for i in range(10)], 48)
    out.append(F._obj(coll, M, "oring@600-184-1671@%s" % G02, bm, "rubber", RUBBER, True))
    # крышка 600-184-1611 с 3 защёлками и клапан-эжектор 600-184-1350 внизу
    pc = p0 + ax * 0.480
    bm = bmesh.new()
    _rev(bm, pc, ax, [(0.183, 0.0), (0.196, 0.0), (0.196, 0.025), (0.172, 0.055), (0.0001, 0.070), (0.0001, 0.064), (0.166, 0.050),
                      (0.190, 0.022), (0.190, 0.004), (0.183, 0.004)], 64)
    for ang in (90.0, 210.0, 330.0):
        a = math.radians(ang)
        q = pc + Vector((0, math.cos(a), math.sin(a))) * 0.203
        box(bm, pc.x - 0.02, pc.x + 0.012, q.y - 0.006, q.y + 0.006, q.z - 0.012, q.z + 0.012)
    out.append(F._obj(coll, M, "cover@600-184-1611@%s" % G02, bm, "black", PLASTIC, True))
    bm = bmesh.new()
    rev(bm, Vector((pc.x - 0.012, AC_Y - 0.1962, c)), (0, -1, 0), [(0.0001, 0.0), (0.020, 0.0), (0.018, 0.015), (0.010, 0.045), (0.004, 0.050), (0.0001, 0.050)], 24)
    out.append(F._obj(coll, M, "valve@600-184-1350@%s" % G02, bm, "rubber", RUBBER, True))
    # колпак 600-181-3960: хвостовик в патрубке, 3 стойки, зонт Ø360
    pin_ = Vector((IN_X, 3.560, c + IN_DZ))
    bm = bmesh.new()
    rev(bm, pin_, (0, 1, 0), [(0.073, 0.0), (0.0785, 0.0), (0.0785, 0.07), (0.073, 0.07)], 40)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        q = pin_ + Vector((math.cos(a), 0, math.sin(a))) * 0.0825
        box(bm, q.x - 0.008, q.x + 0.008, 3.62, 3.690, q.z - 0.008, q.z + 0.008)
    # зонт Ø400 с загнутым краем, прямо над обечайкой (IMG_1619: край y 3,61…3,64, верх 3,71; было Ø360 на высоте 3,705…3,738)
    top = [(0.172, 0.0), (0.190, 0.004), (0.201, 0.018), (0.204, 0.034), (0.199, 0.050), (0.186, 0.062), (0.168, 0.067), (0.156, 0.069), (0.146, 0.080), (0.110, 0.088), (0.060, 0.091), (0.0001, 0.092)]
    rev(bm, Vector((IN_X, 3.612, c + IN_DZ)), (0, 1, 0), [(0.0001, 0.088), (0.060, 0.087), (0.108, 0.084), (0.143, 0.076), (0.152, 0.065), (0.167, 0.063), (0.184, 0.058), (0.1955, 0.048), (0.200, 0.034), (0.1975, 0.020), (0.188, 0.008), (0.172, 0.004)] + top, 64)
    out.append(F._obj(coll, M, "cap@600-181-3960@%s" % G03, bm, "black", PLASTIC, True))
    # ложемент 561-98-81520: дуга ± 55° под серединой, 2 стойки, 2 лапы по 2 отверстия
    bm = bmesh.new()
    xa, xb = AC_XC - 0.065, AC_XC + 0.065
    _prism_zy(bm, sector_zy((c, AC_Y), AC_R, AC_R + 0.006, -math.radians(55), math.radians(55)), xa, xb)
    for s in (-1, 1):
        zi, zo = sorted((c + s * 0.1515, c + s * 0.1575))
        box(bm, xa, xb, DECK_T + 0.004, AC_Y - 0.1075, zi, zo)
        zf0, zf1 = sorted((c + s * 0.1515, c + s * 0.205))
        _prism_xz(bm, [(xa, zf0), (xb, zf0), (xb, zf1), (xa, zf1)], DECK_T, DECK_T + 0.006,
                  [_circ(AC_XC + dx, c + s * 0.18, 0.0065, 12)[::-1] for dx in (-0.035, 0.035)])
    out.append(F._obj(coll, M, "bracket@561-98-81520@%s" % G03, bm, "black", STEEL, True))
    k3 = AC_Z.index(c) == 2
    for dx in (-0.035, 0.035):
        for dz in (-0.18, 0.18):
            L, pn = (0.025, "01010-81225") if k3 else (0.030, "01010-81230")
            out += bolt_w(coll, M, G03, pn, "01643-31232", 0.012, L, Vector((AC_XC + dx, DECK_T + 0.006, c + dz)), (0, 1, 0), 0.0023, 0.024)
    # хомуты 6151-11-9970 ×2 (лента 50 × 3, лапки стяжки внизу, гайка — в сборке хомута) и болты стяжки 6643-11-4641
    a0 = math.asin(0.048 / 0.1865)
    for xb_ in (AC_XC - 0.115, AC_XC + 0.115):
        bm = bmesh.new()
        _prism_zy(bm, sector_zy((c, AC_Y), AC_R, AC_R + 0.003, a0, 2 * math.pi - a0, 64), xb_ - 0.025, xb_ + 0.025)
        for s in (-1, 1):
            _prism_uv(bm, (xb_ - 0.025, AC_Y - 0.222, c + s * 0.045), (1, 0, 0), (0, 1, 0), (0, 0, s),
                      [(0, 0), (0.05, 0), (0.05, 0.041), (0, 0.041)], 0.006, [_circ(0.025, 0.017, 0.0055, 12)[::-1]])
        wnut(bm, (xb_, AC_Y - 0.205, c + 0.051), (0, 0, 1), 0.010, 0.008)
        out.append(F._obj(coll, M, "band@6151-11-9970@%s" % G03, bm, "zinc", STEEL, True))
        bm = bmesh.new(); FST.bolt(bm, Vector((xb_, AC_Y - 0.205, c - 0.051)), (0, 0, -1), 0.010, 0.13, conv=_bl)
        out.append(F._obj(coll, M, "bolt@6643-11-4641@%s" % G03, bm, "zinc", STEEL, True))
    return out


def grommet(coll, M, pn, fig, x, z, r_hole):
    """Резиновая втулка в отверстии верхнего листа: паз под лист 6 мм, глухая мембрана (закрыта до прокладки шланга)."""
    bm = bmesh.new()
    rev(bm, Vector((x, DECK_T - TS - 0.004, z)), (0, 1, 0),
        [(0.0001, 0.0), (r_hole + 0.004, 0.0), (r_hole + 0.004, 0.004), (r_hole, 0.004), (r_hole, 0.004 + TS),
         (r_hole + 0.005, 0.004 + TS), (r_hole + 0.005, 0.008 + TS), (0.0001, 0.008 + TS)], 32)
    return F._obj(coll, M, "grommet@%s@%s" % (pn, fig), bm, "rubber", RUBBER, True)


def oval_finishers(coll, M):
    """Окантовка 22T-46-23240 ×2 — две половины по контуру овального окна: U-профиль на кромке листа 6 мм."""
    out = []
    cx, cz, L, W = OVAL
    for s in (-1, 1):
        bm = bmesh.new()
        for d0, d1, y0, y1 in ((-0.004, 0.006, DECK_T, DECK_T + 0.003), (-0.004, 0.006, DECK_T - TS - 0.003, DECK_T - TS), (-0.004, 0.0, DECK_T - TS, DECK_T)):
            _prism_xz(bm, half_stadium(cx, cz, L + 2 * d1, W + 2 * d1, s) + half_stadium(cx, cz, L + 2 * d0, W + 2 * d0, s)[::-1], y0, y1)
        out.append(F._obj(coll, M, "finisher@22T-46-23240@%s" % G03, bm, "rubber", RUBBER, True))
    return out


# ================================================================ поручни 086007
def tab_z(bm, x0, x1, y, z0, z1, xh):
    """Лапка стыка (плита в плоскости x-y, толщина по z) с отверстием Ø13 при x = xh."""
    plate_uv(bm, (x0, y - 0.025, z0), (1, 0, 0), (0, 1, 0), (0, 0, 1), x1 - x0, 0.05, z1 - z0, [(xh - x0, 0.025, 0.0065)])


def brace_plate(bm, x0, x1):
    yb, zb = BR_TOP
    _prism_zy(bm, [(4.36, yb - 0.065), (4.44, yb - 0.065), (4.44, yb + 0.06), (4.36, yb + 0.06)], x0, x1,
              [_circ(zb, yb + dy, 0.0065, 12)[::-1] for dy in (0.0, 0.04)])


def handrails(coll, M):
    out = []
    xh = XP - 0.045
    # 561-54-81754 — вдоль наружной кромки: 4 стойки, верх, средний ряд; лапки стыков (2 спереди, 1 сзади) и лапка раскоса
    bm = bmesh.new()
    v = pipe(bm, [(XP, Y_PB, POSTS[0]), (XP, Y_TOP, POSTS[0]), (XP, Y_TOP, POSTS[-1]), (XP, Y_PB, POSTS[-1])], RP, 0.10)
    for zp in POSTS[1:-1]:
        v += pipe(bm, [(XP, Y_PB, zp), (XP, Y_TOP, zp)], RP)
    v += pipe(bm, [(XP, Y_MID, POSTS[0]), (XP, Y_MID, POSTS[-1])], RP)
    for y in J_Y:
        tab_z(bm, XP - 0.065, XP, y, 4.4494, 4.4574, xh)
    tab_z(bm, XP - 0.065, XP, J_Y[0], 2.3626, 2.3706, xh)
    brace_plate(bm, -2.722, -2.714)
    out.append(hollow(F._obj(coll, M, "guard@561-54-81754@%s" % G07, bm, "black", STEEL, True), v, RP))
    # 561-54-81784 — передний: короткая стойка у 81754, верх вдоль передней кромки, 2 стойки к борту, средний ряд
    bm = bmesh.new()
    v = pipe(bm, [(XP, 3.55, G1_STUB), (XP, Y_TOP, G1_STUB), (XP, Y_TOP, ZPF), (G1_X[1], Y_TOP, ZPF), (G1_X[1], Y_PB, ZPF)], RP, 0.07)
    v += pipe(bm, [(G1_X[0], Y_PB, ZPF), (G1_X[0], Y_TOP, ZPF)], RP)
    v += pipe(bm, [(XP, Y_MID, G1_STUB), (XP, Y_MID, ZPF), (G1_X[1], Y_MID, ZPF)], RP, 0.07)
    for y in J_Y:
        tab_z(bm, XP - 0.065, XP, y, 4.4576, 4.4656, xh)
    out.append(hollow(F._obj(coll, M, "guard@561-54-81784@%s" % G07, bm, "black", STEEL, True), v, RP))
    # 561-54-81792 — задний: короткая стойка у задней стойки 81754, по скосу к задней кромке, вдоль неё, вниз к лапе на 2 болтах
    bm = bmesh.new()
    v = pipe(bm, [(XP, 3.85, G3_STUB), (XP, Y_TOP, G3_STUB), (-2.60, Y_TOP, G3_FOOT[1]), (G3_FOOT[0], 4.02, G3_FOOT[1]),
              (G3_FOOT[0], DECK_T + 0.005, G3_FOOT[1])], RP, 0.10)
    tab_z(bm, XP - 0.065, XP, J_Y[0], 2.3544, 2.3624, xh)
    fx, fz = G3_FOOT
    _prism_xz(bm, [(fx - 0.06, fz - 0.04), (fx + 0.06, fz - 0.04), (fx + 0.06, fz + 0.04), (fx - 0.06, fz + 0.04)], DECK_T, DECK_T + 0.010,
              [_circ(fx + dx, fz, 0.0065, 12)[::-1] for dx in (-0.04, 0.04)])
    out.append(hollow(F._obj(coll, M, "guard@561-54-81792@%s" % G07, bm, "black", STEEL, True), v, RP))
    # стыки: болт 01010-81245, шайбы (поз. 5 под головкой, поз. 6 под гайкой), гайка 01580-11210
    for y in J_Y:
        out += joint_bolt(coll, M, Vector((xh, y, 4.4494)), Vector((0, 0, -1)), 0.0162)
    out += joint_bolt(coll, M, Vector((xh, J_Y[0], 2.3706)), Vector((0, 0, 1)), 0.0162)
    # раскос 561-54-86981 (плоский конец, труба Ø34, лапа на 4 болтах) и проставка 6143-11-5630
    yb, zb = BR_TOP
    bm = bmesh.new()
    brace_plate(bm, -2.704, -2.696)
    # торцы трубы раскоса — диски поперёк наклонной оси: начало на 15,5 мм от плоского конца (диск не выходит в проставку),
    # конец на 7,5 мм над палубой (диск в лапе 10 мм, не в листе платформы) — проверка 20.12.2026: было 5,0 / 2,9 мм в соседях
    v = pipe(bm, [(-2.6885, yb - 0.045, 4.40), (BR_FOOT[0], DECK_T + 0.0075, BR_FOOT[1])], 0.017)
    _prism_xz(bm, [(BR_FOOT[0] - 0.05, BR_FOOT[1] - 0.05), (BR_FOOT[0] + 0.05, BR_FOOT[1] - 0.05), (BR_FOOT[0] + 0.05, BR_FOOT[1] + 0.05),
                   (BR_FOOT[0] - 0.05, BR_FOOT[1] + 0.05)], DECK_T, DECK_T + 0.010,
              [_circ(BR_FOOT[0] + dx, BR_FOOT[1] + dz, 0.0065, 12)[::-1] for dx in (-0.035, 0.035) for dz in (-0.035, 0.035)])
    out.append(hollow(F._obj(coll, M, "guard@561-54-86981@%s" % G07, bm, "black", STEEL, True), v, 0.017))
    bm = bmesh.new(); brace_plate(bm, -2.714, -2.704)
    out.append(F._obj(coll, M, "spacer@6143-11-5630@%s" % G07, bm, "black", STEEL, True))
    for dy in (0.0, 0.04):
        out += joint_bolt(coll, M, Vector((-2.696, yb + dy, zb)), Vector((1, 0, 0)), 0.026)
    for dx in (-0.035, 0.035):
        for dz in (-0.035, 0.035):
            out += bolt_w(coll, M, G07, "01010-81230", "01643-31232", 0.012, 0.030, Vector((BR_FOOT[0] + dx, DECK_T + 0.010, BR_FOOT[1] + dz)), (0, 1, 0), 0.0023, 0.024)
    for dx in (-0.04, 0.04):
        out += bolt_w(coll, M, G07, "01010-81230", "01643-31232", 0.012, 0.030, Vector((fx + dx, DECK_T + 0.010, fz)), (0, 1, 0), 0.0023, 0.024)
    # хомуты 561-54-61910 ×6 с болтами М16×35 01010-81635 и шайбами 01643-31645
    for zp in POSTS:
        out += clamp(coll, M, Vector((XP, 3.06, zp)), Vector((1, 0, 0)), Vector((0, 0, 1)))
    for xp in G1_X:
        out += clamp(coll, M, Vector((xp, 3.06, ZPF)), Vector((0, 0, -1)), Vector((1, 0, 0)))
    out.append(grommet(coll, M, "08037-03614", G07, GROM_O[0], GROM_O[1], 0.018))
    return out


def joint_bolt(coll, M, p, a, grip):
    """Болт М12×45 через пакет лапок: p — плоскость под головкой, a — к головке, grip — толщина пакета."""
    out = bolt_w(coll, M, G07, "01010-81245", "01643-31232", 0.012, 0.045, p, a, 0.0023, 0.024)
    q = p - a * grip
    bm = bmesh.new(); FST.ring_washer(bm, q, -a, 0.0065, 0.012, 0.0023, conv=_bl)
    out.append(F._obj(coll, M, "washer@01643-31232@%s" % G07, bm, "zinc", STEEL, True))
    bm = bmesh.new(); FST.nut(bm, q - a * 0.0023, -a, 0.012, 0.010, conv=_bl)
    out.append(F._obj(coll, M, "nut@01580-11210@%s" % G07, bm, "zinc", STEEL, True))
    return out


def clamp(coll, M, c, n, e):
    """Хомут стойки: полукольцо 5 мм с наружной стороны трубы, перемычки и две полки на борту платформы с отверстиями Ø18;
    c — точка оси стойки (y — середина хомута), n — от оси к борту, e — вдоль борта."""
    out = []
    bm = bmesh.new()
    seg, w = 24, 0.05
    ring = []
    for j in range(seg + 1):
        t = math.pi * j / seg
        d = (-n) * math.sin(t) + e * math.cos(t)
        ring.append((c + d * RP, c + d * (RP + 0.005)))
    for j in range(seg):
        (a0, b0), (a1, b1) = ring[j], ring[j + 1]
        P = [a0, a1, b1, b0]
        hexa(bm, [(p.x, c.y - w / 2, p.z) for p in P] + [(p.x, c.y + w / 2, p.z) for p in P])
    face = c + n * RP
    for s in (-1, 1):
        p1 = c + e * (s * RP)
        p2 = face - n * 0.005 + e * (s * (RP + 0.005))
        box(bm, min(p1.x, p2.x), max(p1.x, p2.x), c.y - w / 2, c.y + w / 2, min(p1.z, p2.z), max(p1.z, p2.z))
        plate_uv(bm, face - n * 0.005 + e * (s * RP) + Vector((0, -w / 2, 0)), e * s, (0, 1, 0), n, 0.075 - RP, w, 0.005, [(0.05 - RP, w / 2, 0.009)])
    out.append(F._obj(coll, M, "clamp@561-54-61910@%s" % G07, bm, "black", STEEL, True))
    for s in (-1, 1):
        out += bolt_w(coll, M, G07, "01010-81635", "01643-31645", 0.016, 0.035, face - n * 0.005 + e * (s * 0.05), -n, 0.003, 0.030)
    return out


# ================================================================ бортики 086008, брызговик 086006, крышки 086004A
def toe_guards(coll, M):
    out = []
    for pn, (ax_, pos, (a0, a1)) in TOE.items():
        bm = bmesh.new()
        mid = (a0 + a1) / 2
        if ax_ == "x":          # вдоль наружной кромки, лапки внутрь (+x)
            _prism_zy(bm, [(a0, DECK_T), (mid - 0.02, DECK_T), (mid - 0.02, DECK_T + 0.03), (mid + 0.02, DECK_T + 0.03), (mid + 0.02, DECK_T),
                           (a1, DECK_T), (a1, DECK_T + 0.10), (a0, DECK_T + 0.10)], pos, pos + 0.006)
            for x, z in TOE_B[pn]:
                _prism_xz(bm, [(pos + 0.006, z - 0.025), (x + 0.02, z - 0.025), (x + 0.02, z + 0.025), (pos + 0.006, z + 0.025)], DECK_T, DECK_T + 0.006,
                          [_circ(x, z, 0.0055, 12)[::-1]])
        else:                   # вдоль передней кромки, лапки назад (−z)
            _prism_uv(bm, (a0, DECK_T, pos), (1, 0, 0), (0, 1, 0), (0, 0, 1),
                      [(0, 0), (mid - a0 - 0.02, 0), (mid - a0 - 0.02, 0.03), (mid - a0 + 0.02, 0.03), (mid - a0 + 0.02, 0), (a1 - a0, 0), (a1 - a0, 0.10), (0, 0.10)], 0.006)
            for x, z in TOE_B[pn]:
                _prism_xz(bm, [(x - 0.025, z - 0.02), (x + 0.025, z - 0.02), (x + 0.025, pos), (x - 0.025, pos)], DECK_T, DECK_T + 0.006,
                          [_circ(x, z, 0.0055, 12)[::-1]])
        out.append(F._obj(coll, M, "plate@%s@%s" % (pn, G08), bm, "black", STEEL, True))
        for x, z in TOE_B[pn]:
            out += bolt_w(coll, M, G08, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, DECK_T + 0.006, z)), (0, 1, 0), 0.0023, 0.020)
    return out


def mudguard(coll, M):
    out = []
    poly = [(-2.674, 2.72), (-2.674, 3.85), (-2.88, 3.85), (-2.92, 3.81), (-2.92, 3.40), (-2.75, 3.25), (-2.75, 2.76), (-2.71, 2.72)]
    bm = bmesh.new(); _prism_xz(bm, poly, DECK_B - 0.010, DECK_B, [_circ(MG_X, z, 0.0065, 12)[::-1] for z in MG_Z])
    out.append(F._obj(coll, M, "guard@561-54-67160@%s" % G06, bm, "rubber", RUBBER, True))
    bm = bmesh.new(); _prism_xz(bm, [(-2.71, 2.74), (-2.67, 2.74), (-2.67, 3.82), (-2.71, 3.82)], DECK_B - 0.016, DECK_B - 0.010,
                                [_circ(MG_X, z, 0.0065, 12)[::-1] for z in MG_Z])
    out.append(F._obj(coll, M, "plate@561-54-81560@%s" % G06, bm, "black", STEEL, True))
    for z in MG_Z:
        out += bolt_w(coll, M, G06, "01010-D1235", "01643-71232", 0.012, 0.035, Vector((MG_X, DECK_B - 0.016, z)), (0, -1, 0), 0.003, 0.024)
    return out


def covers(coll, M):
    out = []
    # крышка 10 (561-54-8A991): уголок под передней кромкой 8A151, полка на отбортовке, 6 болтов М10×25 снизу
    bm = bmesh.new()
    _prism_xz(bm, [(-2.66, ZFD - 0.046), (-1.62, ZFD - 0.046), (-1.62, ZFD - 0.006), (-2.66, ZFD - 0.006)], DECK_B - 0.006, DECK_B, [_circ(x, ZFD - 0.026, 0.0055, 12)[::-1] for x in CV10_X])
    box(bm, -2.66, -1.62, 2.985, DECK_B - 0.006, ZFD - 0.012, ZFD - 0.006)
    out.append(F._obj(coll, M, "cover@561-54-8A991@%s" % G04, bm, "yellow", STEEL, True))
    for x in CV10_X:
        out += bolt_w(coll, M, G04, "01010-81025", "01643-31032", 0.010, 0.025, Vector((x, DECK_B - 0.006, ZFD - 0.026)), (0, -1, 0), 0.0023, 0.020)
    # крышка 6 (561-54-86542): лист на вертикальной части 81792, 2 U-скобы 07283-33442, шайбы и гайки М10 — ОЦЕНКА формы
    xg, zg = G3_FOOT
    zb = zg - RP
    r0 = RP + 0.005
    bm = bmesh.new()
    _prism_uv(bm, (xg - 0.12, 3.30, zb - 0.006), (1, 0, 0), (0, 1, 0), (0, 0, 1), [(0, 0), (0.20, 0), (0.20, 0.50), (0, 0.50)], 0.006,
              [_circ(0.12 + dx, y - 3.30, 0.0055, 12)[::-1] for dx in (-r0, r0) for y in (3.45, 3.65)])
    box(bm, xg - 0.12, xg + 0.08, 3.30, 3.306, zb - 0.05, zb - 0.006)
    out.append(F._obj(coll, M, "cover@561-54-86542@%s" % G04, bm, "yellow", STEEL, True))
    for y in (3.45, 3.65):
        bm = bmesh.new()
        pts = [(xg - r0, y, zb - 0.020)] + [(xg - r0 * math.cos(math.pi * k / 8), y, zg + r0 * math.sin(math.pi * k / 8)) for k in range(9)] + [(xg + r0, y, zb - 0.020)]
        pipe(bm, pts, 0.005, 0.0)
        out.append(F._obj(coll, M, "clip@07283-33442@%s" % G04, bm, "zinc", STEEL, True))
        for dx in (-r0, r0):
            q = Vector((xg + dx, y, zb - 0.006))
            bm = bmesh.new(); FST.ring_washer(bm, q, (0, 0, -1), 0.0055, 0.010, 0.0023, conv=_bl)
            out.append(F._obj(coll, M, "washer@01643-31032@%s" % G04, bm, "zinc", STEEL, True))
            bm = bmesh.new(); FST.nut(bm, q - Vector((0, 0, 0.0023)), (0, 0, -1), 0.010, 0.008, conv=_bl)
            out.append(F._obj(coll, M, "nut@01597-01009@%s" % G04, bm, "zinc", STEEL, True))
    return out


def build_platforms(coll, M):
    out = [platform_outer(coll, M), platform_inner(coll, M)]
    out += platform_fasteners(coll, M)
    for c in AC_Z:
        out += air_cleaner(coll, M, c)
    out.append(grommet(coll, M, "08037-02512", G03, GROM_I[0], GROM_I[1], 0.0125))
    out += oval_finishers(coll, M)
    # поручни L3100-086007, зеркала, маяк, мачта — hd785_deck_rails.py (22.12.2026, по фото заказчика); здесь остаётся втулка 08037-03614
    out.append(grommet(coll, M, "08037-03614", G07, GROM_O[0], GROM_O[1], 0.018))
    out += toe_guards(coll, M)
    out += mudguard(coll, M)
    out += covers(coll, M)
    return out


def build_deck(coll, M):
    return rear_supports(coll, M) + build_platforms(coll, M)


# ================================================================ доработка рамы в сцене: резьба во фланцах поперечины
def patch_frame_v3(fr):
    """Фланцы верхней поперечины под задние опоры: проходные Ø26 / Ø20 → резьбовые М24 / М18 (сверло Ø21 / Ø15,5): в J3210
    гаек нет, болты вворачиваются во фланец рамы. Оболочки фланцев заменяются целиком (булево по раме не применяется)."""
    bm = bmesh.new(); bm.from_mesh(fr.data); v0 = F._volume(bm)
    seen, keep, nrep = set(), bmesh.new(), 0
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            w = st.pop(); comp.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        xs = [q.co.x for q in comp]; ys = [q.co.z for q in comp]; zs = [-q.co.y for q in comp]
        isL = abs(min(xs) - 0.89) < 2e-3 and abs(max(xs) - 0.915) < 2e-3
        isR = abs(min(xs) + 1.155) < 2e-3 and abs(max(xs) + 1.13) < 2e-3
        if (isL or isR) and abs(min(ys) - (YC - FLW / 2)) < 3e-3 and abs(max(zs) - (ZC + FLW / 2)) < 3e-3:
            nrep += 1; continue
        sub = bmesh.new(); mp = {q: sub.verts.new(q.co) for q in comp}
        for f in set(f for q in comp for f in q.link_faces): sub.faces.new([mp[q] for q in f.verts])
        me = bpy.data.meshes.new("isl"); sub.to_mesh(me); sub.free(); keep.from_mesh(me); bpy.data.meshes.remove(me)
    bm.free()
    _prism_zy(keep, _outl(), 0.89, 0.915, [_win()] + [_circ(a, b, 0.0105, 12)[::-1] for a, b in _holes18()])
    _prism_zy(keep, _outl(), -1.155, -1.13, [_win()] + [_circ(a, b, 0.00775, 12)[::-1] for a, b in _holes7()])
    new = bpy.data.meshes.new(fr.data.name); keep.to_mesh(new); v1 = F._volume(keep)
    nb = sum(1 for e in keep.edges if e.is_boundary); keep.free()
    for m in fr.data.materials: new.materials.append(m)
    old = fr.data; fr.data = new; bpy.data.meshes.remove(old)
    return v0, v1, nrep, nb


if __name__ == "__main__":
    from mlib import reset, std_mats, collection
    OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/hd785_deck"
    os.makedirs(OUT, exist_ok=True)
    reset(); M = std_mats(); C = collection("deck")
    objs = build_deck(C, M)
    lo = [1e9] * 3; hi = [-1e9] * 3
    bad = 0
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        nb = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
        if nb:
            bad += 1; print("NONMANIFOLD", o.name, nb)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; q = (w.x, w.z, -w.y)
            lo = [min(a, b) for a, b in zip(lo, q)]; hi = [max(a, b) for a, b in zip(hi, q)]
    print("OBJECTS", len(objs), "bad", bad, "BBOX x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    for o in objs:
        if o.name.startswith(("platform", "support", "guard", "body")):
            print("  %-45s %.1f kg" % (o.name, o.get("mass", 0)))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "deck.blend")); print("SAVED")
