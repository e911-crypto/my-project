"""Опоры трубок впрыска, кожухи рамп, колпачки и трубки ТНВД → рампы SAA12V140E-3 (HD785-7), 23.12.2026.

Рисунки: 84 (A4050-002002, опоры), 85 (A4050-002003, колпачки), 86 (A4050-002004, трубки питания 6219-71-5141 / 5121 с опорами).
Рампы, кронштейн 6219-71-4410 и 12 трубок впрыска строит hd785_fuel_rails; здесь только то, что на них стоит. Все места опор — от трасс
FR.route / FR.radii и от коллектора hd785_intake (стенка, дно, торцы нижних болтов ног), своих чисел коллектора здесь нет.
Чтение рисунков, расхождения и ОЦЕНКИ — docs/measure/fuel_system_A4.md, раздел «Опоры трубок впрыска и питания». Оси двигателя, мм; s = +1 — L.H.
"""
import hd785_decals
import hd785_fuel_rails as FR
import hd785_head as HH
import hd785_intake as HI
from hd785_eng_lib import *  # noqa: F401,F403

PITCH, TR, RS, RSI = FR.PITCH, FR.TUBE_RO, 4.0, 2.0                                                # шаг ограничителей, радиусы трубок впрыска и питания (Ø8 × 2 — hd785_fuelpump.SUP_R)
X_, U = V(1, 0, 0), V(0, 1, 0)
W10, HOST_IM = "01643-31032", {1: "intake_manifold@6219-11-4310", -1: "intake_manifold@6219-11-4210"}
T11 = 6.0                                                                                          # толщина листа 11 (рис. 84) — ОЦЕНКА
H7 = 10.0                                                                                          # половина хомута М6: болт × 30 = две половины + лист 3,2 + гайка 4,8 + выход 2 — ОЦЕНКА
BOSS8, BOSS10 = (9.5, 22.0), (9.0, 22.0)                                                           # приливы под резьбу в коллекторе (полость — в 6 мм за стенкой) — ОЦЕНКА


# ------------------------------------------------------------------ коллектор: плоскости из hd785_intake
_e = lambda b: V(b.x, b.z, -b.y) * 1e3
_M0 = {s: HH.head_matrix(s, 0) for s in (1, -1)}


def box(y, d, s=1):
    """Короб коллектора: (высота, |z|) точки с местными высотой y и глубиной d (м)."""
    p = _e(_M0[s] @ HI._RB @ (HI._B @ Vector((0, y, HI._D(d))))); return p[1], abs(p[2])


YB, ZP = box(HI.YL0, HI.DL + 0.011)                                                               # дно короба; лицо стоек внутренней стенки
ZW, ZO, YP = box(HI.YL0, HI.DL + 0.015)[1], box(HI.YL0, HI.DL + 0.083 + HI.W)[1], box(HI.YT + 0.0075, HI.DL)[0]      # внутренняя и наружная стенки, верх перемычек
COL = {s: sorted(_e(HH.head_matrix(s, i) @ (HI._B @ Vector((bx, by, 0))))[0] for i in range(6) for bx, by in HH.IN_BOLTS if by < 0.06) for s in (1, -1)}      # нижние болты ног по x
GAPS = {s: [(COL[s][2 * i + 1] + COL[s][2 * i + 2]) / 2 for i in range(5)] for s in (1, -1)}        # середины просветов между ногами
GAPS = {s: [g[0] - (g[1] - g[0])] + g + [g[-1] + (g[1] - g[0])] for s, g in GAPS.items()}


def leg(s, x, h, q=0.0):
    """Точка у привалочных торцов нижних болтов ног (рис. 5, поз. 01011-81085): h — вверх по торцу от ряда болтов, q — наружу."""
    p = _e(_M0[s] @ (HI._B @ Vector((0, HH.IN_BOLTS[0][1] + h / 1e3, HI._D(HI.D_LO) + q / 1e3)))); p[0] = x; return p


def legn(s):
    return nrm(leg(s, 0, 0, 10.0) - leg(s, 0, 0, 0))


def legup(s):
    return nrm(leg(s, 0, 10.0) - leg(s, 0, 0))


def lp(h, q=0.0):
    p = leg(1, 0, h, q); return p[2], p[1]


def lpy(y, q=0.0):
    """Точка (|z|, y) плоскости q торцов ног на высоте y."""
    a, b = lp(0.0, q), lp(10.0, q); k = (y - a[1]) / (b[1] - a[1]); return a[0] + (b[0] - a[0]) * k, y


def col(s, x):
    return min(COL[s], key=lambda c: abs(c - x))


# ------------------------------------------------------------------ трассы
def return_ear(s):
    """Центр уха сливной трубки (рис. 81) на ограничителе давления рейки и ось болта-штуцера наружу."""
    o, x, u, n, _ = FR.axes(s); return o + x * FR.S_LIM + n * (FR.W_PORT + 38.2 + 1.2 + 5.5), n


def order(s):
    import hd785_block as HB
    return sorted(range(6), key=lambda i: HB.bank_x(i, s))


def seg(s, n, k):
    """Прямой участок k трубки n (между углами ломаной k и k + 1): концы и направление."""
    P = FR.route(s, n); r = FR.radii(P)
    def tan_(j):
        if j in (0, len(P) - 1):
            return 0.0
        a, b = nrm(P[j - 1] - P[j]), nrm(P[j + 1] - P[j]); return r[j - 1] * math.tan((math.pi - math.acos(max(-1, min(1, a @ b)))) / 2)
    d = nrm(P[k + 1] - P[k]); return P[k] + d * tan_(k), P[k + 1] - d * tan_(k + 1), d


def at(s, n, axis, val, m=8.0, steep=None):
    """Точка трубки n, где координата axis = val, с прямым участком m в обе стороны; None — если там гиб."""
    P = FR.route(s, n)
    for k in range(1, len(P) - 2):
        a, b, d = seg(s, n, k)
        if abs(d[axis]) < (steep or 0.05):
            continue
        t = (val - a[axis]) / d[axis]
        if m - 1.5 <= t <= (b - a) @ d - m + 1.5:
            return a + d * t, d
    return None


# ------------------------------------------------------------------ листы, хомуты
def zrad(line, t, R=3.0):
    """Радиусы гибов: толщина слева от хода; правый поворот — лист снаружи гиба (внутренний радиус R), левый — внутри (t + R)."""
    return [R if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < 0 else t + R for a, b, c in zip(line[:-2], line[1:-1], line[2:])]


def zlen(line, t, R=3.0):
    return X.path2([(a / 1e3, b / 1e3) for a, b in line], [q / 1e3 for q in zrad(line, t, R)], 5)[-1][0] * 1e3


def zstrip(bm, line, t, x0, s, outline, holes=(), g=1.0, rad=4.0, R=3.0):
    """Гнутый лист в осях (|z|, y): line — линия гиба, толщина слева от хода; outline [(s, d)] (против часовой) и holes [(s, d, r)] — развёртка, d = (x − x0)·g."""
    k = -s * g; o = [(a, b * k) for a, b in outline]; o = rpoly(o if k > 0 else o[::-1], rad if not isinstance(rad, list) else (rad if k > 0 else rad[::-1]), 4)
    return strip(bm, line, zrad(line, t, R), 0.0, t, V(x0, 0, 0), V(0, 0, s), U, V(-s, 0, 0), holes=[(a, b * k, c) for a, b, c in holes], outline=o)


def hf(k, pn, c, t, n, r, offs, bolts, h=H7, Lt=16.0, d=6, nuts=False):
    """Половина хомута, тело охватывает и пазы, и болты; offs, bolts — вдоль n × t."""
    W = (min(min(offs) - r - 3.5, min(bolts) - d / 2 - 3.6), max(max(offs) + r + 3.5, max(bolts) + d / 2 + 3.6))
    return k.half(pn, c, t, n, r, tuple(offs), h, W=W, Lt=Lt, bolt=tuple(bolts), d=d, nuts=nuts)


def clamps(k, pa, pb, c, t, n, r, offs, bolts, h=H7, d=6, Lt=16.0, nuts=True):
    """Пара половин: pa — со стороны n (под головкой болта), pb — с другой, с залитыми гайками (ОЦЕНКА: в каталоге гаек у болтов 21 нет). Возвращает n × t."""
    e = np.cross(nrm(n), nrm(t)); hf(k, pa, c, t, n, r, offs, bolts, h, Lt, d); hf(k, pb, c, t, -V(n), r, [-o for o in offs], [-b for b in bolts], h, Lt, d, nuts); return e


def nut_on(bm, p, a, d):
    """Приварная гайка кронштейна: p — плоскость листа, a — наружу."""
    FST.nut(bm, mv(V(p) + nrm(a) * 0.02), dv(a), d / 1e3, 0.8 * d / 1e3, conv=HF._bl)


# ------------------------------------------------------------------ рис. 84: кронштейны 1 / 2 с хомутами 7, кронштейн 4
def place7(s, n):
    """Хомут 7 трубки n: середина первого прямого участка, направление, болт в 9,5 мм наружу."""
    a, b, d = seg(s, n, 1); m = (a + b) / 2; h = nrm(V(d[0], 0, d[2])); q = V(-h[2], 0, h[0]); q = q if q[2] * s > 0 else -q; return m, d, q, m + q * 9.5


def tilt_tabs(bm, s, ys, tabs, h0=8.0, h1=26.0):
    """Полки листа — в плоскость под хомутом: сдвиг вершин только по высоте (лист стенки остаётся в своей плоскости), выше ys + h1 сдвига нет.
    tabs: [(x, точка плоскости, нормаль)]."""
    for h in (h0, h1):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-7, plane_co=mv(V(0, ys + h, 0)), plane_no=dv(U))
    for q in bm.verts:
        x, y, z = q.co.x * 1e3, q.co.z * 1e3, -q.co.y * 1e3
        if y < ys + h1:
            _, p, v = min(tabs, key=lambda r: abs(r[0] - x)); dy = p[1] - (v[0] * (x - p[0]) + v[2] * (z - p[2])) / v[1] - ys
            if dy > 0.8 * (h1 - h0):
                raise RuntimeError("полка на %.0f мм выше листа" % dy)
            q.co.z += dy * min(1.0, (ys + h1 - y) / (h1 - h0)) / 1e3
    bmesh.ops.triangulate(bm, faces=bm.faces[:])


def plates(coll, M):
    """Трубки у головок идут вниз наружу под 7…33° (hd785_fuel_rails), поэтому каждая полка отогнута по своей трубке; угол полки — ОЦЕНКА."""
    k = K(coll, M, "A4050-002002", "es_"); t = 3.2
    for s in (1, -1):
        n = V(0, 0, s); prs = ((1, 2), (3, 4), (5, 6)) if s > 0 else ((2, 1), (4, 3), (6, 5))        # w = s·x: слева и справа одна и та же деталь, справа повёрнута на 180°
        for j, pr in enumerate(prs):
            two = s > 0 and j == 0; C = [place7(s, q) for q in pr]; N = [nrm(U - c[1] * (c[1] @ U)) for c in C]; F = [c[3] - v * (H7 + 0.02 + t * v[1] / 2) for c, v in zip(C, N)]      # F — отверстие полки (середина толщины)
            w = [s * f[0] for f in F]; zb = [abs(f[2]) for f in F]; H0 = min(s * c for c in COL[s] if s * c > s * C[0][3][0] + 45.0); H = [H0] + [min((s * c for c in COL[s]), key=lambda v: abs(v - H0 - g)) for g in (78.0, 199.0)]
            ys = (C[0][0][1] + C[1][0][1]) / 2 - H7 - 0.02; yt = ys + 57.0; yh = yt - 14.0; z0 = ZP - 0.02 - t; ze = min(zb) - 11.0
            line = [(z0, yt), (z0, ys), (ze, ys)]; S = zlen(line, t); sa = 31.0; en = [S - (z - 11.0 - ze) for z in zb]; bm = bmesh.new()
            out = [(0, w[0] - 11), (en[0], w[0] - 11), (en[0], w[0] + 11), (sa, w[0] + 11), (sa, w[1] - 11), (en[1], w[1] - 11), (en[1], w[1] + 11), (sa, w[1] + 11), (sa, H[2] + 12), (0, H[2] + 12)]
            zstrip(bm, line, t, 0.0, s, out, [(yt - yh, h, 4.5) for h in H] + [(S - (z - ze), a, 3.25 + 0.5 * t * math.sqrt(1 - v[1] ** 2) / v[1]) for z, a, v in zip(zb, w, N)], g=float(s), rad=[3, 3, 3, 6, 6, 3, 3, 6, 4, 3])
            tilt_tabs(bm, s, ys, [(f[0], c[3] - v * (H7 + 0.02), v) for c, v, f in zip(C, N, F)])
            for c, v in zip(C, N):
                nut_on(bm, c[3] - v * (H7 + 0.02 + t * v[1]), -v, 6)
            k.ob("bracket", "6219-71-5480" if two else "6219-71-5410", bm)
            for h in (H[1:] if two else (H[0], H[2])):
                k.bolt("01435-00820", V(s * h, yh, s * z0), -n, into=HOST_IM[s], grip=t + 0.02, boss=BOSS8)
            for (m, d, q, b), v in zip(C, N):
                o = 9.5 if np.cross(v, d) @ q > 0 else -9.5
                clamps(k, "6261-71-6670", "6261-71-6670", m, d, v, TR, [0.0], [o], nuts=False); k.bolt("01435-00630", b + v * (H7 + 0.02), v)
            if two:
                front_bracket(k, s, H[0], yh)


def front_bracket(k, s, xh, yh):
    """Поз. 4 6219-71-8710: лист на переднем верхнем крае короба, отбортовка вниз перед торцом короба с гайкой болта 3 переднего отверстия кронштейна 2."""
    t, n = 3.2, V(0, 0, s); xe = min(COL[1]) + 17.0; zf = ZP + 0.02; zb = zf + 72.0; bm = bmesh.new()     # xe — торец короба (первый болт стоит перед ним)
    line = [(zf + 88.0, YP + 0.02 + t), (zf, YP + 0.02 + t), (zf, yh - 13.0)]                            # толщина: лист вниз от линии, отбортовка — наружу
    S = zlen(line, t); sc = 88.0 - 6.0; x1 = xe - 1.8; xb = xh + 34.0
    zstrip(bm, line, t, 0.0, s, [(0, xb - 13), (sc, xh - 15), (S, xh - 13), (S, x1), (sc, x1), (sc - 10, xh + 58), (sc - 26, xh + 58), (0, xb + 13)], [(16.0, xb, 5.5), (S - 13.0, xh, 4.5)], rad=[8, 4, 6, 6, 2, 4, 6, 8])
    nut_on(bm, V(xh, yh, s * (zf + t)), n, 8); k.ob("bracket", "6219-71-8710", bm); k.bolt("01435-00820", V(xh, yh, s * (ZP - 0.02 - t)), -n)
    k.bolt("01010-81025", V(xb, YP + 0.02 + t, s * (zf + 72.0)), U, W10, into=HOST_IM[s], grip=t + 0.02, boss=(9.0, 28.0))


# ------------------------------------------------------------------ рис. 84: кронштейны 9 на дне коллектора, хомуты 22 / 23 и 19 / 20 на спусках
def drops(coll, M):
    k = K(coll, M, "A4050-002002", "es_"); t = 3.2
    for s in (1, -1):
        n = V(0, 0, s)
        for gr in ((1,), (2,), (3, 4), (5,), (6,)):
            for y in (418.0, 412.0, 424.0, 430.0) + tuple(np.arange(406.0, 338.0, -4.0)):                               # место хомута — прямой участок спуска под дном короба
                Q = [at(s, q, 1, y, steep=0.6) for q in gr]
                if not all(Q):
                    continue
                c, d = np.mean([q[0] for q in Q], 0), nrm(np.mean([q[1] for q in Q], 0)); N = nrm(np.cross(d, X_)); N = N if N @ n > 0 else -N; E = np.cross(N, d)
                xg = min(GAPS[s], key=lambda g: abs(g - c[0])); two = len(gr) == 2
                offs = [float((q[0] - c) @ E) for q in Q] if two else [0.0]; b = 0.0 if two else 9.5 * (1 if (xg - c[0]) * E[0] > 0 else -1)
                Np = V(N[2] * s, N[1]); e = V(Np[1], -Np[0]); p0 = V(c[2] * s, c[1]) + Np * (H7 + 0.04); pb = c + E * b; tb = (V(pb[2] * s, pb[1]) - V(c[2] * s, c[1])) @ e; yb = YB - 0.02
                zc = p0[0] + e[0] * (yb - p0[1]) / e[1]; pe = p0 + e * (tb + 11.0); zv = ZP + 0.6; kn = []
                if zc < zv:                                                                                # лист 1 / 2 занимает |z| до ZP: крюк идёт отвесно за ним и доворачивает к хомуту
                    yk = p0[1] + e[1] * (zv - p0[0]) / e[0]; ym = (p0 + e * (tb - 9.0))[1]
                    zc, kn = zv, [(zv, yk)] if yk >= ym else [tuple(p0 + e * (tb - 9.0))]                       # излом не ниже верха хомута
                    if yk > yb - 8.0 or kn[0][0] < zv - 2.0:
                        continue                                                           # крюк не выходит из-за листа 1 / 2 — хомут ниже
                break
            else:
                raise RuntimeError("нет места хомута и крюка 9 на спуске трубок %s, ряд %d" % (gr, s))
            zo = max(zc + 31.0, ZW + 24.0); line = [(zo, yb), (zc, yb)] + kn + [(pe[0], pe[1])]; S = zlen(line, t)
            xs = min(max(pb[0], xg - 22.0), xg + 22.0); sc = zo - zc - 6.0; sb = S - 11.0; q = pb[0] - xs; bm = bmesh.new()
            zstrip(bm, line, t, xs, s, [(0, -25), (sc, -25), (sb - 11, q - 11.5), (S, q - 11.5), (S, q + 11.5), (sb - 11, q + 11.5), (sc, 25), (0, 25)], [(12.0, -15.5, 4.5), (12.0, 15.5, 4.5), (sb, q, 3.4)], rad=[5, 10, 12, 5, 5, 12, 10, 5])
            k.ob("bracket", "6219-71-5420", bm)
            for x in (-15.5, 15.5):
                k.bolt("01435-00820", V(xs + x, yb - t, s * (zo - 12.0)), -U, into=HOST_IM[s], grip=t + 0.02, boss=BOSS8)
            clamps(k, "6217-71-6650" if two else "6217-71-6670", "6217-71-6640" if two else "6217-71-6660", c, d, N, TR, offs, [b]); k.bolt("01435-00630", pb + N * (H7 + 0.06 + t), N)


# ------------------------------------------------------------------ рис. 84: кожухи 24 / 25, планки 28 / 29
H_BAR, H_AX = 13.0, {1: 97.0, -1: 99.0}                                                                         # полутолщина планки; её середина по оси ограничителя — ряд болтов 30 на стр. 328: y 251 (L.H.) / 245 (R.H.)
FOOT = dict(z=(50.0, 3.0), hw=31.0, hz=40.0, dz=-24.0)                                               # площадка кожуха 24 под хомуты 36 (рис. 86: 48 × 43, отверстия 30 × 24): от плоскости лап zl — край, начало, ряд болтов, второй ряд
SB = 15.0                                                                                          # половина шага болтов хомутов 5211 / 5171 (стр. 328: x −421 / −391 и −106 / −76)
EAR = dict(dx=-47.5, dz=40.0, y=25.0)                                                              # ухо кожуха 25 под болт 25: от переднего болта рампы вперёд, наружу от плоскости лап, выше оси рампы


def rail_frame(s):
    """Начало осей рампы, ось ограничителя A, нормаль стыка планок T (наружу поперёк трубок), плоскость лап кожуха |z|."""
    o, _, _, n, A = FR.axes(s); T = nrm(n - A * (A @ n)); return o, A, T, abs(o[2]) + FR.N_OUT + FR.HEX + 0.02


def bar(k, pn, s, sg, nuts):
    """Планка на шесть трубок: гребёнка с полукруглыми пазами, 7 отверстий между трубками; sg = +1 — наружная половина."""
    o, A, T, _ = rail_frame(s); n = T * sg; g = 0.4; L = 3 * PITCH + 11.0; pts = [(-L, g)]; r = TR + 0.02
    for q in range(6):
        c = (q - 2.5) * PITCH; a0 = math.asin(g / r); pts += [(c - r * math.cos(a0 + (math.pi - 2 * a0) * j / 10), r * math.sin(a0 + (math.pi - 2 * a0) * j / 10)) for j in range(11)]
    pts += [(L, g), (L, H_BAR - 1), (L - 1, H_BAR), (1 - L, H_BAR), (-L, H_BAR - 1)]; c = o + A * H_AX[s]; bm = bmesh.new()
    plate(bm, c - A * 5.0, X_, n, A, pts, 10.0, r=0.0); X7 = [(j - 3) * PITCH for j in range(7)]
    cut(bm, [(c + X_ * x + n * (H_BAR + 1.0), -n, 3.4, H_BAR + 2.0) for x in X7], 16)
    if nuts:
        for x in X7:
            nut_on(bm, c + X_ * x + n * H_BAR, n, 6)
    k.ob("clamp_bar", pn, bm, "black", PL)


def warning(coll, M, xc, s, p1, p2, t):
    """Табличка 6217-71-9331 (рис. 145 поз. 3) посередине наклонной грани крышки: 107 × 45 мм по фото двигателя (1,87 мм/пкс) — ОЦЕНКА ± 8 %. Раскладка и цвета — по фото,
    слова на нём не читаются: формулировка из руководства Komatsu — ОЦЕНКА (hd785_decals)."""
    k = K(coll, M, "A9810-002001", ""); d = np.subtract(p2, p1); d = d / np.hypot(*d); c = (np.add(p1, p2)) / 2 + np.array([-d[1], d[0]]) * (t + 0.02)
    o, n, v, u = V(xc, c[1], s * c[0]), V(0, d[0], -s * d[1]), V(0, -d[1], -s * d[0]), V(s, 0, 0); Q = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

    def lay(tag, rects, z, th, mat):
        bm = bmesh.new()
        for q in rects:
            plate(bm, o + n * z, u, v, n, Q(*q), th, r=0.0)
        k.ob("warning_plate" + tag, "6217-71-9331", bm, mat, 1400.0)
    lay("", [(-53.5, 53.5, -22.5, 22.5)], 0.0, 0.2, "ext_label"); hd785_decals.high_pressure(k, "6217-71-9331", o + n * 0.2, u, v, n)


def covers(coll, M):
    k = K(coll, M, "A4050-002002", "es_"); t = 3.2
    for s in (1, -1):
        o, A, T, zl = rail_frame(s); n = V(0, 0, s); bar(k, "6217-71-5261", s, 1, False); bar(k, "6217-71-5761", s, -1, True)
        P2 = lambda h, w: ((o + A * h + T * w)[2] * s, (o + A * h + T * w)[1]); xc, yo = o[0], o[1]; ye = yo + FR.E_UP; w = H_BAR + 0.02
        a, b = P2(H_AX[s] + 9.0, w), P2(H_AX[s] - 9.0, w); line = [a, b, (zl, ye + 14.0), (zl, ye - 12.0)]      # рис. 145: широкая наклонная грань (на ней табличка) до гиба над ушами, ниже — узкая полка
        S = zlen(line, t); e0, e1 = FR.S_EYE; low = S - 24.0 + 4.0; hs = [(9.0, (j - 3) * PITCH, 3.4) for j in range(7)] + [(S - 12.0, e, 4.6) for e in FR.S_EYE]; W = 3 * PITCH + 11.0
        o2 = [(0.0, -W), (0.0, W), (24.0, W + 6.0), (S - 26.0, e1 + 11.0), (S, e1 + 10.0), (S, e1 - 10.0), (low, e1 - 13.0), (low, e0 + 13.0)]
        if s > 0:                                                                                  # поз. 24: передняя лапа ниже, площадка с 4 отверстиями под хомуты 36 (рис. 86)
            yf = yo - H7 - 0.02 - t; line = line[:-1] + [(zl, yf), (zl + FOOT["z"][0], yf)]; ST_ = zlen(line, t); sf = ST_ - (FOOT["z"][0] - FOOT["z"][1] - 6.0); q = FOOT["hw"]
            o2 += [(S, e0 + 10.0), (sf, e0 + 10.0), (sf + 7.0, e0 + q), (ST_, e0 + q), (ST_, e0 - q), (sf + 7.0, e0 - q), (sf, e0 - 10.0), (S - 26.0, e0 - 11.0), (24.0, -W - 6.0)]
            sh = ST_ - (FOOT["z"][0] - FOOT["hz"]); hs += [(sh + v_, e0 + b_, 3.4) for v_ in (0.0, FOOT["dz"]) for b_ in (-SB, SB)]
        else:                                                                                      # поз. 25: у передней лапы — ухо наружу под болт 25 кронштейна 24 (рис. 84, 86)
            o2 += [(S, e0 + 10.0), (S, e0 - 10.0), (S - 26.0, e0 - 11.0), (24.0, -W - 6.0)]
        bm = bmesh.new(); zstrip(bm, line, t, xc, s, o2[::-1] if _area(o2) < 0 else o2, hs, rad=3.0)
        if s > 0:
            for b_ in (-SB, SB):
                nut_on(bm, V(xc + e0 + b_, yf, s * (zl + FOOT["hz"])), -U, 6)
        else:
            x1, xe, y1 = xc + e0 - 2.0, xc + e0 + EAR["dx"], yo + EAR["y"]; l2 = [(zl + 0.1, y1 + 24.0), (zl + 0.1, y1), (zl + EAR["dz"] + 14.0, y1)]; k2 = bmesh.new(); S2 = zlen(l2, t - 0.2)
            zstrip(k2, l2, t - 0.2, 0.0, s, [(0, xe - 6), (12, xe - 13), (S2, xe - 13), (S2, xe + 13), (22, xe + 13), (18, x1), (0, x1)], [(S2 - 14.0, xe, 5.5)], rad=[6, 6, 12, 12, 4, 2, 2]); boolean(bm, k2, "UNION")
        k.ob("rail_cover", "6219-71-4590" if s > 0 else "6219-71-4360", bm)
        warning(coll, M, xc, s, b, (zl, ye + 14.0), t)
        for j in range(7):
            k.bolt("01435-00635", o + A * H_AX[s] + T * (w + t + 0.02) + X_ * (j - 3) * PITCH, T)
        for e in FR.S_EYE:                                                                         # втулки 27 и болты 26 — в резьбовые головки болтов рампы 6217-71-5251
            p = V(xc + e, ye, s * (zl + t + 0.02)); k.spacer("6130-12-1961", p, n, 4.4, 8.0, 5.0); k.bolt("01010-80825", p + n * 5.02, n)


def _area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


# ------------------------------------------------------------------ рис. 84: промежуточные опоры 11…14
def mids(coll, M):
    k = K(coll, M, "A4050-002002", "es_"); t = 4.0; h27 = 27.0
    # 14 ×2 (L.H.): V-образный лист — наружная полка на стойке ноги у болта 15, низ, внутренняя полка с ухом под болт 21; спереди одна трубка (22 / 23), сзади две (19 / 20).
    # Стойка полки обходит нижний болт коллектора (ряд h = 0): спереди — сзади него, у пары — спереди (сзади трубка 5 уже поднимается в плоскость листа)
    s = 1; n = V(0, 0, s); nh = legn(s); t14 = 3.2; y0 = lp(h27 + 12.0, 0.02)[1]; ku = (y0 - lp(h27 + 2.0, 0.02)[1]) / 10.0
    for xb, gr, dx in ((COL[1][3], (1,), 12.0), (COL[1][7], (5, 6), 42.0)):
        t = t14; xc = xb - dx; Q = [at(s, q, 0, xc) for q in gr]; c = np.mean([q[0] for q in Q], 0); d = nrm(np.mean([q[1] * np.sign(q[1][0]) for q in Q], 0)); two = len(gr) == 2; m = nrm(np.cross(Q[0][0] - Q[1][0], d)) if two else nrm(n - d * (d @ n)); m = m if m @ n > 0 else -m; e = np.cross(m, d)
        offs = [float((q[0] - c) @ e) for q in Q] if two else [0.0]; b = 0.0 if two else 9.5 * np.sign(e[1]); pb = c + e * b
        tt = t if two else 0.0                                                                     # толщина слева от хода: полка вверх — линия снаружи листа, полка вниз — у хомута
        o_ = V(c[2], c[1]) + V(m[2], m[1]) * (H7 + 0.05 + (0.0 if two else 0.45) + tt); g_ = -m[1] / m[2]; zl = lambda y: o_[0] + (y - o_[1]) * g_; low, k_ = lpy(0, 0.02)[0], (lpy(100, 0.02)[0] - lpy(0, 0.02)[0]) / 100.0; ya = (zl(0.0) - low) / (k_ - g_)
        qh = pb + m * (H7 + 0.05 + (0.0 if two else 0.45) + tt)                                  # где ось болта 21 проходит сквозь лист
        yt = qh[1] + (11.0 if qh[1] > ya else -11.0); line = [lp(h27 + 12.0, 0.02), (zl(ya), ya), (zl(yt), yt)]; Rb = 1.5 if two else 3.0; S = zlen(line, t, Rb); s1 = 24.0; sv = max((y0 - 327.0) / ku, math.hypot(line[0][0] - line[1][0], line[0][1] - ya) - 14.0); bm = bmesh.new()
        hs = S - 11.0 * math.hypot(1.0, g_); sv = min(sv, hs - 13.5) if two else sv                # переход стойки в ухо не подрезает отверстие под болт 21
        o14 = [(0, -14), (s1 - 6, -31), (sv + 2, -31), (sv + 8, -dx - 11), (S, -dx - 11), (S, -dx + 11), (min(sv + 30, S - 1), -dx + 11), (min(sv + 16, S - 6), -13), (s1 + 3, -13), (s1, 11), (0, 11)] if two else \
              [(0, -11), (s1, -11), (s1 + 3, 13), (sv, 13), (sv + 6, -dx - 11), (S, -dx - 11), (S, -dx + 13), (min(sv + 26, S - 1), 4), (sv + 20, 42), (s1, 42), (0, 14)]
        zstrip(bm, line, t, xb, s, o14, [(12.0, 0.0, 5.5), (hs, qh[0] - xb, 3.4)], rad=[9, 8, 6, 6, 5, 5, 6, 6, 5, 5, 9] if two else [9, 5, 6, 3, 3, 8, 8, 6, 8, 12, 9], R=Rb)
        if not two:                                                                                # ухо довёрнуто вдоль трубки: плоскость под фланцем болта 21 перпендикулярна оси болта
            kx, d0 = -m[0] / m[2], qh[2] - zl(qh[1])
            for v in bm.verts:
                w = min(1.0, max(0.0, (ya - v.co.z * 1e3) / 22.0)); w = w * w * (3 - 2 * w); v.co.y -= w * (d0 + kx * (v.co.x * 1e3 - qh[0])) / 1e3
        k.ob("bracket", "6219-71-5430", bm); k.bolt("01010-81025", leg(s, xb, h27, t + 0.04), nh, W10, into=HOST_IM[s], grip=t + 0.04, boss=BOSS10)
        clamps(k, "6217-71-6650" if two else "6217-71-6670", "6217-71-6640" if two else "6217-71-6660", c, d, m, TR, offs, [b]); k.bolt("01435-00630", pb + m * (H7 + 0.07 + (0.0 if two else 0.45) + t), m)
    t = 4.0
    # 13 (R.H.): лист на стойке ноги, назад и внутрь — полка над трубкой 6 у спуска трубки 5, хомут 22 / 23, болт 21 сверху; внизу листа приварная гайка (рис. 84)
    s = -1; n = V(0, 0, s); nh = legn(s); xb = COL[-1][8]; xc = xb + 30.0; c, d = at(s, 6, 0, xc); d = d * np.sign(d[0]); yt = c[1] + H7 + 0.04 + t; zb = abs(c[2]) + 9.5
    line = [lp(h27 + 12.0, 0.02), lpy(yt, 0.02), (zb - 14.5, yt)]; S = zlen(line, t, 8.0); sv = math.hypot(line[0][0] - line[1][0], line[0][1] - yt); bm = bmesh.new(); sh = S - 14.5
    zstrip(bm, line, t, xb, s, [(0, -11), (22, -11), (26, 14), (sv + 14, 19), (S, 19), (S, 41), (sv + 10, 46), (16, 46), (0, 14)], [(12.0, 0.0, 5.5), (sh, 30.0, 3.4)], rad=[9, 5, 5, 8, 6, 6, 8, 10, 9], R=8.0)
    nut_on(bm, leg(s, xb + 34.0, h27 + 12.0 - 24.0, 0.02), -nh, 8); k.ob("bracket", "6219-71-8130", bm); k.bolt("01010-81025", leg(s, xb, h27, t + 0.04), nh, W10, into=HOST_IM[s], grip=t + 0.04, boss=BOSS10)
    e = np.cross(U, d); clamps(k, "6217-71-6670", "6217-71-6660", c, d, U, TR, [0.0], [9.5 * np.sign(e @ n)]); k.bolt("01435-00630", V(xc, yt + 0.02, s * zb), U)
    # 11 (R.H. спереди): три отверстия в один ряд 121 + 78 (рис. 84, деталь A: 107 и 68 пкс при 0,88 пкс/мм) — столбцы ног COL[3…5], ряд резьбовых гнёзд h27: переднее — под общим
    # болтом с кронштейном 21 (рис. 86 поз. 22), среднее — болт 5, заднее — крепёж другого рисунка, НЕТ ДАННЫХ. Пазы болтов 17 — на 37 и 153 мм от переднего отверстия, на 25,5 ниже.
    # Низ листа поднят и язык с приварной гайкой сужен: трубки 1 и 2 в hd785_fuel_rails проходят у самой плоскости листа и снаружи неё (|z| 411…433), на рис. 84 — внутри. ОЦЕНКА.
    T = T11; up = legup(s); X11 = COL[-1][3:6]; x0 = X11[0]; h12 = h27 - 25.5; X12 = (x0 + 37.0, x0 + 153.0); bm = bmesh.new(); r = lambda a, h: (x0 + a, h27 + h)
    slot = lambda x: [(x + 5.5 * math.cos(a), h12 + (2.5 if math.sin(a) > 0 else -2.5) + 5.5 * math.sin(a)) for a in np.linspace(0.01, 2 * math.pi - 0.05, 28)]
    plate(bm, leg(s, 0, 0, 0.02), X_, up, nh, rpoly([r(-16, 11), r(-16, -12), r(12, -13), (x0 + 19, -13), (x0 + 50, -13), (x0 + 50, -47), (x0 + 82, -47), (x0 + 82, -13), (x0 + 178, -13), r(186, -14), r(212, -14), r(212, 11)], [4, 5, 8, 6, 5, 6, 6, 5, 8, 6, 5, 4]), T,
          [(x, h27, 5.5) for x in X11] + [(X11[1], 0.0, 5.5)] + [slot(x) for x in X12])
    nut_on(bm, leg(s, x0 + 66.0, -34.0, 0.0), -nh, 10); k.ob("bracket", "6219-71-5451", bm)          # приварная гайка на внутренней стороне (рис. 84 — под жгут, номер не показан)
    k.bolt("01010-81025", leg(s, X11[1], h27, T + 0.04), nh, W10, into=HOST_IM[s], grip=T + 0.04, boss=BOSS10)
    for h_ in ("intake_bolt@01011-81085", "intake_washer@01643-31032"):                             # болт коллектора среднего столбца проходит сквозь лист (отверстие — ОЦЕНКА): шайба ложится на лист
        k.shift(h_, leg(s, X11[1], 0, 0), nh * (T + 0.04), "лист 11 под болтом коллектора")
    # 12 ×2: полоса на внутренней стороне листа вниз и наружу под его кромкой, хомуты под ней, болты 21 снизу; первая держит трубку 1, вторая — трубки 1 и 2 (наклон полки — по паре)
    t5 = 5.0; Z2 = lambda p: V(p[2] * s, p[1])
    for x, gr in zip(X12, ((1,), (1, 2))):
        Q = [at(s, q, 0, x)[0] for q in gr]; two = len(gr) == 2; c = np.mean(Q, 0); g = nrm(max(Q, key=lambda p: abs(p[2])) - min(Q, key=lambda p: abs(p[2]))) if two else n; g = nrm(g - X_ * (g @ X_)); m = nrm(np.cross(g, X_)); m = m if m[1] > 0 else -m
        cb = c if two else c - g * 9.5; a, pg = Z2(c + m * (H7 + 0.04)), Z2(g); l0, l1 = V(*lp(h12 + 12.0, -t5 - 0.02)), V(*lp(h12, -t5 - 0.02)); ld = nrm(l1 - l0)
        tt = np.linalg.solve(np.array([[ld[0], -pg[0]], [ld[1], -pg[1]]]), a - l0)[0]; cr = l0 + ld * tt; en = Z2(cb + m * (H7 + 0.04)) + pg * 11.0; line = [tuple(l0), tuple(cr), tuple(en)]; S = zlen(line, t5, 4.0); bm = bmesh.new()
        zstrip(bm, line, t5, x, s, [(0, -10), (S, -10), (S, 10), (0, 10)], [(12.0, 0.0, 5.5), (S - 11.0, 0.0, 3.4)], R=4.0)
        nut_on(bm, leg(s, x, h12, -t5 - 0.04), -nh, 10); nut_on(bm, cb + m * (H7 + 0.04 + t5), m, 6); k.ob("bracket", "6219-71-5330", bm); k.bolt("01010-81030", leg(s, x, h12, T + 0.04), nh, W10)
        c = V(x, c[1], c[2]); cb = V(x, cb[1], cb[2]); pn = "6217-71-6650" if two else "6217-71-6670"; e = np.cross(-m, X_)
        clamps(k, pn, pn, c, X_, -m, TR, [float((q - c) @ e) for q in Q] if two else [0.0], [float((cb - c) @ e)], nuts=False); k.bolt("01435-00630", cb - m * (H7 + 0.02), -m)


# ------------------------------------------------------------------ рис. 85: колпачки (резина) и пружинные скобы
def cap3(k, c, a, L=31.0, r=11.7, rt=TR, b=25.0):
    """Кожух 3 6217-71-9791 на гайке трубки: раструб с двумя валиками, тело по шестиграннику, горловина на трубке."""
    prof = [(r, 0.2), (r + 1.2, 0.2), (r + 1.6, 1.7), (r + 1.2, 3.2), (r + 1.6, 4.7), (r + 1.2, 6.2), (r + 1.2, b), (8.8, b + 2.6), (rt + 2.4, b + 3.6), (rt + 2.4, L), (rt + 0.05, L), (rt + 0.05, b + 1.4), (r, b + 0.2)]
    bm = bmesh.new(); rev(bm, c, a, prof, 32); return k.ob("cover", "6217-71-9791", bm, "rubber", RB)


def clip(k, pn, c, a, r, w=0.6, ears=6.0, up=None):
    """Пружинная скоба вокруг горловины: незамкнутое кольцо с двумя усиками."""
    a = nrm(a); u = perp(a) if up is None else nrm(V(up) - a * (V(up) @ a)); v = np.cross(a, u); R = r + w + 0.05; P = [V(c) + (u * math.cos(q) + v * math.sin(q)) * R for q in np.linspace(math.radians(28), math.radians(332), 22)]
    P = [P[0] + (nrm(P[0] - V(c))) * ears] + P + [P[-1] + nrm(P[-1] - V(c)) * ears]; bm = bmesh.new(); pipe(bm, P, w, 0.0, 8); return k.ob("clip", pn, bm, "zinc")


def caps(coll, M):
    k = K(coll, M, "A4050-002003", "es_")
    for s in (1, -1):
        o, A, T, _ = rail_frame(s)
        for j in range(6):
            cap3(k, o + X_ * (j - 2.5) * PITCH + A * (FR.H_HEX + 0.6), A)                             # на гайке трубки у ограничителя: от его шестигранника до планок 28 / 29
            c, a = FR.tunnel(s, j); c = c + a * (FR.S_HEX + 1.2); k.need("head_body", c + a * 18.0, -a, 14.8, 19.0, "выборка в стенке головки под колпачок 6217-71-9770"); L = FR.S_END - FR.S_HEX; bm = bmesh.new()  # колпачок 2 на шестиграннике гильзы у головки
            rev(bm, c, a, [(12.3, 0.0), (13.8, 0.0), (14.2, 1.5), (13.8, 3.0), (14.2, 4.5), (13.8, 6.0), (13.8, L - 2.2), (9.0, L + 0.8), (6.2, L + 1.8), (6.2, L + 6.0), (TR + 0.05, L + 6.0), (TR + 0.05, L + 0.4), (12.3, L - 1.4)], 32)
            k.ob("cap", "6217-71-9770", bm, "rubber", RB); clip(k, "6754-71-5750", c + a * (L + 4.0), a, 6.2, ears=4.0, up=U)


# ------------------------------------------------------------------ рис. 86: трубки ТНВД → рампы. Обе трубки борта — один номер: одна форма, сдвинутая вдоль двигателя на шаг штуцеров
# Рис. 86 (масштаб 1,69 пкс/мм при шаге штуцеров 58; сумма вектора трубки даёт x 199 при 201,5 по стр. 328) и вид слева стр. 328: подъём x −432 / −374, вершина угла y 347,
# дорожка вниз назад под 20,6° и наружу на 33 мм (на стр. 328 передняя трубка проходит перед подъёмом задней; на рис. 86 спуск к рейке наклонён внутрь на 50), спуск x −231 / −173. R.H.: дорожка ровная, внутрь на 62 мм; y дорожки и |z| плоскостей — ± 10 мм.
SUP = {1: dict(z1=55.0, y=346.6, tg=0.376, dz=33.0, zc=86.0), -1: dict(z1=65.0, y=319.0, tg=0.0, dz=-62.0)}      # z1 — от торца штуцера насоса до плоскости подъёма; zc — нижний угол от входа рейки


def supply_line(s, q):
    """Точки трубки q (0 — передний штуцер насоса) от торца штуцера насоса до входа рампы; ось штуцера; радиусы гибов. Обе трубки борта — одна форма, сдвинутая на шаг штуцеров."""
    import hd785_fuelpump as HFP
    tips, ax = HFP.delivery_tips("fl" if s > 0 else "fh"); ax = nrm(_e(ax)); t = _e(tips[q]); S = SUP[s]; o = FR.RAIL[s]
    xi = o["xc"] + FR.S_IN[q]; yi, zi = o["y"], o["z"] + FR.W_PORT; a = t + ax * S["z1"]; z1 = abs(a[2]); z2 = z1 + S.get("dz", 0.0); yb = S["y"] - S["tg"] * (xi - t[0])
    P = [t, a, V(t[0], S["y"], s * z1), V(xi, yb, s * z2), V(xi, yi, s * (zi + S["zc"] if s > 0 else z2)), V(xi, yi, s * (zi - 11.0))]
    return P, ax, [16.0, 38.0, 38.0, 25.0] if s > 0 else [16.0, 45.0, 45.0, 14.0]


def supply(coll, M):
    k = K(coll, M, "A4050-002004", "es_"); kc = K(coll, M, "A4050-002003", "es_")
    for s in (1, -1):
        n = V(0, 0, s)
        for q in range(2):
            P, ax, R = supply_line(s, q); bm = bmesh.new(); pipe(bm, fillet(P, R), RS, RSI, 18); t, e = P[0], P[-1] + n * 11.0
            FST.hex_body(bm, mv(t - ax * 10.0), dv(ax), 0.0127, 0.016, bore=0.0072, conv=HF._bl)      # накидная гайка на штуцере насоса
            FST.threaded_sleeve(bm, mv(e - n * 11.0), dv(n), 0.0109, 0.014, 0.0015, (RS + 0.05) / 1e3, external=True, n=24, conv=HF._bl)   # штуцерная гайка в бобышке рампы: М14 × 1,5
            FST.hex_body(bm, mv(e), dv(n), 0.0127, 0.011, bore=(RS + 0.05) / 1e3, conv=HF._bl); k.ob("supply_tube", "6219-71-5141" if s > 0 else "6219-71-5121", bm)
            # колпачки: у насоса — кожух 3 со скобами 4 и 5, у рампы — колпачок 1 со скобой 5 (рис. 85)
            cap3(kc, t - ax * 9.0, ax, L=32.0, r=11.3, b=19.0); clip(kc, "6156-71-9730", t + ax * 3.0, ax, 12.5, 0.8, 5.0); clip(kc, "6754-71-5750", t + ax * 20.0, ax, RS + 2.4, ears=4.0)
            bm = bmesh.new(); rev(bm, e, n, [(12.7, 0.3), (17.0, 0.3), (17.0, 3.2), (13.4, 4.2), (12.8, 11.5), (8.0, 16.0), (5.6, 17.5), (5.6, 22.5), (RS + 0.05, 22.5), (RS + 0.05, 15.0), (11.2, 11.6), (11.2, 2.0)], 32)
            kc.ob("cap", "6217-71-9780", bm, "rubber", RB); clip(kc, "6754-71-5750", e + n * 20.0, n, 5.6, ears=4.0)


def run_pair(s, x):
    """Середина и смещения двух трубок питания на дорожке у станции x (по средней линии)."""
    A, B = [supply_line(s, q)[0] for q in (0, 1)]; d = nrm(A[3] - A[2]); m = (A[2] + B[2]) / 2; c = m + d * ((x - m[0]) / d[0]); w = (B[2] - A[2]) / 2; w = w - d * (w @ d); return c, d, w


def supply_supports(coll, M):
    k = K(coll, M, "A4050-002004", "es_"); t, h27 = 4.0, 27.0; Z_ = V(0, 0, 1)
    # ---------------- L.H.: 3 на двух болтах 4 у передней ноги, 6 под его полкой, хомуты 27 / 28 на подъёме трубок (болты 29 снаружи)
    s = 1; n = V(0, 0, s); nh, up = legn(s), legup(s); X4 = COL[1][:2]; xm = sum(supply_line(1, q)[0][0][0] for q in (0, 1)) / 2; zs = abs(supply_line(1, 0)[0][2][2]); h3 = 12.6; qs = 21.0; h4 = 33.0; Xs = (X4[0] + 12.0, X4[1] - 12.0)
    line = [lp(h4 + 12.0, 0.02), lp(h3, 0.02), lp(h3, 50.0)]; S = zlen(line, t); bm = bmesh.new()
    zstrip(bm, line, t, 0.0, s, [(0, X4[0] - 13), (S, X4[0] - 9), (S, X4[1] + 9), (20, X4[1] + 13), (0, X4[1] + 13)], [(12.0, x, 5.5) for x in X4] + [(S - 50.0 + qs, x, 6.0) for x in Xs], rad=[6, 6, 6, 6, 6], R=5.0); k.ob("bracket", "6219-71-4550", bm)
    for x in X4:
        k.bolt("01010-81030", leg(s, x, h4, t + 0.04), nh, W10, into=HOST_IM[s], grip=t + 0.04, boss=BOSS10)
    zi = zs + H7 + 0.05; a = lp(h3 - 0.04 - t, 11.0); b = lp(h3 - 0.04 - t, 60.0); f = (zi - a[0]) / (b[0] - a[0]); cr = (zi, a[1] + (b[1] - a[1]) * f); yc = 260.0; line = [a, cr, (zi, yc - 13.0)]; S = zlen(line, t); sc = math.hypot(cr[0] - a[0], cr[1] - a[1]); bm = bmesh.new()
    zstrip(bm, line, t, 0.0, s, [(0, X4[0] - 6), (sc + 10, X4[0] - 6), (S - 18, X4[0] + 34), (S, xm - 62), (S, xm + 28), (S - 26, xm + 28), (S - 26, X4[1] + 12), (sc + 6, X4[1] + 7), (0, X4[1] + 7)], [(qs - 11.0, x, 5.5) for x in Xs] + [(S - 13.0, xm + q, 3.6) for q in (-SB, SB)], rad=[5, 8, 8, 6, 5, 5, 4, 6, 5])
    for x in Xs:
        nut_on(bm, leg(s, x, h3 - 0.04 - t, qs), -up, 10); k.bolt("01010-81030", leg(s, x, h3 + t + 0.02, qs), up, W10)
    rev(bm, V(xm - 48.0, yc - 1.0, s * (zi + t + 0.02)), n, [(3.4, 0), (8.0, 0), (8.0, 14.0), (3.4, 14.0)], 24); k.ob("bracket", "6219-71-4470", bm)       # приварная втулка (рис. 86) — под чужой хомут
    c = V(xm, yc, s * zs); e = np.cross(n, U); hw = abs(supply_line(1, 0)[0][0][0] - xm); clamps(k, "6217-71-5211", "6217-71-5171", c, U, n, RS, [-hw, hw], [-SB, SB])
    for q in (-SB, SB):
        k.bolt("01435-00640", V(xm + q, yc, s * (zi + t + 0.02)), n, "01643-30823")
    # 18: лист от стойки ноги вниз и назад к хомуту 34 ×2 на дорожке (одна над другой), болт 35 снаружи, гайка на листе изнутри
    xb = COL[1][2]; xc = xb + 77.0; c, d, w = run_pair(1, xc); m = nrm(np.cross(w, d)); m = m if m @ n > 0 else -m; q8 = c - m * (14.04 + t); dn = nrm(np.cross(X_, m)); dn = dn if dn[1] < 0 else -dn; yj = c[1] + 34.0; pj, pe = q8 + dn * ((yj - q8[1]) / dn[1]), q8 + dn * 13.0
    line = [lp(h27 + 12.0, 0.02), lpy(yj, 0.02), (pj[2], yj), (pe[2], pe[1])]; S = zlen(line, t); bm = bmesh.new(); s0 = S - 13.0; dx = xc - xb      # стр. 328: хомут x −265, y 295
    zstrip(bm, line, t, xb, s, [(0, -11), (24, -11), (28, 13), (54, 13), (S - 40, dx - 13), (S, dx - 13), (S, dx + 13), (S - 46, dx + 13), (58, 38), (22, 38), (0, 13)], [(12.0, 0.0, 5.5), (s0, dx, 4.5)], rad=[9, 5, 5, 8, 8, 8, 8, 14, 8, 12, 9])
    nut_on(bm, q8, -m, 8); k.ob("bracket", "6219-71-5490", bm); k.bolt("01010-81025", leg(s, xb, h27, t + 0.04), nh, W10, into=HOST_IM[s], grip=t + 0.04, boss=BOSS10)
    for m_ in (m, -m):
        o = float(w @ np.cross(m_, d)); hf(k, "6166-85-6721", c, d, m_, RS, sorted((-o, o)), [0.0], 14.0, 14.0, 8)
    k.bolt("01435-00840", c + m * 14.02, m)
    # 36 ×2 на площадке кожуха 24
    o = FR.RAIL[1]; c = V(o["xc"] + FR.S_EYE[0], o["y"], s * (rail_frame(1)[3] + FOOT["hz"])); clamps(k, "6217-71-5211", "6217-71-5211", c, Z_, U, RS, [-hw, hw], [-SB, SB], nuts=False)
    for q in (-SB, SB):
        k.bolt("01435-00630", c + X_ * q + U * (H7 + 0.02), U)
    # ---------------- R.H.: 24 на ухе кожуха 25, хомуты 36 на спуске, болты 37 снаружи, гайки на кронштейне
    s = -1; n = V(0, 0, s); o = FR.RAIL[-1]; zl = rail_frame(-1)[3]; hw = abs(supply_line(-1, 0)[0][0][0] - supply_line(-1, 1)[0][0][0]) / 2; xk, zk, yk = o["xc"] + FR.S_EYE[0], abs(supply_line(-1, 0)[0][3][2]), o["y"] + 56.0
    xe, y1, ze = xk + EAR["dx"], o["y"] + EAR["y"] + 3.0 + 0.04, zl + EAR["dz"]; t2 = 3.2; zp = zk - H7 - 0.04; line = [(ze + 13.0, y1 + t2), (zp, y1 + t2), (zp, yk + 13.0)]; S = zlen(line, t2); bm = bmesh.new()
    zstrip(bm, line, t2, 0.0, s, [(0, xe - 13), (S - 6, xe - 13), (S, xe + 4), (S, xk + 25), (S - 24, xk + 25), (S - 27, xe + 13), (0, xe + 13)], [(13.0, xe, 5.5)] + [(S - 13.0, xk + q, 3.4) for q in (-SB, SB)], rad=[9, 8, 8, 5, 5, 5, 9])
    for q in (-SB, SB):
        nut_on(bm, V(xk + q, yk, s * (zp - t2)), -n, 6); k.bolt("01435-00630", V(xk + q, yk, s * (zk + H7 + 0.02)), n)
    k.ob("bracket", "6217-71-5281", bm); k.bolt("01435-01025", V(xe, y1 + t2 + 0.02, s * ze), U); k.nut("01584-01008", V(xe, y1 - 3.0 - 0.06, s * ze), -U)
    clamps(k, "6217-71-5211", "6217-71-5211", V(xk, yk, s * zk), U, n, RS, [-hw, hw], [-SB, SB], nuts=False)
    # 21: полка над дорожкой, лист на переднем отверстии листа 11 (рис. 84) — общий болт 22; болт 33 сверху, хомут 32 / 31. Дорожка (стр. 328: y ≤ 330) ниже гнезда болта,
    # поэтому лист отогнут от полки вверх; на рис. 86 — вниз. ОЦЕНКА: высота ряда гнёзд ног не подтверждена
    xb = COL[-1][3]; q = 62.0; c, d, w = run_pair(-1, xb + q); yf = c[1] + H7 + 0.05 + t2; zc = abs(c[2]); q21 = T11 + 0.04 + t2; line = [(zc + 12.0, yf), lpy(yf, q21), lp(h27 + 12.0, q21)]; S = zlen(line, t2); bm = bmesh.new()
    zstrip(bm, line, t2, xb, s, [(0, q - 12), (S - 23, q - 12), (S - 23, -11), (S, -11), (S, 13), (S - 6, q + 12), (0, q + 12)], [(12.0, c[0] - xb, 3.4), (S - 12.0, 0.0, 5.5)], rad=[5, 6, 9, 9, 8, 12, 5]); k.ob("bracket", "6219-71-5350", bm)
    k.bolt("01010-81025", leg(s, xb, h27, q21 + 0.04), legn(s), W10, into=HOST_IM[s], grip=q21 + 0.04, boss=BOSS10); e = float(w @ np.cross(U, d)); clamps(k, "6217-71-6650", "6217-71-6640", c, d, U, RS, sorted((-e, e)), [0.0]); k.bolt("01435-00630", V(c[0], yf + 0.02, c[2]), U)
    # 12 на верхнем ухе заднего фланца корпуса привода, 9 за ним — полка под хомутами 27 / 28 у насоса, болты 29 снизу
    import hd785_fuelpump as HFP
    F = HFP.Frame("fh"); L = HFP.SPEC["fh"]["L"]; ears = [_e(F.P(L - HFP.T_EAR, *q)) for q in HFP.EARS["fh"]]; tips, ax = HFP.delivery_tips("fh"); T = [_e(q) for q in tips]; ax = nrm(_e(ax)); NR = nrm(U - ax * (ax @ U))
    c = (T[0] + T[1]) / 2 + ax * 38.0; t9 = 3.2; xf = ears[0][0] + 0.02; dn = 17.0; bm = bmesh.new()
    S = strip(bm, [(33.0, -H7 - 0.04), (xf - c[0], -H7 - 0.04), (xf - c[0], -H7 - 0.04 - t9 - dn - 12.0)], t9 + 3.0, 0.0, t9, c, X_, NR, ax, holes=[(33.0 + q, 0.0, 3.6) for q in (-SB, SB)] + [(-12.0, v, 5.5) for v in (-19.5, 19.5)],
              outline=lambda S: rpoly([(0, -12), (70, -16), (90, -32), (S, -32), (S, 32), (90, 32), (70, 16), (0, 12)], [4, 12, 12, 9, 9, 12, 12, 4]))
    H9 = [c + X_ * (xf - c[0]) + ax * v - NR * (H7 + 0.04 + t9 + dn) for v in (-19.5, 19.5)]
    for h in H9:
        nut_on(bm, h + X_ * t9, X_, 10)
    k.ob("bracket", "6219-71-4350", bm); e = clamps(k, "6217-71-5211", "6217-71-5171", c, ax, -NR, RS, [-hw, hw], [-SB, SB])
    for q in (-SB, SB):
        k.bolt("01435-00640", c + X_ * q - NR * (H7 + 0.06 + t9), -NR, "01643-30823")
    P = [(-h[2], h[1]) for h in H9 + ears]; pl = SD.hull_circles([(a, b, 13.5 if j < 2 else 10.5) for j, (a, b) in enumerate(P)], 24); RO = 18.0; x2 = xf - 0.04 - t; ed = nrm(V(P[1][0] - P[2][0], P[1][1] - P[2][1])); no = V(ed[1], -ed[0]); q0 = V(P[2]) + no * RO      # наружная кромка: от уха к полке 9
    loc = lambda p: ((V(p) - q0) @ no, (V(p) - q0) @ ed); Lp = [loc(p) for p in pl]; smin_ = min(a for a, _ in Lp); fl = 30.0; v0, v1 = 34.0, max(b for _, b in Lp) - 16.0; bm = bmesh.new()
    line = [(smin_ - 1.0, 0.0), (0.0, 0.0), (0.0, fl)]; Rb = t + 3.0; Sb = X.path2([(a / 1e3, b / 1e3) for a, b in line], [Rb / 1e3], 5)[-1][0] * 1e3; sh = lambda a: a - smin_ + 1.0
    ol = [(sh(a), b) for a, b in Lp if a < -1.0]; cm = np.mean(ol, 0); hull = sorted(ol, key=lambda p: math.atan2(p[1] - cm[1], p[0] - cm[0]))
    j = max(range(len(hull)), key=lambda q: np.linalg.norm(V(hull[q]) - V(hull[(q + 1) % len(hull)])) if hull[q][0] > sh(-8.0) and hull[(q + 1) % len(hull)][0] > sh(-8.0) else -1)
    body = hull[j + 1:] + hull[:j + 1]; body = body + [(sh(-1.0), v0 - 4.0), (Sb, v0 + 2.0), (Sb, v1 - 4.0), (sh(-1.0), v1 + 2.0)]
    hs = [(sh(loc(p)[0]), loc(p)[1], 5.5) for p in P] + [(Sb - 13.0, v0 + 16.0, 5.5)]
    strip(bm, line, Rb, 0.0, t, V(x2, q0[1], s * q0[0]), V(0, no[1], s * no[0]), X_, V(0, ed[1], s * ed[0]), holes=hs, outline=body); k.ob("bracket", "6219-71-4340", bm)
    for h in H9 + ears:
        k.bolt("01010-81025", V(x2 - 0.02, h[1], h[2]), -X_, W10)
    a3, e3 = V(0, no[1], s * no[0]), V(0, ed[1], s * ed[0]); p = V(x2 + fl - 13.0, q0[1], s * q0[0]) + e3 * (v0 + 16.0); a = p + a3 * 0.02; bm = bmesh.new()               # 15: шпилька с шестигранником на отбортовке — ОЦЕНКА места
    FST.stud(bm, mv(a - a3 * 20.0), dv(a3), 0.010, 0.01998, conv=HF._bl); FST.hex_body(bm, mv(a), dv(a3), 0.01133, 0.020, conv=HF._bl); FST.stud(bm, mv(a + a3 * 20.02), dv(a3), 0.010, 0.016, conv=HF._bl); k.ob("stud_bolt", "6215-71-4921", bm, "zinc")
    k.nut("01584-01008", p - a3 * (t + 0.02), -a3, W10); k.nut("01584-01008", a + a3 * 20.02, a3, W10)


OLD = ("es_", "@A4050-002004")                                                                     # прежние постройки этих рисунков


def build(coll, M):
    drop(coll, *OLD); plates(coll, M); drops(coll, M); covers(coll, M); mids(coll, M); caps(coll, M); supply(coll, M); supply_supports(coll, M); purge(); return coll
