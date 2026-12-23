"""Литьё центральных секций выпускных коллекторов: 6215-11-5182 L.H. (рис. A1510-004001 поз. 2) и 6215-11-5172 R.H. (поз. 1).

Тело — поле расстояний в осях двигателя (мм; x назад, y вверх, z влево), затем сетка, прореживание и чистые отверстия (MANIFOLD).
Источники: рис. 6 каталога (форма: у R.H. горловина вертикальная, площадка горизонтальна; у L.H. длинный передний скат, площадка наклонена
наружу), лист мануала стр. 328 (C4H15020: оси и место турбин), фото 6215-11-5111 (фланцы, окна, труба — те же, что у концевых секций).
Место площадки поперёк двигателя (y, z, наклон) — совместный подбор по рис. 6 и листу 328, σ ≈ 9 мм и 3°.
ОЦЕНКА: место вдоль двигателя x = 64 для ОБЕИХ площадок — по боковым видам листа 328 (улитки турбин x 28…98 / 30…100, выходные торцы ≈ 124).
По рис. 6 площадка L.H. стоит по середине окон секции (x ≈ −46), то есть источники расходятся на ≈ 110 мм (у R.H. на ≈ 29 мм); взят мануал
по решению заказчика 23.12.2026. Стенка, галтели и бобышки датчиков — ОЦЕНКА (фото 5172/5182 нет). Не построен полукруглый прилив над фланцами L.H. (рис. 6): место НЕТ ДАННЫХ."""
import math
import numpy as np
import hd785_block as HB
import hd785_head as HH
import hd785_exhaust_cast as CAST

K = CAST.KF
T_PAD, PU, PV, R_PAD = 14.0, 74.0, 50.5, 10.0             # площадка под фланец турбины 148 × 101 (docs/measure/turbo_KTR110L…)
PAD_HOLES = [(su * 56.8, sv * 37.0) for su in (-1, 1) for sv in (-1, 1)]
PAD_WIN = (23.6, 19.25, 31.5, 12.0)                       # окна площадки: ± центр, полудлина, полуширина, радиус
# верх площадки: точка (x, y, z), наклон наружу от вертикали (градусы, + к z), граница горловины спереди/сзади — см. edges()
PAD = {1: dict(c=(64.0, 646.3, 126.9), t=44.8), -1: dict(c=(64.0, 689.9, -61.9), t=0.0)}
R_O, R_I = 31.4, 25.1                                     # труба центральной секции
R_BELL, RI_BELL, L_BELL = 44.0, 35.1, 47.1                # раструб под ниппель концевой секции (зазор 0,8)
WALL = 6.5


def frame(s):
    """Оси и точки секции борта s: окна, середина, площадка, оси горловины."""
    ca, sa = math.cos(HB.ALPHA), math.sin(HB.ALPHA)
    eh, ez = np.array([0, ca, s * sa]), np.array([0, -sa, s * ca])                      # вдоль цилиндра; наружу от развала (z головки)
    xw = sorted((HB.bank_x(i, s) + s * HH.EX_X) * 1e3 for i in (2, 3)); um = sum(xw) / 2
    ax = eh * (HB.L_DECK * 1e3 + HH.EX_Y * 1e3) + ez * (-HH.EX_Z * 1e3 - CAST.DC)       # ось трубы (y, z)
    t = math.radians(PAD[s]["t"]); n, h = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
    c = np.array(PAD[s]["c"]); w = np.array([0, c[1], c[2]]) - ax; Hn = float(np.linalg.norm(w)); w = w / Hn
    b = np.cross([1.0, 0, 0], w)
    if b @ ez > 0: b = -b                                                                  # поперёк горловины, к середине развала
    return dict(s=s, eh=eh, ez=ez, xw=xw, um=um, ax=ax, n=n, h=h, c=c, w=w, b=b, H=Hn, u0=um - CAST.PITCH - (CAST.PITCH / 2 + CAST.COLF - 4.0),
                u1=um + CAST.PITCH + (CAST.PITCH / 2 + CAST.COLF - 4.0))


def edges(f, q):
    """Передняя и задняя грани горловины на высоте q от оси трубы и косинусы их наклона. Верхние болты окон (h + 43) остаются открытыми."""
    x = f["c"][0]; top = f["H"] - T_PAD
    if f["s"] > 0:
        a0, a1, r0 = f["um"] - 64.0, x - 49.0, 31.0                                       # длинный передний скат (рис. 6, поз. 2)
        p = np.clip((q - r0) / (top - r0), 0, 1); xf = a0 + (a1 - a0) * np.sin(p * math.pi / 2)
        cf = 1 / np.sqrt(1 + ((a1 - a0) * math.pi / 2 / (top - r0) * np.cos(p * math.pi / 2)) ** 2)
        b0, b1, r1 = f["xw"][1] - 23.2 - 12.5, x + 49.0, 56.0                             # сзади — свод над верхними болтами заднего окна
        p = np.clip((q - r1) / (top - r1), 0, 1); xr = b0 + (b1 - b0) * (1 - np.cos(p * math.pi / 2))
        cr = 1 / np.sqrt(1 + ((b1 - b0) * math.pi / 2 / (top - r1) * np.sin(p * math.pi / 2)) ** 2)
        return xf, xr, cf, cr
    p = np.clip((q - 62.0) / (top - 72.0), 0, 1); p = p * p * (3 - 2 * p)                 # R.H.: передняя кромка вертикальна
    return np.full_like(q, x - 49.0), x + 36.0 + 13.0 * p, np.ones_like(q), np.full_like(q, 0.94)


def neck(P, f, pad_cap):
    r = P - f["ax"]; q = r @ f["w"]; v = r @ f["b"]; xf, xr, cf, cr = edges(f, q)
    p = np.clip(q / 48.0, 0, 1); hb = 27.0 + 10.5 * p * p * (3 - 2 * p); rr = 18.0
    a = np.maximum((xf - P[:, 0]) * cf, (P[:, 0] - xr) * cr) + rr; b = np.abs(v) - hb + rr
    d = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rr
    return d, np.maximum(-q, (P - f["c"]) @ f["n"] + pad_cap)


def features(f):
    """Датчики (2) и пробка 8 — со стороны развала под площадкой (рис. 6), место ОЦЕНКА."""
    at = lambda x, q: np.array([x, 0, 0]) + f["ax"] + f["w"] * q + f["b"] * 37.5
    q = f["H"] - T_PAD - 23.0; xf, xr, _, _ = edges(f, np.array([q])); xm = float(xf[0] + xr[0]) / 2
    if f["s"] > 0: return dict(sens=[at(xm - 13.0, q), at(xm + 13.0, q)], plug=at(xm - 48.0, 52.0), dir=f["b"])     # L.H.: пробка — на переднем скате
    return dict(sens=[at(xm - 27.0, q), at(xm + 27.0, q)], plug=at(xm, q), dir=f["b"])


def field(f):
    smin = CAST.smin

    def fn(P):
        x = P[:, 0]; r = P - f["ax"]; h = r @ f["eh"]; d = CAST.DC - r @ f["ez"]; rad = np.hypot(h, d - CAST.DC); u0, u1 = f["u0"], f["u1"]
        o = np.maximum(rad - R_O, CAST.slab(x, u0 + 10.0, u1 - 10.0))
        for a, b in ((u0 - 4.0, u0 + L_BELL), (u1 - L_BELL, u1 + 4.0)): o = smin(o, CAST.rcyl(rad, x, R_BELL, a, b, 2.0), 8.0)
        for c in f["xw"]:
            o = smin(o, np.maximum(CAST.rrect(x - c, h, 34.0, 30.0, 10.0), CAST.slab(d, CAST.D_FB - 2.0, CAST.DC)), 6.0)
            o = smin(o, np.maximum(CAST.rrect(x - c, h, CAST.FU, CAST.FV, CAST.FR), CAST.slab(d, CAST.T_G - 3.0, CAST.D_FB)), 3.0)
        o = smin(o, np.maximum(np.maximum(np.abs(h) - 4.0, CAST.slab(x, f["xw"][0], f["xw"][1])), CAST.slab(d, CAST.T_G + 4.0, CAST.DC)), 3.0)     # ребро между фланцами
        nk, cap = neck(P, f, T_PAD - 4.0); o = smin(o, np.maximum(nk, cap), 22.0)
        g = P - f["c"]; pu, pn, pv = g[:, 0], g @ f["n"], g @ f["h"]
        o = smin(o, np.maximum(CAST.rrect(pu, pv, PU, PV, R_PAD), CAST.slab(pn, -T_PAD, 3.0)), 7.0)
        F = features(f)
        for p, R in [(q, 9.5) for q in F["sens"]] + [(F["plug"], 13.0)]:
            q = P - p; t = q @ F["dir"]; o = smin(o, CAST.rcyl(np.linalg.norm(q - t[:, None] * F["dir"], axis=1), t, R, -14.0, 11.0, 1.0), 3.0)
        for c in f["xw"]:                                                                  # подрезка под проставки болтов (Ø19,6 + зазор)
            for su in (-1, 1):
                for sv in (-1, 1): o = np.maximum(o, -np.maximum(np.hypot(x - c - su * CAST.BX, h - sv * CAST.BY) - 11.3, CAST.D_FB - d))
        # полость
        c_ = np.maximum(rad - R_I, CAST.slab(x, u0 + L_BELL - 8.0, u1 - L_BELL + 8.0))
        for c in f["xw"]: c_ = smin(c_, CAST.funnel(x, h, d, c), 3.0)
        c_ = smin(c_, np.maximum(nk + WALL, cap + 4.0), 8.0)
        for su, sv in PAD_HOLES[1:3]:                                                       # карманы под головки болтов 6138-13-4510 снизу площадки (S 18, описанный Ø20,8)
            k = np.maximum(np.hypot(pu - su, pv - sv) - 12.5, CAST.slab(pn, -T_PAD - 14.0, -T_PAD)); o = np.maximum(o, -k); c_ = np.maximum(c_, WALL - k)     # канал обходит карман стенкой WALL
        fn.cav = c_
        return np.maximum(o, -c_)
    return fn


def build(s, step=1.25, ratio=0.22):
    """bmesh отливки в осях двигателя (координаты Blender, м): поле → сетка → прореживание → плоскости и отверстия."""
    import bpy, bmesh
    from mathutils import Vector
    import hd785_sdf as SD
    import hd785_gearcase as GC
    import hd785_frame as HF
    f = frame(s); E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T                 # столбцы: оси x, y, z двигателя в осях Blender (x, −z, y)
    zz = [f["ax"][2], f["c"][2]]
    G = SD.Grid((0, 0, 0), E, ((f["u0"] - 6) / 1e3, 0.462, (min(zz) - 95) / 1e3), ((f["u1"] + 6) / 1e3, 0.722, (max(zz) + 95) / 1e3), step / 1e3)
    bm = G.mesh_fn(field(f), 1e3); v = GC._vol(bm)
    if v < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("cen"); bm.to_mesh(me); o = bpy.data.objects.new("cen", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True
    new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm.clear(); bm.from_mesh(new)
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me); bpy.data.meshes.remove(new)
    V = lambda a: Vector([float(q) for q in a]); X = Vector((1, 0, 0)); c, n, h = V(f["c"]) / 1e3, V(f["n"]), V(f["h"])
    pt = lambda x, hh, d: np.array([x, 0, 0]) + f["ax"] + f["eh"] * hh + f["ez"] * (CAST.DC - d)
    q = bmesh.new(); HF._prism_uv(q, c, X, h, n, HF._ccw([(-.2, -.1), (.2, -.1), (.2, .1), (-.2, .1)]), 0.02); GC.bool_mf(bm, GC._norm(q))     # верх площадки
    um = f["um"]; q = bmesh.new()
    HF._prism_uv(q, V(pt(um, 0, CAST.T_G)) / 1e3, X, V(f["eh"]), V(f["ez"]), HF._ccw([(-.16, -.09), (.16, -.09), (.16, .09), (-.16, .09)]), 0.02); GC.bool_mf(bm, GC._norm(q))
    for e, u in ((-1, f["u0"]), (1, f["u1"])):                                            # торцы раструбов и расточка под ниппель
        q = bmesh.new(); GC.slab(q, f["ax"][2] - 80, f["ax"][2] + 80, f["ax"][1] - 80, f["ax"][1] + 80, *sorted((u, u + e * 12.0))); GC.bool_mf(bm, GC._norm(q))
        q = bmesh.new(); GC.cyl_dir(q, (u, f["ax"][1], f["ax"][2]), (-e, 0, 0), RI_BELL, 44.0, 72); GC.bool_mf(bm, GC._norm(q))
    q = bmesh.new()
    for xw in f["xw"]:
        for su in (-1, 1):
            for sv in (-1, 1): GC.cyl_dir(q, pt(xw + su * CAST.BX, sv * CAST.BY, CAST.T_G - 1), -f["ez"], CAST.BR, 26.0, 24)
    for su, sv in PAD_HOLES: GC.cyl_dir(q, f["c"] + np.array([su, 0, 0]) + f["h"] * sv + f["n"], -f["n"], 6.5, T_PAD + 4.0, 24)
    F = features(f)
    for p in F["sens"]: GC.cyl_dir(q, p + F["dir"] * 11.0, -F["dir"], 6.0, 24.0, 24)
    GC.cyl_dir(q, F["plug"] + F["dir"] * 11.0, -F["dir"], 8.0, 24.0, 24)
    GC.bool_mf(bm, GC._norm(q)); q = bmesh.new()
    cx, wx, wv, wr = [a / 1e3 for a in PAD_WIN]
    for e in (-1, 1):
        P = [(e * cx + a, b) for a, b in _rr(wx, wv, wr)]; HF._prism_uv(q, c + n * 0.002, X, h, -n, HF._ccw(P), (T_PAD + 9.0) / 1e3)
    GC.bool_mf(bm, GC._norm(q))
    return bm, f, F


def _rr(hx, hy, r, n=6):
    P = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); P.append((sx * (hx - r) + r * math.cos(a), sy * (hy - r) + r * math.sin(a)))
    return P
