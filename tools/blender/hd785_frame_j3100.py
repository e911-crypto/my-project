# -*- coding: utf-8 -*-
"""Рама HD785-7 по каталогу J3100 (LinkOne): рисунки J3100-118001 (основная рама), 118002 (кронштейны крепления),
118003 (опоры мостов). Вариант 076 (исполнение −40 °C) не моделируется.

Каждая позиция каталога — отдельный объект «метка@номер@рисунок» со свойством mass (кг); для деталей без номера —
«метка@(без номера) Название@рисунок». Число объектов по каждому ключу равно количеству на машину (узел
tools/hd785_catalog/nodes/frame_j3100.json). Сварная рама «Frame Subassembly» (рисунок 118001, без номера) — один
объект «frame_body@(без номера) Frame Subassembly@J3100-118001»: это сборка, а не лист каталога; сверка её не считает.

Система координат — как в hd785.py (Godot): x — поперёк (левый борт +), y — вверх от грунта, z — вперёд.
Лонжероны — по hd785.py (frame_rail: кромки, x ±0,78, ширина 0,22), поперечины z −3,25; −0,9; −0,05; 2,0; 3,9 (как в
hd785.py), проушины оси опрокидывания кузова — PIV (0; 2,709; −3,235).

ИСТОЧНИКИ
  [К] каталог LinkOne J3100-118001 / 118002 / 118003 (рисунки fig 440, 442, 443): номера, количества, названия.
  [М] Shop Manual HD785-7 (docs/reference/hd785_manual): размеров рамы нет.
  Размер крепежа по номеру Komatsu: 01010-ddLLL — болт М(dd) длиной LLL мм; 01643-ddxxx — шайба Ø dd; 01580 — гайка.

ОЦЕНКИ (размеров в источниках нет):
  лонжероны: сечение 0,22 × высота профиля hd785.py, стенка 0,012 м (по заданию); поперечины 1,32 × 0,38 × 0,36 м,
  стенка 0,012 м; проушины — пластины 0,03 м с отверстием 0,22 м; кронштейны — пластины 0,012 × 0,16 × 0,20 м;
  втулки, бобышки, пальцы, шайбы, гайки, уплотнения, штанги — типовые по классу детали; сечения колец — оценка.
  Масса сварной рамы — объём × 7850 (сталь), полости коробчатых сечений учтены.

НЕТ ДАННЫХ (вопросы заказчику):
  – точные места втулок 561-40-41120 (×2), 561-40-61160 (×8), 561-40-61330 (×4), 561-52-81170 (×8) на бортах:
    по рисунку и фото не определены, принято между местами кронштейнов (BUSH_SITES);
  – места кронштейнов 118002 (8 штук, по 4 на борт) и крепежа — схематичные (RAIL_SITES);
  – точки крепления опор мостов 118003 и кинематика штанг 561-52-81120 — схематичные (AXLE_SITES, ROD);
  – геометрия отверстий в бортах (в модели борта не пробиты: крепёж стоит на наружной грани).
"""
import math
import os
import re
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, "/home/user/my-project/tools/blender")
from mlib import B  # noqa: E402

STEEL, RUBBER = 7850.0, 1150.0
FRAME_X, RAIL_W, WALL = 0.78, 0.22, 0.012
OUTER_X = FRAME_X + RAIL_W / 2
PIV = (0.0, 2.709, -3.235)
RZ = -2.10
FIG_BODY, FIG_BRK, FIG_AXS = "J3100-118001", "J3100-118002", "J3100-118003"
BOT = [(-3.45, 1.95), (-1.45, 1.90), (-0.60, 1.05), (1.20, 1.00), (4.50, 1.00)]
TOP = [(-3.45, 2.55), (-0.60, 2.20), (1.20, 2.05), (4.50, 1.95)]
RAIL_Z = [-3.45, -1.45, -0.60, 1.20, 4.50]
CROSS = [(-3.25, 2.25), (-0.90, 1.75), (-0.05, 1.30), (2.00, 1.11), (3.90, 1.60)]
M_STEEL, M_RUB = "steel", "rubber"


def _interp(pts, z):
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    raise ValueError("z вне профиля: %s" % z)


def _V(p):
    return Vector(B(p.x, p.y, p.z))


def _basis(axis):
    return {"x": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
            "y": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
            "z": ((0, 0, 1), (1, 0, 0), (0, 1, 0))}[axis]


def _ring_rings(c, axis, L, r_out, r_in, n=16):
    """Кольца вдоль оси axis (центр c, длина L); r_in=0 — сплошной цилиндр."""
    a, e1, e2 = [Vector(v) for v in _basis(axis)]
    c = Vector(c)
    ts = (-L / 2, L / 2)

    def circ(r):
        return [[c + a * t + (e1 * math.cos(2 * math.pi * i / n) + e2 * math.sin(2 * math.pi * i / n)) * r
                 for i in range(n)] for t in ts]
    return circ(r_out), (circ(r_in) if r_in > 0 else None)


def _rect_rings(c, axis, L, w, h):
    a, e1, e2 = [Vector(v) for v in _basis(axis)]
    c = Vector(c)
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [[c + a * t + e1 * u + e2 * v for (u, v) in corners] for t in (-L / 2, L / 2)]


def _hollow(bm, O, I):
    """Замкнутое тело из колец: наружная оболочка O и полость I (или сплошное при I=None)."""
    n = len(O[0])
    Ov = [[bm.verts.new(_V(p)) for p in ring] for ring in O]
    last = len(O) - 1
    if I is None:
        for k in range(last):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new([Ov[k][i], Ov[k][j], Ov[k + 1][j], Ov[k + 1][i]])
        bm.faces.new(list(reversed(Ov[0])))
        bm.faces.new(Ov[last])
        return
    Iv = [[bm.verts.new(_V(p)) for p in ring] for ring in I]
    for k in range(last):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([Ov[k][i], Ov[k][j], Ov[k + 1][j], Ov[k + 1][i]])
            bm.faces.new([Iv[k][i], Iv[k + 1][i], Iv[k + 1][j], Iv[k][j]])
    for k in (0, last):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([Ov[k][i], Ov[k][j], Iv[k][j], Iv[k][i]])


def _volume(faces):
    v = 0.0
    for f in faces:
        pts = [x.co for x in f.verts]
        for kk in range(1, len(pts) - 1):
            v += pts[0].dot(pts[kk].cross(pts[kk + 1])) / 6.0
    return abs(v)


def _emit(coll, M, name, bm, rho, mat=M_STEEL, mass=None):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    vol = _volume(bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[mat] if isinstance(mat, str) else mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o["mass"] = float(mass) if mass is not None else float(vol * rho)
    return o


def _item(coll, M, label, pn, fig, geo):
    """geo = (O, I, rho, mat): одна позиция каталога — один объект."""
    O, I, rho, mat = geo
    bm = bmesh.new()
    _hollow(bm, O, I)
    return _emit(coll, M, "%s@%s@%s" % (label, pn, fig), bm, rho, mat)


BOLT_FAM = {"01010", "01011", "01252", "01582", "01580", "01597", "01643"}


def _code(key):
    """(Ø, длина) м по номеру Komatsu, если семейство известно; иначе (None, None)."""
    m = re.match(r"^(\d{5})-(\d{5})$", key)
    if not m:
        return None, None
    fam, s = m.group(1), m.group(2)
    d = L = None
    if fam in BOLT_FAM and int(s[1:3]) > 0:
        d = int(s[1:3]) / 1000.0
        if fam not in ("01643", "01582", "01580", "01597"):
            L = int(s[3:5]) / 1000.0
    return d, L


OFF16 = [(dy, dz) for dy in (-0.06, -0.02, 0.02, 0.06) for dz in (-0.06, -0.02, 0.02, 0.06)]
OFF16_BIG = [(dy, dz) for dy in (-0.12, -0.04, 0.04, 0.12) for dz in (-0.12, -0.04, 0.04, 0.12)]
# кронштейны 118002: 8 мест на наружных гранях бортов (по 4 на борт)
RAIL_SITES = [(s, z, y) for (z, y) in ((-3.00, 2.25), (-1.50, 2.00), (0.00, 1.60), (1.50, 1.35)) for s in (1, -1)]
# втулки 118001 на бортах: между местами кронштейнов
BUSH_SITES = [(s, z, y) for (z, y) in ((-2.25, 2.15), (-0.75, 1.95), (0.75, 1.50), (2.25, 1.50)) for s in (1, -1)]
# опоры мостов 118003: проушины подвески на раме (x ±0,60, y 1,95), z = RZ ± 0,25
AXLE_SITES = [(s, 0.60, 1.95, RZ + dz) for dz in (-0.25, 0.25) for s in (1, -1)]
PIV_SITES = [(1, PIV[1], PIV[2]), (-1, PIV[1], PIV[2])]


def _piv_part(label, pn, fig, M, coll, s):
    """Бобышка 561-46-61390, палец 568-46-11421, втулка 568-46-11472: ось x, от наружной грани борта."""
    y, z = PIV[1], PIV[2]
    cx = s * (OUTER_X + 0.06)
    if label == "boss":
        geo = (*_ring_rings((cx, y, z), "x", 0.12, 0.10, 0.06), STEEL, M_STEEL)
    elif label == "pin":
        geo = (*_ring_rings((cx, y, z), "x", 0.12, 0.035, 0), STEEL, M_STEEL)
    else:
        geo = (*_ring_rings((cx, y, z), "x", 0.12, 0.06, 0.035), STEEL, M_STEEL)
    return _item(coll, M, label, pn, fig, geo)


def _kind_geom(kind, sgn, sx, sy, sz, pn):
    """Геометрия позиции в месте (sx, sy, sz); sgn — знак борта (наружу от борта = sgn)."""
    d, L = _code(pn)
    dd = d or 0.016
    if kind == "bushing_r":
        return (*_ring_rings((sx + sgn * 0.02, sy, sz), "x", 0.04, 0.03, 0.015), STEEL, M_STEEL)
    if kind in ("bracket", "bracket_piv"):
        return (_rect_rings((sx, sy, sz), "x", 0.012, 0.16, 0.20), None, STEEL, M_STEEL)
    if kind == "spacer":
        return (*_ring_rings((sx, sy, sz), "x", 0.02, 0.03, 0.02), STEEL, M_STEEL)
    if kind == "rod":
        return (*_ring_rings((sx, sy, sz), "z", 0.60, 0.04, 0), STEEL, M_STEEL)
    if kind == "pin3":
        return (*_ring_rings((sx, sy, sz), "x", 0.06, 0.02, 0), STEEL, M_STEEL)
    if kind == "washer":
        return (*_ring_rings((sx + sgn * 0.0015, sy, sz), "x", 0.003, dd, dd / 2), STEEL, M_STEEL)
    if kind == "nut":
        return (*_ring_rings((sx + sgn * 0.4 * dd, sy, sz), "x", 0.8 * dd, 0.9 * dd, 0, n=6), STEEL, M_STEEL)
    if kind == "bolt":
        LL = L or 0.040
        return (*_ring_rings((sx + sgn * LL / 2, sy, sz), "x", LL, dd / 2, 0), STEEL, M_STEEL)
    if kind == "dowel":
        return (*_ring_rings((sx + sgn * 0.01, sy, sz), "x", 0.020, 0.004, 0), STEEL, M_STEEL)
    if kind == "holder":
        return (_rect_rings((sx + sgn * 0.005, sy, sz), "x", 0.010, 0.02, 0.02), None, STEEL, M_STEEL)
    if kind == "seal":
        return (*_ring_rings((sx + sgn * 0.005, sy, sz), "x", 0.010, 0.020, 0.012), RUBBER, M_RUB)
    if kind == "boot":
        return (*_ring_rings((sx + sgn * 0.015, sy, sz), "x", 0.030, 0.030, 0.020), RUBBER, M_RUB)
    if kind == "oring":                             # 07000-52090: 89,4 × 3,1 мм (модуль задней подвески), на штанге
        return (*_ring_rings((sx, sy, sz), "z", 0.0031, 0.0478, 0.0447), RUBBER, M_RUB)
    raise ValueError(kind)


# (рисунок, номер, метка, количество, вид, место)
ROWS_FRAME = [
    (FIG_BODY, "561-46-61390", "boss", 2, "boss", "PIV"),
    (FIG_BODY, "568-46-11421", "pin", 2, "pin", "PIV"),
    (FIG_BODY, "568-46-11472", "bushing", 2, "bushing_piv", "PIV"),
    (FIG_BODY, "561-40-41120", "bushing", 2, "bushing_r", "BUSH"),
    (FIG_BODY, "561-40-61160", "bushing", 8, "bushing_r", "BUSH"),
    (FIG_BODY, "561-40-61330", "bushing", 4, "bushing_r", "BUSH"),
    (FIG_BODY, "561-52-81170", "bushing", 8, "bushing_r", "BUSH"),
    (FIG_BODY, "561-46-81980", "bracket", 1, "bracket_piv", "PIV_BRK"),
    (FIG_BODY, "01010-81230", "bolt", 4, "bolt", "PIV_BRK"),
    (FIG_BODY, "01643-31232", "washer", 4, "washer", "PIV_BRK"),
]
ROWS_BRK = [
    (FIG_BRK, "561-84-82820", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82490", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82552", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82561", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82512", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82522", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-84-82850", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-82532", "bracket", 1, "bracket", "RAIL"),
    (FIG_BRK, "561-46-62570", "bolt", 8, "bolt", "RAIL"),
    (FIG_BRK, "01643-32060", "washer", 36, "washer", "RAIL"),
    (FIG_BRK, "01580-12016", "nut", 8, "nut", "RAIL"),
    (FIG_BRK, "01010-82055", "bolt", 16, "bolt", "RAIL"),
    (FIG_BRK, "04020-01842", "dowel", 4, "dowel", "RAIL"),
    (FIG_BRK, "01010-82050", "bolt", 12, "bolt", "RAIL"),
    (FIG_BRK, "04080-08018", "holder", 2, "holder", "RAIL"),
    (FIG_BRK, "04081-08016", "lock", 2, "holder", "RAIL"),
    (FIG_BRK, "01010-81640", "bolt", 4, "bolt", "RAIL"),
    (FIG_BRK, "01010-81016", "bolt", 1, "bolt", "RAIL"),
    (FIG_BRK, "01643-31032", "washer", 1, "washer", "RAIL"),
    (FIG_BRK, "07145-10090", "seal", 4, "seal", "RAIL"),
]
ROWS_AXS = [
    (FIG_AXS, "561-52-81150", "spacer", 8, "spacer", "AXLE"),
    (FIG_AXS, "561-52-81211", "pin", 6, "pin3", "AXLE"),
    (FIG_AXS, "569-40-61710", "washer", 6, "washer", "AXLE"),
    (FIG_AXS, "01010-81430", "bolt", 4, "bolt", "AXLE"),
    (FIG_AXS, "561-52-8A180", "bushing", 4, "bushing_r", "AXLE"),
    (FIG_AXS, "01010-81425", "bolt", 2, "bolt", "AXLE"),
    (FIG_AXS, "561-52-81120", "rod", 2, "rod", "ROD"),
    (FIG_AXS, "561-50-82311", "bushing", 4, "bushing_r", "AXLE"),
    (FIG_AXS, "561-52-81141", "boot", 8, "boot", "AXLE"),
    (FIG_AXS, "07000-52090", "oring", 8, "oring", "ROD_OR"),
]


def _place(coll, M, fig, pn, label, qty, kind, site, cnt):
    """Копия получает порядковый номер g внутри своей группы мест (cnt — счётчик группы): место g % nsites,
    сетка смещений (g // nsites) — так разные позиции одной группы не садятся друг на друга."""
    objs = []
    for _ in range(qty):
        if site == "PIV":
            k = cnt.get(site, 0); cnt[site] = k + 1
            objs.append(_piv_part(kind if kind != "bushing_piv" else "bushing", pn, fig, M, coll, PIV_SITES[k % 2][0]))
            continue
        g = cnt.get(site, 0); cnt[site] = g + 1
        if site == "PIV_BRK":                      # кронштейн 561-46-81980 и крепёж — за наружной гранью проушины
            s = 1
            dy, dz = OFF16[g % 16]
            sy, sz = PIV[1] + 0.22 + dy, PIV[2] - 0.20 + dz
            sx = s * (OUTER_X + 0.03 + (0.006 if kind == "bracket_piv" else 0.012))
            geo = _kind_geom(kind, s, sx, sy, sz, pn)
        elif site in ("RAIL", "BUSH"):
            sites = RAIL_SITES if site == "RAIL" else BUSH_SITES
            n = len(sites)
            s, z, y = sites[g % n]
            dy, dz = (OFF16_BIG if site == "BUSH" else OFF16)[(g // n) % 16]
            sy, sz = y + dy, z + dz
            if kind == "bracket":
                sx = s * (OUTER_X + 0.006)
            elif site == "BUSH":
                sx = s * OUTER_X
            else:
                sx = s * (OUTER_X + 0.012)
            geo = _kind_geom(kind, s, sx, sy, sz, pn)
        elif site == "AXLE":
            n = len(AXLE_SITES)
            s, xs, ys, zs = AXLE_SITES[g % n]
            dy, dz = OFF16_BIG[(g // n) % 16]
            geo = _kind_geom(kind, s, s * xs, ys + dy, zs + dz, pn)
        elif site == "ROD_OR":                      # O-ring на штанге: 4 места на каждой штанге по z
            s = 1 if (g // 4) % 2 == 0 else -1
            dz = [-0.27, -0.09, 0.09, 0.27][g % 4]
            geo = _kind_geom(kind, s, s * 1.10, 2.05, RZ + dz, pn)
        else:                                       # ROD: штанги снаружи моста, над картером
            s = 1 if g % 2 == 0 else -1
            geo = _kind_geom(kind, s, s * 1.10, 2.05, RZ, pn)
        objs.append(_item(coll, M, label, pn, fig, geo))
    return objs


def build_leaves(coll, M):
    """Позиции каталога 118001–118003 без сварной рамы: по одному объекту на штуку, всего 195."""
    out, cnt = [], {}
    for fig, pn, label, qty, kind, site in ROWS_FRAME + ROWS_BRK + ROWS_AXS:
        out += _place(coll, M, fig, pn, label, qty, kind, site, cnt)
    return out


def _weld_body(coll, M, mass_total):
    """Сварная рама: лонжероны (коробчатое сечение), поперечины (коробы), проушины с отверстиями под бобышки."""
    bm = bmesh.new()
    mass = 0.0
    for s in (1, -1):
        xc = s * FRAME_X
        O, I = [], []
        for z in RAIL_Z:
            yb, yt = _interp(BOT, z), _interp(TOP, z)
            xl, xr = xc - RAIL_W / 2, xc + RAIL_W / 2
            O.append([Vector((xl, yb, z)), Vector((xr, yb, z)), Vector((xr, yt, z)), Vector((xl, yt, z))])
            I.append([Vector((xl + WALL, yb + WALL, z)), Vector((xr - WALL, yb + WALL, z)),
                      Vector((xr - WALL, yt - WALL, z)), Vector((xl + WALL, yt - WALL, z))])
        n0 = len(list(bm.faces))
        _hollow(bm, O, I)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:])
        mass += STEEL * _volume(list(bm.faces)[n0:])
    for (zc, yc) in CROSS:
        xs = (-0.66, 0.66)
        O = [[Vector((x, yc - 0.19, zc - 0.18)), Vector((x, yc - 0.19, zc + 0.18)),
              Vector((x, yc + 0.19, zc + 0.18)), Vector((x, yc + 0.19, zc - 0.18))] for x in xs]
        I = [[Vector((x, yc - 0.19 + WALL, zc - 0.18 + WALL)), Vector((x, yc - 0.19 + WALL, zc + 0.18 - WALL)),
              Vector((x, yc + 0.19 - WALL, zc + 0.18 - WALL)), Vector((x, yc + 0.19 - WALL, zc - 0.18 + WALL))]
             for x in xs]
        n0 = len(list(bm.faces))
        _hollow(bm, O, I)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:])
        mass += STEEL * _volume(list(bm.faces)[n0:])
    for s in (1, -1):                              # проушина оси опрокидывания: пластина 0,6 × 0,5, отверстие 0,22
        cc = (s * (OUTER_X + 0.015 - 0.0), PIV[1], PIV[2])
        O = _rect_rings(cc, "x", 0.03, 0.6, 0.5)
        I = _rect_rings(cc, "x", 0.03, 0.22, 0.22)
        n0 = len(list(bm.faces))
        _hollow(bm, O, I)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:])
        mass += STEEL * _volume(list(bm.faces)[n0:])
    o = _emit(coll, M, "frame_body@(без номера) Frame Subassembly@" + FIG_BODY, bm, STEEL, mass=mass_total)
    o["mass_geom"] = float(mass)          # контроль: объём коробчатых сечений × 7850 (кг), без мануала
    return o


FRAME_ASSY_KG = 9194.0     # мануал SRU05905 (таблица масс): «Рама в сборе (с задней опорой, монтажным кронштейном)»


def build_frame(coll, M):
    """Все позиции J3100 (118001–118003): 195 позиций каталога + сварная рама.
    Масса сварной рамы — остаток до массы рамы в сборе по мануалу (9194 кг) за вычетом позиций каталога."""
    leaves = build_leaves(coll, M)
    rest = FRAME_ASSY_KG - sum(float(o["mass"]) for o in leaves)
    return [_weld_body(coll, M, rest)] + leaves
