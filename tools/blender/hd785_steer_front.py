"""Рулевая трапеция и опоры передней подвески HD785-7 — каталог LinkOne:
  J3630-009001 «Steering Linkage (Lever and Rod)»: центральный рычаг 561-40-81210 (втулки 561-40-41130 ×2, пыльники
      07145-00060 ×2, пальцы 561-40-61531 ×2, втулки 561-40-61330 ×4, пыльники 561-40-61631 ×4), две тяги в сборе
      561-84-83550 (тяга 561-40-81410, втулки 07137-05008 ×2, кольца 07000-53050 ×4, стопорные кольца 04071-00110 ×4);
  J3630-009002 «Steering Linkage (Mounting)»: пальцы стоек A 561-40-81540 ×2 (Ø80) с распорками 561-52-61150 ×4,
      пальцы А-рычагов B 561-40-61560 ×2 (вдоль машины) и C 561-40-61550 ×2 (по диагонали 45°), Ø60, с распорками 566-52-41950 ×8, палец центрального
      рычага D 561-40-61522 (Ø60), плита 561-40-41140, стопорное кольцо 04064-05520, пальцы гидроцилиндров поворота
      561-40-61570 ×2 (Ø50) с пыльниками 561-40-61631 ×4; каждый палец застопорен болтом 01010-81425 с шайбой
      569-40-61710 (9 комплектов).
Схема — мануал SRU05910-00 (стр. 159–161 PDF): стойка с А-образным рычагом, трапеция позади оси колёс; диаметры
пальцев — таблица мануала (поз. 5–17). Узловые точки берутся из hd785_susp_front.joints().

ОЦЕНКА (в источниках размеров нет, замер по чертежу мануала ± 20…30 мм либо принято конструктивно): положение опор
B, C, D и пальцев гидроцилиндров; длины пальцев, толщины распорок и пыльников; форма центрального рычага и тяг.
НЕТ ДАННЫХ (детали сварной рамы, отдельного номера нет; построены как опоры, чтобы пальцы не висели): стойка и щёки
верхней опоры A, щёки опор B и C под лонжероном; коробка рычага трапеции под поддоном двигателя (build_steer_cross,
по рис. 515 деталь D): три отверстия в ряд — пальцы днищ цилиндров x ±0,25 и палец рычага D, на языках плит у заднего края
коробки 0,82 × 0,385 × 0,28 м (окна в торцах, ушки, пазы); пальцы цилиндров ∥ шкворню (7,1°), y 1,0606; втулки рамы
J3100-118001 561-40-41120 ×2 и 561-40-61330 ×4.
Гидроцилиндры поворота (каталог H3410-036001/003) строит hd785_steer_cyl.py, вызывается из build_steer(). Было: без цилиндров.
Упрощения: флажок пальца — круглая головка, стопорный болт стоит рядом с головкой на щеке; наружная проушина тяги
наклонена вместе с пальцем рычага (6,4°), сама тяга прямая.
Координаты — машинные (x вбок, y вверх, z вперёд), масса — объём × плотность.
"""
import sys, os, math
import bpy
import bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_susp_front as HSF  # noqa: E402
from hd785_susp_front import _ring, _rev, _mk, _torus, _fasten, _hole, _union, RUBBER  # noqa: E402

from mlib import _mesh_obj, _finish  # noqa: E402
HW = HSF.HW
FZ = HSF.FZ
RAIL_XO = 0.89                     # наружная грань лонжерона (hd785_frame.XO)
RAIL_XI = 0.67                     # внутренняя грань лонжерона (hd785_frame.XI)
RAIL_BOT = 1.35                    # низ лонжерона в зоне моста (hd785_frame.RAILS, участок z 2,20…3,95)
def rail_bot(z):
    """Низ лонжерона у переднего моста (hd785_frame.PORTAL): 1,35 до z 3,143, дальше наклонно вниз к бамперу."""
    return RAIL_BOT if z <= 3.143 else RAIL_BOT + (1.251 - RAIL_BOT) * (z - 3.143) / (4.258 - 3.143)


Z_D = 2.65                         # ось центрального рычага (палец D) — ОЦЕНКА по виду сверху: на оси машины, позади оси колёс
X_TIE_IN = 0.19                    # пальцы тяг на центральном рычаге, x = ±0,19 — по схеме мануала 9JY03190 (±0,20, точность ±15 %), ОЦЕНКА
Z_EYE_DZ = 0.10                    # проушины тяг на рычаге позади проушины кулака (схема 9JY03190: тяга наклонена на ≈ 4°)
TOWER_T = 0.08                     # толщина стойки опоры A — ОЦЕНКА
# Крепление на раме — рис. 515 (J3630-009002, деталь D) и состав рамы J3100-118001: втулки рамы 561-40-41120 ×2 (палец рычага 4)
# и 561-40-61330 ×4 (пальцы днищ цилиндров 3, по 2 на палец). Размеры — docs/measure/steering_linkage_J3630.md, раздел «Коробка рычага».
# По детали D: сварная коробка поперёк машины под поддоном двигателя, у заднего края — «языки» верхней и нижней плит с тремя
# отверстиями В ОДИН РЯД (палец 3 — днище левого цилиндра, палец 4 — ступица рычага, палец 3 — днище правого); проушина цилиндра,
# ступица рычага и проушина второго цилиндра стоят между плитами почти вплотную. Палец 4 — снизу (флажок, болт 7), сверху шайба-плита
# 10 и стопорное кольцо 9; пальцы 3 — сверху (флажок, болт 7). На торцах коробки — окна с отбортовкой и ушки, на передней стенке — пазы.
# Было (18.12.2026, IMG_2433): пальцы цилиндров на ±0,47 у концов плоской коробки 1,24 × 0,22 м во всю ширину между лонжеронами.
CYL_PIN = (0.25, Z_D)              # пальцы днищ цилиндров (x, z): ±0,25 в ряд с пальцем D — рис. 515, главный вид (таблица) — ОЦЕНКА ±0,04
_JC = HSF.joints('L')['CYL']
CYL_Y = _JC[1] + math.tan(HSF.INCL) * (CYL_PIN[0] - _JC[0])   # 1,0606: палец днища — в плоскости качания рычага кулака (⊥ шкворню)
XB, ZR, ZF = 0.41, 2.745, 3.13     # коробка: x ±0,41, задняя стенка z 2,745, передняя 3,13 — таблица, ОЦЕНКА
BOX_B = (0.880, 0.905)             # нижняя плита (y) — ОЦЕНКА
BOX_T = (1.135, 1.160)             # верхняя плита: низ над гильзой цилиндра (1,131 у края языка), верх ниже поддона (1,185) на 25 мм
T_WALL = 0.020                     # стенки коробки — ОЦЕНКА
NO_PN = 'НЕТ ДАННЫХ (%s ОЦЕНКА)'
YA0, YA1 = HSF.Y_TOP - 0.065, HSF.Y_TOP + 0.14   # щёки опоры A по высоте (вокруг пальца A)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def _prism_xy(coll, pts_xy, z0, z1, mat):
    """Призма: контур (x, y) в плоскости машины, выдавленный по z от z0 до z1 (Godot)."""
    bm = bmesh.new()
    L0 = [bm.verts.new(B(x, y, z0)) for x, y in pts_xy]
    L1 = [bm.verts.new(B(x, y, z1)) for x, y in pts_xy]
    bm.faces.new(L0); bm.faces.new(L1[::-1]); n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((L0[j], L0[i], L1[i], L1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return _finish(_mesh_obj('tmp', bm), coll, mat, 0.0, 2, smooth_angle=30.0)


def _hole_s(coll, mat, target, C, A, r, t0, t1, seg=32):
    """Как _hole, но точное булево с use_self: сетки из поля расстояний (marching cubes) обычным EXACT режутся
    с незамкнутыми рёбрами (рычаг: 12 рёбер, втулки «пересекали» его на 350 см³)."""
    c = _rev(coll, 'tmp_cut', [(0, t0), (r, t0), (r, t1), (0, t1)], C, A, mat, seg)
    m = target.modifiers.new("cut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'; m.use_self = True
    bpy.context.view_layer.objects.active = target; target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name); target.select_set(False)
    bpy.data.objects.remove(c, do_unlink=True)


def _lock(coll, M, base, A):
    """Стопорный болт пальца 01010-81425 (M14×25) с шайбой 569-40-61710."""
    _fasten(coll, M, '01010-81425', '569-40-61710', base, A)


def kp_axis(sx):
    """Ось шкворня стороны sx (машинные координаты): наклон INCL, верх — внутрь. Пальцы обоих концов цилиндра поворота
    параллельны ей: цилиндр работает в плоскости качания рычага кулака (плоский механизм)."""
    return Vector((-sx * math.sin(HSF.INCL), math.cos(HSF.INCL), 0.0))


def _tilt_about(objs, Pc, sx):
    """Повернуть детали, построенные с вертикальной осью через Pc (машинные), так, чтобы ось стала kp_axis(sx)."""
    from mathutils import Matrix
    q = Vector(B(0.0, 1.0, 0.0)).rotation_difference(Vector(B(*kp_axis(sx))))
    Pb = Vector(B(*Pc))
    Rm = Matrix.Translation(Pb) @ q.to_matrix().to_4x4() @ Matrix.Translation(-Pb)
    for o in objs:
        o.matrix_world = Rm @ o.matrix_world


def build_mount_plates(coll, M):
    """Опоры на раме и пальцы — рисунок J3630-009002 (точки A, B, C, D)."""
    import hd785_sdf as SD
    ST, RB = M["steel"], M["rubber"]
    HW._fig('J3630-009002')
    yT = HSF.joints('L')['TIE'][1]
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
        # --- A: верхняя опора стойки. Стойка-плита на наружной стенке лонжерона и две щёки с пальцем Ø80 вдоль машины
        x0, x1 = sorted((sx * (RAIL_XO + 0.0002), sx * (RAIL_XO + TOWER_T)))   # 0,2 мм от стенки: совпадающие грани с полой рамой дают ложный объём в булевой проверке
        _mk(box(coll, "tmp", (x1 - x0, YA1 - RAIL_BOT, 0.30), ((x0 + x1) / 2, (YA1 + RAIL_BOT) / 2, FZ), ST, bevel=0.0),
            "mount_plate", NO_PN % 'стойка опоры A')
        A = Vector(J['A'])
        xa, xb = sorted((sx * (RAIL_XO + TOWER_T), sx * (HSF.X_TOP + 0.10)))
        for sg in (1, -1):
            # ухо по рис. J3630-009002 (вид A): от стойки к пальцу, конец — дуга вокруг оси пальца (R 0,105), у стойки выше (0,14 вверх / 0,13 вниз)
            xs = sx * (RAIL_XO + TOWER_T)
            arc = [(A.x + sx * 0.105 * math.sin(math.radians(t)), A.y + 0.105 * math.cos(math.radians(t))) for t in range(0, 181, 10)]
            prof = [(xs, A.y + 0.14), (A.x, A.y + 0.105)] + arc[1:-1] + [(A.x, A.y - 0.105), (xs, A.y - 0.13)]
            zc = FZ + sg * 0.10
            lug = _prism_xy(coll, prof, zc - 0.02, zc + 0.02, ST)
            _hole(coll, ST, lug, A, Z, 0.04, -0.3, 0.3, 40)
            _mk(lug, "mount_lug", NO_PN % 'щека опоры A')
            t0, t1 = sorted((sg * 0.06, sg * 0.08))
            _ring(coll, ST, 'spacer', '561-52-61150', A, Z, 0.06, 0.04, t0, t1, seg=40)
        # палец r 0,0397: зазор 0,3 мм во втулке штока 561-50-62310 (внутр. r 0,040; сетки развёрнуты друг к другу)
        _mk(_rev(coll, 'pin_A', [(0, -0.12), (0.0397, -0.12), (0.0397, 0.12), (0.055, 0.12), (0.055, 0.13), (0, 0.13)],
                 A, Z, ST, 40), 'pin_A', '561-40-81540')
        _lock(coll, M, (A.x, A.y + 0.055 + 0.0145, FZ + 0.12), (0, 0, 1))
        # --- B, C: опоры А-рычага под лонжероном: две щёки, палец Ø60 вдоль машины, распорки по обе стороны втулки
        for key, pn, hd, AJ in (('B', '561-40-61560', 1, Z), ('C', '561-40-61550', -1, HSF.axis_C(side))):
            Cj = Vector(J[key])
            W = Vector((AJ.z, 0.0, -AJ.x))                      # вдоль щеки (поперёк оси пальца), в плане
            Hh = rail_bot(Cj.z) - Cj.y                          # до нижней полки лонжерона на этой станции
            # верх щеки — по наклонной нижней полке лонжерона на каждом конце (у опоры C щека стоит наискось: раньше один конец врезался на 7 мм)
            # IMG_2467 (18.12.2026): щека была ±0,11 — заподлицо со стенками лонжерона (0,22 м), стык встык без шва.
            # Стало по рис. 515 (вид B): ухо R 0,075 вокруг пальца, прямые бока, у лонжерона вогнутые галтели R 0,025 до ±0,10 —
            # на 10 мм внутрь от каждой стенки; кромки — фаска 4 мм; по периметру стыка угловой шов катетом 8 мм (ОЦЕНКА)
            RL, RF = 0.075, 0.025
            top = lambda u, off: rail_bot(Cj.z + u * W.z + off * AJ.z) - Cj.y - (0.0002 if abs(AJ.x) > 1e-6 else 0.0)
            # у опоры C щека стоит наискось (45°): по длине она шире лонжерона — концы верха выходили за стенки на 22…28 мм
            # (снаружи — в воздухе, изнутри — в косынку рамы). Верх щеки — только в пределах стенки ± 0,095 от оси лонжерона.
            xc = Cj.x / abs(Cj.x) * 0.5 * (RAIL_XO + RAIL_XI)
            def uclip(off, lim=0.095):
                if abs(W.x) < 1e-6: return -(RL + RF), RL + RF
                b0 = Cj.x + off * AJ.x
                ua, ub = sorted(((xc - lim - b0) / W.x, (xc + lim - b0) / W.x))
                return max(-(RL + RF), ua), min(RL + RF, ub)
            def side(ue, off, sgn):
                # бок щеки от уха к лонжерону: без обрезки — прямой бок и вогнутая галтель; с обрезкой — прямой скос к краю стенки
                yt = top(ue, off)
                if abs(ue) >= RL + RF - 1e-9:
                    fr = [(sgn * (RL + RF - RF * math.cos(math.radians(a))), yt - RF + RF * math.sin(math.radians(a))) for a in range(0, 91, 10)]
                else:
                    # скос от уха к краю стенки; бок не выходит за стенку лонжерона (−2 мм): внутри — нижняя полка передней поперечины рамы
                    ua, ub = uclip(off, 0.103)
                    fr = [(min(ub, max(ua, sgn * RL + (ue - sgn * RL) * k / 9)), yt * (0.1 + 0.9 * k / 9) - (0.004 if k == 9 else 0.0)) for k in range(10)]
                return fr + [(ue, yt)]
            def cheek_prof(off):
                arc = [(RL * math.cos(math.radians(a)), RL * math.sin(math.radians(a))) for a in range(180, 361, 10)]
                ul, ur = uclip(off)
                return arc[:-1] + [(RL, 0.0)] + side(ur, off, 1) + side(ul, off, -1)[::-1]
            for sg in (1, -1):
                # щека по рис. J3630-009002 (вид B, C): ухо со скруглённым низом вокруг пальца, галтели к лонжерону
                bm = bmesh.new(); L2 = []
                for off in (sg * 0.081 - 0.015, sg * 0.081 + 0.015):
                    prof = cheek_prof(off)
                    L2.append([bm.verts.new(B(*(Cj + W * u + Y * v + AJ * off))) for u, v in prof])
                bm.faces.new(L2[0]); bm.faces.new(L2[1][::-1]); n = len(prof)
                for i in range(n):
                    j = (i + 1) % n
                    bm.faces.new((L2[0][j], L2[0][i], L2[1][i], L2[1][j]))
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                lug = _finish(_mesh_obj('tmp', bm), coll, ST, 0.004, 2, smooth_angle=30.0)
                _hole(coll, ST, lug, Cj, AJ, 0.040, -0.3, 0.3)          # под втулку рамы 561-40-61160 (J3100-118001, поз. 6)
                if sg == hd:                                    # резьбовое гнездо стопорного болта M14 в щеке со стороны флажка
                    _hole(coll, ST, lug, Cj + Y * 0.0565, AJ, 0.007, -0.3, 0.3, 12)
                _mk(lug, "mount_lug", NO_PN % ('щека опоры ' + key))
                # угловой шов щеки к нижней полке лонжерона: вдоль обеих граней и поперёк торцов (центр валика — на ребре стыка)
                bmw = bmesh.new()
                o0, o1 = sg * 0.081 - 0.015, sg * 0.081 + 0.015
                for off in (o0, o1):
                    ul, ur = uclip(off)
                    SD.bead(bmw, [Vector(B(*(Cj + W * (ul + (ur - ul) * k / 16) + Y * top(ul + (ur - ul) * k / 16, off) + AJ * off))) for k in range(17)], 0.008)
                for e in (0, 1):
                    SD.bead(bmw, [Vector(B(*(Cj + W * uclip(off)[e] + Y * top(uclip(off)[e], off) + AJ * off))) for off in (o0, o1)], 0.008)
                _mk(_finish(_mesh_obj('weld', bmw), coll, ST, 0.0, smooth_angle=60.0), 'weld', NO_PN % ('сварной шов щеки опоры ' + key))
                t0, t1 = sorted((sg * 0.041, sg * 0.066))
                _ring(coll, ST, 'spacer', '566-52-41950', Cj, AJ, 0.042, 0.030, t0, t1, seg=32)
            # палец с приварным флажком (рис., поз. 1, 2): флажок — пластина с отверстием под стопорный болт 7 с шайбой 6
            pin = _rev(coll, 'pin_' + key, [(0, -0.096), (0.030, -0.096), (0.030, 0.096), (0.042, 0.096), (0.042, 0.106),
                                            (0, 0.106)], Cj, AJ * hd, ST, 32)
            bm = bmesh.new(); L2 = []
            fl = [(-0.030, -0.01), (0.030, -0.01), (0.030, 0.070), (0.018, 0.085), (-0.018, 0.085), (-0.030, 0.070)]
            for off in (0.0965, 0.1055):
                L2.append([bm.verts.new(B(*(Cj + W * u + Y * v + AJ * (hd * off)))) for u, v in fl])
            bm.faces.new(L2[0]); bm.faces.new(L2[1][::-1])
            for i in range(6):
                j = (i + 1) % 6
                bm.faces.new((L2[0][j], L2[0][i], L2[1][i], L2[1][j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            flag = _finish(_mesh_obj('tmp', bm), coll, ST, 0.0, 2)
            _hole(coll, ST, flag, Cj + Y * 0.0565, AJ, 0.0075, -0.3, 0.3, 12)
            _mk(_union([pin, flag]), 'pin_' + key, pn)
            base = Cj + Y * 0.0565 + AJ * (hd * 0.1055)
            _lock(coll, M, tuple(base), tuple(AJ * hd))
    build_steer_cross(coll, M)
    return coll



def build_steer_cross(coll, M):
    """Коробка рычага трапеции на раме — рис. 515 (J3630-009002), деталь D; размеры — таблица (ОЦЕНКА по рисунку): сварная
    коробка x ±0,41 × z 2,745…3,13 × y 0,88…1,16 с языками плит у заднего края, три отверстия в ряд (пальцы 3 — x ±0,25,
    палец 4 — x 0), окна с отбортовкой на торцах, ушки, пазы; коробчатые подвески к лонжеронам (НЕТ ДАННЫХ). Втулки рамы
    J3100-118001, пальцы 561-40-61522 (рычаг, снизу) и 561-40-61570 ×2 (цилиндры, сверху), шайба-плита 561-40-41140,
    стопорное кольцо 04064-05520, пыльники 561-40-61631 ×4, стопорные болты 01010-81425 с шайбами 569-40-61710 ×3."""
    import numpy as np
    import hd785_sdf as SD
    ST, RB = M["steel"], M["rubber"]
    E = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]]).T          # Godot → Blender
    XR = RAIL_XI - 0.0002                                                            # торец подвески у внутренней стенки лонжерона
    XP, ZP = CYL_PIN
    ZH0, ZH1 = ZF - 0.20, ZF - 0.03                                                 # подвески к лонжеронам по z
    GAP = 0.0004                                                                     # зазор расточек в поле (огранка сетки 3,5 мм)
    yb0, yb1 = BOX_B
    yt0, yt1 = BOX_T
    ylo, yhi = CYL_Y - 0.0405, CYL_Y + 0.0405                                        # торцы пыльников проушины цилиндра
    g = SD.Grid((0, 0, 0), E, (-XR, yb0 - 0.002, ZP - 0.09), (XR, 1.555, ZF + 0.002), 0.0035)
    P = g.P
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(x)

    def rb2(a, b, ca, cb, ha, hb, r):
        """Прямоугольник со скруглёнными углами в плоскости (a, b): центр (ca, cb), полуразмеры (ha, hb)."""
        qa, qb = np.abs(a - ca) - (ha - r), np.abs(b - cb) - (hb - r)
        return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r

    # план плит: коробка + языки у заднего края (R 0,075 вокруг пальцев 3, R 0,085 вокруг пальца 4)
    box_pl = rb2(x, z, 0.0, 0.5 * (ZR + ZF), XB, 0.5 * (ZF - ZR), 0.03)
    tongue = np.minimum(np.hypot(ax - XP, z - ZP) - 0.075, np.hypot(x, z - ZP) - 0.085)
    tongue = SD.smin(tongue, rb2(x, z, 0.0, 0.5 * (ZP + ZR + 0.02), XP, 0.5 * (ZR + 0.02 - ZP), 0.0), 0.03)
    plan = np.minimum(box_pl, SD.smin(tongue, box_pl, 0.02))
    F = np.minimum(SD.extrude(plan, y, yb0, yb1, 0.004), SD.extrude(plan, y, yt0, yt1, 0.004))
    del tongue, plan
    # стенки коробки (замкнутый контур в плане, стенка T_WALL) между плитами — сварка галтелью 8 мм
    shell = np.maximum(box_pl, -(box_pl + T_WALL))
    F = SD.smin(F, SD.extrude(shell, y, yb1 - 0.004, yt0 + 0.004, 0.0), 0.008)
    del shell
    # окна в торцах (рис.: большое окно со скруглёнными углами) и отбортовка-рамка 25 × 8 мм снаружи
    zc, yc = 0.5 * (ZR + ZF), 0.5 * (yb1 + yt0)
    win = rb2(z, y, zc, yc, 0.5 * (ZF - ZR) - 0.07, 0.5 * (yt0 - yb1) - 0.03, 0.035)
    end = (ax > XB - T_WALL - 0.01)
    rim = SD.extrude(np.maximum(win - 0.025, -win), ax, XB - 0.002, XB + 0.008, 0.002)
    F = SD.smin(F, rim, 0.003)
    F = np.where(end & (ax < XB + 0.02), np.maximum(F, -win), F)
    del win, rim, end
    # пазы на передней стенке (2 шт.)
    slot = np.minimum.reduce([SD.capsule(np.c_[x, y, np.zeros(len(x))], (s * 0.15, 0.975, 0.0), (s * 0.15, 1.065, 0.0), 0.015)
                              for s in (1, -1)])
    F = np.where(z > ZF - T_WALL - 0.01, np.maximum(F, -slot), F)
    del slot
    # ушки на торцах у нижней передней кромки: плита в плоскости передней стенки, отверстие Ø 27
    ear = SD.capsule(np.c_[ax, y, np.zeros(len(x))], (XB - 0.02, 0.935, 0.0), (XB + 0.035, 0.935, 0.0), 0.030)
    ear = np.maximum(ear, -(np.hypot(ax - XB - 0.035, y - 0.935) - 0.0135))
    F = SD.smin(F, SD.extrude(ear, z, ZF - 0.022, ZF, 0.003), 0.006)
    del ear
    # бобышки пальца 4: снизу на плите под ступицей рычага (до 0,932), сверху под плитой (от 1,067)
    F = SD.smin(F, SD.cyl(P, (0.0, 0.0, ZP), 1, 0.065, yb1 - 0.004, 0.932, 0.002), 0.010)
    F = SD.smin(F, SD.cyl(P, (0.0, 0.0, ZP), 1, 0.065, 1.067, yt0 + 0.004, 0.002), 0.010)
    # бобышки пальцев 3 — по оси пальца (∥ шкворню, наклон INCL): u — поперёк оси наружу, v — вдоль оси (высота в системе пальца)
    sn, cs = math.sin(HSF.INCL), math.cos(HSF.INCL)
    du, dv = ax - XP, y - CYL_Y
    u = du * cs + dv * sn
    v = -du * sn + dv * cs + CYL_Y
    del du, dv
    rp = np.hypot(u, z - ZP)
    F = SD.smin(F, SD.extrude(rp - 0.047, v, yb1 - 0.012, ylo - 0.0003, 0.002), 0.010)
    F = SD.smin(F, SD.extrude(rp - 0.047, v, yhi + 0.0003, yt0 + 0.010, 0.002), 0.010)
    # подвески к лонжеронам (коробчатые, стенка 16 мм) — НЕТ ДАННЫХ, ОЦЕНКА
    # только у передней кромки (z 2,93…3,10): задняя часть с пальцами открыта сверху, как на детали D
    hp = SD.poly2d(np.c_[ax, y], [(0.36, yt1 - 0.012), (XB, yt1 - 0.03), (XR, 1.36), (XR, 1.55), (0.62, 1.55), (0.36, 1.22)])
    hang = SD.extrude(hp, z, ZH0, ZH1, 0.006)
    hang = SD.smax(hang, -(hang + 0.016), 0.002)
    F = SD.smin(F, hang, 0.010)
    del hp, hang
    # расточки и резьба — вычитанием в поле (булево по сетке marching cubes даёт незамкнутые рёбра)
    F = np.maximum(F, -(np.hypot(x, z - ZP) - 0.040 - GAP))                               # Ø80 под втулки 561-40-41120
    F = np.maximum(F, -np.maximum(np.hypot(x, z - ZP - 0.0565) - 0.0072, y - (yb0 + 0.030)))   # M14 стопорного болта пальца 4
    F = np.maximum(F, -(rp - 0.035 - GAP))                                               # Ø70 под втулки 561-40-61330 (по оси пальца)
    F = np.maximum(F, -np.maximum(np.hypot(u - 0.0565, z - ZP) - 0.0072, (yt1 - 0.035) - v))   # M14 болтов пальцев 3
    F = np.maximum(F, -np.maximum(rp - 0.050, 1.1545 - v))                           # цековка под флажок пальца 3 (⊥ оси)
    del u, v, rp
    bm = g.mesh(F)
    del F, P, x, y, z, ax
    cr = _finish(_mesh_obj('frame_steer_cross', bm), coll, ST, 0.0, smooth_angle=50.0)
    _mk(cr, 'frame_steer_cross', NO_PN % 'коробка рычага трапеции на раме, рис. 515 деталь D')
    # швы подвесок к внутренним стенкам лонжеронов (угловые, катет 10 мм)
    for sx in (1, -1):
        xw = sx * RAIL_XI
        bm = bmesh.new()
        z0, z1 = ZH0 + 0.006, ZH1 - 0.006
        for pts in ([(xw, 1.366, z0), (xw, 1.544, z0)], [(xw, 1.366, z1), (xw, 1.544, z1)],
                    [(xw, 1.554, z0 + 0.006), (xw, 1.554, z1 - 0.006)], [(xw, 1.362, z0 + 0.006), (xw, 1.362, z1 - 0.006)]):
            SD.bead(bm, [Vector(B(*q)) for q in pts], 0.010)
        _mk(_finish(_mesh_obj('weld', bm), coll, ST, 0.0, smooth_angle=60.0), 'weld', NO_PN % 'сварной шов подвески коробки')
    # втулки рамы (рис. J3100-118001): 561-40-41120 — палец 4 (в нижней плите с бобышкой и в верхней бобышке),
    # 561-40-61330 — пальцы 3 (в бобышках над и под проушиной цилиндра)
    D = Vector((0.0, 0.0, ZP))
    HW._fig('J3100-118001')
    for t0, t1 in ((0.890, 0.930), (1.069, 1.109)):
        _ring(coll, ST, 'bushing', '561-40-41120', D, Y, 0.040, 0.030, t0, t1, seg=32)
    HW._fig('J3630-009002')
    # палец 4 (561-40-61522, Ø60) снизу: флажок под нижней плитой, сверху шайба-плита 10 и стопорное кольцо 9
    pin = _rev(coll, 'pin_D', [(0, yb0 - 0.010), (0.030, yb0 - 0.010), (0.030, yt1 + 0.0125), (0.0285, yt1 + 0.0125),
                               (0.0285, yt1 + 0.0165), (0.030, yt1 + 0.0165), (0.030, yt1 + 0.020), (0, yt1 + 0.020)], D, Y, ST, 32)
    flag = box(coll, 'tmp', (0.06, 0.010, 0.10), (0.0, yb0 - 0.005, ZP + 0.035), ST, bevel=0.0)
    _hole(coll, ST, flag, D + Z * 0.0565, Y, 0.0075, yb0 - 0.02, yb0 + 0.01, 12)
    _mk(_union([pin, flag]), 'pin_D', '561-40-61522')
    _lock(coll, M, (0.0, yb0 - 0.010, ZP + 0.0565), (0, -1, 0))
    pl = _rev(coll, 'plate_D', [(0.0302, yt1), (0.060, yt1), (0.060, yt1 + 0.0125), (0.0302, yt1 + 0.0125)], D, Y, ST, 32)
    _mk(pl, 'plate_D', '561-40-41140')
    _ring(coll, ST, 'snapring', '04064-05520', D, Y, 0.036, 0.0286, yt1 + 0.0125, yt1 + 0.0165, seg=32)
    # пальцы 3 (561-40-61570, Ø50) сверху: флажок наружу (болт вне поддона), пыльники над и под проушиной цилиндра;
    # строятся с вертикальной осью в системе пальца (высота = v) и поворачиваются осью ∥ шкворню
    for sx in (1, -1):
        Cp = Vector((sx * XP, 0.0, ZP))
        pre = set(coll.objects)
        HW._fig('J3100-118001')
        for t0, t1 in ((ylo - 0.047, ylo - 0.002), (yhi + 0.002, yhi + 0.047)):
            _ring(coll, ST, 'bushing', '561-40-61330', Cp, Y, 0.035, 0.025, t0, t1, seg=32)
        HW._fig('J3630-009002')
        y0p, y1p = yb0 + 0.004, 1.155
        pin = _rev(coll, 'pin_cyl', [(0, y0p), (0.025, y0p), (0.025, y1p + 0.010), (0, y1p + 0.010)], Cp, Y, ST, 32)
        flag = box(coll, 'tmp', (0.09, 0.010, 0.05), (Cp.x + sx * 0.030, y1p + 0.005, Cp.z), ST, bevel=0.0)
        _hole(coll, ST, flag, Cp + X * sx * 0.0565, Y, 0.0075, y1p - 0.01, y1p + 0.02, 12)
        _mk(_union([pin, flag]), 'pin_cyl', '561-40-61570')
        _lock(coll, M, (Cp.x + sx * 0.0565, y1p + 0.010, Cp.z), (0, 1, 0))
        _ring(coll, RB, 'boot', '561-40-61631', Cp, Y, 0.045, 0.025, CYL_Y + 0.0285, yhi, rho=RUBBER, seg=32)
        _ring(coll, RB, 'boot', '561-40-61631', Cp, Y, 0.045, 0.025, ylo, CYL_Y - 0.0285, rho=RUBBER, seg=32)
        _tilt_about([o for o in coll.objects if o not in pre], (Cp.x, CYL_Y, Cp.z), sx)   # ось пальца ∥ шкворню
    return coll


def _rod_eye(coll, M, C, yc, snap='04071-00110'):
    """Наконечник тяги: проушина (часть 561-40-81410, возвращается), втулка 07137-05008, стопорные кольца
    04071-00110 ×2, кольца 07000-53050 ×2. Ось пальца вертикальна в системе построения, центр на высоте yc."""
    ST, RB = M["steel"], M["rubber"]
    eye = _rev(coll, 'tyaga_eye', [(0.0375, yc - 0.028), (0.06, yc - 0.028), (0.06, yc + 0.028), (0.0375, yc + 0.028)], C, Y, ST, 32)
    _ring(coll, ST, 'bushing', '07137-05008', C, Y, 0.0375, 0.0252, yc - 0.022, yc + 0.022, seg=32)
    for sg in (1, -1):
        t0, t1 = sorted((yc + sg * 0.022, yc + sg * 0.025))
        _ring(coll, ST, 'snapring', snap, C, Y, 0.0375, 0.0315, t0, t1, seg=32)
        _torus(coll, RB, 'oring', '07000-53050', C, Y, 0.028, 0.003, yc + sg * 0.025)
    return eye


def build_steer(coll, M):
    """Центральный рычаг и поперечные тяги — рисунок J3630-009001."""
    ST, RB = M["steel"], M["rubber"]
    HW._fig('J3630-009001')
    JL = HSF.joints('L')
    yT, zT = JL['TIE'][1], JL['TIE'][2]
    zE = zT - Z_EYE_DZ                                         # проушины тяг на рычаге: 0,10 м позади проушины кулака (тяга чуть наклонена назад, как на схеме 9JY03190)
    # --- центральный рычаг 561-40-81210: ступица на пальце D, два пальца тяг позади; плита y (yT − 0,12)…(yT − 0,04)
    # плита рычага опущена (было yT − 0,12…yT − 0,04): ступица должна войти в коробку поперечины под поддоном двигателя
    # (BOX_B…BOX_T); проушины тяг подняты бобышками до yT − 0,04 — ОЦЕНКА
    y0, y1 = yT - 0.245, yT - 0.165                        # 18.12.2026: ещё на 35 мм ниже — ступица под верхней плитой коробки (1,135)
    yE = yT - 0.04                                          # верх бобышек проушин тяг
    # рис. J3630-009001: литой рычаг — ступица (ниже плиты на 30 мм) на пальце D и две проушины тяг; контур — оболочка
    # вокруг трёх втулок (R ступицы 0,07, проушин 0,055); окно облегчения и рёбра рисунка — НЕТ ДАННЫХ размеров (ОЦЕНКА формы)
    def _hull(pts):
        pts = sorted(set(pts))
        def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        lo, up = [], []
        for q in pts:
            while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
            lo.append(q)
        for q in reversed(pts):
            while len(up) >= 2 and cr(up[-2], up[-1], q) <= 0: up.pop()
            up.append(q)
        return lo[:-1] + up[:-1]
    cps = []
    for (cx, cz, rr) in ((0.0, Z_D, 0.07), (X_TIE_IN, zE, 0.055), (-X_TIE_IN, zE, 0.055)):
        cps += [(cx + rr * math.cos(math.radians(t)), cz + rr * math.sin(math.radians(t))) for t in range(0, 360, 10)]
    # Форма — по рис. J3630-009001 поз. 1 (каталог, id 514): высокая ступица на пальце D, от неё ОДНО конусное плечо (сужается к
    # ступице), в плече — продолговатое окно вдоль оси и прилив; на конце плечо раздваивается на две проушины под тяги 6 и 10
    # (пальцы 5). Было (замечания заказчика 18.12.2026, IMG_2431 и разметка «рычаги должны быть конусными»): плоский треугольник,
    # потом треугольная рама с окном — форма придумана, не по рисунку. Литьё — поле расстояний, кромки R 10 мм, галтели R 15…30 мм.
    # ОЦЕНКА (размеров на рисунке нет): ширина плеча 0,10 у ступицы → 0,17 у развилки, окно 0,044 × (длина плеча − 0,15),
    # ступица выше плиты на 20 мм и ниже на 30 мм, проушины — по толщине плиты y0…y1.
    import numpy as np
    import hd785_sdf as SD
    from mlib import _mesh_obj, _finish
    E = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]]).T     # Godot (x, y, z) → Blender (x, −z, y)
    g = SD.Grid((0, 0, 0), E, (-X_TIE_IN - 0.08, y0 - 0.05, zE - 0.08), (X_TIE_IN + 0.08, yE + 0.01, Z_D + 0.09), 0.003)
    P = g.P
    Q = P[:, [0, 2]]
    zF = zE + 0.12                                         # развилка плеча
    beam2 = SD.poly2d(Q, [(-0.05, Z_D), (0.05, Z_D), (0.085, zF), (-0.085, zF)])
    eyes2 = np.minimum.reduce([np.hypot(Q[:, 0] - sx * X_TIE_IN, Q[:, 1] - zE) - 0.055 for sx in (1, -1)])
    arms2 = np.minimum.reduce([SD.capsule(np.c_[Q, np.zeros(len(Q))], (0.0, zF, 0.0), (sx * X_TIE_IN, zE, 0.0), 0.045) for sx in (1, -1)])
    plan2 = SD.smin(SD.smin(beam2, arms2, 0.03), eyes2, 0.02)
    plate = SD.extrude(plan2, P[:, 1], y0 + 0.008, y1 - 0.008, 0.010)
    bosses = np.minimum.reduce([SD.cyl(P, (sx * X_TIE_IN, 0.0, zE), 1, 0.055, y0, yE, 0.008) for sx in (1, -1)])
    hub = SD.cyl(P, (0.0, 0.0, Z_D), 1, 0.07, y0 - 0.03, y1 + 0.02, 0.010)
    F = SD.smin(SD.smin(plate, bosses, 0.012), hub, 0.025)
    slot = SD.capsule(np.c_[Q, np.zeros(len(Q))], (0.0, Z_D - 0.12, 0.0), (0.0, zF + 0.03, 0.0), 0.022)
    F = SD.smax(F, -SD.extrude(slot, P[:, 1], y0 - 0.05, y1 + 0.05, 0.0), 0.006)
    nip = SD.cyl(P, (0.045, 0.0, Z_D - 0.09), 1, 0.014, y1 - 0.01, y1 + 0.012, 0.003)   # прилив под пресс-маслёнку (на рисунке — у ступицы)
    F = SD.smin(F, nip, 0.006)
    # торцы бобышек проушин — обработанные плоскости y0 / yE (гладкое объединение наплывало ниже торца на 1 мм: шайба стопора «в металле»)
    far = np.hypot(P[:, 0], P[:, 2] - Z_D) > 0.09
    F = np.where(far, np.maximum(F, np.maximum(y0 - P[:, 1], P[:, 1] - yE)), F)
    # расточки — вычитанием в поле (точное булево по сетке marching cubes давало 6…12 незамкнутых рёбер, втулки «в металле»)
    F = np.maximum(F, -SD.cyl(P, (0.0, 0.0, Z_D), 1, 0.0404, y0 - 0.1, yE + 0.1, 0.0))   # +0,4 мм на огранку
    for sx in (1, -1):
        F = np.maximum(F, -SD.cyl(P, (sx * X_TIE_IN, 0.0, zE), 1, 0.0354, y0 - 0.1, yE + 0.1, 0.0))
    bm = g.mesh(F)
    lev = _mesh_obj('rychag', bm)
    _finish(lev, coll, ST, 0.0, smooth_angle=60.0)
    D = Vector((0.0, 0.0, Z_D))
    _mk(lev, 'rychag', '561-40-81210')
    h0, h1 = y0 - 0.03, y1 + 0.02                                   # торцы ступицы
    hm = (h0 + h1) / 2
    _ring(coll, ST, 'bushing', '561-40-41130', D, Y, 0.04, 0.030, h0 + 0.006, hm, seg=32)
    _ring(coll, ST, 'bushing', '561-40-41130', D, Y, 0.04, 0.030, hm, h1 - 0.006, seg=32)
    _ring(coll, RB, 'dustseal', '07145-00060', D, Y, 0.04, 0.030, h0, h0 + 0.006, rho=RUBBER, seg=32)
    _ring(coll, RB, 'dustseal', '07145-00060', D, Y, 0.04, 0.030, h1 - 0.006, h1, rho=RUBBER, seg=32)
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
        Ci = Vector((sx * X_TIE_IN, 0.0, zE))
        # палец 561-40-61531 в рычаге: втулки 561-40-61330 ×2, пыльники 561-40-61631 ×2 (под и над наконечником тяги)
        _mk(_rev(coll, 'pin', [(0, y0), (0.025, y0), (0.025, yT + 0.04), (0.04, yT + 0.04), (0.04, yT + 0.05), (0, yT + 0.05)],
                 Ci, Y, ST, 32), 'pin', '561-40-61531')
        _ring(coll, ST, 'bushing', '561-40-61330', Ci, Y, 0.035, 0.025, y0, (y0 + yE) / 2, seg=32)
        _ring(coll, ST, 'bushing', '561-40-61330', Ci, Y, 0.035, 0.025, (y0 + yE) / 2, yE, seg=32)
        _ring(coll, RB, 'boot', '561-40-61631', Ci, Y, 0.045, 0.025, yE, yE + 0.012, rho=RUBBER, seg=32)
        _ring(coll, RB, 'boot', '561-40-61631', Ci, Y, 0.045, 0.025, yT + 0.028, yT + 0.04, rho=RUBBER, seg=32)
        # тяга в сборе 561-84-83550: внутренний наконечник — на рычаге, наружный — в вилке рычага кулака (система стойки)
        eye_i = _rod_eye(coll, M, Ci, yT)
        # стопорный болт пальца — снизу на рычаге, рядом с торцом пальца
        _lock(coll, M, (Ci.x, y0, zE + 0.0495), (0, -1, 0))
        before = set(coll.objects)
        ex, ys, ez = J['TIE_S']
        Co = Vector((ex, 0.0, ez))
        eye_o = _rod_eye(coll, M, Co, ys)
        Mx = HSF._strut_matrix(side, False)
        for o in [o for o in coll.objects if o not in before]:
            o.matrix_world = Mx @ o.matrix_world
        rod = tube(coll, 'tyaga', [(Ci.x, yT, zE), J['TIE']], 0.0275, ST, 16)
        _hole(coll, ST, rod, Ci, Y, 0.06, 0.5, 2.0)
        oc = _rev(coll, 'tmp_cut', [(0, ys - 0.5), (0.06, ys - 0.5), (0.06, ys + 0.5), (0, ys + 0.5)], Co, Y, ST, 32)
        oc.matrix_world = Mx @ oc.matrix_world
        cut(rod, oc)
        _mk(_union([rod, eye_i, eye_o]), 'tyaga', '561-40-81410')     # тяга с проушинами — одна деталь
    import hd785_steer_cyl as HSC                                     # гидроцилиндры поворота (каталог H3410-036001/003)
    HSC.build_steer_cyl(coll, M)
    return coll
