"""Центр отдыха и спорта 60×30 м: помещения, отделка, потолки. Считается частями с общим началом координат (как АБК): модули rm_sport_<часть>.py вызывают setup().
План и проёмы — rm_sport_plan.py; оборудование — rm_sport_f.py (зал), rm_sport_p.py (бассейн, вестибюль), rm_sport_q.py (отдых, раздевалки); расстановка — rm_sport_rooms.py."""
import math, random, sys
import numpy as np
from rlib import *
import rlib, rm_lib as L, rm_mats
from rm_lib import casing, skirt, at, grid_ceil, lamp600, cassette, diffuser, detector, speaker, dome, sign, sheet, socket
from rm_office import Fr, item, wsign
from rm_sport_plan import *
PI = math.pi; M = rm_mats.M; T = rm_mats.T; X = rm_mats.X; PL = rm_mats.PL
SGN = T + "signs_sport.png"
VN = dict(n=X + "pebbled_leather/nor.jpg", s=0.35, nk=0.22, uv=1, uvs=2.5)
rm_mats.MATS.update({
    "signp": M((1, 1, 1), 0.38, uv=1, d=SGN), "signp_lit": M((1, 1, 1), 0.3, uv=1, d=SGN, el=0.045), "signp_tv": M((1, 1, 1), 0.12, uv=1, d=SGN, el=0.05, dk=0.06),
    "pool_tile": M((0.50, 0.76, 0.84), 0.12, tile=[0.25, 0.125, 0.004, 0.0015, 0.0, 0.0], gc=[0.80, 0.84, 0.84], tv=0.05, tt=0.006, n=T + "peel_n.png", s=0.25, nk=0.05),
    "pool_dark": M((0.10, 0.25, 0.42), 0.12, tile=[0.25, 0.125, 0.004, 0.0015, 0.0, 0.0], gc=[0.70, 0.76, 0.78], tv=0.05, tt=0.006, n=T + "peel_n.png", s=0.25, nk=0.05),
    "deck_tile": M((0.74, 0.725, 0.69), 0.46, d=T + "speckle.png", s=0.5, tile=[0.3, 0.3, 0.004, 0.0014, 0.0, 0.0], gc=[0.42, 0.42, 0.41], tv=0.05, n=T + "peel_n.png", nk=0.35, q=T + "smudge.png"),
    "deck_edge": M((0.52, 0.66, 0.70), 0.40, d=T + "speckle.png", s=0.5, tile=[0.25, 0.25, 0.004, 0.002, 0.0, 0.0], gc=[0.60, 0.63, 0.63], tv=0.04, n=T + "peel_n.png", nk=0.4),
    "wtile_sand": M((0.86, 0.84, 0.79), 0.14, tile=[0.6, 0.3, 0.003, 0.0015, 0.0, 0.06], gc=[0.70, 0.69, 0.66], tv=0.03, tt=0.003, n=T + "peel_n.png", s=0.25, nk=0.04),
    "wtile_sea": M((0.27, 0.50, 0.56), 0.12, tile=[0.6, 0.3, 0.003, 0.0015, 0.0, 0.06], gc=[0.62, 0.68, 0.69], tv=0.08, tt=0.004, n=T + "peel_n.png", s=0.25, nk=0.05),
    "floor_gran": M((0.86, 0.845, 0.81), 0.24, d=T + "speckle.png", s=0.9, tile=[1.2, 0.6, 0.002, 0.001, 0.1, 0.1], gc=[0.44, 0.43, 0.41], tv=0.03, tt=0.0015, q=T + "smudge.png"),
    "floor_rub": M((0.23, 0.235, 0.24), 0.82, d=T + "speckle.png", s=0.45, tile=[1.0, 1.0, 0.0015, 0.001, 0.2, 0.3], gc=[0.03, 0.03, 0.03], tv=0.05, n=T + "roller_n.png", nk=1.1),
    "floor_turf": M((0.17, 0.33, 0.13), 0.95, n=T + "roller_n.png", s=0.04, nk=2.6), "floor_pvc": M((0.50, 0.565, 0.58), 0.45, d=T + "speckle.png", s=0.8, tile=[1.5, 60.0, 0.0018, 0.0003, 0.0, 0.0], gc=[0.30, 0.34, 0.35], tv=0.012, q=T + "smudge.png"),
    "paint_sea": M((0.35, 0.52, 0.55), 0.58, n=T + "roller_n.png", s=0.3, nk=0.22), "paint_coral": M((0.80, 0.42, 0.30), 0.58, n=T + "roller_n.png", s=0.3, nk=0.22), "paint_dark": M((0.17, 0.185, 0.20), 0.6, n=T + "roller_n.png", s=0.3, nk=0.22),
    "slat": M((0.95, 0.90, 0.80), 0.42, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=1.2, nk=0.5, g=1, q=T + "smudge.png", pv=0.06),
    "glulam": M((1.0, 0.86, 0.66), 0.5, d=X + "hinoki_planks/diff.jpg", n=X + "hinoki_planks/nor.jpg", s=2.0, nk=0.3, g=2, pv=0.04), "glulam_x": M((1.0, 0.86, 0.66), 0.5, d=X + "hinoki_planks/diff.jpg", n=X + "hinoki_planks/nor.jpg", s=2.0, nk=0.3, g=0, pv=0.04), "wood_sauna": M((0.98, 0.90, 0.80), 0.72, d=X + "hinoki_planks/diff.jpg", n=X + "hinoki_planks/nor.jpg", s=1.4, nk=0.6, pv=0.10),
    "deck_white": M((0.88, 0.88, 0.865), 0.55, **PL), "felt": M((0.18, 0.18, 0.19), 0.97, n=T + "roller_n.png", s=0.03, nk=2.0),
    "vinyl_black": M((0.075, 0.075, 0.08), 0.46, **VN), "vinyl_red": M((0.50, 0.06, 0.05), 0.44, **VN), "vinyl_grey": M((0.30, 0.31, 0.32), 0.46, **VN), "vinyl_blue": M((0.09, 0.20, 0.40), 0.44, **VN),
    "belt": M((0.075, 0.077, 0.08), 0.72, n=T + "roller_n.png", s=0.05, nk=1.2), "powder_lime": M((0.52, 0.66, 0.10), 0.42, **PL), "powder_blue": M((0.07, 0.25, 0.48), 0.42, **PL), "powder_orange": M((0.88, 0.32, 0.05), 0.42, **PL), "powder_silver": M((0.55, 0.56, 0.57), 0.34, 0.6, **PL),
    "rub_red": M((0.62, 0.07, 0.055), 0.62, n=T + "roller_n.png", s=0.12, nk=0.4), "rub_blue": M((0.06, 0.20, 0.48), 0.62, n=T + "roller_n.png", s=0.12, nk=0.4), "rub_yellow": M((0.86, 0.62, 0.06), 0.62, n=T + "roller_n.png", s=0.12, nk=0.4), "rub_green": M((0.09, 0.36, 0.17), 0.62, n=T + "roller_n.png", s=0.12, nk=0.4), "rub_black": M((0.085, 0.085, 0.088), 0.66, n=T + "roller_n.png", s=0.12, nk=0.6),
    "ball_sea": M((0.10, 0.42, 0.50), 0.36, n=T + "peel_n.png", s=0.06, nk=0.3), "ball_violet": M((0.32, 0.20, 0.46), 0.36, n=T + "peel_n.png", s=0.06, nk=0.3), "ball_grey": M((0.52, 0.53, 0.54), 0.36, n=T + "peel_n.png", s=0.06, nk=0.3), "ball_coral": M((0.82, 0.30, 0.20), 0.36, n=T + "peel_n.png", s=0.06, nk=0.3),
    "foam_blue": M((0.10, 0.34, 0.62), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8), "foam_red": M((0.78, 0.13, 0.10), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8), "foam_yellow": M((0.93, 0.74, 0.12), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8), "foam_green": M((0.22, 0.55, 0.25), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8), "foam_violet": M((0.38, 0.27, 0.55), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8), "foam_pink": M((0.86, 0.42, 0.52), 0.85, n=T + "roller_n.png", s=0.04, nk=0.8),
    "float_red": M((0.80, 0.08, 0.06), 0.34, **PL), "float_blue": M((0.05, 0.22, 0.58), 0.34, **PL), "float_white": M((0.90, 0.90, 0.89), 0.34, **PL), "lounge": M((0.87, 0.87, 0.85), 0.38, **PL), "mesh_sea": M((0.24, 0.47, 0.53), 0.85, n=X + "fabric_pattern_05/nor.jpg", s=0.10, nk=0.6, trans=0.15),
    "seat_sea": M((0.08, 0.36, 0.44), 0.42, **PL), "seat_lime": M((0.53, 0.66, 0.14), 0.42, **PL), "beans": M((0.13, 0.065, 0.03), 0.35, n=T + "roller_n.png", s=0.03, nk=3.0), "herb": M((0.33, 0.37, 0.17), 0.9, n=T + "roller_n.png", s=0.03, nk=3.0), "herb2": M((0.55, 0.36, 0.14), 0.9, n=T + "roller_n.png", s=0.03, nk=3.0), "herb3": M((0.42, 0.13, 0.12), 0.9, n=T + "roller_n.png", s=0.03, nk=3.0),
    "juice_o": M((0.93, 0.48, 0.05), 0.08), "juice_g": M((0.42, 0.62, 0.14), 0.08), "juice_r": M((0.62, 0.05, 0.07), 0.08), "milk": M((0.93, 0.92, 0.88), 0.12),
    "lamp_pool": M((0.86, 0.96, 1.0), 0.4, e=0.9), "lamp_soft": M((1.0, 0.95, 0.86), 0.5, e=0.55), "rope": M((0.72, 0.66, 0.52), 0.9, n=T + "roller_n.png", s=0.02, nk=2.0)})
rm_mats.AVG.update({SGN: 0.42, X + "hinoki_planks/diff.jpg": (0.42, 0.27, 0.15)})
SCANS = ["wall_clock", "pachira_aquatica_01", "potted_plant_02", "anthurium_botany_01", "calathea_orbifolia_01", "fern_02", "potted_plant_01", "potted_plant_04"]

if hasattr(sys.modules.get("__main__"), "DEC"): sys.modules["__main__"].DEC.update(chess_set=0.22, potted_plant_01=0.22, potted_plant_04=0.5, book_encyclopedia_set_01=0.10, gaming_console=0.3, gamepad=0.4, lifebuoy=0.6, food_apple_01=0.12, wicker_basket_01=0.4)      # прореживание сканов в rm_bake.py

class Rm:
    """Помещение: коробка x0,x1,z0,z1; doors: (сторона, u0, u1[, верх]); wins: (сторона, проём); opens — сквозные проёмы. wall — материал или [(верх пояса, материал)…]."""
    def __init__(s, n, x0, x1, z0, z1, C, floor, wall, doors=(), wins=(), opens=(), skip=(), sk="skirt", accent=None, closed=False, inwins=()):
        s.n = n; s.b = (x0, x1, z0, z1); s.F = F; s.C = C; s.floor = floor; s.wall = wall; s.doors = [(*d, HD) if len(d) == 3 else d for d in doors]; s.wins = list(wins); s.opens = list(opens); s.skip = skip; s.sk = sk; s.accent = accent or {}; s.closed = closed; s.inwins = list(inwins); s.fl = 1
D = lambda k, sd: (sd, DOORS[k][3], DOORS[k][4])
ROOMS = {r.n: r for r in [
    Rm("бассейн", X0, -8.2, Z0, 0.0, CP, "deck_tile", [(2.76, "wtile_sand"), (3.06, "wtile_sea"), (9, "paint_white")], sk=None, wins=[("-z", o) for o in POOL_N] + [("-x", o) for o in POOL_W], inwins=[("+x", VIEW)], doors=[D("м душ — бассейн", "+z"), D("сауна", "+z"), D("ж душ — бассейн", "+z"), D("запасный бассейна", "-x")]),
    Rm("вестибюль", -8.0, 6.0, Z0, -2.0, CL, "floor_gran", "paint_white", wins=[("-z", o) for o in HALL_N] + [("-z", ENTRY)], inwins=[("-x", VIEW), ("+x", GLASS_G)], opens=[("+z", *GATE)], accent={"+z": "paint_sea"}),
    Rm("тренажёрный зал", 6.2, X1, Z0, -2.0, CL, "floor_rub", "paint_grey", wins=[("-z", o) for o in GYM_N] + [("+x", o) for o in GYM_E], inwins=[("-x", GLASS_G)], doors=[D("зал", "+z")], sk="pvc", accent={"+x": "paint_dark"}),
    Rm("коридор", -8.0, X1, -1.8, 0.6, CC, "floor_gran", [(1.36, "paint_sea"), (9, "paint_white")], opens=[("-z", *GATE), ("+z", *REC_O), ("+z", -8.0, -5.6, CC)], doors=[D("зал", "-z"), D("запасный коридора", "+x")] + [D(k, "+z") for k in ("тренерская", "венткамера", "электрощитовая", "насосная")]),
    Rm("коридор раздевалок", -8.0, -5.6, 0.6, Z1, CC, "floor_gran", [(1.36, "paint_sea"), (9, "paint_white")], skip=("-z",), opens=[("-x", 12.3, Z1, CC)], doors=[D("раздевалка ж", "-x"), D("служебный", "+z")]),
    Rm("коридор мужской раздевалки", -18.8, -8.0, 12.3, Z1, CC, "floor_gran", [(1.36, "paint_sea"), (9, "paint_white")], skip=("+x",), doors=[D("раздевалка м", "-x")]),
    Rm("зона отдыха", -5.4, 10.8, 0.8, Z1, CL, "floor_lam", "paint_white", wins=[("+z", o) for o in REC_S], opens=[("-z", *REC_O)], sk="pvc", accent={"-x": "paint_coral", "+x": "paint_sea"}),
    Rm("душевая мужская", X0, -22.4, 0.2, 4.2, CC, "deck_tile", "wtile_sand", sk=None, closed=True, doors=[D("м душ — бассейн", "-z")], opens=[("+z", -25.6, -24.2, HD)]),
    Rm("сауна", -22.2, -19.0, 0.2, 4.2, 2.66, "deck_tile", "wood_sauna", sk=None, closed=True, doors=[D("сауна", "-z")]),
    Rm("раздевалка мужская", X0, -19.0, 4.4, Z1, CC, "floor_pvc", "paint_white", sk="pvc", closed=True, wins=[("-x", o) for o in CH_W] + [("+z", o) for o in CH_S], doors=[D("раздевалка м", "+x"), ("+x", 5.0, 5.9, HD)], opens=[("-z", -25.6, -24.2, HD)], accent={"-z": "paint_sea"}),
    Rm("душевая женская", -14.4, -8.2, 0.2, 4.2, CC, "deck_tile", "wtile_sand", sk=None, closed=True, doors=[D("ж душ — бассейн", "-z")], opens=[("+z", -12.4, -11.0, HD)]),
    Rm("санузел", -18.8, -14.6, 0.2, 4.2, CC, "deck_tile", "wtile_sand", sk=None, closed=True, doors=[("+z", -16.4, -15.5, HD)]),
    Rm("раздевалка женская", -18.8, -8.2, 4.4, 12.1, CC, "floor_pvc", "paint_white", sk="pvc", closed=True, doors=[D("раздевалка ж", "+x"), ("-z", -16.4, -15.5, HD)], opens=[("-z", -12.4, -11.0, HD)], accent={"-z": "paint_coral"})]}
PARTS = {"pool": ["бассейн"], "hall": ["вестибюль"], "gym": ["тренажёрный зал"], "rec": ["зона отдыха"], "ch": ["раздевалка мужская", "душевая мужская", "сауна", "раздевалка женская", "душевая женская", "санузел"], "corr": ["коридор", "коридор раздевалок", "коридор мужской раздевалки"]}
NEAR = {"pool": ["вестибюль"], "hall": ["коридор", "бассейн", "тренажёрный зал"], "gym": ["вестибюль"], "rec": ["коридор"], "ch": [], "corr": ["вестибюль", "зона отдыха"]}
LAMPS = []
AX = {"-z": ("x", 2, -1), "+z": ("x", 3, 1), "-x": ("z", 0, -1), "+x": ("z", 1, 1)}
def side(r, sd): ax, k, o = AX[sd]; n = r.b[k]; a, b = (r.b[0], r.b[1]) if ax == "x" else (r.b[2], r.b[3]); return ax, n, o, a, b
def outer(ax, n): return abs(n) > (14.6 if ax == "x" else 29.6)
def W(R, ax, m, a0, a1, y0, y1, n0, n1, b=0.002):
    n0, n1 = sorted((n0, n1)); (R.e(m, a0, a1, y0, y1, n0, n1, b) if ax == "x" else R.e(m, n0, n1, y0, y1, a0, a1, b))

def reveal(R, ax, n, sg, o, dep=0.195, mat="paint_white", sill="stone_white", out=0.035, name="откосы окна"):
    """Откосы и подоконник: n — плоскость стены, sg — в комнату; dep — глубина до рамы."""
    u0, u1, v0, v1 = o; t = 0.012; R.item(name, "arch", False); a, b = n - sg * dep, n + sg * 0.0
    W(R, ax, mat, u0, u0 + t, v0, v1, a, b, 0); W(R, ax, mat, u1 - t, u1, v0, v1, a, b, 0); W(R, ax, mat, u0, u1, v1 - t, v1, a, b, 0)
    if sill: W(R, ax, sill, u0 - 0.04, u1 + 0.04, v0 - 0.028, v0 + 0.004, a, n + sg * out, 0.006)
    else: W(R, ax, "alu_dark", u0, u1, v0 - 0.02, v0 + 0.004, a, b, 0)
def inwin(R, ax, n0, n1, o, mull=1, trans=None, fm="alu_dark"):
    """Внутреннее окно или стеклянная стена в проёме стены n0…n1."""
    u0, u1, v0, v1 = o; c = (n0 + n1) / 2; w = 0.05; R.item("рама внутреннего окна", "wall"); a, b = c - 0.035, c + 0.035
    W(R, ax, fm, u0, u0 + w, v0, v1, a, b); W(R, ax, fm, u1 - w, u1, v0, v1, a, b); W(R, ax, fm, u0, u1, v0, v0 + w, a, b); W(R, ax, fm, u0, u1, v1 - w, v1, a, b)
    for i in range(mull): u = u0 + (u1 - u0) * (i + 1) / (mull + 1); W(R, ax, fm, u - w / 2, u + w / 2, v0 + w, v1 - w, a, b)
    if trans: W(R, ax, fm, u0 + w, u1 - w, trans - w / 2, trans + w / 2, a, b)
    for i in range(mull + 1):
        p, q = u0 + (u1 - u0) * i / (mull + 1) + w * 0.4, u0 + (u1 - u0) * (i + 1) / (mull + 1) - w * 0.4; W(R, ax, "glass_pane", p, q, v0 + w * 0.6, v1 - w * 0.6, c - 0.005, c + 0.005, 0)

def shell(R, r, ghost=False, holes=()):
    x0, x1, z0, z1 = r.b; F_, C = r.F, r.C; R.item("пол: " + r.n, "arch")
    X_ = lambda v, o, ax: v + o * (0.0 if outer(ax, v) else 0.1)
    if holes: sheet(R, r.floor, x0, X_(x1, 1, "z"), X_(z0, -1, "x"), X_(z1, 1, "x"), F_ - 0.02, F_, holes, 0)
    else: R.e(r.floor, X_(x0, -1, "z"), X_(x1, 1, "z"), F_ - 0.02, F_, X_(z0, -1, "x"), X_(z1, 1, "x"), 0)
    for sd in AX:
        if sd in r.skip: continue
        ax, n, o, a, b = side(r, sd); t = 0.01 if outer(ax, n) else 0.1; n0, n1 = sorted((n, n + o * t)); w = r.accent.get(sd, r.wall); ops = []; gaps = []
        for d in r.doors:
            if d[0] == sd: ops.append((d[1], d[2], F_, d[3])); gaps.append((d[1] - 0.06, d[2] + 0.06))
        for q in r.wins + r.inwins:
            if q[0] == sd: ops.append(q[1]); gaps += [(q[1][0], q[1][1])] if q[1][2] < F_ + 0.05 else []
        for q in r.opens:
            if q[0] == sd: ops.append((q[1], q[2], F_, q[3])); gaps.append((q[1], q[2]))
        R.item("стены: " + r.n, "arch"); a_, b_ = (X_(a, -1, "z"), X_(b, 1, "z")) if ax == "x" else (a, b); y = F_
        for (yt, m) in (w if isinstance(w, list) else [(99, w)]):
            y1 = min(yt, C)
            if y1 > y: R.wall(m, ax, n0, n1, a_, b_, y, y1, ops)
            y = max(y, y1)
        if ghost: continue
        if r.sk: R.item("плинтусы: " + r.n, "arch"); s0, s1 = (a, b) if ax == "x" else (a + 0.011, b - 0.011); skirt(R, r.sk, ax, n, -o, s0, s1, F_, gaps)
        for d in r.doors:
            if d[0] == sd: casing(R, ax, [(n, -o)], d[1], d[2], F_, d[3], "alu_dark")
        for q in r.wins:
            if q[0] == sd: reveal(R, ax, n, -o, q[1], sill=None if q[1][2] < F_ + 0.05 else "stone_white")
def ceil(R, r, nx, nz, extra=(), ghost=False, lamps=True, tile=True):
    """Потолок 600×600 и светильники сеткой nx×nz; extra — (вид, x, z)."""
    x0, x1, z0, z1 = r.b; C = r.C; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; gx = cx - 0.3 - 0.6 * math.ceil((cx - 0.3 - x0) / 0.6); gz = cz - 0.3 - 0.6 * math.ceil((cz - 0.3 - z0) / 0.6)
    if nx % 2 == 0: gx -= 0.3
    if nz % 2 == 0: gz -= 0.3
    sn = lambda x, z: (gx + (math.floor((x - gx) / 0.6) + 0.5) * 0.6, gz + (math.floor((z - gz) / 0.6) + 0.5) * 0.6)
    if ghost: R.item("потолок " + r.n, "arch"); R.e("ceil_tile", x0, x1, C, C + 0.015, z0, z1, 0); return
    grid_ceil(R, x0, x1, z0, z1, C, gx, gz, r.n); used = set()
    for i in range(nx if lamps else 0):
        for j in range(nz):
            p = sn(x0 + (x1 - x0) * (i + 0.5) / nx, z0 + (z1 - z0) * (j + 0.5) / nz); used.add((round(p[0], 2), round(p[1], 2))); lamp600(R, *p, C, LAMPS)
    for (k, x, z) in extra:
        p = sn(x, z)
        for _ in range(4):
            if (round(p[0], 2), round(p[1], 2)) not in used: break
            p = (p[0] + 0.6 if p[0] + 0.9 < x1 else p[0] - 1.2, p[1])
        used.add((round(p[0], 2), round(p[1], 2))); {"v": diffuser, "d": detector, "s": speaker, "c": dome, "k": cassette}[k](R, *p, C)
def wl(r, sd, u, y=1.6):
    """Точка на стене и поворот предмета лицом в помещение."""
    ax, w, o, a, b = side(r, sd); return Fr(*((u, r.F + y, w) if ax == "x" else (w, r.F + y, u)), {"-z": 0.0, "+z": PI, "-x": PI / 2, "+x": -PI / 2}[sd])
def st(r, sd, u, d=0.0): f = wl(r, sd, u, 0.0); return f.f(0, 0, d + 0.013)
def ws(R, r, sd, u, key, y=1.6, **k): wsign(R, wl(r, sd, u, y), key, 0, 0, 0, **k)
def sw(R, r, sd, u, n=2, y=0.95): f = wl(r, sd, u, y); R.item("выключатель", "wall", False); socket(R, tuple(f.o), f.a, n, True)
def exting(R, r, sd, u, n): f = st(r, sd, u, 0.12); L.FL = r.F; L.ext(R, f.o[0], f.o[2], f.a, "огнетушитель " + n); R.item("знак огнетушителя", "wall", False); sign(R, "f04", tuple(wl(r, sd, u, 1.15).o), f.a, None)

def setup(part):
    import rm_sport_rooms as RR
    rooms = [ROOMS[n] for n in PARTS[part]]
    def build(ph, sg):
        L.SG = sg; L.SM = "signp"; LAMPS.clear(); S = rlib.scan_load(ph, sorted(set(SCANS + sum((RR.FURN[r.n][1] for r in rooms), [])))); R = Room(); L.rnd = random.Random(5)
        for r in rooms:
            f, _, c, holes = RR.FURN[r.n]; shell(R, r, holes=holes)
            if c: ceil(R, r, *c)
            L.FL = r.F; f(R, S, r, random.Random(sum(map(ord, r.n))))
        R.done(); return R, Room(), list(LAMPS)
    def blockers():
        K = Room()
        for n in NEAR[part]:
            r = ROOMS[n]; shell(K, r, True); K.item("потолок " + n, "arch"); K.e("ceil_tile", r.b[0], r.b[1], r.C, r.C + 0.015, r.b[2], r.b[3], 0)
        K.item("двери и земля"); K.e("ground_", -60, 60, -0.6, -0.25, -60, -15.4, 0); K.e("ground_", -60, 60, -0.6, -0.25, 15.4, 60, 0); K.e("ground_", -60, -30.4, -0.6, -0.25, -15.4, 15.4, 0); K.e("ground_", 30.4, 60, -0.6, -0.25, -15.4, 15.4, 0)
        for r in rooms:
            for d in r.doors:
                ax, n, o, a, b = side(r, d[0]); q = n + o * 0.12; K.wall("hpl_grey", ax, q - 0.02, q + 0.02, d[1], d[2], r.F, d[3], [(d[1] + 0.12, d[2] - 0.12, r.F + 0.3, d[3] - 0.2)] if r.n == "тренажёрный зал" else [])
        return K.done()
    P = []
    for r in rooms:
        for (sd, o) in r.wins:
            ax, n, oo, a, b = side(r, sd); c = n + oo * 0.08; P.append((((o[0] + o[1]) / 2, (o[2] + o[3]) / 2, c) if ax == "x" else (c, (o[2] + o[3]) / 2, (o[0] + o[1]) / 2), (0, 0, -oo) if ax == "x" else (-oo, 0, 0), o[1] - o[0], o[3] - o[2]))
    lo = lambda r: -1.7 if r.n == "бассейн" else r.F
    bx = np.array([[r.b[0], lo(r), r.b[2], r.b[1], r.C, r.b[3]] for r in rooms]); m = 0.099
    def inside(p): p = np.asarray(p); return bool(np.any((p > bx[:, :3] - (m, 0.002, m)).all(1) & (p < bx[:, 3:] + (m, 0.002, m)).all(1)))
    def zonev(p):
        c = (bx[:, :3] + bx[:, 3:]) / 2; h = (bx[:, 3:] - bx[:, :3]) / 2; d = np.maximum(np.abs(p[:, None] - c[None]) - h[None], 0).sum(2); return d.argmin(1)
    return dict(build=build, blockers=blockers, PORTALS=P, inside=inside, zonev=zonev, zone=lambda p: int(zonev(np.asarray(p)[None])[0]), ZONES=[dict(name=r.n, closed=r.closed, box=[float(v) for v in (r.b[0], r.F, r.b[2], r.b[1], r.C, r.b[3])]) for r in rooms],
        AVG_MATS=("floor_gran", "floor_rub", "floor_pvc", "deck_tile", "floor_lam"), COLBOX=("стул", "кресло", "диван", "растение", "унитаз", "писсуар", "столик", "банкетка", "велотренажёр", "лежак", "скамья", "мяч", "барный"), LEVELS=[(r.n, r.F, r.b, RR.PTS[r.n], []) for r in rooms], retouch=__import__("rm_canteen").retouch)
