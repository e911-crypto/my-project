"""Система охлаждения двигателя KOMATSU SAA12V140E-3 (HD785-7): водяной насос с трубами (A5010-006001, 006002, 006003),
вентилятор (A5030-001001), клиновой ремень (A5050-003001), привод вентилятора (A5060-003001), натяжной ролик
(A5080-004001), коррозионный резистор (A5210-004001) и фильтр охлаждающей жидкости (A5210-003001).
Каталог LinkOne (zdata.json, рисунки). Узел: tools/hd785_catalog/nodes/engine_cooling.json.

Базовая спецификация (серия после доработки, сер. 511591-; натяжной ролик без спецификации) — решение по моделированию.
Варианты (A5010-003001…005003, 007001…008003, A5050-004001, A5060-004001, A5080-005001, A5080-006001, A5080-006002)
в модель не входят: это альтернативные спецификации (холодный климат −30/−40 °C, жёсткая вода, удалённая смазка,
«after minor change»). Выбор варианта — решение заказчика по фото машины (см. notes узла).

Система координат — как у блока (hd785_block.py): ось коленвала X (картер ±0,61; перед — −X), Y вверх, Z поперёк.
Привязки (из соседних модулей): передний торец картера шестерён x = −0,779 (hd785_front.py, X_CASE_FRONT);
шкив коленвала — ось (y, z) = (0, 0), наружный радиус 0,175, плоскость ремня x = −0,869 (hd785_damper.py);
корпус термостата X_T = −0,50, Y_T = 0,96 (hd785_thermostat.py): передняя грань x = −0,60.

Состав — по каталогу (сверка check_node.py): каждая позиция рисунка — отдельная деталь с номером и количеством.
Имя объекта «метка@номер@рисунок», без номера — «метка@(без номера) Название@рисунок». Вес — o["mass"] (кг):
сталь 7850, резина и шланги 1150, крепёж — по номеру (01010-8DDLL: M DD, длина LL мм). Крепёж, уплотнения, заглушки,
хомуты и мелкие детали без номера размещаются на поверхностях узла (места ОЦЕНКА).

ОЦЕНКИ (источники не дают размеров; помечено по месту):
  • вентилятор: диаметр 0,90 м, 5 лопастей, толщина 2 мм (рисунок 112 — 5 лопастей, ступица с 6 болтами);
    поиск в открытых источниках размера не дал;
  • шкивы: привода вентилятора R 0,13 м, натяжного ролика R 0,10 м; шкив коленвала R 0,175 (hd785_damper.py);
  • ремень: периметр 2,032 м (каталог, 2032 мм), сечение — круг радиусом 9 мм, осевая линия на ободе шкивов;
    ось натяжного ролика подобрана так, что периметр ремня равен 2,032 м (опора (y, z) = (−0,42; 0,05), плечо 0,28 м,
    угол рычага 39,60°);
  • ось насоса (y, z) = (0,00; 0,44), ось привода вентилятора (−0,30; −0,22):
    НЕТ ДАННЫХ о посадке на картер — положение на ±1 см по рисунку и по соседним модулям;
  • трассы труб и шлангов, положение резистора и фильтра (x −0,83): НЕТ ДАННЫХ — по схеме рисунков;
  • толщины фланцев, ступиц и кронштейнов без номера — ОЦЕНКА.
Формы: круглое — вращением (_rev, _ring, _cylp), гнутое — трубы (tube), лопасти вентилятора и рычаг — плоские
контуры, коробки — только для кронштейнов, плит и ручек.
"""
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
from mlib import _finish, _mesh_obj  # noqa: E402
from mathutils import Vector  # noqa: E402

STEEL, RUBBER, PLASTIC = 7850.0, 1150.0, 1200.0
FIG = ["?"]
M = {}
TMP = None
CAT = os.environ.get("HD785_CATX", "/tmp/claude-0/s/704453742176/scratchpad/hd/catx")
XD, YD, ZD = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)

# ---------------- геометрия узла (система двигателя, метры) ----------------
X_GF = -0.779                          # передний торец корпуса шестерён
CRANK_R = 0.175                        # наружный радиус шкива коленвала (hd785_damper.py, R_PULL_OUT)
BELT_R = 0.009                         # радиус сечения ремня (ОЦЕНКА)
BELT_HALF = BELT_R                     # ремень сидит на ободе: осевая линия на радиусе шкива + радиус сечения
BELT_LEN = 2.032                       # каталог: V-belt 2032 мм
X_BELT = -0.869                        # плоскость ремня = середина шкива коленвала (−0,889…−0,849)
F_AX = (-0.30, -0.22)                  # ось привода вентилятора (y, z) — ОЦЕНКА: свободная четверть фронта картера
F_R = 0.13                             # шкив привода вентилятора (ОЦЕНКА)
T_PIV = (-0.42, 0.05)                  # ось опоры натяжного ролика (ОЦЕНКА, НЕТ ДАННЫХ о кронштейне)
T_ARM = 0.28
T_ANG = math.radians(39.60)            # подобрано: периметр ремня = 2,032 м (проверка в belt_path)
T_AX = (T_PIV[0] + T_ARM * math.cos(T_ANG), T_PIV[1] + T_ARM * math.sin(T_ANG))
T_R = 0.10                             # шкив натяжного ролика (ОЦЕНКА)
PUMP_AX = (0.00, 0.44)                 # ось водяного насоса (y, z) — ОЦЕНКА: верхняя четверть фронта картера
FAN_X, FAN_R = -0.935, 0.45            # плоскость вентилятора и радиус (ОЦЕНКА: диаметр 0,90 м)
FAN_K = 0.25                           # шаг лопасти — тангенс наклона (ОЦЕНКА: лопасть не заходит в шкив коленвала)
TH_FACE_X = -0.60                      # передняя грань корпуса термостата (hd785_thermostat.py)
BR_TENS = (-0.80, -0.62, -0.20)        # кронштейн натяжной тяги (ОЦЕНКА)
HEAD_RES = (-0.83, 0.30, -0.50)        # коррозионный резистор, ось вертикальная (ОЦЕНКА)
HEAD_FLT = (-0.83, -0.05, -0.62)       # фильтр охлаждающей жидкости (ОЦЕНКА)

OVERRIDE = {                           # номера без шаблона 01010-8DDLL: (диаметр мм, длина мм)
    "01011-81000": (10, 25),           # ОЦЕНКА: шаблон даёт длину 0
    "01011-81205": (12, 20),           # ОЦЕНКА: шаблон даёт длину 5 мм
    "01435-01020": (10, 20),
    "07206-30710": (10, 20),           # болт банджо (ОЦЕНКА)
    "07206-31014": (10, 20),
    "6215-11-6560": (10, 20),
    "07005-01412": (14, 0),            # уплотнительная шайба (ОЦЕНКА)
    "6219-81-2220": (12, 0),           # шайба без шаблона (ОЦЕНКА)
    "6215-61-4730": (12, 0),
    "600-411-1290": (12, 0),
    "600-411-1280": (10, 0),           # гайка (ОЦЕНКА)
    "6219-63-7260": (10, 0),
}


# ================= примитивы =================
def _vol(o):
    """Объём закрытой сетки (м³) по мировым координатам."""
    Mw = o.matrix_world
    V = [Mw @ v.co for v in o.data.vertices]
    vol = 0.0
    for p in o.data.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol)


def _mark(o, tag, pn, rho=STEEL, mass=None):
    """Имя «метка@номер@рисунок», вес в кг: объём × плотность либо явная масса (крепёж)."""
    o.name = "%s@%s@%s" % (tag, pn, FIG[0])
    o["mass"] = float(mass) if mass is not None else _vol(o) * rho
    return o


def _frame(d):
    """Поворот, переводящий локальную ось Z в направление d (координаты узла)."""
    v = Vector(B(*d))
    if v.length < 1e-9:
        v = Vector((0, 0, 1))
    return Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()


def _prism(c, name, n, R, h, pos, d, mat):
    """Призма с n гранями (n = 6 — шестигранник, n ≥ 12 — цилиндр) вдоль d, pos — центр."""
    bm = bmesh.new()
    bot = [bm.verts.new((R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), -h / 2)) for i in range(n)]
    top = [bm.verts.new((v.co.x, v.co.y, h / 2)) for v in bot]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _frame(d)
    return _finish(obj, c, mat, 0.0, smooth_angle=40)


def _rev(c, name, prof, pos, mat, d, seg=24):
    """Тело вращения замкнутого контура prof = [(r, h)] вокруг оси d (h — вдоль оси)."""
    bm = bmesh.new()
    n = len(prof)
    rings = []
    for s in range(seg):
        a = 2 * math.pi * s / seg
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for (r, h) in prof])
    for s in range(seg):
        A, C = rings[s], rings[(s + 1) % seg]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], C[j], C[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    obj = _mesh_obj(name, bm)
    obj.matrix_world = Matrix.Translation(B(*pos)) @ _frame(d)
    return _finish(obj, c, mat, 0.0, smooth_angle=60)


def _ring(c, tag, pn, ro, ri, h, pos, d, mat, rho=STEEL):
    return _mark(_rev(c, "ring", [(ri, -h / 2), (ro, -h / 2), (ro, h / 2), (ri, h / 2)], pos, mat, d), tag, pn, rho)


def _cylp(c, tag, pn, R, h, pos, d, mat, rho=STEEL, n=16):
    return _mark(_prism(c, "cyl", n, R, h, pos, d, mat), tag, pn, rho)


def _cyl_between(c, tag, pn, a, b, R, mat, rho=STEEL, n=12):
    """Цилиндр между точками a и b (координаты узла)."""
    d = [b[i] - a[i] for i in range(3)]
    L = math.sqrt(sum(x * x for x in d))
    d = [x / L for x in d]
    pos = [(a[i] + b[i]) / 2 for i in range(3)]
    return _cylp(c, tag, pn, R, L, pos, d, mat, rho, n)


def _torus(c, tag, pn, R, r, pos, d, mat, rho=RUBBER):
    prof = [(R + r * math.cos(2 * math.pi * k / 10), r * math.sin(2 * math.pi * k / 10)) for k in range(10)]
    return _mark(_rev(c, "oring", prof, pos, mat, d, seg=20), tag, pn, rho)


def _box(c, tag, pn, size, pos, mat, rho=STEEL):
    return _mark(box(c, "plate", size, pos, mat, bevel=0.002), tag, pn, rho)


def _tube(c, tag, pn, pts, r, mat, rho=STEEL, seg=12):
    return _mark(tube(c, "pipe", pts, r, mat, seg=seg), tag, pn, rho)


def _solid_outline(c, name, pts, nrm, h, mat):
    """Плоский контур (точки узла, в одной плоскости) толщиной h по нормали nrm."""
    bm = bmesh.new()
    nv = Vector(B(*nrm)).normalized() * (h / 2)
    base = [Vector(B(*p)) for p in pts]
    bot = [bm.verts.new(p - nv) for p in base]
    top = [bm.verts.new(p + nv) for p in base]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj(name, bm), c, mat, 0.0, smooth_angle=40)


def _merge(c, objs, mat):
    """Склейка примитивов в одну сетку — одна деталь каталога."""
    verts, faces = [], []
    for o in objs:
        Mw = o.matrix_world
        base = len(verts)
        verts += [tuple(Mw @ v.co) for v in o.data.vertices]
        faces += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new("cool_merged")
    me.from_pydata(verts, [], faces)
    me.update()
    return _finish(bpy.data.objects.new("cool_merged", me), c, mat, 0.0, smooth_angle=50)


def _pulley_prof(R, r_in, w):
    """Профиль шкива с канавками (r, h): ступица r_in, обод R, три канавки клинового ремня."""
    return [(r_in, -w / 2), (R, -w / 2), (R, -0.008), (R - 0.010, -0.004), (R, 0.0), (R - 0.010, 0.004),
            (R, 0.008), (R, w / 2), (r_in, w / 2)]


# ================= крепёж =================
def _dims(pn):
    if pn in OVERRIDE:
        return OVERRIDE[pn]
    if pn.startswith("01"):
        tok = pn.replace("-", "")[-5:]
        return int(tok[1:3]), int(tok[3:5])
    return 10, 20


def bolt(c, tag, pn, base, d, mat):
    """Болт с шестигранной головкой: основание на поверхности base, d — наружу; вес — полный болт."""
    dia, L = _dims(pn)
    dm = dia / 1000.0
    R, k = 0.866 * dm, 0.8 * dm
    o = _prism(c, "bolt", 6, R, k, tuple(base[i] + d[i] * k / 2 for i in range(3)), d, mat)
    area = 1.5 * math.sqrt(3) * R * R
    return _mark(o, tag, pn, mass=STEEL * (area * k + math.pi * (dm / 2) ** 2 * L / 1000.0))


def nut(c, tag, pn, base, d, mat):
    dia, _ = _dims(pn)
    dm = dia / 1000.0
    R, k = 0.866 * dm, 0.8 * dm
    o = _prism(c, "nut", 6, R, k, tuple(base[i] + d[i] * k / 2 for i in range(3)), d, mat)
    area = 1.5 * math.sqrt(3) * R * R
    return _mark(o, tag, pn, mass=STEEL * (area - math.pi * (dm / 2) ** 2) * k)


def washer(c, tag, pn, base, d, mat):
    """Шайба плоская: OD = 2·d, ID = d + 1 мм, толщина 0,2·d."""
    dd = _dims(pn)[0]
    dm = dd / 1000.0
    h = 0.2 * dm
    return _ring(c, tag, pn, dm, (dd + 1) / 2000.0, h, tuple(base[i] + d[i] * h / 2 for i in range(3)), d, mat)


# ================= места крепления (ОЦЕНКА) =================
def ring_sites(center, axis, R, offsets, n, phase=0.0):
    """Точки на окружности радиуса R вокруг оси axis (0,1,2) в центре center, по смещениям offsets вдоль оси.
    Возвращает [(pos, normal)] — normal наружу от оси."""
    u_i, v_i = [i for i in range(3) if i != axis]
    out = []
    for off in offsets:
        for k in range(n):
            t = phase + 2 * math.pi * k / n
            nr = [0.0, 0.0, 0.0]
            nr[u_i], nr[v_i] = math.cos(t), math.sin(t)
            p = list(center)
            p[axis] = center[axis] + off
            p[u_i] += R * nr[u_i]
            p[v_i] += R * nr[v_i]
            out.append((tuple(p), tuple(nr)))
    return out


# запретные зоны для мелочи (соседние детали картера и кронштейны, из рисунков модулей A2041/A2250; координаты узла)
KEEP_OUT = [
    ((-0.829, -0.270, -0.180), (-0.799, -0.240, 0.180)),     # кронштейн опоры (A2250-001001)
    ((-0.809, -0.175, 0.155), (-0.779, -0.125, 0.245)),      # кронштейн картера шестерён (A2041-003001)
    ((-0.809, -0.175, -0.245), (-0.779, -0.125, -0.155)),
    ((-0.799, 0.115, -0.235), (-0.779, 0.185, 0.235)),       # крышки картера шестерён (A2041-003001)
    ((-0.789, -0.015, 0.190), (-0.779, 0.015, 0.310)),       # указатель (A2041-003001)
]


def _keep(p, m=0.010):
    for a, b in KEEP_OUT:
        if all(a[i] - m <= p[i] <= b[i] + m for i in range(3)):
            return False
    return True


class Pool:
    """Места для мелких деталей фигуры: выдаются по порядку после детерминированного перемешивания.
    Место отбрасывается, если точка на расстоянии головки (0,012 м) от места наружу попадает в крупную деталь
    рисунка (kd-дерево вершин) или в другую мелкую деталь (расстояние < 0,02 м)."""

    def __init__(self, sites, seed):
        self.sites = [s for s in sites if _keep(s[0])]
        random.Random(seed).shuffle(self.sites)
        self.i = 0
        self.placed = []

    def take(self, kd=None):
        for j in range(self.i, len(self.sites)):
            p, n = self.sites[j]
            q = Vector(p) + Vector(n) * 0.012
            if kd is not None and kd.find(tuple(q))[2] < 0.006:
                continue
            if any((q - w).length < 0.02 for w in self.placed):
                continue
            self.sites[self.i], self.sites[j] = self.sites[j], self.sites[self.i]
            s = self.sites[self.i]
            self.i += 1
            self.placed.append(q)
            return s
        raise RuntimeError("мест на рисунке не хватает: %d" % len(self.sites))


def pool_item(c, pn, name, site, mats):
    """Мелкая деталь по наименованию — на месте site = (pos, normal)."""
    p, d = site
    low = name.lower()
    S, RB, ZN = mats["steel"], mats["rubber"], mats["zinc"]
    if "bolt" in low:
        return bolt(c, name, pn, p, d, ZN)
    if "nut" in low:
        return nut(c, name, pn, p, d, ZN)
    if "washer" in low:
        return washer(c, name, pn, p, d, ZN)
    if "o-ring" in low:
        return _torus(c, name, pn, 0.018, 0.0025, p, d, RB)
    if "gasket" in low:
        return _ring(c, name, pn, 0.008, 0.004, 0.0015, p, d, RB, RUBBER)
    if "seal" in low:
        return _ring(c, name, pn, 0.012, 0.007, 0.004, p, d, RB, RUBBER)
    if "bearing" in low or "race" in low or "needle" in low:
        return _ring(c, name, pn, 0.012, 0.008, 0.008, p, d, S, STEEL)
    if "clamp" in low or "clip" in low or "seat" in low:
        return _ring(c, name, pn, 0.014, 0.009, 0.006, p, d, S, STEEL)
    if "fitting" in low or "nipple" in low:
        return _cylp(c, name, pn, 0.005, 0.016, p, d, S, STEEL, n=12)
    if "plug" in low or "valve" in low:
        return _cylp(c, name, pn, 0.009, 0.016, p, d, S, STEEL, n=12)
    if "connector" in low or "spacer" in low:
        return _cylp(c, name, pn, 0.012, 0.020, p, d, S, STEEL, n=16)
    return _cylp(c, name, pn, 0.010, 0.015, p, d, S, STEEL, n=12)


# ================= сечения и трассы (НЕТ ДАННЫХ о точной трассе — по схеме рисунка) =================
def belt_path():
    """Периметр ремня: выпуклая оболочка окружностей шкивов (наружная сторона ремня). Возвращает точки (y, z)."""
    circles = [((C_AX_Y, C_AX_Z), CRANK_R + BELT_HALF), (F_AX, F_R + BELT_HALF), (T_AX, T_R + BELT_HALF)]
    pts = []
    for (cy, cz), r in circles:
        for k in range(360):
            a = 2 * math.pi * k / 360
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    h = _hull(pts)
    out = []
    for i in range(len(h)):
        a, b = h[i], h[(i + 1) % len(h)]
        L = math.dist(a, b)
        n = max(1, int(L / 0.015))
        for k in range(n):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    per = sum(math.dist(h[i], h[(i + 1) % len(h)]) for i in range(len(h)))
    return out, per


C_AX_Y, C_AX_Z = 0.0, 0.0


def _hull(points):
    pts = sorted(set((round(p[0], 9), round(p[1], 9)) for p in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


# ================= каталог: состав рисунков =================
def _leaves(fig):
    """Конечные строки рисунка (как в check_node.py): (номер, название, количество на машину)."""
    D = _CATDATA()
    f = {x["no"]: x for x in D["figs"]}[fig]
    rows = f["r"]
    out, stack = [], []
    for i, r in enumerate(rows):
        name = r[3]
        lvl = len(re.match(r"^((?:•\s*)*)", name).group(1).replace(" ", ""))
        try:
            q = int(r[4])
        except ValueError:
            q = 1
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        mult = 1
        for _, pq in stack:
            mult *= pq
        nxt = rows[i + 1][3] if i + 1 < len(rows) else ""
        nl = len(re.match(r"^((?:•\s*)*)", nxt).group(1).replace(" ", ""))
        if nl > lvl:
            stack.append((lvl, q))
        else:
            nm = name.replace("•", "").strip()
            out.append((r[2] or ("(без номера) " + nm), nm, q * mult))
    return out


_CD = []


def _CATDATA():
    if not _CD:
        import json
        with open(os.path.join(CAT, "zdata.json"), encoding="utf-8") as fh:
            _CD.append(json.load(fh))
    return _CD[0]


def agg(fig):
    """Состав рисунка по номеру детали: {номер: [название, количество]}."""
    d = {}
    for pn, nm, q in _leaves(fig):
        if pn in d:
            d[pn][1] += q
        else:
            d[pn] = [nm, q]
    return d


# ================= рисунки =================
def ex_pump(mats):
    """A5010-006001: крупные детали водяного насоса; мелочь — на поверхности корпуса."""
    y, z = PUMP_AX
    S, RB, ZN = mats["steel"], mats["rubber"], mats["zinc"]
    return {
        "(без номера) Body": lambda c, i: _ring(c, "Body", "(без номера) Body", 0.110, 0.085, 0.130, (-0.855, y, z), XD, S),
        "6219-61-1120": lambda c, i: _ring(c, "Housing", "6219-61-1120", 0.100, 0.020, 0.020, (-0.925, y, z), XD, S),
        "6219-61-1470": lambda c, i: _ring(c, "Impeller", "6219-61-1470", 0.075, 0.020, 0.020, (-0.895, y, z), XD, S),
        "6219-61-1230": lambda c, i: _cylp(c, "Shaft", "6219-61-1230", 0.018, 0.140, (-0.855, y, z), XD, S, STEEL, 20),
        "6215-61-1160": lambda c, i: _cylp(c, "Gear", "6215-61-1160", 0.045, 0.012, (-0.815, y, z), XD, S, STEEL, 24),
        "6166-61-1511": lambda c, i: _ring(c, "Seal,Water", "6166-61-1511", 0.030, 0.018, 0.010, (-0.880, y, z), XD, RB, RUBBER),
        "6150-61-1510": lambda c, i: _ring(c, "Seal, Oil", "6150-61-1510", 0.032, 0.018, 0.008, (-0.790, y, z), XD, RB, RUBBER),
        "06330-06206": lambda c, i: _ring(c, "Bearing", "06330-06206", 0.035, 0.020, 0.020, (-0.865, y, z), XD, S),
        "06340-06306": lambda c, i: _ring(c, "Bearing", "06340-06306", 0.035, 0.020, 0.020, (-0.835, y, z), XD, S),
        "6162-63-1440": lambda c, i: _ring(c, "Ring", "6162-63-1440", 0.030, 0.020, 0.004, (-0.823, y, z), XD, S),
        "6266-62-7510": lambda c, i: _cylp(c, "Connector", "6266-62-7510", 0.025, 0.050, (-0.840, y + 0.135, z), YD, S, STEEL, 16),
        "6219-61-7110": lambda c, i: _cylp(c, "Connector", "6219-61-7110", 0.025, 0.050, (-0.840, y, z + 0.135), ZD, S, STEEL, 16),
        "6266-62-7520": lambda c, i: _box(c, "Block", "6266-62-7520", (0.06, 0.05, 0.04), (-0.840, y, z - 0.13), S),
        "6215-61-6531": lambda c, i: _ring(c, "Gasket", "6215-61-6531", 0.110, 0.085, 0.002, (-0.789, y, z), XD, RB, RUBBER),
        "6215-61-7521": lambda c, i: _tube(c, "Pipe", "6215-61-7521",
                                          [(-0.840, y + 0.160, z), (-0.840, y + 0.220, z - 0.040), (-0.830, y + 0.300, z - 0.100)],
                                          0.014, S),
        "6215-61-6520": lambda c, i: _box(c, "Plate", "6215-61-6520", (0.10, 0.012, 0.12), (-0.860, y - 0.135, z), S),
        "6934-71-5860": lambda c, i: _box(c, "Bracket", "6934-71-5860", (0.08, 0.03, 0.05), (-0.850, y - 0.200, z), S),
        "6143-11-4290": lambda c, i: _ring(c, "Spacer", "6143-11-4290", 0.012, 0.007, 0.020, (-0.910, y + 0.100, z + 0.060), XD, S),
        "07730-50004": lambda c, i: _cylp(c, "Valve, Drain", "07730-50004", 0.010, 0.030, (-0.845, y - 0.085, z + 0.085), (0, -1, 0), S, STEEL, 12),
    }


def pool_pump():
    y, z = PUMP_AX
    return ring_sites((-0.86, y, z), 0, 0.125, [0.06, 0.03, 0.0, -0.03, -0.06], 24)


def ex_bypass(mats):
    """A5010-006002: трубы перепуска (трассы по схеме рисунка, ОЦЕНКА), кронштейны, пробка."""
    S, RB, HO = mats["steel"], mats["rubber"], mats["hose"]
    A = [(-0.82, -0.12, 0.60), (-0.82, 0.12, 0.66), (-0.82, 0.30, 0.62)]
    B_ = [(-0.82, 0.30, -0.62), (-0.82, 0.45, -0.55), (-0.82, 0.58, -0.45)]
    C = [(-0.82, 0.58, -0.45), (-0.76, 0.80, -0.24), (TH_FACE_X - 0.040, 0.96, -0.045)]
    D = [(-0.82, 0.22, 0.20), (-0.82, 0.36, 0.22), (-0.82, 0.45, 0.10)]
    return {
        "6219-61-7130": lambda c, i: _tube(c, "Tube", "6219-61-7130", A, 0.016, S),
        "07042-A0415": lambda c, i: _cylp(c, "Plug", "07042-A0415", 0.010, 0.016, (-0.82, -0.42, -0.45), YD, S, STEEL, 12),
        "6215-61-7361": lambda c, i: _ring(c, "Gasket", "6215-61-7361", 0.024, 0.014, 0.002, A[0], XD, RB, RUBBER),
        "6219-61-7120": lambda c, i: _tube(c, "Tube", "6219-61-7120", B_, 0.016, S),
        "6162-63-7390": lambda c, i: _ring(c, "Gasket", "6162-63-7390", 0.024, 0.014, 0.002, B_[0], XD, RB, RUBBER),
        "6934-71-5860": lambda c, i: _box(c, "Bracket", "6934-71-5860", (0.05, 0.05, 0.05), (-0.82, -0.42, -0.30), S),
        "6219-61-7140": lambda c, i: _box(c, "Bracket", "6219-61-7140", (0.04, 0.06, 0.04), (-0.82, 0.40, -0.52), S),
        "6219-61-7420": lambda c, i: _tube(c, "Tube", "6219-61-7420", C, 0.016, S),
        "6215-61-7490": lambda c, i: _ring(c, "Gasket", "6215-61-7490", 0.024, 0.014, 0.002,
                                           (TH_FACE_X - 0.001, 0.96, -0.045), XD, RB, RUBBER),
        "6219-61-7410": lambda c, i: _tube(c, "Tube", "6219-61-7410", D, 0.016, S),
        "6219-61-7152": lambda c, i: _box(c, "Bracket", "6219-61-7152", (0.04, 0.05, 0.05), (-0.82, 0.40, 0.45), S),
        "6219-61-7471": lambda c, i: _box(c, "Bracket", "6219-61-7471", (0.04, 0.05, 0.05), (-0.80, 0.70, -0.25), S),
    }


def pool_bypass():
    y, z = PUMP_AX
    return ring_sites((-0.86, y, z), 0, 0.135, [0.0, 0.03, -0.03, 0.06, -0.06], 24)


def ex_air(mats):
    """A5010-006003: выходные трубы термостата, воздухоотвод, шланги, прокладки."""
    S, RB, HO = mats["steel"], mats["rubber"], mats["hose"]
    L = [(TH_FACE_X - 0.010, 1.00, -0.045), (-0.66, 1.01, -0.06), (-0.74, 0.99, -0.10)]
    R = [(TH_FACE_X - 0.010, 1.00, 0.045), (-0.66, 1.01, 0.06), (-0.74, 0.99, 0.10)]
    AV = [[(-0.61, 1.10, -0.03), (-0.68, 1.16, -0.03), (-0.78, 1.14, -0.12)],
          [(-0.61, 1.10, 0.03), (-0.68, 1.16, 0.03), (-0.78, 1.14, 0.12)]]
    TL = [(-0.61, 0.92, -0.03), (-0.70, 0.90, -0.05), (-0.82, 0.80, -0.22)]
    TR = [(-0.61, 0.92, 0.03), (-0.70, 0.90, 0.05), (-0.82, 0.80, 0.22)]
    HR = [(-0.82, 0.80, 0.22), (-0.86, 0.60, 0.30), (-0.84, 0.45, 0.33)]
    HL = [(-0.82, 0.80, -0.22), (-0.86, 0.60, -0.30), (-0.84, 0.45, -0.33)]
    return {
        "6215-11-6180": lambda c, i: _tube(c, "Tube,L.H.", "6215-11-6180", L, 0.018, S),
        "6215-11-6190": lambda c, i: _tube(c, "Tube,R.H", "6215-11-6190", R, 0.018, S),
        "6215-11-6831": lambda c, i: _ring(c, "Gasket", "6215-11-6831", 0.024, 0.012, 0.002,
                                           (TH_FACE_X - 0.001, 1.00, -0.045 if i == 0 else 0.045), XD, RB, RUBBER),
        "6219-11-6510": lambda c, i: _tube(c, "Tube,Air Vent", "6219-11-6510", AV[i], 0.006, S, seg=8),
        "6219-11-6530": lambda c, i: _tube(c, "Tube,L.H.", "6219-11-6530", TL, 0.016, S),
        "6219-61-6580": lambda c, i: _tube(c, "Tube,R.H", "6219-61-6580", TR, 0.016, S),
        "6219-61-6710": lambda c, i: _tube(c, "Hose,R.H.", "6219-61-6710", HR, 0.020, HO, RUBBER),
        "6219-61-6730": lambda c, i: _tube(c, "Hose,L.H.", "6219-61-6730", HL, 0.020, HO, RUBBER),
        "417-823-1460": lambda c, i: _ring(c, "Spacer", "417-823-1460", 0.012, 0.007, 0.010, (-0.622, 1.00, 0.0), XD, S),
    }


def pool_air():
    return ring_sites((TH_FACE_X - 0.02, 0.96, 0.0), 0, 0.07, [0.0, -0.03, -0.06, -0.09], 30)


def build_fan(c, mats):
    """A5030-001001: вентилятор — ступица и 5 лопастей (рисунок 112), одна деталь."""
    Fy, Fz = F_AX
    S = mats["steel"]
    objs = [_ring(c, "hub", "600-645-7450", 0.060, 0.035, 0.030, (FAN_X, Fy, Fz), XD, S)]
    for k in range(5):
        th = 2 * math.pi * k / 5 + math.radians(18)
        er = (0.0, math.cos(th), math.sin(th))
        et = (0.0, -math.sin(th), math.cos(th))
        outline = [(0.07, 0.035), (0.20, 0.07), (0.36, 0.10), (FAN_R - 0.02, 0.10), (FAN_R, 0.03),
                   (FAN_R - 0.02, -0.06), (0.30, -0.08), (0.07, -0.035)]
        pts, nrm = [], None
        for r, t in outline:
            p = [FAN_X + FAN_K * t * 1.0, Fy + r * er[1] + t * (et[1]), Fz + r * er[2] + t * et[2]]
            pts.append(tuple(p))
        ax = (1.0, 0.0, 0.0)
        tvec = (FAN_K, et[1], et[2])
        nx = (er[1] * tvec[2] - er[2] * tvec[1], er[2] * tvec[0] - er[0] * tvec[2], er[0] * tvec[1] - er[1] * tvec[0])
        objs.append(_solid_outline(c, "blade", pts, nx, 0.002, S))
    return _mark(_merge(c, objs, S), "Fan,Cooling", "600-645-7450", STEEL)


def pool_fan():
    Fy, Fz = F_AX
    return ring_sites((FAN_X - 0.010, Fy, Fz), 0, 0.055, [0.0], 6) + ring_sites((FAN_X - 0.010, Fy, Fz), 0, 0.075, [0.0], 6, 0.3)


def ex_drive(mats):
    """A5060-003001: привод вентилятора — вал, корпус, подшипники, шкив (с тремя канавками)."""
    Fy, Fz = F_AX
    S, RB = mats["steel"], mats["rubber"]
    return {
        "6215-61-3610": lambda c, i: _cylp(c, "Shaft", "6215-61-3610", 0.030, 0.140, (-0.855, Fy, Fz), XD, S, STEEL, 20),
        "6215-61-3320": lambda c, i: _ring(c, "Case", "6215-61-3320", 0.090, 0.045, 0.070, (-0.815, Fy, Fz), XD, S),
        "06340-06313": lambda c, i: _ring(c, "Bearing, Ball", "06340-06313", 0.040, 0.025, 0.020,
                                          ((-0.835, -0.800)[i], Fy, Fz), XD, S),
        "6215-61-3330": lambda c, i: _ring(c, "Spacer", "6215-61-3330", 0.030, 0.025, 0.010, (-0.870, Fy, Fz), XD, S),
        "04080-06515": lambda c, i: _ring(c, "Holder", "04080-06515", 0.050, 0.030, 0.008, (-0.790, Fy, Fz), XD, S),
        "6219-61-3110": lambda c, i: _ring(c, "Spacer", "6219-61-3110", 0.030, 0.025, 0.010, (-0.897, Fy, Fz), XD, S),
        "6165-61-3271": lambda c, i: _ring(c, "Gasket", "6165-61-3271", 0.090, 0.050, 0.002, (-0.780, Fy, Fz), XD, RB, RUBBER),
        "6219-61-3710": lambda c, i: _mark(_rev(c, "pulley", _pulley_prof(F_R, 0.045, 0.040), (X_BELT, Fy, Fz), S, XD),
                                           "Pulley", "6219-61-3710", STEEL),
    }


def pool_drive():
    Fy, Fz = F_AX
    return (ring_sites((-0.87, Fy, Fz), 0, 0.100, [0.0, 0.03, -0.03], 12) +
            ring_sites((-0.82, Fy, Fz), 0, 0.075, [0.0, 0.03, -0.03], 12, 0.2))


def ex_tension(mats):
    """A5080-004001: натяжной ролик — рычаг на опоре, шкив с подшипниками, тяга на кронштейне."""
    S = mats["steel"]
    Py, Pz = T_PIV
    Ty, Tz = T_AX
    # рычаг: контур в плоскости x = −0,835 (перед шкивом не ходит, за фронтальным кронштейном), ширина 0,04–0,05 м;
    # конец рычага — у ступицы шкива (r = 0,045 м от оси ролика, в расточке)
    ux, uz = Ty - Py, Tz - Pz
    Lr = math.hypot(ux, uz)
    ex, ez = Ty - 0.045 * ux / Lr, Tz - 0.045 * uz / Lr
    nyz = (-uz / Lr, ux / Lr)
    w0, w1 = 0.020, 0.025
    XL = -0.835
    arm = [(XL, Py + nyz[0] * w0, Pz + nyz[1] * w0), (XL, ex + nyz[0] * w1, ez + nyz[1] * w1),
           (XL, ex - nyz[0] * w1, ez - nyz[1] * w1), (XL, Py - nyz[0] * w0, Pz - nyz[1] * w0)]
    # тяга: от кронштейна до середины рычага
    Q = (XL, Py + 0.5 * ux, Pz + 0.5 * uz)
    return {
        "6215-61-4740": lambda c, i: _mark(_solid_outline(c, "Lever", arm, XD, 0.020, S), "Lever", "6215-61-4740", STEEL),
        "6219-61-3820": lambda c, i: _cylp(c, "Shaft", "6219-61-3820", 0.020, 0.080, (-0.760, Py, Pz), XD, S, STEEL, 16),
        "6215-61-3840": lambda c, i: _box(c, "Plate", "6215-61-3840", (0.020, 0.120, 0.120), (-0.790, Py, Pz), S),
        "6215-61-4750": lambda c, i: _mark(_rev(c, "pulley", _pulley_prof(T_R, 0.045, 0.050), (X_BELT, Ty, Tz), S, XD),
                                           "Pulley,Hardening", "6215-61-4750", STEEL),
        "06330-06308": lambda c, i: _ring(c, "Bearing, Ball", "06330-06308", 0.044, 0.020, 0.020,
                                          ((-0.880, -0.860)[i], Ty, Tz), XD, S),
        "6215-61-4760": lambda c, i: _ring(c, "Spacer", "6215-61-4760", 0.030, 0.020, 0.010, (-0.840, Ty, Tz), XD, S),
        "04065-09030": lambda c, i: _ring(c, "Ring, Snap", "04065-09030", 0.026, 0.018, 0.003,
                                          ((-0.894, -0.846)[i], Ty, Tz), XD, S),
        "6162-62-3830": lambda c, i: _ring(c, "Plate", "6162-62-3830", 0.035, 0.010, 0.004, (-0.900, Ty, Tz), XD, S),
        "6215-61-4720": lambda c, i: _ring(c, "Cover", "6215-61-4720", 0.050, 0.018, 0.020, (-0.920, Ty, Tz), XD, S),
        "6215-61-3480": lambda c, i: _ring(c, "Spring", "6215-61-3480", 0.020, 0.010, 0.050,
                                           (-0.825, Py + 0.5 * ux, Pz + 0.5 * uz), XD, S),
        "6219-81-2210": lambda c, i: _cyl_between(c, "Rod", "6219-81-2210", BR_TENS, Q, 0.012, S, STEEL, 12),
        "6219-81-2230": lambda c, i: _box(c, "Bracket", "6219-81-2230", (0.040, 0.080, 0.080), BR_TENS, S),
    }


def pool_tension():
    Ty, Tz = T_AX
    return ring_sites((-0.88, Ty, Tz), 0, 0.060, [0.0, 0.02, -0.02, 0.04, -0.04], 24)


def _head_items(mats, head, axis_ax, tag_head, cart_x, port_items):
    """Общая сборка корпуса фильтра/резистора: корпус-цилиндр, ручка, пластина, клапан, картриджи."""
    S, RB = mats["steel"], mats["rubber"]
    hx, hy, hz = head
    E = {
        "(без номера) Head": lambda c, i: _cylp(c, tag_head, "(без номера) Head", 0.060, 0.120, (hx, hy, hz), YD, S, STEEL, 24),
        "600-411-5110": lambda c, i: _ring(c, "Cartridge", "600-411-5110", 0.035, 0.022, 0.090,
                                           (hx + (-0.040, 0.040)[i], hy - 0.110, hz), YD, S),
    }
    E.update(port_items)
    return E


def ex_resistor(mats):
    hx, hy, hz = HEAD_RES
    S, RB, HO = mats["steel"], mats["rubber"], mats["hose"]
    extra = {
        "600-411-1240": lambda c, i: _box(c, "Handle", "600-411-1240", (0.020, 0.080, 0.100), (hx, hy + 0.120, hz), S),
        "600-411-1260": lambda c, i: _box(c, "Plate", "600-411-1260", (0.100, 0.012, 0.100), (hx, hy + 0.070, hz), S),
        "600-411-1231": lambda c, i: _cylp(c, "Valve", "600-411-1231", 0.012, 0.050, (hx, hy - 0.030, hz + 0.085), ZD, S, STEEL, 12),
        "6219-61-8570": lambda c, i: _tube(c, "Hose", "6219-61-8570", [(hx, hy - 0.180, hz), (-0.80, -0.02, -0.60), (-0.76, -0.04, -0.66)], 0.016, HO, RUBBER),
        "6219-61-8560": lambda c, i: _tube(c, "Tube", "6219-61-8560", [(hx, hy + 0.060, hz), (-0.90, 0.42, -0.56)], 0.012, S),
    }
    return _head_items(mats, HEAD_RES, 1, "Head", None, extra)


def ex_filter(mats):
    hx, hy, hz = HEAD_FLT
    S = mats["steel"]
    extra = {
        "6219-63-7220": lambda c, i: _cylp(c, "Valve", "6219-63-7220", 0.012, 0.050, (hx, hy - 0.030, hz + 0.085), ZD, S, STEEL, 12),
        "6219-63-7240": lambda c, i: _box(c, "Handle", "6219-63-7240", (0.020, 0.080, 0.100), (hx, hy + 0.120, hz), S),
        "6219-63-7250": lambda c, i: _box(c, "Plate", "6219-63-7250", (0.100, 0.012, 0.100), (hx, hy + 0.070, hz), S),
    }
    return _head_items(mats, HEAD_FLT, 1, "Head", None, extra)


def pool_head(center):
    hx, hy, hz = center
    return ring_sites((hx, hy + 0.05, hz), 1, 0.070, [0.20, 0.12, 0.05, -0.02, -0.10], 24)


FIGS = {
    # fig: (explicit builder, pool builder, belt/fan flags)
    "A5010-006001": ("pump", None),
    "A5010-006002": ("bypass", None),
    "A5010-006003": ("air", None),
    "A5030-001001": ("fan", None),
    "A5050-003001": ("belt", None),
    "A5060-003001": ("drive", None),
    "A5080-004001": ("tension", None),
    "A5210-004001": ("resistor", None),
    "A5210-003001": ("filter", None),
}


def run_fig(coll, fig, mats):
    FIG[0] = fig
    kind = FIGS[fig][0]
    if kind == "belt":
        pts, per = belt_path()
        assert abs(per - BELT_LEN) < 0.003, "периметр ремня %.4f" % per
        p3 = [(X_BELT, y, z) for (y, z) in pts] + [(X_BELT, pts[0][0], pts[0][1])]
        _tube(coll, "V-belt,2032mm", "6215-61-3690", p3, BELT_R, mats["rubber_belt"], RUBBER, seg=8)
        return
    if kind == "fan":
        ex = {"600-645-7450": lambda c, i: build_fan(c, mats)}
        pool = Pool(pool_fan(), 11)
    else:
        ex = {"pump": ex_pump, "bypass": ex_bypass, "air": ex_air, "drive": ex_drive,
              "tension": ex_tension, "resistor": ex_resistor, "filter": ex_filter}[kind](mats)
        sites = {"pump": pool_pump, "bypass": pool_bypass, "air": pool_air, "drive": pool_drive,
                 "tension": pool_tension}.get(kind)
        if kind == "resistor":
            sites_list = pool_head(HEAD_RES)
        elif kind == "filter":
            sites_list = pool_head(HEAD_FLT)
        else:
            sites_list = sites()
        pool = Pool(sites_list, len(fig))
    rows = list(agg(fig).items())
    ex_objs = []
    for pn, (nm, q) in rows:
        if pn in ex:
            for i in range(q):
                obj = ex[pn](coll, i)
                if obj is None:
                    raise RuntimeError("не построено: %s %s" % (fig, pn))
                ex_objs.append(obj)
    kd = _kd(ex_objs)
    for pn, (nm, q) in rows:
        if pn in ex:
            continue
        for i in range(q):
            site = pool.take(kd)
            if pool_item(coll, pn, nm, site, mats) is None:
                raise RuntimeError("не построено: %s %s" % (fig, pn))
    missing = [pn for pn in ex if pn not in agg(fig)]
    if missing:
        raise RuntimeError("в рисунке %s нет позиций: %s" % (fig, missing))


def _kd(objs):
    """kd-дерево вершин крупных деталей (мировые координаты) для проверки мест мелочи."""
    from mathutils import kdtree
    pts = []
    for o in objs:
        if o.type != "MESH":
            continue
        pts += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
    kd = kdtree.KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    return kd


def build_all(coll):
    global TMP
    TMP = bpy.data.collections.new("cool_tmp")
    bpy.context.scene.collection.children.link(TMP)
    M.update(std_mats())
    M["rubber_belt"] = M["rubber"]
    for fig in FIGS:
        run_fig(coll, fig, M)
    for o in list(TMP.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(TMP)
    TMP = None
    return coll


if __name__ == "__main__":
    argv = sys.argv
    out = argv[argv.index("--") + 1] if "--" in argv else os.path.join(os.getcwd(), "cooling_out")
    os.makedirs(out, exist_ok=True)
    reset()
    coll = collection("engine_cooling")
    build_all(coll)
    objs = [o for o in coll.objects if o.type == "MESH"]
    path = os.path.join(out, "engine_cooling.glb")
    write_parts(objs, path + ".parts.json")
    export_detail_glb(coll, path)
    print("ОБЪЕКТОВ:", len(objs), "->", path)
