"""Центр отдыха и спорта «Самал», 60×30 м: фасад, кровля, крыльцо с пандусом, все двери (наружные и внутренние).
python3 bld_sport.py -- <папка превью>   → sport.glb, sport_doors.glb. План — rm_sport_plan.py; y = 0 — верх мощения."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blib
from blib import *
import rm_sport_plan as P_
from rm_sport_plan import *
PI = math.pi

def mats():
    d = dict(sp_l1=mat("bld_sp_light_a", (0.60, 0.585, 0.55), 0.55), sp_l2=mat("bld_sp_light_b", (0.56, 0.545, 0.51), 0.55), sp_l3=mat("bld_sp_light_c", (0.635, 0.62, 0.585), 0.55),
             sp_d1=mat("bld_sp_dark_a", (0.095, 0.105, 0.112), 0.5), sp_d2=mat("bld_sp_dark_b", (0.115, 0.125, 0.132), 0.5), sp_sea=mat("bld_sp_sea", (0.035, 0.15, 0.18), 0.5),
             sp_back=mat("bld_sp_back", (0.02, 0.021, 0.023), 0.8), sp_sign=mat("bld_sp_sign", (0.88, 0.87, 0.84), 0.35), sp_warm=mat("bld_sp_warm", (0.9, 0.85, 0.75), 0.3), sp_mem=mat("bld_sp_membrane", (0.42, 0.42, 0.41), 0.8), sp_door=mat("bld_sp_door", (0.30, 0.33, 0.34), 0.45), tac=mat("bld_sp_tactile", (0.72, 0.52, 0.03), 0.7), granite=MT["int_granite"], anti=MT["int_tile_antiskid"])
    MT.update(d); return MT

def cells(a0, a1, ops, k, step):
    """Границы рядов плит: края проёмов и равные доли между ними."""
    e = sorted({a0, a1} | {round(o[i], 3) for o in ops for i in (k, k + 1) if a0 < o[i] < a1}); out = [e[0]]
    for p, q in zip(e[:-1], e[1:]): n = max(1, int(round((q - p) / step))); out += [p + (q - p) * (i + 1) / n for i in range(n)]
    return out
def clad(G, name, ax, c, sg, a0, a1, y0, y1, ops=(), ms=("sp_l1",), pw=1.2, ph=0.9, rnd=None, back=True, t=0.28, skip=()):
    """Навесной фасад: несущая стена, зазор, плиты с открытыми швами 8 мм; швы идут по краям окон."""
    if back: G.wall(name + "_core", MT["sp_back"], ax, c - sg * 0.045, sg, t - 0.045, a0, a1, y0, y1, ops)
    U, V_ = cells(a0, a1, list(ops) + list(skip), 0, pw), cells(y0, y1, list(ops) + list(skip), 2, ph)
    for u0, u1 in zip(U[:-1], U[1:]):
        for v0, v1 in zip(V_[:-1], V_[1:]):
            u, v = (u0 + u1) / 2, (v0 + v1) / 2
            if any(o[0] < u < o[1] and o[2] < v < o[3] for o in list(ops) + list(skip)) or u1 - u0 < 0.03 or v1 - v0 < 0.03: continue
            G.w(name, MT[rnd.choice(ms)], ax, c - sg * 0.022, c, u0 + 0.004, u1 - 0.004, v0 + 0.004, v1 - 0.004)
def battens(G, name, ax, c, sg, a0, a1, y0, y1, m="int_wood_pine", p=0.075, w=0.048):
    """Рейки деревянной вставки на тёмной подложке."""
    n = max(1, int(round((a1 - a0) / p)))
    for i in range(n): u = a0 + (i + 0.5) * (a1 - a0) / n; G.w(name, MT[m], ax, c - sg * 0.030, c + sg * 0.014, u - w / 2, u + w / 2, y0 + 0.01, y1 - 0.01)
def reveal(G, ax, c, sg, o, m="alu_dark", out=0.03, d=0.12):
    u0, u1, v0, v1 = o; a, b = c + sg * out, c - sg * d; q = 0.014
    G.w("wall_reveal", MT[m], ax, a, b, u0 - q, u0 + 0.004, v0 - q, v1 + q); G.w("wall_reveal", MT[m], ax, a, b, u1 - 0.004, u1 + q, v0 - q, v1 + q); G.w("wall_reveal", MT[m], ax, a, b, u0, u1, v1 - 0.004, v1 + q); G.w("wall_reveal", MT[m], ax, a + sg * 0.03, b, u0 - q, u1 + q, v0 - q, v0 + 0.004)
def glazing(G, ax, c, sg, o, mull, trans=(), fm=None):
    """Витраж: рама, импосты, ригели, прижимные крышки снаружи; откосы из металла."""
    fm = fm or MT["alu_dark"]; reveal(G, ax, c, sg, o); window(G, ax, c - sg * 0.02, sg, *o, mull=mull, fm=fm, sill=False, name="window_sp")
    u0, u1, v0, v1 = o
    for y in trans: G.w("window_sp_frame", fm, ax, c - sg * 0.07, c - sg * 0.13, u0 + 0.05, u1 - 0.05, y - 0.0275, y + 0.0275); G.w("window_sp_cap", fm, ax, c - sg * 0.052, c - sg * 0.07, u0 + 0.05, u1 - 0.05, y - 0.02, y + 0.02)
    for i in range(mull): u = u0 + (u1 - u0) * (i + 1) / (mull + 1); G.w("window_sp_cap", fm, ax, c - sg * 0.052, c - sg * 0.07, u - 0.02, u + 0.02, v0 + 0.05, v1 - 0.05)
def parapet(G, x0, x1, z0, z1, y0, y1, sides, t=0.30):
    for s in sides:
        a = dict(n=(x0, x1, z0, z0 + t), s=(x0, x1, z1 - t, z1), w=(x0, x0 + t, z0, z1), e=(x1 - t, x1, z0, z1))[s]; G.e("roof_parapet", MT["sp_mem"], a[0] + 0.04, a[1] - 0.04, y0, y1 - 0.02, a[2] + 0.04, a[3] - 0.04); q = 0.035
        G.e("roof_coping", MT["alu_dark"], a[0] - q, a[1] + q, y1 - 0.02, y1 + 0.012, a[2] - q, a[3] + q); G.e("roof_coping", MT["alu_dark"], a[0] - q, a[1] + q, y1 - 0.09, y1 - 0.02, a[2] - q, a[2] - q + 0.004) if s in "ns" else None
def pipe_down(G, ax, c, sg, u, y1):
    """Водосточная труба с воронкой, хомутами и отводом."""
    n = c + sg * 0.085; W_ = lambda y, d=0.0: WP(ax, u, n + sg * d, y); G.w("pipe_hopper", MT["alu_dark"], ax, c + sg * 0.004, c + sg * 0.17, u - 0.11, u + 0.11, y1 - 0.02, y1 + 0.20, 0.006); G.cyl("pipe_down", MT["alu_dark"], W_(0.18), W_(y1), 0.05, 18)
    G.cyl("pipe_down", MT["alu_dark"], W_(0.20), W_(0.07, 0.14), 0.05, 18); [G.cyl("pipe_down", MT["alu_dark"], W_(y), W_(y + 0.05), 0.057, 18) for y in (0.9, y1 * 0.5, y1 - 0.5)]; [G.w("pipe_down", MT["steel"], ax, c, n, u - 0.012, u + 0.012, y + 0.015, y + 0.035) for y in (0.9, y1 * 0.5, y1 - 0.5)]
def hoop_rail(G, pts, h=0.92, r=0.0215, name="rails_porch", post=1.2, low=0.62):
    """Ограждение из нержавейки: стойки с фланцами, поручень с завальцованными концами, нижний поручень."""
    m = MT["stainless"]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.dist(a, b); n = max(1, int(round(L / post)))
        for k in range(0 if i == 0 else 1, n + 1): p = [a[j] + (b[j] - a[j]) * k / n for j in range(3)]; G.cyl(name, m, tuple(p), (p[0], p[1] + h, p[2]), 0.0195, 14); G.cyl(name, m, tuple(p), (p[0], p[1] + 0.008, p[2]), 0.05, 20)
    for y, q in ((h, r), (low, 0.016)):
        for a, b in zip(pts[:-1], pts[1:]): G.cyl(name, m, (a[0], a[1] + y, a[2]), (b[0], b[1] + y, b[2]), q, 14)
    for p, o in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        L = math.dist(p, o); d = [(p[j] - o[j]) / L for j in range(3)]
        if abs(p[1] - o[1]) > 0.02: e = (p[0] + d[0] * 0.28, p[1] + h - 0.0, p[2] + d[2] * 0.28); G.cyl(name, m, (p[0], p[1] + h, p[2]), e, r, 14); G.cyl(name, m, e, (e[0], e[1] - (h - low), e[2]), r * 0.95, 14); G.cyl(name, m, (e[0], e[1] - (h - low), e[2]), (p[0], p[1] + low, p[2]), 0.016, 14)
def bicycle(G, x, z, ry, m, seat=0.92, lean=0.06):
    """Велосипед у стойки: рама, вилка, колёса со спицами, руль, седло, цепь, педали."""
    c, s = math.cos(ry), math.sin(ry); f = lambda u, y, w=0.0: (x + u * c + (w + y * lean) * s, y, z - u * s + (w + y * lean) * c); N = "deco_bike"; bk = MT["rubber"]; st = MT["stainless"]; cy = lambda mt, a, b, r, n=10: G.cyl(N, mt, f(*a), f(*b), r, n)
    for u in (-0.52, 0.54):
        for k in range(28): a, b = 2 * PI * k / 28, 2 * PI * (k + 1) / 28; cy(bk, (u + 0.335 * math.cos(a), 0.352 + 0.335 * math.sin(a)), (u + 0.335 * math.cos(b), 0.352 + 0.335 * math.sin(b)), 0.019, 8); cy(st, (u + 0.312 * math.cos(a), 0.352 + 0.312 * math.sin(a)), (u + 0.312 * math.cos(b), 0.352 + 0.312 * math.sin(b)), 0.009, 6)
        for k in range(18): a = 2 * PI * k / 18; cy(st, (u, 0.352, 0.02 * (-1) ** k), (u + 0.31 * math.cos(a), 0.352 + 0.31 * math.sin(a)), 0.0014, 4)
        cy(st, (u, 0.352, -0.05), (u, 0.352, 0.05), 0.017, 12)
    B_, S_, H_, D_ = (-0.10, 0.30), (-0.24, 0.78), (0.36, 0.80), (0.40, 0.68)
    for a, b, r in ((B_, S_, 0.016), (B_, D_, 0.019), (S_, H_, 0.016), (H_, D_, 0.020)): cy(m, a, b, r, 14)
    for w in (-0.045, 0.045): cy(m, (*B_, w * 0.6), (-0.52, 0.352, w), 0.009); cy(m, (*S_, w * 0.3), (-0.52, 0.352, w), 0.008); cy(m, (*D_, w * 0.8), (0.54, 0.352, w), 0.011)
    cy(st, S_, (-0.24 - 0.14 * (seat - 0.78) / 0.48, seat), 0.0135, 12); cy(st, H_, (0.335, 0.98), 0.014, 12); cy(st, (0.335, 0.98), (0.40, 1.0), 0.013, 12); cy(st, (0.40, 1.0, -0.29), (0.40, 1.0, 0.29), 0.012, 12); [cy(bk, (0.40, 1.0, q * 0.18), (0.39, 1.0, q * 0.30), 0.017, 12) for q in (-1, 1)]
    q = -0.24 - 0.14 * (seat - 0.78) / 0.48; G.prism(N, bk, [f(q - 0.12, seat + 0.045, -0.075), f(q - 0.12, seat + 0.045, 0.075), f(q + 0.02, seat + 0.03, 0.05), f(q + 0.16, seat + 0.03, 0.018), f(q + 0.16, seat + 0.03, -0.018), f(q + 0.02, seat + 0.03, -0.05)], [f(q - 0.12, seat, -0.06), f(q - 0.12, seat, 0.06), f(q + 0.02, seat, 0.035), f(q + 0.15, seat + 0.012, 0.012), f(q + 0.15, seat + 0.012, -0.012), f(q + 0.02, seat, -0.035)])
    cy(st, (*B_, 0.045), (*B_, 0.051), 0.092, 28); cy(st, (*B_, 0.052), (B_[0] + 0.12, B_[1] - 0.12, 0.062), 0.010); cy(st, (*B_, -0.052), (B_[0] - 0.12, B_[1] + 0.12, -0.062), 0.010); [G.box(N, bk, (0.09, 0.02, 0.075), f(B_[0] + e * 0.12, B_[1] - e * 0.12, e * 0.105), (0, ry, 0)) for e in (-1, 1)]; [cy(MT["steel"], (B_[0], B_[1] + e * 0.090, 0.048), (-0.52, 0.352 + e * 0.045, 0.048), 0.004, 6) for e in (-1, 1)]; cy(MT["steel"], (-0.52, 0.352, 0.044), (-0.52, 0.352, 0.053), 0.048, 20)
def stoop(G, ax, c, sg, u0, u1, dep=1.35):
    """Крыльцо запасного выхода: площадка, две ступени вперёд, перила."""
    G.w("porch_side", MT["concrete"], ax, c, c + sg * dep, u0 - 0.35, u1 + 0.35, 0.0, 0.345); G.w("porch_side_top", MT["anti"], ax, c, c + sg * (dep + 0.02), u0 - 0.37, u1 + 0.37, 0.33, 0.36)
    for i in range(2): h = 0.24 - 0.12 * i; a = dep + 0.32 * i; G.w("porch_side", MT["concrete"], ax, c + sg * a, c + sg * (a + 0.32), u0 - 0.35, u1 + 0.35, 0.0, h - 0.02); G.w("porch_side_top", MT["anti"], ax, c + sg * a, c + sg * (a + 0.335), u0 - 0.36, u1 + 0.36, h - 0.02, h)
    for u in (u0 - 0.31, u1 + 0.31): hoop_rail(G, [WP(ax, u, c + sg * 0.12, 0.36), WP(ax, u, c + sg * (dep - 0.05), 0.36), WP(ax, u, c + sg * (dep + 0.60), 0.0)], name="rails_side")
def shade(G, ax, c, sg, u0, u1, y):
    """Козырёк над боковой дверью: стальная рамка, лист, тяги, светильник."""
    G.w("canopy_side", MT["alu_dark"], ax, c, c + sg * 1.15, u0 - 0.30, u1 + 0.30, y, y + 0.05, 0.004); [G.cyl("canopy_side", MT["alu_dark"], WP(ax, u, c + sg * 1.0, y + 0.05), WP(ax, u, c + sg * 0.01, y + 0.62), 0.010, 10) for u in (u0 - 0.18, u1 + 0.18)]; G.w("light_side", MT["alu_dark"], ax, c, c + sg * 0.07, (u0 + u1) / 2 - 0.16, (u0 + u1) / 2 + 0.16, y - 0.22, y - 0.10, 0.006); G.w("light_side", MT["sp_warm"], ax, c + sg * 0.02, c + sg * 0.062, (u0 + u1) / 2 - 0.14, (u0 + u1) / 2 + 0.14, y - 0.228, y - 0.218)

def sport(G, C):
    M = mats(); rnd = random.Random(11); L_ = ("sp_l1", "sp_l2", "sp_l3", "sp_l1"); D_ = ("sp_d1", "sp_d2"); e = 0.02
    dr = lambda n: (DOORS[n][3], DOORS[n][4], F, HD)
    # цоколь
    for (a, b, c, d) in ((-30, 30, -15, -14.72), (-30, 30, 14.72, 15), (-30, -29.72, -14.72, 14.72), (29.72, 30, -14.72, 14.72)): G.e("wall_plinth", M["concrete"], a + 0.02, b - 0.02, -0.05, F, c + 0.02, d - 0.02)
    # высокий объём бассейна
    x1 = PX + 0.1; z1 = PZ + 0.1
    clad(G, "wall_pool", "x", -15, -1, -30, x1, F, TOPP - 0.06, POOL_N, L_, 1.2, 0.86, rnd, skip=[(a[1], b[0], a[2], a[3]) for a, b in zip(POOL_N[:-1], POOL_N[1:])] + [(-30.0 + 0.0, POOL_N[0][0], POOL_N[0][2], POOL_N[0][3])])
    for a, b in zip(POOL_N[:-1], POOL_N[1:]): battens(G, "wall_wood", "x", -15, -1, a[1] + 0.02, b[0] - 0.02, a[2], a[3])
    battens(G, "wall_wood", "x", -15, -1, -29.98, POOL_N[0][0] - 0.02, POOL_N[0][2], POOL_N[0][3])
    clad(G, "wall_pool", "z", -30, -1, -15, z1, F, TOPP - 0.06, POOL_W + [dr("запасный бассейна")], L_, 1.2, 0.86, rnd, skip=[(a[1], b[0], a[2], a[3]) for a, b in zip(POOL_W[:-1], POOL_W[1:])] + [(-15.0, POOL_W[0][0], POOL_W[0][2], POOL_W[0][3])])
    for a, b in zip(POOL_W[:-1], POOL_W[1:]): battens(G, "wall_wood", "z", -30, -1, a[1] + 0.02, b[0] - 0.02, a[2], a[3])
    battens(G, "wall_wood", "z", -30, -1, -14.98, POOL_W[0][0] - 0.02, POOL_W[0][2], POOL_W[0][3])
    for o in POOL_N: glazing(G, "x", -15, -1, o, 2, (2.55, 4.35))
    for o in POOL_W: glazing(G, "z", -30, -1, o, 2, (2.55, 4.35))
    clad(G, "wall_pool_up", "z", x1, 1, -15, z1, TOPL - 0.55, TOPP - 0.06, (), L_, 1.2, 0.86, rnd); clad(G, "wall_pool_up", "x", z1, 1, -30, x1, TOPL - 0.55, TOPP - 0.06, (), L_, 1.2, 0.86, rnd)
    # низкий объём: вестибюль — рейка, зал — тёмные плиты, юг и запад — светлые с тёмным поясом
    ez = [HALL_N[0], ENTRY, HALL_N[1]]; TE = TOPL + 0.65
    clad(G, "wall_hall", "x", -15, -1, x1, 6.1, F, TE - 0.06, ez, D_, 1.2, 0.9, rnd, skip=[(x1, 6.1, F, 3.46)]); battens(G, "wall_wood", "x", -15, -1, x1 + 0.02, HALL_N[0][0] - 0.02, F, 3.46)
    for a, b, v in ((HALL_N[0][1], ENTRY[0], 3.46), (ENTRY[1], HALL_N[1][0], 3.46), (HALL_N[1][1], 6.08, 3.46)): battens(G, "wall_wood", "x", -15, -1, a + 0.02, b - 0.02, F, v)
    for o in (HALL_N): battens(G, "wall_wood", "x", -15, -1, o[0], o[1], F, o[2] - 0.02)
    battens(G, "wall_wood", "x", -15, -1, ENTRY[0], ENTRY[1], ENTRY[3] + 0.02, 3.46)
    clad(G, "wall_gym", "x", -15, -1, 6.1, 30, F, TOPL - 0.06, GYM_N, D_, 1.2, 0.9, rnd, skip=[(a[1], b[0], a[2], a[3]) for a, b in zip(GYM_N[:-1], GYM_N[1:])])
    for a, b in zip(GYM_N[:-1], GYM_N[1:]): battens(G, "wall_wood", "x", -15, -1, a[1] + 0.02, b[0] - 0.02, a[2], a[3])
    clad(G, "wall_gym", "z", 30, 1, -15, 15, F, TOPL - 0.06, GYM_E + [dr("запасный коридора")], D_, 1.2, 0.9, rnd, skip=[(GYM_E[0][1], GYM_E[1][0], GYM_E[0][2], GYM_E[0][3])]); battens(G, "wall_wood", "z", 30, 1, GYM_E[0][1] + 0.02, GYM_E[1][0] - 0.02, GYM_E[0][2], GYM_E[0][3])
    clad(G, "wall_back", "x", 15, 1, -30, 30, F, TOPL - 0.06, REC_S + CH_S + [dr("служебный")], L_, 1.2, 0.9, rnd, skip=[(REC_S[0][1], REC_S[1][0], 0.96, 3.0), (REC_S[1][1], REC_S[2][0], 0.96, 3.0)])
    for a, b in zip(REC_S[:-1], REC_S[1:]): battens(G, "wall_wood", "x", 15, 1, a[1] + 0.02, b[0] - 0.02, 0.96, 3.0)
    clad(G, "wall_back", "z", -30, -1, z1, 15, F, TOPL - 0.06, CH_W, L_, 1.2, 0.9, rnd)
    for o in HALL_N: glazing(G, "x", -15, -1, o, 2)
    for o in GYM_N: glazing(G, "x", -15, -1, o, 2, (1.75,))
    for o in GYM_E: glazing(G, "z", 30, 1, o, 2, (1.75,))
    for o in REC_S: glazing(G, "x", 15, 1, o, 2)
    for o in CH_S: glazing(G, "x", 15, 1, o, 0)
    for o in CH_W: glazing(G, "z", -30, -1, o, 0)
    # входной витраж с дверями
    u0, u1, ut = DOOR_IN; fm = M["alu_dark"]; reveal(G, "x", -15, -1, ENTRY); a0, a1, v0, v1 = ENTRY; za, zb = -14.95, -14.88
    for (p, q, r, s) in ((a0, a0 + 0.06, v0, v1), (a1 - 0.06, a1, v0, v1), (a0 + 0.06, a1 - 0.06, v1 - 0.06, v1), (u0 - 0.06, u0, v0, v1 - 0.06), (u1, u1 + 0.06, v0, v1 - 0.06), (u0, u1, ut, ut + 0.06), (a0 + 0.06, u0 - 0.06, v0, v0 + 0.12), (u1 + 0.06, a1 - 0.06, v0, v0 + 0.12)): G.e("window_entry_frame", fm, p, q, r, s, za, zb)
    for (p, q, r, s) in ((a0 + 0.06, u0 - 0.06, v0 + 0.12, v1 - 0.06), (u1 + 0.06, a1 - 0.06, v0 + 0.12, v1 - 0.06), (u0, u1, ut + 0.06, v1 - 0.06)): G.e("window_entry_glass", M["glass"], p, q, r, s, -14.92, -14.91)
    door(G, "x", -15 + 0.0, -1, u0, u1, F, ut, fm, 2, "full", "door_entry", fm); door(G, "x", -12.585, -1, u0, u1, F, ut, fm, 2, "full", "door_entry2", fm)
    # остальные двери
    for n, (ax, c, sg, a, b, lv, gl) in DOORS.items():
        m = M["sp_door"] if n in ("запасный бассейна", "запасный коридора", "служебный", "венткамера", "электрощитовая", "насосная") else (fm if gl == "full" else M["int_wood_light"]); door(G, ax, c, sg, a, b, F, HD, m, lv, gl, "door_%s" % ("in" if abs(c) < 14 else "out"), fm if gl == "full" or abs(c) > 14 else M["steel"])
    for n in ("запасный бассейна", "запасный коридора", "служебный"): ax, c, sg, a, b = DOORS[n][:5]; reveal(G, ax, c, sg, (a, b, F, HD), out=0.012); stoop(G, ax, c, sg, a, b); shade(G, ax, c, sg, a, b, HD + 0.30)
    f = frame_at((-5.75, 2.0, 15.0), 0.0); G.box("sign_serv", M["sp_sea"], (0.62, 0.20, 0.012), f(0, 0, 0.007), (0, 0, 0)); T(C, "sign_serv_text", "Служебный вход", 0.062, f(0, 0, 0.015), 0.0, M["white"], 0.004)
    # кровли
    G.e("roof_low", M["sp_mem"], x1, 29.96, 4.36, 4.46, -14.96, 14.96); G.e("roof_low", M["sp_mem"], -29.96, x1, 4.36, 4.46, z1, 14.96); G.e("roof_high", M["sp_mem"], -29.96, x1 - 0.04, 7.36, 7.46, -14.96, z1 - 0.04)
    parapet(G, 6.1, 30, -15, 15, 4.4, TOPL, "ne"); parapet(G, -30, 30, z1, 15, 4.4, TOPL, "s"); parapet(G, -30, x1, z1, 15, 4.4, TOPL, "w"); parapet(G, -30, x1, -15, z1, 7.4, TOPP, "nswe"); G.e("roof_parapet", M["sp_d1"], x1, 6.1, 4.4, TE - 0.02, -14.97, -14.72); G.e("roof_parapet", M["sp_d1"], 5.85, 6.1, TOPL - 0.1, TE - 0.02, -14.97, -13.4); G.e("roof_coping", fm, x1 - 0.0, 6.135, TE - 0.02, TE + 0.012, -15.035, -14.68); G.e("roof_coping", fm, 5.81, 6.135, TE - 0.02, TE + 0.012, -14.68, -13.36)
    for x in range(-26, 30, 4):                                                    # стыки мембраны
        if x > x1: G.e("roof_seam", M["sp_l2"], x, x + 0.06, 4.46, 4.463, -14.6, 14.6)
        else: G.e("roof_seam", M["sp_l2"], x, x + 0.06, 4.46, 4.463, z1 + 0.1, 14.6); G.e("roof_seam", M["sp_l2"], x, x + 0.06, 7.46, 7.463, -14.6, -0.1)
    # вентиляция: приточная установка на раме с воздуховодами, вентиляторы, трубы, наружные блоки
    y = 4.46
    for x in (15.2, 17.6, 20.0, 22.4): [G.e("equip_ahu_frame", M["steel"], x - 0.06, x + 0.06, y, y + 0.22, z - 0.06, z + 0.06) for z in (6.2, 8.2)]
    for z in (6.2, 8.2): G.e("equip_ahu_frame", M["steel"], 14.9, 22.7, y + 0.22, y + 0.32, z - 0.05, z + 0.05)
    for i, (a, b) in enumerate(((15.0, 16.5), (16.5, 18.3), (18.3, 20.6), (20.6, 22.6))):
        G.e("equip_ahu", M["sp_l3"], a + 0.01, b - 0.01, y + 0.32, y + 1.86, 6.1, 8.3, 0.012); G.e("equip_ahu", M["galv"], a + 0.12, b - 0.12, y + 0.44, y + 1.74, 6.088, 6.1, 0.004); [G.e("equip_ahu", M["black"], b - 0.24, b - 0.20, y + q, y + q + 0.14, 6.06, 6.09, 0.004) for q in (0.70, 1.35)]
    G.prism("equip_ahu", M["galv"], [(14.99, y + 0.6, 6.4), (14.99, y + 0.6, 8.0), (14.99, y + 1.7, 8.0), (14.99, y + 1.7, 6.4)], [(14.45, y + 0.55, 6.4), (14.45, y + 0.55, 8.0), (14.99 - 0.02, y + 1.72, 8.0), (14.99 - 0.02, y + 1.72, 6.4)])
    G.e("equip_duct", M["galv"], 22.6, 24.2, y + 0.7, y + 1.4, 6.7, 7.7); G.e("equip_duct", M["galv"], 23.5, 24.2, y, y + 0.7, 6.7, 7.7); [G.e("equip_duct", M["steel"], x, x + 0.03, y + 0.67, y + 1.43, 6.67, 7.73) for x in (22.62, 23.4)]
    G.e("equip_duct", M["galv"], -7.0, 14.0, y + 0.35, y + 0.95, 9.4, 10.2); [(G.e("equip_duct", M["steel"], x, x + 0.03, y + 0.32, y + 0.98, 9.37, 10.23), G.e("equip_duct", M["steel"], x + 0.6, x + 0.66, y, y + 0.35, 9.45, 9.51), G.e("equip_duct", M["steel"], x + 0.6, x + 0.66, y, y + 0.35, 10.09, 10.15)) for x in [-6.8 + 1.5 * i for i in range(14)]]; G.e("equip_duct", M["galv"], 14.0, 16.0, y + 0.35, y + 0.95, 9.4, 10.2); G.e("equip_duct", M["galv"], 15.4, 16.0, y + 0.45, y + 0.95, 8.3, 9.4); G.e("equip_duct", M["galv"], -7.8, -7.0, y, y + 0.95, 9.4, 10.2)
    for (x, z, r) in ((-24.0, 6.4, 0.30), (-14.5, 6.6, 0.30), (-20.6, 3.0, 0.24), (3.0, 4.4, 0.28), (12.0, 3.2, 0.26)):
        G.e("equip_fan", M["galv"], x - r - 0.06, x + r + 0.06, y, y + 0.36, z - r - 0.06, z + r + 0.06, 0.006); G.cyl("equip_fan", M["galv"], (x, y + 0.36, z), (x, y + 0.62, z), r, 28); G.cyl("equip_fan", M["galv"], (x, y + 0.66, z), (x, y + 0.80, z), r * 1.45, 28, r * 0.5); G.cyl("equip_fan", M["steel"], (x, y + 0.6, z), (x, y + 0.68, z), r * 0.8, 20)
    for (x, z) in ((-27.5, 10.0), (-17.0, 11.5), (-9.6, 5.2), (25.0, 2.6), (1.0, 12.0)): vent_cap(G, (x, y, z), 0.09, 0.7)
    for (x, z) in ((-24, -4), (-15, -11)): vent_cap(G, (x, 7.46, z), 0.16, 0.55)
    for i, x in enumerate((8.4, 9.6, 10.8)): G.e("equip_ac_roof", M["steel"], x - 0.42, x + 0.42, y, y + 0.12, -6.3, -5.8); ac_unit(G, (x, y + 0.42, -6.2), 0.0, "equip_ac_roof")
    # лестница на верхнюю кровлю
    for z in (-3.2, -2.75): G.cyl("stairs_ladder", M["galv"], (x1 + 0.22, y, z), (x1 + 0.22, TOPP + 0.95, z), 0.022, 12); [G.cyl("stairs_ladder", M["galv"], (x1, q, z), (x1 + 0.22, q, z), 0.014, 8) for q in (5.0, 6.4, 7.7)]
    [G.cyl("stairs_ladder", M["galv"], (x1 + 0.22, y + 0.3 + 0.3 * i, -3.2), (x1 + 0.22, y + 0.3 + 0.3 * i, -2.75), 0.011, 8) for i in range(13)]
    # водостоки
    for x in (-29.72, x1 - 0.35): pipe_down(G, "x", -15, -1, x, TOPP - 0.95)
    for x in (6.45, 29.7): pipe_down(G, "x", -15, -1, x, TOPL - 0.75)
    for x in (-29.7, -18.0, -8.6, 9.6, 20.0, 29.7): pipe_down(G, "x", 15, 1, x, TOPL - 0.75)
    pipe_down(G, "z", -30, -1, 0.5, TOPL - 0.75); pipe_down(G, "z", 30, 1, 4.0, TOPL - 0.75)
    # крыльцо, ступени, пандус, козырёк
    px0, px1, pz = -4.8, 2.8, -17.6; G.e("porch_slab", M["concrete"], px0, px1, 0.0, F - 0.02, pz, -15.0); G.e("porch_top", M["granite"], px0 - 0.02, px1 + 0.02, F - 0.02, F, pz - 0.02, -14.99)
    for i in range(2): h = 0.24 - 0.12 * i; a = pz - 0.34 * i; G.e("porch_slab", M["concrete"], px0, 1.0, 0.0, h - 0.02, a - 0.34, a); G.e("porch_top", M["granite"], px0 - 0.02, 1.0, h - 0.02, h, a - 0.36, a - 0.0)
    for i in range(3): h = 0.36 - 0.12 * i; a = pz - 0.34 * i - 0.02; G.e("porch_mark", M["tac"], px0 + 0.1, 0.9, h - 0.001, h + 0.0015, a + 0.02, a + 0.07)
    zr = -21.9; G.prism("porch_ramp", M["concrete"], [(1.10, 0.0, pz), (1.10, F - 0.02, pz), (1.10, 0.0, zr)], [(2.70, 0.0, pz), (2.70, F - 0.02, pz), (2.70, 0.0, zr)]); G.prism("porch_ramp_top", M["anti"], [(1.10, F - 0.02, pz), (1.10, F, pz), (1.10, 0.016, zr), (1.10, 0.0, zr)], [(2.70, F - 0.02, pz), (2.70, F, pz), (2.70, 0.016, zr), (2.70, 0.0, zr)])
    for x in (1.06, 2.70): G.prism("porch_ramp", M["concrete"], [(x, 0.0, pz), (x, F + 0.06, pz), (x, 0.07, zr), (x, 0.0, zr)], [(x + 0.05, 0.0, pz), (x + 0.05, F + 0.06, pz), (x + 0.05, 0.07, zr), (x + 0.05, 0.0, zr)])
    for (a, b, c, d) in ((px0 + 0.15, 0.85, -19.1, -18.6), (1.15, 2.65, -22.38, -21.95)):
        G.e("porch_tactile", M["tac"], a, b, 0.0, 0.007, c, d); nx, nz = int((b - a) / 0.10), int((d - c) / 0.10); [G.cyl("porch_tactile", M["tac"], (a + (i + 0.5) * (b - a) / nx, 0.007, c + (j + 0.5) * (d - c) / nz), (a + (i + 0.5) * (b - a) / nx, 0.012, c + (j + 0.5) * (d - c) / nz), 0.017, 10, 0.012) for i in range(nx) for j in range(nz)]
    hoop_rail(G, [(px0 + 0.07, F, -15.12), (px0 + 0.07, F, pz + 0.05), (px0 + 0.07, 0.0, pz - 0.72)]); hoop_rail(G, [(1.03, F, pz + 0.05), (1.03, 0.0, pz - 0.72)]); hoop_rail(G, [(1.17, F, pz + 0.05), (1.17, 0.012, zr + 0.05)], name="rails_ramp"); hoop_rail(G, [(px1 - 0.07, F, -15.12), (px1 - 0.07, F, pz + 0.05), (px1 - 0.13, 0.012, zr + 0.05)], name="rails_ramp")
    G.e("porch_grate", M["steel"], -2.2, 0.2, F, F + 0.004, -16.2, -15.2); [G.e("porch_grate", M["galv"], -2.18 + 0.03 * i, -2.165 + 0.03 * i, F + 0.004, F + 0.010, -16.18, -15.22) for i in range(79)]
    ca, cb, cz = px0 - 0.1, px1 + 0.1, -18.05; G.e("canopy_core", M["sp_mem"], ca + 0.03, cb - 0.03, 3.56, 3.80, cz + 0.03, -15.0); [G.e("canopy_soffit", M["int_wood_pine"], ca + 0.04, cb - 0.04, 3.535, 3.56, cz + 0.05 + 0.12 * i, cz + 0.162 + 0.12 * i) for i in range(25)]
    G.e("canopy_fascia", fm, ca, cb, 3.50, 3.84, cz - 0.0, cz + 0.03, 0.003); [G.e("canopy_fascia", fm, x, x + 0.03, 3.50, 3.84, cz + 0.03, -15.0, 0.003) for x in (ca, cb - 0.03)]
    for x in (px0 + 0.20, px1 - 0.20): G.cyl("canopy_post", fm, (x, F, -17.32), (x, 3.54, -17.32), 0.06, 28); G.cyl("canopy_post", fm, (x, F, -17.32), (x, F + 0.012, -17.32), 0.12, 28); G.cyl("canopy_post", fm, (x, 3.50, -17.32), (x, 3.536, -17.32), 0.11, 28)
    for x in (-3.9, -1.0, 1.9):
        for z in (-17.2, -15.9): G.cyl("light_canopy", fm, (x, 3.527, z), (x, 3.536, z), 0.085, 26); G.cyl("light_canopy", M["sp_warm"], (x, 3.522, z), (x, 3.530, z), 0.066, 24)
    # вывеска: объёмные буквы на рейках над козырьком и строка на фризе
    T(C, "sign_logo", "САМАЛ", 0.86, (-1.0, 4.74, -15.075), PI, M["sp_sign"], 0.07); T(C, "sign_logo", "ЦЕНТР  ОТДЫХА  И  СПОРТА", 0.25, (-1.0, 4.10, -15.06), PI, M["sp_sign"], 0.045)
    for y0 in (4.52, 4.98): G.e("sign_rail", M["steel"], -3.1, 1.1, y0 - 0.012, y0 + 0.012, -15.04, -15.02)
    G.e("sign_rail", M["steel"], -3.3, 1.3, 4.09, 4.11, -15.036, -15.02); [G.e("sign_rail", M["steel"], x - 0.012, x + 0.012, 4.08, 5.0, -15.022, -15.0) for x in (-2.9, -1.0, 0.9)]
    f = frame_at((-3.28, 1.95, -15.014), PI); G.box("sign_plate", M["sp_sea"], (0.46, 0.62, 0.012), f(0, 0, 0.012), (0, PI, 0)); [T(C, "sign_plate_text", t, s, f(0, q, 0.0195), PI, M["white"], 0.003, 0.40) for t, s, q in (("САМАЛ", 0.075, 0.20), ("Центр отдыха и спорта", 0.03, 0.12), ("Ежедневно", 0.034, 0.02), ("06:00 – 23:00", 0.050, -0.05), ("Бассейн: сеансы", 0.028, -0.14), ("с 07:00 до 21:30", 0.028, -0.19))]; [G.cyl("sign_plate", M["stainless"], f(a * 0.20, b * 0.28, 0.0), f(a * 0.20, b * 0.28, 0.022), 0.008, 12) for a in (-1, 1) for b in (-1, 1)]
    # велостойка, велосипеды, урны, камеры, настенные светильники
    for i in range(5): x = 3.55 + 0.62 * i; [G.cyl("deco_rack", M["stainless"], (x, 0.0, z), (x, 0.70, z), 0.024, 16) for z in (-16.95, -16.15)]; [G.cyl("deco_rack", M["stainless"], (x, 0.0, z), (x, 0.008, z), 0.065, 20) for z in (-16.95, -16.15)]; q = [(x, 0.70 + 0.10 * math.sin(t), -16.55 + 0.40 * math.cos(t)) for t in [PI * k / 14 for k in range(15)]]; [G.cyl("deco_rack", M["stainless"], a, b, 0.024, 16) for a, b in zip(q[:-1], q[1:])]
    bicycle(G, 3.72, -16.60, PI / 2 + 0.05, M["sp_sea"], 0.94, 0.05); bicycle(G, 4.98, -16.50, -PI / 2 + 0.03, M["orange"], 0.88, 0.05)
    for x, z in ((-5.35, -17.9), (6.0, -18.4)): urn(G, (x, 0.0, z))
    for ax, c, sg, u, yy in (("x", -15, -1, -4.6, 3.1), ("x", -15, -1, 29.2, 4.0), ("z", -30, -1, 1.2, 3.8), ("x", 15, 1, -9.6, 3.6)): G.w("equip_cam", M["white"], ax, c, c + sg * 0.05, u - 0.05, u + 0.05, yy - 0.05, yy + 0.05); G.cyl("equip_cam", M["white"], WP(ax, u, c + sg * 0.05, yy), WP(ax, u, c + sg * 0.12, yy - 0.04), 0.014, 10); G.cyl("equip_cam", M["white"], WP(ax, u, c + sg * 0.09, yy - 0.04), WP(ax, u + 0.05, c + sg * 0.27, yy - 0.10), 0.034, 18); G.cyl("equip_cam", M["black"], WP(ax, u + 0.05, c + sg * 0.27, yy - 0.10), WP(ax, u + 0.0505, c + sg * 0.273, yy - 0.101), 0.026, 18)
    for x in (10.95 + 4.5 * i for i in range(4)): G.w("light_wall", fm, "x", -15, -15.10, x + 0.14, x + 0.26, 2.10, 2.42, 0.004); G.w("light_wall", M["sp_warm"], "x", -15.03, -15.09, x + 0.15, x + 0.25, 2.095, 2.101); G.w("light_wall", M["sp_warm"], "x", -15.03, -15.09, x + 0.15, x + 0.25, 2.419, 2.425)
    # наружная подсветка и розетка полива не нужны; ревизия водомера
    G.e("wall_hatch", M["galv"], 24.0, 24.6, 0.5, 1.1, 14.995, 15.012, 0.003)
    return {}

if __name__ == "__main__":
    import buildings
    buildings.REG["sport"] = ("bld_sport", "sport", [("", (-3, 3, -13), (17, 6.5, -37)), ("_entry", (-1.2, 2.3, -15), (6.5, 2.0, -26)), ("_back", (0, 3, 14), (26, 11, 36)), ("_top", (0, 4, 0), (30, 32, -34))]); buildings.run("sport")
