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
верхней опоры A, щёки опор B и C под лонжероном, поперечина центрального рычага с бобышкой, щёки пальцев гидроцилиндров.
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
CYL_PIN = (0.74, 3.194)            # пальцы гидроцилиндров поворота на раме (x, z): под лонжероном, впереди оси — ОЦЕНКА
                                   # (цилиндр идёт от вилки рычага вперёд-внутрь под 42°, чтобы шток не задевал наконечник тяги; длина по пальцам 1,18 м:
                                   # при меньшей длине головка цилиндра задевает нижний фланец стойки)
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


def _lock(coll, M, base, A):
    """Стопорный болт пальца 01010-81425 (M14×25) с шайбой 569-40-61710."""
    _fasten(coll, M, '01010-81425', '569-40-61710', base, A)


def build_mount_plates(coll, M):
    """Опоры на раме и пальцы — рисунок J3630-009002 (точки A, B, C, D)."""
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
            arc = [(0.075 * math.cos(math.radians(a)), 0.075 * math.sin(math.radians(a))) for a in range(200, 341, 10)]
            top = lambda u, off: rail_bot(Cj.z + u * W.z + off * AJ.z) - Cj.y - (0.0002 if abs(AJ.x) > 1e-6 else 0.0)
            for sg in (1, -1):
                # щека по рис. J3630-009002 (вид B, C): ухо со скруглённым низом вокруг пальца, расширяется к лонжерону
                bm = bmesh.new(); L2 = []
                for off in (sg * 0.081 - 0.015, sg * 0.081 + 0.015):
                    prof = arc + [(0.11, top(0.11, off)), (-0.11, top(-0.11, off))]
                    L2.append([bm.verts.new(B(*(Cj + W * u + Y * v + AJ * off))) for u, v in prof])
                bm.faces.new(L2[0]); bm.faces.new(L2[1][::-1]); n = len(prof)
                for i in range(n):
                    j = (i + 1) % n
                    bm.faces.new((L2[0][j], L2[0][i], L2[1][i], L2[1][j]))
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                lug = _finish(_mesh_obj('tmp', bm), coll, ST, 0.0, 2, smooth_angle=30.0)
                _hole(coll, ST, lug, Cj, AJ, 0.040, -0.3, 0.3)          # под втулку рамы 561-40-61160 (J3100-118001, поз. 6)
                if sg == hd:                                    # резьбовое гнездо стопорного болта M14 в щеке со стороны флажка
                    _hole(coll, ST, lug, Cj + Y * 0.0565, AJ, 0.007, -0.3, 0.3, 12)
                _mk(lug, "mount_lug", NO_PN % ('щека опоры ' + key))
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
        # --- пальцы гидроцилиндров поворота 561-40-61570 (Ø50): щека под лонжероном, палец снизу, пыльники 561-40-61631 ×2
        px, pz = sx * CYL_PIN[0], CYL_PIN[1]
        Cp = Vector((px, 0.0, pz))
        ytop = rail_bot(pz + 0.05) - 0.0002                 # верх щеки — под наклонной нижней полкой лонжерона
        lug = box(coll, "tmp", (0.16, ytop - 1.29, 0.10), (px, (ytop + 1.29) / 2, pz), ST, bevel=0.0)   # y 1,29…1,3498: под лонжероном
        _hole(coll, ST, lug, Cp, Y, 0.025, 1.0, 1.34)
        _mk(lug, "mount_lug", NO_PN % 'щека пальца гидроцилиндра')
        _mk(_rev(coll, 'pin_cyl', [(0, 1.16), (0.035, 1.16), (0.035, 1.17), (0.025, 1.17), (0.025, 1.34), (0, 1.34)],
                 Cp, Y, ST, 32), 'pin_cyl', '561-40-61570')
        _ring(coll, RB, 'boot', '561-40-61631', Cp, Y, 0.045, 0.025, 1.278, 1.29, rho=RUBBER, seg=32)
        _ring(coll, RB, 'boot', '561-40-61631', Cp, Y, 0.045, 0.025, 1.17, 1.182, rho=RUBBER, seg=32)
        _lock(coll, M, (px + sx * 0.062, 1.29, pz), (0, -1, 0))
    # --- D: поперечина центрального рычага между лонжеронами, бобышка, палец 561-40-61522 (Ø60) снизу
    _mk(box(coll, "tmp", (2 * RAIL_XI, 0.06, 0.30), (0.0, RAIL_BOT + 0.04, Z_D), ST, bevel=0.0),
        "mount_cross", NO_PN % 'поперечина центрального рычага')                                       # y 1,36…1,42
    D = Vector((0.0, 0.0, Z_D))
    boss = _rev(coll, 'tmp', [(0, yT - 0.036), (0.07, yT - 0.036), (0.07, RAIL_BOT + 0.01), (0, RAIL_BOT + 0.01)], D, Y, ST, 32)
    _hole(coll, ST, boss, D, Y, 0.030, 1.0, yT + 0.06)
    _mk(boss, "mount_boss", NO_PN % 'бобышка пальца D')
    _mk(_rev(coll, 'pin_D', [(0, yT - 0.12), (0.030, yT - 0.12), (0.030, yT + 0.06), (0, yT + 0.06)], D, Y, ST, 32),
        'pin_D', '561-40-61522')
    _ring(coll, ST, 'snapring', '04064-05520', D, Y, 0.036, 0.030, yT - 0.04, yT - 0.036, seg=32)
    pl = _rev(coll, 'plate_D', [(0, yT - 0.132), (0.06, yT - 0.132), (0.06, yT - 0.12), (0, yT - 0.12)], D, Y, ST, 32)
    _hole(coll, ST, pl, D, Y, 0.0075, 1.0, 1.3, 12)
    _mk(pl, 'plate_D', '561-40-41140')
    _lock(coll, M, (0.0, yT - 0.132, Z_D), (0, -1, 0))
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
    y0, y1 = yT - 0.12, yT - 0.04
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
    g = SD.Grid((0, 0, 0), E, (-X_TIE_IN - 0.08, y0 - 0.05, zE - 0.08), (X_TIE_IN + 0.08, y1 + 0.04, Z_D + 0.09), 0.003)
    P = g.P
    Q = P[:, [0, 2]]
    zF = zE + 0.12                                         # развилка плеча
    beam2 = SD.poly2d(Q, [(-0.05, Z_D), (0.05, Z_D), (0.085, zF), (-0.085, zF)])
    eyes2 = np.minimum.reduce([np.hypot(Q[:, 0] - sx * X_TIE_IN, Q[:, 1] - zE) - 0.055 for sx in (1, -1)])
    arms2 = np.minimum.reduce([SD.capsule(np.c_[Q, np.zeros(len(Q))], (0.0, zF, 0.0), (sx * X_TIE_IN, zE, 0.0), 0.045) for sx in (1, -1)])
    plan2 = SD.smin(SD.smin(beam2, arms2, 0.03), eyes2, 0.02)
    plate = SD.extrude(plan2, P[:, 1], y0 + 0.008, y1 - 0.008, 0.010)
    bosses = np.minimum.reduce([SD.cyl(P, (sx * X_TIE_IN, 0.0, zE), 1, 0.055, y0, y1, 0.008) for sx in (1, -1)])
    hub = SD.cyl(P, (0.0, 0.0, Z_D), 1, 0.07, y0 - 0.03, y1 + 0.02, 0.010)
    F = SD.smin(SD.smin(plate, bosses, 0.012), hub, 0.025)
    slot = SD.capsule(np.c_[Q, np.zeros(len(Q))], (0.0, Z_D - 0.12, 0.0), (0.0, zF + 0.03, 0.0), 0.022)
    F = SD.smax(F, -SD.extrude(slot, P[:, 1], y0 - 0.05, y1 + 0.05, 0.0), 0.006)
    nip = SD.cyl(P, (0.045, 0.0, Z_D - 0.09), 1, 0.014, y1 - 0.01, y1 + 0.012, 0.003)   # прилив под пресс-маслёнку (на рисунке — у ступицы)
    F = SD.smin(F, nip, 0.006)
    bm = g.mesh(F)
    lev = _mesh_obj('rychag', bm)
    _finish(lev, coll, ST, 0.0, smooth_angle=60.0)
    D = Vector((0.0, 0.0, Z_D))
    _hole(coll, ST, lev, D, Y, 0.04, 1.0, 1.4)
    for sx in (1, -1):
        _hole(coll, ST, lev, Vector((sx * X_TIE_IN, 0.0, zE)), Y, 0.035, 1.0, 1.4)
    _mk(lev, 'rychag', '561-40-81210')
    _ring(coll, ST, 'bushing', '561-40-41130', D, Y, 0.04, 0.030, y0 + 0.006, y0 + 0.04, seg=32)
    _ring(coll, ST, 'bushing', '561-40-41130', D, Y, 0.04, 0.030, y0 + 0.04, y1 - 0.006, seg=32)
    _ring(coll, RB, 'dustseal', '07145-00060', D, Y, 0.04, 0.030, y0, y0 + 0.006, rho=RUBBER, seg=32)
    _ring(coll, RB, 'dustseal', '07145-00060', D, Y, 0.04, 0.030, y1 - 0.006, y1, rho=RUBBER, seg=32)
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
        Ci = Vector((sx * X_TIE_IN, 0.0, zE))
        # палец 561-40-61531 в рычаге: втулки 561-40-61330 ×2, пыльники 561-40-61631 ×2 (под и над наконечником тяги)
        _mk(_rev(coll, 'pin', [(0, y0), (0.025, y0), (0.025, yT + 0.04), (0.04, yT + 0.04), (0.04, yT + 0.05), (0, yT + 0.05)],
                 Ci, Y, ST, 32), 'pin', '561-40-61531')
        _ring(coll, ST, 'bushing', '561-40-61330', Ci, Y, 0.035, 0.025, y0, y0 + 0.04, seg=32)
        _ring(coll, ST, 'bushing', '561-40-61330', Ci, Y, 0.035, 0.025, y0 + 0.04, y1, seg=32)
        _ring(coll, RB, 'boot', '561-40-61631', Ci, Y, 0.045, 0.025, y1, y1 + 0.012, rho=RUBBER, seg=32)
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
