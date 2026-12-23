"""Топливные рейки, кронштейн рейки L.H. и трубки высокого давления SAA12V140E-3 (HD785-7), 23.12.2026.

Рисунки: A4010-001007 / 008 (рейки), A4010-001009 (кронштейн 6219-71-4410 — один, на L.H.), A4010-001006 поз. 9 (болты рейки), A4050-002001 (трубки).
Размеры, источники и точность — docs/measure/fuel_system_A4.md, разделы «Рейки и кронштейн, перемер» и «Трубка высокого давления».
Оси двигателя, мм: x назад, y вверх, z влево; s = +1 — L.H., −1 — R.H. Рейка R.H. стоит на двух приливах соединителя 8 масляного фильтра (рис. 68), а не на блоке и не на крышке маслоохладителя.
"""
import hd785_head as HH
from hd785_eng_lib import *  # noqa: F401,F403

T15 = math.radians(15.0)
RAIL = {1: dict(xc=-32.0, y=157.5, z=359.5), -1: dict(xc=80.0, y=149.0, z=426.0)}             # середина гребня ограничителей, ось тела рейки: x, y — лист 328 (штуцеры, датчик, болт проушины, тело) ±2 мм; z — изометрии рис. 80 / 68 ±6
PITCH, RB = 34.2, 15.0                                                                      # шаг ограничителей, радиус тела
S0, S1 = -247.5, 242.5                                                                      # торцы от середины гребня
S_EYE, S_IN, S_LIM, S_SEN = (-169.5, 168.5), (-198.5, -140.5), 139.5, 198.5
E_UP, R_EYE, N_IN, N_OUT = 14.7, 14.5, -18.0, 9.0                                           # проушина: выше оси, радиус, привалка, лицо
H_SEAT, H_HEX, H_TOP = 39.0, 56.0, 74.0                                                     # ограничитель от оси рейки: гнездо, верх шестигранника, торец
W_PORT, R_PORT, Z_BACK = 32.0, 12.0, -7.0                                                   # наружные штуцеры; задняя плоскость гребня
Z_BOSS, Z_FACE, Z_EYE, Z_CL = 244.0, 299.0, 341.5, 325.0                                    # бобышки блока, лицо болтов кронштейна, под рейку, под чужие хомуты
BLOCK_B = ((-145.0, 148.0), (131.0, 148.0), (-129.0, 84.0), (86.0, 82.0))                   # A, B, C, D (x, y): болты 01435-01070 в блок
CLAMP_B = {"h6": (139.0, 122.5), "h7": (-160.0, 83.2), "h8": (-96.3, 83.2), "h9": (55.5, 123.0), "h11": (55.5, 83.2), "h12": (137.0, 83.2)}   # лист 328 L.H. ±1,5
R_BOSS, TAP_M12, SHANK, HEX = 12.0, 5.1, 54.0, 44.0                                         # болт рейки 6217-71-5251: М12, стержень 54, шестигранник S22 × 44
TUBE_RO, TUBE_RI = 4.0, 2.0                                                                 # Ø8 — замер по 4 фото; внутренний Ø4 — ОЦЕНКА
S_A = 184.0                                                                                 # первый гиб от оси форсунки: на фото 4131 гайка сдвинута к гибу, место — по рис. 83 и концу трубки
S_T, S_RING, S_HEX, S_END = 59.0, 93.0, 122.0, 139.0                                        # гильза от оси форсунки: торец, кольцо, шестигранник, конец
PN = {-1: ["6219-71-41%d1" % k for k in range(1, 7)], 1: ["6219-71-42%d1" % k for k in range(1, 7)]}
FIG_R = {1: "A4010-001007", -1: "A4010-001008"}


def axes(s):
    """Начало (середина гребня на оси тела) и оси рейки: вдоль, вверх, наружу, ось ограничителя."""
    c = RAIL[s]; n = V(0, 0, s); U = V(0, 1, 0); return V(c["xc"], c["y"], s * c["z"]), V(1, 0, 0), U, n, U * math.cos(T15) + n * math.sin(T15)


def eye_seats(s):
    """Привалочные точки проушин рейки и ось наружу (для соединителя 8 фильтра R.H. и кронштейна L.H.)."""
    o, X_, U, n, _ = axes(s); return [(o + X_ * q + U * E_UP + n * N_IN, n) for q in S_EYE]


def block_holes():
    """Резьба М10 в бобышках блока L.H. под болты кронштейна: (точка, ось внутрь, r, глубина) — метры, оси двигателя."""
    from mathutils import Vector
    return [(Vector((x / 1e3, y / 1e3, Z_BOSS / 1e3)), Vector((0, 0, -1)), 0.00425, 0.020) for x, y in BLOCK_B]


# ------------------------------------------------------------------ рейка
def rail_f(P):
    """Поле рейки в осях (вдоль, вверх, наружу) от середины гребня; ограничители наклонены на 15° наружу."""
    x, u, w = P[:, 0], P[:, 1], P[:, 2]; h = u * math.cos(T15) + w * math.sin(T15); t = -u * math.sin(T15) + w * math.cos(T15)
    d = SD.cyl(P, (0, 0, 0), 0, RB, S0, S1, 1.5); pads = None
    Q = np.stack([x, t], 1); a = 18.8; b = 17.7                                             # палец: круг R 11,5 у гнезда, к задней стенке расширяется до ±18,8
    for k in range(6):
        c = (k - 2.5) * PITCH; q = SD.poly2d(np.stack([Q[:, 0] - c, Q[:, 1]], 1), SD.hull_circles([(0.0, 0.0, 11.5), (a - 3, -b, 3.0), (3 - a, -b, 3.0)], 24))
        q = SD.extrude(q, h, 0.0, H_SEAT, 1.2); pads = q if pads is None else SD.smin(pads, q, 1.5)
    pads = SD.smax(pads, Z_BACK - w, 1.0); d = SD.smin(d, pads, 4.0)
    for c in S_EYE:                                                                         # проушины болтов поперёк, со ступенькой у лица
        e = np.minimum(SD.cyl(P, (c, E_UP, 0), 2, R_EYE - 0.4, N_IN, N_OUT, 0.8), SD.cyl(P, (c, E_UP, 0), 2, R_EYE, N_IN + 11.0, N_OUT, 0.8)); d = SD.smin(d, e, 2.5)
    for c, r1 in ((S_IN[0], R_PORT), (S_IN[1], R_PORT), (S_LIM, R_PORT), (S_SEN, 14.0)):      # наружные штуцеры: конус от ширины тела к торцу
        f = np.clip(w / W_PORT, 0, 1); r = np.hypot(x - c, u) - (r1 + 4.0 * (1 - f)); d = SD.smin(d, np.maximum(r * 0.97, np.abs(w - W_PORT / 2) - W_PORT / 2), 2.0)
    return d


def rail_holes():
    X_, U, N = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1); A = V(0, math.cos(T15), math.sin(T15)); h = [(V(S0, 0, 0), X_, 5.0, S1 - S0 - 22.0), (V(S0, 0, 0), X_, 8.6, 12.0)]
    for k in range(6):
        c = V((k - 2.5) * PITCH, 0, 0); h += [(c + A * H_SEAT, -A, 7.05, 14.0), (c + A * (H_SEAT - 13.0), -A, 2.0, H_SEAT - 13.0)]
    h += [(V(c, E_UP, N_OUT), -N, 7.0, 40.0) for c in S_EYE] + [(V(c, E_UP, N_OUT + 40.0), -N, 13.0, 40.0) for c in S_EYE]      # отверстие и подрезка под шестигранник болта
    for c, r in ((S_IN[0], 7.05), (S_IN[1], 7.05), (S_LIM, 8.05), (S_SEN, 9.05)): h += [(V(c, 0, W_PORT), -N, r, 19.0), (V(c, 0, W_PORT - 18.0), -N, 2.5, W_PORT - 18.0)]
    return h


def _drill(bm, holes, o, E, seg=36):
    """Сверление MANIFOLD по осям рейки: holes [(точка, ось внутрь, r, глубина)] мм."""
    import hd785_gearcase as GC
    GC._norm(bm)
    for part in (holes[0::3], holes[1::3], holes[2::3]):
        k = bmesh.new()
        for j, (p, a, r, L) in enumerate(part):
            a = nrm(E @ a); rev(k, o + E @ p - a * 2.0, a, [(0, 0), (r, 0), (r, L + 2.0), (0, L + 2.0)], seg, False, rot(perp(a), a, 3.7 + 1.3 * j))
        GC.bool_mf(bm, GC._norm(k), "DIFFERENCE")
    return bm


def rails(coll, M, only=(1, -1)):
    for s in only:
        k = K(coll, M, FIG_R[s], "er_"); o, X_, U, n, A = axes(s); E = np.stack([X_, U, n], 1)
        lo, hi = (S0 - 4, -RB - 4, N_IN - 4), (S1 + 4, 52, W_PORT + 4)
        if s > 0: bm = sdf(lo, hi, 1.0, rail_f, o, E)
        else:                                                                               # R.H. — зеркальная деталь: правая тройка осей с обратным ходом вдоль
            bm = sdf((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]), 1.0, lambda P: rail_f(P * np.array([-1.0, 1.0, 1.0])), o, np.stack([-X_, U, n], 1))
        _drill(bm, rail_holes(), o, E); P = lambda a, b, c: o + X_ * a + U * b + n * c
        FST.stud(bm, mv(P(S0 + 11.0, 0, 0)), dv(-X_), 0.0168, 0.0090, conv=HF._bl, socket=0.005)      # пробка торца канала — в сборе с рейкой (рис. 78: три окружности торца)
        k.ob("rail", "6219-71-1210" if s > 0 else "6219-71-1220", bm)
        for q in range(6):                                                                  # ограничители потока: М14 снизу, S19 × 17, М14 × 18, конус под ниппель
            c = P((q - 2.5) * PITCH, 0, 0); bm = bmesh.new(); p = c + A * H_SEAT
            FST.stud(bm, mv(p - A * 12.0), dv(A), 0.0140, 0.012, conv=HF._bl); FST.hex_body(bm, mv(p + A * 0.02), dv(A), 0.012667, (H_HEX - H_SEAT - 0.04) / 1e3, conv=HF._bl)
            FST.stud(bm, mv(c + A * (H_HEX - 0.02)), dv(A), 0.014, (H_TOP - H_HEX) / 1e3, conv=HF._bl)
            rev(bm, c + A * (H_TOP - 0.0), A, [(1.5, 0.0), (4.4, 0.0), (2.6, -0.0 + 1.6), (1.5, 1.6)], 24); k.ob("limiter", "ND095400-0310", bm, "zinc")
        p = P(S_LIM, 0, W_PORT); bm = bmesh.new()                                            # ограничитель давления 3: резьба М16, длинный шестигранник, гнездо М8
        FST.stud(bm, mv(p - n * 14.0), dv(n), 0.016, 0.014, conv=HF._bl); FST.hex_body(bm, mv(p + n * 2.2), dv(n), 0.0147, 0.036, conv=HF._bl); rev(bm, p - n * 14.02, -n, [(0, 0), (6.4, 0), (6.4, 3.0), (5.0, 4.4), (0, 4.4)], 28, False)
        rev(bm, p + n * 0.02, n, [(0, 0), (6.6, 0), (6.6, 2.1), (0, 2.1)], 28, False); cut(bm, [(p + n * 38.2, -n, 4.25, 16.0)]); k.ob("pressure_limiter", "ND095420-0150", bm, "zinc")
        k.oring("ND095444-0020", p + n * 1.05, n, 7.75, 1.0); f7 = 38.2; T_E = 11.0          # T_E — ухо сливной трубки A4040 (чужой узел, рис. 81) между шайбами
        for q in (f7, f7 + 1.2 + T_E):
            bm = bmesh.new(); FST.ring_washer(bm, mv(p + n * q), dv(n), 0.0043, 0.0072, 0.0012, conv=HF._bl); k.ob("gasket", "ND949010-2530", bm, "bronze", CU)
        b = p + n * (f7 + 2.4 + T_E); bm = bmesh.new(); f = 1.4; FST.ring_washer(bm, mv(b), dv(n), 0.0041, 0.0088, f / 1e3, conv=HF._bl)
        FST.bolt(bm, mv(b + n * f), dv(n), 0.0078, 0.0134 + T_E / 1e3, conv=HF._bl); cut(bm, [(b - n * (12.0 + T_E), n, 1.6, 7.8 + T_E)], 14); q = perp(n)
        cut(bm, [(p + n * (f7 + 1.2 + T_E / 2) + q * 5.0, -q, 1.2, 10.0)], 12); k.ob("joint_bolt", "ND095438-0090", bm, "zinc")
        p = P(S_SEN, 0, W_PORT); bm = bmesh.new()                                            # датчик давления 4: резьба М18, шестигранник, фланец, разъём
        FST.stud(bm, mv(p - n * 14.0), dv(n), 0.018, 0.014, conv=HF._bl); FST.hex_body(bm, mv(p + n * 0.02), dv(n), 0.018, 0.0125, conv=HF._bl)
        rev(bm, p + n * 12.54, n, [(0, 0), (12.0, 0), (12.5, 0.8), (12.5, 8.0), (10.5, 9.5), (0, 9.5)], 36, False)
        ex, ev = (X_, U) if s > 0 else (-X_, U)
        plate(bm, p + n * 22.06, ex, ev, n, rpoly([(-9, -5.5), (9, -5.5), (9, 5.5), (-9, 5.5)], 2.5), 15.0, [rpoly([(-7.4, -3.9), (7.4, -3.9), (7.4, 3.9), (-7.4, 3.9)], 1.5)], r=0.0)
        rev(bm, p + n * 22.02, n, [(0, 0), (3.4, 0), (3.4, 1.0), (0, 1.0)], 16, False)
        for a in (-4.5, 0, 4.5): rev(bm, p + n * 23.06 + X_ * a, n, [(0, 0), (0.6, 0), (0.6, 9.0), (0, 9.0)], 8, False)
        k.ob("pressure_sensor", "ND499000-6160", bm, "black", 3000.0); k = K(coll, M, "A4010-001006", "er_")
        for c in S_EYE:                                                                     # болт 5251: М12, резьба на конце ≈ 27, шестигранник S22 × 44 с гнездом М8 (рис. 77)
            p = P(c, E_UP, N_OUT); bm = bmesh.new(); FST.stud(bm, mv(p - n * SHANK), dv(n), 0.0120, 0.0265, conv=HF._bl)
            cyl(bm, p - n * (SHANK - 26.52), n, 5.95, SHANK - 26.54, 28); FST.hex_body(bm, mv(p), dv(n), 0.014667, HEX / 1e3, conv=HF._bl); cut(bm, [(p + n * HEX, -n, 3.45, 21.0)])
            k.ob("rail_bolt", "6217-71-5251", bm, "zinc")


# ------------------------------------------------------------------ кронштейн 6219-71-4410 (рис. 80)
def bracket_f(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; bx = lambda x0, x1, y0, y1, z0, z1, r: SD.box(P, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), r)
    eye = [(eye_seats(1)[j][0][0], RAIL[1]["y"] + E_UP) for j in (0, 1)]; B = lambda c, z0, z1: SD.cyl(P, (c[0], c[1], 0), 2, R_BOSS, z0, z1, 0.8)
    f = bx(-150, 141, 148, 156, 252, 294, 1.5)                                              # верхняя полка (задний край z 252 — рис. 80)
    f = SD.smin(f, bx(-174, 166, 135, 157, 284, 295, 2.0), 3.0)                              # передняя кромка
    f = SD.smin(f, bx(-172, 148, 70.4, 150, 285, 295, 2.0), 4.0)                             # стенка: низ y 70,4, край x 148 — лист 328
    f = SD.smin(f, bx(-172, -165, 74, 140, 286, Z_CL - 1, 1.5), 3.0)                         # щека спереди
    f = SD.smin(f, bx(52, 59, 78, 140, 286, Z_CL - 1, 1.5), 3.0)                             # среднее ребро между бобышками хомутов
    f = SD.smin(f, bx(135, 142, 78, 140, 286, Z_CL - 1, 1.5), 3.0)                           # заднее ребро
    for (ex, ey), x_in, y_lo in ((eye[0], -168.0, 118.0), (eye[1], 136.5, 124.0)):           # рука к проушине: от стенки вверх, дальше бобышка проушины
        arm = SD.poly2d(P[:, :2], HF._ccw(SD.hull_circles([(ex, ey, R_BOSS + 1.5), (x_in, y_lo, 7.0), (x_in + (18 if ex < 0 else -14), 150.0, 6.0)], 24)))
        f = SD.smin(f, SD.extrude(arm, z, 285.0, 303.0, 2.0), 4.0)
    for c in BLOCK_B: f = SD.smin(f, B(c, Z_BOSS, Z_FACE), 3.0)
    for c in eye: f = SD.smin(f, SD.cyl(P, (c[0], c[1], 0), 2, R_BOSS + 1.5, 286.0, Z_EYE, 0.8), 3.0)
    for c in CLAMP_B.values(): f = SD.smin(f, B(c, 286.0, Z_CL), 3.0)
    for x_, y_ in BLOCK_B:                                                                   # место под фланец и ключ болтов: ребро и бобышки не заходят
        f = np.maximum(f, -(np.maximum(np.hypot(x - x_, y - y_) - 11.6, Z_FACE - z)))
    f = np.maximum(f, np.maximum(Z_BOSS - z, z - Z_EYE)); return f


def bracket(coll, M):
    k = K(coll, M, "A4010-001009", "er_"); n = V(0, 0, 1); E = np.eye(3); bm = sdf((-222, 60, 240), (172, 192, 346), 1.2, bracket_f, (0, 0, 0), E)
    h = [(V(x, y, Z_FACE), -n, 5.5, 60.0) for x, y in BLOCK_B] + [(p + n * 0.0, -n, TAP_M12, 45.0) for p, _ in eye_seats(1)] + [(V(x, y, Z_CL), -n, 4.25, 45.0) for x, y in CLAMP_B.values()]
    _drill(bm, h, V(0, 0, 0), E); k.ob("rail_frame", "6219-71-4410", bm, "steel", CI)
    for x, y in BLOCK_B: k.bolt("01435-01070", V(x, y, Z_FACE), n, into="cylinder_block", grip=Z_FACE - Z_BOSS)


# ------------------------------------------------------------------ трубки (рис. 83)
# Углы ломаных после выхода из гильзы: (u, v) рис. 83, пкс, и отстояние от плоскости ряда, мм (ОЦЕНКА по зазорам; у № 3 R.H. — по фото трубки).
K83, O83 = (0.4925, 0.28435, 0.5687), {1: (569.0, 482.0), -1: (530.5, 1201.0)}      # по низу 6 гильз каждого борта на рис. 83
# Третье число: до 260 — отстояние от плоскости ряда; от 1000 — высота y + 1000 (нижние участки у планки 25 / 24, y по листу 328).
PX = {-1: {1: [(952.5, 958.5, 204), (901.5, 1061, 1300), (780, 1132.5, 1300)], 2: [(855, 1013.5, 204), (822.5, 1080, 1325), (794, 1108.5, 1310), (757.5, 1130, 1303)], 3: [(757.5, 1070, 204), (725, 1135, 1308)],
           4: [(648.5, 1123.5, 204), (733.5, 1088.5, 222), (714, 1142.5, 1310)], 5: [(546.5, 1181, 204), (641.5, 1141.5, 219), (627.5, 1193.5, 1295)], 6: [(450, 1237.5, 207), (545, 1197.5, 222), (535, 1246, 1300), (605, 1205, 1300)]},
      1: {6: [(991.5, 236, 204), (962.5, 300, 1330), (937.5, 337.5, 1293)], 5: [(894, 291.5, 204), (845, 385, 1311), (802.5, 410, 1311)], 4: [(796.5, 347.5, 204)],
          3: [(688.5, 398.5, 200), (773.5, 363.5, 215), (765, 412, 1330)], 2: [(586.5, 460, 205), (660, 405, 193), (684, 420, 202), (667.5, 472.5, 1305)], 1: [(490, 517, 207), (583, 479, 219), (570, 527, 1305), (607, 527, 1305)]}}
Y_TOP = {-1: dict.fromkeys(range(1, 7), 288.0), 1: {1: 292.0, 2: 292.0, 3: 275.0, 4: 283.0, 5: 292.0, 6: 293.0}}     # высота гиба над ограничителем (лист 328)


def solve(s, u, v, off):
    """(u, v) рис. 83 и |z|·cos25 − y·sin25 = off → точка. L.H.: u ~ x + z, v ~ z − x; R.H. (вид с другого борта): u ~ −x − z, v ~ x − z."""
    ca, sa = math.cos(math.radians(25)), math.sin(math.radians(25)); a = (u - O83[s][0]) / K83[0]
    if off > 1000:
        y = off - 1000.0; b = (v - O83[s][1] + K83[2] * y) / K83[1]; return V(s * (a - b) / 2, y, s * (a + b) / 2)
    q = np.linalg.solve(np.array([[1, 1, 0], [-K83[1], K83[1], -K83[2]], [0, ca, -sa]]), [a, v - O83[s][1], off]); return V(s * q[0], q[2], s * q[1])


def tunnel(s, i):
    """Ось форсунки на высоте бокового штуцера и направление туннеля трубки, оси двигателя, мм; i — цилиндр от переднего, 0…5."""
    m = np.array(HH.head_matrix(s, i)); f = lambda p: (lambda b: V(b[0], b[2], -b[1]) * 1e3)(m @ np.array([p[0] / 1e3, -p[2] / 1e3, p[1] / 1e3, 1.0]))
    a = np.array(HH._dir_arm()); h = HH.CH_ARM * 1e3; o = f((0, h, 0)); return o, nrm(f((a[0] * 100, h, a[2] * 100)) - o)


def route(s, n):
    """Ломаная трубки цилиндра n = 1…6: конец гильзы, A, B, …, D, вход гайки."""
    o, a = tunnel(s, n - 1); c, X_, U, _, A = axes(s); c = c + X_ * ((n - 3.5) * PITCH)
    return np.array([o + a * S_END, o + a * S_A] + [solve(s, *p) for p in PX[s][n]] + [c + A * ((Y_TOP[s][n] - c[1]) / A[1]), c + A * 80.5])


def rmax(P):
    r = []
    for k in range(1, len(P) - 1):
        a, b = P[k - 1] - P[k], P[k + 1] - P[k]; la, lb = np.linalg.norm(a), np.linalg.norm(b); th = math.acos(max(-1, min(1, a @ b / la / lb)))
        r.append(min(la if k == 1 else la / 2, lb if k == len(P) - 2 else lb / 2) * math.tan(th / 2))
    return np.array(r)


def radii(P, R=30.0):
    return np.minimum(R, np.floor(0.97 * rmax(P)))


def tubes(coll, M, only=(1, -1), cyl_=range(1, 7)):
    for s in only:
        k = K(coll, M, "A4050-002001", "er_")
        for n in cyl_:
            P = route(s, n); o, a = tunnel(s, n - 1); c, X_, U, _, A = axes(s); c = c + X_ * ((n - 3.5) * PITCH); bm = bmesh.new()
            line = np.vstack([[o + a * (S_T + 21.0)], P[1:-1], [c + A * (H_TOP + 2.2)]]); pipe(bm, fillet(line, list(radii(P))), TUBE_RO, TUBE_RI, 20)
            # гильза: накидная гайка на штуцере форсунки М14 × 1,5, буртики кольца, шестигранник S21 снаружи; внутри — конус трубки к торцу штуцера
            rev(bm, o + a * S_T, a, [(7.05, 0.0), (8.6, 0.0), (9.15, 0.6), (9.15, 32.6), (9.3, 32.8), (9.3, S_RING - S_T - 1.75), (7.55, S_RING - S_T - 1.75), (7.55, S_RING - S_T + 1.75),
                                (9.3, S_RING - S_T + 1.75), (9.3, 37.4), (8.15, 38.0), (8.15, S_HEX - S_T + 0.5), (5.2, S_HEX - S_T + 0.5), (5.2, 26.0), (7.05, 24.0)], 40)
            FST.hex_body(bm, mv(o + a * (S_HEX + 0.52)), dv(a), 0.0140, (S_END - S_HEX - 0.6) / 1e3, bore=0.0052, conv=HF._bl)
            rev(bm, o + a * (S_T + 16.1), a, [(TUBE_RI, 0.0), (4.6, 0.0), (6.6, 4.0), (6.6, 6.5), (4.3, 8.5), (TUBE_RO - 0.02, 8.5), (TUBE_RO - 0.02, 4.8), (TUBE_RI, 4.8)], 28)
            # гайка на ограничителе: шестигранник S20 у трубки, цилиндр Ø16,5 к рейке (фото), длина 23,5
            t = c + A * (H_TOP + 7.0); FST.hex_body(bm, mv(t - A * 9.5), dv(A), 0.013333, 0.0069, chamfer_top=False, bore=0.00705, conv=HF._bl)
            FST.hex_body(bm, mv(t - A * 2.58), dv(A), 0.013333, 0.00258, chamfer_bot=False, bore=0.0042, conv=HF._bl)
            rev(bm, t - A * 9.52, -A, [(7.05, 0.0), (8.25, 0.0), (8.25, 13.4), (7.7, 14.0), (7.05, 14.0)], 40)
            rev(bm, c + A * (H_TOP + 1.65), A, [(TUBE_RI, 0.0), (6.6, 0.0), (6.6, 1.5), (TUBE_RO + 0.1, 2.7), (TUBE_RO - 0.02, 2.7), (TUBE_RO - 0.02, 0.5), (TUBE_RI, 0.5)], 28)
            k.ob("injection_tube", PN[s][n - 1], bm); bm = bmesh.new(); torus(bm, o + a * S_RING, a, 8.57, 0.97, 36, 12); k.ob("tube_oring", "07000-E2015", bm, "rubber", RB)


def build(coll, M):
    rails(coll, M); bracket(coll, M); tubes(coll, M); return coll
