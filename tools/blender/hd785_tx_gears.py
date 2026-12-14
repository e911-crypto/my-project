"""КПП HD785-7: зубчатые передачи, муфты и планетарные комплекты — каталог F3300 (узел tx_gears).

Рисунки каталога LinkOne (ведомость — tools/hd785_catalog/tx_gears_rows.json, сформирована из zdata.json):
  F3300-008004A — задняя крышка (корпус задней части КПП, крышка, пробки, уплотнения, датчик температуры, болты);
  F3300-008005  — механизм отбора мощности (PTO): корпус, шестерни 108 и 91 зубьев, крышки, подшипники, крепёж;
  F3300-008010  — шестерня насоса подпитки (крышка, шестерня, подшипник, пластина, стопорное кольцо, гайка);
  F3300-008011  — муфты 1-й и 2-й передачи и заднего хода (поршни, пакеты пластин, пружины, крепёж);
  F3300-008012  — муфта высокой скорости (поршень, пакеты дисков и пластин, пружины, крепёж);
  F3300-008013  — муфты низкой скорости и 4-й передачи (барабан, поршни, пакеты, волновые пружины, шестерня ступицы);
  F3300-008014…008017 — водила планетарных комплектов 1/4 … 4/4 (сателлиты, оси, подшипники, шайбы, шарики, коронные).

Правила модели (правила проекта, раздел «Зубчатые передачи»):
  • каждая позиция каталога — отдельная деталь: объект «метка@номер@рисунок», число объектов = количеству каталога
    (проверка: python3 tools/hd785_catalog/check_node.py <папка zdata> tools/hd785_catalog/nodes/tx_gears.json);
  • вес — объём × плотность: сталь 7850, резина 1150, уплотнения PTFE 2200 (ОЦЕНКА материала); в ведомость — поле mass;
  • размеры без источника — ОЦЕНКА: модуль зубьев 5 мм (ОЦЕНКА; подобран так, что у всех планетарных комплектов
    солнечная + 2 сателлита = коронная: 34+2·32=98, 23+2·31=85, 42+2·28=98, 46+2·20=86, 58+2·20=98);
  • толщины пакетов — из мануала (SRU05908-00, «Общая толщина», «Толщина одного диска/пластины»): диск 5,4 мм,
    пластина 5,8 мм; при этом пакеты в осевой компоновке стоят стопкой (см. open_issues узла);
  • движение — кинематикой (передаточные отношения из чисел зубьев, функция kinematic_ratios()), а не столкновением;
    шестерни моделируются цилиндрами по делительной окружности — касание без пересечения.

Система координат — как в hd785_transmission.py: ось X — ось трансмиссии (назад машины — +X), Y — вверх, Z — поперёк.

СТАТУС (версия 1, не для показа заказчику): количество, номера и названия позиций сверены с каталогом (check_node.py, 0
расхождений); передаточные отношения по числам зубьев сходятся с мануалом (1…7-я и задний ход, см. kinematic_ratios).
Осевая компоновка и формы — СХЕМАТИЧНЫЕ: пакеты муфт и водила стоят стопками по порядку рисунков каталога (от входа к
выходу), суммарная длина ~1,7 м против корпуса КПП 0,66 м (hd785_transmission, X 0,96…1,62). Пакеты в реальности вложены
радиально. Размеры тел, толщины тел и модуль — ОЦЕНКА; вес — объём × плотность (завышен у тел-колец). Пересечения
не проверены числом (кроме касания делительных окружностей шестерён по построению).

Топология (мануал SRU05908-00, «Коробка передач», стр. 24–41, описание потока мощности по передачам):
  вход (входной вал) → водило высокой скорости H (6 сателлитов Z32) ↔ солнечная H (Z34) и коронная H (Z98);
  при включённой муфте высокой скорости солнечная H заторможена; при муфте низкой скорости L коронная H соединена с водилом
  (прямая передача); коронная H → корпус муфты L → промежуточный вал (он же солнечная 1-й передачи, Z23);
  1-я: муфта 1-й (коронная Z85 заторможена) — водило 1-2 (выход);
  2-я: муфта 2-й (коронная 2-й Z98 заторможена) — солнечная 2-й Z42, сателлиты 2-й Z28;
  3-я: высокая + муфта 2-й (1,35…); 4-я: низкая + муфта 3-й; 5-я: высокая + муфта 3-й; 6-я: низкая + муфта 4-й (барабан 4-й);
  7-я: высокая + муфта 4-й; задний ход: муфта заднего хода R (коронная R Z98 заторможена), солнечная R Z58, сателлиты R Z20.
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mlib as ML  # noqa: E402
from mlib import B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS_PATH = os.path.join(ROOT, "tools", "hd785_catalog", "tx_gears_rows.json")

STEEL = 7850.0
RUBBER = 1150.0          # резина (не используется: уплотнения — PTFE, см. ниже)
PTFE = 2200.0           # уплотнительные кольца «Seal Ring» (ОЦЕНКА материала)
MOD = 0.005             # модуль зубьев, м (ОЦЕНКА)
MOD_PTO = 0.003         # модуль шестерён отбора мощности, м (ОЦЕНКА)

F_RB = "F3300-008004A"
F_PTO = "F3300-008005"
F_PUMP = "F3300-008010"
F_C1 = "F3300-008011"   # 1-я, 2-я, задний ход
F_C2 = "F3300-008012"   # высокая скорость
F_C3 = "F3300-008013"   # низкая скорость и 4-я
F_P1 = "F3300-008014"   # водило 1/4 — водило высокой скорости H
F_P2 = "F3300-008015"   # водило 2/4 — водило 1-й и 2-й передач
F_P3 = "F3300-008016"   # водило 3/4 — водило 3-й передачи
F_P4 = "F3300-008017"   # водило 4/4 — водило заднего хода, выходной вал
FIGS = [F_RB, F_PTO, F_PUMP, F_C1, F_C2, F_C3, F_P1, F_P2, F_P3, F_P4]

# ---------------------------------------------------------------- планетарные комплекты
# Числа зубьев — мануал (стр. 24): солнечная Zs, сателлит Zp, коронная Zr; n — число сателлитов (по ведомости).
# Сопоставление номеров каталога с деталями комплектов — ОЦЕНКА по составу рисунков (см. open_issues).
SETS = {
    "H":  dict(x=0.0, Zs=34, Zp=32, Zr=98, n=6,
               sun=("561-15-72651", F_C3), planet=("561-15-72481", F_P1), ring=("561-15-72631", F_P3)),
    "F1": dict(x=0.0, Zs=23, Zp=31, Zr=85, n=4,
               sun=("561-15-72210", F_P4), planet=("561-15-72451", F_P2), ring=("561-15-52281", F_P4)),
    "F2": dict(x=0.0, Zs=42, Zp=28, Zr=98, n=4,
               sun=("561-15-72242", F_P2), planet=("561-15-62441", F_P2), ring=("561-15-72612", F_P2)),
    "F3": dict(x=0.0, Zs=46, Zp=20, Zr=86, n=4,
               sun=("561-15-72231", F_P3), planet=("561-15-72421", F_P3), ring=("561-15-72621", F_P3)),
    "R":  dict(x=0.0, Zs=58, Zp=20, Zr=98, n=4,
               sun=("561-15-62250", F_P3), planet=("561-15-72411", F_P4), ring=("561-15-72641", F_P3)),
}
# мелкие детали сателлитов: (фигура, номер) → [(комплект, роль, всего штук на машину)]
# роли: pin — ось сателлита, brg — подшипник, thr — упорная шайба, ball — шарик (на 1 сателлит: pin 1, brg/thr 2, ball 1)
PLANET_ITEMS = {
    (F_P1, "561-15-72561"): [("H", "pin", 6)],
    (F_P1, "561-15-79410"): [("H", "brg", 12)],
    (F_P1, "561-15-32570"): [("H", "thr", 12)],
    (F_P1, "04260-00635"): [("H", "ball", 6)],
    (F_P2, "561-15-72541"): [("F1", "pin", 4)],
    (F_P2, "561-15-72550"): [("F2", "pin", 4)],
    (F_P2, "561-15-79440"): [("F1", "brg", 8)],
    (F_P2, "561-15-79420"): [("F2", "brg", 8)],
    (F_P2, "561-15-42560"): [("F1", "thr", 8), ("F2", "thr", 8)],
    (F_P2, "04260-00635"): [("F1", "ball", 4), ("F2", "ball", 4)],
    (F_P3, "561-15-72521"): [("F3", "pin", 4)],
    (F_P3, "561-15-79452"): [("F3", "brg", 8)],
    (F_P3, "569-15-32580"): [("F3", "thr", 8)],
    (F_P3, "04260-00635"): [("F3", "ball", 4)],
    (F_P4, "(без номера) Shaft"): [("R", "pin", 4)],
    (F_P4, "569-15-79430"): [("R", "brg", 4)],
    (F_P4, "569-15-32580"): [("R", "thr", 8)],
    (F_P4, "04260-00635"): [("R", "ball", 4)],
}

# геометрия фигур (ОЦЕНКА): радиусы, м; x0 — начало осевой стопки; c — центр (y, z) для выноса узла
ENV = {
    F_RB:  dict(ri=0.10, ro=0.33, rdi=0.12, rdo=0.20, rbc=0.30, rsp=0.25, rpin=0.26, rsn=0.11, rball=0.20, tb=0.03),
    F_PTO: dict(ri=0.03, ro=0.10, rdi=0.05, rdo=0.09, rbc=0.12, rsp=0.10, rpin=0.10, rsn=0.05, rball=0.08, tb=0.05,
                c=(0.0, 0.36)),
    F_PUMP: dict(ri=0.03, ro=0.11, rdi=0.04, rdo=0.09, rbc=0.09, rsp=0.08, rpin=0.08, rsn=0.04, rball=0.07, tb=0.03),
    F_C1:  dict(ri=0.08, ro=0.25, rdi=0.10, rdo=0.19, rbc=0.23, rsp=0.16, rpin=0.20, rsn=0.11, rball=0.14, tb=0.035),
    F_C2:  dict(ri=0.08, ro=0.23, rdi=0.10, rdo=0.17, rbc=0.22, rsp=0.16, rpin=0.19, rsn=0.11, rball=0.14, tb=0.035),
    F_C3:  dict(ri=0.08, ro=0.25, rdi=0.10, rdo=0.17, rbc=0.23, rsp=0.18, rpin=0.20, rsn=0.11, rball=0.19, tb=0.035),
    F_P1:  dict(ri=0.04, ro=0.19, rdi=0.05, rdo=0.10, rbc=0.16, rsp=0.12, rpin=0.165, rsn=0.05, rball=0.165, tb=0.04),
    F_P2:  dict(ri=0.04, ro=0.19, rdi=0.05, rdo=0.10, rbc=0.16, rsp=0.12, rpin=0.14, rsn=0.05, rball=0.14, tb=0.04),
    F_P3:  dict(ri=0.04, ro=0.19, rdi=0.05, rdo=0.10, rbc=0.16, rsp=0.12, rpin=0.165, rsn=0.05, rball=0.165, tb=0.04),
    F_P4:  dict(ri=0.04, ro=0.19, rdi=0.05, rdo=0.10, rbc=0.16, rsp=0.12, rpin=0.20, rsn=0.05, rball=0.20, tb=0.04),
}
# осевые положения: стопки муфт идут по порядку рисунков от входа к выходу; водила — на своих местах по X
X_STACK0 = 0.975        # начало стопки муфт (передняя часть КПП, ОЦЕНКА)
X_RB = 1.62             # задняя крышка: передняя плоскость (корпус КПП заканчивается на X 1,62, см. hd785_transmission)
X_PUMP = 0.93           # шестерня насоса подпитки за картером гидротрансформатора (ОЦЕНКА)
X_PTO = 1.00            # отбор мощности — сбоку корпуса (ОЦЕНКА)


def _bm_vol(bm):
    v = 0.0
    for f in bm.faces:
        vs = [lp.vert.co for lp in f.loops]
        for k in range(1, len(vs) - 1):
            v += vs[0].dot(vs[k].cross(vs[k + 1]))
    return abs(v) / 6.0


def _put(coll, tag, pn, fig, bm, mat, rho, smooth=True):
    """Деталь каталога: объект «метка@номер@рисунок», масса = объём × плотность (кг)."""
    mass = _bm_vol(bm) * rho
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(tag)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(tag, me)
    coll.objects.link(ob)
    ob.data.materials.append(mat)
    ob.name = "%s@%s@%s" % (tag, pn, fig)
    ob["mass"] = float(mass)
    return ob


def _rev(coll, tag, pn, fig, prof, mat, rho=STEEL, c=(0.0, 0.0), seg=28):
    """Тело вращения вокруг оси X с центром c = (y, z): prof — замкнутый контур (радиус, x)."""
    bm = bmesh.new()
    n = len(prof)
    rings = []
    for s in range(seg):
        a = 2 * math.pi * s / seg
        rings.append([bm.verts.new(B(x, c[0] + r * math.cos(a), c[1] + r * math.sin(a))) for (r, x) in prof])
    for s in range(seg):
        P = rings[s]
        Q = rings[(s + 1) % seg]
        for i in range(n):
            j = (i + 1) % n
            try:
                bm.faces.new((P[i], P[j], Q[j], Q[i]))
            except ValueError:
                pass
    return _put(coll, tag, pn, fig, bm, mat, rho)


def _ann(coll, tag, pn, fig, r0, r1, x0, x1, mat, rho=STEEL, c=(0.0, 0.0)):
    """Кольцо/диск/пакетная деталь вдоль X: радиус r0…r1, длина x0…x1."""
    x1 = max(x1, x0 + 0.0005)
    return _rev(coll, tag, pn, fig, [(r0, x0), (r1, x0), (r1, x1), (r0, x1)], mat, rho, c)


def _cyl(coll, tag, pn, fig, p0, p1, r, mat, rho=STEEL, seg=12):
    """Цилиндр между точками p0, p1 (координаты модуля), радиус r."""
    A = B(*p0)
    Q = B(*p1)
    n = (Q - A).normalized()
    ref = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
    u = n.cross(ref).normalized()
    v = n.cross(u).normalized()
    bm = bmesh.new()
    r0, r1 = [], []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        off = (u * math.cos(t) + v * math.sin(t)) * r
        r0.append(bm.verts.new(A + off))
        r1.append(bm.verts.new(Q + off))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(r0[::-1])
    bm.faces.new(r1)
    return _put(coll, tag, pn, fig, bm, mat, rho, smooth=False)


def _ball(coll, tag, pn, fig, x, c, r, mat, rho=STEEL):
    """Шарик Ø 2r: профиль полуокружности вокруг оси X в точке (x, c)."""
    prof = []
    for k in range(9):
        t = math.pi * k / 8
        prof.append((r * math.sin(t), x - r * math.cos(t) + r * 0.0))
    prof = [(max(rr, 1e-5), xx) for rr, xx in prof]
    return _rev(coll, tag, pn, fig, prof, mat, rho, c=c, seg=16)


def _pos(n, R, a0=0.0):
    """n точек на окружности радиуса R: (y, z)."""
    return [(R * math.cos(a0 + 2 * math.pi * k / n), R * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def _ring_pts(n, R, cy=0.0, cz=0.0, a0=0.0):
    return [(cy + y, cz + z) for (y, z) in _pos(n, R, a0)]


# ---------------------------------------------------------------- классификация позиций каталога
def _kind(name):
    """Тип детали по названию каталога: как её делать в модели (ОЦЕНКА формы)."""
    n = name.lower()
    if n.startswith("disc"):
        return "disc"
    if n.startswith("plate, name"):
        return "nameplate"
    if n.startswith("plate"):
        return "plate"
    if n.startswith("piston"):
        return "piston"
    if "seal ring" in n or "o-ring" in n or n.startswith("seal"):
        return "seal"
    if "wave spring" in n:
        return "wave"
    if n.startswith("spring"):
        return "spring"
    if "snap" in n:
        return "snap"
    if n.startswith("bearing"):
        return "bearing"
    if n.startswith("ball"):
        return "ball"
    if n.startswith("washer"):
        return "washer"
    if n.startswith("pin") or "dowel" in n:
        return "pin"
    if n.startswith("shaft"):
        return "shaft"
    if n.startswith(("bolt", "screw", "nut", "plug", "orifice", "sensor")):
        return "small"
    if n.startswith("gear"):
        return "gear"
    return "body"


def _mat_rho(kind, M):
    if kind == "seal":
        return M["rubber"], PTFE
    if kind == "ball" or kind == "bearing":
        return M["steel_light"], STEEL
    return M["steel"], STEEL


def _thick(kind):
    return {"disc": 0.0054, "plate": 0.0058, "nameplate": 0.002, "piston": 0.030, "body": 0.030,
            "seal": 0.003, "wave": 0.002, "snap": 0.002, "bearing": 0.012, "gear": 0.030}.get(kind, 0.0)


def _body_thick(name, env):
    """Осевая толщина тела по названию (ОЦЕНКА): крышки и кольца тонкие, корпуса и барабаны толще."""
    n = name.lower()
    for key, t in (("drum", 0.05), ("carrier", 0.04), ("housing", 0.03), ("hub", 0.03), ("collar", 0.015),
                   ("sleeve", 0.02), ("spacer", 0.008), ("bushing", 0.012), ("retainer", 0.01), ("cage", 0.012),
                   ("cover", 0.008), ("ring", 0.006)):
        if n.startswith(key):
            return t
    return env["tb"]


def _body_radii(name, env):
    n = name.lower()
    if n.startswith(("hub", "retainer", "cage")):
        return 0.04, 0.09
    if n.startswith(("collar", "sleeve", "spacer", "bushing", "ring")):
        return 0.045, 0.07
    return env["ri"], env["ro"]


# ---------------------------------------------------------------- осевые стопки и круги (позиции каталога)
def _auto_row(coll, M, fig, row, x):
    """Позиция каталога, которую не ведут планетарные комплекты. Возвращает новую позицию по X."""
    name, pn, q = row["name"], row["pn"], row["q"]
    env = ENV[fig]
    c = env.get("c", (0.0, 0.0))
    kind = _kind(name)
    mat, rho = _mat_rho(kind, M)
    rbc, rsp, rpin, rball = env["rbc"], env["rsp"], env["rpin"], env["rball"]
    tag = name.replace(",", "").split()[0].lower() if name else "part"
    stacked = kind in ("disc", "plate", "piston", "nameplate", "wave") or \
        (kind in ("seal", "snap", "bearing", "body") and q == 1)
    if stacked:
        t = _thick(kind)
        if kind in ("disc", "plate", "wave"):
            r0, r1 = env["rdi"], env["rdo"]
        elif kind == "piston":
            r0, r1 = env["rdi"] + 0.005, env["rdo"] + 0.01
        elif kind == "nameplate":
            r0, r1 = env["rdi"], env["rdo"]
        elif kind == "snap":
            r0, r1 = env["rsn"], env["rsn"] + 0.006
        elif kind == "seal":
            r0, r1 = env["rsn"] - 0.001, env["rsn"] + 0.003
        elif kind == "bearing":
            r0, r1 = 0.035, 0.05
        else:
            r0, r1 = _body_radii(name, env)
        if kind == "body":
            t = _body_thick(name, env)
        for _ in range(q):
            _ann(coll, tag, pn, fig, r0, r1, x, x + t, mat, rho, c)
            x += t
        return x
    if kind == "body" and q > 1:
        # несколько одинаковых узких деталей (втулки, гильзы) — по окружности на радиусе rsp
        r0, r1 = _body_radii(name, env)
        for (y, z) in _ring_pts(q, rsp, c[0], c[1]):
            _ann(coll, tag, pn, fig, r0 * 0.5, r1 * 0.5, x, x + 0.02, mat, rho, (y, z))
        return x
    if kind in ("seal", "snap", "bearing") and q > 1:
        for (y, z) in _ring_pts(q, rsp, c[0], c[1]):
            _cyl(coll, tag, pn, fig, (x, y, z), (x + 0.008, y, z), 0.006, mat, rho)
        return x
    if kind == "washer":
        for (y, z) in _ring_pts(q, rbc, c[0], c[1]):
            _ann(coll, tag, pn, fig, 0.008, 0.013, x, x + 0.002, mat, rho, (y, z))
        return x
    if kind == "small":
        for (y, z) in _ring_pts(q, rbc, c[0], c[1]):
            _cyl(coll, tag, pn, fig, (x, y, z), (x + 0.03, y, z), 0.008, mat, rho)
        return x
    if kind == "pin":
        for (y, z) in _ring_pts(q, rpin, c[0], c[1]):
            _cyl(coll, tag, pn, fig, (x, y, z), (x + 0.02, y, z), 0.004, mat, rho)
        return x
    if kind == "spring":
        for (y, z) in _ring_pts(q, rsp, c[0], c[1]):
            _cyl(coll, tag, pn, fig, (x, y, z), (x + 0.03, y, z), 0.0025, mat, rho, seg=8)
        return x
    if kind == "ball":
        for (y, z) in _ring_pts(q, rball, c[0], c[1]):
            _ball(coll, tag, pn, fig, x, (y, z), 0.004, mat, rho)
        return x
    if kind == "shaft":
        for k in range(q):
            _cyl(coll, tag, pn, fig, (x, c[0] + 0.02 * k, c[1]), (x + env["tb"], c[0] + 0.02 * k, c[1]), 0.012, mat, rho)
        return x
    # прочее (шестерня вне комплекта, прочие тела): кольцо на оси, по одному на штуку
    r0, r1 = _body_radii(name, env)
    for _ in range(q):
        _ann(coll, tag, pn, fig, r0, r1, x, x + 0.01, mat, rho, c)
        x += 0.01
    return x


def _planet_item(coll, M, fig, row, setkey, role, total, s):
    """Мелкая деталь сателлитов комплекта setkey: pin — на каждом сателлите; brg/thr/ball — по total/n на сателлит."""
    S = SETS[setkey]
    n = S["n"]
    R = S["Zs"] * MOD / 2 + S["Zp"] * MOD / 2                 # центр сателлита
    mat, rho = _mat_rho(_kind(row["name"]), M)
    tag = row["name"].replace(",", "").split()[0].lower()
    k = total // n
    for a in range(n):
        ang = 2 * math.pi * a / n
        y, z = R * math.cos(ang), R * math.sin(ang)
        if role == "pin":
            _cyl(coll, tag, row["pn"], fig, (s - 0.02, y, z), (s + 0.04, y, z), 0.008, mat, rho)
        elif role == "brg":
            for j in range(k):
                dx = -0.012 if j == 0 else 0.012
                _ann(coll, tag, row["pn"], fig, 0.011, 0.016, s + dx - 0.004, s + dx + 0.004, mat, rho, (y, z))
        elif role == "thr":
            for j in range(k):
                dx = -0.024 if j == 0 else 0.024
                _ann(coll, tag, row["pn"], fig, 0.011, 0.02, s + dx - 0.001, s + dx + 0.001, mat, rho, (y, z))
        elif role == "ball":
            _ball(coll, tag, row["pn"], fig, s, (y, z), 0.004, mat, rho)


def _set_gears(coll, M, key, s):
    """Солнечная, сателлиты и коронная комплекта key на осевой позиции s. Цилиндры по делительным окружностям."""
    S = SETS[key]
    Rs, Rp, Rr = S["Zs"] * MOD / 2, S["Zp"] * MOD / 2, S["Zr"] * MOD / 2
    mat = M["steel_light"]
    (pn, fig) = S["sun"]
    _ann(coll, "sungear", pn, fig, 0.025, Rs, s, s + 0.03, mat, STEEL)                # солнечная
    (pn, fig) = S["ring"]
    _ann(coll, "ringgear", pn, fig, Rr, Rr + 0.012, s, s + 0.03, mat, STEEL)           # коронная (венец)
    (pn, fig) = S["planet"]
    Rc = Rs + Rp
    for a in range(S["n"]):
        ang = 2 * math.pi * a / S["n"]
        _ann(coll, "planet", pn, fig, 0.008, Rp, s, s + 0.024, mat, STEEL, (Rc * math.cos(ang), Rc * math.sin(ang)))


# ---------------------------------------------------------------- фигуры
def _gear_pns(fig):
    """Номера шестерён комплектов, которые стоят на рисунке fig (их ведёт _set_gears)."""
    out = set()
    for S in SETS.values():
        for (pn, f) in (S["sun"], S["ring"], S["planet"]):
            if f == fig:
                out.add(pn)
    return out


def _figure_stack(coll, M, fig, rows, x):
    """Позиции рисунка fig, кроме шестерён комплектов и мелких деталей сателлитов. Возвращает X конца стопки."""
    gear_pns = _gear_pns(fig)
    for row in rows:
        pn = row["pn"]
        if (fig, pn) in PLANET_ITEMS:
            continue                                     # ведёт _planet_item
        if pn in gear_pns and _kind(row["name"]) == "gear":
            continue                                     # ведёт _set_gears
        x = _auto_row(coll, M, fig, row, x)
    return x


def _planet_rows(coll, M, fig, rows):
    for row in rows:
        for (setkey, role, total) in PLANET_ITEMS.get((fig, row["pn"]), []):
            _planet_item(coll, M, fig, row, setkey, role, total, SETS[setkey]["x_axial"])


def _pto(coll, M, rows):
    """Отбор мощности: корпус и мелочь — в стопке сбоку корпуса; шестерни 108 и 91 зубьев — на параллельных осях."""
    env = ENV[F_PTO]
    c = env["c"]
    x = X_PTO
    gear_rows = []
    for row in rows:
        if _kind(row["name"]) == "gear":
            gear_rows.append(row)
            continue
        x = _auto_row(coll, M, F_PTO, row, x)
    Z = [108, 91]
    dist = (Z[0] + Z[1]) * MOD_PTO / 2                     # межосевое расстояние = сумма делительных радиусов
    ys = [-dist / 2, dist / 2]
    for gr in gear_rows:
        for i in range(gr["q"]):
            k = i % 2                                      # первая шестерня — 108 зубьев, вторая — 91
            r = Z[k] * MOD_PTO / 2
            _ann(coll, "gear", gr["pn"], F_PTO, r - 0.0, r, X_PTO, X_PTO + 0.03, M["steel_light"], STEEL,
                 (ys[k], c[1]))
    return x


def build_tx_gears(coll, M):
    """Строит все фигуры узла tx_gears в коллекцию coll. Возвращает {фигура: (x0, x1)} по X."""
    with open(ROWS_PATH, encoding="utf-8") as f:
        rows = json.load(f)
    ext = {}
    # 1. задняя крышка и насос подпитки — за корпусом; PTO — сбоку
    x = _figure_stack(coll, M, F_PUMP, rows[F_PUMP], X_PUMP)
    ext[F_PUMP] = (X_PUMP, x)
    ext[F_PTO] = (X_PTO, _pto(coll, M, rows[F_PTO]))

    # 2. стопки муфт низкой/4-й и высокой скорости — по порядку от входа, одна за другой по X
    x = X_STACK0
    for fig in (F_C3, F_C2):
        x0 = x
        x = _figure_stack(coll, M, fig, rows[fig], x) + 0.01
        ext[fig] = (x0, x)

    # 3. водила комплектов в порядке трансмиссии: H (вход), 3-я, 1-я/2-я, задний ход; у каждого — своя стопка деталей водила
    for key, fig in (("H", F_P1), ("F3", F_P3), ("F1", F_P2), ("R", F_P4)):
        s = x + 0.005
        SETS[key]["x_axial"] = s
        _set_gears(coll, M, key, s)
        if key == "F1":                                    # 2-й комплект сидит на том же водиле 1/2, за 1-м
            SETS["F2"]["x_axial"] = s + 0.035
            _set_gears(coll, M, "F2", s + 0.035)
        x0 = x
        x = _figure_stack(coll, M, fig, rows[fig], s + 0.04) + 0.01
        _planet_rows(coll, M, fig, rows[fig])
        ext[fig] = (x0, x)
    # муфты 1-й, 2-й и заднего хода: стопка после водил 1/2
    x0 = x
    x = _figure_stack(coll, M, F_C1, rows[F_C1], x) + 0.01
    ext[F_C1] = (x0, x)
    # задняя крышка — в самом конце трансмиссии (за выходным валом), не глубже корпуса без проверки
    ext[F_RB] = (X_RB, _figure_stack(coll, M, F_RB, rows[F_RB], X_RB))
    return ext


def kinematic_ratios():
    """Передаточные отношения вход→выход по числам зубьев (мануал SRU05908-00, стр. 24–41) и уравнениям планетарных рядов.

    Уравнение рядов: w_водило = (Zs·w_солн + Zr·w_кор) / (Zs + Zr). Вход — водило H (w = 1).
    Возвращает {передача: (расчёт, значение мануала)}.
    """
    zs = {k: S["Zs"] for k, S in SETS.items()}
    zr = {k: S["Zr"] for k, S in SETS.items()}

    def carrier(k, w_sun, w_ring):
        return (zs[k] * w_sun + zr[k] * w_ring) / (zs[k] + zr[k])

    w_high = 1.0 + zs["H"] / zr["H"]                      # коронная H при солнечной H, удержанной муфтой высокой
    res = {}
    for name, wint, clutch in (("1", 1.0, "1"), ("2", 1.0, "2"), ("3", w_high, "2"), ("4", 1.0, "3"),
                               ("5", w_high, "3"), ("6", 1.0, "4"), ("7", w_high, "4")):
        if clutch == "1":                                  # коронная F1 удержана
            w_out = carrier("F1", wint, 0.0)
        elif clutch == "2":                                # коронная F2 удержана
            w_out = carrier("F2", wint, 0.0)
        else:
            w_c3 = carrier("F3", wint, 0.0) if clutch == "3" else wint    # муфта 3: коронная F3 удержана; муфта 4: водило F3 = промежуточный вал
            w_out = carrier("F2", wint, w_c3)              # коронная F2 вращается с водилом 3-й
        res[name] = w_out
    # задний ход: низкая скорость; коронная R удержана, солнечная R — от коронной F1, водило R = выход
    for tag, wint in (("R_low", 1.0), ("R_high", w_high)):
        aR = zs["R"] / (zs["R"] + zr["R"])
        w_out = -aR * zs["F1"] * wint / (zr["F1"] - aR * (zs["F1"] + zr["F1"]))
        res[tag] = w_out
    manual = {"1": 4.696, "2": 3.333, "3": 2.475, "4": 1.838, "5": 1.365, "6": 1.000, "7": 0.742,
              "R_low": 5.244, "R_high": 3.894}
    out = {}
    for k, v in res.items():
        ratio = abs(1.0 / v)
        out[k] = (round(ratio, 4), manual[k])
    return out


def _check_teeth():
    """Коронная = солнечная + 2·сателлит (для каждого комплекта)."""
    return [k for k, S in SETS.items() if S["Zs"] + 2 * S["Zp"] != S["Zr"]]


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.path.dirname(__file__), "out")
    os.makedirs(out, exist_ok=True)
    ML.reset()
    M = ML.std_mats()
    coll = ML.collection("tx_gears")
    ext = build_tx_gears(coll, M)
    ML.export_glb(coll, os.path.join(out, "tx_gears.glb"))
    n = len([o for o in coll.objects if o.type == "MESH"])
    print("ОБЪЕКТОВ:", n)
    print("ЗУБЬЯ:", "сходятся" if not _check_teeth() else "расхождение: %s" % _check_teeth())
    for k, (calc, man) in kinematic_ratios().items():
        print("ПЕРЕДАЧА", k, calc, "мануал", man)
    for k, v in ext.items():
        print("ОСЬ", k, round(v[0], 3), round(v[1], 3))
    kin = {
        "module_m": MOD,
        "sets": {k: dict(Zs=S["Zs"], Zp=S["Zp"], Zr=S["Zr"], n=S["n"], x=round(S.get("x_axial", 0.0), 4),
                         sun=S["sun"][0], planet=S["planet"][0], ring=S["ring"][0]) for k, S in SETS.items()},
        "ratios": {k: {"calc": c, "manual": m} for k, (c, m) in kinematic_ratios().items()},
        "clutches": {"high": "F3300-008012 (4 пластины, 5 дисков: удержание солнечной H)",
                     "low": "F3300-008013 (муфта низкой скорости L: водило H ↔ коронная H)",
                     "4": "F3300-008013 (барабан 4-й: промежуточный вал ↔ водило 3-й)",
                     "3": "F3300-008011/008013 (коронная 3-й удержана) — отнесение ОЦЕНКА",
                     "2": "F3300-008011 (коронная 2-й удержана)",
                     "1": "F3300-008011 (коронная 1-й удержана)",
                     "R": "F3300-008011 (коронная заднего хода удержана)"},
    }
    with open(os.path.join(out, "tx_gears.kinematics.json"), "w", encoding="utf-8") as f:
        json.dump(kin, f, ensure_ascii=False, indent=1)
