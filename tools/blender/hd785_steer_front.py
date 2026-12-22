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

22.12.2026: узел переведён на раму v3 (hd785_frame_dims.py) и перестроен по листам 9JY03190 / 9JY03191 (стр. 159, 160). Размеры и точность —
docs/measure/front_on_frame_v3.md. Было: рычаг трапеции 0,35 м с тягами поверх плиты, тяги на 0,2 м выше листа, ход колёс 29° / 18,6° (брошюра 41°).
Вилка пальца A и проушины B, C с их приливами под стопорные болты — часть рамы (hd785_frame_v3.py), здесь только пальцы, кольца и болты.
Коробка рычага (рис. 515, деталь D) — часть сварной рамы, номера нет, строится здесь; рукава коробки к башням и сечения стенок — ОЦЕНКА.
Гидроцилиндры поворота (каталог H3410-036001/003) строит hd785_steer_cyl.py, вызывается из build_steer().
Координаты — машинные (x вбок, y вверх, z вперёд), масса — объём × плотность.
"""
import sys, os, math
import bpy
import bmesh
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_frame_dims as D  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_susp_front as HSF  # noqa: E402
from hd785_susp_front import (_ring, _rev, _mk, _torus, _fasten, _hole, _union, RUBBER, flag_pin, pin_eye, collar_bush, _cup, CUP_50, PAD_R)  # noqa: E402

from mlib import _mesh_obj, _finish  # noqa: E402
HW = HSF.HW
FZ = HSF.FZ
RAIL_XO, RAIL_XI = D.RAIL_F_XO, D.RAIL_F_XI      # передний лонжерон, |x|

Z_D = 2.647                        # ось центрального рычага (палец D) — план [159], окружность ступицы Ø148
X_TIE_IN, Z_TIE_IN = 0.190, 2.053  # пальцы тяг на рычаге — план [159]
Y_LINK = 0.984                     # середина рычага и проушин цилиндров на раме: лист 1,029…1,041 минус 0,047 (осадка шины, см. таблицу)
CYL_PIN = (0.231, Z_D)             # пальцы днищ цилиндров (x, z), вертикальные — план [159], разрез F-F
CYL_Y = Y_LINK
T_HUB = 0.0770                     # полувысота ступицы рычага — разрез D-D
R_TIE, R_CYL_BASE, R_CYL_ROD = 0.0865, 0.088, 0.0785       # наружные радиусы проушин: E-E, F-F, A-A
R_ROD = 0.0365                     # тяга Ø73 — план [159]
GS = 0.0000371                     # сдвиг сетки поля: узлы не лежат на плоскостях деталей (иначе незамкнутые рёбра)
NO_PN = 'НЕТ ДАННЫХ (%s ОЦЕНКА)'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# коробка рычага: стык с рукавами |x| 0,369; высоты от Y_LINK — F-F и вид спереди; z — план
XB, ZR, ZF, H0, H1 = 0.369, 2.724, 3.028, -0.181, 0.119
XT = D.RAIL_R_XI - 0.0004          # внутренняя стенка башни: сюда приварены рукава
HYD_BOSS = ((-0.110, 2.850), (0.092, 2.870))   # бобышки М10 × 45 на верхнем листе под трубопровод (заказ помощника по гидравлике); на плане [159] — x −0,104 / +0,108; z 2,841


def kp_axis(sx):
    """Ось шкворня стороны sx (машинные координаты): верх — внутрь и назад."""
    return HSF.strut_axes('L' if sx > 0 else 'R')[1]


def ring_len(t0, t1, sg): return sorted((sg * t0, sg * t1))


def eye_axis(P, Q):
    """Ось проушины тяги или цилиндра между точками P и Q: поперёк детали, ближайшая к вертикали."""
    a = (Vector(Q) - Vector(P)).normalized(); return (Y - a * a.y).normalized()


def build_mount_plates(coll, M):
    """Пальцы опор A, B, C на раме — рисунок J3630-009002: пальцы с флажками, кольца по сторонам втулок, стопорные болты; коробка рычага и пальцы 3, 4."""
    ST = M["steel"]; HW._fig('J3630-009002')
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
        A = Vector(J['A']); f = 0.114                       # передняя грань вилки рамы от точки A
        flag_pin(coll, M, 'pin_A', '561-40-81540', A, Z, 0.0398, f + 0.0105, -0.108, X * -sx, D.PIN_BOLTS['A'], th=0.0165, w=0.045)
        for sg in (1, -1):                                 # поз. 11: кольца между втулкой штока (±34,5) и щеками вилки (±45)
            _ring(coll, ST, 'spacer', '561-52-61150', A, Z, 0.0470, 0.0402, *ring_len(0.0348, 0.0415, sg), seg=40)
        for key, pn, t0, t1, face in (('B', '561-40-61560', 0.1365, -0.130, D.LUG_B['front'][1]), ('C', '561-40-61550', 0.1195, -0.127, D.LUG_C['boss'][1])):
            Cj = Vector(J[key]); AJ = Z if key == 'B' else HSF.axis_C(side)
            flag_pin(coll, M, 'pin_' + key, pn, Cj, AJ, 0.0299, t0, t1, Y * (1 if D.PIN_BOLTS[key] > 0 else -1), abs(D.PIN_BOLTS[key]), th=0.0165, w=0.038)
            for sg in (1, -1):                             # поз. 8: кольца между шаром втулки (±50) и втулкой рамы (±56,5)
                _ring(coll, ST, 'spacer', '566-52-41950', Cj, AJ, 0.0365, 0.0303, *ring_len(0.0502, 0.0562, sg), seg=32)
    build_steer_cross(coll, M)
    return coll


# ---------------------------------------------------------------- коробка рычага трапеции на раме
def _rb2(a, b, ca, cb, ha, hb, r):
    """Прямоугольник со скруглёнными углами в плоскости (a, b): центр (ca, cb), полуразмеры (ha, hb)."""
    qa, qb = np.abs(a - ca) - (ha - r), np.abs(b - cb) - (hb - r)
    return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r


ARM_TOP = [(XB - 0.03, H1), (0.42, H1 + 0.004), (0.48, H1 + 0.026), (0.53, H1 + 0.075), (0.57, H1 + 0.155), (0.595, H1 + 0.255), (XT, H1 + 0.380)]    # верх рукава: галтель вдоль башни (рис. 515, главный вид) — ОЦЕНКА
ARM_XY = ARM_TOP + [(XT, H0 + 0.012), (XT - 0.012, H0), (XB - 0.03, H0)]
OVAL_X, EAR_X = (-0.159, -0.018), (-0.330, 0.300)      # овальные окна и ушки на передней стенке — доли длины по рис. 515, деталь D


def cross_fn(P):
    """Поле коробки: P — (x, h от Y_LINK, z). Литой корпус с тремя парами щёк сзади, полый, с рукавами к башням; концы рукавов открыты внутрь башен."""
    x, h, z = P.T; ax = np.abs(x); xp, zp = CYL_PIN
    zm, hz = 0.5 * (ZR + ZF), 0.5 * (ZF - ZR)
    body = SD.smax(_rb2(h, z, 0.5 * (H0 + H1), zm, 0.5 * (H1 - H0), hz, 0.030), ax - XB - 0.004, 0.0)
    arm = SD.smax(SD.poly2d(np.c_[ax, h], ARM_XY), np.abs(z - zm) - hz, 0.030)
    r3 = np.hypot(ax - xp, z - zp); r4 = np.hypot(x, z - zp)
    tong = np.minimum(np.minimum(r3 - 0.067, _rb2(ax, z, xp, 0.5 * (zp + ZR) + 0.02, 0.080, 0.5 * (ZR - zp) + 0.02, 0.02)), np.minimum(r4 - 0.076, _rb2(x, z, 0, 0.5 * (zp + ZR) + 0.02, 0.080, 0.5 * (ZR - zp) + 0.02, 0.02)))
    s = SD.smin(SD.smin(body, arm, 0.020), SD.extrude(tong, h, -0.126, H1, 0.006), 0.020)
    # места проушин цилиндров и ступицы рычага: цилиндрические карманы сзади (разрез F-F: стенка в 135 мм от пальца)
    s3 = np.maximum(r3 - 0.132, np.abs(h) - 0.074); s3 = np.maximum(s3, -np.maximum(r3 - 0.046, 0.0575 - np.abs(h)))
    s4 = np.maximum(r4 - 0.098, np.abs(h) - 0.0850)
    fan = SD.poly2d(np.c_[ax, z], [(xp, zp + 0.02), (xp + 0.02, zp - 0.02), (0.70, zp + 0.115), (0.70, zp - 0.3), (xp, zp - 0.3)]) - 0.050     # свободный сектор хода гильзы наружу
    s3 = np.minimum(s3, np.maximum(fan, np.abs(h) - 0.074)); s3 = np.maximum(s3, -np.maximum(r3 - 0.046, 0.0575 - np.abs(h)))
    slot = np.minimum(s3, s4)
    cav = np.maximum(SD.smin(body, arm, 0.020) + 0.024, 0.026 - slot); cav = np.where(ax > XT - 0.030, np.maximum(arm + 0.024, 0.026 - slot) - 0.0, cav)
    end = np.maximum(_rb2(h, z, 0.0220, zm, 0.1770, hz - 0.024, 0.02), XT - 0.040 - ax)                   # открытый торец рукава
    f = np.maximum(s, -np.minimum(cav, np.maximum(end, arm + 0.0 * x - 0.02)))
    f = SD.smax(f, -slot, 0.004)
    f = np.maximum(f, -np.maximum(_rb2(x, z, 0, 2.735, 0.084, 0.085, 0.030), H1 - 0.011 - h))                                              # карман вокруг пальца 4
    f = SD.smin(f, np.maximum(r4 - 0.052, np.maximum(np.abs(h) - 0.1275, 0.0850 - np.abs(h))), 0.006)                                      # бобышки втулок пальца 4
    f = SD.smin(f, np.maximum(r3 - 0.046, np.maximum(np.maximum(h - 0.1235, -0.1260 - h), 0.0575 - np.abs(h))), 0.004)                     # бобышки втулок пальцев 3
    for q in OVAL_X: f = np.where(z > ZF - 0.030, np.maximum(f, -(SD.capsule(np.c_[x, h, 0 * x], (q, -0.075, 0), (q, 0.005, 0), 0.016))), f)
    for q in EAR_X:                                                                                                                          # ушки на передней стенке
        e = SD.extrude(np.maximum(SD.capsule(np.c_[z, h, 0 * x], (ZF - 0.02, -0.020, 0), (ZF + 0.045, -0.050, 0), 0.026), -(np.hypot(z - ZF - 0.045, h + 0.050) - 0.0110)), x, q - 0.006, q + 0.006, 0.002); f = SD.smin(f, e, 0.006)
    for q, w in HYD_BOSS:                                                                                                                    # бобышки М10 × 45 под трубопровод
        r = np.hypot(x - q, z - w); f = SD.smin(f, SD.extrude(r - 0.011, h, H1 - 0.005, H1 + 0.045, 0.001), 0.004); f = np.maximum(f, -np.maximum(r - 0.0043, H1 + 0.018 - h))
    # расточки, приливы и резьба стопорных болтов
    f = np.maximum(f, -(r4 - 0.0380)); f = np.maximum(f, -(r3 - 0.0320))
    r = np.hypot(ax - xp, z - zp - 0.060); top = T3 + 0.0135; f = np.minimum(f, np.maximum(r - PAD_R, np.maximum(h - top, H1 - 0.012 - h))); f = np.maximum(f, -np.maximum(r - 0.0062, top - 0.030 - h))
    r = np.hypot(x - 0.095, z - zp); bot = -(T4 + 0.0165 + 0.002); f = np.minimum(f, np.maximum(r - PAD_R - 0.004 * (h > -T4), np.maximum(bot - h, h + 0.110))); return np.maximum(f, -np.maximum(r - 0.0062, h - bot - 0.030))


T3, T4 = 0.1330, 0.1395           # флажки: низ флажка пальца 3 над серединой (F-F), верх флажка пальца 4 под серединой (D-D)


def build_steer_cross(coll, M):
    """Коробка рычага трапеции — рис. 515 (J3630-009002), деталь D, разрезы D-D и F-F: литой короб с щеками под пальцы днищ цилиндров (3, сверху) и палец рычага (4, снизу);
    втулки рамы J3100-118001: 561-40-41120 ×2, 561-40-61330 ×4; пальцы 561-40-61570 ×2, 561-40-61522; шайба-плита 561-40-41140, стопорное кольцо 04064-05520,
    пыльники 561-40-61631 ×4, стопорные болты 01010-81425 с шайбами 569-40-61710 ×3."""
    ST = M["steel"]; O = Vector((0.0, Y_LINK, 0.0))
    bm = SD.Grid((0, 0, 0), np.eye(3), (-XT - GS, H0 - 0.002 - GS, 2.566 - GS), (XT, H1 + 0.384, ZF + 0.075), 0.0045).mesh_fn(cross_fn)
    for v in bm.verts: v.co = Vector(B(v.co.x, Y_LINK + v.co.y, v.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mk(_finish(_mesh_obj('frame_steer_cross', bm), coll, ST, 0.0, smooth_angle=50.0), 'frame_steer_cross', NO_PN % 'коробка рычага трапеции на раме, рис. 515 деталь D')
    for sx in (1, -1):                                     # швы рукавов к башням и стык коробки с рукавами
        bm = bmesh.new(); xt = sx * D.RAIL_R_XI
        SD.bead(bm, [Vector(B(xt, y, z)) for y, z in ((D.TOWER_LOW_Y + 0.02, ZR + 0.012), (Y_LINK + H1 + 0.340, ZR + 0.012), (Y_LINK + H1 + 0.372, ZR + 0.05), (Y_LINK + H1 + 0.372, ZF - 0.10))], 0.010)
        SD.bead(bm, [Vector(B(sx * XB, Y_LINK + a, b)) for a, b in ((H1 - 0.03, ZF), (H0 + 0.03, ZF), (H0 + 0.009, ZF - 0.009), (H0, ZF - 0.03), (H0, ZR + 0.03))], 0.006)
        SD.bead(bm, [Vector(B(sx * XB, Y_LINK + H1 + 0.0005, z)) for z in (ZF - 0.03, ZR + 0.03)], 0.006)
        _mk(_finish(_mesh_obj('weld', bm), coll, ST, 0.0, smooth_angle=60.0), 'weld', NO_PN % 'сварные швы коробки рычага')
    C4 = Vector((0.0, Y_LINK, Z_D)); HW._fig('J3100-118001')
    for sg in (1, -1): _ring(coll, ST, 'bushing', '561-40-41120', C4, Y, 0.0378, 0.0302, *ring_len(0.0846, 0.1266, sg), seg=48)
    HW._fig('J3630-009002')
    # палец 4 — снизу: флажок с болтом в сторону +x (план [159]: x 0,10), сверху шайба-плита 10 и стопорное кольцо 9
    flag_pin(coll, M, 'pin_D', '561-40-61522', C4, -Y, 0.0299, T4, None, X, 0.095, th=0.0165, w=0.038, grease=False,
             tip=[(0, -0.0600), (0.0040, -0.0600), (0.0040, -0.1424), (0.0275, -0.1424), (0.0299, -0.1400), (0.0299, -0.1362), (0.0285, -0.1362), (0.0285, -0.1318), (0.0299, -0.1318)])   # канал смазки сверху, канавка кольца 9
    _ring(coll, ST, 'plate_D', '561-40-41140', C4, Y, 0.0505, 0.0302, 0.1272, 0.1316, seg=48)
    _ring(coll, ST, 'snapring', '04064-05520', C4, Y, 0.0360, 0.0287, 0.1322, 0.1358, seg=40)
    for sx in (1, -1):                                     # пальцы 3 — сверху, болт вперёд
        Cp = Vector((sx * CYL_PIN[0], Y_LINK, CYL_PIN[1]))
        flag_pin(coll, M, 'pin_cyl', '561-40-61570', Cp, Y, 0.02495, T3, -0.1140, Z, 0.060)
        HW._fig('J3100-118001')
        for q in (1, -1): collar_bush(coll, M, Cp, Y, q, L=0.0480, t0=0.0575)
        HW._fig('J3630-009002')
        for q in (1, -1): _cup(coll, M, '561-40-61631', Cp, Y, q, CUP_50, Ae=eye_axis(Cp, HSF.joints('L' if sx > 0 else 'R')['CYL']))
    return coll


# ---------------------------------------------------------------- центральный рычаг и тяги
def rychag_fn(P):
    """Поле рычага 561-40-81210: P — (x, h от Y_LINK, z). Ступица, полое плечо, вилка с двумя парами щёк, окно между ними — разрезы D-D, E-E, план [159], рис. 514."""
    x, h, z = P.T; ax = np.abs(x); r0 = np.hypot(x, z - Z_D); re = np.hypot(ax - X_TIE_IN, z - Z_TIE_IN)
    w = np.interp(z, [2.150, 2.172, 2.200, 2.230, 2.280, 2.335, 2.650], [0.175, 0.125, 0.099, 0.080, 0.067, 0.063, 0.063])
    hh = np.interp(z, [2.250, 2.590], [0.086, 0.069])
    arm = SD.smax(SD.smax(ax - w, np.abs(h) - hh, 0.010), np.maximum(z - Z_D, 2.150 - z), 0.0)
    yoke = SD.poly2d(np.c_[ax, z], YOKE)
    f = SD.smin(SD.smax(yoke, np.abs(h) - 0.086, 0.010), arm, 0.020)
    f = SD.smin(f, SD.extrude(re - 0.058, h, -0.106, 0.106, 0.006), 0.014)
    f = SD.smin(f, SD.extrude(r0 - 0.075, h, -T_HUB, T_HUB, 0.003), 0.015)
    f = np.maximum(f, np.where(r0 < 0.09, np.abs(h) - T_HUB, -1.0))
    # полость плеча (стенка 20 мм), сообщается с наружным воздухом через отверстия в боковинах (рис. 514)
    f = np.maximum(f, -SD.smax(SD.smax(ax - w + 0.020, np.abs(h) - hh + 0.020, 0.015), np.maximum(z - Z_D + 0.095, 2.245 - z), 0.015))
    f = np.maximum(f, -(np.hypot(h, z - 2.420) - 0.0120))
    # прорези под проушины тяг: R 139 вокруг пальца, просвет 132, у пальца 112 (бобышки R 46)
    sl = np.maximum(re - 0.137, np.abs(h) - 0.066); sl = np.maximum(sl, -np.maximum(re - 0.046, 0.0560 - np.abs(h))); f = SD.smax(f, -sl, 0.004)
    f = np.maximum(f, -(SD.poly2d(np.c_[ax, z], [(-0.05, 2.172), (0.036, 2.172), (0.070, 2.118), (0.066, 2.086), (0.054, 2.076), (-0.05, 2.076)]) - 0.004))   # окно
    f = np.minimum(f, np.maximum(np.hypot(x, z - 2.227) - 0.012, np.maximum(h - 0.104, 0.070 - h))); f = np.maximum(f, -np.maximum(np.hypot(x, z - 2.227) - 0.0043, 0.084 - h))   # бобышка хомута смазки (рис. 514)
    f = np.maximum(f, -(r0 - 0.0379)); f = np.maximum(f, -(re - 0.0320))
    q = np.hypot(ax - X_TIE_IN + TIE_BOLT[0], z - Z_TIE_IN - TIE_BOLT[1]); top = T_TIE + 0.0135
    f = np.minimum(f, np.maximum(q - PAD_R, np.maximum(h - top, 0.080 - h))); return np.maximum(f, -np.maximum(q - 0.0062, top - 0.030 - h))


T_TIE = 0.1140                                             # низ флажка пальца тяги над серединой — разрез E-E
_d = math.hypot(X_TIE_IN, Z_D - Z_TIE_IN); TIE_BOLT = (0.060 * math.sin(math.radians(6.0)), 0.060 * math.cos(math.radians(6.0)))      # болт флажка вдоль линии E-E (6° к оси машины)
YOKE = [(-0.05, 1.993), (X_TIE_IN, 1.993)] + [(X_TIE_IN + 0.060 * math.sin(math.radians(a)), Z_TIE_IN - 0.060 * math.cos(math.radians(a))) for a in range(15, 166, 15)] + [(0.150, 2.150), (0.120, 2.185), (-0.05, 2.185)]


def build_steer(coll, M):
    """Центральный рычаг и поперечные тяги — рисунок J3630-009001."""
    ST, RB = M["steel"], M["rubber"]; HW._fig('J3630-009001')
    bm = SD.Grid((0, 0, 0), np.eye(3), (-0.256 - GS, -0.110 - GS, 1.988 - GS), (0.256, 0.132, Z_D + 0.078), 0.0035).mesh_fn(rychag_fn)
    for v in bm.verts: v.co = Vector(B(v.co.x, Y_LINK + v.co.y, v.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mk(_finish(_mesh_obj('rychag', bm), coll, ST, 0.0, smooth_angle=50.0), 'rychag', '561-40-81210')
    C4 = Vector((0.0, Y_LINK, Z_D))
    for sg in (1, -1):                                     # втулки с широким буртом 561-40-41130: бурт Ø150 × 7,2 между ступицей и щекой рамы (D-D)
        t = lambda v: sg * v
        _mk(_rev(coll, 'bushing', [(0.0302, t(0.013)), (0.0376, t(0.013)), (0.0376, t(T_HUB + 0.0003)), (0.0745, t(T_HUB + 0.0003)), (0.0745, t(0.0842)), (0.0350, t(0.0842)), (0.0350, t(0.0762)), (0.0302, t(0.0762))],
                 C4, Y, ST, 48), 'bushing', '561-40-41130')
        _ring(coll, RB, 'dustseal', '07145-00060', C4, Y, 0.0349, 0.0301, *ring_len(0.0765, 0.0840, sg), rho=RUBBER, seg=32)
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side); Ci = Vector((sx * X_TIE_IN, Y_LINK, Z_TIE_IN)); Co = Vector(J['TIE']); ax_ = (Co - Ci).normalized()
        flag_pin(coll, M, 'pin', '561-40-61531', Ci, Y, 0.02495, T_TIE, -0.1120, X * (-sx * TIE_BOLT[0]) + Z * TIE_BOLT[1], 0.060)
        for q in (1, -1):
            collar_bush(coll, M, Ci, Y, q); _cup(coll, M, '561-40-61631', Ci, Y, q, CUP_50, Ae=eye_axis(Ci, Co))
        # тяга в сборе 561-84-83550: оси проушин — поперёк тяги, наклон шара на пальцах до 6°
        up = (Y - ax_ * ax_.y).normalized()
        eye_i = pin_eye(coll, M, Ci, up, Y, R_TIE, '04071-00110'); fw = up.cross(ax_).normalized(); fw = fw if fw.z > 0 else -fw
        eye_o = pin_eye(coll, M, Co, up, kp_axis(sx), R_TIE, '04071-00110', lug=fw)
        rod = _rev(coll, 'tyaga', [(0, 0.070), (0.034, 0.070), (R_ROD + 0.006, 0.100), (R_ROD, 0.135), (R_ROD, (Co - Ci).length - 0.135), (R_ROD + 0.006, (Co - Ci).length - 0.100), (0.034, (Co - Ci).length - 0.070),
                                   (0, (Co - Ci).length - 0.070)], Ci, ax_, ST, 40)
        _mk(_union([rod, eye_i, eye_o]), 'tyaga', '561-40-81410')     # тяга с проушинами — одна деталь
    import hd785_steer_cyl as HSC                                     # гидроцилиндры поворота (каталог H3410-036001/003)
    HSC.build_steer_cyl(coll, M)
    return coll
