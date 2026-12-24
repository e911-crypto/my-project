"""Топливный бак (D0100) и гидробак (H0100) Komatsu HD785-7 с креплением к раме.

Каталог: D0100-016001A (рис. 197), 016002 (198), 016003 (199), 016004A (200), 016006 (202), 016007 (рис. 204), M3310-003001A (рис. 678) — топливный бак
561-04-81118 на правом борту; H0100-011001B (рис. 351), 011002 (352), 011026 (376), 011029A (рис. 379) — гидробак 561-84-8A561 на левом борту.
Перестроен 22.12.2026: места баков — лист 9JY03222 (стр. 208), стр. 220 при 1,96 мм/пкс, фото IMG_1621 / 1584 / 1619; крепление — по рис. 204 и 379.
Все размеры, источники и точность: docs/measure/tanks_fuel_hydraulic.md, раздел «Перестройка 22.12.2026» (строки П1…П40).
Баки строятся сразу в осях сцены (Blender: X = x машины, Y = −z, Z = y от грунта); точка входа — build_tanks(coll, M).

Как держится бак (для механика): бак висит на двух цапфах в гнёздах кронштейнов, прижатых к лонжерону сквозными болтами 561-46-62570 М20 × 290;
цапфу держит крышка с полукруглым вырезом на двух болтах. Снизу бак удерживает нижний кронштейн на передней грани «живота» рамы через резиновые
втулки: они не дают баку качаться на цапфах. Ослабли болты крышки — цапфа стучит и разбивает гнездо; разрушена нижняя втулка — бак качается,
рвёт рукава и трубки, трескаются швы у цапф.
Не построены: клапан подъёма, трубопроводы гидробака (рис. 353–378), топливные трубопроводы D0200, ступени лестницы 561-54-8A901 (рис. 678 поз. 2–11).
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame_dims as FD  # noqa: E402
import hd785_fuelpump_in as HPI  # noqa: E402

RHO_ST, RHO_RB = 7850.0, 1200.0
X_RAIL_O, X_RAIL_I = FD.RAIL_R_XO, FD.RAIL_R_XI    # наружная и внутренняя стенки лонжерона, 0,788 / 0,605
# ---- топливный бак [П1…П6] (мм): x — модуль расстояния от оси машины, знак борта задаётся s. Было: x 1000…1870, z −120…1080, y 860…2160
FT = dict(s=-1, x0=874.0, x1=1874.0, z0=-20.0, z1=1030.0, y0=970.0, y1=2270.0, t=6.0, r=40.0, xt=974.0, Rt=40.0, Lt=122.0,
          trun=((-20.0, 2002.0, -1), (1030.0, 2002.0, 1)), notch=(68.0, 150.0))   # notch — уступ верхнего внутреннего ребра (рис. 197, 198)
# ---- гидробак [П10…П14]. Было: x 1000…1700, z −120…530, y 970…1930
HT = dict(s=1, x0=850.0, x1=1517.0, z0=-100.0, z1=505.0, y0=1106.0, y1=2004.0, t=6.0, r=30.0, xt=950.0, Rt=30.0, Lt=76.0,
          trun=((-100.0, 1917.0, -1), (505.0, 1917.0, 1)))
PAD = (1167.0, 478.0, 21.0, 15.5)                                                 # колодка на крыше бака: x, z, высота, полушаг резьб М12 [П40]
CLB = (1229.0, 1912.0, 65.4)                                                      # прилив на задней стенке: x, y, вылет [П41]
CH = (218.0, 247.5)                                # скос верхней наружной кромки гидробака (x, y) [П13]
FRAME_HOLES, HOIST_HOLES = [], []                  # отверстия рамы — в hd785_frame_dims (TANK_L, TANK_R, TANK_SHORT); здесь только для старых сценариев


class _F:
    """Оси машины (x, z, y) мм → Blender; интерфейс p(), как у hd785_fuelpump_in.PF, для его помощников."""
    U, V, W = Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))

    @staticmethod
    def p(x, z=0.0, y=0.0):
        return Vector((x / 1000.0, -z / 1000.0, y / 1000.0))


P = _F()
X, Zf, Yu = P.U, P.V, P.W                           # x машины, z вперёд, y вверх — в Blender


def _obj(coll, M, tag, pn, bm, mat="steel", rho=RHO_ST, mass=None):
    o = HPI._obj(coll, M, tag, pn, bm, mat, rho)
    if mass is not None:
        o["mass"] = float(mass)
    return o


def _rrect(x0, x1, z0, z1, r, n=6):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0.0), (x0 + r, z1 - r, 90.0), (x0 + r, z0 + r, 180.0), (x1 - r, z0 + r, 270.0)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def _prism(bm, poly, y0, y1, inv=False):
    """Призма: контур poly [(x, z)] мм, по высоте y0…y1. inv — грани наизнанку (поверхность полости)."""
    A = [bm.verts.new(P.p(x, z, y0)) for x, z in poly]; B = [bm.verts.new(P.p(x, z, y1)) for x, z in poly]
    n = len(poly); F = []
    for k in range(n):
        j = (k + 1) % n
        F.append(bm.faces.new((A[k], A[j], B[j], B[k])))
    F.append(bm.faces.new(A[::-1])); F.append(bm.faces.new(B))
    if inv:
        bmesh.ops.reverse_faces(bm, faces=F)


def _box(bm, x0, x1, z0, z1, y0, y1):
    _prism(bm, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1)


def _profile_z(bm, prof, z0, z1, inv=False, bev=0.0):
    """Замкнутый профиль [(x, y)] мм, выдавленный по z от z0 до z1; inv — поверхность полости. Нормали выставляются пересчётом."""
    from mathutils.geometry import tessellate_polygon
    A = [bm.verts.new(P.p(x, z0, y)) for x, y in prof]; B = [bm.verts.new(P.p(x, z1, y)) for x, y in prof]; n = len(prof)
    F = [bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])) for k in range(n)]
    for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in prof]]):
        F.append(bm.faces.new([A[i] for i in t])); F.append(bm.faces.new([B[i] for i in reversed(t)]))
    bmesh.ops.recalc_face_normals(bm, faces=F)
    if inv:
        bmesh.ops.reverse_faces(bm, faces=F)
    elif bev:                                          # сварные рёбра корпуса — скругление
        ed = list({e for f in F for e in f.edges if len({round(f_.normal.dot(e.link_faces[0].normal), 3) for f_ in e.link_faces}) > 1})
        bmesh.ops.bevel(bm, geom=ed, offset=bev / 1000.0, segments=3, profile=0.5, affect='EDGES')


def _shell(bm, T, chamfer=None):
    """Сварной корпус бака: наружная оболочка и полость (стенка t). chamfer = (dx, dy) — скос верхней наружной кромки (гидробак)."""
    s = T["s"]; xa, xb = sorted((s * T["x0"], s * T["x1"])); t = T["t"]
    out = _rrect(xa, xb, T["z0"], T["z1"], T["r"]); inn = _rrect(xa + t, xb - t, T["z0"] + t, T["z1"] - t, max(T["r"] - t, 4.0))
    if chamfer is None:
        if not T.get("notch"):
            _prism(bm, out, T["y0"], T["y1"]); _prism(bm, inn, T["y0"] + t, T["y1"] - t, True)
            return
        nx, ny = T["notch"]                            # уступ верхнего внутреннего ребра: профиль в плоскости x–y, выдавлен по z
        for (o, z0, z1) in ((0.0, T["z0"], T["z1"]), (t, T["z0"] + t, T["z1"] - t)):
            prof = [(s * (T["x0"] + o), T["y0"] + o), (s * (T["x1"] - o), T["y0"] + o), (s * (T["x1"] - o), T["y1"] - o), (s * (T["x0"] + nx + o), T["y1"] - o),
                    (s * (T["x0"] + nx + o), T["y1"] - ny - o), (s * (T["x0"] + o), T["y1"] - ny - o)]
            _profile_z(bm, prof, z0, z1, bool(o), 0.0 if o else 5.0)
        return
    dx, dy = chamfer                                   # наружная стенка скошена в верхней части: профиль в плоскости x–y, выдавлен по z
    for o, z0, z1 in ((0.0, T["z0"], T["z1"]), (t, T["z0"] + t, T["z1"] - t)):
        k = o * (math.hypot(dx, dy) - dy) / dx, o * (math.hypot(dx, dy) - dx) / dy     # полость: скос на t внутрь по нормали
        prof = [(s * (T["x0"] + o), T["y0"] + o), (s * (T["x1"] - o), T["y0"] + o), (s * (T["x1"] - o), T["y1"] - dy - k[0]), (s * (T["x1"] - dx - k[1]), T["y1"] - o), (s * (T["x0"] + o), T["y1"] - o)]
        _profile_z(bm, prof, z0, z1, bool(o), 0.0 if o else 5.0)


def _groove(bm, c, a, ri, ro, t0, t1):
    """Канавка под уплотнительное кольцо: вычитание кольца ri…ro (мм) на глубину t0…t1 вдоль a."""
    cut = bmesh.new(); HPI._ring(cut, c, a, ri, ro, t0, t1, 0.0); bmesh.ops.recalc_face_normals(cut, faces=cut.faces[:])
    SD.bool_bm(bm, cut); cut.free()


def _eye(bm, x, z, y, ax_z=True):
    """Рым: пластина 16 мм с отверстием Ø50, приварена к крыше."""
    pts = []
    for k in range(13):
        a = math.pi * k / 12
        pts.append((45.0 * math.cos(a), 55.0 + 45.0 * math.sin(a)))
    outl = [(45.0, 0.0)] + pts + [(-45.0, 0.0)]
    pt = (lambda t_, a, b: P.p(x + t_, z + a, y - 2.0 + b)) if ax_z else (lambda t_, a, b: P.p(x + a, z + t_, y - 2.0 + b))
    HPI._plate(bm, pt, -8.0, 8.0, outl, [((0.0, 55.0), 25.0)], 24)


def _tank_common(coll, M, T, tag, pn, fig, chamfer=None, mass=None, holes=(), extra=None, disc=None, eyes=None, baffles=None):
    """Корпус бака с цапфами (фланец-усилитель + палец), рымами и внутренними перегородками.
    disc — радиус круглой усилительной плиты цапфы (гидробак, рис. 351); без него — плита-«капля» до крыши (топливный бак, рис. 197).
    eyes — [(x, z, ax_z)] рымов на крыше; без него — 4 рыма по углам. baffles — [(z, верх, [(x, y, r) окон])]; без него — 2 на трети длины."""
    HW._fig(fig); s = T["s"]
    bm = bmesh.new(); _shell(bm, T, chamfer)
    for c, a, r, L in holes:                           # люки и резьбовые отверстия в стенках: (центр, ось, r мм, длина мм), до приварных деталей
        cut = SD._cyl_bm(c, a, r / 1000.0, L / 1000.0, 32); SD.bool_bm(bm, cut); cut.free()
    chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    print("TANK_SHELL %s: отверстий %d, хи %d (ожидаемо %d), non-manifold %d" % (tag, len(holes), chi, 4 - 2 * len(holes), nm))
    xm = s * T["xt"]; R_TR, L_TR = T["Rt"], T["Lt"]
    for zf, yt, dz in T["trun"]:                       # цапфа: усилительная пластина 12 мм и палец Ø80 × 90 с фаской
        c = P.p(xm, zf, yt); a = Zf * dz
        if disc:                                       # круглая плита вокруг пальца (рис. 351); disc — радиус или (задняя, передняя)
            rd = disc[0 if dz < 0 else 1] if isinstance(disc, tuple) else disc
            outl = [(rd * math.cos(2 * math.pi * i / 48), min(rd * math.sin(2 * math.pi * i / 48), T["y1"] - yt - 2.0)) for i in range(48)]   # срез по крыше
        else:                                          # плита-«капля» от крыши вниз вокруг пальца (рис. 197): низ R 62, верх 260 мм у крыши
            outl = [(-130.0, T["y1"] - yt - 8.0), (-62.0 * 0.92, -62.0 * 0.39)] + [(62.0 * math.cos(math.radians(al)), 62.0 * math.sin(math.radians(al))) for al in range(-150, -29, 15)] + \
                   [(62.0 * 0.92, -62.0 * 0.39), (130.0, T["y1"] - yt - 8.0)]
        HPI._plate(bm, lambda t_, q, b, zf=zf, yt=yt, dz=dz: P.p(xm + q * dz * s, zf + dz * t_, yt + b), 0.0, 12.0, outl, [], 8)
        HPI._rev(bm, c, a, [(0, 12.0), (R_TR * 1.45, 12.0), (R_TR * 1.45, T["col"] - 3.0), (R_TR * 1.45 - 3.0, T["col"]), (R_TR + 3.0, T["col"]), (R_TR, T["col"] + 3.0), (R_TR, L_TR - 4.0), (R_TR - 4.0, L_TR), (0, L_TR)], 40)   # буртик у плиты и палец
    ins = 90.0
    if eyes is None:
        eyes = [(ex, ez, True) for ex, ez in ((T["x0"] + ins, T["z0"] + ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z0"] + ins),
                                              (T["x0"] + ins, T["z1"] - ins), (T["x1"] - ins - (chamfer[0] if chamfer else 0.0), T["z1"] - ins))]
    for ex, ez, axz in eyes:
        _eye(bm, s * ex, ez, T["y1"], axz)
    t = T["t"]                                         # перегородки-успокоители с окнами
    if baffles is None:                                # ОЦЕНКА: рисунка внутреннего устройства нет
        baffles = []
        for k in (1, 2):
            hi = T["y1"] - t - 60.0 - (chamfer[1] if chamfer else 0.0)
            xc = (T["x0"] + T["x1"]) / 2
            baffles.append((T["z0"] + (T["z1"] - T["z0"]) * k / 3.0, hi, [(xc, T["y0"] + 300.0, 90.0), (xc, (T["y0"] + T["y1"]) / 2 + 150.0, 90.0)]))
    for zb, hi, wins in baffles:
        xa, xb = sorted((s * (T["x0"] + t - 0.5), s * (T["x1"] - t + 0.5)))
        outl = [(xa, T["y0"] + t + 40.0), (xb, T["y0"] + t + 40.0), (xb, hi), (xa, hi)]
        HPI._plate(bm, lambda t_, a, b, zb=zb: P.p(a, zb + t_, b), -2.0, 2.0, outl, [((s * wx, wy), wr) for wx, wy, wr in wins], 24)
    if extra:
        extra(bm)                                      # приварные бобышки, планки, площадки — в составе бака
    return _obj(coll, M, tag, pn, bm, "black", RHO_ST, mass)


def _merge(bm, part):
    me = bpy.data.meshes.new("tmp_part"); part.to_mesh(me); part.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


# ------------------------------------------------------------------------------------------ крепление к раме [П20…П33]
LEDGE = 12.0                                         # вылет уступа внутренней плиты гидробака под лонжерон: рис. 379 поз. 9, ступень 24 мм (6 пкс) минус накладка 12; ±6
HR_M12 = 30.0                                           # полушаг двух М12 на задней внутренней планке, мм: рис. 379 — 31, рис. 230 — 25
T_PL, T_IN = 35.0, 34.0                             # плиты кронштейнов: наружная и внутренняя. Проверка болтом М20 × 290: 4 + 35 + 183 + 34 + 4 + 16 = 276 мм
# узлы: holes — отверстия (z, y): верхнее заднее, верхнее переднее, нижнее; zs — середина гнезда по z; ys — верх гнезда (разъём); dx — ось цапфы от лица плиты;
# w — толщина консоли по z; c2 — полушаг болтов крышки; up — подъём верха консоли у плиты; short — нижний болт короткий (в «живот»)
MT = dict(
    hf=dict(T="H", k=1, holes=(FD.TANK_L[1], FD.TANK_L[0], FD.TANK_UNDER), zs=545.0, ys=1917.0, w=35.0, c2=50.0, up=0.0, short=False),
    hr=dict(T="H", k=0, holes=(FD.TANK_L[3], FD.TANK_L[2], FD.TANK_SHORT["L"]), zs=-140.0, ys=1917.0, w=35.0, c2=50.0, up=0.0, short=True),
    ff=dict(T="F", k=1, holes=((1.0895, 2.147), (1.2105, 2.125), FD.TANK_R[0]), zs=1115.0, ys=2002.0, w=50.0, c2=54.0, up=74.0, short=False),
    fr=dict(T="F", k=0, holes=(FD.TANK_R[2], FD.TANK_R[1], FD.TANK_SHORT["R"]), zs=-105.0, ys=2002.0, w=50.0, c2=54.0, up=74.0, short=True))
FT["col"], HT["col"] = 55.0, 21.0                   # буртик цапфы: от стенки бака, до консоли 5 / 1,5 мм


def _sdf(coll, M, tag, pn, fn, lo, hi, s, step=2.5, mat="black"):
    """Деталь полем расстояний: fn(P) в мм, P = (a, z, y); a — от оси машины наружу; на правом борту сетка зеркалится."""
    E = np.array([[1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]])
    g = SD.Grid((0, 0, 0), E, (np.array(lo) - 0.371) / 1000.0, (np.array(hi) + 0.371) / 1000.0, step / 1000.0)
    bm = g.mesh_fn(lambda Q: fn(Q * 1000.0) / 1000.0)
    if s < 0:
        for v in bm.verts:
            v.co.x = -v.co.x
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _obj(coll, M, tag, pn, bm, mat)


def _hull(holes, rs):
    return SD.hull_circles([(z * 1000.0, y * 1000.0, r) for (z, y), r in zip(holes, rs)])


def _mount(coll, M, key, pn_br, pn_cap, pn_in, pn_cb, cb, tag, pn_short=None):
    """Кронштейн цапфы: плита 35 мм на стенке лонжерона с консолью и гнездом, крышка с полукруглым вырезом на 2 болтах, сквозные болты М20 × 290 с гайками
    на внутренней плите; у заднего кронштейна нижний болт короткий — в отливку «живота» рамы. cb = (d, длина, высота крышки)."""
    m = MT[key]; T = HT if m["T"] == "H" else FT; s = T["s"]; R = T["Rt"]; h = m["holes"]; xo, xi = X_RAIL_O * 1000.0, X_RAIL_I * 1000.0
    xs, zs, ys, w = T["xt"], m["zs"], m["ys"], m["w"]; xf = xo + T_PL; xe = xs + m["c2"] + 22.0; d, Lb, hc = cb
    pl = _hull(h, (36.0, 36.0, 36.0)); zz = [q[0] * 1000 for q in h]; yy = [q[1] * 1000 for q in h]
    arm = [(xf - 6.0, ys + m["up"]), (xf + 4.0, ys + m["up"]), (xs - m["c2"] - 24.0, ys), (xe, ys), (xe, ys - 57.0), (xe - 118.0, ys - 98.0), (xf + 6.0, ys - 128.0), (xf - 6.0, ys - 165.0)]

    def body(P):
        a, z, y = P.T
        p = SD.extrude(SD.poly2d(np.stack([z, y], 1), pl), a, xo, xf, 3.0)
        q = SD.extrude(SD.poly2d(np.stack([a, y], 1), arm), z, zs - w / 2, zs + w / 2, 2.5)
        f = SD.smin(p, q, 9.0)                                                       # сварной шов консоли с плитой — галтелью
        for zh, yh in h:
            f = np.maximum(f, -SD.cyl(P, (0, zh * 1000, yh * 1000), 0, 11.0, xo - 9, xf + 9))
            f = np.maximum(f, -SD.cyl(P, (0, zh * 1000, yh * 1000), 0, 20.0, xf - 0.8, xf + 40.0))      # подрезка под шайбу
        f = np.maximum(f, -SD.cyl(P, (xs, 0, ys + 0.5), 1, R + 0.4, zs - w, zs + w))
        for sg in (-1, 1):
            f = np.maximum(f, -SD.cyl(P, (xs + sg * m["c2"], zs, 0), 2, d / 2 - 0.9, ys - 44.0, ys + 9.0))
        return f
    _sdf(coll, M, tag + "_bracket", pn_br, body, (xo, min(min(zz) - 38, zs - w), min(yy) - 38), (xe, max(max(zz) + 38, zs + w), max(max(yy) + 38, ys + m["up"] + 5)), s)

    def cap(P):
        f = SD.box(P, ((xs - m["c2"] - 22.0 + xe) / 2, zs, ys + 1.0 + hc / 2), ((xe - xs + m["c2"] + 22.0) / 2, w / 2, hc / 2), 2.5)
        f = np.maximum(f, -SD.cyl(P, (xs, 0, ys + 0.5), 1, R + 0.4, zs - w, zs + w))
        for sg in (-1, 1):
            f = np.maximum(f, -SD.cyl(P, (xs + sg * m["c2"], zs, 0), 2, d / 2 + 1.0, ys - 5.0, ys + hc + 9.0))
        return f
    _sdf(coll, M, tag + "_cap", pn_cap, cap, (xs - m["c2"] - 24, zs - w / 2 - 2, ys - 1), (xe + 2, zs + w / 2 + 2, ys + hc + 4), s, 2.0)
    for sg in (-1, 1):
        _mbolt(coll, M, tag + "_cap", pn_cb, "01643-32060" if d > 18 else "01643-31645", P.p(s * (xs + sg * m["c2"]), zs, ys + 1.0 + hc), Yu, d, Lb, 4.0 if d > 18 else 3.0)
    thr = h[:2] if m["short"] else h
    for zh, yh in thr:                                                               # сквозной болт: головка снаружи, гайка на внутренней плите
        b0 = P.p(s * (xf - 0.8), zh * 1000, yh * 1000)
        _mbolt(coll, M, tag + "_through", "561-46-62570", "01643-32060", b0, X * s, 20.0, 290.0, 4.0)
        n0 = P.p(s * (xi - T_IN), zh * 1000, yh * 1000)
        bm = bmesh.new(); FST.ring_washer(bm, n0, -X * s, 0.0105, 0.0185, 0.004); _obj(coll, M, tag + "_washer", "01643-32060", bm, "zinc")
        bm = bmesh.new(); FST.nut(bm, n0 - X * s * 0.004, -X * s, 0.020); _obj(coll, M, tag + "_nut", "01580-12016", bm, "zinc")
    if m["short"]:
        _mbolt(coll, M, tag + "_short", pn_short, "01643-32060", P.p(s * (xf - 0.8), h[2][0] * 1000, h[2][1] * 1000), X * s, 20.0, 65.0, 4.0)
    pin = _hull(thr, (30.0,) * len(thr)); tz = [q[0] * 1000 for q in thr]; ty = [q[1] * 1000 for q in thr]

    def inner(P):                                                                    # внутренняя плита: лист 22 мм и накладки 12 мм у болтов (рис. 379 поз. 9: полоса между верхними, площадка у нижнего)
        a, z, y = P.T; Q = np.stack([z, y], 1)
        f = SD.extrude(SD.poly2d(Q, pin), a, xi - T_IN, xi - T_IN + 22.0, 2.0)
        A, B = np.array([tz[0], ty[0]]), np.array([tz[1], ty[1]]); ab = B - A; t_ = np.clip(((Q - A) @ ab) / (ab @ ab), 0, 1); st = np.linalg.norm(Q - A - t_[:, None] * ab, axis=1) - 24.0
        f = SD.smin(f, SD.extrude(st, a, xi - T_IN + 15.0, xi, 1.5), 4.0)
        if len(thr) > 2:
            if key != "hf":
                f = SD.smin(f, SD.cyl(P, (0, tz[2], ty[2]), 0, 26.0, xi - T_IN + 15.0, xi, 1.5), 4.0)
            else:                                                                    # уступ под низ лонжерона [П20а] и 3 резьбовых отверстия М10 под клипсы (рис. 379)
                (za, ya), (zb, yb) = [(q * 1000.0, FD.rail_bot(q) * 1000.0 - 0.6) for q in (0.660, 0.840)]; n = np.array([ya - yb, zb - za]) / math.hypot(zb - za, yb - ya)
                g = np.maximum(SD.poly2d(Q, pin), (Q - np.array([za, ya])) @ n); f = SD.smin(f, SD.extrude(g, a, xi - T_IN + 15.0, xi + LEDGE, 1.5), 2.0)
                e = np.array([tz[2] - tz[0], ty[2] - ty[0]]); e = e / np.hypot(*e)
                for q in (0.59, 0.668, 0.757):
                    c = np.array([tz[0], ty[0]]) * (1 - q) + np.array([tz[2], ty[2]]) * q; f = np.maximum(f, -SD.cyl(P, (0, c[0], c[1]), 0, 4.25, xi - 60, xi + 5))
        if key == "hr":                                                              # два М12 между сквозными болтами (рис. 379, точки планки 13: шаг 12 пкс = 63 мм) — под стойку лотков жгута 561-06-82642 (рис. 230)
            for q in (-1, 1): f = np.maximum(f, -SD.cyl(P, (0, (tz[0] + tz[1]) / 2 + q * HR_M12, (ty[0] + ty[1]) / 2), 0, 5.1, xi - 60, xi + 5))
        for zh, yh in zip(tz, ty):
            f = np.maximum(f, -SD.cyl(P, (0, zh, yh), 0, 11.0, xi - 60, xi + 9 + LEDGE))
        return f
    _sdf(coll, M, tag + "_plate_in", pn_in, inner, (xi - T_IN, min(tz) - 32, min(ty) - 32), (xi + (LEDGE if key == "hf" else 0.0), max(tz) + 32, max(ty) + 32), s)


def belly_plane(y):
    """Передняя грань «живота» рамы на высоте y (мм): (z, единичная касательная вниз-назад, нормаль вперёд-вниз) в осях (z, y); hd785_frame_dims.BELLY_FRONT."""
    B = [(z * 1000, q * 1000) for z, q in FD.BELLY_FRONT]
    for (z1, y1), (z2, y2) in zip(B[:-1], B[1:]):
        if y1 >= y >= y2:
            L = math.hypot(z2 - z1, y2 - y1); t = ((z2 - z1) / L, (y2 - y1) / L); return z1 + (z2 - z1) * (y1 - y) / (y1 - y2), t, (-t[1], t[0])
    raise ValueError(y)


# нижние опоры [П30…П33]: yb — высота середины четырёх болтов на грани «живота», du — полушаг вдоль грани, xb — |x| болтов, cu — резиновые втулки (z, y),
# xl — середина щеки со втулками, tl — её толщина, tp — плита на грани; rub = (R шейки, R буртика, полудлина), bolt — болт втулки
LOW = dict(
    h=dict(yb=1452.0, du=45.0, xb=(640.0, 745.0), cu=((370.0, 1437.0),), xl=787.0, tl=12.0, tp=12.0, rub=(33.0, 42.0, 20.0), hr=(56.0,), wx=(600.0, 793.0)),
    f=dict(yb=1190.0, du=50.0, xb=(698.0, 743.0), cu=((230.0, 1087.0), (335.0, 1087.0)), xl=790.0, tl=12.0, tp=16.0, rub=(22.0, 30.0, 18.0), hr=(48.0, 44.0), wx=(668.0, 796.0)))


def low_bolts(key):
    """Центры болтов нижней опоры на грани «живота»: [(|x|, z, y)] мм, нормаль (z, y) — для рамы и для сборки."""
    L = LOW[key]; z0, t, n = belly_plane(L["yb"])
    return [(x, z0 + q * t[0] * L["du"], L["yb"] + q * t[1] * L["du"]) for x in L["xb"] for q in (-1, 1)], n


def _lower(coll, M, key, T, tag, pn_br, pn_cu, pn_pl, pn_b4, pn_w4, d4, L4, w4, pn_bc, pn_wc, Lc):
    """Нижняя опора: плита на наклонной грани «живота» (4 болта), щека со втулками, болты втулок в гайки швеллера бака."""
    L = LOW[key]; s = T["s"]; z0, t, n = belly_plane(L["yb"]); BL, _ = low_bolts(key); Rn, Rf, hl = L["rub"]; hs = L["du"] + 27.0
    nx = X * 0.0 + P.p(0, n[0] * 1000, n[1] * 1000)                                  # нормаль грани в осях сцены
    ck = SD.hull_circles([(z, y, r) for (z, y), r in zip(L["cu"], L["hr"])] + [(z0 + q * t[0] * hs + n[0] * 4, L["yb"] + q * t[1] * hs + n[1] * 4, 4.0) for q in (-1, 1)])

    def fn(P_):
        x, z, y = P_.T; u = (z - z0) * t[0] + (y - L["yb"]) * t[1]; v = (z - z0) * n[0] + (y - L["yb"]) * n[1]
        f = SD.box(np.stack([x, u, v], 1), (sum(L["wx"]) / 2, 0, L["tp"] / 2), ((L["wx"][1] - L["wx"][0]) / 2, hs, L["tp"] / 2), 2.0)
        c = np.maximum(SD.extrude(SD.poly2d(np.stack([z, y], 1), ck), x, L["xl"] - L["tl"] / 2, L["xl"] + L["tl"] / 2, 2.0), -v)
        f = SD.smin(f, c, 7.0)
        for bx, bz, by in BL:
            ub = (bz - z0) * t[0] + (by - L["yb"]) * t[1]; r = np.hypot(x - bx, u - ub); f = np.maximum(f, -(r - d4 / 2 - 0.8)); f = np.maximum(f, -np.maximum(r - d4 * 0.95, L["tp"] - 0.5 - v))
        for cz, cy in L["cu"]:
            f = np.maximum(f, -SD.cyl(P_, (0, cz, cy), 0, Rn, 400, 1000))
        return f
    zz = [c[0] for c in L["cu"]] + [z0 + q * t[0] * hs + n[0] * 25 for q in (-1, 1)] + [z0 + q * t[0] * hs for q in (-1, 1)]; yy = [c[1] for c in L["cu"]] + [L["yb"] + q * t[1] * hs + k * n[1] * 25 for q in (-1, 1) for k in (0, 1)]
    _sdf(coll, M, tag + "_lower_bracket", pn_br, fn, (L["wx"][0] - 4, min(zz) - 10, min(yy) - 62), (L["xl"] + 12, max(zz) + 62, max(yy) + 62), s)
    for bx, bz, by in BL:
        _mbolt(coll, M, tag + "_lower", pn_b4, pn_w4, P.p(s * bx, bz, by) + nx * ((L["tp"] - 0.5) / 1000.0), nx, d4, L4, w4)
    for cz, cy in L["cu"]:                                                           # втулка с буртиками по обе стороны щеки, болт изнутри в приварную гайку швеллера
        c = P.p(s * L["xl"], cz, cy); hk = L["tl"] / 2
        bm = bmesh.new(); HPI._rev(bm, c, X * s, [(9.5, -hl), (Rf - 2, -hl), (Rf, -hl + 2), (Rf, -hk - 0.2), (Rn - 0.3, -hk - 0.2), (Rn - 0.3, hk + 0.2), (Rf, hk + 0.2), (Rf, hl - 2), (Rf - 2, hl), (9.5, hl)], 40, True)
        _obj(coll, M, tag + "_cushion", pn_cu, bm, "rubber", RHO_RB)
    a0 = L["xl"] - hl
    if len(L["cu"]) > 1:                                                             # общая планка 13 на два болта
        (z1, y1), (z2, y2) = L["cu"]; bm = bmesh.new(); O = [(z1 + 28 * math.cos(math.radians(a)), y1 + 28 * math.sin(math.radians(a))) for a in range(90, 271, 15)] + [(z2 + 28 * math.cos(math.radians(a)), y2 + 28 * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
        HPI._plate(bm, lambda t_, a, b: P.p(s * (a0 - t_), a, b), 0.0, 10.0, O, [((z, y), 9.6) for z, y in L["cu"]], 24); tpl = 10.0
    else:
        bm = bmesh.new(); HPI._ring(bm, P.p(s * a0, *L["cu"][0]), -X * s, 9.6, 34.0, 0.0, 8.0, 0.6); tpl = 8.0
    _obj(coll, M, tag + "_lower_plate", pn_pl, bm, "black")
    for cz, cy in L["cu"]:
        _mbolt(coll, M, tag + "_lower_frame", pn_bc, pn_wc, P.p(s * (a0 - tpl), cz, cy), -X * s, 18.0, Lc, 4.0)


def _channel(bm, T, L, z0, z1, hh):
    """Швеллер нижней опоры на внутренней стенке бака (рис. 198; стр. 220 — штриховой контур): стенка 10 мм у втулок, полки к баку, губы наружу; гайки М18 приварены изнутри."""
    s = T["s"]; xw = L["xl"] + L["rub"][2]; yc = L["cu"][0][1]; xt = T["x0"] + 0.4; h = hh / 2
    pr = [(xw, yc - h + 22), (xw + 8, yc - h + 12), (xt - 9, yc - h + 6), (xt - 9, yc - h - 14), (xt, yc - h - 14), (xt, yc - h + 14), (xw + 14, yc - h + 21), (xw + 10, yc - h + 26),
          (xw + 10, yc + h - 26), (xw + 14, yc + h - 21), (xt, yc + h - 14), (xt, yc + h + 14), (xt - 9, yc + h + 14), (xt - 9, yc + h - 6), (xw + 8, yc + h - 12), (xw, yc + h - 22)]
    sub = bmesh.new(); _profile_z(sub, [(s * x, y) for x, y in pr], z0, z1)
    for cz, cy in L["cu"]:
        SD.bool_bm(sub, SD._cyl_bm(P.p(s * (xw + 5), cz, cy), X, 0.0095, 0.05, 32))
    _merge(bm, sub)
    for cz, cy in L["cu"]:
        HPI._rev(bm, P.p(s * (xw + 9.8), cz, cy), X * s, [(8.1, 0.0), (15.5, 0.0), (15.5, 27.0), (8.1, 27.0)], 6 * 4, True)


def _fitting(bm, c, a, st, bore, n=24):
    """Штуцер / корпус крана одной замкнутой оболочкой: st = [(t мм, r мм, шестигранник?)] вдоль a от c, сквозной канал bore."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)

    def ring(t, r, hx):
        out = []
        for k in range(n):
            th = 2 * math.pi * k / n
            rr = r * math.cos(math.pi / 6) / math.cos((th % (math.pi / 3)) - math.pi / 6) if hx else r
            out.append(bm.verts.new(c + a * (t / 1000.0) + (u * math.cos(th) + v * math.sin(th)) * (rr / 1000.0)))
        return out
    O = [ring(t, r, h) for t, r, h in st]; I = [ring(st[0][0], bore, False), ring(st[-1][0], bore, False)]
    F = []
    for A, B in list(zip(O[:-1], O[1:])) + [(I[1], I[0]), (I[0], O[0]), (O[-1], I[1])]:
        for k in range(n):
            F.append(bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])))
    bmesh.ops.recalc_face_normals(bm, faces=F)


def _hexfit(coll, M, tag, pn, c, a, L, d, bore, mat="zinc"):
    """Штуцер-ниппель: резьба d на L/3 в бобышку, шестигранник, наружная резьба."""
    bm = bmesh.new(); _fitting(bm, c, a, [(-L * 0.3, d / 2, False), (0.0, d / 2, False), (0.0, d * 0.82, True), (L * 0.3, d * 0.82, True), (L * 0.3, d / 2, False), (L * 0.7, d / 2, False)], bore)
    return _obj(coll, M, tag, pn, bm, mat)


def _ball_valve(coll, M, tag, pn, c, a, up, d=22.0):
    """Шаровой кран с рукояткой: корпус-шестигранник 80 мм вдоль a от c, рукоятка вдоль корпуса (открыт)."""
    bm = bmesh.new(); _fitting(bm, c, a, [(0.0, d * 0.75, True), (22.0, d * 0.75, True), (22.0, d * 0.95, False), (58.0, d * 0.95, False), (58.0, d * 0.75, True), (80.0, d * 0.75, True)], d * 0.36)
    a = Vector(a).normalized(); up = Vector(up).normalized(); w = a.cross(up)
    c0 = Vector(c) + a * 0.040 + up * (d * 0.95 / 1000.0)
    vs = [bm.verts.new(c0 + a * (q0 / 1000.0) + up * (q1 / 1000.0) + w * (q2 / 1000.0)) for q0 in (-9.0, 75.0) for q1 in (0.0, 9.0) for q2 in (-8.0, 8.0)]
    F = [bm.faces.new([vs[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    bmesh.ops.recalc_face_normals(bm, faces=F)
    return _obj(coll, M, tag, pn, bm, "zinc")


def _elbow(coll, M, tag, pn, c, a, b, d=22.0, mat="zinc"):
    """Угольник 90°: вход вдоль a от c (резьба в сопряжённую деталь), выход вдоль b."""
    import hd785_turbo_oil as HTO
    a = Vector(a).normalized(); b = Vector(b).normalized(); c = Vector(c)
    bm = bmesh.new(); HPI_pipe(bm, HTO._round([c, c + a * 0.030, c + a * 0.030 + b * 0.034], 0.012, 6), d / 2000.0, d * 0.36 / 1000.0)
    return _obj(coll, M, tag, pn, bm, mat)


def _oring(coll, M, tag, pn, c, a, R, r=1.0):
    bm = bmesh.new(); HPI._torus(bm, c, a, R, r); return _obj(coll, M, tag, pn, bm, "rubber", RHO_RB)


def _mbolt(coll, M, tag, pnb, pnw, base, a, d, L, tw=2.0):
    """Болт с шайбой: base — точка на опорной поверхности, a — наружу от неё."""
    a = Vector(a).normalized()
    bm = bmesh.new(); FST.ring_washer(bm, base, a, d / 2000.0 + 0.0005, d / 1000.0, tw / 1000.0); _obj(coll, M, tag + "_washer", pnw, bm, "zinc")
    bm = bmesh.new(); FST.bolt(bm, base + a * (tw / 1000.0), a, d / 1000.0, L / 1000.0); _obj(coll, M, tag + "_bolt", pnb, bm, "zinc")


def build_fuel_tank(coll, M):
    """Топливный бак по рис. 197 (бак, сливной кран, датчик), 198 (горловина, донные крышки, поддон), 199 (заборный кран),
    200 (сапун, быстрая заправка), 202 (штуцеры, клипсы, защитная планка), 204 (крепление), 678 (лестница).
    Места деталей на стенках сняты с рисунков в изометрии (docs/measure/tanks_fuel_hydraulic.md, строки Б6…Б20)."""
    import hd785_turbo_oil as HTO
    T = FT; s = T["s"]; xo = s * T["x1"]; xi = s * T["x0"]; N = X * s; Rr = -Zf            # N — наружу от борта, Rr — назад
    z0, y0, y1 = T["z0"], T["y0"], T["y1"]
    fx = lambda x: T["x0"] + (x - 1000.0) * (T["x1"] - T["x0"]) / 870.0               # места, снятые 19.12 по долям сторон бака, — на новый габарит [П6]
    fz = lambda z: z0 + (z + 120.0) * (T["z1"] - z0) / 1200.0
    fy = lambda y: y + (y0 - 860.0)
    gz, gy = 278.0, 1623.0                                                            # [П5] порт датчика уровня: фото IMG_1584 × IMG_1619
    qz, qy = 827.0, 1368.0                                                            # [П5] площадка Ø300 быстрой заправки: то же
    cf = P.p(s * 1657.0, z0 + 101.0, y1 - 4.0); af = (Yu * 0.94 + N * 0.34).normalized()   # [Б8] горловина у заднего наружного угла
    vx, vz = s * 1392.0, z0 + 137.0                                                   # [Б9] сапун на крыше
    px, pz = s * 1353.0, 559.0                                                        # [Б10] пробка и кронштейн на крыше
    dz_, dy_ = z0 + 52.0, fy(1290.0)                                                      # [Б11] сливной кран: наружная стенка у заднего угла
    sx_, sy_ = s * fx(1600.0), fy(1000.0)                                                     # [Б12] заборный кран: задняя стенка (ОЦЕНКА места)
    UN = ((s * fx(1540.0), fy(1690.0), 13.0, "02781-00315", "02896-61018", 8.0), (s * fx(1461.0), fy(1523.0), 16.0, "02781-00422", "02896-61012", 10.0))   # [Б13] штуцеры на задней стенке
    CL = [(s * fx(x_), fy(y_)) for x_, y_ in ((1287.0, 1250.0), (1409.0, 1250.0), (1548.0, 1250.0), (1766.0, 1250.0), (1766.0, 1100.0))]                   # [Б14] клипсы
    yb = fy(1388.0); BAR = [(s * fx(x_), yb) for x_ in (1180.0, 1450.0, 1800.0)]          # [Б15] бобышки защитной планки на задней стенке
    PL = ((s * fx(1576.0), fz(629.0)), (s * fx(1641.0), z0 + 140.0))                              # [Б16] донные люки
    xg, zg = s * (T["x0"] + 190.0), z0 + 150.0                                        # поддон-защита под задним внутренним углом (рис. 198)
    LZ, LY = (247.0, 627.0), (1446.0, 2042.0)                                         # [Б17] планки лестницы на наружной стенке
    H = [(cf, af, 48.3, 80.0), (P.p(xo, gz, gy), X, 15.0, 30.0), (P.p(vx, vz, y1), Yu, 21.0, 30.0), (P.p(px, pz, y1), Yu, 6.0, 30.0),
         (P.p(xo, qz - 70.0, qy + 80.0), X, 12.0, 30.0), (P.p(xo, dz_, dy_), X, 8.0, 30.0), (P.p(sx_, z0, sy_), Zf, 10.0, 30.0)]
    H += [(P.p(xo, gz + sa * 26.0, gy + sb * 26.0), X, 2.5, 30.0) for sa in (1, -1) for sb in (1, -1)]
    H += [(P.p(ux, z0, uy), Zf, bo, 30.0) for ux, uy, d_, pn, po, bo in UN]
    for cx, cz in PL:
        H.append((P.p(cx, cz, y0), Yu, 80.0, 30.0))
        H += [(P.p(cx + 105.0 * math.cos(math.radians(60 * i)), cz + 105.0 * math.sin(math.radians(60 * i)), y0), Yu, 4.25, 30.0) for i in range(6)]

    def extra(bm):
        R = HPI._ring
        R(bm, P.p(xo, gz, gy), N, 60.0, 67.0, -0.3, 25.0, 1.0)                        # кольцо-ограждение датчика
        HPI._plate(bm, lambda t_, a, b: P.p(xo + s * t_, qz + a, qy + b), -0.3, 12.0, [(150.0 * math.cos(2 * math.pi * i / 48), 150.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                   [((-70.0, 80.0), 12.0)], 20)                                       # площадка Ø300 с резьбой под ниппель быстрой заправки
        R(bm, P.p(vx, vz, y1), Yu, 21.0, 36.0, -0.3, 12.0, 1.0)                       # бобышка сапуна
        R(bm, P.p(px, pz, y1), Yu, 6.0, 12.0, -0.3, 20.0, 1.0)                        # бобышка пробки
        for dq in (-46.0, 46.0):
            R(bm, P.p(px + dq, pz, y1), Yu, 4.25, 9.0, -0.3, 35.0, 1.0)               # стойки M10 кронштейна
        R(bm, P.p(xo, dz_, dy_), N, 8.0, 18.0, -0.3, 22.0, 1.0)                       # бобышка сливного крана
        R(bm, P.p(sx_, z0, sy_), Rr, 10.0, 22.0, -0.3, 25.0, 1.0)                     # бобышка заборного крана
        for a_, b_ in ((-45.0, 90.0), (45.0, 90.0), (-45.0, -90.0), (45.0, -90.0)):
            R(bm, P.p(sx_ + a_, z0, sy_ + b_), Rr, 5.1, 10.0, -0.3, 18.0, 1.0)        # бобышки M12 кожуха крана
        for ux, uy, d_, pn, po, bo in UN:
            R(bm, P.p(ux, z0, uy), Rr, bo, bo + 12.0, -0.3, 25.0, 1.0)
        for cx, cy in CL:
            R(bm, P.p(cx, z0, cy), Rr, 4.25, 9.0, -0.3, 20.0, 1.0)
        for cx, cy in BAR:
            R(bm, P.p(cx, z0, cy), Rr, 4.25, 9.0, -0.3, 50.0, 1.0)
        R(bm, P.p(xo, z0 + 200.0, yb), N, 4.25, 9.0, -0.3, 50.0, 1.0)             # бобышка планки на наружной стенке
        for sx2, sz2 in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            R(bm, P.p(xg + sx2 * 120.0, zg + sz2 * 80.0, y0), -Yu, 5.1, 12.0, -0.3, 89.9, 1.0)   # бобышки M12 поддона-защиты
        for yy in LY:                                                                 # 4 резьбовые планки лестницы 30 × 140 × 20
            for zq in LZ:
                HPI._plate(bm, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * t_, zq + a, yy + b), -0.3, 20.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                           [((0.0, q), 5.1) for q in (-45.0, 0.0, 45.0)], 16)
        _channel(bm, T, LOW["f"], 128.0, 437.0, 134.0)                                # [П32] швеллер нижней опоры с двумя гайками М18 (рис. 198)
        for bz, by in ((639.0, 1118.0), (558.0, 1030.0)):                             # 2 бобышки портов на внутренней стенке (рис. 198) — под D0200, трубопроводы не построены
            R(bm, P.p(xi, bz, by), -N, 9.0, 17.0, -0.3, 45.0, 1.0)
        R(bm, P.p(s * 1309.0, 978.0, y1), Yu, 6.0, 12.0, -0.3, 20.0, 1.0)             # бобышка у переднего края крыши (рис. 197)

    H += [(P.p(xi, bz, by), X, 9.0, 30.0) for bz, by in ((639.0, 1118.0), (558.0, 1030.0))]
    _tank_common(coll, M, T, "fueltank", "561-04-81118", "D0100-016001A", mass=495.0, holes=H, extra=extra,
                 eyes=[(1388.0, z0 + 8.0, False), (1735.0, T["z1"] - 25.0, True), (1032.0, T["z1"] - 25.0, True)])   # 3 рыма (рис. 197, 198); было 4 по углам
    # ---- рис. 198: горловина 4, 5, донные крышки 6–9, поддон-защита 1–3
    HW._fig("D0100-016002")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(42.0, 0.0), (48.0, 0.0), (48.0, 96.0), (55.0, 100.0), (55.0, 112.0), (42.0, 112.0)], 32, True)
    _obj(coll, M, "fueltank_filler_neck", "(горловина, в сборе 561-04-81118)", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(38.0, -180.0), (41.0, -180.0), (41.0, 108.0), (38.0, 108.0)], 28, True); HPI._rev(bm, cf, af, [(0, -184.0), (41.0, -184.0), (41.0, -180.2), (0, -180.2)], 28)
    _obj(coll, M, "fueltank_strainer", "07056-18422", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cf, af, [(0, 112.5), (62.0, 112.5), (62.0, 138.0), (50.0, 150.0), (0, 150.0)], 12)
    _obj(coll, M, "fueltank_cap", "19M-04-11220", bm, "black")
    bm = bmesh.new(); HPI._ring(bm, cf, af, 42.0, 56.0, 112.05, 112.45, 0.05); _obj(coll, M, "fueltank_cap_gasket", "07050-21202", bm, "rubber", RHO_RB)
    for cx, cz in PL:
        cq = P.p(cx, cz, y0)
        bm = bmesh.new(); HPI._plate(bm, lambda t_, aa, b, cx=cx, cz=cz: P.p(cx + aa, cz + b, y0 - 10.0 + t_), 0.0, 10.0,
                                     [(125.0 * math.cos(2 * math.pi * i / 48), 125.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                     [((105.0 * math.cos(math.radians(60 * i)), 105.0 * math.sin(math.radians(60 * i))), 5.5) for i in range(6)], 16)
        _groove(bm, cq, -Yu, 90.4, 93.6, -1.0, 2.9)
        _obj(coll, M, "fueltank_bottom_plate", "428-04-11120", bm, "black")
        _oring(coll, M, "fueltank_oring", "07000-55200", cq - Yu * 0.00145, Yu, 92.0, 1.4)
        for i in range(6):
            _mbolt(coll, M, "fueltank_plate", "01010-81025", "01643-31032", P.p(cx + 105.0 * math.cos(math.radians(60 * i)), cz + 105.0 * math.sin(math.radians(60 * i)), y0 - 10.0), -Yu, 10.0, 25.0)
    bm = bmesh.new()
    HPI._plate(bm, lambda t_, a, b: P.p(xg + a, zg + b, y0 - 94.0 + t_), 0.0, 4.0, [(-150.0, -110.0), (150.0, -110.0), (150.0, 110.0), (-150.0, 110.0)],
               [((sx2 * 120.0, sz2 * 80.0), 6.6) for sx2 in (1, -1) for sz2 in (1, -1)], 16)
    for (x0_, x1_, z0_, z1_) in ((xg - 150.0, xg - 146.0, zg - 110.0, zg + 110.0), (xg + 146.0, xg + 150.0, zg - 110.0, zg + 110.0),
                                 (xg - 145.9, xg + 145.9, zg - 110.0, zg - 106.0), (xg - 145.9, xg + 145.9, zg + 106.0, zg + 110.0)):
        _box(bm, x0_, x1_, z0_, z1_, y0 - 89.9, y0 - 0.2)
    _obj(coll, M, "fueltank_guard", "561-89-81410", bm, "black")
    for sx2, sz2 in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        _mbolt(coll, M, "fueltank_guard", "01010-81225", "01643-31232", P.p(xg + sx2 * 120.0, zg + sz2 * 80.0, y0 - 94.0), -Yu, 12.0, 25.0, 2.5)
    # ---- рис. 197: датчик 8 с двумя поплавками, указатель 9, прокладка 10, винты 12; сливной кран (деталь A): угольник 2, кран 3, ниппель 4, шланг 6, хомут 7
    HW._fig("D0100-016001A")
    pt = lambda t_, a, b: P.p(xo + s * t_, gz + a, gy + b)
    bm = bmesh.new(); HPI._plate(bm, pt, 0.0, 1.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((0.0, 0.0), 14.2)] + [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    _obj(coll, M, "fueltank_gasket", "561-04-81410", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._plate(bm, pt, 1.5, 9.5, [(-35.0, -35.0), (35.0, -35.0), (35.0, 35.0), (-35.0, 35.0)], [((0.0, 0.0), 14.0)] + [((sa * 26.0, sb * 26.0), 3.4) for sa in (1, -1) for sb in (1, -1)], 16)
    HPI._rev(bm, P.p(xo, gz, gy), -N, [(0, -9.5), (14.0, -9.5), (14.0, 75.0), (0, 75.0)], 16)                       # корпус датчика сквозь фланец внутрь бака
    cr = P.p(xo, gz, gy) - N * 0.068                                                  # вертикальный шток с двумя поплавками (рис. 197)
    HPI._rev(bm, cr, Yu, [(0, -380.0), (4.0, -380.0), (4.0, -7.1), (0, -7.1)], 12); HPI._rev(bm, cr, Yu, [(0, 7.1), (4.0, 7.1), (4.0, 380.0), (0, 380.0)], 12)
    _obj(coll, M, "fueltank_level_sensor", "561-06-8A960", bm, "zinc")
    for q in (-355.0, 355.0):
        bm = bmesh.new(); HPI._ring(bm, cr, Yu, 4.1, 22.0, q - 25.0, q + 25.0, 3.0); _obj(coll, M, "fueltank_level_float", "(поплавок, в сборе 561-06-8A960)", bm, "black", 600.0)
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, gz, gy), N, [(0, 9.6), (30.0, 9.6), (30.0, 30.0), (24.0, 34.0), (0, 34.0)], 32)
    _obj(coll, M, "fueltank_gauge", "561-06-8A950", bm, "black")
    for sa in (1, -1):
        for sb in (1, -1):
            b0 = P.p(xo + s * 9.5, gz + sa * 26.0, gy + sb * 26.0)
            bm = bmesh.new(); FST.ring_washer(bm, b0, N, 0.0032, 0.006, 0.0012); _obj(coll, M, "fueltank_washer", "01602-20619", bm, "zinc")
            bm = bmesh.new(); HPI._cap_screw(bm, b0 + N * 0.0012, N, 6.0, 20.0); _obj(coll, M, "fueltank_screw", "01252-70620", bm, "zinc")
    d0 = P.p(xo, dz_, dy_) + N * 0.022                                                # торец бобышки сливного крана
    _elbow(coll, M, "fueltank_drain_elbow", "561-04-82130", d0, N, -Yu)
    _oring(coll, M, "fueltank_oring", "07002-62034", d0, N, 9.5)
    v0 = d0 + N * 0.030 - Yu * 0.034
    _ball_valve(coll, M, "fueltank_drain_valve", "561-04-82121", v0, -Yu, N)
    _oring(coll, M, "fueltank_oring", "07002-62034", v0, Yu, 9.5); _oring(coll, M, "fueltank_oring", "07002-62034", v0 - Yu * 0.080, Yu, 9.5)
    n0 = v0 - Yu * 0.080
    bm = bmesh.new(); _fitting(bm, n0, -Yu, [(0.0, 16.0, True), (12.0, 16.0, True), (12.0, 9.5, False), (45.0, 9.5, False)], 6.0); _obj(coll, M, "fueltank_drain_nipple", "14X-04-21650", bm, "zinc")
    h0 = n0 - Yu * 0.014
    bm = bmesh.new(); HPI_pipe(bm, HTO._round([h0, h0 - Yu * 0.16, h0 - Yu * 0.16 - Zf * 0.12], 0.05, 8), 0.0135, 0.0096); _obj(coll, M, "fueltank_drain_hose", "22T-01-21160", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._ring(bm, h0 - Yu * 0.012, -Yu, 13.6, 15.2, 0.0, 10.0, 0.3); _obj(coll, M, "fueltank_drain_clamp", "07281-00197", bm, "zinc")
    # ---- рис. 199: заборный кран — ниппель 3, кран 2, угольник 1, кольца 4, кожух 5 на 4 болтах
    HW._fig("D0100-016003")
    s0 = P.p(sx_, z0, sy_) + Rr * 0.025
    _hexfit(coll, M, "fueltank_suction_nipple", "56B-43-17370", s0, Rr, 40.0, 20.0, 7.0)
    _oring(coll, M, "fueltank_oring", "07002-62034", s0, Rr, 11.5)
    s1 = s0 + Rr * 0.028
    _ball_valve(coll, M, "fueltank_suction_valve", "561-04-82121", s1, Rr, Yu)
    s2 = s1 + Rr * 0.080
    _elbow(coll, M, "fueltank_suction_elbow", "561-04-82130", s2, Rr, -N)
    bm = bmesh.new()                                                                  # кожух: П-образный лист 3 мм с лапками на 4 бобышках
    yk0, yk1, zk = sy_ - 70.0, sy_ + 70.0, z0 - 185.0
    for (xa, xb, za, zb, ya, yb) in ((sx_ - 60.0, sx_ + 60.0, zk, zk + 3.0, yk0, yk1), (sx_ - 60.0, sx_ + 60.0, zk + 3.0, z0 - 21.0, yk1 - 3.0, yk1), (sx_ - 60.0, sx_ + 60.0, zk + 3.0, z0 - 21.0, yk0, yk0 + 3.0)):
        _box(bm, xa, xb, za, zb, ya, yb)
    HPI._plate(bm, lambda t_, a, b: P.p(sx_ + a, z0 - 21.0 + t_, sy_ + b), 0.0, 3.0, [(-60.0, 70.0), (60.0, 70.0), (60.0, 108.0), (-60.0, 108.0)], [((-45.0, 90.0), 6.6), ((45.0, 90.0), 6.6)], 12)
    HPI._plate(bm, lambda t_, a, b: P.p(sx_ + a, z0 - 21.0 + t_, sy_ + b), 0.0, 3.0, [(-60.0, -108.0), (60.0, -108.0), (60.0, -70.0), (-60.0, -70.0)], [((-45.0, -90.0), 6.6), ((45.0, -90.0), 6.6)], 12)
    _obj(coll, M, "fueltank_suction_cover", "561-04-81271", bm, "black")
    for a_, b_ in ((-45.0, 90.0), (45.0, 90.0), (-45.0, -90.0), (45.0, -90.0)):
        _mbolt(coll, M, "fueltank_suction_cover", "01010-81220", "01643-31232", P.p(sx_ + a_, z0 - 21.0, sy_ + b_), Rr, 12.0, 20.0, 2.5)
    # ---- рис. 200: сапун 1 на крыше, пробка 2, кронштейн 5 на 2 болтах, ниппель быстрой заправки 3 с колпачком 4
    HW._fig("D0100-016004A")
    v_ = P.p(vx, vz, y1 + 12.0)
    bm = bmesh.new(); _fitting(bm, v_, Yu, [(-30.0, 20.5, False), (0.0, 20.5, False), (0.0, 32.0, True), (16.0, 32.0, True), (16.0, 27.0, False), (95.0, 27.0, False), (95.0, 34.0, False), (135.0, 34.0, False), (140.0, 28.0, False)], 8.0)
    _obj(coll, M, "fueltank_vent", "21T-04-31130", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, v_, Yu, [(0, 140.2), (20.0, 140.2), (20.0, 150.0), (0, 150.0)], 6); _obj(coll, M, "fueltank_vent_cap", "21T-04-31170", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, P.p(px, pz, y1 + 20.0), Yu, [(0, -14.0), (5.9, -14.0), (5.9, 0.1), (11.0, 0.1), (11.0, 9.0), (0, 9.0)], 6); _obj(coll, M, "fueltank_plug", "07042-70312", bm, "zinc")
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(px + a, pz + b, y1 + 35.0 + t_), 0.0, 3.0, [(-62.0, -30.0), (62.0, -30.0), (62.0, 45.0), (-62.0, 45.0)], [((-46.0, 0.0), 5.5), ((46.0, 0.0), 5.5)], 12)
    _box(bm, px - 62.0, px + 62.0, pz + 42.0, pz + 45.0, y1 + 5.0, y1 + 34.9); _obj(coll, M, "fueltank_plug_cover", "561-04-83110", bm, "black")
    for dq in (-46.0, 46.0):
        _mbolt(coll, M, "fueltank_plug_cover", "01010-81020", "01643-31032", P.p(px + dq, pz, y1 + 38.0), Yu, 10.0, 20.0)
    q0 = P.p(xo, qz - 70.0, qy + 80.0) + N * 0.012
    bm = bmesh.new(); _fitting(bm, q0, N, [(-12.0, 11.8, False), (0.0, 11.8, False), (0.0, 22.0, True), (14.0, 22.0, True), (14.0, 15.0, False), (48.0, 15.0, False), (48.0, 18.0, False), (60.0, 18.0, False)], 8.0)
    _obj(coll, M, "fueltank_quick_nipple", "561-98-8A120", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, q0, N, [(0, 61.0), (18.5, 61.0), (18.5, 30.0), (24.0, 30.0), (24.0, 68.0), (0, 68.0)], 24); _obj(coll, M, "fueltank_quick_cap", "561-98-8A130", bm, "black")
    # ---- рис. 202: штуцеры 8, 11 с кольцами, 5 клипс на болтах, защитная планка 1 на 4 болтах
    HW._fig("D0100-016006")
    for ux, uy, d_, pn, po, bo in UN:
        u0 = P.p(ux, z0, uy) + Rr * 0.025
        _hexfit(coll, M, "fueltank_union", pn, u0, Rr, 42.0, 2 * bo + 1.8, bo - 2.0)
        _oring(coll, M, "fueltank_oring", "07002-62034", u0, Rr, bo + 4.0); _oring(coll, M, "fueltank_oring", po, u0 + Rr * 0.0294, Rr, bo + 1.0)
    for cx, cy in CL:
        c0 = P.p(cx, z0, cy) + Rr * 0.020
        bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b, cx=cx, cy=cy: P.p(cx + a, z0 - 20.0 - t_, cy + b), 0.0, 1.6, [(-10.0, -10.0), (10.0, -10.0), (10.0, 14.0), (-10.0, 14.0)], [((0.0, 0.0), 5.5)], 12)
        HPI._ring(bm, P.p(cx - 8.0, z0 - 30.0, cy + 24.0), X, 8.0, 9.6, 0.0, 16.0, 0.2)
        _obj(coll, M, "fueltank_clip", "04434-50610", bm, "zinc")
        _mbolt(coll, M, "fueltank_clip", "01010-81016", "01643-31032", c0 + Rr * 0.0016, Rr, 10.0, 16.0)
    bm = bmesh.new()                                                                  # планка-уголок 60 × 60 × 4 вдоль задней стенки с заходом на наружную
    xa, xb = sorted((s * fx(1150.0), xo + s * 54.0))
    _box(bm, xa, xb, z0 - 54.0, z0 - 50.0, yb - 30.0, yb + 30.0); _box(bm, xa, xb, z0 - 110.0, z0 - 54.1, yb - 30.0, yb - 26.0)
    HPI._plate(bm, lambda t_, a, b: P.p(xo + s * (50.0 + t_), a, b), 0.0, 4.0, [(z0 - 49.9, yb - 30.0), (z0 + 240.0, yb - 30.0), (z0 + 240.0, yb + 30.0), (z0 - 49.9, yb + 30.0)], [((z0 + 200.0, yb), 5.5)], 12)
    cut = bmesh.new()
    for cx, cy in BAR:
        me_ = SD._cyl_bm(P.p(cx, z0 - 52.0, cy), Zf, 0.0055, 0.02, 16); _merge(cut, me_)
    SD.bool_bm(bm, cut); cut.free()
    _obj(coll, M, "fueltank_pipe_cover", "561-04-81322", bm, "black")
    for cx, cy in BAR:
        _mbolt(coll, M, "fueltank_pipe_cover", "01010-81020", "01643-31032", P.p(cx, z0 - 54.0, cy), Rr, 10.0, 20.0)
    _mbolt(coll, M, "fueltank_pipe_cover", "01010-81020", "01643-31032", P.p(xo + s * 54.0, z0 + 200.0, yb), N, 10.0, 20.0)
    # ---- рис. 204: ложементы цапф, нижняя опора на кронштейне цилиндра подъёма
    HW._fig("D0100-016007")
    _mount(coll, M, "ff", "561-04-81120", "561-04-81160", "561-04-81221", "01010-62090", (20.0, 90.0, 60.0), "fueltank_f")
    _mount(coll, M, "fr", "561-04-81131", "561-04-81160", "561-04-81230", "01010-62090", (20.0, 90.0, 60.0), "fueltank_r", "01010-82065")
    _lower(coll, M, "f", T, "fueltank", "561-04-81241", "287-01-18340", "561-04-81251", "01010-61645", "01643-31645", 16.0, 45.0, 3.0, "01011-81800", "01643-31845", 100.0)
    # ---- лестница (рис. 678): дуга из трубы Ø34 на 4 лапах, две ступени
    HW._fig("M3310-003001A")
    xl = xo + s * 110.0; yl0, yl1 = y0 - 330.0, LY[1] + 200.0
    bm = bmesh.new()
    HPI_pipe(bm, HTO._round([P.p(xl, LZ[0], yl0), P.p(xl, LZ[0], yl1), P.p(xl, LZ[1], yl1), P.p(xl, LZ[1], yl0)], 0.09, 8), 0.017, 0.0135)
    for yy in LY:
        for zq in LZ:
            HPI._plate(bm, lambda t_, a, b, zq=zq, yy=yy: P.p(xo + s * (20.0 + t_), zq + a, yy + b), 0.0, 8.0, [(-15.0, -70.0), (15.0, -70.0), (15.0, 70.0), (-15.0, 70.0)],
                       [((0.0, q), 6.6) for q in (-45.0, 0.0, 45.0)], 16)
            xa, xb = sorted((xo + s * 27.5, xl - s * 16.0))
            for dq in (-22.5, 22.5):
                _box(bm, xa, xb, zq - 14.0, zq + 14.0, yy + dq - 5.0, yy + dq + 5.0)
    for yy in (y0 - 300.0, y0 + 60.0):                                                # ступени (просечной лист упрощён до плиты)
        xa, xb = sorted((xl - s * 20.0, xl + s * 110.0)); _box(bm, xa, xb, LZ[0] + 18.0, LZ[1] - 18.0, yy, yy + 30.0)
    _obj(coll, M, "fueltank_ladder", "561-54-8A984", bm, "black")
    for yy in LY:
        for zq in LZ:
            for q in (-45.0, 0.0, 45.0):
                _mbolt(coll, M, "fueltank_ladder", "01010-D1230", "01643-71232", P.p(xo + s * 28.0, zq, yy + q), N, 12.0, 30.0, 2.5)


def HPI_pipe(bm, pts, ro, ri, seg=16):
    import hd785_fuelpump as HFP
    HFP._pipe(bm, pts, ro, ri, seg)


FU = dict(R=92.5, Ri=88.0, H=508.0, y0=1345.0, x=1480.0, z=(624.0, 863.0), hx=(108.0, 323.0), hz=(49.0,), el=(42.0, 75.0, 36.0, 486.0), fb=(101.5, 16.0), tf=21.5, tc=16.5,
          pad=(88.0, 343.0, 79.5), inl=dict(x=1357.0, y=(381.0, 470.6), w=59.5, c=425.7, r=25.0, s=(38.9, 21.45)), out=dict(h=17.7, a=47.5, b=58.5, c=10.5, r=26.4, s=(25.4, 44.45)),
          head=[(-103.0, -103.0), (80.0, -103.0), (103.0, -80.0), (103.0, 52.0), (52.0, 103.0), (-103.0, 103.0)],
          bolts=[(-88.0, 88.0), (79.0, -86.0)])
# Фильтр 561-60-80201 — таблица docs/measure/hyd_cooler_piping.md (стр. 220 при 0,98 мм/пкс, рис. 352, 362): высоты от низа корпуса y0; fb — нижний фланец (радиус, толщина);
# tf, tc — верхний фланец и крышка; head — их контур в плане (a — наружу по x, b — вперёд); hx, hz — 4 резьбы М12 в приливе pad (низ, верх, полуширина);
# inl — порт входа под колодку трубы 561-61-85451 (2" код 61), out — порт выхода снизу (2½" код 61).
TWP = ((841.0, 1232.0, 418.0, "07002-61423", 15.0), (841.0, 1178.0, 421.0, "07002-62034", 17.0), (841.0, 1148.0, 454.0, "07002-62034", 17.0))   # гнёзда на внутренней стенке: торец x, y, z, кольцо, R бобышки
XPL, T_VP = 1370.0, 9.0                             # вертикальная плита полки: внутренняя грань |x| и толщина (вид спереди стр. 220: 1,369…1,376)
YSH, T_SH = 1484.0, 9.0                             # верх полки (стр. 220 и рис. 351 — одно число)
SHH = ((947.0, 641.0, 13.0), (1020.0, 552.0, 13.0), (1031.0, 595.0, 13.0), (953.0, 703.0, 13.0), (990.0, 675.0, 13.0), (1020.0, 790.0, 13.0), (1144.0, 698.0, 13.0))   # отверстия полки (|x|, z, r): рис. 351, ±10 мм
HV = dict(x0=1066.0, z0=-22.0, top=33.0, ears=((35.6, -117.0), (228.2, -117.0), (123.3, 91.7)))     # клапан подъёма 701-37-27000: ось золотника x, начало корпуса z, верх плиты 81130 над крышей;
#    лапы (вдоль машины; поперёк от оси золотника), мм — стр. 236 в масштабе 1:6,5; отверстия плиты на рис. 356 дают то же место ± 3 мм
BR3 = dict(x=(924.0, 1199.0), z=(525.0, 893.0), y=1700.0, t=9.0, h=140.0, bx=(974.0, 1159.0), by=(1577.0, 1671.0),
           hv=((966.1, 870.4), (1146.0, 870.4), (1146.0, 632.5)), hx_=((1003.0, 567.0), (1189.0, 567.0), (1091.0, 655.0)))   # кронштейн 561-60-81141: консоль; hv — под лапы клапана рулевого 702-21-02700: шаг 179,9 × 237,9 по стр. 227 (1:5), место по рис. 360


def filter_ports():
    """Порты фильтров для труб рис. 362, оси машины, м: [(вход: центр, выход: центр)] по z; вход смотрит в −x, выход — вниз."""
    k = 1e-3; I, O = FU["inl"], FU["out"]
    return [(Vector((I["x"], FU["y0"] + I["c"], z)) * k, Vector((FU["x"], FU["y0"] - O["h"], z)) * k) for z in FU["z"]]


def wall_port(i):
    """Гнездо i на внутренней стенке бака (a, b, c): торец и кольцо, оси машины, м."""
    x, y, z, pn, _ = TWP[i]; return Vector((x, y, z)) * 1e-3, pn


def _filter_unit(coll, M, tag, c, cover_pn, case_pn, plate_x, s):
    """Фильтр гидробака 561-60-80201 (рис. 352, 362, стр. 220): корпус 4 с фланцами, приливом под 4 болта и двумя портами, сетчатый стакан 5, элемент 6, клапан 7,
    пружина 8, кольцо 9, крышка 10 на 2 болтах 11 с шайбами 12, пробка 13. c — центр низа корпуса (Blender, м); ось вверх. Размеры — FU."""
    R, Ri, H, tf, tc = FU["R"], FU["Ri"], FU["H"], FU["tf"], FU["tc"]; I, O = FU["inl"], FU["out"]; Rb, hb = FU["fb"]
    head = [(s * a, b) for a, b in FU["head"]]; head = head if s > 0 else head[::-1]
    bl = [(s * a, b) for a, b in FU["bolts"]]; cx = c.x * 1000.0; cz = -c.y * 1000.0; cy = c.z * 1000.0; hz = FU["hz"][0]
    def cut(b_, x, dz, y, r, L):                                                       # глухое отверстие вдоль +x от плоскости |x| = x (вход резца на 1 мм раньше)
        q = SD._cyl_bm(P.p(s * (x - 1.0 + L / 2.0), cz + dz, cy + y), X, r / 1000.0, L / 1000.0, 32); SD.bool_bm(b_, q); q.free()
    bm = bmesh.new()
    HPI._rev(bm, c, Yu, [(Ri, hb), (Ri, H), (R, H), (R, hb), (Rb, hb), (Rb, 0.0), (O["r"], 0.0), (O["r"], hb)], 64, True)
    cut(bm, I["x"], 0.0, I["c"], I["r"], 60.0)                                         # проход порта входа сквозь стенку
    bolts4 = [(sz * hz, q) for q in FU["hx"] for sz in (-1, 1)]; ports4 = [(i * I["s"][0], I["c"] + k * I["s"][1]) for i in (-1, 1) for k in (-1, 1)]
    for dz, q in bolts4:                                                              # болт 14 М12 × 35 входит на 23,5 мм; отверстие заходит в стенку корпуса, полость не вскрывает
        cut(bm, abs(plate_x), dz, q, 5.1, 27.0)
    def lug(x0, w, ya, yb, holes):                                                    # прилив от плоскости |x| = x0 до стенки корпуса: контур в плане с дугой по стенке
        r = R - 1.5; a0 = math.asin(w / r); arc = [(-r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, -a0, 25)]
        pl = [(x0 - abs(cx), -w), (x0 - abs(cx), w)] + arc; pl = [(s * a, b) for a, b in pl]; pl = pl if s < 0 else pl[::-1]
        g = bmesh.new(); HPI._plate(g, lambda t_, a, b: P.p(cx + a, cz + b, cy + ya + t_), 0.0, yb - ya, pl, [], 8)
        bmesh.ops.recalc_face_normals(g, faces=g.faces[:])
        for dz, q, rr, L in holes:
            cut(g, x0, dz, q, rr, L)
        _merge(bm, g)
    lug(abs(plate_x), FU["pad"][2], FU["pad"][0], FU["pad"][1], [(dz, q, 5.1, 40.0) for dz, q in bolts4])
    lug(I["x"], I["w"], I["y"][0], I["y"][1], [(0.0, I["c"], I["r"], 90.0)] + [(dz, q, 5.1, 29.0) for dz, q in ports4])
    a, b, k = O["a"], O["b"], O["c"]                                                    # прилив порта выхода: восьмигранник под нижним фланцем
    HPI._plate(bm, lambda t_, p, q: P.p(cx + p, cz + q, cy + t_), -O["h"], 0.3, [(-a, -b + k), (-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k)],
               [((0.0, 0.0), O["r"])] + [((i * O["s"][0], j * O["s"][1]), 5.1) for i in (-1, 1) for j in (-1, 1)], 40)
    HPI._plate(bm, lambda t_, a, b: c + X * (a / 1000.0) + Zf * (b / 1000.0) + Yu * ((H + t_) / 1000.0), 0.0, tf, head, [((0.0, 0.0), Ri)] + [(q, 6.0) for q in bl], 48)
    _obj(coll, M, tag + "_case", case_pn, bm, "black"); f = hb + 6.0
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(0, f), (80.0, f), (80.0, f + 6.0), (76.0, f + 6.0), (76.0, f + 3.0), (40.0, f + 3.0), (40.0, f + 138.0), (37.0, f + 138.0), (37.0, f + 3.1), (0, f + 3.1)], 32); _obj(coll, M, tag + "_strainer", "56B-60-17120", bm, "zinc")
    e0, e1_, ea, eb = FU["el"]; T = H + tf
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(e0, ea), (e1_, ea), (e1_, eb), (e0, eb)], 40, True); _obj(coll, M, tag + "_element", "07063-51210", bm, "bronze", 900.0)
    bm = bmesh.new(); HPI._rev(bm, c, Yu, [(0, eb + 1.0), (e1_ + 4.0, eb + 1.0), (e1_ + 4.0, eb + 5.0), (22.0, eb + 5.0), (22.0, eb + 22.0), (0, eb + 22.0)], 40); HPI._rev(bm, c, Yu, [(0, eb - 60.0), (9.0, eb - 60.0), (9.0, eb + 0.9), (0, eb + 0.9)], 16); _obj(coll, M, tag + "_valve", "07069-15560", bm, "zinc")
    bm = bmesh.new(); HPI._helix(bm, c + Yu * ((eb + 5.1) / 1000.0), Yu, 0.062, 0.0025, (T - 0.1 - eb - 5.1) / 1000.0, 4.5); _obj(coll, M, tag + "_spring", "07069-34080", bm, "steel")   # от тарелки клапана до крышки
    ct = c + Yu * (T / 1000.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: ct + X * (a / 1000.0) + Zf * (b / 1000.0) + Yu * (t_ / 1000.0), 0.0, tc, head, [((0.0, 0.0), 4.4)] + [(q, 7.6) for q in bl], 16)
    _groove(bm, ct, Yu, Ri + 1.0, Ri + 4.2, -1.0, 2.9)
    _obj(coll, M, tag + "_cover", cover_pn, bm, "black")
    _oring(coll, M, tag + "_oring", "07000-F5190", ct + Yu * 0.00145, Yu, Ri + 2.6, 1.4)
    for qa, qb in bl:
        _mbolt(coll, M, tag + "_cover", "01010-81440", "01643-31445", ct + X * (qa / 1000.0) + Zf * (qb / 1000.0) + Yu * (tc / 1000.0), Yu, 14.0, 40.0, 3.0)
    bm = bmesh.new(); HPI._rev(bm, ct, Yu, [(0, tc - 12.0), (4.3, tc - 12.0), (4.3, tc + 0.1), (9.0, tc + 0.1), (9.0, tc + 8.0), (0, tc + 8.0)], 6); _obj(coll, M, tag + "_plug", "07042-80108", bm, "zinc")
    for dz, q in bolts4:                                                              # 4 болта 14 с шайбами 15 сквозь вертикальную плиту в прилив корпуса
        _mbolt(coll, M, tag + "_mount", "01010-81235", "01643-31232", P.p(s * XPL, cz + dz, cy + q), -X * s, 12.0, 35.0, 2.5)


def _sfr(T):
    """Скос гидробака: середина, нормаль наружу n, касательная e (наружу-вниз) — в осях сцены."""
    s = T["s"]; L = math.hypot(*CH)
    c = P.p(s * (T["x1"] - CH[0] / 2), 0.0, T["y1"] - CH[1] / 2); n = Vector((s * CH[1] / L, 0.0, CH[0] / L)); e = Vector((s * CH[0] / L, 0.0, -CH[1] / L)); return c, n, e


# корпус фильтра поз. 1 на скосе [П15а…П15р]: ось — нормаль скоса, t — от наружной плоскости скоса, мм; фланец с крышкой стоят по кромкам бака, повёрнуты только камера и патрубок (th)
RF = dict(z=30.0, s0=0.5, R=91.5, Ri=86.5, top=146.0, bot=-369.5, tb=12.0, fl=106.0, cut=60.0, tf=15.0, tc=16.0, pad=(181.0, 110.0, 26.0, 121.0, 6.0),
          ch=(172.0, 105.0, 20.0, 105.7, 6.0), tpl=(181.5, 117.5, 25.0, 6.0), pipe=(73.0, 2.0, 30.25, 26.4, 277.5), th=6.8)
RFB = ((-86.0, -87.0), (86.0, 87.0))                # 2 болта 8 крышки 6 по диагонали [П15е]


def _rf_axes(n_, e_):
    """Оси повёрнутой камеры: вдоль патрубка (вперёд и чуть вверх по скосу) и поперёк (наружу-вниз)."""
    c, s = math.cos(math.radians(RF["th"])), math.sin(math.radians(RF["th"])); return Zf * c - e_ * s, Zf * s + e_ * c


def return_pipe_end(T=None):
    """Торец патрубка корпуса фильтра возврата и направление его оси наружу — для муфты 07332-12000 и трубы 561-61-8A631 (осей сцены, м)."""
    c, n, e = _sfr(T or HT); O = c + Zf * (RF["z"] / 1000.0) + e * (RF["s0"] / 1000.0); a, b = _rf_axes(n, e); ph, ps, _, _, pz = RF["pipe"]
    return O + a * (pz / 1000.0) + b * (ps / 1000.0) + n * (ph / 1000.0), a


def _return_housing(bm, T):
    """Корпус фильтра рулевого и подъёма (стр. 220: A-A, виды сбоку, сверху, спереди; рис. 351, 371): труба сквозь скос, накладка 6 мм на скосе, сварная камера впереди
    с патрубком Ø60,5 (повёрнуты на 6,8°), верхний лист камеры, фланец под крышку 6 с ушком над камерой, донышко с выходом."""
    c, n, e = _sfr(T); O = c + Zf * (RF["z"] / 1000.0) + e * (RF["s0"] / 1000.0); R, Ri, tp, bt, tb = RF["R"], RF["Ri"], RF["top"], RF["bot"], RF["tb"]
    ph, ps, pr, pi_, pz = RF["pipe"]; F, cu, tf = RF["fl"], RF["cut"], RF["tf"]; ct, st = math.cos(math.radians(RF["th"])), math.sin(math.radians(RF["th"]))
    pa, pb, pr_, pR, pt = RF["pad"]; ca, cb, cr, cv, cw = RF["ch"]; la, lb, lr, lt = RF["tpl"]; t1 = tp - tf; t0 = t1 - lt                       # t0…t1 — верхний лист камеры, t1…tp — фланец
    E = np.array([list(Zf), list(e), list(n)]).T                                      # местные оси: a — вперёд (z машины), b — вниз по скосу, t — по нормали
    k_ = cv - cb + cr * math.sqrt(2.0)                                                # скос стенок камеры 45° к трубе: контур, утопленный на радиус угла
    CHP = [(ca - cr, -(cb - cr)), (ca - cr, cb - cr), (cb - cr + k_, cb - cr), (k_, 0.0), (cb - cr + k_, -(cb - cr))]
    FLP = [(-F, -F), (64.0, -F), (84.0, -128.0), (F, -128.0), (F, F), (-F + cu, F), (-F, F - cu)]                                            # фланец: срезан задний нижний угол, вверху впереди — ушко над камерой

    def rr(q, a1, b1, r):                                                             # лист впереди трубы: от оси трубы до a1, полуширина b1, углы r
        d = np.abs(q - np.array([a1 / 2.0, 0.0])) - np.array([a1 / 2.0 - r, b1 - r]); return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - r

    def fn(Q):
        a, b, t = Q.T; q = np.stack([a, b], 1); q1 = np.stack([ct * a - st * b, st * a + ct * b], 1); Q1 = np.stack([q1[:, 0], q1[:, 1], t], 1); r = np.hypot(a, b)
        f = SD.cyl(Q, (0, 0, 0), 2, R, bt - tb, tp, 1.0)
        f = np.minimum(f, SD.cyl(Q, (0, 0, 0), 2, 97.0, bt - tb, bt, 1.0))                                                                   # донышко
        f = SD.smin(f, SD.extrude(SD.smin(rr(q1, pa, pb, pr_), r - pR, 24.0), t, -0.3, pt), 4.0)                                             # накладка на скосе
        dc = SD.poly2d(q1, CHP) - cr; f = SD.smin(f, SD.extrude(dc, t, 1.0, t1 - 1.0), 4.0)                                                  # стенки камеры
        g = np.minimum(SD.extrude(np.minimum(rr(q1, la, lb, lr), r - 96.0), t, t0, t1), SD.extrude(SD.poly2d(q, FLP), t, t0, tp)); f = SD.smin(f, g, 4.0)
        f = SD.smin(f, SD.cyl(Q1, (0, ps, ph), 0, pr, ca - 20.0, pz, 0.8), 6.0)
        v = SD.cyl(Q, (0, 0, 0), 2, Ri, bt, tp + 9.0)
        v = np.minimum(v, SD.extrude(dc + cw, t, pt, t0))                                                                                    # полость камеры с окном в стенке трубы
        v = np.minimum(v, SD.cyl(Q1, (0, ps, ph), 0, pi_, ca - 30.0, pz + 9.0))
        v = np.minimum(v, SD.cyl(Q, (0, 0, 0), 2, 34.0, bt - tb - 14.0, bt + 1.0))
        f = np.maximum(np.maximum(f, -v), t - tp)                                                                                            # галтели не выходят за плоскость стыка с крышкой
        f = np.maximum(f, -np.maximum(np.abs(r - 92.2) - 1.9, tp - 2.7 - t))                                                                 # канавка кольца 7
        for (qa, qb) in RFB:
            f = np.maximum(f, -SD.cyl(Q, (qa, qb, 0), 2, 6.0, t0 - 9.0, tp + 9.0))                                                           # резьба М14 сквозь фланец и лист
        return f
    g = SD.Grid(O, E, (-0.1290371, -0.1470371, -0.3890371), (0.2840371, 0.1290371, 0.1490371), 0.0025)
    _merge(bm, g.mesh_fn(lambda Q: fn(Q * 1000.0) / 1000.0))
    return O, n, e


def build_hyd_tank(coll, M):
    """Гидробак по рис. 351 (бак, фильтр поз. 1 мануала, сапун, указатель, донная крышка с подогревателями, сливной клапан), 352 (сетка горловины,
    кронштейны 561-60-81130 / 81141, два фильтра 561-60-80201, угольники), 376 (крышка горловины), 379 (крепление). Вид рисунков — спереди-снаружи."""
    import hd785_turbo_oil as HTO
    T = HT; s = T["s"]; xo = s * T["x1"]; xi = s * T["x0"]; N = X * s; Fr = Zf
    z0, z1, y0, y1 = T["z0"], T["z1"], T["y0"], T["y1"]
    cq = (s * 1018.0, 382.0)                                                          # крышка 16 с сапуном: рис. 351 (1,021; 0,390), стр. 220 (1,015; 0,374)
    c_, n, e1 = _sfr(T)
    cb = (s * 1412.0, 368.0)                                                          # донная крышка 22: рис. 351 (1,4145; 0,371)
    fb = P.p(s * (T["x1"] - 0.112 * CH[0]), 420.0, y1 - CH[1] * (1 - 0.112)); NK = 81.0    # горловина на скосе: рис. 351 и вид сбоку, z 0,420
    gz, gy = 198.0, 1536.0                                                            # указатель 20: рис. 351 (0,190; 1,530), лист 208 (0,205; 1,5425)
    dzv, dyv = 162.0, 1160.0                                                          # сливной клапан (деталь C): рис. 351
    PB = [(s * bx, bz) for bx in (911.0, 1183.0) for bz in (-36.0, 233.0)]            # 4 бобышки кронштейна 81130: рис. 351 и лист 208
    O1 = c_ + Zf * (RF["z"] / 1000.0) + e1 * (RF["s0"] / 1000.0)
    H = [(P.p(cq[0], cq[1], y1), Yu, 66.0, 30.0), (P.p(cb[0], cb[1], y0), Yu, 55.0, 30.0), (O1, n, RF["R"] - 0.6, 60.0),
         (P.p(xo, gz, gy), X, 24.5, 30.0), (fb, n, 28.3, 40.0), (P.p(xo, dzv, dyv), X, 8.0, 30.0)]
    B4 = [(78.0 * math.cos(math.radians(90 * i)), 78.0 * math.sin(math.radians(90 * i))) for i in range(4)]    # крышка 16: болты по осям (рис. 351)
    B4b = [(80.0 * math.cos(math.radians(90 * i + 45)), 80.0 * math.sin(math.radians(90 * i + 45))) for i in range(4)]   # донная: по диагоналям
    H += [(P.p(cb[0] + a, cb[1] + b, y0), Yu, 5.1, 30.0) for a, b in B4b]
    H += [(P.p(bx, bz, y1), Yu, 5.1, 30.0) for bx, bz in PB]
    H += [(P.p(xo, dzv + q, dyv), X, 4.25, 30.0) for q in (-32.0, 32.0)]
    import hd785_hyd_suction as SU                                                    # порт всасывания на внутренней стенке: проход и 4 М12 [П42]; общие точки — в модуле трубы 561-61-81110
    H += [(P.p(s * T["x0"], -q[1] * 1000.0, q[2] * 1000.0), X, r_ * 1000.0, 30.0) for q, a_, r_, L_ in SU.tank_pad_and_holes()[1]]
    H += [(P.p(s * T["x0"], z_, y_), X, r_ - 1.0, 30.0) for _, y_, z_, _, r_ in TWP]                                       # 3 гнезда угольников на внутренней стенке
    RB = ((1240.0, 1973.0), (1262.0, 1789.0), (897.0, 1532.0))                        # 3 круглые резьбовые бобышки передней стенки (рис. 351)

    def extra(bm):
        R = HPI._ring
        HPI._rev(bm, P.p(cq[0], cq[1], y1), Yu, [(66.0, -0.3), (98.0, -0.3), (98.0, 46.0), (96.0, 48.0), (72.6, 48.0), (72.6, 45.2), (69.0, 45.2), (69.0, 48.0), (66.0, 48.0)], 48, True)   # кольцо под крышку 16 с канавкой
        for a, b in B4:
            SD.bool_bm(bm, SD._cyl_bm(P.p(cq[0] + a * 1.077, cq[1] + b * 1.077, y1 + 38.0), Yu, 0.0051, 0.030, 16))
        R(bm, fb, n, 28.3, 36.0, -0.3, NK, 1.0)                                       # горловина
        for bx, bz in PB:
            R(bm, P.p(bx, bz, y1), Yu, 5.1, 12.0, -0.3, 23.0, 1.0)
        import hd785_hyd_lib as HL
        for x_, y_, z_, pn_, r_ in TWP:                                                # бобышка сквозь стенку: торец x_, гнездо с фаской под кольцо 07002
            g = HL.cyl(Vector((s * x_, y_, z_)) * 1e-3, Vector((s, 0, 0)), r_ / 1000.0, 0.026, 40); HL.cut(g, [HL.port_cut(Vector((s * x_, y_, z_)) * 1e-3, Vector((-s, 0, 0)), pn_, 0.030)]); _merge(bm, g)
        for ex, ey in RB:
            R(bm, P.p(s * ex, z1, ey), Fr, 5.1, 12.0, -0.3, 22.0, 1.0)
        for bx in BR3["bx"]:                                                          # 2 планки под кронштейн 561-60-81141, по 2 резьбы М12
            HPI._plate(bm, lambda t_, a, b, bx=bx: P.p(s * bx + a, z1 + t_, b), -0.3, 20.0, [(-16.0, 1560.0), (16.0, 1560.0), (16.0, 1688.0), (-16.0, 1688.0)], [((0.0, q), 5.1) for q in BR3["by"]], 12)
        for bx, by in ((1170.0, 1921.0), (1298.0, 1925.0)):                           # 2 колодки с двумя резьбами М10 на передней стенке
            HPI._plate(bm, lambda t_, a, b, bx=bx, by=by: P.p(s * bx + a, z1 + t_, by + b), -0.3, 25.0, [(-36.0, -15.0), (36.0, -15.0), (36.0, 15.0), (-36.0, 15.0)], [((q, 0.0), 4.25) for q in (-17.0, 17.0)], 12)
        HPI._plate(bm, lambda t_, a, b: P.p(s * PAD[0] + a, PAD[1] + b, y1 + t_), -0.3, PAD[2], [(-15.5, -29.5), (15.5, -29.5), (15.5, 26.7), (-15.5, 26.7)], [((0.0, q), 5.1) for q in (-PAD[3], PAD[3])], 12)   # колодка кронштейна 561-61-83720 на крыше: длинной стороной вдоль машины, 2 × М12 [П40]
        HPI._plate(bm, lambda t_, a, b: P.p(s * CLB[0] - s * a, z0 - t_, CLB[1] + b), -0.3, CLB[2], [(-13.0, -24.0), (13.0, -24.0), (13.0, 24.0), (-13.0, 24.0)], [((0.0, 0.0), 5.1)], 16)   # прилив под хомут 07094-10518 трубы 561-61-8A340, М12 [П41]
        # полка (рис. 351): лист 9 мм, внутренняя кромка сходит к баку, отверстия под рукава и болты блока 365
        sh = [(s * 878.0, z1 - 0.3), (s * 880.0, 548.0), (s * 912.0, 585.0), (s * 953.0, 812.0), (s * 961.0, 822.0), (s * XPL, 822.0), (s * XPL, z1 - 0.3)]
        HPI._plate(bm, lambda t_, a, b: P.p(a, b, YSH - T_SH + t_), 0.0, T_SH, sh if s > 0 else sh[::-1], [((s * x_, z_), r_) for x_, z_, r_ in SHH], 20)
        fb_ = [(s * 985.0, -30.0), (s * 1330.0, -30.0), (s * 1352.0, -12.0), (s * XPL, -12.0), (s * XPL, 0.0), (s * 985.0, 0.0)]
        HPI._plate(bm, lambda t_, a, b: P.p(a, 800.0 + t_, YSH - T_SH - 0.1 + b), 0.0, 9.0, fb_ if s > 0 else fb_[::-1], [], 8)   # отбортовка переднего края; угол срезан под головку болта 14 (ОЦЕНКА)
        for x_, z_ in ((936.0, 602.0), (942.0, 770.0), (975.0, 806.0), (1128.0, 806.0)):          # 4 колодки клипс на полке
            _box(bm, s * x_ - 12.0, s * x_ + 12.0, z_ - 12.0, z_ + 12.0, YSH - 0.1, YSH + 22.0)
        xa, xb = sorted((s * XPL, s * (XPL + T_VP)))                                   # вертикальная плита под фильтры: 8 болтов, окно Ø50, задний низ — косынкой к баку
        pr = [(z1 - 0.3, 1384.0), (z1 + 18.0, 1396.0), (z1 + 36.0, 1428.0), (z1 + 62.0, 1436.0), (930.0, 1436.0), (944.0, 1450.0), (944.0, 1691.0), (930.0, 1705.0), (z1 - 0.3, 1705.0)]
        HPI._plate(bm, lambda t_, a, b: P.p(xa + t_, a, b), 0.0, xb - xa, pr, [((zf_ + sz * FU["hz"][0], FU["y0"] + q), 6.6) for zf_ in FU["z"] for q in FU["hx"] for sz in (-1, 1)] + [((745.0, 1643.5), 25.0)], 20)
        _channel(bm, T, LOW["h"], 174.0, 458.0, 141.0)                                # швеллер нижней опоры (стр. 220, штриховой контур)
        _return_housing(bm, T)

    eyes = [(870.0, 455.0, True), (1243.0, z0 + 14.0, False)]                          # рис. 351: передний внутренний — вдоль борта, задний у скоса — поперёк
    _tank_common(coll, M, T, "hydtank", "561-84-8A561", "H0100-011001B", chamfer=CH, holes=H, extra=extra, disc=(88.0, 88.0), eyes=eyes, baffles=[])
    # ---- внутреннее устройство бака (стр. 220, A-A): крестовая перегородка с раскосами, сливная труба фильтра с рассеивателем — части сварного бака
    bm = bmesh.new(); za, zb = z0 + 130.0, z1 - 70.0; xv, yh = 1185.0, 1551.5; t = T["t"]
    HPI._plate(bm, lambda t_, a, b: P.p(s * xv + t_, a, b), -3.0, 3.0, [(za, 1222.0), (zb, 1222.0), (zb, yh - 3.1), (za, yh - 3.1)], [(((za + zb) / 2 + q, 1390.0), 55.0) for q in (-90.0, 90.0)], 24)
    zp = RF["z"] + 45.0                                                                 # A-A: полка перегородки кончается у трубы слива (x 1,085…1,10), левый раскос — за трубой
    hp = [(s * 1112.0, za), (s * 1393.0, za), (s * 1393.0, zb), (s * 1005.0, zb), (s * 1005.0, zp), (s * 1112.0, zp)]
    HPI._plate(bm, lambda t_, a, b: P.p(a, b, yh + t_), -3.0, 3.0, hp if s > 0 else hp[::-1], [((s * 1290.0, (za + zb) / 2), 55.0)], 24)
    HPI._plate(bm, lambda t_, a, b: P.p(s * xv + t_, a, b), -3.0, 3.0, [(za + 150.0, yh + 3.1), (zb, yh + 3.1), (zb, 1890.0), (za + 150.0, 1890.0)], [(((za + 150.0 + zb) / 2, 1720.0), 45.0)], 24)
    for c0, ax in (((xv, 1222.0), (0, -1)), ((xv, 1890.0), (0, 1)), ((1005.0, yh), (-1, 0)), ((1393.0, yh), (1, 0))):    # раскосы-вилки на стенки
        L_ = (c0[1] - y0 - t) if ax[1] < 0 else (y1 - t - c0[1]) if ax[1] > 0 else (c0[0] - T["x0"] - t) if ax[0] < 0 else (T["x1"] - t - c0[0])
        z_a = za + 150.0 if ax[1] > 0 else zp if ax[0] < 0 else za
        for sg in (-1, 1):
            a0 = np.array(c0, float); d_ = np.array(ax, float); p_ = np.array([-d_[1], d_[0]]) * sg; a1 = a0 + (d_ + p_) * L_; w = (d_ - p_) / math.sqrt(2) * 3.0
            q = [a0 - w, a1 - w - d_ * 0.2, a1 + w - d_ * 4.4, a0 + w]
            sub = bmesh.new(); _profile_z(sub, [(s * u, v) for u, v in q], z_a, zb); _merge(bm, sub)
    _obj(coll, M, "hydtank_baffle", "(перегородка, в сборе 561-84-8A561)", bm, "steel")["sub"] = 1
    b0 = O1 + n * ((RF["bot"] - RF["tb"]) / 1000.0); xd = 952.0; L1 = (abs(b0.x) * 1000.0 - xd) / (1000.0 * abs(n.x)); k = b0 - n * L1
    path = HTO._round([b0 - n * 0.0001, k, P.p(s * xd, RF["z"], 1240.0)], 0.12, 14)
    bm = bmesh.new(); HPI_pipe(bm, path, 0.037, 0.034, 28); _obj(coll, M, "hydtank_return_pipe", "(труба слива, в сборе 561-84-8A561)", bm, "steel")["sub"] = 1

    def dif(Q):                                                                       # рассеиватель: стакан Ø82 с отверстиями Ø8,4, 20 в ряду, 7 рядов
        x_, z_, y_ = Q.T; r = np.hypot(x_ - xd, z_ - RF["z"]); f = np.minimum(np.maximum(np.maximum(r - 41.0, 38.0 - r), np.abs(y_ - 1195.0) - 48.0), SD.cyl(Q, (xd, RF["z"], 0), 2, 41.0, 1145.0, 1149.0))
        u = ((np.arctan2(z_ - RF["z"], x_ - xd) / (2 * math.pi) * 20 + 0.5) % 1.0 - 0.5) * 12.9; v = ((y_ - 1161.0) / 12.0 + 0.5) % 1.0 * 12.0 - 6.0
        return np.maximum(f, 4.2 - np.where((r > 30) & (y_ > 1155) & (y_ < 1239), np.hypot(u, v), 99.0))
    _sdf(coll, M, "hydtank_diffuser", "(рассеиватель, в сборе 561-84-8A561)", dif, (xd - 43, RF["z"] - 43, 1143), (xd + 43, RF["z"] + 43, 1245), s, 1.5, "zinc")["sub"] = 1
    # ---- рис. 351: крышка 16 с сапуном 13–15, кольцо 17, 4 болта 18 с шайбами 19
    c0 = P.p(cq[0], cq[1], y1 + 48.0)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cq[0] + a, cq[1] + b, y1 + 48.0 + t_), 0.0, 10.0, [(98.0 * math.cos(2 * math.pi * i / 48), 98.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((0.0, 0.0), 14.0)] + [((a * 1.077, b * 1.077), 6.6) for a, b in B4], 16)
    _obj(coll, M, "hydtank_cover_top", "569-60-81131", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B2140", c0 - Yu * 0.0014, Yu, 70.8, 1.4)
    c1 = c0 + Yu * 0.010
    bm = bmesh.new(); HPI._rev(bm, c1, Yu, [(0, -30.0), (13.5, -30.0), (13.5, 0.1), (22.0, 0.1), (22.0, 12.0), (15.0, 14.0), (15.0, 26.0), (8.0, 28.0), (8.0, 62.0), (0, 62.0)], 24)
    _obj(coll, M, "hydtank_breather", "566-60-15362", bm, "zinc")
    bm = bmesh.new(); HPI._ring(bm, c1, Yu, 15.6, 30.0, 14.5, 40.0, 1.0); _obj(coll, M, "hydtank_breather_element", "421-60-35170", bm, "bronze")
    bm = bmesh.new(); HPI._rev(bm, c1, Yu, [(8.2, 58.0), (8.2, 54.0), (31.5, 54.0), (31.5, 15.0), (34.5, 15.0), (34.5, 54.0), (30.0, 58.0)], 32, True); _obj(coll, M, "hydtank_breather_cover", "421-60-35180", bm, "black")
    bm = bmesh.new(); HPI._rev(bm, c1, Yu, [(0, 58.1), (13.5, 58.1), (13.5, 80.0), (11.0, 82.0), (0, 82.0)], 6); cut = SD._cyl_bm(c1 + Yu * 0.0581, Yu, 0.00805, 0.0120, 32); SD.bool_bm(bm, cut); cut.free(); _obj(coll, M, "hydtank_breather_nut", "(гайка сапуна, в сборе 566-60-15362)", bm, "zinc")["sub"] = 1
    for a, b in B4:
        _mbolt(coll, M, "hydtank_cover", "01010-81230", "01643-31232", P.p(cq[0] + a * 1.077, cq[1] + b * 1.077, y1 + 58.0), Yu, 12.0, 30.0, 2.5)
    # ---- фильтр поз. 1 мануала: стакан 2, элемент 3, клапан 4, пружина 5, крышка 6 с кольцом-ручкой, кольцо 7, 2 болта 8; деталь A: пробка 12, штуцер прокачки 11, колпачок 10
    cs = O1 + n * (RF["top"] / 1000.0); F_, cu, tc = RF["fl"], RF["cut"], RF["tc"]
    co = [(-F_, -F_), (F_ - cu, -F_), (F_, -F_ + cu), (F_, F_), (-F_ + cu, F_), (-F_, F_ - cu)]
    cov = lambda t_, a, b: cs + n * (t_ / 1000.0) + Zf * (a / 1000.0) + e1 * (b / 1000.0)
    bm = bmesh.new(); HPI._plate(bm, cov, 0.0, tc, co, [((q[0], q[1]), 7.6) for q in RFB] + [((0.0, 0.0), 6.0)], 16)
    arc = lambda r, k: (r * math.cos(math.radians(90.0 + 270.0 * k / 27)), r * math.sin(math.radians(90.0 + 270.0 * k / 27)))
    HPI._plate(bm, cov, tc - 0.2, tc + 42.0, [arc(32.5, k) for k in range(28)] + [arc(29.5, k) for k in range(27, -1, -1)], [], 8)                     # приварное ограждение штуцера: труба Ø65 с вырезанной четвертью вперёд-вниз
    _obj(coll, M, "hydtank_strainer_cover", "561-60-81150", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B5190", cs - n * 0.0013, n, 92.2, 1.4)
    tv = 88.5                                                                         # низ тарелки клапана 4 = верх элемента 3
    bm = bmesh.new(); HPI._rev(bm, O1, n, [(56.0, -363.4), (75.6, -363.4), (75.6, tv - 0.1), (56.0, tv - 0.1)], 40, True); _obj(coll, M, "hydtank_element", "569-60-88210", bm, "bronze", 900.0)
    bm = bmesh.new(); HPI._rev(bm, O1, n, [(35.5, -369.4), (82.0, -369.4), (85.5, -366.0), (85.5, -357.0), (82.5, -357.0), (82.5, -363.5), (38.5, -363.5), (38.5, -228.0), (35.5, -228.0)], 40, True); _obj(coll, M, "hydtank_strainer", "56B-60-17120", bm, "zinc")
    bm = bmesh.new()                                                                  # перепускной клапан 4: тарелка с бортиком и седлом, ступица на 3 рёбрах, стержень с упором; грибок прижат к седлу снизу пружиной (на A-A не показана — ОЦЕНКА)
    HPI._rev(bm, O1, n, [(36.0, tv - 9.0), (46.0, tv - 9.0), (46.0, tv), (77.0, tv), (77.0, tv + 11.0), (74.0, tv + 11.0), (74.0, tv + 4.5), (36.0, tv + 4.5)], 40, True)
    HPI._rev(bm, O1, n, [(0, -43.0), (6.5, -43.0), (6.5, -9.0), (14.0, -9.0), (17.0, 0.0), (28.0, 0.0), (28.0, 7.0), (6.5, 7.0), (6.5, tv), (13.0, tv), (13.0, 118.0), (6.5, 118.0), (6.5, 125.0), (0, 125.0)], 24)
    HPI._rev(bm, O1, n, [(7.0, 69.0), (42.0, 69.0), (42.0, tv - 9.1), (7.0, tv - 9.1)], 32, True)
    HPI._helix(bm, O1 + n * 0.0071, n, 0.021, 0.00175, 0.0618, 6.0)
    for k in range(3):
        an = math.radians(90 + 120 * k); d_ = Zf * math.cos(an) + e1 * math.sin(an); w_ = Zf * -math.sin(an) + e1 * math.cos(an)
        HPI._plate(bm, lambda t_, a, b, d_=d_, w_=w_: O1 + w_ * (t_ / 1000.0) + d_ * (a / 1000.0) + n * (b / 1000.0), -3.0, 3.0, [(12.6, tv), (37.0, tv), (37.0, tv + 6.0), (17.0, 112.0), (12.6, 112.0)], [], 8)
    _obj(coll, M, "hydtank_bypass_valve", "208-60-71160", bm, "zinc")
    rw = 4.0; bm = bmesh.new(); HPI._helix(bm, O1 + n * ((tv + 4.6) / 1000.0), n, 0.0685, rw / 1000.0, (RF["top"] - 0.1 - tv - 4.6) / 1000.0, 3.0); _obj(coll, M, "hydtank_spring", "07069-34075", bm, "steel")
    for qa, qb in RFB:
        _mbolt(coll, M, "hydtank_strainer", "01010-81440", "01643-31445", cs + Zf * (qa / 1000.0) + e1 * (qb / 1000.0) + n * (tc / 1000.0), n, 14.0, 40.0, 3.0)
    cbl = cs + n * (tc / 1000.0)
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(5.05, 0.1), (11.0, 0.1), (11.0, 12.0), (5.05, 12.0)], 6, True); HPI._rev(bm, cbl, n, [(5.05, -12.0), (5.9, -12.0), (5.9, 0.0), (5.05, 0.0)], 20, True); _obj(coll, M, "hydtank_bleed_plug", "581-32-12140", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(1.2, -8.0), (4.9, -8.0), (4.9, 14.0), (6.0, 14.0), (6.0, 20.0), (3.5, 20.0), (3.5, 28.0), (1.2, 28.0)], 24, True); _obj(coll, M, "hydtank_bleeder", "566-32-11431", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cbl, n, [(0, 28.1), (3.6, 28.1), (3.6, 20.2), (6.2, 20.2), (6.2, 30.0), (0, 32.0)], 20); _obj(coll, M, "hydtank_bleeder_cap", "232-32-11350", bm, "rubber", RHO_RB)
    # ---- указатель 20 с кольцом 21; донная крышка 22, кольцо 17, подогреватели 23 с хомутами 24, 4 болта 18
    bm = bmesh.new(); HPI._rev(bm, P.p(xo, gz, gy), N, [(0, -12.0), (24.0, -12.0), (24.0, 2.5), (34.0, 2.5), (34.0, 14.0), (22.0, 14.0), (22.0, 9.0), (0, 9.0)], 32)
    _obj(coll, M, "hydtank_gauge", "561-60-62530", bm, "zinc")
    _oring(coll, M, "hydtank_oring", "07002-65234", P.p(xo + s * 1.2, gz, gy), N, 28.0, 1.2)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(cb[0] + a, cb[1] + b, y0 - 12.0 + t_), 0.0, 12.0, [(100.0 * math.cos(2 * math.pi * i / 48), 100.0 * math.sin(2 * math.pi * i / 48)) for i in range(48)],
                                 [((sg * 30.0, 0.0), 11.0) for sg in (1, -1)] + [((a, b), 6.6) for a, b in B4b], 16)
    _groove(bm, P.p(cb[0], cb[1], y0), -Yu, 64.4, 67.6, -1.0, 2.9)
    _obj(coll, M, "hydtank_cover_bottom", "561-84-83410", bm, "black")
    _oring(coll, M, "hydtank_oring", "07000-B2140", P.p(cb[0], cb[1], y0 - 1.45), Yu, 66.0, 1.4)
    for sg in (1, -1):
        ch_ = P.p(cb[0] + sg * 30.0, cb[1], y0)
        bm = bmesh.new(); HPI._rev(bm, ch_, Yu, [(0, -70.0), (13.0, -70.0), (13.0, -40.0), (10.9, -38.0), (10.9, 260.0), (0, 260.0)], 6); _obj(coll, M, "hydtank_heater", "600-815-9640", bm, "zinc")
        bm = bmesh.new(); HPI._ring(bm, ch_, Yu, 13.1, 14.6, -66.0, -56.0, 0.3); _obj(coll, M, "hydtank_heater_band", "08034-20834", bm, "zinc")
    for a, b in B4b:
        _mbolt(coll, M, "hydtank_cover", "01010-81230", "01643-31232", P.p(cb[0] + a, cb[1] + b, y0 - 12.0), -Yu, 12.0, 30.0, 2.5)
    # ---- сливной клапан 6693-22-5600 (деталь C): корпус 25, клапан 26, пробка 27, штифт 28, кольцо 29, 2 болта 30 с шайбами 31
    cd = P.p(xo, dzv, dyv)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(xo + s * t_, dzv + a, dyv + b), 0.0, 12.0, [(46.0 * math.cos(2 * math.pi * i / 32), 22.0 * math.sin(2 * math.pi * i / 32)) for i in range(32)],
                                 [((0.0, 0.0), 8.0), ((-32.0, 0.0), 5.5), ((32.0, 0.0), 5.5)], 16)
    _fitting(bm, cd, N, [(12.0, 16.0, False), (52.0, 16.0, False)], 8.0)
    _obj(coll, M, "hydtank_drain_body", "6693-22-5600", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd, N, [(0, 52.1), (13.0, 52.1), (13.0, 66.0), (0, 66.0)], 6); _obj(coll, M, "hydtank_drain_valve", "6693-22-5620", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd + N * 0.032, -Yu, [(0, 16.1), (8.0, 16.1), (8.0, 26.0), (0, 26.0)], 6); _obj(coll, M, "hydtank_drain_plug", "07040-02412", bm, "zinc")
    bm = bmesh.new(); HPI._rev(bm, cd + N * 0.032, Yu, [(0, 16.05), (2.5, 16.05), (2.5, 30.0), (0, 30.0)], 10); _obj(coll, M, "hydtank_drain_dowel", "04020-00514", bm, "steel")
    _oring(coll, M, "hydtank_oring", "07000-B3028", cd, N, 14.0)
    for q in (-32.0, 32.0):
        _mbolt(coll, M, "hydtank_drain", "01010-81025", "01643-31032", P.p(xo + s * 12.0, dzv + q, dyv), N, 10.0, 25.0)
    # ---- рис. 352 / 376: сетка горловины 1 и крышка, кронштейны 2 и 3, два фильтра, угольники 16 и 19
    HW._fig("H0100-011002")
    bm = bmesh.new(); HPI._rev(bm, fb, n, [(24.0, NK - 180.0), (27.0, NK - 180.0), (27.0, NK - 0.2), (24.0, NK - 0.2)], 28, True)
    HPI._rev(bm, fb, n, [(0, NK - 183.5), (27.0, NK - 183.5), (27.0, NK - 180.2), (0, NK - 180.2)], 28)
    _obj(coll, M, "hydtank_filler_strainer", "07056-10045", bm, "zinc")
    HW._fig("H0100-011026")
    bm = bmesh.new(); HPI._ring(bm, fb, n, 28.6, 35.0, NK, NK + 0.3, 0.02); _obj(coll, M, "hydtank_cap_gasket", "07051-00005", bm, "rubber", RHO_RB)
    bm = bmesh.new(); HPI._rev(bm, fb, n, [(0, NK + 0.4), (37.0, NK + 0.4), (37.0, NK - 22.0), (43.0, NK - 22.0), (43.0, NK + 10.0), (36.0, NK + 16.0), (0, NK + 16.0)], 32)
    sub = bmesh.new(); vs = [sub.verts.new(fb + n * (h / 1000.0) + Zf * (a / 1000.0) + e1 * (b / 1000.0)) for h in (NK + 15.0, NK + 38.0) for a in (-58.0, 58.0) for b in (-9.0, 9.0)]   # Т-образная ручка (вид сбоку стр. 220)
    for f_ in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        sub.faces.new([vs[i] for i in f_])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:]); bmesh.ops.bevel(sub, geom=sub.edges[:], offset=0.004, segments=2, affect='EDGES'); _merge(bm, sub)
    _obj(coll, M, "hydtank_cap", "07092-01000", bm, "black")
    HW._fig("H0100-011002")
    xs = sorted(b[0] for b in PB); zs = sorted(b[1] for b in PB)
    bm = bmesh.new(); HPI._plate(bm, lambda t_, a, b: P.p(a, b, y1 + 23.0 + t_), 0.0, 10.0, [(xs[0] - 20.0, zs[0] - 20.0), (xs[-1] + 20.0, zs[0] - 20.0), (xs[-1] + 20.0, zs[-1] + 20.0), (xs[0] - 20.0, zs[-1] + 20.0)],
                                 [((bx, bz), 6.6) for bx, bz in PB] + [((s * (HV["x0"] + w_), HV["z0"] + u_), 6.6) for u_, w_ in HV["ears"]], 16)   # 3 отверстия под болты клапана подъёма: рис. 356 и стр. 236 (до 24.12.2026 — оценка, мимо до 47 мм)
    for u_, w_ in HV["ears"]:                                                          # приварные гайки M12 под плитой: гаек в каталоге нет, болт M12 × 110 выходит на 16 мм
        FST.nut(bm, P.p(s * (HV["x0"] + w_), HV["z0"] + u_, y1 + 23.02), -Yu, 0.012, 0.0098)
    _obj(coll, M, "hydtank_bracket_top", "561-60-81130", bm, "black")
    for bx, bz in PB:
        _mbolt(coll, M, "hydtank_bracket_top", "01010-81230", "01643-31232", P.p(bx, bz, y1 + 33.0), Yu, 12.0, 30.0, 2.5)
    (xa, xb), (za, zb), yt, tt, hh = BR3["x"], BR3["z"], BR3["y"], BR3["t"], BR3["h"]
    bm = bmesh.new()                                                                  # кронштейн 3: площадка, задняя отбортовка на планках бака, наружная косынка
    pl = [(xa, za + 12.0), (xa + 0.1, zb - 16.0), (xa + 16.0, zb), (xb - 18.0, zb), (xb, zb - 18.0), (xb, za + 12.0)]
    HPI._plate(bm, lambda t_, a, b: P.p(s * a, b, yt - tt + t_), 0.0, tt, pl, [((x_, z_), 6.75) for x_, z_ in BR3["hv"]] + [((x_, z_), 6.75) for x_, z_ in BR3["hx_"]], 16)
    sub = bmesh.new()                                                                 # гиб R 12 и вертикальный лист: профиль в плоскости z–y, выдавлен по x
    pf = [(za, yt - hh), (za + tt, yt - hh)] + [(za + 12.0 - 3.0 * math.cos(math.radians(a)), yt - 12.0 + 3.0 * math.sin(math.radians(a))) for a in range(0, 91, 15)] + \
         [(za + 12.05, yt - tt), (za + 12.05, yt)] + [(za + 12.0 - 12.0 * math.cos(math.radians(a)), yt - 12.0 + 12.0 * math.sin(math.radians(a))) for a in range(90, -1, -15)]
    from mathutils.geometry import tessellate_polygon
    A_ = [sub.verts.new(P.p(s * xa, z_, y_)) for z_, y_ in pf]; B_ = [sub.verts.new(P.p(s * xb, z_, y_)) for z_, y_ in pf]; nn = len(pf)
    for q in range(nn):
        sub.faces.new((A_[q], A_[(q + 1) % nn], B_[(q + 1) % nn], B_[q]))
    for t3 in tessellate_polygon([[Vector((z_, y_, 0.0)) for z_, y_ in pf]]):
        sub.faces.new([A_[i] for i in t3]); sub.faces.new([B_[i] for i in reversed(t3)])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
    for bx in BR3["bx"]:
        for by in BR3["by"]:
            SD.bool_bm(sub, SD._cyl_bm(P.p(s * bx, za + 4.0, by), Zf, 0.0068, 0.03, 20))
    _merge(bm, sub)
    gx = xb - 9.0; g_ = [(za + tt - 0.3, yt - tt + 0.2), (za + tt - 0.3, yt - hh + 4.0), (za + 26.0, yt - hh + 4.0), (zb - 34.0, yt - tt - 12.0), (zb - 26.0, yt - tt + 0.2)]
    HPI._plate(bm, lambda t_, a, b: P.p(s * (gx + t_), a, b), 0.0, 6.0, g_, [((za + 68.0, yt - 58.0), 11.0), ((za + 190.0, yt - 38.0), 5.5), ((za + 240.0, yt - 30.0), 5.5)], 16)
    _obj(coll, M, "hydtank_bracket_front", "561-60-81141", bm, "black")["hyd_dv_m12"] = True      # отверстия клапана рулевого уже в детали: add_hyd_demand.py второй раз не сверлит
    HW._fig("H0100-011001B")
    for bx in BR3["bx"]:
        for by in BR3["by"]:
            _mbolt(coll, M, "hydtank_bracket_front", "01010-81230", "01643-31232", P.p(s * bx, za + tt, by), Fr, 12.0, 30.0, 2.5)
    HW._fig("H0100-011002")
    for k, fz_ in enumerate(FU["z"]):
        _filter_unit(coll, M, "hydtank_filter", P.p(s * FU["x"], fz_, FU["y0"]), "561-60-81210", "561-60-81511" if k == 0 else "561-60-81510", s * (XPL + T_VP), s)
    import hd785_hyd_lib as HL; HL.mats(M); hd = (Vector((-s, 0, 0)), Vector((0, 0, 1)))                                      # угольники 16 и 19 на внутренней стенке, выход вперёд под 45°
    for i, pn, code in ((0, "02783-10210", 2), (1, "02783-10315", 3)):
        e0, rg = wall_port(i); e0.x *= s; o, Pe, ax = HL.elbow(coll, M, "H0100-011002", pn, e0, hd[0], hd[1], code, rg, w=45.0, tag="hydtank_elbow")
        HL.boss_ring(coll, M, "H0100-011002", rg, e0, hd[0]); HL.orfs_ring(coll, M, "H0100-011002", HL.RING[code], Pe, ax, code)
    # ---- рис. 379: кронштейны 8 (передний) и 12 (задний) с крышками 15, внутренние плиты 9 и 13; нижняя опора: кронштейн 1, втулка 2, шайба-плита 5, болт 7, 4 болта 4
    HW._fig("H0100-011029A")
    _mount(coll, M, "hf", "561-60-81330", "561-60-81610", "561-60-81312", "01010-81675", (16.0, 75.0, 48.0), "hydtank_f")
    _mount(coll, M, "hr", "561-60-81361", "561-60-81610", "561-60-81320", "01010-81675", (16.0, 75.0, 48.0), "hydtank_r", "01010-82065")
    _lower(coll, M, "h", T, "hydtank", "561-60-81370", "569-01-81130", "566-54-21920", "01010-82050", "01643-32060", 20.0, 50.0, 4.0, "01010-81895", "01643-31845", 95.0)


def build_tanks(coll, M):
    build_fuel_tank(coll, M); build_hyd_tank(coll, M)
    return coll
