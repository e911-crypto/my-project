"""Коридоры городка: wing — жилое крыло (53,68 × 2,44 м, 22 пары комнат), bar — перекладина (68,32 × 2,44 м: санитарные модули, три выхода в крылья, окна), block — отдельный жилой блок (12,2 м).
Оси: y = 0 — земля, пол 0,36, потолок 2,55. wing и block — вдоль z (z = −L/2 — сторона перекладины, z = +L/2 — выход во двор), двери комнат на x = ±1,22; bar — вдоль x (двери модулей на z = −1,22, окна и крылья на z = +1,15).
Места дверей, табличек комнат и картин — как в scripts/world/infrastructure.gd; двери, таблички комнат и картины ставит игра."""
import math, random
import numpy as np
from rlib import *
import rlib, rm_lib as L
from rm_lib import win, radiator, casing, skirt, at, detector, speaker, dome, sign, sheet, socket, ext, grid_ceil, lamp600, diffuser
from rm_office import *
import rm_abk
from rm_abk_rooms import bench
from rm_dispatch import cooler
PI = math.pi; F, C = 0.36, 2.55; H = 1.22; P = 2.44; HN = 1.15; DT = 2.40; DW_ = 0.45; LAMPS = []; EPS = 0.0025; CW = C - 0.03
WIN_V = (1.40, 2.20); PX = 26.8                                                     # окна перекладины: подоконник 1,05 м от пола, 1,0 × 0,8; оси крыльев ±26,8

class Side:
    """Стена коридора: along — ось вдоль, n — плоскость, o — наружу (±1). at(u, y) — точка на стене лицом в коридор; fl(u, d) — место у стены."""
    def __init__(s, ax, n, o): s.ax, s.n, s.o = ax, n, o; s.a = {("x", -1): 0.0, ("x", 1): PI, ("z", -1): PI / 2, ("z", 1): -PI / 2}[(ax, o)]
    def p(s, u, d, y): q = s.n - s.o * d; return (u, y, q) if s.ax == "x" else (q, y, u)
    def at(s, u, y): return Fr(*s.p(u, 0.0, F + y), s.a)
    def fl(s, u, d): return Fr(*s.p(u, d + 0.012, F), s.a)
def strip(R, m, sd, a, b, y0, y1, t0, t1, bev=0.0):
    q = sorted((sd.n - sd.o * t0, sd.n - sd.o * t1)); (R.e(m, a, b, y0, y1, *q, bev) if sd.ax == "x" else R.e(m, *q, y0, y1, a, b, bev))
def finish(R, sd, a, b, doors, ops=(), wins=(), name=""):
    """Отделка стены: окраска, моющаяся панель до 1,0 м, отбойная доска, плинтус, наличники. doors — середины дверей 0,9 м; ops — открытые проёмы (u0, u1, верх); wins — окна (u0, u1, v0, v1)."""
    R.item("стены " + name, "arch"); H_ = [(u - DW_, u + DW_, F, DT) for u in doors] + [(u0, u1, F, v) for u0, u1, v in ops] + list(wins); q = sorted((sd.n, sd.n + sd.o * 0.002)); R.wall("paint_white", sd.ax, *q, a, b, F, CW, H_)
    cut = sorted([(u - DW_ - 0.062, u + DW_ + 0.062) for u in doors] + [(u0 - 0.002, u1 + 0.002) for u0, u1, _ in ops]); seg = []; p = a
    for c0, c1 in cut + [(b, b)]:
        if c0 - p > 0.03: seg.append((p, c0))
        p = max(p, c1)
    for i, (u0, u1) in enumerate(seg):
        R.item("панель %s %d" % (name, i), "arch"); strip(R, "hpl_sage", sd, u0, u1, F + 0.08, F + 0.98, 0.0, 0.005, 0.0); strip(R, "alu", sd, u0, u1, F + 0.98, F + 0.992, 0.0, 0.007, 0.001); strip(R, "oak_x" if sd.ax == "x" else "oak_z", sd, u0 + 0.002, u1 - 0.002, F + 0.80, F + 0.92, 0.005, 0.021, 0.004); strip(R, "skirt", sd, u0, u1, F, F + 0.08, 0.0, 0.011, 0.002)
    for u in doors: casing(R, sd.ax, [(sd.n, -sd.o)], u - DW_, u + DW_, F, DT, "powder_grey", 0.06, 0.012)
    return seg
def lights(R, ax, L_, n, z=0.0):
    for i in range(n): t = -L_ / 2 + L_ * (i + 0.5) / n; lamp600(R, *((t, z) if ax == "x" else (z, t)), CW, LAMPS)
def ceiling(R, x0, x1, z0, z1, gx, gz): grid_ceil(R, x0, x1, z0, z1, CW, gx, gz, "коридора")
def floor(R, ax, a, b, w0, w1):
    R.item("пол", "arch"); q = 0.16
    if ax == "z": R.e("floor_lino", w0 + q, w1 - q, F - 0.02, F, a, b, 0); [R.e("floor_hall", x0, x1, F - 0.02, F, a, b, 0) for x0, x1 in ((w0, w0 + q), (w1 - q, w1))]
    else: R.e("floor_lino", a, b, F - 0.02, F, w0 + q, w1 - q, 0); [R.e("floor_hall", a, b, F - 0.02, F, z0, z1, 0) for z0, z1 in ((w0, w0 + q), (w1 - q, w1))]
def hang(R, key, x, z, ry, w=0.9, y=2.02, both=None, lit=True):
    """Подвесной световой указатель: короб на двух тягах, надпись с одной или двух сторон."""
    h = w * L.SG[key][5] / L.SG[key][4]; item(R, "указатель подвесной", Fr(x, F + y, z, ry), kind="ceil", col=False); R.box("alu", (w + 0.024, h + 0.024, 0.03), (0, 0, 0), b=0.003); [R.cyl("steel", (s * w * 0.36, h / 2 + 0.01, 0), (s * w * 0.36, CW - F - y, 0), 0.004, 8) for s in (-1, 1)]
    sign(R, key, (0, 0, 0.0135), 0.0, None, lit, 0.001, w); (sign(R, both, (0, 0, -0.0135), PI, None, lit, 0.001, min(w, h * L.SG[both][4] / L.SG[both][5])) if both else None)
def exitdoor(R, sd, u=0.0):
    """Торец с эвакуационным выходом: проём 1,3 м и коробка двери."""
    R.item("коробка выхода", "wall"); [strip(R, "powder_grey", sd, u + s * 0.65 - (0.05 if s > 0 else 0.0), u + s * 0.65 + (0.0 if s > 0 else 0.05), F, F + 2.1, -0.09, 0.012, 0.003) for s in (-1, 1)]; strip(R, "powder_grey", sd, u - 0.65, u + 0.65, F + 2.1, CW, -0.09, 0.0, 0.0)
def put(R, sd, key, u, y, frame="alu", w=None, t=0.006, name=None): wsign(R, sd.at(u, y), key, 0, 0, 0, frame=frame, w=w, t=t, name=name)
def fire(R, sd, u): f = sd.at(u, 0.0); firecab(R, Fr(f.o[0], F + 0.62, f.o[2], f.a), 0, 0, 0.0055); put(R, sd, "f04", u, 1.70, None, t=0.0015, name="знак пожарного крана")
def rack(R, sd, u, w, rnd, S):
    """Стеллаж для спецобуви: решётчатые полки, ботинки и сапоги, поддон."""
    f = sd.fl(u, 0.19); item(R, "стеллаж для обуви", f); [R.tube(PB, [(s * w / 2, 0, -0.15), (s * w / 2, 0.93, -0.15), (s * w / 2, 0.93, 0.15), (s * w / 2, 0, 0.15)], 0.011, 10, bend=0.03) for s in (-1, 1)]
    for y in (0.10, 0.37, 0.64, 0.91): [R.cyl(PB, (-w / 2, y, z), (w / 2, y, z), 0.0055, 8) for z in (-0.15, -0.09, -0.03, 0.03, 0.09, 0.15)]
    n = int((w - 0.06) / 0.26)
    for k, y in enumerate((0.106, 0.376, 0.646)):
        for i in range(n):
            if rnd.random() < 0.22: continue
            x = -w / 2 + 0.03 + (i + 0.5) * (w - 0.06) / n; shoes(R, f, x, y, rnd, ("rubber", "leather_dark", "plastic_grey")[rnd.randrange(3)])
    put(R, sd, "c_shoes", u, 1.12, None, w=0.28, t=0.0015, name="табличка стеллажа")
def shoes(R, f, x, y, rnd, m):
    """Пара рабочих ботинок: подошва, голенище, носок; носками к стене."""
    item(R, "ботинки", f, x, y, 0.0, PI + rnd.uniform(-0.06, 0.06), col=False)
    for s in (-1, 1):
        q = s * 0.056; R.loft(m, None) if False else None; R.box("rubber", (0.094, 0.022, 0.275), (q, 0.011, 0.0), b=0.01); R.box(m, (0.088, 0.062, 0.262), (q, 0.048, 0.0), b=0.028); R.box(m, (0.082, 0.115, 0.125), (q, 0.115, -0.062), (0.06, 0, 0), 0.026); R.lathe(BK, [(0.032, 0.0), (0.030, -0.03), (0, -0.032)], (q, 0.1735, -0.066), 18); [R.cyl("plastic_grey", (q - 0.024, 0.088 + 0.02 * k, 0.012 - 0.013 * k), (q + 0.024, 0.088 + 0.02 * k, 0.012 - 0.013 * k), 0.0028, 6) for k in range(4)]
def board(R, sd, u, w, h, y, items, name="доска объявлений"):
    """Пробковая доска в алюминиевой раме, листы на кнопках."""
    f = sd.at(u, y); item(R, name, f, kind="wall", col=False); [R.e("alu", a, b, c, d, 0, 0.018, 0.002) for a, b, c, d in ((-w / 2, w / 2, h / 2 - 0.022, h / 2), (-w / 2, w / 2, -h / 2, -h / 2 + 0.022), (-w / 2, -w / 2 + 0.022, -h / 2 + 0.022, h / 2 - 0.022), (w / 2 - 0.022, w / 2, -h / 2 + 0.022, h / 2 - 0.022))]; R.e("box_kraft", -w / 2 + 0.02, w / 2 - 0.02, -h / 2 + 0.02, h / 2 - 0.02, 0, 0.009, 0)
    for i, (k, x, z, a) in enumerate(items): W_, H_ = L.SG[k][4:6]; pic(R, k, *[(x + dx * math.cos(a) - dy * math.sin(a), z + dx * math.sin(a) + dy * math.cos(a), 0.0096 + 0.0004 * i) for dx, dy in ((-W_ / 2, -H_ / 2), (W_ / 2, -H_ / 2), (W_ / 2, H_ / 2), (-W_ / 2, H_ / 2))], ""); R.lathe(("plastic_red", "plastic_blue", "plastic_green")[i % 3], [(0.0055, 0), (0.0045, 0.006), (0, 0.007)], (x, z + H_ / 2 - 0.012, 0.0098 + 0.0004 * i), 14, (PI / 2, 0, 0))
def plant(R, S, sd, u, kind, k=1.0, d=0.27, r=1.0, a=0.0): f = sd.fl(u, d); planter(R, S, f, kind, 0, 0, a, k, r)
def switches(R, sd, u): R.item("выключатель", "wall", False); socket(R, sd.p(u, 0.0, F + 1.12), sd.a, 2, True)
def outlet(R, sd, u): R.item("розетка", "wall", False); socket(R, sd.p(u, 0.0055, F + 0.30), sd.a, 1)
def shield(R, sd, u): f = sd.at(u, 1.5); item(R, "щит освещения", f, kind="wall"); R.box("powder_grey", (0.36, 0.48, 0.11), (0, 0, 0.055), b=0.003); R.box("powder_grey", (0.32, 0.44, 0.006), (0, 0, 0.113), b=0.002); R.cyl("chrome", (0.13, 0, 0.115), (0.13, 0, 0.121), 0.011, 16); sign(R, "volt", (-0.04, 0.09, 0.1162), 0.0, None, False, 0.0006, 0.1)

def wing(R, S, rnd, n, block=False):
    L_ = n * P; h = L_ / 2; zs = [-h + (i + 0.5) * P for i in range(n)]; A, B_ = Side("z", H - EPS, 1), Side("z", -H + EPS, -1); L.FL = F
    floor(R, "z", -h, h, -H, H); ceiling(R, -H, H, -h, h, -0.6, -h + 0.02); finish(R, A, -h, h, zs, name="восток"); finish(R, B_, -h, h, zs, name="запад")
    E = Side("x", h - 0.05 - EPS, 1); finish(R, E, -H + EPS, H - EPS, [], [(-0.65, 0.65, CW)], name="торец"); exitdoor(R, E); lights(R, "z", L_, 11 if not block else 3)
    if block: E0 = Side("x", -h + 0.05 + EPS, -1); finish(R, E0, -H + EPS, H - EPS, [], [(-0.65, 0.65, CW)], name="вход"); exitdoor(R, E0)
    ga = lambda i: zs[i] + 1.44; gb = lambda i: zs[i] + 0.98                             # свободные простенки: восток — после чётной пары, запад — после нечётной
    hang(R, "exit", 0.0, h - 1.55, PI, 0.36, 2.055); (hang(R, "c_ts", 0.0, -h + 3.1, 0.0, 0.7, 2.065, "exit") if not block else hang(R, "exit", 0.0, -h + 1.55, 0.0, 0.36, 2.055))
    for i in ((4, 14) if not block else (2,)): fire(R, A, ga(i))
    for i in ((8, 18) if not block else (0,)): put(R, A, "c_evw", ga(i), 1.55, w=0.6, name="план эвакуации")
    for i in ((3, 13) if not block else (1,)): put(R, B_, "c_quiet", gb(i), 1.62, "plastic_white", w=0.34, name="табличка «Тишина»")
    put(R, B_, "c_rules", gb(1) if not block else gb(3), 1.52, name="правила проживания") if not block else None; put(R, B_, "c_smoke", gb(9) if not block else zs[3] + 0.98, 1.62, None, w=0.2, t=0.002, name="знак «Не курить»")
    for i, k in ((((0, "ca"), (10, "fe"), (20, "ca")) if not block else ())): plant(R, S, A, ga(i), k, 0.95 if k == "ca" else 0.6, 0.30)
    for i, k in ((((5, "an"), (15, "ca")) if not block else ())): plant(R, S, B_, gb(i), k, 0.95, 0.30)
    for i in ((2, 12) if not block else ()): bench(R, A.fl(ga(i), 0.21), 0.86)
    for i in ((7, 17) if not block else ()): bench(R, B_.fl(gb(i), 0.21), 0.86)
    rack(R, B_, zs[n - 2] + 1.22, 0.86, rnd, S); [ext(R, *(lambda q: (q.o[0], q.o[2], q.a))(A.fl(ga(i), 0.13))) for i in ((16,) if not block else ())]
    f = Fr(0.0, F, h - 0.95, 0.0); item(R, "коврик у выхода", f, col=False); matgrid_(R, 1.3, 0.9)
    switches(R, B_, -h + 0.42); switches(R, A, h - 0.32); [outlet(R, A, zs[i] + 1.7) for i in range(1, n - 1, 5)]; shield(R, A, -h + 0.36) if not block else None
    [detector(R, 0.55, zs[i] + 1.22, CW) for i in range(1, n - 1, 4)]; [speaker(R, -0.55, zs[i] + 1.22, CW) for i in ((4, 12, 19) if not block else (2,))]; [vent(R, -0.55, zs[i] + 1.22) for i in range(0, n - 1, 6)]; dome(R, 0.0, h - 0.35, CW)
def vent(R, x, z): diffuser(R, x, z, CW)
def matgrid_(R, w, d): R.box("rubber_mat", (w, 0.006, d), (0, 0.003, 0), b=0.002); [R.box("rubber_mat", (w - 0.02, 0.003, 0.008), (0, 0.0072, -d / 2 + 0.03 + i * 0.03), b=0.001) for i in range(int((d - 0.04) / 0.03))]
def segs():
    """Участки северной стены между крыльями и их окна (как в _corridor)."""
    c = [-34.16] + [q for x in (-PX, 0.0, PX) for q in (x - H, x + H)] + [34.16]; o = []
    for a, b in zip(c[::2], c[1::2]): n = int((b - a) / 6.0); o.append((a, b, [a + (b - a) * (i + 0.5) / n for i in range(n)]))
    return o
def frame(R, w):
    """Оконная рама перекладины: чуть крупнее наружной рамы из модели здания, импост, ручка, резинка."""
    u0, u1, v0, v1 = w; c = HN + 0.05; R.item("рама окна", "wall", False); z0, z1 = c - 0.034, c + 0.034
    for a, b, y0, y1 in ((u0 + 0.004, u1 - 0.004, v0, v0 + 0.053), (u0 + 0.004, u1 - 0.004, v1 - 0.053, v1 - 0.004), (u0 + 0.004, u0 + 0.05, v0 + 0.053, v1 - 0.053), (u1 - 0.05, u1 - 0.004, v0 + 0.053, v1 - 0.053), ((u0 + u1) / 2 - 0.028, (u0 + u1) / 2 + 0.028, v0 + 0.053, v1 - 0.053)): R.e("pvc", a, b, y0, y1, z0, z1, 0.004)
    R.item("ручка окна", "wall", False); x = (u0 + u1) / 2; y = (v0 + v1) / 2; R.box("plastic_white", (0.026, 0.066, 0.008), (x, y, z0 - 0.004), b=0.003); R.cyl("plastic_white", (x, y, z0 - 0.008), (x, y, z0 - 0.04), 0.008, 12); R.box("plastic_white", (0.019, 0.115, 0.012), (x, y - 0.045, z0 - 0.042), b=0.005)
def bar(R, S, rnd):
    L_ = 28 * P; h = L_ / 2; xs = [-h + (i + 0.5) * P for i in range(28)]; A, N = Side("x", -H + EPS, -1), Side("x", HN - EPS, 1); L.FL = F; W = [(x - 0.5, x + 0.5, *WIN_V) for _, _, q in segs() for x in q]
    floor(R, "x", -h, h, -H, HN); [(R.item("пол проёма", "arch"), R.e("floor_lino", x - H, x + H, F - 0.02, F, HN, H, 0), R.item("проём крыла", "arch"), [R.e("paint_white", *sorted((x + s * H, x + s * (H - EPS))), F, CW, HN, H, 0) for s in (-1, 1)]) for x in (-PX, 0.0, PX)]
    ceiling(R, -h, h, -H, HN, -h + 0.02, -0.6); [(R.item("потолок проёма", "arch"), R.e("ceil_tile", x - H, x + H, CW, CW + 0.015, HN, H, 0)) for x in (-PX, 0.0, PX)]; finish(R, A, -h, h, xs, name="модули"); finish(R, N, -h, h, [], [(x - H, x + H, CW) for x in (-PX, 0.0, PX)], W, "север")
    for s in (-1, 1): E = Side("z", s * (h - 0.05 - EPS), s); finish(R, E, -H + EPS, HN - EPS, [], [(-0.65, 0.65, CW)], name="торец"); exitdoor(R, E); item(R, "коврик у выхода", Fr(s * (h - 0.95), F, 0, PI / 2), col=False); matgrid_(R, 1.3, 0.9); hang(R, "exit", s * (h - 1.75), 0.0, -s * PI / 2, 0.36, 2.055); dome(R, s * (h - 0.35), 0.0, CW)
    lights(R, "x", L_, 14, -0.035)
    for w in W: win(R, "x", HN - EPS, -1, w, 0.17); frame(R, w); radiator(R, "x", HN - EPS, -1, (w[0] + w[1]) / 2, 10, 0.5)
    for i, x in ((1, -PX), (2, 0.0), (3, PX)): hang(R, "c_w%d" % i, x, 0.86, PI, 0.7, 2.065)
    sg = segs()
    for k, (a, b, q) in enumerate(sg):                                                  # простенки между окнами: 5,99 м между крыльями
        for i in range(len(q) - 1):
            x = (q[i] + q[i + 1]) / 2; t = (k + i) % 3; bench(R, N.fl(x, 0.21), 1.5); [plant(R, S, N, x + s * 1.28, ("ca", "an", "fe")[(t + (s > 0)) % 3], 0.95 if (t + (s > 0)) % 3 < 2 else 0.6, 0.30) for s in (-1, 1)]
    for x, s in ((-PX, 1), (0.0, -1), (0.0, 1), (PX, -1)): u = x + s * (H + 0.62); (fire(R, N, u) if x == 0.0 else put(R, N, "c_evb", u + s * 0.1, 1.55, w=0.8, name="план эвакуации"))
    for s in (-1, 1):                                                                   # тупиковые концы перекладины: спецобувь, объявления
        u = s * (h - 1.05); rack(R, N, u, 1.3, rnd, S); u = s * (PX + H + 0.55); put(R, N, "c_evb", u, 1.55, w=0.8, name="план эвакуации"); switches(R, A, s * (h - 0.32)); ext(R, *(lambda f: (f.o[0], f.o[2], f.a))(N.fl(u, 0.13)))
    x = 0.0 + H + 1.75; f = N.fl(x + 0.05, 0.17); item(R, "кулер", f); cooler(R); outlet(R, N, x + 0.42)
    u = -(H + 1.86); board(R, N, u, 1.1, 0.72, 1.52, (("c_bus", -0.36, 0.06, 0.01), ("c_cant", -0.02, 0.17, -0.015), ("c_lost", -0.11, -0.04, 0.05), ("c_game", 0.33, 0.05, 0.012), ("c_sell", 0.06, -0.19, -0.04)))
    put(R, N, "c_clean", H + 1.8 + 0.62, 1.5, name="график уборки"); put(R, A, "c_smoke", xs[13] + P / 2, 1.62, None, w=0.2, t=0.002, name="знак «Не курить»"); [put(R, A, "c_slip", xs[i] + P / 2, 1.62, None, w=0.2, t=0.002, name="знак «Скользко»") for i in (1, 8, 15, 22)]
    [detector(R, xs[i] + P / 2, 0.55, CW) for i in range(1, 27, 4)]; [speaker(R, xs[i] + P / 2, -0.6, CW) for i in range(3, 27, 7)]; [vent(R, xs[i] + P / 2, 0.55) for i in range(3, 27, 6)]; [outlet(R, A, xs[i] + 1.7) for i in range(2, 27, 8)]
SCANS = ["calathea_orbifolia_01", "anthurium_botany_01", "fern_02"]
def setup(v):
    n = {"wing": 22, "block": 5, "bar": 28}[v]; h = n * P / 2; is_bar = v == "bar"
    def build(ph, sg):
        L.SG = sg; L.SM = "signc"; L.FL = F; LAMPS.clear(); L.rnd = random.Random(9); S = rlib.scan_load(ph, SCANS if v != "block" else []); R = Room(); rnd = random.Random(12)
        bar(R, S, rnd) if is_bar else wing(R, S, rnd, n, v == "block"); R.done(); return R, Room(), list(LAMPS)
    def blockers():
        """Закрытые двери модулей, наружные двери, земля; у крыла — отрезок перекладины, у перекладины — начала крыльев (со светильниками)."""
        K = Room(); K.item("земля и двери"); K.e("ground_", -80, 80, -0.4, 0.0, -70, 70, 0); xs = [-h + (i + 0.5) * P for i in range(n)]; box = lambda *a: K.e(*a, 0)
        if is_bar:
            [box("oak_x", x - DW_, x + DW_, F, DT, -H - 0.05, -H - 0.03) for x in xs]; [box("powder_grey", s * h - 0.03, s * h + 0.03, F, F + 2.12, -0.62, 0.62) for s in (-1, 1)]; [box("paint_white", s * h - 0.02, s * h + 0.02, F, C, -0.70, 0.70) for s in (-1, 1)]
            for a, b, q in segs(): K.wall("paint_white", "x", HN + 0.002, H + 0.03, a, b, 0.0, 3.2, [(x - 0.5, x + 0.5, *WIN_V) for x in q])
            for x in (-PX, 0.0, PX): box("floor_lino", x - H, x + H, F - 0.02, F, H, H + 5.0); box("ceil_tile", x - H, x + H, CW, CW + 0.02, H, H + 5.0); [box("paint_white", *sorted((x + s * H, x + s * (H + 0.02))), F, CW, H, H + 5.0) for s in (-1, 1)]; box("paint_white", x - H, x + H, F, CW, H + 5.0, H + 5.02); [box("lamp", x - 0.279, x + 0.279, CW - 0.006, CW - 0.002, H + z - 0.279, H + z + 0.279) for z in (2.44,)]
        else:
            [box("oak_z", *sorted((s * (H + 0.03), s * (H + 0.05))), F, DT, z - DW_, z + DW_) for z in xs for s in (-1, 1)]; box("powder_grey", -0.62, 0.62, F, F + 2.12, h - 0.03, h + 0.03); box("paint_white", -0.70, 0.70, F, C, h + 0.031, h + 0.05)
            if v == "block": box("powder_grey", -0.62, 0.62, F, F + 2.12, -h - 0.03, -h + 0.03); box("paint_white", -0.70, 0.70, F, C, -h - 0.05, -h - 0.031)
            else:
                z1, z0 = -h, -h - P; box("floor_lino", -7, 7, F - 0.02, F, z0, z1); box("ceil_tile", -7, 7, CW, CW + 0.02, z0, z1); box("paint_white", -7, 7, F, CW, z0 - 0.02, z0); [box("paint_white", *sorted((s * H, s * 7)), F, CW, z1 - 0.07, z1 - 0.001) for s in (-1, 1)]; [box("paint_white", s * 7 - 0.01, s * 7 + 0.01, F, CW, z0, z1) for s in (-1, 1)]; [box("lamp", x - 0.279, x + 0.279, CW - 0.006, CW - 0.002, -h - 1.255 - 0.279, -h - 1.255 + 0.279) for x in (-2.44, 2.44)]
        return K.done()
    m = 0.03; bx = [-h, F, -H, h, C, H] if is_bar else [-H, F, -h, H, C, h]; po = [((x, sum(WIN_V) / 2, HN + 0.11), (0, 0, -1), 1.0, 0.8) for _, _, q in segs() for x in q] if is_bar else []
    pts = {"запад": (-h + 1.0, 0.0), "восток": (h - 1.0, 0.0), "крыло 1": (-PX, 0.9), "крыло 2": (0.0, 0.9), "крыло 3": (PX, 0.9)} if is_bar else {"начало": (0.0, -h + 0.5), "выход": (0.0, h - 0.6)}
    for i in (0, n // 2, n - 1): pts["дверь %d" % (i + 1)] = (-h + (i + 0.5) * P, -0.85) if is_bar else (0.85, -h + (i + 0.5) * P)
    return dict(build=build, blockers=blockers, PORTALS=po, inside=lambda p: bool(bx[0] - m < p[0] < bx[3] + m and F - 0.002 < p[1] < C + 0.002 and bx[2] - m < p[2] < bx[5] + m), zonev=lambda p: np.zeros(len(p), int), zone=lambda p: 0,
        ZONES=[dict(name="коридор", closed=False, box=bx)], AVG_MATS=("floor_lino", "floor_hall"), COLBOX=("банкетка", "стеллаж", "растение", "кулер"), LEVELS=[("коридор", F, (bx[0], bx[3], bx[2], bx[5]), pts, [])], retouch=__import__("rm_canteen").retouch, LAMPS=LAMPS)
