"""Подвод и отвод масла фильтров 561-60-80201: рис. 362 (H0100-011012A, все 48 деталей), рис. 370 — кран слива с рукавом 33 и кронштейн 13 со скобами (20 деталей),
рис. 379 — рукав 18 с хомутами и труба 20 (6 деталей).

Таблица размеров и источников — docs/measure/hyd_cooler_piping.md. Порты берутся из модулей бака и труб подъёма. Оси машины, м: x — влево, y — вверх, z — вперёд.
"""
import math
import os
import sys

import bpy  # noqa: F401
import bmesh
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hd785_coolant_pipes as CP  # noqa: E402
import hd785_ext_lib as X  # noqa: E402
import hd785_hyd_hoist_pipes as HP  # noqa: E402
import hd785_hyd_lib as H  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_tanks as TK  # noqa: E402

V = Vector; EX, EY, EZ = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)); mm = 1e-3
F2, F0, F9 = "H0100-011012A", "H0100-011020", "H0100-011029A"
(I0, O0), (I1, O1) = TK.filter_ports()                   # фильтры: задний z 0,624, передний z 0,863; I — вход (−x), O — выход (вниз)
R89, I89, R60, I60 = 0.04455, 0.04035, HP.R60, HP.I60    # Ø89,1 × 4,2 (стенка ОЦЕНКА), Ø60,5 × 3,85
RB = 0.097                                               # гиб труб Ø89,1
C20, C25 = HP.C20, (0.0889, 0.0508)                      # шаги отверстий SAE код 61: 2" и 2½"

# ---------------------------------------------------------------- трассы [таблица]
XH, YH, ZC = 1.3165, 1.5960, 1.0125                      # коллектор 85451: ось и плоскость наклонного участка
Z_CAP = 0.5620
D1, D2 = V((-0.434, -0.901, 0)).normalized(), V((-0.975, -0.223, 0)).normalized(); E_ = V((0.8617, 1.1572, ZC))
_n1 = V((XH, YH, ZC)); _b = E_ - _n1; _k = (_b.x * D2.y - _b.y * D2.x) / (D1.x * D2.y - D1.y * D2.x); _n2 = _n1 + D1 * _k     # пересечение наклонного и нижнего участков
T85451 = [V((XH, YH, Z_CAP)), _n1, _n2, E_]
YT, ZM = 1.1817, 0.7370                                  # ось 81520 / муфты / отвода 81360; середина муфты
T81520 = [O1 - EY * 0.0225, V((O1.x, YT, O1.z)), V((O1.x, YT, ZM + 0.0173))]      # торец в муфте — наложение на рис. 362 (было 5,3 мм от середины)
N1 = V((O0.x, 1.0129, O0.z)); N2 = V((1.0835, 0.9596, 0.2674)); U = (N2 - N1).normalized()
S20, S13 = 0.206, 0.346                                  # торцы трубы 20 и трубы 81360 от узла N2 [рис. 379]
SH = (0.136, 0.416)                                      # рукав 18: 280 мм, заход 70 на каждую трубу
T81360 = [V((O0.x, 1.2385, O0.z)), N1, N2 - U * S13]; T81370 = [N2 - U * S20, N2, V((0.6110, N2.y, N2.z))]
P7, P7T = V((XH, YH - 0.0015, 0.893)), V((O0.x, 1.1350, 0.630))      # оси пробок 7
XV, ZV = 0.8120, (0.4680, 0.5520)                        # кран 28


def clearance_axes():
    return [("85451", H.polyline(T85451, RB), R89), ("81360", H.polyline(T81360, RB), R89), ("81370", H.polyline(T81370, RB), R89), ("81520", H.polyline(T81520, 0.064), R60)]


# ---------------------------------------------------------------- тела
def _mod(bm, cut, op):
    """Булева операция MANIFOLD над замкнутыми телами; cut освобождается."""
    ob = []
    for q in (bm, cut):
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:]); me = bpy.data.meshes.new("m"); q.to_mesh(me); o = bpy.data.objects.new("m", me); bpy.context.scene.collection.objects.link(o); ob.append(o)
    m = ob[0].modifiers.new("b", "BOOLEAN"); m.operation = op; m.solver = "MANIFOLD"; m.object = ob[1]
    new = bpy.data.meshes.new_from_object(ob[0].evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new); bpy.data.meshes.remove(new); cut.free()
    for o in ob:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    return bm


def _join(bodies):
    a = bodies[0]
    for b in bodies[1:]:
        _mod(a, b, "UNION")
    return a


def hollow(q, outer, inner):
    """Одно полое тело: объединение наружных тел минус объединение внутренних. Объём до и после печатается."""
    a, b = _join(outer), _join(inner); v0 = abs(a.calc_volume(signed=True)); _mod(a, b, "DIFFERENCE"); v1 = abs(a.calc_volume(signed=True)); e = sum(1 for k in a.edges if len(k.link_faces) != 2)
    print("полое тело %s: %.3f → %.3f дм³, незамкнутых рёбер %d" % (q.a[3], v0 * 1e3, v1 * 1e3, e), flush=True)
    assert 0.02 * v0 < v1 < 0.6 * v0 and not e
    me = bpy.data.meshes.new("t"); a.to_mesh(me); a.free(); bm = q.add("hyd_tube"); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm


def rodp(pts, r, seg=40):
    bm = bmesh.new(); H.solid(bm, pts, r, seg); return bm


def saddle(q, c, a, ax, r, R, leg=0.005):
    """Сварной шов на стыке трубы r (ось a от точки c) с трубой R (ось ax через c)."""
    a, ax = V(a).normalized(), V(ax).normalized(); s = a.cross(ax)
    SD.bead(q.add("hyd_tube"), [H._bl(V(c) + s * (r * math.cos(t)) + ax * (r * math.sin(t)) + a * math.sqrt(R * R - (r * math.cos(t)) ** 2)) for t in np.linspace(0, 2 * math.pi, 65)], leg * 0.72, 0.0055, 0.08, 10)


def oct_flange(q, P):
    """Фланец 2½" труб 81520 и 81360 на нижнем порту фильтра: 119 × 104 × 23,7."""
    return HP.flange(q, P, -EY, EZ, 0.119, 0.104, *C25, 0.0237, I60 + 0.0004, ring="07000-B2060", cham=(0.0360, 0.0170))


def port_block(q, P):
    """Колодка 85451 на порту входа P: a — вдоль z, b — вверх от оси порта, c — от стыка к −x, мм."""
    def field(a, b, c):
        A = np.abs(a); w = SD.smax(A - 53.3, np.maximum(b - 41.3, -b - 42.7), 2.0); w = SD.smax(w, (19.0 * (A - 53.3) + 12.3 * (b - 22.3)) / 22.63, 2.0); w = SD.smax(w, (9.0 * (A - 53.3) - 12.3 * (b + 33.7)) / 15.24, 2.0)
        w = np.minimum(w, SD.smax(A - 41.0, np.maximum(b, -b - 59.7), 2.0)); f = SD.extrude(w, c, -6.0, 79.5, 2.0)
        for c0, b0, b1 in ((50.0, 9.3, 60.0), (64.0, -40.7, -7.7)):                              # вырезы под головки болтов
            f = SD.smax(f, -HP._box(a, b, c, (26.6, 80.0), (b0, b1), (c0, 100.0), 1.0), 1.5); f = SD.smax(f, -HP._box(a, b, c, (-80.0, -26.6), (b0, b1), (c0, 100.0), 1.0), 1.5)
        return SD.smax(f, -c, 0.0)
    c0 = (P.x - XH) / mm; S = [(i * C20[0] / mm / 2, k * C20[1] / mm / 2) for i in (-1, 1) for k in (-1, 1)]
    g = HP.block(q, P, EZ, EY, -EX, field, (-56.5, -62.7, -3.0), (56.5, 44.5, 82.5), [((0, 0, -10.0), (0, 0, 1), 25.0, 54.0), ((0, -69.7, c0), (0, 1, 0), 24.5, 74.7)] + [((a, b, 95.0), (0, 0, -1), 6.75, 110.0) for a, b in S])
    R, wr = HP.ring_dims("07000-B2060"); HP.ring_cut(q.p[-1][0], P, -EX, R, wr, 2 * wr + 0.0001); print("колодка 85451: род %d (ожидаемо 5)" % g, flush=True)
    seat = lambda k, c: [P - EX * (c * mm) + EZ * (a * mm) + EY * (b * mm) for a, b in S if b * k > 0]
    return seat(1, 50.0), seat(-1, 64.0)


def plug7(coll, M, q, c, r0, face):
    """Бобышка с пробкой 7 (07040-11409) и кольцом 8 на трубе, в сторону −x."""
    P = HP.boss(q, c, -EX, r0, face, "07002-61423", 0.0125)
    return P


def plugs(coll, M, P):
    return [H.plug_hex(coll, M, F2, "07040-11409", P, -EX, "07002-61423", 22.0), H.boss_ring(coll, M, F2, "07002-61423", P, -EX)]


# ---------------------------------------------------------------- рис. 362
def b362(coll, M):
    out = []; pn6 = "07000-B2060"; ax = H.polyline(T85451, RB, 12); q = H.Part(coll, M, "pipe", "561-61-85451", F2); yb = I0.y - 0.0597
    ris = [V((XH, YH, p.z)) for p in (I0, I1)]; top = [V((XH, yb + 0.0004, p.z)) for p in (I0, I1)]; hole = lambda c, r0: H.cyl(c, -EX, 0.0070, r0 + 0.004)
    hollow(q, [rodp(ax, R89, 48)] + [rodp([a, b], R60) for a, b in zip(ris, top)],
           [rodp(H.polyline([V((XH, YH, Z_CAP + 0.0090))] + T85451[1:3] + [E_ + D2 * 0.002], RB, 12), I89, 48)] + [rodp([a, b + EY * 0.002], I60) for a, b in zip(ris, top)] + [hole(P7, R89)])
    SD.bead(q.add("hyd_tube"), [H._bl(V((XH + (R89 - 0.004) * math.cos(t), YH + (R89 - 0.004) * math.sin(t), Z_CAP))) for t in np.linspace(0, 2 * math.pi, 65)], 0.0032, 0.0055, 0.08, 10)      # шов заглушки
    for a, b, p in zip(ris, top, (I0, I1)):
        saddle(q, a, EY, EZ, R60, R89); HP.weld(q, V((XH, yb, p.z)), -EY, R60); up, lo = port_block(q, p)
        out += HP.bolts(coll, M, F2, "01010-81270", "01643-31232", 0.070, up, -EX) + HP.bolts(coll, M, F2, "01010-81285", "01643-31232", 0.085, lo, -EX) + [HP.seal(coll, M, F2, pn6, p, -EX)[0]]
    P = plug7(coll, M, q, P7, R89, XH - 1.2580); out.append(q.done()); out += plugs(coll, M, P)
    # 81520 на переднем фильтре
    q = H.Part(coll, M, "pipe", "561-61-81520", F2); s = oct_flange(q, O1); HP.weld(q, O1 - EY * 0.0237, -EY, R60); HP.tube(q, H.polyline(T81520, 0.064, 12), R60, I60, 40); out.append(q.done())
    out += [HP.seal(coll, M, F2, pn6, O1, -EY)[0]] + HP.bolts(coll, M, F2, "07372-21240", "01643-51232", 0.040, s, -EY, 0.0025)
    # 81360 на заднем
    q = H.Part(coll, M, "pipe", "561-61-81360", F2); s = oct_flange(q, O0); HP.weld(q, O0 - EY * 0.0237, -EY, R60); c = V((O0.x, YT, O0.z)); T = V((O0.x, 1.2430, O0.z)); e = c + EZ * (ZM - 0.0123 - O0.z)
    pad = _mod(H.cyl(c, EZ, 0.0435, 0.070, 56), H.cyl(c - EY * 0.060, EY, R89 + 0.0040, 0.120, 72), "INTERSECT")
    main = H.polyline(T81360, RB, 12)
    hollow(q, [rodp(main, R89, 48), H.cyl(T - EY * 0.0090, EY, 0.0525, 0.0090, 64), rodp([O0 - EY * 0.0225, T - EY * 0.0050], R60), pad, rodp([c, e], R60)],
           [rodp(H.polyline([V((O0.x, 1.2340, O0.z)), N1, T81360[2] + U * 0.002], RB, 12), I89, 48), rodp([O0 - EY * 0.0215, T - EY * 0.0200], I60), rodp([c, e + EZ * 0.002], I60), hole(P7T, R89)])
    HP.weld(q, T, EY, R60); saddle(q, c, EZ, EY, R60, R89 + 0.0040); P = plug7(coll, M, q, P7T, R89, O0.x - 1.4220); out.append(q.done()); out += plugs(coll, M, P)
    out += [HP.seal(coll, M, F2, pn6, O0, -EY)[0]] + HP.bolts(coll, M, F2, "07372-21240", "01643-51232", 0.040, s, -EY, 0.0025)
    return out + HP.coupling(coll, M, V((O0.x, YT, ZM)), EZ, -EX, F2)


# ---------------------------------------------------------------- рис. 379: рукав и труба к охладителю
def b379(coll, M):
    a, b = N2 - U * SH[1], N2 - U * SH[0]; o, P = CP.hose_short(coll, M, "hose", "07260-28728", F9, a, U, b, U, ri=R89 + 0.00005, ro=R89 + 0.0055)
    q = H.Part(coll, M, "pipe", "561-61-81370", F9); HP.tube(q, H.polyline(T81370, RB, 12), R89, I89, 48)
    return [o, q.done()] + CP.clamps(coll, M, F9, "07299-00105", P, R89 + 0.0055, V((-0.4, -0.9, 0.2)))


# ---------------------------------------------------------------- рис. 370: кран слива трубы подъёма
def valve28(coll, M):
    """Запорный кран 23B-62-53430: корпус Ø36 вдоль z, шток к −x (стр. 220, вид сверху). Внутренняя форма — ОЦЕНКА."""
    a, b = V((XV, 1.1480, ZV[0])), V((XV, 1.1480, ZV[1])); L = ZV[1] - ZV[0]; q = H.Part(coll, M, "stop_valve", "23B-62-53430", F0); k = lambda P: [(r * mm, t * mm) for r, t in P]
    bm = q.add("hyd_zinc"); H.lathe(bm, a, EZ, k([(0, 0), (15.0, 0), (16.0, 1.0), (16.0, 18.5), (17.0, 19.5), (18.0, 20.5), (18.0, 83.0), (17.0, 84.0), (0, 84.0)]), 48, False)
    H.cut(bm, [H.port_cut(a, -EZ, "07002-62034", 0.024), H.port_cut(b, EZ, "07002-61423", 0.022), H.cyl(a + EZ * 0.020, EZ, 0.0050, L - 0.040, 24)])
    s = V((XV, 1.1480, 0.5200)); H.lathe(q.add("hyd_zinc"), s, -EX, k([(0, 12.0), (15.0, 12.0), (15.0, 32.0), (18.0, 34.0), (18.0, 39.0), (17.0, 40.0), (12.0, 40.0), (12.0, 57.0), (5.0, 57.0), (5.0, 59.0), (11.5, 59.0), (12.5, 60.0), (12.5, 70.0), (11.5, 71.0), (7.0, 71.0), (7.0, 79.0), (0, 79.0)]), 48, False)
    H.hexa(q.add("hyd_zinc"), s - EX * 0.0185, -EX, 0.032, 0.0135, bore=0.0145); return q.done()


def b370b(coll, M):
    out = []; R20, R14 = "07002-62034", "07002-61423"; Pw, rg = TK.wall_port(2); assert rg == R20
    a, b = V((XV, Pw.y, ZV[0])), V((XV, Pw.y, ZV[1])); q = H.Part(coll, M, "elbow", "14X-04-21630", F0); H.boss(q.add(), Pw, -EX, R20, 27.0, 11.0); H.boss(q.add(), a, -EZ, R20, 27.0, 11.0, jam=False)
    c = V((XV, Pw.y, Pw.z)); H.pipe(q.add(), H.polyline([Pw - EX * 0.0089, c, a - EZ * 0.0113], 0.0020, 6), 0.0112, 0.0055); out.append(q.done())
    out += [H.boss_ring(coll, M, F0, R20, Pw, -EX), H.boss_ring(coll, M, F0, R20, a, -EZ), valve28(coll, M)]
    o, Pe, ax = H.elbow(coll, M, F0, "02783-10210", b, EZ, -EX, 2, R14, w=45.0); out += [o, H.boss_ring(coll, M, F0, R14, b, EZ)]; Pu, ox = HP.drain_union()
    h, pts, rep = H.hose(coll, M, F0, "02766-002A5", "hoist_drain33", H.End(Pe, ax, L0=0.045), H.End(Pu, ox, 90, -EZ), 2, 0.550, ringpn="02896-61008", via=[V((0.738, 1.150, 0.680)), V((0.830, 1.205, 0.790))]); out += h
    # кронштейн 13: полка над трубой 83241, стойка за трубой 85451
    yt, zr, yb, rf, xl = 1.3120, 0.9589, 1.1228, 0.018, 0.9800; z0 = 1.1950; P = X.path2([(z0, yt), (zr, yt), (zr, yb)], rf, 8); S = P[-1][0]; s1 = z0 - zr - rf; s2 = s1 + rf * math.pi / 2
    sz, sy = (lambda z: z0 - z), (lambda y: S - (y - yb))
    c14 = E_ - D2 * ((1.0152 - E_.x) / -D2.x); e14 = V((-D2.y, D2.x, 0)); L14 = sorted([c14 - e14 * 0.0515, c14 + e14 * 0.0515], key=lambda p: p.y)
    t83 = (HP.T83241[5] - HP.T83241[4]).normalized(); c10 = HP.T83241[4] + t83 * ((1.1480 - HP.T83241[4].z) / t83.z); e10 = t83.cross(EY).normalized(); L10 = [c10 - e10 * 0.02735, c10 + e10 * 0.02735]
    poly = X.rpoly([(0, xl), (0, 1.0130), (sz(1.0610), 1.0270), (s1, 1.0290), (s2, 1.0325), (S, 1.0505), (S, 1.0095), (s2, xl), (s1, xl)], [0.0145, 0.0145, 0.02, 0.0, 0.0, 0.0195, 0.0195, 0.0, 0.0], 6)      # кромки — наложение на рис. 370 (полка сужается вперёд, стойка идёт вдоль наклона трубы)
    hs = [X.circ(sy(p.y), p.x, 0.0070, 24) for p in L14] + [X.circ(sz(p.z), p.x, 0.0060, 24) for p in L10] + [X.circ(sz(1.0430), 1.0080, 0.0160, 32)]
    bm = bmesh.new(); X.bent(bm, poly, hs, 0.009, P, lambda a_, b_, v: V((v, b_, a_)), r=0.0010); out.append(X.obj(coll, M, "bracket", "561-61-83382", F0, bm, "hyd_tube"))
    out.append(H.ubolt(coll, M, F0, "07283-38973", c14, D2, -EZ, 2 * R89, 0.1030, 0.012, 0.073)[0]); out.append(H.ubolt(coll, M, F0, "07283-34346", c10, t83, EY, 2 * HP.R42, 0.0547, 0.010, 0.046)[0])
    for p in L14:
        out += H.nut(coll, M, F0, "01597-01211", "01643-31232", 0.012, V((p.x, p.y, zr)), -EZ, 0.0032)
    for p in L10:
        out += H.nut(coll, M, F0, "01597-01009", "01643-31032", 0.010, V((p.x, yt, p.z)), EY, 0.0023, t=0.0080)
    return out


CATALOG_QTY = {F2: 48, F0: 70, F9: None}     # рис. 370: 30 деталей — в hd785_hyd_hoist_pipes, 20 — здесь, 20 ждут соседей (docs/measure/hyd_cooler_piping.md)


def build(coll, M):
    H.mats(M); return b362(coll, M) + b379(coll, M) + b370b(coll, M)
