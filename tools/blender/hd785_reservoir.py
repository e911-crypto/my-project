"""Komatsu HD785-7 — расширительный бачок охлаждающей жидкости L3200-002001 и его линии (22.12.2026).

Каталог: L3200-002001 (рис. 650, крышка с замком; строки с серийным номером DB1A0001-), C0110-019006 поз. 14–20 (рис. 187), C0120-009001 поз. 14–32
(рис. 193), втулки капота M3141-005001 поз. 2, 3 (рис. 663). Мануал стр. 1674: CWH13064 (вид на бачок справа, 0,78 мм/пкс при ×3), C4H14493, C4H17601,
фото CPH13040. Размеры и привязка — docs/measure/reservoir_L3200.md.

Работа линии: пробки горловин радиатора → рукава 83130 / 83140 → тройник 81350 → рукав 09483-10407 → тройник 81340 → рукав 09483-10408 → нижний боковой
патрубок бачка (обмен жидкостью при нагреве и остывании). Ответвление 81340 → рукав 83180 → ниппель 81360 на блоке стойки рамы → кран слива 195-03-13241 →
трубка 07270-41511. Перелив бачка → рукав 09483-10332 вниз по стойке.

Оси машины: x — влево (+), y — вверх, z — вперёд."""
import math
import os
import sys

import bmesh
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_frame_dims as D  # noqa: E402
import hd785_hyd_lib as HL  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G1, GR, GC, GH = "L3200-002001", "C0110-019006", "C0120-009001", "M3141-005001"
EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
NOPN = "НЕТ ДАННЫХ (болт кронштейна 431-03-11150, на рис. 193 штрихом)"

# ---------------------------------------------------------------- бачок (таблица «Бачок»)
HY = 3.411                                                            # верх капота (hd785_guards.HY)
ZA, DZ, XB = 3.580, 0.344, -0.660                                     # передний ряд болтов, до заднего ряда, левый болт обоих рядов
PF, PR = 0.206, 0.148                                                 # шаг болтов спереди и сзади
XL, W, ZF, DP, YB, H = -0.631, 0.264, ZA - 0.026, 0.288, HY + 0.044, 0.414   # левая стенка, ширина, передняя стенка, глубина, низ, высота
XR, ZR = XL - W, ZF - DP
T = 0.0032                                                            # лист — по массе 15 кг (мануал)
NECK = (-0.692, 3.483)                                                # горловина (x, z)
GX, GY = -0.770, (3.520, 3.810)                                       # бобышки уровня
PO = (-0.675, 3.407)                                                  # нижний патрубок перелива (x, z)
PS_Y, PS_Z = 3.481, ZA - 0.105                                        # боковой патрубок: выход из правой стенки
PS_D = V((0.0, -0.854, 0.521)).normalized()                           # его наклон вниз-вперёд (58,6° на CWH13064)
TANK_BOLTS = [(XB, ZA), (XB - PF, ZA), (XB, ZA - DZ), (XB - PR, ZA - DZ)]    # отверстия капота M12 (x, z)
GROM = [(-0.912, 3.520, 0.032, 0.025, "08037-05016"), (-0.673, 3.406, 0.022, 0.018, "08037-03614")]    # втулки капота: x, z, R отверстия, R в свету, номер
BR26 = (-1.010, 3.807)                                                # болт кронштейна 26 в капоте (x, z)
# ---------------------------------------------------------------- рукава: внутр. R, наруж. R
R25, R23, R22, R14, RD = (0.00635, 0.0105), (0.00475, 0.0085), (0.0040, 0.0075), (0.0055, 0.0080), (0.0065, 0.0090)
X_IN = -1.140 + 0.0032                                                # внутренняя грань борта капота
X_PL = -1.150                                                         # внутренний борт платформы 8A140
BOSS_H = 0.015                                                        # высота приварных бобышек M10 — ОЦЕНКА
Z_HEAD = 4.240                                                        # задняя грань головы стойки R.H.
C1 = V((X_IN + BOSS_H + 0.0029, 3.269, ZA - 0.020))                   # клипса 6 мануала: борт капота
C1B = V((X_PL + BOSS_H + 0.0029, 3.095, 3.910))
C2 = V((X_PL + BOSS_H + 0.0029, 3.040, 4.150)); C22 = V((X_PL + BOSS_H + 0.0029, 3.035, 4.200))
HEAD_B = ((-1.150, 2.740), (-1.245, 2.560))                           # бобышки на задней грани головы (x, y)
C27 = V((-1.025, 3.302, 3.821))                                       # клипса 27 на кронштейне 26
T21 = dict(x=-0.995, y=3.290, z0=4.195, z1=4.440)                     # тройник 81340
LUG21 = (-0.978, 4.312)                                               # болт его лапки: ушко на стойке капота 561-46-81681 (x, z)
T17 = dict(y=3.349, z=4.845, xi=-0.517, xo=-0.647, zj=4.761, xj=-0.493)  # тройник 81350
PAD17 = (-0.553, 4.863, 3.340)                                        # площадка на крыше верхнего бака (x, z, верх)
BOSS15 = (-0.766, 4.784, 3.352)                                       # бобышка первой клипсы рукава 15 на крыше бака (x, z, верх)
POST15 = (-0.845, 4.750, 3.360)                                       # вторая бобышка на крыше бака (рис. 189: x −0,83, z 4,75)


def hood_nuts():
    """Приварные гайки / бобышки капота: (точка, ось, d)."""
    return [(V((x, HY - 0.0032, z)), -EY, 0.012) for x, z in TANK_BOLTS]


def weld_boss(bm, p, a, h, d=0.010):
    """Приварная бобышка с резьбой на соседней детали: p — на её поверхности, a — наружу, h — высота (глухое отверстие под резьбу)."""
    r = 0.42 * d; X.rev(bm, V(p) - V(a) * 0.0004, V(a), [(0.0, 0.0), (d, 0.0), (d, h - 0.0006), (d - 0.0010, h + 0.0004), (r + 0.0006, h + 0.0004), (r, h - 0.0002), (r, 0.0030), (0.0, 0.0022)], 24)


def _rear(y):
    return D.post_rear_z(y, -1)


def _clip(coll, M, fig, pn, c, t, foot, r, Lf, bolt=None, nx=None, seat=None):
    """Клипса на рукаве: c — ось рукава, foot — к болту. nx — наружу от опоры (сторона головки болта). bolt = (номер, длина) или None."""
    t, foot, nx = V(t).normalized(), V(foot).normalized(), V(nx)
    if t.cross(foot).dot(nx) < 0:
        t = -t
    o, p, n = HL.pclip(coll, M, fig, pn, c, t, foot, r, 0.016, 0.0025, Lf, 0.0055); out = [o]
    if bolt:
        out += X.bolt(coll, M, GC if fig == GC else fig, bolt[0], "01643-31032", 0.010, bolt[1], p + n * (seat or 0.0), n, 0.0021)
    return out


# ================================================================ бачок L3200
def tank(coll, M):
    out = []; bm = bmesh.new(); xc, zc = (XL + XR) / 2, (ZF + ZR) / 2
    ring = lambda q, r: X.rpoly(X.rect(-W / 2 + q, -DP / 2 + q, W / 2 - q, DP / 2 - q), max(0.001, r - q), 5)
    X.plate(bm, (xc, YB - 0.001, zc), EX, EZ, EY, ring(0.0, 0.010), H + 0.001, [ring(T, 0.010)], r=0.0008)        # обечайка из согнутого листа: стенки выше крыши на 5 мм (рис. 649)
    X.plate(bm, (xc, YB + 0.0005, zc), EX, EZ, EY, ring(T - 0.0003, 0.010), T, [X.circ(PO[0] - xc, PO[1] - zc, 0.0044, 20)], r=0.0003)
    X.plate(bm, (xc, YB + H - 0.005 - T, zc), EX, EZ, EY, ring(T - 0.0003, 0.010), T, [X.circ(NECK[0] - xc, NECK[1] - zc, 0.0345, 40)], r=0.0003)
    n = V((NECK[0], YB + H - 0.005 - T, NECK[1]))                       # горловина Ø77 × 36 с буртом (рис. 649)
    X.rev(bm, n, EY, [(0.0340, 0.0), (0.0385, 0.0), (0.0385, 0.016), (0.0372, 0.018), (0.0372, 0.034), (0.0385, 0.036), (0.0385, 0.0395), (0.0340, 0.0395)], 48)
    for y in GY:                                                       # бобышки Rc 1/4 стекла уровня
        X.rev(bm, V((GX, y, ZF - 0.001)), EZ, [(0.0060, 0.0), (0.0140, 0.0), (0.0140, 0.0145), (0.0132, 0.0153), (0.0068, 0.0153), (0.0060, 0.0145)], 28)
    HL.pipe(bm, HL.polyline([V((PO[0], YB - 0.0365, PO[1])), V((PO[0], YB + H - 0.055, PO[1]))], 0.01), 0.00475, 0.0036, 20)      # перелив: стояк внутри до верха — ОЦЕНКА (низкий вход слил бы бачок)
    X.rev(bm, V((PO[0], YB - 0.030, PO[1])), -EY, [(0.0047, 0.0), (0.0054, 0.001), (0.0054, 0.003), (0.0047, 0.004)], 20)
    p1 = V((XR - 0.020, PS_Y, PS_Z)); HL.pipe(bm, HL.polyline([V((XR + 0.006, PS_Y, PS_Z)), p1, p1 + PS_D * 0.068], 0.0145, 10), 0.00635, 0.0048, 24)
    X.rev(bm, p1 + PS_D * 0.058, PS_D, [(0.0063, 0.0), (0.0071, 0.001), (0.0071, 0.003), (0.0063, 0.004)], 24)
    X.rev(bm, V((XR - 0.0002, PS_Y, PS_Z)), -EX, [(0.0060, 0.0), (0.0110, 0.0), (0.0063, 0.0045), (0.0060, 0.0045)], 24)          # сварной шов патрубка
    # уголки-опоры: вертикальная полка 84 мм приварена к стенке (рис. 649, CWH13064)
    for s, zw, x0, x1, zb in ((1, ZF, XB - PF - 0.014, XB + 0.014, ZA), (-1, ZR, XB - PR - 0.014, XB + 0.014, ZA - DZ)):
        ft = abs(zb - zw) + 0.0125; Q = X.path2([(0.0, 0.084), (0.0, 0.0), (ft, 0.0)], [0.007], 5); S = Q[-1][0]; L = x1 - x0; hs = [X.circ(S - 0.0125, u - x0, 0.0070, 20) for u in (XB, XB - (PF if s > 0 else PR))]
        X.bent(bm, X.rpoly([(0, 0), (S, 0), (S, L), (0, L)], [0.003, 0.012, 0.012, 0.003], 4), hs, 0.0045, Q, lambda a, b, v, s=s, zw=zw, x0=x0: V((x0 + v, HY + 0.0002 + b, zw + s * (a + 0.0002))), r=0.0008)
        X.rev(bm, V((x0 + 0.004, HY + 0.084, zw + s * 0.0002)), EX, [(0.0, 0.0), (0.0040, 0.0), (0.0040, L - 0.008), (0.0, L - 0.008)], 8)      # шов по верхней кромке
    cut = bmesh.new()                                                  # проходы: бобышки уровня и боковой патрубок открыты внутрь
    for y in GY:
        X.rev(cut, V((GX, y, ZF - 0.010)), EZ, [(0.0, 0.0), (0.0058, 0.0), (0.0058, 0.012), (0.0, 0.012)], 24)
    X.rev(cut, V((XR + 0.0055, PS_Y, PS_Z)), -EX, [(0.0, 0.0), (0.0047, 0.0), (0.0047, 0.006), (0.0, 0.006)], 24)
    n0 = len(bm.verts); X.boolean(bm, cut); assert len(bm.verts) > 0.8 * n0
    out.append(X.obj(coll, M, "tank_reservoir", "561-03-81912", G1, bm, "ext_yellow"))
    for x, z in TANK_BOLTS:
        out += X.bolt(coll, M, G1, "01010-81225", "01643-31232", 0.012, 0.025, V((x, HY + 0.0050, z)), EY, 0.0032)
    return out + gauge(coll, M) + cap(coll, M)


def gauge(coll, M):
    """Стекло уровня: угольники 208-04-19130 ×2, трубка 561-03-61940, шарик-поплавок 208-04-19160."""
    out = []; zt = ZF + 0.035
    for y, s in ((GY[0], 1), (GY[1], -1)):
        bm = bmesh.new(); c = V((GX, y, zt)); HL.pipe(bm, HL.polyline([V((GX, y, ZF + 0.004)), c, c + EY * (s * 0.017)], 0.0085, 8), 0.0066, 0.0040, 24)
        HL.hexa(bm, V((GX, y, ZF + 0.0156)), EZ, 0.017, 0.006, 0.0050); HL.hexa(bm, c + EY * (s * 0.0165), EY * s, 0.021, 0.015, 0.0064)
        out.append(X.obj(coll, M, "elbow", "208-04-19130", G1, bm, "ext_steel", 8500.0))
    bm = bmesh.new(); HL.pipe(bm, [V((GX, GY[0] + 0.018 + (GY[1] - GY[0] - 0.036) * k / 12, zt)) for k in range(13)], 0.00625, 0.0047, 24)
    out.append(X.obj(coll, M, "gauge_tube", "561-03-61940", G1, bm, "hyd_plastic", 1050.0))
    bm = bmesh.new(); r = 0.0042; X.rev(bm, V((GX, 3.700, zt)), EY, [(max(1e-4, r * math.sin(math.pi * k / 12)), -r * math.cos(math.pi * k / 12)) for k in range(13)], 20)
    out.append(X.obj(coll, M, "gauge_ball", "208-04-19160", G1, bm, "ext_red" if "ext_red" in M else "ext_rubber", 700.0)); return out


def cap(coll, M):
    """Крышка 07093-20000 с замком: семилепестковый корпус, два захвата, личинка замка в приливе сзади (рис. 650), прокладка 07093-00001."""
    b = V((NECK[0], YB + H - 0.005 - T + 0.0395, NECK[1])); q = HL.Part(coll, M, "cap", "07093-20000", G1); bm = q.add("ext_black", 1400.0)
    P = []
    for k in range(112):
        a = 2 * math.pi * k / 112; f = max(0.0, math.cos(7 * a)) ** 1.6; P.append(((0.0465 + 0.0060 * f) * math.cos(a), (0.0465 + 0.0060 * f) * math.sin(a)))
    X.plate(bm, b - EY * 0.017, EX, EZ, EY, P, 0.022, [X.circ(0, 0, 0.0405, 48)], r=0.0025)
    X.rev(bm, b + EY * 0.0022, EY, [(0.0, 0.0), (0.0415, 0.0), (0.0445, 0.0028), (0.0445, 0.0055), (0.0405, 0.0095), (0.0, 0.0110)], 56)
    for s in (-1, 1):                                                  # два ребра-захвата вдоль x (рис. 650)
        X.plate(bm, b + EY * 0.009 + EZ * (s * 0.0135 - 0.0035), EX, EY, EZ, X.rpoly([(-0.034, 0.0), (0.034, 0.0), (0.029, 0.018), (-0.029, 0.018)], [0.001, 0.001, 0.008, 0.008], 4), 0.007, r=0.0018)
    c = b - EZ * 0.041 + EX * 0.012; X.rev(bm, c + EY * 0.0026, EY, [(0.0, 0.0), (0.0155, 0.0), (0.0155, 0.0214), (0.0140, 0.0234), (0.0, 0.0234)], 32)          # прилив замка
    k = q.add("ext_steel", 7800.0); X.rev(k, c + EY * 0.0262, EY, [(0.0, 0.0), (0.0105, 0.0), (0.0105, 0.0055), (0.0, 0.0055)], 28); X.boxv(k, c + EY * 0.0312 - EX * 0.0045 - EZ * 0.0006, EX, EY, EZ, 0.009, 0.0012, 0.0012)
    o = q.done(); X.joint(o, "reservoir_cap", "rot", tuple(b), (0, 1, 0), 0.0, 60.0, "крышка бачка: ключ, поворот 60°, затем снять вверх"); g = HL.oring(coll, M, G1, "07093-00001", b + EY * 0.0006, EY, 0.0362, 0.0031, tag="gasket")
    return [o, g]


def grommets(coll, M):
    """Втулки капота: 08037-05016 (рукав бокового патрубка) и 08037-03614 (перелив)."""
    out = []
    for x, z, rh, ri, pn in GROM:
        bm = bmesh.new(); X.rev(bm, V((x, HY - 0.0016, z)), EY, [(ri, -0.0060), (rh + 0.0035, -0.0060), (rh + 0.0045, -0.0045), (rh + 0.0045, -0.0018), (rh - 0.0002, -0.0018), (rh - 0.0002, 0.0018), (rh + 0.0045, 0.0018), (rh + 0.0045, 0.0040),
                                    (rh + 0.0025, 0.0060), (ri, 0.0060)], 48)
        out.append(X.obj(coll, M, "grommet", pn, GH, bm, "ext_rubber", 1200.0))
    return out


# ================================================================ тройники
def tee17(coll, M):
    """561-03-81350: прямая трубка Ø12,7 поперёк машины, U-отвод Ø9,5 к пробке R.H., лапка с отверстием (рис. 187 поз. 17)."""
    q = T17; bm = bmesh.new(); a, b = V((q["xi"], q["y"], q["z"])), V((q["xo"], q["y"], q["z"])); R = (q["z"] - q["zj"]) / 2
    HL.pipe(bm, [a.lerp(b, k / 6) for k in range(7)], 0.00635, 0.0048, 24); xu = q["xo"] + 0.046
    arc = [V((xu - R * math.sin(math.pi * k / 16), q["y"], q["z"] - R + R * math.cos(math.pi * k / 16))) for k in range(1, 17)]
    HL.pipe(bm, [V((xu + 0.004, q["y"], q["z"] - 0.0008))] + arc + [V((q["xj"], q["y"], q["zj"]))], 0.00475, 0.0034, 20)
    for p, d, r in ((a, -EX, 0.00635), (b, EX, 0.00635), (V((q["xj"], q["y"], q["zj"])), -EX, 0.00475)):
        X.rev(bm, p + d * 0.006, d, [(r - 0.0004, 0.0), (r + 0.0008, 0.001), (r + 0.0008, 0.003), (r - 0.0004, 0.004)], 24)
    px, pz, py = PAD17; X.plate(bm, (0, py + 0.0002, 0), EX, EZ, EY, X.rpoly(X.rect(px - 0.017, q["z"] + 0.0035, px + 0.013, pz + 0.014), 0.006, 3), 0.0045, [X.circ(px, pz, 0.0055, 20)], r=0.0008)
    return [X.obj(coll, M, "tee", "561-03-81350", GR, bm, "hyd_zinc")] + X.bolt(coll, M, GR, "01010-81020", "01643-31032", 0.010, 0.020, V((px, py + 0.0047, pz)), EY, 0.0021)


def tee21(coll, M):
    """561-03-81340: прямая трубка Ø12,7 вдоль машины, отвод Ø8 вниз к рукаву 83180, лапка к ушку стойки капота (рис. 193 поз. 21)."""
    q = T21; bm = bmesh.new(); x, y = q["x"], q["y"]; a, b = V((x, y, q["z0"])), V((x, y, q["z1"])); HL.pipe(bm, [a.lerp(b, k / 6) for k in range(7)], 0.00635, 0.0048, 24)
    eb = V((x, y - 0.0052, 4.350)); ed = V((-0.55, -0.83, 0)).normalized(); e = eb + ed * 0.060; HL.pipe(bm, HL.polyline([V((x, y - 0.0052, 4.385)), eb, e], 0.016, 8), 0.0040, 0.0028, 18)
    for p, d, r in ((a, EZ, 0.00635), (b, -EZ, 0.00635), (e, -ed, 0.0040)):
        X.rev(bm, p + d * 0.006, d, [(r - 0.0004, 0.0), (r + 0.0008, 0.001), (r + 0.0008, 0.003), (r - 0.0004, 0.004)], 22)
    lx, lz = LUG21; yt = y - 0.0060; X.plate(bm, (0, yt - 0.0045, 0), EX, EZ, EY, X.rpoly(X.rect(x - 0.004, lz - 0.015, lx + 0.014, lz + 0.015), 0.006, 3), 0.0045, [X.circ(lx, lz, 0.0055, 20)], r=0.0008)
    return [X.obj(coll, M, "tee", "561-03-81340", GC, bm, "hyd_zinc")] + X.bolt(coll, M, GC, "01010-81020", "01643-31032", 0.010, 0.020, V((lx, yt, lz)), EY, 0.0021), (e, ed)


def lug_y():
    """Верх ушка на стойке капота под лапку тройника 81340."""
    return T21["y"] - 0.0060 - 0.0045


# ================================================================ линии
def _hose(coll, M, tag, pn, fig, key, A, dA, B, dB, L, cl, nx, rr, worm, up, mbr, fc=None):
    """Рукав заданной длины L через точки cl. nx[i] — нормаль опоры клипсы i (направление рукава в ней ⟂ nx) или None — точка только для начальной формы.
    Два прохода: сначала клипсы держат только место, затем — и направление, взятое из первой формы и положенное в плоскость опоры.
    Возвращает объекты, ось и направления в точках cl."""
    import hd785_coolant_pipes as CP
    A, B, dA, dB = V(A), V(B), V(dA).normalized(), V(dB).normalized(); Q = [A] + [V(c) for c in cl] + [B]; di = []
    for i in range(1, len(Q) - 1):
        u, w = Q[i] - Q[i - 1], Q[i + 1] - Q[i]; d = (u / u.length ** 2 + w / w.length ** 2).normalized(); n = nx[i - 1]; di.append((d - V(n) * d.dot(V(n))).normalized() if n is not None else d)
    ri, ro = rr
    for tang in (False, True):
        s = CP._arc(Q, [dA] + di + [-dB]); L_ = L or s[-1] * 1.012; use = [i for i in range(len(cl)) if nx[i] is not None]
        g = [q - p for p, q in zip(s, s[1:])]; j0 = max(range(len(g)), key=lambda q: g[q]); sk = [c + (L_ - s[-1] if i > j0 else 0.0) for i, c in enumerate(s)]      # запас длины — в самом длинном пролёте
        P = CP.solve_long(key + ("" if tang else "_a"), A, dA, B, dB, L_, [(sk[i + 1], Q[i + 1], di[i]) for i in use], [V(c) for c in cl], ri, ro, mbr, tang=tang)
        if not use:
            break
        for i in use:
            j = min(range(1, len(P) - 1), key=lambda q: (P[q] - Q[i + 1]).length); d = (P[j + 1] - P[j - 1]).normalized(); n = V(nx[i]).normalized(); di[i] = (d - n * d.dot(n)).normalized()
    rm = sorted((round(1000 * CP._radius(P[i - 2], P[i], P[i + 2])), tuple(round(c, 3) for c in P[i])) for i in range(2, len(P) - 2))[:1]
    o = CP.hose_body(coll, M, tag, pn, fig, P, ri, ro); print("R", rm, end=" "); print("%-14s трасса %.3f м, рукав %.3f м" % (pn, s[-1], L_), o["hose"], ["%.1f" % (1000 * min((p - Q[i + 1]).length for p in P)) for i in use])
    return [o] + CP.clamps(coll, M, fc or fig, worm, P, ro, up, True, ends=(0, 1)), P, di


def lines(coll, M):
    import hd785_radiator as RAD
    out = []; SH = V(RAD.SHIFT)
    # ---- пробки → тройник 17
    N = []
    for x, d in zip(RAD.CAPS[::-1], RAD.CAP_DIR[::-1]):                # сначала левая горловина (−0,226), потом правая
        d = V(d).normalized(); N.append((V((x, RAD.YTU1 + 0.018, RAD.Z_TC)) + SH + d * 0.074, d))
    (e2, d2), (e3, d3) = N; q = T17
    o, P, _ = _hose(coll, M, "hose", "561-03-83130", GR, "res_83130", e2 - d2 * 0.030, d2, V((q["xi"] - 0.021, q["y"], q["z"])), EX, None, [V((-0.390, q["y"], 4.852))], [None], R14, "07281-10167", EY, 0.06); out += o
    o, P, _ = _hose(coll, M, "hose", "561-03-83140", GR, "res_83140", e3 - d3 * 0.030, d3, V((q["xj"] - 0.030, q["y"], q["zj"])), EX, None, [], [], R14, "07281-10167", EY, 0.06); out += o
    out += tee17(coll, M)
    # ---- рукав 15 (700 мм) → тройник 21
    bx, bz, by = BOSS15; px, pz, py = POST15; f = V((-0.93, 0, -0.36)).normalized(); c1 = V((bx, by + 0.0029, bz)) + V((-f.z, 0, f.x)).normalized() * -0.033
    c1 = c1 if c1.z > bz else V((bx, by + 0.0029, bz)) + V((-f.z, 0, f.x)).normalized() * 0.033; c2 = V((px, py + 0.0029, pz)) + V((-0.85, 0, 0.53)).normalized() * 0.033
    o, P, w = _hose(coll, M, "hose", "09483-10407", GR, "res_15", V((q["xo"] + 0.030, q["y"], q["z"])), -EX, V((T21["x"], T21["y"], T21["z1"] - 0.030)), EZ, 0.700, [c1, c2], [EY, EY], R25, "07281-00229", EY, 0.09); out += o
    out += _clip(coll, M, GR, "04434-52110", c1, w[0], V((bx, c1.y, bz)) - c1, R25[1], 0.033, ("01010-81020", 0.020), EY) + _clip(coll, M, GR, "04434-52110", c2, w[1], V((px, c2.y, pz)) - c2, R25[1], 0.033, ("01010-81020", 0.020), EY)
    t21, (eb, ed) = tee21(coll, M); out += t21
    # ---- рукав 25 (800 мм): тройник 21 → боковой патрубок бачка; кронштейн 26 с клипсой 27
    p1 = V((XR - 0.020, PS_Y, PS_Z)); a = p1 + PS_D * 0.038
    o, P, w = _hose(coll, M, "hose", "09483-10408", GC, "res_25", a, PS_D, V((T21["x"], T21["y"], T21["z0"] + 0.030)), -EZ, 0.800, [C27], [EX], R25, "07281-00229", V((-1, 0.3, 0)), 0.09); out += o
    out += bracket26(coll, M, w[0])
    # ---- перелив 23 (3,2 м): клипса капота, платформа, голова стойки, задняя грань стойки
    hb, zb = HEAD_B, Z_HEAD - BOSS_H - 0.0029; b1, b2, b3 = D.POST_R_BACK_BOSSES; COL = 0.048
    h1 = V((hb[0][0] + 0.032, hb[0][1], zb)); p4 = V((b1[0] + 0.032, b1[1], _rear(b1[1]) - BOSS_H - COL - 0.0029)); dn = V((0, -1, 0.241)).normalized()
    p5, p6 = [V((b[0] + 0.032, b[1], _rear(b[1]) - BOSS_H - 0.0029)) for b in (b2, b3)]
    A = V((PO[0], YB - 0.0065, PO[1])); cl = [C1, C1B, C2, h1, p4, p5, p6]; di = [EZ, V((0, -0.25, 1)).normalized(), -EY, -EY, V((0, -1, 0.35)).normalized(), dn, V((0, -1, 0.05)).normalized()]
    B = V((p6.x, 1.240, 4.485)); import hd785_coolant_pipes as CP
    for _ in range(12):                                                # свободный конец: сколько осталось от 3,2 м
        s = CP._arc([A] + cl + [B], [-EY] + di + [-EY])[-1]; B.y += (s * 1.004 - 3.200) * 0.9
    o, P, di = _hose(coll, M, "hose_overflow", "09483-10332", GC, "res_23", A, -EY, B, EY, 3.200, cl, [EX, EX, EX, EZ, EZ, EZ, EZ], R23, "07281-10197", V((1, 0, 0.4)), 0.075); out += o[:2]      # один хомут — у бачка (поз. 15 ×1)
    for w in o[2:]:
        _drop(w)
    B10 = ("01010-81020", 0.020); r = R23[1]
    out += _clip(coll, M, GC, "04434-51410", C1, di[0], EY, r, 0.030, B10, EX) + _clip(coll, M, GC, "04434-51410", C1B, di[1], -EY, r, 0.030, B10, EX) + _clip(coll, M, GC, "04434-51410", C2, di[2], V((0, 1, 1)), r, 0.030, B10, EX)
    out += _clip(coll, M, GC, "04434-51410", h1, di[3], -EX, r, 0.032, B10, -EZ, 0.0058)
    out += _clip(coll, M, GC, "04434-51410", p4, di[4], -EX, r, 0.032, None, -EZ); n4 = V((b1[0], b1[1], p4.z - 0.0029)); out += X.bolt(coll, M, GC, "01010-81070", "01643-31032", 0.010, 0.070, n4, -EZ, 0.0021)
    bm = bmesh.new(); X.rev(bm, V((b1[0], b1[1], p4.z + 0.0030)), EZ, [(0.0056, 0.0), (0.0100, 0.0), (0.0100, COL - 0.0004), (0.0056, COL - 0.0004)], 28); out.append(X.obj(coll, M, "collar", "20Y-03-81140", GC, bm, "hyd_zinc"))
    for p, d in ((p5, di[5]), (p6, di[6])):
        out += _clip(coll, M, GC, "04434-51410", p, d, -EX, r, 0.032, B10, -EZ, 0.0058)
    # ---- ответвление 22 → ниппель 24 на блоке b, кран 20, трубка слива 14
    db = D.DRAIN_BOSS; zn = _rear(db[1]) - db[4] / 2; top = V((db[0], db[1] + db[3] / 2, zn)); h2 = V((hb[0][0] - 0.031, hb[0][1], zb - 0.0058)); h3 = V((hb[1][0] + 0.031, hb[1][1], zb))
    cl = [C22, h2, h3]
    o, P, di2 = _hose(coll, M, "hose", "561-03-83180", GC, "res_22", eb - ed * 0.030, ed, top + EY * 0.012, EY, None, [V((-1.064, 3.130, 4.315))] + cl, [None, EX, EZ, EZ], R22, "07281-10167", V((0.6, 0, -0.8)), 0.055); out += o
    r = R22[1]; out += _clip(coll, M, GC, "04434-51410", C22, di2[1], EZ, r, 0.030, B10, EX) + _clip(coll, M, GC, "04434-51410", h2, di2[2], EX, r, 0.031, None, -EZ) + _clip(coll, M, GC, "04434-51410", h3, di2[3], -EX, r, 0.031, B10, -EZ)
    return out + nipple(coll, M, top) + drain(coll, M, V((db[0], db[1], _rear(db[1]) - db[4])), (b2, b3))


def _drop(o):
    import bpy
    bpy.data.objects.remove(o, do_unlink=True)


def bracket26(coll, M, t):
    """Кронштейн 431-03-11150: уголок 30 × 4,5 от капота вниз к клипсе 27 (CWH13064, CPH13040 поз. 7); болт снизу в приварную гайку капота."""
    x, z = BR26; bm = bmesh.new(); yh = HY - 0.0032; h = 0.085; Q = X.path2([(-0.030, 0.0), (0.0, 0.0), (0.0, -h)], [0.008], 5); S = Q[-1][0]; xs = C27.x + 0.0076
    X.bent(bm, X.rpoly([(0, -0.015), (S, -0.015), (S, 0.015), (0, 0.015)], 0.006, 3), [X.circ(0.014, 0, 0.0068, 20), X.circ(S - (h - (yh - C27.y - 0.033)), 0, 0.0055, 20)], 0.0045, Q, lambda a, b, v: V((xs - a, yh - 0.0047 + b, C27.z + v)), r=0.0008)
    o = [X.obj(coll, M, "bracket", "431-03-11150", GC, bm, "ext_yellow")]; lo = [v.co for v in o[0].data.vertices]; top = max(v.z for v in lo); d = yh - 0.0002 - top
    for v in o[0].data.vertices:
        v.co.z += d
    xb = xs + 0.016; yl = yh - 0.0002 - 0.0045
    o += X.bolt(coll, M, NOPN, "01010-81220", "01643-31232", 0.012, 0.020, V((xb, yl, C27.z)), -EY, 0.0032)
    return o + _clip(coll, M, GC, "04434-52110", C27, t, EY, R25[1], 0.033, ("01010-81020", 0.020), -EX)


def nipple(coll, M, p):
    """Ниппель 561-03-81360: резьба R 1/4 в блок, шестигранник, хвостовик под рукав 83180."""
    bm = bmesh.new(); X.rev(bm, p - EY * 0.011, EY, [(0.0028, 0.0), (0.0062, 0.0), (0.0066, 0.0112), (0.0066, 0.012), (0.0028, 0.012)], 22); HL.hexa(bm, p + EY * 0.0008, EY, 0.014, 0.0065, 0.0028)
    X.rev(bm, p + EY * 0.007, EY, [(0.0028, 0.0), (0.0040, 0.0), (0.0040, 0.026), (0.0046, 0.027), (0.0040, 0.033), (0.0028, 0.033)], 20)
    return [X.obj(coll, M, "nipple", "561-03-81360", GC, bm, "hyd_zinc")]


def drain(coll, M, p, bs):
    """Кран 195-03-13241 на задней грани блока b и трубка 07270-41511 (1,1 м) вниз на клипсах 04434-51810."""
    import hd785_coolant_pipes as CP
    q = HL.Part(coll, M, "valve_drain", "195-03-13241", GC); b = q.add("hyd_steel", 8500.0); d = -EZ; c = p + d * 0.026
    HL.lathe(b, p - d * 0.012, d, [(0.0, 0.0), (0.0082, 0.0), (0.0086, 0.0118), (0.0, 0.0118)], 24, False); HL.hexa(b, p + d * 0.0004, d, 0.022, 0.010)
    HL.lathe(b, p + d * 0.0100, d, [(0.0, 0.0), (0.0115, 0.0), (0.0125, 0.003), (0.0125, 0.026), (0.0105, 0.029), (0.0, 0.029)], 24, False)
    HL.lathe(b, c - EY * 0.008, -EY, [(0.0, 0.0), (0.0062, 0.0), (0.0062, 0.010), (0.0072, 0.012), (0.0064, 0.018), (0.0072, 0.020), (0.0062, 0.030), (0.0, 0.030)], 22, False)
    HL.lathe(b, c - EX * 0.009, -EX, [(0.0, 0.0), (0.0060, 0.0), (0.0060, 0.013), (0.0042, 0.015), (0.0042, 0.020), (0.0, 0.020)], 20, False); X.plate(q.add("hyd_steel", 8500.0), c - EX * 0.031, EY, EZ, EX, X.stadium(0.0, 0.0, 0.040, 0.011, math.radians(20.0)), 0.003, r=0.0008)
    v = q.done(); X.joint(v, "reservoir_drain", "rot", tuple(c), (1, 0, 0), 0.0, 90.0, "кран слива бачка и радиатора: ручка поперёк — закрыт, вдоль — открыт"); out = [v]
    A = c - EY * 0.012; Ps = [V((k[0] - 0.032, k[1], _rear(k[1]) - BOSS_H - 0.0029 - 0.0058)) for k in bs]; dn = V((0, -1, 0.241)).normalized(); di = [dn, V((0, -1, 0.05)).normalized()]; B = V((Ps[1].x, A.y - 1.06, 4.480))
    for _ in range(12):
        s = CP._arc([A] + Ps + [B], [-EY] + di + [-EY])[-1]; B.y += (s * 1.004 - 1.100) * 0.9
    o, P, di = _hose(coll, M, "tube_drain", "07270-41511", GC, "res_14", A, -EY, B, EY, 1.100, Ps, [EZ, EZ], RD, "07281-10197", V((-1, 0, -0.4)), 0.09); out += o[:2]
    for w in o[2:]:
        _drop(w)
    for c_, t in zip(Ps, di):
        out += _clip(coll, M, GC, "04434-51810", c_, t, EX, RD[1], 0.032, None, -EZ)
    return out


def build_reservoir(coll, M):
    X.mats(M); HL.mats(M); out = tank(coll, M) + grommets(coll, M) + lines(coll, M)
    for o in out:
        o["coll"] = "cooling"
    return out


def neighbours_note():
    """Что должно быть у соседей: капот — 4 гайки M12, втулки, бобышка M10 на борту (C1), гайка M12 (BR26); стойка капота — ушко LUG21; верхний бак — PAD17,
    BOSS15, POST15; платформа 8A140 — бобышки (C1B, C2, C22); стойка рамы R.H. — HEAD_B и блоки hd785_frame_dims."""
    return dict(hood=[tuple(C1), BR26], stay=LUG21, tank=[PAD17, BOSS15, POST15], platform=[tuple(C1B), tuple(C2), tuple(C22)], post=HEAD_B)
