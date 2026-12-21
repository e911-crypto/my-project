"""Распределительный клапан рулевого управления (demand valve) 702-21-02700 на кронштейне гидробака.

Группы каталога: H0100-011007…011009 (рис. 357–359, клапан с внутренними деталями), H0100-011010 (рис. 360, крепление).
Таблица размеров и источники — docs/measure/hyd_demand_valve.md (мануал SRU05913-00 стр. 227–229: виды, разрезы, пружины, моменты).

Оси клапана (мм): u — вдоль золотника от торца корпуса со стороны крышки 3 (u = 0) к пробке 4 (u = L); v — от грани портов
C / E / F / D / G (v = 0) вглубь корпуса к опорной грани (v = 143); w — от грани портов A / B (w = 0) к противоположной (w = 234).
На машине (рис. 360, 367–369): грань портов C / E / F — вверх (трубы к клапану подъёма и рулевому клапану подходят сверху),
порты A / B — к лонжерону (−X), корпус пружины — вперёд (−Y): u → +Y, v → −Z, w → +X (тройка (u, w, v) правая).
Клапан стоит опорной гранью на кронштейне бака 561-60-81141 (лист 9 мм, верх Z 1,421), 3 болта M12 × 30 снизу —
только через лист перед полкой бака (Y < −0,86): ввёртывание 30 − 9 − 3,2 = 17,8 мм. Место клапана на кронштейне — ОЦЕНКА.
Мир — оси сцены самосвала (м): X — влево, Y — назад, Z — вверх.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_sdf as SD  # noqa: E402
import hd785_pto_pumps as PP  # noqa: E402

# ---------------------------------------------------------------- таблица (docs/measure/hyd_demand_valve.md), мм
L, VB, WB = 278.0, 143.0, 234.0               # корпус 1: длина u (274…282), глубина v (142…144), высота w (226…240)
AX = (82.0, 104.0)                            # ось золотника (v, w): вид сверху 82; вид сбоку 101,5, разрез B-B 106
R_SP = 19.0                                   # расточка золотника Ø38 (разрез B-B: поясы 120 пкс / 3,10)
CHK = (82.0, 44.5, 11.5)                      # обратный клапан (поз. 10–14): ось (v, w), расточка Ø23 — разрез B-B
RLF = (82.0, 200.0, 15.0)                     # разгрузочный клапан 709-10-56500: ось (v, w), расточка Ø30 — вид слева, B-B
PLG3 = (82.0, 177.0, 14.0)                    # пробка 20 (мануал «3»): ось (v, w), Ø28
ORF = (82.0, 151.0)                           # пробка 07040-11209 с дросселем 702-21-26162 (вид слева: шестигранник над клапаном)
# порты: (центр u, центр второй оси, Ø канала, шаг отверстий по u, шаг по второй оси, резьба мм) — вид сверху / сбоку
PORT_AB = {"A": (50.0, 82.0), "B": (151.0, 82.0)}            # грань w = 0, вторая ось v
CODE61_15 = (35.7, 69.9, 12.0)                               # 1½" код 61: короткий × длинный шаг, M12 (A / B: короткий — вдоль u)
PORT_C = (96.0, 101.5, 38.0)                                 # грань v = 0, вторая ось w; длинный шаг 69,9 вдоль u
PORT_E = (173.0, 179.0, 30.0, 66.7, 31.8, 12.0)              # 1¼" код 62 (ОЦЕНКА класса по шагу 64 × 33)
PORT_F = (55.0, 188.0, 26.0, 58.7, 30.2, 10.0)               # 1¼" код 61, слив (ОЦЕНКА класса по шагу 64 × 34)
PORT_D = (202.0, 101.5, 19.0, 22.2, 47.6, 8.0)               # ¾" код 61 (разъёмный фланец 07371-30638, болты M8 × 30)
BLK31 = dict(u=(3.0, 31.0), w=(55.0, 150.0), h=20.0)         # блок LS 702-21-26180 на грани v = 0 (вид сбоку: 29 × 100 мм)
COVER = dict(t=42.0, a=117.0, b=80.0, bv=45.0, bw=21.0)      # крышка 3: фланец 117 (v) × 80 (w) × 42 (u), болты M18 ±45 / ±21
HOUS = dict(R=28.5, Ri=22.5, L=110.0)                        # корпус пружины Ø57 (вид сверху, B-B), длина 110 за фланцем
SPRING = dict(D=40.0, d=6.5, inst=155.0, free=221.7, n=17)   # пружина золотника 702-21-26141 (стр. 229): Ø40, в сборе 155
PLATE15 = dict(a=84.0, b=34.0, t=18.0, bv=30.0)              # планки 15 702-13-41320 (вид Z): 84 × 34 × 18, болты 16 M12 на ±30
MOUNT = [(55.0, 40.0), (55.0, 190.0), (160.0, 115.0)]        # резьба M12 под болты крепления (u, w) на опорной грани v = 143
# место на машине
X_AB = 1.050                                   # грань портов A / B (w = 0)
Y_U0 = -1.045                                  # торец u = 0 (крышка 3 — впереди); u = L → Y −0,767 (головки болтов кронштейна на −0,75)
Z_TOP = 1.421 + VB / 1000.0                    # грань C / E (v = 0); опорная грань на верху кронштейна Z 1,421
EU, EV, EW = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, -1.0]), np.array([1.0, 0.0, 0.0])
O = np.array([X_AB, Y_U0, Z_TOP])


def W(u, v, w):
    """Локальные мм → мир, м."""
    return O + (u * EU + v * EV + w * EW) / 1000.0


def rbox(x, y, z, lo, hi, r):
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    h = [(b - a) / 2 - r for a, b in zip(lo, hi)]
    qx, qy, qz = np.abs(x - c[0]) - h[0], np.abs(y - c[1]) - h[1], np.abs(z - c[2]) - h[2]
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r


def cyl_u(u, v, w, vc, wc, R, u0, u1):
    return np.maximum(np.hypot(v - vc, w - wc) - R, np.maximum(u0 - u, u - u1))


def cyl_v(u, v, w, uc, wc, R, v0, v1):
    return np.maximum(np.hypot(u - uc, w - wc) - R, np.maximum(v0 - v, v - v1))


def cyl_w(u, v, w, uc, vc, R, w0, w1):
    return np.maximum(np.hypot(u - uc, v - vc) - R, np.maximum(w0 - w, w - w1))


def port_holes(dd, fn, c1, c2, s1, s2, d_thr, depth, face0):
    """4 резьбовых отверстия (сверло 0,85 d) вокруг порта: fn(центр по 1-й оси, по 2-й, R, от, до)."""
    for a in (-1, 1):
        for b in (-1, 1):
            dd = np.maximum(dd, -fn(c1 + a * s1 / 2, c2 + b * s2 / 2, 0.425 * d_thr, face0 - 1.0, face0 + depth))
    return dd


def body_sdf(u, w, v):
    """Корпус 1 (литьё, мм; (u, w, v) — правая тройка)."""
    d = rbox(u, v, w, (0.0, 0.0, 0.0), (L, VB, WB), 7.0)
    # правый торец уже (вид сверху / Z: торцевая часть u > 228 по v 10…112)
    d = np.maximum(d, -rbox(u, v, w, (232.0, 112.0, -5.0), (L + 5, VB + 5, WB + 5), 6.0))
    # площадки портов: A / B на грани w = 0 (две «лопасти»), C / E / F / D на грани v = 0 — выступ 2 мм
    pab = np.minimum(rbox(u, v, w, (8.0, 29.0, -2.0), (100.0, 136.0, 3.0), 14.0), rbox(u, v, w, (101.0, 29.0, -2.0), (194.0, 136.0, 3.0), 14.0))
    pab = np.minimum(pab, rbox(u, v, w, (60.0, 52.0, -2.0), (140.0, 112.0, 3.0), 10.0))
    pce = rbox(u, v, w, (10.0, -2.0, 46.0), (225.0, 3.0, 222.0), 16.0)
    d = SD.smin(np.minimum(d, pab), pce, 1.5)
    # прилив под разгрузочный клапан и пробку дросселя на торце u = 0 (вид слева, B-B: снизу слева)
    d = SD.smin(d, cyl_u(u, v, w, RLF[0], RLF[1], 26.0, -6.0, 20.0), 4.0)
    # ------------- расточки и каналы
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], R_SP, -1.0, L + 1.0))                     # золотник Ø38 насквозь
    d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], 21.5, L - 24.0, L + 1.0))                 # под пробку 4 (M42)
    for g0, g1 in ((66.0, 84.0), (124.0, 138.0), (174.0, 194.0)):                              # кольцевые камеры у расточки
        d = np.maximum(d, -cyl_u(u, v, w, AX[0], AX[1], 25.0, g0, g1))
    d = np.maximum(d, -cyl_u(u, v, w, CHK[0], CHK[1], CHK[2], 128.0, L + 1.0))              # обратный клапан Ø23
    d = np.maximum(d, -cyl_u(u, v, w, CHK[0], CHK[1], 15.0, L - 30.0, L + 1.0))              # под пробку 12 (M30)
    d = np.maximum(d, -cyl_u(u, v, w, RLF[0], RLF[1], RLF[2], -7.0, 97.0))                   # разгрузочный клапан Ø30
    d = np.maximum(d, -cyl_u(u, v, w, PLG3[0], PLG3[1], PLG3[2], L - 52.0, L + 1.0))         # пробка 20 Ø28
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 5.1, -7.0, 22.0))                      # под пробку 07040-11209 (M12)
    d = np.maximum(d, -cyl_u(u, v, w, ORF[0], ORF[1], 3.0, 21.0, 60.0))                      # канал дросселя
    for k, (uc, vc) in PORT_AB.items():                                                        # A / B: от грани w = 0 до расточки
        d = np.maximum(d, -cyl_w(u, v, w, uc, vc, 15.5, -3.0, AX[1]))
        d = port_holes(d, lambda a, b, R, f0, f1: cyl_w(u, v, w, a, b, R, f0, f1), uc, vc, CODE61_15[0], CODE61_15[1], CODE61_15[2], 22.0, -2.0)
    d = np.maximum(d, -cyl_v(u, v, w, PORT_C[0], PORT_C[1], PORT_C[2] / 2, -3.0, AX[0]))
    d = port_holes(d, lambda a, b, R, f0, f1: cyl_v(u, v, w, a, b, R, f0, f1), PORT_C[0], PORT_C[1], CODE61_15[1], CODE61_15[0], 12.0, 22.0, -2.0)
    for (uc, wc, dia, s1, s2, thr), dep in ((PORT_E, 60.0), (PORT_F, 60.0), (PORT_D, 50.0)):
        d = np.maximum(d, -cyl_v(u, v, w, uc, wc, dia / 2, -3.0, dep))
        d = port_holes(d, lambda a, b, R, f0, f1: cyl_v(u, v, w, a, b, R, f0, f1), uc, wc, s1, s2, thr, 1.6 * thr + 3.0, -2.0)
    d = np.maximum(d, -cyl_v(u, v, w, PORT_F[0], PORT_F[1], 8.0, 55.0, VB - 50.0 + 0.0))      # слив F → к разгрузочному клапану
    d = np.maximum(d, -cyl_v(u, v, w, 17.0, AX[1], 4.0, -3.0, 40.0))                         # канал LS под дроссель 28 (блок 31)
    d = np.maximum(d, -cyl_v(u, v, w, 17.0, AX[1], 7.0, -3.0, 14.0))                         # резьба дросселя 28 (M14)
    for a in (-1, 1):                                                                         # крышка 3: резьба M18 × 25
        for b in (-1, 1):
            d = np.maximum(d, -cyl_u(u, v, w, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"], 7.75, -1.0, 25.0))
    for wc in (CHK[1], PLG3[1]):                                                              # планки 15: резьба M12 × 22
        for a in (-1, 1):
            d = np.maximum(d, -cyl_u(u, v, w, AX[0] + a * PLATE15["bv"], wc, 5.1, L - 22.0, L + 1.0))
    for uc, wc in MOUNT:                                                                      # крепление: M12 × 24 снизу
        d = np.maximum(d, -cyl_v(u, v, w, uc, wc, 5.1, VB - 24.0, VB + 1.0))
    return d


def env_world(Wp):
    """Огибающая клапана для монтажного листа (мир, м): корпус, крышка с корпусом пружины, разгрузочный клапан, блок LS,
    планки 15, пробка 4, головка 23."""
    Lc = (Wp - O) * 1000.0
    u, v, w = Lc @ EU, Lc @ EV, Lc @ EW
    d = rbox(u, v, w, (0.0, -2.0, -2.0), (L, VB, WB), 6.0)
    d = np.minimum(d, rbox(u, v, w, (-COVER["t"], AX[0] - COVER["a"] / 2, AX[1] - COVER["b"] / 2), (0.0, AX[0] + COVER["a"] / 2, AX[1] + COVER["b"] / 2), 4.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], HOUS["R"] + 1.0, -COVER["t"] - HOUS["L"], 0.0))
    d = np.minimum(d, cyl_u(u, v, w, RLF[0], RLF[1], 30.0, -76.0, 0.0))
    d = np.minimum(d, rbox(u, v, w, (BLK31["u"][0], -BLK31["h"] - 22.0, BLK31["w"][0]), (BLK31["u"][1], 0.0, BLK31["w"][1]), 2.0))
    for wc in (CHK[1], PLG3[1]):
        d = np.minimum(d, rbox(u, v, w, (L, AX[0] - PLATE15["a"] / 2, wc - PLATE15["b"] / 2), (L + PLATE15["t"] + 10.0, AX[0] + PLATE15["a"] / 2, wc + PLATE15["b"] / 2), 2.0))
    d = np.minimum(d, cyl_u(u, v, w, AX[0], AX[1], 26.0, L, L + 24.0))
    d = np.minimum(d, cyl_v(u, v, w, PORT_D[0], PORT_D[1], 36.0, -52.0, 0.0))
    return d / 1000.0


def env_m(P):
    Wp = np.stack([P[:, 2] / 1e3, P[:, 0] / 1e3 - 3.11, P[:, 1] / 1e3 + 1.7], 1)
    return env_world(Wp) * 1000.0


def draw_spec(side=1):
    return {"title": "Распределительный клапан рулевого управления 702-21-02700 на кронштейне гидробака (H0100-011007…011010, рис. 357–360)",
            "zone": ((1850.0, 2450.0), (-360.0, 30.0), (900.0, 1450.0)),
            "env": env_m, "x_sec": 2210.0, "front_right": False, "self": ("hyd_dv_",),
            "contacts": {"hydtank_bracket_front": "опорная грань клапана на кронштейне бака 561-60-81141 (стык, болты снизу)"},
            "moving": {}}


# ================================================================ построение (Blender)
def build(coll, M):
    import bmesh
    from mathutils import Vector
    import hd785_fastener as FST
    import hd785_frame as HF
    import hd785_wheel as HW
    out = []
    RHO_ST, RHO_FE, RHO_RB = 7850.0, 7200.0, 1250.0
    V3 = lambda p: Vector(tuple(float(c) for c in p))

    def ob(fig, tag, pn, bm, mat, rho, sub=False):
        HW._fig(fig)
        nm = "hyd_dv_%s" % tag
        o = HF._obj(coll, M, nm, bm, mat, rho, True)
        o = HW._mark(o, nm, pn, o["mass"])
        o["sub"] = bool(sub)
        out.append(o)
        return o

    def rev(c_u, c_v, c_w, axis, prof, nseg=64, closed=False, bm=None):
        """Тело вращения: ось вдоль axis ('u' / 'v' / 'w', знак — направление) через (u, v, w); prof [(t мм, ρ мм)]."""
        sgn = -1.0 if axis.startswith("-") else 1.0
        a = {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn
        r1 = EW if axis[-1] != "w" else EU
        r2 = np.cross(a, r1)
        return PP.loft(bm or bmesh.new(), W(c_u, c_v, c_w), a, r1, r2, prof, nseg, closed)

    def oring(fig, tag, pn, c, axis, Rc, ra, rb):
        sgn = -1.0 if axis.startswith("-") else 1.0
        a = {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn
        r1 = EW if axis[-1] != "w" else EU
        r2 = np.cross(a, r1)
        C = W(*c)
        pts = [C + Rc / 1000.0 * (math.cos(t) * r1 + math.sin(t) * r2) for t in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
        return ob(fig, tag, pn, PP.sweep(bmesh.new(), pts, a, PP.ell_sec(ra, rb, 14), closed=True), "rubber", RHO_RB)

    def axis_vec(axis):
        sgn = -1.0 if axis.startswith("-") else 1.0
        return {"u": EU, "v": EV, "w": EW}[axis[-1]] * sgn

    def bolt(fig, tag, pn, seat, axis, d, Lb):
        """Головка у seat (локальные мм), стержень — вдоль axis (в деталь)."""
        bm = bmesh.new()
        FST.bolt(bm, V3(W(*seat)), V3(-axis_vec(axis)), d / 1000.0, Lb / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def washer(fig, tag, pn, p0, axis, ri, ro, t):
        """Шайба от p0 (на поверхности детали) наружу — против axis (axis — в деталь)."""
        bm = bmesh.new()
        FST.ring_washer(bm, V3(W(*p0)), V3(-axis_vec(axis)), ri / 1000.0, ro / 1000.0, t / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    def plug(fig, tag, pn, p_in, axis_out, d_thr, Lp):
        """Пробка с шестигранником: p_in — дно резьбы (локальные мм), axis_out — наружу."""
        bm = bmesh.new()
        FST.hex_plug(bm, V3(W(*p_in)), V3(axis_vec(axis_out)), d_thr / 1500.0, Lp / 1000.0)
        return ob(fig, tag, pn, bm, "zinc", RHO_ST)

    F7, F8, F9, F10 = "H0100-011007", "H0100-011008", "H0100-011009", "H0100-011010"
    # ------------------------------------------------------------ корпус 1 (поле, шаг 0,8 мм)
    Ew = np.stack([EU, EW, EV], 1)                                  # (u, w, v) — правая тройка
    G = SD.Grid(O, Ew, (np.array((-8.0, -8.0, -6.0)) - 0.0371) / 1e3, np.array((L + 8.0, WB + 8.0, VB + 6.0)) / 1e3, 0.0008)
    P = G.P * 1000.0
    bm = G.mesh(body_sdf(P[:, 0], P[:, 1], P[:, 2]) / 1e3)
    ob(F7, "body1", "702-21-02700", bm, "steel_light" if "steel_light" in M else "steel", RHO_FE)
    # ------------------------------------------------------------ золотник 2, пружина 6, крышка 3, болты 7 / шайбы 8, кольцо 9
    sp = [(-48.0, 0.0), (-48.0, 9.0), (-47.0, 10.0), (6.0, 10.0), (8.0, 18.9), (62.0, 18.9), (64.0, 14.0), (86.0, 14.0), (88.0, 18.9),
          (122.0, 18.9), (124.0, 14.0), (138.0, 14.0), (140.0, 18.9), (172.0, 18.9), (174.0, 14.0), (196.0, 14.0), (198.0, 18.9),
          (250.0, 18.9), (252.0, 12.0), (254.0, 0.0)]
    ob(F7, "spool2", "(702-21-02700)", rev(0.0, AX[0], AX[1], "u", sp, 72), "steel", RHO_ST)
    bm = bmesh.new()                                                # пружина: от днища корпуса пружины до бурта золотника
    u0, u1 = 6.0 - SPRING["inst"], 6.0
    n = SPRING["n"]
    Rm = (SPRING["D"] - SPRING["d"]) / 2
    pts = []
    for t in np.linspace(0.0, 1.0, int(n * 36) + 1):
        ang = 2 * math.pi * n * t
        pts.append(W(u0 + (u1 - u0) * t, AX[0] + Rm * math.cos(ang), AX[1] + Rm * math.sin(ang)))
    PP.sweep(bm, pts, EU, PP.circ_sec(SPRING["d"] / 2, 12), closed=False)
    ob(F7, "spring6", "702-21-26141", bm, "steel", RHO_ST)
    cu = -COVER["t"]                                                # крышка 3: фланец + корпус пружины с днищем
    Gc = SD.Grid(W(cu, 0, 0), Ew, (np.array((-HOUS["L"] - 2.0, AX[1] - 46.0, AX[0] - 62.0)) - 0.0371) / 1e3,
                 np.array((COVER["t"] + 1.0, AX[1] + 46.0, AX[0] + 62.0)) / 1e3, 0.0006)
    Pc = Gc.P * 1000.0
    uu, ww, vv = Pc[:, 0] + cu, Pc[:, 1], Pc[:, 2]
    dc = rbox(uu, vv, ww, (cu, AX[0] - COVER["a"] / 2, AX[1] - COVER["b"] / 2), (0.0, AX[0] + COVER["a"] / 2, AX[1] + COVER["b"] / 2), 6.0)
    dc = SD.smin(dc, cyl_u(uu, vv, ww, AX[0], AX[1], HOUS["R"], cu - HOUS["L"], cu + 2.0), 4.0)
    dc = np.maximum(dc, -cyl_u(uu, vv, ww, AX[0], AX[1], HOUS["Ri"], cu - HOUS["L"] + 8.0, 1.0))      # полость пружины, днище 8 мм
    dc = np.maximum(dc, -np.maximum(np.abs(np.hypot(vv - AX[0], ww - AX[1]) - HOUS["R"]) - 1.2, np.abs(uu - (cu - HOUS["L"] + 14.0)) - 1.5))  # проточка
    for a in (-1, 1):
        for b in (-1, 1):
            dc = np.maximum(dc, -cyl_u(uu, vv, ww, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"], 9.5, cu - 1.0, 1.0))
    dc = np.maximum(dc, -np.maximum(np.abs(np.hypot(vv - AX[0], ww - AX[1]) - 29.0) - 1.6, -uu - 2.4))   # канавка кольца 9 на торце
    ob(F7, "cover3", "702-21-26380", Gc.mesh(dc / 1e3), "steel", RHO_ST)
    oring(F7, "oring9", "07000-B2070", (-1.2, AX[0], AX[1]), "u", 29.0, 1.45, 1.15)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (cu, AX[0] + a * COVER["bv"], AX[1] + b * COVER["bw"])
            washer(F7, "swasher8", "01602-21854", p, "u", 9.25, 14.7, 4.5)
            bolt(F7, "bolt7", "01010-61865", (cu - 4.5, p[1], p[2]), "u", 18.0, 65.0)
    # ------------------------------------------------------------ пробка 4 с кольцом 5 (правый торец, 181–240 Н·м)
    bm = rev(L - 24.0, AX[0], AX[1], "u", [(0.0, 0.0), (0.0, 20.8), (24.0, 20.8), (24.0, 0.0)], 64)
    FST.hex_body(bm, V3(W(L, AX[0], AX[1])), V3(EU), 0.030, 0.018, chamfer_top=True, chamfer_bot=False)
    ob(F7, "plug4", "281-64-14450", bm, "steel", RHO_ST)
    oring(F7, "oring5", "07002-64234", (L - 1.5, AX[0], AX[1]), "u", 22.5, 1.4, 1.2)
    # ------------------------------------------------------------ обратный клапан: тарелка 10, пружина 11, пробка 12, кольца 13 / 14
    ob(F7, "poppet10", "702-13-46290", rev(132.0, CHK[0], CHK[1], "u", [(0.0, 0.0), (0.0, 6.0), (6.0, 11.3), (26.0, 11.3), (26.0, 7.0), (40.0, 7.0), (40.0, 0.0)], 48), "steel", RHO_ST)
    bm = bmesh.new()
    pts = [W(172.0 + 47.0 * t, CHK[0] + 8.5 * math.cos(2 * math.pi * 7 * t), CHK[1] + 8.5 * math.sin(2 * math.pi * 7 * t)) for t in np.linspace(0, 1, 7 * 30 + 1)]
    PP.sweep(bm, pts, EU, PP.circ_sec(1.6, 10), closed=False)
    ob(F7, "spring11", "701-30-67130", bm, "steel", RHO_ST)
    ob(F7, "plug12", "702-21-26390", rev(L - 30.0, CHK[0], CHK[1], "u", [(0.0, 0.0), (0.0, 14.8), (30.0, 14.8), (30.0, 0.0)], 48), "steel", RHO_ST)
    oring(F7, "oring13", "07000-B3030", (L - 8.0, CHK[0], CHK[1]), "u", 13.3, 1.5, 1.4)
    bm = rev(L - 12.0, CHK[0], CHK[1], "u", [(0.0, 11.8), (2.0, 11.8), (2.0, 14.8), (0.0, 14.8)], 48, closed=True)
    ob(F7, "backup14", "07001-03030", bm, "plastic" if "plastic" in M else "rubber", 1400.0)
    # пробка 20 (мануал «3») с кольцами 21 / 22
    ob(F7, "plug20", "702-13-41160", rev(L - 34.0, PLG3[0], PLG3[1], "u", [(0.0, 0.0), (0.0, 13.8), (34.0, 13.8), (34.0, 0.0)], 48), "steel", RHO_ST)
    oring(F7, "oring21", "07000-B3034", (L - 9.0, PLG3[0], PLG3[1]), "u", 12.3, 1.5, 1.4)
    ob(F7, "backup22", "07001-03034", rev(L - 13.0, PLG3[0], PLG3[1], "u", [(0.0, 10.8), (2.0, 10.8), (2.0, 13.8), (0.0, 13.8)], 48, closed=True),
       "plastic" if "plastic" in M else "rubber", 1400.0)
    # планки 15 ×2, болты 16 M12 × 40 (×4) с шайбами 17, болты 18 M8 × 30 (×2) с шайбами 19 — в пробки 12 / 20
    for i, wc in enumerate((CHK[1], PLG3[1])):
        Gp = SD.Grid(W(L, AX[0], wc), Ew, (np.array((-1.0, -PLATE15["b"] / 2 - 2, -PLATE15["a"] / 2 - 2)) - 0.0371) / 1e3,
                     np.array((PLATE15["t"] + 1.0, PLATE15["b"] / 2 + 2, PLATE15["a"] / 2 + 2)) / 1e3, 0.0005)
        Pp = Gp.P * 1000.0
        pu, pw, pv = Pp[:, 0], Pp[:, 1], Pp[:, 2]
        dp = rbox(pu, pv, pw, (0.0, -PLATE15["a"] / 2, -PLATE15["b"] / 2), (PLATE15["t"], PLATE15["a"] / 2, PLATE15["b"] / 2), 3.0)
        for a in (-1, 1):
            dp = np.maximum(dp, -cyl_u(pu, pv, pw, a * PLATE15["bv"], 0.0, 6.75, -1.0, PLATE15["t"] + 1))
        dp = np.maximum(dp, -cyl_u(pu, pv, pw, 0.0, 0.0, 4.5, -1.0, PLATE15["t"] + 1))
        ob(F7, "plate15_%d" % i, "702-13-41320", Gp.mesh(dp / 1e3), "steel", RHO_ST)
        for a in (-1, 1):
            p = (L + PLATE15["t"], AX[0] + a * PLATE15["bv"], wc)
            washer(F7, "swasher17", "01602-21236", p, "-u", 6.2, 10.6, 3.1)
            bolt(F7, "bolt16", "01010-81240", (L + PLATE15["t"] + 3.1, p[1], p[2]), "-u", 12.0, 40.0)
        p = (L + PLATE15["t"], AX[0], wc)
        washer(F7, "swasher19", "01602-20825", p, "-u", 4.2, 7.3, 2.0)
        bolt(F7, "bolt18", "01010-80830", (L + PLATE15["t"] + 2.0, AX[0], wc), "-u", 8.0, 30.0)
    # ------------------------------------------------------------ порт D: головка 23 с кольцом 24, разъёмные фланцы 25, болты 26, шайбы 27
    ud, wd = PORT_D[0], PORT_D[1]
    bm = rev(ud, 0.0, wd, "-v", [(0.0, 9.5), (0.0, 15.5), (1.0, 16.0), (8.0, 16.0), (9.0, 12.5), (42.0, 12.5), (42.0, 9.5)], 48, closed=True)
    ob(F7, "head23", "07378-10600", bm, "steel", RHO_ST)
    oring(F7, "oring24", "07000-B3025", (ud, -1.2, wd), "-v", 11.8, 1.5, 1.2)
    for i, hs in enumerate((-1, 1)):
        Gf = SD.Grid(W(ud, 0.0, wd), np.stack([EU, EW, -EV], 1), (np.array((-30.0, -2.0, 0.0)) - 0.0371) / 1e3, np.array((30.0, 32.0, 16.0)) / 1e3, 0.0005)
        Pf = Gf.P * 1000.0
        fu, fw, fh = Pf[:, 0], Pf[:, 1] * hs, Pf[:, 2]
        df = SD.extrude(np.maximum(np.abs(fu) - 26.0, np.maximum(-fw + 0.5, fw - 31.0)), fh, 3.0, 14.0, 1.0)
        df = np.maximum(df, -(np.hypot(fu, Pf[:, 1]) - 16.2))
        df = np.maximum(df, -np.maximum(np.hypot(fu, Pf[:, 1]) - 12.8, -1e9))
        for a in (-1, 1):
            df = np.maximum(df, -(np.hypot(fu - a * PORT_D[3] / 2, fw - PORT_D[4] / 2) - 4.5))
        ob(F7, "sflange25_%d" % i, "07371-30638", Gf.mesh(df / 1e3), "steel", RHO_ST)
    for a in (-1, 1):
        for b in (-1, 1):
            p = (ud + a * PORT_D[3] / 2, -14.0, wd + b * PORT_D[4] / 2)
            washer(F7, "swasher27", "01602-20825", p, "v", 4.2, 7.3, 2.0)
            bolt(F7, "bolt26", "01010-80830", (p[0], -16.0, p[2]), "v", 8.0, 30.0)
    # ------------------------------------------------------------ блок LS 31 с дросселем 28, пробки 29 / 32 с кольцами 30 / 33
    Gb = SD.Grid(W(0.0, 0.0, 0.0), Ew, (np.array((BLK31["u"][0] - 1, BLK31["w"][0] - 1, -BLK31["h"] - 1)) - 0.0371) / 1e3,
                 np.array((BLK31["u"][1] + 1, BLK31["w"][1] + 1, 0.5)) / 1e3, 0.0005)
    Pb = Gb.P * 1000.0
    bu, bw, bv = Pb[:, 0], Pb[:, 1], Pb[:, 2]
    db = rbox(bu, bv, bw, (BLK31["u"][0], -BLK31["h"], BLK31["w"][0]), (BLK31["u"][1], 0.0, BLK31["w"][1]), 3.0)
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, AX[1], 7.5, -BLK31["h"] - 1, 1.0))
    db = np.maximum(db, -cyl_v(bu, bv, bw, 17.0, 140.0, 5.0, -BLK31["h"] - 1, -6.0))
    db = np.maximum(db, -cyl_w(bu, bv, bw, 17.0, -10.0, 3.0, 100.0, BLK31["w"][1] + 1))
    ob(F7, "block31", "702-21-26180", Gb.mesh(db / 1e3), "steel", RHO_ST)
    bm = rev(17.0, 14.0, AX[1], "-v", [(0.0, 0.0), (0.0, 7.0), (14.0 + BLK31["h"], 7.0), (14.0 + BLK31["h"], 0.0)], 32)
    FST.hex_body(bm, V3(W(17.0, -BLK31["h"], AX[1])), V3(-EV), 0.012, 0.010, chamfer_top=True, chamfer_bot=False)
    ob(F7, "orifice28", "702-21-26151", bm, "steel", RHO_ST)
    plug(F7, "plug29", "07040-11409", (17.0, -6.0, 140.0), "-v", 14.0, 24.0)
    oring(F7, "oring30", "07002-61423", (17.0, -BLK31["h"] - 0.8, 140.0), "-v", 7.8, 1.0, 0.8)
    plug(F7, "plug32", "07040-11007", (17.0, -10.0, BLK31["w"][1] - 12.0), "w", 10.0, 20.0)
    oring(F7, "oring33", "07002-61023", (17.0, -10.0, BLK31["w"][1] + 0.8), "w", 5.8, 0.9, 0.8)
    # ------------------------------------------------------------ разгрузочный клапан 709-10-56500 с кольцами (H0100-011008)
    rl = [(0.0, 0.0), (0.0, 14.8), (95.0, 14.8), (95.0, 18.0), (97.0, 26.0), (120.0, 26.0), (122.0, 13.0), (150.0, 13.0), (150.0, 8.0),
          (172.0, 8.0), (172.0, 0.0)]
    bm = rev(97.0, RLF[0], RLF[1], "-u", rl, 64)
    FST.hex_body(bm, V3(W(-25.0, RLF[0], RLF[1])), V3(-EU), 0.024, 0.022, chamfer_top=True, chamfer_bot=True)
    FST.hex_body(bm, V3(W(-60.0, RLF[0], RLF[1])), V3(-EU), 0.012, 0.010, chamfer_top=True, chamfer_bot=True)
    ob(F8, "relief1", "709-10-56500", bm, "steel", RHO_ST)
    oring(F8, "oring2", "07000-B3032", (60.0, RLF[0], RLF[1]), "u", 13.3, 1.5, 1.4)
    ob(F8, "backup3", "07001-03032", rev(56.0, RLF[0], RLF[1], "u", [(0.0, 12.0), (2.0, 12.0), (2.0, 14.8), (0.0, 14.8)], 48, closed=True),
       "plastic" if "plastic" in M else "rubber", 1400.0)
    oring(F8, "oring4", "07002-65234", (-1.5, RLF[0], RLF[1]), "u", 17.0, 1.6, 1.3)
    # ------------------------------------------------------------ дроссель 702-21-26162 с кольцами B2018 ×4, пробка 07040-11209 с кольцом (H0100-011009)
    ob(F9, "orifice1", "702-21-26162", rev(24.0, ORF[0], ORF[1], "u", [(0.0, 0.0), (0.0, 2.9), (30.0, 2.9), (30.0, 0.0)], 32), "steel", RHO_ST)
    for i, uc in enumerate((28.0, 34.0, 44.0, 50.0)):
        oring(F9, "oring2_%d" % i, "07000-B2018", (uc, ORF[0], ORF[1]), "u", 2.6, 0.45, 0.45)
    plug(F9, "plug3", "07040-11209", (20.0, ORF[0], ORF[1]), "-u", 12.0, 20.0)
    oring(F9, "oring4", "07002-61223", (-0.8, ORF[0], ORF[1]), "-u", 6.8, 1.0, 0.8)
    # ------------------------------------------------------------ крепление: болты M12 × 30 снизу через лист кронштейна, шайбы (H0100-011010)
    for uc, wc in MOUNT:
        p = (uc, VB + 9.0, wc)
        washer(F10, "washer2", "01643-31232", p, "v", 6.5, 12.0, 3.2)
        bolt(F10, "bolt1", "01010-81230", (uc, VB + 9.0 + 3.2, wc), "-v", 12.0, 30.0)
    return out


def bracket_holes():
    """Проходные отверстия Ø13,5 под болты крепления в листе кронштейна бака: [(точка на верхней грани, ось вниз, r, глубина)] мир, м."""
    return [(W(uc, VB, wc), np.array([0.0, 0.0, -1.0]), 0.00675, 0.012) for uc, wc in MOUNT]


def count_main(objs):
    return sum(1 for o in objs if not o.get("sub"))


CATALOG_QTY = 55 + 4 + 7 + 6    # H0100-011007 (33 строки, 55 шт.), 011008 (4), 011009 (7), 011010 (6) = 72
