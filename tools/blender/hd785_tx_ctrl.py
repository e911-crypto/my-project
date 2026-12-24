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
from mathutils.bvhtree import BVHTree

import hd785_eng_lib as L
import hd785_fastener as FST
import hd785_frame as HF
import hd785_sdf as SD
import hd785_tx_dims as TD
import hd785_tx_pose as TXP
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

    def plug(s, pn, opn, p, a, d=16, ln=11.0, af=None, hx=None, tag="plug", R=None, sock=False, fl=3.0, rr=0.95):
        """Резьбовая пробка с буртом, кольцо под буртом в фаске гнезда: p — плоскость под буртом, a — наружу; sock — круглая головка с внутренним шестигранником."""
        af = af or round(1.2 * d); hx = hx or 0.5 * d; R = R or 0.72 * d + 1.5

        def b(bm):
            FST.stud(bm, L.mv((0, 0, -ln)), L.dv(Z_), d / 1e3, (ln - 0.02) / 1e3, conv=HF._bl)
            if not sock:
                rev(bm, (0, 0, 0), Z_, [(0, 0), (R - 0.4, 0), (R, 0.4), (R, fl - 0.4), (R - 0.4, fl), (0, fl)], 40, False); FST.hex_body(bm, L.mv((0, 0, fl + 0.02)), L.dv(Z_), af / 1.5e3, hx / 1e3, conv=HF._bl); return
            o = bmesh.new(); r2 = R - 2.4; rev(o, (0, 0, 0), Z_, [(0, 0), (R - 0.4, 0), (R, 0.4), (R, fl - 0.4), (R - 0.4, fl), (r2, fl), (r2, fl + hx - 0.8), (r2 - 0.8, fl + hx), (0, fl + hx)], 40, False)
            c = bmesh.new(); L.cyl(c, V(0, 0, fl + hx - 0.62 * d * 0.7), Z_, af / math.sqrt(3), 0.62 * d * 0.7 + 1.0, 6); boolm(o, c); me = bpy.data.meshes.new("t"); o.to_mesh(me); o.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        s.inst(tag, pn, ("p", pn), b, p, a, None, "zinc")
        if opn:
            s.oring(opn, V(p) - nrm(a) * (rr + 0.1), a, d / 2 + rr + 0.1, rr)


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
        hs.append((p + d * 14.0, -d, r + 4.2, 14.0)); g6.append((p + d * 1.0, -d, r - 0.75, 15.0)); g6.append((p + d * 0.5, -d, r + 2.05, 2.55))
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
    h = [fcyl(P, O(-40, 0, cl), X_, 7.0, 7.0, 30.0), fcyl(P, O(-40, 0, cl), X_, 6.75, 29.0, 64.0), fcyl(P, O(23, 0, cl), X_, 9.0, 0.0, 40.0)]          # нижняя ось: пружина, золотник, гнездо клапана
    h += [fcyl(P, O(-19, 0, cl), X_, 11.5, 0.0, 8.7), fcyl(P, O(-4, 0, cl), X_, 11.5, 0.0, 10.2), fcyl(P, O(12.6, 0, cl), X_, 10.5, 0.0, 6.2)]
    lu = cu < 65.0
    h += [fcyl(P, O(24.6, 0, cu), X_, 6.6, 0.0, 14.0), fcyl(P, O(21.5, 0, cu), X_, 9.0, 0.0, 6.3), fcyl(P, O(37.7, 0, cu), X_, 12.1, 0.0, 20.0)] if lu else [
        fcyl(P, O(0, 0, cu), X_, 9.3, -4.0, 45.0), fcyl(P, O(10.6, 0, cu), X_, 16.5, 0.0, 8.0), fcyl(P, O(43.8, 0, cu), X_, 12.0, 0.0, 20.0), fcyl(P, O(-19.3, 0, cu), X_, 16.95, -9.0, 3.2)]
    h += [fcyl(P, O(ae - 2.0, 0, cl), X_, 9.75, 0.0, 9.0), fcyl(P, O(0.7, p1b, 53.7 if lu else 94.5), Z_, 8.1, -2.1, 9.0)]
    for n, (i, j, r) in PORTS.items():
        if n == "s" and sg < 0:
            continue
        h.append(fcyl(P, O(i, j * sg, 0), Z_, r, -3.0, cl - 4.0 if n != "s" else cl - 2.0))
    h += [cap_seg(P, (3.0, 0, cl + 9.0), (14.0, 0, cu - 12.0) if not lu else (24.0, 0, cu - 6.0), 4.6), cap_seg(P, (46.0, 0, cu - 9.0), (43.0, 0, cl + 7.0), 2.7)]
    h += [fcyl(P, O(0.7, p1b, 0), Z_, 5.6, 14.0, 130.0), cap_seg(P, (0.7, p1b, cl), (0.7, 6.0 * sg, cl), 3.0)]
    h += [fcyl(P, O(i, j, 0), Z_, 3.4, -3.0, 60.0) for i in (-27.5, 27.5) for j in (-19.0, 19.0)] + [fcyl(P, O(ae - 9.0, j, c), X_, 2.1, 0.0, 20.0) for j in (-16.0, 16.0) for c in m5]
    h += [fcyl(P, O(ae - 9.0, 19.2 * i, cl + 8.7 * j), X_, 1.65, 0.0, 20.0) for i in (-1, 1) for j in (-1, 1)]                                                                                       # винты соленоида M4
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
    d = _u(d, fc(P, (0, 0, 19.7), X_, 13.0, -39.5, -20.0), bx(P, -20.0, -8.0, -13.0, 13.0, 30.0, 48.0), fc(P, (0.7, -11.0, 0), Z_, 10.6, 6.0, 53.7), bx(P, -9.0, 14.0, -12.0, 21.0, 30.0, 53.7), bx(P, 12.6, 22.0, -21.0, 21.0, 30.0, 56.8), bx(P, 17.0, 51.6, -21.5, 21.5, 30.0, 71.6), bx(P, 35.0, 51.6, -21.5, 21.5, 40.0, 79.7), k=2.0)
    d = np.maximum(d, P[:, 0] - 51.6); d = np.maximum(d, -P[:, 2])
    return _valve_common(P, d, 58.7, 19.7, -11.0, 51.6, (45.0, 72.6))


def spline(G, step=2.0):
    """Плавная кривая Катмулла — Рома (центростремительная) через точки G: исходная линия провода, дальше — flex."""
    G = [V(g) for g in G]; G = [2 * G[0] - G[1]] + G + [2 * G[-1] - G[-2]]; out = []
    for a, b, c, d in zip(G, G[1:], G[2:], G[3:]):
        t0 = 0.0; t1 = t0 + np.linalg.norm(b - a) ** 0.5; t2 = t1 + np.linalg.norm(c - b) ** 0.5; t3 = t2 + np.linalg.norm(d - c) ** 0.5; n = max(3, int(np.linalg.norm(c - b) / step))
        for i in range(n):
            t = t1 + (t2 - t1) * i / n; A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    return out + [G[-2]]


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


def connector(bm, o, ax, up, w=17.0, ln=44.0, h=13.2):
    """Разъём серии DT / SWP: корпус со скруглениями, направляющие, защёлка, кольцевая юбка и ввод провода; ax — от провода к гнезду, o — у ввода."""
    ax, up = nrm(ax), nrm(up); sd = np.cross(up, ax); f = lambda x, y, z: V(o) + ax * x + sd * y + up * z

    def box(x0, x1, y0, y1, z0, z1, r=1.2):
        plate(bm, f(x0, 0, 0), sd, up, ax, rpoly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], r, 3), x1 - x0, (), 0.5)
    box(0.0, 0.13 * ln, -w / 2, w / 2, -h / 2, h / 2, 2.0); box(0.13 * ln - 0.01, 0.56 * ln, -w * 0.44, w * 0.44, -h * 0.45, h * 0.45, 2.0); box(0.56 * ln - 0.02, ln, -w / 2, w / 2, -h / 2, h / 2, 2.0)
    box(0.72 * ln, 1.03 * ln, -w * 0.30, w * 0.30, h / 2 - 0.2, h / 2 + 3.4, 0.9)
    for s in (-1, 1):
        box(0.16 * ln, 0.52 * ln, s * w * 0.44 - 0.8, s * w * 0.44 + 0.8, -h * 0.12, h * 0.12, 0.3)
    cyl(bm, f(-3.0, 0, 0), ax, 3.6, 3.2, 20)
    return bm


def solenoid(bm, h, R=17.9, a0=55.0):
    """Катушка соленоида: стакан со скруглённым дном, хвост, фланец с двумя ушками; ось местная x на высоте h."""
    rev(bm, (a0, 0, h), X_, [(9.2, 0.0), (R - 2.3, 0.0), (R - 1.5, 0.8), (R - 1.5, 9.6), (R, 10.5), (R, 38.5), (R - 3.5, 42.0), (8.0, 42.0), (8.0, 45.8), (7.0, 47.0), (0.0, 47.0), (0.0, 43.0), (6.2, 43.0), (6.2, 40.4), (14.8, 40.4), (14.8, 2.0), (9.2, 2.0)], 44)
    return bm


def ecmv(k, n, x, y, a, typ):
    """Клапан в сборе n на седле: корпус, внутренности, крышки, соленоид, разъёмы; позиции рис. 268 — по номерам."""
    lu = typ == "75500"; asm = "561-15-" + typ; o = PX(x, y, V1); a = nrm(a); up = V(0, 1, 0); b = np.cross(up, a); E = lambda i, j, c: o + a * i + b * j + up * c
    at = lambda tag, pn, key, f, mat="steel", rho=ST: k.inst(tag, pn, (key, lu), f, o, up, a, mat, rho); NN = lambda s: no(s, asm)
    cu, cl, ae, p1 = (58.7, 19.7, 51.6, -11.0) if lu else (68.4, 22.4, 52.0, 22.4)
    at("ecmv_%s" % n, asm, "body", lambda bm: sdf((-44, -28, -2), (54, 37, 97) if not lu else (54, 28, 82), 1.25, valve_lu_field if lu else valve_field), "steel", CI)
    # верхняя ось: крышка, клапан датчика расхода, контакт заполнения
    if not lu:
        def capf(bm):
            rev(bm, (0, 0, cu), X_, [(0, -22.0), (21.8, -22.0), (22.6, -21.2), (22.6, -19.2), (15.0, -19.2), (15.0, -16.2), (15.95, -16.2), (15.95, -4.5), (11.0, -4.5), (11.0, -14.0), (0, -14.0)], 48, False)
            FST.hex_body(bm, L.mv((-21.98, 0, cu)), L.dv(-X_), 16e-3, 9.4e-3, conv=HF._bl)
        at("cap", NN("Cap"), "cap", capf); k.oring(NN("O-Ring"), E(-17.7, 0, cu), a, 15.9, 0.95)
        at("flow_valve", NN("Flow Sensing Valve"), "flow", lambda bm: rev(bm, (0, 0, cu), X_, [(0, -3.4), (4.2, -3.0), (4.2, 1.0), (9.2, 1.4), (9.2, 7.0), (4.0, 7.6), (4.0, 19.5), (9.2, 20.0), (9.2, 43.0), (3.0, 43.0), (3.0, 32.0), (0, 30.5)], 40, False))
        at("fill_switch", NN("Fill Switch"), "fill", lambda bm: rev(bm, (0, 0, cu), X_, [(0, 33.0), (2.6, 34.5), (2.6, 45.6), (6.0, 46.0), (6.0, 47.6), (3.4, 48.0), (3.4, ae - 0.1), (0, ae - 0.1)], 32, False), "bronze", CU)
        at("switch_spring", NN("Spring"), "fsp", lambda bm: spring(bm, (43.9, 0, cu), X_, 8.2, 0.8, 7.4, 3), "zinc")
    else:
        at("bushing", NN("Bushing"), "bush", lambda bm: rev(bm, (0, 0, cu), X_, [(0, 24.8), (6.5, 24.8), (6.5, 38.2), (11.9, 38.2), (11.9, 41.5), (8.0, 41.5), (8.0, ae - 0.1), (4.2, ae - 0.1), (4.2, 33.0), (0, 31.5)], 40, False), "zinc")
    # нижняя ось: пружина, золотник регулятора давления, седло с шариком
    at("spring", NN("Spring"), "sp", lambda bm: spring(bm, (-32.6, 0, cl), X_, 5.5, 0.9, 23.5, 7), "zinc")
    at("spool", NN("Pressure Control Valve"), "spool", lambda bm: rev(bm, (0, 0, cl), X_, [(0, -9.0), (6.6, -9.0), (6.6, -4.5), (4.0, -3.6), (4.0, 6.4), (6.6, 7.2), (6.6, 12.8), (5.0, 13.4), (5.0, 18.0), (6.6, 18.6), (6.6, 22.6), (4.0, 22.6), (4.0, 12.5), (0, 10.5)], 36, False))
    at("sleeve", NN("Valve Seat"), "sleeve", lambda bm: rev(bm, (0, 0, cl), X_, [(1.2, 23.4), (8.9, 23.4), (8.9, 25.0), (7.4, 25.0), (7.4, 27.0), (8.9, 27.0), (8.9, ae - 6.0), (4.6, ae - 6.0), (4.6, 38.0), (2.0, 36.0), (1.2, 34.0)], 36), "zinc")
    k.oring(NN("O-Ring"), E(26.0, 0, cl), a, 8.1, 0.75)
    at("ball", NN("Ball"), "ball", lambda bm: rev(bm, (40.0, 0, cl), X_, [(3.0 * math.sin(math.pi * i / 12), -3.0 * math.cos(math.pi * i / 12)) if 0 < i < 12 else (0, -3.0 if i == 0 else 3.0) for i in range(13)], 24, False), "chrome")
    # соленоид
    def flange(bm):
        q = rpoly([(-24.4, -14.2), (24.4, -14.2), (24.4, 14.2), (-24.4, 14.2)], 4.0, 4); hs = [(19.2 * i, 8.7 * j, 2.2) for i in (-1, 1) for j in (-1, 1)]
        plate(bm, (ae + 0.02, 0, cl), Y_, Z_, X_, q, 3.3, hs + [(0, 0, 8.7)], 0.4)
        for i in (-1, 1):
            for j in (-1, 1):
                rev(bm, (ae + 3.2, 19.2 * i, cl + 8.7 * j), X_, [(2.2, 0), (4.4, 0), (4.4, 6.8), (3.6, 7.6), (2.2, 7.6)], 28) if abs(i) else None
    at("solenoid_flange", NN("Plate"), "sfl", flange, "zinc"); at("solenoid", NN("Solenoid Case"), "sol", lambda bm: solenoid(bm, cl, a0=ae + 3.4), "black")
    at("coil", NN("Coil"), "coil", lambda bm: rev(bm, (ae + 6.0, 0, cl), X_, [(9.6, 0), (14.6, 0), (14.6, 31.0), (9.6, 31.0)], 36), "bronze", CU)
    at("plunger", NN("Plunger"), "plg", lambda bm: rev(bm, (0, 0, cl), X_, [(0, 43.2), (1.8, 43.2), (1.8, ae + 22.0), (5.8, ae + 22.2), (5.8, ae + 43.0), (0, ae + 43.0)], 28, False), "zinc")
    at("solenoid_guide", NN("Guide"), "sgd", lambda bm: rev(bm, (0, 0, cl), X_, [(2.1, ae - 5.8), (8.4, ae - 5.8), (8.4, ae + 20.0), (6.1, ae + 20.0), (6.1, ae + 21.0), (2.1, ae + 21.0)], 32), "zinc")
    k.oring(NN("O-Ring"), E(ae - 1.2, 0, cl), a, 9.05, 0.6)
    for i in (-1, 1):
        for j in (-1, 1):
            k.bolt(NN("Screw M4"), E(ae + 10.82, 19.2 * i, cl + 8.7 * j), a, size=("sock", 4, 18))
    # крышка датчика заполнения, кронштейн разъёмов, болты
    c0, c1, m5 = (37.6, 79.7, (45.0, 72.6)) if lu else (47.4, 89.4, (54.0, 82.4))

    def cover(bm):
        plate(bm, (ae + 0.02, 0, 0), Y_, Z_, X_, rpoly([(-21.5, c0), (21.5, c0), (21.5, c1), (-21.5, c1)], 3.0, 4), 2.6, [(j, c, 2.7) for j in (-16.0, 16.0) for c in m5] + ([] if lu else [(0, cu, 3.5)]), 0.5)
    at("switch_cover", NN("Cover"), "cov", cover, "zinc")
    if not lu:
        at("switch_holder", NN("Holder"), "hold", lambda bm: rev(bm, (0, 0, cu), X_, [(0, ae + 2.65), (9.6, ae + 2.65), (9.4, ae + 6.0), (8.0, ae + 32.3), (3.2, ae + 32.3), (0, ae + 32.0)], 36, False), "black", PL)
    bw = (-20.8, 20.8) if not lu else (-20.8, 20.8); ct = 95.0 if not lu else 83.4

    def bracket(bm):                                                        # уголок: вырез под держатель датчика, гиб R 2,5
        h0 = m5[1] - 5.6; nt = [] if lu else [(0.0, 10.4), (3.4, 9.0), (4.6, 5.0), (5.0, 0.0), (4.6, -5.0), (3.4, -9.0), (0.0, -10.4)]
        L.strip(bm, [(h0, 0.0), (ct, 0.0), (ct, 24.0)], [2.5], 41.6, 1.9, (ae + 2.64, 0, 0), Z_, X_, Y_, [(5.6, 16.0, 2.7), (5.6, -16.0, 2.7)], outline=lambda S: [(0.0, -20.8), (S - 3, -20.8), (S, -17.8), (S, 17.8), (S - 3, 20.8), (0.0, 20.8)] + nt)
    pb = {"75500": "425-15-35330"}.get(typ, "714-23-15690"); at("bracket", pb, "brk", bracket, "zinc")
    for j in (-16.0, 16.0):
        for i, c in enumerate(m5):
            k.bolt("01252-90510", E(ae + (4.55 if i else 2.64), j, c), a)
    # разъёмы и провода
    js = (-13.0,) if lu else (16.7, -13.0); cc = ct + 1.9 + 6.62
    for j in js:
        at("connector", NN("Connector"), "con%d" % round(j), lambda bm, j=j: connector(bm, (ae + 6.0, j, cc), X_, Z_), "black", PL)
    if lu:                                                                  # провода по видам сбоку и сверху 9JB02932 / 9JB02933: петля, проход между разъёмами, петля к вводу
        ls = [[(102.0, 0, cl), (112.0, 0.5, cl + 1.0), (121.0, 5.0, cl + 20.0), (113.0, 9.0, cl + 47.0), (97.0, 11.0, cc - 3.0), (78.0, 12.0, cc + 1.0), (56.0, 10.0, cc + 2.0), (46.0, 0.0, cc + 1.5), (45.0, -9.5, cc + 1.0), (49.0, -13.0, cc), (54.8, -13.0, cc)]]
    else:
        ls = [[(84.2, 0, cu), (98.0, 0, cu), (106.5, 1.0, cu + 8.0), (106.0, 2.2, cu + 19.0), (95.0, 3.0, cc - 5.5), (78.0, 3.4, cc - 2.0), (60.0, 5.0, cc), (49.0, 6.5, cc + 1.0), (45.0, 11.5, cc + 1.0), (49.0, 16.7, cc), (55.2, 16.7, cc)],
              [(102.4, 0, cl), (113.0, 0, cl + 2.0), (125.0, -0.5, cl + 23.0), (118.0, -2.0, cl + 55.0), (107.0, -2.6, cc - 13.0), (94.0, -2.6, cc - 5.0), (77.0, -2.4, cc - 2.0), (60.0, -2.8, cc), (49.0, -4.0, cc + 1.0), (45.0, -8.5, cc + 1.0), (49.0, -13.0, cc), (55.2, -13.0, cc)]]
    for i, G in enumerate(ls):
        at("wire", NN("Wire"), "wire%d" % i, lambda bm, G=G: pipe(bm, L.flex(spline(G, 1.5), (), 5.0, 1.5, 4.0, 3.0), 1.95, 0.0, 12), "black", PL)
    # штуцер P1 с кольцом, таблички, хомут, болты к седлу
    top = 94.5 if not lu else 53.7; pc = E(0.7, p1, top)
    k.plug("708-8E-16150", "17M-15-45960", pc, up, 12, 11.0, 17, 4.5, "plug_p1")
    if not lu:
        k.inst("plug", NN("Plug"), ("hexsock",), lambda bm: rev(bm, (0, 0, 0), Z_, [(0, -9.0), (4.6, -9.0), (4.9, -8.0), (4.9, 0), (2.9, 0), (2.9, -4.5), (0, -4.5)], 24, False), E(-41.4, 8.8, 36.8), -a, None, "zinc")
    pl = lambda pn, c, w, h, nr, ux: k.inst("name_plate", pn, ("np", pn), lambda bm: plate(bm, (0, 0, 0), X_, Y_, Z_, rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 1.5, 3), 0.5, (), 0.1), c, nr, ux, "steel_light", AL)
    if typ in ("75801", "75701"):
        pl("700-11-31940", E(-0.5, -22.0, 8.0), 38.0, 12.0, -b, a)
    if typ == "75801":
        pl("712-93-41940", E(5.0, 0.0, 94.5), 20.0, 10.0, up, a)
    if lu:
        pl("712-93-41940", E(-4.0, -22.0, 8.5), 20.0, 10.0, -b, a)
    if not lu:                                                              # хомут 7 / 14 — стягивает провода у держателя
        pnb = "08034-20414" if typ == "75801" else "08034-00310"
        k.inst("band", pnb, ("band", pnb), lambda bm: rev(bm, (0, 0, 0), X_, [(5.0, -1.6), (6.1, -1.6), (6.1, 1.6), (5.0, 1.6)], 32), E(106.5, -0.2, cc - 14.0), nrm(up * 0.4 + a * 0.9), nrm(up * 0.9 - a * 0.4), "black", PL)
    for i in (-27.5, 27.5):
        for j in (-19.0, 19.0):
            KF2.bolt("01252-70650", E(i, j, 42.6), up)
    sg = -1.0 if lu else 1.0
    for q, (i, j, r) in PORTS.items():
        KF2.oring(*(("07000-71007", E(i, j * sg, -0.75), up, 4.25, 0.95) if q == "s" else ("07000-72015", E(i, j * sg, -0.95), up, 8.35, 1.2)))


KF2 = None                                          # построитель рис. 269: болты и кольца под клапанами относятся к нему


# ================================================================== фильтр 561-15-71750 (местные x — к L.H., y — вдоль колбы назад, z — вверх от площадки v 350)
FQ, FD, FS = V(207.7, V1, 112.4), nrm((math.cos(math.radians(20)), 0, math.sin(math.radians(20)))), nrm((-math.sin(math.radians(20)), 0, math.cos(math.radians(20))))
FC = 38.0                                            # высота оси колбы над площадкой (вид Z)


def floc(x, y, h=0.0):
    p = PX(x, y, V1 + h) - FQ; return float(p @ FS), float(p @ FD), h


def filter_unit(k, spots):
    """Фильтр: головка (литьё), колба, элемент, кольца, пробка, болты 11 / 13 / 20 с шайбами."""
    pn = "561-15-71750"; b11, b13, b20, fi, fo = [floc(*q) for q in ((694, 1065), (830, 1005), B_LONG, FIL_IN, FIL_OUT)]; up = V(0, 1, 0); nk = (30.0, 30.0)   # nk: ось горловины пробки (s, h)

    def field(P):
        base = SD.hull_circles([(b11[0], b11[1], 11.5), (b13[0], b13[1], 11.5), (b20[0], b20[1], 12.0), (fi[0], fi[1], 17.0), (nk[0], -62.0, 13.0)])
        d = SD.extrude(SD.poly2d(P[:, :2], np.array(base)), P[:, 2], 0.0, 12.0, 1.8)
        d = SD.smin(d, fc(P, (0, 0, FC), Y_, 38.0, -56.0, 0.0, 4.0), 5.0)
        d = SD.smin(d, SD.smin(fc(P, (b13[0], b13[1], 0), Z_, 11.5, 0, 62.0), fc(P, (b20[0], b20[1], 0), Z_, 11.5, 0, 62.0), 1.0), 5.0)
        d = SD.smin(d, fc(P, (nk[0], 0, nk[1]), Y_, 15.5, -78.0, -36.0, 1.5), 4.0); d = np.maximum(d, -P[:, 2])
        h = [fcyl(P, (0, 0, FC), Y_, 30.6, -15.0, 5.0), fcyl(P, (0, 0, FC), Y_, 33.8, -2.3, 5.0), fcyl(P, (0, 0, FC), Y_, 9.0, -46.0, 5.0)]
        h += [fcyl(P, (fi[0], fi[1], 0), Z_, 8.0, -5.0, 30.0), cap_seg(P, (fi[0], fi[1], 30.0), (23.5, -8.0, 32.0), 7.0), fcyl(P, (fo[0], fo[1], 0), Z_, 8.0, -5.0, FC), cap_seg(P, (fo[0], fo[1], FC), (0, fo[1], FC), 8.0)]
        h += [fcyl(P, (nk[0], 0, nk[1]), Y_, 8.25, -90.0, -60.0), fcyl(P, (nk[0], 0, nk[1]), Y_, 7.0, -62.0, fi[1]), fcyl(P, (nk[0], 0, nk[1]), Y_, 10.2, -90.0, -76.0)]
        h += [fcyl(P, (q[0], q[1], 0), Z_, 5.5, -5.0, 90.0) for q in (b11, b13, b20)] + [fcyl(P, (b11[0], b11[1], 12.0), Z_, 12.5, 0.0, 60.0)] + [fcyl(P, (q[0], q[1], 62.0), Z_, 12.5, 0.0, 30.0) for q in (b13, b20)]
        return sub(d, *h)
    F = lambda s, t, h: FQ + FS * s + FD * t + up * h
    k.inst("filter_head", no("Filter Head", pn), ("fh",), lambda bm: sdf((-54, -84, -2), (66, 3, 81), 1.25, field), FQ, up, FS, "steel", CI)

    def bowl(bm):
        o = 0.0; rev(bm, (0, o, FC), Y_, [(29.0, 0.6), (33.0, 0.6), (33.5, 1.1), (33.5, 180.0), (30.0, 187.0), (22.0, 190.0), (0, 190.0), (0, 186.5), (21.0, 186.5), (27.0, 184.0), (29.5, 179.0), (29.0, 2.0)], 64)
        FST.threaded_sleeve(bm, L.mv((0, -13.5, FC)), L.dv(Y_), 14.6e-3, 61.8e-3, 2.0e-3, 28.0e-3, True, 0.0, 64, HF._bl); FST.hex_body(bm, L.mv((0, 190.02, FC)), L.dv(Y_), 24e-3, 13e-3, conv=HF._bl)
    k.inst("filter_case", pn, ("fb",), bowl, FQ, up, FS, "steel", ST)

    def element(bm):
        n = 44; q = [((24.3 if i % 2 else 16.5) * math.cos(math.pi * i / n), (24.3 if i % 2 else 16.5) * math.sin(math.pi * i / n)) for i in range(2 * n)]
        plate(bm, (0, 6.0, FC), Z_, X_, Y_, q, 158.0, [(0, 0, 14.5)], 0.0)
        for t, e in ((1.0, 1), (169.0, -1)):
            rev(bm, (0, t, FC), Y_, [(8.6 if e > 0 else 0.0, 0), (25.0, 0), (25.0, 9.0 * e), (24.5, 9.0 * e), (24.5, 4.8 * e), (14.0, 4.8 * e), (14.0, 1.2 * e), (8.6 if e > 0 else 0.0, 1.2 * e)], 48, e > 0)
        rev(bm, (0, -26.0, FC), Y_, [(7.0, 0), (8.7, 0), (8.7, 27.5), (7.0, 27.5)], 36)
    k.inst("filter_element", "569-15-81730", ("fe",), element, FQ, up, FS, "white", 0.55); k.inst("spring", no("Spring", pn), ("fsp",), lambda bm: spring(bm, (0, 169.3, FC), Y_, 10.0, 1.0, 17.0, 3), FQ, up, FS, "zinc")
    k.oring("17M-22-47850", F(0, -1.1, FC), FD, 32.3, 1.1)
    k.plug("07040-11812", "17M-22-47840", F(nk[0], -78.0, nk[1]), -FD, 18, 12.0, 27, 10.0)
    for q in (FIL_IN, FIL_OUT):
        k.oring("07000-73022", PX(*q, V1 - 1.2), up, 12.6, 1.55)
    k.bolt("01010-81030", F(b11[0], b11[1], 12.0), up, "01643-31032", 10); k.bolt("01010-81080", F(b13[0], b13[1], 62.0), up, "01643-31032", 25)
    k.bolt("569-15-75140", F(b20[0], b20[1], 62.0), up, "01643-31032", 0, ("sock", 10, 130))


def seat_parts(k, spots):
    """Крепёж седла: 12 болтов 18 с шайбами 19, 9 пробок 6 с кольцами 7, табличка 5."""
    up = V(0, 1, 0)
    for n, q in SEAT_B.items():
        k.bolt("01252-A1065", PX(*q, V1), up, "01643-51032")
    for n, (p, d) in spots.items():
        if PLUGS[n] == 8.0:
            k.plug("723-11-15110", "17M-22-47890", p, d, 16, 11.0, 10, 5.0, R=11.8, sock=True)
    k.inst("name_plate", "700-11-31980", ("np", "31980"), lambda bm: plate(bm, (0, 0, 0), X_, Y_, Z_, rpoly([(-20, -7), (20, -7), (20, 7), (-20, 7)], 1.5, 3), 0.5, [(-17, 0, 1.2), (17, 0, 1.2)], 0.1), PX(1440, 1000, V1), up, X_, "steel_light", AL)


def build_valves(coll, M, only=None):
    global KF2
    k1, k2 = U(coll, M, F1), U(coll, M, F2); KF2 = k2
    if not only or "seat" in only:
        sp = seat(k2); seat_parts(k2, sp); filter_unit(k2, sp)
    for q in VALVES:
        if not only or q[0] in only:
            ecmv(k1, *q)
    return k1, k2


# ================================================================== клапан выбора основного потока 561-15-74030 (рис. 270, 9JB03703, 5,906 пкс/мм); координаты — оси узла u, v, w
QU, QV = (lambda x: 252.5 + (x - 993) / 5.906), (lambda y: -152.0 - (y - 1296) / 5.906)
QW, QF, QM = 349.0, 311.0, 388.0                     # ось золотника, привалочная плоскость, торец порта M
Q_P14 = 380.2                                        # привалочная площадка пробки 14: верх пробки 387,7 — ниже торца M
QA = V(0, -152.0, QW)                                # точка на главной оси (u = 0)
Q_B25 = [(312.8, -65.0), (205.3, -190.4), (315.8, -190.4)]
Q_LUB, Q_DR = [(293.1, -94.3, 16.5), (294.3, -163.9, 13.0)], [(216.8, -133.7), (326.8, -133.7)]
Q_M12 = [(252.5 + i, -152.0 + j) for i in (-18.0, 18.0) for j in (-35.0, 35.0)]
Q_C5, Q_C6 = [(-128.7, 372.3), (-175.3, 325.7)], [(-131.0, 375.0), (-181.0, 325.0)]        # болты крышек 5 и 6: (v, w)
Q_PIL, Q_V12 = -93.1, V(357.86, -64.6, QW)           # ось клапана с шариком; пробки 12 сверху


def _qout():
    """Контур основания (штриховая линия разреза) → (u, v) мм."""
    p = [(1055, 1040), (1055, 850), (1090, 795), (1200, 779), (1262, 775), (1308, 733), (1349, 712), (1400, 742), (1414, 800), (1414, 1060), (1432, 1085), (1490, 1097), (1525, 1170), (1525, 1340), (1482, 1440), (1437, 1510), (1405, 1578),
         (1367, 1592), (1318, 1580), (1100, 1580), (1090, 1523), (795, 1523), (760, 1578), (714, 1592), (662, 1562), (645, 1510), (652, 1480), (688, 1455), (688, 1190), (740, 1100), (1000, 1090)]
    return np.array(rpoly([(QU(x), QV(y)) for x, y in p], 4.0, 4))


def selector_field(P):
    A = lambda u: V(u, QA[1], QW); uv = P[:, :2]
    d = SD.extrude(SD.poly2d(uv, _qout()), P[:, 2], QF, QF + 14.0, 2.0)                                                                                # основание
    b = _u(fc(P, A(0), X_, 36.5, QU(538), QU(1783), 2.0), *[fc(P, (0, v, w), X_, 10.8, QU(538), 200.0, 2.0) for v, w in Q_C5], *[fc(P, (0, v, w), X_, 10.8, 364.0, QU(1783), 2.0) for v, w in Q_C6], k=5.0)
    d = SD.smin(d, b, 6.0)
    d = SD.smin(d, bx(P, 222.5, 282.5, -200.0, -104.0, 340.0, QM, 9.0), 4.0); d = SD.smin(d, fc(P, (293.1, -94.3, 0), Z_, 30.0, QF, 372.0, 5.0), 7.0)
    d = SD.smin(d, bx(P, 268.0, 318.0, -150.0, -94.0, 320.0, 371.0, 6.0), 6.0)                                                                            # перемычка между цилиндрами
    d = SD.smin(d, SD.smin(fc(P, (*Q_B25[0], 0), Z_, 11.8, QF, 375.0), SD.smin(fc(P, (*Q_B25[1], 0), Z_, 11.8, QF, 375.0), fc(P, (*Q_B25[2], 0), Z_, 11.8, QF, 375.0), 0.5), 0.5), 5.0)
    d = SD.smin(d, bx(P, 241.0, 275.0, -99.0, -71.4, 335.0, 363.0, 2.5), 5.0); d = SD.smin(d, bx(P, 316.5, 343.4, -100.0, -53.3, 335.0, 363.0, 3.0), 5.0)              # прилив датчика 24, прилив штуцера 31
    d = SD.smin(d, bx(P, 340.0, QU(1783), -121.0, -64.6, 332.0, 369.0, 3.0), 5.0); d = SD.smin(d, fc(P, (294.3, -163.9, 0), Z_, 14.0, 350.0, Q_P14, 1.6), 3.0); d = SD.smin(d, fc(P, (362.0, -82.0, 0), Z_, 9.5, 350.0, 374.0, 1.6), 3.0)
    d = np.maximum(d, np.maximum(QF - P[:, 2], P[:, 0] - QU(1783)))
    d = np.maximum(d, QU(538) - P[:, 0])
    # главная ось
    h = [fcyl(P, A(0), X_, 20.05, 100.0, QU(1480)), fcyl(P, A(0), X_, 15.42, 320.0, 420.0)] + [fcyl(P, A(0), X_, r, QU(x0), QU(x1)) for x0, x1, r in ((637, 820, 22.9), (1402, 1478, 27.0))] + [np.maximum(fcyl(P, A(0), X_, 31.5, QU(1160), QU(1328)), P[:, 2] - 371.0)]
    h += [fcyl(P, A(0), X_, 25.7, 100.0, QU(538) + 2.5), fcyl(P, A(0), X_, 18.1, QU(1783) - 2.5, 420.0)]
    # порты корпуса, верхняя полость, порт M
    h += [fcyl(P, (293.1, -94.3, 0), Z_, 16.5, 300.0, 330.0), fcyl(P, (293.1, -94.3, 0), Z_, 21.5, 324.0, 362.0), bx(P, 281.5, 308.5, -146.0, -98.0, 331.0, 361.0, 6.0), fcyl(P, (294.3, -163.9, 0), Z_, 13.0, 300.0, 335.0), SD.smin(np.maximum(fcyl(P, A(0), X_, 27.0, QU(868), QU(1115)), P[:, 2] - 371.0), fcyl(P, (252.5, -152.0, 0), Z_, 20.0, 355.0, 400.0), 4.0)]
    h += [fcyl(P, (u, v, 0), Z_, 4.25, 300.0, 336.0) for u, v in Q_DR]
    for (u, v), R, w, dp in [((q[0], q[1]), 24.0, 1.85, 2.9) for q in Q_LUB] + [(q, 11.1, 1.4, 2.1) for q in Q_DR]:                                                   # канавки колец 27 / 28 на привалочной плоскости
        h.append(np.maximum(fcyl(P, (u, v, 0), Z_, R + w, 300.0, QF + dp), -fcyl(P, (u, v, 0), Z_, R - w, 290.0, QF + 20.0)))
    # болты
    h += [fcyl(P, (u, v, 0), Z_, 5.5, 300.0, 400.0) for u, v in Q_B25] + [fcyl(P, (u, v, 0), Z_, 11.0, 375.0, 400.0) for u, v in Q_B25] + [fcyl(P, (u, v, 0), Z_, 5.25, QM - 26.0, 400.0) for u, v in Q_M12]
    h += [fcyl(P, (0, v, w), X_, 4.45, 160.0, QU(538) + 19.0) for v, w in Q_C5] + [fcyl(P, (0, v, w), X_, 4.45, QU(1783) - 19.0, 420.0) for v, w in Q_C6]
    # датчик 24, штуцер 31, пробка 14
    h += [fcyl(P, (0, -85.8, QW), X_, 7.45, 230.0, 254.0), fcyl(P, (0, -85.8, QW), X_, 5.1, 230.0, 276.0), fcyl(P, (329.5, 0, QW), Y_, 6.55, -70.0, -40.0), fcyl(P, (329.5, 0, QW), Y_, 6.3, -99.0, -40.0), fcyl(P, (329.5, 0, QW), Y_, 9.2, -55.4, -40.0)]
    h += [fcyl(P, (294.3, -163.9, 0), Z_, 5.6, 366.0, 400.0), fcyl(P, (294.3, -163.9, 0), Z_, 8.1, Q_P14 - 2.1, 400.0), fcyl(P, (294.3, -163.9, 0), Z_, 12.0, Q_P14, 400.0)]
    # клапан с шариком: расточка, сверления, пробки 12
    h += [fcyl(P, (0, Q_PIL, QW), X_, 7.8, QU(1550), 420.0), fcyl(P, (0, Q_PIL, QW), X_, 10.6, QU(1783) - 2.2, 420.0), fcyl(P, (0, Q_PIL, QW), X_, 4.0, 329.5, QU(1560))]
    x1, x2 = QU(1615), QU(1690)
    h += [fcyl(P, (x1, 0, QW), Y_, 3.4, -127.5, -60.0), fcyl(P, (x2, 0, QW), Y_, 3.4, -93.0, -60.0)] + [fcyl(P, (x, 0, QW), Y_, r, z, -50.0) for x in (x1, x2) for r, z in ((3.45, -73.5), (5.65, -66.3))]
    h += [cap_seg(P, (x1, -126.8, QW), (392.0, -126.8, 336.2), 2.2), np.maximum(fcyl(P, (0, -126.8, 338.0), X_, 8.4, QU(1783) - 1.75, 420.0), -fcyl(P, (0, -126.8, 338.0), X_, 5.8, 300.0, 430.0))]
    h += [cap_seg(P, (x2, -97.0, 353.0), (x2, -141.0, 362.0), 2.2), fcyl(P, (362.0, -82.0, 0), Z_, 3.45, 366.0, 400.0), fcyl(P, (362.0, -82.0, 0), Z_, 5.65, 372.3, 400.0), cap_seg(P, (362.0, -82.0, 370.0), (362.0, Q_PIL + 3.0, 355.0), 2.0)]
    return sub(d, *h)


def cover6_field(P):
    A = V(0, -152.0, QW); u0 = QU(1783); d = bx(P, u0, 410.3, -169.6, -113.7, 330.0, 372.0, 4.0)
    for (v, w) in Q_C6:
        d = SD.smin(d, fc(P, (0, v, w), X_, 10.5, u0, u0 + 9.0, 1.5), 3.0)
    d = SD.smin(d, fc(P, (398.5, 0, 354.0), Y_, 11.5, -178.0, -150.0, 1.5), 3.0); d = np.maximum(d, u0 - P[:, 0])
    s = fc(P, A, X_, 15.38, QU(1475) + 0.3, u0 + 4.0, 0.8); s = np.maximum(s, -np.maximum(fcyl(P, A, X_, 30.0, QU(1475) - 5, QU(1722)), -fcyl(P, A, X_, 14.2, 300.0, 400.0))); d = np.minimum(d, s)
    h = [fcyl(P, A, X_, 11.3, 300.0, QU(1686)), fcyl(P, A, X_, 5.98, 300.0, QU(1880)), fcyl(P, (398.5, 0, 354.0), Y_, 4.2, -170.0, -124.0), fcyl(P, (398.5, 0, 354.0), Y_, 5.6, -190.0, -164.0), fcyl(P, (398.5, 0, 354.0), Y_, 8.1, -190.0, -175.9), cap_seg(P, (380.0, -126.8, 338.0), (398.5, -126.8, 352.0), 2.2)]
    h += [fcyl(P, (0, v, w), X_, 5.5, 380.0, 430.0) for v, w in Q_C6] + [fcyl(P, (0, v, w), X_, 10.6, u0 + 9.0, 430.0) for v, w in Q_C6]
    return sub(d, *h)


def cover5_field(P):
    A = V(0, -152.0, QW); u1 = QU(538); d = _u(fc(P, A, X_, 30.0, QU(485), u1, 1.8), *[fc(P, (0, v, w), X_, 10.8, QU(485), u1, 1.8) for v, w in Q_C5], k=5.0)
    d = np.maximum(d, QU(485) - P[:, 0]); d = SD.smin(d, fc(P, A, X_, 18.2, QU(437), QU(485) + 3.0, 1.8), 3.0); d = np.maximum(d, P[:, 0] - u1); d = np.minimum(d, fc(P, A, X_, 19.75, QU(485) + 2, QU(660), 0.8))
    return sub(d, fcyl(P, A, X_, 12.3, QU(478), 220.0), fcyl(P, A, X_, 17.2, QU(610), 220.0), *[fcyl(P, (0, v, w), X_, 5.5, 150.0, 190.0) for v, w in Q_C5])


def hexp(bm, p, a, af, h, bore=0.0, r=0.7):
    """Шестигранник S = af высотой h с фасками и сквозным отверстием bore."""
    x, y, a = L.frame(a); q = [(af / math.sqrt(3) * math.cos(math.pi * i / 3), af / math.sqrt(3) * math.sin(math.pi * i / 3)) for i in range(6)]
    return plate(bm, p, x, y, a, rpoly(q, 0.6, 2), h, [(0, 0, bore)] if bore else (), r)


def union(k, pn, p, a, d, ln, ring, tag="union"):
    """Штуцер ORFS 3/8 с контргайкой: p — плоскость порта, a — наружу; возвращает торец под накидную гайку."""
    a = nrm(a)

    def b(bm):
        S = lambda z: L.mv((0, 0, z)); D = L.dv(Z_); FST.threaded_sleeve(bm, S(-ln), D, ln / 1e3, (d - 0.15) / 1e3, 1.5e-3, 3.4e-3, True, 0.0, 48, HF._bl)
        rev(bm, (0, 0, 0), Z_, [(3.4, -0.1), (d / 2 + 2.3, -0.1), (d / 2 + 2.3, 0.6), (3.4, 0.6)], 40); hexp(bm, V(0, 0, 0.62), Z_, 22.0, 9.0, 3.4)
        rev(bm, (0, 0, 0), Z_, [(3.4, 9.6), (9.4, 9.6), (9.4, 13.7), (3.4, 13.7)], 40); hexp(bm, V(0, 0, 13.68), Z_, 24.0, 9.1, 3.4)
        FST.threaded_sleeve(bm, S(22.76), D, 6.6e-3, 20.45e-3, 1.5875e-3, 3.4e-3, True, 0.0, 48, HF._bl); rev(bm, (0, 0, 0), Z_, [(3.4, 29.3), (8.9, 29.94), (8.9, 31.0), (7.6, 31.0), (7.6, 29.5), (5.8, 29.5), (5.8, 31.0), (3.4, 31.0)], 40)
    k.inst(tag, pn, ("un", pn), b, p, a, None, "zinc"); k.oring(ring, V(p) - a * 1.05, a, d / 2 + 1.05, 0.95); k.oring("561-15-75460", V(p) + a * 30.36, a, 6.7, 0.82); return V(p) + a * 31.0


def tube_nut(bm, p, a, ro):
    """Концы трубы под ORFS: буртик у торца p и накидная гайка S27 с внутренней резьбой 13/16; a — от штуцера в трубу."""
    a = nrm(a)
    rev(bm, V(p), a, [(ro - 2.4, 0.03), (9.0, 0.03), (9.0, 5.0), (ro + 0.02, 7.5), (ro + 0.02, 16.0), (ro - 2.4, 16.0)], 40)
    hexp(bm, V(p) - a * 8.0, a, 27.0, 15.4, 10.25); rev(bm, V(p), a, [(9.15, 5.4), (12.6, 5.4), (12.6, 13.0), (ro + 0.4, 13.0), (ro + 0.4, 8.3)], 40)


def cable(P, r=2.6, step=4.0, pins=(), lam=28.0):
    """Ось гибкого провода: сглаженная кривая через точки P с прямыми концами."""
    return L.flex(spline(P, 3.0), pins, lam, step, 9.0, 8.0)


def selector(k, lp):
    """Клапан выбора основного потока со всеми позициями рис. 270; lp — (точка, ось) порта Lp на седле."""
    pn = "561-15-74030"; A = lambda u: V(u, -152.0, QW); m = lambda s: no(s, pn)
    k.ob("selector_body", no("Main Flow Selector Valve Body", pn), sdf((172, -206, 309), (389, -49, 393), 1.3, selector_field), "steel", CI)
    U = QU; bm = rev(bmesh.new(), A(0), X_, [(0, U(866)), (12.4, U(864)), (12.4, U(730)), (19.6, U(730)), (19.97, U(733))] + [q for x in (752, 774, 796, 818) for q in ((19.97, U(x)), (19.3, U(x) + 0.05), (19.3, U(x + 5)), (19.97, U(x + 5) + 0.05))] + [
        (19.97, U(918)), (19.6, U(920)), (9.0, U(920)), (7.45, U(935)), (7.45, U(1212)), (9.5, U(1228)), (19.6, U(1228)), (19.97, U(1230)), (19.97, U(1266)), (19.6, U(1268)), (9.5, U(1268)), (7.45, U(1284)), (7.45, U(1350)), (9.5, U(1365)), (19.6, U(1365)), (19.97, U(1367))] + [
        q for x in (1380, 1397, 1414, 1431) for q in ((19.97, U(x)), (19.2, U(x) + 0.05), (19.2, U(x + 6)), (19.97, U(x + 6) + 0.05))] + [(19.97, U(1458)), (19.6, U(1460)), (10.85, U(1460)), (10.85, U(1677)), (10.4, U(1680)), (0, U(1680))], 64, False)
    k.ob("selector_spool", "561-15-74611", bm)
    k.ob("spring", "561-15-74690", spring(bmesh.new(), A(U(478.6)), X_, 10.35, 1.25, U(863.5) - U(478.6), 9), "zinc")
    k.ob("cover_front", "561-15-74631", sdf((155, -192, 309), (199, -112, 389), 1.0, cover5_field), "steel", CI); k.ob("cover_rear", "561-15-74641", sdf((331, -194, 311), (413, -111, 388), 1.0, cover6_field), "steel", CI)
    k.ob("piston", "561-13-76620", rev(bmesh.new(), A(0), X_, [(0, U(1681)), (4.6, U(1681)), (5.9, U(1689))] + [q for x in (1720, 1745, 1770, 1795, 1820, 1845) for q in ((5.9, U(x)), (5.4, U(x) + 0.05), (5.4, U(x + 4)), (5.9, U(x + 4) + 0.05))] + [(5.9, U(1873)), (5.4, U(1876)), (0, U(1876))], 40, False))
    k.oring("07000-72045", A(U(538) + 1.2), X_, 23.9, 1.45); k.oring("07000-73030", A(U(1783) - 1.2), X_, 16.75, 1.3); k.oring("07000-72012", (U(1783) - 0.95, -126.8, 338.0), X_, 7.1, 1.05)
    for v, w in Q_C5:
        k.bolt("01010-81025", (U(485), v, w), -X_, "01643-31032", 10)
    for v, w in Q_C6:
        k.bolt("01010-81025", (U(1783) + 9.0, v, w), X_, "01643-31032", 10)
    for u, v in Q_B25:
        k.bolt("01010-81085", (u, v, 375.0), Z_, "01643-31032", 15)
    for u, v, _ in Q_LUB:
        k.oring("07000-73045", (u, v, QF + 1.3), Z_, 24.0, 1.55)
    for u, v in Q_DR:
        k.oring("07000-72020", (u, v, QF + 0.9), Z_, 11.1, 1.15)
    x1, x2 = U(1615), U(1690)
    for p, a in (((x1, -64.6, QW), Y_), ((x2, -64.6, QW), Y_), ((362.0, -82.0, 374.0), Z_)):
        k.plug("07040-10807", "561-13-76860", p, a, 8, 7.0, 10, 5.0, R=6.0, fl=1.6, rr=0.72)
    k.plug("708-8E-16150", "17M-15-45960", (294.3, -163.9, Q_P14), Z_, 12, 11.0, 17, 4.5, "plug_p1")
    # клапан с шариком (без номеров): 18 — втулка с окном, 16 — седло, 17 — шарик, кольца 19 ×2, 20
    B = lambda u: V(u, Q_PIL, QW); k.ob("pilot_plug", m("Plug"), rev(bmesh.new(), B(0), X_, [(2.2, U(1556)), (7.4, U(1556)), (7.7, U(1558)), (7.7, U(1566)), (6.2, U(1566) + .05), (6.2, U(1583)), (7.7, U(1583) + .05), (7.7, U(1596)), (5.4, U(1600)), (5.4, U(1632)), (7.7, U(1636)), (7.7, U(1639)), (2.2, U(1639))], 40))
    k.ob("pilot_valve", m("Valve"), rev(bmesh.new(), B(0), X_, [(1.6, U(1640)), (7.7, U(1640)), (7.7, U(1645)), (6.2, U(1645) + .05), (6.2, U(1662)), (7.7, U(1662) + .05), (7.7, U(1672)), (4.6, U(1674)), (4.6, U(1682)), (2.6, U(1688)), (1.6, U(1682))], 40))
    k.ob("ball", m("Ball"), rev(bmesh.new(), B(U(1699)), X_, [(0, -2.6)] + [(2.6 * math.sin(math.pi * i / 12), -2.6 * math.cos(math.pi * i / 12)) for i in range(1, 12)] + [(0, 2.6)], 24, False), "chrome")
    for x in (1574.5, 1653.5):
        k.oring(m("O-Ring 19"), B(U(x)), X_, 7.0, 0.85)
    k.oring(m("O-Ring 20"), B(U(1783) - 1.05), X_, 9.2, 0.95)
    def sol(bm):
        s0 = U(1783); rev(bm, B(0), X_, [(2.9, U(1712)), (7.7, U(1712)), (7.7, U(1722)), (6.9, U(1724)), (6.9, U(1742)), (7.7, U(1744)), (7.7, s0 + 0.03), (12.5, s0 + 0.03), (12.5, s0 + 1.6), (2.9, s0 + 1.6)], 44)
        hexp(bm, B(s0 + 1.62), X_, 27.0, 6.4, 2.9); rev(bm, B(0), X_, [(2.9, s0 + 8.0), (16.8, s0 + 8.0), (17.8, s0 + 9.0), (17.8, s0 + 38.0), (14.8, s0 + 41.0), (8.4, s0 + 41.0), (8.4, s0 + 49.0), (7.4, s0 + 50.0), (2.9, s0 + 50.0)], 44)
        rev(bm, B(0), X_, [(0, U(1701.5)), (2.5, U(1701.5)), (2.5, s0 + 49.6), (0, s0 + 49.6)], 24, False)
        pipe(bm, cable([(436.0, Q_PIL, QW), (446.0, Q_PIL, QW), (456.0, -82.0, 349.0), (455.0, -64.0, 347.0), (442.0, -51.0, 346.0), (420.0, -47.0, 343.0), (402.0, -45.5, 339.0), (389.0, -41.0, 337.0), (384.5, -33.5, 336.0), (388.0, -27.0, 336.0), (394.5, -26.0, 336.0)]), 2.6, 0.0, 14)
        connector(bm, V(397.0, -26.0, 336.0), X_, Z_, 15.0, 40.0, 12.0); return bm
    k.ob("solenoid", "56D-15-35220", sol(bmesh.new()), "black")
    # датчики с проводами и своими разъёмами
    c = V(0, -85.8, QW); b = bmesh.new(); FST.stud(b, L.mv((254.0, -85.8, QW)), L.dv(-X_), 16e-3, 12.9e-3, conv=HF._bl); rev(b, c, X_, [(0, 252.0), (4.6, 252.0), (4.6, U(1108)), (3.8, U(1115)), (0, U(1115))], 28, False)
    rev(b, c, X_, [(0, 234.4), (11.0, 234.4), (11.0, 240.97), (0, 240.97)], 40, False); FST.hex_body(b, L.mv((234.42, -85.8, QW)), L.dv(-X_), 22e-3 / 1.5, 9.8e-3, conv=HF._bl); rev(b, c, X_, [(0, 214.0), (3.6, 214.0), (5.2, 217.0), (5.2, 224.7), (0, 224.7)], 28, False)
    S24 = [(216.0, -85.8, QW), (202.0, -85.8, QW), (183.0, -79.0, 349.0), (173.0, -60.0, 346.0), (183.0, -43.5, 342.0), (208.0, -41.0, 339.0), (232.0, -41.5, 337.0), (249.0, -41.0, 336.0), (259.0, -35.0, 336.0), (257.0, -27.0, 336.0), (249.5, -26.0, 336.0)]
    pipe(b, cable(S24), 2.6, 0.0, 14); connector(b, V(247.0, -26.0, 336.0), -X_, Z_, 15.0, 40.0, 12.0); k.ob("temp_sensor", "7861-93-3320", b, "black", PL)
    b = bmesh.new(); p = V(398.5, -178.0, 354.0); FST.stud(b, L.mv(p + Y_ * 10.9), L.dv(-Y_), 12e-3, 10.88e-3, conv=HF._bl); rev(b, p, -Y_, [(0, 0), (10.6, 0), (10.6, 1.6), (0, 1.6)], 40, False); FST.hex_body(b, L.mv(p - Y_ * 1.62), L.dv(-Y_), 22e-3 / 1.5, 9.4e-3, conv=HF._bl)
    rev(b, p, -Y_, [(0, 11.0), (11.0, 11.0), (12.0, 12.0), (12.0, 33.0), (10.0, 35.0), (4.6, 35.0), (3.8, 41.0), (0, 41.0)], 40, False)
    S22 = [(398.5, -218.0, 354.0), (398.5, -230.0, 354.0), (392.0, -243.0, 352.0), (375.0, -246.0, 346.0), (355.0, -236.0, 343.0), (338.0, -224.0, 348.5), (327.0, -219.5, 344.0), (318.0, -219.0, 341.3), (309.0, -219.0, 340.9), (302.5, -219.0, 338.2), (298.5, -219.0, 336.1)]
    pipe(b, cable(S22), 2.6, 0.0, 14); connector(b, V(296.0, -219.0, 336.0), -X_, Z_, 15.0, 36.0, 12.0); k.ob("pressure_switch", "561-15-74660", b, "black", PL); k.oring("17M-15-45960", p + Y_ * 1.05, Y_, 7.05, 0.95)
    # штуцеры 30, 31 и трубка 29
    p31 = union(k, "02781-0031D", (329.5, -53.3, QW), Y_, 14, 13.0, "134-22-67180"); p30 = union(k, "02781-00313", lp[0], lp[1], 18, 12.0, "17M-22-47840")
    d = nrm(lp[1]); q = p30 + d * ((242.6 - p30[2]) / d[2]); ro = 6.35; b = bmesh.new(); path = [p30 + d * 0.05, q, V(q[0] - 1.0, 159.0, 289.5), V(329.5, 64.0, QW), p31 + Y_ * 0.05]
    pipe(b, fillet(path, 32.0), ro, 4.3, 24); tube_nut(b, p30, d, ro); tube_nut(b, p31, Y_, ro); k.ob("tube", "561-15-76741", b, "zinc")


def build_selector(coll, M):
    k = U(coll, M, F3); selector(k, plug_place("Lp")); return k


# ================================================================== поддон 561-15-71960 (рис. 271; раздел 8 таблицы)
DVT = 18.0                                                  # толщина накладки сливного клапана
PU, PW, PT, PV = (47.0, 729.0), 404.0, 6.0, -374.0       # наружные плоскости стенок по u, по w; толщина; низ верхнего фланца
pan_edge = lambda u: -694.5 + (u - 47.0) * 60.4 / 682.0  # нижняя кромка бортовых листов: на 8…4 мм ниже дна (виды K, Z, сзади)
pan_out = lambda u: -686.5 + (u - 47.0) * 56.0 / 682.0   # наружная плоскость дна
PAN_B = TD.PAN_B
STR = [(231.0, -594.5), (367.0, -583.0), (503.0, -571.0), (639.0, -558.0)]       # сетки (u, v), борт L.H.
S49 = math.radians(4.9); SX, SY = V(math.cos(S49), math.sin(S49), 0), V(-math.sin(S49), math.cos(S49), 0)
RV, RVB = [(24.0, -550.0), (-105.0, -550.0)], (88.0, 75.0)   # предохранительные клапаны (w, v), задняя стенка; шаг болтов по w и v
CH = [(729.0, 110.0), (160.0, 110.0), (160.0, 60.0), (600.0, -80.0), (608.0, -186.0), (729.0, -186.0)]; CHV = -475.0
P2B = [(u, w) for u in (86.0, 690.0) for w in (-287.0, 0.0, 287.0)]


def put(bm, f, o=(0, 0, 0), a=Z_, x=None):
    """Тело f(b) в местных осях → дописать в bm с переносом."""
    ex, ey, ez = L.frame(a, x); b = bmesh.new(); f(b); R = BL @ np.stack([ex, ey, ez], 1) @ BL.T; p = BL @ V(o) / 1e3
    b.transform(Matrix([[*map(float, R[i]), float(p[i])] for i in range(3)] + [[0, 0, 0, 1]])); me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm


def loop_weld(bm, pts, outs, a, leg, foot=None):
    """Замкнутый угловой шов: pts — угол стыка, outs — наружу от детали по основанию, a — вдоль детали; чешуя 8 мм; foot(точка, вынос) — основание не плоское."""
    P, O = [np.array([V(p) for p in q], float) for q in (pts, outs)]; P, O = np.vstack([P, P[:1]]), np.vstack([O, O[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); m = max(3, round(s[-1] / 8.0)); n = m * 5; a = nrm(a); R = []
    ft = foot or (lambda p, d: p + d)
    for i in range(n):
        t = s[-1] * i / n; p, o = [V([np.interp(t, s, q[:, j]) for j in range(3)]) for q in (P, O)]; o = nrm(o); g = leg * (1.0 + 0.07 * math.cos(2 * math.pi * i / 5)); e, w = ft(p, o * g), p + a * g
        R.append([bm.verts.new(L.bl(q)) for q in (p - a * 0.6 - o * 0.6, ft(p, o * (g + 0.3)) - a * 0.5, e + a * 0.25, (e + w) / 2 + nrm(o + a) * 0.13 * leg, w + o * 0.25, w - o * 0.5 + a * 0.2)])
    fs = [bm.faces.new((R[i][j], R[i][(j + 1) % 6], R[(i + 1) % n][(j + 1) % 6], R[(i + 1) % n][j])) for i in range(n) for j in range(6)]; bmesh.ops.recalc_face_normals(bm, faces=fs)


def weld(bm, pts, leg=5.0, closed=False):
    P = [V(p) for p in pts]
    if closed:                                                              # приливы поддона: контур на стенке, шов наружу от поддона
        c = sum(P) / len(P); a = nrm(sum(np.cross(P[i] - c, P[(i + 1) % len(P)] - c) for i in range(len(P)))); a = a if a @ (c - V(388.0, -530.0, 0)) > 0 else -a; n = len(P); O = []
        for i in range(n):
            o = np.cross(nrm(P[(i + 1) % n] - P[i - 1]), a); O.append(o if o @ (P[i] - c) > 0 else -o)
        return loop_weld(bm, P, O, a, leg)
    SD.bead(bm, [L.bl(p) for p in P], leg / 1e3, 0.008, 0.08, 8)


def ringp(o, ex, ey, w, h, r=8.0, n=4):
    return [V(o) + V(ex) * a + V(ey) * b for a, b in rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, n)]


def pad(w, h, t, bore, holes, d=10, r=8.0, groove=None, depth=None):
    """Приварной фланец: лист с проходом bore, глухая резьба, канавка кольца на наружной грани (z = t)."""
    def f(b):
        plate(b, (0, 0, 0), X_, Y_, Z_, rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, 4), t, [(0, 0, bore)] if bore else [], 0.6)
        cut(b, [((i, j, t), -Z_, tap(d), depth or t - 3.0) for i, j in holes], 20)
        if groove:
            o = bmesh.new(); rev(o, (0, 0, t - groove[2]), Z_, [(groove[0], 0), (groove[1], 0), (groove[1], groove[2] + 1.0), (groove[0], groove[2] + 1.0)], 56); boolm(b, o)
    return f


SQ = lambda a, b=None: [(i, j) for i in (-a / 2, a / 2) for j in (-(b or a) / 2, (b or a) / 2)]
FL_F1, FL_F2, FL_R = (-299.0, -568.0), (15.0, -558.0), (-230.0, -574.5)        # фланцы (w, v): к ГТР (слив), к насосу F, задний


def pan(k):
    pn = "561-15-71960"; bm = bmesh.new(); u0, u1 = PU; hs = [(u, w, 5.5) for u, w in PAN_B]; P = lambda u, v, w: V(u, v, w)
    # верхний фланец с окном
    o = bmesh.new(); plate(bm, (0, PV, 0), X_, Z_, Y_, rpoly([(23, -434), (752, -434), (752, 434), (23, 434)], 6.0, 4), 10.0, hs + [[(u0 + 1.0, -PW + 1.0), (u1 - 1.0, -PW + 1.0), (u1 - 1.0, PW - 1.0), (u0 + 1.0, PW - 1.0)]], 0.6); o.free()
    # передняя стенка — дно — задняя стенка: один гнутый лист
    L.strip(bm, [(u0, PV + 4.0), (u0, pan_out(u0)), (u1, pan_out(u1)), (u1, PV + 4.0)], 12.0, 2 * PW - 2 * PT, PT, (0, 0, 0), X_, Y_, Z_,
            [(PV + 4.0 - v, w, r) for w, v, r in ((*FL_F1, 52.5), (*FL_F2, 35.5))] + [(-(PV + 4.0 - v), w, r) for w, v, r in ((*FL_R, 26.0), *[(*q, 30.0) for q in RV])], r=0.4)
    side = rpoly([(u0, PV + 4.0), (u0, pan_edge(u0)), (u1, pan_edge(u1)), (u1, PV + 4.0)], [0.01, 18.0, 18.0, 0.01], 5)
    plate(bm, (0, 0, PW - PT), X_, Y_, Z_, side, PT, [(u, v, 54.0) for u, v in STR], 1.4)
    plate(bm, (0, 0, -PW), X_, Y_, Z_, side, PT, [(377.0, -434.0, 11.0), (248.0, -635.0, 14.0)], 1.4)
    for s in (-1, 1):                                                       # швы бортов и верхнего фланца
        line = [P(u, v, 0) for u, v in rpoly([(u0 + PT, PV + 2.0), (u0 + PT, pan_out(u0) + PT), (u1 - PT, pan_out(u1) + PT), (u1 - PT, PV + 2.0)], [0.01, 13.0, 13.0, 0.01], 5)]; q0 = min(range(len(line)), key=lambda i: (-line[i][1], line[i][0]))
        weld(bm, [p + Z_ * s * (PW - PT) for p in line], 4.0)
        weld(bm, [P(u, v, s * (PW - PT)) for u, v in rpoly([(u0 + 1.6, PV + 1.0), (u0 + 1.6, pan_out(u0)), (u1 - 1.6, pan_out(u1)), (u1 - 1.6, PV + 1.0)], [0.01, 17.0, 17.0, 0.01], 6)], 3.0)
    weld(bm, [P(u0, PV, -PW), P(u1, PV, -PW), P(u1, PV, PW), P(u0, PV, PW)], 1.2, True)
    # фланцы: сетки (L.H.), ГТР и насос (перед), зад, предохранительные клапаны
    for u, v in STR:
        put(bm, pad(122, 122, 22.0, 54.0, SQ(97.5), 10, 12.0, (52.0, 57.6, 4.6)), P(u, v, PW), Z_, SX); weld(bm, ringp(P(u, v, PW), SX, SY, 122, 122, 12), 4.0, True)
    put(bm, pad(160, 160, 13.0, 52.5, SQ(128.0), 12, 10.0, None, 12.0), P(u0, FL_F1[1], FL_F1[0]), -X_, Z_); weld(bm, ringp(P(u0, FL_F1[1], FL_F1[0]), Z_, Y_, 160, 160, 10), 4.0, True)
    put(bm, pad(91, 118, 13.0, 35.5, SQ(50.8, 88.9), 12, 8.0, None, 12.0), P(u0, FL_F2[1], FL_F2[0]), -X_, Z_); weld(bm, ringp(P(u0, FL_F2[1], FL_F2[0]), Z_, Y_, 91, 118, 8), 4.0, True)
    put(bm, pad(104, 72, 20.0, 26.0, SQ(77.8, 42.9), 12, 8.0), P(u1, FL_R[1], FL_R[0]), X_, Z_); weld(bm, ringp(P(u1, FL_R[1], FL_R[0]), Z_, Y_, 104, 72, 8), 4.0, True)
    for w, v in RV:
        put(bm, pad(117, 107, 20.0, 36.4, SQ(*RVB), 12, 8.0), P(u1, v, w), X_, Z_); weld(bm, ringp(P(u1, v, w), Z_, Y_, 117, 107, 8), 4.0, True)
    # всасывающая камера: крышка, стенки, трубы сеток, труба фланца насоса
    plate(bm, (0, CHV - 5.0, 0), X_, Z_, Y_, rpoly([(min(u, u1 - PT + 0.5), w) for u, w in CH], [0.01, 3, 3, 3, 3, 0.01], 3), 5.0, (), 0.4)
    for i, ((ua, wa), (ub, wb)) in enumerate(zip(CH, CH[1:])):
        A, B = V(min(ua, u1 - PT + 0.5), 0, wa), V(min(ub, u1 - PT + 0.5), 0, wb); d = nrm(B - A); n = np.cross(d, Y_); lng = float(np.linalg.norm(B - A)); vb = lambda s: pan_out((A + d * s)[0]) + PT - 0.4
        holes = [(float((V(u, 0, 110.0) - A) @ d), v, 54.5) for u, v in STR] if i == 0 else []; b = bmesh.new(); n = n if n @ (V(500, 0, -30) - A) > 0 else -n
        plate(b, A + n * (0.0 if i else 0.2), d, Y_, n, [(0.3, CHV - 4.0), (0.3, vb(0.3)), (lng - 0.3, vb(lng - 0.3)), (lng - 0.3, CHV - 4.0)], 5.0, holes, 0.4)
        if i == 2:
            c = bmesh.new(); cyl(c, V(150, FL_F2[1], FL_F2[0]), X_, 38.2, 400.0, 48); boolm(b, c)
        me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        e = -n * 0.5; weld(bm, [A + e + Y_ * (vb(0) + 0.4), B + e + Y_ * (vb(lng) + 0.4)], 4.0); weld(bm, [A + e + Y_ * (CHV - 0.6), B + e + Y_ * (CHV - 0.6)], 3.0)
        if 0 < i < 4 or i == 4:
            weld(bm, [A + e + Y_ * CHV, A + e + Y_ * (vb(0) + 1.0)], 3.0)
    for u, v in STR:
        rev(bm, (u, v, 110.2), Z_, [(54.5, 0), (60.0, 0), (60.0, 231.8), (54.5, 231.8)], 56); rev(bm, (u, v, 110.2), Z_, [(59.8, 6.0), (65.0, 6.0), (65.0, 16.0), (59.8, 16.0)], 56)
        weld(bm, [V(u, v, 110.2) + V(math.cos(t), math.sin(t), 0) * 60.0 for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 3.5, True)
    c = V(u0 + PT - 0.5, FL_F2[1], FL_F2[0]); rev(bm, c, X_, [(35.5, 0), (38.05, 0), (38.05, 372.0), (35.5, 372.0)], 48); weld(bm, [c + V(0.5, math.cos(t) * 38.05, math.sin(t) * 38.05) for t in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 3.5, True)
    # бобышки, бруски успокоителя, накладка сливного клапана, планка борта L.H.
    def boss(r, h, d, dp):
        return lambda b: (rev(b, (0, 0, 0), Z_, [(0, -0.3), (r, -0.3), (r, h - 0.8), (r - 0.8, h), (0, h)], 36, False), cut(b, [((0, 0, h), -Z_, d, dp)], 24))
    for c, a, (r, h, d, dp) in [(P(u0, -421.0, w), -X_, (13.0, 14.0, 4.25, 12.5)) for w in (-320.0, 320.0)] + [(P(u1, -506.0, -333.0), X_, (12.5, 14.0, 4.25, 12.5))]:
        put(bm, boss(r, h, d, dp), c, a); e = L.perp(a); weld(bm, [c + rot(e, a, t) * r for t in range(0, 360, 20)], 2.6, True)
    c = P(377.0, -434.0, -PW); rev(bm, c, -Z_, [(11.0, -0.3), (20.0, -0.3), (20.0, 15.2), (19.2, 16.0), (11.0, 16.0)], 40); weld(bm, [c + V(math.cos(t), math.sin(t), 0) * 20.0 for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)], 3.0, True)
    for u, w in P2B:
        f = u < 300; ua, ub = (u0 + PT - 0.3, u0 + PT + 50.0) if f else (u1 - PT - 50.0, u1 - PT + 0.3)
        put(bm, lambda b: (plate(b, (0, 0, 0), X_, Z_, Y_, rpoly([(ua, w - 13), (ub, w - 13), (ub, w + 13), (ua, w + 13)], 1.5, 2), 22.0, (), 0.6), cut(b, [((u, 22.0, w), -Y_, 4.25, 18.5)], 20)), P(0, -441.2, 0), Z_, X_)
        x = u0 + PT if f else u1 - PT; weld(bm, [P(x, -441.2, w - 13), P(x, -419.2, w - 13)], 3.0); weld(bm, [P(x, -441.2, w + 13), P(x, -419.2, w + 13)], 3.0)
    # накладка сливного клапана — снаружи борта, наклонена вдоль дна (виды Y, Z: 100 × 46 × 18)
    e1 = nrm(V(682.0, 60.4, 0)); e2 = np.cross(Z_, e1); c = P(248.0, -635.0, -PW); g = bmesh.new(); plate(g, c, e1, e2, -Z_, rpoly([(-50, -23), (50, -23), (50, 23), (-50, 23)], 7, 4), DVT, [(0, 0, 14.0)], 0.8)
    cut(g, [(P(u, -635.0, -PW - DVT), Z_, 4.25, DVT - 1.5) for u in (212.0, 284.0)], 20); me = bpy.data.meshes.new("t"); g.to_mesh(me); g.free(); bm.from_mesh(me); bpy.data.meshes.remove(me); weld(bm, ringp(c, e1, e2, 100, 46, 7), 4.0, True)
    # планка кронштейна 7 всасывающей трубы гидронасоса (рис. 271, 399): отвесна в машине, 2 резьбы M12 под болты 01010-81230
    g = TD.SUC_PAD; t = g["t"]; q = V(math.sin(TXP.TILT), -math.cos(TXP.TILT), 0); c = P(g["u"], g["v"], g["w0"]); e = np.cross(Z_, q)
    put(bm, lambda b: (plate(b, (0, 0, 0), X_, Y_, Z_, rpoly([(-46, -14), (46, -14), (46, 14), (-46, 14)], 3, 3), t, (), 0.6), cut(b, [((i, 0, t), -Z_, tap(12), t - 1.0) for i in (-g["p"] / 2, g["p"] / 2)], 24)), c, Z_, q); weld(bm, ringp(c, q, e, 92, 28, 3), 3.0, True)
    return bm


def pan_parts(k):
    pn, up = "561-15-71960", V(0, 1, 0); bm = pan(k)
    k.ob("oil_pan", pn, bm, "steel"); hs = [(u, w, 5.5) for u, w in PAN_B]
    k.ob("gasket", "561-15-71430", plate(bmesh.new(), (0, PV + 10.0, 0), X_, Z_, Y_, rpoly([(23, -434), (752, -434), (752, 434), (23, 434)], 6.0, 4), 1.0, hs + [[(48.0, -403.0), (728.0, -403.0), (728.0, 403.0), (48.0, 403.0)]], 0.05), "black", 1.4)
    for u, w in PAN_B:
        k.bolt("01010-81030", (u, PV, w), -up, "01643-31032", 10)
    # успокоитель 2
    b = bmesh.new(); L.strip(b, [(361.0, -416.0), (-301.0, -416.0), (-390.0, -456.0)], 6.0, 640.0, 3.2, (388.0, 0, 0), Z_, Y_, X_, [(361.0 - w, u - 388.0, 5.75) for u, w in P2B], outline=lambda S: [(0, -320), (S - 97, -320), (S, -235), (S, 235), (S - 97, 320), (0, 320)]); k.ob("plate", "561-15-71581", b)
    for u, w in P2B:
        k.bolt("01010-81020", (u, -416.0, w), up, "01643-31032", 20)
    for u, v in STR:                                                        # сетчатые фильтры с магнитами
        c, x = V(u, v, 0), SX

        def cover(b):
            plate(b, (0, 0, 0), X_, Y_, Z_, rpoly([(-61, -61), (61, -61), (61, 61), (-61, 61)], 12, 5), 8.0, [(i, j, 5.5) for i, j in SQ(97.5)], 0.8); rev(b, (0, 0, 7.5), Z_, [(0, 0), (39.0, 0), (38.0, 3.0), (36.5, 3.6), (0, 3.6)], 48, False)
        k.inst("cover", "14X-49-12340", ("cov5",), cover, c + Z_ * (PW + 22.0), Z_, x); k.oring("07000-72105", c + Z_ * (PW + 19.95), Z_, 54.8, 2.35)
        for i, j in SQ(97.5):
            k.bolt("01010-81025", c + SX * i + SY * j + Z_ * (PW + 30.0), Z_, "01643-31032", 15)

        def magnet(b):                                                      # стержень, тренога, сетка, магниты; z = w
            cyl(b, V(0, 0, 116), Z_, 4.0, 300.0, 20); FST.hex_body(b, L.mv((0, 0, 405.0)), L.dv(Z_), 13e-3 / 1.5, 7e-3, conv=HF._bl)
            rev(b, (0, 0, 0), Z_, [(43.0, 211.0), (44.5, 211.0), (44.5, 337.0), (53.8, 338.5), (53.8, 342.2), (59.0, 342.2), (59.0, 344.0), (43.0, 344.0)], 56); rev(b, (0, 0, 0), Z_, [(3.9, 209.0), (44.6, 209.0), (44.6, 211.2), (3.9, 211.2)], 48)
            for z in range(216, 336, 6):
                torus(b, (0, 0, z), Z_, 44.5, 0.9, 48, 6)
            for i in range(3):
                a = math.radians(90 + 120 * i); e = V(math.cos(a), math.sin(a), 0); pipe(b, fillet([e * 3.0 + Z_ * 372.0, e * 12.0 + Z_ * 372.0, e * 43.5 + Z_ * 342.0], 5.0), 2.6, 0.0, 10)
            rev(b, (0, 0, 0), Z_, [(3.9, 368.0), (8.0, 368.0), (8.0, 376.0), (3.9, 376.0)], 24)
            for i in range(4):
                z = 129.0 + 20.0 * i; rev(b, (0, 0, z), Z_, [(3.9, 0), (30.7, 0), (31.5, 0.8), (31.5, 13.2), (30.7, 14.0), (3.9, 14.0)], 48); rev(b, (0, 0, z + 13.98), Z_, [(3.9, 0), (12.0, 0), (12.0, 6.05), (3.9, 6.05)], 32)
            rev(b, (0, 0, 0), Z_, [(3.9, 122.0), (36.0, 122.0), (36.0, 124.0), (12.0, 124.0), (12.0, 129.1), (3.9, 129.1)], 48); FST.hex_body(b, L.mv((0, 0, 117.0)), L.dv(Z_), 13e-3 / 1.5, 5e-3, conv=HF._bl)
        k.inst("magnet", "14X-49-12310", ("mag",), magnet, c, Z_, x, "steel_light"); k.inst("spring", "14X-49-12320", ("sp10",), lambda b: spring(b, (0, 0, 344.0), Z_, 48.0, 1.9, 82.0, 4), c, Z_, x, "zinc")
    # сливной клапан 234-15-85300 (R.H.): местные x — вперёд, y — вверх, z — наружу
    o, a, x = V(248.0, -635.0, -PW - DVT), -Z_, -X_; IN = lambda *q, **w_: k.inst(*q, o, a, x, **w_); F = lambda i, j, h: o + x * i + Y_ * j + a * h

    def body(P):
        d = SD.extrude(SD.poly2d(P[:, :2], np.array(SD.hull_circles([(0, 0, 23.0), (-36, 0, 11.5), (36, 0, 11.5)]))), P[:, 2], 0.0, 12.0, 1.6); d = SD.smin(d, fc(P, (0, 0, 0), Z_, 20.0, 0.0, 50.0, 1.6), 3.0); d = SD.smin(d, fc(P, (0, 0, 27.0), -Y_, 19.0, 0.0, 29.0, 1.6), 3.0); d = np.maximum(d, -P[:, 2])
        return sub(d, fcyl(P, (0, 0, 0), Z_, 9.5, -5.0, 20.0), fcyl(P, (0, 0, 0), Z_, 13.9, 14.0, 60.0), fcyl(P, (0, 0, 27.0), -Y_, 11.2, 0.0, 40.0), fcyl(P, (0, 0, 30.0), Y_, 2.55, 0.0, 30.0), *[fcyl(P, (i, 0, 0), Z_, 5.5, -5, 20) for i in (-36, 36)], np.maximum(fcyl(P, (0, 0, 0), Z_, 17.0, -5.0, 2.5), -fcyl(P, (0, 0, 0), Z_, 12.6, -6, 5)))
    IN("drain_body", "6693-22-5610", ("dv11",), lambda b: sdf((-49, -32, -2), (49, 22, 52), 1.1, body), mat="steel", rho=CI)

    def dvalve(b):
        FST.stud(b, L.mv((0, 0, 37.0)), L.dv(Z_), 28.6e-3, 13e-3, conv=HF._bl); rev(b, (0, 0, 0), Z_, [(0, 12.0), (7.0, 12.0), (12.0, 15.4), (13.3, 15.4), (13.3, 18.0), (12.4, 18.0), (12.4, 21.0), (13.3, 21.0), (13.3, 24.0), (9.0, 25.0), (9.0, 35.5), (13.0, 37.2), (13.0, 39.0), (0, 39.0)], 40, False)
        rev(b, (0, 0, 0), Z_, [(0, 49.98), (14.0, 49.98), (14.0, 52.02), (16.2, 52.02), (16.2, 57.0), (14.6, 59.0), (0, 59.0)], 40, False); FST.hex_body(b, L.mv((0, 0, 58.98)), L.dv(Z_), 32e-3 / 1.5, 23e-3, conv=HF._bl)
    IN("drain_valve", "6693-22-5620", ("dv12",), dvalve, mat="zinc"); k.inst("pin", "04020-00514", ("pin14",), lambda b: FST.pin(b, L.mv((0, 0, 0)), L.dv(Z_), 2.5e-3, 14e-3, conv=HF._bl), F(0, 9.4, 30.0), Y_)
    k.plug("07040-12412", None, F(0, -29.0, 27.0), -Y_, 24, 13.0, 32, 7.6, R=18.4, fl=2.4); k.oring("07000-73028", F(0, 0, 1.2), a, 14.75, 1.5)
    for i in (-36.0, 36.0):
        k.bolt("01010-81025", F(i, 0, 12.0), a, "01643-31032", 0)
    for w, v in RV:                                                         # предохранительные клапаны 18: z — назад
        def relief(b):
            rev(b, (0, 0, 0), Z_, [(8.0, -9.0), (12.0, -9.0), (14.0, 0.05), (29.6, 0.05), (36.2, 0.05), (36.2, 3.0), (34.6, 3.2), (34.6, 5.0), (36.2, 5.2), (36.2, 8.0), (34.6, 8.2), (34.6, 10.0), (36.2, 10.2), (36.2, 13.0), (34.6, 13.2), (34.6, 15.0), (36.2, 15.2), (36.2, 19.4), (28.0, 19.4), (22.0, 9.0), (8.0, 9.0)], 56)
            rev(b, (0, 0, 0), Z_, [(0, -72.0), (3.0, -66.0), (7.0, -62.0), (9.0, -60.0), (9.0, -57.0), (4.0, -56.0), (4.0, 12.0), (12.0, 13.5), (12.0, 16.0), (0, 16.0)], 32, False)
        k.inst("relief_valve", "566-60-41300", ("rv",), relief, V(PU[1], v, w), X_, Z_); k.inst("spring", no("Spring", "566-60-41300"), ("rvs",), lambda b: spring(b, (0, 0, -56.0), Z_, 7.0, 1.1, 47.0, 7), V(PU[1], v, w), X_, Z_, "zinc")


def build_pan(coll, M):
    k = U(coll, M, F4); pan_parts(k); return k


# ================================================================== датчики, жгут, крышки (рис. 272); места — виды Y, K, Z, S 9JB03529
HN = "561-15-75822"
FR, FL, FB = -306.0, 324.0, 939.5                        # грани бобышек под скобы 28: правый борт, левый борт (площадка клапана), задний корпус
FE = 981.0                                              # грань ушка заднего корпуса под скобу 28 (разрез 9JB04221)
SB = 12.0                                                # ось разъёма над гранью бобышки (скоба 28)
VCON = {}                                                # разъёмы клапанов: заполняет valve_conns()


def valve_conns():
    """Торцы разъёмов клапанов на стороне жгута: [(клапан, точка, направление от клапана)]."""
    r = []
    for n, x, y, a, typ in VALVES:
        lu = typ == "75500"; a = nrm(a); up = V(0, 1, 0); b = np.cross(up, a); o = PX(x, y, V1); ae, ct = (51.6, 83.4) if lu else (52.0, 95.0)
        for j in ((-13.0,) if lu else (16.7, -13.0)):
            r.append((n, o + a * (ae + 6.0 + 44.0 + 0.05) + b * j + up * (ct + 8.52), a))
    return r


def clip(k, pn, bolt_pt, t, n, e, what="", cushion=None, bore=None, extra=0.0, bolt="01010-81020", host="case", sup=None):
    """Скоба с болтом и шайбой: bolt_pt — точка болта на опоре; e — от трубки к болту; extra — толщина деталей между опорой и скобой."""
    q = pn.split("-")[1]; D, d = int(q[1:3]), int(q[3:5]); n, e, t = nrm(n), nrm(e), nrm(t); e = nrm(e - t * (e @ t)); LL = D / 2 + max(d * 1.15 + 1.0, 9.0); c = V(bolt_pt) + n * (extra + D / 2 + 1.6) - e * LL
    h, _ = k.pclip(pn, c, t, n, e, cushion, None, 1.6, None, bore); k.bolt(bolt, h, n, "01643-31032")
    if host:
        hole(host, "M10 под скобу %s" % pn, bolt_pt, -n, 4.25, 24.0 if bolt == "01010-81020" else 34.0, what)
    return c


def bracket28(k, p, n, e, what, host="case", bolt="01010-81020", put_bolt=True):
    """Скоба разъёма 08193-21012: лист 3,2 со ступенью 2,8 и язычком; p — отверстие на бобышке, e — куда язычок."""
    def b(bm):
        ln = [(-10.0, 0.0), (26.5, 0.0), (30.5, 2.8), (52.0, 2.8)]
        L.strip(bm, ln, [3.5, 3.5], 20.0, 3.2, (0, 0, 0), X_, Z_, Y_, [(10.0, 0.0, 5.5)], outline=lambda S: rpoly([(0, -10), (24, -10), (32, -4.6), (S, -4.6), (S, 4.6), (32, 4.6), (24, 10), (0, 10)], [7.0, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 7.0], 5))
    k.inst("bracket", "08193-21012", ("br28",), b, p, n, e, "zinc")
    if put_bolt:
        k.bolt(bolt, V(p) + nrm(n) * 3.22, n, "01643-31032")
    if host:
        hole(host, "M10 под скобу 08193-21012", p, -nrm(n), 4.25, 24.0, what)


def tie_fit(k, Y, c, ax, e1, r):
    """Стяжка 08034-20414 по мотку: лента — по выпуклой оболочке ветвей провода Y (радиус r) в сечении через c, замок со стороны e1."""
    ax, e1 = nrm(ax), nrm(e1); e2 = np.cross(ax, e1); A = np.array(Y, float); A = np.concatenate([A[:-1] + (A[1:] - A[:-1]) * t for t in np.linspace(0, 1, 6, endpoint=False)]); A = A - V(c); A = A[(np.abs(A @ ax) < 3.6) & (np.linalg.norm(A, axis=1) < 20.0)]
    H = lambda g: np.array(SD.hull_circles([(float(a @ e1), float(a @ e2), r + g) for a in A], 20)); q, i = H(1.4), H(0.1); x1 = q[:, 0].max(); y1 = float(q[q[:, 0] > x1 - 0.3, 1].mean()); o = V(c) + e2 * y1; b = bmesh.new()
    plate(b, V(c) - ax * 2.4, e1, e2, ax, [tuple(t) for t in q], 4.8, [[tuple(t) for t in i]], 0.0); plate(b, o + e1 * (x1 - 0.2) - ax * 3.6, e2, ax, e1, rpoly([(-3.8, 0), (3.8, 0), (3.8, 7.2), (-3.8, 7.2)], 0.8, 2), 5.0, (), 0.4)
    plate(b, o + e1 * (x1 + 4.7) - ax * 2.4, e2, ax, e1, rpoly([(0.4, 0.2), (1.7, 0.2), (1.7, 4.6), (0.4, 4.6)], 0.3, 2), 9.0, (), 0.15); k.ob("band", "08034-20414", b, "black", PL)


def tie(k, c, ax, e1, h1, h2):
    """Стяжка 08034-20414 вокруг пучка h1 × h2 (полуразмеры по e1 и поперёк)."""
    ax, e1 = nrm(ax), nrm(e1); e2 = np.cross(ax, e1); r = min(h1, h2) * 0.98; b = bmesh.new()
    q = rpoly([(-h1 - 1.3, -h2 - 1.3), (h1 + 1.3, -h2 - 1.3), (h1 + 1.3, h2 + 1.3), (-h1 - 1.3, h2 + 1.3)], r + 1.3, 8); i = rpoly([(-h1, -h2), (h1, -h2), (h1, h2), (-h1, h2)], r, 8)
    plate(b, V(c) - ax * 2.4, e1, e2, ax, q, 4.8, [i], 0.3); plate(b, V(c) + e1 * (h1 + 1.1) - ax * 3.6, e2, ax, e1, rpoly([(-3.8, 0), (3.8, 0), (3.8, 7.2), (-3.8, 7.2)], 0.8, 2), 5.0, (), 0.4)
    plate(b, V(c) + e1 * (h1 + 6.0) - ax * 2.4, e2, ax, e1, rpoly([(0.4, 0.2), (1.7, 0.2), (1.7, 4.6), (0.4, 4.6)], 0.3, 2), 9.0, (), 0.15); k.ob("band", "08034-20414", b, "black", PL)


def wire(bm, P, r, pins=(), lam=22.0, rmin=0.0, seg=14, name=""):
    """Естественная линия провода; печатает наименьший радиус изгиба, если он меньше 4 диаметров."""
    Y = L.flex(spline(P, 3.0), pins, lam, 3.0, 12.0, 8.0, rmin or r * 4.0); R, at = L.bend(Y)
    if R < r * 4.0:
        print("ИЗГИБ %s: R %.1f мм при Ø%.1f в (%.0f, %.0f, %.0f)" % (name, R, 2 * r, *at))
    pipe(bm, Y, r, 0.0, seg); return Y


def tape(bm, Y, r, s0=0.0, ln=14.0):
    """Обмотка лентой у разветвления: по линии Y от начала s0 (меньше нуля — от конца)."""
    A = np.array(Y); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]); s = np.arange(s0 if s0 >= 0 else d[-1] + s0, (s0 if s0 >= 0 else d[-1] + s0) + ln + 0.1, 2.0)
    pipe(bm, [V([np.interp(q, d, A[:, i]) for i in range(3)]) for q in s], r, 0.0, 20)


def loops(c, e1, e2, e3, hl, hw, turns, pitch, start=0.0):
    """Точки мотка: turns витков вытянутой петли (полудлина hl по e1, полуширина hw по e2), шаг pitch по e3; начало — на верхней ветви."""
    P = []; n = 16
    for i in range(int(round(turns * n)) + 1):
        t = 2 * math.pi * (i / n + start); x, y = math.cos(t), math.sin(t); ex = hl * (1 if x > 1e-6 else -1 if x < -1e-6 else 0) * (abs(x) ** 0.55); P.append(V(c) + V(e1) * ex + V(e2) * hw * (abs(y) ** 0.8) * (1 if y > 0 else -1) + V(e3) * pitch * i / n)
    return P


def speed_sensor(k, p, a, out, path, con, cax, cup, name, tip):
    """Датчик скорости 7861-93-2330 по разрезу 9JB04221 (5 пкс/мм): tip — глубина кончика от грани бобышки (2 мм до цели: A — плита 71351, B — барабан 52671,
    задний — шестерня датчика); от кончика до фланца-шестигранника 67 мм, контргайка высотой 15,5, резьба по внешнему Ø на разрезе 24,0 ± 0,6 → M24 × 1,5 (ОЦЕНКА), стержень Ø21.
    Провод path, разъём (начало con, ось cax). Было: M22, одна глубина 58 мм на всех — кончик входил в цели на 4…8 мм."""
    b = bmesh.new(); a = nrm(a); p = V(p); z0 = 67.0 - tip; rv = lambda q, seg=44: rev(b, p, a, q, seg, False)
    FST.stud(b, L.mv(p + a * (z0 + 0.01)), L.dv(-a), 24e-3, (z0 + 33.0) * 1e-3, conv=HF._bl) if tip > 38 else FST.stud(b, L.mv(p + a * (z0 + 0.01)), L.dv(-a), 24e-3, (z0 + 28.0) * 1e-3, conv=HF._bl)
    e = -28.0 if tip <= 38 else -33.0; rv([(0, -tip), (9.6, -tip), (10.5, -tip + 0.9), (10.5, e + 0.5), (0, e + 0.5)], 40)
    hexp(b, p + a * 0.03, a, 27.7, 15.5, 0.0); hexp(b, p + a * z0, a, 27.7, 6.5, 0.0); rv([(0, z0 + 6.4), (12.0, z0 + 6.4), (12.0, z0 + 11.5), (10.0, z0 + 14.0), (0, z0 + 14.0)])
    q = p + a * (z0 + 9.6); rev(b, q, out, [(0, 6.0), (4.0, 6.0), (4.0, 17.0), (3.2, 20.0), (0, 20.0)], 24, False)
    Y = wire(b, [q + V(out) * 15.0, q + V(out) * 25.0] + [V(s) for s in path] + [V(con) - nrm(cax) * 9.0, V(con) - nrm(cax) * 0.5], 2.5, name=name, lam=12.0); connector(b, con, cax, cup, 15.0, 40.0, 12.0)
    k.ob("speed_sensor", "7861-93-2330", b, "black", 3800.0 if RB > 100 else ST * 0.5); hole("case" if abs(a[2]) > 0.5 else "rear", "M24 × 1,5 датчик скорости 7861-93-2330", p, -a, 11.25, 62.0, "Ø резьбы — ОЦЕНКА"); return Y


CLP = {}                                                # центры скоб жгута: заполняет sensors()


def sensors(k):
    up, F, R = V(0, 1, 0), V(-1, 0, 0), V(1, 0, 0); C = CLP; C.clear()
    # ---- скобы жгута: правый борт (болты v 287), верх фланцев, левый борт
    C["u579"] = clip(k, "04434-52310", (*TD.PAD_CLIP[2], -120), R, -Z_, -Y_, "вид Y u 579"); C["c"] = clip(k, "04434-51610", (*TD.PAD_CLIP[1], -120), R, -Z_, -Y_, "c"); C["u120"] = clip(k, "04434-51210", (*TD.PAD_CLIP[0], -120), R, -Z_, -Y_, "вид Y u 120")
    C["b"] = clip(k, "04434-52310", (812, 357, -101), R, Y_, Z_, "b, верх заднего фланца"); C["up"] = clip(k, "04434-51210", (812, 357, 101.5), R, Y_, -Z_, "верх заднего фланца, L.H.")
    e2 = nrm(V(0, -0.94, -0.342)); C["2"] = clip(k, "04434-53212", (881, 271.0, 110.0), nrm(np.cross(e2, X_)), X_, e2, "задний корпус, поз. 2 / 9", ("07095-40522", 22.9), host="rear")
    # гидротрансформатор: две скобы на проставках 17
    for key, pn, s0 in (("t1", "04434-51210", V(TD.TC_CLIP[0])), ("t2", "04434-50810", V(TD.TC_CLIP[1]))):           # прилив 71010; болт снаружи кабеля (вид Z); было: v 298,4, болт изнутри
        k.spacer("6144-11-5630", s0, up, 5.6, 9.0, 30.0); C[key] = clip(k, pn, s0, R, up, -Z_, "болт сквозь проставку 6144-11-5630", bolt="01010-81055", extra=30.0, host="tc")
    # левый борт: d (втулка 175-61-17240), e, f, нижняя, g
    s0 = V(579, 287, 165); k.spacer("175-61-17240", s0, Z_, 5.6, 10.0, 40.0); C["d"] = V(579, 287 - 18.5, 208.2 - 7.6)                  # петля — к корпусу, торец головки w 218 (вид сзади); кабель w 200 (вид Z)
    h, _ = k.pclip("04434-51210", C["d"], R, -Z_, up, None, None, 1.6, None, None); k.bolt("01010-81080", V(579, 287, 208.22), Z_, "01643-31032"); hole("case", "M10 под скобу 04434-51210", s0, -Z_, 4.25, 40.0, "d, втулка 175-61-17240 длиной 40 мм — ОЦЕНКА")
    C["e"] = clip(k, "04434-51010", (290, 187, 249), nrm(V(0.87, 0.48, 0)), Z_, -up, "e"); C["f"] = clip(k, "04434-51210", (93, 11.5, 295), up, Z_, F, "f"); C["lo"] = clip(k, "04434-50810", (93, -133, 295), up, Z_, F, "нижняя L.H.")
    C["g"] = clip(k, "04434-50810", (519, 120, 311.5), up, Z_, F, "g")
    # ---- крышки 18, 19, 20 и скобы под общими болтами
    b = bmesh.new(); prof = [(-273.2, 186.0), (-273.2, 151.0), (-315.0, 151.0), (-377.0, 42.0), (-377.0, -48.0)]                     # (w, v): наружная сторона листа 3,2
    L.strip(b, [(w, v) for w, v in prof], 5.0, 343.5, 3.2, (273.25, 0, 0), Z_, Y_, -X_, [(10.0, 126.75, 5.5), (10.0, -127.75, 5.5)],
            outline=lambda S: rpoly([(0, -171.75), (31.7, -171.75), (31.7, -131.3), (68.3, -131.3), (68.3, -171.75), (S, -171.75), (S, 171.75), (60, 171.75), (0, 158.0)], [3, 1, 6, 6, 1, 8, 8, 8, 6], 4)); k.ob("cover", "561-15-88120", b, "black")
    C["j"] = clip(k, "04434-51210", (401, 176, -270), up, -Z_, F, "j, вместе с крышкой 18", extra=3.2)
    k.bolt("01010-81020", (146.5, 176, -273.22), -Z_, "01643-31032"); hole("case", "M10 крышка 18", (146.5, 176, -270), Z_, 4.25, 24.0)
    b = bmesh.new(); u0, u1 = 156.0, 469.0; um = (u0 + u1) / 2; s_ = lambda v: 31.5 + 99.3 + (-8.5 - v) - 6.0                       # развёртка: по внутренним радиусам короче на два гиба
    out19 = lambda S: [(0, u0 - um), (0, 313 - um), (100, 313 - um), (108, 321 - um), (108, 338 - um), (100, 346 - um), (0, 346 - um), (0, u1 - um), (S - 175.0, u1 - um), (S - 175.0, 330 - um), (S - 204.0, 330 - um), (S - 204.0, 228 - um), (S - 170.0, 203 - um), (S - 77.0, 203 - um), (S - 73.0, 324 - um), (S - 114.0, 324 - um), (S - 114.0, 433 - um), (S, 433 - um), (S, u0 - um)]
    L.strip(b, [(298.0, 23.0), (298.0, -8.5), (394.3, -8.5), (394.3, -292.0)], 5.0, u1 - u0, 3.2, (um, 0, 0), Z_, Y_, X_, [(10.4, 205 - um, 5.5), (10.4, 392 - um, 5.5), (-13.0, 179 - um, 5.5), (-13.0, 374 - um, 5.5)], outline=out19); k.ob("cover", "561-15-78132", b, "black")
    for u, v, w in ((205, 12.6, 298.0), (392, 12.6, 298.0), (179, -279.0, 394.3), (374, -279.0, 394.3)):
        k.bolt("01010-81020", (u, v, w + 3.22), Z_, "01643-31032"); hole("case", "M10 крышка 19", (u, v, w), -Z_, 4.25, 24.0, "грань бобышки w %.0f" % w)
    b = bmesh.new(); L.strip(b, [(942.7, 259.0), (942.7, 225.0), (1008.0, 225.0), (1032.0, 201.0), (1032.0, 147.0)], 5.0, 132.6, 3.2, (0, 0, 0.7), X_, Y_, Z_, [(13.0, -55.7, 5.5), (13.0, 56.3, 5.5)], ends=(4.0, 6.0)); k.ob("cover", "561-15-78141", b, "black")
    C["n"] = V(0, 0, 0); q = (FB, 246.0, -55.0); e = Z_; LL = 4.0 + 12.5; c = V(q) + X_ * 5.6 - e * LL; k.pclip("04434-50810", c, up, X_, e); C["n"] = c
    for w in (-55.0, 57.0):
        k.bolt("01010-81020", (945.92, 246.0, w), X_, "01643-31032"); hole("rear", "M10 крышка 20", (FB, 246.0, w), -X_, 4.25, 24.0)
    bracket28(k, (FE, 205.0, -24.0), X_, Z_, "ушко заднего корпуса; место по w — ОЦЕНКА", host="rear")                       # рис. 272: своя скоба и свой болт; разрез: ушко v 193…217, грань u 981
    # ---- скобы разъёмов: правый борт (датчики 23, 24, датчик ГТР), левый борт (клапан выбора потока)
    RB_ = [((315, 32, FR), R), ((315, -30, FR), R), ((160, -29, FR), R), ((128, 100, -286.0), R)]
    for p, e in RB_:
        bracket28(k, p, -Z_, e, "правый борт")
    for p, e in (((273, -27, FL), F), ((371, -27, FL), R), ((316.5, -219, FL), F)):
        bracket28(k, p, Z_, e, "клапан выбора потока")
    # ---- датчики скорости 23
    wr = FR - SB; P2, P3 = V(345, -30, wr), V(186, -29, wr)
    mk = [loops((352, -37, -333.0), R, Y_, -Z_, 46.0, 9.0, 2.5, 5.6), loops((212, -38, -333.0), R, Y_, -Z_, 40.0, 9.0, 2.5, 5.6), loops((1006, 198.5, 2.0), -Z_, Y_, X_, 52.0, 5.0, 2.5, 5.2)]
    YB = speed_sensor(k, (354, 0, -308.1), -Z_, R, [(388, -6, -342), (401, -20, -340)] + [q for q in mk[0][1:]] + [(298, -38, -342.0), (302, -31, -335.5), (315, -30, -329.0), (331, -30, -321.5)], P2, R, -Z_, "датчик B", 308.1 - 267.0)
    YA = speed_sensor(k, (154, 0, -297.0), -Z_, R, [(194, -2, -338), (236, -8, -336), (256, -22, -333)] + mk[1][1:] + [(164, -40, -342.0), (155, -34, -336.0), (161, -29, -331.0), (171.5, -29, -325.5)], P3, R, -Z_, "датчик A", 297.0 - 261.5)
    YR = speed_sensor(k, (1000, 132.5, 0), up, -Z_, [(1001, 176, -36), (1003, 187, -56), (1006, 194, -62)] + mk[2][1:] + [(1018, 189, 60), (1012, 182, 71), (1002, 185, 84), (995, 193, 92), (993, 202, 87)], V(FE + SB, 205.0, 70.0), -Z_, X_, "задний датчик", 40.5)
    for u in (376, 340, 214, 188):
        tie_fit(k, YB if u > 300 else YA, V(u, -37.0 if u > 300 else -38.0, -340.0), R, Y_, 2.5)
    for w in (14, -28):
        tie_fit(k, YR, V(1011, 198.5, w), Z_, -Y_, 2.5)
    # ---- датчик давления 24 с угольником 25: ось угольника (47; 0), датчик под 45° назад-вниз
    n, c0 = -Z_, V(47, 0, -303.0); ds = nrm(V(1, -1, 0)); dt = nrm(V(1, 1, 0)); b = bmesh.new(); at = lambda h: c0 + n * h; FST.stud(b, L.mv(at(0.01)), L.dv(-n), 12e-3, 10.5e-3, conv=HF._bl); rev(b, c0, n, [(0, 0), (10.6, 0), (10.6, 1.6), (0, 1.6)], 40, False); hexp(b, at(1.62), n, 22.0, 9.0, 0.0)
    rev(b, c0, n, [(0, 10.4), (10.0, 10.4), (10.0, 30.2), (0, 30.2)], 40, False); o = bmesh.new(); plate(o, at(30.0), ds, dt, n, rpoly([(-15.5, -15.5), (15.5, -15.5), (15.5, 15.5), (-15.5, 15.5)], 3.0, 4), 28.0, (), 2.0); cut(o, [(at(44.0) + ds * 15.5, -ds, 5.1, 13.0), (at(44.0) + ds * 3.0, -ds, 2.5, 5.0)], 28)
    me = bpy.data.meshes.new("t"); o.to_mesh(me); o.free(); b.from_mesh(me); bpy.data.meshes.remove(me); k.ob("elbow", "561-15-76751", b, "zinc"); k.oring("17M-22-47820", c0 - n * 1.05, n, 7.05, 0.95); hole("case", "M12 × 1,5 угольник 561-15-76751", c0, -n, 5.3, 14.0, "фаска под кольцо 17M-22-47820 Ø16 × 2,1; ОЦЕНКА Ø")
    s0 = at(44.0) + ds * 15.5; b = bmesh.new(); FST.stud(b, L.mv(s0 + ds * 0.02), L.dv(-ds), 12e-3, 10.5e-3, conv=HF._bl); rev(b, s0, ds, [(0, 0.03), (10.5, 0.03), (10.5, 1.8), (0, 1.8)], 40, False); hexp(b, s0 + ds * 1.82, ds, 24.0, 9.0, 0.0)
    rev(b, s0, ds, [(0, 10.6), (12.6, 10.6), (13.6, 11.6), (13.6, 30.0), (12.0, 32.0), (7.0, 32.5), (7.0, 40.0), (5.2, 41.0), (5.2, 50.0), (4.2, 51.0), (0, 51.0)], 40, False); s1 = s0 + ds * 50.0
    P1 = V(341, 32, wr); wire(b, [s1 - ds * 4, s1 + ds * 8, (134, -84, -346), (152, -87, -345), (172, -72, -345), (190, -52, -347), (208, -47, -349), (232, -58, -350), (258, -69, -350), (281, -60, -351), (293, -30, -352), (296, 0, -351), (300, 22, -342), (314, 32, -328), (330, 32, wr - 1), P1 - R * 0.5], 2.6, name="датчик 24", lam=16.0)
    connector(b, P1, R, -Z_, 15.0, 40.0, 12.0); k.ob("pressure_sensor", "561-15-78160", b, "black", PL)
    clip(k, "04434-50610", (73.9, 78.7, -284.0), R, -Z_, -Y_, "поз. 8: держит провод датчика ГТР (другая группа)")
    C["h"] = clip(k, "04434-51210", (328, 75.0, -290.0), R, -Z_, Y_, "h")


def harness(k):
    """Жгут 561-15-75822: ствол, ветви, разъёмы — один объект; наземный наконечник p с болтом."""
    C = CLP; R, F, up = V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0); bm = bmesh.new(); pin = lambda key, d: (C[key], d); t2 = nrm(np.cross(nrm(V(0, -0.94, -0.342)), X_)); t2 = t2 if t2[2] > 0 else -t2
    # ствол Ø23: от муфты двух круглых разъёмов (L.H.) через верх заднего фланца к правому борту. На листе 9JB03529 агрегат без опор и петля висит ниже (до u 1032, v 52);
    # в машине там опора 561-16-62131 (до v 81,5) и ребро кронштейна рамы 561-46-82552 (с u 1017): петля идёт над опорой и перед ребром, длина до скобы 2 — 712 мм (по листу 729)
    J = V(835, 139, 521)
    T1 = wire(bm, [J - V(78, -20, 0) , J, (880, 100, 535), (925, 66, 540), (972, 78, 530), (998, 112, 494), (997, 160, 448), (978, 216, 386), (948, 262, 304), (917, 274, 206), C["2"] + t2 * 32, C["2"], C["2"] - t2 * 32, (899, 332, 45), (899, 344, -5), (893, 356, -55), (873, 368, -102), (846, 372, -122), C["b"], (775, 367, -127), (720, 349, -133), (670, 327, -137.5), (625, 314, -136.5), C["u579"], (500, 311, -133), (420, 310.5, -133), (345, 309, -131.5), (330, 308, -130)], 11.3, [pin("2", t2), pin("b", R), pin("u579", R)], 60.0, 55.0, 24, "ствол Ø23")
    T2 = wire(bm, [(350, 309, -131.8), C["c"], (250, 306.5, -129), (180, 305.6, -128), (140, 305.5, -127.7)], 7.9, [pin("c", R)], 40.0, 40.0, 20, "ствол Ø16")
    T3 = wire(bm, [(160, 305.5, -127.8), C["u120"], (70, 313, -128.5), (15, 327, -131), (-50, 350, -136), C["t1"] + R * 30 - up * 1.5, C["t1"], C["t1"] - R * 14], 5.9, [pin("u120", R), (C["t1"] + R * 9, R), pin("t1", R), (C["t1"] - R * 9, R)], 40.0, 30.0, 18, "ствол Ø12")
    T4 = wire(bm, [C["t1"] - R * 2, C["t1"] - R * 40, C["t2"], C["t2"] - R * 12], 3.9, [pin("t2", R)], 24.0, 16.0, 16, "ствол Ø8")
    for Y, r, s, ln in ((T1, 12.3, -16, 14), (T2, 8.9, -14, 13), (T3, 6.8, -12, 11), (T1, 12.4, 4, 40)):
        tape(bm, Y, r, s, ln)
    # два круглых разъёма к проводке машины
    for v, vm in ((225.0, 172.0), (160.0, 148.0)):
        c = V(680, v, 521); wire(bm, [c - R * 6, c + R * 14, (725, (v * 0.62 + vm * 0.38), 521), (762, vm - 2, 521), (790, 151.5 + (3 if v > 200 else -3), 521), (806, 146.5 + (2 if v > 200 else -2), 521)], 7.9, (), 26.0, 26.0, 18, "к разъёму v %.0f" % v)
        q = c + F * 0.0; rev(bm, q, F, [(0, -4.0), (12.0, -4.0), (12.0, 0.0), (17.0, 0.0), (18.0, 1.0), (18.0, 8.0), (16.5, 9.0), (16.5, 13.0), (19.4, 14.0), (20.4, 15.0), (20.4, 50.0), (19.4, 51.0), (17.0, 51.0), (17.0, 72.0), (21.5, 72.0), (21.5, 76.0), (17.5, 76.0), (17.5, 93.0), (16.5, 94.0), (14.5, 94.0), (14.5, 80.0), (0, 80.0)], 48, False)
        for i in range(36):                                                 # накатка гайки
            a = 2 * math.pi * i / 36; e = V(0, math.cos(a), math.sin(a)); cyl(bm, q + F * 16.5 + e * 20.3, F, 1.0, 33.0, 6)
        for s in (-1, 1):
            FST.bolt(bm, L.mv(q + F * 4.5 + Z_ * s * 9.0 + up * 17.6), L.dv(up), 4e-3, 10e-3, conv=HF._bl)
        for i in range(7):
            a = 2 * math.pi * i / 7; cyl(bm, q + F * 79.5 + V(0, math.cos(a), math.sin(a)) * 8.5, F, 1.2, 11.0, 10)
    # ветви клапанов: 15 разъёмов
    for i, (n, p, a) in enumerate(valve_conns()):
        connector(bm, p + a * 30.0, -a, -up, 17.0, 30.0, 13.2); q = p + a * 30.0; ut = q[0] + a[0] * 26 + 26.0 + (7 if i % 2 else 0) + {"1": 22.0, "LU": 12.0, "H": -4.0}.get(n, 0.0); wt = -133.0 if ut > 335 else -128.8; vt = 311.0 if ut > 335 else 306.5; wo = min(q[2] + a[2] * 18, wt - 24.0)
        wire(bm, [q - a * 4, q + a * 10, V(q[0] + a[0] * 18, q[1] - 12, min(q[2] + a[2] * 18, wo)), V(q[0] + a[0] * 22 + 2, q[1] - 45, min(q[2] + a[2] * 20, wo - 2)), V(ut - 24, vt + 46, wt - 25), V(ut - 10, vt + 17, wt - 16), V(ut + 6, vt + 3, wt - 4), V(ut + 24, vt, wt)], 2.4, (), 18.0, 12.0, 12, "к клапану %s" % n)
    # масса p на седле
    g = PX(1378, 819, V1); wire(bm, [(505, 311, -133), (488, 317, -139), (466, 334, -143), (450, 353, -132), (442, 358.5, -100), (439.8, 357, -60), g + V(0, 2.8, -34), g + V(0, 2.8, -23)], 2.0, (), 14.0, 9.0, 12, "масса"); plate(bm, g + up * 0.02, X_, Z_, up, [(9 * math.cos(t), 9 * math.sin(t)) for t in np.linspace(math.radians(-62), math.radians(242), 26)] + [(-2.9, -14.0), (2.9, -14.0)], 1.6, [(0, 0, 5.3)], 0.2); rev(bm, g + V(0, 2.8, -12.4), -Z_, [(0, 0), (2.8, 0), (2.8, 13.0), (0, 13.0)], 16, False)
    k.bolt("01010-81020", g + up * 1.65, up, "01643-31032")
    # ветви гидротрансформатора: вилки входят в разъёмы клапана снаружи (TD.TC_CONN); на листах 9JB03517 / 9JB03529 седла 561-13-76950 нет, там всё это на 51 мм ниже
    t1, t2_ = C["t1"], C["t2"]; vc, wf = TD.TC_CONN["v"], TD.TC_CONN["w"] - 0.8
    for i, u in enumerate(TD.TC_CONN["u"][::-1]):
        m = V(u, vc, wf); connector(bm, m - Z_ * 22, Z_, -up, 16.0, 22.0, 13.2); b0 = -28.0 - 17.0 * i
        s = [t1 + V(b0 + 14, 0, 0), t1 + V(b0 - 4, 2.5, -1.5)] if i < 3 else [t2_ + V(11, 0, 0), t2_, t2_ - R * 16, t2_ + V(-31, 9, -2), t2_ + V(-38, 30, -5)]
        wire(bm, s + ([(0.55 * (t1[0] + b0 - 14) + 0.45 * u, 396, t1[2] - 6)] if i < 3 else []) + [(u - (0 if i < 3 else 5), 436, t1[2] - 10), (u, 468, t1[2] - 3), m - Z_ * 35 - up * 1.5, m - Z_ * 24], 2.4, [pin("t2", R)] if i == 3 else (), 16.0, 12.0, 12, "ГТР %d" % i)
    # ветвь датчика заднего корпуса (скоба n)
    E3 = V(FE + SB, 205.0, 30.0); connector(bm, E3 - Z_ * 34.0, Z_, -X_, 15.0, 34.0, 12.0)
    wire(bm, [(897, 346, 14), (899, 343, -8), (905, 332, -30), (918, 310, -52), (935, 285, -66), C["n"] + up * 18, C["n"], C["n"] - up * 18, (950, 219, -71), (966, 211, -66), (982, 207, -57), (991, 206.5, -47), (998.6, 206, -36), (999.4, 206, -24), (998.2, 205.5, -13), (993.5, 205, -6), (993, 205, -1)], 3.9, [pin("n", up), (V(999.4, 206, -30), Z_), (V(999.2, 206, -17), Z_)], 12.0, 8.0, 14, "ветвь n")
    # правая ветвь j → h: датчики B, 24, A и датчик ГТР
    wr = FR - SB; B1 = wire(bm, [(470, 311, -133), (445, 310, -137), (427, 303, -158), (421, 285, -205), (419.6, 250, -252), (419.5, 215, -275), C["j"], (419.5, 140, -281), (422, 105, -290), (421, 80, -299), (406, 60, -302), (375, 56.6, -298.5), C["h"], (305, 56.5, -297.6)], 5.9, [pin("j", up), pin("h", R)], 26.0, 26.0, 18, "ветвь j–h"); tape(bm, B1, 6.8, -12, 11)
    for a, P in ((V(381, 32, wr), [(405, 64, -296), (428, 56, -304), (437, 42, -314), (430, 33, wr), (420, 32, wr), (413, 32, wr)]), (V(385, -30, wr), [(408, 66, -295), (432, 58, -303), (448, 36, -315), (453, 6, -322), (448, -20, wr - 2), (434, -30, wr), (424, -30, wr), (417, -30, wr)]),
                 (V(226, -29, wr), [(330, 56, -298), (306, 54, -300), (293, 38, -312), (288.5, 8, -316), (284, -18, wr + 1), (271, -28.6, wr), (258, -29, wr)]), (V(194, 100, -298.0), [(330, 57, -297.8), (302, 57.5, -298), (283, 64, -298), (264, 84, -298), (247, 97, -298), (234, 100, -298), (226, 100, -298)])):
        connector(bm, a + R * 34.0, F, Z_, 15.0, 34.0, 12.0); wire(bm, P, 2.6, (), 14.0, 10.0, 12, "разъём (%.0f, %.0f)" % (a[0], a[1]))
    # левая ветвь: верх фланца → d → e → f → нижняя; ветвь g
    LH1 = wire(bm, [(899.5, 326, 66), (897, 334, 88), (882, 352, 108), (855, 362, 118), C["up"], (770, 357, 120), (735, 340, 131), (690, 306, 152), (645, 281, 176), C["d"] + V(22, 3, -7), C["d"], (525, 262, 208), (470, 258.5, 217), (405, 250, 229), (345, 233, 243), C["e"], (240, 178, 262), (185, 145, 274), (140, 95, 291), (117, 50, 301), C["f"], C["f"] - up * 32], 4.9, [pin("up", R), pin("d", R), pin("e", nrm(V(0.87, 0.48, 0))), pin("f", up)], 34.0, 30.0, 18, "ветвь L.H.")
    pipe(bm, [C["f"] + up * s for s in (13, 6, 0, -6, -13)], 5.95, 0.0, 20); pipe(bm, [C["d"] + R * s for s in (16, 8, 0, -8, -16)], 5.95, 0.0, 20); pipe(bm, [C["up"] + R * s for s in (16, 8, 0, -8, -16)], 5.95, 0.0, 20)
    wl = FL + SB; A7, A5, A6 = V(207, -26, wl), V(260, -219, wl), V(437, -26, wl)
    wire(bm, [C["f"] - up * 18, C["f"] - up * 60, (103, -70, 309), (101, -90, 311.5), (100, -112, 308), C["lo"], (110, -165, 303), (118, -196, 311), (140, -214, 326), (170, -219, wl), (212, -219, wl), (229, -219, wl)], 3.9, [pin("lo", up), (V(101, -90, 311.5), up)], 24.0, 16.0, 14, "ветвь к A5"); connector(bm, A5 + F * 34, R, Z_, 15.0, 34.0, 12.0)
    wire(bm, [C["f"] - up * 2, C["f"] - up * 18, (117, -26, 312), (133, -27, 328), (152, -26, wl), (176, -26, wl)], 2.6, (), 14.0, 10.0, 12, "к датчику 24 рис. 270"); connector(bm, A7 + F * 34, R, Z_, 15.0, 34.0, 12.0)
    wire(bm, [(566, 264.8, 202.0), (556, 261, 206), (546, 253, 213), (537, 231, 232), (535.5, 190, 270), (535.5, 150, 303), C["g"], (535.5, 85, 319), (532, 45, 325), (520, 8, 332), (502, -17, wl), (486, -26, wl), (468, -26, wl)], 3.9, [pin("g", up)], 24.0, 16.0, 14, "ветвь g"); connector(bm, A6 + R * 34, F, Z_, 15.0, 34.0, 12.0)
    tie(k, V(311, 56.5, -297.6), R, Y_, 7.9, 7.9); k.ob("wiring_harness", HN, bm, "hose", PL)


def build_sensors(coll, M):
    k = U(coll, M, F5); sensors(k); harness(k); return k


# ================================================================== трубы (рис. 290)
# Труба 1 — на порт M клапана выбора (252,5; −152; w 388). Блоки труб 7 и 12 — на задние площадки поддона с предохранительными клапанами: шаг болтов 88 × 75 совпал
# на рис. 290 и на виде сзади, болты 125 и 75 мм дают в площадку 16…17 мм. Общая ось стыка «a» — (802; w 415): блок 7 по u, труба 1 по w.
TU, TV, TW = 749.0 + 53.0, -550.0, 423.0                # ось трубы 7 и коллектора (u, v), ось стыка a (w)
T12, TJ, TA = 925.0, 138.0, -443.0                       # ось трубы 12 (u); стык муфты 17 (w); стык муфты 18 (v)


def solid(paths):
    """Сплошное тело из прутков [(точки, r)] — объединения по одному."""
    q = None
    for P, r_ in paths:
        b = bmesh.new(); pipe(b, P, r_, 0.0, 48); q = b if q is None else boolm(q, b, "UNION")
    return q


def ring_cut(bm, c, a, r0, r1, dp):
    o = bmesh.new(); rev(o, V(c) + nrm(a) * -1.0, a, [(r0, 0), (r1, 0), (r1, dp + 1.0), (r0, dp + 1.0)], 64); return boolm(bm, o)


def ring_weld(bm, c, a, r_, leg, h=None, n=72):
    """Шов вокруг трубы радиуса r_ с осью a через c; h(вектор от оси) — высота основания вдоль a (седло на коллекторе)."""
    x, y, a = L.frame(a); c = V(c); q = [x * math.cos(2 * math.pi * i / n) + y * math.sin(2 * math.pi * i / n) for i in range(n)]; h = h or (lambda e: 0.0)

    def foot(p, d):
        e = p - c; e = e - a * (e @ a) + d; return c + e + a * h(e)
    loop_weld(bm, [c + e * r_ + a * h(e * r_) for e in q], q, a, leg, foot)


def coupling(k, pn, c, a, D, lug):
    """Муфта 07332: гильза с раструбами, две прокладки 07332-5…, два хомута из полуколец с шарниром и болтом 07332-6…; c — стык, a — ось, lug — куда болты."""
    a, lug = nrm(a), nrm(lug); R = D / 2; code = pn.split("-")[1][1:]

    def sleeve(b):
        rev(b, (0, 0, 0), Z_, [(R + 0.6, -27.0), (R + 6.6, -36.0), (R + 10.4, -36.0), (R + 10.4, -33.4), (R + 7.4, -31.8), (R + 4.1, -28.6), (R + 4.1, -9.0), (R + 5.4, -7.0), (R + 5.4, 7.0), (R + 4.1, 9.0), (R + 4.1, 28.6), (R + 7.4, 31.8), (R + 10.4, 33.4), (R + 10.4, 36.0), (R + 6.6, 36.0), (R + 0.6, 27.0)], 64)

    def gasket(b):
        rev(b, (0, 0, 0), Z_, [(R + 0.05, 28.2), (R + 0.9, 27.7), (R + 6.4, 36.05), (R + 6.4, 38.9), (R + 0.05, 38.9)], 64)

    def clamp(b):
        ro, xb = R + 14.5, R + 14.5 + 8.0

        def fn(P):
            q, z = np.hypot(P[:, 0], P[:, 1]), P[:, 2] - 35.4; d = SD.smax(q - ro, np.abs(z) - 7.6, 2.0); cy = np.hypot(P[:, 0] + ro + 1.5, P[:, 1])
            d = SD.smin(d, SD.smax(np.maximum(np.abs(P[:, 0] - xb + 5.0) - 13.0, np.abs(P[:, 1]) - 13.0), np.abs(z) - 6.6, 1.8), 3.0); d = SD.smin(d, SD.smax(cy - 5.6, np.abs(z) - 7.6, 1.5), 2.0)
            d = np.maximum(d, -np.maximum(q - (R + 11.0), np.abs(z) - 3.7))
            d = np.maximum(d, -np.maximum(np.abs(P[:, 1]) - 4.6, -P[:, 0] + 5.0)); return np.maximum(d, -(np.hypot(P[:, 0] - xb, z) - 4.4))
        o = L.sdf((-ro - 9.0, -ro - 2.0, 26.0), (xb + 10.0, ro + 2.0, 45.0), 1.0, fn); cut(o, [((0, 0, 50.0), -Z_, R + 1.2, 40.0), ((0, 0, 20.0), Z_, R + 8.3, 15.4)], 64); me = bpy.data.meshes.new("t"); o.to_mesh(me); o.free(); b.from_mesh(me); bpy.data.meshes.remove(me)
        FST.bolt(b, L.mv((xb, 13.05, 35.4)), L.dv(Y_), 8e-3, 38e-3, conv=HF._bl); FST.nut(b, L.mv((xb, -13.05, 35.4)), L.dv(-Y_), 8e-3, conv=HF._bl); rev(b, (-ro - 1.5, 0, 27.0), Z_, [(0, 0), (3.6, 0), (3.6, 0.7), (0, 0.7)], 20, False); rev(b, (-ro - 1.5, 0, 43.05), Z_, [(0, 0), (3.6, 0), (2.6, 1.2), (0, 1.2)], 20, False)
    k.inst("coupling", pn, ("cpl", pn), sleeve, c, a, lug, "zinc")
    for s in (1, -1):
        k.inst("gasket", "07332-5" + code, ("cplg", pn), gasket, c, a * s, lug, "rubber", RB); k.inst("clamp", "07332-6" + code, ("cplc", pn), clamp, c, a * s, lug, "zinc")


def taper_plug(k, p, a):
    """Коническая пробка 07042-70108: резьба 1/8″ (Ø9,7 — ОЦЕНКА), шестигранник."""
    def b(bm):
        FST.stud(bm, L.mv((0, 0, -9.0)), L.dv(Z_), 9.7e-3, 10.0e-3, conv=HF._bl); hexp(bm, (0, 0, 1.02), Z_, 13.0, 7.0, 0.0)
    k.inst("plug", "07042-70108", ("tpl",), b, p, a, None, "zinc")


def tubes(k):
    up, u0 = V(0, 1, 0), 749.0; box = lambda b, o, ex, ey, n, q, t, rc=3.0: plate(b, o, ex, ey, n, rpoly(q, rc, 4), t, (), 1.2)
    rc = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # ---- труба 1: блок 83 × 95 × 70 на порт M, труба Ø60,5 назад и вниз к муфте 18
    m = V(252.5, -152.0, QM); wc = TW; ub = 302.5; bm = bmesh.new(); box(bm, (0, 0, QM), X_, Y_, Z_, rc(219.5, ub, -199.5, -104.5), 70.0)
    boolm(bm, solid([(fillet([(ub - 2.0, -152.0, wc), (TU, -152.0, wc), (TU, TA + 2.0, wc)], 75.0), 30.25)]), "UNION"); boolm(bm, solid([(fillet([(ub - 18.0, -152.0, wc), (TU, -152.0, wc), (TU, TA + 1.0, wc)], 75.0), 26.35)]))
    cut(bm, [((TU, TA + 2.0, wc), Y_, 26.35, 4.0), (m, Z_, 24.0, 40.0), ((228.5 + 57.0, -152.0, wc), -X_, 22.0, 57.0), ((252.5, -104.5, wc), -Y_, 4.45, 30.0), ((252.5, -104.5, wc), -Y_, 7.1, 1.9)] + [((m[0] + i, m[1] + j, QM + 70.0), -Z_, 6.75, 72.0) for i in (-18.0, 18.0) for j in (-35.0, 35.0)], 40)
    ring_cut(bm, m, Z_, 27.1, 30.2, 2.45); ring_weld(bm, (ub, -152.0, wc), X_, 30.6, 4.0); k.ob("tube", "561-61-83821", bm, "black"); k.oring("07000-B2055", m + Z_ * 1.22, Z_, 28.7, 1.2)
    for i in (-18.0, 18.0):
        for j in (-35.0, 35.0):
            k.bolt("01010-81290", m + V(i, j, 70.0), Z_, "01643-31232", 0)
    k.plug("07040-11007", "07002-61023", (252.5, -104.5, wc), up, 10, 9.0, 14, 6.0)
    # ---- труба 7: блок, труба Ø48,6 к коллектору Ø89,1, патрубок a Ø60,5 вверх, боковой патрубок Ø48,6 к муфте 17
    w7, w12 = RV[0][0], RV[1][0]; bm = bmesh.new(); box(bm, (u0, 0, 0), Z_, Y_, X_, rc(w7 - 52.5, w7 + 52.5, TV - 52.5, TV + 52.5), 106.0); ax = lambda w: V(TU, TV, w); cw = 295.0; sw = 335.0
    side = lambda e, d: fillet([(T12, TV, TJ + 2.0 + e), (T12, TV, sw), (TU + d, TV, sw)], 61.0)
    boolm(bm, solid([([ax(w7 + 50.0), ax(cw + 3.0)], 24.3), ([ax(cw), ax(533.0)], 44.55), ([V(TU, TV, TW), V(TU, TA - 2.0, TW)], 30.25), (side(0.0, 0.0), 24.3)]), "UNION")
    boolm(bm, solid([([ax(w7 + 24.0), ax(cw + 8.0)], 20.6), ([ax(cw + 6.0), ax(534.0)], 40.35), ([V(TU, TV, TW), V(TU, TA - 1.0, TW)], 26.35), (side(1.0, 0.0), 20.6)]))
    cut(bm, [((T12, TV, TJ + 2.0), Z_, 20.6, 4.0), ((u0, TV, w7), X_, 22.0, 84.0), ((TU, TV, w7 + 46.0), -Z_, 20.6, 46.0), ((TU + 22.0, TV + 52.5, w7), -Y_, 6.45, 45.0), ((TU + 22.0, TV + 52.5, w7), -Y_, 9.1, 1.9), ((TU - 27.0, TV - 52.5, w7), Y_, 4.3, 40.0)] + [((u0 + 106.0, TV + j, w7 + i), -X_, 6.75, 108.0) for i, j in SQ(*RVB)], 40)
    ring_cut(bm, (u0, TV, w7), X_, 42.1, 45.6, 2.45); ring_weld(bm, ax(w7 + 52.5), Z_, 24.7, 5.0); ring_weld(bm, ax(cw), Z_, 24.7, 5.0)
    sad = lambda e: math.sqrt(max(44.55 ** 2 - (e @ e - e[2] ** 2), 0.0)); ring_weld(bm, (TU, TV, TW), Y_, 30.6, 5.0, sad); ring_weld(bm, (TU, TV, sw), X_, 24.7, 5.0, sad)
    k.ob("tube", "561-61-8A330", bm, "black")
    # ---- труба 12: блок 56,5, труба Ø48,6 назад и влево к муфте 17
    bm = bmesh.new(); t12 = 56.5; box(bm, (u0, 0, 0), Z_, Y_, X_, rc(w12 - 52.5, w12 + 52.5, TV - 52.5, TV + 52.5), t12); pth = lambda a, e: fillet([(u0 + t12 - a, TV, w12), (T12, TV, w12), (T12, TV, TJ - 2.0 + e)], 73.0)
    boolm(bm, solid([(pth(2.0, 0.0), 24.3)]), "UNION"); boolm(bm, solid([(pth(t12 - 10.0, 1.0), 20.6)]))
    cut(bm, [((u0, TV, w12), X_, 22.0, 30.0), ((u0 + 27.0, TV - 52.5, w12), Y_, 4.3, 40.0)] + [((u0 + t12, TV + j, w12 + i), -X_, 6.75, t12 + 2.0) for i, j in SQ(*RVB)], 40)
    ring_cut(bm, (u0, TV, w12), X_, 42.1, 45.6, 2.45); ring_weld(bm, (u0 + t12, TV, w12), X_, 24.7, 5.0); k.ob("tube", "561-61-8A320", bm, "black")
    for w, pn, t in ((w7, "01011-81225", 106.0), (w12, "01010-81275", t12)):
        k.oring("07000-72085", (u0 + 1.22, TV, w), X_, 43.8, 1.2)
        for i, j in SQ(*RVB):
            k.bolt(pn, (u0 + t, TV + j, w + i), X_, "01643-31232", 0)
    taper_plug(k, (TU - 27.0, TV - 52.5, w7), -Y_); taper_plug(k, (u0 + 27.0, TV - 52.5, w12), -Y_); k.plug("07040-11409", "07002-61423", (TU + 22.0, TV + 52.5, w7), up, 14, 11.0, 19, 8.0)
    coupling(k, "07332-11400", (T12, TV, TJ), Z_, 48.6, -X_); coupling(k, "07332-12000", (TU, TA, TW), Y_, 60.5, -Z_)


def build_tubes(coll, M):
    k = U(coll, M, F6); tubes(k); return k


def build_tx_ctrl(coll, M):
    """Всё наружное навесное КПП: рис. 268, 269 (седло, клапаны, фильтр), 270, 271, 272, 290. Отверстия соседей — в HOLES."""
    HOLES.clear(); r = [f(coll, M) for f in (build_valves, build_selector, build_pan, build_sensors, build_tubes)]; return r
