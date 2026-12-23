"""Топливные блоки SAA12V140E-3 (HD785-7): R.H. — A4110-007001 (рис. 90), L.H. — A4110-007002 (рис. 93).
Источники, числа и точность — docs/measure/fuel_block_A4110.md. Оси двигателя, мм: x назад, y вверх, z вбок (правый ряд −z).

R.H.: соединитель 6219-71-5580 — корпус с плитой 10 мм на 3 болтах 01011-81070 / 81065 (170 / 165 мм) через втулки 178-03-11610 (130 мм) к
стенке блока |z| 252 (hd785_block.Z_RH): стоит снаружи соединителя масла 6219-51-5110. Место — рис. 90 (масштаб 0,714) и вид справа (мануал PDF 328).
L.H.: кронштейн-поддон 6219-71-5520 на трёх нижних бобышках блока (x −292, −110, −62; y −180; |z| 233,5) болтами 01010-81040; проставки
6151-51-8490 — на двух задних, на передней вместо проставки — бобышка кронштейна датчика 6219-81-5921 (hd785_eng_oilside).
Концы трубок — hd785_fuelpump.pump_eyes; проставка 24 — на переднем наружном винте обоих насосов, за ней ухо трубки 15 R.H. / 16 L.H.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_sdf as SD  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG = {-1: "A4110-007001", 1: "A4110-007002"}
RHO_ST, RHO_CI, RHO_RB = 7850.0, 7200.0, 1200.0
Z_R, Z_BOSS = HB.Z_RH * 1e3, 233.5                          # стенка R.H. (hd785_block.Z_RH) и нижние бобышки L.H. (RAIL_BOSS)
COLLAR = (11.0, 5.5, 130.0)                         # втулка 178-03-11610: 165 = 130 + 10 + 2 + 23
SPACER = 13.0                                       # проставка 6151-51-8490: 40 = 13 + 8 + 2 + 17
TUBE_R, TUBE_RI = 5.0, 3.5                          # трубка Ø10 × 1,5 — ОЦЕНКА
HOSE_R, HOSE_RI = 8.0, 4.5                          # рукав 6219-71-5561 Ø16 — ОЦЕНКА
RB = (0.020, 0.055)                                 # радиусы гиба трубки и рукава, м
EYE_RO, EYE_T = 11.0, 13.0                          # ухо банджо (hd785_fuelpump.EYE_T)
HOSE_NUT = (24.0, 9.6)                              # накидная гайка шланга 29: S 24
DP = EYE_T / 2 + 1.5                                # центр уха над площадкой порта
# ---------------- R.H.: плита |z| 382…392, корпус 392…445 ----------------
RP = (Z_R + COLLAR[2], Z_R + COLLAR[2] + 10.0)
R_PLATE = [(154, -135), (140, -149), (-104, -149), (-113, -140), (-126, -112), (-137, -92), (-137, -60), (-92, -24), (141, -24), (154, -37)]
R_BOLTS = [(133.0, -47.0, 170.0), (133.0, -135.0, 165.0), (-89.0, -134.0, 165.0)]     # третье отверстие закрыто корпусом на рис. 90 — ОЦЕНКА
R_B19 = (-118.0, -72.0)                             # резьба M10 болта 20 кронштейна 19 в плите
R_BODY = [(109, -101), (109, -28), (-9, -28), (-75, -65), (-75, -101)]; RZ = (RP[1], RP[1] + 53.0)
R_TAB = ((-50.0, 9.0), (-36.0, -24.0), (320.0, RP[0] + 1.0)); R_TABH = [(-1.0, 336.0), (-35.0, 336.0)]      # ушко за плитой: резьба M10, занято переднее
ZG = {-1: RZ[1] - 29.0}                             # продольный канал и порты верха по |z|
R_UNIONS = [("02781-00516", 88.0, -57.0), ("02781-00420", 47.0, -57.0), ("02781-00420", 5.0, -57.0), ("02781-0031D", -35.0, -83.0)]
R_TOP = {"27": 89.0, "10": 48.0, "14": 7.0}; R_END15 = -83.0
# ---------------- L.H.: фланец |z| 246,5…254,5, поддон y −128…−120, корпус |z| 360…408 ----------------
LF = (Z_BOSS + SPACER, Z_BOSS + SPACER + 8.0); LT = (-128.0, -120.0)
L_BOLTS = [(-292.0, -180.0), (-110.0, -180.0), (-62.0, -180.0)]
L_TRAY = [(-276, LF[0]), (-45, LF[0]), (-45, 403), (-241, 403), (-274, 374)]; L_TBOLTS = [(-149.0, 384.0), (-104.0, 384.0), (-59.0, 384.0)]
L_FOOT20, L_H14 = (-240.0, 361.0), (-174.0, 337.0)  # болт 27 кронштейна 20; болт 12 с проставкой 14
L_BODY = [(-26, -120), (-26, -42), (-140, -42), (-200, -77), (-200, -120)]; LZ = (360.0, 408.0); ZG[1] = LZ[1] - 29.0
L_UNIONS = [("02781-00420", -126.0, -76.0), ("02781-00420", -47.0, -76.0), ("02781-0031D", -166.0, -101.0)]
L_TOP = {"15": -128.0, "11": -48.0}; L_END16 = -98.0
UNION_OR = {"02781-00516": "07002-62034", "02781-00420": "07002-61823", "02781-0031D": "07002-61423", "02781-00422": "07002-62034"}
PORT_R = {"02781-00516": (11.0, 8.0), "02781-00420": (10.0, 7.0), "02781-0031D": (8.5, 6.0), "02781-00422": (10.0, 7.0)}     # (R резьбы, R канала) — ОЦЕНКА
BANJO_R = (7.0, 4.0)                                # порт болта-штуцера 07206-31014 (M14)
GAL_R = 5.0
# ---------------- хомуты ----------------
C16 = {"x": -140.0, "y": -31.0, "z": 404.0}         # R.H. пара 16 на кронштейне 19: трубки 14 / 15 одна над другой, болт 17 вдоль z
C21 = {"x": -240.0, "y": -40.0, "z": 380.0}         # L.H. пара 21 на стойке кронштейна 20: трубки 15 / 16, болт 18
DY = 14.0                                           # полушаг трубок в паре 16 / 21
C11 = {"x": -35.0, "bz": 336.0, "y": -24.0, "tz": 323.5}      # R.H. пара 11 на ушке: трубка 10
C29 = {"x": -174.0, "bz": 337.0, "y": -48.0, "tz": 324.5}     # L.H. пара 29 на проставке 14: трубка 11
T16, T11 = 8.0, 8.0


def _box(P, lo, hi, r=2.0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return SD.box(P, (lo + hi) / 2, (hi - lo) / 2, r)


def _cyl(P, c, a, r, t0, t1):
    """Цилиндр радиуса r вдоль единичной оси a от c + a·t0 до c + a·t1."""
    c, a = np.asarray(c, float), np.asarray(a, float); d = P - c; t = d @ a
    return np.maximum(np.linalg.norm(d - np.outer(t, a), axis=1) - r, np.maximum(t0 - t, t - t1))


def block_holes():
    """Резьба M10 болтов 7 / 8 в стенке R.H.: (точка, ось внутрь, r, глубина), м. L.H. — в бобышках RAIL_BOSS блока (M10 × 22 уже есть)."""
    from mathutils import Vector
    return [(Vector((x / 1e3, y / 1e3, -Z_R / 1e3)), Vector((0, 0, 1)), 0.00425, 0.032) for x, y, L in R_BOLTS]


def block_pads():
    """Бобышки под втулки 6 до |z| 232: (x, y, r, |z|) м. Точка (−89; −134) — на перемычке."""
    return [(x / 1e3, y / 1e3, 0.013, Z_R / 1e3) for x, y, L in R_BOLTS[:2]]


def cyl_block_holes_new():
    """Прежние отверстия кронштейнов 19 и 30 в блоке не нужны: 19 стоит на плите соединителя, 30 — на кронштейне 20 (рис. 90, 93)."""
    return []


def body_f(P, s):
    """Соединитель: корпус со скошенным верхом спереди, продольный канал, порты; R.H. — с плитой и ушком."""
    x, y, z = P[:, 0], P[:, 1], np.abs(P[:, 2]); Q = np.c_[P[:, :2]]; out = np.array([0.0, 0.0, s]); X = np.array([1.0, 0, 0]); Y = np.array([0, 1.0, 0])
    B, bz, U, top, y_end = (R_BODY, RZ, R_UNIONS, R_TOP, R_END15) if s < 0 else (L_BODY, LZ, L_UNIONS, L_TOP, L_END16)
    xf, xr = min(q[0] for q in B), max(q[0] for q in B); yt = max(q[1] for q in B); zg = s * ZG[s]
    d = SD.extrude(SD.poly2d(Q, B), z, bz[0] - (6.0 if s < 0 else 0.0), bz[1], 2.5); cut = []
    if s < 0:
        d = SD.smin(d, SD.extrude(SD.poly2d(Q, R_PLATE), z, *RP, 1.5), 4.0)
        tb = _box(np.c_[x, y, z], *zip(*R_TAB), 1.5); d = SD.smin(d, tb, 3.0)
        cut += [_cyl(P, (bx, by, s * RP[0]), out, 5.6, -5.0, 9.0 + 6.0) for bx, by, L in R_BOLTS] + [_cyl(P, (*R_B19, s * RP[0]), out, 4.25, -5.0, 15.0)]
        cut += [_cyl(P, (hx, R_TAB[1][0], s * hz), Y, 4.25, -5.0, 20.0) for hx, hz in R_TABH]
        cut.append(_cyl(P, (xr, y_end + 1.0, zg), X, 5.0, -6.0, 2.0))                         # глухое отверстие заднего торца (рис. 90), назначение НЕТ ДАННЫХ
    else:
        cut += [_cyl(P, (bx, LT[1], s * bz_), Y, 4.25, -2.0, 18.0) for bx, bz_ in L_TBOLTS]
    gy = U[0][2]; link = U[-1]                                                                # канал — на высоте ряда штуцеров; штуцер 25 и передний порт — через сверление
    cut += [_cyl(P, (0, gy, zg), X, GAL_R, xf + 8.0, xr - 8.0), _cyl(P, (link[1], link[2], zg), Y, 4.0, -4.0, gy - link[2])]
    for pn, px, py in U:
        rt, rc = PORT_R[pn]; c = np.array([px, py, s * bz[1]]); cut += [_cyl(P, c, -out, rt, -1.0, 14.5), _cyl(P, c, -out, rt + 2.6, -1.0, 2.2), _cyl(P, c, -out, rc, 0.0, bz[1] - ZG[s] + 4.0)]
    for k, px in top.items():
        c = np.array([px, yt, zg])
        if k == "27":
            rt, rc = PORT_R["02781-00422"]; cut += [_cyl(P, c, -Y, rt, -1.0, 14.5), _cyl(P, c, -Y, rt + 2.6, -1.0, 2.2), _cyl(P, c, -Y, rc, 0.0, yt - gy)]
        else:
            cut += [_cyl(P, c, -Y, BANJO_R[0], -1.0, 16.0), _cyl(P, c, -Y, BANJO_R[1], 0.0, yt - gy)]
    c = np.array([xf, y_end, zg]); cut += [_cyl(P, c, X, BANJO_R[0], -1.0, 16.0), _cyl(P, c, X, BANJO_R[1], 0.0, link[1] - xf + 3.0)]
    return np.maximum(d, -np.min(cut, 0))


class _Tools:
    """Общие построители деталей узла: точки — мм двигателя."""

    def __init__(self, coll, M):
        import bmesh
        from mathutils import Vector
        import hd785_fastener as FST
        import hd785_frame as HF
        import hd785_fuelpump_in as HPI
        self.c, self.M, self.bm, self.V_, self.F, self.HF, self.HPI = coll, M, bmesh, Vector, FST, HF, HPI
        self.E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T

    def V(self, p):
        return self.V_(tuple(float(q) / 1e3 for q in p))

    def A(self, a):
        return self.V_(tuple(float(q) for q in a))

    def B(self, p):
        return self.HF._bl(self.V(p))

    def D(self, a):
        return self.HF._bl(self.A(a)).normalized()

    def ob(self, tag, pn, bm, mat="steel", rho=RHO_ST):
        return self.HPI._obj(self.c, self.M, "fb_" + tag, pn, bm, mat, rho)

    def sdf(self, lo, hi, step, fn):
        G = SD.Grid((0.0, 0.0, 0.0), self.E, (np.array(lo, float) - 3.0371) / 1e3, (np.array(hi, float) + 3.0) / 1e3, step / 1e3)
        return G.mesh_fn(fn, 1e3)

    def rev(self, bm, c, a, prof, seg=32):
        self.HPI._rev(bm, self.B(c), self.D(a), prof, seg, True)

    def tube(self, tag, pn, c, a, ri, ro, h):
        bm = self.bm.new(); self.rev(bm, c, a, [(ri, 0.0), (ro, 0.0), (ro, h), (ri, h)], 40); return self.ob(tag, pn, bm)

    def bolt(self, tag, pn, p, a, d, L, w=None):
        """Болт под головкой в p, ось a наружу; w — номер шайбы (под головкой, толщина 2 / 1,6)."""
        p, a = np.asarray(p, float), np.asarray(a, float); t = 0.0
        if w:
            t = 2.0 if d > 9 else 1.6; bm = self.bm.new(); self.F.ring_washer(bm, self.V(p), self.A(a), (d / 2 + 0.5) / 1e3, d / 1e3, t / 1e3, conv=self.HF._bl); self.ob(tag + "_washer", w, bm, "zinc")
        bm = self.bm.new(); self.F.bolt(bm, self.V(p + a * t), self.A(a), d / 1e3, L / 1e3, conv=self.HF._bl); return self.ob(tag, pn, bm, "zinc")

    def nut(self, bm, p, a, d, h):
        self.F.nut(bm, self.V(p), self.A(a), d / 1e3, h / 1e3, conv=self.HF._bl)

    def oring(self, pn, c, a, R, r):
        bm = self.bm.new(); self.HPI._torus(bm, self.B(c), self.D(a), R, r, 48, 10); self.ob("oring", pn, bm, "rubber", RHO_RB)

    def pair(self, tag, pn, lo, hi, ax, mid, tubes, bolt, br, rubber):
        """Пара полухомутов: коробка lo…hi, разъём по оси ax на отметке mid; ложементы под трубки вдоль x, отверстие болта (точка, r) вдоль ax."""
        e = np.zeros(3); e[ax] = 1.0
        for nm, a0, a1 in (("lo", lo[ax], mid - 0.3), ("up", mid + 0.3, hi[ax])):
            l, h = np.array(lo, float), np.array(hi, float); l[ax], h[ax] = a0, a1

            def fn(P, l=l, h=h):
                cut = [_cyl(P, (0, *q), (1, 0, 0), TUBE_R + 0.2, -900.0, 900.0) for q in tubes] + [_cyl(P, bolt, e, br, -900.0, 900.0)]
                return np.maximum(_box(P, l, h, 1.5), -np.min(cut, 0))
            self.ob(tag + "_" + nm, pn, self.sdf(l, h, 0.6, fn), "rubber" if rubber else "steel", RHO_RB if rubber else RHO_ST)


def build(coll, M):
    import hd785_wheel as HW
    T = _Tools(coll, M); X, Y, Z = np.eye(3); HF, ob, rev, oring, bmesh, FST = T.HF, T.ob, T.rev, T.oring, T.bm, T.F

    def union(pn, opn, c, a):
        """Штуцер ORFS / JIC: резьбовой хвостовик в порт с кольцом, шестигранник, наружный конус под гайку шланга."""
        rt, rc = PORT_R[pn]; c = np.asarray(c, float); a = np.asarray(a, float)
        S_hex = 2.0 * rt + 6.0
        bm = bmesh.new()
        rev(bm, c - a * 14.0, a, [(rc - 2.5, 0.0), (rt - 0.3, 0.0), (rt - 0.3, 13.5), (S_hex / 2, 13.5), (S_hex / 2, 23.0),
                                                  (rt - 0.5, 23.0), (rt - 0.5, 36.0), (rt - 2.5, 38.0), (rc - 2.5, 38.0)], 24)
        ob("union", pn, bm, "zinc")
        oring(opn, c - a * 1.1, a, rt + 1.3, 1.0)

    for s in (-1, 1):
        HW._fig(FIG[s]); out = Z * s; W10 = "01643-31032"
        if s < 0:
            ob("joint1", "6219-71-5580", T.sdf((-137, -149, -RZ[1]), (154, -24, -R_TAB[2][0]), 1.0, lambda P: body_f(P, -1)), "steel", RHO_CI)
            for k, (bx, by, L) in enumerate(R_BOLTS):
                T.tube("collar6", "178-03-11610", (bx, by, s * (Z_R + 0.03)), out, COLLAR[1], COLLAR[0], COLLAR[2] - 0.06)
                T.bolt("bolt8" if k else "bolt7", "01011-81065" if k else "01011-81070", (bx, by, s * (RP[1] + 0.03)), out, 10.0, L, W10)
            union("02781-00422", UNION_OR["02781-00422"], (R_TOP["27"], -28.0, s * ZG[s]), Y); U, zf = R_UNIONS, RZ[1]
        else:
            bracket5(T)
            for k, (bx, by) in enumerate(L_BOLTS):
                if k:
                    T.tube("spacer6", "6151-51-8490", (bx, by, Z_BOSS + 0.03), Z, 5.6, 9.0, SPACER - 0.06)
                T.bolt("bolt7", "01010-81040", (bx, by, LF[1] + 0.03), Z, 10.0, 40.0, W10)
            ob("joint1", "6219-71-5510", T.sdf((-200, -120, LZ[0]), (-26, -42, LZ[1]), 1.0, lambda P: body_f(P, 1)), "steel", RHO_CI)
            for bx, bz in L_TBOLTS:
                T.bolt("bolt9", "01010-81025", (bx, LT[0] - 0.03, bz), -Y, 10.0, 25.0, W10)
            U, zf = L_UNIONS, LZ[1]
        for pn, px, py in U:
            union(pn, UNION_OR[pn], (px, py, s * zf), out)
    if os.environ.get("FB_TUBES", "1") == "1":
        build_tubes(coll, M)
        build_clamps(coll, M)
    return coll


def bracket5(T):
    """Кронштейн-поддон 6219-71-5520 (рис. 93): поддон 8 мм, задний фланец на две бобышки, передняя лапа вниз, гиб R 6; два ребра — ОЦЕНКА."""
    def fn(P):
        x, y, z = P.T; d = SD.extrude(SD.poly2d(P[:, [0, 2]], L_TRAY), y, *LT, 1.0)
        fl = SD.extrude(SD.poly2d(P[:, :2], [(-134, -121), (-134, -188), (-126, -196), (-46, -196), (-38 - 7, -188), (-45, -121)]), z, *LF, 1.0)
        lg = SD.extrude(SD.poly2d(P[:, :2], [(-316, -160), (-316, -190), (-310, -196), (-274, -196), (-266, -188), (-240, -121), (-276, -121)]), z, *LF, 1.0)
        d = SD.smin(d, np.minimum(fl, lg), 6.0)
        for xr in (-86.0, -254.0):
            d = SD.smin(d, SD.extrude(SD.poly2d(np.c_[z, y], [(LF[0] + 2, -122), (330, -122), (330, -130), (LF[0] + 2, -165)]), x, xr - 3.0, xr + 3.0, 1.0), 3.0)
        cut = [_cyl(P, (*q, LF[0]), (0, 0, 1), 5.6, -9.0, 20.0) for q in L_BOLTS] + [_cyl(P, (hx, LT[0], hz), (0, 1, 0), 5.6, -9.0, 20.0) for hx, hz in L_TBOLTS + [L_FOOT20, L_H14]]
        return np.maximum(d, -np.min(cut, 0))
    bm = T.sdf((-316, -196, LF[0]), (-45, LT[1], 403), 1.2, fn)
    T.nut(bm, (L_H14[0], LT[0] - 0.02, L_H14[1]), (0, -1, 0), 10.0, 8.0)                       # приварная гайка болта 12 снизу поддона — ОЦЕНКА
    T.ob("bracket5", "6219-71-5520", bm)


def build_clamps(coll, M):
    """Кронштейны 19, 20, 30, проставка 14 и пары хомутов 11, 16, 21, 29 с болтами (рис. 90, 93; размеры — ОЦЕНКА)."""
    import hd785_wheel as HW
    T = _Tools(coll, M); X, Y, Z = np.eye(3); W8, W10 = "01643-30823", "01643-31032"
    HW._fig(FIG[-1]); x, y = C16["x"], C16["y"]; zt = C16["z"]                                # кронштейн 19: полоса 22 × 6, лапа на плите, уступ, полка под хомут
    xa, ya = R_B19; h = RP[1] + 0.03; pr = [(-(h), 0.0), (-(h), 1.0)]
    u = np.array([x - xa, y - ya, 0.0]); L = np.linalg.norm(u); u /= L; w = np.array([-u[1], u[0], 0.0])

    def f19(P):
        q = P - np.array([xa, ya, 0.0]); a, b, z = q @ u, q @ w, -P[:, 2]
        pts = [(-11.0, h), (L * 0.42, h), (L * 0.60, zt - 6.0), (L + 14.0, zt - 6.0), (L + 14.0, zt), (L * 0.60 - 3.0, zt), (L * 0.42 - 3.0, h + 6.0), (-11.0, h + 6.0)]
        d = SD.extrude(SD.poly2d(np.c_[a, z], pts), b, -11.0, 11.0, 1.0)
        return np.maximum(d, -np.minimum(_cyl(P, (xa, ya, 0), (0, 0, -1), 5.5, 0.0, 900.0), _cyl(P, (x, y, 0), (0, 0, -1), 3.4, 0.0, 900.0)))
    bm = T.sdf((x - 22, ya - 14, -zt), (xa + 14, y + 16, -h), 0.8, f19); T.nut(bm, (x, y, -(zt - 5.98)), Z, 8.0, 6.5)        # приварная гайка под болт 17: на рис. 90 отдельной гайки нет — ОЦЕНКА
    T.ob("bracket19", "6219-71-5170", bm); T.bolt("bolt20", "01010-81020", (xa, ya, -(h + 6.03)), -Z, 10.0, 20.0, W10)
    z0 = -(zt + 0.03); T.pair("clamp16", "6166-75-6821", (x - 8, y - DY - 8, z0 - 2 * T16), (x + 8, y + DY + 8, z0), 2, z0 - T16, [(y + DY, z0 - T16), (y - DY, z0 - T16)], (x, y, 0), 4.5, False)
    T.bolt("bolt17", "01010-80845", (x, y, z0 - 2 * T16 - 0.03), -Z, 8.0, 45.0, W8)
    C = C11; y0 = C["y"] + 0.03; T.pair("clamp11", "6934-52-6811", (C["x"] - 8, y0, -C["bz"] - 9), (C["x"] + 8, y0 + 2 * T11, -C["tz"] + 9), 1, y0 + T11, [(y0 + T11, -C["tz"])], (C["x"], 0, -C["bz"]), 5.5, True)
    T.bolt("bolt12", "01010-81040", (C["x"], y0 + 2 * T11 + 0.03, -C["bz"]), Y, 10.0, 40.0, W10)
    HW._fig(FIG[1]); x, y, zp = C21["x"], C21["y"], C21["z"]                                   # кронштейн 20: стойка 24 × 6, лапа внутрь, наверху бобышка под болт 31, приварная гайка болта 27 на лапе
    yf = LT[1] + 0.03; ytop = 34.0; zb = 50.0; yb = 18.0

    def f20(P):
        d = SD.smin(_box(P, (x - 12, yf, zp - 6), (x + 12, ytop, zp), 1.0), _box(P, (x - 12, yf, L_FOOT20[1] - 13), (x + 12, yf + 6, zp), 1.0), 3.0)
        d = SD.smin(d, _cyl(P, (x, yb, zp - 1), Z, 9.0, 0.0, zb + 1.0), 2.0)
        return np.maximum(d, -np.min([_cyl(P, (x, yb, zp), Z, 4.25, zb - 20.0, zb + 2.0), _cyl(P, (x, y, zp), Z, 4.5, -20.0, 20.0), _cyl(P, (x, yf, L_FOOT20[1]), Y, 4.25, -5.0, 40.0)], 0))
    bm = T.sdf((x - 12, yf, L_FOOT20[1] - 13), (x + 12, ytop, zp + zb), 0.8, f20); T.nut(bm, (x, yf + 5.98, L_FOOT20[1]), Y, 10.0, 8.0); T.ob("bracket20", "6219-71-5690", bm)
    T.bolt("bolt27", "01010-81035", (x, LT[0] - 0.03, L_FOOT20[1]), -Y, 10.0, 35.0, W10)
    z0 = zp + 0.03; T.pair("clamp21", "6166-75-6821", (x - 8, y - DY - 8, z0), (x + 8, y + DY + 8, z0 + 2 * T16), 2, z0 + T16, [(y + DY, z0 + T16), (y - DY, z0 + T16)], (x, y, 0), 4.5, False)
    T.bolt("bolt18", "01010-80845", (x, y, z0 + 2 * T16 + 0.03), Z, 8.0, 45.0, W8); bm = T.bm.new(); T.nut(bm, (x, y, zp - 6.03), -Z, 8.0, 6.5); T.ob("nut17", "01584-00806", bm, "zinc")
    z0 = zp + zb + 0.03                                                                         # кронштейн 30: полоса вниз-назад от бобышки, на конце приварная гайка (крепит чужую трубку — НЕТ ДАННЫХ)

    def f30(P):
        q = SD.extrude(SD.poly2d(P[:, :2], SD.hull_circles([(x, yb, 12.0), (x + 74.0, yb - 28.0, 12.0)])), P[:, 2], z0, z0 + 5.0, 1.0)
        return np.maximum(q, -np.minimum(_cyl(P, (x, yb, z0), Z, 5.5, -9.0, 20.0), _cyl(P, (x + 74.0, yb - 28.0, z0), Z, 5.5, -9.0, 20.0)))
    bm = T.sdf((x - 12, yb - 40, z0), (x + 86, yb + 12, z0 + 5), 0.8, f30); T.nut(bm, (x + 74.0, yb - 28.0, z0 - 0.02), -Z, 10.0, 8.0); T.ob("bracket30", "6219-71-5851", bm)
    T.bolt("bolt31", "01010-81020", (x, yb, z0 + 5.03), Z, 10.0, 20.0, W10)
    C = C29; T.tube("spacer14", "6221-81-6940", (C["x"], LT[1] + 0.03, C["bz"]), Y, 5.6, 9.0, C["y"] - LT[1] - 0.06)
    y0 = C["y"]; T.pair("clamp29", "6934-52-6811", (C["x"] - 8, y0, C["tz"] - 9), (C["x"] + 8, y0 + 2 * T11, C["bz"] + 9), 1, y0 + T11, [(y0 + T11, C["tz"])], (C["x"], 0, C["bz"]), 5.5, True)
    T.bolt("bolt12", "01011-81010", (C["x"], y0 + 2 * T11 + 0.03, C["bz"]), Y, 10.0, 110.0, W10)
    return coll


build_fuelblock = build


# ---------------- сетки трубок, ушей, болтов-штуцеров, шланга 29, соединителя 2 (после чистых листов т8 / L) ----------------
SEAL_W = (7.2, 11.0, 1.5)                           # шайба-уплотнение 07005-01412: R внутр., R наруж., толщина (шаг уха на листах) — ОЦЕНКА
EYE_RI_BLK = 7.25                                   # отверстие уха под болт-штуцер 07206-31014 (M14)
EYE_GROOVE = (8.75, 3.0)                            # кольцевая канавка уха: R, полуширина — ОЦЕНКА
BANJO_L = 28.0                                      # 07206-31014: шайба 1,5 + ухо 13 + шайба 1,5 + резьба 12 — ОЦЕНКА
HOSE_FER = (7.8, 10.5)                              # обжимная муфта шланга 29: R внутр. (обжата на 0,2), R наруж. — ОЦЕНКА
J2_R = {"neck": 6.3, "hex": 22.0, "thr": 7.0, "bore": 4.0}   # соединитель 2: шейка, шестигранник S, резьба M14, канал — ОЦЕНКА
NUT16 = (19.0, 7.1)                                 # гайка трубки 16 на соединителе 2: S 19, отверстие — ОЦЕНКА


def build_tubes(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    import hd785_fuelpump as HFP
    import hd785_fuelpump_in as HPI
    import hd785_turbo_oil as HTO
    V = lambda p: Vector(tuple(float(c) / 1e3 for c in p))
    B = lambda p: HF._bl(V(p))
    D = lambda a: HF._bl(Vector(tuple(float(c) for c in a))).normalized()
    nrm = lambda v: np.asarray(v, float) / np.linalg.norm(np.asarray(v, float))

    def perp(a):
        q = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
        return nrm(np.cross(a, q))

    def ob(tag, pn, bm, mat="steel", rho=RHO_ST):
        return HPI._obj(coll, M, "fb_" + tag, pn, bm, mat, rho)

    def rev(bm, c, a, prof, seg=32, closed=True):
        HPI._rev(bm, B(c), D(a), prof, seg, closed)

    def remass(o, rho):
        o["mass"] = float(HF._volume_of(o) * rho)

    def eye(tag, pn, c, a, ri, dr):
        """Ухо банджо, припаянное к трубке: кольцо R 11 × 13, кольцевая канавка внутри, радиальное сверление из трубки в канавку."""
        c, a = np.asarray(c, float), nrm(a)
        g, w = EYE_GROOVE
        bm = bmesh.new()
        rev(bm, c - a * EYE_T / 2, a, [(ri, 0.0), (EYE_RO, 0.0), (EYE_RO, EYE_T), (ri, EYE_T), (ri, EYE_T / 2 + w), (g, EYE_T / 2 + w),
                                       (g, EYE_T / 2 - w), (ri, EYE_T / 2 - w)], 40)
        o = ob(tag, pn, bm)
        HF._drill(o, [(V(c + dr * (EYE_RO + 0.5)), Vector(tuple(-dr)), TUBE_RI / 1e3, (EYE_RO + 1.0 - g) / 1e3)])
        remass(o, RHO_ST)

    def banjo_block(c, a):
        """Болт-штуцер 07206-31014 с шайбами 07005-01412 ×2 на порту блока: осевой канал R 3,5 и поперечный R 2,5 через канавку уха."""
        c, a = np.asarray(c, float), nrm(a)
        ri, ro, tw = SEAL_W
        for z0 in (-(EYE_T / 2 + tw), EYE_T / 2):
            bm = bmesh.new(); FST.ring_washer(bm, V(c + a * z0), Vector(tuple(a)), ri / 1e3, ro / 1e3, tw / 1e3, conv=HF._bl)
            ob("seal_washer", "07005-01412", bm, "zinc")
        base = c + a * (EYE_T / 2 + tw)
        bm = bmesh.new(); FST.bolt(bm, V(base), Vector(tuple(a)), 0.014, BANJO_L / 1e3, conv=HF._bl)
        o = ob("banjo_bolt", "07206-31014", bm, "zinc")
        q = perp(a)
        HF._drill(o, [(V(base - a * BANJO_L), Vector(tuple(a)), 0.0035, (BANJO_L - EYE_T / 2 - tw + 2.0) / 1e3),
                      (V(c + q * 8.0), Vector(tuple(-q)), 0.0025, 0.016)])
        remass(o, RHO_ST)

    for s in (-1, 1):
        HW._fig(FIG[s])
        e = HFP.pump_eyes("fh" if s < 0 else "fl")
        r_eye = {"valve27": e["valve27"][2], "feed_valve": e["feed_valve"][2], "screw29": e["screw29"][2], "screw31": e["screw31"][2]}
        for k, pn, r, ri, pts, ea, eb in tube_specs(s):
            hose = s < 0 and k == "29"
            R = HTO._round([V(p) for p in pts], RB[1] if hose else RB[0], 6)
            # конец A — у насоса (ухо на клапане / винте насоса или гайка на соединителе 2), конец B — у блока (ухо на болте-штуцере или гайка)
            kind, c, a = ea
            dA = nrm(np.asarray(pts[0], float) - np.asarray(c, float))
            if kind == "eye":
                src = min(r_eye, key=lambda n: np.linalg.norm(np.array([e[n][0].x, e[n][0].z, -e[n][0].y]) * 1e3 - c))
                eye("hose29_eye" if hose else "tube%s_eye" % k, pn, c, a, r_eye[src] + 0.2, dA)
            kind, c, a = eb
            dB = nrm(np.asarray(pts[-1], float) - np.asarray(c, float))
            if kind == "eye":
                eye("tube%s_eye" % k, pn, c, a, EYE_RI_BLK, dB)
                banjo_block(c, a)
            if hose:
                # рукав: резина с оплёткой; у насоса — ухо с ниппелем и муфтой, у блока — ниппель с кольцом 02896-61012, накидная гайка, муфта
                pA = np.asarray(pts[0], float); cN, aN = np.asarray(eb[1], float), nrm(eb[2])
                R[0] = V(pA + dA * 10.0); R[-1] = V(cN + aN * 22.0)
                bm = bmesh.new(); HTO._pipe(bm, R, HOSE_R / 1e3, HOSE_RI / 1e3, 20); ob("hose29", pn, bm, "rubber", 1500.0)
                bm = bmesh.new(); rev(bm, pA - dA * 2.0, dA, [(3.0, 0.0), (4.4, 0.0), (4.4, 27.0), (3.0, 27.0)], 24)          # ниппель уха в рукаве; муфта — за краем корпуса насоса
                rev(bm, pA + dA * 9.0, dA, [(HOSE_FER[0], 0.0), (HOSE_FER[1], 0.0), (HOSE_FER[1], 14.0), (HOSE_FER[0] + 1.0, 15.0), (HOSE_FER[0], 15.0)], 32)
                ob("hose29_ferrule", pn, bm, "zinc")
                bm = bmesh.new(); FST.hex_body(bm, V(cN - aN * 10.0), Vector(tuple(aN)), HOSE_NUT[0] / 1.5e3, 0.020, bore=HOSE_NUT[1] / 1e3, conv=HF._bl)
                ob("hose29_nut", pn, bm, "zinc")
                bm = bmesh.new(); rev(bm, cN - aN * 6.0, aN, [(3.0, 0.0), (6.0, 0.0), (6.0, 4.0), (9.3, 4.0), (9.3, 8.0), (4.4, 8.0), (4.4, 34.0),
                                                              (3.0, 34.0)], 32)
                ob("hose29_nipple", pn, bm, "zinc")
                bm = bmesh.new(); HPI._torus(bm, B(cN - aN * 5.0), D(aN), 4.7, 0.9, 40, 8); ob("oring", "02896-61012", bm, "rubber", RHO_RB)
                bm = bmesh.new(); rev(bm, cN + aN * 22.0, aN, [(HOSE_FER[0], 0.0), (HOSE_FER[1], 0.0), (HOSE_FER[1], 24.0), (HOSE_FER[0] + 1.0, 25.0),
                                                                (HOSE_FER[0], 25.0)], 32)
                ob("hose29_ferrule", pn, bm, "zinc")
                continue
            if eb[0] == "nut" or ea[0] == "nut":
                kind, cN, aN = ea
                cN, aN = np.asarray(cN, float), nrm(aN)
                R[0] = V(cN + aN * 7.0)                                                             # трубка внутри втулки за торцом соединителя 2
                bm = bmesh.new(); FST.hex_body(bm, V(cN - aN * 12.0), Vector(tuple(aN)), NUT16[0] / 1.5e3, 0.020, bore=NUT16[1] / 1e3, conv=HF._bl)
                ob("tube%s_nut" % k, pn, bm, "zinc")
                bm = bmesh.new(); rev(bm, cN + aN * 3.0, aN, [(TUBE_RI, 0.0), (6.8, 0.0), (6.8, 8.0), (TUBE_R, 10.0), (TUBE_RI, 10.0)], 32)  # втулка: от торца 46 мм
                ob("tube%s_sleeve" % k, pn, bm, "steel")
            bm = bmesh.new(); HTO._pipe(bm, R, r / 1e3, ri / 1e3, 16); ob("tube%s" % k, pn, bm, "steel")
        if s > 0:
            j = joint2_place()
            c, a = j["eye"]; d = j["dir"]
            HW._fig(FIG[s])
            g, w = EYE_GROOVE
            bm = bmesh.new()
            rev(bm, c - a * EYE_T / 2, a, [(e["screw31"][2] + 0.2, 0.0), (EYE_RO, 0.0), (EYE_RO, EYE_T), (e["screw31"][2] + 0.2, EYE_T),
                                          (e["screw31"][2] + 0.2, EYE_T / 2 + w), (g, EYE_T / 2 + w), (g, EYE_T / 2 - w),
                                          (e["screw31"][2] + 0.2, EYE_T / 2 - w)], 40)
            rev(bm, c, d, [(J2_R["bore"], J2_LEN[0]), (J2_R["neck"], J2_LEN[0]), (J2_R["neck"], J2_LEN[1]), (J2_R["bore"], J2_LEN[1])], 32)
            rev(bm, c, d, [(J2_R["bore"], J2_LEN[2]), (J2_R["thr"], J2_LEN[2]), (J2_R["thr"], J2_LEN[3] - 2.0), (J2_R["thr"] - 1.5, J2_LEN[3]),
                           (J2_R["bore"], J2_LEN[3])], 32)
            FST.hex_body(bm, V(c + d * J2_LEN[1]), Vector(tuple(d)), J2_R["hex"] / 1.5e3, (J2_LEN[2] - J2_LEN[1]) / 1e3, bore=J2_R["bore"] / 1e3,
                         conv=HF._bl)
            o = ob("joint2", "6219-71-8160", bm, "steel")
            HF._drill(o, [(V(c + d * (J2_LEN[0] + 4.0)), Vector(tuple(-d)), J2_R["bore"] / 1e3, (J2_LEN[0] + 4.0 - g + 0.5) / 1e3)])   # в канавку уха
            remass(o, RHO_ST)
        c, a = _m(e["screw29"][0]), _m(e["screw29"][1]) / 1000.0                              # проставка 24: между насосом и ухом трубки 15 R.H. / 16 L.H.
        bm = bmesh.new(); rev(bm, c - a * EYE_T / 2, a, [(6.4, 0.0), (9.5, 0.0), (9.5, EYE_T), (6.4, EYE_T)], 40); ob("spacer24", "6151-51-8490", bm, "steel")
    return coll


# ---------------- трассы трубок (мм двигателя) — ОЦЕНКА: концы по модулю насоса и портам блока, хомуты — по рис. 90 / 93 ----------------
J2_LEN = (8.0, 20.0, 30.0, 46.0)                    # соединитель 2: шейка R 6,3 от уха, шестигранник S 22, резьба M14 до торца — ОЦЕНКА по рис. 93
J2_ANG = 65.0                                       # соединитель 2 на винте 31: вверх-назад в плоскости уха — ОЦЕНКА (при 25° задевал корпуса насосов); порт на рис. 93 смотрит назад


def _m(b):
    """Blender → мм двигателя."""
    return np.array([b.x, b.z, -b.y]) * 1000.0


def joint2_place():
    """Соединитель 2 6219-71-8160 на винте-банджо 31 левого насоса."""
    import hd785_fuelpump as HFP
    e = HFP.pump_eyes("fl"); ax = lambda v: _m(v) / 1000.0; c31 = _m(e["screw31"][0]); t = math.radians(J2_ANG); d = ax(e["U"]) * math.cos(t) + ax(e["W"]) * math.sin(t)
    return {"eye": (c31, ax(e["screw31"][1])), "dir": d, "end": c31 + d * J2_LEN[3]}


SP24 = EYE_T + 1.5                                  # проставка 24 6151-51-8490 (13 мм) и шайба: ухо трубки 15 R.H. / 16 L.H. стоит дальше от насоса


def tube_specs(s):
    """[(тег, номер, радиус, внутр. радиус, точки, конец A у насоса, конец B у блока)]; конец — ('eye' | 'nut', центр, ось).

    Рис. 90 / 93 (увеличение): трубка 15 R.H. и трубка 16 L.H. — ухом на наружной передней бобышке насоса СКВОЗЬ проставку 24; соединитель 2 — отдельно, на
    заднем винте-банджо 31, его резьба свободна (подвод топлива с машины). Точки посередине — подбор по облаку соседей (router.py), зазоры — fuel_block_A4110.md."""
    import hd785_fuelpump as HFP
    e = HFP.pump_eyes("fh" if s < 0 else "fl"); N = lambda *q: np.array(q, float); X, Y, Z = np.eye(3); R9 = EYE_RO - 1.5
    zg = s * ZG[s]; o = []; W = _m(e["W"]) / 1000.0     # W — вверх по грани насоса, где стоят винты

    def out(k, e1, deg, L, off=0.0):
        """Ухо k: центр (со сдвигом off вдоль оси), ось и две первые точки трубки под углом deg от e1 в плоскости уха."""
        a = _m(e[k][1]) / 1000.0; c = _m(e[k][0]) + a * off; f = math.radians(deg); d = e1 * math.cos(f) + np.cross(a, e1) * math.sin(f); d /= np.linalg.norm(d)
        return ("eye", c, a), [c + d * R9, c + d * L]
    if s < 0:
        yt = -28.0 + DP; P10, P14, P15 = N(R_TOP["10"], yt, zg), N(R_TOP["14"], yt, zg), N(-75.0 - DP, R_END15, zg); P29 = N(R_TOP["27"], -28.0 + 32.0, zg)
        zc, y10, x16 = -(C16["z"] + T16 + 0.03), C11["y"] + T11, C16["x"]
        E, q = out("valve27", W, -98.0, 32.0); o.append(("10", "6219-71-5620", TUBE_R, TUBE_RI, q + [N(-181.3, 170, -368), N(-100, 61, -339), N(-60, y10, -C11["tz"]), N(48, y10, -C11["tz"]), N(48, y10 + 4, -385), P10 + Z * R9], E, ("eye", P10, Y)))
        E, q = out("feed_valve", -Y, 8.0, 20.0); o.append(("14", "6219-71-5590", TUBE_R, TUBE_RI, q + [N(-171, 21, -407), N(x16 - 28, C16["y"] + DY, zc), P14 - X * R9], E, ("eye", P14, Y)))
        E, q = out("screw29", -W, -37.0, 20.0, SP24); o.append(("15", "6219-71-5610", TUBE_R, TUBE_RI, q + [N(-219.7, 17.4, -430.6), N(x16 - 35, C16["y"] - DY, zc), N(P15[0], C16["y"] - DY, zc), P15 + Y * R9], E, ("eye", P15, -X)))
        E, q = out("screw31", X, -16.0, 44.0); o.append(("29", "6219-71-5561", HOSE_R, HOSE_RI, q + [N(-127, 130.6, -500), N(33, 93, -427), P29 + Y * 64.0, P29 + Y * 12.0], E, ("nut", P29, Y)))
    else:
        yt = -42.0 + DP; P15, P11, P16 = N(L_TOP["15"], yt, zg), N(L_TOP["11"], yt, zg), N(-200.0 - DP, L_END16, zg); zc, y11, x21 = C21["z"] + T16 + 0.03, C29["y"] + T11, C21["x"]
        E, q = out("valve27", W, 107.0, 20.0); o.append(("11", "6219-71-5550", TUBE_R, TUBE_RI, q + [N(-304.6, 128.4, 298), N(-270.8, 66.2, 299.2), N(-200, y11, C29["tz"]), N(P11[0], y11, C29["tz"]), N(P11[0], yt, 351), P11 - Z * R9], E, ("eye", P11, Y)))
        E, q = out("feed_valve", -Y, -25.0, 20.0); o.append(("15", "6219-71-5530", TUBE_R, TUBE_RI, q + [N(-273.7, 33, 361.3), N(x21 - 28, C21["y"] + DY, zc), N(-190, C21["y"] + DY, zc), P15 - X * R9], E, ("eye", P15, Y)))
        E, q = out("screw29", -W, 41.0, 26.0, SP24); o.append(("16", "6219-71-5540", TUBE_R, TUBE_RI, q + [N(-360.8, 42.5, 396.3), N(x21 - 30, C21["y"] - DY, zc), N(P16[0], C21["y"] - DY, zc), P16 + Y * R9], E, ("eye", P16, -X)))
    return o


def tube_lines(s):
    """Оси трубок и гайки соединителя 2 для проверки зазоров «на бумаге»."""
    from mathutils import Vector
    import hd785_turbo_oil as HTO
    out = [("трубка %s" % k, [tuple(np.array(v) * 1000.0) for v in HTO._round([Vector(p) / 1000.0 for p in pts], RB[1] if k == "29" else RB[0], 6)], r) for k, pn, r, ri, pts, ea, eb in tube_specs(s)]
    if s > 0:
        j = joint2_place(); c, d = j["eye"][0], j["dir"]; out.append(("соединитель 2", [tuple(c + d * t) for t in (12.0, 12.5, 13.0, 25.0, 40.0, 54.0, 54.5, 55.0)], 12.0))
    return out
