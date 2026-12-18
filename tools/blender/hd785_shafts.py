"""Карданные валы HD785-7 (ведущие валы силовой передачи) — каталог LinkOne F3210-001001 «Front Drive Shaft» (рисунок 248)
и F3240-001001 «Rear Drive Shaft» (рисунок 249). Отдельный запуск: python tools/blender/hd785_shafts.py -- <папка_вывода>.

Состав по каталогу (сверка check_node.py по узлу shafts.json):
  F3210 — «Yoke» 561-20-71200 ×1 (трубка с вилками на обоих концах, поз. 1); «Spider» 561-20-71100 ×2 (крестовина: тело
    модели — с номером строки, в сверке не сходится, см. узел); ниппели 426-20-14540 ×4 (поз. 3); болты 562-20-31801 ×8
    (поз. 4, крепление крестовин); болты 01010-62085 ×8 (поз. 5, фланцы).
  F3240 — крестовины «Spider Assembly» 42C-20-12621 ×2 (тело — с номером строки, в сверке не сходится); ниппели 56B-20-15940 ×4
    (поз. 2); скользящая вилка «Yoke Assembly» ×1 (без номера: трубка и шлицевой стакан, в сверке не сходится); клапан
    42C-20-12680 ×1 (поз. 4); ниппели 426-20-21540 ×2 (поз. 5); уплотнение 42C-20-12670 ×1 (поз. 6); винты 42C-20-12690 ×8
    (поз. 7); болты 01050-61895 ×4 (поз. 8).
  «Shaft» 561-20-71000 и «Propeller Shaft» 561-20-72003 — заголовки сборок: отдельного тела у них нет, в модель не входят.

Не моделируются здесь (другие системы):
  сцепки-фланцы на выходе двигателя, на входе КПП, на выходе КПП и на входе заднего моста (позиции других рисунков: например,
  561-13-79862 из F3300-008002, 561-22-71231 из F3500-011002);
  крепления КПП F3300-008006 (1/3) и 008009 (2/3) — трубки, фланцы и клапан картера КПП: положение относительно картера НЕТ ДАННЫХ;
  F3300-008026 (3/3) — опоры КПП на раму (траверса, пальцы, подушки): положение опор на раме и на КПП НЕТ ДАННЫХ.

Геометрия (система Godot: x — левый борт, y — вверх, z — вперёд; ось карданов — ось коленвала двигателя):
  y = 1,70 м — ось коленвала и переднего вала: game/scripts/sim/haul_truck.gd, двигатель origin (0; 1,7; 0,95), ось модели X → −z;
  задняя грань маховичного картера z = 0,17 м: двигатель по z 0,17…1,85; hd785_housing — фланец картера x = 0,61 → z = 0,34,
  картер маховика заканчивается около x ≈ 0,78 → z = 0,17;
  вход КПП z = −0,19 м: муфта входного вала 561-13-79862 (hd785_transmission.py, X 1,14 → z = 0,95 − X);
  выход КПП z = −0,75 м: задняя плоскость корпуса КПП (hd785_transmission.py, X_CASE_B = 1,70); ось КПП = ось коленвала (y 1,70);
  схема силовой передачи (мануал стр. 88–89): двигатель → выходной вал → передний вал → гидротрансформатор и КПП → задний вал;
  задний мост: ось y = 1,345 м, z = −2,10 (задание). Пинионный фланец в этом модуле — z = −2,05 м (ОЦЕНКА по старому картеру
  hd785_axle.py). Текущий мост (hd785_rear_axle.py, перенос в (0; 1,345; −2,10)): передний торец носика картера на оси моста —
  z = −1,48 м (носик z 0,40…0,62 от центра моста); вал на 0,57 м длиннее носика (см. проникновения, п. 1).
  Длина переднего вала 0,36 м (между торцами z 0,17…−0,19), заднего 1,30 м (между z −0,75…−2,05).

Размеры без источника — ОЦЕНКА: диаметры трубок (Ø200 переднего, Ø260 заднего), вилки, крестовины (куб 70 мм, цапфы Ø25 мм,
размах 165 мм), ниппели, болты (окружности Ø250 и Ø250 мм), шлицевой стакан, клапан, уплотнение.

Массы: вес каждой детали — объём × 7850 кг/м³ (сталь) или × 1150 кг/м³ (уплотнение, резина). Масса в сборе по мануалу SRU05950-00:
передний ведущий вал 45 кг (стр. 1702, снятие с сцепками), задний ведущий вал в сборе 220 кг (стр. 1700). Внутренние радиусы
трубок подобраны под эти массы (4 прохода в build_shafts). Ограждение вала 35 кг (стр. 1700) — отдельная позиция, не в этом узле.
При длине 1,05 м масса 220 кг даёт толстую стенку — признак того, что реальный вал длиннее; длина НЕТ ДАННЫХ.

Проверка пересечений (2026-12-14; текущие модули: рама hd785_frame.build_frame, мост hd785_rear_axle, задняя подвеска,
опоры двигателя, двигатель, маховик, КПП; критерий — центр треугольника вала внутри соседа дальше 2 мм, касание не считается).
Прежние 63 пары (поперечина рамы z = −0,9 старого шасси hd785.py, GLB от 18:45) сняты: в текущей раме такой поперечины нет,
пересечений вала с рамой нет. Проникновения, которые остаются:
  1. Задний мост: вал доходит до z = −2,05 и входит в банджо картера на ~14 мм (14 треугольников, картер F3500-011016A).
     Пинионный фланец по текущему мосту — на носике картера, z = −1,48 м. Перенос торца на −1,48 даёт длину заднего вала 0,73 м;
     при Ø260 (ОЦЕНКА) сплошной вал весит 213 кг против 220 кг по мануалу (проба build_shafts). Решение — диаметр или масса вала
     (НЕТ ДАННЫХ), здесь не меняется.
  2. Гидротрансформатор и вход КПП (hd785_transmission.py: картер гидротрансформатора 008003, входной вал 008002, диск блокировки
     195-15-32710): передний вал от торца маховика (z 0,17) до муфты входа (z −0,19) проходит через них, глубина до 0,04 м
     (паспорт пересечения по замеру 22:37). Места между маховичным картером и гидротрансформатором нет. Решение — за владельцами
     двигателя и КПП (где стоит передний вал или как выглядит муфта входа).
  Прочие пары — мелкие (≤ 0,03 м): детали КПП на торце входного вала, уплотнения и болты гидротрансформатора.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
from mlib import *  # noqa: F401,F403,E402
import mlib as ML  # noqa: E402

FIG_F, FIG_R = "F3210-001001", "F3240-001001"
RHO_ST, RHO_RB = 7850.0, 1150.0
MASS_F, MASS_R = 45.0, 220.0           # кг в сборе: мануал SRU05950-00 стр. 1702 (передний), стр. 1700 (задний)

# ---- передний вал (F3210) ----
# Интерфейсы по модулю КПП (hd785_transmission.py, версия 1): ось КПП — ось коленвала (Y = 0 в модуле двигателя, машина y = 1,70),
# модуль X → машина z = 0,95 − X (game/scripts/sim/haul_truck.gd).
Y_D = 1.70                             # ось коленвала = ось переднего вала = ось КПП
# 18.12.2026: двигатель сдвинут вперёд, ось коленвала z 3,11 (hd785_mounts.ENG_O; было 0,95): z = 3,11 − X модуля двигателя. Картер маховика кончается на X 0,80
# (было 0,77), поэтому КПП и гидротрансформатор сдвинуты на +0,03 м (так, что насос ГТ X 0,802 не заходит в маховик X 0,79) — add_power в сцене показа
import hd785_output_damper as _HDM  # noqa: E402
# 18.12.2026: передний вал начинается от выходного фланца демпфера B0000-015002 (hd785_damper.X_OUT = 1,122 в модуле двигателя),
# а не от картера маховика (X 0,80): демпфера раньше не было (сверка по CAD GEN00119 стр. 19 и разрезу 9JY03180)
Z_E = 3.11 - _HDM.X_OUT                       # торец выходного фланца вала 12 демпфера (z 1,988)
import hd785_transmission as _HT  # noqa: E402
# 18.12.2026, версия 2 КПП: узел ГТР+КПП стоит по схеме 9JY03181 (docs/measure/tc_transmission_unit.md, т.2) — передний торец
# соединительной муфты 561-13-79862 и задний торец фланца выхода КПП берутся из модуля КПП (_HT.unit_point).
Z_KI = _HT.unit_point(_HT.U_IN)[1]           # передний торец муфты входа ГТР (y = 1,70 = Y_D по построению)
R_TUBE_F = 0.10                        # наружный радиус трубки (ОЦЕНКА, Ø200)
RIN_F0 = 0.0738                        # стартовый внутренний радиус (подбирается под 45 кг)
ZA_F = Z_E - 0.05                      # центр крестовины у двигателя
ZB_F = Z_KI + 0.05                     # центр крестовины у КПП

# ---- задний вал (F3240): ось от выхода КПП до пинионного фланца моста ----
Z_KO = _HT.unit_point(_HT.U_OUT)[1]          # задний торец фланца выхода КПП (узел наклонён на 5°)
Y_KO = _HT.unit_point(_HT.U_OUT)[0]
Z_PIN = -1.255                         # пинионный фланец: ОЦЕНКА по старому картеру (hd785_axle.py); носик текущего моста hd785_rear_axle.py — z −1,48 (докстринг, п. 1)
Y_PIN = 1.345                          # ось заднего моста (задание)
L_R = Z_KO - Z_PIN                     # длина заднего вала 1,30 м
R_TUBE_R = 0.13                        # наружный радиус трубки (ОЦЕНКА, Ø260)
RIN_R0 = 0.0744                        # стартовый внутренний радиус (подбирается под 220 кг)

# ---- общие размеры крестовины, вилки и крепежа (ОЦЕНКА) ----
SP_H = 0.035                           # половина куба крестовины (куб 70 мм)
ARM_R, ARM_L = 0.0125, 0.165           # цапфы Ø25, размах 165 мм
BOSS_R = 0.11                          # втулка вилки переднего вала
FIT_R, FIT_L = 0.006, 0.02             # ниппель
BOLT_R, BOLT_H = 0.0085, 0.010         # головка болта (шестигранник)
RING_F = 0.095                         # окружность фланцевых болтов переднего вала (18.12.2026: 0,125 → 0,095 — внутри фланца муфты ГТР R 0,115, рис. 9JB03517)
RING_R = 0.125                         # окружность фланцевых болтов заднего вала
CAP_D = 0.065                          # окружность крепежа крестовин (диагонали)


def _vol(o, rho):
    """Масса по объёму меша (сумма по граням от начала координат; знак не важен)."""
    me = o.data
    Mx = o.matrix_world
    V = [Mx @ v.co for v in me.vertices]
    vol = 0.0
    for p in me.polygons:
        idx = list(p.vertices)
        a = V[idx[0]]
        for k in range(1, len(idx) - 1):
            vol += a.dot(V[idx[k]].cross(V[idx[k + 1]])) / 6.0
    return abs(vol) * rho


def _mark(o, tag, pn, fig, rho):
    """Имя «метка@номер@рисунок» и масса (объём × плотность) в ведомость."""
    o.name = "%s@%s@%s" % (tag, pn, fig)
    o["mass"] = float(_vol(o, rho))
    return o


def _frame(d):
    up = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    u = d.cross(up).normalized()
    v = d.cross(u).normalized()
    return u, v


def _ring_tube(coll, name, p0, p1, r_out, r_in, mat, seg=40):
    """Полая трубка от p0 до p1 (Godot): наружная и внутренняя поверхности и торцевые кольца.
    Произвольное направление; r_in = 0 — сплошной стержень."""
    p0, p1 = Vector(p0), Vector(p1)
    u, v = _frame(p1 - p0)
    bm = bmesh.new()

    def ring(p, r):
        pts = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            q = p + (u * math.cos(a) + v * math.sin(a)) * r
            pts.append(bm.verts.new(B(q.x, q.y, q.z)))
        return pts

    Ao0, Ao1 = ring(p0, r_out), ring(p1, r_out)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((Ao0[i], Ao0[j], Ao1[j], Ao1[i]))
    if r_in > 0:
        Ai0, Ai1 = ring(p0, r_in), ring(p1, r_in)
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((Ai0[i], Ai1[i], Ai1[j], Ai0[j]))
            bm.faces.new((Ao0[i], Ao0[j], Ai0[j], Ai0[i]))
            bm.faces.new((Ao1[i], Ai1[i], Ai1[j], Ao1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = ML._mesh_obj(name, bm)
    return ML._finish(obj, coll, mat, 0.0, smooth_angle=30)


def _spider_body(coll, M, zc, yc):
    """Тело крестовины: центральный куб и две цапфы (оси x и y) — одна деталь."""
    parts = [box(coll, "spider_core", (2 * SP_H, 2 * SP_H, 2 * SP_H), (0.0, yc, zc), M["steel"], bevel=0.004)]
    parts.append(cyl(coll, "spider_x", ARM_R, ARM_L, (0.0, yc, zc), M["steel"], axis='x', seg=16, bevel=0.0))
    parts.append(cyl(coll, "spider_y", ARM_R, ARM_L, (0.0, yc, zc), M["steel"], axis='y', seg=16, bevel=0.0))
    return join(coll, "spider", parts)


def _cap_bolts(coll, M, pn, fig, yc, z_head):
    """4 болта крепления крестовины на диагоналях; головки у z_head (со стороны, свободной от вилки)."""
    out = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, y = CAP_D * math.cos(a) * 0.7071, CAP_D * math.sin(a) * 0.7071
        b = cyl(coll, "bolt_cap", BOLT_R, BOLT_H, (x, yc + y, z_head), M["steel"], axis='z', seg=6, bevel=0.0)
        out.append(_mark(b, "bolt_cap", pn, fig, RHO_ST))
    return out


def _front(coll, M, rin):
    """Передний вал F3210: вилка-трубка (561-20-71200), крестовины ×2, ниппели ×4, болты 562-20-31801 ×8, 01010-62085 ×8."""
    objs = []
    za, zb = ZA_F, ZB_F
    z_t0, z_t1 = za - SP_H, zb + SP_H        # трубка от вилки у двигателя до вилки у КПП (ОЦЕНКА)
    parts = [_ring_tube(coll, "yoke_tube", (0.0, Y_D, z_t0), (0.0, Y_D, z_t1), R_TUBE_F, rin, M["steel"])]
    for zc_boss in (z_t0 - 0.01, z_t1 + 0.01):   # втулки вилок на концах трубки (толщина 20 мм, внутрь трубки)
        parts.append(cyl(coll, "yoke_boss", BOSS_R, 0.02, (0.0, Y_D, zc_boss), M["steel"], axis='z', seg=32, bevel=0.0))
        for xs in (-1, 1):                       # ушки вилки: внутренняя грань касается конца цапфы (посадка без пересечения)
            parts.append(box(coll, "yoke_ear", (0.03, 0.14, 0.02), (xs * (ARM_L / 2 + 0.015), Y_D, zc_boss), M["steel"], bevel=0.002))
    objs.append(_mark(join(coll, "Yoke", parts), "Yoke", "561-20-71200", FIG_F, RHO_ST))
    # крестовины: тело — объект с номером строки «Spider» (не лист каталога, в сверке отмечается)
    for zc in (za, zb):
        objs.append(_mark(_spider_body(coll, M, zc, Y_D), "spider", "561-20-71100", FIG_F, RHO_ST))
    # ниппели: по 2 на крестовину, на концах цапф по y
    for zc in (za, zb):
        for ys in (-1, 1):
            f = cyl(coll, "fitting", FIT_R, FIT_L, (0.0, Y_D + ys * (ARM_L / 2 + FIT_L / 2), zc), M["steel"], axis='y', seg=10, bevel=0.0)
            objs.append(_mark(f, "fitting", "426-20-14540", FIG_F, RHO_ST))
    # болты крепления крестовин ×8: у двигателя — головки к +z (вилка у трубки внизу), у КПП — к −z (вилка сверху)
    for zc, sgn in ((za, +1), (zb, -1)):
        objs += _cap_bolts(coll, M, "562-20-31801", FIG_F, Y_D, zc + sgn * (SP_H + BOLT_H / 2))
    # фланцевые болты ×8 (по 4 на фланец): у двигателя (z 0,17) и у КПП (z −0,30)
    for zface, zh in ((Z_E, Z_E - BOLT_H / 2), (Z_KI, Z_KI + BOLT_H / 2)):
        for k in range(4):
            a = math.radians(90 * k)
            b = cyl(coll, "bolt_flange", BOLT_R, BOLT_H, (RING_F * math.cos(a), Y_D + RING_F * math.sin(a), zh),
                    M["steel"], axis='z', seg=6, bevel=0.0)
            objs.append(_mark(b, "bolt_flange", "01010-62085", FIG_F, RHO_ST))
    return objs


def _rp(s):
    """Точка оси заднего вала на расстоянии s от выхода КПП (Godot)."""
    return Vector((0.0, Y_KO + (Y_PIN - Y_KO) * s / L_R, Z_KO - s))


def _rear(coll, M, rin):
    """Задний вал F3240: скользящая вилка (стакан и трубка, без номера), крестовины ×2, ниппели ×4, клапан, ниппели стакана ×2,
    уплотнение, винты ×8, болты фланцев ×4."""
    objs = []
    # центры крестовин: вплотную к соединительным фланцам (крышки крестовины со шпонкой — на торце фланца, SRU05950 стр. 1699–1700;
    # 18.12.2026: было 0,05 и L − 0,06 — крестовина у моста висела в 35 мм от муфты 561-22-71231)
    s_a, s_b = SP_H, L_R - SP_H
    s_sl0, s_sl1 = 2 * SP_H, 0.20              # шлицевой стакан — от крестовины
    s_t0, s_t1 = 0.20, L_R - 2 * SP_H - 0.035  # основная трубка; вилка-втулка у моста — вплотную к крестовине
    s_bo0, s_bo1 = s_t1, s_t1 + 0.035          # вилка-втулка у моста
    parts = [
        _ring_tube(coll, "slide_sleeve", _rp(s_sl0), _rp(s_sl1), 0.08, 0.065, M["steel"]),
        _ring_tube(coll, "shaft_tube", _rp(s_t0), _rp(s_t1), R_TUBE_R, rin, M["steel"]),
    ]
    cb = _rp((s_bo0 + s_bo1) / 2)
    parts.append(cyl(coll, "fork_boss", 0.12, s_bo1 - s_bo0, (0.0, cb.y, cb.z), M["steel"], axis='z', seg=32, bevel=0.0))
    for xs in (-1, 1):
        parts.append(box(coll, "fork_ear", (0.03, 0.12, 0.025), (xs * 0.095, cb.y, cb.z), M["steel"], bevel=0.002))
    objs.append(_mark(join(coll, "Yoke Assembly", parts), "Yoke Assembly", "(без номера) Yoke Assembly", FIG_R, RHO_ST))
    # крестовины: тело — с номером строки «Spider Assembly» 42C-20-12621 (в сверке не сходится, см. узел)
    for s in (s_a, s_b):
        c = _rp(s)
        objs.append(_mark(_spider_body(coll, M, c.z, c.y), "spider", "42C-20-12621", FIG_R, RHO_ST))
    # ниппели крестовин ×4: по 2 на крестовину
    for s in (s_a, s_b):
        c = _rp(s)
        for ys in (-1, 1):
            f = cyl(coll, "fitting_spider", FIT_R, FIT_L, (0.0, c.y + ys * (ARM_L / 2 + FIT_L / 2), c.z), M["steel"], axis='y', seg=10, bevel=0.0)
            objs.append(_mark(f, "fitting_spider", "56B-20-15940", FIG_R, RHO_ST))
    # винты крепления крестовин ×8: у КПП — головки к +z, у моста — к −z (от стакана и вилки)
    for s, sgn in ((s_a, +1), (s_b, -1)):
        c = _rp(s)
        objs += _cap_bolts(coll, M, "42C-20-12690", FIG_R, c.y, c.z + sgn * (SP_H + BOLT_H / 2))
    # клапан на стакане и два ниппели стакана
    c = _rp(0.14)
    v = cyl(coll, "valve", 0.012, 0.03, (0.0, c.y + 0.08 + 0.015, c.z), M["steel"], axis='y', seg=12, bevel=0.0)
    objs.append(_mark(v, "valve", "42C-20-12680", FIG_R, RHO_ST))
    c = _rp(0.12)
    for xs in (-1, 1):
        f = cyl(coll, "fitting_slide", FIT_R, FIT_L, (xs * (0.08 + FIT_L / 2), c.y, c.z), M["steel"], axis='x', seg=10, bevel=0.0)
        objs.append(_mark(f, "fitting_slide", "426-20-21540", FIG_R, RHO_ST))
    # уплотнение стакана: кольцо на стакане у крестовины КПП
    seal = _ring_tube(coll, "seal", _rp(0.085), _rp(0.091), 0.088, 0.080, M["rubber"], seg=40)
    objs.append(_mark(seal, "seal", "42C-20-12670", FIG_R, RHO_RB))
    # болты фланцев ×4: по 2 на каждый конец, головки на торцах (выход КПП и пинион моста)
    for s, face, zh in ((0.0, Z_KO, Z_KO - BOLT_H / 2), (L_R, Z_PIN, Z_PIN + BOLT_H / 2)):
        c = _rp(s)
        for xs in (-1, 1):
            b = cyl(coll, "bolt_flange_r", BOLT_R, BOLT_H, (xs * RING_R, c.y, zh), M["steel"], axis='z', seg=6, bevel=0.0)
            objs.append(_mark(b, "bolt_flange_r", "01050-61895", FIG_R, RHO_ST))
    return objs


def _clear(coll):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def _rin_update(rin, R, L, dm):
    """Новый внутренний радиус трубки: масса меняется на −dm (dm > 0 — масса выше цели)."""
    A = math.pi * (R * R - rin * rin)
    A_new = A - dm / (RHO_ST * L)
    return math.sqrt(max(R * R - A_new / math.pi, 1e-6))


def build_shafts(coll, M, verbose=False):
    """Строит оба вала в коллекции coll. Внутренние радиусы трубок подбираются под массы мануала (до 4 проходов)."""
    L_tube_f = (ZA_F - SP_H) - (ZB_F + SP_H)
    L_tube_r = (_rp(L_R - 0.13) - _rp(0.20)).length
    rin_f, rin_r = RIN_F0, RIN_R0
    res = None
    for it in range(4):
        _clear(coll)
        fo = _front(coll, M, rin_f)
        ro = _rear(coll, M, rin_r)
        mf = sum(o["mass"] for o in fo)
        mr = sum(o["mass"] for o in ro)
        if verbose:
            print("ПРОХОД %d: F3210 %.2f кг (цель %.1f), F3240 %.2f кг (цель %.1f), rin_f %.4f, rin_r %.4f"
                  % (it, mf, MASS_F, mr, MASS_R, rin_f, rin_r))
        res = {"front": fo, "rear": ro, "mass_front": mf, "mass_rear": mr, "rin_f": rin_f, "rin_r": rin_r}
        if abs(mf - MASS_F) < 0.02 and abs(mr - MASS_R) < 0.05:
            break
        rin_f = _rin_update(rin_f, R_TUBE_F, L_tube_f, mf - MASS_F)
        rin_r = _rin_update(rin_r, R_TUBE_R, L_tube_r, mr - MASS_R)
    return res


if __name__ == "__main__":
    OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/hd785_shafts'
    os.makedirs(OUT, exist_ok=True)
    reset()
    M = std_mats()
    C = collection("shafts")
    res = build_shafts(C, M, verbose=True)
    n = len([o for o in C.objects if o.type == 'MESH'])
    print("ОБЪЕКТОВ", n, "масса F3210 %.2f кг, F3240 %.2f кг" % (res["mass_front"], res["mass_rear"]))
    export_glb(C, os.path.join(OUT, "shafts.glb"))
    print("SHAFTS EXPORT OK", OUT)
