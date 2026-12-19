"""Топливная система высокого давления SAA12V140E-3 (HD785-7): топливные рейки с креплением.

Каталог: A4010-001007 / 001008 (рейки L.H. 6219-71-1210, R.H. 6219-71-1220: ограничители потока ND095400-0310 × 6, ограничитель
давления ND095420-0150, датчик давления ND499000-6160), A4010-001009 (кронштейн 6219-71-4410, 4 болта 01435-01070).
Таблица и источники: docs/measure/fuel_system_A4.md.
Оси — машинные оси двигателя (x вдоль коленвала назад, y вверх, z влево); s = +1 левый ряд, −1 правый.
Форсунки 6219-11-3100 (A4210-001001) с прижимами и трубки высокого давления рейка → форсунка (A4050-002001): боковой штуцер
форсунки выходит в туннель головки к наружной стороне (рис. A1010: круглое отверстие рядом с впускным окном; фото форсунки —
docs/reference/engine_photos). Насосы высокого давления и приводы — не построены.
"""
import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_fastener as FST  # noqa: E402
import hd785_wheel as HW  # noqa: E402
import hd785_frame as HF  # noqa: E402
import hd785_block as HB  # noqa: E402

FIG_R = {1: "A4010-001007", -1: "A4010-001008"}
FIG_M = "A4010-001009"
RHO = 7850.0
A_RIBS = {1: (0.447, 0.637), -1: (0.637, 0.827)}   # [Р1] рёбра перегородок блока от переднего торца (замер модели, шаг 190): слева — за насосом высокого давления L.H.;
                                       # справа рейка сдвинута на два шага назад: впереди колено водяного насоса и место маслоохладителя (ОЦЕНКА)
Y_BOLT = (0.108, 0.168)                # [Р2] два ряда болтов кронштейна на рёбрах, на плоской стенке ниже крышек толкателей (y 0,203…0,327)
Z_WALL = 0.279                         # [Р3] вершина ребра блока
T_PLATE, H_STAND = 0.008, 0.045        # [Р4] плита кронштейна и стойки: болт 01435-01070 (M10 × 70) = 8 + 45 + 17 в блоке
Z_RAIL = Z_WALL + H_STAND + T_PLATE + 0.023      # ось рейки: рейка Ø30 на лапах 4 мм над плитой
Y_RAIL = 0.138
SIDES = (1, -1)
L_RAIL, R_RAIL = 0.300, 0.015          # [Р5] длина и радиус тела рейки (рис. 80: рейка ≈ 2 шага цилиндров с концевыми блоками, ОЦЕНКА)
PITCH = 0.034                          # [Р6] шаг ограничителей потока (ОЦЕНКА по рис. 79)
def x_c(s):
    return -HB.X_HALF + (A_RIBS[s][0] + A_RIBS[s][1]) / 2


def _obj(coll, M, tag, pn, bm, mat="steel"):
    o = HF._obj(coll, M, tag, bm, mat, RHO, True)
    return HW._mark(o, tag, pn, o["mass"])


def _rev(bm, c, a, prof, seg=32, closed=False):
    """Тело вращения в машинных осях: профиль [(r, t)] м вокруг оси через c вдоль a."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = [[bm.verts.new(HF._bl(c + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * max(r, 5e-5))) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def bolt_points(s):
    return [Vector((-HB.X_HALF + a, y, s * Z_WALL)) for a in A_RIBS[s] for y in Y_BOLT]


def block_holes():
    """Резьба M10 в рёбрах блока под болты кронштейнов реек: (точка, ось внутрь, r, глубина)."""
    return [(p, Vector((0, 0, -s)), 0.00425, 0.020) for s in SIDES for p in bolt_points(s)]


def limiter_tops(s):
    """Концы штуцеров ограничителей потока (куда приходят трубки к форсункам): 6 точек, ось штуцера — вверх."""
    return [Vector((x_c(s) + (k - 2.5) * PITCH, Y_RAIL + R_RAIL + 0.0462, s * Z_RAIL)) for k in range(6)]


def rail_inlets(s):
    """Концы входных штуцеров рейки (от насоса высокого давления): 2 точки на переднем концевом блоке, ось штуцера — вверх."""
    x0 = x_c(s) - L_RAIL / 2
    return [Vector((x0 + dx, Y_RAIL + 0.021 + 0.0302, s * Z_RAIL)) for dx in (0.010, 0.030)]


def build_rails(coll, M):
    for s in SIDES:
        HW._fig(FIG_M)
        out = Vector((0, 0, s))
        # ---- кронштейн: плита на 4 стойках, болты сквозь плиту и стойки в рёбра блока
        zp = s * (Z_WALL + H_STAND)
        x0, x1 = -HB.X_HALF + A_RIBS[s][0] - 0.022, -HB.X_HALF + A_RIBS[s][1] + 0.022
        y0, y1 = Y_BOLT[0] - 0.016, Y_BOLT[1] + 0.016
        bm = bmesh.new()
        HF._box(bm, x0, x1, y0, y1, min(zp, zp + s * T_PLATE), max(zp, zp + s * T_PLATE))
        o = _obj(coll, M, "fuel_rail_bracket", "6219-71-4410" if s > 0 else "6219-71-4590 (ОЦЕНКА номера)", bm)
        ub = bmesh.new()
        for p in bolt_points(s):
            HB._solid_cyl(ub, p, out, 0.0105, H_STAND + 0.001, 24)
        HB._boolean(o, ub, "UNION")
        HF._drill(o, [(p - out * 0.001, out, 0.0055, H_STAND + T_PLATE + 0.004) for p in bolt_points(s)])
        o["mass"] = HB._vol(o) * RHO
        for p in bolt_points(s):
            bm = bmesh.new(); HF._bolt(bm, p + out * (H_STAND + T_PLATE), out, 0.010, 0.070)
            _obj(coll, M, "fuel_rail_bracket_bolt", "01435-01070", bm, "zinc")
        # ---- рейка: тело Ø30, концевые блоки, лапы на плите, 6 ограничителей потока, датчик давления, ограничитель давления
        HW._fig(FIG_R[s])
        c = Vector((x_c(s), Y_RAIL, s * Z_RAIL))
        bm = bmesh.new()
        h = L_RAIL / 2
        _rev(bm, c - Vector((h, 0, 0)), (1, 0, 0), [(0, 0), (0.019, 0), (0.021, 0.002), (0.021, 0.040), (R_RAIL, 0.044), (R_RAIL, L_RAIL - 0.044), (0.021, L_RAIL - 0.040),
                                                     (0.021, L_RAIL - 0.002), (0.019, L_RAIL), (0, L_RAIL)], 40)
        for dx in (-0.095, 0.095):                                                              # лапы: бобышки от тела рейки до плиты
            _rev(bm, c + Vector((dx, 0, 0)), -out, [(0, 0.004), (0.011, 0.004), (0.011, Z_RAIL - Z_WALL - H_STAND - T_PLATE - 0.0002), (0, Z_RAIL - Z_WALL - H_STAND - T_PLATE - 0.0002)], 24)
        for k in range(6):                                                                      # бобышки под ограничители
            _rev(bm, c + Vector(((k - 2.5) * PITCH, 0, 0)), (0, 1, 0), [(0, 0.004), (0.0125, 0.004), (0.0125, R_RAIL + 0.008), (0, R_RAIL + 0.008)], 24)
        _obj(coll, M, "fuel_rail", "6219-71-1210" if s > 0 else "6219-71-1220", bm)
        for k in range(6):
            p = c + Vector(((k - 2.5) * PITCH, R_RAIL + 0.0082, 0))
            bm = bmesh.new()
            FST.hex_body(bm, p, Vector((0, 1, 0)), 0.0127, 0.016, conv=HF._bl)                   # шестигранник S 19
            FST.stud(bm, p + Vector((0, 0.016, 0)), Vector((0, 1, 0)), 0.014, 0.022, conv=HF._bl)  # штуцер M14 × 1,5 под гайку трубки
            _obj(coll, M, "fuel_flow_limiter", "ND095400-0310", bm, "zinc")
        for p in rail_inlets(s):                                                                # входные штуцеры M14 на переднем концевом блоке
            bm = bmesh.new()
            FST.hex_body(bm, Vector((p.x, Y_RAIL + 0.0212, p.z)), Vector((0, 1, 0)), 0.0127, 0.010, conv=HF._bl)
            FST.stud(bm, Vector((p.x, Y_RAIL + 0.0312, p.z)), Vector((0, 1, 0)), 0.014, 0.020, conv=HF._bl)
            _obj(coll, M, "fuel_rail_inlet", "(штуцер рейки, в сборе)", bm, "zinc")
        e0, e1 = c - Vector((h + 0.0002, 0, 0)), c + Vector((h + 0.0002, 0, 0))
        bm = bmesh.new()                                                                        # датчик давления — в передний торец
        FST.hex_body(bm, e0, Vector((-1, 0, 0)), 0.018, 0.012, conv=HF._bl)
        _rev(bm, e0 - Vector((0.012, 0, 0)), (-1, 0, 0), [(0, 0), (0.011, 0), (0.011, 0.020), (0.009, 0.024), (0.009, 0.040), (0, 0.040)], 24)
        _obj(coll, M, "fuel_pressure_sensor", "ND499000-6160", bm, "black")
        bm = bmesh.new()                                                                        # ограничитель давления — в задний торец, со сливным штуцером
        FST.hex_body(bm, e1, Vector((1, 0, 0)), 0.018, 0.014, conv=HF._bl)
        _rev(bm, e1 + Vector((0.014, 0, 0)), (1, 0, 0), [(0, 0), (0.010, 0), (0.010, 0.030), (0.007, 0.034), (0, 0.034)], 24)
        _obj(coll, M, "fuel_pressure_limiter", "ND095420-0150", bm, "zinc")
    return coll


# ======================= форсунки и трубки высокого давления =======================
import hd785_head as HH  # noqa: E402
import hd785_sdf as SD  # noqa: E402
import hd785_turbo_oil as HTO  # noqa: E402

FIG_I, FIG_T = "A4210-001001", "A4050-002001"
Y_BUS = 0.333                          # [Ф9] дорожка трубок правого ряда: над крышками толкателей (0,327), под патрубками коллектора (0,351)
X_PUMP_END = -HB.X_HALF + 0.432        # [Ф10] за насосом высокого давления R.H. (a 402 мм)
H_ARM = 0.1115                         # [Ф1] высота оси бокового штуцера над плоскостью головки (фото: ≈ 0,6 длины от распылителя)
K_ARM = 0.42                           # [Ф2] наклон туннеля к оси x головки: обходит стойку оси коромысел и направляющую клапана
R_TUN = 0.0070                         # [Ф3] туннель Ø14: между направляющей клапана и болтом головки (стенки 1,6 и 3,7 мм) под втулку трубки с кольцом 07000-E2015
L_ARM = 0.060                          # [Ф4] длина штуцера от оси форсунки (фото)
CLAMP_X = 0.038                        # [Ф5] болт прижима 01437-01070 между клапанами, на оси x головки
H_TOP = 0.186                          # [Ф6] верх форсунки: ниже коромысел модели (по Komatsu длина 200 мм — укорочено на 11 мм, ОЦЕНКА)
TUBE_R = (0.003175, 0.0015)            # трубка Ø6,35 × 1,7
_D = Vector((K_ARM, 0.0, 1.0)).normalized()        # направление штуцера в осях головки (x, высота, наружу)


def head_cuts():
    """Вырезы в головке (оси головки hd785_head: x, высота, z наружу): туннель штуцера и резьба болта прижима.
    Возвращает [(точка, ось, r, длина)] для HB._solid_cyl."""
    p0 = Vector((0.0, H_ARM, 0.0)) + _D * 0.010
    return [(p0, _D, R_TUN, (HH.HZ + 0.004) / _D.z), (Vector((CLAMP_X, HH.HT - 0.020, 0.0)), Vector((0, 1, 0)), 0.00425, 0.024)]


def _W(M4, x, h, zo):
    """Оси головки (x, высота, наружу) → Blender."""
    return M4 @ Vector((x, -zo, h))


def _dirW(M4, v):
    return (M4.to_3x3() @ Vector((v[0], -v[2], v[1]))).normalized()


def _revW(bm, c, a, prof, seg=32, closed=False):
    """Тело вращения в осях Blender."""
    a = Vector(a).normalized(); c = Vector(c)
    u = Vector((1, 0, 0)) if abs(a.x) < 0.9 else Vector((0, 1, 0))
    u = (u - a * u.dot(a)).normalized(); v = a.cross(u)
    rings = [[bm.verts.new(c + a * t + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * max(r, 5e-5)) for k in range(seg)] for r, t in prof]
    n = len(rings)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _pipeW(bm, pts, ro, ri, seg=14):
    """Трубка вдоль точек Blender; ri = 0 — сплошной пруток."""
    P = [Vector(p) for p in pts]; n = len(P)
    tg = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    u = Vector((1, 0, 0)) if abs(tg[0].x) < 0.9 else Vector((0, 1, 0))
    Ro, Ri = [], []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized(); v = tg[i].cross(u)
        cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        Ro.append([bm.verts.new(P[i] + (u * c + v * s_) * ro) for c, s_ in cs])
        Ri.append([bm.verts.new(P[i] + (u * c + v * s_) * ri) for c, s_ in cs])
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((Ro[i][j], Ro[i][k], Ro[i + 1][k], Ro[i + 1][j])); bm.faces.new((Ri[i][j], Ri[i + 1][j], Ri[i + 1][k], Ri[i][k]))
    for j in range(seg):
        k = (j + 1) % seg
        bm.faces.new((Ro[0][j], Ri[0][j], Ri[0][k], Ro[0][k])); bm.faces.new((Ro[-1][j], Ro[-1][k], Ri[-1][k], Ri[-1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _holder_field(Q):
    """Прижим 6217-71-1161 в осях головки, мм (x, высота, z): вилка вокруг форсунки, тело к болту, пятка за болтом (фото Komatsu)."""
    import numpy as np
    x, z = Q[:, 0], Q[:, 2]
    body = SD.box(Q, (25.0, 161.0, 0.0), (27.0, 9.0, 10.0), 3.0)
    heel = SD.box(Q, (50.0, 145.0, 0.0), (4.0, 23.5, 9.0), 2.0)
    d = SD.smin(body, heel, 4.0)
    slot = np.minimum(np.hypot(x, z) - 12.3, np.maximum(np.abs(z) - 12.3, x))     # паз вилки открыт от болта в сторону форсунки
    bolt = np.hypot(x - CLAMP_X * 1000.0, z) - 5.6
    return np.maximum(np.maximum(d, -slot), -bolt)


def build_injection(coll, M):
    import numpy as np
    HW._fig(FIG_I)
    ends = {}                                          # (s, i) → (точка у головки, по которой трубка уходит вниз)
    for s in (1, -1):
        for i in range(6):
            M4 = HH.head_matrix(s, i)
            up = _dirW(M4, (0, 1, 0)); dv = _dirW(M4, tuple(_D))
            ax0 = _W(M4, 0.0, 0.0, 0.0)
            # ---- форсунка: распылитель, гайка распылителя, корпус, электромагнит, клеммы; боковой штуцер с резьбой
            bm = bmesh.new()
            prof = [(0, -0.003), (0.0035, -0.003), (0.0040, 0.0061), (0.0085, 0.0062), (0.0085, 0.050), (0.0105, 0.052), (0.0105, 0.098), (0.0115, 0.100),
                    (0.0115, 0.128), (0.0100, 0.129), (0.0100, 0.132), (0.0115, 0.133), (0.0115, 0.137), (0.0100, 0.138), (0.0100, 0.141), (0.0115, 0.142),
                    (0.0115, 0.1475), (0.0130, 0.1480), (0.0130, 0.1515), (0.0115, 0.1520), (0.0115, 0.1720), (0.0130, 0.1730), (0.0130, H_TOP - 0.008), (0.0110, H_TOP - 0.006), (0.0110, H_TOP - 0.004), (0, H_TOP - 0.004)]
            _revW(bm, ax0, up, prof, 36)
            for sx in (1, -1):                                                                  # две клеммы
                _revW(bm, _W(M4, 0.0, H_TOP - 0.0045, sx * 0.005), up, [(0, 0), (0.0018, 0), (0.0018, 0.0085), (0, 0.0085)], 10)
            pa = _W(M4, 0.0, H_ARM, 0.0)
            _revW(bm, pa + dv * 0.010, dv, [(0, 0), (0.0062, 0), (0.0062, L_ARM - 0.026), (0.0046, L_ARM - 0.024), (0, L_ARM - 0.024)], 20)
            FST.stud(bm, pa + dv * (L_ARM - 0.0145), dv, 0.010, 0.0145)
            _obj(coll, M, "injector", "6219-11-3100", bm, "steel_light")
            bm = bmesh.new(); _revW(bm, _W(M4, 0, 0.0045, 0), up, [(0.0043, 0), (0.0084, 0), (0.0084, 0.0015), (0.0043, 0.0015)], 24, True)
            _obj(coll, M, "injector_gasket", "6261-71-6150", bm, "bronze")
            for hh in (0.070, 0.090):
                bm = bmesh.new(); _revW(bm, _W(M4, 0, hh, 0), up, [(0.0112 + 0.0007 * math.cos(2 * math.pi * k / 10), 0.0007 * math.sin(2 * math.pi * k / 10)) for k in range(10)], 28, True)
                _obj(coll, M, "injector_oring", "6219-71-1150", bm, "rubber")
            # ---- прижим, шайба, болт
            O = np.array(_W(M4, 0, 0, 0)); E = np.array([list(_dirW(M4, (1, 0, 0))), list(up), list(_dirW(M4, (0, 0, 1)))]).T
            G = SD.Grid(O, E, np.array([-16.0, 120.0, -14.0]) / 1000.0, np.array([58.0, 172.0, 14.0]) / 1000.0, 0.001)
            bm = G.mesh(_holder_field(G.P * 1000.0) / 1000.0)
            _obj(coll, M, "injector_holder", "6217-71-1161", bm)
            pb = _W(M4, CLAMP_X, 0.170, 0.0)
            bm = bmesh.new(); FST.ring_washer(bm, pb, up, 0.0055, 0.0100, 0.003)
            _obj(coll, M, "injector_holder_washer", "6217-71-1140", bm, "zinc")
            bm = bmesh.new(); FST.bolt(bm, pb + up * 0.003, up, 0.010, 0.070)
            _obj(coll, M, "injector_holder_bolt", "01437-01070", bm, "zinc")
            # ---- конец трубки: гайка на штуцере, втулка в туннеле, кольцо 13 у наружной грани, выход вдоль грани и вниз
            face_t = (HH.HZ - 0.0) / _D.z                                                       # путь по оси штуцера до наружной грани
            p_nut = pa + dv * (L_ARM - 0.0005)
            bm = bmesh.new()
            FST.hex_body(bm, pa + dv * (L_ARM - 0.014), dv, 0.0080, 0.012, bore=0.0051)           # накидная гайка S 13 на резьбе штуцера
            _revW(bm, p_nut, dv, [(0.0015, 0.0), (0.0054, 0.0), (0.0054, face_t - L_ARM + 0.004), (0.0032, face_t - L_ARM + 0.008), (0.0015, face_t - L_ARM + 0.008)], 20, True)
            p_out = pa + dv * (face_t + 0.008)
            zo = HH.HZ + 0.036 * _D.z                                                           # вертикальный участок в 34 мм от наружной грани
            P = [p_out, pa + dv * (face_t + 0.036), _W(M4, -0.022, H_ARM, zo), _W(M4, -0.022, 0.010, zo)]
            ends[(s, i)] = (P, bm, M4)
            bm2 = bmesh.new(); _revW(bm2, pa + dv * (face_t - 0.004), dv, [(0.0063 + 0.0008 * math.cos(2 * math.pi * k / 10), 0.0008 * math.sin(2 * math.pi * k / 10)) for k in range(10)], 24, True)
            _obj(coll, M, "injection_tube_oring", "07000-E2015", bm2, "rubber")
    # ---- трассы: вниз по наружной стороне ряда, по своей дорожке снаружи крышек толкателей, вдоль блока к своему ограничителю
    HW._fig(FIG_T)
    PN = {-1: ["6219-71-4111", "6219-71-4121", "6219-71-4131", "6219-71-4141", "6219-71-4151", "6219-71-4161"],
          1: ["6219-71-4211", "6219-71-4221", "6219-71-4231", "6219-71-4241", "6219-71-4251", "6219-71-4261"]}
    for s in (1, -1):
        tops = limiter_tops(s)
        order = sorted(range(6), key=lambda i: HB.bank_x(i, s))                                 # цилиндры по x; ограничители — в том же порядке
        y_run = tops[0].y + 0.038
        left = [i for n_, i in enumerate(order) if _mx(ends[(s, i)][0][-1]) < tops[n_].x]
        for n_, i in enumerate(order):
            P, bm, M4 = ends[(s, i)]
            xc = _mx(P[-1]); top = tops[n_]
            grp = left if i in left else [j for j in order if j not in left][::-1]
            rank = grp.index(i)                                                                 # дальний от рейки — ближняя дорожка
            last = P[-1]; ym = last.z
            if s < 0:                                    # правый ряд: дорожка под патрубками коллектора (y 0,334), спуск за насосом R.H.
                zl = s * (Z_RAIL + 0.012 + 0.008 * rank)
                zb = s * (Z_RAIL + 0.012 + 0.008 * (len(grp) - 1 - rank)) if i in left else zl      # в верхней дорожке передний цилиндр — снаружи
                xd = max(xc, X_PUMP_END + 0.014 * rank) if i in left else xc
                mid = [HF._bl(Vector((xc, Y_BUS, zb)))] + ([HF._bl(Vector((xd, Y_BUS, zb)))] if xd > xc + 0.04 else []) + [HF._bl(Vector((xd, 0.305, zl)))]
            else:
                zl = s * (Z_RAIL + 0.016 + 0.011 * rank)
                mid = [HF._bl(Vector((xc, min(ym - 0.03, 0.345), zl)))]
                xd = xc
            pts = P + mid + [HF._bl(Vector((xd, y_run, zl))), HF._bl(Vector((top.x, y_run, zl))),
                             HF._bl(Vector((top.x, y_run, top.z))), HF._bl(Vector((top.x, top.y + 0.001, top.z)))]
            path = HTO._round(pts, 0.016, 6)
            _pipeW(bm, path, TUBE_R[0], TUBE_R[1])
            FST.hex_body(bm, top - Vector((0, 0.012, 0)), Vector((0, 1, 0)), 0.0127, 0.018, bore=0.0072, conv=HF._bl)     # накидная гайка на ограничителе
            _obj(coll, M, "injection_tube", PN[s][n_], bm)
    return coll


def _mx(pb):
    return pb.x
