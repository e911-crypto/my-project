"""Komatsu HD785-7 — трубопроводы охлаждающей жидкости двигатель ↔ радиатор (22.12.2026).

Каталог: C0110-019005 (рис. 186), C0110-019006 поз. 1–13 (рис. 187), C0120-009001 поз. 1–13 (рис. 193), C0120-009002 (рис. 194),
B0000-015001 поз. 5, 6 (рис. 153). Линии бачка L3200 (019006 поз. 14–20, 009001 поз. 14–32) — вместе с бачком, здесь нет.

Схема 9JY03234: термостаты → два патрубка 6215-11-6180 / 6190 → рукава 83160 → трубы 82111 / 82121 → рукава 83110 → верхний бак (A);
воздухоотвод двигателя → рукава 09483-10316 → верхний бак; верхний бак (подпитка) → рукав 83190 → труба 82350 → рукав 83120 → колено 82160;
термостаты закрыты: корпус термостатов → 8A210 → рукав 83110 → труба 82222 → рукав 83110 → нижний бак (D);
нижний бак (E) → рукав 83150 → колено 82160 → труба насоса 6219-61-7130.

Замеры — docs/measure/cooling_C0110.md, «Партия 3». [М82] — вид сбоку 9JY03220 (2,829 мм/пкс выреза; z = 4,451 − (u − 205)·0,002829;
y = 3,218 − (v − 122)·0,002829). [56] — CAD-вид CWH13056, прямоугольная изометрия, 270 пкс/м, камера подогнана по патрубкам A, M, E и фланцу
колена (расхождение ≤ 7 пкс = 26 мм). Каждая точка трасс A, M, E взята с двух видов. Оси машины: x — влево (+), y — вверх, z — вперёд."""
import hashlib
import json
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_hose as HS  # noqa: E402
import hd785_hyd_lib as HL  # noqa: E402
import hd785_radiator as RAD  # noqa: E402
from hd785_frame import _bl  # noqa: E402

G5, G6, GC, GB, GH = "C0110-019005", "C0110-019006", "C0120-009001", "C0120-009002", "B0000-015001"
EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
SH = V(RAD.SHIFT)
STATE = os.path.join(HERE, "data", "coolant_hoses.json")

R60, R48, R114, WT = 0.03025, 0.0243, 0.05715, 0.0032                 # трубы Ø60,5 / 48,6 / 114,3: скобы 07283-36155 / 34949, [М82]; стенка 3,2 — ОЦЕНКА
HOSE = {"561-03-83110": (0.0605, 0.072, 0.220), "561-03-83160": (0.0605, 0.072, 0.490), "561-03-83150": (0.1143, 0.126, 0.288),
        "561-03-83190": (0.0486, 0.063, 0.205)}                       # внутр. Ø = Ø трубы, наруж. Ø и длина: фото komatsu.com (отношение L / Ø), [М82]
INS = 0.055                                                           # заход трубы в рукав: два хомута по 16 мм и край — ОЦЕНКА
AL, AR = V((0.5684, 2.993, RAD.Z_PE)) + SH, V((-0.5675, 2.993, RAD.Z_PE)) + SH    # торцы патрубков A (hd785_radiator.PORT_A)
PM = V((RAD.PORT_M[0], RAD.PORT_M[1], RAD.Z_PE)) + SH                 # торец патрубка подпитки
PE, PD = V((*RAD.PORT_E, RAD.Z_E)) + SH, V((*RAD.PORT_D, RAD.Z_E)) + SH
VENT = {s: V((*q, RAD.Z_PE)) + SH for s, q in zip((1, -1), RAD.VENT)}  # штуцеры воздухоотвода
# ---- трубы 3 / 4 (L.H. / R.H. симметричны: проверено на [56] с обеих сторон, расхождение ≤ 10 пкс)
Z_B1 = 4.111                                                          # перегиб 1: [М82] u 325; [56] (827; 384)
B2 = (0.389, 3.127, 3.843)                                            # перегиб 2: [М82] (421; 154), [56] (722; 430)
HOSE_LO = (0.080, 2.615, 3.687)                                       # нижний конец рукава 83160: [М82] (475; 335), [56] (612; 540)
HOSE_D = (0.499, 0.827, 0.258)                                        # ось рукава вверх (наружу, вверх, вперёд): длина 0,473 против 0,490 по фото
R_B1, R_B2 = 0.110, 0.095                                             # радиусы гибов — ОЦЕНКА (рис. 186)
# ---- кронштейны 5 (561-03-82620): стоят на крыше кожуха
ZBR, WBR, YBR0, YBR1, TBR = 4.345, 0.088, 3.0702, 3.266, 0.006        # [М82] u 227…258: z 4,301…4,389; низ v 175 = крыша кожуха 3,070; верх 3,246 + край отверстия
DZU, PIT60, LEG60 = 0.027, 0.0715, 0.055                              # две скобы на кронштейн (4 отверстия, рис. 187 вид «b»), шаг концов, вылет «55» в номере 07283-36155
PIT48, LEG48 = 0.0595, 0.049                                          # 07283-34949: труба 49, вылет 49
FOOT, DZF = 0.045, 0.028                                              # лапка наружу, болты М12 — ОЦЕНКА
# ---- труба 15 (82350) и рукав 83120
M1, M2, M3 = (4.270,), (-0.774, 3.100, 4.158), (-0.779, 2.970, 4.163)  # перегибы и низ: [56] (905; 393), (884; 443), (882; 470); рис. 186 — два гиба
POST = tuple(V((x, y, 0.0)) for x, y in ((-0.732, 2.695), (-0.793, 2.294), (-0.659, 1.905)))      # стойки кожуха: [М82] сзади (1250; 762), (1264; 855), (1233; 945)
L_POST = 0.105                                                        # длина стоек: рукав на [56] на 0,095…0,126 м за плитой кожуха
R_H12 = 0.0315                                                        # рукав 83120 наружный Ø63 (как 83190)
LF_P = 0.049                                                          # клипса 23S-61-12230: от оси рукава до болта — ОЦЕНКА (рис. 187: лапка вверх-внутрь)
# ---- колено 82160
Y_T, Z_T, R_E, FL_E = 1.229, 4.083, 0.360, 0.074                      # боковой патрубок [М82] (335; 825); гиб 45° R 0,36; прямой участок у фланца
FE_C, FE_N = V((-0.457, 1.294, 3.659)), V((0, 1, -1)).normalized()    # центр и нормаль фланца к трубе насоса: [М82] (485; 802), [56] (690; 960)
FE_S, FE_B, FE_T = 0.150, 0.0565, 0.020                               # фланец 150 × 150 ([56]: 0,153), болты М12 по квадрату 113 — ОЦЕНКА, толщина 20
# ---- перепускная линия D
D_LINE = ((2.43, 3.715), (1.60, 4.100))                               # [С] GEN00119 стр. 19: ось наклонного участка (y, z)
X_D2 = 0.671                                                          # верх наклонного участка по x: рис. 194 (57 пкс / 645 пкс/м ближе к двигателю)
F_UB, X_ARM = 0.52, 0.210                                             # место скоб на наклонном участке, вылет кронштейна 82450 (рис. 194: 136 пкс)


def _iface():
    """Точки двигателя: берутся из модулей двигателя (оси двигателя → машина), пока их нет — по [М82] / [С]."""
    import hd785_engine_pose as EP
    k = V(HOSE_D).normalized(); d = {}
    try:
        import hd785_thermostat as TH
    except Exception:
        TH = None
    oe = getattr(TH, "OUTLET_END", None); by = getattr(TH, "BYPASS_PORT", None)
    for s, n in ((1, "L"), (-1, "R")):
        if oe:
            d[n] = (V(EP.pt(*oe[n][0])), V(EP.vec(*oe[n][1])).normalized())
        else:
            t = V((s * k.x, k.y, k.z)); d[n] = (V((s * HOSE_LO[0], HOSE_LO[1], HOSE_LO[2])) + t * INS, t)
    try:                                                                # штуцеры 34 тройника воздухоотвода на кронштейне 27 (рис. 12, hd785_eng_water)
        from hd785_eng_water import VENT_HOSE_END as VE
        for n in "LR":
            d["V" + n] = (V(EP.pt(*VE[n][0])), V(EP.vec(*VE[n][1])).normalized())
    except Exception:
        for s, n in ((1, "L"), (-1, "R")):
            d["V" + n] = (V((s * 0.024, 2.716, 3.647)), EY.copy())
    d["B"] = (V(EP.pt(*by[0])), V(EP.vec(*by[1])).normalized()) if by else (V((0.180, D_LINE[0][0], D_LINE[0][1])), EX.copy())
    return d


# ================================================================ детали
def tube(coll, M, tag, pn, fig, pts, R, ro, beads=(True, True), extra=None):
    """Стальная труба: трасса с дугами R, валики под рукав на концах (R_v = ro + 2,2 мм, 14 мм от торца — ОЦЕНКА)."""
    C = HL.polyline(pts, R, 14) if R else [V(p) for p in pts]; bm = bmesh.new(); q = [C[0]]
    for a, b in zip(C, C[1:]):                                          # прямые участки гуще — длинные треугольники ломают блик
        n = max(1, int((b - a).length / 0.05)); q += [a.lerp(b, k / n) for k in range(1, n + 1)]
    HL.pipe(bm, q, ro, ro - WT, 40)
    for on, p, t in ((beads[0], C[0], (C[1] - C[0]).normalized()), (beads[1], C[-1], (C[-2] - C[-1]).normalized())):
        if on:
            X.rev(bm, p + t * 0.010, t, [(ro - 0.0004, 0.0), (ro + 0.0016, 0.0015), (ro + 0.0022, 0.004), (ro + 0.0016, 0.0065), (ro - 0.0004, 0.008)], 40)
    if extra:
        extra(bm)
    o = X.obj(coll, M, tag, pn, fig, bm, "hyd_tube"); o["route"] = json.dumps([[round(c, 5) for c in p] for p in C]); return o, C


def hose_short(coll, M, tag, pn, fig, a, da, b, db, ro=None, ri=None):
    """Короткий рукав от точки a (касательная da) к b (касательная db): плавная кубическая ось — вставка между двумя жёсткими трубами."""
    ri, ro = (HOSE[pn][0] / 2, HOSE[pn][1] / 2) if ri is None else (ri, ro); L = (b - a).length; T0, T1 = da.normalized() * L, db.normalized() * L; P = []
    for k in range(33):
        t = k / 32; P.append(a * (2 * t ** 3 - 3 * t * t + 1) + T0 * (t ** 3 - 2 * t * t + t) + b * (3 * t * t - 2 * t ** 3) + T1 * (t ** 3 - t * t))
    return hose_body(coll, M, tag, pn, fig, P, ri, ro), P


def hose_body(coll, M, tag, pn, fig, P, ri, ro):
    """Рукав: внутренний слой, армирование (нить), наружный слой — отдельными слоями в разрезе; наружная сетка — одна деталь каталога."""
    w = ro - ri; r1, r2 = ri + 0.38 * w, ri + 0.62 * w; q = HL.Part(coll, M, tag, pn, fig)
    HL.pipe(q.add("hyd_hose", 1200.0), P, ro, r2, 40); HL.pipe(q.add("hyd_wire", 1400.0), P, r2 - 2e-5, r1 + 2e-5, 40); HL.pipe(q.add("hyd_rubber", 1200.0), P, r1, ri, 40)
    o = q.done(); L = sum((c - b).length for b, c in zip(P, P[1:])); R = min(_radius(P[i - 1], P[i], P[i + 1]) for i in range(1, len(P) - 1))
    o["hose"] = json.dumps({"ID_mm": round(2000 * ri, 1), "OD_mm": round(2000 * ro, 1), "len_mm": round(1000 * L), "R_min_mm": round(1000 * min(R, 99.0))}); return o


def _radius(a, b, c):
    s = (b - a).cross(c - b).length; return (b - a).length * (c - b).length * (c - a).length / (2 * s) if s > 1e-12 else 99.0


def tclamp(coll, M, fig, pn, p, t, r, up, w=0.019, th=0.0009):
    """Хомут 07299: стальная лента с двумя петлями, цапфами и болтом М8 с гайкой по касательной (рис. 194 крупно). Одна деталь."""
    t = V(t).normalized(); u = V(up); u = (u - t * u.dot(t)).normalized(); e = t.cross(u); bm = bmesh.new(); r += 0.0002
    X.rev(bm, p - t * (w / 2), t, [(r, 0.0), (r + th, 0.0), (r + th, w), (r, w)], 56)
    h, g = r + 0.0085, 0.013                                            # ось болта над лентой, полурасстояние между цапфами
    for s in (-1, 1):
        c = p + u * h + e * (s * g); X.rev(bm, c - t * (w / 2), t, [(0.0, 0.0), (0.0058, 0.0), (0.0058, w), (0.0, w)], 16)     # цапфа поперёк ленты
        X.plate(bm, p + e * (s * g) - t * (w / 2) + u * (r - 0.0005), e, u, t, [(-0.0052, 0.0), (0.0052, 0.0), (0.0052, 0.008), (-0.0052, 0.008)], w, r=0.0004)
    a = p + u * h - e * (g + 0.0055); FST.stud(bm, a - e * 0.002, e, 0.008, 2 * g + 0.030, conv=_bl); FST.hex_body(bm, a - e * 0.0053, e, 0.0065, 0.0053, conv=_bl)
    FST.nut(bm, p + u * h + e * (g + 0.0058), e, 0.008, 0.0065, conv=_bl)
    return X.obj(coll, M, "clamp", pn, fig, bm, "hyd_zinc")


def wclamp(coll, M, fig, pn, p, t, r, up, w=0.0127, th=0.0007):
    """Хомут 07281: лента с червячным винтом в корпусе (рис. 186 поз. 17). Одна деталь."""
    t = V(t).normalized(); u = V(up); u = (u - t * u.dot(t)).normalized(); e = t.cross(u); bm = bmesh.new(); r += 0.0002; k = min(1.0, r / 0.02)
    X.rev(bm, p - t * (w / 2), t, [(r, 0.0), (r + th, 0.0), (r + th, w), (r, w)], 48); lb = 0.016 * k
    X.boxv(bm, p + u * (r + 0.0003) - e * (lb / 2) - t * (w / 2 - 0.0005), e, u, t, lb, 0.010 * k, w - 0.001)
    X.rev(bm, p + u * (r + 0.0055 * k) - e * (lb / 2 + 0.006), e, [(0.0, 0.0), (0.0034, 0.0), (0.0034, lb + 0.012), (0.0, lb + 0.012)], 16)
    FST.hex_body(bm, p + u * (r + 0.0055 * k) - e * (lb / 2 + 0.010), e, 0.0040, 0.0045, conv=_bl)
    return X.obj(coll, M, "clamp", pn, fig, bm, "hyd_zinc")


def clamps(coll, M, fig, pn, P, r, up, worm=False, n=2, ends=(0, 1)):
    """По n хомутов на конец рукава с осью P; замки соседних — вразбежку."""
    from mathutils import Matrix
    out = []; w = 0.0127 if worm else 0.019
    for e in ends:
        q = P if e == 0 else P[::-1]; S = [0.0]
        for a, b in zip(q, q[1:]):
            S.append(S[-1] + (b - a).length)
        for k in range(n):
            s = 0.004 + w / 2 + k * (w + 0.004); i = max(j for j in range(len(S) - 1) if S[j] <= s); t = (q[i + 1] - q[i]).normalized(); c = q[i] + t * (s - S[i])
            d = Matrix.Rotation(math.radians(55.0 * k), 3, _t(t)) @ V(up)
            out.append((wclamp if worm else tclamp)(coll, M, fig, pn, c, t if e == 0 else -t, r, d))
    return out


def _t(t):
    return V(t)


def ubolt_on(coll, M, fig, pn, c, t, n, od, pit, leg, pack, extra=()):
    """Скоба на трубе (центр c, ось t, концы вдоль n); pack — толщина пакета под гайкой каждого конца (плита + лапки клипсы)."""
    o, ax = HL.ubolt(coll, M, fig, pn, c, t, n, od, pit, 0.010, leg); out = [o]; n = V(n).normalized()
    for k, a in enumerate(ax):
        out += X.nut_w(coll, M, G5 if fig == G5 else fig, "01597-01009", "01643-31032", 0.010, a + n * (od / 2 + pack[k]), n, t=0.0088, wt=0.0021)
    return out, ax


def bracket5(coll, M, s):
    """Кронштейн 561-03-82620: пластина 88 × 196 × 6 снаружи трубы, 4 отверстия под две скобы, лапка наружу на крышу кожуха, 2 болта М12×25."""
    x0 = s * (0.568 + R60); bm = bmesh.new(); A = [abs(AL.y - YBR0) + q * PIT60 / 2 for q in (1, -1)]
    Q = X.path2([(FOOT, 0.0), (0.0, 0.0), (0.0, YBR1 - YBR0)], [0.0135], 6); S = Q[-1][0]; s0 = S - (YBR1 - YBR0)
    hs = [X.circ(FOOT - 0.022, z, 0.0068, 20) for z in (-DZF, DZF)] + [X.circ(s0 + a, z, 0.0055, 20) for a in A for z in (-DZU, DZU)]
    X.bent(bm, X.rpoly(X.rect(0, -WBR / 2, S, WBR / 2), 0.010, 4), hs, TBR, Q, lambda a, b, v: V((x0 + s * (a + TBR), YBR0 + b, ZBR + v)), r=0.0008)          # толщина листа уходит к трубе — сдвиг наружу на лист
    bb = [v.co for v in bm.verts]; lo = min(v.z for v in bb)
    if abs(lo - YBR0) > 1e-4:                                           # толщина ушла вниз — поднять на крышу
        for v in bm.verts:
            v.co.z += YBR0 - lo
    o = X.obj(coll, M, "bracket", "561-03-82620", G5, bm, "hyd_tube"); out = [o]
    for z in (-DZF, DZF):
        out += X.bolt(coll, M, G5, "01010-81225", "01643-31232", 0.012, 0.025, V((x0 + s * 0.028, YBR0 + TBR, ZBR + z)), EY, 0.0032)
    return out, x0


def plate7(coll, M, c, n, e, pit):
    """Пластина 569-54-41380: 96 × 28 × 4,5 с двумя отверстиями — подкладка под гайки скобы на трубе (рис. 187 поз. 7)."""
    bm = bmesh.new(); h = pit / 2 + 0.012
    X.plate(bm, c, e, n.cross(e), n, X.rpoly(X.rect(-h, -0.014, h, 0.014), 0.005, 4), 0.0045, [X.circ(q * pit / 2, 0.0, 0.0055, 20) for q in (1, -1)], r=0.0006)
    return X.obj(coll, M, "plate", "569-54-41380", G6, bm, "hyd_zinc")


def vent_clip(coll, M, fig, pn, bolt_p, n, d, t):
    """Клипса 04434-5251x с втулкой 07095-30318 на рукаве Ø18: лапки на оси болта bolt_p (плоскость под лапками, нормаль n), петля в сторону d.
    Возвращает объекты и центр рукава."""
    n, d = V(n).normalized(), V(d).normalized(); r = 0.0132; c = bolt_p + d * 0.033 + n * 0.0026
    o, _, nn = HL.pclip(coll, M, fig, pn, c, d.cross(n) if d.cross(n).dot(V(t)) > 0 else n.cross(d), -d, r, 0.020, 0.0022, 0.033, 0.0055)
    q = HL.cushion(coll, M, fig if fig == G5 else G5, "07095-30318", c, d.cross(n), 0.0180, 0.020, 0.0042); return [o, q], c


# ================================================================ длинные рукава — упругий стержень
def solve_long(key, A, dA, B, dB, L, clampsL, via, ri, ro, mbr, tang=True, straight=None):
    """Форма длинного рукава с точками закрепления (hd785_hose.solve), кэш — data/coolant_hoses.json."""
    from scipy.interpolate import PchipInterpolator
    b = lambda q: np.array(_bl(V(q))[:]); sp = HS.Spec("R1", 16); sp.ID, sp.OD, sp.mbr = 2 * ri, 2 * ro, mbr
    cond = json.dumps([[round(float(c), 5) for c in q] for q in (A, dA, B, dB)] + [round(L, 5), ri, ro] + [[round(s, 4)] + [round(float(c), 5) for c in p] + [round(float(c), 4) for c in d] for s, p, d in clampsL] + [tang, straight])
    h = hashlib.md5(cond.encode()).hexdigest(); S = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if S.get(key, {}).get("h") != h:
        st = straight or 1.5 * sp.OD; Q = np.array([b(A), b(A) + b(dA) * st] + [b(p) for p in via] + [b(B) + b(dB) * st, b(B)]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        ds = min(0.014, sp.OD * 0.6); X0 = PchipInterpolator(t, Q, axis=0)(np.linspace(0, t[-1], int(math.ceil(L / ds)) + 1))
        P, _ = HS.solve(b(A), b(dA), b(B), b(dB), L, sp, clamps=[(s / L, b(p), b(d) if tang else None) for s, p, d in clampsL], ds=ds, iters=3000, straight=st, X_init=X0)
        S[key] = {"h": h, "pts": [[round(float(c), 6) for c in p] for p in P]}; json.dump(S, open(STATE, "w"), ensure_ascii=False)
    P = np.array(S[key]["pts"]); from scipy.interpolate import CubicSpline
    sc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; P = CubicSpline(sc, P, axis=0)(np.linspace(0, sc[-1], int(sc[-1] / 0.010)))
    return [V((p[0], p[2], -p[1])) for p in P]


def _arc(pts, dirs):
    """Длина плавной кривой (кубические звенья Эрмита с заданными касательными) до каждой точки: места хомутов по длине рукава."""
    s = [0.0]
    for a, b, da, db in zip(pts, pts[1:], dirs, dirs[1:]):
        L = (b - a).length; T0, T1 = da.normalized() * L, db.normalized() * L; q = V(a); u = 0.0
        for k in range(1, 41):
            t = k / 40; r = a * (2 * t ** 3 - 3 * t * t + 1) + T0 * (t ** 3 - 2 * t * t + t) + b * (3 * t * t - 2 * t ** 3) + T1 * (t ** 3 - t * t); u += (r - q).length; q = r
        s.append(s[-1] + u)
    return s


# ================================================================ линии
def line_A(coll, M, s, IF):
    """Верхняя линия: рукав 83110, труба 82111 / 82121 с кронштейном 5, рукав 83160 до патрубка двигателя, рукав воздухоотвода."""
    out = []; A = AL if s > 0 else AR; E, dE = IF["L" if s > 0 else "R"]; pn = "561-03-82111" if s > 0 else "561-03-82121"
    z0 = A.z + INS; z1 = z0 - HOSE["561-03-83110"][2]                    # рукав 1 от z0 до z1
    o, P = hose_short(coll, M, "hose", "561-03-83110", G5, V((A.x, A.y, z0)), -EZ, V((A.x, A.y, z1)), -EZ); out += [o] + clamps(coll, M, G5, "07299-00080", P, 0.036, V((s * 0.6, 0.8, 0)))
    b1 = V((A.x, A.y, Z_B1)); b2 = V((s * B2[0], B2[1], B2[2])); top = E - dE * INS + dE * HOSE["561-03-83160"][2]; dt = (b2 - (top - dE * INS)).normalized()
    te = b2 - dt * ((b2 - top).length + INS)                             # низ трубы: на INS внутри рукава 5
    o, C = tube(coll, M, "tube_up", pn, G5, [V((A.x, A.y, z1 + INS)), b1, b2, te], [R_B1, R_B2], R60); out.append(o)
    o, P = hose_short(coll, M, "hose", "561-03-83160", GC, te + dt * INS, -dt, E - dE * INS, -dE); out += [o] + clamps(coll, M, GC, "07299-00080", P, 0.036, V((s, 0.3, 0.4)))
    br, x0 = bracket5(coll, M, s); out += br; n = EX * s; xo = x0 + s * TBR
    cl, cv = vent_clip(coll, M, G5, "04434-52511", V((xo, A.y + PIT60 / 2, ZBR - DZU)), n, EY, -EZ); out += cl
    for dz, w in ((DZU, 0.0), (-DZU, 0.0049)):
        q, _ = ubolt_on(coll, M, G5, "07283-36155", V((A.x, A.y, ZBR + dz)), EZ, n, 2 * R60, PIT60, LEG60, _pack(V((A.x, A.y, ZBR + dz)), EZ, n, TBR, w), ()); out += q
    # ---- скобы на трубе с пластинами 7 / кронштейном 8 и клипсами воздушного рукава
    vc = [cv]; d1 = (b2 - b1).normalized(); m = -n if s > 0 else n
    c1 = b1 + d1 * 0.125; q, c = _tube_ubolt(coll, M, c1, d1, m); out += q; vc.append(c)
    d2 = (te - b2).normalized(); c2 = b2 + d2 * min(0.075, (te - b2).length - INS - 0.020)
    if s < 0:
        q, c = _tube_ubolt(coll, M, c2, d2, m)
    else:
        q, c = _bracket8(coll, M, c2, d2, m)
    out += q; vc.append(c)
    # ---- рукав воздухоотвода 09483-10316 (Ø18 / 9,5, 1,6 м)
    A0 = VENT[s] + EZ * 0.030; B0, dB = IF["VL" if s > 0 else "VR"]; L = 1.600; dirs = [-EZ, d1, d2]; sL = _arc([A0] + vc + [B0], [-EZ] + dirs + [-dB])
    cls = [(sL[i + 1], vc[i], dirs[i]) for i in range(3)]; print("воздухоотвод %+d: по трассе %.3f м, рукав %.3f" % (s, sL[-1], L))
    P = solve_long("vent_%s" % ("L" if s > 0 else "R"), A0, -EZ, B0, dB, L, cls, vc, 0.00475, 0.009, 0.10, tang=True)
    o = hose_body(coll, M, "hose_vent", "09483-10316", G6, P, 0.00475, 0.009); out.append(o); out += clamps(coll, M, G6, "07281-10197", P, 0.009, V((s, 0.5, 0)), True)
    return out


def _pack(c, t, n, base, extra):
    """Толщина пакета под гайками: у верхнего конца скобы — ещё лапки клипсы."""
    e = V(t).cross(V(n)).normalized(); return (base, base + extra) if e.y > 0 else (base + extra, base)


def _tube_ubolt(coll, M, c, t, m):
    """Скоба 07283-36155 на трубе «в воздухе»: пластина 7 со стороны m, под верхней гайкой — клипса воздушного рукава."""
    n = (m - t * m.dot(t)).normalized(); e = t.cross(n).normalized(); s = 1 if e.y > 0 else -1; b = c + n * R60; o = [plate7(coll, M, b, n, e, PIT60)]
    cl, cv = vent_clip(coll, M, G5, "04434-52511", b + n * 0.0045 + e * (s * PIT60 / 2), n, e * s, t); o += cl
    q, _ = ubolt_on(coll, M, G5, "07283-36155", c, t, n, 2 * R60, PIT60, LEG60, _pack(c, t, n, 0.0045, 0.0049)); return o + q, cv


def _bracket8(coll, M, c, t, m):
    """Кронштейн 561-61-84490 на конце трубы 82111 под скобой: полоса 150 × 30 × 6, на дальнем конце приварная гайка М12, клипса 04434-52512, болт М12×20."""
    n = (m - t * m.dot(t)).normalized(); e = t.cross(n).normalized(); e = e if e.y > 0 else -e; b = c + n * R60; h = PIT60 / 2; f = n.cross(e); bm = bmesh.new(); u = h + 0.040
    X.plate(bm, b, e, f, n, X.rpoly(X.rect(-h - 0.012, -0.015, u + 0.014, 0.015), 0.007, 4), 0.006, [X.circ(q * h, 0.0, 0.0055, 20) for q in (1, -1)] + [X.circ(u, 0.0, 0.0052, 24)], r=0.0008)
    FST.nut(bm, b + e * u + n * 0.0001, -n, 0.012, 0.0096, conv=_bl)
    o = [X.obj(coll, M, "bracket", "561-61-84490", G6, bm, "hyd_zinc")]
    cl, cv = vent_clip(coll, M, G6, "04434-52512", b + n * 0.006 + e * u, n, e, t); o += cl
    o += X.bolt(coll, M, G6, "01010-81220", "01643-31232", 0.012, 0.020, b + n * 0.0109 + e * u, n, 0.0032)
    q, _ = ubolt_on(coll, M, G5, "07283-36155", c, t, n, 2 * R60, PIT60, LEG60, (0.006, 0.006)); return o + q, cv


def line_M(coll, M):
    """Подпитка: рукав 83190, труба 82350 с кронштейном 82360, рукав 83120 на трёх клипсах, верхний патрубок колена 82160."""
    out = []; z0 = PM.z + INS; z1 = z0 - HOSE["561-03-83190"][2]
    o, P = hose_short(coll, M, "hose", "561-03-83190", G5, V((PM.x, PM.y, z0)), -EZ, V((PM.x, PM.y, z1)), -EZ); out += [o] + clamps(coll, M, G5, "07281-10709", P, 0.0315, V((0.5, 0.8, 0)), True)
    b1, b2, b3 = V((PM.x, PM.y, M1[0])), V(M2), V(M3)
    o, C = tube(coll, M, "tube_feed", "561-03-82350", G5, [V((PM.x, PM.y, z1 + INS)), b1, b2, b3], [0.075, 0.075], R48); out.append(o)
    # кронштейн 16: пятиугольная пластина снаружи трубы (−x), лапка на крышу кожуха, 2 болта, 2 скобы 07283-34949
    x0 = PM.x - R48; zc = 4.352; bm = bmesh.new(); top = PM.y + PIT48 / 2 + 0.013; h = top - YBR0; w = 0.080
    Q = X.path2([(0.040, 0.0), (0.0, 0.0), (0.0, h)], [0.0135], 6); S = Q[-1][0]; s0 = S - h; g = PM.y - YBR0
    poly = [(0.0, -w / 2 + 0.006), (s0 + 0.02, -w / 2), (S - 0.045, -w / 2), (S, -w / 2 + 0.030), (S, w / 2), (s0 + 0.02, w / 2), (0.0, w / 2 - 0.006)]
    hs = [X.circ(0.018, z, 0.0068, 20) for z in (-0.024, 0.024)] + [X.circ(s0 + g + q * PIT48 / 2, z, 0.0055, 20) for q in (1, -1) for z in (0.004, 0.028)]
    X.bent(bm, X.rpoly(poly, 0.006, 3), hs, TBR, Q, lambda a, b, v: V((x0 - a - TBR, YBR0 + b, zc + v)), r=0.0008); lo = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z += YBR0 - lo
    out.append(X.obj(coll, M, "bracket", "561-03-82360", G5, bm, "hyd_tube"))
    for z in (-0.024, 0.024):
        out += X.bolt(coll, M, G5, "01010-81225", "01643-31232", 0.012, 0.025, V((x0 - 0.028, YBR0 + TBR, zc + z)), EY, 0.0032)
    for z in (0.004, 0.028):
        q, _ = ubolt_on(coll, M, G5, "07283-34949", V((PM.x, PM.y, zc + z)), EZ, -EX, 2 * R48, PIT48, LEG48, (TBR, TBR)); out += q
    # рукав 83120: от трубы 15 до патрубка колена, клипсы на стойках кожуха
    d3 = (b3 - b2).normalized(); a = b3 - d3 * INS; pb = V((PE.x, Y_T, Z_T)); e = pb - EY * INS; cc = []; ps = post_ends(); dirs = []
    for i, p in enumerate(ps):
        nx = [V((-0.05, -1, 0.05)), V((0.10, -1, 0.0)), V((0.45, -1, -0.02))][i].normalized(); f = V((-1, 0, 0)); f = (f - nx * f.dot(nx)).normalized()
        c = p + f * LF_P - _back() * 0.0; cc.append(c + _back() * 0.0041); dirs.append(nx)
    via = cc; sL = _arc([a] + cc + [e], [d3] + dirs + [-EY]); L = sL[-1] * 1.006                               # длина 83120 в каталоге не указана — по трассе
    P = solve_long("feed", a, d3, e, EY, L, [(sL[i + 1], cc[i], dirs[i]) for i in range(3)], via, R48, R_H12, 0.25, tang=False, straight=INS)
    out.append(hose_body(coll, M, "hose_feed", "561-03-83120", G6, P, R48, R_H12)); out += clamps(coll, M, G5, "07281-10709", P, R_H12, V((0.6, 0.2, -0.8)), True)
    for i, p in enumerate(ps):
        j = min(range(1, len(P) - 1), key=lambda q: (P[q] - cc[i]).length); t = (P[j + 1] - P[j - 1]).normalized(); c = P[j]; f = p + _back() * 0.0046 - c; f = f - t * f.dot(t)
        o, _, _ = HL.pclip(coll, M, G6, "23S-61-12230", c, t if t.cross(f).dot(_back()) > 0 else -t, f, R_H12 + 0.0052, 0.025, 0.0026, f.length, 0.0066); out.append(o)
        q = HL.Part(coll, M, "grommet", "561-61-85540", G6); HL.lathe(q.add("hyd_rubber", 1250.0), c, t, [(R_H12 + 0.0002, -0.017), (R_H12 + 0.0070, -0.017), (R_H12 + 0.0070, -0.0135), (R_H12 + 0.0050, -0.0135),
                 (R_H12 + 0.0050, 0.0135), (R_H12 + 0.0070, 0.0135), (R_H12 + 0.0070, 0.017), (R_H12 + 0.0002, 0.017)], 40, True); out.append(q.done())
        out += X.bolt(coll, M, G6, "01010-81220", "01643-31232", 0.012, 0.020, p + _back() * 0.0077, _back(), 0.0032)
    return out


def _back():
    """Нормаль плиты кожуха назад."""
    return -V(RAD.AXF)


def post_ends():
    """Торцы стоек кожуха (машина): точка на задней грани плиты + L_POST назад."""
    n = V(RAD.AXF); r = V(RAD.RC) + SH; out = []
    for p in POST:
        z = r.z - ((p.y - r.y) * n.y) / n.z; out.append(V((p.x, p.y, z)) + _back() * L_POST)
    return out


def roof_bolts():
    """Болты кронштейнов 5 и 16 в крыше кожуха (x, z машины): приварные гайки М12 под листом."""
    out = [(s * (0.568 + R60 + 0.028), ZBR + z) for s in (1, -1) for z in (-DZF, DZF)]; return out + [(PM.x - R48 - 0.028, 4.352 + z) for z in (-0.024, 0.024)]


def line_E(coll, M):
    """Нижний патрубок E → рукав 83150 → колено 82160 (гиб 45° R 0,36, фланец под трубу насоса, боковой патрубок подпитки, кран слива)."""
    out = []; z0 = PE.z + INS; z1 = z0 - HOSE["561-03-83150"][2]; a = V((PE.x, PE.y, z1 + INS))
    o, P = hose_short(coll, M, "hose", "561-03-83150", GC, V((PE.x, PE.y, z0)), -EZ, V((PE.x, PE.y, z1)), -EZ); out += [o] + clamps(coll, M, GC, "07299-00130", P, 0.063, V((-0.5, 0.8, 0)))
    n = FE_N; b = FE_C - n * ((FE_C.y - PE.y) / n.y)                       # вершина гиба на оси патрубка E
    C = HL.polyline([a, V((PE.x, PE.y, b.z)), FE_C - n * 0.004], [R_E], 24); bm = bmesh.new(); q = [C[0]]
    for p0, p1 in zip(C, C[1:]):
        k = max(1, int((p1 - p0).length / 0.04)); q += [p0.lerp(p1, i / k) for i in range(1, k + 1)]
    HL.pipe(bm, q, R114, R114 - 0.004, 56)
    t = -EZ; X.rev(bm, a + t * 0.010, t, [(R114 - 0.0004, 0.0), (R114 + 0.002, 0.0018), (R114 + 0.0028, 0.0048), (R114 + 0.002, 0.0078), (R114 - 0.0004, 0.0096)], 56)
    ev = EX.cross(n).normalized(); e0 = FE_C - n * FE_T; hb = [(i * FE_B, j * FE_B) for i in (1, -1) for j in (1, -1)]
    X.plate(bm, e0, EX, ev, n, X.rpoly(X.rect(-FE_S / 2, -FE_S / 2, FE_S / 2, FE_S / 2), 0.016, 5), FE_T, [X.circ(0, 0, R114 - 0.004, 48)] + [X.circ(u, v, 0.0068, 24) for u, v in hb], r=0.0012)
    X.rev(bm, e0, -n, [(R114 - 0.0005, -0.0005), (R114 + 0.007, -0.0005), (R114 + 0.0005, 0.007), (R114 - 0.0005, 0.007)], 56)            # сварной шов у фланца
    HL.pipe(bm, [V((PE.x, PE.y + R114 - 0.006, Z_T)), V((PE.x, Y_T, Z_T))], R48, R48 - WT, 36)                                             # боковой патрубок
    X.rev(bm, V((PE.x, Y_T - 0.018, Z_T)), EY, [(R48 - 0.0004, 0.0), (R48 + 0.0016, 0.0015), (R48 + 0.0022, 0.004), (R48 + 0.0016, 0.0065), (R48 - 0.0004, 0.008)], 36)
    X.rev(bm, V((PE.x, PE.y - R114 + 0.004, Z_T)), -EY, [(0.0095, 0.0), (0.0165, 0.0), (0.0165, 0.020), (0.0095, 0.020)], 32)              # бобышка крана
    out.append(X.obj(coll, M, "elbow_low", "561-03-82160", GC, bm, "hyd_tube"))
    out.append(HL.oring(coll, M, GC, "07000-12120", FE_C - n * 0.0002, n, 0.0628, 0.0050))
    for u, v in hb:
        out += X.bolt(coll, M, GC, "01010-81240", "01643-31232", 0.012, 0.040, e0 + EX * u + ev * v, -n, 0.0032)
    out += drain(coll, M, V((PE.x, PE.y - R114 + 0.004 - 0.020, Z_T))); return out


def drain(coll, M, p):
    """Кран 195-03-13540 (рис. 193 поз. 7), трубка слива 62660 с хомутом 07280-03223: корпус с шестигранником, рукоятка, штуцер назад."""
    q = HL.Part(coll, M, "valve_drain", "195-03-13540", GC); b = q.add("hyd_steel", 8500.0); d = -EY; c = p + d * 0.022
    HL.lathe(b, p + EY * 0.012, d, [(0.0, 0.0), (0.0091, 0.0), (0.0091, 0.012), (0.0, 0.012)], 24, False); HL.hexa(b, p, d, 0.024, 0.010); HL.lathe(b, p + d * 0.010, d, [(0.0, 0.0), (0.0125, 0.0), (0.0135, 0.003), (0.0135, 0.021), (0.011, 0.024), (0.0, 0.024)], 28, False)
    HL.lathe(b, c - EZ * 0.008, -EZ, [(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.012), (0.0100, 0.014), (0.0088, 0.020), (0.0100, 0.022), (0.0084, 0.032), (0.0, 0.032)], 24, False)
    HL.lathe(b, c + EX * 0.010, EX, [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.014), (0.0045, 0.016), (0.0045, 0.022), (0.0, 0.022)], 20, False)
    X.plate(q.add("hyd_steel", 8500.0), c + EX * 0.030, EY, EZ, EX, X.stadium(0.0, 0.0, 0.042, 0.012, math.radians(35.0)), 0.003, r=0.0008); out = [q.done()]
    s = c - EZ * 0.018; P = HL.polyline([s, s - EZ * 0.062, s - EZ * 0.066 - EY * 0.255], [0.050], 14); out.append(hose_body(coll, M, "tube_drain", "561-03-62660", GC, P, 0.0086, 0.0120))
    out.append(wclamp(coll, M, GC, "07280-03223", s - EZ * 0.010, -EZ, 0.0120, EY)); return out


def line_D(coll, M, IF):
    """Перепуск: рукав 83110 у нижнего бака (рис. 193 поз. 10), труба 82222, кронштейн 82450 с двумя скобами, рукав 83110 к патрубку 8A210."""
    out = []; z0 = PD.z + INS; z1 = z0 - HOSE["561-03-83110"][2]; p, d = IF["B"]
    o, P = hose_short(coll, M, "hose", "561-03-83110", GC, V((PD.x, PD.y, z0)), -EZ, V((PD.x, PD.y, z1)), -EZ); out += [o] + clamps(coll, M, GC, "07299-00080", P, 0.036, V((-0.6, 0.8, 0)))
    (y2, za), (y1, zb) = D_LINE; k = (za - zb) / (y2 - y1); lz = lambda y: za + (y - y2) * k
    d1 = V((PD.x, PD.y, lz(PD.y))); d2 = V((X_D2, p.y, p.z)); e8 = p + d * 0.110                                # свободный конец патрубка 8A210 (длина 110 — рис. 153)
    h0 = e8 - d * INS; h1 = h0 + d * HOSE["561-03-83110"][2]
    o, P = hose_short(coll, M, "hose", "561-03-83110", GH, h0, d, V((h1.x, d2.y, d2.z)), EX); out += [o] + clamps(coll, M, GH, "07299-00080", P, 0.036, V((0, 0.8, 0.6)))
    o, C = tube(coll, M, "tube_bypass", "561-03-82222", GB, [V((PD.x, PD.y, z1 + INS)), d1, d2, V((h1.x - INS, d2.y, d2.z))], [0.100, 0.100], R60); out.append(o)
    t = (d1 - d2).normalized(); c = d2.lerp(d1, F_UB); n = V((0, 0, -1)); n = (n - t * n.dot(t)).normalized(); e = t.cross(n).normalized(); e = e if e.x > 0 else -e     # скобы: концы назад, за трубой пластина
    # кронштейн 82450: пластина за трубой (4 отверстия ±27 вдоль, ±36 поперёк) и полка к двигателю (плоскость поперёк x), 2 болта М10×25
    b = c + n * R60; f = n.cross(e); L0 = X_ARM; T = 0.006; bm = bmesh.new(); sgn = 1 if f.y > 0 else -1; up = f * sgn; w = 0.110
    hs = [X.circ(q * PIT60 / 2, s * DZU, 0.0055, 20) for q in (1, -1) for s in (1, -1)]
    X.plate(bm, b, e, up, n if e.cross(up).dot(n) > 0 else n, X.rpoly([(-L0, -w / 2), (0.052, -w / 2), (0.052, w / 2), (-L0, w / 2)], [0.004, 0.012, 0.012, 0.004], 4), T, hs, r=0.0008)
    o0 = b - e * L0; h = 0.260; fl = 0.050
    X.plate(bm, o0, n, up, -e if n.cross(up).dot(-e) > 0 else -e, X.rpoly([(0.0, -h + w / 2), (fl, -h + w / 2), (fl, w / 2), (0.0, w / 2)], [0.003, 0.012, 0.012, 0.003], 4), T, [X.stadium(0.030, y, 0.018, 0.0115, 0.0) for y in (w / 2 - 0.035, -0.055, -h + w / 2 + 0.030)], r=0.0008)
    out.append(X.obj(coll, M, "bracket", "561-95-82450", GB, bm, "hyd_tube"))
    for y in (w / 2 - 0.035, -h + w / 2 + 0.030):
        out += X.bolt(coll, M, GB, "01010-81025", "01643-31032", 0.010, 0.025, o0 + n * 0.030 + up * y, e, 0.0021)
    for s in (1, -1):
        q, _ = ubolt_on(coll, M, GB, "07283-36155", c + t * (s * DZU), t, n, 2 * R60, PIT60, LEG60, (T, T)); out += q
    return out


def build_coolant_pipes(coll, M):
    HL.mats(M); IF = _iface(); out = []
    for s in (1, -1):
        out += line_A(coll, M, s, IF)
    out += line_M(coll, M) + line_E(coll, M) + line_D(coll, M, IF)
    for o in out:
        o["coll"] = "cooling"
    return out
