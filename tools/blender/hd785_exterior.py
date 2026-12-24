"""Komatsu HD785-7 — наружные мелочи по фото заказчика (22.12.2026): надписи U0100-044001 на бортах, передние брызговики, ящик под
противооткатные башмаки R.H. и ящичек L.H., бампер с окнами-ступенями (патч рамы).

Замеры — docs/measure/exterior_front.md (IMG_1612, IMG_1591). Надпись — контуры чертежа Komatsu, место по отметке заказчика IMG_2643
(y 3,627…3,873, начало z 1,156 на чертеже габаритов). Оси машины: x — влево (+), y — вверх, z — вперёд.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_ext_lib as X  # noqa: E402
import hd785_frame_dims as D  # noqa: E402  (числа стыков рамы: BUMPER_HW)
import hd785_fastener as FST  # noqa: E402
from hd785_ext_lib import EX, EY, EZ, circ, path2, rect, rpoly  # noqa: E402
from hd785_frame import _bl  # noqa: E402

GU = "U0100-044001"
K = 0.246 / 336.0                                                    # м на пиксель контура надписи (высота 336 пкс = 0,246 м)
SX, SY0, SZ0 = 2.5930, 3.6340, 1.105                                 # плоскость листа борта в нише, низ и передний край надписи
SK = 0.160 / 0.246                                                   # высота на борту 0,160: плоская полоса листа между коробом пояса (y 3,79) и косынкой (3,63); по чертежу 0,246


def stripe(coll, M):
    """≡ HD785 на обоих бортах: полосы 561-93-81320 (×2) у переднего края, чёрное поле с HD785 (81370 / 81310)."""
    out = []; k = K * SK
    for s, pn in ((1, "561-93-81310"), (-1, "561-93-81370")):
        # u — слева направо для зрителя у борта; L.H.: перед слева; R.H.: перед справа
        eu, en = (-EZ, EX) if s > 0 else (EZ, -EX); W = (2382 - 52) * k
        o = V((s * (SX + 0.0004), SY0, SZ0 if s > 0 else SZ0 - W)); f = lambda px: (px - 52) * k; g = lambda py: (491 - py) * k
        fx = (lambda a, b: (f(a), f(b))) if s > 0 else (lambda a, b: (W - f(b), W - f(a)))
        bm = bmesh.new()
        for y0, y1 in ((155, 213), (247, 339), (373, 491)):
            a, b = fx(52, 592); X.plate(bm, o, eu, EY, en, rect(a, g(y1), b, g(y0)), 0.0005, r=0.0)
        out.append(X.obj(coll, M, "mark_stripe", "561-93-81320", GU, bm, "ext_blue", 1400.0))
        a, b = fx(631, 2382); bm = bmesh.new(); X.plate(bm, o, eu, EY, en, rect(a, g(491), b, g(155)), 0.0005, r=0.0)
        out.append(X.obj(coll, M, "mark_field", pn, GU, bm, "ext_black", 1400.0))
        t0 = f(692) if s > 0 else a + (b - a) - (1686 - 692) * k - (692 - 631) * k                                  # R.H.: текст у полос, читается слева направо
        for nm, px0, px1, mt in (("HD", 692, 1049, "ext_yellow"), ("785", 1070, 1686, "ext_white")):
            bm = bmesh.new(); X.logo(bm, nm, o + eu * t0 + EY * g(458) + en * 0.0005, eu, EY, en, (1686 - 692) * k, 0.0004); out.append(X.obj(coll, M, "mark_text", pn, GU, bm, mt, 1400.0))
    return out


# ================================================================ передние брызговики
def mudguards(coll, M):
    """Стальной щиток за стойкой и резиновый клапан под ним; высоты гиба: L.H. 1,43…1,51, R.H. 1,83…1,91 (IMG_1612 / IMG_1591). Каталожный номер не найден — ОЦЕНКА."""
    out = []; fig = "(передний брызговик)"
    for s, yf, yb in ((1, 1.470, 0.865),):                                # R.H. — щиток рубильника массы W3132-009004 (hd785_guards.rh_mudguard)
        x0, x1 = 1.462, 1.868; bm = bmesh.new(); t = 0.0045
        # профиль (z, y): сверху вниз, отгиб вперёд у клапана
        Q = path2([(4.395, 2.320), (4.440, yf + 0.045), (4.475, yf - 0.035), (4.480, yf - 0.125)], [0.05, 0.03], 5); S = Q[-1][0]
        w = x1 - x0; ctr = rpoly([(0, 0), (S, 0), (S, w), (S - 0.17, w), (0, w - 0.045)], [0.01, 0.006, 0.006, 0.05, 0.02], 4)
        bh = [circ(S - 0.055, q, 0.0065, 12) for q in (0.05, w / 2, w - 0.04)]; th = [circ(0.045, q, 0.0065, 12) for q in (0.06, w - 0.12)]
        X.bent(bm, ctr, bh + th, t, Q, lambda a, b, v: V((s * (x0 + v), b, a)))
        out.append(X.obj(coll, M, "mudguard_plate", "(без номера) mudguard bracket", fig, bm, "ext_black"))
        bm = bmesh.new(); Q2 = path2([(4.4835, yf - 0.045), (4.4870, yf - 0.20), (4.470, (yf + yb) / 2), (4.455, yb)], [0.2, 0.4], 5); S2 = Q2[-1][0]
        X.bent(bm, rpoly([(0, 0.004), (S2 - 0.02, -0.05 if s > 0 else 0.03), (S2, w - 0.002), (0, w - 0.002)], 0.006, 3), [], 0.008, Q2, lambda a, b, v: V((s * (x0 + v), b, a + 0.0002)), r=0.002)
        cut = bmesh.new()
        for q in (0.05, w / 2, w - 0.04):
            X.rev(cut, V((s * (x0 + q), yf - 0.090, 4.52)), -EZ, [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.08), (0.0, 0.08)], 12)
        X.boolean(bm, cut); out.append(X.obj(coll, M, "mudguard_flap", "(без номера) mudguard rubber", fig, bm, "ext_rubber", 1200.0))
        bm = bmesh.new(); X.plate(bm, V((0, 0, 4.4935)), EX, EY, EZ, rpoly(rect(*sorted((s * (x0 + 0.01), s * (x1 - 0.004)))[:1], yf - 0.110, sorted((s * (x0 + 0.01), s * (x1 - 0.004)))[1], yf - 0.066), 0.005, 3), 0.004,
                                  [circ(s * (x0 + q), yf - 0.090, 0.0065, 12) for q in (0.05, w / 2, w - 0.04)], r=0.001)
        out.append(X.obj(coll, M, "mudguard_strip", "(без номера) mudguard plate", fig, bm, "ext_black"))
        for q in (0.05, w / 2, w - 0.04):
            out += X.bolt(coll, M, fig, "01010-81230", "01643-31232", 0.012, 0.030, (s * (x0 + q), yf - 0.090, 4.4975), EZ) + X.nut_w(coll, M, fig, "01580-11210", "01643-31232", 0.012, (s * (x0 + q), yf - 0.090, 4.479), -EZ)
        for q in (0.06, w - 0.12):                                      # верхние болты — в приварные гайки уголка на опоре
            p = V((s * (x0 + q), 2.276, 4.4005)); out += X.bolt(coll, M, fig, "01010-81225", "01643-31232", 0.012, 0.025, p + EZ * 0.0002, EZ)
            bm = bmesh.new(); X.plate(bm, p - EZ * 0.0095, EX, EY, EZ, rpoly(rect(-0.022, -0.022, 0.022, 0.110), 0.005, 2), 0.005, [circ(0, 0, 0.0065, 12)], r=0.001); FST.nut(bm, p - EZ * 0.0095, -EZ, 0.012, 0.010, conv=_bl)
            out.append(X.obj(coll, M, "mudguard_tab", "(без номера) mudguard bracket", fig, bm, "ext_black"))
    return out


def box_lh(coll, M):
    """Узкий ящичек y 1,75…2,22 у левой стойки: снаружи стойки, грани вдоль неё (IMG_1612: x 1,559…1,662 на глубине лица стойки; IMG_1585: параллелограмм, глубина ≈ 0,47 высоты ⇒ 0,20 ± 0,03).
    Было x 1,4515…1,655 при z 4,56…4,69 — внутри стойки рамы v3 (наружная стенка 1,570). R.H. «ящик под башмаки» оказался рубильником массы W3132-009001 — см. hd785_guards.switch_box."""
    import hd785_frame_dims as D
    f = D.post_front_z; x0 = D.POST_XO + 0.0085; bm = bmesh.new()
    X.plate(bm, (x0, 0, 0), EZ, EY, EX, rpoly([(f(1.750) - 0.012, 1.750), (f(2.220) - 0.012, 2.220), (f(2.220) - 0.212, 2.220), (f(1.750) - 0.212, 1.750)], 0.008, 3), 1.672 - x0, r=0.004, nr=3)
    return [X.obj(coll, M, "box_lh", "(без номера) box, L.H.", "(ящичек L.H.)", bm, "ext_black", 1100.0)]


def tail_pad(coll, M):
    """Ковш выхода газа 561-84-82220 (рис. 687 поз. 12) на лице верхнего пояса у хвоста справа. 22.12.2026 (заказчик, IMG_2682 / IMG_2685): был сплошной
    брусок с V-низом — за деталь принята ТЕНЬ на борту. По IMG_1619 (камера c19, привязка к ступени пояса) и рис. 687: гнутый лист, лицо в плане
    наклонено — спереди вынос 24 мм, у хвоста 0,160 м (луч нижнего угла на IMG_1619 — 0,165, рис. 687 — 0,15; по тени — замечание заказчика IMG_2686; сначала было 0,127), верх и низ закрыты, задний торец открыт — отсюда выходит газ, греющий кузов (подтвердил заказчик 22.12.2026; на фото у задней кромки копоть). z −3,55…−4,125,
    y 3,906…4,201; вынос ± 0,015 м, толщина листа 6 мм — ОЦЕНКА."""
    x0, y0, y1, zf, zp, zr, d0, d1, t = 2.7375, 3.906, 4.201, -3.550, -4.071, -4.125, 0.026, 0.160, 0.006; n = 6; R = 0.014
    b = -0.008; zrb = zr - (0.0 - b) * (zp - zr) / d1                                                # тыл заведён в стенку борта на 8 мм
    P = [(zf, b), (zf, d0 - R)] + [(zf - R + R * math.cos(q), d0 - R + R * math.sin(q)) for q in (math.pi / 2 * k / n for k in range(1, n + 1))] + [(zp, d1), (zrb, b)]
    bm = bmesh.new(); X.plate(bm, V((-x0, y1, 0)), EZ, -EX, -EY, P, y1 - y0, r=0.010, nr=4)
    u = V((d1 - d0, 0, zp - zf)).normalized(); e = 0.20
    Q = [(zf - t, -0.05), (zf - t, d0 - t), (zp + u.z * e, d1 - t + u.x * e), (zp + u.z * e, -0.05)]
    cb = bmesh.new(); X.plate(cb, V((-x0, y1 - t, 0)), EZ, -EX, -EY, Q, y1 - y0 - 2 * t, r=0.0)
    import hd785_sdf as SD
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(cb, faces=cb.faces[:]); SD.bool_bm(bm, cb, "DIFFERENCE"); cb.free()
    vol = bm.calc_volume(signed=False); assert 0.0012 < vol < 0.0020, vol                                # лист 6 мм: лицо 0,17 + верх и низ 0,10 + перед 0,01 м2
    xs = -(x0 + 0.003); X.tube(bm, [V((xs, y0, zr + 0.004)), V((xs, y0, zf)), V((xs, y1, zf)), V((xs, y1, zr + 0.004))], 0.0045, 0.006, 8)      # угловой шов к борту
    return [X.obj(coll, M, "tail_pad", "561-84-82220", "T3110-094001", bm, "ext_yellow", 7850.0)]


# ================================================================ бампер (патч рамы)
BHW = D.BUMPER_HW                                                     # полуширина 1,595: ширина машины 3190 мм [Г9] (22.12.2026; было 1,575)
BY0, BY1, BZ = 1.090, 1.345, 5.012                                    # низ, верх, лицо (чертёж габаритов и IMG_1612; было 1,45 и низ 1,10; 22.12.2026 низ 1,050 → 1,090: высота 0,25 по стр. 208, 159, рис. 440 и IMG_1591)
BWIN = (1.166, 1.536, 1.118, 1.266)                                   # окна-ступени (IMG_1612; было 1,02…1,32 × 0,11)


CLR_B = ((0.232, 1.306), (0.232, 1.120), (0.820, 1.308), (0.820, 1.120))  # болты прозрачного щитка на лице бампера (x, y) — IMG_1612, камера c12


def bumper(bm, zm=None, z0=4.500, xi=None):
    """Бамперная балка: гнутая полоса (верх — лицо — низ, R 22), боковые коробы под стойками, окна-ступени с карманом. Задняя грань середины и
    внутренний край стоек — из hd785_frame (BUMPER_ZM, POST_XI): 22.12.2026 было 4,85 и 1,20 — под прежнее место радиатора."""
    import hd785_frame as F, hd785_frame_dims as DM
    t = 0.012; zm = F.BUMPER_ZM + t if zm is None else zm; xi = F.POST_XI if xi is None else xi; YT, ZF = BY1 - t, BZ - t; Q = path2([(zm, YT), (ZF, YT), (ZF, BY0 + t), (zm, BY0 + t)], 0.022, 6); S = Q[-1][0]     # линия гиба — внутренняя грань: толщина у X.bent наружу
    top = lambda z: z - zm; sy = lambda y: (ZF - zm - 0.022) + 0.022 * math.pi / 2 + (YT - 0.022 - y); low = lambda z: S - (z - zm)
    wins = [rpoly([(sy(BWIN[3]), a), (sy(BWIN[2]), a), (sy(BWIN[2]), b), (sy(BWIN[3]), b)], 0.022, 5) for a, b in ((BWIN[0], BWIN[1]), (-BWIN[1], -BWIN[0]))]
    foot = [circ(top(DM.GUARD_STRIP["hz"][1]), s * DM.GUARD_STRIP["hx"], 0.0072, 14) for s in (-1, 1)] + [circ(top(z), x, 0.0052, 14) for x, z in F.WINDBREAK]
    stp = [circ(low(4.955), x, 0.0052, 12) for x in (-1.52, -1.23)] + [circ(sy(y), x, 0.0070, 14) for x, y in CLR_B]
    xw = BHW - t + 0.0004; X.bent(bm, rect(0, -xw, S, xw), wins + foot + stp, t, [(s, a, b, w) for s, a, b, w in Q], lambda a, b, v: V((v, b, a)), r=0.0015)
    for s in (1, -1):
        xa, xb = sorted((s * xi, s * xw))
        c = rpoly([(z0, BY0), (BZ, BY0), (BZ, BY1), (z0, BY1)], [0.002, 0.034, 0.034, 0.002], 6)
        X.plate(bm, (s * BHW - (t if s > 0 else 0), 0, 0), EZ, EY, EX, c, t, r=0.002)
        F._box(bm, xa + (0 if s < 0 else 0), xb, BY0 + 0.0004, BY0 + t, z0 + t, zm); F._box(bm, xa, xb, BY1 - t, BY1 - 0.0004, z0 + t, zm)
        F._box(bm, xa, xb, BY0 + 0.0004, BY1 - 0.0004, z0, z0 + t); F._box(bm, *sorted((s * (xi + 0.0004), s * (xi + t))), BY0 + t - 0.0004, BY1 - t + 0.0004, z0 + t, zm + t)
        w0, w1 = sorted((s * BWIN[0], s * BWIN[1])); d = 0.110             # карман окна
        F._box(bm, w0 - 0.006, w1 + 0.006, BWIN[2] - 0.006, BWIN[3] + 0.006, BZ - t - d, BZ - t - d + 0.006)
        F._box(bm, w0 - 0.006, w1 + 0.006, BWIN[2] - 0.006, BWIN[2], BZ - t - d + 0.006, BZ - t); F._box(bm, w0 - 0.006, w1 + 0.006, BWIN[3], BWIN[3] + 0.006, BZ - t - d + 0.006, BZ - t)
        F._box(bm, w0 - 0.006, w0, BWIN[2], BWIN[3], BZ - t - d + 0.006, BZ - t); F._box(bm, w1, w1 + 0.006, BWIN[2], BWIN[3], BZ - t - d + 0.006, BZ - t)
        import hd785_frame_dims as FD_                                      # места — по болтам нижней ступени 561-54-8A810 (рис. 470); были x −1,52 / −1,23, z 4,850 / 4,955, болты шли мимо гаек
        for x, z in FD_.BUMPER_M12:
            if x * s > 0: FST.nut(bm, V((x, BY0 + t + 0.0002, z)), EY, 0.012, 0.010, conv=_bl)
    F._box(bm, -xi, xi, BY0 + 0.0004, BY1 - 0.0004, zm - t, zm + 0.0004)                    # задняя стенка между стойками
    for x, z in F.WINDBREAK:                                             # бобышки M12 под пластину 17 радиатора
        F._tube(bm, (x, BY1 - 0.0004, z), EY, 0.0051, 0.0150, F.Y_WB - BY1 + 0.0004, 24)
    for x, y in CLR_B:
        FST.nut(bm, V((x, y, BZ - t + 0.0002)), -EZ, 0.012, 0.010, conv=_bl)


def patch_bumper(fr):
    """Заменить бампер в сетке рамы сцены: удалить оболочки прежней балки, построить новую. Возвращает (объём до, после, удалено оболочек)."""
    from hd785_frame import _volume
    bm = bmesh.new(); bm.from_mesh(fr.data); bm.verts.ensure_lookup_table(); v0 = _volume(bm); seen = set(); kill = []; n = 0; zm = 0
    for v in bm.verts:
        if v.index in seen:
            continue
        st = [v]; isl = []; seen.add(v.index)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); st.append(b)
        xs = [abs(q.co.x) for q in isl]; ys = [q.co.z for q in isl]; zs = [-q.co.y for q in isl]
        if max(xs) <= 1.580 and min(ys) >= 1.045 and max(ys) <= 1.352 and min(zs) >= 4.485 and max(zs) <= 5.012:
            ped = max(zs) <= 4.875 and min(xs) >= 0.87 and max(xs) <= 1.215 and min(ys) >= 1.145 and max(ys) <= 1.24
            ins = min(xs) >= 0.669 and max(xs) <= 0.891 and max(zs) <= 4.852                # вставка лонжерона до бампера — не бампер (22.12: удалялась)
            if not ped and not ins:
                kill += isl; n += 1
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    nb = bmesh.new(); bumper(nb); bmesh.ops.recalc_face_normals(nb, faces=nb.faces[:]); me = bpy.data.meshes.new("tmp"); nb.to_mesh(me); nb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    v1 = _volume(bm); bm.to_mesh(fr.data); bm.free(); return v0, v1, n


def front_details(coll, M):
    """По IMG_1612 (камера c12): карта смазки на крышке левой стойки (x 1,175…1,524, y 1,703…1,881) и прозрачный щиток из поликарбоната на середине
    бампера на 4 болтах (номера в каталоге не найдены — НЕТ ДАННЫХ)."""
    import hd785_stairway as ST
    out = []; NC, UC, K = ST.NC, ST.UC, ST.K; y0 = 1.792; o = V((1.350, y0, ST.zC(y0))) + NC * 0.0039; w, h = 0.349, 0.178; bm = bmesh.new()
    X.plate(bm, o, EX, UC, NC, rpoly(rect(-w / 2, -h / 2 / K, w / 2, h / 2 / K), 0.006, 3), 0.0006, r=0.0002); out.append(X.obj(coll, M, "label_lube", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_label", 1200.0)); bm = bmesh.new()
    q = o + NC * 0.0006; R = lambda a, b, c_, d: X.plate(bm, q, EX, UC, NC, rect(a, b, c_, d), 0.0002, r=0.0)
    for k in range(19):                                                # строки таблицы слева и справа, схема машины посередине
        yk = -h / 2 + 0.012 + 0.0084 * k; R(-w / 2 + 0.008, yk, -w / 2 + 0.075 + 0.012 * ((k * 7) % 5) / 5, yk + 0.0022); R(-w / 2 + 0.100, yk, -w / 2 + 0.150, yk + 0.0022)
        if k % 2:
            R(w / 2 - 0.062, yk, w / 2 - 0.010, yk + 0.0022)
    for x in (0.030, 0.072):
        for y in (-0.060, -0.035, 0.0, 0.028, 0.052):
            R(x, y, x + 0.014, y + 0.012)
    R(0.048, -0.066, 0.051, 0.070); R(0.065, -0.066, 0.068, 0.070); R(0.050, 0.066, 0.067, 0.069); R(0.050, -0.066, 0.067, -0.063)
    for x in (-w / 2 + 0.004, w / 2 - 0.005):
        R(x, -h / 2 + 0.004, x + 0.001, h / 2 - 0.004)
    for y in (-h / 2 + 0.004, h / 2 - 0.005):
        R(-w / 2 + 0.004, y, w / 2 - 0.004, y + 0.001)
    out.append(X.obj(coll, M, "label_lube_text", "НЕТ ДАННЫХ", "U0100-044001", bm, "ext_black", 1200.0)); bm = bmesh.new()
    pts = [(0.205, 1.334), (0.205, 1.090), (0.244, 1.090), (0.244, 1.025), (0.802, 1.025), (0.802, 1.090), (0.848, 1.090), (0.848, 1.334)]
    X.plate(bm, V((0, 0, BZ + 0.0004)), EX, EY, EZ, rpoly(pts, [0.012, 0.012, 0.006, 0.012, 0.012, 0.006, 0.012, 0.012], 4), 0.005, [circ(x, y, 0.0068, 14) for x, y in CLR_B], r=0.0012)
    out.append(X.obj(coll, M, "bumper_shield", "НЕТ ДАННЫХ", "НЕТ ДАННЫХ", bm, "ext_glass", 1200.0))
    for x, y in CLR_B:
        out += X.bolt(coll, M, "НЕТ ДАННЫХ", "01010-81230", "01643-31232", 0.012, 0.030, V((x, y, BZ + 0.0056)), EZ)
    return out


def bumper_only(coll, M):
    bm = bmesh.new(); bumper(bm); return [X.obj(coll, M, "bumper_probe", "561-46-8A001", "J3100", bm, "ext_black")]


def build_exterior(coll, M):
    M = dict(X.mats(M)); M["ext_yellow"] = M["yellow"]; n0 = len(coll.objects)       # одна жёлтая краска с палубой и опорой
    stripe(coll, M); mudguards(coll, M); box_lh(coll, M); tail_pad(coll, M); front_details(coll, M)
    return list(coll.objects)[n0:]


def patch_head(fr):
    """Заменить в сетке рамы сцены блоки на стойках (выступали перед стенкой стойки) на блоки за стенкой. Возвращает число заменённых оболочек."""
    import hd785_frame as F
    bm = bmesh.new(); bm.from_mesh(fr.data); bm.verts.ensure_lookup_table(); seen = set(); kill = []; n = 0
    for v in bm.verts:
        if v.index in seen:
            continue
        st = [v]; isl = []; seen.add(v.index)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); st.append(b)
        ys = [q.co.z for q in isl]; zs = [-q.co.y for q in isl]
        if abs(min(ys) - 2.44) < 0.002 and abs(max(ys) - 2.86) < 0.002 and abs(max(zs) - 4.80) < 0.002 and abs(min(zs) - 4.28) < 0.002:
            kill += isl; n += 1
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    if not n:                                                              # рама v3: таких блоков нет — ничего не добавлять
        bm.free(); return 0
    wz = lambda y: D.post_front_z(y) - 0.0125
    head = [(4.31, 2.44), (4.28, 2.64), (4.28, 2.86), (wz(2.86), 2.86), (wz(2.44), 2.44)]; nb = bmesh.new()
    for s in (1, -1):
        xq = sorted((s * 1.2275, s * 1.4375)); F._prism_zy(nb, F._ccw(head), xq[0], xq[1], [F._circ(4.43, 2.70, 0.030, 24)[::-1]])
    bmesh.ops.recalc_face_normals(nb, faces=nb.faces[:]); me = bpy.data.meshes.new("tmp"); nb.to_mesh(me); nb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.to_mesh(fr.data); bm.free(); return n
