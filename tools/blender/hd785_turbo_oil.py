"""Маслопроводы турбокомпрессоров SAA12V140E-3 — рис. A1530-003003 «Turbocharger (Lubrication Piping)», поз. 7–35.

Состав по каталогу (на оба турбокомпрессора): трубки подвода 6219-51-8150 ×2 (7), ниппели 6162-73-4670 ×2 (8),
O-ring 07002-21423 ×2 (9), болты поворотного соединения 07206-31014 ×2 (10), шайбы-уплотнения 07005-01412 ×4 (11),
кронштейны 6219-51-8161 ×2 (12), хомуты 6934-52-6811 / 6810 (13), болты 01435-01040 ×2 (14), фланцы 6219-11-9250 L.H. (15)
и 6219-11-9260 R.H. (19), крышки 6219-11-9270 (16) и 6219-11-9280 (20), проставки 6691-41-8230 ×4 (17, 21),
болты 01435-00825 ×4 (18, 22), прокладки фланцев 6151-51-8161 ×2 (23), болты 01010-81035 ×4 (24), трубки слива
6219-51-8110 L.H. (30) и 6219-51-8120 R.H. (31), болты 01010-81025 ×4 (32), O-ring 07000-72021 ×2 (33),
болты 01435-01020 ×2 (34), прокладки слива 6151-51-8151 ×2 (35).
Поз. 1–3 (прокладка и крепёж турбины к коллектору) — в hd785_turbo.build_turbos; поз. 4–6 (заглушки водяных отверстий
корпуса подшипников) — с водопроводом A1530-003004, не построены. Поз. 25–29 (скоба, пластина, проставка и болты крепления
трубки 7 к патрубку «Air Intake Connector») не построены: патрубка от компрессора к охладителю наддувочного воздуха
в модели ещё нет.

По рисунку: фланец подвода — сверху корпуса подшипников (прокладка 23, два болта 24), над ним крышка 16/20 на двух
проставках 17 и болтах 18; трубка 7 подходит к фланцу сбоку гайкой; слив — снизу корпуса (прокладка 35, два болта 32),
трубка 30/31 уходит вниз к блоку (O-ring 33, болт 34); подвод на блоке — ниппель 8 с O-ring 9, поворотное соединение
(болт 10 и две шайбы 11), трубка у блока в хомуте 13 на кронштейне 12 (болт 14).
ОЦЕНКА: размеры фланцев, трубок и крышек (фото нет); трассы трубок и точки на блоке — в развале на полу «долины» блока
(на рис. 10 точки «a», «b» показаны на блоке без головок, привязка к модели не снята); отражение рядов модели
(см. hd785_turbo) — трассы строятся по фактическому положению турбокомпрессоров.
Оси — машинные координаты двигателя (x — вдоль коленвала, перёд −x; y — вверх; z — поперёк).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hd785_frame as HF  # noqa: E402
import hd785_wheel as HW  # noqa: E402

FIG = "A1530-003003"
# Трубки (подвод 7 с поз. 8–14, слив 30/31 с поз. 32–35) по указанию заказчика (18.12.2026) пока не строятся — займётся
# отдельный исполнитель. Строятся только детали на корпусе подшипников: прокладка 23, фланец 15/19, болты 24, проставки 17,
# крышка 16/20, болты 18. Штуцер фланца и отверстие слива свободны: ждут 6219-51-8150 и 6219-51-8110/8120 (рис. A1530-003003).
PIPES = False
RHO_ST, RHO_GK, RHO_RB = 7850.0, 1800.0, 1150.0
UP = Vector((0.0, 1.0, 0.0))
FL_PN = {1: ("6219-11-9250", "6219-11-9270", "6219-51-8110"), -1: ("6219-11-9260", "6219-11-9280", "6219-51-8120")}   # фланец, крышка, слив
# размеры, м — ОЦЕНКА (фото деталей нет)
GK_T = 0.0008                                  # прокладки 23, 35
FB_U, FB_V, FB_H = 0.047, 0.013, 0.019         # основание фланца подвода (полуразмеры, высота: болт 24 М10×35 − 16 мм резьбы)
SP_U, SP_R, SP_RI, SP_L = 0.040, 0.0065, 0.0045, 0.015    # проставки 17 (от оси, наружный и внутренний радиус, длина)
CV_U, CV_V, CV_T = 0.052, 0.020, 0.002         # крышка 16/20
TB_R, TB_RI = 0.006, 0.0045                    # трубка подвода 7, металлическая часть: Ø12 × 1,5
HS_R, HS_RI = 0.0075, 0.0045                   # гибкая часть 7: шланг Ø15 в стальной оплётке (фото IMG_2404: ≈1,2 Ø трубки) — ОЦЕНКА
FE_R, FE_L = 0.0095, 0.028                     # обжимные муфты шланга (фото: ≈ Ø19 × 28) — ОЦЕНКА
Y_J = 0.760                                    # высота соединения шланг/трубка снаружи у впускного патрубка (поз. 25 крепит здесь)
DR_R, DR_RI = 0.011, 0.009                     # трубка слива 30/31: Ø22 × 2 (по каналу слива Ø22 корпуса подшипников)
DF_U, DF_V, DF_H = 0.030, 0.016, 0.010         # фланец трубки слива у корпуса
BF_U, BF_V, BF_H = 0.032, 0.016, 0.008         # фланец трубки слива у блока
EYE_R, EYE_RI, EYE_H = 0.013, 0.0073, 0.016    # глазок поворотного соединения
Y_A, Z_OUT = 0.341, 0.560                      # высота точки «a» на стенке блока (под впускным коллектором), опуск трубки 7 снаружи — ОЦЕНКА по лучам
NIP_H = 0.010                                  # шестигранник ниппеля 8 над блоком


def _new():
    return bmesh.new()


def _rr(u, v, r, n=4):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx, cy = sx * (u - r), sy * (v - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _circ(cu, cv, r, n=16):
    return [(cu + r * math.cos(2 * math.pi * k / n), cv + r * math.sin(2 * math.pi * k / n)) for k in range(n)][::-1]


def _round(pts, R, n=6):
    """Ломаная со скруглёнными углами радиуса ≈R (дуга Безье между точками за R до и после вершины)."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        r = min(R, (b - a).length * 0.45, (c - b).length * 0.45)
        p0, p2 = b + (a - b).normalized() * r, b + (c - b).normalized() * r
        for k in range(n + 1):
            s = k / n
            out.append(p0 * (1 - s) ** 2 + b * 2 * s * (1 - s) + p2 * s * s)
    out.append(pts[-1])
    res = [out[0]]                                  # дробление длинных участков (для гладкого изгиба)
    for p in out[1:]:
        d = (p - res[-1]).length
        m = max(1, int(d / 0.02))
        for k in range(1, m + 1):
            res.append(res[-1] + (p - res[-1]) * (1.0 / (m - k + 1)))
    return res


def _pipe(bm, pts, ro, ri, seg=16):
    """Трубка (стенка ro − ri) вдоль ломаной pts, перенос рамки без скручивания, торцы — кольца."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tg = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    u = HF._perp(tg[0])[0]
    R_o, R_i = [], []
    for i in range(n):
        u = (u - tg[i] * u.dot(tg[i])).normalized()
        v = tg[i].cross(u)
        cs = [(math.cos(2 * math.pi * j / seg), math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        R_o.append([bm.verts.new(HF._bl(pts[i] + (u * c + v * s_) * ro)) for c, s_ in cs])
        R_i.append([bm.verts.new(HF._bl(pts[i] + (u * c + v * s_) * ri)) for c, s_ in cs])
    for i in range(n - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            bm.faces.new((R_o[i][j], R_o[i][j2], R_o[i + 1][j2], R_o[i + 1][j]))
            bm.faces.new((R_i[i][j], R_i[i + 1][j], R_i[i + 1][j2], R_i[i][j2]))
    for j in range(seg):
        j2 = (j + 1) % seg
        bm.faces.new((R_o[0][j], R_i[0][j], R_i[0][j2], R_o[0][j2]))
        bm.faces.new((R_o[-1][j], R_o[-1][j2], R_i[-1][j2], R_i[-1][j]))


def _ray(o, d):
    """Луч в машинных координатах → (расстояние, имя объекта) или (None, None)."""
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, HF._bl(Vector(o)), HF._bl(Vector(d)))
    if not hit:
        return None, None
    b = Vector((loc[0], loc[2], -loc[1]))
    return (b - Vector(o)).length, ob.name


def _floor(x, z, y0):
    """Высота пола развала блока под точкой (первое попадание луча вниз в cylinder_block)."""
    o = Vector((x, y0, z))
    for _ in range(12):
        d, nm = _ray(o, -UP)
        if d is None:
            return None
        if nm.startswith("cylinder_block"):
            return o.y - d
        o = o - UP * (d + 0.0005)
    return None


def _mid_z(x, z0, ys):
    """Середина прохода между деталями по z на высотах ys (лучи ±z от z0)."""
    zs = []
    for y in ys:
        a, _ = _ray((x, y, z0), (0, 0, 1)); b, _ = _ray((x, y, z0), (0, 0, -1))
        if a is not None and b is not None:
            zs.append(z0 + (a - b) / 2)
    return sum(zs) / len(zs) if zs else z0


def build_turbo_oil(coll, M, ports):
    """ports — hd785_turbo.TURBO_OIL (вызывать после build_turbos)."""
    HW._fig(FIG)
    bpy.context.view_layer.update()
    out, drill = [], []

    def P(tag, pn, bm, mat="steel", rho=RHO_ST, smooth=False):
        o = HF._obj(coll, M, tag, bm, mat, rho, smooth); HW._mark(o, tag, pn, o["mass"]); out.append(o); return o

    plan = {}
    for sgn, pt in (sorted(ports.items()) if PIPES else []):                  # трассы считаются до постройки трубок (лучи только по двигателю)
        di, dd = pt["inlet"], pt["drain"]
        xd = dd["c"].x
        zd = _mid_z(xd, 0.0, (0.47, 0.50, 0.53, 0.56))
        fd = _floor(xd, zd, 0.62)
        so = 1.0 if (di["c"].z > 0.0 if abs(di["c"].z) > 0.03 else sgn > 0) else -1.0     # «наружу» — от середины развала
        xe = di["c"].x - 0.120                             # поворотное соединение ≈ на 120 мм впереди фланца (ОЦЕНКА)
        def flat(xx, dxs, dys):                            # ровный участок стенки блока (точка «a» рис. 10): |z| плоскости или None
            zs_ = []
            for dx in dxs:
                for dy in dys:
                    d, nm = _ray((xx + dx, Y_A + dy, so * 0.345), (0, 0, -so))   # от 0,345: болты впускного коллектора дальше
                    if d is None or not nm.startswith("cylinder_block"):
                        return None
                    zs_.append(0.345 - d)
            return max(zs_) if max(zs_) - min(zs_) < 0.0005 else None
        EYE_S = ((-0.013, 0.0, 0.013), (-0.013, 0.0, 0.013))
        CL_S = ((-0.010, 0.0, 0.016, 0.032), (-0.009, 0.0, 0.009))
        wall = [None, None]
        for k in range(40):                                # глазок — на ближайшем свободном месте впереди фланца (крышки толкателей
            for xx in (xe - 0.005 * k, xe + 0.005 * k):   # и болты впускного коллектора оставляют полосу ≈ 25 мм по высоте)
                zw = flat(xx, *EYE_S)
                if zw is not None:
                    for j in range(20):                    # хомут — за глазком, к фланцу
                        xc = xx + 0.035 + 0.005 * j
                        zc = flat(xc, *CL_S)
                        if xc + 0.032 > di["c"].x - 0.050:
                            break
                        if zc is not None and abs(zc - zw) < 0.0005:
                            wall = [Vector((xx, Y_A, so * zw)), Vector((xc, Y_A, so * zw))]; break
                if wall[0] is not None: break
            if wall[0] is not None:
                xe = wall[0].x; break
        plan[sgn] = (xd, zd, fd, so, xe, wall)

    for sgn, pt in sorted(ports.items()):
        di, dd = pt["inlet"], pt["drain"]
        xd, zd, fd, so, xe, wall = plan[sgn] if PIPES else (0, 0, 0, (1.0 if di["c"].z > 0 else -1.0), 0, [None, None])
        pn_fl, pn_cv, pn_dr = FL_PN[sgn]
        # ---------- подвод: прокладка 23, фланец 15/19, болты 24, проставки 17, крышка 16/20, болты 18
        c, n, eu, ev = di["c"], di["n"], di["ew"], di["ea"]
        b = _new(); HF._prism_uv(b, c, eu, ev, n, HF._ccw(_rr(0.024, 0.013, 0.004)), GK_T,
                                 holes=[_circ(0, 0, 0.0062)] + [_circ(s * 0.018, 0, 0.0055) for s in (-1, 1)])
        P("turbo_oil_gasket_in", "6151-51-8161", b, "black", RHO_GK)
        f0 = c + n * GK_T
        b = _new(); HF._prism_uv(b, f0, eu, ev, n, HF._ccw(_rr(FB_U, FB_V, 0.005)), FB_H,
                                 holes=[_circ(s * 0.018, 0, 0.0055) for s in (-1, 1)] + [_circ(s * SP_U, 0, 0.0034) for s in (-1, 1)])
        sp_dir = eu if eu.z * so > 0 else -eu              # боковой штуцер — наружу от развала (рис. 10: трубка 7 уходит в сторону)
        hb = f0 + n * (FB_H / 2) + sp_dir * FB_U
        HF._rev(b, hb - sp_dir * 0.002, sp_dir, [(HF.TINY, 0), (0.0085, 0), (0.0085, 0.012), (HF.TINY, 0.012)], 20)
        P("turbo_oil_flange", pn_fl, b)
        ftop = f0 + n * FB_H
        for s in (-1, 1):
            b = _new(); HF._bolt(b, ftop + eu * (s * 0.018), n, 0.010, 0.035); P("turbo_oil_bolt_in", "01010-81035", b, "zinc")
            b = _new(); HF._tube(b, ftop + eu * (s * SP_U), n, SP_RI, SP_R, SP_L, 16); P("turbo_oil_spacer", "6691-41-8230", b)
            b = _new(); HF._bolt(b, ftop + eu * (s * SP_U) + n * (SP_L + CV_T), n, 0.008, 0.025); P("turbo_oil_cover_bolt", "01435-00825", b, "zinc")
        b = _new(); HF._prism_uv(b, ftop + n * SP_L, eu, ev, n, HF._ccw(_rr(CV_U, CV_V, 0.006)), CV_T,
                                 holes=[_circ(s * SP_U, 0, 0.0045) for s in (-1, 1)])
        P("turbo_oil_cover", pn_cv, b)
        if not PIPES:
            continue
        # ---------- трубка подвода 7 (6219-51-8150) — сборка из двух частей (фото заказчика IMG_2404):
        #   гибкий шланг в стальной оплётке: накидная гайка на штуцере фланца, обжимная муфта, дуга над впускным патрубком
        #   (A1310), муфта и шестигранник соединения внизу; металлическая трубка Ø12: вниз снаружи впускного коллектора,
        #   отгиб к стенке блока, вдоль стенки к глазку поворотного соединения (на фото — конец под чёрным колпачком)
        nut0 = hb + sp_dir * 0.010
        b = _new(); HF._rev(b, nut0, sp_dir, [(HS_R + 0.0003, 0), (0.0110, 0), (0.0110, 0.014), (HS_R + 0.0003, 0.014)], 6)
        P("turbo_oil_hose_nut", "6219-51-8150", b, "zinc")
        b = _new(); HF._rev(b, nut0 + sp_dir * 0.014, sp_dir, [(HF.TINY, 0), (FE_R, 0), (FE_R, FE_L), (HF.TINY, FE_L)], 20)
        P("turbo_oil_hose_ferrule", "6219-51-8150", b, "zinc", RHO_ST, True)
        if wall[0] is None or wall[1] is None:
            print("TURBO_OIL: стенка блока не найдена, ряд", sgn); continue
        nw = Vector((0.0, 0.0, so))
        Wp = wall[0]
        E = Wp + nw * (NIP_H + 0.002 + EYE_H / 2)
        zt = E.z
        x0 = nut0.x
        J = Vector((x0, Y_J, so * Z_OUT))                   # низ шестигранника соединения шланга с трубкой
        h0 = nut0 + sp_dir * (0.014 + FE_L)                 # начало шланга (за муфтой у фланца)
        h1 = J + UP * (0.014 + FE_L)                        # конец шланга (над муфтой у соединения)
        c1, c2 = h0 + sp_dir * 0.16, h1 + UP * 0.14
        hose = [h0 * (1 - u) ** 3 + c1 * 3 * u * (1 - u) ** 2 + c2 * 3 * u * u * (1 - u) + h1 * u ** 3 for u in [k / 40 for k in range(41)]]
        b = _new(); _pipe(b, hose, HS_R, HS_RI, 20); P("turbo_oil_hose", "6219-51-8150", b, "steel", 3000.0, True)
        b = _new(); HF._rev(b, J + UP * 0.014, UP, [(HF.TINY, 0), (FE_R, 0), (FE_R, FE_L), (HF.TINY, FE_L)], 20)
        P("turbo_oil_hose_ferrule", "6219-51-8150", b, "zinc", RHO_ST, True)
        b = _new(); HF._rev(b, J, UP, [(HF.TINY, 0), (0.0110, 0), (0.0110, 0.014), (HF.TINY, 0.014)], 6)
        P("turbo_oil_hose_joint", "6219-51-8150", b, "zinc")
        route = [J + UP * 0.001, Vector((x0, Y_A + 0.020, so * Z_OUT)), Vector((x0, Y_A, zt)), Vector((E.x + EYE_R - 0.001, Y_A, zt))]
        b = _new(); _pipe(b, _round(route, 0.040), TB_R, TB_RI)
        HF._tube(b, E - nw * (EYE_H / 2), nw, EYE_RI, EYE_R, EYE_H, 24)          # глазок припаян к трубке
        P("turbo_oil_tube_supply", "6219-51-8150", b, "steel_light", RHO_ST, True)
        # поворотное соединение у блока: ниппель 8 с O-ring 9, шайба 11, глазок, шайба 11, болт 10
        b = _new(); HF._rev(b, Wp - nw * 0.014, nw, [(0.0065, 0), (0.0085, 0), (0.0085, 0.014), (0.0125, 0.014), (0.0125, 0.014 + NIP_H), (0.0072, 0.014 + NIP_H), (0.0072, 0)], 6)
        P("turbo_oil_nipple", "6162-73-4670", b)
        b = _new(); HF._oring(b, Wp - nw * 0.002, nw, 0.0172, 0.0016); P("turbo_oil_oring_nipple", "07002-21423", b, "rubber", RHO_RB, True)
        for k, w0 in enumerate((NIP_H, NIP_H + 0.002 + EYE_H)):
            b = _new(); HF._tube(b, Wp + nw * w0, nw, 0.0072, 0.011, 0.002, 20); P("turbo_oil_seal_washer", "07005-01412", b, "zinc")
        bt = Wp + nw * (NIP_H + 0.004 + EYE_H)
        b = _new(); HF._bolt(b, bt, nw, 0.014, 0.004 + EYE_H + 0.012); P("turbo_oil_joint_bolt", "07206-31014", b, "zinc")
        drill.append((Wp, -nw, 0.0088, 0.016)); drill.append((Wp, -nw, 0.0122, 0.004))
        # хомут 13 (две половины с общим ушком) на кронштейне 12, болт 14 — на участке вдоль стенки блока
        Wc = wall[1]
        X = Vector((1, 0, 0))
        b = _new(); HF._prism_uv(b, Wc + X * 0.011, X, UP, nw, HF._ccw(_rr(0.021, 0.009, 0.003)), 0.004)
        o = P("turbo_oil_bracket", "6219-51-8161", b)
        bc = Wc + X * 0.020
        r = TB_R + 0.0002
        arc_lo = [(r * math.cos(a_), 0.020 + r * math.sin(a_)) for a_ in [-math.pi * k / 10 for k in range(11)]]
        arc_hi = [(r * math.cos(a_), 0.020 + r * math.sin(a_)) for a_ in [math.pi - math.pi * k / 10 for k in range(11)]]
        halves = (("6934-52-6810", [(-0.009, 0.004), (0.009, 0.004), (0.009, 0.020)] + arc_lo + [(-0.009, 0.020)], (0.004, 0.016)),
                  ("6934-52-6811", [(0.009, 0.030), (-0.009, 0.030), (-0.009, 0.020)] + arc_hi + [(0.009, 0.020)], (0.020, 0.010)))
        for pn_h, poly, (v0, hv_) in halves:
            b = _new(); HF._prism_uv(b, Wc - X * 0.008, UP, nw, X, HF._ccw(poly), 0.016)           # обхват трубки
            HF._prism_uv(b, Wc + X * 0.008 + nw * v0, X, UP, nw, HF._ccw([(0.0, -0.008), (0.024, -0.008), (0.024, 0.008), (0.0, 0.008)]), hv_,
                         holes=[_circ(0.012, 0.0, 0.0055)])                                              # ушко под болт 14
            P("turbo_oil_clamp", pn_h, b, "rubber", RHO_RB)
        HF._drill(o, [(bc + nw * 0.005, -nw, 0.0055, 0.006)]); o["mass"] = float(HF._volume_of(o) * RHO_ST)
        b = _new(); HF._bolt(b, bc + nw * 0.030, nw, 0.010, 0.040); P("turbo_oil_clamp_bolt", "01435-01040", b, "zinc")
        drill.append((bc, -nw, 0.00425, 0.012))
        # ---------- слив: прокладка 35, фланец трубки 30/31, болты 32, трубка вниз по проходу развала, фланец у блока, O-ring 33, болт 34
        c, n, eu, ev = dd["c"], dd["n"], dd["ew"], dd["ea"]
        pb = 0.021
        b = _new(); HF._prism_uv(b, c, eu, ev, n, HF._ccw(_rr(0.026, 0.013, 0.004)), GK_T,
                                 holes=[_circ(0, 0, 0.0112)] + [_circ(s * pb, 0, 0.0055) for s in (-1, 1)])
        P("turbo_oil_gasket_drain", "6151-51-8151", b, "black", RHO_GK)
        f0 = c + n * GK_T
        b = _new(); HF._prism_uv(b, f0, eu, ev, n, HF._ccw(_rr(DF_U, DF_V, 0.005)), DF_H,
                                 holes=[_circ(0, 0, DR_RI)] + [_circ(s * pb, 0, 0.0055) for s in (-1, 1)])
        fb = f0 + n * DF_H
        for s in (-1, 1):
            bb = _new(); HF._bolt(bb, fb + eu * (s * pb), n, 0.010, 0.025); P("turbo_oil_bolt_drain", "01010-81025", bb, "zinc")
        top_y = fd + 0.0003 + BF_H
        route = [fb - n * 0.001, fb + n * 0.025, Vector((xd, fb.y - 0.045, fb.z + (zd - fb.z) * 0.5)), Vector((xd, fb.y - 0.075, zd)),
                 Vector((xd, top_y - 0.001, zd))]
        _pipe(b, _round(route, 0.035), DR_R, DR_RI)
        # фланец у блока с ушком под болт 34 и хвостовик в отверстие блока
        bf = Vector((xd, fd + 0.0003, zd))                 # 0,3 мм над полом: прилегание через O-ring, не грань в грань
        HF._prism_uv(b, bf, Vector((1, 0, 0)), Vector((0, 0, 1)), UP, HF._ccw(_rr(BF_U, BF_V, 0.006)), BF_H,
                     holes=[_circ(0, 0, DR_RI), _circ(-0.020, 0, 0.0055)])
        HF._tube(b, bf - UP * 0.012, UP, DR_RI, DR_R, 0.012, 20)
        P("turbo_oil_tube_drain", pn_dr, b, "steel_light")
        b = _new(); HF._oring(b, bf - UP * 0.004, UP, 2 * DR_R + 0.0002, 0.0016); P("turbo_oil_oring_drain", "07000-72021", b, "rubber", RHO_RB, True)
        b = _new(); HF._bolt(b, bf + UP * BF_H + Vector((-0.020, 0, 0)), UP, 0.010, 0.020); P("turbo_oil_bolt_block", "01435-01020", b, "zinc")
        drill.append((bf, -UP, DR_R + 0.0003, 0.012))
        drill.append((bf, -UP, DR_R + 0.0035, 0.006))
        drill.append((bf + Vector((-0.020, 0, 0)), -UP, 0.00425, 0.016))
    blk = [o for o in coll.all_objects if o.name.startswith("cylinder_block")] if hasattr(coll, "all_objects") else []
    if blk and drill:
        o = blk[0]
        m0 = float(o.get("mass", 0.0)); v0 = HF._volume_of(o)
        HF._drill(o, drill)
        v1 = HF._volume_of(o)
        o["mass"] = m0 * v1 / v0 if v0 > 0 else m0
    return out


def build_unit(coll, M):
    """Для отдельной сборки узла (unit_build.py): порты берутся из уже построенных в этом же запуске турбокомпрессоров."""
    import hd785_turbo as HT
    return build_turbo_oil(coll, M, HT.TURBO_OIL)
