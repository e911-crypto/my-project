"""Komatsu HD785-7 — гидроаккумуляторы тормозной системы H3530-011001…011009 (рис. 414…421).

Состав: правая пара (стояночный тормоз) — кронштейн 561-43-8B910 с загрузочным клапаном 561-43-8A221 и блоком 561-43-84530 сверху, штуцеры снизу;
левая пара (задний и передний тормоз) — кронштейн 561-43-8B310, штуцеры сверху. Аккумулятор 721-32-10C71 — поршневой, азот 6,2 ± 0,2 МПа, 4000 см³
(мануал SRU05911 стр. 175, разрез SJG00890). Загрузочный клапан — стр. 170–171 (A4H11335 / 336): включение 11,8 МПа, отключение 20,6 МПа.
Место — виды P и Z (A4H11360, стр. 165), рис. 414, 419 и бобышки башен рамы (hd785_frame_dims.ACC_BOSSES); таблица — docs/measure/hyd_H3530.md.

Лист кронштейна повёрнут к борту на 20,5°. Модуль считает в МЕСТНЫХ осях листа: u — вдоль листа (0 — передняя кромка, назад минус), v = y (высота на
машине), w — наружу от наружной грани листа; sx = −1 — правая сторона, +1 — левая. В машину всё переводит place(). Метры.
"""
import json
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402

V = Vector
mm = 1e-3
UP = V((0, 1, 0)); FW = V((0, 0, 1))
F1, F2, F3, F4, F5, F6, F7, F8, F9 = ("H3530-01100%d" % i for i in range(1, 10))
# ------------------------------------------------ таблица (docs/measure/hyd_H3530.md, 24.12.2026)
YAW = math.radians(21.3); CY, SY = math.cos(YAW), math.sin(YAW)
ORG = {1: (1.0825, 2.6415), -1: (1.0915, 2.6387)}   # передняя кромка наружной грани листа на машине: (|x|, z). Рис. 414 / 419 плюс (30; 19) мм: сдвига по лучу (|x|, z, y) на них не видно, снят с видов P и Z стр. 165, ±8 мм
DY = 0.009                                          # то же по высоте: все y таблицы → машина
T_B = 0.0045; W_B = -T_B                            # Т1 лист: толщина, внутренняя грань (наружная — w 0)
T_PAD = 0.006                                       # Т8 планки под хомуты
R_A, L_A = 0.058, 0.640                             # Т4 аккумулятор
W_A = T_PAD + R_A                                   # ось аккумуляторов
ACC = {1: ((-0.268, 1.942, (1.325, 1.919)), (-0.103, 1.942, (1.325, 1.919))),                   # Т5–Т7: (u, торец масляной крышки y, хомуты y), задний и передний
       -1: ((-0.328, 1.4545, (1.4775, 2.0715)), (-0.141, 1.4190, (1.442, 2.036)))}
LEN = {1: 0.3575, -1: 0.4206}                       # Т1 длина листа
Y_BR = {1: (1.265, 2.176), -1: (1.2305, 2.100)}     # низ и верх листа (справа — верх задней части)
Y_FL = {1: (2.109, 1.695, 1.283), -1: (2.070, 1.683, 1.290)}; W_FL = {1: 0.034, -1: 0.035}      # Т2 гайки крышки на задней отбортовке, её ширина
U_EAR, Y_EAR = 0.021, {1: (2.124, 1.710, 1.296), -1: (2.165, 1.745, 1.324)}                    # Т3 передние ушки
Y_TOP = 2.3035                                      # низ верхней плиты правого кронштейна (верх 2,308)
U_ST = -0.212                                       # справа: передняя часть листа выше задней (ступень)
XS = R_A + 0.0006 + 0.0025 + 0.0068                 # полушаг болтов хомута (67,9)


def S(sx, u, v, w):
    return V((sx * w, v, u))


def OUT(sx):
    return V((sx, 0, 0))


def loc(sx, x, z):
    """Точка машины (|x|, z) → местные (u, w)."""
    a, b = x - ORG[sx][0], z - ORG[sx][1]; return SY * a + CY * b, CY * a - SY * b


def EX_(sx):
    return S(sx, SY, 0, CY)                         # «наружу» машины в местных осях


def EZ_(sx):
    return S(sx, CY, 0, -SY)                        # «вперёд» машины в местных осях


def place(coll, old, sx):
    """Местные оси листа → машина: поворот на 20,5° и перенос — вместе с осями подвижных звеньев."""
    ex, ez = ORG[sx]; f = sx * YAW; T = Matrix.Translation(V((sx * ex, -ez, DY))) @ Matrix.Rotation(f, 4, "Z")
    rot = lambda p: V((math.cos(f) * p[0] + math.sin(f) * p[2], p[1], -math.sin(f) * p[0] + math.cos(f) * p[2]))
    for o in [o for o in coll.objects if o.name not in old]:
        o.matrix_basis = T @ o.matrix_basis
        if o.get("joint"):
            j = json.loads(o["joint"]); j["pivot"] = [round(c, 5) for c in rot(j["pivot"]) + V((sx * ex, DY, ez))]; j["axis"] = [round(c, 6) for c in rot(j["axis"])]; o["joint"] = json.dumps(j, ensure_ascii=False)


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
def feet(sx):
    """Лапы по бобышкам рамы: верхняя и нижняя передние (2 болта), задняя (3 болта): вид, |x| грани бобышки, z отверстий, высоты."""
    b = [(z, y - DY, r) for z, y, r in FD.ACC_BOSSES[sx]]; return [("up", FD.ACC_X[0], b[0][0], (b[0][1], b[1][1])), ("lo", FD.ACC_X[1], b[2][0], (b[2][1], b[3][1])), ("rear", FD.ACC_X[2], b[4][0], tuple(q[1] for q in b[4:7]))]


PATCH = {"up": 0.088, "lo": 0.088, "rear": 0.061}   # Т13 нахлёст лап на тыльной грани листа
FOOT = {"up": 0.044, "lo": 0.075}; HOLE = 0.026      # длина передних полок от гиба, отверстия от гиба
REAR = {1: (0.018, 0.047), -1: (0.024, 0.097)}      # задняя лапа: отверстия от гиба, ширина полки


def patch_y(sx, kind, ys):
    m = sum(ys) / len(ys)
    return (m - 0.056, m + 0.056) if kind != "rear" else ((1.4505 if sx < 0 else m - 0.0965), m + 0.0965)


def in_patch(sx, u, y):
    """Проходит ли болт хомута (u, y) сквозь нахлёст лапы (тогда гайка — на лапе)."""
    for kind, x, z, ys in feet(sx):
        a, b = patch_y(sx, kind, ys)
        if a < y < b and (u > -PATCH[kind] if kind != "rear" else u < -LEN[sx] + PATCH[kind]):
            return kind
    return None


def weld(q, sx, pts, r=0.0021):
    """Валик углового шва вдоль линии (u, y, w)."""
    H.solid(q.add("hyd_cast"), [S(sx, *p) for p in pts], r, 8)


def leg(q, sx, kind, x, z, ys, hb):
    y0, y1 = patch_y(sx, kind, ys); n = PATCH[kind]; blk = "hyd_cast"; t = T_B; hol = [(u, y) for u, y in hb if in_patch(sx, u, y) == kind]
    if kind != "rear":
        zb = z - HOLE; P = X.path2([(-n, -2 * t), (0.004, -2 * t), loc(sx, x, zb), loc(sx, x, zb + FOOT[kind])], 0.008, 5); L = P[-1][0]; sh = L - FOOT[kind] + HOLE
        cont = X.rpoly([(0, y0), (L, y0), (L, y1), (0, y1)], [0.012, 0.010, 0.017, 0.012], 5); hs = [X.circ(u + n, y, 0.0068, 20) for u, y in hol]; ue = -n
        edge = [(ue - 0.0008, y0 + 0.010, -t - 0.0008), (ue - 0.0008, y1 - 0.010, -t - 0.0008)]; run = (ue + 0.010, -0.002)
    else:
        g, wd = REAR[sx]; zb = z + g; u0 = -LEN[sx]; P = X.path2([(u0 + n, -t), (u0 - 0.002, -t), loc(sx, x + t, zb), loc(sx, x + t, zb - wd)], 0.008, 5); L = P[-1][0]; sh = L - wd + g; m0 = sum(ys) / 3 - 0.0965
        cont = X.rpoly([(0, y0), (n - 0.004, y0), (n + 0.030, m0), (L, m0), (L, y1), (0, y1)] if sx > 0 else [(0, y0), (n - 0.004, y0), (n + 0.030, m0), (L - 0.052, m0), (L, m0 + 0.056), (L, y1), (0, y1)], 0.012, 5)
        if sx > 0:
            cont = X.rpoly([(0, y0), (L, y0), (L, y1), (0, y1)], 0.012, 5)
        hs = [X.circ(u0 + n - u, y, 0.0068, 20) for u, y in hol]; ue = u0 + n; edge = [(ue + 0.0008, y0 + 0.010, -t - 0.0008), (ue + 0.0008, y1 - 0.010, -t - 0.0008)]; run = (u0 + 0.012, ue - 0.010)
    X.bent(q.add(blk), cont, hs + [X.circ(sh, y, 0.0068, 20) for y in ys], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
    weld(q, sx, edge)
    for y, d in ((y0, -1), (y1, 1)):
        weld(q, sx, [(run[0], y + d * 0.0008, -t - 0.0008), (run[1], y + d * 0.0008, -t - 0.0008)])
    if kind == "lo":                                                                                                # Т12 бобышка с двумя резьбами на наружной грани полки (под хомут рис. 421)
        ex, ez = EX_(sx), EZ_(sx); c = S(sx, *(lambda uw: (uw[0], sum(ys) / 2, uw[1]))(loc(sx, x + t - 0.0002, z + 0.024)))
        X.plate(q.add(blk), c, ez, UP, ex, X.rpoly([(-0.0125, -0.025), (0.0125, -0.025), (0.0125, 0.025), (-0.0125, 0.025)], 0.0015, 2), 0.0157, [X.circ(0, s * 0.018, 0.0043, 18) for s in (-1, 1)], r=0.0008)
        for s in (-1, 1):
            H.solid(q.add(blk), [c + ez * (s * 0.0133) + ex * 0.0010 - UP * 0.023, c + ez * (s * 0.0133) + ex * 0.0010 + UP * 0.023], 0.0021, 8)


def nut_w(q, p, a, d=10):
    s, h, b = {10: (0.017, 0.008, 0.0044), 12: (0.019, 0.0100, 0.0052)}[d]; H.hexa(q.add("hyd_zinc"), p, a, s, h, bore=b)


def bracket(coll, M, sx):
    """561-43-8B910 (правый, рис. 414) / 561-43-8B310 (левый, рис. 419): гнутый лист, планки хомутов, языки, лапы, ушки и гайки крышки, справа — плита."""
    pn, fig = (("561-43-8B910", F1) if sx < 0 else ("561-43-8B310", F6)); q = H.Part(coll, M, "bracket", pn, fig); y0, y1 = Y_BR[sx]; f = OUT(sx); blk = "hyd_cast"; Ln = LEN[sx]; t = T_B
    hb = [(u + s * XS, y) for u, _, yy in ACC[sx] for y in yy for s in (-1, 1)]; ue = U_EAR + 0.012
    ears = [c for y in Y_EAR[sx] for c in ((0.0, y + 0.018, 0.006), (ue, y + 0.018, 0.009), (ue, y - 0.018, 0.009), (0.0, y - 0.018, 0.006))]      # (u, y, R) сверху вниз
    if sx > 0:
        P = X.path2([(0.040, 0.0), (-Ln + t, 0.0), (-Ln + t, W_FL[sx])], 0.005, 5); SE = P[-1][0]; c = [(SE, y0, 0.012), (SE, y1, 0.012), (0.040, y1, 0.012)] + [(0.040 - u, y, r) for u, y, r in ears] + [(0.040, y0, 0.012)]
        X.bent(q.add(blk), X.rpoly([p[:2] for p in c], [p[2] for p in c], 4), [X.circ(0.040 - u, y, 0.0068, 20) for u, y in hb] + [X.circ(0.040 - U_EAR, y, 0.0055, 18) for y in Y_EAR[sx]] + [X.circ(SE - W_FL[sx] + 0.016, y, 0.0055, 18) for y in Y_FL[sx]], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0006)
    else:
        us = -0.385; rb = 0.006; P = X.path2([(0.0, y0), (0.0, Y_TOP), (0.300, Y_TOP)], rb, 6); sy = lambda y: y - y0; sw = lambda w: Y_TOP - rb - y0 + rb * math.pi / 2 + (w - rb)
        c = [(0.0, us + 0.0002, 0.0), (sy(y1), us + 0.0002, 0.0), (sy(y1), U_ST, 0.050), (sy(Y_TOP - 0.008), U_ST, 0.0), (sw(0.003), -0.2225, 0.006), (sw(0.0395), -0.3165, 0.020), (sw(0.064), -0.337, 0.020),   # внутренняя кромка — прямая вдоль стенки башни (вид P стр. 165)
             (sw(0.203), -0.337, 0.010), (sw(0.203), -0.099, 0.004), (sw(0.128), -0.095, 0.020), (sw(0.092), -0.080, 0.018), (sw(0.070), -0.052, 0.014), (sw(0.068), -0.018, 0.004), (sw(0.010), -0.018, 0.006), (sy(Y_TOP - 0.022), 0.0, 0.010)]
        c += [(sy(y), u, r) for u, y, r in ears] + [(0.0, 0.0, 0.012)]
        X.bent(q.add(blk), X.rpoly([p[:2] for p in c], [p[2] for p in c], 4), [X.circ(sy(y), u, 0.0068, 20) for u, y in hb if u > us] + [X.circ(sy(y), U_EAR, 0.0055, 18) for y in Y_EAR[sx]] + [X.circ(sw(w), u, 0.0065, 20) for u, w in CUSH]
               + [X.circ(sw(CV_B0 + b * mm), CV_A0 + a * mm, 0.0140, 28) for a, b in LUG], t, P, lambda a, b, v: S(sx, v, b, a), r=0.0006)
        P = X.path2([(us, 0.0), (-Ln + t, 0.0), (-Ln + t, W_FL[sx])], 0.005, 5); SE = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y0), (SE, y0), (SE, y1), (0, y1)], [0.0, 0.012, 0.012, 0.0], 4), [X.circ(us - u, y, 0.0068, 20) for u, y in hb if u < us] + [X.circ(SE - W_FL[sx] + 0.016, y, 0.0055, 18) for y in Y_FL[sx]], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0006)
    for y in Y_EAR[sx]:
        nut_w(q, S(sx, U_EAR, y, W_B + 0.0001), -f)
    for y in Y_FL[sx]:
        nut_w(q, S(sx, -Ln + t - 0.0001, y, 0.016), FW)
    # планки под хомуты: слева одна на оба аккумулятора, справа — своя у каждого; языки под аккумуляторами
    A = ACC[sx]; strips = [((A[0][0] - 0.080, A[1][0] + 0.080), y, [u for u, _, _ in A]) for y in A[0][2]] if sx > 0 else [((u - 0.080, u + 0.080), y, [u]) for u, _, yy in A for y in yy]
    for (ua, ub), y, uu in strips:
        X.plate(q.add(blk), S(sx, 0, 0, -0.0001), FW, UP, f, X.rpoly([(ua, y - 0.019), (ub, y - 0.019), (ub, y + 0.019), (ua, y + 0.019)], 0.004, 3), T_PAD - 0.0004, [X.circ(u + s * XS, y, 0.0068, 20) for u in uu for s in (-1, 1)], r=0.0006)
        for s in (-1, 1):
            weld(q, sx, [(ua + 0.006, y + s * 0.0196, 0.0010), (ub - 0.006, y + s * 0.0196, 0.0010)])
    for (ua, ub), yt, d in ([((-0.329, -0.073), 1.283, 0.030)] if sx > 0 else [((-0.397, -0.259), 1.438, 0.027), ((-0.208, -0.074), 1.399, 0.027)]):
        X.plate(q.add(blk), S(sx, 0, yt - t, 0), FW, f, UP, X.rpoly([(ua, -0.0002), (ub, -0.0002), (ub - 0.010, d), (ua + 0.010, d)], [0.0, 0.0, 0.008, 0.008], 4), t, r=0.0005)
        for y in (yt + 0.0010, yt - t - 0.0010):
            weld(q, sx, [(ua + 0.003, y, 0.0010), (ub - 0.003, y, 0.0010)])
    for kind, x, z, ys in feet(sx):
        leg(q, sx, kind, x, z, ys, hb)
    if sx > 0:                                                                                                          # полосы под хомуты рукавов у верхней кромки
        for u0, u1, ya, yb in ((-0.068, -0.044, 2.133, 2.263), (-0.221, -0.193, 2.141, 2.230)):
            X.plate(q.add(blk), S(sx, 0, 0, -0.0001), FW, UP, f, X.rpoly([(u0, ya), (u1, ya), (u1, yb), (u0, yb)], 0.008, 4), t, [X.circ((u0 + u1) / 2, yb - 0.013, 0.0055, 18)], r=0.0006); nut_w(q, S(sx, (u0 + u1) / 2, yb - 0.013, t - 0.0002), f)
            weld(q, sx, [(u0 - 0.0008, ya + 0.008, 0.0008), (u0 - 0.0008, 2.172, 0.0008)]); weld(q, sx, [(u1 + 0.0008, ya + 0.008, 0.0008), (u1 + 0.0008, 2.172, 0.0008)])
        return q.done()
    for u, y in ((-0.398, 2.005), (-0.048, 1.906)):                                                                      # гайки под хомуты рис. 421
        nut_w(q, S(sx, u, y, -0.0001), f)
    top = Y_TOP + t
    for u, w in CUSH:
        nut_w(q, S(sx, u, top - 0.0001, w), UP)
    for u, w in BLOCK_B:
        H.lathe(q.add(blk), S(sx, u, top - 0.0002, w), UP, H.ring(0.0110, 0, H_POST + 0.0002, 0.0044, 0.0008), 28, True); H.lathe(q.add(blk), S(sx, u, top - 0.0001, w), UP, [(0.0108, 0), (0.0142, 0), (0.0110, 0.0032)], 28, True)
    # косынка под передним краем плиты с гайкой M10; полоса вниз от кромки выреза (назначение — НЕТ ДАННЫХ)
    X.plate(q.add(blk), S(sx, -0.0235, 0, 0), f, UP, FW, X.rpoly([(-0.0002, Y_TOP + 0.0002), (0.052, Y_TOP + 0.0002), (0.052, Y_TOP - 0.005), (0.006, Y_TOP - 0.066), (-0.0002, Y_TOP - 0.066)], [0, 0, 0.002, 0.004, 0], 3), t, r=0.0005); nut_w(q, S(sx, -0.0191, 2.276, 0.0135), FW)
    weld(q, sx, [(-0.0243, Y_TOP - 0.063, 0.0010), (-0.0243, Y_TOP - 0.008, 0.0010)]); weld(q, sx, [(-0.0243, Y_TOP - 0.0008, 0.008), (-0.0243, Y_TOP - 0.0008, 0.050)])
    X.plate(q.add(blk), S(sx, -0.0235, 0, 0), f, UP, FW, X.rpoly([(0.0545, Y_TOP - 0.120), (0.0670, Y_TOP - 0.120), (0.0670, Y_TOP + 0.0002), (0.0545, Y_TOP + 0.0002)], [0.004, 0.004, 0, 0], 3), t, r=0.0005)
    # консоли хомутов: рукава 2 / 3 — полка под 47° к листу, рукав 8 — полка вперёд
    n = V2(C23N); e = V2(C23E); hx = V2(C23H)
    for y in Y_C23:
        k = (-0.241 - hx[0]) / e[0]; B = (hx[0] + e[0] * k, hx[1] + e[1] * k); P = X.path2([(-0.209, t), (-0.241, t), B, (hx[0] - e[0] * 0.013, hx[1] - e[1] * 0.013)], 0.007, 5); L = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y - 0.016), (L, y - 0.016), (L, y + 0.016), (0, y + 0.016)], [0.004, 0.012, 0.012, 0.004], 4), [X.circ(L - 0.013, y, 0.0065, 18)], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
        nut_w(q, S(sx, hx[0] - n[0] * (t - 0.0001), y, hx[1] - n[1] * (t - 0.0001)), -S(sx, n[0], 0, n[1]), 12); weld(q, sx, [(-0.2082, y - 0.013, 0.0010), (-0.2082, y + 0.013, 0.0010)])
        for s in (-1, 1):
            weld(q, sx, [(-0.212, y + s * 0.0168, 0.0010), (-0.232, y + s * 0.0168, 0.0010)])
    wt = C8[1] - RT8
    for y in Y_C8:
        P = X.path2([(-0.027, t), (-0.049, t), (-0.049, wt - t), (-0.014, wt - t)], 0.006, 5); L = P[-1][0]
        X.bent(q.add(blk), X.rpoly([(0, y - 0.0165), (L, y - 0.0165), (L, y + 0.0165), (0, y + 0.0165)], [0.004, 0.012, 0.012, 0.004], 4), [X.circ(L - 0.012, y, 0.0065, 18)], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0005)
        nut_w(q, S(sx, C8B, y, wt - t + 0.0001), -f, 12); weld(q, sx, [(-0.0262, y - 0.013, 0.0010), (-0.0262, y + 0.013, 0.0010)])
        for s in (-1, 1):
            weld(q, sx, [(-0.030, y + s * 0.0173, 0.0010), (-0.041, y + s * 0.0173, 0.0010)])
    return q.done()


def V2(p):
    return (float(p[0]), float(p[1]))


COV = {-1: (((0.0, 0.0), (0.0, 0.1815), (-0.284, 0.1815), (-0.4229, 0.110), (-0.4229, 0.0)), (1.2275, 2.207), (0.064, 0.050)),              # Т23, Т24: сечение снаружи (u, w), высоты, срез наружного нижнего края
       1: (((0.0, 0.0), (0.0, 0.094), (-0.079, 0.164), (-0.273, 0.164), (-0.3598, 0.094), (-0.3598, 0.0)), (1.257, 2.154), None)}


def cover(coll, M, sx):
    """Крышки 561-43-94521 (правая) / 561-43-94421 (левая), рис. 421: гранёный кожух из листа 2,3 мм с донышком; спереди 3 ушка, сзади болты сквозь стенку."""
    pn = "561-43-94521" if sx < 0 else "561-43-94421"; q = H.Part(coll, M, "cover", pn, F9); f = OUT(sx); t = 0.0023; sec, (ya, yb), cham = COV[sx]; blk = "hyd_cast"; w0 = 0.0004
    # линия изнутри: ход спереди назад — толщина влево от хода … наружная сторона сечения справа, поэтому ход сзади вперёд
    out = [(sec[-1][0], w0)] + [p for p in sec[1:-1]][::-1] + [(sec[0][0], w0)]; ins = offset_in(out, t); P = X.path2(ins, 0.006, 4); SE = P[-1][0]
    low = lambda w: ya + (0.0 if not cham else max(0.0, (w - (0.1815 - t - cham[1])) / cham[1]) * cham[0])
    pts = [(p[0], low(p[2])) for p in P]
    if cham:                                                                                                                # точки перелома нижней кромки там, где стенка уходит за начало среза
        wk = 0.1815 - t - cham[1]; add = []
        for a, b in zip(P[:-1], P[1:]):
            if (a[2] - wk) * (b[2] - wk) < 0:
                k = (wk - a[2]) / (b[2] - a[2]); add.append((a[0] + (b[0] - a[0]) * k, ya))
        pts = sorted(pts + add)
    hr = [(P[0][0] + 0.016 - w0, y) for y in Y_FL[sx]]; X.bent(q.add(blk), X.clean(pts + [(SE, yb), (0.0, yb)]), [X.circ(s, y, 0.0055, 18) for s, y in hr], t, P, lambda a, b, v: S(sx, a, v, b), r=0.0004)
    for y in Y_EAR[sx]:
        X.plate(q.add(blk), S(sx, 0, 0, w0), FW, UP, f, X.rpoly([(-0.0022, y - 0.018), (U_EAR + 0.016, y - 0.018), (U_EAR + 0.016, y + 0.018), (-0.0022, y + 0.018)], [0.0, 0.009, 0.009, 0.0], 4), t, [X.circ(U_EAR, y, 0.0055, 18)], r=0.0004)
        weld(q, sx, [(0.0006, y - 0.016, w0 + t + 0.0006), (0.0006, y + 0.016, w0 + t + 0.0006)], 0.0015)
    flo = offset_in(out, 0.0003); wk = 0.1815 - t - (cham[1] if cham else -1.0); fl = []
    for a, b in zip(flo, flo[1:] + flo[:1]):
        if a[1] <= wk:
            fl.append(a)
        if (a[1] - wk) * (b[1] - wk) < 0:
            k = (wk - a[1]) / (b[1] - a[1]); fl.append((a[0] + (b[0] - a[0]) * k, wk))
    X.plate(q.add(blk), S(sx, 0, ya + 0.0003, 0), FW, f, UP, X.ccw(fl), t, r=0.0004)
    if cham:                                                                                                                # скос наружного нижнего края
        ln = math.hypot(*cham); ev = S(sx, 0, cham[0] / ln, cham[1] / ln); nn = S(sx, 0, cham[1] / ln, -cham[0] / ln); kr = (flo[2][0] - flo[1][0]) / (flo[2][1] - flo[1][1]) if abs(flo[2][1] - flo[1][1]) > 1e-6 else 0.0
        ub = flo[1][0] + (wk - flo[1][1]) * kr if sx < 0 else 0.0
        X.plate(q.add(blk), S(sx, 0, ya + 0.0003, wk), FW, ev, nn, [(ub, 0.0), (-0.0004, 0.0), (-0.0004, ln - 0.0004), (flo[2][0], ln - 0.0004)], t, r=0.0004)
    res = [q.done()]
    for y in Y_EAR[sx]:
        res += H.bolt(coll, M, F9, "01010-81020", "01643-31032", 0.010, 0.020, S(sx, U_EAR, y, w0 + t), f)
    for y in Y_FL[sx]:
        res += H.bolt(coll, M, F9, "01010-81020", "01643-31032", 0.010, 0.020, S(sx, sec[-1][0], y, 0.016), -FW)
    return res


def offset_in(poly, d):
    """Ломаная сечения крышки (сзади — наружу — вперёд), сдвинутая внутрь на d; концы остаются на w первой точки."""
    n = len(poly); L = []
    for a, b in zip(poly[:-1], poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy); nx, ny = dy / l, -dx / l; L.append(((a[0] + nx * d, a[1] + ny * d), (dx / l, dy / l)))
    out = [L[0][0]]
    for (p, r), (p2, r2) in zip(L[:-1], L[1:]):
        dt = r[0] * r2[1] - r[1] * r2[0]; k = ((p2[0] - p[0]) * r2[1] - (p2[1] - p[1]) * r2[0]) / dt; out.append((p[0] + r[0] * k, p[1] + r[1] * k))
    p, r = L[-1]; k = (poly[-1][1] - p[1]) / r[1]; out.append((p[0] + r[0] * k, poly[-1][1])); out[0] = (out[0][0], poly[0][1]); return out


# ================================================================ штуцерные блоки
def joint_block(coll, M, fig, pn, P, a, ports, size=0.050, fw=FW):
    """Штуцер 561-43-84450 / 84460: ввёртной конец M24 в крышку (P — торец крышки, a — наружу), кубический корпус, гнёзда ports [(ось, кольцо)]; fw — ось боковой грани куба."""
    q = H.Part(coll, M, "joint", pn, fig); a = V(a); H.boss(q.add("hyd_zinc"), P, a, "07002-62434", 0.032, 14.0); c = V(P) + a * (0.0089 + size / 2); s = size / 2
    e = V(fw).normalized(); f = a.cross(e).normalized(); bm = q.add("hyd_zinc"); X.plate(bm, c - a * s, e, f, a, X.rpoly([(-s, -s), (s, -s), (s, s), (-s, s)], 0.002, 2), size, r=0.0012); cu = []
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
CV_A0, CV_B0, CV_Y = -0.280, 0.044, 2.2905          # Т15 начало осей клапана: a → вперёд, b → наружу, c → вниз (верх клапана)
CV_C = 0.042                                        # середина толщины корпуса (плоскость D-D) под верхом
HP = {"P": (132, 0, 42), "ACC": (132, 65, 84), "PP": (37, 21, 84), "T": (0, 94, 42)}     # Т16 порты: торец бобышки (a, b, c), мм
LUG = [(158, 97), (62.5, 34.5)]                     # ушки под болты M10×70


def cvp(a, b, c):
    return S(-1, CV_A0 + a * mm, CV_Y - c * mm, CV_B0 + b * mm)


CUSH = [(-0.195, 0.181), (-0.191, 0.046), (-0.109, 0.051)]       # подвеска плиты 19 на верхней плите (u, w)
PL19 = [(-0.213, 0.198), (-0.235, 0.177), (-0.222, 0.027), (-0.090, 0.025), (-0.073, 0.041), (-0.099, 0.143), (-0.175, 0.193)]      # контур плиты 19 (рис. 417)
H_POST = 0.031
BLK = dict(u=(-0.188, -0.122), w=(0.0565, 0.1825), y=(Y_TOP + T_B + H_POST - 0.0002, Y_TOP + T_B + H_POST + 0.0418))     # Т18 блок 15
BLOCK_B = [(-0.133, 0.0695), (-0.133, 0.1695), (-0.177, 0.1195)]
# хомуты 22P-62-13540 (рис. 418): полоса 30 × 2,8 с полукруглыми концами и приварным сухарём под болт — длины болтов M12×60 / ×65 сходятся с полной толщиной
TH_CL, W_CL, R_CL3, R_CL8, D23 = 0.0028, 0.030, 0.0165, 0.0195, 0.0277; RT3, RT8 = R_CL3 + TH_CL, R_CL8 + TH_CL
C23E = (0.7317, -0.6816); C23N = (0.6816, 0.7317); C23H = (-0.2555, 0.1130); C23 = (C23H[0] + C23N[0] * RT3, C23H[1] + C23N[1] * RT3); Y_C23 = (1.655, 1.878)     # Т19
C8 = (-0.058, 0.109); C8B = -0.026; Y_C8 = (1.488, 1.875)                                # Т20 рукав 8: ось (u, w), болт u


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
    q, bm = sub("cv_spring4", "hyd_wire"); e, f = H.perp(FW); pts = [cvp(50.5 + 46 * min(1, max(0, (i / 18 - 0.8) / 8.4)), 65, 42) + (e * math.cos(2 * math.pi * i / 18) + f * math.sin(2 * math.pi * i / 18)) * 0.0056 for i in range(18 * 10 + 1)]; H.solid(bm, pts, 0.00095, 8); out.append(q.done(sub=True))
    q, bm = sub("cv_plug_spool", "hyd_zinc"); H.lathe(bm, cvp(0, 65, 42), FW, L([(0, 161), (10.7, 161), (10.7, 166.2), (12.2, 166.2), (12.2, 178.2), (15.5, 178.2), (15.5, 181), (14.8, 182), (0, 182)]), 40, False); H.cut(bm, [_hexcut(cvp(183, 65, 42), -FW, 0.010, 0.006)]); out.append(q.done(sub=True))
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
    for u, _, yy in ACC[sx]:
        for y in yy:
            o, ends = band(coll, M, fig, pn, sx, u, y); out.append(o)
            for p in ends:                                                                                              # там, где болт проходит лапу, гайка — на лапе
                out += H.nut(coll, M, fig, "421-40-12440", "01643-31232", 0.012, p - OUT(sx) * (T_B if in_patch(sx, p.z, y) else 0.0), -OUT(sx), wt=0.0032)
    return out


def mount_bolts(coll, M, sx):
    """Поз. 1, 2 рис. 421: 7 болтов M12×25 на сторону — 3 сзади и 2 + 2 спереди, все в бобышки башни рамы."""
    out = []; ex = EX_(sx)
    for kind, x, z, ys in feet(sx):
        u, w = loc(sx, x + T_B, z)
        for y in ys:
            out += H.bolt(coll, M, F9, "01010-81225", "01643-31232", 0.012, 0.025, S(sx, u, y, w), ex)
    return out


def ports2(coll, M, fig, el, ring, key):
    """Угольник / штуцер с кольцом в гнезде и кольцом в торце: el = (объект, торец, ось), ring = (номер, точка, ось), key = (номер кольца торца, код)."""
    return [el[0], H.boss_ring(coll, M, fig, *ring), H.orfs_ring(coll, M, fig, key[0], el[1], el[2], key[1])]


def build_accum_R(coll, M):
    """Правая сторона: H3530-011001 / 002 / 003 / 004 / 005 (трубка 1, рукава 2, 3, 8) и крепёж 011009. Рукава 13…16 идут к другим узлам — с их прокладкой."""
    H.mats(M); sx = -1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx); bk = -FW
    for i, (u, yo, _) in enumerate(ACC[sx]):
        out += accumulator(coll, M, F2, S(sx, u, yo, W_A), UP, sx, "acc_piston_R%d" % (i + 1))
    out += bands(coll, M, sx, F3, "561-43-57970", F3) + mount_bolts(coll, M, sx) + cover(coll, M, sx)
    # штуцеры снизу (рис. 416, 418): задний повёрнут на 30°, угольник 14 — назад и наружу; передний — вдоль листа: угольник 8 вперёд, 11 — назад и вверх
    P1, P2 = (S(sx, u, yo, W_A) for u, yo, _ in ACC[sx]); d14 = bk * math.cos(math.radians(30)) + f * math.sin(math.radians(30)); R24, R18 = "07002-62434", "07002-61823"
    o, c1, s = joint_block(coll, M, F3, "561-43-84450", P1, Dn, [(d14, R24), (Dn, R18)], fw=d14); out += [o, H.boss_ring(coll, M, F3, R24, P1, Dn)]
    o, c2, s = joint_block(coll, M, F3, "561-43-84460", P2, Dn, [(FW, R18), (bk, R18), (Dn, R18)]); out += [o, H.boss_ring(coll, M, F3, R24, P2, Dn)]
    E14 = H.elbow(coll, M, F3, "02782-10522", c1 + d14 * s, d14, Dn, 5, R24); out += ports2(coll, M, F3, E14, (R24, c1 + d14 * s, d14), ("02896-61015", 5))
    E8 = H.elbow(coll, M, F3, "02782-10313", c2 + FW * s, FW, Dn, 3, R18); out += ports2(coll, M, F3, E8, (R18, c2 + FW * s, FW), ("02896-61009", 3))
    E11 = H.elbow(coll, M, F3, "02782-10314", c2 + bk * s, bk, UP * 0.927 + f * 0.375, 3, R18, H=0.053); out += ports2(coll, M, F3, E11, (R18, c2 + bk * s, bk), ("02896-61009", 3))
    N = []
    for c in (c1, c2):
        o, e = check_valve(coll, M, F3, c + Dn * s, Dn); out += o + [H.orfs_ring(coll, M, F3, "02896-61009", e, Dn, 3)]; N.append(e)
    # трубка 1 (561-43-94560): от обратного клапана заднего аккумулятора к угольнику 8 переднего, низ y 1,251; рукав 3 приходит в обратный клапан переднего
    q = H.Part(coll, M, "tube", "561-43-94560", F5); ends = (N[0], E8[1]); [H.swivel(q.add("hyd_zinc"), e, Dn, 3) for e in ends]; yb = 1.251; T1 = [N[0] + Dn * 0.0003, V((N[0].x, yb, N[0].z)), V((E8[1].x, yb, E8[1].z)), E8[1] + Dn * 0.0003]
    H.pipe(q.add("hyd_tube"), H.polyline(T1, 0.024, 8), 0.0060, 0.0042); out.append(q.done())
    out += valve_group(coll, M) + block_group(coll, M)                                                                   # плита 19 на трёх амортизаторах под верхней плитой, клапан снизу; блок 15 сверху
    out += hoses_R(coll, M, dict(E14=E14[1:], E8=E8[1:], E11=E11[1:], N=N, T1=T1, c=(c1, c2), d14=d14))
    place(coll, old, sx); return out


def valve_group(coll, M):
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); out = []; yp = CV_Y + 0.0001; tp = 0.0045; lg = [cvp(a, b, 0) for a, b in LUG]
    pl = X.rpoly(PL19, 0.010, 4); q = H.Part(coll, M, "bracket", "561-43-8A240", F3)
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
    o, E7, a7 = H.elbow(coll, M, F4, "02783-10315", cvp(*HP["ACC"]), Dn, f * 0.50 - FW * 0.87, 3, "07002-62034", 45.0); out += [o, H.boss_ring(coll, M, F4, "07002-62034", cvp(*HP["ACC"]), Dn), H.orfs_ring(coll, M, F4, "02896-61009", E7, a7, 3)]
    o, E8, a8 = H.elbow(coll, M, F4, "11Y-62-12510", cvp(*HP["PP"]), Dn, f * 0.64 + FW * 0.77, 3, "07002-61423", 45.0); out += [o, H.boss_ring(coll, M, F4, "07002-61423", cvp(*HP["PP"]), Dn), H.orfs_ring(coll, M, F4, "02896-61009", E8, a8, 3)]
    bk = -FW; o, E20, a20 = H.union(coll, M, F4, "02781-00516", cvp(*HP["T"]), bk, 5, "07002-62034"); out += [o, H.boss_ring(coll, M, F4, "07002-62034", cvp(*HP["T"]), bk), H.orfs_ring(coll, M, F4, "02896-61015", E20, bk, 5)]
    valve_group.ports = dict(ACC=(E7, a7), PP=(E8, a8), T=(E20, bk), P=(E12, a12))
    return out


def block_group(coll, M):
    """Блок 15 (561-43-84530) на трёх стойках верхней плиты: два порта вперёд (угольники 4, 26), два назад (штуцеры 23), пробка 18 снаружи, угольник 29 внутрь."""
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); bk = -FW; out = []; (u0, u1), (w0, w1), (y0, y1) = BLK["u"], BLK["w"], BLK["y"]; ym = (y0 + y1) / 2; bm = bmesh.new(); R20 = "07002-62034"
    X.plate(bm, V((0, y0, 0)), FW, f, UP, X.rpoly([(u0, w0), (u1, w0), (u1, w1), (u0, w1)], 0.002, 2), y1 - y0, r=0.0010); wp = (w0 + 0.038, w1 - 0.037); um = (u0 + u1) / 2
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


def block_clamp(coll, M, fig, pn, c, t, n, e, offs, R, end, bolt):
    """Половина хомута 22P-62-13540 (рис. 418): полоса с полукруглыми концами вокруг втулок и приварной сухарь с отверстием под болт. Одна втулка — второй конец плоский."""
    c, t, n, e = V(c), V(t).normalized(), V(n).normalized(), V(e).normalized(); g = 0.0004; w = W_CL; q = H.Part(coll, M, "clamp", pn, fig); two = len(offs) > 1; a0 = offs[0] - R
    pts = [(a0, g), (a0, R), (offs[-1] + R, R), (offs[-1] + R, g)] if two else [(a0, g), (a0, R), (end, R)]; P = X.path2(pts, [R - g - 1e-5] * (2 if two else 1), 10); S0 = P[-1][0]
    i = next(i for i in range(len(P) - 1) if P[i][1] - 1e-6 <= bolt <= P[i + 1][1] + 1e-6 and abs(P[i][2] - R) < 1e-6 and abs(P[i + 1][2] - R) < 1e-6); sb = P[i][0] + bolt - P[i][1]
    X.bent(q.add("hyd_zinc"), X.rpoly([(0, -w / 2), (S0, -w / 2), (S0, w / 2), (0, w / 2)], [0.0, 0.0 if two else 0.004, 0.0 if two else 0.004, 0.0], 3), [X.circ(sb, 0.0, 0.0065, 20)], TH_CL, P, lambda a, b, v: c + e * a + n * b + t * v, r=0.0006)
    ha, hb = (bolt - (offs[-1] - R - 0.0008), bolt + (offs[-1] - R - 0.0008)) if two else (offs[0] + R + 0.0020, end - 0.0006)
    X.plate(q.add("hyd_zinc"), c + n * g, e, t, n, X.rpoly([(ha, -w / 2 + 0.002), (hb, -w / 2 + 0.002), (hb, w / 2 - 0.002), (ha, w / 2 - 0.002)], 0.0012, 2), R - g + 0.0002, [X.circ(bolt, 0.0, 0.0065, 20)], r=0.0006)
    return q.done()


def obstacles(J, sheet=True, extra=(), caps=()):
    """Поле расстояний соседей рукавов справа (местные оси): аккумуляторы с хомутами, штуцеры, трубка 1, лист, плита, консоли, крышка, уложенные рукава."""
    import numpy as np
    A = ACC[-1]; N = J["N"]; ar = lambda p: np.array(p[:]); d14 = ar(J["d14"]); cu = [(ar(J["c"][0]), d14), (ar(J["c"][1]), np.array([0.0, 0.0, 1.0]))]; Dn = V((0, -1, 0))
    seg = [(a, b, 0.0062) for a, b in zip(J["T1"][:-1], J["T1"][1:])] + [(n + V((0, 0.036, 0)), n - V((0, 0.020, 0)), 0.0135) for n in N] + [(J["E8"][0] + V((0, 0.030, 0)), J["E8"][0] - V((0, 0.020, 0)), 0.0125)]
    for k, r in (("E14", 0.0165), ("E11", 0.0115), ("E8", 0.0115)):                                                      # колена угольников: от куба до оси выхода и к торцу
        P, a = J[k]; c = J["c"][0 if k == "E14" else 1]; o = P - a * ((P - c).dot(a)); seg += [(c, o, r), (o, P, r)]
    seg += list(caps)
    def box(P, lo, hi):
        lo, hi = np.array(lo), np.array(hi); q = np.abs(P - (lo + hi) / 2) - (hi - lo) / 2; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
    B = [((-0.0535, y - 0.0165, 0.0), (-0.049, y + 0.0165, C8[1] - RT8)) for y in Y_C8] + [((-0.0535, y - 0.0165, C8[1] - RT8 - T_B), (-0.014, y + 0.0165, C8[1] - RT8)) for y in Y_C8] + [((-0.2455, y - 0.016, 0.0), (-0.241, y + 0.016, 0.0995)) for y in Y_C23]
    B += [((-0.337, Y_TOP, 0.0), (-0.099, Y_TOP + T_B, 0.203)), ((-0.337, Y_TOP, 0.0), (-0.018, Y_TOP + T_B, 0.069)), ((CV_A0, CV_Y - 0.084, CV_B0), (CV_A0 + 0.179, CV_Y, CV_B0 + 0.116))] + list(extra)
    B = [((lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2])) for lo, hi in B]
    ya = COV[-1][1][0] + 0.0026; yb = COV[-1][1][1]; cw = 0.1815 - 0.0023
    def phi(Q):
        x, y, u = Q[:, 0], Q[:, 1], Q[:, 2]; w = -x; d = np.full(len(Q), 9.0); L = np.stack([u, y, w], 1)
        for ua, yo, yy in A:
            r = np.hypot(w - W_A, u - ua); d = np.minimum(d, np.maximum(r - R_A, np.maximum(yo - y, y - yo - L_A))); d = np.minimum(d, np.maximum(np.maximum(r - 0.021, y - yo - L_A - 0.020), yo + L_A - y))
            for b in yy:
                h = np.abs(y - b) - 0.0205; d = np.minimum(d, np.maximum(r - R_A - 0.0032, h))
                for s in (-1, 1):
                    d = np.minimum(d, np.maximum(np.maximum(np.abs(u - ua - s * XS) - 0.0098, w - 0.0695), h + 0.0105))
        for c, e in cu:
            q = Q - c; g = np.array([e[2], 0.0, -e[0]]); d = np.minimum(d, np.max(np.stack([np.abs(q @ e), np.abs(q[:, 1]), np.abs(q @ g)], 1), 1) - 0.0252)
        for lo, hi in B:
            d = np.minimum(d, box(L, lo, hi))
        if sheet:
            d = np.minimum(d, np.where(y < Y_TOP, w + 0.02 * 0, 9.0))                                                    # наружная грань листа
        # крышка: наружная стенка, скошенная задняя грань, перед, зад, донышко и срез нижнего края; выше кромки — расстояние до неё
        k = math.hypot(0.1389, 0.0715); in_ = np.minimum.reduce([cw - w, ((cw - w) * 0.1389 + (u + 0.284) * 0.0715) / k, -0.0023 - u, u + 0.4206, y - ya, ((y - ya) * 0.050 - (w - (cw - 0.050)) * 0.064) / math.hypot(0.050, 0.064)])
        d = np.minimum(d, np.where(y <= yb, in_, np.hypot(np.maximum(in_, 0.0), y - yb)))
        for a, b, r in seg:
            a, b = ar(a), ar(b); e = b - a; t = np.clip(((Q - a) @ e) / max(e @ e, 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(Q - a - t[:, None] * e, axis=1) - r)
        return d
    return phi


def tang(pts, c):
    i = min(range(1, len(pts) - 1), key=lambda j: (pts[j] - c).length); t = (pts[i + 1] - pts[i - 1]).normalized(); return t if t.y > 0 else -t


def as_caps(pts, r, k=3):
    return [(pts[i], pts[min(i + k, len(pts) - 1)], r) for i in range(0, len(pts) - 1, k)]


L_R2 = 0.757                                        # рукав 2: по виду P стр. 165 прямой, 750…760 мм; каталог 02767-00308 — 800 мм. ОТКЛОНЕНИЕ −43 мм: при 800 лишняя длина даёт петлю R ≈ 40 мм


def hoses_R(coll, M, J):
    """Рукава рис. 418: 2 (PP — угольник 11), 3 (ACC — обратный клапан переднего аккумулятора), 8 (блок — угольник 14) с хомутами 4–7, 9–12."""
    sx = -1; f = OUT(sx); Dn = V((0, -1, 0)); out = []; V7 = valve_group.ports; B7 = block_group.ports; key = "v16"
    u, w = C23; eS = S(sx, C23E[0], 0, C23E[1]); nS = S(sx, C23N[0], 0, C23N[1]); p3 = [S(sx, u, y, w) - eS * D23 for y in Y_C23]; p2 = [S(sx, u, y, w) + eS * D23 for y in Y_C23]
    cl3 = [(p3[i], p2[i], RT3) for i in range(2)]
    P, ap = V7["PP"]; A = H.End(*J["E11"]); B = H.End(P, ap, 45, f * 0.23 - UP * 0.955 - FW * 0.145)                                                     # 2: прямой — угольник 11, 45° — PP клапана
    o, c2h, _ = H.hose(coll, M, F5, "02767-00308", "acc_R2", A, B, 3, L_R2, fr(A, B, 3, L_R2, p2, UP, 1.03, 1.0), via=p2, phi=obstacles(J), phi_key=key, taut=True); out += o
    P, ap = V7["ACC"]; B = H.End(P, ap); A = H.End(J["N"][1], Dn, 90, -FW * 0.853 + f * 0.523)                             # 3: прямой — ACC клапана, 90° — обратный клапан переднего снизу
    o, c3h, _ = H.hose(coll, M, F5, "02766-00311", "acc_R3", B, A, 3, 1.100, fr(B, A, 3, 1.100, p3[::-1], Dn, 1.07), via=p3[::-1] + [p3[0] - UP * 0.20], phi=obstacles(J, caps=as_caps(c2h, 0.009)), phi_key=key, taut=True); out += o
    for i, y in enumerate(Y_C23):                                                                                           # 4–7: хомут на два рукава, болт M12×60 между ними
        c = S(sx, u, y, w)
        for g in (1, -1):
            out.append(block_clamp(coll, M, F5, "22P-62-13540", c, UP, nS * g, eS, (-D23, D23), R_CL3, None, 0.0))
        for p, h in ((p3[i], c3h), (p2[i], c2h)):
            out.append(H.cushion(coll, M, F5, "07095-10318", p, UP, 0.018, W_CL, R_CL3 - 0.009 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81260", "01643-31232", 0.012, 0.060, c + nS * RT3, nS)
    A = H.End(*B7["E4"]); E, a14 = J["E14"]; B = H.End(E, a14, 90, FW * 0.996 + f * 0.087); p8 = [S(sx, C8[0], y, C8[1]) for y in Y_C8]          # 8
    o, c8h, _ = H.hose(coll, M, F5, "02766-00513", "acc_R8", A, B, 5, 1.300, fr(A, B, 5, 1.300, p8[::-1], Dn, 1.008), via=p8[::-1] + [S(sx, -0.120, 1.345, 0.135)], phi=obstacles(J, caps=as_caps(c2h, 0.009) + as_caps(c3h, 0.009) + cl3), phi_key=key, taut=True); out += o
    for y, c in zip(Y_C8, p8):                                                                                              # 9–12: хомут с одной втулкой, болт M12×65 впереди рукава
        for g in (1, -1):
            out.append(block_clamp(coll, M, F5, "22P-62-13540", c, UP, f * g, FW, (0.0,), R_CL8, 0.044, C8B - C8[0]))
        out.append(H.cushion(coll, M, F5, "07095-10524", c, UP, 0.024, W_CL, R_CL8 - 0.012 - 0.0001))
        out += H.bolt(coll, M, F5, "01010-81265", "01643-31232", 0.012, 0.065, S(sx, C8B, y, C8[1] + RT8), f)
    return out


def fr(A, B, code, L, pts, d=None, tight=1.03, mid=1.0):
    """Доли длины рукава для хомутов: между хомутами рукав прямой, от конца A до первого хомута — запас tight, остальная длина — в петле у конца B."""
    a, _ = A.start(code); q = [a] + [V(p) for p in pts]; Lf = L - A.len(code) - B.len(code); s = 0.0; out = []
    for i, p in enumerate(pts):
        s += (q[i + 1] - q[i]).length * (tight if i == 0 else mid); out.append((s / Lf, V(p), d))
    return out


def build_accum_L(coll, M):
    """Левая сторона: H3530-011006 / 007 / 008 и крепёж 011009 (без рукавов 19, 20 к тормозному клапану кабины)."""
    H.mats(M); sx = 1; old = {o.name for o in coll.objects}; out = [bracket(coll, M, sx)]; Dn = V((0, -1, 0)); f = OUT(sx); R24, R18 = "07002-62434", "07002-61823"
    for i, (u, yo, _) in enumerate(ACC[sx]):
        out += accumulator(coll, M, F7, S(sx, u, yo, W_A), Dn, sx, "acc_piston_L%d" % (i + 1))
    out += bands(coll, M, sx, F8, "56D-43-57970", F8) + mount_bolts(coll, M, sx) + cover(coll, M, sx); N = []
    for (u, yo, _), an in zip(ACC[sx], (36.0, 90.0)):                                                                      # рис. 420: угольник заднего — вперёд и наружу (36° к листу), переднего — наружу
        P = S(sx, u, yo, W_A); d = FW * math.cos(math.radians(an)) + f * math.sin(math.radians(an))
        o, c, s = joint_block(coll, M, F8, "561-43-84450", P, UP, [(d, R24), (UP, R18)], fw=d); out += [o, H.boss_ring(coll, M, F8, R24, P, UP)]
        out += ports2(coll, M, F8, H.elbow(coll, M, F8, "02782-10628", c + d * s, d, UP, 6, R24), (R24, c + d * s, d), ("02896-61018", 6))
        o, e = check_valve(coll, M, F8, c + UP * s, UP, "415-62-11560"); out += o + [H.orfs_ring(coll, M, F8, "02896-61009", e, UP, 3)]; N.append(e)
    # трубка 11 (561-43-94440, рис. 420): тройник в 102 мм над передним клапаном, ветвь назад к заднему, выход ORFS 04 вверх с наклоном 14° наружу
    q = H.Part(coll, M, "tube", "561-43-94440", F8); [H.swivel(q.add("hyd_zinc"), e, UP, 3) for e in N]; bk = -FW; b0 = N[1] + UP * 0.102; h = 0.018; bm = q.add("hyd_zinc")
    X.plate(bm, b0 - UP * h, FW, V((-1, 0, 0)), UP, X.rpoly([(-h, -h), (h, -h), (h, h), (-h, h)], 0.002, 2), 2 * h, r=0.001); H.cut(bm, [H.cyl(b0 - UP * (h + 0.001), UP, 0.0042, 2 * h + 0.002, 20), H.cyl(b0 + UP * 0.0004, bk, 0.0041, h + 0.001, 20)])
    H.pipe(q.add("hyd_tube"), [N[1] + UP * 0.0003, b0 - UP * (h - 0.0001)], 0.0060, 0.0042)
    H.pipe(q.add("hyd_tube"), H.polyline([b0 + UP * 0.0004 + bk * (h - 0.0001), V((N[0].x, b0.y + 0.0004, N[0].z)), N[0] + UP * 0.0003], 0.024, 8), 0.0060, 0.0042)
    k = b0 + UP * 0.070; tl = (UP * 0.97 + f * 0.243).normalized(); top = k + tl * 0.086
    H.pipe(q.add("hyd_tube"), H.polyline([b0 + UP * (h - 0.0001), k, top - tl * 0.012], 0.030, 6), 0.0080, 0.0055); H.hexa(q.add("hyd_zinc"), top - tl * 0.0225, tl, 0.024, 0.0096, bore=0.0079); H.orfs_face(q.add("hyd_zinc"), top, tl, 4, 0.0)
    for p, a in ((b0 - UP * h, Dn), (b0 + bk * h, bk)):                                                                       # валики пайки трубок в блоке
        H.lathe(q.add("hyd_zinc"), p, a, [(0.0059, -0.0002), (0.0092, -0.0002), (0.0059, 0.0030)], 24, True)
    H.lathe(q.add("hyd_zinc"), b0 + UP * h, UP, [(0.0079, -0.0002), (0.0115, -0.0002), (0.0079, 0.0033)], 24, True); out.append(q.done())
    out.append(H.orfs_ring(coll, M, F8, "02896-61012", top, tl, 4))
    place(coll, old, sx); return out
