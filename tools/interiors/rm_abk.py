"""АБК (30×12 м, два этажа): отделка и обстановка всех помещений. Оси — модели здания, начало — центр, y = 0 — земля.
Здание считается пятью частями (карта света 2048×2048 на каждую): 1w, c, 1e, 2w, 2e — модули rm_abk_<часть>.py вызывают setup().
У соседних помещений свои слои общей стены, поэтому части независимы; коридоры соседних частей при расчёте света — «преграды» (blockers)."""
import math, random, sys
import numpy as np
from rlib import *
import rlib, rm_lib as L
from rm_lib import win, radiator, helmet, jacket, ext, casing, skirt, at, grid_ceil, lamp600, cassette, diffuser, detector, speaker, dome, sign, sheet, tub, tap, socket, plate, glass, legs
from rm_office import *
PI = math.pi
X0, X1, Z0, Z1 = -14.84, 14.84, -5.84, 5.84; F1, F2 = 0.415, 3.415; C1, C2 = 3.10, 6.15; HD = 2.105; T2 = 0.05
MOD = [-13.75 + 2.5 * i for i in range(12)]                                       # оси окон фасада (bld_a.abk)
SCANS = ["wall_clock", "pachira_aquatica_01", "potted_plant_02", "desk_lamp_arm_01", "anthurium_botany_01", "calathea_orbifolia_01", "fern_02"]
class Rm:
    """Помещение: коробка, этаж, отделка, проёмы. doors: (сторона, u0, u1); wins: (сторона, проём); opens: (сторона, u0, u1, верх)."""
    def __init__(s, n, x0, x1, z0, z1, fl, floor, wall, doors=(), wins=(), opens=(), skip=(), sk="pvc", c=None, plate=None, accent=None, hw=None):
        s.n = n; s.b = (x0, x1, z0, z1); s.fl = fl; s.F = F1 if fl == 1 else F2; s.C = c or (C1 if fl == 1 else C2); s.floor = floor; s.wall = wall; s.doors = list(doors); s.wins = list(wins); s.opens = list(opens); s.skip = skip; s.sk = sk; s.plate = plate; s.accent = accent or {}; s.hw = hw
def _wins(a, b, fl, skip=()): v = (1.3, 2.7) if fl == 1 else (4.3, 5.7); return [(m - 0.7, m + 0.7, *v) for i, m in enumerate(MOD) if a < m < b and i not in skip]
def front(n, a, b, fl, floor, wall, plate, **k):
    ex = k.pop("wins", []); sk = (5, 6, 10) if fl == 1 else (); return Rm(n, max(a + T2, X0), min(b - T2, X1), Z0, -0.95, fl, floor, wall, doors=[("+z", b - 1.25, b - 0.21)], wins=[("-z", o) for o in _wins(a, b, fl, sk)] + ex, plate=plate, **k)
def back(n, a, b, fl, floor, wall, plate, **k):
    ex = k.pop("wins", []); return Rm(n, max(a + T2, X0), min(b - T2, X1), 0.95, Z1, fl, floor, wall, doors=[("-z", a + 0.21, a + 1.25)], wins=[("+z", o) for o in _wins(a, b, fl)] + ex, plate=plate, **k)
V1, V2 = (1.3, 2.7), (4.3, 5.7); ER = [(-3.7, -2.3), (2.3, 3.7)]; EL = (2.6, 4.0)
ROOMS = {r.n: r for r in [
    front("нарядная", -15, -5, 1, "floor_lino", "paint_white", "p_brief", accent={"-x": "paint_blue"}), front("горный мастер", -5, -2.5, 1, "floor_lam", "paint_sand", "p_master"),
    front("отдел кадров", 2.5, 7.5, 1, "floor_lam", "paint_white", "p_hr", accent={"-x": "paint_sage"}), front("механик", 7.5, 10, 1, "floor_lino", "paint_grey", "p_mech"),
    front("медпункт", 10, 15, 1, "floor_kit", "paint_kit", "p_med", wins=[("+x", (*ER[0], *V1))], sk="skirt_kit"),
    back("архив", -15, -7.5, 1, "floor_lino", "paint_white", "p_arch", wins=[("-x", (*EL, *V1))]), back("санузел мужской", -7.5, -5, 1, "floor_kit", "paint_kit", "p_wcm", sk="skirt_kit", hw=2.115), back("санузел женский", -5, -2.5, 1, "floor_kit", "paint_kit", "p_wcf", sk="skirt_kit", hw=2.115),
    back("комната приёма пищи", 2.5, 10, 1, "floor_kit", "paint_white", "p_rest1", accent={"-x": "paint_sage"}), back("электрощитовая", 10, 15, 1, "floor_esd", "paint_grey", "p_elec", wins=[("+x", (*ER[1], *V1))]),
    front("начальник участка", -15, -10, 2, "carpet_tile", "paint_sand", "p_boss"), front("приёмная", -10, -7.5, 2, "floor_lam", "paint_white", "p_recep"), front("технический отдел", -7.5, -2.5, 2, "floor_lam", "paint_white", "p_tech", accent={"-x": "paint_blue"}),
    front("бухгалтерия", -2.5, 2.5, 2, "floor_lam", "paint_sand", "p_acc"), front("охрана труда", 2.5, 7.5, 2, "floor_lam", "paint_white", "p_hse", accent={"+x": "paint_sage"}), front("маркшейдерский отдел", 7.5, 15, 2, "floor_lino", "paint_white", "p_surv", wins=[("+x", (*ER[0], *V2))]),
    back("конференц-зал", -15, -7.5, 2, "carpet_tile", "paint_sand", "p_conf", wins=[("-x", (*EL, *V2))], accent={"+x": "paint_blue"}), back("отдел снабжения", -7.5, -2.5, 2, "floor_lam", "paint_white", "p_supply"),
    back("энергомеханическая служба", 2.5, 10, 2, "floor_lam", "paint_white", "p_ems", accent={"+x": "paint_blue"}), back("санузел", 10, 12.5, 2, "floor_kit", "paint_kit", "p_wc", sk="skirt_kit", hw=2.115), back("серверная", 12.5, 15, 2, "floor_esd", "paint_grey", "p_srv", wins=[("+x", (*ER[1], *V2))]),
    Rm("вестибюль", -2.45, 2.45, Z0, -0.95, 1, "floor_hall", "paint_white", sk="skirt", doors=[("-z", -0.9, 0.9)], opens=[("+z", -2.3, 2.3, C1 - 0.25)]),
    Rm("коридор 1 центр", -2.5, 2.5, -0.85, 0.85, 1, "floor_hall", "paint_white", sk="skirt", opens=[("-z", -2.3, 2.3, C1 - 0.25), ("+z", -2.3, 2.3, C1 - 0.25)], skip=("-x", "+x")),
    Rm("коридор 2 центр", -2.5, 2.5, -0.85, 0.85, 2, "floor_lino", "paint_white", opens=[("+z", -2.3, 2.3, C2 - 0.25)], skip=("-x", "+x")),
    Rm("лестница", -2.45, 2.45, 0.95, Z1, 1, "floor_hall", "paint_white", sk="skirt", c=C2, wins=[("+z", o) for fl in (1, 2) for o in _wins(-2.5, 2.5, fl)], opens=[("-z", -2.3, 2.3, C1 - 0.25), ("-z", -2.3, 2.3, C2 - 0.25)]),
    Rm("коридор 1 запад", X0, -2.5, -0.85, 0.85, 1, "floor_hall", "paint_white", sk="skirt", skip=("+x",)), Rm("коридор 1 восток", 2.5, X1, -0.85, 0.85, 1, "floor_hall", "paint_white", sk="skirt", skip=("-x",)),
    Rm("коридор 2 запад", X0, -2.5, -0.85, 0.85, 2, "floor_lino", "paint_white", skip=("+x",), opens=[]), Rm("коридор 2 восток", 2.5, X1, -0.85, 0.85, 2, "floor_lino", "paint_white", skip=("-x",))]}
ROOMS["коридор 2 запад"].doors.append(("-x", -0.5, 0.5)); ROOMS["медпункт"].doors.append(("-z", 10.75, 11.75))
for _r in list(ROOMS.values()):                                                   # двери помещений — и в стене коридора
    for (sd, u0, u1) in [d[:3] for d in _r.doors] if _r.plate else []:
        if _r.plate and ((sd == "+z" and _r.b[3] == -0.95) or (sd == "-z" and _r.b[2] == 0.95)):
            for _c in ROOMS.values():
                if _c.n.startswith("коридор") and _c.fl == _r.fl and _c.b[0] - 0.01 <= (u0 + u1) / 2 <= _c.b[1] + 0.01: _c.doors.append(("-z" if sd == "+z" else "+z", u0, u1, _r.plate))
PARTS = {"1w": ["нарядная", "горный мастер", "архив", "санузел мужской", "санузел женский", "коридор 1 запад"], "c": ["вестибюль", "коридор 1 центр", "лестница", "коридор 2 центр", "бухгалтерия"], "1e": ["отдел кадров", "механик", "медпункт", "комната приёма пищи", "электрощитовая", "коридор 1 восток"],
    "2w": ["начальник участка", "приёмная", "технический отдел", "конференц-зал", "отдел снабжения", "коридор 2 запад"], "2e": ["охрана труда", "маркшейдерский отдел", "энергомеханическая служба", "санузел", "серверная", "коридор 2 восток"]}
NEAR = {"1w": ["вестибюль", "коридор 1 центр", "лестница"], "c": ["коридор 1 запад", "коридор 1 восток", "коридор 2 запад", "коридор 2 восток"], "1e": ["вестибюль", "коридор 1 центр", "лестница"], "2w": ["коридор 2 центр", "лестница"], "2e": ["коридор 2 центр", "лестница"]}
LAMPS = []; PART = None
AX = {"-z": ("x", 2, -1), "+z": ("x", 3, 1), "-x": ("z", 0, -1), "+x": ("z", 1, 1)}                       # сторона: ось стены, номер плоскости в b, наружу
def side(r, sd): ax, k, o = AX[sd]; n = r.b[k]; a, b = (r.b[0], r.b[1]) if ax == "x" else (r.b[2], r.b[3]); return ax, n, o, a, b
def dh(sd, n): return n + (2.6 if abs(n) < 0 else HD)

def shell(R, r, ghost=False):
    """Пол, стены (слой своей стороны), плинтус, потолок со светильниками, наличники, откосы окон."""
    x0, x1, z0, z1 = r.b; F, C = r.F, r.C; R.item("пол: " + r.n, "arch")
    R.e(r.floor, x0 - (0.05 if x0 > X0 else 0), x1 + (0.05 if x1 < X1 else 0), F - 0.02, F, z0 - (0.05 if z0 > Z0 else 0), z1 + (0.05 if z1 < Z1 else 0), 0)
    for sd in AX:
        if sd in r.skip: continue
        ax, n, o, a, b = side(r, sd); outer = abs(n) > 5.8 and (ax == "x" or abs(n) > 14); t = 0.01 if outer else 0.05; n0, n1 = sorted((n, n + o * t)); mat = r.accent.get(sd, r.wall); ops = []; gaps = []
        for d in r.doors:
            if d[0] == sd: top = {("вестибюль"): 2.6, "медпункт": 2.5 if outer else F + HD, "коридор 2 запад": 5.5 if ax == "z" else F + HD}.get(r.n, F + HD); ops.append((d[1], d[2], F, top)); gaps.append((d[1] - 0.06, d[2] + 0.06)); 
        for w in r.wins:
            if w[0] == sd: ops.append(w[1])
        for q in r.opens:
            if q[0] == sd: ops.append((q[1], q[2], F if q[3] < C1 else F2, q[3])); gaps.append((q[1], q[2]))
        R.item("стены: " + r.n, "arch"); a_, b_ = (a - 0.05 if (ax == "x" and a > X0) else a), (b + 0.05 if (ax == "x" and b < X1) else b)
        if r.n.startswith("коридор"): a_, b_ = a, b
        if r.hw: h = F + r.hw - 0.315; R.wall("tile_white", ax, n0, n1, a_, b_, F, h, ops); R.wall(mat, ax, n0, n1, a_, b_, h, C, ops)
        else: R.wall(mat, ax, n0, n1, a_, b_, F, C, ops)
        if ghost: continue
        R.item("плинтусы: " + r.n, "arch"); s0, s1 = (a, b) if ax == "x" else (a + 0.011, b - 0.011); skirt(R, r.sk, ax, n, -o, s0, s1, F, gaps)
        for d in r.doors:
            if d[0] == sd: top = next(q[3] for q in ops if q[0] == d[1]); casing(R, ax, [(n, -o)], d[1], d[2], F, top, "alu_dark" if outer else "pvc")
    if ghost: return
    L.FL = F
    for (sd, o) in r.wins:
        ax, n, oo, a, b = side(r, sd); L.FL = F1 if o[2] < 3 else F2; win(R, ax, n, -oo, o, 0.1, BLIND(r, o), rad=8 if r.n != "лестница" and not (r.n.startswith("санузел") and False) else 0)
    L.FL = F
def BLIND(r, o):
    q = random.Random(int(abs(o[0]) * 1000 + o[2] * 10 + (7 if o[0] < 0 else 0))); return (0.98,) if r.n.startswith("санузел") or r.n == "медпункт" else None if r.n == "лестница" else (0.78,) if r.n == "серверная" else (round(q.choice((0.16, 0.16, 0.28, 0.42, 0.55)), 2),) if r.n != "конференц-зал" else (0.35,)
def ceil(R, r, nx, nz, extra=(), ghost=False):
    """Потолок 600×600 и светильники сеткой nx×nz; extra — (вид, ячейка по x, по z)."""
    x0, x1, z0, z1 = r.b; C = r.C; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; gx = cx - 0.3 - 0.6 * math.ceil((cx - 0.3 - x0) / 0.6); gz = cz - 0.3 - 0.6 * math.ceil((cz - 0.3 - z0) / 0.6)
    if nx % 2 == 0: gx -= 0.3
    if nz % 2 == 0: gz -= 0.3
    sn = lambda x, z: (gx + (math.floor((x - gx) / 0.6) + 0.5) * 0.6, gz + (math.floor((z - gz) / 0.6) + 0.5) * 0.6)
    if ghost: R.item("потолок " + r.n, "arch"); R.e("ceil_tile", x0, x1, C, C + 0.015, z0, z1, 0)
    else: grid_ceil(R, x0, x1, z0, z1, C, gx, gz, r.n)
    used = set()
    for i in range(nx):
        for j in range(nz):
            p = sn(x0 + (x1 - x0) * (i + 0.5) / nx, z0 + (z1 - z0) * (j + 0.5) / nz); used.add((round(p[0], 2), round(p[1], 2)))
            lamp600(R, *p, C, LAMPS if not ghost else [])
    if ghost: return
    for (k, x, z) in extra:
        p = sn(x, z)
        for _ in range(4):
            if (round(p[0], 2), round(p[1], 2)) not in used: break
            p = (p[0] + 0.6 if p[0] + 0.9 < x1 else p[0] - 1.2, p[1])
        used.add((round(p[0], 2), round(p[1], 2))); {"v": diffuser, "d": detector, "s": speaker, "c": dome, "k": cassette}[k](R, *p, C)
def door_plate(R, r):
    """Таблички и выключатели коридора у дверей."""
    R.item("таблички: " + r.n, "wall", False)
    for d in r.doors:
        if len(d) < 4: continue
        ax, n, o, a, b = side(r, d[0]); u = (d[1] - 0.33) if d[0] == "-z" else (d[2] + 0.33); sign(R, d[3], (u, r.F + 1.6, n), 0 if o < 0 else PI, "alu")
def sw(R, r, sd, u, n=1, y=0.95, s=True):
    ax, w, o, a, b = side(r, sd); p = (u, r.F + y, w) if ax == "x" else (w, r.F + y, u); socket(R, p, {"-z": 0, "+z": PI, "-x": PI / 2, "+x": -PI / 2}[sd], n, s)
def wl(r, sd, u, y=1.6):
    """Точка на стене и поворот предмета лицом в помещение."""
    ax, w, o, a, b = side(r, sd); return Fr(*((u, r.F + y, w) if ax == "x" else (w, r.F + y, u)), {"-z": 0.0, "+z": PI, "-x": PI / 2, "+x": -PI / 2}[sd])
def st(r, sd, u, d=0.0):
    """Точка на полу у стены: d — от стены до середины предмета; плинтус 12 мм учтён."""
    f = wl(r, sd, u, 0.0); return f.f(0, 0, d + 0.013)
def ws(R, r, sd, u, key, y=1.6, **k): wsign(R, wl(r, sd, u, y), key, 0, 0, 0, **k)
def exting(R, r, sd, u, n): f = st(r, sd, u, 0.12); L.FL = r.F; ext(R, f.o[0], f.o[2], f.a, "огнетушитель " + n); R.item("знак огнетушителя", "wall", False); sign(R, "f04", tuple(wl(r, sd, u, 1.15).o), f.a, None)
from rm_abk_rooms import FURN, sanit_doors, stairs_geo                          # обстановка по помещениям

FIT = []
def fit(R):
    """Растения и лампы: листья не протыкают стены, шторы и откосы, основание стоит ровно на столе."""
    for a, b, r in FIT:
        x0, x1, z0, z1 = r.b
        for c in R.items[a:b]:
            P = c["P"]
            if c["name"] == "лампа настольная": P[:, 1] += r.F + 0.7505 - P[:, 1].min()
            if c["name"] in ("растение", "лампа настольная", "кресло рабочее", "кресло мягкое"):
                m = 0.03; mz0 = 0.14 if c["name"] == "растение" and abs(z0) > 5 else m; mz1 = 0.14 if c["name"] == "растение" and abs(z1) > 5 else m; lo, hi = P.min(0), P.max(0)
                dx = max(x0 + m - lo[0], 0) or min(x1 - m - hi[0], 0); dz = max(z0 + mz0 - lo[2], 0) or min(z1 - mz1 - hi[2], 0); P[:, 0] += dx; P[:, 2] += dz

def setup(part):
    global PART
    PART = part; me = sys.modules[__name__]; rooms = [ROOMS[n] for n in PARTS[part]]
    def build(ph, sg):
        L.SG = sg; L.SM = "signa"; LAMPS.clear(); FIT.clear(); S = rlib.scan_load(ph, sorted(set(SCANS + sum((FURN[r.n][1] for r in rooms), [])))); R = Room(); L.rnd = random.Random(5)
        for i, r in enumerate(rooms):
            if r.n == "лестница": stairs_geo(R, r)
            shell(R, r); f, _, c = FURN[r.n]
            if c: ceil(R, r, *c)
            n0 = len(R.items); L.FL = r.F; f(R, S, r, random.Random(sum(map(ord, r.n)))); R.done() if hasattr(R, "done") and False else None; FIT.append((n0, len(R.items), r))
            if r.n.startswith("коридор"): door_plate(R, r)
        R.done(); fit(R); return R, Room(), list(LAMPS)
    def blockers():
        K = Room()
        for n in NEAR[part]:
            r = ROOMS[n]
            if n == "лестница": stairs_geo(K, r, True)
            shell(K, r, True); c = FURN[n][2]
            if c: ceil(K, r, *c[:2], ghost=True)
        K.item("двери и земля"); K.e("ground_", -40, 40, -0.4, 0.0, -30, 30, 0)
        for r in rooms:
            for d in r.doors:
                ax, n, o, a, b = side(r, d[0]); q = n + o * 0.06; K.wall("hpl_grey", ax, q - 0.02, q + 0.02, d[1], d[2], r.F, (2.6 if r.n == "вестибюль" else r.F + HD), [(d[1] + 0.2, d[2] - 0.2, r.F + 1.2, r.F + 1.85)] if abs(n) > 5.8 else [])
        return K.done()
    P = []
    for r in rooms:
        for (sd, o) in r.wins:
            ax, n, oo, a, b = side(r, sd); c = n + oo * 0.045; P.append((((o[0] + o[1]) / 2, (o[2] + o[3]) / 2, c) if ax == "x" else (c, (o[2] + o[3]) / 2, (o[0] + o[1]) / 2), (0, 0, -oo) if ax == "x" else (-oo, 0, 0), o[1] - o[0], o[3] - o[2]))
    bx = np.array([[r.b[0], r.F, r.b[2], r.b[1], r.C, r.b[3]] for r in rooms]); m = 0.049
    def inside(p): p = np.asarray(p); return bool(np.any((p > bx[:, :3] - (m, 0.002, m)).all(1) & (p < bx[:, 3:] + (m, 0.002, m)).all(1)))
    def zonev(p):
        c = (bx[:, :3] + bx[:, 3:]) / 2; h = (bx[:, 3:] - bx[:, :3]) / 2; d = np.maximum(np.abs(p[:, None] - c[None]) - h[None], 0).sum(2); return d.argmin(1)
    out = dict(build=build, blockers=blockers, PORTALS=P, inside=inside, zonev=zonev, zone=lambda p: int(zonev(np.asarray(p)[None])[0]), ZONES=[dict(name=r.n, closed=bool(r.plate), box=[float(v) for v in (r.b[0], r.F, r.b[2], r.b[1], r.C, r.b[3])]) for r in rooms],
        AVG_MATS=("floor_hall", "floor_lam", "floor_esd", "floor_kit", "carpet_tile", "floor_lino"), COLBOX=("стул", "кресло", "диван", "растение", "унитаз", "писсуар", "столик", "ящик", "тележка", "банкетка", "стеллаж открытый"), LEVELS=levels(rooms), retouch=__import__("rm_canteen").retouch)
    return out
def levels(rooms):
    """Для проверки проходов: точки каждого помещения (даёт обстановка: PTS)."""
    from rm_abk_rooms import PTS
    out = []
    for fl, F, box in ((1, F1, (X0, X1, Z0, Z1)), (2, F2, (X0, X1, Z0, Z1))):
        pts = {}; rr = [r for r in rooms if r.fl == fl or r.n == "лестница"]
        cor = [r for r in rr if r.n.startswith("коридор")]
        for r in cor + [q for q in rr if q not in cor]:
            for k, p in PTS.get((r.n, fl), PTS.get(r.n, {}) if r.fl == fl else {}).items(): pts[r.n + ": " + k] = p
        if pts: xs = [r.b for r in rr]; out.append(("%d-й этаж" % fl, F, (min(b[0] for b in xs), max(b[1] for b in xs), min(b[2] for b in xs), max(b[3] for b in xs)), pts, []))
    return out
