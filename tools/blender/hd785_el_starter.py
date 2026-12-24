"""Komatsu HD785-7 — стартеры 600-813-7543 (24 В, 7,5 кВт × 2, спецификация SRU05905 стр. 72; схема лист 1906) с внутренними деталями A6210-001001
(рис. 132) и крепление A6210-001002 (рис. 134). Каждый стартер — 52 позиции каталога отдельными объектами.

Масштаб разреза рис. 132 — 0,46 мм/пкс по подшипникам: поз. 16 KD1-0456-62047 (6204, 20×47×14), поз. 12 60067 (6006, 30×55×13), поз. 32 62007 (6200, 10×30×9).
Местная система: s — вдоль вала от плоскости привалочного фланца в сторону коллектора (мм разреза: s = (px − 292)·0,46), u — от оси вала к втягивающему реле,
v — третья. Нос с шестернёй — в сторону −s (в картер маховика). Ось якоря смещена от оси привода на 23 мм вбок от реле (вид Z: реле — над осью привода, статор — сбоку), внутренняя передача.
Размеры — docs/measure/el_starter.md. Место на двигателе — рис. 134 (472 пкс/м): окружность r 0,310 (венец 144 × 4, шестерня 11 × 4).
"""
import math
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_el_lib as E  # noqa: E402
import hd785_engine_pose as EP  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_fastener as FST  # noqa: E402
from hd785_el_lib import new, obj  # noqa: E402
from hd785_ext_lib import circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GI, GM = "A6210-001001", "A6210-001002"
MM = 0.001
M_IN, Z_P, Z_R = 1.75, 9, 35                                            # внутренняя передача: шестерня якоря 9, венец чаши вала 35, передаточное 3,89 (ОЦЕНКА по смещению осей)
OA = (Z_R - Z_P) * M_IN / 2                                            # 22,75 мм — ось якоря над осью привода (рис. 132: 50 пкс = 23 мм)
OR = 104.5                                                             # ось втягивающего реле над осью привода (вид Z рис. 132: 221 пкс = 102 мм; разрез: 234 пкс = 107,6 мм)
import hd785_housing as HHS  # noqa: E402
import hd785_frontsupport as HFS  # noqa: E402
POS = tuple((*c, a) for (c, _), a in zip(HHS.STARTERS, (26.0, 37.9)))     # окна картера (y, z) и угол реле от вертикали — по трём ушам фланца на рис. 56 (невязка 0,6 мм); было свои числа (0,050; 0,308) / (−0,125; 0,286)
XF = HHS.X_SH                                                          # привалочная плоскость плеча картера маховика (0,637; было 0,609 — плоскость стыка с блоком)


class Fr:
    """Местная система стартера: точка p(s, u, v) в мм → машина."""

    def __init__(self, o, a, u):
        self.o, self.a = V(o), V(a).normalized(); self.u = (V(u) - self.a * V(u).dot(self.a)).normalized(); self.v = self.a.cross(self.u)

    def p(self, s, u=0.0, v=0.0):
        return self.o + (self.a * s + self.u * u + self.v * v) * MM

    def d(self, u, v, s=0.0):
        return (self.a * s + self.u * u + self.v * v).normalized()


def tn(bm, F, s0, u0, prof, seg=36, v0=0.0):
    """Тело вращения вокруг оси, параллельной валу: prof [(r, s)] в мм."""
    E.turn(bm, F.p(s0, u0, v0), F.a, [(r * MM, s * MM) for r, s in prof], seg, F.u)


def pn_(bm, F, s0, poly, h, holes=(), r=0.4, n=2):
    """Лист поперёк вала: контур [(u, v)] мм, от s0 толщиной h."""
    X.plate(bm, F.p(s0), F.u, F.v, F.a, [(a * MM, b * MM) for a, b in poly], h * MM, [[(a * MM, b * MM) for a, b in q] for q in holes], r=r * MM, nr=n)


def gear(z, m, ha=1.0, hf=1.25, k=0.5, ph=0.0, inner=False):
    """Контур прямозубого венца (мм): эвольвента 20° по 4 точкам на профиль; inner — внутреннее зацепление (ширина впадины = зуб сателлита)."""
    r = z * m / 2; rb = r * math.cos(math.radians(20)); ra, rf = (r + ha * m, r - hf * m) if not inner else (r + hf * m, r - ha * m); P = []; inv = lambda a: math.tan(a) - a; a0 = inv(math.radians(20))
    for i in range(z):
        c = 2 * math.pi * i / z + ph; half = math.pi / 2 / z * (2 * k)
        for sg in (-1, 1):
            q = []
            for j in range(4):
                rr = max(rb, rf) + (ra - max(rb, rf)) * j / 3; a = math.acos(min(1.0, rb / rr)); q.append((rr, half + a0 - inv(a)))
            if rf < rb:
                q.insert(0, (rf, q[0][1]))
            P += [(rr * math.cos(c + sg * t), rr * math.sin(c + sg * t)) for rr, t in (q if sg < 0 else q[::-1])]
    return P


def build_unit(coll, M, F, k):
    """Один стартер. Вход — система реле (u от оси привода к реле); R — она же, F — система статора (u — от оси привода к оси якоря, на 90° от реле)."""
    out = []; G = GI; R = F; F = Fr(R.o, R.a, R.v)
    def add(tag, pn, bm, mat, rho=X.STEEL, **kw):
        o = obj(coll, M, tag, pn, G, bm, mat, rho, **kw); o["starter"] = k; out.append(o); return o
    ex = lambda L: [o.__setitem__("starter", k) for o in L] and out.extend(L)
    A = F.a
    # ---------------------------------------------------------------- нос, вал, шестерня с обгонной муфтой
    bm = new(); E.turn(bm, F.p(0), A, [(q[0] * MM, q[1] * MM) for q in ((14.2, -105.5), (19.0, -105.5), (19.8, -104.5), (19.8, -78), (23.5, -72), (30.5, -62), (36.0, -44), (40.0, -22), (43.5, -6), (43.5, 0), (52.0, 0.2), (52.0, 13.6), (46.2, 14.0), (46.2, 18.4), (44.0, 18.5), (44.0, 20.7), (46.2, 20.8), (46.2, 23.8), (41.0, 23.8), (41.0, 12.0), (39.0, 11.8), (39.0, -20.0), (32.5, -42.0), (27.0, -58.0), (22.0, -68.0), (17.5, -75.0), (14.2, -75.0))], 56, F.u)
    # окно носа под венец маховика: венец R 292 (x 690…722) заходил в нос на 4,7 мм (испытание движением 23.12.2026); стенка у втулки 1,9 мм — ОЦЕНКА.
    # Режется одно тело вращения до присоединения фланцев: на перекрывающихся оболочках булево давало рёбра с 4 гранями
    import bmesh
    from mathutils import Matrix
    cu = new(); bmesh.ops.create_cone(cu, cap_ends=True, segments=360, radius1=0.2938, radius2=0.2938, depth=0.041, matrix=EP.matrix() @ Matrix.Translation((0.7065, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")); X.boolean(bm, cu)
    ears = [(math.radians(a), 73.0) for a in EARS]
    fl = X.clean(lobe(66.5, 14.0, ears), 0.02); eh = [circ(r * math.cos(a), r * math.sin(a), 8.8, 20) for a, r in ears]; b46 = [(59.0 * math.cos(2 * math.pi * (j + 0.5) / 6 + 0.2), 59.0 * math.sin(2 * math.pi * (j + 0.5) / 6 + 0.2)) for j in range(6)]
    pn_(bm, F, 0.0, fl, 5.6, [circ(0, 0, 47.0, 48)] + eh + [circ(a, b, 6.7, 18) for a, b in b46], r=0.6); pn_(bm, F, 5.5, fl, 8.5, [circ(0, 0, 47.0, 48)] + eh + [circ(a, b, 3.3, 14) for a, b in b46], r=0.6)
    add("starter_nose", "KD0-23300-0260", bm, "el_gunmetal", 7200.0); bm = new()
    E.pipe(bm, F.p(-105.2), A, 14.1 * MM, 11.05 * MM, 27 * MM, 32, 0.3 * MM); add("starter_nose_metal", "KD0-23300-0260", bm, "el_brass", 8800.0); bm = new()
    # вал 8: цапфа, канавка кольца 6, шлиц муфты, посадка подшипника 12, чаша с внутренним венцом
    E.turn(bm, F.p(0), A, [(r * MM, s * MM) for r, s in ((0, -104.0), (10.3, -104.0), (11.0, -103.3), (11.0, -76.6), (9.6, -76.5), (9.6, -74.5), (11.0, -74.4), (11.0, 3.2), (12.2, 4.0), (12.2, 51.0), (15.0, 51.2), (15.0, 80.6), (17.5, 80.7), (17.5, 82.5), (35.5, 82.8), (36.0, 83.4), (36.0, 87.2), (0, 87.2))], 40, F.u)
    for j in range(8):                                                   # шлицы муфты
        t = 2 * math.pi * j / 8; e = F.d(math.cos(t), math.sin(t)); X.plate(bm, F.p(4.2), e, F.a.cross(e), F.a, [(12.0 * MM, -2.2 * MM), (14.2 * MM, -2.0 * MM), (14.2 * MM, 2.0 * MM), (12.0 * MM, 2.2 * MM)], 44 * MM, r=0.0)
    tn(bm, F, 87.0, 0, [(33.2, 0), (36.0, 0), (36.0, 4.4), (33.2, 4.4)], 64); pn_(bm, F, 91.2, circ(0, 0, 36.0, 64), 16.8, [gear(Z_R, M_IN, 1.0, 1.25, 0.46, 0.0, True)], r=0.3)
    add("starter_shaft", "KD1-23111-0160", bm, "el_steel"); bm = new()
    pn_(bm, F, -76.4, _snap(9.7, 13.2, 0.35), 1.8, r=0.0); add("starter_stop_ring", "KD1-23914-0020", bm, "el_steel"); bm = new()
    tn(bm, F, -74.3, 0, [(11.1, 0), (15.5, 0), (16.5, 1.0), (16.5, 9.0), (13.6, 9.0), (13.6, 2.6), (11.1, 2.6)], 32); add("starter_stopper", "KD1-23181-0020", bm, "el_steel")
    # муфта 10: шестерня 11 × 4 с фаской захода, обойма с роликами и пружинами, корпус, опорные кольца рычага, буферная пружина
    s0 = -47.0; bm = new(); g = gear(11, 4.0, 1.0, 1.05, 0.5, math.pi / 11); pn_(bm, F, s0, g, 29.0, [circ(0, 0, 11.15, 32)], r=1.4); tn(bm, F, s0 + 28.8, 0, [(11.15, 0), (17.6, 0), (17.6, 3.0), (19.2, 3.1), (19.2, 19.0), (11.15, 19.0)], 40)
    P_ = [add("starter_pinion", "KD1-23500-0160", bm, "el_steel")]; bm = new()
    pol = []
    for i in range(5):                                                   # наружная обойма с 5 клиновыми пазами
        a0 = 2 * math.pi * i / 5
        for f, r in ((0.0, 19.6), (0.20, 19.6), (0.24, 26.2), (0.52, 25.4), (0.62, 19.6)):
            pol.append((r * math.cos(a0 + f * 2 * math.pi / 5), r * math.sin(a0 + f * 2 * math.pi / 5)))
    pn_(bm, F, s0 + 33.0, circ(0, 0, 33.0, 56), 15.0, [pol], r=0.3); tn(bm, F, s0 + 48.1, 0, [(14.5, 0), (31.5, 0), (31.5, 3.0), (18.5, 3.2), (18.5, 26.0), (14.5, 26.0)], 44); P_.append(add("starter_clutch_race", "KD1-23500-0160", bm, "el_steel")); bm = new()
    for i in range(5):
        a = 2 * math.pi * (i + 0.375) / 5; tn(bm, F, s0 + 33.4, 22.45 * math.cos(a), [(0, 0), (2.4, 0), (2.7, 0.3), (2.7, 13.7), (2.4, 14.0), (0, 14.0)], 16, 22.45 * math.sin(a))
    P_.append(add("starter_clutch_rollers", "KD1-23500-0160", bm, "el_steel")); bm = new()
    tn(bm, F, s0 + 31.4, 0, [(19.8, 0), (33.4, 0), (34.6, 1.0), (34.6, 17.4), (33.2, 17.6), (33.2, 1.4), (19.8, 1.4)], 56); P_.append(add("starter_clutch_cover", "KD1-23500-0160", bm, "el_zincy")); bm = new()
    for s_ in (s0 + 57.0, s0 + 69.0):
        tn(bm, F, s_, 0, [(18.7, 0), (28.5, 0), (28.5, 2.4), (18.7, 2.4)], 44)
    P_.append(add("starter_shift_collar", "KD1-23500-0160", bm, "el_zincy")); bm = new()
    E.spring(bm, F.p(s0 + 51.6), A, 20.9 * MM, 1.0 * MM, 5.2 * MM, 2.6, 24, 8); P_.append(add("starter_clutch_spring", "KD1-23500-0160", bm, "el_steel"))
    for o in P_:
        X.joint(o, "starter%d_pinion" % k, "lin", F.p(0), -F.a, 0.0, 0.0265, "Привод стартера %d: 0 — исходное, 26,5 мм — шестерня в зацеплении с венцом" % k)
    # ---------------------------------------------------------------- средний корпус 13 с башней реле, подшипник 12
    bm = new(); E.turn(bm, F.p(0), A, [(r * MM, s * MM) for r, s in ((46.4, 14.3), (54.0, 14.3), (54.0, 26.5), (51.0, 60.0), (55.0, 66.0), (55.0, 82.0), (51.5, 82.0), (51.5, 81.2), (27.7, 81.0), (27.7, 67.1), (23.0, 67.0), (23.0, 63.0), (46.5, 63.0), (46.5, 26.0))], 56, F.u)
    cu = new(); E.box(cu, R.p(43.9, 49.0), R.a, R.u, R.v, 36.2 * MM, 26.0 * MM, 47.0 * MM); X.boolean(bm, cu)                      # проём под рычаг между башней и корпусом
    pn_(bm, F, 14.3, scallop(63.5, 14.4, 73.0), 10.7, [circ(0, 0, 53.6, 56)] + [circ(59.0 * math.cos(2 * math.pi * (j + 0.5) / 6 + 0.2), 59.0 * math.sin(2 * math.pi * (j + 0.5) / 6 + 0.2), 3.15, 16) for j in range(6)], r=0.4)
    tw = [(44.0, -28.0), (OR - 12.0, -31.0), (OR + 20.0, -26.0), (OR + 33.0, -14.0), (OR + 36.0, 0.0), (OR + 33.0, 14.0), (OR + 20.0, 26.0), (OR - 12.0, 31.0), (44.0, 28.0)]
    inn = [(47.5, -23.8), (OR - 12.0, -26.0), (OR + 18.0, -21.0), (OR + 29.0, -11.0), (OR + 31.5, 0.0), (OR + 29.0, 11.0), (OR + 18.0, 21.0), (OR - 12.0, 26.0), (47.5, 23.8)]
    pn_(bm, R, 25.6, rpoly(tw, 6, 4), 4.6, r=1.0); tb = new(); pn_(tb, R, 30.0, [(43.0, -28.0)] + rpoly(tw, 6, 4)[1:0] + tw[1:-1] + [(43.0, 28.0), (43.0, 23.8)] + inn[::-1] + [(43.0, -23.8)], 66.0, r=0.6)
    X.boolean(tb, _pin_hole(R)); E.join(bm, tb)
    for sv in (-1, 1):                                                   # бобышки пальца рычага (вид X)
        E.turn(bm, R.p(PV[0], PV[1], sv * 26.5), R.v * sv, [(0.0052, 0), (0.0090, 0), (0.0090, 0.0060), (0.0084, 0.0065), (0.0052, 0.0065)], 26)
    for a in E40:                                                        # уши с резьбой М8 под болты 40 (вид Z)
        pn_(bm, F, 81.8, ear40(a, 60.0), 27.0, [circ(*q40(a), 3.75, 18)], r=0.8)
    tri = [(OR + 45.0, 0.0), (OR - 23.0, 41.0), (OR - 23.0, -41.0)]; ff = flange_tri(tri)
    h17 = [circ(a, b, 3.3, 16) for a, b in tri]; pn_(bm, R, 95.8, ff, 11.8, [circ(OR, 0, 27.6, 40)] + h17, r=0.6); pn_(bm, R, 107.5, ff, 1.3, [circ(OR, 0, 35.8, 44)] + h17, r=0.0)
    for j in range(6):                                                   # бобышки болтов 46
        t = 2 * math.pi * (j + 0.5) / 6 + 0.2; tn(bm, F, 24.8, 59.0 * math.cos(t), [(3.15, 0), (6.5, 0), (6.5, 6.0), (3.15, 6.0)], 18, 59.0 * math.sin(t))
    pn_(bm, F, 81.8, circ(OA, 0, 62.0, 72), 27.0, [circ(OA * 0.25, 0, 47.0, 64)], r=0.8)                                                      # обечайка передачи — посадка статора
    add("starter_center_bracket", "KD0-23600-0270", bm, "el_gunmetal", 7200.0); bm = new()
    ex(E.bearing(coll, M, GI, "KD1-0456-60067", F.p(67.3), A, 0.030, 0.055, 0.013, 11, "starter_bearing12"))
    for j in range(6):
        t = 2 * math.pi * (j + 0.5) / 6 + 0.2; bm = new(); FST.bolt(bm, F.p(5.4, 59.0 * math.cos(t), 59.0 * math.sin(t)), -A, 0.006, 0.026, conv=_bl); add("starter_bolt46", "KD1-0240-06305", bm, "zinc")
    # перегородка 14 с подшипником якоря 16, кольца 15, 41…43, прокладка 18, штифт 19
    TB37 = ((OA - 31.5, -28.7), (OA + 32.5, 27.3))                       # стяжные болты 37 (вид Z)
    bm = new(); pn_(bm, F, 109.2, circ(OA, 0, 57.0, 64), 7.1, [circ(OA, 0, 12.5, 32)] + [circ(a, b, 3.2, 14) for a, b in TB37], r=0.4); tn(bm, F, 116.2, OA, [(23.6, 0.0), (28.5, 0.0), (28.5, 14.6), (23.6, 14.6)], 48)
    tn(bm, F, 116.2, OA, [(49.5, 0.0), (54.0, 0.0), (54.0, 4.8), (51.8, 4.9), (51.8, 7.5), (54.0, 7.6), (54.0, 13.8), (49.5, 13.8)], 64)
    for a in E40:
        pn_(bm, F, 109.2, ear40(a, 53.0), 7.0, [circ(*q40(a), 4.3, 18)], r=0.6); q = F.p(116.3, *q40(a)); b3 = new(); FST.ring_washer(b3, q, A, 0.0043, 0.0085, 0.0016, conv=_bl); add("starter_washer3", "KD1-0330-08022", b3, "zinc"); b3 = new(); FST.ring_washer(b3, q + A * 0.0017, A, 0.0042, 0.0074, 0.0020, conv=_bl); add("starter_spring_washer2", "KD1-0335-08002", b3, "zinc")
        b3 = new(); FST.bolt(b3, q + A * 0.0038, A, 0.008, 0.0400, conv=_bl); add("starter_bolt40", "KD1-0240-08405", b3, "zinc")
    add("starter_gear_bracket", "KD1-23611-0080", bm, "el_gunmetal", 7200.0)
    ex(E.bearing(coll, M, GI, "KD1-0456-62047", F.p(116.6, OA), A, 0.020, 0.047, 0.014, 8, "starter_bearing16")); bm = new()
    tn(bm, F, 130.8, OA, [(10.1, 0), (15.0, 0), (15.0, 0.8), (10.1, 0.8)], 30); add("starter_washer33", "KD0-23921-0230", bm, "el_steel"); bm = new()
    for r_, s_ in ((52.9, 122.3),):
        E.turn(bm, F.p(s_, OA), A, [((r_ + 1.2 * math.cos(q)) * MM, 1.2 * math.sin(q) * MM) for q in [2 * math.pi * j / 10 for j in range(10)]], 56, F.u)
    add("starter_oring15", "KD1-09211-0981", bm, "ext_rubber", 1200.0); bm = new()
    E.turn(bm, F.p(19.6), A, [((45.2 + 1.1 * math.cos(q)) * MM, 1.1 * math.sin(q) * MM) for q in [2 * math.pi * j / 10 for j in range(10)]], 56, F.u); add("starter_oring15", "KD1-09211-0981", bm, "ext_rubber", 1200.0)
    for s_, ro, th, pn in ((87.4, 8.0, 0.8, "KD1-23921-0130"), (88.3, 8.6, 1.0, "KD1-23921-0140"), (89.4, 7.4, 1.2, "KD1-23941-0040")):
        bm = new(); tn(bm, F, s_, OA, [(2.6, 0), (ro, 0), (ro, th), (2.6, th)], 24); add("starter_thrust_washer", pn, bm, "el_steel")
    bm = new(); pn_(bm, F, 131.2, circ(OA, 0, 51.7, 56), 1.0, [circ(OA, 0, 44.0, 48)], r=0.0); add("starter_packing18", "KD1-23951-0051", bm, "ext_rubber", 1300.0); bm = new()
    tn(bm, F, 132.4, OA + 50.3, [(0, 0), (1.5, 0), (1.5, 10.0), (0, 10.0)], 14); add("starter_pin19", "KD1-0400-30100", bm, "el_steel")
    # ---------------------------------------------------------------- якорь 20: вал с шестернёй 9, пакет, обмотка, коллектор
    bm = new(); g = gear(Z_P, M_IN, 1.15, 1.1, 0.48, 0.0); pn_(bm, F, 91.0, [(OA + a, b) for a, b in g], 17.0, r=0.4)
    tn(bm, F, 107.8, OA, [(0, 0), (6.6, 0), (6.6, 6.0), (9.9, 8.6), (9.9, 24.4), (10.6, 25.0), (10.6, 53.0), (11.5, 54.0), (11.5, 137.0), (10.8, 138.0), (10.8, 187.0), (4.9, 188.5), (4.9, 201.0), (4.4, 201.6), (0, 201.6)], 32); A_ = [add("starter_armature_shaft", "KD0-23100-0231", bm, "el_steel")]; bm = new()
    NS = 25; q = []                                                      # пакет: 25 полузакрытых пазов
    for i in range(NS):
        c0 = 2 * math.pi * i / NS; w = math.pi / NS
        for r, f in ((31.8, 0.30), (30.6, 0.36), (30.2, 0.62), (20.5, 0.42)):
            q.append((r, c0 + w * f))
        q += [(20.5, c0 + w * (2 - 0.42)), (30.2, c0 + w * (2 - 0.62)), (30.6, c0 + w * (2 - 0.36)), (31.8, c0 + w * (2 - 0.30)), (31.8, c0 + w * 2.0)]
    pol = X.clean([(OA + r * math.cos(t), r * math.sin(t)) for r, t in q], 0.02)
    for j in range(20):                                                  # 20 пачек листов: видна шихтовка
        pn_(bm, F, 162.0 + 4.1 * j, pol, 3.95, [circ(OA, 0, 11.55, 28)], r=0.12, n=1)
    A_.append(add("starter_armature_core", "KD0-23100-0231", bm, "el_lam", 7600.0)); bm = new()
    for i in range(NS):                                                  # стержни: верхний и нижний слой, лобовые части, вход в коллектор
        t = 2 * math.pi * (i + 0.5) / NS; e, f = F.d(math.cos(t), math.sin(t)), F.d(-math.sin(t), math.cos(t))
        for r, w, sg in ((28.0, 3.6, 1), (23.6, 3.0, -1)):
            P = [F.p(152.0, OA, 0)] ; tw_ = sg * 2 * math.pi * 3 / NS
            rot = lambda th, r_, s_: F.p(s_, OA + r_ * math.cos(th), r_ * math.sin(th)); path = [rot(t + tw_, r - 1.0, 148.0), rot(t + tw_ * 0.55, r, 154.0), rot(t, r, 160.5), rot(t, r, 245.5), rot(t - tw_ * 0.5, r - 1.0, 250.0), rot(t - tw_, r - 3.5 if sg > 0 else r - 1.5, 254.6)]
            E.sweep(bm, E.fillet(path, 0.004, 3), 1.55 * MM, 0.0, 6)
    A_.append(add("starter_armature_winding", "KD0-23100-0231", bm, "el_copper", 8900.0)); bm = new(); NC = 25
    for i in range(NC):
        t0 = 2 * math.pi * i / NC; w = math.pi / NC * 0.86
        for r0, r1, s0_, L in ((14.5, 21.5, 262.5, 33.0), (21.4, 25.0, 256.5, 5.6) if True else 0):
            pn_(bm, F, s0_, [(OA + r * math.cos(t0 + a), r * math.sin(t0 + a)) for r, a in ((r0, -w), (r1, -w), (r1, 0.0), (r1, w), (r0, w), (r0, 0.0))], L, r=0.0)
        pn_(bm, F, 256.5, [(OA + r * math.cos(t0 + a), r * math.sin(t0 + a)) for r, a in ((14.5, -w), (21.5, -w), (21.5, w), (14.5, w))], 6.2, r=0.0)
    A_.append(add("starter_commutator", "KD0-23100-0231", bm, "el_copper", 8900.0)); bm = new(); tn(bm, F, 256.8, OA, [(10.85, 0), (14.4, 0), (14.4, 38.0), (10.85, 38.0)], 32); A_.append(add("starter_commutator_hub", "KD0-23100-0231", bm, "el_enamel", 1900.0))
    # ---------------------------------------------------------------- статор 21: корпус, 4 полюса с винтами, 4 катушки, вывод; крышка 34, подшипник 32
    bm = new(); tn(bm, F, 116.5, OA, [(54.2, 0), (59.4, 0), (59.4, 15.4), (57.5, 16.4), (57.5, 182.9), (52.0, 182.9), (52.0, 16.4), (54.2, 16.2)], 72); cy = new()
    for j in range(4):
        e = F.d(math.cos(-0.08 + math.pi / 2 * j), math.sin(-0.08 + math.pi / 2 * j)); E.turn(cy, F.p(203.0, OA) + e * 0.0500, e, [(0, 0), (0.0042, 0), (0.0042, 0.0040), (0.0072, 0.0074), (0.0072, 0.0100), (0, 0.0100)], 24)
    e = F.d(math.cos(A48), math.sin(A48)); E.cyl(cy, F.p(268.0, OA) + e * 0.0500, e, 0.0032, 0.0100, 16); X.boolean(bm, cy); add("starter_yoke", "KD0-23200-0155", bm, "el_gunmetal"); bm, bc, bs_ = new(), new(), new()
    for j in range(4):
        c0 = -0.08 + math.pi / 2 * j; R0, R1 = 32.4, 51.95; h = lambda r, a: (OA + r * math.cos(c0 + a), r * math.sin(c0 + a)); n = 10; s1 = [h(R0, -0.62 + 1.24 * i / n) for i in range(n + 1)]; body = [h(51.9, 0.30 - 0.60 * i / 6) for i in range(7)]
        pn_(bm, F, 164.0, X.clean(s1 + [h(36.0, 0.60), h(36.5, 0.36)] + body + [h(36.5, -0.36), h(36.0, -0.60)], 0.02), 78.0, r=0.3)
        # катушка — прямоугольный виток вокруг полюса в 5 рядов
        for lay in range(5):
            r = 38.4 + 2.5 * lay; a1 = 0.40 + 0.02 * lay; q = [(r, -a1, 160.0), (r, -a1, 246.0), (r, a1, 246.0), (r, a1, 160.0)]; pt = [F.p(s_, OA + r_ * math.cos(c0 + a), r_ * math.sin(c0 + a)) for r_, a, s_ in q]; mid = (pt[0] + pt[3]) / 2; loop = E.fillet([mid] + [pt[0], pt[1], pt[2], pt[3]] + [mid + (pt[3] - mid) * 0.02], 0.007, 4); E.sweep(bc, loop, 1.2 * MM, 0.0, 6)
        e = F.d(math.cos(c0), math.sin(c0)); q0 = F.p(203.0, OA + 57.6 * math.cos(c0), 57.6 * math.sin(c0)); E.turn(bs_, q0, e, [(0, 0.0022), (0.0014, 0.0022), (0.0014, 0.0002), (0.0068, 0.0001), (0.0068, -0.0002), (0.0040, -0.0036), (0.0040, -0.0115), (0, -0.0118)], 24)
    cy = new()
    for j in range(4):
        e = F.d(math.cos(-0.08 + math.pi / 2 * j), math.sin(-0.08 + math.pi / 2 * j)); E.cyl(cy, F.p(203.0, OA) + e * 0.0440, e, 0.0042, 0.0100, 24)
    X.boolean(bm, cy); add("starter_field_pole", "KD0-23200-0155", bm, "el_lam"); add("starter_field_coil", "KD0-23200-0155", bc, "el_copper", 8900.0); add("starter_pole_screw", "KD0-23200-0155", bs_, "zinc"); bm = new()
    S28 = ((OA + 24.0, -21.5), (OA - 23.0, 22.5)); S38 = (OA - 10.5, 39.3)
    pn_(bm, F, 304.0, circ(OA, 0, 57.6, 64), 3.3, [circ(OA, 0, 17.0, 36)] + [circ(a, b, 2.7, 12) for a, b in S28] + [circ(a, b, 3.3, 14) for a, b in TB37] + [circ(*S38, 2.65, 12)], r=0.3)
    pn_(bm, F, 307.2, circ(OA, 0, 57.0, 64), 1.2, [circ(OA, 0, 17.0, 36)] + [circ(a, b, 4.4, 16) for a, b in S28] + [circ(a, b, 5.2, 18) for a, b in TB37] + [circ(*S38, 2.65, 12)], r=0.4)
    tn(bm, F, 299.6, OA, [(0, 10.4), (15.2, 10.3), (15.2, -3.0), (18.8, -3.2), (18.8, 11.4), (0, 12.6)], 48); tn(bm, F, 295.4, OA, [(47.6, 0), (51.8, 0), (51.8, 4.2), (57.6, 4.3), (57.6, 8.8), (47.6, 8.8)], 64)
    for j in range(4):
        t = 0.05 + math.pi / 2 * j; e = F.d(math.cos(t), math.sin(t)); X.plate(bm, F.p(308.0, OA) + e * 0.020, e, F.a.cross(e), F.a, rect(0, -0.0014, 0.032, 0.0014), 0.0022, r=0.0003)
    add("starter_rear_bracket", "KD0-23711-0221", bm, "el_gunmetal", 2700.0); ex(E.bearing(coll, M, GI, "KD1-0456-62007", F.p(299.4, OA), A, 0.010, 0.030, 0.009, 7, "starter_bearing32"))
    # щёткодержатель 25: плита, 4 обоймы, 8 щёток, 4 пружины; винты 28 с шайбами 29 и кольцами 26, 27
    bm = new(); pn_(bm, F, 293.6, circ(OA, 0, 47.4, 56), 2.0, [circ(OA, 0, 25.0, 40)] + [circ(a, b, 2.55, 14) for a, b in S28] + [circ(a, b, 3.6, 14) for a, b in TB37], r=0.2); add("starter_brush_plate", "KD0-23750-0390", bm, "el_zincy"); bh, bb, bf, bw = new(), new(), new(), new()
    for j in range(4):
        t = math.pi / 2 * j + 0.0; e, f = F.d(math.cos(t), math.sin(t)), F.d(-math.sin(t), math.cos(t)); c = F.p(278.6, OA) + e * 0.0355
        X.plate(bh, c - e * 0.0085, f, F.a, e, rpoly(rect(-0.0112, -0.0150, 0.0112, 0.0150), 0.001, 2), 0.0175, [rect(-0.0093, -0.0131, 0.0093, 0.0131)], r=0.0003)
        for z in (-0.0066, 0.0066):
            X.plate(bb, F.p(278.6, OA) + F.a * z + e * 0.0217, f, F.a, e, rpoly(rect(-0.0090, -0.0062, 0.0090, 0.0062), 0.0005, 1), 0.0185, r=0.0003); E.sweep(bw, E.spline([F.p(278.6, OA) + F.a * z + e * 0.0403 + f * 0.0040, F.p(278.6, OA) + F.a * z * 1.1 + e * 0.0462 + f * 0.0110, F.p(287.5, OA) + e * 0.0420 + f * 0.0200], e, None, 6), 0.0011, 0.0, 6)
        E.spring(bf, c + e * 0.0052, e, 0.0052, 0.0006, 0.0085, 3.2, 12, 6)
    add("starter_brush_box", "KD0-23750-0390", bh, "el_brass", 8500.0); add("starter_brush", "KD0-23750-0390", bb, "el_carbon", 3000.0); add("starter_brush_lead", "KD0-23750-0390", bw, "el_copper", 6000.0); add("starter_brush_spring", "KD0-23750-0390", bf, "el_steel")
    for j, (u_, v_) in enumerate(((24.0, -21.5), (-23.0, 22.5))):        # винты М5 крепления щёткодержателя
        q = F.p(308.4, OA + u_, v_); bm = new(); FST.ring_washer(bm, q, A, 0.0029, 0.0065, 0.0012, conv=_bl); add("starter_washer27", "KD1-47921-1000", bm, "zinc"); bm = new(); FST.ring_washer(bm, q + A * 0.0013, A, 0.0028, 0.0046, 0.0012, conv=_bl); add("starter_spring_washer29", "KD1-0335-05002", bm, "zinc"); bm = new(); FST.bolt(bm, q + A * 0.0026, A, 0.005, 0.0180, conv=_bl); add("starter_bolt28", "KD0-09001-4181", bm, "zinc"); bm = new(); tn(bm, F, 307.4, OA + u_, [(2.7, 0), (4.2, 0), (4.2, 0.9), (2.7, 0.9)], 18, v_); add("starter_oring26", "KD1-0505-00501", bm, "ext_rubber", 1200.0)
    for j, (u_, v_) in enumerate(((-31.5, -28.7), (32.5, 27.3))):        # стяжные шпильки-болты 37 сквозь статор в корпус 13
        q = F.p(308.4, OA + u_, v_); bm = new(); FST.ring_washer(bm, q, A, 0.0036, 0.0085, 0.0016, conv=_bl); add("starter_washer35", "KD1-47921-0790", bm, "zinc"); bm = new(); FST.bolt(bm, q + A * 0.0017, A, 0.006, 0.2000, conv=_bl); add("starter_through_bolt", "KD0-09001-4380", bm, "zinc"); bm = new(); tn(bm, F, 307.4, OA + u_, [(3.2, 0), (5.0, 0), (5.0, 0.9), (3.2, 0.9)], 18, v_); add("starter_oring36", "KD1-0505-00601", bm, "ext_rubber", 1200.0)
    q = F.p(308.4, OA - 10.5, 39.3); bm = new(); FST.ring_washer(bm, q, A, 0.0029, 0.0055, 0.0014, conv=_bl); add("starter_seal_washer39", "KD1-0345-05001", bm, "ext_rubber", 1300.0); bm = new(); FST.bolt(bm, q + A * 0.0015, A, 0.005, 0.0052, conv=_bl); add("starter_drain_screw38", "KD0-0020-05062", bm, "zinc")
    magnetic(coll, M, R, F, k, add, ex, tri, P_, A_)
    bm = new(); vs = [[bm.verts.new(_bl(F.p(s_, OA + r * math.cos(t), r * math.sin(t)))) for t in [2.55 + 0.75 * i / 12 for i in range(13)]] for s_, r in ((185.0, 57.55), (185.0, 57.9), (225.0, 57.9), (225.0, 57.55))]
    for i in range(4):
        for j in range(12):
            bm.faces.new((vs[i][j], vs[i][j + 1], vs[(i + 1) % 4][j + 1], vs[(i + 1) % 4][j]))
    bm.faces.new([vs[i][0] for i in range(4)][::-1]); bm.faces.new([vs[i][-1] for i in range(4)]); add("starter_name_plate", "KD0-09271-3620", bm, "el_alu", 2700.0)
    return out


def magnetic(coll, M, F, Y, k, add, ex, tri, P_, A_):
    """F — система реле, Y — система статора. Втягивающее реле 22, рычаг 11 с пальцем 5, болты 17, силовые выводы, кабель к статору, реле безопасности 44, колпачки 30, 31, 45."""
    A = F.a; so = 109.0; bm = new(); tn(bm, F, so, OR, [(19.5, 0), (40.0, 0), (40.5, 0.6), (40.5, 82.0), (37.5, 82.0), (37.5, 6.0), (19.5, 6.0)], 60); add("solenoid_case", "KD0-47100-4830", bm, "el_gunmetal"); bm = new()
    tn(bm, F, so + 6.4, OR, [(20.4, 0), (36.8, 0), (36.8, 1.6), (22.0, 1.6), (22.0, 72.0), (36.8, 72.0), (36.8, 73.6), (20.4, 73.6)], 48); add("solenoid_bobbin", "KD0-47100-4830", bm, "el_blk", 1400.0); bm = new()
    tn(bm, F, so + 8.2, OR, [(22.2, 0), (29.0, 0), (29.0, 70.0), (22.2, 70.0)], 48); add("solenoid_coil_pull", "KD0-47100-4830", bm, "el_enamel", E.COPPER); bm = new(); tn(bm, F, so + 8.2, OR, [(29.3, 0), (36.4, 0), (36.4, 70.0), (29.3, 70.0)], 48); add("solenoid_coil_hold", "KD0-47100-4830", bm, "el_copper", E.COPPER); bm = new()
    tn(bm, F, so - 38.0, OR, [(0, 0), (5.0, 0), (5.0, 6.0), (4.0, 6.2), (4.0, 11.0), (18.8, 11.4), (19.2, 12.0), (19.2, 82.0), (0, 82.0)], 40); pl = add("solenoid_plunger", "KD0-47100-4830", bm, "el_steel"); bm = new()
    tn(bm, F, so + 80.2, OR, [(4.2, 0), (37.2, 0), (37.2, 6.0), (19.0, 6.2), (19.0, 2.0), (4.2, 2.0)] if False else [(4.2, -10.0), (19.0, -10.0), (20.2, -0.2), (37.2, 0), (37.2, 6.0), (4.2, 6.0)], 44); add("solenoid_core", "KD0-47100-4830", bm, "el_steel"); bm = new()
    tn(bm, F, so + 75.0, OR, [(0, 0), (3.8, 0), (3.8, 28.0), (0, 28.0)], 16); pn_(bm, F, so + 103.0, rpoly([(OR - 26, -8), (OR + 26, -8), (OR + 26, 8), (OR - 26, 8)], 4, 3), 3.0, r=0.4); br = add("solenoid_contact", "KD0-47100-4830", bm, "el_copper", 8900.0); bm = new()
    E.spring(bm, F.p(so + 106.5, OR), A, 0.0070, 0.0007, 0.0100, 4.0, 14, 6); add("solenoid_return_spring", "KD0-47100-4830", bm, "el_steel"); bm = new()
    for j in range(5):                                                   # пыльник плунжера
        pass
    prof = [(20.0, 0)] + [(28.0 if j % 2 else 20.5, 2.0 + 2.6 * j) for j in range(10)] + [(21.0, 28.5), (19.6, 28.5)] + [((26.6 if j % 2 else 19.6), 2.2 + 2.6 * j) for j in range(9, -1, -1)] + [(19.6, 0)]
    prof = [(20.4, 0.0)] + [(24.4 if j % 2 else 21.2, 1.6 + 2.6 * j) for j in range(10)] + [(21.2, 27.6), (20.2, 27.6)] + [(23.2 if j % 2 else 20.0, 1.6 + 2.6 * j) for j in range(9, -1, -1)] + [(19.4, 0.0)]
    tn(bm, F, so - 28.2, OR, prof, 40); add("solenoid_boot", "KD0-47100-4830", bm, "ext_rubber", 1150.0); bm = new()
    tn(bm, F, so + 86.4, OR, [(0, 34.0), (0, 30.0), (33.0, 30.0), (33.5, 0.2), (37.2, 0.0), (40.5, 0.0), (41.0, 1.0), (41.0, 14.0), (38.5, 30.0), (34.0, 34.0)][1:] + [] if False else [(33.0, 0.0), (41.0, 0.0), (41.5, 1.0), (41.5, 14.0), (39.0, 30.0), (34.0, 35.0), (0, 35.0), (0, 30.5), (32.0, 30.5), (33.0, 28.0)], 52) if False else None
    E.turn(bm, F.p(so + 86.6, OR), A, [(r * MM, s_ * MM) for r, s_ in ((0, 30.5), (32.0, 30.5), (33.0, 28.0), (33.0, 0.0), (40.8, 0.0), (41.4, 1.0), (41.4, 14.0), (39.0, 30.0), (33.0, 30.6))][2:], 52, F.u); pn_(bm, F, so + 117.0, circ(OR, 0, 38.6, 52), 4.6, [circ(OR - 17.0, 0, 5.15, 20), circ(OR + 17.0, 0, 5.15, 20)], r=1.5)
    for u_ in (OR - 17.0, OR + 17.0):
        tn(bm, F, so + 121.0, u_, [(5.2, 0), (9.5, 0), (9.0, 6.0), (5.2, 6.0)], 24)
    add("solenoid_cap", "KD0-47100-4830", bm, "el_blk", 1500.0)
    TB = (OR - 17.0, OR + 17.0)                                          # вид Z: вывод M (к статору) — нижний, вывод B (аккумулятор, М10) — верхний
    for u_, tg in ((TB[1], "B"), (TB[0], "M")):
        bm = new(); tn(bm, F, so + 106.8, u_, [(0, 0), (9.0, 0), (9.0, 3.0), (5.0, 3.2), (5.0, 11.0), (0, 11.0)], 24); FST.stud(bm, F.p(so + 117.0, u_), A, 0.010, 0.0380 if tg == "B" else 0.0260, conv=_bl); add("solenoid_terminal_%s" % tg, "KD0-47100-4830", bm, "el_copper", 8900.0)
    s1 = so + 127.4; c_ = F.p(s1 + 0.2, TB[0]); o, p, dd, L = E.lug(coll, M, GI, "KD0-23200-0155", c_, A, F.d(-0.45, 0.89), 0.0104, 60, tag="starter_lead_lug"); ex([o]); a30 = math.radians(-36.0); e30 = Y.d(math.cos(a30), math.sin(a30))
    bm = new(); FST.nut(bm, c_ + A * 0.0022, A, 0.010, 0.0065, conv=_bl); add("starter_nut50", "KD0-09006-0670", bm, "el_brass", 8500.0)
    q = Y.p(262.0, OA + 57.8 * math.cos(a30), 57.8 * math.sin(a30)); C = E.spline([p + dd * (L + 0.003), q + e30 * 0.0170, q], dd, -e30, 9)               # без петли к блоку: зазор до него 2,4 мм (было −3,5), R 7 мм — короткая плетёная перемычка
    bm = new(); E.sweep(bm, [p] + C, 0.0055, 0.0, 12); add("starter_lead", "KD0-23200-0155", bm, "el_copper", E.COPPER)
    n_ = len(C) // 3; ex([E.band(coll, M, GI, "KD1-09257-0050", C[n_], C[n_ + 1] - C[n_ - 1], 0.0056, A, "starter_band51")])
    bm = new(); E.turn(bm, q - e30 * 0.0002, e30, [(0.0058, 0), (0.0125, 0), (0.0125, 0.0040), (0.0098, 0.0060), (0.0098, 0.0180), (0.0085, 0.0195), (0.0058, 0.0195)], 24); add("starter_cover30", "KD0-47761-2690", bm, "ext_rubber", 1150.0)
    TS = (OR + 13.0, -28.0); bm = new(); FST.stud(bm, F.p(so + 121.7, *TS), A, 0.005, 0.0173, conv=_bl); tn(bm, F, so + 121.7, TS[0], [(2.6, 0), (6.0, 0), (5.6, 3.0), (2.6, 3.0)], 18, TS[1]); add("solenoid_terminal_S", "KD0-47100-4830", bm, "el_brass", 8500.0)
    bm = new(); FST.nut(bm, F.p(so + 126.6, *TS), A, 0.005, 0.0040, conv=_bl); add("starter_nut49", "KD0-09006-0660", bm, "el_brass", 8500.0)
    bm = new(); tn(bm, F, so + 124.6, TS[0], [(7.0, 4.2), (8.4, 4.2), (8.4, 13.0), (5.0, 17.0), (0, 17.0), (0, 15.4), (4.4, 15.4), (7.0, 12.2)], 22, TS[1]); add("starter_cover45", "KD0-47761-2670", bm, "ext_rubber", 1150.0)
    # болты 17 крепления реле к корпусу 13 (М6 × 20) — со стороны башни
    bm = new(); ff = flange_tri(tri); pn_(bm, F, 109.0, ff, 7.5, [circ(OR, 0, 40.6, 52)] + [circ(a, b, 3.15, 14) for a, b in tri], r=0.6); add("solenoid_flange", "KD0-47100-4830", bm, "el_gunmetal")
    for a, b in tri:
        bm = new(); FST.bolt(bm, F.p(95.6, a, b), -A, 0.006, 0.020, conv=_bl); add("starter_bolt17", "KD0-0274-06202", bm, "zinc")
    bm = new(); E.turn(bm, F.p(108.25, OR), A, [((34.6 + 0.72 * math.cos(q)) * MM, 0.72 * math.sin(q) * MM) for q in [2 * math.pi * j / 10 for j in range(10)]], 48, F.u); add("starter_oring24", "KD1-09211-1120", bm, "ext_rubber", 1200.0)
    # рычаг 11 на пальце 5 (М8) с гайкой 1, шайбами 2, 3 и уплотнениями 4
    bm = new()
    for sv in (-1, 1):                                                   # две щеки: верх — вилка на плунжере, низ — сухари в кольцах муфты
        pol = [(PV[0] - 6, PV[1] - 6), (PV[0] + 7, PV[1] - 6), (PV[0] + 24.0, OR - 5.5), (PV[0] + 24.0, OR + 5.5), (PV[0] + 17.0, OR + 5.5), (PV[0] - 6, PV[1] + 8)]; o_ = F.p(0, 0, sv * 6.2 - (1.6 if sv < 0 else -1.6) - 1.6)
        X.plate(bm, F.p(0, 0, sv * 8.0 - 1.6), F.a, F.u, F.v, [(a * MM, b * MM) for a, b in rpoly(pol, 3, 3)], 3.2 * MM, [[(a * MM, b * MM) for a, b in circ(PV[0], PV[1], 5.2, 18)]], r=0.4 * MM)
        pol = [(PV[0] - 7, PV[1] - 5), (PV[0] + 6, PV[1] - 5), (31.0, 36.0), (18.6, 25.0), (18.6, -6.0), (12.9, -6.0), (12.9, 28.0), (24.6, 38.5)]
        X.plate(bm, F.p(0, 0, sv * 20.6 - 1.6), F.a, F.u, F.v, [(a * MM, b * MM) for a, b in rpoly(pol, 2, 3)], 3.2 * MM, r=0.4 * MM); 
        X.plate(bm, F.p(0, 0, min(sv * 8.0, sv * 20.6) - 1.6), F.a, F.u, F.v, [(a * MM, b * MM) for a, b in rect(PV[0] - 6, PV[1] - 13.5, PV[0] + 6, PV[1] - 5.0)], 15.8 * MM, r=0.4 * MM)
    lv = add("starter_lever", "KD1-23320-0190", bm, "el_zincy"); bm = new(); E.turn(bm, F.p(PV[0], PV[1], -36.0), F.v, [(0, 0.0), (0.0050, 0.0), (0.0050, 0.0690), (0.0040, 0.0700), (0, 0.0700)], 20); FST.hex_body(bm, F.p(PV[0], PV[1], -36.0), -F.v, 0.008, 0.0055, conv=_bl); FST.stud(bm, F.p(PV[0], PV[1], 33.8), F.v, 0.008, 0.0130, conv=_bl); add("starter_lever_pin", "KD0-23303-0020", bm, "zinc")
    for sv in (-1, 1):
        bm = new(); FST.ring_washer(bm, F.p(PV[0], PV[1], sv * 33.05), F.v * sv, 0.0051, 0.0085, 0.0012, conv=_bl); add("starter_seal_washer4", "KD1-0345-08001", bm, "ext_rubber", 1500.0); bm = new(); FST.ring_washer(bm, F.p(PV[0], PV[1], sv * 34.3), F.v * sv, 0.0051, 0.0085, 0.0016, conv=_bl); add("starter_washer3", "KD1-0330-08022", bm, "zinc")
    bm = new(); FST.ring_washer(bm, F.p(PV[0], PV[1], 36.0), F.v, 0.0042, 0.0074, 0.0020, conv=_bl); add("starter_spring_washer2", "KD1-0335-08002", bm, "zinc"); bm = new(); FST.nut(bm, F.p(PV[0], PV[1], 38.1), F.v, 0.008, 0.0065, conv=_bl); add("starter_nut1", "KD1-09279-0090", bm, "zinc")
    X.joint(lv, "starter%d_lever" % k, "rot", F.p(PV[0], PV[1]), F.v, 0.0, 27.0, "Рычаг привода стартера %d: плунжер реле вдвигает шестерню в венец" % k)
    X.joint(pl, "starter%d_plunger" % k, "lin", F.p(so, OR), A, 0.0, 0.0115, "Плунжер втягивающего реле стартера %d: 0 — отпущен, 11,5 мм — втянут" % k); X.joint(br, "starter%d_plunger" % k)
    for o in A_:
        X.joint(o, "starter%d_armature" % k, "rot", Y.p(0, OA), A, 0.0, 360.0, "Якорь стартера %d (в 3,89 раза быстрее шестерни)" % k)
    # реле безопасности 44 на скобе у статора (вид Z), болт 47 с держателем 48, стяжка 51, колпачки 30, 31, табличка 52
    t = math.radians(-136.5); e, f = Y.d(math.cos(t), math.sin(t)), Y.d(-math.sin(t), math.cos(t)); c = Y.p(244.0, OA) + e * 0.0610; bm = new(); X.plate(bm, c - e * 0.0032 + F.a * 0.0, f, F.a, e, rpoly(rect(-0.0200, -0.0190, 0.0200, 0.0190), 0.004, 3), 0.0024, r=0.0005); add("safety_relay_bracket", "KD0-25000-8332", bm, "el_zincy"); bm = new()
    X.plate(bm, c - e * 0.0006, f, F.a, e, rpoly(rect(-0.0165, -0.0160, 0.0165, 0.0160), 0.004, 4), 0.0310, r=0.002); add("safety_relay_body", "KD0-25000-8332", bm, "el_blk", 1700.0); bm = new()
    for a_, b_ in ((-0.0105, 0.0162), (0.0, 0.0162), (0.0105, 0.0162)):
        q = c + e * 0.0220 + f * a_ + F.a * b_; FST.stud(bm, q, F.a, 0.005, 0.0105, conv=_bl); FST.nut(bm, q + F.a * 0.0036, F.a, 0.005, 0.0040, conv=_bl)
    add("safety_relay_terminal", "KD0-25000-8332", bm, "el_brass", 8500.0); bm = new(); X.plate(bm, c + e * 0.0308, f, F.a, e, rpoly(rect(-0.0185, -0.0180, 0.0185, 0.0180), 0.005, 4), 0.0030, r=0.001); add("safety_relay_cover", "KD0-25000-8332", bm, "el_blk", 1200.0)
    for pn, a_, P1, col in (("KD0-25000-8332", -0.0105, F.p(so + 127.6, TB[1], 0.0), "el_red"), ("KD0-25000-8332", 0.0105, F.p(so + 124.9, *TS), "ext_white")):
        # провод к B огибает вывод M слева и снизу (вид Z)
        q = c + e * 0.0220 + f * a_ + F.a * 0.0272; hb = col == "el_red"; tq = (F.d(-0.35, 0.94) if hb else F.d(-0.90, -0.44)); o, r_, d_ = E.ring_term(coll, M, GI, pn, P1, A, tq, 0.0104 if hb else 0.0053); ex([o])
        P = E.spline([q, q + A * 0.008 + e * 0.003] + ([F.p(so + 146.0, OR - 44.0, -8.0), F.p(so + 147.0, OR - 36.0, 21.0), F.p(so + 145.0, OR - 8.0, 31.0)] if hb else [(q + r_) / 2 + A * 0.004 + e * 0.004]) + [r_ + d_ * 0.007 + A * 0.001, r_], F.a, -d_, 8); ex(E.wire(coll, M, GI, pn, P, 2, col, "safety_relay_wire"))
    bm = new(); FST.bolt(bm, Y.p(268.0, OA + 57.9 * math.cos(A48), 57.9 * math.sin(A48)) + Y.d(math.cos(A48), math.sin(A48)) * 0.0020, Y.d(math.cos(A48), math.sin(A48)), 0.006, 0.0058, conv=_bl); add("starter_bolt47", "KD0-0270-06602", bm, "zinc"); bm = new(); e = Y.d(math.cos(A48), math.sin(A48)); X.plate(bm, Y.p(268.0, OA) + e * 0.0579, F.a, F.a.cross(e), e, rpoly(rect(-0.0080, -0.0080, 0.0180, 0.0080), 0.003, 3), 0.0018, [circ(0, 0, 0.0034, 12)], r=0.0003); add("starter_holder48", "KD1-47927-0940", bm, "el_zincy")
    bm = new(); tn(bm, F, s1 + 0.3 + 12.4, TB[0], [(12.8, -11.4), (14.2, -11.4), (14.2, 13.0), (9.0, 18.0), (0, 18.5), (0, 17.0), (8.4, 16.6), (12.8, 12.4)], 26); add("starter_cap31", "KD0-47761-2680", bm, "ext_rubber", 1150.0)
    bm = new(); e = F.d(1, 0); vs = [[bm.verts.new(_bl(F.p(s_, OR + r * math.cos(q), r * math.sin(q)))) for q in [-0.42 + 0.84 * i / 10 for i in range(11)]] for s_, r in ((so + 20.0, 40.55), (so + 20.0, 40.8), (so + 58.0, 40.8), (so + 58.0, 40.55))]
    for i in range(4):
        for j in range(10):
            bm.faces.new((vs[i][j], vs[i][j + 1], vs[(i + 1) % 4][j + 1], vs[(i + 1) % 4][j]))
    bm.faces.new([vs[i][0] for i in range(4)][::-1]); bm.faces.new([vs[i][-1] for i in range(4)]); add("starter_caution_plate", "KD0-09275-1430", bm, "ext_amber", 1200.0)


PV = (52.0, OA + 46.0)                                                 # палец 5 рычага (s, u)
E40 = [math.radians(a) for a in (145.3, -136.5, -41.5)]                # болты 40: углы вокруг оси якоря от u (вид Z рис. 132; два из трёх закрыты реле 44 и муфтой 30 — ОЦЕНКА)


def q40(a):
    return OA + 77.0 * math.cos(a), 77.0 * math.sin(a)


def ear40(a, r0):
    """Ухо под болт 40: от кольца r0 к кругу r 10,5 на r 77 от оси якоря."""
    q = q40(a); w = 14.0; c, s = math.cos(a), math.sin(a); return [(OA + r0 * c + w * s, r0 * s - w * c)] + [(q[0] + 10.5 * math.cos(a + t), q[1] + 10.5 * math.sin(a + t)) for t in [-1.25 + 2.5 * i / 12 for i in range(13)]] + [(OA + r0 * c - w * s, r0 * s + w * c)]


def _pin_hole(F):
    cu = new(); E.cyl(cu, F.p(PV[0], PV[1], -45.0), F.v, 0.0053, 0.0900, 22); return cu


def flange_tri(tri):
    """Фланец втягивающего реле (вид Z рис. 132): выпуклая оболочка круга r 43,5 и трёх ушей под болты 17."""
    P = X.circ(OR, 0, 43.5, 60) + [q for a, b in tri for q in X.circ(a, b, 8.0, 20)]; P = sorted(set((round(a, 4), round(b, 4)) for a, b in P)); H = []
    for seq in (P, P[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(q)
        H += h[:-1]
    return H


EARS = (81.6, 201.6, 321.6)                                            # уши фланца (град. от оси u системы статора) — рис. 132, вид Z: отверстия (935; 1112), (762; 1330) при оси привода (785; 1171)
A48 = math.radians(-72.0)                                              # винт 47 с держателем 48 (вид Z)


def lobe(rc, re, ears):
    """Контур фланца: круг rc с ушами радиуса re на углах ears и плавными переходами."""
    P = []; n = 180
    for i in range(n):
        t = 2 * math.pi * i / n; r = rc
        for a, ra in ears:
            d = (t - a + math.pi) % (2 * math.pi) - math.pi; w = math.asin(min(1.0, re / ra))
            if abs(d) < math.pi / 2:
                s2 = re * re - (ra * math.sin(d)) ** 2
                if s2 > 0:
                    r = max(r, ra * math.cos(d) + math.sqrt(s2))
                if w * 0.85 < abs(d) < w * 1.9:
                    f = (abs(d) - w * 0.85) / (w * 1.05); r = max(r, rc + (ra * 0.99 - rc) * (1 - f) ** 1.6)
        P.append((r * math.cos(t), r * math.sin(t)))
    return P


def scallop(rc, rn, ra):
    """Круг rc с выемками радиуса rn под головки болтов в ушах (центры на ra)."""
    P = []; n = 240
    for i in range(n):
        t = 2 * math.pi * i / n; r = rc
        for a in EARS:
            d = (t - math.radians(a) + math.pi) % (2 * math.pi) - math.pi; q = rn * rn - (ra * math.sin(d)) ** 2
            if abs(d) < 1.0 and q > 0:
                r = min(r, ra * math.cos(d) - math.sqrt(q))
        P.append((r * math.cos(t), r * math.sin(t)))
    return P


def _snap(ri, ro, gap):
    """Контур стопорного кольца: разрез gap рад с двух сторон от 0."""
    N = 30; a = [gap + (2 * math.pi - 2 * gap) * k / N for k in range(N + 1)]
    return [(ro * math.cos(t), ro * math.sin(t)) for t in a] + [(ri * math.cos(t), ri * math.sin(t)) for t in a[::-1]]


def frame_of(k):
    """Местная система стартера k (0 — верхний, 1 — нижний) на машине."""
    y, z, a = POS[k]; a = math.radians(a); o = V(EP.pt(XF - 0.0002, y, z)); ax = V(EP.vec(-1.0, 0, 0)); up = V(EP.vec(0, math.cos(a), math.sin(a))); return Fr(o, ax, up)


def build_starters(coll, M):
    """Два стартера в сборе с крепежом A6210-001002 (рис. 134): прокладки, болты М16×40, кабель между выводами B, кронштейн разъёмов."""
    E.mats(M); n0 = len(coll.objects); out = []; FF = [frame_of(k) for k in range(2)]; TBu = OR + 17.0; ends = []
    for k, F in enumerate(FF):
        build_unit(coll, M, F, k + 1); A = F.a; ears = [(math.radians(a), 73.0) for a in EARS]; Y = Fr(F.o, F.a, F.v)
        bm = new(); q = X.clean(lobe(63.0, 13.5, ears), 0.02); pn_(bm, Y, -0.9, q, 0.8, [circ(0, 0, 47.5, 48)] + [circ(r * math.cos(a), r * math.sin(a), 8.8, 20) for a, r in ears], r=0.0); out.append(obj(coll, M, "starter_gasket", "6221-81-6810", GM, bm, "ext_rubber", 1400.0))
        for a, r in ears:
            bm = new(); FST.bolt(bm, Y.p(14.1, r * math.cos(a), r * math.sin(a)), A, 0.016, 0.040, conv=_bl); out.append(obj(coll, M, "bolt", "01010-61640", GM, bm, "zinc"))
        s1 = 109.0 + 127.4 + 8.2; bm = new(); FST.nut(bm, F.p(109.0 + 127.4 + 1.6, TBu), A, 0.010, 0.0065, conv=_bl); out.append(obj(coll, M, "terminal_nut", "01582-01008", GM, bm, "zinc")); bm = new(); FST.hex_body(bm, F.p(s1, TBu), A, 0.0113, 0.0400, bore=0.00515, conv=_bl); out.append(obj(coll, M, "terminal_spacer", "6215-81-6250", GM, bm, "el_brass", 8500.0))
        bm = new(); tn(bm, F, s1 + 1.0, TBu, [(10.4, 0), (13.6, 0), (13.6, 37.0), (10.4, 37.0)], 28); out.append(obj(coll, M, "terminal_hose", "07286-01903", GM, bm, "ext_rubber", 1200.0)); ends.append(F.p(s1 + 40.2, TBu))
        bm = new(); FST.ring_washer(bm, F.p(s1 + 40.2 + 2.1, TBu), A, 0.0053, 0.0105, 0.0016, conv=_bl); out.append(obj(coll, M, "washer", "01640-21016", GM, bm, "zinc")); bm = new(); FST.bolt(bm, F.p(s1 + 40.2 + 3.8, TBu), A, 0.010, 0.020, conv=_bl); out.append(obj(coll, M, "bolt", "01050-31020", GM, bm, "zinc"))
    A = FF[0].a; d = (ends[1] - ends[0]).normalized(); out += E.cable(coll, M, GM, "08028-73020", 60, [(ends[0] + ends[1]) / 2 + A * 0.0062 + FF[0].u * 0.046], (ends[0], A, d, 0.0104), (ends[1], A, -d, 0.0104), "el_red", tag="starter_link", k=0.33)
    for q, dd in ((ends[0], d), (ends[1], -d)):
        out.append(E.boot(coll, M, GM, "154-06-13130", q, A, dd, 0.0158, 0.0240, 60, 0.018, "ext_rubber"))
    out += mount_bracket(coll, M)
    return list(coll.objects)[n0:]


def mount_bracket(coll, M):
    """Кронштейн разъёмов стартеров 6215-81-6310 (поз. 3): место — мануал стр. 328 (вид слева): полка x 463…597 при плоскости картера 637, низ y 85, верх стенки 138, болты y 121;
    форма и отверстия — рис. 134 (стенка 50 мм, ширина 57, два отв. М10 через 27 мм, держатели 13 вдоль полки через 48 мм). 23.12.2026: стоит на овальной бобышке опоры 561-01-61121 (HFS.BOSS10), а не на картере; держатели 13 со ступенью: разъёмы на стр. 328 — y 105…120, выше головок болтов."""
    out = []; pt = lambda x, y, z: V(EP.pt(x, y, z)); ex, ey, ez = V(EP.vec(1, 0, 0)), V(EP.vec(0, 1, 0)), V(EP.vec(0, 0, 1)); T_, Y0, YH, ZH = 0.0045, 0.0930, HFS.BOSS10['y'], HFS.BOSS10['z']; Z0, Z1 = ZH[0] - 0.0150, ZH[1] + 0.0150; XB = HFS.BOSS10['x'] - 0.0002; XC, ZC = (XB - 0.1190, XB - 0.0710), Z0 + 0.0110; DZ = Z0 - 0.3595
    TIE = [((0.3980, 0.1055, 0.4165), (0.3980, 0.1010, 0.4235)), ((0.4140, 0.1110, 0.4118), (0.4140, 0.1070, 0.4191))]                       # точки обоих жгутов под стяжками 15
    h_ = T_ / 2; prof = rpoly([(-h_, 0.0470), (-h_, -h_), (0.1320, -h_), (0.1320, h_), (h_, h_), (h_, 0.0470)], [0.0005, 0.0092, 0.0005, 0.0005, 0.0047, 0.0005], 6); bm = new(); X.plate(bm, pt(XB - 0.0002, Y0 - T_ / 2, Z0) - ex * (T_ / 2), -ex, ey, ez, prof, Z1 - Z0, r=0.0004); cu = new()
    for z in ZH:
        E.cyl(cu, pt(XB + 0.010, YH, z), -ex, 0.0055, 0.0300, 20)
    for x in XC:
        E.cyl(cu, pt(x, Y0 - 0.020, ZC), ey, 0.0051, 0.0400, 20)
    X.boolean(bm, cu)
    for x in XC:                                           # приварные гайки М10 снизу полки
        FST.nut(bm, pt(x, Y0 - T_ - 0.0001, ZC), -ey, 0.010, 0.0080, conv=_bl)
    out.append(obj(coll, M, "starter_connector_bracket", "6215-81-6310", GM, bm, "el_zincy"))
    for z in ZH:
        q = pt(XB - T_ - 0.0003, YH, z); bm = new(); FST.ring_washer(bm, q, -ex, 0.0054, 0.0100, 0.0020, conv=_bl); out.append(obj(coll, M, "washer", "01643-31032", GM, bm, "zinc")); bm = new(); FST.bolt(bm, q - ex * 0.0021, -ex, 0.010, 0.020, conv=_bl); out.append(obj(coll, M, "bolt", "01010-81020", GM, bm, "zinc"))
    # второй держатель развёрнут на 25° наружу, чтобы провод прошёл мимо первого разъёма (ОЦЕНКА)
    for k, x in enumerate(XC):
        q = pt(x, Y0 + 0.0001, ZC); a_ = math.radians((0.0, 25.0)[k]); tg = -ex * math.cos(a_) + ez * math.sin(a_); out.append(E.dt_clip(coll, M, GM, "08193-20010", q, ey, tg, step=0.0105)); bm = new(); FST.ring_washer(bm, q + ey * 0.0011, ey, 0.0051, 0.0110, 0.0016, conv=_bl); FST.bolt(bm, q + ey * 0.0026, ey, 0.010, 0.016, conv=_bl); out.append(obj(coll, M, "bolt", "01435-01016", GM, bm, "zinc"))
        F = frame_of(k); Y = Fr(F.o, F.a, F.v); t = math.radians(-136.5); e = Y.d(math.cos(t), math.sin(t)); q1 = Y.p(244.0, OA) + e * 0.0610 + e * 0.0220 + F.a * 0.0189
        d = ez * 0.86 - ey * 0.5 if k == 0 else ez * 0.92 + ey * 0.4; o, r_, d_ = E.ring_term(coll, M, GI, "KD0-25000-8332", q1, F.a, d, 0.0053); out.append(o)
        p = q + tg * 0.0485 + ey * 0.0193; con, _ = E.connector(coll, M, GI, "KD0-25000-8332", p, -tg, ey, 2, False, tag="starter_connector_E02%s" % "AB"[k]); out += con; dy = 0.0082 * (0.5 - k)
        via = [pt(0.3720, 0.0960, 0.4250)] if k == 0 else [pt(0.3560, -0.0580, 0.4060), pt(0.3740, -0.0050, 0.4260), pt(0.3800, 0.0600, 0.4320)]
        C = E.spline([r_, r_ + d_ * 0.012] + via + [pt(*t_[k]) for t_ in TIE] + ([] if k == 0 else [pt(0.4360, 0.1125, 0.4350)]) + [p + tg * 0.016, p + tg * 0.0036], d_, -tg, 9); out += E.harness(coll, M, GI, "KD0-25000-8332", C, 0.0035, "starter_lead_harness", wires=2)
    for (pa, pb), t in zip(TIE, ((0.9, 0.34, -0.26), (0.92, 0.26, -0.1))):   # стяжки 15 вокруг двух жгутов: длинная сторона петли — вдоль линии между осями жгутов
        t = V(EP.vec(*t)).normalized(); pa, pb = pt(*pa), pt(*pb); up = pb - pa; up = (up - t * up.dot(t)).normalized(); s = up.cross(t); bm = new(); c = (pa + pb) / 2; lp = lambda a, b: X.rpoly([(-a, -b), (a, -b), (a, b), (-a, b)], a * 0.95, 6)
        X.plate(bm, c - t * 0.0024, s, up, t, lp(0.0050, 0.0092), 0.0048, [lp(0.0038, 0.0080)], r=0.0003); E.box(bm, c + s * 0.0072, up, t, s, 0.0075, 0.0070, 0.0050, 0.0012); out.append(obj(coll, M, "band", "6218-81-8470", GM, bm, "el_blk", 1100.0))
    return out


def build_one(coll, M):
    """Один стартер вдоль оси x — для проверки на стенде (коллектор к +x, реле вверх)."""
    E.mats(M); return build_unit(coll, M, Fr((0, 0, 0), (1, 0, 0), (0, 1, 0)), 1)
