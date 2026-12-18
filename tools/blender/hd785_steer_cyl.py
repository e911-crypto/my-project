"""Гидроцилиндры поворота HD785-7 — каталог LinkOne:
  H3410-036001 «Steering Cylinder, L.H.» (цилиндр в сборе 707-00-0J752, рисунок JY028282),
  H3410-036003 «Steering Cylinder, R.H.» (тот же цилиндр, другие трубки/угольник/плита).
Данные мануала (SRU05900/05913/05952): поршневой, двустороннего действия, 2 шт., Ø110 × ход 475 мм; шток Ø70
(зазор шток–втулка, норматив 70); пальцы Ø50 (опорные оси штока и днища); масса цилиндра в сборе 45 кг;
гайка поршня — под ключ 80 мм, момент 3,97 ± 0,40 кН·м; головка цилиндра 932 ± 93 Н·м.
Установка (мануал, «Снятие и установка»): днище — на пальце рамы 561-40-61570, головка штока — на пальце рычага
поворотного кулака 561-40-61531, с резиновыми чехлами сверху и снизу.

Состав одной стороны (поз. каталога): 1 цилиндр (гильза с проушиной и бобышками портов), 3 шток с проушиной,
4/7 втулки 07137-05008, 5/8 стопорные кольца 04065-01104 ×4, 6/9 кольца 07000-53050 ×4, 10 головка, 11 плита,
12 кольцо, 13 пыльники ×3, 14 пыльник, 15 кольцо 07000-52110, 16 уплотнение штока, 17 буферное кольцо, 18 опорное
кольцо, 19 кольцо 07000-52105, 20 втулка, 21 стопорное кольцо, 22/23 болты M8×20 с шайбами ×6, 24 поршень,
25 поршневое кольцо, 26 кольцо износа, 27 гайка, 28/29 трубки, 30 угольник, 31 плита трубок, 2/32 кольца
02896-51018, 33 хомуты-скобы ×2, 34/35 шайбы и гайки ×4, 36 кольцо 07002-52434.

Масса в модели ≈ 62 кг против 45 кг по мануалу: длина по пальцам 1,39 м (было 1,18) задана компоновкой — днище на пальце 3
коробки рычага x ±0,25 по рис. 515, деталь D (18.12.2026), шток длиннее на 0,23 м — ОЦЕНКА.
ОЦЕНКА (в источниках нет): длина по пальцам в среднем положении (задаётся узловыми точками), «мёртвая» длина,
наружный Ø гильзы 126, размеры головки, поршня, уплотнений, проушин, трасса трубок и место плиты 31.
Не построены: рукава и разъёмные фланцы H3410-036002/004 (к плите 31), резьбы.
Шток показан в среднем положении хода (колёса прямо). Координаты — машинные, масса — объём × плотность.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_susp_front as HSF  # noqa: E402
import hd785_steer_front as HST  # noqa: E402
from hd785_susp_front import _ring, _rev, _mk, _torus, _fasten, _hole, _union, RUBBER, STEEL  # noqa: E402

HW = HSF.HW
HSF.BOLT['01010-80820'] = 'M8'; HSF.WASH['01643-50823'] = 'M8'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
O = Vector((0, 0, 0))
BORE, ROD, RO = 0.055, 0.035, 0.061          # радиусы: гильза Ø110 (мануал), шток Ø70 (мануал), наружный Ø122 — ОЦЕНКА под массу 45 кг
STROKE = 0.475                               # ход (мануал)
T_BOT = 0.085                                # внутреннее дно гильзы от оси пальца днища — ОЦЕНКА
PIST_W = 0.06                                # ширина поршня — ОЦЕНКА
T_HEAD = T_BOT + STROKE + PIST_W             # внутренний торец головки: 0,620
T_END = T_HEAD + 0.055                       # торец гильзы: 0,675
T_FL = T_END + 0.036                         # наружный торец головки: 0,711
FIGS = {'L': dict(fig='H3410-036001', t28='707-86-68080', t29='707-86-68090', elbow='02782-1062A', plate='707-88-02401'),
        'R': dict(fig='H3410-036003', t28='707-86-68100', t29='707-86-68110', elbow='02782-10628', plate='707-88-03690')}


def _canon_matrix(P1, A, U=None):
    """Канонические оси (цилиндр вдоль машинной x из начала координат, y — ось пальцев) → машина: x → A, y → U ⊥ A,
    начало → P1. Матрица ортонормальная: сдвиг (shear) Blender в matrix_world не хранит (шток уходил на 6 см вниз)."""
    A = Vector(A).normalized()
    U = Vector(Y if U is None else U)
    U = (U - A * A.dot(U)).normalized()
    W = A.cross(U).normalized()                  # образ машинной z
    Bv = lambda v: Vector(B(v.x, v.y, v.z))
    cx, cy, cz = Bv(A), -Bv(W), Bv(U)            # столбцы: образы осей Blender X (=x), Y (=−z), Z (=y)
    Mx = Matrix(((cx.x, cy.x, cz.x, 0), (cx.y, cy.y, cz.y, 0), (cx.z, cy.z, cz.z, 0), (0, 0, 0, 1)))
    return Matrix.Translation(Vector(B(*P1))) @ Mx


def build_one(coll, M, side):
    ST, RB = M["steel"], M["rubber"]
    F = FIGS[side]; HW._fig(F['fig'])
    sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
    P2 = Vector(J['CYL'])
    P1 = Vector((sx * HST.CYL_PIN[0], HST.CYL_Y, HST.CYL_PIN[1]))   # палец на раме — в плоскости качания рычага кулака
    L = (P2 - P1).length
    t_p0 = T_BOT + STROKE / 2                    # поршень в середине хода
    t_p1 = t_p0 + PIST_W
    before = set(coll.objects)
    # ---------------- 1: цилиндр 707-11-11E21 — проушина днища + гильза + бобышки портов (одна деталь)
    eye = HST._rod_eye(coll, M, O, 0.0, snap='04065-01104')          # втулка 4, кольца 5 ×2, 6 ×2
    barrel = _rev(coll, 'tmp', [(0, 0.052), (RO, 0.052), (RO, T_END), (BORE, T_END), (BORE, T_BOT), (0, T_BOT)], O, X, ST, 32)
    # бобышки портов, плита трубок и трубки стоят на БОКОВОЙ стороне гильзы (от стойки): сверху до лонжерона 60 мм
    Rl = Matrix.Rotation(math.radians(90.0 * sx), 4, 'X')
    Hd = Vector((0, 0, float(sx)))                                    # направление «от гильзы» после поворота (машинное)
    bosses = []
    for tb in (0.14, 0.60):                                           # порты: поршневая полость (у дна), штоковая (у головки)
        bx = box(coll, 'tmp', (0.04, 0.032, 0.04), (tb, RO - 0.004 + 0.016, 0.0), ST, bevel=0.0)
        bx.matrix_world = Rl @ bx.matrix_world
        bosses.append(bx)
    cyl = _union([barrel, eye] + bosses)
    for tb in (0.14, 0.60):
        _hole(coll, ST, cyl, Vector((tb, 0, 0)), Hd, 0.006, BORE - 0.005, RO + 0.05, 12)
    _mk(cyl, 'steer_cyl', '707-11-11E21')
    h_boss = RO - 0.004 + 0.032                                       # верх бобышки: 0,091
    # ---------------- 24–27: поршень на хвостовике штока, гайка со стороны дна
    pr = [(0.025, t_p0), (BORE - 0.0015, t_p0), (BORE - 0.0015, t_p0 + 0.012), (BORE - 0.0055, t_p0 + 0.012),
          (BORE - 0.0055, t_p0 + 0.024), (BORE - 0.0015, t_p0 + 0.024), (BORE - 0.0015, t_p0 + 0.034),
          (BORE - 0.0055, t_p0 + 0.034), (BORE - 0.0055, t_p0 + 0.052), (BORE - 0.0015, t_p0 + 0.052),
          (BORE - 0.0015, t_p1), (0.025, t_p1)]
    _mk(_rev(coll, 'piston', pr, O, X, ST, 32), 'piston', '707-36-11380')
    _ring(coll, RB, 'piston_ring', '707-44-11181', O, X, BORE, BORE - 0.0055, t_p0 + 0.012, t_p0 + 0.024, rho=RUBBER, seg=32)
    _ring(coll, RB, 'wear_ring', '07155-01125', O, X, BORE, BORE - 0.0055, t_p0 + 0.034, t_p0 + 0.052, rho=1400.0, seg=32)
    nut = _rev(coll, 'tmp', [(0, t_p0 - 0.03), (0.0462, t_p0 - 0.03), (0.0462, t_p0), (0, t_p0)], O, X, ST, 6)   # под ключ 80
    _hole(coll, ST, nut, O, X, 0.025, 0.0, 1.0)
    _mk(nut, 'piston_nut', '707-67-52030')
    # ---------------- 10: головка 707-29-11A90 (ввёрнута в гильзу), уплотнения внутри и снаружи
    hp = [(BORE, T_HEAD), (BORE, T_HEAD + 0.010), (BORE - 0.005, T_HEAD + 0.010), (BORE - 0.005, T_HEAD + 0.016),
          (BORE, T_HEAD + 0.016), (BORE, T_HEAD + 0.030), (BORE - 0.005, T_HEAD + 0.030), (BORE - 0.005, T_HEAD + 0.039),
          (BORE, T_HEAD + 0.039), (BORE, T_END), (0.070, T_END), (0.070, T_FL), (0.045, T_FL), (0.045, T_HEAD + 0.063),
          (0.039, T_HEAD + 0.063), (0.039, T_HEAD + 0.023), (0.045, T_HEAD + 0.023), (0.045, T_HEAD)]
    head = _rev(coll, 'tmp', hp, O, X, ST, 32)
    Rb = 0.060
    hb = []
    for k in range(6):
        a = math.radians(60 * k + 37)
        Ch = Vector((0, Rb * math.cos(a), Rb * math.sin(a)))
        _hole(coll, ST, head, Ch, X, 0.004, T_FL - 0.014, T_FL + 0.05, 12)
        hb.append(Ch)
    _mk(head, 'cyl_head', '707-29-11A90')
    _torus(coll, RB, 'oring', '07000-52105', O, X, BORE - 0.0025, 0.0025, T_HEAD + 0.013)                  # 19
    _torus(coll, RB, 'oring', '07000-52110', O, X, BORE - 0.0025, 0.0025, T_HEAD + 0.033)                  # 15
    _ring(coll, RB, 'backup', '707-35-11060', O, X, BORE, BORE - 0.005, T_HEAD + 0.036, T_HEAD + 0.039, rho=1400.0, seg=32)  # 18
    _ring(coll, ST, 'snapring', '707-75-70110', O, X, 0.045, ROD + 0.001, T_HEAD, T_HEAD + 0.003, seg=32)            # 21
    _ring(coll, RB, 'buffer', '707-51-70650', O, X, 0.045, ROD, T_HEAD + 0.003, T_HEAD + 0.011, rho=RUBBER, seg=32)  # 17
    _ring(coll, RB, 'rod_packing', '707-51-70730', O, X, 0.045, ROD, T_HEAD + 0.011, T_HEAD + 0.023, rho=RUBBER, seg=32)  # 16
    _ring(coll, ST, 'bushing', '707-52-90461', O, X, 0.039, ROD, T_HEAD + 0.023, T_HEAD + 0.063, rho=8800.0, seg=32)  # 20
    t = T_HEAD + 0.063
    _ring(coll, RB, 'dustseal', '707-56-70740', O, X, 0.045, ROD, t, t + 0.007, rho=RUBBER, seg=32)                  # 14
    for k in range(3):                                                                                              # 13 ×3
        _ring(coll, RB, 'dustseal', '707-56-70820', O, X, 0.045, ROD, t + 0.007 + 0.006 * k, t + 0.013 + 0.006 * k, rho=RUBBER, seg=32)
    _ring(coll, ST, 'ring', '707-88-39400', O, X, 0.045, ROD + 0.002, t + 0.025, T_FL, seg=32)                       # 12
    pl = _rev(coll, 'tmp', [(ROD + 0.001, T_FL), (0.068, T_FL), (0.068, T_FL + 0.006), (ROD + 0.001, T_FL + 0.006)], O, X, ST, 32)
    for Ch in hb:
        _hole(coll, ST, pl, Ch, X, 0.0045, 0.0, 1.0, 12)
        _fasten(coll, M, '01010-80820', '01643-50823', Ch + X * (T_FL + 0.006), X)                                   # 22, 23
    _mk(pl, 'head_plate', '707-88-04850')                                                                            # 11
    pre = set(coll.objects)
    # ---------------- 28–36: трубки, угольник, плита трубок на двух скобах
    t_pl0, t_pl1, hw = 0.34, 0.46, 0.085
    ru = RO + 0.005                                                   # скоба охватывает гильзу без зазора
    plate = box(coll, 'tmp', (t_pl1 - t_pl0, 0.008, 2 * hw), ((t_pl0 + t_pl1) / 2, RO + 0.004, 0.0), ST, bevel=0.0)
    h_top = RO + 0.008
    for tu in (0.37, 0.43):
        for sg in (1, -1):
            Cl = Vector((tu, 0, sg * ru))
            _hole(coll, ST, plate, Cl, Y, 0.0055, 0.0, 0.2, 12)
        pts = [(tu, h_top + 0.012, ru), (tu, 0.0, ru)]
        pts += [(tu, -ru * math.sin(math.radians(a)), ru * math.cos(math.radians(a))) for a in range(15, 180, 15)]
        pts += [(tu, 0.0, -ru), (tu, h_top + 0.012, -ru)]
        _mk(tube(coll, 'ubolt', pts, 0.005, ST, 12), 'ubolt', '07283-32738')                                         # 33
        for sg in (1, -1):
            Cl = Vector((tu, 0, sg * ru))
            _ring(coll, ST, 'washer', '01643-31032', Cl, Y, 0.0105, 0.0053, h_top, h_top + 0.002, seg=24)             # 34
            n = _rev(coll, 'tmp', [(0, h_top + 0.002), (0.0098, h_top + 0.002), (0.0098, h_top + 0.010), (0, h_top + 0.010)], Cl, Y, ST, 6)
            _hole(coll, ST, n, Cl, Y, 0.0053, 0.0, 0.2, 12)
            _mk(n, 'nut', '01597-01009')                                                                             # 35
    _mk(plate, 'tube_plate', F['plate'])                                                                             # 31
    hT = 0.118
    # угольник 30 в бобышке у дна + кольцо 36; трубка 29 от угольника к плите (фланец — часть трубки)
    _mk(tube(coll, 'elbow', [(0.14, h_boss, 0.0), (0.14, hT, 0.0), (0.17, hT, 0.0)], 0.009, ST, 12), 'elbow', F['elbow'])
    _torus(coll, RB, 'oring', '07002-52434', Vector((0.14, 0, 0)), Y, 0.0115, 0.0025, h_boss + 0.0025)               # 36
    _torus(coll, RB, 'oring', '02896-51018', O + Y * hT, X, 0.0105, 0.0025, 0.1726)                                    # 32
    t29 = tube(coll, 'tmp', [(0.1703, hT, 0.0), (0.30, hT, 0.03), (0.37, hT, 0.03), (0.37, h_top + 0.006, 0.03)], 0.008, ST, 12)
    f29 = box(coll, 'tmp', (0.03, 0.012, 0.03), (0.37, h_top + 0.006, 0.03), ST, bevel=0.0)
    _mk(_union([t29, f29]), 'steer_tube', F['t29'])                                                                  # 29
    # трубка 28 от бобышки у головки к плите + кольцо 2
    t28 = tube(coll, 'tmp', [(0.60, h_boss, 0.0), (0.60, hT, 0.0), (0.50, hT, -0.03), (0.43, hT, -0.03), (0.43, h_top + 0.006, -0.03)], 0.008, ST, 12)
    f28 = box(coll, 'tmp', (0.03, 0.012, 0.03), (0.43, h_top + 0.006, -0.03), ST, bevel=0.0)
    _mk(_union([t28, f28]), 'steer_tube', F['t28'])                                                                  # 28
    _torus(coll, RB, 'oring', '02896-51018', Vector((0.60, 0, 0)), Y, 0.0105, 0.0025, h_boss + 0.0025)               # 2
    for o in [o for o in coll.objects if o not in pre]:
        o.matrix_world = Rl @ o.matrix_world
    # ---------------- 3: шток 707-58-70A31 (хвостовик Ø50 под поршень и гайку) — проушина добавляется после поворота
    rod = _rev(coll, 'tmp', [(0, t_p0 - 0.03), (0.025, t_p0 - 0.03), (0.025, t_p1), (ROD, t_p1), (ROD, L - 0.20), (0.025, L - 0.17), (0.025, L), (0, L)], O, X, ST, 32)   # шейка Ø50 у проушины: зазор в наклонной вилке
    T = _canon_matrix(P1, P2 - P1, HST.kp_axis(sx))
    for o in [o for o in coll.objects if o not in before]:
        o.matrix_world = T @ o.matrix_world
    # проушина штока — в вилке рычага кулака, ось пальца наклонена вместе со стойкой (система стойки)
    before = set(coll.objects)
    yb = J['YB']
    e = (sx * HSF.RX + sx * HSF.EYE_CYL[0], yb + 0.04, HSF.FZ + HSF.EYE_CYL[1])
    Co = Vector((e[0], 0.0, e[2]))
    eye_o = HST._rod_eye(coll, M, Co, e[1], snap='04065-01104')       # втулка 7, кольца 8 ×2, 9 ×2
    oc = _rev(coll, 'tmp_cut', [(0, e[1] - 0.5), (0.05, e[1] - 0.5), (0.05, e[1] + 0.5), (0, e[1] + 0.5)], Co, Y, ST, 32)   # R 0,05 — внутри стенки проушины (0,0375…0,06): при 0,06 поверхности совпадали, лишняя «ручка»
    Mx = HSF._strut_matrix(side, False)
    for o in [o for o in coll.objects if o not in before]:
        o.matrix_world = Mx @ o.matrix_world
    cut(rod, oc)
    _mk(_union([rod, eye_o]), 'piston_rod', '707-58-70A31')
    return L


def build_steer_cyl(coll, M):
    return {s: build_one(coll, M, s) for s in ('L', 'R')}
