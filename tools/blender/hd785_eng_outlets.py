"""Выпускные патрубки турбин с опорами A1650-003001 (рис. 15). Оси двигателя, мм: x назад, y вверх, z к левому борту.

Источники: рис. 15 (кто на чём стоит, направление болтов), виды двигателя сбоку в мануале, лист 328 (патрубки на месте: правый прямой, x 124…375, левый с наклоном
вверх назад 16…20°), фото komatsu.com 6219-11-8670, 5140, 5150, 5160 и 6631-11-5630 (масштаб по шагу отверстий 100 мм = шаг стоек коллектора и по Ø11).
  · правый борт: патрубок 15 (6219-11-8670) прямой, 250 мм, лапа вниз → уголок 4 (5160) → стенка кронштейна 8 (5140) → 4 проставки 10 на стойках задней секции коллектора;
  · левый борт: патрубок 20 (6219-11-8680) наклонён к своему фланцу, лапа поперёк трубы → уголок 1 (5130) → пятиугольная стенка кронштейна 11 (5150) → 4 проставки 13.
Плиты 8 и 11 лежат вдоль плоскости ряда (наклон 25°), поэтому отверстия их стенок повёрнуты на 25° — так на фото 5140 и 5150.
Было (hd785_exhaust_pipe.connectors / supports): борта перепутаны, патрубок 20 «прямой 432 мм», длина 15 — 288 мм, плиты горизонтально, шаг отверстий 23 × 80.
ОЦЕНКА: кронштейн 5130 и патрубок 8680 — фото нет, размеры по рис. 15 (±5 мм), наклон 16° (±2°); стенка патрубков 6 мм; резьба пробок М14.
Не сходится: на рис. 15 задние стойки обоих коллекторов стоят на одном x, в модели правый ряд дальше на 91 мм (смещение рядов 43 + окна 2 × 24)."""
import math

import bmesh
import numpy as np

import hd785_block as HB
import hd785_eng_lib as L
import hd785_exhaust_cast as CAST
import hd785_ext_lib as X
import hd785_frame as HF
import hd785_head as HH
import hd785_turbo_cast as TC
from hd785_eng_lib import K, V, nrm, mv, dv, cut, rpoly

FIG = "A1650-003001"
X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
SA, CA = math.sin(HB.ALPHA), math.cos(HB.ALPHA)
W10 = "01643-31032"
X_OUT = TC.T_OUT - 22.0                                                     # торец выхода турбины
T_GS, T_FL, R_FL, R_BC, R_CO, R_CI = 1.5, 12.0, 81.5, TC.RBC_O, 55.5, 49.5
# борт: ось выхода (y, z), наклон трубы, длина от точки поворота, углы отверстий фланца (от +z к +y, по сетке турбины)
OUT = {1: dict(c=(796.5, 139.6), t=16.0, L=258.0, h=(256.1, 316.6, 15.6, 75.7, 135.3, 194.9), pn="6219-11-8680", g="6212-11-5940"),
       -1: dict(c=(805.5, -158.7), t=0.0, L=236.0, h=(301.1, 1.6, 60.6, 120.7, 180.3, 239.9), pn="6219-11-8670", g="6212-11-5940")}
PLG = {1: 57.0, -1: 41.0}                                                  # пробка: от торца фланца вдоль трубы (8670 — фото; 8680 — ОЦЕНКА, мимо головки болта фланца)
PIV, LUG_E, LUG_H, LUG_S, R_LUG = 14.0, 92.5, 92.0, 45.0, 12.0              # поворот трубы за фланцем; лапа: от хвостовика, от оси до торца, ±шаг, радиус бобышки
SP = 20.0                                                                   # проставка 6631-11-5630


def axes(s):
    o = OUT[s]; t = math.radians(o["t"]); c = V(X_OUT + T_GS, *o["c"]); a = V(math.cos(t), math.sin(t), 0); up = V(-math.sin(t), math.cos(t), 0)
    return c, c + X_ * PIV, a, up


def lug(s):
    """Торцы бобышек лапы и направление вниз."""
    c, p, a, up = axes(s); m = p + a * (OUT[s]["L"] - LUG_E) - up * LUG_H
    return [m - Z_ * LUG_S, m + Z_ * LUG_S], -up


def fl_holes(s):
    c = axes(s)[0]; return [c + (Z_ * math.cos(math.radians(q)) + Y_ * math.sin(math.radians(q))) * R_BC for q in OUT[s]["h"]]


def posts(s):
    """Верх стоек задней концевой секции: {станция: (внутренняя, наружная)}, нормаль n и направление наружу e."""
    q = sorted(HH.EX_X + s * i * HB.PITCH for i in range(6)); M = HH.head_matrix(s, 0); qa, qb = (q[4], q[5]) if s > 0 else (q[1], q[0]); sg = 1 if qb > qa else -1
    import hd785_exhaust as HE
    out = []
    for u in CAST.POST_U:
        r = []
        for dc, Ln in CAST.POST_D:
            w = M @ HF.Vector(HF._bl((qa + sg * u / 1e3, HE.YC + Ln / 2e3, HE._zd(dc / 1e3) if abs(HE._zd(dc / 1e3)) < 1 else HE._zd(dc)))); r.append(V(w.x, w.z, -w.y) * 1e3)
        out.append(sorted(r, key=lambda p: abs(p[2])))
    return sorted(out, key=lambda r: r[0][0]), V(0, CA, s * SA), V(0, -SA, s * CA)


def connector(k, s):
    o = OUT[s]; c, p, a, up = axes(s); E, dn = lug(s); H = fl_holes(s); Ln = o["L"]; sm = L.SD.smin
    O = p; F = np.stack([a, up, Z_], 1); loc = lambda q: (V(q) - O) @ F; vl = lambda v: V(v) @ F
    c0, xn = loc(c), vl(X_); A0 = V(1, 0, 0); U0 = V(0, 1, 0); e = [loc(q) for q in E]; h = [loc(q) for q in H]; ul = Ln - LUG_E

    def fn(P):
        body = L.fcyl(P, V(0, 0, 0), A0, R_CO, -40.0, Ln)
        body = np.minimum(body, L.fcyl(P, V(0, 0, 0), A0, R_CO + 1.2, Ln - 16.0, Ln - 0.6)); body = np.minimum(body, L.fcyl(P, V(0, 0, 0), A0, R_CO + 3.2, Ln - 18.5, Ln - 14.0))      # проточка и бурт под сильфон
        web = np.maximum(np.maximum(np.abs(P[:, 0] - ul) - 6.5, np.abs(P[:, 2]) - LUG_S), np.maximum(-P[:, 1] - 74.0, P[:, 1] + 30.0))                               # перемычка лапы с аркой снизу
        web = np.maximum(web, 34.0 - np.hypot(P[:, 2], P[:, 1] + 96.0)); lg = web
        for q in e: lg = sm(lg, L.fcyl(P, q, U0, R_LUG, 0.0, LUG_H - 30.0), 6.0)
        body = sm(body, lg, 9.0); body = sm(body, L.fcyl(P, V(PLG[s] - PIV, 0, 0), U0, 11.0, 45.0, R_CO + 7.0), 6.0)                                                  # прилив пробки сверху
        fl = np.maximum(L.fcyl(P, c0, xn, R_FL, 0.0, T_FL), -(P - c0) @ xn)
        keep = L.fcyl(P, V(0, 0, 0), A0, R_CI + 5.0, -60.0, Ln)                                                                      # карман не глубже стенки трубы 5 мм
        for q in h: body = np.maximum(body, -np.maximum(L.fcyl(P, q, xn, 11.6, T_FL - 0.01, 60.0), -keep))                                                                               # карманы у головок болтов
        d = np.maximum(sm(body, fl, 5.0), -((P - c0) @ xn)); 
        for q in h: d = np.maximum(d, -np.maximum(L.fcyl(P, q, xn, 11.6, T_FL, 40.0), -keep))
        cav = np.minimum(L.fcyl(P, V(0, 0, 0), A0, R_CI, 0.0 if o["t"] else -60.0, Ln + 5.0), L.fcyl(P, c0, xn, R_CI, -5.0, PIV + 8.0)); d = np.maximum(d, -cav)
        d = L.fsub(P, d, [(q, xn, 5.6, 40.0) for q in h])
        d = L.fsub(P, d, [(q, U0, 4.25, 28.0) for q in e]); return np.maximum(d, -L.fcyl(P, V(PLG[s] - PIV, 0, 0), U0, 6.1, 30.0, R_CO + 12.0))
    bm = L.sdf((-PIV - 24.0, -LUG_H - 3.0, -R_FL - 4.0), (Ln + 3.0, R_FL + 6.0, R_FL + 4.0), 1.6, fn, O, F); ob = k.ob("connector", o["pn"], bm, "steel", L.CI)
    q = p + a * (PLG[s] - PIV) + up * (R_CO + 7.0 + 0.05); k.bolt("01010-81412", q, up); ob2 = k.c.objects[-1]; ob2.name = "out_plug@6215-11-5920@" + FIG
    bm = bmesh.new()
    ring = [(80.5 * math.cos(2 * math.pi * i / 96), 80.5 * math.sin(2 * math.pi * i / 96)) for i in range(96)]; inn = [(59.7 * math.cos(2 * math.pi * i / 96), 59.7 * math.sin(2 * math.pi * i / 96)) for i in range(96)]
    L.plate(bm, V(X_OUT + T_GS - 0.02, *o["c"]), Z_, Y_, -X_, ring, T_GS - 0.04, [inn] + [(float((q - c) @ Z_), float((q - c) @ Y_), 5.6) for q in H], 0.1); k.ob("gasket", o["g"], bm, "steel")
    for q in H: k.bolt("01020-11025", q + X_ * (T_FL + 0.02), X_, W10)
    return ob


def bent(bm, line, R, t, o, ea, eb, outline, holes):
    """Гнутый лист как L.strip, но контур и отверстия — петли по развёртке: outline(S), holes(S) → [[(s, v), …], …]; ось v = ea × eb."""
    P = X.path2([(a / 1e3, b / 1e3) for a, b in line], R / 1e3, 7); S = P[-1][0] * 1e3; ev = np.cross(V(ea), V(eb)); q = [[(a / 1e3, b / 1e3) for a, b in h] for h in holes(S)]
    O, A, B, W = mv(o), dv(nrm(ea)), dv(nrm(eb)), dv(nrm(ev))
    X.bent(bm, [(a / 1e3, b / 1e3) for a, b in outline(S)], q, t / 1e3, P, lambda a, b, v: O + A * a + B * b + W * v, 0.6 / 1e3); return S


def circ(u, v, r, n=24):
    return [(u + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def slot(u, v, half, r, n=10):
    """Паз вдоль развёртки: центры дуг ±half."""
    return [(u + half + r * math.cos(-math.pi / 2 + math.pi * i / n), v + r * math.sin(-math.pi / 2 + math.pi * i / n)) for i in range(n + 1)] + \
           [(u - half + r * math.cos(math.pi / 2 + math.pi * i / n), v + r * math.sin(math.pi / 2 + math.pi * i / n)) for i in range(n + 1)]


def base(k, s, pn, t, xf, xr, st, outline, holes, tap, R, pnb):
    """Кронштейн на стойках: t — толщина, xf — перед стенки, xr — задний край плиты; развёртка: s от верха стенки, v — наружу (w)."""
    P, n, e = posts(s); r0 = P[st[0]]; o = V(0, *r0[0][1:]); tt = outline["top"]; bm = bmesh.new()
    vs = 1.0 if float(np.cross(X_, n) @ e) > 0 else -1.0
    ln = [(xf, tt), (xf, SP + 0.04), (xr, SP + 0.04)]; f = lambda S: (lambda sb: [(tt - q[1], q[0] * vs) if q[2] == "w" else (S - (xr - q[1]), q[0] * vs) for q in outline["pts"]])(0)
    W = [(P[i][j][0], float((P[i][j] - r0[0]) @ e)) for i in st for j in (0, 1)]
    def hs(S):
        out = [circ(S - (xr - x), w * vs, 5.6) for x, w in W] + [circ(S - (xr - x), w * vs, 4.25) for x, w in tap]
        return out + [circ(tt - float((q - o) @ n), float((q - o) @ e) * vs, r) for q, r in holes]
    ol = lambda S: (lambda c: c if vs > 0 else c[::-1])(rpoly(f(S), 6.0))
    bent(bm, ln, R + t, t, o, X_, n, ol, hs)
    for i in st:
        for j in (0, 1):
            q = P[i][j]; k.spacer("6631-11-5630", q + n * 0.02, n, 5.5, 10.5, SP - 0.02); k.bolt(pnb, q + n * (SP + t + 0.08), n)
    return bm, n, e


def right(k):
    E, dn = lug(-1); c = (E[0] + E[1]) / 2; xw = c[0] - 49.0; yt = c[1] - 0.04; Hw = 62.0; ys = yt - Hw + 20.0; t = 9.0
    # 4: полка под бобышками, стенка вниз по задней стороне стенки 8, пазы 11 × 23 (фото 5160)
    bm = bmesh.new(); ch = lambda S: [(0, -57.5), (S, -57.5), (S, 47.5), (S - 10, 57.5), (0, 57.5)]
    bent(bm, [(c[0] + 22.0, yt), (xw, yt), (xw, yt - Hw)], 18.0, t, V(0, 0, c[2]), X_, Y_, lambda S: rpoly(ch(S), 1.5), lambda S: [circ(22.0, v, 5.6) for v in (-LUG_S, LUG_S)] + [slot(S - 20.0, v, 6.0, 5.5) for v in (-24.0, 24.0)])
    k.ob("bracket", "6219-11-5160", bm, "black")
    for q in E: k.bolt("01010-E1025", q + dn * (t + 0.08), dn, W10)
    # 8: плита вдоль ряда на стойках 1 и 2, стенка спереди; отверстия стенки — напротив пазов
    N = [V(xw, ys, c[2] + v) for v in (-24.0, 24.0)]; P, n, e = posts(-1); o = P[0][0]; tw = [(float((q - o) @ e), float((q - o) @ n)) for q in N]; tw.sort()
    hd, ud = V(float(-Z_ @ e), float(-Z_ @ n), 0), V(float(Y_ @ e), float(Y_ @ n), 0); A, B = V(*tw[0], 0), V(*tw[1], 0); g = lambda q, a, b: tuple((q + hd * a + ud * b)[:2]) + ("w",)
    TL, TR, BR = g(A, -18, 16), g(B, 18, 16), g(B, 18, -22); xf = xw - t - 0.04; xr = P[1][0][0] + 76.0
    pts = [(-74.0, xr, "b"), (74.0, xr, "b"), (74.0, 48.0, "w"), BR, TR, TL, (-74.0, 48.0, "w")]
    bm, n, e = base(k, -1, "6219-11-5140", t, xf, xr, (0, 1), dict(top=TR[1], pts=pts), [(q, 5.6) for q in N], [(xr - 18.0, -56.0), (xr - 52.5, -56.0)], 9.0, "01010-E1045")
    for q in N:
        L.FST.nut(bm, mv(V(xf - 0.02, q[1], q[2])), dv(-X_), 0.010, 0.008, conv=HF._bl); k.bolt("01010-E1035", V(xw + t + 0.06, q[1], q[2]), X_, W10)
    k.ob("bracket", "6219-11-5140", bm, "black")


def left(k):
    E, dn = lug(1); c = (E[0] + E[1]) / 2; _, _, a, up = axes(1); P, n, e = posts(1); t, T = 9.0, 12.0; i0 = 1
    xw = P[i0][0][0] - 40.0; q0 = c + dn * 0.04; yc = q0[1] - (q0[0] - xw) * math.tan(math.radians(OUT[1]["t"])); Hw = 92.0; r = q0 + a * 24.0
    # 1: полка вдоль трубы, стенка вниз с 4 отверстиями 60 × 34
    HW = [V(xw, y, c[2] + v) for y in (yc - 45.0, yc - 79.0) for v in (-30.0, 30.0)]; bm = bmesh.new()
    bent(bm, [(r[0], r[1]), (xw, yc), (xw, yc - Hw)], 18.0, t, V(0, 0, c[2]), X_, Y_, lambda S: rpoly([(0, -57.5), (S - 14.0, -57.5), (S, -43.5), (S, 57.5), (0, 57.5)], 5.0),
         lambda S: [circ(24.0, v, 5.6) for v in (-LUG_S, LUG_S)] + [circ(S - (q[1] - yc + Hw), q[2] - c[2], 5.6) for q in HW])
    k.ob("bracket", "6219-11-5130", bm, "black")
    for q in E: k.bolt("01010-E1035", q + dn * (t + 0.08), dn, W10)
    for q in HW: k.bolt("01010-E1035", q + X_ * (t + 0.04), X_, W10)
    # 11: плита 12 мм на стойках 2 и 3, пятиугольная стенка с 4 резьбами М10 (фото 5150)
    o = P[i0][0]; m = V(xw, yc - 62.0, c[2]); C = V(float((m - o) @ e), float((m - o) @ n), 0); hd, ud = V(float(Z_ @ e), float(Z_ @ n), 0), V(float(Y_ @ e), float(Y_ @ n), 0)
    g = lambda a_, b_: tuple((C + hd * a_ + ud * b_)[:2]) + ("w",); TL, TR, BR = g(-47, 32.5), g(47, 32.5), g(47, -32.5); xf = xw - T - 0.04; xr = P[i0 + 1][0][0] + 65.0
    pts = [(-49.0, xr, "b"), (68.0, xr, "b"), (68.0, 58.0, "w"), BR, TR, TL, (-29.0, 45.0, "w"), (-29.0, xf + 36.0, "b"), (-49.0, xf + 56.0, "b")]
    bm, n, e = base(k, 1, "6219-11-5150", T, xf, xr, (i0, i0 + 1), dict(top=TR[1], pts=pts), [(q, 4.25) for q in HW], [], 10.0, "01010-E1050"); k.ob("bracket", "6219-11-5150", bm, "steel")


def plates24(k):
    """24 ×2: поверх крышек 20 / 24 теплоэкрана (рис. 14), закрывают их окна; болты 25 — сквозь крышку в резьбу балки 17 (рис. 15, штрихом)."""
    import hd785_eng_shield as SH
    for z in (-SH.Z24, SH.Z24):
        o = V(SH.X17, SH.YS + SH.TB + SH.TS + 0.06, z); bm = bmesh.new(); L.plate(bm, o, Z_, X_, Y_, rpoly([(-27, -20.5), (27, -20.5), (27, 59.5), (-27, 59.5)], 3.0), 2.3, [(0, -12.5, 4.5), (0, 12.5, 4.5)]); k.ob("plate", "6219-11-9290", bm, "steel")
        for u in (-12.5, 12.5): k.bolt("01435-00816", o + X_ * u + Y_ * 2.34, Y_, into="shield_bracket@6219-11-9220", grip=SH.TS + 2.36); k.need("shield_cover_top@", o + X_ * u, -Y_, 4.6, SH.TS + 0.2, "проход болта 25")


def build(coll, M):
    k = K(coll, M, FIG, "out_")
    for s in (1, -1): connector(k, s)
    right(k); left(k); plates24(k)
