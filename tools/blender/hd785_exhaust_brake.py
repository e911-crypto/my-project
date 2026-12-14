"""Выхлопной тормоз HD785-7 и выхлопная коробка/труба — узел по каталогу LinkOne (разборная модель).

Запуск (из папки проекта):
  PYTHONPATH=<bpy_site>:<mp_site> python3 tools/blender/hd785_exhaust_brake.py -- <папка_вывода>
Выход: exhaust_brake.glb и exhaust_brake.glb.parts.json (сверка: tools/hd785_catalog/check_node.py).

Состав — по каталогу (рисунки и количество — в tools/hd785_catalog/nodes/exhaust_brake.json, поле rows;
таблица извлечена из zdata каталога той же логикой, что check_node.py). Каждая строка каталога — отдельные
объекты «метка@номер@рисунок», по одному на штуку; без номера каталога — «метка@(без номера)...» не ставится
(в рисунках узла таких строк нет). Геометрия по рисункам (разнесённый вид): цилиндр — корпус, шток, поршень,
уплотнения, гайка; кронштейны — L-образные пластины; тяги и трос — трубы; проушины и вилки — профиль; болты —
шестигранники (cyl seg=6 по образцу); шайбы, кольца, уплотнения — тела вращения; трубопроводы — трубы.

Работа (SRU05911-00, раздел 10 «Устройство торможения дросселированием выхлопа»): выхлопные заслонки (1) и (2)
на выхлопной трубе турбокомпрессора закрываются, и выхлоп работает как компрессор — двигатель тормозит. Давление
для гидроцилиндра берётся из контура управления разгрузкой через редукционный клапан (6); соленоид меняет канал
давления, цилиндр через тяги и трос поворачивает заслонки. Давление на реле (7) включает контрольную лампу
в кабине. Положения: А и В — работа, С — выключено.

Расположение (система самосвала Godot: x — левый борт (+), y — вверх, z — вперёд; у = 0 — грунт):
  ОЦЕНКА по геометрии машины (hd785_mounts.py: кронштейны двигателя; hd785.py: палуба DECK = 3,20, кабина,
  выхлопная труба на палубе x = −0,40, z = 2,30) и по фото HD785-7 (docs/reference/hd785_site, вид слева/справа/
  сзади — крупные детали сверены по силуэту). НЕТ ДАННЫХ: точные координаты узлов на машине, положение валов заслонок
  (внутри узла «Engine Exhaust Brake Valve», A1650-… — не в этом узле), трасса трубопровода, посадка мелкого крепежа.
  Все точки вынесены в константы ниже (XC, YC, ZC и т.д.) — правятся в одном месте.

Стороны (по надписям рисунков): J3530-004001 «Cylinder L.H.» — x > 0; J3530-004004 «Cylinder R.H.» — x < 0.
Линкаж J3530-004003/004006 и 002003A/002006A — «Engine Exhaust Brake Valve R.H.» (x < 0). Линкаж L.H. в этот
узел не входит (его рисунки — не в списке задания; НЕТ ДАННЫХ — запросить у заказчика).
B0100-001002A (561-02-81141) принят для L.H. (x > 0), B0100-002002 (561-02-81140) — для R.H. (x < 0): ОЦЕНКА по
порядку номеров, сторона уточняется у заказчика. J3530-004009 — кронштейны линкажа R.H. (x < 0).
Альтернативы (в машине один вариант, оба в модели по заданию): 001008 ↔ 005008 (трубопровод блока), 004003 ↔
002003A и 004006 ↔ 002006A (тяги). Геометрия альтернатив совпадает — пересечения между ними не считаются.

Массы (кг): источник массы узла в мануале SRU05905-00 не дан по отдельным деталям — везде объём × плотность
(сталь 7850 кг/м³, резина 1150 кг/м³), болты — голова + хвостовик 0,015 кг (ОЦЕНКА). Размеры без источника —
ОЦЕНКА по виду рисунка; посадка и длины трубок — ОЦЕНКА.
Выхлопная коробка и глушитель (T3410-003001/002001): корпус глушителя — геометрия по рисунку без номера
(«muffler_body», не в ведомости), труба и колпак — позиции каталога.
"""
import bpy
import bmesh
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlib as ML  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
from mathutils import Vector  # noqa: E402

NODE_JSON = os.path.join(HERE, "..", "hd785_catalog", "nodes", "exhaust_brake.json")
RHO_ST, RHO_RB = 7850.0, 1150.0
BOLT_SHANK_KG = 0.015            # хвостовик болта M12, ОЦЕНКА
AF_M12, HH_M12 = 0.017, 0.008    # шестигранник M12: размер под ключ 17 мм, высота головки 8 мм — ОЦЕНКА
OR_R = 0.008                     # радиус средней линии уплотнительного кольца, ОЦЕНКА

# ---- точки машины (ОЦЕНКА, см. docstring) ----
XC, YC, ZC = 0.86, 2.66, 1.10    # гидроцилиндр заслонки: ось вдоль z; ОЦЕНКА — на верхней грани рамного блока (y 2,46)
XB, YB, ZB = 0.95, 2.66, 0.80    # кронштейн на раме (плоскость x), низ кронштейна на y 2,46
XV, YV, ZV = 0.80, 2.95, 1.40    # рычаг заслонки (вне узла — НЕТ ДАННЫХ точной точки)
BLK = (0.00, 1.30, 0.20)         # блок трубопровода (ОЦЕНКА: под картером двигателя, низ картера y 1,48)
E_BR = (0.84, 2.80, 1.00)        # кронштейн выхлопа на двигателе (ОЦЕНКА)
SX, SZ, YD = -0.40, 2.30, 3.20   # выхлопная коробка: ось x, z, палуба (как deck_eq_stack в hd785.py)

X_, Y_, Z_ = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
CATS = ("main", "joint", "fast", "clip", "hose", "fit")
MT = {}

# размеры пластин кронштейнов (ширина по z, высота по y, толщина по x), ОЦЕНКА по рисункам
BR_SIZE = {
    "J3530-004002": (0.30, 0.40, 0.012), "J3530-004005": (0.30, 0.40, 0.012),
    "J3530-004009": (0.10, 0.08, 0.008),
    "B0100-001002A": (0.14, 0.16, 0.010), "B0100-002002": (0.14, 0.16, 0.010),
}
# имена, для которых ключ совпадает по началу строки (прочие — только точное совпадение)
PREFIX_KEYS = ("bracket", "cover")


# ================================================================ таблица каталога и сайты
def load_rows():
    with open(NODE_JSON, encoding="utf-8") as f:
        node = json.load(f)
    return node["figs"], node["rows"]


def norm(name):
    """Нормализованное имя строки каталога: без «(Kit : K19)», в нижнем регистре."""
    return re.sub(r",?\s*\(kit[^)]*\)", "", name.lower()).strip(" ,")


def category(nm):
    if "hose" in nm or "cable" in nm:
        return "hose"
    if nm.startswith("clip") or "cushion" in nm:
        return "clip"
    if "bolt" in nm or "nut" in nm or "washer" in nm:
        return "fast"
    if any(w in nm for w in ("elbow", "tee", "plug", "fitting")):
        return "fit"
    if any(w in nm for w in ("o-ring", "seal", "packing", "ring", "bushing", "bearing", "collar", "spacer", "pin")):
        return "joint"
    return "main"


def S(c, d):
    return {"c": tuple(c), "d": tuple(d)}


def _unit(v):
    l = math.sqrt(sum(a * a for a in v))
    return tuple(a / l for a in v)


def _sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def _add(a, b):
    return tuple(a[i] + b[i] for i in range(3))


def _mul(a, k):
    return tuple(a[i] * k for i in range(3))


def line_sites(p0, p1, n, d):
    out = []
    for k in range(n):
        t = 0.5 if n == 1 else k / (n - 1)
        out.append(S(_add(p0, _mul(_sub(p1, p0), t)), d))
    return out


def _rect_point(A, B, s):
    corners = [(-A, -B), (A, -B), (A, B), (-A, B), (-A, -B)]
    lens = [2 * A, 2 * B, 2 * A, 2 * B]
    s = s % sum(lens)
    for i, L in enumerate(lens):
        if s <= L:
            t = s / L
            return (corners[i][0] + (corners[i + 1][0] - corners[i][0]) * t,
                    corners[i][1] + (corners[i + 1][1] - corners[i][1]) * t)
        s -= L
    return corners[0]


def rect_sites(c, normal, A, B, n):
    """n точек по периметру прямоугольника (полуразмеры A, B) в плоскости, перпендикулярной normal; ось — normal."""
    ax = "xyz".index(normal)
    u, v = [i for i in range(3) if i != ax]
    d = tuple(1.0 if i == ax else 0.0 for i in range(3))
    tot = 4 * (A + B)
    out = []
    for k in range(n):
        pu, pv = _rect_point(A, B, (k + 0.5) * tot / n)
        p = list(c)
        p[u] += pu
        p[v] += pv
        out.append(S(p, d))
    return out


def circle_sites(c, R, n, normal):
    """n точек на окружности радиуса R в плоскости, перпендикулярной normal (ось — normal)."""
    ax = "xyz".index(normal)
    u, v = [i for i in range(3) if i != ax]
    d = tuple(1.0 if i == ax else 0.0 for i in range(3))
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        p = list(c)
        p[u] += R * math.cos(a)
        p[v] += R * math.sin(a)
        out.append(S(p, d))
    return out


def path_sites(pts, n):
    """n точек с равным шагом по ломаной; ось — касательная (хомут охватывает трубку)."""
    segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    lens = [math.dist(a, b) for a, b in segs]
    tot = sum(lens)
    out = []
    for k in range(n):
        s = (k + 0.5) * tot / n
        for (a, b), L in zip(segs, lens):
            if s <= L:
                c = _add(a, _mul(_sub(b, a), s / L))
                out.append(S(c, _unit(_sub(b, a))))
                break
            s -= L
    return out


def offset_path(P, dy):
    return [(p[0], p[1] + dy, p[2]) for p in P]


def hose_sites(paths, n):
    """n путей: по очереди из списка paths; повторы сдвигаются по y на 18 мм (трубки не сливаются)."""
    out = []
    for k in range(n):
        out.append({"path": offset_path(paths[k % len(paths)], (k // len(paths)) * 0.018)})
    return out


def route(s):
    """Трасса трубопровода от блока к кронштейну цилиндра: снаружи картера (|x| ≥ 1,12), ОЦЕНКА."""
    return [(BLK[0] + s * 0.09, BLK[1], BLK[2]), (s * 1.12, 1.40, 0.10), (s * 1.12, 2.00, 0.60),
            (s * XB, YB - 0.20, ZB)]


def link_path(s):
    """Трасса троса/тяг от штока цилиндра к рычагу заслонки (ОЦЕНКА)."""
    return [(s * XC, YC, ZC + 0.36), (s * XC, YC + 0.22, ZC + 0.50), (s * 0.86, YV - 0.05, ZV - 0.30),
            (s * XV, YV, ZV)]


# ================================================================ спецификации рисунков
def spec_cyl(s):
    ov = {
        "cylinder": [S((s * XC, YC, ZC), Z_)],
        "rod, piston": [S((s * XC, YC, ZC + 0.10), Z_)],
        "head, cylinder": [S((s * XC, YC, ZC + 0.30), Z_)],
        "piston": [S((s * XC, YC, ZC), Z_)],
        "nut": [S((s * XC, YC, ZC + 0.36), Z_)],
    }

    def gen(n):
        return {"joint": line_sites((s * XC, YC, ZC - 0.30), (s * XC, YC, ZC + 0.30), n["joint"], Z_)}
    return ov, gen


def spec_bracket(s):
    ov = {
        "bracket": [S((s * XB, YB, ZB), X_)],
        "cover": [S((s * (XB + 0.03), YB + 0.16, ZB), X_)],
        "arm": [S((s * (XB + 0.03), YB, ZB - 0.06), X_)],
        "yoke": [S((s * (XB + 0.03), YB - 0.02, ZB + 0.12), X_)],
        "pin": [S((s * (XB + 0.02), YB, ZB + 0.12), X_)],
    }
    BRP = route(s)[::-1]

    def gen(n):
        return {
            "fast": rect_sites((s * XB, YB, ZB), "x", 0.14, 0.16, n["fast"]),
            "joint": line_sites((s * (XB + 0.03), YB - 0.12, ZB - 0.02), (s * (XB + 0.03), YB - 0.12, ZB + 0.12),
                                n["joint"], X_),
            "fit": line_sites((s * (XB + 0.02), YB + 0.14, ZB - 0.10), (s * (XB + 0.02), YB + 0.14, ZB + 0.10),
                              n["fit"], X_),
            "hose": hose_sites([BRP], n["hose"]),
            "clip": path_sites(BRP, n["clip"]),
        }
    return ov, gen


def spec_linkage(s):
    P = link_path(s)
    dr = _unit(_sub(P[2], P[1]))
    mid = _mul(_add(P[1], P[2]), 0.5)
    ov = {"yoke": [S(P[0], X_), S(P[3], X_)], "rod": [S(mid, dr)], "turn buckle": [S(P[2], dr)]}

    def gen(n):
        return {
            "fast": rect_sites((s * 0.86, YV, ZV - 0.10), "x", 0.08, 0.08, n["fast"]),
            "clip": path_sites(P, n["clip"]),
            "joint": line_sites(P[0], P[1], n["joint"], _unit(_sub(P[1], P[0]))),
            "fit": line_sites(P[2], P[3], n["fit"], X_),
            "hose": hose_sites([P], n["hose"]),
        }
    return ov, gen


def spec_clamp(s):
    ov = {
        "bracket": [S((s * 0.84, YV - 0.20, ZV + 0.10), X_), S((s * 0.84, YV - 0.35, ZV + 0.25), X_),
                    S((s * 0.84, YV - 0.05, ZV - 0.25), X_)],
        "plate": [S((s * 0.84, YV - 0.30, ZV - 0.05), X_)],
    }

    def gen(n):
        return {"fast": rect_sites((s * 0.84, YV - 0.20, ZV), "x", 0.07, 0.07, n["fast"])}
    return ov, gen


def spec_mount(_s):
    def gen(n):
        half = n["clip"] // 2
        return {
            "clip": path_sites(route(1), n["clip"] - half) + path_sites(route(-1), half),
            "fast": rect_sites(BLK, "y", 0.07, 0.05, n["fast"]),
        }
    return {}, gen


def spec_piping(_s):
    ov = {"block": [S(BLK, X_)], "plate": [S((BLK[0], BLK[1] - 0.08, BLK[2]), Y_)]}

    def gen(n):
        k = n["clip"]
        half = k // 2
        return {
            "fit": circle_sites(BLK, 0.09, n["fit"], "y"),
            "joint": line_sites((BLK[0] - 0.10, BLK[1] + 0.07, BLK[2]), (BLK[0] + 0.10, BLK[1] + 0.07, BLK[2]),
                                n["joint"], X_),
            "fast": rect_sites(BLK, "y", 0.07, 0.05, n["fast"]),
            "hose": hose_sites([route(1), route(-1)], n["hose"]),
            "clip": path_sites(route(1), k - half) + path_sites(route(-1), half),
        }
    return ov, gen


def spec_engbr(s):
    c = (s * E_BR[0], E_BR[1], E_BR[2])
    ov = {"bracket": [S(c, X_)]}

    def gen(n):
        return {"fast": rect_sites(c, "x", 0.08, 0.10, n["fast"])}
    return ov, gen


def spec_box_inlet(_s):
    ov = {
        "flange": [S((SX, YD + 0.015, SZ), Y_)],
        "ring": [S((SX, YD + 0.035, SZ), Y_)],
        "tube": [S((SX, 3.44, SZ), Y_)],
        "spring": [S((SX + 0.13 * math.cos(a), 3.29, SZ + 0.13 * math.sin(a)), Y_)
                   for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi)],
    }

    def gen(n):
        return {"fast": circle_sites((SX, YD + 0.03, SZ), 0.165, n["fast"], "y")}
    return ov, gen


def spec_box_muffler(_s):
    ov = {"tube": [S((SX, 4.32, SZ), Y_)], "plate": [S((SX, 4.47, SZ), Y_)]}
    return ov, (lambda n: {})


SPEC = {
    "J3530-004001": lambda: spec_cyl(1), "J3530-004004": lambda: spec_cyl(-1),
    "J3530-004002": lambda: spec_bracket(1), "J3530-004005": lambda: spec_bracket(-1),
    "J3530-004003": lambda: spec_linkage(-1), "J3530-002003A": lambda: spec_linkage(-1),
    "J3530-004006": lambda: spec_linkage(-1), "J3530-002006A": lambda: spec_linkage(-1),
    "J3530-004009": lambda: spec_clamp(-1),
    "J3530-001007": lambda: spec_mount(0),
    "J3530-001008": lambda: spec_piping(0), "J3530-005008": lambda: spec_piping(0),
    "B0100-001002A": lambda: spec_engbr(1), "B0100-002002": lambda: spec_engbr(-1),
    "T3410-002001": lambda: spec_box_inlet(0), "T3410-003001": lambda: spec_box_muffler(0),
}


# ================================================================ примитивы (координаты машины)
def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _basis(d):
    n = _unit(d)
    up = (0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0)
    e1 = _unit(_cross(n, up))
    e2 = _cross(n, e1)
    return n, e1, e2


def _solid(coll, bm, mat):
    me = bpy.data.meshes.new("p")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("p", me)
    return ML._finish(ob, coll, mat, 0.0, 2, 40.0)


def solid_rev(coll, poly, c, d, mat, seg=20):
    """Тело вращения вокруг оси d через точку c: замкнутый контур poly = [(r, t), ...] (r — радиус, t — вдоль оси)."""
    n, e1, e2 = _basis(d)
    bm = bmesh.new()
    rings = []
    for j in range(seg):
        a = 2 * math.pi * j / seg
        u = [math.cos(a) * e1[k] + math.sin(a) * e2[k] for k in range(3)]
        rings.append([bm.verts.new(B(*[c[k] + t * n[k] + r * u[k] for k in range(3)])) for (r, t) in poly])
    m = len(poly)
    for j in range(seg):
        A, C2 = rings[j], rings[(j + 1) % seg]
        for k in range(m):
            k2 = (k + 1) % m
            try:
                bm.faces.new((A[k], A[k2], C2[k2], C2[k]))
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _solid(coll, bm, mat)


def ring(coll, ro, ri, L, c, d, mat):
    ri = max(ri, 0.0002)
    return solid_rev(coll, [(ri, -L / 2), (ro, -L / 2), (ro, L / 2), (ri, L / 2)], c, d, mat, seg=20)


def hexh(coll, c, d, af, L, mat):
    R = af / math.sqrt(3.0)
    return solid_rev(coll, [(0.0002, -L / 2), (R, -L / 2), (R, L / 2), (0.0002, L / 2)], c, d, mat, seg=6)


def torus(coll, R, r, c, d, mat):
    poly = [(R + r * math.cos(2 * math.pi * k / 10), r * math.sin(2 * math.pi * k / 10)) for k in range(10)]
    return solid_rev(coll, poly, c, d, mat, seg=16)


def barrel(coll, c, d, mat):
    """Талрепа (turnbuckle): бочка с утолщением по центру."""
    poly = [(0.0002, -0.035), (0.011, -0.035), (0.013, -0.020), (0.013, 0.020), (0.011, 0.035), (0.0002, 0.035)]
    return solid_rev(coll, poly, c, d, mat, seg=16)


def fork_x(coll, c, mat, t=0.02):
    """Вилка (проушина) в плоскости (z, y), толщина t по x: П-образный профиль."""
    z, y = c[2], c[1]
    pts = [(z - 0.02, y - 0.02), (z + 0.02, y - 0.02), (z + 0.02, y + 0.03), (z + 0.012, y + 0.03),
           (z + 0.012, y + 0.008), (z - 0.012, y + 0.008), (z - 0.012, y + 0.03), (z - 0.02, y + 0.03)]
    return profile(coll, "p", pts, t, c[0], mat, bevel=0.0)


def plate_x(coll, c, w, h, t, mat):
    pts = [(c[2] - w / 2, c[1] - h / 2), (c[2] + w / 2, c[1] - h / 2), (c[2] + w / 2, c[1] + h / 2),
           (c[2] - w / 2, c[1] + h / 2)]
    return profile(coll, "p", pts, t, c[0], mat, bevel=0.0)


def bracket_x(coll, c, w, h, t, mat, flange=0.06):
    """Кронштейн-L в плоскости (z, y), толщина t по x: вертикальная пластина и опорная полка."""
    z0, z1, y0, y1 = c[2] - w / 2, c[2] + w / 2, c[1] - h / 2, c[1] + h / 2
    pts = [(z0, y0), (z1, y0), (z1, y0 + flange), (z0 + flange, y0 + flange), (z0 + flange, y1), (z0, y1)]
    return profile(coll, "p", pts, t, c[0], mat, bevel=0.0)


def pipe(coll, P, r, mat):
    return tube(coll, "p", P, r, mat, seg=8)


def helix(coll, c, R, wire, turns, pitch, mat):
    """Пружина (ось y): винтовая линия, труба диаметра wire."""
    N = int(turns * 12)
    pts = []
    for k in range(N + 1):
        a = 2 * math.pi * turns * k / N
        pts.append((c[0] + R * math.cos(a), c[1] + pitch * (turns * k / N - turns / 2), c[2] + R * math.sin(a)))
    return tube(coll, "p", pts, wire, mat, seg=6)


def vol(o):
    """Объём закрытой сетки (м³) по знаковым объёмам граней."""
    V = [v.co for v in o.data.vertices]
    acc = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            acc += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(acc)


def fin(o, tag, pn, fig, rho, extra=0.0):
    o.name = "%s@%s@%s" % (tag, pn, fig)
    o["mass"] = float(vol(o) * rho + extra)
    return o


# ================================================================ деталь по строке каталога
def make_piece(coll, fig, nm, site):
    """Геометрия одной штуки: (объект, плотность, добавка к массе кг)."""
    st, sl, rb, zn = MT["steel"], MT["steel_light"], MT["rubber"], MT["zinc"]
    if "path" in site:
        P = site["path"]
        if "cable" in nm:
            return pipe(coll, P, 0.0045, sl), RHO_ST, 0.0
        if "hose" in nm:
            return pipe(coll, P, 0.0085, rb), RHO_RB, 0.0
        return pipe(coll, P, 0.0105, st), RHO_ST, 0.0
    c, d = site["c"], site["d"]
    isx = abs(d[0]) > 0.5
    if "elbow" in nm or "tee" in nm:
        e = Y_ if abs(d[1]) < 0.5 else X_
        P = [_sub(c, _mul(d, 0.03)), _add(c, _mul(d, 0.03)), _add(_add(c, _mul(d, 0.03)), _mul(e, 0.03))]
        return pipe(coll, P, 0.0105, st), RHO_ST, 0.0
    if "bolt" in nm:
        return hexh(coll, c, d, AF_M12, HH_M12, zn), RHO_ST, BOLT_SHANK_KG
    if "nut" in nm:
        return hexh(coll, c, d, AF_M12, HH_M12, zn), RHO_ST, 0.0
    if "washer" in nm:
        return ring(coll, 0.0105, 0.0055, 0.002, c, d, st), RHO_ST, 0.0
    if "o-ring" in nm:
        return torus(coll, OR_R, 0.0012, c, d, rb), RHO_RB, 0.0
    if "seal, oil" in nm:
        return ring(coll, 0.030, 0.020, 0.010, c, d, rb), RHO_RB, 0.0
    if "seal" in nm:
        return ring(coll, 0.022, 0.012, 0.006, c, d, rb), RHO_RB, 0.0
    if "packing" in nm:
        return ring(coll, 0.025, 0.018, 0.008, c, d, rb), RHO_RB, 0.0
    if "ring, snap" in nm:
        return ring(coll, 0.020, 0.017, 0.002, c, d, st), RHO_ST, 0.0
    if "ring, back-up" in nm:
        return ring(coll, 0.030, 0.025, 0.003, c, d, rb), RHO_RB, 0.0
    if "ring, wear" in nm:
        return ring(coll, 0.043, 0.040, 0.008, c, d, sl), RHO_ST, 0.0
    if "ring, piston" in nm:
        return ring(coll, 0.044, 0.040, 0.006, c, d, st), RHO_ST, 0.0
    if nm == "ring":                                  # прокладка трубы (582-02-11210), резина
        return ring(coll, 0.11, 0.10, 0.01, c, d, rb), RHO_RB, 0.0
    if "bushing" in nm:
        return ring(coll, 0.025, 0.015, 0.020, c, d, sl), RHO_ST, 0.0
    if "bearing" in nm:
        return ring(coll, 0.020, 0.012, 0.012, c, d, st), RHO_ST, 0.0
    if "collar" in nm:
        return ring(coll, 0.020, 0.012, 0.015, c, d, st), RHO_ST, 0.0
    if "spacer" in nm:
        return ring(coll, 0.020, 0.012, 0.006, c, d, st), RHO_ST, 0.0
    if "cotter" in nm:
        return ring(coll, 0.0015, 0.0002, 0.030, c, d, sl), RHO_ST, 0.0
    if nm == "pin":
        return ring(coll, 0.006, 0.0002, 0.050, c, d, st), RHO_ST, 0.0
    if nm.startswith("clip"):
        return ring(coll, 0.0180, 0.0125, 0.008, c, d, st), RHO_ST, 0.0
    if "cushion" in nm:
        return ring(coll, 0.0120, 0.0085, 0.014, c, d, rb), RHO_RB, 0.0
    if "plug" in nm:
        return hexh(coll, c, d, 0.019, 0.012, st), RHO_ST, 0.0
    if "fitting" in nm:
        return hexh(coll, c, d, 0.012, 0.010, zn), RHO_ST, 0.0
    if nm == "yoke":
        return (fork_x(coll, c, st) if isx else ring(coll, 0.020, 0.010, 0.040, c, d, st)), RHO_ST, 0.0
    if "turn buckle" in nm:
        return barrel(coll, c, d, st), RHO_ST, 0.0
    if "rod, piston" in nm:                           # шток с проушиной по рисунку
        return ring(coll, 0.018, 0.0002, 0.50, c, d, st), RHO_ST, 0.0
    if nm == "rod":
        return ring(coll, 0.008, 0.0002, 0.20, c, d, st), RHO_ST, 0.0
    if nm == "cylinder":                              # корпус: труба с гильзой
        return ring(coll, 0.060, 0.045, 0.64, c, d, st), RHO_ST, 0.0
    if nm.startswith("head"):                         # крышка (гайка) цилиндра
        return ring(coll, 0.060, 0.022, 0.050, c, d, st), RHO_ST, 0.0
    if nm == "piston":
        return ring(coll, 0.042, 0.018, 0.030, c, d, st), RHO_ST, 0.0
    if nm.startswith("bracket"):
        w, h, t = BR_SIZE[fig]
        if isx:
            return bracket_x(coll, c, w, h, t, st), RHO_ST, 0.0
        return box(coll, "p", (w, t, h), c, st, bevel=0.0), RHO_ST, 0.0
    if nm.startswith("cover"):
        return (plate_x(coll, c, 0.30, 0.10, 0.003, sl) if isx
                else box(coll, "p", (0.30, 0.003, 0.10), c, sl, bevel=0.0)), RHO_ST, 0.0
    if nm == "arm":
        return (plate_x(coll, c, 0.12, 0.03, 0.020, st) if isx
                else box(coll, "p", (0.12, 0.020, 0.03), c, st, bevel=0.0)), RHO_ST, 0.0
    if nm == "plate":
        if fig == "T3410-003001":                     # колпак выхлопной трубы (ромб по рисунку)
            return box(coll, "p", (0.30, 0.005, 0.30), c, st, rot=(0, math.pi / 4, 0), bevel=0.0), RHO_ST, 0.0
        return (plate_x(coll, c, 0.10, 0.06, 0.005, st) if isx
                else box(coll, "p", (0.10, 0.005, 0.06), c, st, bevel=0.0)), RHO_ST, 0.0
    if nm == "block":                                 # блок трубопровода
        return box(coll, "p", (0.13, 0.07, 0.09), c, st, bevel=0.004), RHO_ST, 0.0
    if nm == "flange":
        return ring(coll, 0.16, 0.11, 0.03, c, d, st), RHO_ST, 0.0
    if nm == "spring":
        return helix(coll, c, 0.020, 0.0025, 4, 0.012, st), RHO_ST, 0.0
    if nm == "tube":
        if fig == "T3410-003001":
            return ring(coll, 0.12, 0.11, 0.24, c, d, st), RHO_ST, 0.0
        return ring(coll, 0.11, 0.10, 0.42, c, d, st), RHO_ST, 0.0
    return ring(coll, 0.010, 0.0002, 0.020, c, d, st), RHO_ST, 0.0


def build_fig(coll, fig, rows):
    ov, gen = SPEC[fig]()
    ov = {k: list(v) for k, v in ov.items()}
    plan = []
    cnt = {c: 0 for c in CATS}
    for pn, raw, q in rows:
        nm = norm(raw)
        for _ in range(q):
            key = None
            for k in ov:
                if ov[k] and (nm == k or (k in PREFIX_KEYS and nm.startswith(k))):
                    key = k
                    break
            if key is not None:
                plan.append((pn, raw, nm, ov[key].pop(0)))
            else:
                cat = category(nm)
                cnt[cat] += 1
                plan.append((pn, raw, nm, cat))
    sites = gen(cnt)
    for c in CATS:
        assert len(sites.get(c, [])) == cnt[c], (fig, c, len(sites.get(c, [])), cnt[c])
    made = 0
    for pn, raw, nm, what in plan:
        site = what if isinstance(what, dict) else sites[what].pop(0)
        obj, rho, extra = make_piece(coll, fig, nm, site)
        tag = re.sub(r"[ ,.]+", "_", nm).strip("_")
        fin(obj, tag, pn, fig, rho, extra)
        made += 1
    return made


def build_muffler_body(coll):
    """Корпус выхлопной коробки/глушителя — геометрия по рисунку T3410-003001 (без номера каталога)."""
    poly = [(0.0002, -0.275), (0.20, -0.275), (0.25, -0.20), (0.25, 0.20), (0.20, 0.275), (0.0002, 0.275)]
    o = solid_rev(coll, poly, (SX, 3.925, SZ), Y_, MT["steel"], seg=24)
    o.name = "muffler_body"
    o["mass"] = float(vol(o) * RHO_ST)
    return o


def build_exhaust_brake(coll, M=None, figs=None):
    """Точка входа: строит рисунки узла в коллекции coll; M — словарь материалов (std_mats()). Возвращает число деталей."""
    MT.update(M if M is not None else std_mats())
    figs_all, rows_all = load_rows()
    total = 0
    for fig in (figs or figs_all):
        total += build_fig(coll, fig, rows_all[fig])
    build_muffler_body(coll)
    return total


build_all = build_exhaust_brake


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    reset()
    coll = collection("exhaust_brake")
    n = build_exhaust_brake(coll)
    export_glb(coll, os.path.join(out, "exhaust_brake.glb"))
    print("ДЕТАЛЕЙ КАТАЛОГА:", n, "| объектов в сцене:", len([o for o in coll.objects if o.type == "MESH"]))


if __name__ == "__main__":
    main()
