"""Насосы на коробке отбора мощности ГТР HD785-7 — F3300-008027…008038 (рис. 274–285 каталога LinkOne).

  площадка 3 (справа вверху, w −0,232) — насос охлаждения тормозов 705-52-42220 SAR(4)180+180 (рис. 274–276);
  площадка 4 (слева вверху,  w +0,228) — насос рулевого и подъёма 705-56-44091 SAR(4)180+180+(1)6 (рис. 280–285);
  площадка 5 (справа внизу,  w −0,235) — насос ГТР и КПП 705-95-07122 SDR(30)100+100+SA(1)25 (рис. 277–279).
Таблица размеров, источники и решения — docs/measure/pumps_F3300.md (Т-строки указаны в комментариях).

Оси насоса (мм): p — вдоль вала от привалочной плоскости фланца к хвосту насоса (вперёд по машине, к двигателю);
q — к напорным портам (вверх, по рис. 396 и 286: напор сверху, всасывание снизу); r — к ведомой шестерне. Вращение «R» (по часовой
со стороны вала) при напоре сверху даёт ведомую шестерню справа от ведущей, если смотреть со стороны вала (Т3) → r = −w (вправо
по машине). Привалочная плоскость — торец площадки крышки лепестка u −0,520 (hd785_tc_internals.U_PAD0).
Корпуса — литьё через поле расстояний (hd785_sdf, marching cubes) с галтелями; шестерни — эвольвентный профиль «звездой»
(одна замкнутая сетка с валом и шлицами); крепёж — hd785_fastener (настоящая резьба), винты с внутренним шестигранником — здесь.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_tx_housing as HTX  # noqa: E402
import hd785_tc_internals as TCI  # noqa: E402
import hd785_tx_pose as TXP  # noqa: E402

# ----------------------------------------------------------------- установка
# Матрица коллекции power_tx (локальные оси ГТР (u, −w, v) → мир) — из hd785_tx_pose (до 23.12.2026 те же числа были записаны здесь ещё раз)
COL_U, COL_NW, COL_V, T0 = (np.array(k) for k in (TXP.COL_U, TXP.COL_NW, TXP.COL_V, TXP.ORG))
U_FACE = TCI.U_PAD0                           # −0,465: торец площадки насоса на крышках 711-28-44351 / 44450 (измерено по модели 23.12.2026)


def tc_world(u, v, w):
    return T0 + u * COL_U - w * COL_NW + v * COL_V


PADS = {"bc": 0, "sh": 1, "tc": 2}            # индекс в HTX.PUMPS: площадки 3, 4, 5 (Т2, мануал стр. 12, 9JB03517)
PAD_ANG = {"bc": (45.0, 135.0, 225.0, 315.0), "sh": (45.0, 135.0, 225.0, 315.0),   # отверстия площадки 711-28-44351: 8 шт., болтов 4
           "tc": (15.0, 105.0, 195.0, 285.0)}                                     # 711-28-44450: 4 отверстия (TCI.ANG_PAD91)
R_PADH = TCI.R_PADH * 1000.0                  # 80 мм


def frame(key):
    """Начало (мир, м) и орты p, q, r (мир) насоса key."""
    v, w = HTX.PUMPS[PADS[key]]
    O = tc_world(U_FACE, v, w)
    return O, -COL_U, COL_V, COL_NW


def W(key, p, q, r):
    O, ep, eq, er = frame(key)
    return O + (p * ep + q * eq + r * er) / 1000.0


def pad_holes(key):
    """Отверстия площадки (q, r) мм: (v, w) = R (cos a, sin a) → q = R cos a, r = −R sin a."""
    return [(R_PADH * math.cos(math.radians(a)), -R_PADH * math.sin(math.radians(a))) for a in PAD_ANG[key]]


# ----------------------------------------------------------------- шестерни (Т4–Т7)
# m, z, b (ширина венца), a (межосевое), rj (шейка), rbu (наружный R втулки), tsp (боковая плита), Lc (корпус = b + 2 tsp)
G180 = dict(m=6.5, z=12, b=56.0, a=78.0, rj=25.0, rbu=29.0, tsp=12.0)      # SAR(4)180: 2π m² z b = 178 см³/об (Т4)
G1_6 = dict(m=3.5, z=12, b=6.5, a=42.0, rj=12.0, rbu=15.0, tsp=8.0)       # SAR(1)6: 6,0 см³ (Т6)
G1_25 = dict(m=3.5, z=12, b=27.0, a=42.0, rj=12.0, rbu=15.0, tsp=8.0)     # SA(1)25: 24,9 см³ (Т6)
G100 = dict(m=4.75, z=12, b=59.0, a=57.0, rj=20.0, rbu=24.0, tsp=13.5)    # SDR(30)100: 100 см³ (Т5)
for _g in (G180, G1_6, G1_25, G100):
    _g["Lc"] = _g["b"] + 2 * _g["tsp"]
    _g["rp"] = _g["m"] * _g["z"] / 2
    _g["ra"] = _g["rp"] + _g["m"]
    _g["rf"] = _g["rp"] - 1.25 * _g["m"]
    _g["rbore"] = _g["ra"] + 0.3            # расточка корпуса: зазор по вершинам 0,3 мм


def gear_rho(m, z, nseg, alpha=20.0, add=1.0, ded=1.25, phase=0.0):
    """Полярный профиль эвольвентного зубчатого венца ρ(θ) (мм) на nseg углах; зуб на θ = phase."""
    al = math.radians(alpha)
    rp = m * z / 2
    rb, ra, rf = rp * math.cos(al), rp + add * m, rp - ded * m
    inv = lambda a: math.tan(a) - a
    psi_p = math.pi / (2 * z)

    def psi(r):
        r = max(r, rb)
        return psi_p + inv(al) - inv(math.acos(rb / r))
    rs = np.linspace(max(rb, rf), ra, 60)
    ps = np.array([psi(r) for r in rs])                       # полуугол зуба убывает с радиусом
    psi_b = ps[0]
    half = math.pi / z
    th = (np.arange(nseg) * 2 * math.pi / nseg - phase) % (2 * math.pi / z)
    th = np.where(th > half, 2 * math.pi / z - th, th)         # |θ| от оси зуба, 0…π/z
    rho = np.empty(nseg)
    tip = th <= ps[-1]
    rho[tip] = ra
    fl = (th > ps[-1]) & (th <= psi_b)
    rho[fl] = np.interp(th[fl], ps[::-1], rs[::-1])
    root = th > psi_b
    t = np.clip((th[root] - psi_b) / max(1e-6, 0.30 * (half - psi_b)), 0.0, 1.0)   # переходная кривая к впадине
    r0 = max(rb, rf)
    rho[root] = rf + (r0 - rf) * (1 - t) ** 2
    return rho


def spline_rho(r_out, z, nseg, phase=0.0):
    """Наружные шлицы вала (эвольвентные, модуль по диаметру, стуб-зуб: головка 0,5 m, ножка 0,75 m)."""
    m = 2 * r_out / (z + 1.0)
    return gear_rho(m, z, nseg, 30.0, 0.5, 0.75, phase)


# ----------------------------------------------------------------- сетки: лофт по кольцам ρ(θ), трубка вдоль ломаной
def loft(bm, O, ea, ex, ey, rings, nseg, closed=False):
    """Тело «вращения» с переменным по углу радиусом: rings [(t мм, ρ мм | массив ρ(θ))] вдоль оси ea через O (мир, м).
    closed=False — профиль от оси до оси (крышки — веерами к центру); True — замкнутое сечение (втулка, муфта)."""
    from mathutils import Vector
    O, ea, ex, ey = (Vector(tuple(v)) for v in (O, ea, ex, ey))
    cs = np.cos(np.arange(nseg) * 2 * math.pi / nseg)
    sn = np.sin(np.arange(nseg) * 2 * math.pi / nseg)
    R = []
    for t, rho in rings:
        rr = np.full(nseg, float(rho)) if np.isscalar(rho) else np.asarray(rho, float)
        rr = np.maximum(rr, 0.02)
        R.append([bm.verts.new(O + ea * (t / 1000.0) + (ex * float(cs[k]) + ey * float(sn[k])) * (rr[k] / 1000.0)) for k in range(nseg)])
    n = len(R)
    for i in range(n if closed else n - 1):
        A, B = R[i], R[(i + 1) % n]
        for k in range(nseg):
            k1 = (k + 1) % nseg
            bm.faces.new((A[k], A[k1], B[k1], B[k]))
    if not closed:
        c0 = bm.verts.new(O + ea * (rings[0][0] / 1000.0))
        c1 = bm.verts.new(O + ea * (rings[-1][0] / 1000.0))
        for k in range(nseg):
            k1 = (k + 1) % nseg
            bm.faces.new((R[0][k1], R[0][k], c0))
            bm.faces.new((R[-1][k], R[-1][k1], c1))
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def sweep(bm, pts, nax, sec, closed=True):
    """Трубка/полоса вдоль ломаной pts (мир, м) в плоскости с нормалью nax: сечение sec [(a вдоль N, b вдоль nax)] мм."""
    from mathutils import Vector
    import bmesh
    P = [Vector(tuple(p)) for p in pts]
    nax = Vector(tuple(nax)).normalized()
    n = len(P)
    rings = []
    for i in range(n):
        if closed:
            T = (P[(i + 1) % n] - P[i - 1])
        else:
            T = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.normalize()
        N = T.cross(nax).normalized()
        rings.append([bm.verts.new(P[i] + N * (a / 1000.0) + nax * (b / 1000.0)) for a, b in sec])
    m = len(sec)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(m):
            k1 = (k + 1) % m
            bm.faces.new((A[k], A[k1], B[k1], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def circ_sec(rc, n=12):
    return [(rc * math.cos(2 * math.pi * k / n), rc * math.sin(2 * math.pi * k / n)) for k in range(n)]


def ell_sec(a, b, n=14):
    """Сечение обжатого кольца в канавке: a — вдоль торца, b — по глубине канавки."""
    return [(a * math.cos(2 * math.pi * k / n), b * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rect_sec(w, h, b0=0.0):
    return [(-w / 2, b0), (w / 2, b0), (w / 2, b0 + h), (-w / 2, b0 + h)]


# ----------------------------------------------------------------- плоские поля (q, r) мм
def c2(q, r, qc, rc, R):
    return np.hypot(q - qc, r - rc) - R


def rb2(q, r, q0, q1, r0, r1, rc):
    return HFN_rbox(r, q, r0, r1, (q1 - q0) / 2, rc, (q0 + q1) / 2)


def HFN_rbox(x, y, x0, x1, hw, rc, yc=0.0):
    cx, hx = (x0 + x1) / 2, (x1 - x0) / 2
    qx = np.abs(x - cx) - (hx - rc)
    qy = np.abs(y - yc) - (hw - rc)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc


def chamber(q, r, G, pockets=None):
    """Камера шестерён «восьмёркой» + карманы у зацепления (вход −q шире, напор +q) — Т8."""
    d = np.minimum(c2(q, r, 0, 0, G["rbore"]), c2(q, r, 0, G["a"], G["rbore"]))
    if pockets:
        (qi, qo, hw) = pockets
        d = np.minimum(d, rb2(q, r, -qi, qo, G["a"] / 2 - hw, G["a"] / 2 + hw, 4.0))
    return d


def fig8_plate(q, r, G):
    """Контур боковой плиты 3 (рис. 280): «восьмёрка» по расточке без карманов зацепления, зазор 0,15 мм."""
    return np.minimum(c2(q, r, 0, 0, G["rbore"] - 0.15), c2(q, r, 0, G["a"], G["rbore"] - 0.15))


# Наружные контуры корпусов (Т9–Т12)
def case_S(q, r):          # 705-17-45010: круг R120,5 с центром между шестернями, лыски |q| ≤ 110 (фото 2 / 5, 0,886 / 0,853 мм/пкс)
    return np.maximum(c2(q, r, 0, 39.0, 120.5), np.abs(q) - 110.0)


def body_S(q, r):          # кронштейн / носитель SAR(4): прямоугольник с галтелями r −93…171, |q| ≤ 110 (фото 2: 264 мм по r)
    return rb2(q, r, -110.0, 110.0, -93.0, 171.0, 30.0)


def sq_S(q, r):            # квадратная рамка стыка секций (рис. 281, 283): 258 × 256 мм, углы R45 — монтажный лист 1: кардан
    return rb2(q, r, -128.0, 128.0, -90.0, 168.0, 45.0)        # 561-20-71200 заметает R 132 мм, угол R20 был на R 127 (−5 мм)


SQ_BOLTS = [(39.0 + sr * 105.0, sq * 100.0) for sr in (-1, 1) for sq in (-1, 1)]     # (r, q) M14×45 01252-61445 (Т13)


def case_1(q, r):          # 705-17-19010 / 705-17-28010 — рама (1): круг R72 с центром 21, лыски |q| ≤ 60 (фото 2: 141 мм по r)
    return np.maximum(c2(q, r, 0, 21.0, 72.0), np.abs(q) - 60.0)


def body_1(q, r):
    return rb2(q, r, -60.0, 60.0, -51.0, 93.0, 12.0)


def case_D(q, r):          # 705-94-40021: восьмигранник |q| ≤ 90, |r − 28,5| ≤ 102, фаски 162 (фото 705-95-07100, ОЦЕНКА)
    rr = r - 28.5
    d = np.maximum(np.abs(q) - 90.0, np.abs(rr) - 102.0)
    return np.maximum(d, (np.abs(q) + np.abs(rr) - 162.0) / math.sqrt(2))


def body_D(q, r):
    return rb2(q, r, -92.0, 92.0, -76.0, 133.0, 14.0)


# Стяжные болты (r, q), Т14
BOLTS_S_LONG = [(128.6, 42.4), (128.6, -42.4), (89.5, 65.0), (89.5, -65.0)]       # 705-17-04680 — головки на заднем торце
BOLTS_S_SHORT = [(-50.6, 42.4), (-50.6, -42.4), (-11.5, 65.0), (-11.5, -65.0)]     # 705-17-04750 — головки в кармане «U»
DOWELS_S = [(-66.0, 0.0), (144.0, 0.0)]                                            # 04020-01842 Ø18×42 (по 2 на каждый торец корпуса)
BOLTS_1 = [(-24.0, 34.0), (-24.0, -34.0), (66.0, 34.0), (66.0, -34.0)]             # M12 рамы (1)
DOWELS_1 = [(-38.0, 0.0), (80.0, 0.0)]                                             # 04020-00820 Ø8×20 (было −30/72: в кольце-«восьмёрке» 3,4 мм)
BOLTS_D = [(-20.0, 62.0), (-20.0, -62.0), (77.0, 62.0), (77.0, -62.0), (-60.0, 24.0), (-60.0, -24.0), (117.0, 24.0), (117.0, -24.0)]
# 705-94-84230 M14 сквозные (рис. 277 поз. 17): вне полосы портов |r − 28,5| < 36 (каналы Ø50 вдоль q) — Т14
DOWELS_D = [(-52.0, 0.0), (109.0, 0.0)]                                            # 04020-00820 Ø8×20 (10 шт. на насос)
DOWELS_SQ = [(39.0, 112.0), (39.0, -112.0)]                                        # 04020-01228 Ø12 рамок стыка секций (Т13)

# Порты (SAE J518 код 61; Т15): (диаметр канала, шаг болтов по короткой и длинной стороне, болт)
# Торец всасывающего порта секций S — в плоскости грани секции (|q| = 128, рамка стыка 258 × 256): на фото насоса
# 705-56-44090 (docs/reference/pumps_F3300/…7055644090_2_.jpg) заглушки портов стоят на плоской грани вровень с рамками стыка.
# Было q_wall 110 (торец на 116): рамка стыка свисала на 12 мм ниже торца, фланец всасывающей трубы 561-61-81160 упирался
# в неё на 8 мм (монтажный лист всасывающей линии, 20.12.2026). Напорные порты — 110 (над ними проставка 07373-31400, 12 мм).
Q_WALL_IN = 122.0
PORT = {"in_2.5": (63.5, 50.8, 88.9, 12), "out_1.5": (38.0, 35.7, 69.9, 12), "out_1.25": (32.0, 30.2, 58.7, 10),
        "in_2": (50.0, 42.9, 77.8, 12), "out_0.75": (19.0, 22.2, 47.6, 10), "in_1": (25.0, 26.2, 52.4, 10),
        "out_0.5": (13.0, 17.5, 38.1, 8)}

# ----------------------------------------------------------------- станции по оси p (мм), Т16–Т18
ST = {
    "sh": dict(shaft0=-50.0, pilot=(-13.0, 0.0), flange=(0.0, 18.0), br1=(0.0, 89.0), case1=(89.0, 169.0), car1=(169.0, 289.0),
               br2=(289.0, 329.0), case2=(329.0, 409.0), car2=(409.0, 505.0), tbr=(505.0, 545.0), tcase=(545.0, 567.5),
               tcov=(567.5, 602.5)),
    "bc": dict(shaft0=-50.0, pilot=(-13.0, 0.0), flange=(0.0, 18.0), br1=(0.0, 89.0), case1=(89.0, 169.0), car1=(169.0, 289.0),
               br2=(289.0, 329.0), case2=(329.0, 409.0), car2=(409.0, 505.0)),
    "tc": dict(shaft0=-31.0, pilot=(-13.0, 0.0), flange=(0.0, 18.0), br1=(0.0, 92.0), case1=(92.0, 178.0), car1=(178.0, 288.0),
               case2=(288.0, 374.0), car2=(374.0, 454.0), br4=(454.0, 479.0), tbr=(479.0, 509.0), tcase=(509.0, 552.0),
               tcov=(552.0, 587.0)),
}
PN = {"sh": "705-56-44091", "bc": "705-52-42220", "tc": "705-95-07122"}
TCOV_BLOCK = 52.0             # крышка 705-17-01121: блок портов 52 мм (фланец 4×M10 входа); у болтов — 35 мм (Т23)


# ----------------------------------------------------------------- огибающая для монтажного листа (машинные мм двигателя)
def _env_local(key, p, q, r):
    s = ST[key]
    if key == "tc":
        flange = _flange_D(q, r)
        case = case_D
        body = body_D
    else:
        flange = _flange_S(q, r)
        case = case_S
        body = body_S
    d = np.maximum(flange, np.maximum(s["flange"][0] - p, p - s["flange"][1]))
    rq = np.hypot(q, r)
    d = np.minimum(d, np.maximum(np.abs(rq - 56.25) - 6.25, np.maximum(s["pilot"][0] - p, p - s["pilot"][1])))   # поясок — кольцо R50…62,5 (Т21)
    d = np.minimum(d, np.maximum(rq - 18.0, np.maximum(s["shaft0"] - p, p - s["pilot"][1])))                    # шлицевой конец вала
    d = np.minimum(d, np.maximum(body(q, r), np.maximum(s["flange"][1] - p, p - s["br1"][1])))
    for k in ("case1", "case2"):
        d = np.minimum(d, np.maximum(case(q, r), np.maximum(s[k][0] - p, p - s[k][1])))
    for k in ("car1", "car2"):
        d = np.minimum(d, np.maximum(body(q, r), np.maximum(s[k][0] - p, p - s[k][1])))
        pm = 0.5 * (s[k][0] + s[k][1])
        d = np.minimum(d, np.maximum(rb2(q, r, -130.0, 122.0, -30.0, 108.0, 8.0) if key != "tc" else rb2(q, r, -106.0, 102.0, -25.0, 82.0, 8.0),
                                     np.abs(p - pm) - 0.5 * (s[k][1] - s[k][0]) + 4.0))     # порты
    if "br2" in s:
        d = np.minimum(d, np.maximum(sq_S(q, r), np.maximum(s["br2"][0] - p, p - s["br2"][1])))
    if "br4" in s:
        d = np.minimum(d, np.maximum(rb2(q, r, -66.0, 66.0, -45.0, 87.0, 10.0), np.maximum(s["br4"][0] - p, p - s["br4"][1])))
    if "tbr" in s:
        d = np.minimum(d, np.maximum(sq_S(q, r) if key == "sh" else body_1(q, r), np.maximum(s["tbr"][0] - p, p - s["tbr"][0] - 16.0)))
        d = np.minimum(d, np.maximum(body_1(q, r), np.maximum(s["tbr"][0] - p, p - s["tcov"][1])))
        d = np.minimum(d, np.maximum(rb2(q, r, -72.0, 72.0, -10.0, 52.0, 6.0), np.maximum(s["tcov"][0] - p, p - s["tcov"][0] - TCOV_BLOCK)))
    return d


def env_m(P):
    """Поле формы трёх насосов (машинные мм двигателя → мир → оси насоса)."""
    Wd = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    d = np.full(len(P), 1e9)
    for key in ST:
        O, ep, eq, er = frame(key)
        L = (Wd - O) * 1000.0
        d = np.minimum(d, _env_local(key, L @ ep, L @ eq, L @ er))
    return d


def draw_spec(side=1):
    return {"title": "Насосы отбора мощности ГТР: 705-52-42220, 705-56-44091, 705-95-07122 (F3300-008027…008038)",
            "zone": ((1080.0, 1960.0), (-440.0, 500.0), (-600.0, 600.0)),
            "env": env_m, "x_sec": 1560.0, "front_right": True, "self": ("pto_pump",),
            "contacts": {"pto_cover": "фланец насоса на площадке крышки лепестка (стык, кольцо 07000-B2130, болты M12×35)",
                         "bearing@711-28-44330": "центрирующий поясок насоса в расточке подшипника крышки (посадка)",
                         "pto_gear": "шлицевой конец вала насоса в ступице ведомой шестерни (шлицы)",
                         "plate@711-28-44340": "поясок насоса упирается до пластины (зазор)"},
            "moving": {}}


# ----------------------------------------------------------------- фланцы крепления (Т19, Т20)
def _flange_S(q, r):
    """Фланец кронштейна 705-17-04021: шесть приливов (фото 3 705-56-44090): 4 под болты M12 площадки на R80 через 90°,
    2 боковых с отверстиями Ø17,5 (по фото; на HD785 не заняты), центральная часть R78."""
    d = c2(q, r, 0, 0, 78.0)
    for (hq, hr) in pad_holes("sh"):
        d = SD.smin(d, c2(q, r, hq, hr, 15.0), 10.0)
    d = SD.smin(d, rb2(q, r, -106.0, 106.0, -46.0, 46.0, 18.0), 12.0)
    return d


def _flange_D(q, r):
    """Фланец кронштейна 705-95-80010: 4 прилива под болты M12 на R80 по площадке 711-28-44450 (15°, 105°…), центр R78;
    форма — по фото аналога 705-95-07100 (ОЦЕНКА: у аналога другое расположение отверстий)."""
    d = c2(q, r, 0, 0, 78.0)
    for (hq, hr) in pad_holes("tc"):
        d = SD.smin(d, c2(q, r, hq, hr, 16.0), 12.0)
    return d


# ================================================================= построение
def build(coll, M, keys=("sh", "bc", "tc")):
    """Насосы keys ("sh" — рулевого и подъёма, "bc" — охлаждения тормозов, "tc" — ГТР) со всеми позициями рис. 274–285
    → коллекция coll; возвращает список объектов. Ставятся по одному (указание заказчика 20.12.2026)."""
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    RHO_FE, RHO_AL, RHO_ST, RHO_BR, RHO_RB = 7200.0, 2700.0, 7850.0, 8800.0, 1250.0   # Т22: чугун FC, Al-сплав, сталь, бронза, NBR

    def ob(key, tag, pn, fig, bm, mat, rho):
        HW._fig(fig)
        nm = "pto_pump_%s_%s" % (key, tag)
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        out.append(o)
        return o

    def cast(key, lo, hi, step, fn):
        O, ep, eq, er = frame(key)
        E = np.stack([ep, eq, er], 1)
        G = SD.Grid(O, E, (np.array(lo, float) - 0.0371) / 1e3, np.array(hi, float) / 1e3, step / 1e3)
        P = G.P * 1000.0
        F = fn(P[:, 0], P[:, 1], P[:, 2])
        return G.mesh(F / 1e3)

    def rev(key, r, q, prof, nseg=64, closed=True):
        O, ep, eq, er = frame(key)
        return loft(bmesh.new(), O + (q * eq + r * er) / 1000.0, ep, eq, er, prof, nseg, closed)

    cylp = lambda p, q, r, rq, rr, R, p0, p1: np.maximum(np.hypot(q - rq, r - rr) - R, np.maximum(p0 - p, p - p1))
    ext = lambda d2, p, p0, p1, fr=0.0: SD.extrude(d2, p, p0, p1, fr)

    def holes(p, q, r, pts, R, p0, p1):
        d = np.full(p.shape, 1e9)
        for (hr, hq) in pts:
            d = np.minimum(d, cylp(p, q, r, hq, hr, R, p0, p1))
        return d

    def cut(d, c):
        return np.maximum(d, -c)

    def groove_O(p, q, r, G, pk, face, sgn, off, w, dep):
        band = np.abs(chamber(q, r, G, pk) - off) - w / 2
        pp = (p - face) * sgn
        return np.maximum(band, np.maximum(-pp - 0.5, pp - dep))

    def kidney(p, q, r, G, pk, face, sgn, depth, qmin):
        """Окна у зацепления на торце (вход −q, напор +q) — продолжение карманов корпуса; не заходят в расточки втулок."""
        qi, qo, hw = pk
        reg = np.minimum(rb2(q, r, qmin, qo, G["a"] / 2 - hw, G["a"] / 2 + hw, 4.0), rb2(q, r, -qi, -qmin, G["a"] / 2 - hw, G["a"] / 2 + hw, 4.0))
        pp = (p - face) * sgn
        return np.maximum(reg, np.maximum(-pp - 1.0, pp - depth))

    def port(p, q, r, side, pm, rc, kind, q_wall, q_from):
        """Порт SAE J518 код 61: прилив, канал вдоль q, 4 резьбовых отверстия; короткий шаг — вдоль p (Т15)."""
        dia, s1, s2, bd = PORT[kind]
        hp = max(s1 / 2 + 1.25 * bd, dia / 2 + 8.0)
        hr = max(s2 / 2 + 1.25 * bd, dia / 2 + 8.0)
        qs = side * q
        boss = np.maximum(HFN_rbox(p, r, pm - hp, pm + hp, hr, 7.0, rc), np.maximum(q_wall - 14.0 - qs, qs - (q_wall + 6.0)))
        c = np.maximum(np.hypot(p - pm, r - rc) - dia / 2, np.maximum(q_from - qs, qs - q_wall - 8.0))
        for sp in (-1, 1):
            for sr in (-1, 1):
                c = np.minimum(c, np.maximum(np.hypot(p - pm - sp * s1 / 2, r - rc - sr * s2 / 2) - 0.425 * bd,
                                             np.maximum(q_wall + 6.0 - 1.6 * bd - 3.0 - qs, qs - q_wall - 8.0)))
        return boss, c

    def chan(p, q, r, side, face, pm, rc, dia, qmin, qmax):
        """Канал от окна торца к каналу порта (вдоль p, в полосе q)."""
        qs = side * q
        return np.maximum(HFN_rbox(p, r, min(face, pm), max(face, pm), dia / 2 * 0.75, 5.0, rc), np.maximum(qmin - qs, qs - qmax))

    # ---- шестерни ----
    NSEG = 480                                                                  # одна угловая разбивка для шестерён, шлицев и муфт

    def gear_mesh(key, rr, G, rings, phase=0.0):
        nseg = NSEG
        gr = gear_rho(G["m"], G["z"], nseg, phase=phase)
        R = []
        for t, rho in rings:
            if isinstance(rho, str):
                R.append((t, gr if rho == "G" else np.minimum(gr, G["ra"] - 0.7)))
            elif isinstance(rho, tuple) and rho[0] == "S":
                R.append((t, spline_rho(rho[1], rho[2], nseg)))
            elif isinstance(rho, tuple) and rho[0] == "I":                       # внутренние шлицы (гнездо)
                R.append((t, np.maximum(spline_rho(rho[1], rho[2], nseg) + 0.25, rho[1] - 2.2)))
            else:
                R.append((t, rho))
        closed = rings[0][1] != 0 and not isinstance(rings[0][1], (str, tuple)) and rings[0][1] > 0.5 and rings[-1][1] != 0 and False
        return rev(key, rr, 0.0, R, nseg, closed=False)

    def teeth(t0, t1, G):
        return [(t0, G["rj"]), (t0, G["rf"] - 1.0), (t0, "Gc"), (t0 + 0.7, "G"), (t1 - 0.7, "G"), (t1, "Gc"), (t1, G["rf"] - 1.0), (t1, G["rj"])]

    # ---- крепёж и мелкие детали ----
    def shcs(key, tag, pn, fig, p_seat, q0, r0, d, L, sgn):
        """Винт ISO 4762: опорный торец головки на p_seat, стержень в сторону sgn·p (головка — в обратную)."""
        O, ep, eq, er = frame(key)
        a = ep * sgn
        o = W(key, p_seat, q0, r0)
        s = {8: 6.0, 10: 8.0, 12: 10.0, 14: 12.0, 16: 14.0}[int(round(d))]
        nseg = 48
        th = np.arange(nseg) * 2 * math.pi / nseg
        hexr = s / 2 / np.cos(((th + math.pi / 6) % (math.pi / 3)) - math.pi / 6)
        dk, k, c = 1.5 * d, d, 0.08 * d
        prof = [(0.0, dk / 2 - c), (-c, dk / 2), (-(k - c), dk / 2), (-k, dk / 2 - c), (-k, hexr), (-k + 0.55 * d, hexr), (-k + 0.55 * d + 0.25 * s, 0.4)]
        bm = loft(bmesh.new(), o, a, eq, er, prof, nseg, closed=False)
        FST.stud(bm, Vector(tuple(o)), Vector(tuple(a)), d / 1000.0, L / 1000.0)
        return ob(key, tag, pn, fig, bm, "steel", RHO_ST)

    def hexbolt(key, tag, pn, fig, p_seat, q0, r0, d, L, sgn):
        O, ep, eq, er = frame(key)
        bm = bmesh.new()
        FST.bolt(bm, Vector(tuple(W(key, p_seat, q0, r0))), Vector(tuple(-ep * sgn)), d / 1000.0, L / 1000.0)
        return ob(key, tag, pn, fig, bm, "zinc", RHO_ST)

    def washer(key, tag, pn, fig, p0, q0, r0, ri, ro, t, sgn):
        O, ep, eq, er = frame(key)
        bm = bmesh.new()
        FST.ring_washer(bm, Vector(tuple(W(key, p0, q0, r0))), Vector(tuple(ep * sgn)), ri / 1000.0, ro / 1000.0, t / 1000.0)
        return ob(key, tag, pn, fig, bm, "zinc", RHO_ST)

    def dowel(key, tag, pn, fig, p0, q0, r0, R, L):
        O, ep, eq, er = frame(key)
        bm = bmesh.new()
        FST.pin(bm, Vector(tuple(W(key, p0, q0, r0))), Vector(tuple(ep)), R / 1000.0, L / 1000.0)
        return ob(key, tag, pn, fig, bm, "steel_light", RHO_ST)

    def ring(key, tag, pn, fig, rq, rr, ri, ro, p0, p1, mat="bronze", rho=RHO_BR, ch=0.3):
        bm = rev(key, rr, rq, [(p0, ri + ch), (p0, ro - ch), (p0 + ch, ro), (p1 - ch, ro), (p1, ro - ch), (p1, ri + ch), (p1 - ch, ri), (p0 + ch, ri)], 64, True)
        return ob(key, tag, pn, fig, bm, mat, rho)

    def oring_c(key, tag, pn, fig, p0, R, cs, rq=0.0, rr=0.0, sec=None):
        O, ep, eq, er = frame(key)
        pts = [W(key, p0, rq + R * math.sin(t), rr + R * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
        return ob(key, tag, pn, fig, sweep(bmesh.new(), pts, ep, sec or circ_sec(cs / 2, 10), closed=True), "rubber", RHO_RB)

    def oring_fig8(key, tag, pn, fig, G, pk, p0, off, cs, sec=None):
        from skimage.measure import find_contours
        h = 0.5
        qq = np.arange(-170.0, 170.0, h)
        rr = np.arange(-150.0, 240.0, h)
        Q, R_ = np.meshgrid(qq, rr, indexing="ij")
        cs_ = max(find_contours(chamber(Q, R_, G, pk) - off, 0.0), key=len)
        pts = [W(key, p0, qq[0] + a * h, rr[0] + b * h) for a, b in cs_[:-1:2]]
        O, ep, eq, er = frame(key)
        return ob(key, tag, pn, fig, sweep(bmesh.new(), pts, ep, sec or circ_sec(cs / 2, 10), closed=True), "rubber", RHO_RB)

    def eps_path(G):
        """Путь колец 4/5 «ε» на наружном торце боковой плиты: дуги вокруг шеек на стороне напора (рис. 280 поз. 4, 5)."""
        Rs = G["rj"] + 0.36 * (G["rbore"] - G["rj"])
        pts = []
        for cr in (0.0, G["a"]):
            for t in np.linspace(math.pi, 0.0, 36):
                pts.append((Rs * math.sin(t) + 1.5, cr + Rs * math.cos(t)))
        return np.array(pts)

    def seg_dist(q, r, P):
        d = np.full(q.shape, 1e9)
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            e = b - a
            t = np.clip(((q - a[0]) * e[0] + (r - a[1]) * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, np.hypot(q - a[0] - t * e[0], r - a[1] - t * e[1]))
        return d

    # ================================================================ секция (корпус, плиты, уплотнения, ведомая, штифты)
    def section(key, sec, fig, G, span, pk, case_fn, case_pn, case_box, case_mat, bolts, dowels, dw, j_front, j_rear,
                sp_pns, driven_pn, seal=None, oring_pn=None, oring_off=8.0, oring_cs=3.4, rear_cb=None):
        """j_front / j_rear — начало и конец шеек ведомой шестерни (втулки соседних корпусов)."""
        c0, c1 = span
        tsp = G["tsp"]
        allb = [b for (b, R_) in bolts]

        def f_case(p, q, r):
            d = ext(case_fn(q, r), p, c0, c1, 2.0)
            d = cut(d, ext(chamber(q, r, G, pk), p, c0 - 5, c1 + 5))
            for (pts, R_) in bolts:
                d = cut(d, holes(p, q, r, pts, R_, c0 - 5, c1 + 5))
            d = cut(d, holes(p, q, r, dowels, dw[0] + 0.01, c0 - 5, c0 + dw[1] / 2 + 0.5))
            d = cut(d, holes(p, q, r, dowels, dw[0] + 0.01, c1 - dw[1] / 2 - 0.5, c1 + 5))
            if rear_cb:
                d = cut(d, holes(p, q, r, rear_cb[0], rear_cb[1], c1 - rear_cb[2], c1 + 5))
            return d
        lo, hi = case_box
        ob(key, "case%d" % sec, case_pn, fig, cast(key, (c0 - 3, lo[0], lo[1]), (c1 + 3, hi[0], hi[1]), 1.0 if G["m"] > 4 else 0.6, f_case), case_mat,
           RHO_FE if case_mat != "steel_light" or G is not G1_25 else RHO_AL)
        g0, g1 = c0 + tsp, c1 - tsp
        rings = [(j_front, G["rj"] - 1.0), (j_front + 1.0, G["rj"])] + teeth(g0, g1, G) + [(j_rear - 1.0, G["rj"]), (j_rear, G["rj"] - 1.0)]
        ob(key, "driven%d" % sec, driven_pn, fig, gear_mesh(key, G["a"], G, rings, phase=math.pi / G["z"]), "steel", RHO_ST)
        EP = eps_path(G) if seal else None
        for j, (s0, s1, face, sg) in enumerate(((c0, g0, c0, +1), (g1, c1, c1, -1))):
            def f_sp(p, q, r, s0=s0, s1=s1, face=face, sg=sg):
                d = ext(fig8_plate(q, r, G), p, s0, s1, 0.5)
                d = cut(d, ext(np.minimum(c2(q, r, 0, 0, G["rj"] + 0.05), c2(q, r, 0, G["a"], G["rj"] + 0.05)), p, s0 - 2, s1 + 2))
                if seal:
                    gw = seal[0] + seal[2]
                    band = np.abs(seg_dist(q, r, EP) - 0.0) - gw / 2
                    pp = (p - face) * sg
                    d = cut(d, np.maximum(band, np.maximum(-pp - 0.5, pp - seal[1] - 0.1)))
                return d
            pn_sp = sp_pns[j] if isinstance(sp_pns, (list, tuple)) else sp_pns
            ob(key, "sideplate%d_%d" % (sec, j), pn_sp, fig, cast(key, (s0 - 2, -G["rbore"] - 2, -G["rbore"] - 2), (s1 + 2, G["rbore"] + 2, G["a"] + G["rbore"] + 2), 0.5 if G["m"] > 4 else 0.35, f_sp),
               "bronze", RHO_BR)
            if seal:
                O, ep, eq, er = frame(key)
                nrm = ep * sg
                wS, hS, wB, pn_s, pn_b = seal
                pts = [W(key, face + sg * 0.05, q_, r_) for q_, r_ in EP]
                ob(key, "sealring%d_%d" % (sec, j), pn_s, fig, sweep(bmesh.new(), pts, nrm, [(-wS / 2 - wB / 2 + 0.05, 0.1), (wS / 2 - wB / 2, 0.1), (wS / 2 - wB / 2, hS), (-wS / 2 - wB / 2 + 0.05, hS)], closed=False),
                   "rubber", RHO_RB)
                ob(key, "backup%d_%d" % (sec, j), pn_b, fig, sweep(bmesh.new(), pts, nrm, [(wS / 2 - wB / 2 + 0.05, 0.1), (wS / 2 + wB / 2 - 0.05, 0.1), (wS / 2 + wB / 2 - 0.05, hS), (wS / 2 - wB / 2 + 0.05, hS)], closed=False),
                   "plastic", 1400.0)
        if oring_pn:
            gw, gd = {3.4: (3.6, 2.4), 2.4: (2.6, 1.8), 3.0: (3.4, 2.3)}[oring_cs]      # канавка: ширина, глубина
            for j, face in enumerate((c0, c1)):
                oring_fig8(key, "oring%d_%d" % (sec, j), oring_pn, fig, G, pk, face + (-gd / 2 if j == 0 else gd / 2), oring_off, oring_cs,
                           ell_sec(gw / 2 - 0.1, gd / 2 - 0.05))
        for face in (c0, c1):
            for (dr, dq) in dowels:
                dowel(key, "dowel%d" % sec, "04020-01842" if dw[0] > 6 else "04020-00820", fig, face - dw[1] / 2, dq, dr, dw[0], dw[1])
        return g0, g1

    PK_S, PK_1, PK_D = (48.0, 40.0, 14.0), (24.0, 20.0, 7.0), (40.0, 34.0, 12.0)
    QMIN_S, QMIN_1, QMIN_D = 21.0, 12.0, 22.0
    BOLTS_S = [(BOLTS_S_LONG, 7.5), (BOLTS_S_SHORT, 7.5)]
    SEAL_S = (2.6, 2.4, 1.4, "705-17-04471", "705-17-04441")
    SEAL_1 = (2.0, 1.9, 1.1, "705-67-01470", "705-67-01440")
    BOX_S = ((-112.0, -84.0), (112.0, 162.0))
    BOX_1 = ((-62.0, -53.0), (62.0, 95.0))
    BOX_D = ((-92.0, -76.0), (92.0, 133.0))

    # ================================================================ корпусные детали SAR(4)180
    def bracket1_S(key, fig):
        s = ST[key]
        G = G180
        b1 = s["br1"][1]

        def f(p, q, r):
            fl = ext(_flange_S(q, r), p, 0.0, s["flange"][1], 2.0)
            neck = ext(np.minimum(rb2(q, r, -96.0, 96.0, -60.0, 140.0, 30.0), case_S(q, r) + 6.0), p, s["flange"][1] - 4.0, 46.0)
            body = ext(case_S(q, r), p, 34.0, b1, 2.0)
            d = SD.smin(SD.smin(fl, neck, 8.0), body, 10.0)
            d = np.maximum(d, p - b1)
            rq = np.hypot(q, r)
            pil = np.maximum(np.abs(rq - 56.25) - 6.25, np.maximum(s["pilot"][0] - p, p - 1.0))
            d = np.minimum(d, np.maximum(pil, (s["pilot"][0] + 0.8 - p) - (62.5 - rq)))
            d = cut(d, np.maximum(rb2(q, r, -34.0, 34.0, -130.0, -52.0, 8.0), np.maximum(s["flange"][1] + 6.0 - p, p - 66.0)))   # окно «U» (фото 3)
            d = cut(d, cylp(p, q, r, 0, 0, 31.0, -1.0, 15.6))                          # манжета Ø62 и пластина 705-17-04870
            d = cut(d, cylp(p, q, r, 0, 0, 33.0, 0.0, 3.0))                            # канавка стопорного кольца 04065-06220
            d = cut(d, cylp(p, q, r, 0, 0, 23.5, 12.0, b1 - 39.0))                     # проход вала
            d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], b1 - 40.0, b1 + 2))              # втулки 705-17-04352
            d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], b1 - 40.0, b1 + 2))
            d = cut(d, holes(p, q, r, BOLTS_S_LONG + BOLTS_S_SHORT, 6.0, b1 - 30.0, b1 + 2))   # резьба M14 стяжных болтов
            d = cut(d, holes(p, q, r, DOWELS_S, 9.01, b1 - 21.5, b1 + 2))
            d = cut(d, groove_O(p, q, r, G, PK_S, b1, -1, 8.0, 3.6, 2.4))
            for (hq, hr) in pad_holes(key):
                d = cut(d, cylp(p, q, r, hq, hr, 6.75, -5, s["flange"][1] + 1))
                d = cut(d, cylp(p, q, r, hq, hr, 13.5, s["flange"][1], 50.0))          # место под головку и ключ
            for sq_ in (-1, 1):
                d = cut(d, cylp(p, q, r, sq_ * 88.0, 0.0, 8.75, -5, s["flange"][1] + 1))
            d = cut(d, np.maximum(np.abs(rq - 66.8) - 1.9, np.maximum(-0.5 - p, p - 2.3)))  # канавка кольца 07000-B2130
            return d
        return ob(key, "bracket1", "705-17-04021", fig, cast(key, (s["pilot"][0] - 2, -112, -84), (b1 + 2, 112, 162), 1.2, f), "steel_light", RHO_FE)

    def carrier_S(key, name, pn, fig, span, rear, ports):
        """rear: ('sq', R_муфты) — рамка стыка следующей секции; ('closed',) — задняя крышка."""
        c0, c1 = span
        G = G180
        pm = c0 + 0.5 * (c1 - c0) - 4.0

        def f(p, q, r):
            d = ext(body_S(q, r), p, c0, c1, 3.0)
            if rear[0] == "sq":
                d = SD.smin(d, ext(sq_S(q, r), p, c1 - 20.0, c1, 2.0), 6.0)
            d = np.maximum(d, np.maximum(c0 - p, p - c1))                               # торцы ровно по плоскостям (smin раздувает на ≈ k/4)
            bi, ci = port(p, q, r, -1, pm, G["a"] / 2, ports[0], Q_WALL_IN, 30.0)
            bo, co = port(p, q, r, +1, pm, G["a"] / 2, ports[1], 110.0, 30.0)
            d = SD.smin(SD.smin(d, bi, 5.0), bo, 5.0)
            d = np.maximum(d, np.maximum(np.maximum(c0 - p, p - c1), -q - (Q_WALL_IN + 6.0)))   # грань всасывающего порта и рамки стыка — одна плоскость (smin раздувал рамку на 1,25)
            d = cut(d, kidney(p, q, r, G, PK_S, c0, +1, 26.0, QMIN_S))
            d = cut(d, chan(p, q, r, -1, c0 + 2, pm, G["a"] / 2, PORT[ports[0]][0], QMIN_S, 44.0))
            d = cut(d, chan(p, q, r, +1, c0 + 2, pm, G["a"] / 2, PORT[ports[1]][0], QMIN_S, 38.0))
            d = cut(d, ci)
            d = cut(d, co)
            d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], c0 - 2, c0 + 41.0))
            d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], c0 - 2, c0 + 41.0))
            if rear[0] == "sq":
                d = cut(d, cylp(p, q, r, 0, 0, 20.0, c0 + 40.5, c1 - 43.0))
                d = cut(d, cylp(p, q, r, 0, 0, rear[1], c1 - 44.0, c1 + 2))
                d = cut(d, holes(p, q, r, SQ_BOLTS, 6.0, c1 - 28.0, c1 + 2))            # резьба M14 винтов муфты
                d = cut(d, holes(p, q, r, DOWELS_SQ, 6.01, c1 - 8.5, c1 + 2))
                d = cut(d, np.maximum(np.abs(np.hypot(q, r) - 36.0) - 1.8, np.maximum(c1 - 2.4 - p, p - c1 - 1)))   # канавка 705-17-04481
            d = cut(d, holes(p, q, r, BOLTS_S_LONG, 7.5, c0 - 2, c1 + 2))
            d = cut(d, holes(p, q, r, BOLTS_S_LONG, 12.6, c1 - 17.0, c1 + 2))
            d = cut(d, holes(p, q, r, BOLTS_S_SHORT, 7.5, c0 - 2, c1 + 2))
            pocket = np.maximum(rb2(q, r, -84.0, 84.0, -120.0, 4.0, 10.0), -rb2(q, r, -12.0, 12.0, -130.0, 10.0, 3.0))
            d = cut(d, np.maximum(pocket, np.maximum(c1 - 47.0 - p, p - c1 - 2)))
            d = cut(d, holes(p, q, r, DOWELS_S, 9.01, c0 - 2, c0 + 21.5))
            d = cut(d, groove_O(p, q, r, G, PK_S, c0, +1, 8.0, 3.6, 2.4))
            return d
        return ob(key, name, pn, fig, cast(key, (c0 - 2, -136, -98), (c1 + 2, 136, 176), 1.2, f), "steel_light", RHO_FE)

    def frame_bracket(key, name, pn, fig, span, body_fn, bores, thr_bolts, thr_depth, groove=None, dowels=None, dw=None):
        """Кронштейн с квадратной рамкой стыка спереди (705-17-04520, 705-19-01710): рамка 16 мм с окном под головки,
        тело по контуру следующего корпуса, расточки втулок, резьба стяжных болтов следующей секции."""
        c0, c1 = span

        def f(p, q, r):
            sq = ext(sq_S(q, r), p, c0, c0 + 16.0, 2.0)        # передний торец сплошной: головки болтов секции 1 — в цековках и кармане
            d = SD.smin(sq, ext(body_fn(q, r), p, c0 + 9.0, c1, 2.0), 6.0)
            d = np.maximum(d, np.maximum(c0 - p, p - c1))                               # торцы ровно по плоскостям (smin раздувает на ≈ k/4)
            for (rq, rr, R, p0, p1) in bores:
                d = cut(d, cylp(p, q, r, rq, rr, R, p0, p1))
            d = cut(d, holes(p, q, r, SQ_BOLTS, 7.5, c0 - 2, c0 + 18))
            d = cut(d, holes(p, q, r, SQ_BOLTS, 12.0, c0 + 16.0, c0 + 40))
            d = cut(d, holes(p, q, r, DOWELS_SQ, 6.01, c0 - 2, c0 + 12.5))
            d = cut(d, holes(p, q, r, thr_bolts[0], thr_bolts[1], c1 - thr_depth, c1 + 2))
            if dowels:
                d = cut(d, holes(p, q, r, dowels, dw[0] + 0.01, c1 - dw[1] / 2 - 0.5, c1 + 2))
            if groove:
                d = cut(d, groove_O(p, q, r, *groove))
            return d
        return ob(key, name, pn, fig, cast(key, (c0 - 2, -132, -94), (c1 + 2, 132, 172), 1.2, f), "steel_light", RHO_FE)


    # ================================================================ рама (1): крышка 705-17-01121 (общая для (1)6 и SA(1)25)
    def cover_1(key, fig, span, G):
        c0, c1 = span                                       # c1 — торец под головки болтов (35 мм: длина 01252-61270 M12×70)
        cb = c0 + TCOV_BLOCK                                # блок портов выступает назад (Т23)
        pm = c0 + 0.5 * TCOV_BLOCK

        def f(p, q, r):
            d = SD.smin(ext(body_1(q, r), p, c0, c1, 2.5), ext(np.maximum(HFN_rbox(r, q, G["a"] / 2 - 30.0, G["a"] / 2 + 30.0, 60.0, 8.0), -1e9), p, c0, cb, 3.0), 5.0)
            bi, ci = port(p, q, r, -1, pm, G["a"] / 2, "in_1", 60.0, 22.0)          # вход: фланец 4×M10 (S&H — заглушен пластиной 705-17-01880)
            d = SD.smin(d, bi, 4.0)
            d = np.maximum(d, np.maximum(c0 - p, p - cb))
            qs = q
            boss = np.maximum(HFN_rbox(p, r, pm - 16.0, pm + 16.0, 16.0, 6.0, G["a"] / 2), np.maximum(48.0 - qs, qs - 66.0))   # прилив под ниппель (Т23)
            d = SD.smin(d, boss, 4.0)
            d = cut(d, ci)
            d = cut(d, np.maximum(np.hypot(p - pm, r - G["a"] / 2) - 12.5, np.maximum(46.0 - qs, qs - 67.0)))           # резьба M27×2 под ниппель (ОЦЕНКА)
            d = cut(d, np.maximum(np.hypot(p - pm, r - G["a"] / 2) - 7.0, np.maximum(10.0 - qs, qs - 47.0)))            # канал напора
            d = cut(d, kidney(p, q, r, G, PK_1, c0, +1, 12.0, QMIN_1))
            d = cut(d, chan(p, q, r, -1, c0 + 2, pm, G["a"] / 2, 25.0, QMIN_1, 24.0))
            d = cut(d, chan(p, q, r, +1, c0 + 2, pm, G["a"] / 2, 14.0, QMIN_1, 20.0))
            d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], c0 - 2, c0 + 20.0))
            d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], c0 - 2, c0 + 20.0))
            d = cut(d, holes(p, q, r, BOLTS_1, 6.5, c0 - 2, c1 + 2))
            d = cut(d, holes(p, q, r, DOWELS_1, 4.01, c0 - 2, c0 + 10.5))
            d = cut(d, groove_O(p, q, r, G, PK_1, c0, +1, 5.0, 2.6, 1.8))
            return d
        return ob(key, "cover_t", "705-17-01121", fig, cast(key, (c0 - 2, -76, -55), (cb + 2, 76, 97), 0.7, f), "steel_light", RHO_AL)

    def bolts_1(key, fig, seat, L):
        for (br_, bq_) in BOLTS_1:
            washer(key, "washer_t", "01643-51232", fig, seat, bq_, br_, 6.5, 11.5, 2.5, +1)
            shcs(key, "bolt_t", "01252-6%s" % {70: "1270", 95: "1295"}[int(L)], fig, seat + 2.5, bq_, br_, 12.0, L, -1)

    def coupling2(key, tag, pn, fig, p0, p1, z_a, z_b, pm):
        nseg = NSEG
        ia = np.maximum(spline_rho(z_a[0], z_a[1], nseg) + 0.25, z_a[0] - 2.0)
        ib = np.maximum(spline_rho(z_b[0], z_b[1], nseg) + 0.25, z_b[0] - 2.0)
        return ob(key, tag, pn, fig, rev(key, 0.0, 0.0, [(p0, ia), (p0, 18.0), (p1, 18.0), (p1, ib), (pm, ib), (pm, ia)], nseg, True), "steel", RHO_ST)

    def tail_sh(s):
        key, G, fig = "sh", G1_6, "F3300-008035"
        t0, t1 = s["tbr"]
        frame_bracket(key, "bracket_t", "705-19-01710", fig, s["tbr"], body_1,
                      [(0, 0, 20.0, t0 - 2, t0 + 17.0), (0, 0, 13.0, t0 + 16.0, t1 - 19.0), (0, 0, G["rbu"], t1 - 20.0, t1 + 2), (0, G["a"], G["rbu"], t1 - 20.0, t1 + 2)],
                      (BOLTS_1, 5.1), 16.0, (G, PK_1, t1, -1, 5.0, 2.6, 1.8), DOWELS_1, (4.0, 20.0))
        g0, g1 = section(key, 3, fig, G, s["tcase"], PK_1, case_1, "705-17-19010", BOX_1, "steel_light", [(BOLTS_1, 6.5)], DOWELS_1, (4.0, 20.0),
                         t1 - 20.0, s["tcov"][0] + 20.0, "705-17-01610", "705-17-19510", SEAL_1, "705-67-01380", 5.0, 2.4)
        cover_1(key, fig, s["tcov"], G)
        rings = [(t0 - 8.0, 8.0), (t0 - 6.5, ("S", 10.0, 13)), (t0 + 14.0, ("S", 10.0, 13)), (t0 + 15.5, G["rj"])] + teeth(g0, g1, G) + \
                [(s["tcov"][0] + 19.0, G["rj"]), (s["tcov"][0] + 20.0, G["rj"] - 1.0)]
        ob(key, "drive_t", "705-17-19450", fig, gear_mesh(key, 0.0, G, rings), "steel", RHO_ST)
        for (nm, p0, p1) in (("bush_tbr", t1 - 19.0, t1), ("bush_tcov", s["tcov"][0], s["tcov"][0] + 19.0)):
            for rr in (0.0, G["a"]):
                ring(key, nm, "705-17-01351", fig, 0.0, rr, G["rj"] + 0.05, G["rbu"], p0, p1)
        for (dr, dq) in DOWELS_SQ:
            dowel(key, "dowel_tsq", "04020-01228", fig, t0 - 8.0, dq, dr, 6.0, 20.0)
        bolts_1(key, fig, s["tcov"][1], 70.0)
        # муфта 705-19-01330 (шлицы вала секции 2 R12 z13 / вала (1)6 R10 z13), стык 2: кольцо 705-17-04481, винты M14×45
        c2_1 = s["car2"][1]
        coupling2(key, "coupling_t", "705-19-01330", "F3300-008037", c2_1 - 28.0, t0 + 13.5, (12.0, 13), (10.0, 13), c2_1 - 8.0)
        oring_c(key, "oring_c2", "705-17-04481", "F3300-008036", c2_1 - 1.2, 36.0, 3.4, sec=ell_sec(1.7, 1.15))
        for (br_, bq_) in SQ_BOLTS:
            washer(key, "washer_c2", "705-17-04980", "F3300-008036", t0 + 16.0, bq_, br_, 7.6, 12.4, 3.0, +1)
            shcs(key, "bolt_c2", "01252-61445", "F3300-008036", t0 + 19.0, bq_, br_, 14.0, 45.0, -1)
        # пластина-заглушка 705-17-01880 на входе крышки (4 × M10×25 01010-81025, шайбы 01643-51032, кольцо 07000-E3032)
        tc0, tc1 = s["tcov"]
        pm = tc0 + 0.5 * TCOV_BLOCK
        dia, s1, s2, bd = PORT["in_1"]
        def f_pl(p, q, r):
            d = np.maximum(HFN_rbox(p, r, pm - 19.0, pm + 19.0, 37.0, 5.0, G["a"] / 2), np.maximum(-76.0 - q, q + 66.0))
            d = cut(d, np.maximum(np.abs(np.hypot(p - pm, r - G["a"] / 2) - 17.0) - 1.2, np.maximum(-68.3 - q, q + 65.0)))   # канавка кольца E3032
            return cut(d, np.min([np.hypot(p - pm - sp * s1 / 2, r - G["a"] / 2 - sr * s2 / 2) - 5.5 for sp in (-1, 1) for sr in (-1, 1)], 0))
        ob(key, "plate_t", "705-17-01880", "F3300-008037", cast(key, (pm - 22, -78.5, -16), (pm + 22, -64.0, 58), 0.5, f_pl), "steel", RHO_ST)
        O, ep, eq, er = frame(key)
        pts = [W(key, pm + 17.0 * math.sin(t), -67.1, G["a"] / 2 + 17.0 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
        ob(key, "oring_t", "07000-E3032", "F3300-008037", sweep(bmesh.new(), pts, eq, ell_sec(1.1, 1.0), closed=True), "rubber", RHO_RB)
        for sp in (-1, 1):
            for sr in (-1, 1):
                pq = (pm + sp * s1 / 2, G["a"] / 2 + sr * s2 / 2)
                bm = bmesh.new()
                FST.ring_washer(bm, Vector(tuple(W(key, pq[0], -76.0, pq[1]))), Vector(tuple(-eq)), 5.5 / 1000, 10.0 / 1000, 2.0 / 1000)
                ob(key, "washer_pt", "01643-51032", "F3300-008037", bm, "zinc", RHO_ST)
                bm = bmesh.new()
                FST.bolt(bm, Vector(tuple(W(key, pq[0], -78.0, pq[1]))), Vector(tuple(-eq)), 0.010, 0.025)
                ob(key, "bolt_pt", "01010-81025", "F3300-008037", bm, "zinc", RHO_ST)

    # ================================================================ насос ГТР и КПП SDR(30)100+100+SA(1)25
    def sdr():
        key, G = "tc", G100
        s = ST[key]
        fA, fB, fM = "F3300-008030", "F3300-008031", "F3300-008032"
        b1 = s["br1"][1]

        def f_br(p, q, r):
            fl = ext(_flange_D(q, r), p, 0.0, s["flange"][1], 2.0)
            neck = ext(np.minimum(c2(q, r, 0, 10.0, 84.0), case_D(q, r) + 6.0), p, s["flange"][1] - 4.0, 42.0)
            d = SD.smin(SD.smin(fl, neck, 8.0), ext(case_D(q, r), p, 32.0, b1, 2.0), 10.0)
            d = np.maximum(d, p - b1)
            rq = np.hypot(q, r)
            d = np.minimum(d, np.maximum(np.maximum(np.abs(rq - 56.25) - 6.25, np.maximum(s["pilot"][0] - p, p - 1.0)), (s["pilot"][0] + 0.8 - p) - (62.5 - rq)))
            d = cut(d, cylp(p, q, r, 0, 0, 29.0, -1.0, 14.6))                          # манжета 705-94-80820 + опорное кольцо
            d = cut(d, cylp(p, q, r, 0, 0, 31.0, 0.0, 2.8))                            # канавка кольца 04065-05820
            d = cut(d, cylp(p, q, r, 0, 0, 20.0, 14.0, b1 - 35.0))
            d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], b1 - 36.0, b1 + 2))
            d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], b1 - 36.0, b1 + 2))
            d = cut(d, holes(p, q, r, BOLTS_D, 6.0, b1 - 32.0, b1 + 2))
            d = cut(d, holes(p, q, r, DOWELS_D, 4.01, b1 - 10.5, b1 + 2))
            d = cut(d, groove_O(p, q, r, G, PK_D, b1, -1, 7.0, 3.4, 2.3))
            for (hq, hr) in pad_holes(key):
                d = cut(d, cylp(p, q, r, hq, hr, 6.75, -5, s["flange"][1] + 1))
                d = cut(d, cylp(p, q, r, hq, hr, 13.5, s["flange"][1], 50.0))
            d = cut(d, np.maximum(np.abs(rq - 66.8) - 1.9, np.maximum(-0.5 - p, p - 2.3)))
            return d
        ob(key, "bracket1", "705-95-80010", fA, cast(key, (s["pilot"][0] - 2, -98, -96), (b1 + 2, 98, 152), 1.2, f_br), "steel_light", RHO_AL)
        sl = [(BOLTS_D, 7.5)]
        a0, a1 = section(key, 1, fA, G, s["case1"], PK_D, case_D, "705-94-40021", BOX_D, "black", sl, DOWELS_D, (4.0, 20.0),
                         b1 - 36.0, s["car1"][0] + 36.0, ("705-94-80721", "705-94-80711"), "705-94-40510", None, "705-94-80770", 7.0, 3.0,
                         (BOLTS_D, 10.01, 10.0))
        b0_, b1_ = section(key, 2, fA, G, s["case2"], PK_D, case_D, "705-94-40021", BOX_D, "black", sl, DOWELS_D, (4.0, 20.0),
                           s["car1"][1] - 36.0, s["car2"][0] + 36.0, ("705-94-80721", "705-94-80711"), "705-94-40510", None, "705-94-80770", 7.0, 3.0)

        def body_ports(name, pn, span, rear):
            c0, c1 = span
            pm = c0 + 0.5 * (c1 - c0)

            def f(p, q, r):
                d = ext(body_D(q, r), p, c0, c1, 3.0)
                bi, ci = port(p, q, r, -1, pm, G["a"] / 2, "in_2", 92.0, 30.0)
                bo, co = port(p, q, r, +1, pm, G["a"] / 2, "out_0.75", 92.0, 30.0)
                d = SD.smin(SD.smin(d, bi, 5.0), bo, 5.0)
                d = np.maximum(d, np.maximum(c0 - p, p - c1))
                d = cut(d, kidney(p, q, r, G, PK_D, c0, +1, 24.0, QMIN_D))
                d = cut(d, chan(p, q, r, -1, c0 + 2, pm, G["a"] / 2, 50.0, QMIN_D, 38.0))
                d = cut(d, chan(p, q, r, +1, c0 + 2, pm, G["a"] / 2, 19.0, QMIN_D, 32.0))
                d = cut(d, ci)
                d = cut(d, co)
                d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], c0 - 2, c0 + 36.0))
                d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], c0 - 2, c0 + 36.0))
                d = cut(d, holes(p, q, r, BOLTS_D, 7.5, c0 - 2, c1 + 2))
                d = cut(d, holes(p, q, r, DOWELS_D, 4.01, c0 - 2, c0 + 10.5))
                d = cut(d, groove_O(p, q, r, G, PK_D, c0, +1, 7.0, 3.4, 2.3))
                if rear == "carrier":
                    d = cut(d, holes(p, q, r, BOLTS_D, 10.01, c0 - 2, c0 + 10.0))                 # втулки 569-15-41310
                    d = cut(d, cylp(p, q, r, 0, 0, G["rbu"], c1 - 36.0, c1 + 2))
                    d = cut(d, cylp(p, q, r, 0, G["a"], G["rbu"], c1 - 36.0, c1 + 2))
                    d = cut(d, cylp(p, q, r, 0, 0, 20.0, c0 + 35.0, c1 - 35.0))
                    d = cut(d, holes(p, q, r, DOWELS_D, 4.01, c1 - 10.5, c1 + 2))
                    d = cut(d, groove_O(p, q, r, G, PK_D, c1, -1, 7.0, 3.4, 2.3))
                else:
                    d = cut(d, cylp(p, q, r, 0, 0, 20.0, c0 + 35.0, c1 + 2))                    # расточка муфты 705-17-01330
                    d = cut(d, holes(p, q, r, BOLTS_D, 15.0, c1 - 20.0, c1 + 2))                  # цековки головок стяжных болтов
                    d = cut(d, holes(p, q, r, [(-30.0, 40.0), (-30.0, -40.0), (72.0, 40.0), (72.0, -40.0)], 4.25, c1 - 18.0, c1 + 2))   # M10 болтов 19
                    d = cut(d, holes(p, q, r, [(-46.0, 0.0), (88.0, 0.0)], 4.01, c1 - 10.5, c1 + 2))
                return d
            return ob(key, name, pn, fA, cast(key, (c0 - 2, -106, -80), (c1 + 2, 106, 137), 1.2, f), "steel_light", RHO_AL)
        body_ports("carrier", "705-94-81220", s["car1"], "carrier")
        body_ports("cover", "705-95-81310", s["car2"], "cover")
        # втулки 705-94-80610 (ведущая ось) / 705-94-80620 (ведомая): кронштейн 1, носитель ×2, крышка
        for (nm, p0, p1) in (("bush_br1", b1 - 35.0, b1), ("bush_car_f", s["car1"][0], s["car1"][0] + 35.0), ("bush_car_r", s["car1"][1] - 35.0, s["car1"][1]),
                             ("bush_cov", s["car2"][0], s["car2"][0] + 35.0)):
            ring(key, nm, "705-94-80610", fA, 0.0, 0.0, G["rj"] + 0.05, G["rbu"], p0, p1)
            ring(key, nm, "705-94-80620", fA, 0.0, G["a"], G["rj"] + 0.05, G["rbu"], p0, p1)
        # ведущая 1 (705-94-40610): шлицы Ø30 (14 з.), шейка манжеты Ø38, шейки Ø40, гнездо внутренних шлицев сзади
        cr0, cr1 = s["car1"]
        rings = [(s["shaft0"], 11.0), (s["shaft0"] + 1.5, ("S", 15.0, 14)), (-9.0, ("S", 15.0, 14)), (-7.5, 15.0), (-1.0, 15.0), (0.0, 19.0),
                 (b1 - 37.0, 19.0), (b1 - 36.0, G["rj"])] + teeth(a0, a1, G) + \
                [(cr0 + 36.0, G["rj"]), (cr0 + 37.0, 18.0), (cr0 + 62.0, 18.0), (cr0 + 62.0, ("I", 11.0, 13)), (cr0 + 38.0, ("I", 11.0, 13)), (cr0 + 38.0, 2.0)]
        ob(key, "drive1", "705-94-40610", fA, gear_mesh(key, 0.0, G, rings), "steel", RHO_ST)
        # ведущая 2 (705-94-40760): передние шлицы Ø22 в гнезде ведущей 1, шейки, задние шлицы Ø24 к муфте 705-17-01330
        cv0, cv1 = s["car2"]
        rings = [(cr0 + 40.0, 7.0), (cr0 + 41.5, ("S", 11.0, 13)), (cr0 + 61.5, ("S", 11.0, 13)), (cr0 + 62.8, 11.0), (cr0 + 64.0, 16.0), (cr1 - 37.0, 16.0),
                 (cr1 - 36.0, G["rj"])] + teeth(b0_, b1_, G) + \
                [(cv0 + 36.0, G["rj"]), (cv0 + 37.0, 15.0), (cv0 + 41.0, 15.0), (cv0 + 42.5, ("S", 12.0, 13)), (cv0 + 72.0, ("S", 12.0, 13)), (cv0 + 73.5, 9.0)]
        ob(key, "drive2", "705-94-40760", fA, gear_mesh(key, 0.0, G, rings), "steel", RHO_ST)
        # манжета, опорное кольцо уплотнения 705-40-80640, стопорное кольцо 04065-05820
        ob(key, "oilseal", "705-94-80820", fA, rev(key, 0.0, 0.0, [(2.6, 19.06), (2.6, 28.98), (11.4, 28.98), (11.4, 25.0), (6.5, 21.5), (6.5, 19.06)], 64, True), "rubber", RHO_RB)
        ring(key, "seal_backup", "705-40-80640", fA, 0.0, 0.0, 19.3, 28.98, 11.45, 13.5, "plastic", 1400.0)
        ring(key, "snapring", "04065-05820", fA, 0.0, 0.0, 25.0, 30.95, 0.5, 2.3, "steel", RHO_ST)
        # стяжные болты 705-94-84230 M14 (головки в цековках крышки), шайбы 01643-31445, втулки 569-15-41310 (стык корпус 1 / носитель)
        seat = cv1 - 20.0
        for (br_, bq_) in BOLTS_D:
            washer(key, "washer", "01643-31445", fA, seat, bq_, br_, 7.6, 14.0, 4.0, +1)
            shcs(key, "bolt", "705-94-84230", fA, seat + 4.0, bq_, br_, 14.0, seat + 4.0 - (b1 - 30.0), -1)
            ring(key, "sleeve", "569-15-41310", fA, bq_, br_, 7.6, 9.99, s["case1"][1] - 9.0, cr0 + 9.0, "steel", RHO_ST)
        # кронштейн 705-17-01971 (переходник к SA(1)25) с кольцом 705-17-01430, болты 19 M10×30 → крышка
        k0, k1 = s["br4"]

        def f_b4(p, q, r):
            d = ext(rb2(q, r, -70.0, 70.0, -56.0, 98.0, 14.0), p, k0, k1, 2.0)
            d = cut(d, cylp(p, q, r, 0, 0, 20.0, k0 - 2, k1 + 2))
            d = cut(d, holes(p, q, r, [(-30.0, 40.0), (-30.0, -40.0), (72.0, 40.0), (72.0, -40.0)], 5.5, k0 - 2, k1 + 2))
            d = cut(d, holes(p, q, r, [(-30.0, 40.0), (-30.0, -40.0), (72.0, 40.0), (72.0, -40.0)], 9.0, k1 - 12.0, k1 + 2))
            d = cut(d, holes(p, q, r, [(-40.0, 54.0), (-40.0, -54.0), (82.0, 54.0), (82.0, -54.0)], 5.1, k0 + 1.0, k1 + 2))
            d = cut(d, holes(p, q, r, [(-46.0, 0.0), (88.0, 0.0)], 4.01, k0 - 2, k0 + 10.5))
            d = cut(d, holes(p, q, r, [(21.0, 62.0), (21.0, -62.0)], 4.01, k1 - 10.5, k1 + 2))
            d = cut(d, np.maximum(np.abs(np.hypot(q, r) - 34.0) - 1.9, np.maximum(k0 - 1 - p, p - k0 - 2.6)))
            return d
        ob(key, "bracket4", "705-17-01971", fA, cast(key, (k0 - 2, -72, -58), (k1 + 2, 72, 100), 0.8, f_b4), "steel_light", RHO_AL)
        oring_c(key, "oring_b4", "705-17-01430", fA, k0 + 1.3, 34.0, 3.6, sec=ell_sec(1.8, 1.25))
        for (dr, dq) in [(-46.0, 0.0), (88.0, 0.0)]:
            dowel(key, "dowel_b4", "04020-00820", fA, k0 - 10.0, dq, dr, 4.0, 20.0)
        for (br_, bq_) in [(-30.0, 40.0), (-30.0, -40.0), (72.0, 40.0), (72.0, -40.0)]:
            washer(key, "washer_19", "01643-51032", fB, k1 - 12.0, bq_, br_, 5.5, 8.9, 2.0, +1)
            shcs(key, "bolt_19", "01252-61030", fB, k1 - 10.0, bq_, br_, 10.0, 30.0, -1)
        # SA(1)25: кронштейн 705-17-01541 (фланец + тело), манжета 705-17-01950, пластина 705-17-01860
        t0, t1 = s["tbr"]
        GA = G1_25

        def f_sab(p, q, r):
            d = SD.smin(ext(rb2(q, r, -70.0, 70.0, -56.0, 98.0, 14.0), p, t0, t0 + 16.0, 2.0), ext(body_1(q, r), p, t0 + 8.0, t1, 2.0), 6.0)
            d = np.maximum(d, np.maximum(t0 - p, p - t1))
            d = cut(d, cylp(p, q, r, 0, 0, 17.5, t0 - 2, t0 + 11.6))
            d = cut(d, cylp(p, q, r, 0, 0, 13.0, t0 + 11.0, t1 - 17.0))
            d = cut(d, cylp(p, q, r, 0, 0, GA["rbu"], t1 - 18.0, t1 + 2))
            d = cut(d, cylp(p, q, r, 0, GA["a"], GA["rbu"], t1 - 18.0, t1 + 2))
            d = cut(d, holes(p, q, r, [(-40.0, 54.0), (-40.0, -54.0), (82.0, 54.0), (82.0, -54.0)], 6.5, t0 - 2, t0 + 18))
            d = cut(d, holes(p, q, r, [(-40.0, 54.0), (-40.0, -54.0), (82.0, 54.0), (82.0, -54.0)], 12.2, t0 + 16.0, t1 + 2))   # головки болтов 16 и шайбы
            d = cut(d, holes(p, q, r, BOLTS_1, 5.1, t1 - 16.0, t1 + 2))
            d = cut(d, holes(p, q, r, DOWELS_1, 4.01, t1 - 10.5, t1 + 2))
            d = cut(d, holes(p, q, r, [(21.0, 62.0), (21.0, -62.0)], 4.01, t0 - 2, t0 + 10.5))
            d = cut(d, groove_O(p, q, r, GA, PK_1, t1, -1, 5.0, 2.6, 1.8))
            return d
        ob(key, "bracket_sa", "705-17-01541", fB, cast(key, (t0 - 2, -72, -58), (t1 + 2, 72, 100), 0.7, f_sab), "steel_light", RHO_AL)
        for (dr, dq) in [(21.0, 62.0), (21.0, -62.0)]:
            dowel(key, "dowel_sa", "04020-00820", fB, t0 - 10.0, dq, dr, 4.0, 20.0)
        ob(key, "oilseal_sa", "705-17-01950", fB, rev(key, 0.0, 0.0, [(t0 + 1.5, 12.06), (t0 + 1.5, 17.48), (t0 + 9.5, 17.48), (t0 + 9.5, 15.0), (t0 + 5.0, 13.0), (t0 + 5.0, 12.06)], 64, True), "rubber", RHO_RB)
        ring(key, "plate_sa", "705-17-01860", fB, 0.0, 0.0, 12.6, 17.48, t0 + 9.55, t0 + 11.55, "steel", RHO_ST)
        for (br_, bq_) in [(-40.0, 54.0), (-40.0, -54.0), (82.0, 54.0), (82.0, -54.0)]:
            washer(key, "washer_16", "01643-51232", fB, t0 + 16.0, bq_, br_, 6.5, 11.5, 2.5, +1)
            shcs(key, "bolt_16", "01252-61240", fB, t0 + 18.5, bq_, br_, 12.0, 40.0, -1)
        g0, g1 = section(key, 4, fB, GA, s["tcase"], PK_1, case_1, "705-17-28010", BOX_1, "steel_light", [(BOLTS_1, 6.5)], DOWELS_1, (4.0, 20.0),
                         t1 - 18.0, s["tcov"][0] + 20.0, "705-17-01610", "705-17-28510", SEAL_1, "705-67-01380", 5.0, 2.4)
        cover_1(key, fB, s["tcov"], GA)
        for (nm, p0, p1) in (("bush_sab", t1 - 17.0, t1), ("bush_sac", s["tcov"][0], s["tcov"][0] + 19.0)):
            for rr in (0.0, GA["a"]):
                ring(key, nm, "705-17-01351", fB, 0.0, rr, GA["rj"] + 0.05, GA["rbu"], p0, p1)
        bolts_1(key, fB, s["tcov"][1], 95.0)
        rings = [(k0 - 0.5, 8.0), (k0 + 1.0, ("S", 10.0, 13)), (t0 - 2.5, ("S", 10.0, 13)), (t0 - 1.0, GA["rj"])] + teeth(g0, g1, GA) + \
                [(s["tcov"][0] + 19.0, GA["rj"]), (s["tcov"][0] + 20.0, GA["rj"] - 1.0)]
        ob(key, "drive_sa", "705-17-28940", fB, gear_mesh(key, 0.0, GA, rings), "steel", RHO_ST)
        coupling2(key, "coupling_sa", "705-17-01330", fB, cv0 + 56.0, t0 - 3.0, (12.0, 13), (10.0, 13), k0 - 2.0)
        # крепление: кольцо 07000-B2130, болты 01010-81235, шайбы 01643-31232
        oring_c(key, "oring_mount", "07000-B2130", fM, 1.15, 66.8, 3.1, sec=ell_sec(1.8, 1.1))
        for (hq, hr) in pad_holes(key):
            washer(key, "washer_mount", "01643-31232", fM, s["flange"][1], hq, hr, 6.5, 12.5, 3.2, +1)
            hexbolt(key, "bolt_mount", "01010-81235", fM, s["flange"][1] + 3.2, hq, hr, 12.0, 35.0, -1)

    # ================================================================ насосы SAR(4)180+180 (+ (1)6)
    for key in [k for k in ("sh", "bc") if k in keys]:
        s = ST[key]
        G = G180
        f1, f2 = ("F3300-008033", "F3300-008034") if key == "sh" else ("F3300-008027", "F3300-008028")
        fcpl = "F3300-008036" if key == "sh" else "F3300-008028"
        fmnt = "F3300-008038" if key == "sh" else "F3300-008029"
        b1 = s["br1"][1]
        bracket1_S(key, f1)
        a0, a1 = section(key, 1, f1, G, s["case1"], PK_S, case_S, "705-17-45010", BOX_S, "steel_light", BOLTS_S, DOWELS_S, (9.0, 42.0),
                         b1 - 40.0, s["car1"][0] + 40.0, "705-17-04611", "705-17-45510", SEAL_S, "705-17-04382")
        carrier_S(key, "carrier1", "705-17-04221" if key == "sh" else "705-18-04260", f1, s["car1"], ("sq", 27.0), ("in_2.5", "out_1.5" if key == "sh" else "out_1.25"))
        br2 = s["br2"]
        frame_bracket(key, "bracket2", "705-17-04520", f2, br2, case_S,
                      [(0, 0, G["rbu"], br2[0] - 2, br2[1] + 2), (0, G["a"], G["rbu"], br2[0] + 4.0, br2[1] + 2)],
                      (BOLTS_S_LONG + BOLTS_S_SHORT, 6.0), 26.0, (G, PK_S, br2[1], -1, 8.0, 3.6, 2.4), DOWELS_S, (9.0, 42.0))
        b0_, b1_ = section(key, 2, f2, G, s["case2"], PK_S, case_S, "705-17-45010", BOX_S, "steel_light", BOLTS_S, DOWELS_S, (9.0, 42.0),
                           br2[0] + 4.0, s["car2"][0] + 40.0, "705-17-04611", "705-17-45510", SEAL_S, "705-17-04382")
        if key == "sh":
            carrier_S(key, "carrier2", "705-19-04240", f2, s["car2"], ("sq", 20.0), ("in_2.5", "out_1.5"))
        else:
            carrier_S(key, "cover2", "705-18-04180", f2, s["car2"], ("closed",), ("in_2.5", "out_1.25"))
        # ведущая 1 (705-17-45430): шлицы привода Ø36 (17 з.), шейка манжеты Ø45, шейки Ø50, задние шлицы Ø30 к муфте
        rings = [(s["shaft0"], 14.0), (s["shaft0"] + 1.5, ("S", 18.0, 17)), (-9.0, ("S", 18.0, 17)), (-7.5, 18.0), (-1.0, 18.0), (0.0, 22.5),
                 (b1 - 41.0, 22.5), (b1 - 40.0, G["rj"])] + teeth(a0, a1, G) + \
                [(s["car1"][0] + 40.0, G["rj"]), (s["car1"][0] + 41.0, 18.0), (s["car1"][1] - 44.0, 18.0), (s["car1"][1] - 42.5, ("S", 15.0, 15)),
                 (s["car1"][1] - 25.5, ("S", 15.0, 15)), (s["car1"][1] - 24.0, 12.0)]
        ob(key, "drive1", "705-17-45430", f1, gear_mesh(key, 0.0, G, rings), "steel", RHO_ST)
        # ведущая 2: передние шлицы в муфте; задние шлицы к муфте 705-19-01330 (sh) / глухой конец (bc)
        c2_0, c2_1 = s["car2"]
        rear = ([(c2_0 + 40.0, G["rj"]), (c2_0 + 41.0, 15.0), (c2_1 - 30.0, 15.0), (c2_1 - 28.5, ("S", 12.0, 13)),
                 (c2_1 - 12.5, ("S", 12.0, 13)), (c2_1 - 11.0, 9.0)] if key == "sh" else [(c2_0 + 38.0, G["rj"]), (c2_0 + 39.0, G["rj"] - 1.0)])
        rings = [(s["car1"][1] - 21.0, 12.0), (s["car1"][1] - 19.5, ("S", 15.0, 15)), (s["car1"][1] - 1.5, ("S", 15.0, 15)), (s["car1"][1], 18.0),
                 (br2[0] + 3.0, 18.0), (br2[0] + 4.0, G["rj"])] + teeth(b0_, b1_, G) + rear
        ob(key, "drive2", "705-29-45370" if key == "sh" else "705-17-45450", f2, gear_mesh(key, 0.0, G, rings), "steel", RHO_ST)
        # втулки 705-17-04352 (по 2 в кронштейне 1, носителе 1, кронштейне 2, носителе 2 / крышке 2)
        for (nm, p0, p1, fg) in (("br1", b1 - 39.0, b1, f1), ("car1", s["car1"][0], s["car1"][0] + 39.0, f1),
                                 ("br2", br2[0] + 5.0, br2[1], f2), ("car2", c2_0, c2_0 + 39.0, f2)):
            for rr in (0.0, G["a"]):
                ring(key, "bush_" + nm, "705-17-04352", fg, 0.0, rr, G["rj"] + 0.06, G["rbu"], p0, p1)
        # манжета 704-17-05811, пластина 705-17-04870, стопорное кольцо 04065-06220 (кронштейн 1)
        ob(key, "oilseal", "704-17-05811", f1, rev(key, 0.0, 0.0, [(3.1, 22.56), (3.1, 30.98), (12.5, 30.98), (12.5, 27.5), (7.0, 24.5), (7.0, 22.56)], 64, True), "rubber", RHO_RB)
        ring(key, "plate", "705-17-04870", f1, 0.0, 0.0, 23.6, 30.98, 12.55, 14.9, "steel", RHO_ST)
        ring(key, "snapring", "04065-06220", f1, 0.0, 0.0, 28.0, 32.95, 0.5, 2.5, "steel", RHO_ST)          # канавка 0…3,0
        # стяжные болты 705-17-04680 (длинные) / 04750 (короткие) и шайбы 705-17-04980
        for (sec, (cc0, cc1), thr, fg) in ((1, s["car1"], b1 - 28.0, f1), (2, s["car2"], br2[1] - 24.0, f2)):
            for (pts, seat, pn) in ((BOLTS_S_LONG, cc1 - 17.0, "705-17-04680"), (BOLTS_S_SHORT, cc1 - 47.0, "705-17-04750")):
                for (br_, bq_) in pts:
                    washer(key, "washer%d" % sec, "705-17-04980", fg, seat, bq_, br_, 7.6, 12.4, 3.0, +1)
                    shcs(key, ("bolt_long%d" if pn.endswith("680") else "bolt_short%d") % sec, pn, fg, seat + 3.0, bq_, br_, 14.0, seat + 3.0 - thr, -1)
        # штифты рамок 04020-01228 (Ø12×20): носитель 1 ↔ кронштейн 2
        for (dr, dq) in DOWELS_SQ:
            dowel(key, "dowel_sq", "04020-01228", f2, br2[0] - 8.0, dq, dr, 6.0, 20.0)
        # муфта 705-17-04330, кольцо 705-17-04481, винты M14×45 01252-61445 с шайбами 705-17-04980 (рамка кронштейна 2 → носитель 1)
        nseg = NSEG
        inner = np.maximum(spline_rho(15.0, 15, nseg) + 0.25, 12.8)
        ob(key, "coupling", "705-17-04330", fcpl, rev(key, 0.0, 0.0, [(s["car1"][1] - 41.5, inner), (s["car1"][1] - 41.5, 26.0),
                                                                    (s["car1"][1] - 2.0, 26.0), (s["car1"][1] - 2.0, inner)], nseg, True), "steel", RHO_ST)
        oring_c(key, "oring_c", "705-17-04481", fcpl, s["car1"][1] - 1.2, 36.0, 3.4, sec=ell_sec(1.7, 1.15))
        for (br_, bq_) in SQ_BOLTS:
            washer(key, "washer_c", "705-17-04980", fcpl, br2[0] + 16.0, bq_, br_, 7.6, 12.4, 3.0, +1)
            shcs(key, "bolt_c", "01252-61445", fcpl, br2[0] + 19.0, bq_, br_, 14.0, 45.0, -1)
        # крепление к площадке: кольцо 07000-B2130 в торцевой канавке, болты 01010-81235 M12×35, шайбы 01643-31232
        oring_c(key, "oring_mount", "07000-B2130", fmnt, 1.15, 66.8, 3.1, sec=ell_sec(1.8, 1.1))
        for (hq, hr) in pad_holes(key):
            washer(key, "washer_mount", "01643-31232", fmnt, s["flange"][1], hq, hr, 6.5, 12.5, 3.2, +1)
            hexbolt(key, "bolt_mount", "01010-81235", fmnt, s["flange"][1] + 3.2, hq, hr, 12.0, 35.0, -1)
        if key == "sh":
            tail_sh(s)
    if "tc" in keys:
        sdr()
    return out
