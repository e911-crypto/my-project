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
X_TIE_IN, Z_TIE_IN = 0.176, 2.052  # пальцы тяг на рычаге: рис. 514 174, свободные дуги плана 174…177, след E-E 172…175 (steering_trapezoid_shape.md); прежние 0,190 — по пятну плана
Y_LINK = 0.984                     # середина рычага и проушин цилиндров на раме: лист 1,029…1,041 минус 0,047 (осадка шины, см. таблицу)
CYL_PIN = (0.231, Z_D)             # пальцы днищ цилиндров (x, z), вертикальные — план [159], разрез F-F
CYL_Y = Y_LINK
T_HUB = 0.0692                     # полувысота ступицы рычага — разрез D-D (0,077 включало бурты втулок)
R_TIE, R_CYL_BASE, R_CYL_ROD = 0.0870, 0.088, 0.0785       # наружные радиусы проушин: E-E, F-F, A-A
R_ROD = 0.0365                     # тяга Ø73 — план [159]
GS = 0.0000371                     # сдвиг сетки поля: узлы не лежат на плоскостях деталей (иначе незамкнутые рёбра)
NO_PN = 'НЕТ ДАННЫХ (%s ОЦЕНКА)'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# коробка рычага: стык с рукавами |x| 0,369; высоты от Y_LINK — F-F и вид спереди; z — план
XB, ZR, ZF, H0, H1 = 0.369, 2.724, 3.028, -0.181, 0.119
HYD_BOSS = ((-0.104, 2.841), (0.104, 2.841))   # бобышки Ø26 × 25 с резьбой М10 × 43 (болт M10×50 кронштейна 561-88-86160, рис. 395) на верхнем листе — план [159], рис. 514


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
        flag_pin(coll, M, 'pin_A', '561-40-81540', A, Z, 0.0398, f + 0.0105, f + 0.0105 - 0.2385, X * -sx, D.PIN_BOLTS['A'], th=0.0160, w=0.0445, back=0.0297)
        for sg in (1, -1):                                 # поз. 11: кольца между втулкой штока (±34,5) и щеками вилки (±45)
            _ring(coll, ST, 'spacer', '561-52-61150', A, Z, 0.0470, 0.0402, *ring_len(0.0348, 0.0415, sg), seg=40)
        for key, pn, t0, t1, face in (('B', '561-40-61560', 0.1365, -0.1365, D.LUG_B['front'][1]), ('C', '561-40-61550', 0.1195, -0.1235, D.LUG_C['boss'][1])):
            Cj = Vector(J[key]); AJ = Z if key == 'B' else HSF.axis_C(side)
            flag_pin(coll, M, 'pin_' + key, pn, Cj, AJ, 0.0299, t0, t1, Y * (1 if D.PIN_BOLTS[key] > 0 else -1), abs(D.PIN_BOLTS[key]), th=0.0162, w=0.0395)
            for sg in (1, -1):                             # поз. 8: кольца между шаром втулки (±50) и втулкой рамы (±56,5)
                _ring(coll, ST, 'spacer', '566-52-41950', Cj, AJ, 0.0365, 0.0303, *ring_len(0.0502, 0.0562, sg), seg=32)
    build_steer_cross(coll, M)
    return coll


# ---------------------------------------------------------------- коробка рычага трапеции на раме
def _rb2(a, b, ca, cb, ha, hb, r):
    """Прямоугольник со скруглёнными углами в плоскости (a, b): центр (ca, cb), полуразмеры (ha, hb)."""
    qa, qb = np.abs(a - ca) - (ha - r), np.abs(b - cb) - (hb - r)
    return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r


OVALS = ((-0.127, 0.024), (0.006, -0.028))             # выпуклые овальные накладки 30 × 64 на передней стенке: x, h — рис. 514
EAR_X, EAR_PADS = 0.309, ((-0.293, -0.192), (0.192, 0.333))      # ушки: |x| — план; плиты под ними: x — рис. 514 (ОЦЕНКА)
WALL_T, WALL_B, WALL_S = 0.0247, 0.0159, 0.024         # стенки коробки: верх, низ — F-F; перед и зад — ОЦЕНКА
R_FB, R_RB = 0.135, 0.040                              # нижние углы коробки: передний и задний — торец на рис. 514 (низ передней грани h −50, низ −183)
Z_EDGE = Z_D - 0.048                                   # задняя кромка плит между щеками — рис. 514 (z от D −41…−56)
POCKET3 = [(-0.010, 0.0570), (0.0470, 0.0570), (0.0600, 0.0700)] + [(0.0760 + 0.0160 * math.cos(math.radians(q)), 0.0710 + 0.0160 * math.sin(math.radians(q))) for q in range(180, -1, -15)] + [(0.0920, 0.0246), (0.1390, 0.0246)]   # F-F: место проушины цилиндра (r, h)


def _rbq(a, b, a0, a1, b0, b1, R):
    """Прямоугольник a0…a1 × b0…b1 со своим радиусом у каждого угла: R = (a−b−, a−b+, a+b−, a+b+)."""
    da, db = a - 0.5 * (a0 + a1), b - 0.5 * (b0 + b1); r = np.where(da < 0, np.where(db < 0, R[0], R[1]), np.where(db < 0, R[2], R[3])); qa, qb = np.abs(da) - 0.5 * (a1 - a0) + r, np.abs(db) - 0.5 * (b1 - b0) + r
    return np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r


def cross_fn(P):
    """Поле коробки: P — (x, h от Y_LINK, z). Литой корпус с тремя парами щёк сзади, полый, торцы открыты: рукава от |x| 0,369 до башен отлиты с башнями (hd785_frame_v3, рис. 515)."""
    x, h, z = P.T; ax, ah = np.abs(x), np.abs(h); xp, zp = CYL_PIN
    r3 = np.hypot(ax - xp, z - zp); r4 = np.hypot(x, z - zp)
    tong = np.minimum(np.minimum(r3 - 0.0645, _rb2(ax, z, xp, 0.5 * (zp + ZR) + 0.02, 0.080, 0.5 * (ZR - zp) + 0.02, 0.02)), r4 - 0.076)
    tong = HSF._rmin(tong, np.maximum(ax - xp, np.maximum(Z_EDGE - z, z - ZR - 0.040)), 0.030)                       # между щеками плиты сплошные до Z_EDGE
    s = SD.smax(HSF._rmin(_rbq(h, z, H0, H1, ZR, ZF, (R_RB, R_FB, 0.030, 0.030)), SD.extrude(tong, h, -0.126, H1, 0.006), 0.030), ax - XB, 0.0)
    # места проушин цилиндров (F-F) и ступицы рычага (D-D); свободный сектор хода гильзы наружу
    q3 = np.c_[r3, ah]; s3 = SD.poly2d(q3, POCKET3 + [(0.1390, -0.050), (-0.010, -0.050)])
    fan = SD.poly2d(np.c_[ax, z], [(xp, zp + 0.02), (xp + 0.02, zp - 0.02), (0.70, zp + 0.115), (0.70, zp - 0.3), (xp, zp - 0.3)]) - 0.050
    fan = np.maximum(np.maximum(fan, ah - 0.074), -np.maximum(r3 - 0.0470, 0.0575 - ah)); s4 = np.maximum(r4 - 0.098, ah - 0.0842)
    mid = np.maximum(np.maximum(np.maximum(ax - xp, z - ZR), ah - 0.0842), -np.maximum(r3 - 0.0600, 0.0575 - ah)); slot = np.minimum(np.minimum(s3, fan), np.minimum(s4, mid))      # между плитами щёк пусто: ход рычага ±38°
    cav = np.maximum(_rbq(h, z, H0 + WALL_B, H1 - WALL_T, ZR + WALL_S, ZF - WALL_S, (0.030, R_FB - 0.016, 0.012, 0.012)), 0.026 - slot)      # сквозная вдоль x: торцы открыты в рукава
    f = np.maximum(s, -cav)
    f = SD.smax(f, -slot, 0.004)
    pad = SD.poly2d(np.c_[x, z], PAD_D); f = SD.smin(f, np.maximum(pad + np.clip(h - H1, 0, 0.0085) - 0.0085, np.maximum(h - 0.1275, 0.100 - h)), 0.004)       # подушка над пальцем 4: верх h 127,5, склоны 45°
    f = SD.smin(f, np.maximum(r4 - 0.0745, np.maximum(-0.1275 - h, h + 0.0900)), 0.006)                                                     # снизу бобышка втулки
    f = SD.smin(f, np.maximum(SD.poly2d(np.c_[ax, z], PAD_3), np.maximum(h - 0.1226, 0.100 - h)), 0.004)                                     # подушки над пальцами 3 с хвостом под болт
    for q, w in OVALS: f = np.minimum(f, SD.extrude(SD.capsule(np.c_[x, h, 0 * x], (q, w - 0.017, 0), (q, w + 0.017, 0), 0.0150), z, ZF - 0.010, ZF + 0.014, 0.004))
    for a, b in EAR_PADS: f = np.minimum(f, SD.extrude(_rb2(x, h, 0.5 * (a + b), 0.025, 0.5 * (b - a), 0.035, 0.022), z, ZF - 0.010, ZF + 0.008, 0.003))
    ear = np.maximum(SD.poly2d(np.c_[z, h], EAR), -(np.hypot(z - ZF - 0.062, h - 0.003) - 0.0150)); f = SD.smin(f, SD.extrude(ear, ax, EAR_X - 0.0085, EAR_X + 0.0085, 0.003), 0.006)         # ушки на передней стенке
    for q, w in HYD_BOSS:                                                                                                                    # бобышки М10 под трубопровод
        r = np.hypot(x - q, z - w); f = SD.smin(f, SD.extrude(r - 0.013, h, H1 - 0.005, H1 + 0.025, 0.001), 0.004)                    # резьбовые отверстия — вычитанием после сетки (поле с шагом 4,2 мм давало рваную стенку)
    bar = _bar(P); f = np.minimum(f, bar)                                                                                                    # колодка смазки у пальца 4 — место ОЦЕНКА
    # расточки, приливы и резьба стопорных болтов
    f = np.maximum(f, -(r4 - 0.0380)); f = np.maximum(f, -(r3 - 0.0320))
    r = np.hypot(ax - xp, z - zp - 0.060); top = T3 + 0.0135; f = np.minimum(f, np.maximum(r - PAD_R, np.maximum(h - top, H1 - 0.012 - h))); f = SD.smin(f, np.maximum(r - 0.0195, np.maximum(h - 0.1295, H1 - 0.012 - h)), 0.003); f = np.maximum(f, -np.maximum(r - 0.0062, top - 0.030 - h))
    r = np.hypot(x - 0.095, z - zp); bot = -(T4 + 0.0158 + 0.002); f = np.minimum(f, np.maximum(r - PAD_R - 0.004 * (h > 0.0006 - T4), np.maximum(bot - h, h + 0.110))); return np.maximum(f, -np.maximum(r - 0.0062, h - bot - 0.030))


PAD_D = SD.hull_circles([(0.0, Z_D, 0.071)] + [(q, Z_D + 0.141, 0.030) for q in (-0.044, 0.044)], 60)                                    # рис. 514: верх подушки x ±74, перед D + 171, сзади R 71
PAD_3 = SD.hull_circles([(0.231, Z_D, 0.052), (0.231, Z_D + 0.060, 0.032)], 48)
EAR = SD.hull_circles([(ZF + 0.062, 0.003, 0.037), (ZF - 0.010, 0.052, 0.012), (ZF - 0.010, -0.026, 0.012)], 48)                             # ушко (z, h): вылет 99, отверстие Ø30 в 62 от стенки
BAR = ((0.079, 0.108), (0.083, 0.225), (Z_D - 0.028, Z_D - 0.004), (0.190, 0.141))                                                           # колодка 28 × 24 × 142 (x; h; z) и высоты двух резьбовых отверстий — рис. 514


def _bar(P):
    x, h, z = P.T; (a, b), (c, d), (e, g), hs = BAR; f = SD.box(P, (0.5 * (a + b), 0.5 * (c + d), 0.5 * (e + g)), (0.5 * (b - a), 0.5 * (d - c), 0.5 * (g - e)), 0.002)
    for q in hs: f = np.maximum(f, -np.maximum(np.hypot(h - q, z - 0.5 * (e + g)) - 0.0043, b - 0.018 - x))
    return f


T3, T4 = 0.1330, 0.1395           # флажки: низ флажка пальца 3 над серединой (F-F), верх флажка пальца 4 под серединой (D-D)


def build_steer_cross(coll, M):
    """Коробка рычага трапеции — рис. 515 (J3630-009002), деталь D, разрезы D-D и F-F: литой короб с щеками под пальцы днищ цилиндров (3, сверху) и палец рычага (4, снизу);
    втулки рамы J3100-118001: 561-40-41120 ×2, 561-40-61330 ×4; пальцы 561-40-61570 ×2, 561-40-61522; шайба-плита 561-40-41140, стопорное кольцо 04064-05520,
    пыльники 561-40-61631 ×4, стопорные болты 01010-81425 с шайбами 569-40-61710 ×3."""
    ST = M["steel"]; O = Vector((0.0, Y_LINK, 0.0))
    bm = SD.Grid((0, 0, 0), np.eye(3), (-XB - 0.009 - GS, H0 - 0.002 - GS, 2.566 - GS), (XB + 0.009, 0.232, ZF + 0.104), 0.0042).mesh_fn(cross_fn)
    for v in bm.verts: v.co = Vector(B(v.co.x, Y_LINK + v.co.y, v.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    import hd785_hyd_lib as HL
    v0 = bm.calc_volume()
    for q, w in HYD_BOSS:                                  # M10 × 43 глухие, с фаской
        HL.cut(bm, [HL.lathe(bmesh.new(), (q, Y_LINK + H1 + 0.026, w), (0, -1, 0), [(0, 0), (0.0056, 0), (0.0056, 0.001), (0.0043, 0.0023), (0.0043, 0.044), (0, 0.044)], 32, False)])
    if not 3.0e-6 < v0 - bm.calc_volume() < 8.0e-6: raise ValueError('коробка рычага: отверстия М10 — объём %.6f → %.6f' % (v0, bm.calc_volume()))
    _mk(_finish(_mesh_obj('frame_steer_cross', bm), coll, ST, 0.0, smooth_angle=50.0), 'frame_steer_cross', NO_PN % 'коробка рычага трапеции на раме, рис. 515 деталь D')
    for sx in (1, -1):                                     # стык коробки с рукавами башен
        bm = bmesh.new()
        SD.bead(bm, [Vector(B(sx * XB, Y_LINK + a, b)) for a, b in [(H1 - 0.03, ZF)] + [(H0 + R_FB - R_FB * math.sin(math.radians(q)), ZF - R_FB + R_FB * math.cos(math.radians(q))) for q in range(0, 91, 10)] + [(H0, ZR + R_RB)]], 0.006)
        SD.bead(bm, [Vector(B(sx * XB, Y_LINK + H1 + 0.0005, z)) for z in (ZF - 0.03, ZR + 0.03)], 0.006)
        _mk(_finish(_mesh_obj('weld', bm), coll, ST, 0.0, smooth_angle=60.0), 'weld', NO_PN % 'сварные швы коробки рычага')
    C4 = Vector((0.0, Y_LINK, Z_D)); HW._fig('J3100-118001')
    for sg in (1, -1):                                     # 561-40-41120: бурт Ø150 × 7,4 к бурту втулки рычага, труба Ø75 до 125,5 (D-D)
        t = lambda v: sg * v
        _mk(_rev(coll, 'bushing', [(0.0302, t(0.0815)), (0.0350, t(0.0767)), (0.0745, t(0.0767)), (0.0745, t(0.0839)), (0.0378, t(0.0839)), (0.0378, t(0.1255)), (0.0302, t(0.1255))], C4, Y, ST, 64), 'bushing', '561-40-41120')
    HW._fig('J3630-009002')
    # палец 4 — снизу: флажок с болтом в сторону +x (план [159]: x 0,10), сверху шайба-плита 10 и стопорное кольцо 9
    flag_pin(coll, M, 'pin_D', '561-40-61522', C4, -Y, 0.0299, T4, None, X, 0.095, th=0.0158, w=0.0375, grease=False,
             tip=[(0, -0.0600), (0.0040, -0.0600), (0.0040, -0.1424), (0.0275, -0.1424), (0.0299, -0.1400), (0.0299, -0.1362), (0.0285, -0.1362), (0.0285, -0.1318), (0.0299, -0.1318)])   # канал смазки сверху, канавка кольца 9
    _ring(coll, ST, 'plate_D', '561-40-41140', C4, Y, 0.0505, 0.0302, 0.1272, 0.1316, seg=48)
    _ring(coll, ST, 'snapring', '04064-05520', C4, Y, 0.0360, 0.0287, 0.1322, 0.1358, seg=40)
    for sx in (1, -1):                                     # пальцы 3 — сверху, болт вперёд
        Cp = Vector((sx * CYL_PIN[0], Y_LINK, CYL_PIN[1]))
        flag_pin(coll, M, 'pin_cyl', '561-40-61570', Cp, Y, 0.02495, T3, T3 - 0.2450, Z, 0.0601)
        HW._fig('J3100-118001')
        for q in (1, -1): collar_bush(coll, M, Cp, Y, q, L=0.0480, t0=0.0575)
        HW._fig('J3630-009002')
        for q in (1, -1): _cup(coll, M, '561-40-61631', Cp, Y, q, CUP_50, Ae=eye_axis(Cp, HSF.joints('L' if sx > 0 else 'R')['CYL']))
    return coll


# ---------------------------------------------------------------- центральный рычаг и тяги
# Все таблицы — docs/measure/steering_trapezoid_shape.md, мм: d — назад от оси пальца D, x — вбок, h — от середины рычага
ARM_W = ((0, 60), (330, 60), (362, 65.5), (396, 79), (430, 95.5), (455, 110), (477, 128), (495, 145), (513, 166))           # полуширина по кромке верха: замеры сглажены, отход не больше 3 мм
ARM_RE = 6.5                                               # скругление кромок плеча (5…8, ОЦЕНКА)
TROUGH = ((151, 0), (150, 13), (145, 26), (134.5, 40), (125.7, 46.6), (115, 53.4), (103, 60), (94, 67), (88, 68.7))      # желоб прорези под тягу: r от пальца, |h| — E-E
WINDOW = ((0, 462), (24, 474), (52, 496), (64, 513), (72, 535), (68, 552), (56, 567), (45, 574))                         # окно в щеках (x, d), дальше прямая d 574
D_TIE, D_REAR, H_CHEEK = 595.0, 649.0, 88.9                 # ось пальцев тяг, задняя кромка между проушинами, наружная грань щеки


def _spl(T, n=6):
    """Гладкая кривая через точки таблицы (монотонный Эрмит по длине хорды)."""
    from scipy.interpolate import PchipInterpolator as PC
    T = np.array(T, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(T, axis=0).T))]; q = np.unique(np.concatenate([np.linspace(a, b, n + 1) for a, b in zip(s, s[1:])])); return [tuple(v) for v in np.c_[PC(s, T[:, 0])(q), PC(s, T[:, 1])(q)]]


def rychag_fn(P):
    """Поле рычага 561-40-81210 в мм: P — (x, h, d). Ступица, полое плечо, развилка: щёки, проушины с приливами болтов, желоба под тяги, окно — D-D, E-E, план [159], рис. 514."""
    x, h, d = P.T; ax, ah = np.abs(x), np.abs(h); XT = X_TIE_IN * 1e3; rmin, rmax = HSF._rmin, HSF._rmax
    r0 = np.hypot(x, d); re = np.hypot(ax - XT, d - D_TIE); bx, bd = XT - TIE_BOLT[0] * 1e3, D_TIE - TIE_BOLT[1] * 1e3; rb = np.hypot(ax - bx, d - bd); Q = np.c_[ax, d]
    # наружная форма: план плеча с щеками, верх и низ с уклоном 3,2° до d 473
    f = rmax(SD.poly2d(Q, ARM_PLAN) - ARM_RE, ah - np.where(d < 465, 66.9 + 0.0554 * (np.clip(d, 0, 465) - 75) + 0.40, H_CHEEK), ARM_RE)
    eye = SD.poly2d(Q, SD.hull_circles([(XT, D_TIE, 54.7), (bx, bd, 20.6)], 72)); f = rmin(f, SD.extrude(eye, h, -107.4, 107.4, 4.0), 12.0)
    f = rmin(f, SD.extrude(r0 - 75.0, h, -T_HUB * 1e3, T_HUB * 1e3, 1.5), 10.0); f = np.maximum(f, np.where(r0 < 78, ah - T_HUB * 1e3, -1e3))
    f = rmin(f, SD.extrude(np.hypot(x, d - 417.0) - np.interp(h, [84, 104], [17.0, 14.5]), h, 70.0, 104.0, 1.5), 5.0)                          # бобышка хомута трубок смазки
    # пустоты: желоба с просветом между щеками, окно, полость плеча
    slot = np.minimum(SD.poly2d(np.c_[re, ah], SLOT), SD.extrude(SD.poly2d(Q, GAP), h, -68.7, 68.7, 0.0)); win = SD.poly2d(Q, WIN)
    cav = rmax(rmax(SD.poly2d(Q, ARM_PLAN) - ARM_RE + 20.0, ah - (66.9 + 0.0554 * (np.clip(d, 0, 473) - 75) - 20.0), 14.0), np.maximum(d - 440.0, 75.0 - r0), 14.0)
    cav = rmax(cav, np.maximum(20.0 - slot, 20.0 - win), 12.0)
    f = np.maximum(f, -cav); f = rmax(f, -slot, 3.0); f = rmax(f, -win, 3.0)
    f = np.maximum(f, -(np.hypot(h, d - 195.0) - np.interp(ax, [44, 60], [13.0, 20.0])))                                                      # отверстия в бортах: Ø40 снаружи, Ø26 внутри (ОЦЕНКА)
    f = np.maximum(f, -np.maximum(np.hypot(x, d - 417.0) - 4.3, 84.0 - h))
    f = np.maximum(f, -(r0 - np.maximum(37.9, 49.0 - (T_HUB * 1e3 - ah)))); f = np.maximum(f, -(re - 32.0))                                  # расточки; у ступицы заход 45° до r 49
    f = rmin(f, SD.extrude(rb - 20.6, h, 88.0, 116.4, 1.0), 2.0); f = np.minimum(f, SD.extrude(rb - PAD_R * 1e3, h, 110.0, T_TIE * 1e3 + 13.5, 0.8)); f = np.maximum(f, -(re - 32.0 - 0.0)); return np.maximum(f, -np.maximum(rb - 6.2, 95.0 - h))


T_TIE = 0.1176                                             # низ флажка пальца тяги над серединой — разрез E-E
TIE_BOLT = (0.060 * math.sin(math.radians(6.2)), 0.060 * math.cos(math.radians(6.2)))      # болт флажка вдоль линии E-E (6,2° к оси машины)


def _arm_plan():
    """План плеча с щеками (ax ≥ 0), сжатый на ARM_RE: кромка верха по таблице, дальше касательно к приливу болта и проушине, сзади прямая d 649."""
    XT = X_TIE_IN * 1e3; bx, bd = XT - TIE_BOLT[0] * 1e3, D_TIE - TIE_BOLT[1] * 1e3; T = [(w, d) for d, w in ARM_W if d <= 495]
    H = [q for q in SD.hull_circles([(XT, D_TIE, 54.7 - ARM_RE), (bx, bd, 20.6 - ARM_RE)], 72)]; j = max(range(len(H)), key=lambda i: H[i][0]); H = H[j:] + H[:j]; A = np.array(H)
    up = [q for q in H if q[0] > bx + 3 and q[1] <= D_TIE]; up.sort(key=lambda q: q[1]); dn = [q for q in H if q[1] > D_TIE and q[0] > XT]; dn.sort(key=lambda q: q[1]); lim = D_REAR - ARM_RE
    return [(-200, 0)] + _spl([(w - 0.5, d) for w, d in T] + [(163.0, 516.0)], 5) + up + [q for q in dn if q[1] < lim] + [(XT, lim), (-200, lim)]


ARM_PLAN = _arm_plan()
SLOT = [(-300, 57.0), (41, 57.0), (60.8, 68.5)] + _spl(TROUGH[::-1], 4) + [(151, -60), (-300, -60)]                                          # r от пальца, |h|: у пальца бобышка h 56,8 с конусом
WIN = [(-200, 462)] + _spl(WINDOW, 5) + [(-200, 574)]
GAP = [(-200, 462)] + _spl(WINDOW[:4], 5) + [(100, 520), (100, 760), (-200, 760)]                                                           # между щеками от передней кромки окна назад — открыто (рис. 514)


def tie_fn(L):
    """Поле поковки тяги 561-40-81410 в мм: P — (a вдоль от внутреннего пальца, w поперёк, c вдоль оси проушин); упор — у наружной головки, в сторону +w."""
    def fn(P):
        a, w, c = P.T; q = np.minimum(a, L - a); r = np.hypot(q, w); R = R_TIE * 1e3 - 3.7 * (c / 39.0) ** 2; rmin, rmax = HSF._rmin, HSF._rmax
        head = rmax(r - R, np.abs(c) - 39.0, 3.0); rod = rmax(np.hypot(w, c) - np.interp(q, [0, 81, 100], [41.0, 41.0, R_ROD * 1e3]), 77.0 - r, 3.0); f = rmin(head, rod, 3.0)      # шейка r 41 выше торца головки (39): начинается за кромкой пыльника
        rs, th = np.hypot(a - L, w), np.degrees(np.abs(np.arctan2(a - L, w))); st = np.maximum(np.maximum(rs - HSF.STOP['r'] * 1e3, (th - HSF.STOP['half']) * np.maximum(rs, 60) * 0.01745), np.maximum(-9.65 - c, c - np.interp(rs, [87, 112], [17.0, 9.65])))
        return rmin(f, np.maximum(st, 70.0 - rs), 3.0)
    return fn


def build_steer(coll, M):
    """Центральный рычаг и поперечные тяги — рисунок J3630-009001."""
    ST, RB = M["steel"], M["rubber"]; HW._fig('J3630-009001')
    bm = SD.Grid((0, 0, 0), np.eye(3), (-0.236 - GS, -0.109 - GS, -0.078 - GS), (0.236, 0.1335, 0.653), 0.0022).mesh_fn(rychag_fn, 1e3)
    for v in bm.verts: v.co = Vector(B(v.co.x, Y_LINK + v.co.y, Z_D - v.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _mk(_finish(_mesh_obj('rychag', bm), coll, ST, 0.0, smooth_angle=50.0), 'rychag', '561-40-81210')
    C4 = Vector((0.0, Y_LINK, Z_D))
    for sg in (1, -1):                                     # втулки с широким буртом 561-40-41130: бурт Ø150 × 7,3 между ступицей и буртом втулки рамы, в торце гнездо пыльника (D-D)
        t = lambda v: sg * v
        _mk(_rev(coll, 'bushing', [(0.0302, t(0.0125)), (0.0376, t(0.0125)), (0.0376, t(T_HUB + 0.0002)), (0.0745, t(T_HUB + 0.0002)), (0.0745, t(0.0765)), (0.0368, t(0.0765)), (0.0368, t(0.0719)), (0.0302, t(0.0719))],
                 C4, Y, ST, 48), 'bushing', '561-40-41130')
        _ring(coll, RB, 'dustseal', '07145-00060', C4, Y, 0.0366, 0.0301, *ring_len(0.0721, 0.0764, sg), rho=RUBBER, seg=48)
    for side in ('R', 'L'):
        sx = HSF.SIDE[side]['sx']; J = HSF.joints(side); Ci = Vector((sx * X_TIE_IN, Y_LINK, Z_TIE_IN)); Co = Vector(J['TIE']); ax_ = (Co - Ci).normalized()
        HSF.flag_pin_50(coll, M, Ci, Y, T_TIE, X * (-sx * TIE_BOLT[0]) + Z * TIE_BOLT[1])
        for q in (1, -1):
            collar_bush(coll, M, Ci, Y, q); _cup(coll, M, '561-40-61631', Ci, Y, q, CUP_50, Ae=eye_axis(Ci, Co))
        # тяга в сборе 561-84-83550: оси проушин — поперёк тяги, наклон шара на пальцах до 6°
        up = (Y - ax_ * ax_.y).normalized()
        fw = up.cross(ax_).normalized(); fw = fw if fw.z > 0 else -fw; L = (Co - Ci).length
        bm = SD.Grid((0, 0, 0), np.eye(3), (-0.089 - GS, -0.089 - GS, -0.041 - GS), (L + 0.089, 0.119, 0.043), 0.0030).mesh_fn(tie_fn(L * 1e3), 1e3)
        for v in bm.verts: v.co = Vector(B(*(Ci + ax_ * v.co.x + fw * v.co.y + up * v.co.z)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); rod = _finish(_mesh_obj('tyaga', bm), coll, ST, 0.0, smooth_angle=50.0)
        for C, Ap in ((Ci, Y), (Co, kp_axis(sx))): cut(rod, pin_eye(coll, M, C, up, Ap, R_TIE, '04071-00110', bore=True))
        _mk(rod, 'tyaga', '561-40-81410')                             # поковка с проушинами — одна деталь; труба или пруток — НЕТ ДАННЫХ
    import hd785_steer_cyl as HSC                                     # гидроцилиндры поворота (каталог H3410-036001/003)
    HSC.build_steer_cyl(coll, M)
    return coll
