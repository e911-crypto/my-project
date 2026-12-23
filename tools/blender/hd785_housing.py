"""Картер маховика SAA12V140E-3 (HD785-7) — каталог A2210-003001 «Flywheel Housing» (рис. 56).

Картер 6219-21-4210, прокладка 6215-21-4810, 14 болтов 01010-61865 с шайбами 01643-31845 (изнутри в задний торец блока),
сливная пробка 07040-13316 + кольцо 07002-23334, заднее уплотнение 6219-21-4261, пробка 6136-51-4140 + шайба 07005-02216,
датчик положения 6261-81-2902 (датчик + кольцо 6271-81-9220) с болтом 01010-80820 и шайбой 01643-30823,
валоповоротное устройство 6162-23-4500 (корпус, вал, шестерня, пружина 565-62-11320, штифт 6162-23-4531, пыльник 07016-00306),
прокладка 6162-23-4941, 3 болта 01010-81030 с шайбами 01643-31032.
Форма по рисунку: колокол с прямоугольным верхом, передняя стенка с окнами и рёбрами, боковая площадка, задний фланец.
Болты, штифты, боковые площадки, окна стартеров, место датчика и проворота — замер рис. 56 (docs/measure/eng_housing_A2210.md), 22.12.2026.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_block as HB  # noqa: E402
import hd785_crank as HC  # noqa: E402
import hd785_flywheel as HFW  # noqa: E402
import hd785_rear_brake as HRB  # noqa: E402

FIG = "A2210-003001"
RHO, RHO_AL = 7850.0, 7200.0             # картер — чугун
X = Vector((1, 0, 0))
XB = HB.X_HALF                           # задний торец блока
X_F = XB + 0.001                         # передняя плоскость картера (за прокладкой)
X_W = X_F + 0.020                        # задняя плоскость передней стенки
X_R = 0.8073                              # задний фланец: обод маховика (0,700 + 0,0917) + 15,6 мм, чертёж A4H11302 (было 0,800)
R_OUT, R_CAV = 0.345, 0.312
Y_TOP, Z_TOP, Y_FLAT = 0.350, 0.300, -0.335         # Y_TOP — площадка пробки 8 на приливе; верх картера — дуга R_OUT (рис. 56; было: «короб» до y 0,360 при |z| ≤ 0,25,
                                                    # закрывал приливы блока (|z| 0,229; y 0,330) под кронштейны контроллеров рис. 141)
SHOULDER = ((0.2625, 0.2238), (0.392, 0.186))        # плечо: от дуги с уклоном 1 : 3,4 к верху боковой площадки (рис. 56: 47 мм на 161 мм)
R_SEAL = 0.106                            # расточка сальника: фланец коленвала Ø182 + сальник 15 мм на сторону (ОЦЕНКА)
# прокладка 2 рис. 56: 14 болтов и 2 штифта; левый и правый третьи болты стоят несимметрично — так на рисунке (было: |z| 0,235…0,250, все симметрично)
BOLTS = [(s * z, y) for s in (1, -1) for z, y in ((0.184, -0.137), (0.185, -0.042), (0.200, 0.096), (0.221, 0.174), (0.166, 0.235), (0.065, 0.281))] + [(0.196, 0.023), (-0.176, 0.040)]
REAR_N, REAR_R = 16, 0.339725         # резьбовые М12 под болты 32 крышки демпфера B0000-015002: SAE 0 — Ø679,45 (чертёж A4H11302: 696 пкс × 0,48779 = 339,5; было 0,335)
R_PILOT, T_PILOT = 0.32395, 0.0085     # расточка SAE 0 Ø647,7 под пилот крышки 20 демпфера
PAD_Z, PAD_Y, PAD_X = (0.300, 0.392), (-0.178, 0.186), 0.792     # боковые площадки задних кронштейнов двигателя (рис. A2250), обе стороны
MNT_B = [(x, y) for x in (0.650, 0.757) for y in (0.155, 0.003)]     # болты 01010-62050 кронштейна (x, y): рис. 174 (3,367 мм/пкс), два ряда через 107 мм, 152 мм по высоте; было 45 × 85 мм
MNT_D = [(0.650, 0.074), (0.757, 0.074)]                           # штифты 04020-01434
BAR_C, BAR_S = (-0.314, -0.071), -1      # ось валоповоротной шестерни (z, y): на рис. 56 штриховой круг у ПРАВОЙ площадки (было зеркально: +0,322; 0 — место нижнего стартера)
BAR_B = [(BAR_C[0] + BAR_S * 0.052 * math.cos(math.radians(a)), BAR_C[1] + 0.052 * math.sin(math.radians(a))) for a in (0, 120, 240)]
# стартеры (рис. 134: шаг 186 мм, R 0,310 от коленвала, низ блока −0,178 даёт то же место; рис. 56 — шаг 170, ±0,085): (y, z) окна Ø95 и три резьбы М16 каждого; две М10 кронштейна разъёмов 6215-81-6310
# 23.12.2026: плечи картера по обе стороны блока УТОПЛЕНЫ: x 0,637 (мануал стр. 328: плоскость картера у стартеров 637; рис. 56 — передний край площадки 0,639; рис. 134 —
# кромка плеча 0,636, окна 0,631…0,650; ход шестерни стартера по разрезу рис. 132 требует 0,64…0,655). Было 0,609 — плоскость стыка с блоком: шестерня не доставала до венца
X_SH, T_SH = 0.637, 0.018                 # плоскость плеч и толщина их стенки
SH_IN = [(0.2085, -0.186), (0.2085, -0.035), (0.2210, 0.010), (0.2240, 0.105), (0.2450, 0.176), (0.2620, 0.200), (0.3000, 0.262)]     # внутренняя граница плеча (z, y): 4…6 мм за прокладкой
ST_R, X_ST = 0.0475, X_SH                 # радиус окна, привалочная плоскость фланцев стартеров
STARTERS = [((0.076, 0.300), ((0.142, 0.269), (0.016, 0.259), (0.071, 0.373))), ((-0.109, 0.290), ((-0.038, 0.273), (-0.159, 0.237), (-0.129, 0.360)))]
ST_M10, X_M10 = [(0.121, 0.3745), (0.121, 0.4015)], X_SH - 0.0398              # y — лист стр. 328 (бобышки вылетом 40 мм), z — рис. 134 (+374,5), шаг 27 — фото детали; было (0,038; 0,347 / 0,378) без бобышек
CAM_WIN_R = 0.062                        # проёмы под крышки 6215-21-6460 задних концов распредвалов (на рис. 56 — полукруглая выемка в плече картера)
N_BAR, M_BAR = 17, 0.004
B_DOWELS = [(0.172, 0.004), (-0.172, 0.004)]      # штифты 04020-01434 и пробки 6215-81-9510 заднего торца блока
B_PLUGS = [(0.150, -0.020), (-0.150, -0.020), (0.0, 0.300)]
SENS = (-0.245, -0.085)                   # датчик положения: z, y — по оси двигателя спереди, у правой опорной площадки (рис. A2210 поз. 10–12; место по z, y — ОЦЕНКА ±20 мм)
PLUG_TOP = (0.775, 0.100)                # x, z — пробка поз. 8 сверху у заднего фланца, левее оси (рис. A2210 при увеличении; ОЦЕНКА ±20 мм; было 0,720 / −0,120)
X_DRAIN = 0.740


def outline():
    a0 = math.degrees(math.asin(0.170 / R_OUT)); P = []
    for k in range(0, 73):
        a = math.radians(180 - a0 + (180 + 2 * a0) * k / 72)
        z, y = R_OUT * math.cos(a), R_OUT * math.sin(a)
        if y > Y_FLAT: P.append((z, y))
    (za, ya), (zb, yb) = SHOULDER; ys = ya + (yb - ya) * (Z_TOP - za) / (zb - za); a1 = math.degrees(math.atan2(ya, za))
    P += [(Z_TOP, ys)] + [(R_OUT * math.cos(math.radians(a1 + (180 - 2 * a1) * k / 48)), R_OUT * math.sin(math.radians(a1 + (180 - 2 * a1) * k / 48))) for k in range(49)] + [(-Z_TOP, ys + 0.0003)]
    return HF._ccw(P)


def gasket_poly():
    o = [(0.202, HB.Y_BOT), (0.2023, -0.035), (0.216, 0.010), (0.219, 0.105), (0.239, 0.176), (0.177, 0.251), (0.075, 0.2985)]
    i = [(0.166, HB.Y_BOT + 0.0003), (0.1663, -0.060), (0.157, -0.010), (0.158, 0.056), (0.181, 0.085), (0.203, 0.165), (0.152, 0.219), (0.055, 0.2635)]
    m = lambda L: [(-z, y) for z, y in L[::-1]]
    return HF._ccw(o + m(o) + [(-z * 1.0004, y) for z, y in i] + i[::-1])


def block_holes():
    return [(Vector((XB, y, z)), 0.0092, 0.042) for z, y in BOLTS]


def _circ(c, r, n=20):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def build_housing(coll, M):
    HW._fig(FIG)
    new = lambda tag, bm, mat="steel", smooth=True: HF._obj(coll, M, tag, bm, mat, RHO, smooth)
    ob = lambda tag, pn, o, m=None: HW._mark(o, tag, pn, HB._vol(o) * RHO if m is None else m)
    cut = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b)))(bmesh.new())
    add = lambda o, fn: (lambda b: (fn(b), HB._boolean(o, b, "UNION")))(bmesh.new())
    # прокладка 6215-21-4810: арка по заднему торцу блока
    bm = bmesh.new(); HF._prism_zy(bm, gasket_poly(), XB, X_F, [_circ(p, 0.0098, 14)[::-1] for p in BOLTS] + [_circ(p, 0.0076, 12)[::-1] for p in B_DOWELS])
    ob("fwh_gasket", "6215-21-4810", new("fwh_gasket", bm, "rubber", False), None)
    # картер 6219-21-4210
    out = outline()
    bm = bmesh.new(); HF._prism_zy(bm, out, X_F, X_R)
    h = new("fwh_housing", bm, "steel_light", False)
    D = lambda t: os.environ.get("GT_DBG") and print("FWH", t, len(h.data.vertices), round(HB._vol(h), 5))
    D("prism")
    # 22.12.2026: приливы добавляются по одному — площадки и фланец пересекаются между собой, а составной резец с самопересечением булева операция
    # EXACT схлопывала (объём 66 → 0,01 дм³, картер в сборке весил 2,8 кг вместо отливки)
    for s in (1, -1):                                                                                             # боковые площадки под задние кронштейны
        z0 = PAD_Z[0] - 0.02; (za, ya), (zb, yb) = SHOULDER
        add(h, lambda b: HF._prism_zy(b, HF._ccw([(s * z0, PAD_Y[0]), (s * PAD_Z[1], PAD_Y[0]), (s * PAD_Z[1], PAD_Y[1]), (s * z0, ya + (yb - ya) * (z0 - za) / (zb - za))]), X_F, PAD_X))
    if HB.Z_WALL < 0.215:                                                                                         # приливы фланцев стартеров перед плоскостью картера: рядом со стенкой блока
        def lug(b):                                                                                              # прилив двух М10: овал, к площадке сходит на конус
            P = [(x, ST_M10[0][0] + r * math.sin(t), z + r * math.cos(t)) for x, r, zz in ((X_M10, 0.0105, (0.3745, 0.4015)), (X_SH - 0.0110, 0.0120, (0.3735, 0.4000)), (X_SH + 0.0055, 0.0125, (0.3600, 0.3780))) for z in zz for t in [2 * math.pi * k / 28 for k in range(28)]]
            vs = [b.verts.new(HF._bl(Vector(p)) if hasattr(HF, '_bl') else p) for p in P]; r_ = bmesh.ops.convex_hull(b, input=vs); bmesh.ops.delete(b, geom=[q for q in b.verts if not q.link_faces], context='VERTS'); bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    add(h, lambda b: HF._tube(b, (X_R - 0.0443, 0, 0), X, R_OUT - 0.0213, 0.3556, 0.0443, 122))              # задний фланец SAE 0 Ø711,2
    assert HB._vol(h) > 0.060, "картер маховика: объём %.4f м³ после приливов" % HB._vol(h)
    add(h, lambda b: HB._solid_cyl(b, (PLUG_TOP[0], 0.300, PLUG_TOP[1]), (0, 1, 0), 0.019, Y_TOP - 0.300, 40))                 # прилив пробки 8
    D("add"); cut(h, lambda b: HB._solid_cyl(b, (X_W, 0, 0), X, R_CAV, X_R - X_W + 0.01, 96))                           # полость маховика
    cut(h, lambda b: HB._solid_cyl(b, (X_R - T_PILOT, 0, 0), X, R_PILOT, 0.02, 118))                           # расточка под пилот крышки демпфера
    cut(h, lambda b: HB._solid_cyl(b, (X_F - 0.01, 0, 0), X, R_SEAL, 0.05, 64))                               # расточка под уплотнение
    import shapely.geometry as SG
    for sd in (1, -1):                                       # плечи: сначала стенка изнутри полости, затем выемка спереди (рис. 56, 134)
        zone = lambda d: SG.Polygon([(z - d, y - (d if k == 0 else 0)) for k, (z, y) in enumerate(SH_IN)] + [(0.45, 0.262), (0.45, SH_IN[0][1] - d)])
        wl = zone(T_SH).intersection(SG.Point(0, 0).buffer(R_CAV + 0.004, 64)); P = list(wl.exterior.coords)[:-1]
        add(h, lambda b: HF._prism_zy(b, HF._ccw([(sd * z, y) for z, y in P]), X_W - 0.0005, X_SH + T_SH))
        Q = list(zone(0.0).exterior.coords)[:-1]; cut(h, lambda b: HF._prism_zy(b, HF._ccw([(sd * z, y) for z, y in Q]), X_F - 0.080, X_SH))
    if HB.Z_WALL < 0.215: add(h, lug)
    D("cav")
    def wall(b):                                           # прилив уплотнения и радиальные рёбра на стенке (рис. A2210)
        for a in (20, 50, 200, 235, 270, 305, 340):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); n = (-s * 0.005, c * 0.005)
            HF._prism_zy(b, HF._ccw([(0.126 * c + n[0], 0.126 * s + n[1]), (0.314 * c + n[0], 0.314 * s + n[1]), (0.314 * c - n[0], 0.314 * s - n[1]), (0.126 * c - n[0], 0.126 * s - n[1])]),
                         X_W - 0.0005, X_W + 0.010)
    add(h, lambda b: HF._tube(b, (X_W - 0.003, 0, 0), X, R_SEAL + 0.0004, 0.130, 0.011, 64))
    D("seal boss")
    add(h, wall)
    D("ribs")
    WIN = [(100, 0.205, 0.028), (124, 0.200, 0.020), (140, 0.200, 0.026), (169, 0.215, 0.018)]
    holes = [(Vector((X_W + 0.011, r * math.sin(math.radians(a)), r * math.cos(math.radians(a)))), -X, rr, 0.034) for a, r, rr in WIN]      # литые окна стенки
    holes += [(Vector((X_W + 0.001, y, z)), -X, 0.0098, 0.024) for z, y in BOLTS]
    holes += [(Vector((X_F, y, z)), X, 0.0073, 0.011) for z, y in B_DOWELS] + [(Vector((X_F, y, z)), X, 0.0160, 0.012) for z, y in B_PLUGS]
    holes += [(Vector((X_R, REAR_R * math.sin(2 * math.pi * (k + 0.5) / REAR_N), REAR_R * math.cos(2 * math.pi * (k + 0.5) / REAR_N))), -X, 0.0052, 0.038) for k in range(REAR_N)]
    holes += [(Vector((X_F, HB.cam_center(s).y, HB.cam_center(s).z)), X, CAM_WIN_R, 0.125) for s in (1, -1)]                 # проёмы крышек распредвалов
    holes += [(Vector((X_SH, BAR_C[1], BAR_C[0])), X, 0.040, 0.075)]                                                  # окно шестерни валоповорота
    holes += [(Vector((X_SH, y, z)), X, 0.0052, 0.0165) for z, y in BAR_B]
    for s in (1, -1):
        holes += [(Vector((x, y, s * PAD_Z[1])), Vector((0, 0, -s)), 0.0102, 0.032) for x, y in MNT_B] + [(Vector((x, y, s * PAD_Z[1])), Vector((0, 0, -s)), 0.0071, 0.0145) for x, y in MNT_D]
    st0 = X_ST
    for (cy, cz), ears in STARTERS:
        holes += [(Vector((st0, cy, cz)), X, ST_R, 0.725 - st0)] + [(Vector((st0, y, z)), X, 0.0070, 0.030) for y, z in ears]      # окно и М16 (сверло 14)
    holes += [(Vector((X_M10, y, z)), X, 0.00425, 0.022) for y, z in ST_M10]
    holes += [(Vector((X_SH, SENS[1], SENS[0])), X, 0.0092, 0.030)]
    holes += [(Vector((X_SH, SENS[1] + 0.026, SENS[0])), X, 0.0042, 0.016)]
    holes += [(Vector((PLUG_TOP[0], Y_TOP, PLUG_TOP[1])), Vector((0, -1, 0)), 0.0100, 0.085)]
    holes += [(Vector((X_DRAIN, Y_FLAT, 0)), Vector((0, 1, 0)), 0.0150, 0.030)]
    HF._drill(h, holes)
    HF._drill(h, [(Vector((X_SH, SENS[1], SENS[0])), X, 0.0118, 0.0055)])                      # гнездо кольца датчика
    if os.environ.get("GT_DBG"): print("FWH", len(h.data.vertices), HB._vol(h))
    assert HB._vol(h) > 0.015, "картер маховика: объём %.4f м³ — булева операция испортила отливку" % HB._vol(h)
    ob("fwh_housing", "6219-21-4210", h, HB._vol(h) * RHO_AL)
    # болты 01010-61865 (M18×65) с шайбами 01643-31845 — изнутри картера в блок
    for z, y in BOLTS:
        bm = bmesh.new(); HF._tube(bm, (X_W, y, z), X, 0.0095, 0.0170, 0.004, 20)
        ob("fwh_washer", "01643-31845", new("fwh_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (X_W + 0.004, y, z), X, 0.018, 0.065)
        ob("fwh_bolt", "01010-61865", new("fwh_bolt", bm))
    # заднее уплотнение 6219-21-4261
    bm = bmesh.new(); HF._rev(bm, (HC.X_FL0 + 0.0102, 0, 0), X, [(HC.R_FLANGE + 0.0002, 0), (R_SEAL - 0.0002, 0), (R_SEAL - 0.0002, 0.016), (R_SEAL - 0.006, 0.016), (R_SEAL - 0.006, 0.004), (HC.R_FLANGE + 0.005, 0.004), (HC.R_FLANGE + 0.0002, 0.011)], 64)
    ob("fwh_seal", "6219-21-4261", new("fwh_seal", bm, "rubber"), 0.35)
    # сливная пробка 07040-13316 + кольцо 07002-23334
    p = Vector((X_DRAIN, Y_FLAT, 0)); dn = Vector((0, -1, 0))
    bm = bmesh.new(); HF._rev(bm, p, dn, [(HF.TINY, -0.018), (0.0148, -0.018), (0.0148, 0.003), (0.022, 0.003), (0.022, 0.013), (HF.TINY, 0.013)], 6)
    ob("fwh_drain_plug", "07040-13316", new("fwh_drain_plug", bm))
    bm = bmesh.new(); HF._oring(bm, p + dn * 0.0015, dn, 0.0335, 0.0015)
    ob("fwh_drain_oring", "07002-23334", new("fwh_drain_oring", bm, "rubber"), 0.002)
    # пробка 6136-51-4140 + шайба 07005-02216 (верх)
    p = Vector((PLUG_TOP[0], Y_TOP, PLUG_TOP[1])); up = Vector((0, 1, 0))
    bm = bmesh.new(); HF._tube(bm, p, up, 0.0102, 0.0165, 0.002, 20)
    ob("fwh_plug_washer", "07005-02216", new("fwh_plug_washer", bm, "bronze"))
    bm = bmesh.new(); HF._rev(bm, p, up, [(HF.TINY, -0.016), (0.0099, -0.016), (0.0099, 0.002), (0.016, 0.002), (0.016, 0.012), (HF.TINY, 0.012)], 6)
    ob("fwh_plug", "6136-51-4140", new("fwh_plug", bm))
    # датчик положения 6261-81-2902: датчик (без номера) + кольцо 6271-81-9220, болт 01010-80820, шайба 01643-30823
    HW._fig(FIG)
    p = Vector((X_SH, SENS[1], SENS[0])); o_ = -X
    bm = bmesh.new(); HF._rev(bm, p, o_, [(HF.TINY, -0.034), (0.0090, -0.034), (0.0090, 0.0), (0.0140, 0.0), (0.0140, 0.028), (0.0105, 0.028), (0.0105, 0.055), (HF.TINY, 0.055)], 20)
    HF._prism_uv(bm, p + o_ * 0.003, Vector((0, 0, 1)), Vector((0, 1, 0)), o_, [(-0.011, 0.010), (0.011, 0.010), (0.009, 0.036), (-0.009, 0.036)], 0.004, [_circ((0, 0.026), 0.0045, 12)[::-1]])
    ob("fwh_sensor", "(без номера) Sensor", new("fwh_sensor", bm, "black"), 0.12)
    bm = bmesh.new(); HF._oring(bm, p - o_ * 0.004, o_, 0.0182, 0.0012)
    ob("fwh_sensor_oring", "6271-81-9220", new("fwh_sensor_oring", bm, "rubber"), 0.001)
    q = p + Vector((0, 0.026, 0)) + o_ * 0.007
    bm = bmesh.new(); HF._tube(bm, q, o_, 0.0043, 0.0080, 0.0016, 16)
    ob("fwh_sensor_washer", "01643-30823", new("fwh_sensor_washer", bm))
    bm = bmesh.new(); HF._bolt(bm, q + o_ * 0.0016, o_, 0.008, 0.020)
    ob("fwh_sensor_bolt", "01010-80820", new("fwh_sensor_bolt", bm))
    # валоповоротное устройство 6162-23-4500 на передней плоскости площадки
    XS, XB_ = X_SH, X_SH - 0.001                             # крепится к плечу картера
    C = lambda x, dy=0.0, dz=0.0: Vector((x, BAR_C[1] + dy, BAR_C[0] + dz))
    fl = [(BAR_C[0] + BAR_S * r * math.cos(math.radians(a)), BAR_C[1] + r * math.sin(math.radians(a))) for a, r in
          ((0, 0.064), (40, 0.047), (80, 0.0465), (120, 0.064), (160, 0.047), (200, 0.0465), (240, 0.064), (280, 0.047), (320, 0.0465))]
    bh = [_circ(p_, 0.0055, 12)[::-1] for p_ in BAR_B]
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(fl), XB_, XS, bh + [_circ(BAR_C, 0.040, 32)[::-1]])
    ob("bar_gasket", "6162-23-4941", new("bar_gasket", bm, "rubber", False), 0.004)
    bm = bmesh.new(); HF._prism_zy(bm, HF._ccw(fl), XB_ - 0.012, XB_, bh + [_circ(BAR_C, 0.0105, 20)[::-1]])
    case = new("bar_case", bm, "steel", False)
    add(case, lambda b: HF._rev(b, C(XB_ - 0.0118), -X, [(0.0106, 0), (0.024, 0), (0.024, 0.036), (0.020, 0.040), (0.0165, 0.040), (0.0165, 0.012), (0.0106, 0.012)], 32))
    ob("bar_case", "(без номера) Case", case)
    bm = bmesh.new(); HF._rev(bm, C(XB_ - 0.070), X, [(HF.TINY, 0), (0.0125, 0), (0.0125, 0.012), (0.0145, 0.012), (0.0145, 0.016), (0.0100, 0.016), (0.0100, 0.092), (HF.TINY, 0.092)], 6)
    sh = new("bar_shaft", bm); HF._drill(sh, [(C(XB_ + 0.0085, 0.0, 0.012), Vector((0, 0, -1)), 0.0016, 0.024)])
    ob("bar_shaft", "(без номера) Shaft", sh)
    g = HW._ring_prism(coll, M, "bar_gear", "(без номера) Gear", HW._gear_profile(N_BAR, N_BAR * M_BAR / 2, M_BAR), HW._circle(0.0101, 24),
                       XS + 0.0015, XS + 0.0195, cy=-BAR_C[0], cz=BAR_C[1], mat=M["steel"])
    HF._drill(g, [(C(XB_ + 0.0085, 0.0, 0.0345), Vector((0, 0, -1)), 0.0017, 0.069)])
    ob("bar_gear", "(без номера) Gear", g)
    bm = bmesh.new(); HF._cyl(bm, C(XB_ + 0.0085, 0.0, -0.0115), Vector((0, 0, 1)), 0.0015, 0.023, 8)
    ob("bar_snap_pin", "6162-23-4531", new("bar_snap_pin", bm), 0.002)
    bm = bmesh.new(); HRB._helix(bm, C(XB_ - 0.054), X, 0.0132, 0.0012, 0.030 - 0.0003, 5)
    ob("bar_spring", "565-62-11320", new("bar_spring", bm), 0.02)
    bm = bmesh.new(); HF._tube(bm, C(XB_ - 0.0535), -X, 0.0147, 0.0164, 0.0035, 24)
    ob("bar_dust_seal", "07016-00306", new("bar_dust_seal", bm, "rubber"), 0.003)
    for z, y in BAR_B:
        bm = bmesh.new(); HF._tube(bm, (XB_ - 0.012, y, z), -X, 0.0053, 0.0095, 0.002, 16)
        ob("bar_washer", "01643-31032", new("bar_washer", bm))
        bm = bmesh.new(); HF._bolt(bm, (XB_ - 0.014, y, z), -X, 0.010, 0.030)
        ob("bar_bolt", "01010-81030", new("bar_bolt", bm))
    return coll
