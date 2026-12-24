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

Длина по пальцам в среднем положении — 1,43 м (лист 9JY03190: 1,427), торец головки в 0,733 м от пальца днища — план того же листа (22.12.2026; было 1,39 / 0,711).
Поршень при прямых колёсах стоит в T_NEUT от упора втягивания: ход −256 / +187 мм (колесо 41° / 30,7°) укладывается в 475 мм мануала с запасом 10 / 22 мм.
ОЦЕНКА (в источниках нет):
наружный Ø гильзы 122, размеры головки, поршня, уплотнений.
Позиции 2, 28–36 и рукава H3410-036002/004/006 — hd785_hyd_crossover.py (22.12.2026: прежние трубки на передней стороне гильзы удалены). Резьбы не построены.
Шток показан в среднем положении хода (колёса прямо). Координаты — машинные, масса — объём × плотность.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mlib import *  # noqa: F401,F403,E402
import hd785_susp_front as HSF  # noqa: E402
import hd785_steer_front as HST  # noqa: E402
from hd785_susp_front import pin_eye, _ring, _rev, _mk, _torus, _fasten, _hole, _union, RUBBER, STEEL  # noqa: E402

HW = HSF.HW
HSF.BOLT['01010-80820'] = 'M8'; HSF.WASH['01643-50823'] = 'M8'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
O = Vector((0, 0, 0))
BORE, ROD, RO = 0.055, 0.035, 0.061          # радиусы: гильза Ø110 (мануал), шток Ø70 (мануал), наружный Ø122 — ОЦЕНКА под массу 45 кг
STROKE = 0.475                               # ход (мануал)
T_BOT = 0.107                                # внутреннее дно гильзы от оси пальца днища: торец головки 0,733 м по [159] минус ход, поршень и головка
T_NEUT = 0.266                               # поршень от дна гильзы при прямых колёсах (середина хода 0,2375 не подходит: втягивание 0,256)
PIST_W = 0.06                                # ширина поршня — ОЦЕНКА
T_HEAD = T_BOT + STROKE + PIST_W             # внутренний торец головки: 0,642
T_END = T_HEAD + 0.055                       # торец гильзы: 0,697
T_FL = T_END + 0.036                         # наружный торец головки: 0,733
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


def cyl_axes(P1, P2, U=None):
    """Матрица цилиндра (каноническая ось x → P1P2, ось проушин y — ближайшая к вертикали) и перевод машинного направления в канонические оси. В поворот колёс
    меняется только P2: проушины цилиндра поперёк него, наклон к пальцам берут шары втулок."""
    A = (Vector(P2) - Vector(P1)).normalized(); U = Vector(Y if U is None else U); U = (U - A * A.dot(U)).normalized(); W = A.cross(U)
    return _canon_matrix(P1, A, U), lambda v: Vector((Vector(v).dot(A), Vector(v).dot(U), Vector(v).dot(W)))


def build_one(coll, M, side):
    ST, RB = M["steel"], M["rubber"]
    F = FIGS[side]; HW._fig(F['fig'])
    sx = HSF.SIDE[side]['sx']; J = HSF.joints(side)
    P2 = Vector(J['CYL'])
    P1 = Vector((sx * HST.CYL_PIN[0], HST.CYL_Y, HST.CYL_PIN[1]))   # палец на раме, вертикальный (F-F)
    L = (P2 - P1).length; T, loc = cyl_axes(P1, P2)
    t_p0 = T_BOT + T_NEUT                        # поршень при прямых колёсах
    t_p1 = t_p0 + PIST_W
    before = set(coll.objects)
    # ---------------- 1: цилиндр 707-11-11E21 — проушина днища + гильза + бобышки портов (одна деталь)
    eye = pin_eye(coll, M, O, Y, loc(Y), HST.R_CYL_BASE, '04065-01104', lug=loc(Z))          # серповидный упор — вперёд, в паз коробки (F-F); втулка 4, кольца 5 ×2, 6 ×2
    barrel = _rev(coll, 'tmp', [(0, 0.076), (RO, 0.076), (RO, T_END), (BORE, T_END), (BORE, T_BOT), (0, T_BOT)], O, X, ST, 32)
    # бобышки портов — на ЗАДНЕЙ стороне гильзы (рис. 390 / 391, 9JY03190, 9JY03222); до 22.12.2026 стояли спереди
    Rl = Matrix.Rotation(math.radians(-90.0 * sx), 4, 'X')
    Hd = Vector((0, 0, -float(sx)))                                   # направление «от гильзы» после поворота (каноническое)
    bosses = []
    # рис. 390 / 392: у днища — круглая бобышка с гнездом M24 × 1,5 под угольник 30; у головки — высокий блок, из него к днищу торчит наружный конец ORFS
    # под гайку трубки 28 (кольцо 2). Высота оси конца — H_TB hd785_hyd_crossover (план 9JY03222); Ø42 бобышки — рис. 390 (27 пкс при k 0,52), ±3
    import hd785_hyd_crossover as HX, hd785_hyd_lib as HL
    TB1, TB2, T_ST = 0.14, 0.60, 0.555; HB = 0.089; HT = HX.H_TB
    bosses.append(_rev(coll, 'tmp', [(0, RO - 0.004), (0.021, RO - 0.004), (0.021, HB - 0.0015), (0.0195, HB), (0, HB)], X * TB1, Hd, ST, 40))
    h2 = HT + 0.020 - (RO - 0.004); bx = box(coll, 'tmp', (0.04, h2, 0.04), (TB2, RO - 0.004 + h2 / 2, 0.0), ST, bevel=0.0)
    bx.matrix_world = Rl @ bx.matrix_world; bosses.append(bx)
    cyl = _union([barrel, eye] + bosses)
    bs = bmesh.new(); bs.from_mesh(cyl.data); bmesh.ops.remove_doubles(bs, verts=bs.verts[:], dist=2e-6); v0 = bs.calc_volume(); lt = lambda p, a, pr, n: HL.lathe(bmesh.new(), p, a, pr, n, False)
    HL.cut(bs, [lt(X * TB1, Hd, [(0, HB + 0.001), (0.01375, HB + 0.001), (0.01375, HB), (0.0122, HB - 0.0024), (0.01149, HB - 0.0026), (0.01149, HB - 0.0175), (0.006, HB - 0.0175), (0.006, BORE - 0.005), (0, BORE - 0.005)], 40),
                lt(X * TB2, Hd, [(0, BORE - 0.005), (0.006, BORE - 0.005), (0.006, HT + 0.003), (0, HT + 0.003)], 24),
                lt(X * (TB2 - 0.021) + Hd * HT, X, [(0, 0), (HL.ORFS[6][3] / 2000.0, 0), (HL.ORFS[6][3] / 2000.0, 0.0225), (0, 0.0225)], 28)])
    dv = (v0 - bs.calc_volume()) * 1e6                                # ≈ 7,6 + 1,9 (порт 1), 6,3 + 3,2 (порт 2)
    if any(not e.is_manifold for e in bs.edges) or not 10.0 < dv < 26.0: raise ValueError('цилиндр поворота: порты вырезаны неверно, %.1f см³' % dv)
    HL.orfs_face(bs, X * T_ST + Hd * HT, -X, 6, TB2 - 0.020 + 0.0005 - T_ST - HL.ORFS[6][5] / 1000.0); bs.to_mesh(cyl.data); bs.free()
    _mk(cyl, 'steer_cyl', '707-11-11E21')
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
    # ---------------- 3: шток 707-58-70A31 (хвостовик Ø50 под поршень и гайку) — проушина добавляется после поворота
    rod = _rev(coll, 'tmp', [(0, t_p0 - 0.03), (0.025, t_p0 - 0.03), (0.025, t_p1), (ROD, t_p1), (ROD, L - 0.03), (0, L - 0.03)], O, X, ST, 32)
    # проушина штока — поперёк цилиндра, шар втулки — на пальце рычага кулака (ось шкворня)
    eye_o = pin_eye(coll, M, X * L, Y, loc(HST.kp_axis(sx)), HST.R_CYL_ROD, '04065-01104')       # втулка 7, кольца 8 ×2, 9 ×2
    cut(rod, _rev(coll, 'tmp_cut', [(0, -0.5), (0.070, -0.5), (0.070, 0.5), (0, 0.5)], X * L, Y, ST, 48))       # R 70 — внутри стенки проушины 55…78,5
    _mk(_union([rod, eye_o]), 'piston_rod', '707-58-70A31')
    for o in [o for o in coll.objects if o not in before]:
        o.matrix_world = T @ o.matrix_world
    return L


def build_steer_cyl(coll, M):
    """Два цилиндра и их трубки: позиции 2, 28–36 (угольник, трубки с фланцами, плита, скобы) строит hd785_hyd_crossover.build_cyl_tubes по этим же точкам."""
    L = {s: build_one(coll, M, s) for s in ('L', 'R')}
    import hd785_hyd_crossover as HX
    HX.build_cyl_tubes(coll, M)
    return L
