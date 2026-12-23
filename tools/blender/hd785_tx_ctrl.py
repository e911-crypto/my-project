"""Наружное навесное КПП HD785-7: клапан управления (рис. 268, 269), клапан выбора основного потока (270), поддон (271), датчики (272), трубы (290).

Размеры и источники — docs/measure/tx_ctrl.md. Оси узла: u назад от стыка ГТР–КПП, v вверх, w влево; миллиметры (перевод — hd785_eng_lib: (u, v, w) → x, −w, v).
Каждая позиция каталога — отдельный объект «метка@номер@рисунок»; детали без своего номера — «(без номера) имя, номер сборки». Одинаковые детали
ссылаются на одну сетку: деталь строится один раз в местных осях (x, y, z) мм и ставится матрицей.
Отверстия корпуса и заднего корпуса, которых этот модуль не режет, собираются в HOLES (корпус режет hd785_tx_case).
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

import hd785_eng_lib as L
import hd785_fastener as FST
import hd785_frame as HF
import hd785_sdf as SD
from hd785_eng_lib import AL, CI, CU, PL, RB, ST, V, cyl, fcyl, fillet, flex, fsub, nrm, pipe, plate, rev, rot, rpoly, sdf, torus

X_, Y_, Z_ = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
F1, F2, F3, F4, F5, F6 = "F3300-008021", "F3300-008022", "F3300-008023", "F3300-008024", "F3300-008025", "F3300-008043"
HOLES = []                                          # (деталь, что, точка, ось внутрь, радиус, глубина, примечание)
BL = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
BOLT_R = {5: 2.75, 6: 3.3, 8: 4.5, 10: 5.5, 12: 6.6}


class U(L.K):
    """Построитель рисунка с общими сетками: ключ → сетка в местных осях, место — матрицей объекта."""
    MESH = {}

    def inst(s, tag, pn, key, build, o=(0, 0, 0), a=Z_, x=None, mat="steel", rho=ST):
        """build(bm) строит деталь в местных осях; a — куда смотрит местная z, x — местная x, o — начало."""
        ex, ey, ez = L.frame(a, x); name = "%s%s@%s@%s" % (s.pre, tag, pn, s.fig); q = U.MESH.get(key)
        try:
            ok = q is not None and q[0].name is not None
        except ReferenceError:
            ok = False
        if not ok:
            bm = bmesh.new(); r = build(bm); bm = r if isinstance(r, bmesh.types.BMesh) else bm; ob = HF._obj(s.c, s.M, name, bm, mat, rho, True); U.MESH[key] = q = (ob.data, ob["mass"])
        else:
            ob = bpy.data.objects.new(name, q[0]); s.c.objects.link(ob); ob["mass"] = q[1]
        R = BL @ np.stack([ex, ey, ez], 1) @ BL.T; p = BL @ V(o) / 1e3
        ob.matrix_world = Matrix([[*map(float, R[i]), float(p[i])] for i in range(3)] + [[0, 0, 0, 1]]); return ob

    def washer(s, pn, p, a, ro=None):
        _, d, t = L.parse(pn)
        s.inst("washer", pn, ("w", pn), lambda bm: FST.ring_washer(bm, L.mv((0, 0, 0)), L.dv(Z_), (d / 2 + 0.6) / 1e3, d / 1e3, t / 1e3, conv=HF._bl), p, a, None, "zinc"); return t

    def bolt(s, pn, p, a, w=None, spin=0.0, size=None):
        """p — плоскость под шайбой, a — наружу. Возвращает конец стержня."""
        kind, d, ln = size or L.parse(pn); a = nrm(a); p = V(p); t = 0.0
        for q in ([w] if isinstance(w, str) else (w or [])):
            t += s.washer(q, p + a * t, a)
        f = (lambda bm: L.sock_bolt(bm, V(0, 0, 0), Z_, d, ln)) if kind == "sock" else (lambda bm: FST.bolt(bm, L.mv((0, 0, 0)), L.dv(Z_), d / 1e3, ln / 1e3, conv=HF._bl))
        s.inst("bolt", pn, ("b", pn), f, p + a * t, a, rot(L.perp(a), a, spin), "zinc"); return p + a * (t - ln)

    def oring(s, pn, c, a, R, r, mat="rubber"):
        return s.inst("oring", pn, ("o", pn, round(R, 2), round(r, 2)), lambda bm: torus(bm, (0, 0, 0), Z_, R, r, 48, 10), c, a, None, mat, RB)

    def plug(s, pn, opn, p, a, d=16, ln=11.0, af=None, hx=None, tag="plug"):
        """Резьбовая пробка с буртом и шестигранником, кольцо под буртом в фаске гнезда: p — плоскость под буртом, a — наружу."""
        af = af or round(1.2 * d); hx = hx or 0.5 * d

        def b(bm):
            R = 0.72 * d + 1.5; FST.stud(bm, L.mv((0, 0, -ln)), L.dv(Z_), d / 1e3, (ln - 0.02) / 1e3, conv=HF._bl)
            rev(bm, (0, 0, 0), Z_, [(0, 0), (R - 0.4, 0), (R, 0.4), (R, 2.6), (R - 0.4, 3.0), (0, 3.0)], 40, False); FST.hex_body(bm, L.mv((0, 0, 3.02)), L.dv(Z_), af / 1.5e3, hx / 1e3, conv=HF._bl)
        s.inst(tag, pn, ("p", pn), b, p, a, None, "zinc")
        if opn:
            s.oring(opn, V(p) - nrm(a) * 1.05, a, d / 2 + 1.05, 0.95)


def hole(host, what, p, a, r, depth, note=""):
    HOLES.append((host, what, [round(float(q), 1) for q in p], [round(float(q), 3) for q in nrm(a)], r, depth, note))


def boolm(bm, other, op="DIFFERENCE"):
    """Булево замкнутых тел решателем MANIFOLD (доли секунды, всегда замкнутый итог); объём сверяется. other освобождается."""
    for q in (bm, other):
        bmesh.ops.recalc_face_normals(q, faces=q.faces[:])
        if L.vol(q) < 0:
            bmesh.ops.reverse_faces(q, faces=q.faces[:])
    v0, vo = L.vol(bm), L.vol(other); m = [bpy.data.meshes.new("bool") for _ in range(2)]; bm.to_mesh(m[0]); other.to_mesh(m[1]); other.free(); o = [bpy.data.objects.new("bool", q) for q in m]
    for q in o:
        bpy.context.scene.collection.objects.link(q)
    d = o[0].modifiers.new("b", "BOOLEAN"); d.operation, d.solver, d.object = op, "MANIFOLD", o[1]; new = bpy.data.meshes.new_from_object(o[0].evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new)
    for q in o:
        bpy.data.objects.remove(q, do_unlink=True)
    for q in m + [new]:
        bpy.data.meshes.remove(q)
    v1 = L.vol(bm); lo, hi = {"DIFFERENCE": (v0 - vo, v0), "UNION": (max(v0, vo), v0 + vo), "INTERSECT": (0.0, min(v0, vo))}[op]; e = 0.002 * v0 + 1.0
    if not lo - e <= v1 <= hi + e or len(bm.faces) < 4:
        raise RuntimeError("булево %s: %.0f, %.0f -> %.0f мм³" % (op, v0, vo, v1))
    return bm


def cut(bm, holes, seg=32):
    """Отверстия [(точка, ось внутрь, r, глубина)] по одному; резец — цельный цилиндр с заходом 1 мм наружу."""
    for i, h in enumerate(holes):
        p, a, r, d = V(h[0]), nrm(h[1]), h[2], h[3]; o = bmesh.new(); rev(o, p - a, a, [(0, 0), (r, 0), (r, d + 1.0), (0, d + 1.0)], seg, False, rot(L.perp(a), a, 3.7 + 1.3 * i)); boolm(bm, o)
    return bm


def no(name, pn):
    return "(без номера) %s, %s" % (name, pn)


def tap(d):
    return L.TAP[d] if d in L.TAP else d / 2 - 0.4


# ================================================================== седло и клапаны: места (план 9JB03557, 2,30 пкс/мм)
PX = lambda x, y, v=304.0: V(115.5 + (x - 633) / 2.3, v, (y - 848) / 2.3)
V0, V1 = 304.0, 350.0
_a20, _a30 = (math.sin(math.radians(20)), 0.0, -math.cos(math.radians(20))), (-0.5, 0.0, -math.cos(math.radians(30)))
VALVES = [("H", 654, 790.5, _a20, "75801"), ("L", 798.4, 842.6, _a20, "75701"), ("LU", 924, 888.5, _a20, "75500"), ("4", 1059.5, 937.5, _a20, "75701"),
          ("R", 1274.5, 921.5, (0, 0, -1), "75801"), ("3", 1542.5, 819.6, _a30, "75801"), ("2", 1744.9, 821.4, _a30, "75801"), ("1", 1868.4, 752, _a30, "75801")]
SEAT_B = dict(B1=(605, 687), B2=(556, 870), B3=(1050, 661), B4=(890, 1000), B5=(1150, 937), B7=(1397, 870), B8=(1567, 692), B9=(1622, 787), B10=(1911, 654), B11=(1911, 862), B12=(1636, 1014), B13=(1911, 1014))
B_LONG = (760, 1198)
PORTS = dict(P=(-16.0, -7.0, 5.0), T=(17.1, -7.0, 5.0), Dr=(38.7, -7.0, 5.0), A=(0.5, 6.7, 5.8), s=(24.5, 8.8, 2.6))
T20, RG = math.tan(math.radians(20)), 6.5
# каналы: (начало на грани, конец, v, r); начало — пробка или порт
GAL = dict(C1=((505, 1022), (868, 1022 - 363 * T20), 326.0, RG), C2=((540, 785), (1440, 1115), 337.0, RG), C4=((1960, 735), (1385, 1068.5), 337.0, RG), C5=((862, 1130), (690, 955), 326.0, RG),
           C6=((1573, 1048), (1573, 850), 337.0, RG), C7=((1935, 918), (1254, 918), 320.0, RG), C8=((1935, 970), (1505, 970), 320.0, RG), J=((1850, 1048), (1850, 968), 324.0, RG),
           K=((604, 1118), (604, 975), 333.0, 5.5), Lp=((1283, 1128), (1290, 950), 333.0, RG), C3=((1085, 705), (938, 894), 322.0, RG))
FIL_IN, FIL_OUT = (738, 1125), (768, 1050)


def _arc(cx, cy, R, a0, a1, n=7):
    return [(cx + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def seat_outline():
    """Контур седла, пкс плана → (u, w) мм; углы сглажены."""
    p = _arc(575, 640, 32, 180, 300) + [(612, 634), (695, 652), (735, 705), (750, 715), (770, 730), (800, 733), (890, 747), (920, 740), (960, 712), (1000, 675), (1016, 655)] + _arc(1050, 661, 32, 200, 330)
    p += [(1118, 716), (1118, 790), (1143, 813), (1222, 813), (1304, 787), (1415, 787), (1440, 760), (1457, 730), (1500, 698), (1540, 680), (1567, 664), (1594, 678), (1690, 680), (1712, 690), (1760, 700), (1790, 690),
          (1828, 616), (1880, 579), (1912, 570), (1937, 600), (1937, 688), (1975, 752), (1975, 768), (1937, 802), (1937, 1048), (1745, 1048), (1738, 1030), (1720, 1015), (1700, 1012), (1640, 1048), (1520, 1048), (1470, 1078),
          (1440, 1148), (1380, 1128), (1150, 1128), (1115, 1058), (1000, 1012), (820, 1181)] + _arc(760, 1198, 27, 10, 170)
    p += [(690, 1175), (575, 1132), (523, 1110), (483, 1000), (530, 870), (520, 825), (550, 740), (545, 690)]
    q = [(PX(x, y)[0], PX(x, y)[2]) for x, y in p]; r = [3.0] * len(q)
    for i, (x, y) in enumerate(p):
        if (x, y) in ((695, 652), (735, 705), (800, 733), (1000, 675), (1118, 716), (1143, 813), (1222, 813), (1304, 787), (1415, 787), (1500, 698), (1828, 616), (1937, 688), (1937, 802), (1640, 1048), (1520, 1048), (1470, 1078), (1000, 1012), (1115, 1058)):
            r[i] = 8.0
    return rpoly(q, r, 4)


def seat(k):
    """Седло клапанов 561-15-75131: плита 46 мм, приливы под болты, 11 сверлений, гнёзда колец, отверстия."""
    pn = "561-15-75131"; bm = bmesh.new(); plate(bm, (0, V0, 0), X_, Z_, Y_, seat_outline(), V1 - V0, (), 1.2)
    v0 = L.vol(bm)
    for pts in ([(893, 1100), (893, 1040), (920, 1000), (945, 985), (1010, 985), (1015, 1030), (900, 1140)], [(1100, 1040), (1130, 1066), (1170, 1072), (1190, 1112), (1213, 1140), (1100, 1140)]):   # карманы 16 мм под колбой фильтра (борт L.H.)
        if pts[0][0] == 1100:
            pts = [(1156, 1140), (1156, 1100), (1172, 1086), (1186, 1100), (1200, 1140)]
        o = bmesh.new(); q = [(PX(x, y)[0], PX(x, y)[2]) for x, y in pts]; plate(o, (0, V1 - 16, 0), X_, Z_, Y_, rpoly(q, 4.0, 4), 30.0, (), 0.0); boolm(bm, o)
    dn, hs = V(0, -1, 0), []
    cut(bm, [(PX(*q, V1), dn, 5.5, 47.0) for q in list(SEAT_B.values()) + [B_LONG]], 28)
    g1, g2, g3, g4, g5, g6 = [], [], [], [], [], []
    for n, x, y, a, t in VALVES:
        c, a, b = PX(x, y, V1), V(a), np.cross(Y_, V(a)); sg = -1.0 if n == "LU" else 1.0
        for i in (-27.5, 27.5):
            for j in (-19.0, 19.0):
                g1.append((c + a * i + b * j, dn, 2.5, 11.0))
        for q, (i, j, r) in PORTS.items():
            p = c + a * i + b * j * sg; z, zr = ((1.5, 5.3) if q == "s" else (1.9, 9.7)); g2.append((p, dn, zr, z))
            deep = {"P": 13.0, "A": 47.0 if n not in ("R", "LU") else (30.0 if n == "R" else 28.0), "s": 47.0 if n != "LU" else 8.0}.get(q, 47.0); (g3 if q in "PA" else g4).append((p, dn, r, deep))
    cut(bm, g2, 32); cut(bm, g1, 20); cut(bm, g4, 24); cut(bm, g3, 28)
    for n, (p, q, v, r) in GAL.items():                                     # сверления от грани (заход 25 мм снаружи не нужен: точка входа отодвигается)
        p, q = PX(*p, v), PX(*q, v); d = nrm(q - p); g5.append((n, p - d * 22.0, d, r, np.linalg.norm(q - p) + 22.0))
    for group in (("C2", "C7", "C8", "C5"), ("C1", "C4", "J", "Lp", "C3"), ("C6", "K")):
        cut(bm, [(p, d, r, ln) for n, p, d, r, ln in g5 if n in group], 28)
    cut(bm, [(PX(*FIL_IN, V1), dn, 14.4, 2.4), (PX(*FIL_OUT, V1), dn, 14.4, 2.4)], 36); cut(bm, [(PX(*FIL_IN, V1), dn, 10.0, 47.0), (PX(*FIL_OUT, V1), dn, 10.0, 25.0)], 32)
    cut(bm, [(PX(694, 1065, V1), dn, 4.25, 20.0), (PX(830, 1005, V1), dn, 4.25, 20.0), (PX(1378, 819, V1), dn, 4.25, 20.0)], 20)                       # болты головки фильтра, болт массы «p»
    up = V(0, 1, 0)
    cut(bm, [(PX(1858, 923, V0), up, 9.0, 17.0), (PX(1035, 755, V0), up, 9.0, 19.0), (PX(1524.5, 970, V0), up, 7.5, 17.0), (PX(1761, 973, V0), up, 7.5, 17.0)], 32)
    spots = {}                                                              # гнёзда пробок и штуцеров: цековка по грани отливки
    for n, pin in PLUGS.items():
        p, d = plug_place(n); spots[n] = (p, d); r = pin
        hs.append((p + d * 14.0, -d, r + 4.2, 14.0)); g6.append((p + d * 1.0, -d, r - 1.0, 15.0))
    cut(bm, hs, 32); cut(bm, g6, 28)
    k.ob("seat", pn, bm, "steel", CI); return spots


PLUGS = dict(C1=8.0, C2=8.0, C3=8.0, C4=8.0, C5=8.0, C6=8.0, C7=8.0, C8=8.0, C2b=8.0, K=9.0, Lp=9.0, J=9.0)
FACE = dict(C1=(507, 1021.3), C2=(541, 785.4), C3=(1078, 714), C4=(1957, 736.7), C5=(857, 1125), C6=(1573, 1041), C7=(1930, 918), C8=(1930, 970), C2b=(1437, 1113.6), K=(604, 1133), Lp=(1283, 1121), J=(1850, 1041))


def plug_place(n):
    """Плоскость под буртом пробки и ось наружу."""
    if n == "C2b":
        p, q, v, _ = GAL["C2"]; return PX(*FACE[n], v), nrm(PX(*q, v) - PX(*p, v))
    p, q, v, _ = GAL[n]; return PX(*FACE[n], v), nrm(PX(*p, v) - PX(*q, v))


# ================================================================== ECMV: местные оси (a — к соленоиду, b — к штуцеру P1, c — вверх), 9JB02932 / 9JB02933
def _u(*d, k=2.0):
    q = d[0]
    for e in d[1:]:
        q = SD.smin(q, e, k)
    return q


def bx(P, a0, a1, b0, b1, c0, c1, r=2.0):
    return SD.box(P, ((a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2), ((a1 - a0) / 2, (b1 - b0) / 2, (c1 - c0) / 2), r)


def sub(d, *cs):
    for c in cs:
        d = np.maximum(d, -c)
    return d


def fc(P, p, a, r, h0, h1, e=1.6):
    """Цилиндр со скруглёнными кромками e (поле) вдоль оси a от h0 до h1."""
    q = P - V(p); a = nrm(a); t = q @ a; d = np.stack([np.linalg.norm(q - t[:, None] * a, axis=1) - (r - e), np.abs(t - (h0 + h1) / 2) - ((h1 - h0) / 2 - e)], 1)
    return np.minimum(d.max(1), 0) + np.linalg.norm(np.maximum(d, 0), axis=1) - e


def cap_seg(P, p, q, r):
    return SD.capsule(P, V(p), V(q), r)


def _valve_common(P, d, cu, cl, p1b, ae, m5, hw=22.0):
    """Общие расточки ECMV: порты, верхняя (cu) и нижняя (cl) оси, канал P1, резьбы."""
    sg = 1.0 if p1b > 0 else -1.0; O = lambda a, b, c: V(a, b, c)
    h = [fcyl(P, O(-40, 0, cl), X_, 7.0, 7.0, 30.0), fcyl(P, O(-40, 0, cl), X_, 6.75, 29.0, 64.0), fcyl(P, O(23, 0, cl), X_, 9.0, 0.0, 40.0)]                                         # нижняя ось: пружина, золотник, гнездо клапана
    h += [fcyl(P, O(-19, 0, cl), X_, 11.5, 0.0, 8.7), fcyl(P, O(-4, 0, cl), X_, 11.5, 0.0, 10.2), fcyl(P, O(12.6, 0, cl), X_, 10.5, 0.0, 6.2)]
    h += [fcyl(P, O(0, 0, cu), X_, 9.3, -4.0, 45.0), fcyl(P, O(10.6, 0, cu), X_, 16.5 if cu > 65 else 13.0, 0.0, 8.0), fcyl(P, O(43.8, 0, cu), X_, 12.0, 0.0, 20.0)]
    for n, (i, j, r) in PORTS.items():
        if n == "s" and sg < 0:
            continue
        h.append(fcyl(P, O(i, j * sg, 0), Z_, r, -3.0, cl - 4.0 if n != "s" else cl - 2.0))
    h += [cap_seg(P, (3.0, 0, cl + 9.0), (14.0, 0, cu - 12.0), 4.6), cap_seg(P, (45.0, 0, cu - 9.0), (41.5, 0, cl + 7.0), 2.7)]
    h += [fcyl(P, O(0.7, p1b, 0), Z_, 5.6, 14.0, 130.0), cap_seg(P, (0.7, p1b, cl), (0.7, 6.0 * sg, cl), 3.0)]
    h += [fcyl(P, O(i, j, 0), Z_, 3.4, -3.0, 60.0) for i in (-27.5, 27.5) for j in (-19.0, 19.0)] + [fcyl(P, O(ae - 9.0, j, c), X_, 2.1, 0.0, 20.0) for j in (-16.0, 16.0) for c in m5]
    h += [fcyl(P, O(ae - 7.0, 15.5 * s, cl + 12.0 * s), X_, 1.65, 0.0, 20.0) for s in (-1, 1)]                                                                                       # винты соленоида M4
    h += [fcyl(P, O(i, j, 42.6), Z_, 6.0, 0.0, 70.0) for i in (-27.5, 27.5) for j in (-19.0, 19.0)]                                                               # колодцы головок M6
    return sub(d, *h)


def valve_field(P):
    """Корпус 561-15-75801 / 75701."""
    d = bx(P, -33.6, 52.0, -22.0, 23.0, 0, 44.7, 2.2)
    d = _u(d, *[fc(P, (i, j, 0), Z_, 6.4, 0, 42.6) for i in (-27.5, 27.5) for j in (-19.0, 19.0)], k=1.5)
    d = np.maximum(d, -P[:, 2])
    d = _u(d, fc(P, (0, 0, 22.4), X_, 13.7, -41.8, -20.0), fc(P, (0, 8.8, 36.8), X_, 8.4, -41.8, -20.0), k=2.5)
    e = _u(bx(P, -19.1, 52.0, -22.0, 22.0, 30.0, 89.2, 2.4), bx(P, -15.0, 34.3, -20.0, 20.0, 60.0, 90.8, 2.4), bx(P, -11.3, 23.5, -13.5, 22.4, 80.0, 94.5, 2.4), k=2.0)
    e = np.maximum(e, -19.1 - P[:, 0]); d = _u(d, e, fc(P, (0.7, 22.4, 0), Z_, 11.8, 6.0, 94.5), k=2.5); d = sub(d, fcyl(P, (28.0, 0, 93.0), Y_, 8.0, -40, 40))
    d = np.maximum(d, P[:, 0] - 52.0); d = np.maximum(d, -P[:, 2])
    d = _valve_common(P, d, 68.4, 22.4, 22.4, 52.0, (54.0, 82.4))
    return sub(d, fcyl(P, (-16.5, 0, 68.4), X_, 16.1, -10.0, 13.0), fcyl(P, (0, 8.8, 36.8), X_, 5.0, -50.0, -30.0))


def valve_lu_field(P):
    """Корпус 561-15-75500 (блокировка ГТР): ступени по 9JB02933."""
    d = bx(P, -33.7, 51.6, -22.0, 22.0, 0, 44.7, 2.2)
    d = _u(d, *[fc(P, (i, j, 0), Z_, 6.4, 0, 42.6) for i in (-27.5, 27.5) for j in (-19.0, 19.0)], k=1.5); d = np.maximum(d, -P[:, 2])
    d = _u(d, fc(P, (0, 0, 19.7), X_, 13.0, -39.5, -20.0), bx(P, -20.0, -8.0, -13.0, 13.0, 30.0, 48.0), fc(P, (1.6, -13.0, 0), Z_, 11.5, 6.0, 53.7), bx(P, -9.0, 20.0, -21.0, 21.0, 30.0, 56.8), bx(P, 15.0, 51.6, -21.5, 21.5, 30.0, 71.6), bx(P, 35.0, 51.6, -21.5, 21.5, 40.0, 79.7), k=2.0)
    d = np.maximum(d, P[:, 0] - 51.6); d = np.maximum(d, -P[:, 2])
    return _valve_common(P, d, 58.7, 19.7, -13.0, 51.6, (45.0, 72.6))


def _merge(bm, f):
    """Дописать в bm ещё одно тело."""
    o = bmesh.new(); r = f(o); o = r if isinstance(r, bmesh.types.BMesh) else o; me = bpy.data.meshes.new("t"); o.to_mesh(me); o.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm


def spring(bm, c, a, R, r, ln, n, seg=10):
    """Пружина сжатия: средний радиус R, проволока r, длина ln, рабочих витков n, концы поджаты и сошлифованы не показаны (ОЦЕНКА)."""
    u, v, a = L.frame(a); m = int(n * 28); P = []
    for i in range(m + 1):
        t = i / m; h = r + (ln - 2 * r) * np.clip((t * (n + 1.4) - 0.7) / n, 0, 1); w = 2 * math.pi * (n + 1.4) * t; P.append(V(c) + a * h + (u * math.cos(w) + v * math.sin(w)) * R)
    Q = [P[0]]
    for p in P[1:]:
        if np.linalg.norm(p - Q[-1]) > 0.2:
            Q.append(p)
    return pipe(bm, Q, r, 0.0, seg)


def connector(bm, o, ax, up, w=17.0, ln=26.0, h=14.6):
    """Разъём серии DT / SWP: корпус со скруглениями, направляющие, защёлка, кольцевая юбка и ввод провода; ax — от провода к гнезду, o — у ввода."""
    ax, up = nrm(ax), nrm(up); sd = np.cross(up, ax); f = lambda x, y, z: V(o) + ax * x + sd * y + up * z

    def box(x0, x1, y0, y1, z0, z1, r=1.2):
        plate(bm, f(x0, 0, 0), sd, up, ax, rpoly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], r, 3), x1 - x0, (), 0.5)
    box(0.0, 0.30 * ln, -w * 0.40, w * 0.40, -h * 0.40, h * 0.40, 2.0); box(0.30 * ln - 0.01, 0.62 * ln, -w / 2, w / 2, -h / 2, h / 2, 2.0); box(0.62 * ln + 0.0, ln, -w * 0.46, w * 0.46, -h * 0.46, h * 0.46, 2.0)
    box(0.36 * ln, 0.86 * ln, -w * 0.18, w * 0.18, h / 2 - 0.2, h / 2 + 3.2, 0.8)
    for s in (-1, 1):
        box(0.1 * ln, 0.95 * ln, s * w * 0.40 - 0.9, s * w * 0.40 + 0.9, h * 0.40, h / 2 + 1.0, 0.4)
    cyl(bm, f(-3.0, 0, 0), ax, 3.6, 3.2, 20)
    return bm


def solenoid(bm, h, R=17.9, a0=55.0):
    """Катушка соленоида: стакан со скруглённым дном, хвост, фланец с двумя ушками; ось местная x на высоте h."""
    rev(bm, (a0, 0, h), X_, [(9.2, 0.0), (R - 1.0, 0.0), (R, 1.0), (R, 38.5), (R - 3.5, 42.0), (8.0, 42.0), (8.0, 45.8), (7.0, 47.0), (0.0, 47.0), (0.0, 43.0), (6.2, 43.0), (6.2, 40.0), (9.2, 40.0)], 44)
    return bm


def ecmv(k, n, x, y, a, typ):
    """Клапан в сборе n на седле: корпус, внутренности, крышки, соленоид, разъёмы; позиции рис. 268 — по номерам."""
    lu = typ == "75500"; asm = "561-15-" + typ; o = PX(x, y, V1); a = nrm(a); up = V(0, 1, 0); b = np.cross(up, a); E = lambda i, j, c: o + a * i + b * j + up * c
    at = lambda tag, pn, key, f, mat="steel", rho=ST: k.inst(tag, pn, (key, lu), f, o, up, a, mat, rho); NN = lambda s: no(s, asm)
    cu, cl, ae, p1 = (58.7, 19.7, 51.6, -13.0) if lu else (68.4, 22.4, 52.0, 22.4)
    at("ecmv_%s" % n, asm, "body", lambda bm: sdf((-44, -28, -2), (54, 37, 97) if not lu else (54, 28, 82), 1.25, valve_lu_field if lu else valve_field), "steel", CI)
    # верхняя ось: крышка, клапан датчика расхода, контакт заполнения
    if not lu:
        def capf(bm):
            rev(bm, (0, 0, cu), X_, [(0, -22.0), (21.8, -22.0), (22.6, -21.2), (22.6, -19.2), (15.0, -19.2), (15.0, -16.2), (15.95, -16.2), (15.95, -4.5), (11.0, -4.5), (11.0, -14.0), (0, -14.0)], 48, False)
            FST.hex_body(bm, L.mv((-21.98, 0, cu)), L.dv(-X_), 16e-3, 9.4e-3, conv=HF._bl)
        at("cap", NN("Cap"), "cap", capf); k.oring(NN("O-Ring"), E(-17.7, 0, cu), a, 15.9, 0.95)
    at("flow_valve", NN("Flow Sensing Valve"), "flow", lambda bm: rev(bm, (0, 0, cu), X_, [(0, -3.4 if not lu else -3.0), (4.2, -3.0 if not lu else -2.8), (4.2, 1.0), (9.2, 1.4), (9.2, 7.0), (4.0, 7.6), (4.0, 19.5), (9.2, 20.0), (9.2, 43.0), (3.0, 43.0), (3.0, 32.0), (0, 30.5)], 40, False))
    at("fill_switch", NN("Fill Switch"), "fill", lambda bm: rev(bm, (0, 0, cu), X_, [(0, 33.0), (2.6, 34.5), (2.6, 45.6), (6.0, 46.0), (6.0, 47.6), (3.4, 48.0), (3.4, ae - 0.1), (0, ae - 0.1)], 32, False), "bronze", CU)
    at("switch_spring", NN("Spring"), "fsp", lambda bm: spring(bm, (43.9, 0, cu), X_, 8.2, 0.8, 7.4, 3), "zinc")
    # нижняя ось: пружина, золотник регулятора давления, седло с шариком
    at("spring", NN("Spring"), "sp", lambda bm: spring(bm, (-32.6, 0, cl), X_, 5.5, 0.9, 23.5, 7), "zinc")
    at("spool", NN("Pressure Control Valve"), "spool", lambda bm: rev(bm, (0, 0, cl), X_, [(0, -9.0), (6.6, -9.0), (6.6, -4.5), (4.0, -3.6), (4.0, 6.4), (6.6, 7.2), (6.6, 12.8), (5.0, 13.4), (5.0, 18.0), (6.6, 18.6), (6.6, 22.6), (4.0, 22.6), (4.0, 12.5), (0, 10.5)], 36, False))
    at("sleeve", NN("Valve Seat"), "sleeve", lambda bm: rev(bm, (0, 0, cl), X_, [(1.2, 23.4), (8.9, 23.4), (8.9, 25.0), (7.4, 25.0), (7.4, 27.0), (8.9, 27.0), (8.9, ae - 6.0), (4.6, ae - 6.0), (4.6, 38.0), (2.0, 36.0), (1.2, 34.0)], 36), "zinc")
    k.oring(NN("O-Ring"), E(26.0, 0, cl), a, 8.1, 0.75)
    at("ball", NN("Ball"), "ball", lambda bm: rev(bm, (40.0, 0, cl), X_, [(3.0 * math.sin(math.pi * i / 12), -3.0 * math.cos(math.pi * i / 12)) if 0 < i < 12 else (0, -3.0 if i == 0 else 3.0) for i in range(13)], 24, False), "chrome")
    # соленоид
    def flange(bm):
        q = rpoly([(-12.5, -19.0), (4.0, -19.0), (12.5, -12.0), (19.5, 5.0), (19.5, 16.0), (12.5, 19.0), (-4.0, 19.0), (-12.5, 12.0), (-19.5, -5.0), (-19.5, -16.0)], 3.0, 3)
        plate(bm, (ae + 0.02, 0, cl), Y_, Z_, X_, q, 3.3, [(15.5, 12.0, 2.3), (-15.5, -12.0, 2.3), (0, 0, 8.6)], 0.4)
    at("solenoid_flange", NN("Plate"), "sfl", flange, "zinc"); at("solenoid", NN("Solenoid Case"), "sol", lambda bm: solenoid(bm, cl, a0=ae + 3.4), "black")
    at("coil", NN("Coil"), "coil", lambda bm: rev(bm, (ae + 6.0, 0, cl), X_, [(9.6, 0), (14.6, 0), (14.6, 31.0), (9.6, 31.0)], 36), "bronze", CU)
    at("plunger", NN("Plunger"), "plg", lambda bm: rev(bm, (0, 0, cl), X_, [(0, 43.2), (1.8, 43.2), (1.8, ae + 22.0), (5.8, ae + 22.2), (5.8, ae + 43.0), (0, ae + 43.0)], 28, False), "zinc")
    at("solenoid_guide", NN("Guide"), "sgd", lambda bm: rev(bm, (0, 0, cl), X_, [(2.1, ae - 5.8), (8.4, ae - 5.8), (8.4, ae + 20.0), (6.1, ae + 20.0), (6.1, ae + 21.0), (2.1, ae + 21.0)], 32), "zinc")
    k.oring(NN("O-Ring"), E(ae - 1.2, 0, cl), a, 9.05, 0.6)
    for s in (-1, 1):
        k.bolt(NN("Screw M4"), E(ae + 3.35, 15.5 * s, cl + 12.0 * s), a, size=("sock", 4, 10))
    # крышка датчика заполнения, кронштейн разъёмов, болты
    c0, c1, m5 = (37.6, 79.7, (45.0, 72.6)) if lu else (47.4, 89.4, (54.0, 82.4))

    def cover(bm):
        plate(bm, (ae + 0.02, 0, 0), Y_, Z_, X_, rpoly([(-21.5, c0), (21.5, c0), (21.5, c1), (-21.5, c1)], 3.0, 4), 2.6, [(j, c, 2.7) for j in (-16.0, 16.0) for c in m5] + [(0, cu, 3.5)], 0.5)
    at("switch_cover", NN("Cover"), "cov", cover, "zinc")
    at("switch_holder", NN("Holder"), "hold", lambda bm: rev(bm, (0, 0, cu), X_, [(0, ae + 2.65), (11.0, ae + 2.65), (11.0, ae + 5.0), (9.5, ae + 6.0), (8.0, ae + 32.3), (3.2, ae + 32.3), (0, ae + 32.0)], 32, False), "black", PL)
    bw = (-20.8, 20.8) if not lu else (-20.8, 20.8); ct = 95.0 if not lu else 83.4

    def bracket(bm):
        s = L.strip(bm, [(m5[1] - 6.0, 0.0), (ct, 0.0), (ct, 24.0)], [2.5], 41.6, 1.9, (ae + 2.64, 0, 0), Z_, X_, Y_, [(6.0, 16.0, 2.7), (6.0, -16.0, 2.7)], (3.0, 3.0))
        return None
    pb = {"75500": "425-15-35330"}.get(typ, "714-23-15690"); at("bracket", pb, "brk", bracket, "zinc")
    for j in (-16.0, 16.0):
        for i, c in enumerate(m5):
            k.bolt("01252-90510", E(ae + (4.55 if i else 2.64), j, c), a)
    # разъёмы и провода
    js = (-13.0,) if lu else (16.7, -13.0); cc = ct + (1.9 + 7.4 if not lu else 1.95 + 7.4)
    for j in js:
        at("connector", NN("Connector"), "con%d" % round(j), lambda bm, j=j: connector(bm, (ae + 12.0, j, cc), X_, Z_, 16.4, 32.0, 14.4), "black", PL)
    ls = [((ae + 32.0, 0, cu), (ae + 9.2, js[0], cc))] + ([((ae + 34.0, 9.0, cl + 13.5), (ae + 9.2, -13.0, cc))] if not lu else [])
    for i, (p, q) in enumerate(ls):
        def wire(bm, p=p, q=q, i=i):
            p, q = V(p), V(q)
            G = [p, p + X_ * 9.0, V(ae + 50.0, p[1] * 0.6 + (8 if i == 0 else 24.0), (cu + cl) / 2 + (18 if i == 0 else 6)), V(ae + 38.0, q[1] * 1.0 + (6 if q[1] > 0 else -6), cu + 14.0), V(ae + 5.6, q[1] * 1.0 + (7 if q[1] > 0 else -5), cu + 24.0 if not lu else cu + 14.0), q - X_ * 2.0, q]
            return pipe(bm, flex(fillet(G, 6.0), (), 9.0, 1.5, 4.0, 3.0), 2.0, 0.0, 12)
        at("wire", NN("Wire"), "wire%d" % i, wire, "black", PL)
    # штуцер P1 с кольцом, таблички, хомут, болты к седлу
    top = 94.5 if not lu else 53.7; pc = E(0.7, p1, top)
    k.plug("708-8E-16150", "17M-15-45960", pc, up, 12, 11.0, 17, 7.2, "plug_p1")
    if not lu:
        k.inst("plug", NN("Plug"), ("hexsock",), lambda bm: rev(bm, (0, 0, 0), Z_, [(0, -9.0), (4.6, -9.0), (4.9, -8.0), (4.9, 0), (2.9, 0), (2.9, -4.5), (0, -4.5)], 24, False), E(-41.4, 8.8, 36.8), -a, None, "zinc")
    pl = lambda pn, c, w, h, nr, ux: k.inst("name_plate", pn, ("np", pn), lambda bm: plate(bm, (0, 0, 0), X_, Y_, Z_, rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 1.5, 3), 0.5, (), 0.1), c, nr, ux, "steel_light", AL)
    if typ in ("75801", "75701"):
        pl("700-11-31940", E(4.0, -22.0, 60.0), 34.0, 12.0, -b, a)
    if typ == "75801":
        pl("712-93-41940", E(5.0, 0.0, 94.5), 20.0, 10.0, up, a)
    if lu:
        pl("712-93-41940", E(1.0, 22.0, 9.0), 20.0, 10.0, b, a)
    if not lu:                                                              # хомут 7 / 14 — стягивает провода у держателя
        pnb = "08034-20414" if typ == "75801" else "08034-00310"
        k.inst("band", pnb, ("band", pnb), lambda bm: rev(bm, (0, 0, 0), X_, [(9.0, -1.2), (10.1, -1.2), (10.1, 1.2), (9.0, 1.2)], 32), E(ae + 22.0, 0, cu), up, a, "black", PL)
    for i in (-27.5, 27.5):
        for j in (-19.0, 19.0):
            KF2.bolt("01252-70650", E(i, j, 42.6), up)
    sg = -1.0 if lu else 1.0
    for q, (i, j, r) in PORTS.items():
        KF2.oring(*(("07000-71007", E(i, j * sg, -0.75), up, 4.25, 0.95) if q == "s" else ("07000-72015", E(i, j * sg, -0.95), up, 8.35, 1.2)))


KF2 = None                                          # построитель рис. 269: болты и кольца под клапанами относятся к нему


def build_valves(coll, M, only=None):
    global KF2
    k1, k2 = U(coll, M, F1), U(coll, M, F2); KF2 = k2
    if not only:
        seat(k2)
    for q in VALVES:
        if not only or q[0] in only:
            ecmv(k1, *q)
    return k1, k2
