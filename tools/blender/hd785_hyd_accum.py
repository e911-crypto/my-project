"""Komatsu HD785-7 — гидроаккумуляторы тормозной системы H3530-011001…011009 (рис. 414…421).

Состав: правая пара (стояночный тормоз) — кронштейн 561-43-8B910 с загрузочным клапаном 561-43-8A221 и блоком 561-43-84530 сверху, штуцеры снизу;
левая пара (задний и передний тормоз) — кронштейн 561-43-8B310, штуцеры сверху. Аккумулятор 721-32-10C71 — поршневой, азот 6,2 ± 0,2 МПа, 4000 см³
(мануал SRU05911 стр. 175, разрез SJG00890). Загрузочный клапан — стр. 170–171 (A4H11335 / 336): включение 11,8 МПа, отключение 20,6 МПа.
Место — виды P и Z (A4H11360, стр. 165) и три бобышки рамы на 9JY03190 (стр. 159): z 2,20, y 1,565 ± 0,084; таблица — docs/measure/hyd_H3530.md.
Оси стороны: u = z (вперёд), v = y (вверх), w — наружу от оси машины; sx = −1 — правая сторона, +1 — левая. Метры.
"""
import json
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402

V = Vector
mm = 1e-3
UP = V((0, 1, 0)); FW = V((0, 0, 1))
F1, F2, F3, F4, F5, F6, F7, F8, F9 = ("H3530-01100%d" % i for i in range(1, 10))
# ------------------------------------------------ таблица (docs/measure/hyd_H3530.md)
X_RAIL = 0.890                                      # Т1 ПРИВЯЗКА: |x| грани рамы под задней лапой (z 2,20). Рама v3 изменит её (аудит 22.12: 0,788
                                                    # сзади, 0,854 спереди) — менять ТОЛЬКО это число и D_PL: весь узел сдвигается целиком (place)
D_PL = 0.080                                        # Т1 наружная грань стойки опоры A относительно этой грани (hd785_steer_front, ОЦЕНКА модели)
W_FR = 0.890; W_PL = W_FR + D_PL                    # расчётные грани: координаты модуля и посчитанные рукава записаны для X_RAIL = 0,890
W_B, T_B = 0.988, 0.0045                            # Т2 задний лист кронштейна: внутренняя грань, толщина (ОЦЕНКА)
T_PAD = 0.006                                       # Т3 планки под хомуты
R_A, L_A = 0.058, 0.610                             # Т4 аккумулятор: наружный R (разрез: 1,165 × расточка Ø100), длина — по видам P / Z и объёму 4 л
W_A = W_B + T_B + T_PAD + R_A                       # ось аккумуляторов
U_A = (2.445, 2.612)                                # Т5 оси аккумуляторов по z (вид Z от бобышек рамы z 2,20)
Y_OIL = {-1: 1.470, 1: 1.945}                       # Т6 торец масляной крышки: справа — низ, слева — верх
U0, U1 = 2.335, 2.745                               # Т7 края листа по z
Y_BR = {-1: (1.275, 2.265), 1: (1.290, 1.960)}      # Т8 низ и верх листа
Z_RB, Y_RB = 2.200, (1.481, 1.565, 1.649)           # Т9 задняя лапа: 3 болта в бобышки рамы (9JY03190)
Y_BAND = {-1: (1.512, 2.030), 1: (1.377, 1.900)}    # Т10 хомуты — у самых крышек (виды P, Z)
Y_WING = {-1: (1.420, 1.880), 1: (1.415, 1.775)}    # Т10а передние лапы (середина пары болтов)
Y_TOP = 2.265                                       # Т11 верхняя плита правого кронштейна


def S(sx, u, v, w):
    return V((sx * w, v, u))


def OUT(sx):
    return V((sx, 0, 0))


def place(coll, old, sx):
    """Сдвиг всего, что модуль добавил в коллекцию (кроме old), на грань рамы X_RAIL — вместе с осями подвижных звеньев."""
    dx = sx * (X_RAIL - W_FR)
    if abs(dx) > 1e-7:
        from mathutils import Matrix
        T = Matrix.Translation(H._bl(V((dx, 0, 0))))
        for o in [o for o in coll.objects if o.name not in old]:
            o.matrix_basis = T @ o.matrix_basis
            if o.get("joint"):
                j = json.loads(o["joint"]); j["pivot"][0] = round(j["pivot"][0] + dx, 5); o["joint"] = json.dumps(j, ensure_ascii=False)


# ================================================================ аккумулятор 721-32-10C71
def accumulator(coll, M, fig, P, a, sx, node):
    """P — торец масляной крышки, a — ось к газовой крышке. Размеры — разрез SJG00890 (1,095 пкс/мм по Ø100)."""
    out = []; L = lambda prof: [(r * mm, t * mm) for r, t in prof]; LA = L_A / mm; a = V(a)
    def rv(tag, pn, mat="hyd_steel", rho=7850.0):
        q = H.Part(coll, M, tag, pn, fig); return q, q.add(mat, rho)
    # 1 — цилиндр Ø116 × Ø100, резьба M106×2 с обоих концов
    q, bm = rv("acc_cylinder", "721-10-10100", "hyd_cast")
    H.lathe(bm, P, a, L([(53.7, 7), (57, 7), (58, 8), (58, LA - 8), (57, LA - 7), (53.7, LA - 7), (53.7, LA - 34), (50, LA - 38), (50, 38), (53.7, 34)]), 72, True)
    for p0, s in ((P + a * 12 * mm, 1), (P + a * (LA - 12) * mm, -1)):
        H.thread(q.add("hyd_steel"), p0, a * s, 21.5 * mm, 106 * mm, 2 * mm, 53.71 * mm, external=False, ph=1 * mm, n=72)
    out.append(q.done())
    # 4, 7 — крышки
    for pn, tag, p0, s, gas in (("721-26-10060", "acc_cover_oil", P, a, False), ("721-29-10040", "acc_cover_gas", P + a * L_A, -a, True)):
        q, bm = rv(tag, pn, "hyd_cast"); core = [(58, 0.6), (58, 6.4), (57.4, 7.0), (50.5, 7.0), (50.5, 12.0), (51.7, 12.4), (51.7, 33.4), (49.85, 34.4), (49.85, 43.0), (45.0, 43.0), (45.0, 52.0), (49.85, 52.0), (49.85, 57.0), (48.8, 58.0), (40.0, 58.0), (38.5, 41.0), (28.0, 38.5), (26.5, 27.0)]
        if gas:                                                                                                    # гнездо M30 под пробку 13, на дне — резьба клапана 12
            core += [(4.2, 26.0), (4.2, 16.0), (14.0, 16.0), (14.0, 3.0), (15.6, 1.2), (15.6, 0.0), (57.4, 0.0)]
        else:
            core += [(8.0, 25.0), (8.0, 20.5), (11.4, 20.0), (11.4, 2.8), (13.7, 0.0), (57.4, 0.0)]
        H.lathe(bm, p0, s, L(core), 72, True); e, f = H.perp(s)
        H.cut(bm, [H.cyl(p0 - s * 0.001 + (e * math.cos(g) + f * math.sin(g)) * 0.0385, s, r, d, 20) for g, r, d in ((0.3, 0.0043, 0.014), (0.3 + 2.094, 0.0043, 0.014), (0.3 + 4.189, 0.0043, 0.014), (1.35, 0.007, 0.018))])
        H.thread(q.add("hyd_steel"), p0 + s * 12.5 * mm, s, 20.8 * mm, 106 * mm, 2 * mm, 51.69 * mm, ph=0.5 * mm, n=72); out.append(q.done())
        out.append(H.oring(coll, M, fig, "07000-52100", p0 + s * 9.5 * mm, s, 53.0 * mm, 2.45 * mm))                 # 8 — в фаске торца цилиндра
        out.append(H.oring(coll, M, fig, "07000-55090", p0 + s * 49.0 * mm, s, 47.6 * mm, 2.55 * mm))                # 6 и 5 — в канавке носка
        q = H.Part(coll, M, "backup", "707-35-91020", fig); H.lathe(q.add("hyd_plastic", 2150.0), p0, s, L([(45.2, 43.2), (49.9, 43.2), (49.9, 46.1), (45.2, 46.1)]), 64, True); out.append(q.done())
    # 9, 10, 11 — поршень с уплотнениями (у масляной крышки: масло слито)
    t0 = 61.0; mv = []; q, bm = rv("acc_piston", "721-36-10080", "ext_led", 2700.0)
    H.lathe(bm, P, a, L([(0, t0), (48.6, t0), (49.8, t0 + 1.2), (49.8, t0 + 12), (45.2, t0 + 12), (45.2, t0 + 19), (49.8, t0 + 19), (49.8, t0 + 30), (46.0, t0 + 30), (46.0, t0 + 37), (49.8, t0 + 37), (49.8, t0 + 49.8), (48.6, t0 + 51), (35.0, t0 + 51), (31.0, t0 + 19), (28.0, t0 + 16), (0, t0 + 16)]), 72, False); mv.append(q.done())
    for tag, pn, r0, t1, w in (("seal_step", "721-47-12040", 45.3, 12.2, 6.6), ("seal_piston", "721-47-12050", 46.1, 30.2, 6.6)):
        q = H.Part(coll, M, tag, pn, fig); H.lathe(q.add("hyd_rubber", 1400.0), P, a, L([(r0, t0 + t1), (49.95, t0 + t1), (49.95, t0 + t1 + w), (r0, t0 + t1 + w)]), 72, True); mv.append(q.done())
    for i, o in enumerate(mv):
        X.joint(o, node, "lin" if i == 0 else None, P + a * t0 * mm, a, 0.0, 0.36, "ход поршня аккумулятора: 0 — масло слито, газ 6,2 МПа; 0,30 м — 20,6 МПа (изотермически, ОЦЕНКА)", unit="m")
    out += mv
    # 12 — газовый клапан, 13 / 14 — пробка с кольцом
    pg = P + a * (LA - 16) * mm; q, bm = rv("gas_valve", "721-89-12011", "hyd_zinc", 8400.0)
    H.lathe(bm, pg, a, L([(1.4, -9), (4.0, -9), (4.0, 0), (6.6, 0), (6.6, 0.8), (3.9, 0.8), (3.9, 6.6), (3.1, 7.2), (3.1, 8.4), (3.9, 9.0), (3.9, 14.5), (3.4, 15), (1.4, 15)]), 28, True)
    H.hexa(q.add("hyd_zinc", 8400.0), pg + a * 0.8 * mm, a, 14 * mm, 5.5 * mm, bore=3.95 * mm); H.lathe(q.add("hyd_steel"), pg, a, L([(0, 3), (0.8, 3), (0.8, 13.2), (0, 13.2)]), 14, False); out.append(q.done())   # золотник клапана
    pe = P + a * L_A; q, bm = rv("plug_gas", "707-87-14820", "hyd_zinc")
    H.lathe(bm, pe, a, L([(8.2, -13), (13.0, -13), (13.0, -0.0), (20.5, 0.0), (20.5, 4.0), (0, 4.0), (0, 1.6), (8.2, 1.6)]), 48, True)
    H.thread(q.add("hyd_steel"), pe - a * 12.5 * mm, a, 10.2 * mm, 30 * mm, 1.5 * mm, 13.01 * mm, n=48); H.hexa(q.add("hyd_zinc"), pe + a * 4.0 * mm, a, 36 * mm, 15 * mm); out.append(q.done())
    out.append(H.oring(coll, M, fig, "07000-53029", pe - a * 1.1 * mm, a, 14.9 * mm, 1.15 * mm))
    # 2, 3 — таблички на цилиндре (лицом наружу)
    for pn, tag, tc, h, wd, mat, col in (("721-89-10550", "plate_name", LA * (0.80 if sx < 0 else 0.22), 0.090, 0.055, "hyd_label", None), ("09659-A057B", "plate_warning", LA * (0.60 if sx < 0 else 0.42), 0.040, 0.030, "hyd_yellow", None)):
        q = H.Part(coll, M, tag, pn, fig); n0 = V((sx, 0, 0)); e = a.cross(n0).normalized(); k = 12; bm = q.add(mat, 1400.0); g = wd / R_A; R0, R1 = R_A + 0.00003, R_A + 0.0004; rows = []
        for j in range(k + 1):
            w = -g / 2 + g * j / k; d = n0 * math.cos(w) + e * math.sin(w); rows.append([bm.verts.new(H._bl(P + a * (tc * mm + s * h / 2) + d * r)) for r, s in ((R0, -1), (R1, -1), (R1, 1), (R0, 1))])
        for A, B in zip(rows[:-1], rows[1:]):
            for i in range(4):
                bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]))
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); out.append(q.done())
    return out


# ================================================================ хомут аккумулятора (рис. 416 / 420 поз. 1)
def band(coll, M, fig, pn, sx, u, y):
    q = H.Part(coll, M, "band", pn, fig); R = R_A + 0.0006; w = 0.040; t = 0.0025; f = OUT(sx); e = FW; c = S(sx, u, y, W_A); g = 0.030
    P = X.path2([(-R, -g), (-R, R), (R, R), (R, -g)], [R - 1e-5, R - 1e-5], 12); L = P[-1][0]; bm = q.add("hyd_cast")
    X.bent(bm, X.rpoly([(0, -w / 2), (L, -w / 2), (L, w / 2), (0, w / 2)], 0.003, 2), [], t, P, lambda a, b, v: c + e * a + f * b + UP * v, r=0.0005)
    xs = R + t + 0.0068; ends = []; wb = W_B - W_A
    for s in (-1, 1):
        p0 = c + e * (s * xs); H.lathe(q.add("hyd_cast"), p0 - f * (g - 0.002), f, H.ring(0.0085, 0.0, 0.026, 0.0061, 0.0008), 28, True)
        for s2 in (-1, 1):                                                                                            # валики швов втулки на полосе
            H.solid(q.add("hyd_cast"), [p0 - f * (g - 0.004) - e * (s * 0.0070) + UP * (s2 * 0.0062), p0 - f * (g - 0.025) - e * (s * 0.0070) + UP * (s2 * 0.0062)], 0.0016, 10)
        X.FST.stud(q.add("hyd_zinc"), p0 + f * (wb - 0.017), f, 0.012, -wb + 0.017 + 0.004, conv=H._bl); H.hexa(q.add("hyd_zinc"), p0 - f * (g - 0.0282), f, 0.017, 0.007, bore=0.0056); ends.append(p0 + f * wb)
    return q.done(), ends


# ================================================================ кронштейны
def bracket(coll, M, sx):
    """561-43-8B910 (правый, рис. 414) / 561-43-8B310 (левый, рис. 419): лист с отбортовкой, планки хомутов, лапы, гайки крышки."""
    pn, fig = (("561-43-8B910", F1) if sx < 0 else ("561-43-8B310", F6)); q = H.Part(coll, M, "bracket", pn, fig); y0, y1 = Y_BR[sx]; f = OUT(sx); blk = "hyd_cast"
    xs = R_A + 0.0006 + 0.0025 + 0.0068; hb = [(u + s * xs, y) for u in U_A for y in Y_BAND[sx] for s in (-1, 1)]
    cutc = 0.060; poly = [(U0, y0 + (0.07 if sx < 0 else 0.0)), (U0 + 0.06, y0), (U1, y0), (U1, y1), (U0 + cutc, y1), (U0, y1 - cutc)]
    if sx < 0:                                                                                                         # справа верх листа под плитой — только у переднего края, над аккумуляторами вырез под клапан
        poly = [(U0, y0 + 0.07), (U0 + 0.06, y0), (U1, y0), (U1, y1), (U1 - 0.075, y1), (U1 - 0.075, 2.062), (U0, 2.062)]
    X.plate(q.add(blk), S(sx, 0, 0, W_B), FW, UP, f, X.rpoly(poly, 0.010, 4), T_B, [X.circ(u, y, 0.0068, 20) for u, y in hb], r=0.0006)
    X.plate(q.add(blk), S(sx, U0, 0, W_B + T_B - 0.0002), f, UP, FW, X.rpoly([(0, y0 + 0.075), (0.028, y0 + 0.075), (0.028, (y1 if sx > 0 else 2.062) - 0.105), (0, (y1 if sx > 0 else 2.062) - 0.105)], 0.004, 3), 0.0045, r=0.0005)   # отбортовка заднего края
    for y in Y_BAND[sx]:                                                                                               # планки под хомуты
        for u in U_A:
            X.plate(q.add(blk), S(sx, 0, 0, W_B + T_B - 0.0001), FW, UP, f, X.rpoly([(u - 0.080, y - 0.019), (u + 0.080, y - 0.019), (u + 0.080, y + 0.019), (u - 0.080, y + 0.019)], 0.004, 3), T_PAD - 0.0004, [X.circ(u + s * xs, y, 0.0068, 20) for s in (-1, 1)], r=0.0006)
    for u in U_A:                                                                                                       # опорный язык под аккумулятором
        yb = (Y_OIL[sx] if sx < 0 else Y_OIL[sx] - L_A)
        X.plate(q.add(blk), S(sx, 0, yb - 0.0062, 0), FW, f, UP, X.rpoly([(u - 0.026, W_B + T_B - 0.0002), (u + 0.026, W_B + T_B - 0.0002), (u + 0.018, W_B + T_B + 0.020), (u - 0.018, W_B + T_B + 0.020)], [0.0, 0.0, 0.006, 0.006], 3), 0.0045, r=0.0005)
    # задняя лапа: от листа внутрь к раме, полка с 3 отверстиями
    P = [(U0 + 0.030, W_B), (U0 - 0.012, W_B), (2.236, W_FR + 0.0045), (Z_RB - 0.028, W_FR + 0.0045)]; bm = q.add(blk); pp = X.path2(P, 0.010, 5); L = pp[-1][0]
    X.bent(bm, X.rpoly([(0, Y_RB[0] - 0.055), (0.055, Y_RB[0] - 0.055), (L, Y_RB[0] - 0.030), (L, Y_RB[2] + 0.030), (0.055, Y_RB[2] + 0.045), (0, Y_RB[2] + 0.045)], 0.008, 4), [X.circ(L - 0.028, y, 0.0068, 20) for y in Y_RB], 0.0045, pp, lambda a, b, v: S(sx, a, v, b), r=0.0005)
    # передние лапы: 2 × 2 отверстия на стойке опоры A
    for yc in Y_WING[sx]:
        P = X.path2([(U1 - 0.035, W_B), (U1 + 0.006, W_B), (U1 + 0.020, W_PL + 0.0045), (U1 + 0.062, W_PL + 0.0045)], 0.006, 4); L = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, yc - 0.048), (L, yc - 0.048), (L, yc + 0.048), (0, yc + 0.048)], 0.010, 4), [X.circ(L - 0.020, yc + s * 0.027, 0.0068, 20) for s in (-1, 1)], 0.0045, P, lambda a, b, v: S(sx, a, v, b - 0.0045), r=0.0005)
    # ушки крышки с приварными гайками M10 (3 спереди, 3 сзади)
    for u, y in cover_bolts(sx):
        s = 1 if u > U1 else -1; ue = U1 if s > 0 else U0
        X.plate(q.add(blk), S(sx, 0, 0, W_B + 0.0001), FW, UP, f, X.rpoly([(ue - s * 0.014, y - 0.014), (u + s * 0.013, y - 0.014), (u + s * 0.013, y + 0.014), (ue - s * 0.014, y + 0.014)], 0.005, 3), T_B - 0.0002, [X.circ(u, y, 0.0055, 18)], r=0.0004)
        H.hexa(q.add("hyd_zinc"), S(sx, u, y, W_B + 0.0001), -f, 0.017, 0.008, bore=0.0044)
    if sx < 0:
        # верхняя плита с тремя стойками под блок 15 и гайками под подвеску клапана
        Pt = X.rpoly([(2.395, 0.905), (2.690, 0.905), (2.690, 0.975), (U1, 0.975), (U1, 0.9925), (2.649, 0.9925), (2.649, 1.085), (2.560, 1.085), (2.540, 1.130), (2.395, 1.130)], [0.012, 0.010, 0.004, 0.004, 0.002, 0.008, 0.012, 0.02, 0.012, 0.012], 5)
        hc = [(u, w) for u, w in CUSH]; bm = q.add(blk); X.plate(bm, V((0, Y_TOP, 0)), FW, f, UP, Pt, T_B, [X.circ(u, w, 0.0065, 20) for u, w in hc], r=0.0006)
        for u, w in hc:
            H.hexa(q.add("hyd_zinc"), S(sx, u, Y_TOP + T_B, w), UP, 0.017, 0.008, bore=0.0044)
        for u, w in BLOCK_B:
            H.lathe(q.add(blk), S(sx, u, Y_TOP + T_B - 0.0002, w), UP, H.ring(0.0105, 0, H_POST, 0.0044, 0.0008), 28, True)
        X.plate(q.add(blk), S(sx, U1 - 0.072, 0, 0), f, UP, FW, [(W_B + 0.0002, Y_TOP + 0.0002), (W_B - 0.065, Y_TOP + 0.0002), (W_B + 0.0002, Y_TOP - 0.060)], 0.0045, r=0.0)            # косынка под плитой, к раме
        # консоли хомутов рукавов: две сзади-спереди (рукава 2, 3) и две у переднего края (рукав 8)
        for y in Y_C23:                                                                                                    # консоль между аккумуляторами, полка с приварной гайкой M12
            u, wf = C23[0], C23[1] - R_CL23 - TH_CL - T_B - 0.0001; zig2(q.add(blk), sx, [(u - 0.016, W_B + T_B - 0.0002), (u - 0.016, wf), (u + 0.014, wf)], y - 0.016, y + 0.016, (0.014, y))
            H.hexa(q.add("hyd_zinc"), S(sx, u, y, wf + 0.0001), -f, 0.019, 0.0095, bore=0.0052)
        for y in Y_C8:                                                                                                     # стойка с резьбой M12 под хомут рукава 8
            X.plate(q.add(blk), S(sx, 0, 0, W_B + T_B - 0.0002), FW, UP, f, X.rpoly([(C8B - 0.0090, y - 0.014), (C8B + 0.0085, y - 0.014), (C8B + 0.0085, y + 0.014), (C8B - 0.0090, y + 0.014)], 0.003, 2), C8[1] - 0.0005 - TH_CL - W_B - T_B, [X.circ(C8B, y, 0.0051, 18)], r=0.0008)
    return q.done()


def zig2(bm, sx, prof, y0, y1, hole, t=0.0045):
    P = X.path2(prof, 0.007, 4); L = P[-1][0]
    X.bent(bm, X.rpoly([(0, y0), (L, y0), (L, y1), (0, y1)], 0.004, 3), [X.circ(L - hole[0], hole[1], 0.0065, 18)] if hole else [], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)


def cover_bolts(sx):
    y0, y1 = Y_BR[sx]; y1 = y1 if sx > 0 else 2.09                                                                      # спереди — между лапами (Y_WING)
    return [(U0 - 0.016, y) for y in (y0 + 0.095, (y0 + y1) / 2 + 0.115, y1 - 0.125)] + [(U1 + 0.016, y) for y in ((1.338, 1.650, 1.965) if sx < 0 else (1.335, 1.595, 1.850))]



def cover(coll, M, sx):
    """Крышки 561-43-94521 (правая) / 561-43-94421 (левая), рис. 421: гранёный кожух из листа 2,3 мм с ушками."""
    pn = "561-43-94521" if sx < 0 else "561-43-94421"; q = H.Part(coll, M, "cover", pn, F9); y0, y1 = Y_BR[sx]; y1 = y1 if sx > 0 else 2.09; wd = 1.180; b0 = W_B + T_B; f = OUT(sx); t = 0.0023
    P = X.path2([(U0 - 0.004, b0), (U0 - 0.004, wd - 0.050), (U0 + 0.055, wd), (U1 - 0.055, wd), (U1 + 0.004, wd - 0.050), (U1 + 0.004, b0)], 0.006, 4); L = P[-1][0]
    ya, yb = y0 + 0.004, y1 - 0.004; bm = q.add("hyd_cast"); X.bent(bm, X.rpoly([(0, ya), (L, ya), (L, yb), (0, yb)], 0.004, 3), [], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0004)
    for u, y in cover_bolts(sx):
        s = 1 if u > U1 else -1; ue = (U1 + 0.004 + t if s > 0 else U0 - 0.004 - t)
        X.plate(q.add("hyd_cast"), S(sx, 0, 0, b0), FW, UP, f, X.rpoly([(ue - s * 0.0012, y - 0.013), (u + s * 0.013, y - 0.013), (u + s * 0.013, y + 0.013), (ue - s * 0.0012, y + 0.013)], [0.0, 0.005, 0.005, 0.0], 3), t, [X.circ(u, y, 0.0055, 18)], r=0.0004)
    pl = [(U0 - 0.0035, b0 + 0.002), (U0 - 0.0035, wd - 0.050), (U0 + 0.055, wd - 0.0005), (U1 - 0.055, wd - 0.0005), (U1 + 0.0035, wd - 0.050), (U1 + 0.0035, b0 + 0.002)]
    X.plate(q.add("hyd_cast"), S(sx, 0, ya + 0.0005, 0), FW, f, UP, pl, t, r=0.0004); out = [q.done()]                      # донышко
    for u, y in cover_bolts(sx):
        out += H.bolt(coll, M, F9, "01010-81020", "01643-31032", 0.010, 0.020, S(sx, u, y, b0 + t), f)
    return out


# ================================================================ штуцерные блоки
def joint_block(coll, M, fig, pn, P, a, ports, size=0.050):
    """Штуцер 561-43-84450 / 84460: ввёртной конец M24 в крышку (P — торец крышки, a — наружу), кубический корпус, гнёзда ports [(ось, кольцо)]."""
    q = H.Part(coll, M, "joint", pn, fig); a = V(a); H.boss(q.add("hyd_zinc"), P, a, "07002-62434", 0.032, 14.0); c = V(P) + a * (0.0089 + size / 2); s = size / 2
    e, f = V((0, 0, 1)), a.cross(V((0, 0, 1))).normalized(); bm = q.add("hyd_zinc"); X.plate(bm, c - a * s, e, f, a, X.rpoly([(-s, -s), (s, -s), (s, s), (-s, s)], 0.002, 2), size, r=0.0012); cu = []
    for ax, ring in ports:
        cu.append(H.port_cut(c + V(ax) * s, ax, ring, 0.0165)); cu.append(H.cyl(c + V(ax) * (s - 0.0160), -V(ax), 0.0048, s - 0.0155, 20))
    cu.append(H.cyl(c - a * (s + 0.001), a, 0.0069, s + 0.0051, 24)); H.cut(bm, cu)
    return q.done(), c, s


def check_valve(coll, M, fig, P, a, ring_pn=None):
    """Обратный клапан 56B-43-17340 (штуцер M18 — ORFS 03 с шариком и пружиной; резьба и внутренности — ОЦЕНКА)."""
    q = H.Part(coll, M, "check_valve", "56B-43-17340", fig); a = V(a).normalized(); k = mm; h = H.boss(q.add("hyd_zinc"), P, a, "07002-61823", 0.024, 11.0, jam=False)
    Lx = 0.036; H.orfs_face(q.add("hyd_zinc"), V(P) + a * Lx, a, 3, Lx - 0.0115 - h)
    b = V(P) - a * 0.004; bm = q.add("hyd_steel")
    import bmesh as _b
    _b.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.0036, matrix=__import__("mathutils").Matrix.Translation(H._bl(b)))
    u, v = H.perp(a); pts = [V(P) + a * (0.0002 + 0.012 * min(1, max(0, (i / 16 - 0.6) / 4.8))) + (u * math.cos(2 * math.pi * i / 16) + v * math.sin(2 * math.pi * i / 16)) * 0.0028 for i in range(16 * 6 + 1)]; H.solid(q.add("hyd_wire"), pts, 0.00035, 8)
    out = [q.done()]
    if ring_pn:
        out.append(H.boss_ring(coll, M, fig, "07002-61823", P, a)); out[-1].name = "oring@%s@%s" % (ring_pn, fig)
    return out, V(P) + a * Lx


# ================================================================ загрузочный клапан (мануал стр. 170–171; 1,82 пкс/мм)
CV_A0, CV_B0, CV_Y = 2.452, 0.945, 2.252            # Т12 начало осей клапана: a → вперёд, b → наружу, c → вниз (верх клапана y 2,252)
CV_C = 0.042                                        # середина толщины корпуса (плоскость D-D) под верхом
HP = {"P": (132, 0, 42), "ACC": (132, 65, 84), "PP": (37, 21, 84), "T": (0, 94, 42)}     # Т13 порты: торец бобышки (a, b, c), мм
LUG = [(158, 97), (62.5, 34.5)]                     # Т14 ушки под болты M10×70


def cvp(a, b, c):
    return S(-1, CV_A0 + a * mm, CV_Y - c * mm, CV_B0 + b * mm)


CUSH = [(2.425, 0.935), (2.425, 1.095), (2.600, 0.935)]          # Т15 подвеска плиты 19 на верхней плите (u, w)
H_POST = 0.022
BLK = dict(u=(2.582, 2.642), w=(0.955, 1.065), y=(Y_TOP + T_B + H_POST - 0.0002, Y_TOP + T_B + H_POST + 0.0418))     # Т16 блок 15
BLOCK_B = [(2.5905, 0.9635), (2.5905, 1.0565), (2.6335, 1.010)]
TH_CL, R_CL23, R_CL8, D23 = 0.0028, 0.0122, 0.0162, 0.0277     # полоса хомутов, внутренние R полуколец (втулка), полушаг рукавов 2 / 3
C23 = (2.5285, 1.1185); Y_C23 = (1.655, 1.870)         # Т17 хомуты рукавов 2 / 3 — перед аккумуляторами, в зазоре между ними
C8 = (2.6960, 1.078); C8B = 2.7280; Y_C8 = (1.567, 1.903)         # Т18 хомуты рукава 8: ось (u, w), болт u


def charge_valve(coll, M):
    """561-43-8A221: корпус с каналами, золотник 3 с пружиной 4, предохранительный клапан 2, регулятор 5 (5A–5D), пробки. Внутренние детали — sub."""
    import numpy as np
    import hd785_sdf as SD
    pn, fig = "561-43-8A221", F4; out = []; O = np.array([0.0, 0.0, 0.0]); G = SD.Grid(O, np.eye(3), np.array([-1.0371, -1.0371, -1.0371]), np.array([181.0, 118.0, 86.0]), 1.0); P = G.P
    def cy(ax, c, R, h0, h1, r=0.0):
        return SD.cyl(P, c, ax, R, h0, h1, r)
    k = 5.0; b = cy(0, (0, 65, 42), 24.0, 12, 178, 2.0)                                                                                    # ствол золотника вдоль a (b 65)
    b = SD.smin(b, SD.box(P, (118, 92, 42), (52, 24, 20), 5.0), k)                                                                         # верхний прилив под предохранительный клапан
    b = SD.smin(b, cy(1, (37, 0, 42), 21.5, 2, 116, 2.0), k); b = SD.smin(b, cy(1, (132, 0, 42), 18.5, 0, 60, 1.5), k)                     # стойка регулятора (a 37), бобышка P
    b = SD.smin(b, cy(0, (0, 94, 42), 16.5, 0, 40, 1.5), k)                                                                                # бобышка T
    b = SD.smin(b, cy(2, (132, 65, 0), 18.5, 42, 84, 1.5), k); b = SD.smin(b, cy(2, (37, 21, 0), 14.5, 42, 84, 1.5), k)                    # бобышки ACC, PP — вниз
    b = SD.smin(b, cy(2, (58, 65, 0), 14.0, 42, 80, 1.5), k)                                                                               # прилив пробки фильтра (B-B)
    for (la, lb) in LUG:
        b = SD.smin(b, cy(2, (la, lb, 0), 11.5, 0, 64, 1.0), 4.0)
    # каналы — вычитанием в поле (без булевых операций: память); гнёзда портов: фаска под кольцо, резьбовое отверстие
    def dig(d, f, r=0.0):
        return SD.smax(d, -f, r)
    def port(ax_, c0, h0, sg, pn7, depth):
        d_, pt, Lt, w = H.BOSS[pn7]; rr = d_ / 2 - 0.34 * pt; h = (P[:, ax_] - h0) * sg                                   # h — глубина от торца внутрь
        oth = [i for i in range(3) if i != ax_]; rad = np.hypot(P[:, oth[0]] - c0[oth[0]], P[:, oth[1]] - c0[oth[1]])
        cone = np.maximum(np.maximum(rad - (d_ / 2 + 1.75 - np.clip(h, 0, 2.4) * 0.65), h - 2.5), -h - 3.0); return np.minimum(cone, np.maximum(np.maximum(rad - rr, h - depth), -h - 3.0))
    b = dig(b, port(1, (132, 0, 42), 0, 1, "07002-62034", 18.0)); b = dig(b, cy(1, (132, 0, 42), 6.0, 17, 113))                 # P: к золотнику и к предохранительному клапану
    b = dig(b, port(2, (132, 65, 0), 84, -1, "07002-62034", 18.0)); b = dig(b, cy(2, (132, 65, 0), 3.0, 41, 67))              # ACC
    b = dig(b, port(2, (37, 21, 0), 84, -1, "07002-61423", 16.0)); b = dig(b, cy(2, (37, 21, 0), 2.5, 41, 69))                # PP
    b = dig(b, port(0, (0, 94, 42), 0, 1, "07002-62034", 18.0)); b = dig(b, cy(0, (0, 94, 42), 6.0, 17, 135))                 # T: через камеру регулятора к сливу
    b = dig(b, cy(0, (0, 65, 42), 11.0, 44, 180)); b = dig(b, cy(0, (0, 65, 42), 13.2, 165.9, 181))                            # расточка золотника, гнездо пробки
    b = dig(b, cy(1, (37, 0, 42), 15.0, 57.5, 118)); b = dig(b, cy(1, (37, 0, 42), 4.0, 8, 60)); b = dig(b, cy(1, (37, 0, 42), 10.0, -1, 14))
    b = dig(b, cy(0, (0, 65, 42), 2.0, 36, 45)); b = dig(b, cy(1, (84, 0, 42), 5.0, 64, 95)); b = dig(b, cy(1, (132, 0, 42), 11.0, 95.5, 118))
    for la, lb in LUG:
        b = dig(b, cy(2, (la, lb, 0), 5.5, -1, 65))
    del P; bm = G.mesh(b); del b, G
    for v in bm.verts:                                                                                                          # мм клапана → машина (Blender)
        v.co = H._bl(cvp(*v.co))
    ax = {"a": FW, "b": V((-1, 0, 0)), "c": V((0, -1, 0))}
    q = H.Part(coll, M, "charge_valve_body", pn, fig); q.p.append((bm, "hyd_cast", 7200.0))
    # табличка
    X.plate(q.add("hyd_blue", 2700.0), cvp(92, 104, 21.7), FW, ax["b"], UP, X.rpoly([(-0.015, -0.005), (0.015, -0.005), (0.015, 0.005), (-0.015, 0.005)], 0.001, 2), 0.0007, r=0.0); out.append(q.done(smooth=40.0))
    def sub(tag, mat="hyd_steel"):
        q = H.Part(coll, M, tag, pn, fig); return q, q.add(mat)
    L = lambda prof: [(r * mm, t * mm) for r, t in prof]
    q, bm = sub("cv_spool3"); H.lathe(bm, cvp(0, 65, 42), FW, L([(0, 98), (7.2, 98), (7.2, 60), (10.9, 60), (10.9, 108), (6.8, 109), (6.8, 124), (10.9, 125), (10.9, 160), (0, 160)]), 40, False); out.append(q.done(sub=True))
    q, bm = sub("cv_spring4", "hyd_wire"); e, f = H.perp(FW); pts = [cvp(45.5 + 51 * min(1, max(0, (i / 18 - 0.8) / 8.4)), 65, 42) + (e * math.cos(2 * math.pi * i / 18) + f * math.sin(2 * math.pi * i / 18)) * 0.0056 for i in range(18 * 10 + 1)]; H.solid(bm, pts, 0.00095, 8); out.append(q.done(sub=True))
    q, bm = sub("cv_plug_spool", "hyd_zinc"); H.lathe(bm, cvp(0, 65, 42), FW, L([(0, 161), (12.2, 161), (12.2, 178.2), (15.5, 178.2), (15.5, 181), (14.8, 182), (0, 182)]), 40, False); H.cut(bm, [_hexcut(cvp(183, 65, 42), -FW, 0.010, 0.006)]); out.append(q.done(sub=True))
    # предохранительный клапан 2: картридж, шестигранник, стакан, винт с контргайкой
    q, bm = sub("cv_relief2", "hyd_zinc"); pr = cvp(132, 0, 42); bx = ax["b"]
    H.lathe(bm, pr, bx, L([(2.5, 97), (7.5, 97), (9.0, 99), (10.6, 101), (10.6, 116.2), (13.5, 116.2), (13.5, 118), (2.5, 118)]), 36, True); H.hexa(q.add("hyd_zinc"), pr + bx * 118 * mm, bx, 0.027, 0.016)
    H.lathe(q.add("hyd_zinc"), pr, bx, L([(0, 134), (12.2, 134), (12.2, 165), (11.2, 166.5), (0, 166.5)]), 36, False); H.hexa(q.add("hyd_zinc"), pr + bx * 166.5 * mm, bx, 0.017, 0.005); X.FST.stud(q.add("hyd_zinc"), pr + bx * 171.5 * mm, bx, 0.008, 0.012, conv=H._bl); out.append(q.done(sub=True))
    # регулятор 5: крышка, винт, пружина 5C, управляющий клапан 5B, плунжер 5A, пробка
    pc = cvp(37, 0, 42); q, bm = sub("cv_cap5", "hyd_zinc"); H.lathe(bm, pc, bx, L([(4.0, 100), (14.8, 100), (14.8, 116.2), (19.5, 116.2), (19.5, 118), (4.0, 118)]), 40, True); H.hexa(q.add("hyd_zinc"), pc + bx * 118 * mm, bx, 0.041, 0.010, bore=0.0040); out.append(q.done(sub=True))
    q, bm = sub("cv_adjuster", "hyd_steel"); X.FST.stud(bm, pc + bx * 96 * mm, bx, 0.0078, 0.044, conv=H._bl); H.lathe(bm, pc, bx, L([(0, 90), (8, 90), (8, 93), (3.6, 94), (3.6, 96.2), (0, 96.2)]), 28, False); H.hexa(q.add("hyd_zinc"), pc + bx * 128.2 * mm, bx, 0.013, 0.0055, bore=0.0041); out.append(q.done(sub=True))
    q, bm = sub("cv_spring5C", "hyd_wire"); e, f = H.perp(bx); pts = [pc + bx * (69.5 + 19.2 * min(1, max(0, (i / 18 - 0.8) / 4.4))) * mm + (e * math.cos(2 * math.pi * i / 18) + f * math.sin(2 * math.pi * i / 18)) * 0.0090 for i in range(18 * 6 + 1)]; H.solid(bm, pts, 0.0013, 8); out.append(q.done(sub=True))
    q, bm = sub("cv_pilot5B"); H.lathe(bm, pc, bx, L([(0, 56), (1.2, 56), (3.8, 60.5), (11.5, 63), (11.5, 68), (6.5, 68.2), (6.5, 74), (0, 74)]), 32, False); out.append(q.done(sub=True))
    q, bm = sub("cv_plunger5A"); H.lathe(bm, pc, bx, L([(0, 17), (3.85, 17), (3.85, 30), (3.2, 30.4), (3.2, 32), (3.85, 32.4), (3.85, 46), (2.0, 47), (2.0, 55.6), (0, 55.6)]), 28, False); out.append(q.done(sub=True))
    q, bm = sub("cv_plug5", "hyd_zinc"); H.lathe(bm, pc, bx, L([(0, 13.4), (9.6, 13.4), (9.6, 2.0), (12.5, 1.9), (12.5, -1.6), (11.8, -2.4), (0, -2.4)][::-1]), 36, False); H.cut(bm, [_hexcut(pc - bx * 3.4 * mm, bx, 0.008, 0.005)]); out.append(q.done(sub=True))
    return out


def _hexcut(p, a, S_, d):
    bm = bmesh.new(); H.hexa(bm, p, a, S_, d + 0.001); return bm


# ================================================================ сборки
def bands(coll, M, sx, fig, pn, nut_fig):
    out = []
    for u in U_A:
        for y in Y_BAND[sx]:
            o, ends = band(coll, M, fig, pn, sx, u, y); out.append(o)
            for p in ends:
                out += H.nut(coll, M, fig, "421-40-12440", "01643-31232", 0.012, p, -OUT(sx), wt=0.0032)
    return out


def mount_bolts(coll, M, sx):
    """Поз. 1, 2 рис. 421: 7 болтов M12×25 на сторону — 3 сзади в бобышки рамы, 2 + 2 спереди в стойку опоры A."""
    out = []; f = OUT(sx)
    for y in Y_RB:
        out += H.bolt(coll, M, F9, "01010-81225", "01643-31232", 0.012, 0.025, S(sx, Z_RB, y, W_FR + 0.0045), f)
    L = X.path2([(U1 - 0.035, W_B), (U1 + 0.006, W_B), (U1 + 0.020, W_PL + 0.0045), (U1 + 0.062, W_PL + 0.0045)], 0.006, 4)[-1][0]
    for yc in Y_WING[sx]:
        for s in (-1, 1):
            out += H.bolt(coll, M, F9, "01010-81225", "01643-31232", 0.012, 0.025, S(sx, U1 + 0.042, yc + s * 0.027, W_PL + 0.0045), f)
    return out


def build_accum_R(coll, M):
    """Правая сторона: H3530-011001 / 002 / 003 / 004 / 005 (рукава 1, 2, 3, 8) и крепёж 011009."""
    H.mats(M); sx = -1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx)
    for i, u in enumerate(U_A):
        out += accumulator(coll, M, F2, S(sx, u, Y_OIL[sx], W_A), UP, sx, "acc_piston_R%d" % (i + 1))
    out += bands(coll, M, sx, F3, "561-43-57970", F3) + mount_bolts(coll, M, sx) + cover(coll, M, sx)
    # штуцеры снизу: задний аккумулятор — 4 (угольник 14 назад, обратный клапан 17 вниз), передний — 6 (угольники 8, 11, клапан 17)
    P1, P2 = (S(sx, u, Y_OIL[sx], W_A) for u in U_A); bk = V((0, 0, -1))
    o, c1, s = joint_block(coll, M, F3, "561-43-84450", P1, Dn, [(bk, "07002-62434"), (Dn, "07002-61823")]); out += [o, H.boss_ring(coll, M, F3, "07002-62434", P1, Dn)]
    o, c2, s = joint_block(coll, M, F3, "561-43-84460", P2, Dn, [(FW, "07002-61823"), (f, "07002-61823"), (Dn, "07002-61823")]); out += [o, H.boss_ring(coll, M, F3, "07002-62434", P2, Dn)]
    o, E14, a14 = H.elbow(coll, M, F3, "02782-10522", c1 + bk * s, bk, Dn, 5, "07002-62434"); out += [o, H.boss_ring(coll, M, F3, "07002-62434", c1 + bk * s, bk), H.orfs_ring(coll, M, F3, "02896-61015", E14, a14, 5)]
    o, E8, a8 = H.elbow(coll, M, F3, "02782-10313", c2 + FW * s, FW, Dn, 3, "07002-61823"); out += [o, H.boss_ring(coll, M, F3, "07002-61823", c2 + FW * s, FW), H.orfs_ring(coll, M, F3, "02896-61009", E8, a8, 3)]
    o, E11, a11 = H.elbow(coll, M, F3, "02782-10314", c2 + f * s, f, UP, 3, "07002-61823", H=0.053); out += [o, H.boss_ring(coll, M, F3, "07002-61823", c2 + f * s, f), H.orfs_ring(coll, M, F3, "02896-61009", E11, a11, 3)]
    N = []
    for c in (c1, c2):
        o, e = check_valve(coll, M, F3, c + Dn * s, Dn); out += o + [H.orfs_ring(coll, M, F3, "02896-61009", e, Dn, 3)]; N.append(e)
    # трубка 1 (561-43-94560) между обратными клапанами
    q = H.Part(coll, M, "tube", "561-43-94560", F5); t0 = [H.swivel(q.add("hyd_zinc"), e, Dn, 3) for e in N]; yb = N[0].y - 0.040
    pts = [N[0] + Dn * 0.0003, V((N[0].x, yb, N[0].z)), V((N[1].x, yb, N[1].z)), N[1] + Dn * 0.0003]; H.pipe(q.add("hyd_tube"), H.polyline(pts, 0.020, 7), 0.0060, 0.0042); out.append(q.done())
    # плита 19 на трёх амортизаторах под верхней плитой, загрузочный клапан снизу
    out += valve_group(coll, M) + block_group(coll, M)
    out += hoses_R(coll, M, dict(E14=(E14, a14), E8=(E8, a8), E11=(E11, a11), N=N))
    place(coll, old, sx); return out


def valve_group(coll, M):
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); out = []; yp = CV_Y + 0.0001; tp = 0.0045; lg = [cvp(a, b, 0) for a, b in LUG]
    pl = X.rpoly([(2.405, 0.913), (2.624, 0.913), (2.632, 1.040), (2.604, 1.066), (2.440, 1.118), (2.405, 1.118)], 0.012, 4); q = H.Part(coll, M, "bracket", "561-43-8A240", F3)
    X.plate(q.add("hyd_cast"), V((0, yp, 0)), FW, f, UP, pl, tp, [X.circ(u, w, 0.0100, 24) for u, w in CUSH] + [X.circ(p.z, -p.x, 0.0055, 18) for p in lg], r=0.0006)
    # гайки под болты клапана (M10×70) — сверху плиты; стойки не нужны: до верхней плиты 8,5 мм
    for p in lg:
        H.hexa(q.add("hyd_zinc"), V((p.x, yp + tp - 0.0001, p.z)), UP, 0.017, 0.0062, bore=0.0044)
    out.append(q.done()); h1 = Y_TOP - yp - tp; h2 = 0.0060
    for u, w in CUSH:                                                                                                     # 20 — втулка сверху, 21 — снизу, 22 — шайба, 23 / 24 — болт M10×40
        c = S(sx, u, yp + tp, w); q = H.Part(coll, M, "cushion", "421-62-18550", F3); H.lathe(q.add("hyd_rubber", H.RUBBER), c, UP, [(0.0056, -tp + 0.0002), (0.0098, -tp + 0.0002), (0.0098, 0.0001), (0.0145, 0.0001), (0.0150, 0.0010), (0.0150, h1 - 0.0010), (0.0145, h1 - 0.0001), (0.0056, h1 - 0.0001)], 32, True); out.append(q.done())
        q = H.Part(coll, M, "cushion", "421-62-23710", F3); H.lathe(q.add("hyd_rubber", H.RUBBER), S(sx, u, yp - 0.0001, w), Dn, H.ring(0.015, 0, h2, 0.0056, 0.001), 32, True); out.append(q.done())
        q = H.Part(coll, M, "washer", "175-54-34170", F3); H.lathe(q.add("hyd_zinc"), S(sx, u, yp - 0.0002 - h2, w), Dn, H.ring(0.0175, 0, 0.0032, 0.0055, 0.0005), 36, True); out.append(q.done())
        out += H.bolt(coll, M, F3, "01010-81040", "01643-31032", 0.010, 0.040, S(sx, u, yp - 0.0002 - h2 - 0.0032, w), Dn)
    out += charge_valve(coll, M)
    for p in lg:                                                                                                          # 2, 3
        out += H.bolt(coll, M, F4, "01010-81070", "01643-31032", 0.010, 0.070, p + Dn * 0.064, Dn)
    ax = {"a": FW, "b": f, "c": Dn}
    o, E12, a12 = H.elbow(coll, M, F4, "02782-10516", cvp(*HP["P"]), -f, FW, 5, "07002-62034"); out += [o, H.boss_ring(coll, M, F4, "07002-62034", cvp(*HP["P"]), -f), H.orfs_ring(coll, M, F4, "02896-61015", E12, a12, 5)]
    o, E7, a7 = H.elbow(coll, M, F4, "02783-10315", cvp(*HP["ACC"]), Dn, f * 0.80 - FW * 0.60, 3, "07002-62034", 45.0); out += [o, H.boss_ring(coll, M, F4, "07002-62034", cvp(*HP["ACC"]), Dn), H.orfs_ring(coll, M, F4, "02896-61009", E7, a7, 3)]
    o, E8, a8 = H.elbow(coll, M, F4, "11Y-62-12510", cvp(*HP["PP"]), Dn, f + FW * 0.24, 3, "07002-61423", 90.0); out += [o, H.boss_ring(coll, M, F4, "07002-61423", cvp(*HP["PP"]), Dn), H.orfs_ring(coll, M, F4, "02896-61009", E8, a8, 3)]
    bk = -FW; o, E20, a20 = H.union(coll, M, F4, "02781-00516", cvp(*HP["T"]), bk, 5, "07002-62034"); out += [o, H.boss_ring(coll, M, F4, "07002-62034", cvp(*HP["T"]), bk), H.orfs_ring(coll, M, F4, "02896-61015", E20, bk, 5)]
    valve_group.ports = dict(ACC=(E7, a7), PP=(E8, a8), T=(E20, bk), P=(E12, a12))
    return out


def block_group(coll, M):
    """Блок 15 (561-43-84530) на трёх стойках верхней плиты: два порта вперёд (угольники 4, 26), два назад (штуцеры 23), пробка 18 снаружи, угольник 29 внутрь."""
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); bk = -FW; out = []; (u0, u1), (w0, w1), (y0, y1) = BLK["u"], BLK["w"], BLK["y"]; ym = (y0 + y1) / 2; bm = bmesh.new(); R20 = "07002-62034"
    X.plate(bm, V((0, y0, 0)), FW, f, UP, X.rpoly([(u0, w0), (u1, w0), (u1, w1), (u0, w1)], 0.002, 2), y1 - y0, r=0.0010); wp = (w0 + 0.030, w1 - 0.030); um = (u0 + u1) / 2
    pt = [(S(sx, u1, ym, w), FW) for w in wp] + [(S(sx, u0, ym, w), bk) for w in wp] + [(S(sx, um, ym, w1), f), (S(sx, um, ym, w0), -f)]; c = [H.port_cut(p, a, R20, 0.0165) for p, a in pt[4:]] + [H.port_cut(p, a, R20, 0.0140) for p, a in pt[:4]]
    c.append(H.cyl(S(sx, um + 0.0013, ym + 0.0009, w0 + 0.0083), f, 0.0062, w1 - w0 - 0.016, 28)); c += [H.cyl(S(sx, u0 + 0.008, ym - 0.0002, w), FW, 0.0060, u1 - u0 - 0.016, 28) for w in wp]
    c += [H.cyl(S(sx, u, y0 - 0.001, w), UP, 0.0055, y1 - y0 + 0.002, 22) for u, w in BLOCK_B]; H.cut(bm, c); out.append(X.obj(coll, M, "block", "561-43-84530", F4, bm, "hyd_zinc", 7850.0, 25.0))
    for u, w in BLOCK_B:
        out += H.bolt(coll, M, F4, "01010-81055", "01643-31032", 0.010, 0.055, S(sx, u, y1, w), UP)
    o, E4, a4 = H.elbow(coll, M, F4, "02782-10518", *pt[1], Dn, 5, R20, H=0.054); out += [o, H.boss_ring(coll, M, F4, R20, *pt[1]), H.orfs_ring(coll, M, F4, "02896-61015", E4, a4, 5)]
    o, E26, a26 = H.elbow(coll, M, F4, "02782-10422", *pt[0], UP, 4, R20); out += [o, H.boss_ring(coll, M, F4, R20, *pt[0]), H.orfs_ring(coll, M, F4, "02896-61012", E26, a26, 4)]
    U = []
    for p, a in pt[2:4]:
        o, e, a_ = H.union(coll, M, F4, "02781-00516", p, a, 5, R20); out += [o, H.boss_ring(coll, M, F4, R20, p, a), H.orfs_ring(coll, M, F4, "02896-61015", e, a_, 5)]; U.append((e, a_))
    out += [H.plug_hex(coll, M, F4, "07040-12012", *pt[4], R20), H.boss_ring(coll, M, F4, R20, *pt[4])]
    o, E29, a29 = H.elbow(coll, M, F4, "02782-10516", *pt[5], UP, 5, R20); out += [o, H.boss_ring(coll, M, F4, R20, *pt[5]), H.orfs_ring(coll, M, F4, "02896-61015", E29, a29, 5)]
    block_group.ports = dict(E4=(E4, a4), E26=(E26, a26), E29=(E29, a29), U1=U[0], U2=U[1])
    return out


def obstacles(N, prev=()):
    """Поле расстояний соседей рукавов справа (машинные оси): аккумуляторы с хомутами и втулками хомутов, лист, крышка, штуцеры, трубка 1, уложенные рукава."""
    import numpy as np
    c1 = [(-W_A, u) for u in U_A]; y0, y1 = Y_OIL[-1], Y_OIL[-1] + L_A; xs = R_A + 0.0006 + 0.0025 + 0.0068; yb = N[0].y - 0.040
    cap = [(N[0], V((N[0].x, yb, N[0].z)), 0.007), (V((N[0].x, yb, N[0].z)), V((N[1].x, yb, N[1].z)), 0.007), (N[1], V((N[1].x, yb, N[1].z)), 0.007)] + [(n + V((0, 0.036, 0)), n - V((0, 0.007, 0)), 0.0135) for n in N]
    def phi(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]; d = np.full(len(P), 9.0)
        for cx, cz in c1:
            r = np.hypot(x - cx, z - cz); a = np.maximum(r - R_A, np.maximum(y0 - y, y - y1)); d = np.minimum(d, a); d = np.minimum(d, np.maximum(np.maximum(r - 0.021, y - y1 - 0.020), y1 - y))
            for yy in Y_BAND[-1]:
                h = np.abs(y - yy) - 0.0205; d = np.minimum(d, np.maximum(r - R_A - 0.0032, h))
                for s in (-1, 1):
                    q = np.maximum(np.abs(z - cz - s * xs) - 0.0095, np.maximum(-x - W_A - 0.006, W_B + x)); d = np.minimum(d, np.maximum(q, h + 0.010))
            c = np.array([cx, Y_OIL[-1] - 0.0089 - 0.025, cz]); d = np.minimum(d, np.max(np.abs(P - c), 1) - 0.0255)
        q = np.stack([np.abs(-x - 0.5 * (W_FR + W_B + T_B)) - 0.5 * (W_B + T_B - W_FR), np.abs(y - 0.5 * (Y_BR[-1][0] + 2.062)) - 0.5 * (2.062 - Y_BR[-1][0])], 1)
        d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0))                              # лист кронштейна вместе с зазором до рамы
        d = np.minimum(d, np.minimum(np.minimum(1.1775 + x, y - Y_BR[-1][0] - 0.0070), U1 + 0.0035 - z))                    # крышка: стенка, донышко, перед
        for yy in Y_C23:                                                                                                   # полки консолей хомутов
            q = np.maximum(np.maximum(np.abs(z - C23[0] + 0.0010) - 0.0155, np.abs(y - yy) - 0.017), np.abs(-x - (C23[1] - 0.0325)) - 0.0180); d = np.minimum(d, q)
        for a, b, r in list(cap) + [t for h in prev for t in h]:
            a, b = np.array(a), np.array(b); e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * e, axis=1) - r)
        return d
    return phi


def tang(pts, c):
    i = min(range(1, len(pts) - 1), key=lambda j: (pts[j] - c).length); t = (pts[i + 1] - pts[i - 1]).normalized(); return t if t.y > 0 else -t


def as_caps(pts, r, k=3):
    return [(pts[i], pts[min(i + k, len(pts) - 1)], r) for i in range(0, len(pts) - 1, k)]


def hoses_R(coll, M, J):
    """Рукава рис. 418: 2 (PP), 3 (ACC), 8 (аккумулятор — блок) с хомутами 4–7, 9–12."""
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); out = []; V7 = valve_group.ports; B7 = block_group.ports; k = 1e-3
    u, w = C23; p3 = [S(sx, u - D23, y, w) for y in Y_C23]; p2 = [S(sx, u + D23, y, w) for y in Y_C23]
    E, a = J["E11"]; A = H.End(E, a); P, ap = V7["PP"]; B = H.End(P, ap, 45, Dn)                                 # 2: прямой — угольник 11, 45° — PP клапана
    o, c2h, _ = H.hose(coll, M, F5, "02767-00308", "acc_R2", A, B, 3, 0.800, fr(A, B, 3, 0.800, p2, None, 1.18, 1.10), via=[S(sx, 2.602, 1.58, 1.140)] + p2 + [S(sx, 2.540, 1.990, 1.102)], phi=obstacles(J["N"]), phi_key="v11"); out += o
    E, a = J["E8"]; A = H.End(E, a, 90, -FW + f * 0.85); P, ap = V7["ACC"]; B = H.End(P, ap)                                # 3: прямой — ACC клапана, 90° — угольник 8 снизу
    o, c3h, _ = H.hose(coll, M, F5, "02766-00311", "acc_R3", B, A, 3, 1.100, fr(B, A, 3, 1.100, p3[::-1], None, 1.27), via=[S(sx, 2.532, 2.045, 1.115), S(sx, 2.515, 1.965, 1.148)] + p3[::-1] + [S(sx, u - D23, 1.47, w), S(sx, u + 0.005, 1.365, w - 0.004)], phi=obstacles(J["N"], [as_caps(c2h, 0.009)]), phi_key="v11"); out += o
    for y in Y_C23:                                                                                                          # 4–7: сдвоенный хомут, болт M12×60 между рукавами
        c = S(sx, u, y, w)
        for g in (1, -1):
            out.append(H.clamp_half(coll, M, F5, "22P-62-13540", (c, (-D23, D23)), UP, f * g, FW, R_CL23, 0.022, TH_CL, (0.0,), 0.0065, end=0.002))
        for g in (-1, 1):
            out.append(H.cushion(coll, M, F5, "07095-10318", c + FW * (g * D23), tang(c3h if g < 0 else c2h, c + FW * (g * D23)), 0.018, 0.022, R_CL23 - 0.009 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81260", "01643-31232", 0.012, 0.060, c + f * (0.0005 + TH_CL), f)
    P, a = B7["E4"]; A = H.End(P, a); E, a14 = J["E14"]; B = H.End(E, a14, 90, FW * 0.74 + f * 0.67); p8 = [S(sx, C8[0], y, C8[1]) for y in Y_C8]   # 8
    o, c8h, _ = H.hose(coll, M, F5, "02766-00513", "acc_R8", A, B, 5, 1.300, fr(A, B, 5, 1.300, p8[::-1], None, 1.05), via=p8[::-1] + [S(sx, C8[0], 1.46, 1.082), S(sx, 2.625, 1.352, 1.120)], phi=obstacles(J["N"], [as_caps(c2h, 0.009), as_caps(c3h, 0.009)]), phi_key="v11"); out += o
    for y, c in zip(Y_C8, p8):
        for g in (1, -1):
            out.append(H.clamp_half(coll, M, F5, "22P-62-13540", (c, (0.0,)), UP, f * g, FW, R_CL8, 0.022, TH_CL, (C8B - C8[0],), 0.0065, end=0.002))
        out.append(H.cushion(coll, M, F5, "07095-10524", c, tang(c8h, c), 0.024, 0.022, R_CL8 - 0.012 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81265", "01643-31232", 0.012, 0.065, S(sx, C8B, y, C8[1]) + f * (0.0005 + TH_CL), f)
    return out


def fr(A, B, code, L, pts, d=None, tight=1.03, mid=1.0):
    """Доли длины рукава для хомутов: между хомутами рукав прямой, от конца A до первого хомута — запас tight, остальная длина — в петле у конца B."""
    a, _ = A.start(code); q = [a] + [V(p) for p in pts]; Lf = L - A.len(code) - B.len(code); s = 0.0; out = []
    for i, p in enumerate(pts):
        s += (q[i + 1] - q[i]).length * (tight if i == 0 else mid); out.append((s / Lf, V(p), d))
    return out


def build_accum_L(coll, M):
    """Левая сторона: H3530-011006 / 007 / 008 и крепёж 011009 (без рукавов 19, 20 к тормозному клапану кабины)."""
    H.mats(M); sx = 1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx)
    for i, u in enumerate(U_A):
        out += accumulator(coll, M, F7, S(sx, u, Y_OIL[sx], W_A), Dn, sx, "acc_piston_L%d" % (i + 1))
    out += bands(coll, M, sx, F8, "56D-43-57970", F8) + mount_bolts(coll, M, sx) + cover(coll, M, sx); N = []
    for i, u in enumerate(U_A):
        P = S(sx, u, Y_OIL[sx], W_A); fw = FW if i else -FW
        o, c, s = joint_block(coll, M, F8, "561-43-84450", P, UP, [(f, "07002-62434"), (UP, "07002-61823")]); out += [o, H.boss_ring(coll, M, F8, "07002-62434", P, UP)]
        o, e, a = H.elbow(coll, M, F8, "02782-10628", c + f * s, f, UP, 6, "07002-62434"); out += [o, H.boss_ring(coll, M, F8, "07002-62434", c + f * s, f), H.orfs_ring(coll, M, F8, "02896-61018", e, a, 6)]
        o, e = check_valve(coll, M, F8, c + UP * s, UP, "415-62-11560"); out += o + [H.orfs_ring(coll, M, F8, "02896-61009", e, UP, 3)]; N.append(e)
    # трубка 11 (561-43-94440): тройник над задним клапаном, ветвь к переднему, выход ORFS 04 вверх
    q = H.Part(coll, M, "tube", "561-43-94440", F8); t = [H.swivel(q.add("hyd_zinc"), e, UP, 3) for e in N]; b0 = N[0] + UP * 0.075; h = 0.016; bm = q.add("hyd_zinc")
    X.plate(bm, b0 - UP * h, FW, V((-1, 0, 0)), UP, X.rpoly([(-h, -h), (h, -h), (h, h), (-h, h)], 0.002, 2), 2 * h, r=0.001); H.cut(bm, [H.cyl(b0 - UP * (h + 0.001), UP, 0.0042, 2 * h + 0.002, 20), H.cyl(b0 + UP * 0.004, FW, 0.0041, h + 0.001, 20)])
    H.pipe(q.add("hyd_tube"), [N[0] + UP * 0.0003, b0 - UP * (h - 0.0001)], 0.0060, 0.0042); g = 0.022; y1 = b0.y + 0.004
    pts = [b0 + UP * 0.004 + FW * (h - 0.0001), V((b0.x, y1, b0.z + 0.050)), V((b0.x, y1 + 0.030, b0.z + 0.105)), V((N[1].x, y1 + 0.030, N[1].z)), N[1] + UP * 0.0003]; H.pipe(q.add("hyd_tube"), H.polyline(pts, [0.020, 0.020, 0.020], 7), 0.0060, 0.0042)
    top = b0 + UP * 0.105 - V((0.0, 0, 0)); H.pipe(q.add("hyd_tube"), [b0 + UP * (h - 0.0001), top - UP * 0.012], 0.0080, 0.0055); H.hexa(q.add("hyd_zinc"), top - UP * 0.0225, UP, 0.024, 0.0096, bore=0.0079); H.orfs_face(q.add("hyd_zinc"), top, UP, 4, 0.0); out.append(q.done())
    out.append(H.orfs_ring(coll, M, F8, "02896-61012", top, UP, 4))
    place(coll, old, sx); return out
