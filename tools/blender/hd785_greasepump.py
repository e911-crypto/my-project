"""Komatsu HD785-7 — нагнетатель централизованной смазки 561-95-83012 (Lincoln FlowMaster 24 В, 19:1, бак 60 lb / 27 кг)
на правой палубе: L3100-086009 (рис. 645, бак, крышка, обвязка), 086010 (рис. 647, внутренние детали насоса 561-95-8A530,
клапан сброса 561-95-8A540, жгут 561-95-8A670), 086011 (рис. 648, кронштейн реле и манометра, шланг, кронштейны, хомуты,
проставки на платформе, болты бака). Таблица размеров — docs/measure/greasepump_L3100-086009.md (константы ссылаются на её строки).

Места деталей — по выносным линиям рис. 645 (вид сверху, разрез A-A, вид спереди, вид сбоку; центр крышки (353; 435) пкс,
1,253 мм/пкс) и рис. 648 (изометрия, деталь A). Соединения шлангов между портами по рисунку не читаются — ОЦЕНКА (таблица, раздел
«Гидравлика»).
Заменяет для этих трёх рисунков прежний модуль hd785_greasing.py (раскладка «по зонам» в старой геометрии палубы y 3,20).
Не входит (следующие узлы): магистраль смазки к блокам форсунок W / X (J3710-002001, рис. 520) — выход «a» коллектора открыт;
жгут к кабине (клипсы 33 на проставках стоят под него), контроллер в кабине (K0200-318060, рис. 584).

Локальные оси насоса: начало — ось бака на верхней плоскости крышки 29; u = −x машины (вправо на виде спереди рис. 645, наружу),
v = +z (к мотору, вперёд), w = +y. Оси машины: x — влево, y — вверх, z — вперёд; Blender X = x, Y = −z, Z = y.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import hd785_frame as F
import hd785_fastener as FST
from hd785_frame import _bl, _prism_uv, _prism_xz, _circ, _rev
from hd785_front_support import box, rev, bolt_w, hexa, p_clip, rrect
import hd785_deck as DK

STEEL, RUBBER, PLASTIC, ALU, BRASS, PAPER = 7850.0, 1150.0, 1200.0, 2700.0, 8500.0, 350.0
G09, G10, G11 = "L3100-086009", "L3100-086010", "L3100-086011"

# ---- место и масштаб  [«Место на машине», «Масштаб рис. 645»] ----
X0, Z0 = -2.305, 3.50                        # 22.12.2026 по отметке заказчика IMG_2642 и IMG_1612 × IMG_1591 (бак Ø 302 виден шириной 0,302 м при z 3,64;
                                              # манометр x −2,44, z 3,63); было −1,425 / 4,00 — на 0,97 м не там
T_BASE, T_H, T_R, T_WALL, PL_R, PL_T, GK = 0.008, 0.459, 0.151, 0.002, 0.1805, 0.008, 0.001
Y0 = DK.DECK_T + T_BASE + T_H + PL_T          # верх крышки 29: 3,575
W_BASE = -(T_BASE + T_H + PL_T)                # низ плиты основания (локально): −0,475
W_FL = -PL_T - GK                              # верх фланца бака −0,009 (под прокладкой 17)
# ---- крышка 29 и крепёж по окружности  [«Крышка 29», «Болты 2 / рым-болты 20»] ----
BOLT_R = 0.165
B2_ANG = (22.5, 67.5, 112.5, 202.5, 247.5, 292.5)   # болты 2 (6 шт.)
EYE_ANG = (157.5, 337.5)                             # рым-болты 20 с гайками 19
B7_ANG = 247.5                                       # кронштейн 7 рис. 648 — под болтом 2 («c» рис. 648)
TAB = (-0.242, -0.052, 0.040)                        # прилив крышки под кронштейны 7 клапана 46: u, v0, v1
# ---- голова насоса  [«Голова насоса», «Картер 45», «Мотор 26 и редуктор»] ----
W_AX = 0.12
CK = dict(u=0.060, v0=-0.036, v1=0.036, w0=0.013, w1=0.170, t=0.006)
FL = dict(u=0.072, v=0.054)                          # фланец картера (низ 0,001…0,013) на прокладке 16
SCR14 = [(su * 0.064, sv * 0.045) for su in (-1, 1) for sv in (-1, 1)]
MOT = (0.098, 0.173)                                 # мотор: v0, v1
PV0 = CK["v1"] + 0.0022                              # начало корпуса 19
L19 = MOT[0] - 0.0022 - PV0                          # длина корпуса 19
TUBE = (0.0130, 0.0155, -0.400)
PIPE28 = (0.096, 0.0, 0.0085, 0.0105, -0.44)
FOLLOW_W = -0.25
TEE = (0.096, 0.0, 0.016, 0.031)                     # тройник 11: u, v, полуширина, высота
W27 = 0.068                                          # ось клапана 27
BLK = dict(u0=-0.258, u1=-0.198, v0=-0.046, v1=0.030, w0=0.041, w1=0.075)   # корпус клапана 46
COIL = (-0.226, -0.016)
B7V = (-0.034, 0.016)
E37 = -0.1725                                        # ось отвода угольника 37                                # полосы кронштейнов 7 (LI270723)
TAB_BOLTS = [(uu, vv) for vv in B7V for uu in (-0.206, -0.226)]
FILL = (0.011, -0.103, 0.0345)
FILL_SCR = [(FILL[0] + 0.0275 * math.cos(math.pi / 2 + 2 * math.pi * k / 5), FILL[1] + 0.0275 * math.sin(math.pi / 2 + 2 * math.pi * k / 5)) for k in range(5)]
GAUGE26 = (-0.071, -0.078)
FIT39 = (-0.083, 0.062)
PLUG18 = (-0.066, 0.0)
PLUG_DIR = Vector((-0.72, -0.69, 0.0)).normalized()
W31, W32 = -0.094, -0.443
# ---- рис. 648  [«Кронштейн 1», «Кронштейн 18», «Кронштейн 7»] ----
BR1_IN = [(0.123, -0.014), (0.123, -0.036)]          # болты 23 в резьбу крышки
BR1_OUT = [(0.164, -0.014), (0.164, -0.036)]         # болты 23 сквозь крышку в резьбу фланца бака
BAR = dict(u0=0.131, u1=0.157, v0=-0.118, v1=-0.020, w0=0.056, w1=0.080)
BR18 = (-0.102, 0.090)
# ---- платформа: проставки хомутов  [«Шланг 6 и проставки 30 / хомуты 33 на платформе»] ----
STAND_HOSE = [(-2.10, 3.24), (-2.04, 2.96), (-1.97, 2.70), (-1.86, 2.50)]                 # трасса шланга магистрали к овальному окну — ОЦЕНКА
STAND_HARN = [(-2.12, 3.98, 27), (-2.00, 4.16, 30)]
BR12 = (-1.90, 4.30)
SP30_L, SP27_L = 0.050, 0.060


def Lp(u, v, w):
    return Vector((X0 - u, Y0 + w, Z0 + v))


def Ld(du, dv, dw):
    return Vector((-du, dw, dv))


def ob(coll, M, label, pn, fig, bm, mat, rho):
    return F._obj(coll, M, "%s@%s@%s" % (label, pn, fig), bm, mat, rho, True)


def XZ(u, v):
    return (X0 - u, Z0 + v)


def hole(u, v, r, n=12):
    return _circ(X0 - u, Z0 + v, r, n)[::-1]


def puv(pts):
    return [XZ(u, v) for u, v in pts]


def polar(a, r=BOLT_R):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def cyl(bm, p, d, r, L, seg=24):
    rev(bm, p, d, [(0.0001, 0.0), (r, 0.0), (r, L), (0.0001, L)], seg)


def tube(bm, p, d, ri, ro, L, seg=24):
    rev(bm, p, d, [(ri, 0.0), (ro, 0.0), (ro, L), (ri, L)], seg)


def hexbar(bm, p, d, af, L):
    """Шестигранник «под ключ» af вдоль d от p."""
    d = Vector(d).normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = (ref - d * ref.dot(d)).normalized(); e2 = d.cross(e1)
    R = af / 2 / math.cos(math.pi / 6)
    P = [p + (e1 * math.cos(math.pi / 3 * k) + e2 * math.sin(math.pi / 3 * k)) * R for k in range(6)]
    v0 = [bm.verts.new(_bl(q)) for q in P]; v1 = [bm.verts.new(_bl(q + d * L)) for q in P]
    fs = [bm.faces.new(v0[::-1]), bm.faces.new(v1)]
    for k in range(6):
        fs.append(bm.faces.new((v0[k], v0[(k + 1) % 6], v1[(k + 1) % 6], v1[k])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def oring(bm, c, d, R, r, seg=32):
    _rev(bm, c, d, [(R + r * math.cos(2 * math.pi * i / 10), r * math.sin(2 * math.pi * i / 10)) for i in range(10)], seg)


def screw(coll, M, fig, pn, wpn, d, L, p, a, wt=None, wd=None):
    return bolt_w(coll, M, fig, pn, wpn, d, L, p, a, wt if wt is not None else max(0.0012, d * 0.16), wd or 1.9 * d)


def hosepipe(bm, pts, r, bend=0.04, seg=16):
    return DK.pipe(bm, pts, r, bend, seg)


def ring_uv(R, n=72):
    return [XZ(R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]


def cover_outline():
    """Крышка 29: круг R 0,1805 с приливом к −u под кронштейны 7 клапана 46 (разрез A-A: край плиты u −0,231)."""
    a1, a2 = -163.25, 167.2
    pts = [(PL_R * math.cos(math.radians(a1 + (a2 - a1) * k / 120)), PL_R * math.sin(math.radians(a1 + (a2 - a1) * k / 120))) for k in range(121)]
    pts += [(TAB[0], TAB[2]), (TAB[0], TAB[1])]
    return puv(pts)


# ================================================================ рис. 645: бак, крышка, обвязка
def tank_and_cover(coll, M):
    out = []
    pd = PLUG_DIR
    # бак 561-95-8A520: обечайка (сверловка под пробки), бобышки пробок, плита основания, верхний фланец
    bm = bmesh.new()
    _rev(bm, Lp(0, 0, W_BASE + T_BASE), Ld(0, 0, 1), [(T_R - T_WALL, 0.0), (T_R, 0.0), (T_R, T_H - 0.008), (T_R - T_WALL, T_H - 0.008)], 72)
    o = ob(coll, M, "tank", "561-95-8A520", G09, bm, "white", STEEL)
    F._drill(o, [(Lp(pd.x * (T_R + 0.003), pd.y * (T_R + 0.003), w), Ld(-pd.x, -pd.y, 0), 0.010, 0.010) for w in (W31, W32)])
    bm = bmesh.new(); bm.from_mesh(o.data)
    for w in (W31, W32):
        tube(bm, Lp(pd.x * (T_R - 0.001), pd.y * (T_R - 0.001), w), Ld(pd.x, pd.y, 0), 0.0100, 0.022, 0.014, 32)
    _prism_xz(bm, ring_uv(PL_R), DK.DECK_T, DK.DECK_T + T_BASE, [hole(*polar(30 + 60 * k), 0.0055) for k in range(6)])
    fh = [ring_uv(T_R - T_WALL)[::-1]] + [hole(*polar(a), 0.0034) for a in B2_ANG] + [hole(*polar(a), 0.0045) for a in EYE_ANG]
    fh += [hole(u, v, 0.00425) for u, v in BR1_OUT]
    _prism_xz(bm, ring_uv(PL_R), Y0 + W_FL - 0.008, Y0 + W_FL, fh)
    bm.to_mesh(o.data); bm.free(); o["mass"] = float(F._volume_of(o) * STEEL)
    out.append(o)
    # прокладка 17 между фланцем бака и крышкой
    gh = [ring_uv(T_R - T_WALL)[::-1]] + [hole(*polar(a), 0.0045) for a in B2_ANG + EYE_ANG] + [hole(u, v, 0.0055) for u, v in BR1_OUT]
    bm = bmesh.new(); _prism_xz(bm, ring_uv(PL_R), Y0 + W_FL, Y0 - PL_T, gh)
    out.append(ob(coll, M, "gasket", "LI249355", G09, bm, "rubber", RUBBER))
    # крышка 29
    ch = [hole(0, 0, 0.020, 24), hole(PIPE28[0], PIPE28[1], PIPE28[3] + 0.0005, 16), hole(FILL[0], FILL[1], 0.020, 24),
          hole(GAUGE26[0], GAUGE26[1], 0.0035), hole(FIT39[0], FIT39[1], 0.006), hole(BR18[0], BR18[1], 0.00425)]
    ch += [hole(*polar(a), 0.0045) for a in B2_ANG + EYE_ANG] + [hole(u, v, 0.0055) for u, v in BR1_OUT]
    ch += [hole(u, v, 0.00425) for u, v in BR1_IN] + [hole(u, v, 0.0034) for u, v in SCR14]
    ch += [hole(u, v, 0.0025) for u, v in FILL_SCR] + [hole(u, v, 0.0035) for u, v in TAB_BOLTS]
    bm = bmesh.new(); _prism_xz(bm, cover_outline(), Y0 - PL_T, Y0, ch)
    out.append(ob(coll, M, "cover", "561-95-8A510", G09, bm, "white", STEEL))
    # болты 2 (М8) с пружинными шайбами 1 — в резьбу фланца бака; под болтом 247,5° — лапка кронштейна 7 рис. 648
    for a in B2_ANG:
        u, v = polar(a)
        out += screw(coll, M, G09, "LI50015", "LI66220", 0.008, 0.022, Lp(u, v, 0.003 if a == B7_ANG else 0.0), (0, 1, 0), 0.002, 0.0146)
    # рым-болты 20 (М8): кольцо в радиальной плоскости (вид сверху рис. 645), гайка 19 с шайбой 1 под фланцем бака
    for a in EYE_ANG:
        u, v = polar(a)
        tng = Ld(-math.sin(math.radians(a)), math.cos(math.radians(a)), 0)
        bm = bmesh.new()
        cyl(bm, Lp(u, v, -0.031), (0, 1, 0), 0.0040, 0.031, 16)
        tube(bm, Lp(u, v, 0.0), (0, 1, 0), 0.0040, 0.0085, 0.006, 24)
        cyl(bm, Lp(u, v, 0.006), (0, 1, 0), 0.0040, 0.0025, 16)
        oring(bm, Lp(u, v, 0.020), tng, 0.0100, 0.0040, 32)
        out.append(ob(coll, M, "eye_bolt", "LI276300", G09, bm, "zinc", STEEL))
        bm = bmesh.new(); FST.ring_washer(bm, Lp(u, v, W_FL - 0.008), Ld(0, 0, -1), 0.0042, 0.0073, 0.002, conv=_bl)
        out.append(ob(coll, M, "washer", "LI66220", G09, bm, "zinc", STEEL))
        bm = bmesh.new(); FST.nut(bm, Lp(u, v, W_FL - 0.010), Ld(0, 0, -1), 0.008, 0.0065, conv=_bl)
        out.append(ob(coll, M, "nut", "LI51005", G09, bm, "zinc", STEEL))
    # пробка 31 в верхней бобышке; внизу — патрубок 5 с пробкой 32
    d = Ld(pd.x, pd.y, 0)
    c = Lp(pd.x * (T_R + 0.013), pd.y * (T_R + 0.013), W31)
    bm = bmesh.new(); hexbar(bm, c, d, 0.032, 0.010); cyl(bm, c - d * 0.014, d, 0.0099, 0.0145, 24)
    out.append(ob(coll, M, "plug", "561-95-8A630", G09, bm, "zinc", STEEL))
    c = Lp(pd.x * (T_R + 0.013), pd.y * (T_R + 0.013), W32)
    bm = bmesh.new(); cyl(bm, c - d * 0.014, d, 0.0099, 0.0145, 24); hexbar(bm, c + d * 0.0005, d, 0.027, 0.010)
    tube(bm, c + d * 0.0105, d, 0.0099, 0.0135, 0.020, 24)
    out.append(ob(coll, M, "tube", "LI276853", G09, bm, "zinc", STEEL))
    c2 = c + d * 0.0305
    bm = bmesh.new(); cyl(bm, c2 - d * 0.015, d, 0.0099, 0.015, 24); hexbar(bm, c2, d, 0.024, 0.010)
    out.append(ob(coll, M, "plug", "561-95-8A640", G09, bm, "zinc", STEEL))
    # заливная крышка 22 с прокладкой 21, 5 винтов 24 и шайб 23 (плоский бурт под шайбами)
    bm = bmesh.new()
    _prism_xz(bm, ring_uv_c(FILL[0], FILL[1], FILL[2]), Y0, Y0 + 0.0015, [ring_uv_c(FILL[0], FILL[1], 0.020)[::-1]] + [hole(u, v, 0.0033) for u, v in FILL_SCR])
    out.append(ob(coll, M, "gasket", "LI274540", G09, bm, "rubber", RUBBER))
    bm = bmesh.new(); rev(bm, Lp(FILL[0], FILL[1], 0.0015), Ld(0, 0, 1), [(0.0001, 0.0), (FILL[2], 0.0), (FILL[2], 0.003), (0.022, 0.003), (0.018, 0.007), (0.0001, 0.007)], 40)
    o = ob(coll, M, "cover", "LI277681", G09, bm, "black", STEEL)
    F._drill(o, [(Lp(u, v, 0.010), Ld(0, 0, -1), 0.0033, 0.012) for u, v in FILL_SCR])
    out.append(o)
    for u, v in FILL_SCR:
        out += screw(coll, M, G09, "LI50088", "LI68991", 0.005, 0.012, Lp(u, v, 0.0045), (0, 1, 0), 0.0012, 0.010)
    return out


def ring_uv_c(cu, cv, R, n=40):
    return [XZ(cu + R * math.cos(2 * math.pi * k / n), cv + R * math.sin(2 * math.pi * k / n)) for k in range(n)]


def follower_and_pipe(coll, M):
    out = []
    # поршень-толкатель LI85489: диск с манжетами по стенке бака, отверстия под трубку 33 и трубу 28
    bm = bmesh.new()
    c = Lp(0, 0, FOLLOW_W)
    poly = [(X0 - (T_R - 0.003) * math.cos(2 * math.pi * k / 64), Z0 + (T_R - 0.003) * math.sin(2 * math.pi * k / 64)) for k in range(64)]
    _prism_xz(bm, poly, c.y, c.y + 0.006, [_circ(X0, Z0, TUBE[1] + 0.0005, 24)[::-1], hole(PIPE28[0], PIPE28[1], PIPE28[3] + 0.0005, 16)])
    for dw in (0.006, 0.020):
        tube(bm, c + Vector((0, dw, 0)), (0, 1, 0), T_R - 0.030, T_R - T_WALL, 0.004, 64)
    tube(bm, c + Vector((0, 0.006, 0)), (0, 1, 0), T_R - 0.032, T_R - 0.026, 0.018, 64)
    tube(bm, c - Vector((0, 0.020, 0)), (0, 1, 0), TUBE[1] + 0.0005, TUBE[1] + 0.006, 0.026, 32)
    out.append(ob(coll, M, "follower", "LI85489", G09, bm, "black", STEEL))
    # труба 28 (слив в бак) ввёрнута в тройник 11 на крышке; под крышкой — прокладка 12 и гайка 13 (разрез A-A)
    u, v, ri, ro, wb = PIPE28
    bm = bmesh.new(); tube(bm, Lp(u, v, wb), (0, 1, 0), ri, ro, 0.012 - wb, 24)
    out.append(ob(coll, M, "pipe", "561-95-84640", G09, bm, "zinc", STEEL))
    bm = bmesh.new(); tube(bm, Lp(u, v, -PL_T - 0.0015), (0, 1, 0), ro, 0.019, 0.0015, 32)
    out.append(ob(coll, M, "gasket", "LI31010", G09, bm, "rubber", RUBBER))
    bm = bmesh.new(); hexbar(bm, Lp(u, v, -PL_T - 0.0115), (0, 1, 0), 0.030, 0.010)
    o = ob(coll, M, "nut", "LI12538", G09, bm, "zinc", STEEL)
    F._drill(o, [(Lp(u, v, 0.005), (0, -1, 0), ro, 0.025)])
    out.append(o)
    tu, tv, th, tw = TEE
    sq = puv([(tu - th, tv - th), (tu + th, tv - th), (tu + th, tv + th), (tu - th, tv + th)])
    bm = bmesh.new()
    _prism_xz(bm, sq, Y0, Y0 + 0.012, [hole(u, v, ro, 16)])
    _prism_xz(bm, sq, Y0 + 0.012, Y0 + tw)
    out.append(ob(coll, M, "tee", "LI272717", G09, bm, "bronze", BRASS))
    # клапан разгрузки 27: крепёжный ниппель в бобышку картера, корпус вдоль +u (вид сверху и разрез A-A), регулятор;
    # слив — трубкой вниз в верх тройника 11; порт +v — шланг 33 от насоса; порт −v — коллектор кронштейна 1
    bm = bmesh.new()
    cyl(bm, Lp(CK["u"] - CK["t"], 0, W27), Ld(1, 0, 0), 0.0055, CK["t"], 16)
    hexbar(bm, Lp(CK["u"], 0, W27), Ld(1, 0, 0), 0.022, 0.016)
    cyl(bm, Lp(CK["u"] + 0.016, 0, W27), Ld(1, 0, 0), 0.012, 0.074, 32)
    cyl(bm, Lp(0.150, 0, W27), Ld(1, 0, 0), 0.009, 0.010, 24)
    cyl(bm, Lp(0.092, 0, W27), Ld(0, 1, 0), 0.007, 0.018, 20)
    cyl(bm, Lp(0.144, 0, W27), Ld(0, -1, 0), 0.007, -BAR["v1"], 20)
    DK.pipe(bm, [Lp(0.118, 0, W27 - 0.008), Lp(0.118, 0, 0.046), Lp(tu, tv, 0.040), Lp(tu, tv, tw)], 0.005, 0.006, 16)
    out.append(ob(coll, M, "valve", "561-95-84630", G09, bm, "zinc", STEEL))
    return out


def head_plumbing(coll, M):
    """Обвязка: выход насоса (переходник 4 на картере) → шланг 33 (петля под мотором) → клапан разгрузки 27 → коллектор
    кронштейна 1 (рис. 648) → шланг 6 → вход клапана сброса 46 (ниппель 38, угольник 37); слив клапана 46 → шланг 34 (петля
    вокруг передней стороны) → обратный клапан 36 → переходник 35 → тройник 11 → труба 28 в бак. Соединения — ОЦЕНКА."""
    out = []
    b = BLK
    # кронштейны 7 (LI270723): швеллер — лапка на приливе крышки (болты 8, шайбы 9, гайки 10 снизу), стенка, полка под клапаном
    for vv in B7V:
        bm = bmesh.new()
        strip = lambda u0, u1: puv([(u0, vv - 0.010), (u1, vv - 0.010), (u1, vv + 0.010), (u0, vv + 0.010)])
        _prism_xz(bm, strip(-0.236, -0.196), Y0, Y0 + 0.005, [hole(-0.206, vv, 0.0035), hole(-0.226, vv, 0.0035)])
        box(bm, X0 + 0.191, X0 + 0.196, Y0, Y0 + 0.041, Z0 + vv - 0.010, Z0 + vv + 0.010)
        _prism_xz(bm, strip(-0.236, -0.196), Y0 + 0.036, Y0 + 0.041, [hole(-0.226, vv, 0.0035)])
        out.append(ob(coll, M, "bracket", "LI270723", G09, bm, "black", STEEL))
        for uu in (-0.206, -0.226):
            out += screw(coll, M, G09, "LI50016", "", 0.006, 0.020, Lp(uu, vv, 0.005), (0, 1, 0))
            bm = bmesh.new(); FST.ring_washer(bm, Lp(uu, vv, -PL_T), Ld(0, 0, -1), 0.0033, 0.0065, 0.0015, conv=_bl)
            out.append(ob(coll, M, "washer", "LI66246", G09, bm, "zinc", STEEL))
            bm = bmesh.new(); FST.nut(bm, Lp(uu, vv, -PL_T - 0.0015), Ld(0, 0, -1), 0.006, 0.005, conv=_bl)
            out.append(ob(coll, M, "nut", "LI51026", G09, bm, "zinc", STEEL))
        out += screw(coll, M, G09, "LI50034", "LI66246", 0.006, 0.016, Lp(-0.226, vv, 0.036), (0, -1, 0), 0.0015, 0.013)
    # клапан сброса 46 (561-95-8A540): корпус на кронштейнах, прокладка 8A560, соленоид 24 В с разъёмом
    bm = bmesh.new()
    blk = puv([(b["u0"], b["v0"]), (b["u1"], b["v0"]), (b["u1"], b["v1"]), (b["u0"], b["v1"])])
    _prism_xz(bm, blk, Y0 + b["w0"], Y0 + 0.055, [hole(-0.226, vv, 0.0026) for vv in B7V])
    _prism_xz(bm, blk, Y0 + 0.055, Y0 + b["w1"])
    cu, cv = COIL
    box(bm, X0 - (cu - 0.018), X0 - (cu + 0.018), Y0 + b["w1"] + 0.0015, Y0 + 0.082, Z0 + cv - 0.018, Z0 + cv + 0.018)
    cyl(bm, Lp(cu, cv, 0.082), (0, 1, 0), 0.018, 0.053, 32)
    cyl(bm, Lp(cu, cv, 0.135), (0, 1, 0), 0.008, 0.010, 20)
    box(bm, X0 + 0.196, X0 + 0.208, Y0 + 0.100, Y0 + 0.125, Z0 + cv - 0.008, Z0 + cv + 0.008)
    out.append(ob(coll, M, "valve", "561-95-8A540", G10, bm, "black", STEEL))
    bm = bmesh.new(); box(bm, X0 - (cu - 0.020), X0 - (cu + 0.020), Y0 + b["w1"], Y0 + b["w1"] + 0.0015, Z0 + cv - 0.020, Z0 + cv + 0.020)
    out.append(ob(coll, M, "gasket", "561-95-8A560", G10, bm, "rubber", RUBBER))
    # угольник 3 на торце −u (вид спереди: шестигранник, отвод к −v)
    bm = bmesh.new()
    hexbar(bm, Lp(b["u0"], -0.008, 0.058), Ld(-1, 0, 0), 0.028, 0.022)
    cyl(bm, Lp(-0.270, -0.008, 0.058), Ld(0, -1, 0), 0.0095, 0.014, 20)
    hexbar(bm, Lp(-0.270, -0.022, 0.058), Ld(0, -1, 0), 0.028, 0.014)
    out.append(ob(coll, M, "elbow", "LI10160", G09, bm, "bronze", BRASS))
    # вход: ниппель 38 и угольник 37 на грани +u
    bm = bmesh.new(); hexbar(bm, Lp(b["u1"], -0.002, 0.058), Ld(1, 0, 0), 0.020, 0.016)
    out.append(ob(coll, M, "nipple", "561-95-84790", G09, bm, "zinc", STEEL))
    bm = bmesh.new(); cyl(bm, Lp(-0.182, -0.002, 0.058), Ld(1, 0, 0), 0.0095, 0.019, 20); cyl(bm, Lp(E37, -0.002, 0.058), Ld(0, -1, 0), 0.0095, 0.022, 20)
    out.append(ob(coll, M, "elbow", "561-95-8A550", G09, bm, "zinc", STEEL))
    # выход насоса: переходник 4 на грани +u картера (вид сбоку: v −0,04…0, w ≈ 0,02) → шланг 33
    bm = bmesh.new(); cyl(bm, Lp(CK["u"] - CK["t"], 0.024, 0.030), Ld(1, 0, 0), 0.006, CK["t"], 16); hexbar(bm, Lp(CK["u"], 0.024, 0.030), Ld(1, 0, 0), 0.022, 0.018)
    out.append(ob(coll, M, "adapter", "LI12989", G09, bm, "bronze", BRASS))
    bm = bmesh.new()
    hosepipe(bm, [Lp(0.078, 0.024, 0.030), Lp(0.105, 0.024, 0.030), Lp(0.128, 0.045, 0.030), Lp(0.128, 0.120, 0.030), Lp(0.122, 0.142, 0.040),
                  Lp(0.100, 0.145, 0.058), Lp(0.092, 0.125, W27), Lp(0.092, 0.018, W27)], 0.0065, 0.012)
    out.append(ob(coll, M, "hose", "561-95-84720", G09, bm, "rubber", RUBBER))
    # слив клапана 46: шланг 34 вокруг передней стороны → обратный клапан 36 → переходник 35 → тройник 11
    bm = bmesh.new()
    hosepipe(bm, [Lp(-0.226, b["v0"], 0.058), Lp(-0.226, -0.066, 0.058), Lp(-0.222, -0.100, 0.048), Lp(-0.215, -0.140, 0.035), Lp(-0.160, -0.200, 0.020), Lp(-0.060, -0.228, 0.014),
                  Lp(0.040, -0.215, 0.012), Lp(0.090, -0.175, 0.014), Lp(0.096, -0.130, 0.016), Lp(0.096, -0.088, 0.016)], 0.0085, 0.03)
    out.append(ob(coll, M, "hose", "561-95-84730", G09, bm, "rubber", RUBBER))
    bm = bmesh.new()
    hexbar(bm, Lp(0.096, -0.088, 0.016), Ld(0, 1, 0), 0.022, 0.012); cyl(bm, Lp(0.096, -0.076, 0.016), Ld(0, 1, 0), 0.010, 0.024, 24)
    hexbar(bm, Lp(0.096, -0.052, 0.016), Ld(0, 1, 0), 0.022, 0.012)
    out.append(ob(coll, M, "valve", "561-95-84770", G09, bm, "zinc", STEEL))
    bm = bmesh.new(); hexbar(bm, Lp(0.096, -0.040, 0.016), Ld(0, 1, 0), 0.020, 0.040 - TEE[2])
    out.append(ob(coll, M, "adapter", "561-95-84760", G09, bm, "zinc", STEEL))
    # указатель 26 (корпус 22 × 38 мм, стержень в резьбу крышки), пробка 18 во фланце картера, штуцер заправки 39
    gu, gv = GAUGE26
    bm = bmesh.new()
    _prism_xz(bm, rrect(X0 - gu, Z0 + gv, 0.022, 0.038, 0.005), Y0, Y0 + 0.040)
    _prism_xz(bm, rrect(X0 - gu, Z0 + gv, 0.016, 0.030, 0.004), Y0 + 0.040, Y0 + 0.044)
    cyl(bm, Lp(gu, gv, -0.050), (0, 1, 0), 0.0035, 0.050, 12)
    out.append(ob(coll, M, "gauge", "561-95-84620", G09, bm, "black", STEEL))
    pu, pv_ = PLUG18
    bm = bmesh.new(); hexbar(bm, Lp(pu, pv_, CK["w0"]), (0, 1, 0), 0.009, 0.006); cyl(bm, Lp(pu, pv_, 0.005), (0, 1, 0), 0.0040, 0.008, 16)
    out.append(ob(coll, M, "plug", "LI67007", G09, bm, "zinc", STEEL))
    fu, fv = FIT39
    bm = bmesh.new()
    cyl(bm, Lp(fu, fv, -0.008), (0, 1, 0), 0.0055, 0.008, 16); cyl(bm, Lp(fu, fv, 0.0), (0, 1, 0), 0.011, 0.008, 32)
    rev(bm, Lp(fu, fv, 0.008), (0, 1, 0), [(0.0001, 0.0), (0.0113, 0.0), (0.0113, 0.008), (0.008, 0.013), (0.0001, 0.014)], 32)
    out.append(ob(coll, M, "fitting", "561-95-84820", G09, bm, "zinc", STEEL))
    return out


# ================================================================ рис. 647: насос 561-95-8A530
def pump_unit(coll, M):
    out = []
    u, v0, v1, w0, w1, t = CK["u"], CK["v0"], CK["v1"], CK["w0"], CK["w1"], CK["t"]
    fl = puv([(-FL["u"], -FL["v"]), (FL["u"], -FL["v"]), (FL["u"], FL["v"]), (-FL["u"], FL["v"])])
    sh = [hole(su, sv, 0.0045) for su, sv in SCR14]
    # прокладка 16 под фланцем картера, винты 14 с шайбами 15 — в резьбу крышки 29
    bm = bmesh.new(); _prism_xz(bm, fl, Y0, Y0 + 0.001, [hole(0, 0, 0.020, 24)] + sh)
    out.append(ob(coll, M, "gasket", "LI277406", G09, bm, "rubber", RUBBER))
    for su, sv in SCR14:
        out += screw(coll, M, G09, "LI277728", "LI66186", 0.008, 0.025, Lp(su, sv, w0), (0, 1, 0), 0.002, 0.015)
    # картер 45: фланец, стенки 6 мм с бобышками и расточками, верхняя плита, неподвижный плунжер
    bm = bmesh.new()
    _prism_xz(bm, fl, Y0 + 0.001, Y0 + w0, [hole(0, 0, 0.017, 24)] + sh + [hole(PLUG18[0], PLUG18[1], 0.0036)])
    for s in (-1, 1):
        hs = [_circ(0.0 - v0, 0.10 - w0, 0.0062, 16)[::-1]]
        if s > 0:
            hs += [_circ(0.0 - v0, W27 - w0, 0.0055, 16)[::-1], _circ(0.024 - v0, 0.030 - w0, 0.006, 16)[::-1]]
        _prism_uv(bm, Lp(s * u, v0, w0), Ld(0, 1, 0), Ld(0, 0, 1), Ld(-s, 0, 0), [(0, 0), (v1 - v0, 0), (v1 - v0, w1 - w0), (0, w1 - w0)], t, hs)
        rev(bm, Lp(s * u, 0.0, 0.10), Ld(s, 0, 0), [(0.0062, 0.0), (0.013, 0.0), (0.013, 0.006), (0.0080, 0.006), (0.0080, 0.002), (0.0062, 0.002)], 24)
    hm = [_circ(u - t, W_AX - w0, 0.032, 32)[::-1]] + [_circ(u - t + 0.050 * math.cos(math.radians(45 + 90 * k)), W_AX - w0 + 0.050 * math.sin(math.radians(45 + 90 * k)), 0.0021, 12)[::-1] for k in range(4)]
    _prism_uv(bm, Lp(-u + t, v1, w0), Ld(1, 0, 0), Ld(0, 0, 1), Ld(0, -1, 0), [(0, 0), (2 * u - 2 * t, 0), (2 * u - 2 * t, w1 - w0), (0, w1 - w0)], t, hm)
    hf = [_circ(u - t, W_AX - w0, 0.022, 32)[::-1]] + [_circ(u - t + 0.029 * math.cos(math.radians(45 + 90 * k)), W_AX - w0 + 0.029 * math.sin(math.radians(45 + 90 * k)), 0.0021, 12)[::-1] for k in range(4)]
    _prism_uv(bm, Lp(-u + t, v0, w0), Ld(1, 0, 0), Ld(0, 0, 1), Ld(0, 1, 0), [(0, 0), (2 * u - 2 * t, 0), (2 * u - 2 * t, w1 - w0), (0, w1 - w0)], t, hf)
    top = puv([(-u, v0), (u, v0), (u, v1), (-u, v1)])
    C3 = [(su * 0.045, vv) for su in (-1, 1) for vv in (-0.020, 0.0, 0.020)]
    _prism_xz(bm, top, Y0 + w1 - t, Y0 + w1, [puv([(-0.036, -0.022), (0.036, -0.022), (0.036, 0.022), (-0.036, 0.022)])[::-1]] + [hole(a, c, 0.0021) for a, c in C3])
    for a, c in C3:
        tube(bm, Lp(a, c, w1 - t - 0.010), (0, 1, 0), 0.0021, 0.0065, 0.010, 16)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        tube(bm, Lp(0.050 * math.cos(a), v1 - t - 0.008, W_AX + 0.050 * math.sin(a)), Ld(0, 1, 0), 0.0021, 0.0060, 0.008, 16)
    cyl(bm, Lp(0, 0, w0 - 0.001), (0, -1, 0), 0.008, 0.330, 24)
    out.append(ob(coll, M, "housing", "LI272540", G10, bm, "black", ALU))
    # крышка 3 на прокладке 6, винты 1 с уплотнительными шайбами 2, щуп 4 с кольцом 5
    cpoly = puv([(-0.052, -0.034), (0.052, -0.034), (0.052, 0.034), (-0.052, 0.034)])
    DS = (0.026, -0.010)
    csh = [hole(a, c, 0.0028) for a, c in C3]
    bm = bmesh.new(); _prism_xz(bm, cpoly, Y0 + w1, Y0 + w1 + 0.001, [puv([(-0.036, -0.022), (0.036, -0.022), (0.036, 0.022), (-0.036, 0.022)])[::-1]] + csh)
    out.append(ob(coll, M, "gasket", "LI270630", G10, bm, "rubber", RUBBER))
    bm = bmesh.new(); _prism_xz(bm, cpoly, Y0 + w1 + 0.001, Y0 + w1 + 0.005, csh + [hole(DS[0], DS[1], 0.0055, 16)])
    tube(bm, Lp(DS[0], DS[1], w1 + 0.005), (0, 1, 0), 0.0055, 0.011, 0.008, 24)
    out.append(ob(coll, M, "cover", "LI275009", G10, bm, "black", ALU))
    for a, c in C3:
        p = Lp(a, c, w1 + 0.005)
        bm = bmesh.new(); tube(bm, p, (0, 1, 0), 0.0027, 0.0055, 0.0012, 16)
        out.append(ob(coll, M, "gasket", "LI252986", G10, bm, "rubber", RUBBER))
        bm = bmesh.new(); FST.bolt(bm, p + Vector((0, 0.0012, 0)), (0, 1, 0), 0.005, 0.016, conv=_bl)
        out.append(ob(coll, M, "screw", "LI270633", G10, bm, "zinc", STEEL))
    bm = bmesh.new()
    cyl(bm, Lp(DS[0], DS[1], 0.112), (0, 1, 0), 0.0025, w1 + 0.0148 - 0.112, 12)
    cyl(bm, Lp(DS[0], DS[1], w1 + 0.0148), (0, 1, 0), 0.010, 0.0052, 24); hexbar(bm, Lp(DS[0], DS[1], w1 + 0.020), (0, 1, 0), 0.016, 0.008)
    out.append(ob(coll, M, "dipstick", "LI275369", G10, bm, "zinc", STEEL))
    bm = bmesh.new(); oring(bm, Lp(DS[0], DS[1], w1 + 0.0139), (0, 1, 0), 0.0075, 0.0009)
    out.append(ob(coll, M, "oring", "LI275015", G10, bm, "rubber", RUBBER))
    # пробки 7: шайба 10 на торце бобышки, кольца 9 / 8 в цековке
    for s in (-1, 1):
        d = Ld(s, 0, 0); p = Lp(s * (u + 0.006), 0.0, 0.10)
        bm = bmesh.new(); tube(bm, p, d, 0.0062, 0.012, 0.0015, 24)
        out.append(ob(coll, M, "washer", "LI249837", G10, bm, "zinc", STEEL))
        bm = bmesh.new(); hexbar(bm, p + d * 0.0015, d, 0.022, 0.008); cyl(bm, p - d * 0.010, d, 0.0058, 0.0115, 16)
        out.append(ob(coll, M, "plug", "LI270619", G10, bm, "zinc", STEEL))
        bm = bmesh.new(); oring(bm, p - d * 0.0010, d, 0.0068, 0.0009)
        out.append(ob(coll, M, "oring", "LI249838", G10, bm, "rubber", RUBBER))
        bm = bmesh.new(); oring(bm, p - d * 0.0029, d, 0.0068, 0.0009)
        out.append(ob(coll, M, "oring", "LI270719", G10, bm, "rubber", RUBBER))
    # вал 12 с эксцентриком, шпонка 13, подшипники 15 / 38, кольца 14 / 39 / 40, уплотнение 16, кольцо 11
    ax = Ld(0, 1, 0)
    bm = bmesh.new()
    cyl(bm, Lp(0, v0 + 0.002, W_AX), ax, 0.010, v1 - v0 + 0.004, 32)
    cyl(bm, Lp(0, -0.012, W_AX - 0.006), ax, 0.016, 0.024, 32)
    out.append(ob(coll, M, "shaft", "LI272548", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); box(bm, X0 - 0.003, X0 + 0.003, Y0 + W_AX + 0.010, Y0 + W_AX + 0.0114, Z0 + v1 - 0.004, Z0 + v1 + 0.006)
    out.append(ob(coll, M, "key", "LI272560", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v1 - t - 0.0115, W_AX), ax, 0.010, 0.026, 0.0105, 32)
    out.append(ob(coll, M, "bearing", "LI272556", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v1 - t - 0.0125, W_AX), ax, 0.026, 0.0315, 0.001, 32)
    out.append(ob(coll, M, "snap_ring", "LI272561", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v1 - t - 0.001, W_AX), ax, 0.0152, 0.0315, 0.006, 32)
    out.append(ob(coll, M, "seal", "LI272554", G10, bm, "rubber", RUBBER))
    bm = bmesh.new(); tube(bm, Lp(0, v0 + t, W_AX), ax, 0.010, 0.0218, 0.009, 32)
    out.append(ob(coll, M, "bearing", "LI272555", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v0 + t + 0.009, W_AX), ax, 0.0218, 0.0245, 0.001, 32)
    out.append(ob(coll, M, "snap_ring", "LI272562", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v0 + t - 0.001, W_AX), ax, 0.010, 0.0115, 0.001, 24)
    out.append(ob(coll, M, "snap_ring", "LI272563", G10, bm, "steel_light", STEEL))
    # крышка 42 (плоский бурт под шайбами) с кольцом 41, винтами 44 и шайбами 43
    pc = Lp(0, v0, W_AX) - ax * 0.0022
    bm = bmesh.new(); oring(bm, Lp(0, v0, W_AX) - ax * 0.0011, ax, 0.024, 0.0011)
    out.append(ob(coll, M, "oring", "LI272559", G10, bm, "rubber", RUBBER))
    bm = bmesh.new(); rev(bm, pc, -ax, [(0.0001, 0.0), (0.036, 0.0), (0.036, 0.005), (0.022, 0.005), (0.020, 0.009), (0.0001, 0.009)], 40)
    o = ob(coll, M, "cover", "LI272549", G10, bm, "black", ALU)
    R29 = [Ld(0.029 * math.cos(math.radians(45 + 90 * k)), 0, 0.029 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
    F._drill(o, [(pc - ax * 0.012 + r, ax, 0.003, 0.016) for r in R29])
    out.append(o)
    for r in R29:
        out += screw(coll, M, G10, "LI272557", "LI66051", 0.005, 0.014, pc - ax * 0.005 + r, -ax, 0.0012, 0.009)
    # корпус редуктора 19 (кольцо 11 на стыке, винты 22 с шайбами 21 в стенку картера), планетарный ряд 23 (винты 24),
    # выходной вал 17 (втулка на шпонке), муфта 25, кольцо 20 у мотора
    pv = Lp(0, PV0, W_AX)
    bm = bmesh.new(); oring(bm, Lp(0, v1 + 0.0011, W_AX), ax, 0.0395, 0.0011)
    out.append(ob(coll, M, "oring", "LI272567", G10, bm, "rubber", RUBBER))
    bm = bmesh.new()
    rev(bm, pv, ax, [(0.032, 0.0), (0.056, 0.0), (0.056, 0.008), (0.044, 0.008), (0.044, L19), (0.038, L19), (0.038, 0.012), (0.032, 0.012)], 48)
    o = ob(coll, M, "housing", "LI272541", G10, bm, "black", ALU)
    R50 = [Ld(0.050 * math.cos(math.radians(45 + 90 * k)), 0, 0.050 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
    R34 = [Ld(0.034 * math.cos(math.radians(90 * k)), 0, 0.034 * math.sin(math.radians(90 * k))) for k in range(4)]
    F._drill(o, [(pv + ax * 0.014 + r, -ax, 0.0028, 0.016) for r in R50] + [(pv + ax * 0.012 + r, -ax, 0.0017, 0.008) for r in R34])
    bm = bmesh.new(); bm.from_mesh(o.data)
    RM = [Ld(0.052 * math.cos(math.radians(90 + 120 * k)), 0, 0.052 * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
    for r in RM:
        tube(bm, pv + ax * (L19 - 0.012) + r, ax, 0.0035, 0.0085, 0.0095, 20)
    bm.to_mesh(o.data); bm.free(); o["mass"] = float(F._volume_of(o) * ALU)
    out.append(o)
    for r in R50:
        out += screw(coll, M, G10, "LI272564", "LI272566", 0.005, 0.020, pv + ax * 0.008 + r, ax, 0.0012, 0.010)
    bm = bmesh.new()
    rpoly = [(0.0378 * math.cos(2 * math.pi * k / 60), 0.0378 * math.sin(2 * math.pi * k / 60)) for k in range(60)]
    rh = [[(0.030 * math.cos(2 * math.pi * k / 60), 0.030 * math.sin(2 * math.pi * k / 60)) for k in range(60)][::-1]]
    rh += [_circ(0.034 * math.cos(math.radians(90 * k)), 0.034 * math.sin(math.radians(90 * k)), 0.0021, 12)[::-1] for k in range(4)]
    _prism_uv(bm, pv + ax * 0.012, Ld(1, 0, 0), Ld(0, 0, 1), ax, rpoly, 0.026, rh)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        cyl(bm, pv + ax * 0.018 + Ld(0.019 * math.cos(a), 0, 0.019 * math.sin(a)), ax, 0.0105, 0.020, 24)
    cyl(bm, pv + ax * 0.018, ax, 0.0085, 0.020, 24)
    tube(bm, pv + ax * 0.011, ax, 0.015, 0.029, 0.006, 40)
    out.append(ob(coll, M, "gear_set", "LI272663", G10, bm, "steel_light", STEEL))
    for r in R34:
        bm = bmesh.new(); FST.bolt(bm, pv + ax * 0.038 + r, ax, 0.004, 0.032, conv=_bl)
        out.append(ob(coll, M, "screw", "LI272574", G10, bm, "zinc", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, v1 - 0.004, W_AX), ax, 0.0118, 0.015, (PV0 + 0.014) - (v1 - 0.004), 32)
    out.append(ob(coll, M, "shaft", "LI272546", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, pv + ax * 0.038, ax, 0.0045, 0.0085, L19 + 0.0017 - 0.038, 24)
    out.append(ob(coll, M, "coupling", "LI272709", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); oring(bm, pv + ax * (L19 + 0.0011), ax, 0.041, 0.0011)
    out.append(ob(coll, M, "oring", "LI272544", G10, bm, "rubber", RUBBER))
    # мотор 26: корпус, задний фланец с 3 отверстиями, купол, 24 ребра (сдвинуты от винтов), коробка выводов
    pm = Lp(0, MOT[0], W_AX); Lm = MOT[1] - MOT[0]
    bm = bmesh.new()
    rev(bm, pm, ax, [(0.0001, 0.0), (0.048, 0.0), (0.048, Lm - 0.006), (0.0001, Lm - 0.006)], 48)
    mh = [_circ(0.052 * math.cos(math.radians(90 + 120 * k)), 0.052 * math.sin(math.radians(90 + 120 * k)), 0.0034, 12)[::-1] for k in range(3)]
    _prism_uv(bm, pm + ax * (Lm - 0.006), Ld(1, 0, 0), Ld(0, 0, 1), ax, [(0.058 * math.cos(2 * math.pi * k / 48), 0.058 * math.sin(2 * math.pi * k / 48)) for k in range(48)], 0.006, mh)
    rev(bm, pm + ax * Lm, ax, [(0.0001, 0.0), (0.040, 0.0), (0.036, 0.004), (0.0001, 0.005)], 40)
    for k in range(24):
        a = math.radians(7.5 + 15 * k)
        n = Ld(math.cos(a), 0, math.sin(a)); tng = Ld(-math.sin(a), 0, math.cos(a))
        q0 = pm + ax * 0.008 + n * 0.047
        P = [q0 - tng * 0.0015, q0 + tng * 0.0015, q0 + tng * 0.0015 + n * 0.0125, q0 - tng * 0.0015 + n * 0.0125]
        hexa(bm, [tuple(p) for p in P] + [tuple(p + ax * (Lm - 0.014)) for p in P])
    box(bm, X0 - 0.018, X0 + 0.018, Y0 + W_AX + 0.046, Y0 + W_AX + 0.066, Z0 + MOT[0] + 0.020, Z0 + MOT[0] + 0.050)
    out.append(ob(coll, M, "motor", "LI272545", G10, bm, "black", STEEL))
    for r in RM:
        out += screw(coll, M, G10, "LI50051", "LI272569", 0.006, 0.094, pm + ax * Lm + r, ax, 0.0016, 0.011)
        bm = bmesh.new(); FST.nut(bm, pv + ax * (L19 - 0.012) + r, -ax, 0.006, 0.005, conv=_bl)
        out.append(ob(coll, M, "nut", "LI51304", G10, bm, "zinc", STEEL))
    # подвижная трубка 33 с подшипником 29 на эксцентрике и уплотнениями 30 / 31 / 32; низ: втулка 35, проставка 34, пробка 36, кольцо 37
    bm = bmesh.new(); tube(bm, Lp(0, -0.012, W_AX - 0.006), ax, 0.016, 0.022, 0.024, 32)
    for s in (-1, 1):
        box(bm, X0 - s * 0.006, X0 - s * 0.012, Y0 + 0.074, Y0 + W_AX - 0.006 - 0.019, Z0 - 0.012, Z0 + 0.012)
    out.append(ob(coll, M, "bearing", "LI270674", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); tube(bm, Lp(0, 0, TUBE[2]), (0, 1, 0), TUBE[0], TUBE[1], 0.068 - TUBE[2], 32)
    box(bm, X0 - 0.014, X0 + 0.014, Y0 + 0.068, Y0 + 0.074, Z0 - 0.012, Z0 + 0.012)
    out.append(ob(coll, M, "tube", "LI275190", G10, bm, "zinc", STEEL))
    for pn, lab, w in (("LI249839", "oring", 0.004), ("LI270652", "washer", 0.0075), ("LI34431", "oring", 0.0105)):
        bm = bmesh.new()
        if lab == "oring":
            oring(bm, Lp(0, 0, w), (0, 1, 0), TUBE[1] + 0.0007, 0.0007)
        else:
            tube(bm, Lp(0, 0, w - 0.001), (0, 1, 0), TUBE[1] + 0.0002, 0.0168, 0.002, 32)
        out.append(ob(coll, M, lab, pn, G10, bm, "rubber" if lab == "oring" else "zinc", RUBBER if lab == "oring" else STEEL))
    pb = Lp(0, 0, TUBE[2])
    bm = bmesh.new(); tube(bm, pb + Vector((0, 0.030, 0)), (0, 1, 0), 0.0085, TUBE[0], 0.020, 24)
    out.append(ob(coll, M, "bushing", "C1", G10, bm, "bronze", BRASS))
    bm = bmesh.new(); tube(bm, pb + Vector((0, 0.012, 0)), (0, 1, 0), 0.0050, 0.0085, 0.018, 20)
    out.append(ob(coll, M, "spacer", "LI276279", G10, bm, "steel_light", STEEL))
    bm = bmesh.new(); cyl(bm, pb - Vector((0, 0.010, 0)), (0, 1, 0), TUBE[1], 0.010, 32); cyl(bm, pb, (0, 1, 0), TUBE[0], 0.012, 32)
    out.append(ob(coll, M, "plug", "LI270707", G10, bm, "zinc", STEEL))
    bm = bmesh.new(); tube(bm, pb - Vector((0, 0.0105, 0)), (0, 1, 0), 0.008, TUBE[1] - 0.001, 0.0005, 24)
    out.append(ob(coll, M, "ring", "LI270705", G10, bm, "steel_light", STEEL))
    return out


# ================================================================ рис. 648: реле, манометр, шланг, кронштейны, жгут
def instruments(coll, M):
    out = []
    B = BAR
    bu = 0.5 * (B["u0"] + B["u1"])
    # кронштейн 1: лапка (4 болта 23 с шайбами 24), стенка, колодка-коллектор (сквозная резьба под болт 15)
    bm = bmesh.new()
    foot = puv([(0.113, -0.004), (0.175, -0.004), (0.175, -0.030), (0.163, -0.047), (0.113, -0.047)])
    _prism_xz(bm, foot, Y0, Y0 + 0.005, [hole(u, v, 0.0055) for u, v in BR1_IN + BR1_OUT])
    box(bm, X0 - 0.141, X0 - 0.147, Y0 + 0.005, Y0 + B["w0"], Z0 - 0.044, Z0 - 0.020)
    _prism_uv(bm, Lp(B["u0"], B["v0"], B["w0"]), Ld(0, 1, 0), Ld(0, 0, 1), Ld(1, 0, 0), [(0, 0), (B["v1"] - B["v0"], 0), (B["v1"] - B["v0"], B["w1"] - B["w0"]), (0, B["w1"] - B["w0"])],
              B["u1"] - B["u0"], [_circ(0.010, 0.012, 0.00425, 12)[::-1]])
    out.append(ob(coll, M, "bracket", "561-95-83190", G11, bm, "black", STEEL))
    for u, v in BR1_IN + BR1_OUT:
        out += bolt_w(coll, M, G11, "01010-81025", "01643-31032", 0.010, 0.025, Lp(u, v, 0.005), (0, 1, 0), 0.0023, 0.020)
    # манометр 4 (циферблат Ø 63,5, к проходу) и реле давления 2 на ниппеле 3 — сверху колодки (деталь A)
    g = Lp(bu, -0.082, B["w1"])
    bm = bmesh.new(); hexbar(bm, g, (0, 1, 0), 0.014, 0.010); cyl(bm, g + Vector((0, 0.010, 0)), (0, 1, 0), 0.004, 0.0045, 12)
    rev(bm, Lp(bu - 0.012, -0.082, 0.128), Ld(1, 0, 0), [(0.0001, 0.0), (0.0335, 0.0), (0.0335, 0.022), (0.030, 0.025), (0.0001, 0.025)], 48)
    out.append(ob(coll, M, "gauge", "427-S95-2410", G11, bm, "black", STEEL))
    n0 = Lp(bu, -0.032, B["w1"])
    bm = bmesh.new(); hexbar(bm, n0, (0, 1, 0), 0.014, 0.008); cyl(bm, n0 + Vector((0, 0.008, 0)), (0, 1, 0), 0.0045, 0.012, 16)
    out.append(ob(coll, M, "nipple", "427-S95-2160", G11, bm, "zinc", STEEL))
    s0 = n0 + Vector((0, 0.020, 0))
    bm = bmesh.new(); hexbar(bm, s0, (0, 1, 0), 0.024, 0.012); cyl(bm, s0 + Vector((0, 0.012, 0)), (0, 1, 0), 0.0125, 0.040, 32)
    cyl(bm, s0 + Vector((0, 0.052, 0)), (0, 1, 0), 0.006, 0.008, 16)
    out.append(ob(coll, M, "switch", "427-S95-2420", G11, bm, "black", STEEL))
    # кронштейн 13 на грани −u колодки: болт 15 с шайбой 16, хомут 14 гофры реле
    bm = bmesh.new()
    _prism_uv(bm, Lp(0.127, B["v0"], 0.044), Ld(0, 1, 0), Ld(0, 0, 1), Ld(1, 0, 0), [(0, 0), (0.020, 0), (0.020, 0.036), (0, 0.036)], 0.004, [_circ(0.010, 0.024, 0.0055, 12)[::-1]])
    out.append(ob(coll, M, "bracket", "561-95-8A580", G11, bm, "black", STEEL))
    bm = bmesh.new(); p_clip(bm, Lp(0.127, -0.108, 0.068), Ld(-1, 0, 0), Ld(0, -1, 0), 0.0075, 0.010)
    out.append(ob(coll, M, "clip", "04434-50810", G11, bm, "zinc", STEEL))
    out += bolt_w(coll, M, G11, "01010-81020", "01643-31032", 0.010, 0.020, Lp(0.1258, -0.108, 0.068), Ld(-1, 0, 0), 0.0023, 0.020)
    # соединители 5: «d» (торец −v колодки, кольцо 17), «a» (грань +u, кольцо 17, к J3710 — открыт), у угольника 37
    def conn(p, d):
        bm = bmesh.new(); hexbar(bm, p, d, 0.027, 0.016); cyl(bm, p + d * 0.016, d, 0.0105, 0.010, 24)
        return ob(coll, M, "connector", "561-95-83820", G11, bm, "zinc", STEEL)
    out.append(conn(Lp(bu, B["v0"], W27), Ld(0, -1, 0)))
    bm = bmesh.new(); oring(bm, Lp(bu, B["v0"] - 0.026 - 0.0011, W27), Ld(0, 1, 0), 0.0085, 0.0011)
    out.append(ob(coll, M, "oring", "02896-21012", G11, bm, "rubber", RUBBER))
    out.append(conn(Lp(B["u1"], -0.040, W27), Ld(1, 0, 0)))
    bm = bmesh.new(); oring(bm, Lp(B["u1"] + 0.026 + 0.0011, -0.040, W27), Ld(1, 0, 0), 0.0085, 0.0011)
    out.append(ob(coll, M, "oring", "02896-21012", G11, bm, "rubber", RUBBER))
    out.append(conn(Lp(E37, -0.024, 0.058), Ld(0, -1, 0)))
    # шланг 6: «d» → кронштейн 7 (хомут B) → угольник 37 клапана 46 (трасса над крышкой, вид сверху рис. 645)
    bm = bmesh.new()
    hosepipe(bm, [Lp(bu, B["v0"] - 0.0282, W27), Lp(bu, -0.152, W27), Lp(0.115, -0.160, 0.062), Lp(0.060, -0.158, 0.050), Lp(0.0, -0.148, 0.035),
                  Lp(-0.0541, -0.1305, 0.023), Lp(-0.110, -0.105, 0.032), Lp(-0.150, -0.088, 0.050), Lp(E37, -0.068, 0.058), Lp(E37, -0.050, 0.058)], 0.008, 0.025)
    out.append(ob(coll, M, "hose", "02767-004A7", G11, bm, "rubber", RUBBER))
    # кронштейн 7 (426-35-11590) под болтом 2 на 247,5°: лапка, стойка с приварной гайкой; болт 10 с шайбой 11 держит
    # 2 хомута 8 с подушками 9 (A — гофра реле, B — шланг 6)
    ca, sa = math.cos(math.radians(B7_ANG)), math.sin(math.radians(B7_ANG))
    er, et = (ca, sa), (-sa, ca)
    P = lambda rr, tt: (er[0] * rr + et[0] * tt, er[1] * rr + et[1] * tt)
    bm = bmesh.new()
    _prism_xz(bm, puv([P(0.154, -0.011), P(0.176, -0.011), P(0.176, 0.011), P(0.154, 0.011)]), Y0, Y0 + 0.003, [hole(*P(BOLT_R, 0.0), 0.0045)])
    o7 = Lp(*P(0.157, -0.011), 0.0)
    _prism_uv(bm, o7, Ld(et[0], et[1], 0), Ld(0, 0, 1), Ld(-er[0], -er[1], 0), [(0, 0), (0.022, 0), (0.022, 0.060), (0, 0.060)], 0.003, [_circ(0.011, 0.045, 0.00425, 12)[::-1]])
    tube(bm, Lp(*P(0.157, 0.0), 0.045), Ld(er[0], er[1], 0), 0.00425, 0.009, 0.008, 20)
    out.append(ob(coll, M, "bracket", "426-35-11590", G11, bm, "black", STEEL))
    nr = Ld(-er[0], -er[1], 0)
    for k, (rr, al) in enumerate(((0.154, Ld(0, 0, 1)), (0.1528, Ld(0, 0, -1)))):
        bm = bmesh.new(); cen = p_clip(bm, Lp(*P(rr, 0.0), 0.045), nr, al, 0.0115)
        out.append(ob(coll, M, "clip", "04434-52711", G11, bm, "zinc", STEEL))
        cax = nr.cross(al).normalized()
        bm = bmesh.new(); tube(bm, cen - cax * 0.006, cax, 0.0095, 0.0115, 0.012, 24)
        out.append(ob(coll, M, "cushion", "07095-20420", G11, bm, "rubber", RUBBER))
    out += bolt_w(coll, M, G11, "01010-81025", "01643-31032", 0.010, 0.025, Lp(*P(0.1516, 0.0), 0.045), nr, 0.0023, 0.020)
    # кронштейн 18 (426-06-11570) слева сзади: болт 21 с шайбой 22, хомут 20 (гофра реле), хомут-лента 19 (разъём жгута)
    xu, xv = BR18
    bm = bmesh.new()
    _prism_xz(bm, puv([(xu - 0.015, 0.080), (xu + 0.015, 0.080), (xu + 0.015, 0.110), (xu - 0.015, 0.110)]), Y0, Y0 + 0.004, [hole(xu, xv, 0.0055)])
    box(bm, X0 - (xu - 0.012), X0 - (xu + 0.012), Y0 + 0.004, Y0 + 0.060, Z0 + 0.106, Z0 + 0.110)
    out.append(ob(coll, M, "bracket", "426-06-11570", G11, bm, "black", STEEL))
    bm = bmesh.new(); p_clip(bm, Lp(xu, xv, 0.004), Ld(0, 0, 1), Ld(-1, 0, 0), 0.0082, 0.010)
    out.append(ob(coll, M, "clip", "04434-50810", G11, bm, "zinc", STEEL))
    out += bolt_w(coll, M, G11, "01010-81020", "01643-31032", 0.010, 0.020, Lp(xu, xv, 0.0052), (0, 1, 0), 0.0023, 0.020)
    bm = bmesh.new()
    for a0, a1, b0, b1 in ((xu - 0.0135, xu - 0.012, 0.0905, 0.1115), (xu + 0.012, xu + 0.0135, 0.0905, 0.1115),
                           (xu - 0.0135, xu + 0.0135, 0.0905, 0.092), (xu - 0.0135, xu + 0.0135, 0.110, 0.1115)):
        box(bm, X0 - a1, X0 - a0, Y0 + 0.050, Y0 + 0.054, Z0 + b0, Z0 + b1)
    out.append(ob(coll, M, "clip", "08193-21012", G11, bm, "zinc", STEEL))
    # гофра реле давления (08017-A0702): реле → хомут 14 → хомут A кронштейна 7 → хомут 20 → разъём на кронштейне 18
    bm = bmesh.new()
    DK.pipe(bm, [s0 + Vector((0, 0.060, 0)), Lp(bu, -0.032, 0.185), Lp(0.1183, -0.130, 0.185), Lp(0.1183, -0.130, 0.048), Lp(0.080, -0.140, 0.055),
                 Lp(0.010, -0.147, 0.067), Lp(*P(0.1413, 0.0), 0.067), Lp(-0.105, -0.110, 0.075), Lp(-0.150, -0.040, 0.095), Lp(-0.140, 0.045, 0.085),
                 Lp(-0.124, 0.066, 0.032), Lp(-0.124, 0.074, 0.0127)], 0.0075, 0.012, 12)
    DK.pipe(bm, [Lp(-0.124, 0.074, 0.0127), Lp(-0.124, 0.106, 0.0127), Lp(-0.124, 0.106, 0.040), Lp(-0.124, 0.099, 0.040), Lp(xu - 0.012, 0.099, 0.040)], 0.0075, 0.006, 12)
    out.append(ob(coll, M, "conduit", "08017-A0702", G11, bm, "rubber", RUBBER))
    # жгут 561-95-8A670: разъём на кронштейне 18, ветви к коробке выводов мотора и к соленоиду клапана 46
    bm = bmesh.new()
    box(bm, X0 - (xu - 0.012), X0 - (xu + 0.012), Y0 + 0.030, Y0 + 0.055, Z0 + 0.092, Z0 + 0.106)
    DK.pipe(bm, [Lp(0, MOT[0] + 0.035, W_AX + 0.066), Lp(0, MOT[0] + 0.035, 0.200), Lp(-0.060, 0.125, 0.175), Lp(xu, 0.100, 0.090), Lp(xu, 0.099, 0.0545)], 0.004, 0.03, 12)
    DK.pipe(bm, [Lp(-0.196, COIL[1], 0.112), Lp(-0.180, COIL[1], 0.112), Lp(-0.165, 0.030, 0.122), Lp(-0.130, 0.080, 0.100), Lp(xu, 0.099, 0.065), Lp(xu, 0.099, 0.0545)], 0.0035, 0.03, 12)
    out.append(ob(coll, M, "harness", "561-95-8A670", G10, bm, "rubber", RUBBER))
    return out


def platform_mounts(coll, M):
    """Болты бака 36 / 37 (6 × М10×95, сквозь палубу 80 мм — в резьбу втулок у её низа, hd785_deck.gp_post) и проставки 27 / 30 с хомутами 25 / 26 / 33 на платформе 8A140; кронштейн 12 жгута на 8A151."""
    out = []
    for k in range(6):
        u, v = polar(30 + 60 * k)
        p = Vector((X0 - u, DK.DECK_T + T_BASE, Z0 + v))
        out += bolt_w(coll, M, G11, "01010-81095", "01643-31032", 0.010, 0.095, p, (0, 1, 0), 0.0023, 0.020)
    for x, z in STAND_HOSE:
        out += standoff(coll, M, x, z, 30, True)
    for x, z, kind in STAND_HARN:
        out += standoff(coll, M, x, z, kind, False)
    x, z = BR12
    bm = bmesh.new()
    _prism_xz(bm, [(x - 0.02, z - 0.03), (x + 0.02, z - 0.03), (x + 0.02, z + 0.03), (x - 0.02, z + 0.03)], DK.DECK_T, DK.DECK_T + 0.005, [_circ(x, z - 0.012, 0.0055, 12)[::-1]])
    box(bm, x - 0.02, x + 0.02, DK.DECK_T + 0.005, DK.DECK_T + 0.060, z + 0.025, z + 0.030)
    out.append(ob(coll, M, "bracket", "561-95-83220", G11, bm, "black", STEEL))
    bm = bmesh.new(); p_clip(bm, Vector((x, DK.DECK_T + 0.005, z - 0.012)), (0, 1, 0), (0, 0, -1), 0.006, 0.010)
    out.append(ob(coll, M, "clip", "04434-51210", G11, bm, "zinc", STEEL))
    out += bolt_w(coll, M, G11, "01010-81020", "01643-31032", 0.010, 0.020, Vector((x, DK.DECK_T + 0.005 + 0.0012, z - 0.012)), (0, 1, 0), 0.0023, 0.020)
    bm = bmesh.new(); DK.pipe(bm, [Vector((x - 0.012, DK.DECK_T + 0.040, z + 0.031))] + [Vector((x - 0.012 * math.cos(math.pi * k / 8), DK.DECK_T + 0.040, z + 0.031 + 0.012 * math.sin(math.pi * k / 8))) for k in range(9)]
                              + [Vector((x + 0.012, DK.DECK_T + 0.040, z + 0.031))], 0.0015, 0.0, 8)
    out.append(ob(coll, M, "clip", "08193-20010", G11, bm, "zinc", STEEL))
    return out


def standoff(coll, M, x, z, kind, hose):
    """Проставка (30: 154-06-34790, 50 мм, болт М10×75; 27: 561-43-43390, 60 мм, болт М10×85) с хомутом 25 + подушкой 26 (шланг
    магистрали Ø 23) и хомутом 33 (жгут Ø 12) сверху; болт с шайбой — в приварную гайку под верхним листом платформы."""
    out = []
    L, pn, bpn = (SP30_L, "154-06-34790", "01010-81075") if kind == 30 else (SP27_L, "561-43-43390", "01010-81085")
    bm = bmesh.new(); tube(bm, Vector((x, DK.DECK_T, z)), (0, 1, 0), 0.0055, 0.010, L, 24)
    out.append(ob(coll, M, "spacer", pn, G11, bm, "zinc", STEEL))
    y = DK.DECK_T + L
    if hose:
        bm = bmesh.new(); cen = p_clip(bm, Vector((x, y, z)), (0, 1, 0), (1, 0, 0), 0.0135, 0.016, 0.0015)
        out.append(ob(coll, M, "clip", "04434-52711", G11, bm, "zinc", STEEL))
        bm = bmesh.new(); tube(bm, cen - Vector((0, 0, 0.008)), (0, 0, 1), 0.0115, 0.0135, 0.016, 24)
        out.append(ob(coll, M, "cushion", "07095-30420", G11, bm, "rubber", RUBBER))
        y += 0.0015
    bm = bmesh.new(); p_clip(bm, Vector((x, y, z)), (0, 1, 0), (-1, 0, 0), 0.006, 0.010)
    out.append(ob(coll, M, "clip", "04434-51210", G11, bm, "zinc", STEEL))
    y += 0.0012
    out += bolt_w(coll, M, G11, bpn, "01643-31032", 0.010, 0.075 if kind == 30 else 0.085, Vector((x, y, z)), (0, 1, 0), 0.0023, 0.020)
    return out


def tank_bolts():
    """Оси 6 болтов М10×95 бака (x, z)."""
    return [XZ(*polar(30 + 60 * k)) for k in range(6)]


def platform_nuts():
    """Приварные гайки М10 под верхним листом платформ (для hd785_deck): болты бака и проставок."""
    P = tank_bolts() + [(x, z) for x, z in STAND_HOSE] + [(x, z) for x, z, k in STAND_HARN] + [(BR12[0], BR12[1] - 0.012)]
    return [p for p in P if p[0] > DK.XJ], [p for p in P if p[0] <= DK.XJ]


def build_greasepump(coll, M):
    out = tank_and_cover(coll, M)
    out += follower_and_pipe(coll, M)
    out += head_plumbing(coll, M)
    out += pump_unit(coll, M)
    out += instruments(coll, M)
    out += platform_mounts(coll, M)
    return out


if __name__ == "__main__":
    from mlib import reset, std_mats, collection
    OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/hd785_greasepump"
    os.makedirs(OUT, exist_ok=True)
    reset(); M = std_mats(); C = collection("greasepump")
    objs = build_greasepump(C, M)
    lo = [1e9] * 3; hi = [-1e9] * 3; bad = 0
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        nb = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
        if nb:
            bad += 1; print("NONMANIFOLD", o.name, nb)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co; q = (w.x, w.z, -w.y)
            lo = [min(a, b) for a, b in zip(lo, q)]; hi = [max(a, b) for a, b in zip(hi, q)]
    print("OBJECTS", len(objs), "bad", bad, "BBOX x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    print("MASS %.1f kg" % sum(o.get("mass", 0) for o in objs))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "greasepump.blend")); print("SAVED")
