"""Служебный блок ремонтного цеха: кабинеты старшего механика и инженера, инструментальная кладовая, комната приёма пищи, умывальная, санузел, электрощитовая.
Оси — от центра цеха (140, 98), y = 0 — земля. Размеры — rmu_geo.py. Место стеллажа старшего механика (8,55…9,45; 7,39…7,81) и путь к нему от двери оставлены свободными."""
import math, random, sys, json
import numpy as np
from rlib import *
import rlib, rm_lib as L, rmu_geo as g_, rm_abk as A
from rm_lib import win, radiator, helmet, jacket, ext, casing, skirt, at, grid_ceil, lamp600, cassette, diffuser, detector, sign, sheet, tub, tap, socket, plate, glass
from rm_office import *
from rm_abk_rooms import W_, E_, N_, S_, toilet, basin, urinal, SH2, shelf_stuff, bench
import rm_tools as T
from rm_dispatch import cab, binders, handset, mug, book, pen, paper, table, bin_, cooler, phone, keyboard, mouse, pic
from rmu_geo import FL, CL, HT, HD, WV, WA, WAN, WB, ISS, EA, EB, FD, FF, SHAFT
PI = math.pi; SM = "signar"; LAMPS = A.LAMPS
SCANS = ["wall_clock", "pachira_aquatica_01", "potted_plant_02", "desk_lamp_arm_01", "anthurium_botany_01", "calathea_orbifolia_01", "fern_02", "steel_frame_shelves_02", "metal_tool_chest", "cardboard_box_01", "multi_cleaner_5_litre", "all_purpose_cleaner", "medical_box", "clipboard", "plastic_broom", "dustpan", "rubber_boots"]
class Rm:
    """Помещение: doors (сторона, u0, u1), wins — наружные окна, glz — остекление в цех, blind — опущенность штор."""
    def __init__(s, n, key, b, floor, wall, doors, wins=(), glz=(), hw=None, accent=None, skirt="pvc", blind=(0.2,), rad=8, lamps=(1, 1), extra=()):
        s.n = n; s.key = key; s.b = b; s.F = FL; s.C = CL; s.floor = floor; s.wall = wall; s.doors = doors; s.wins = wins; s.glz = glz; s.hw = hw; s.accent = accent or {}; s.sk = skirt; s.blind = blind; s.rad = rad; s.lamps = lamps; s.extra = extra
D_ = g_.DOOR
ROOMS = [
    Rm("старший механик", "A", g_.A, "floor_lino", "paint_sand", [("-x", *D_["A"])], [("+x", EA[0])], [("-x", WA[0]), ("-z", WAN[0])], blind=(0.22,), rad=9, lamps=(4, 2), extra=(("v", 7.1, 5.9), ("d", 9.6, 5.2), ("c", 5.4, 5.9))),
    Rm("инженер", "B", g_.B, "floor_lino", "paint_white", [("-x", *D_["B"])], [("+x", EB[0])], [("-x", WB[0])], accent={"-z": "paint_blue"}, blind=(0.42,), rad=9, lamps=(3, 2), extra=(("v", 8.6, 1.3), ("d", 10.8, 1.3))),
    Rm("инструментальная кладовая", "C", g_.C, "floor_esd", "paint_grey", [("-x", *D_["C"])], [], [("-x", ISS)], lamps=(3, 1), extra=(("v", 8.7, -2.7), ("d", 11.0, -2.7))),
    Rm("комната приёма пищи", "D", g_.D, "floor_kit", "paint_white", [("-x", *D_["D"]), ("+x", *D_["E"])], [("-z", FD[0])], accent={"+x": "paint_sage"}, skirt="skirt_kit", blind=(0.3, 0.5), rad=12, lamps=(2, 2), extra=(("v", 8.7, -6.3), ("d", 8.7, -5.3))),
    Rm("умывальная", "E", g_.E, "floor_kit", "paint_kit", [("-x", *D_["E"]), ("-z", *D_["F"])], hw=2.115, skirt="skirt_kit", lamps=(1, 1), extra=(("v", 12.5, -4.7),)),
    Rm("санузел", "F", g_.F, "floor_kit", "paint_kit", [("+z", *D_["F"])], [("-z", FF[0])], hw=2.115, skirt="skirt_kit", blind=(0.62,), rad=0, lamps=(1, 1), extra=(("v", 11.1, -8.4),)),
    Rm("электрощитовая", "G", g_.G, "floor_esd", "paint_grey", [("-x", *D_["G"])], lamps=(0, 0))]
RK = {r.key: r for r in ROOMS}; T1 = 0.0098
def shell(R, r, ghost=False):
    x0, x1, z0, z1 = r.b; F, C = r.F, r.C; R.item("пол: " + r.n, "arch"); ox = lambda x, s: x + s * (0.05 if x in (10.64, 10.76) else 0.0); oz = lambda z, s: z + s * (0.055 if z in (-6.34, -6.46) else 0.0)
    R.e(r.floor, ox(x0, -1), ox(x1, 1), F - 0.02, F, oz(z0, -1), oz(z1, 1), 0)
    if not ghost:
        for sd, u0, u1 in r.doors:                                                # линолеум или плитка до порога
            ax, n, o, a, b = A.side(r, sd)
            if ax == "z" and n < 10: R.e(r.floor, n - 0.05, n, F - 0.02, F, u0, u1, 0)
    for sd in A.AX:
        ax, n, o, a, b = A.side(r, sd); n0, n1 = sorted((n, n + o * T1)); mat = r.accent.get(sd, r.wall); ops = [(d[1], d[2], F, F + HD) for d in r.doors if d[0] == sd] + [w[1] for w in r.wins if w[0] == sd] + [w[1] for w in r.glz if w[0] == sd]; gaps = [(d[1] - 0.06, d[2] + 0.06) for d in r.doors if d[0] == sd]
        a_, b_ = (a - T1, b + T1) if ax == "x" else (a, b); R.item("стены: " + r.n, "arch")
        if r.hw: h = F + r.hw - 0.315; R.wall("tile_white", ax, n0, n1, a_, b_, F, h, ops); R.wall(mat, ax, n0, n1, a_, b_, h, C, ops)
        else: R.wall(mat, ax, n0, n1, a_, b_, F, C, ops)
        if ghost: continue
        R.item("плинтусы: " + r.n, "arch"); s0, s1 = (a, b) if ax == "x" else (a + 0.011, b - 0.011); skirt(R, r.sk, ax, n, -o, s0, s1, F, gaps)
        for d in r.doors:
            if d[0] == sd: casing(R, ax, [(n, -o)], d[1], d[2], F, F + HD)
        for w in r.glz:
            if w[0] != sd: continue
            u0, u1, v0, v1 = w[1]; R.item("обрамление остекления", "wall"); q0, q1 = sorted((n - o * 0.012, n + o * 0.012)); W = lambda a0, a1, y0, y1, c0=q0, c1=q1: (R.e("alu_dark", a0, a1, y0, y1, c0, c1, 0.002) if ax == "x" else R.e("alu_dark", c0, c1, y0, y1, a0, a1, 0.002)); W(u0 - 0.045, u0, v0 - 0.045, v1 + 0.045); W(u1, u1 + 0.045, v0 - 0.045, v1 + 0.045); W(u0, u1, v1, v1 + 0.045); W(u0, u1, v0 - 0.045, v0)
    if r.key == "F": R.item("короб стояков", "arch"); a, b, c, d = SHAFT; h = F + r.hw - 0.315; R.e("tile_white", a, b, F, h, c, d, 0.001); R.e("paint_kit", a, b, h, C, c, d, 0.001); R.item("лючок ревизионный", "wall", False); R.box("plastic_white", (0.3, 0.4, 0.008), (12.35, F + 0.9, d + 0.004), b=0.002); R.box("plastic_grey", (0.03, 0.05, 0.004), (12.47, F + 0.9, d + 0.01), b=0.001)
    if ghost: return
    L.FL = F
    for sd, o in r.wins: ax, n, oo, a, b = A.side(r, sd); win(R, ax, n, -oo, o, 0.12, r.blind, rad=r.rad)
    L.FL = F
def wsw(R, r, sd, u, *s):
    """Выключатель у ручки и розетки: (сторона, место вдоль стены, высота, число)."""
    R.item("выключатели и розетки: " + r.n, "wall", False); A.sw(R, r, sd, u, 1, 0.95, True); [A.sw(R, r, a, b, n, y, False) for a, b, y, n in s]
def visitor(R, f, *a, **k): vchair(R, f, *a, **k)
# ------------------------------------------------ старший механик
def worn(R, S, f, y, rnd, i):
    """Полки образцов: детали с бирками — их разбирают на дефектовке."""
    item(R, "детали на стеллаже", f, 0, y, 0, col=False); k = i % 8; tag = lambda x, z: R.box("plastic_yellow", (0.05, 0.0012, 0.03), (x, 0.0008, z), (0, 0.2, 0), 0.0003)
    if k == 0:
        with at(R, (0.02, 0, -0.02), 0.25): T.turbo(R, 0.95)
        tag(-0.2, 0.17)
    elif k == 1:
        for x, z in ((-0.17, 0), (0, 0.03), (0.17, -0.01)):
            with at(R, (x, 0, z), rnd.uniform(0, 3)): T.piston(R)
        tag(-0.08, 0.16)
    elif k == 2:
        for j in range(4):
            with at(R, (-0.02, 0, -0.13 + j * 0.055), rnd.uniform(-.05, .05)): T.injector(R)
        with at(R, (0.0, 0, 0.13), 0.06): T.hose_piece(R, 0.36)
    elif k == 3:
        with at(R, (-0.13, 0, 0)): T.gear(R, 0.1, 0.04, 28)
        with at(R, (0.13, 0, 0.04)): T.bearing(R, 0.085, 0.036)
        with at(R, (0.13, 0.036, 0.04)): T.bearing(R, 0.07, 0.03)
    elif k == 4: binders(R, -0.23, 6, rnd)
    elif k == 5:
        for x, r_, h, m in ((-0.17, 0.06, 0.25, "powder_white"), (-0.02, 0.055, 0.2, "powder_white"), (0.14, 0.07, 0.26, "plastic_yellow")):
            with at(R, (x, 0, rnd.uniform(-.04, .04))): T.spin_filter(R, r_, h, m)
    elif k == 6:
        with at(R, (-0.12, 0, 0), 0.05): T.kbox(R, 0.22, 0.17, 0.3, rnd)
        with at(R, (0.14, 0, 0.02), -0.08): T.kbox(R, 0.2, 0.12, 0.24, rnd)
        with at(R, (0.14, 0.121, 0.02), 0.1): T.kbox(R, 0.15, 0.09, 0.2, rnd)
    else:
        with at(R, (0, 0, 0), 0.1): T.case(R, 0.42, 0.13, 0.32, "plastic_black")
        with at(R, (0.02, 0.131, 0), -0.05): T.case(R, 0.38, 0.1, 0.28, "paint_blue2")
def room_a(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; wsw(R, r, "-x", 5.24, ("+x", 6.75, 0.32, 2), ("+z", 8.28, 0.32, 1), ("-z", 8.0, 0.32, 1))
    f = Fr(11.35, F, 5.6, W_); desk(R, f, 1.8, 0.85, "walnut_z", 1, "walnut_x"); monitor(R, f, "sc_vhms", -0.47, -0.18, 0.22, (0.6, 0.338)); monitor(R, f, "sc_ppr", 0.17, -0.22, -0.06, (0.6, 0.338)); item(R, "клавиатура и мышь", f, 0, 0.75, 0, col=False); keyboard(R, -0.16, 0, 0.2, 0.05); mouse(R, 0.16, 0, 0.21, 0); exec_chair(R, f, -0.02, 0.80, PI - 0.2)
    tray(R, f, 0.73, -0.2); item(R, "радиостанция", f, 0.52, 0.75, 0.12, -0.25, col=False); handset(R, 0, 0, 0, 0); item(R, "телефон", f, 0.73, 0.75, 0.16, -0.25, col=False); phone(R, 0, 0, 0, 0); notes(R, f, -0.5, 0.2, 0.12, m=BK); item(R, "кружка", f, -0.72, 0.75, 0.05, col=False); mug(R, 0, 0, 0, 1.0); item(R, "дефектная ведомость", f, 0.36, 0.75, 0.24, -0.15, col=False); paper(R, 0, 0, 0, 0, "def_card", 6); pen(R, 0.02, 0.0045, 0.05, 0.9)
    item(R, "корзина для бумаг", f, -1.08, 0, 0.1); bin_(R, 0, 0, 0, 0.115, 0.27)
    g = Fr(10.31, F, 5.6, 0.0); item(R, "стол приставной", g); table(R, 1.2, 0.75, 0.75, "walnut_x", PB); [vchair(R, g, "leather_dark", dx, dz, (0 if dz < 0 else PI) + rnd.uniform(-.1, .1), "стул совещаний", True) for dx in (-0.3, 0.3) for dz in (-0.64, 0.64)]
    item(R, "бумаги на приставном столе", g, 0, 0.75, 0, col=False); paper(R, -0.3, 0, 0.12, 0.2, "form", 3); paper(R, 0.22, 0, -0.16, PI + 0.1, "journal" if "journal" in L.SG else "form", 1); item(R, "поршень на столе", g, 0.38, 0.75, 0.16, col=False); T.piston(R, 0.14)
    [bookcase(R, A.st(r, "+z", x, 0.2), 0.8, 2.1, rnd, body="walnut_x") for x in (10.12, 10.94)]; safe(R, A.st(r, "+z", 11.72, 0.225), 0.5, 1.05, 0.45); planter(R, S, Fr(12.52, F, 7.33), "pd", 0, 0, 0.8, 1.15, 0.95)
    j = 0
    for x in (5.6, 6.24):
        f = A.st(r, "+z", x, 0.26); item(R, "стеллаж образцов", f); R.scan(S, "steel_frame_shelves_02")
        for y in SH2: worn(R, S, f, y, rnd, (0, 5, 4, 6, 3, 7, 1, 2)[j]); j += 1
    whiteboard(R, A.wl(r, "+z", 7.5, 1.55), 0, 0, 0, 1.45, 0.95, key="wb_mm")
    f = A.st(r, "-x", 6.35, 0.2); item(R, "тумба низкая под остеклением", f); cab(R, 1.5, 0.72, 0.4, 3, "walnut_x", "walnut_x", "walnut_x"); planter(R, S, f.f(0.5, 0.72, 0), "fe", 0, 0, 0.4, 0.55, 0.62, 0.24); item(R, "вещи на тумбе", f, 0, 0.72, 0, col=False); helmet(R, -0.5, 0, 0.0, "plastic_white", 0.4); helmet(R, -0.18, 0, 0.02, "plastic_orange", -0.2); [book(R, 0.15, 0.022 * k, 0.0, rnd.uniform(-.1, .1), m) for k, m in enumerate(("hpl_navy", "plastic_red", "hpl_navy"))]
    wardrobe(R, A.st(r, "-z", 7.02, 0.28), 0.8, 2.1, "walnut_x"); item(R, "кулер", A.st(r, "-z", 7.72, 0.17)); cooler(R); mfp(R, A.st(r, "-z", 8.42, 0.32)); hooks(R, A.wl(r, "-z", 12.3, 1.68), 0, 0, 0, w=0.9); R.item("куртка механика", "wall", False); jacket(R, 11.94, F + 1.70, z0 + 0.107, N_, "fabric_navy"); R.item("куртка сигнальная", "wall", False); jacket(R, 12.62, F + 1.70, z0 + 0.107, N_, "vest_orange" if "vest_orange" in __import__("rm_mats").MATS else "plastic_orange")
    A.ws(R, r, "-z", 9.55, "truck", 1.72, w=1.0); A.ws(R, r, "-z", 10.62, "tomap", 1.66, w=0.95); A.ws(R, r, "+x", 7.05, "cal", 1.6, frame=None); clock(R, S, A.wl(r, "+x", 4.42, 2.15), 0, 0, 0); split(R, A.wl(r, "+z", 11.5, 2.42), 0, 0, 0); A.exting(R, r, "-z", 8.97, "старшего механика")
# ------------------------------------------------ инженер по планированию и учёту
def room_b(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; wsw(R, r, "-x", 2.34, ("-z", 9.72, 0.32, 2), ("-z", 12.1, 0.32, 2), ("+x", -0.7, 0.32, 1))
    f = Fr(10.75, F, z0 + 0.38, 0.0); workplace(R, S, f, rnd, "sc_ppr", 1.6, 0.75, "oak_x", 1, two="sc_req", lamp=False, extra=("tray", "phone", "cup", "paper", "calc")); lamp_desk(R, S, f, -0.66, -0.24, 0.8);
    A.ws(R, r, "-z", 10.75, "ppr", 1.92, w=1.75, t=0.014); f = A.st(r, "-z", 12.42, 0.32); mfp(R, f); A.ws(R, r, "+x", -0.55, "cal", 1.62, frame=None)
    f = A.st(r, "-z", 8.9, 0.2); bookcase(R, f, 0.9, 2.05, rnd, body="oak_x"); filing(R, A.st(r, "-z", 8.02, 0.3), 4); item(R, "картотека: верх", A.st(r, "-z", 8.02, 0.3), 0, 1.37, 0, col=False); T.kbox(R, 0.34, 0.24, 0.3, rnd)
    [bookcase(R, A.st(r, "+z", x, 0.2), 0.9, 2.05, rnd, body="oak_x") for x in (9.9, 10.82, 11.74)]; planter(R, S, Fr(12.5, F, 3.2), "ca", 0, 0, 0.4, 1.2, 0.95, 0.5)
    f = A.st(r, "-x", 0.62, 0.2); item(R, "тумба под остеклением", f); cab(R, 1.9, 0.72, 0.4, 4, "hpl_white" if False else WH, "oak_x", "oak_x"); planter(R, S, f.f(-0.72, 0.72, 0), "an", 0, 0, 0.4, 0.6, 0.6, 0.22); item(R, "каталоги на тумбе", f, 0, 0.72, 0, col=False); [book(R, 0.5, 0.024 * k, 0.0, rnd.uniform(-.12, .12), m, t=0.024) for k, m in enumerate(("plastic_yellow", "hpl_navy", "plastic_yellow", "plastic_yellow"))]; book(R, 0.12, 0, 0.02, 0.3, "plastic_yellow", t=0.03)
    g = Fr(9.0, F, 1.75, 0.0); item(R, "стол для чертежей и накладных", g); table(R, 1.4, 0.8, 0.75, "oak_x", PB); [vchair(R, g, "fabric_navy", dx, dz, (0 if dz < 0 else PI) + rnd.uniform(-.15, .15)) for dx, dz in ((-0.33, -0.66), (0.36, -0.68), (0.05, 0.68))]; item(R, "накладные на столе", g, 0, 0.75, 0, col=False); paper(R, -0.35, 0, 0.12, 0.1, "form", 8); paper(R, 0.02, 0, 0.1, -0.12, "def_card", 2); paper(R, 0.4, 0, -0.12, PI + 0.2, "form", 1); pen(R, 0.2, 0, 0.18, 0.4); item(R, "фильтр-образец", g, 0.52, 0.75, 0.2, col=False); T.spin_filter(R, 0.055, 0.2)
    hooks(R, A.wl(r, "+z", 8.55, 1.68), 0, 0, 0); R.item("куртка инженера", "wall", False); jacket(R, 8.55, F + 1.70, z1 - 0.107, S_, "fabric_grey"); clock(R, S, A.wl(r, "+x", 2.75, 2.15), 0, 0, 0); split(R, A.wl(r, "+z", 9.9 + 0.92, 2.45), 0, 0, 0); A.ws(R, r, "+z", 9.05 + 0.02, "torque", 1.6, w=0.46) if False else None; A.exting(R, r, "+z", 9.17, "инженера")
# ------------------------------------------------ инструментальная кладовая
def tools_shelf(R, w, k, rnd, S):
    """Содержимое полки стеллажа кладовой по теме k."""
    x = -w / 2 + 0.06
    if k == "torque":
        for i in range(4):
            with at(R, (0.0 + (0.06 if i % 2 else -0.04), 0, -0.15 + i * 0.09), rnd.uniform(-.02, .02)): T.torque(R, (0.72, 0.62, 0.52, 0.42)[i])
        with at(R, (w / 2 - 0.2, 0, 0.02)): T.case(R, 0.32, 0.09, 0.36, "plastic_red")
    elif k == "impact":
        for i in range(3):
            with at(R, (-w / 2 + 0.17 + i * 0.27, 0, 0.0), rnd.uniform(-.25, .25)): T.impact(R, (1.0, 1.15, 0.9)[i], ("paint_dark", "paint_orange", "paint_blue2")[i])
        with at(R, (w / 2 - 0.17, 0, 0), 0.0): T.sockets(R, 5, 0.026, 0.005, "steel_dark")
    elif k == "electric":
        for i in range(3):
            with at(R, (-w / 2 + 0.2 + i * 0.36, 0, (i % 2) * 0.06 - 0.03), PI / 2 + rnd.uniform(-.1, .1)) : (T.drill(R, "paint_green2") if i == 1 else T.grinder(R, ("paint_blue2", 0, "paint_green2")[i], 0.92))
    elif k == "case":
        for i in range(2):
            for j in range(2 + i):
                with at(R, (-w / 4 + i * w / 2, 0.131 * j, rnd.uniform(-.01, .02)), rnd.uniform(-.04, .04)): T.case(R, 0.42, 0.13, 0.34, T.CASE[(i * 2 + j) % 5])
    elif k == "jack":
        for i in range(5):
            with at(R, (-w / 2 + 0.12 + i * (w - 0.24) / 4, 0, rnd.uniform(-.05, .03)), rnd.uniform(-.2, .2)): T.bottle_jack(R, (1.5, 1.35, 1.2, 1.05, 0.95)[i], ("paint_red", "paint_blue2", "paint_red", "paint_yellow", "paint_red")[i])
    elif k == "puller":
        for i in range(3):
            with at(R, (-w / 2 + 0.2 + i * (w - 0.4) / 2, 0, 0), rnd.uniform(0, 1)): T.puller(R, (0.98, 0.82, 0.66)[i])
    elif k == "sockets":
        for i in range(4):
            with at(R, (0, 0, -0.15 + i * 0.095)): T.sockets(R, 9 - i, 0.017 + i * 0.004, 0.0035)
    elif k == "bins":
        with at(R, (0, 0, 0.1)): T.bin_row(R, w - 0.06, int(w / 0.11), ("plastic_blue", "plastic_red", "plastic_blue", "plastic_yellow"), rnd=rnd)
        with at(R, (0, 0, -0.09)): T.bin_row(R, w - 0.06, int(w / 0.15), "plastic_blue", h=0.11, rnd=rnd)
    elif k == "ladder": 
        for i in range(4):
            with at(R, (-w / 2 + 0.17 + i * (w - 0.34) / 3, 0, rnd.uniform(-.03, .03))): R.lathe("plastic_orange", [(0.07, 0), (0.15, 0), (0.155, 0.03), (0.15, 0.09), (0.07, 0.09), (0.07, 0)], seg=30); R.tube("rubber", [(math.cos(a) * 0.11, 0.1 + 0.002 * a, math.sin(a) * 0.11) for a in np.linspace(0, 12, 60)], 0.008, 8)
    elif k == "gauges":
        for i in range(3):
            with at(R, (-w / 2 + 0.2 + i * (w - 0.4) / 2, 0, 0)): R.box("plastic_black", (0.3, 0.1, 0.25), (0, 0.05, 0), b=0.01); [(R.cyl("steel", (q * 0.075, 0.1, -0.02), (q * 0.075, 0.125, -0.02), 0.05, 30), R.cyl("paper", (q * 0.075, 0.125, -0.02), (q * 0.075, 0.1262, -0.02), 0.045, 30), R.box("plastic_red", (0.036, 0.001, 0.002), (q * 0.075 + 0.01, 0.1268, -0.03), (0, 0.6 + i, 0), 0.0002)) for q in (-1, 1)]
    else: x_ = [T.kbox]; [None for _ in x_]; 
def room_c(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; wsw(R, r, "-x", -2.56, ("+x", -2.0, 1.1, 2), ("+x", -3.4, 1.1, 2)); ys = (0.14, 0.56, 0.98, 1.40, 1.82)
    plan = {"-z": (("jack", "case", "impact", "torque", "gauges"), ("puller", "case", "electric", "sockets", "bins"), ("jack", "ladder", "electric", "bins", "case")), "+z": (("ladder", "case", "bins", "bins", "gauges"), ("puller", "jack", "torque", "sockets", "case"), ("case", "impact", "bins", "bins", "ladder"))}
    for sd, xs in (("-z", (8.75, 10.08, 11.41)), ("+z", (8.55, 9.88, 11.21))):
        for i, x in enumerate(xs):
            w = 1.3; f = A.st(r, sd, x, 0.235); item(R, "стеллаж инструментальный", f); T.rack(R, w, 2.1, 0.46, ys, n=2)
            for j, y in enumerate(ys): item(R, "инструмент на полке", f, 0, y, 0, col=False); tools_shelf(R, w - 0.1, plan[sd][i][j], rnd, S)
            item(R, "табличка нагрузки", f, 0, ys[-1] - 0.025, 0.2292, kind="wall", col=False); sign(R, "w_load", (0, 0, 0), 0, None, t=0.0006, w=0.11)
    # верстак с тисками, щит инструмента на торцевой стене
    f = A.st(r, "+x", -2.7, 0.33); item(R, "верстак кладовой", f); w = 1.7; R.e("oak_x", -w / 2, w / 2, 0.83, 0.87, -0.32, 0.33, 0.004); R.e("galv", -w / 2 + 0.002, w / 2 - 0.002, 0.8705, 0.872, -0.318, 0.328, 0.0004); [R.e("paint_blue2", s * (w / 2 - 0.24) - 0.24, s * (w / 2 - 0.24) + 0.24, 0.06, 0.83, -0.3, 0.28, 0.003) for s in (-1, 1)]; [[(R.e("paint_blue2", s * (w / 2 - 0.24) - 0.225, s * (w / 2 - 0.24) + 0.225, a + 0.004, b - 0.004, 0.2805, 0.297, 0.002), R.box("alu", (0.2, 0.014, 0.014), (s * (w / 2 - 0.24), b - 0.03, 0.303), b=0.002)) for a, b in ((0.08, 0.34), (0.34, 0.60), (0.60, 0.82))] for s in (-1, 1)]; [R.e(BK, s * (w / 2 - 0.24) - 0.22, s * (w / 2 - 0.24) + 0.22, 0, 0.06, -0.28, 0.24, 0) for s in (-1, 1)]; R.e("galv", -w / 2 + 0.48, w / 2 - 0.48, 0.2, 0.22, -0.3, 0.26, 0.002)
    item(R, "тиски", f, -0.52, 0.872, 0.12, 0.0); T.vise(R, 1.0); item(R, "заточной станок", f, 0.5, 0.872, 0.02); R.box("paint_green2", (0.2, 0.04, 0.16), (0, 0.02, 0), b=0.004); R.cyl("paint_green2", (-0.1, 0.13, 0), (0.1, 0.13, 0), 0.07, 34); R.box("paint_green2", (0.06, 0.06, 0.08), (0, 0.05, 0), b=0.004); [(R.cyl("concrete_int", (s * 0.15, 0.13, 0), (s * 0.172, 0.13, 0), 0.075, 40), R.tube("paint_dark", [(s * 0.161, 0.13 + math.sin(a) * 0.086, -math.cos(a) * 0.086) for a in np.linspace(-0.7, 2.2, 14)], 0.013, 8), R.box("steel", (0.03, 0.006, 0.045), (s * 0.161, 0.105, 0.1), b=0.001), R.cyl("steel", (s * 0.1, 0.13, 0), (s * 0.182, 0.13, 0), 0.01, 14)) for s in (-1, 1)]
    item(R, "вещи на верстаке", f, 0, 0.872, 0, col=False)
    with at(R, (0.0, 0, 0.05), 0.3): T.torque(R, 0.5)
    with at(R, (0.05, 0, -0.18), 0.1): T.sockets(R, 7)
    g = A.wl(r, "+x", -2.7, 1.62); item(R, "щит инструментальный", g, kind="wall"); W, H = 1.9, 1.15; T.pegboard(R, W, H); q = -W / 2 + 0.09
    for i, n in enumerate((36, 32, 30, 27, 24, 22, 19, 17, 14, 13)):
        with T.hang(R, q + i * 0.072, 0.30 - (0.1 if i > 6 else 0.0) * 0): T.wrench(R, n)
    for i in range(4):
        with T.hang(R, -W / 2 + 0.12 + i * 0.13, -0.28): T.hammer(R, (0.95, 0.85, 0.75, 0.65)[i], i % 2 == 0)
    for i in range(6): xx = -0.24 + i * 0.05; R.cyl(("plastic_red", "plastic_yellow")[i % 2], (xx, -0.12, 0.045), (xx, -0.22, 0.045), 0.0135, 14); R.cyl("chrome", (xx, -0.22, 0.045), (xx, -0.37 + 0.012 * i, 0.045), 0.0035, 10)
    for i in range(3): xx = 0.16 + i * 0.13; R.tube("plastic_red", [(xx - 0.022, -0.4, 0.04), (xx - 0.03, -0.3, 0.04), (xx, -0.22, 0.04)], 0.008, 10, bend=0.03); R.tube("plastic_red", [(xx + 0.022, -0.4, 0.04), (xx + 0.03, -0.3, 0.04), (xx, -0.22, 0.04)], 0.008, 10, bend=0.03); R.box("steel_dark", (0.03, 0.07, 0.012), (xx, -0.18, 0.04), b=0.004)
    with T.hang(R, 0.72, -0.12, 0.0): T.torque(R, 0.62)
    with T.hang(R, 0.86, -0.12, 0.0): T.torque(R, 0.5)
    for i in range(3): xx = 0.02 + i * 0.16; R.tube("steel", [(xx, 0.48, 0.035), (xx, 0.1, 0.035)], 0.005, 8) if False else None
    A.ws(R, r, "+x", -1.52 - 0.02, "volt", 1.55, frame=None) if False else None
    # стол у окна выдачи
    f = Fr(x0 + 0.33, F, -3.42, W_); item(R, "стол кладовщика инструмента", f); table(R, 1.15, 0.62, 0.75, "oak_x", PB); item(R, "журнал выдачи", f, 0.05, 0.75, 0.04, 0.05, col=False); u = L.SG["reg_tool"]; R.box("paper", (u[4], 0.008, u[5]), (0, 0.004, 0), b=0.001); from rm_dispatch import pic; pic(R, "reg_tool", (-u[4] / 2 + 0.004, 0.0084, u[5] / 2 - 0.004), (u[4] / 2 - 0.004, 0.0084, u[5] / 2 - 0.004), (u[4] / 2 - 0.004, 0.0084, -u[5] / 2 + 0.004), (-u[4] / 2 + 0.004, 0.0084, -u[5] / 2 + 0.004), ""); pen(R, 0.1, 0.0085, 0.06, 0.8); lamp_desk(R, S, f, -0.46, -0.16, 0.7); item(R, "телефон", f, 0.45, 0.75, -0.12, -0.2, col=False); phone(R, 0, 0, 0, 0); vchair(R, f, "fabric_grey", 0.0, 0.52, PI + 0.25, "стул кладовщика")
    A.ws(R, r, "-z", 7.19, "tool_rules", 1.6, w=0.42); f = A.wl(r, "-z", 7.74, 1.75); item(R, "стропы на стене", f, kind="wall"); R.box("paint_yellow", (0.62, 0.05, 0.006), (0.0, 0, 0.003), b=0.001); [R.tube("steel", [(q, 0, 0.006), (q, -0.005, 0.05), (q, 0.03, 0.06)], 0.006, 8, bend=0.015) for q in (-0.24, -0.08, 0.08, 0.24)]
    for q, h, m in ((-0.24, 0.95, "webbing"), (-0.08, 0.8, "webbing2")):
        with at(R, (q, 0.006, 0.03)): T.sling_hang(R, h, m)
    for q, h, n in ((0.08, 0.9, 2), (0.24, 0.7, 1)):
        with at(R, (q, 0.0, 0.03)): T.chain_hang(R, n, h)
    A.exting(R, r, "-z", 8.0 - 0.02 + 0.0, "кладовой") if False else None; A.exting(R, r, "+z", 7.62 + 0.09, "кладовой") if False else None
# ------------------------------------------------ приём пищи, умывальная, санузел, щитовая
def room_d(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; wsw(R, r, "-x", -5.56, ("-x", -6.75, 1.12, 2), ("-x", -7.6, 1.12, 2)); zb0, zb1 = -8.55, -6.42; w = zb1 - zb0; f = A.st(r, "-x", (zb0 + zb1) / 2, 0.30); ht = 0.88; n = 4; item(R, "кухонный гарнитур: низ", f); R.e(BK, -w / 2 + 0.01, w / 2 - 0.01, 0, 0.1, -0.29, 0.23, 0); R.e(WH, -w / 2, w / 2, 0.1, ht - 0.2, -0.3, 0.27, 0.001); [R.e(WH, s * w / 2 - (0.016 if s > 0 else 0), s * w / 2 + (0 if s > 0 else 0.016), ht - 0.2, ht - 0.03, -0.3, 0.27, 0.001) for s in (-1, 1)]
    for i in range(n):
        a0, a1 = -w / 2 + i * w / n + 0.0015, -w / 2 + (i + 1) * w / n - 0.0015
        for b0, b1 in (((0.103, ht - 0.034),) if i else ((0.103, 0.36), (0.363, 0.61), (0.613, ht - 0.034))): R.e("hpl_sage", a0, a1, b0, b1, 0.2705, 0.289, 0.0015); R.box("alu_dark", (a1 - a0 - 0.06, 0.012, 0.018), ((a0 + a1) / 2, b1 - 0.012, 0.296), b=0.002)
    xs = 0.27; hole = (xs - 0.24, xs + 0.24, -0.19, 0.19); sheet(R, "hpl_dark", -w / 2, w / 2, -0.3, 0.31, ht - 0.03, ht, [hole]); tub(R, "steel", hole[0] - 0.003, hole[1] + 0.003, ht - 0.19, ht - 0.002, hole[2] - 0.003, hole[3] + 0.003, 0.003); tap(R, xs, ht, -0.24, 0, 0.27, 0.17); g = A.wl(r, "-x", (zb0 + zb1) / 2, 0.0)
    item(R, "фартук кухни", g, kind="wall", col=False); R.e("tile_white", -w / 2, w / 2, ht, 1.42, 0, 0.008, 0); item(R, "кухонный гарнитур: верх", g, kind="wall"); R.e(WH, -w / 2, w / 2, 1.42, 2.1, 0, 0.32, 0.001); [R.e("hpl_white", -w / 2 + i * w / n + 0.0015, -w / 2 + (i + 1) * w / n - 0.0015, 1.405, 2.097, 0.3205, 0.339, 0.0015) for i in range(n)]
    microwave(R, f, -0.78, ht, -0.04); kettle(R, f, -0.3, ht, -0.06, 0.6); item(R, "посуда на кухне", f, 0, ht, 0, col=False); [mug(R, 0.68 + (i % 3) * 0.11, 0, -0.17 + (i // 3) * 0.12, 1.0 + i, ("ceramic", "hpl_navy", "ceramic")[i % 3], None) for i in range(5)]; [plate(R, 0.86, 0.006 * i, 0.12, 0.11) for i in range(4)]; item(R, "средства для мытья", f, 0, ht, 0, col=False); R.lathe("plastic_green", [(0, 0), (0.026, 0), (0.03, 0.004), (0.03, 0.13), (0.014, 0.155), (0.012, 0.17), (0, 0.171)], (0.58, 0, -0.22), 22); R.box("plastic_yellow", (0.09, 0.028, 0.06), (0.01 - 0.06, 0.014, 0.12), (0, 0.2, 0), 0.006)
    fridge(R, A.st(r, "-x", -5.98, 0.31), 1.83); A.ws(R, r, "-x", -5.98, "eat_rules", 2.28, w=0.3) if False else None
    g = Fr(9.18, F, -7.12, PI / 2); item(R, "стол обеденный", g); table(R, 1.7, 0.85, 0.75, "hpl_white", "alu"); [pchair(R, g, "hpl_sage" if (i + (dz > 0)) % 2 else "chair_sand", dx + rnd.uniform(-.03, .03), dz + rnd.uniform(-0.02, 0.04) * (1 if dz > 0 else -1), (0 if dz < 0 else PI) + rnd.uniform(-.14, .14)) for i, dx in enumerate((-0.55, 0.0, 0.55)) for dz in (-0.63, 0.63)]
    item(R, "салфетница", g, 0.0, 0.75, 0.03, 0.3, col=False); R.box("alu", (0.12, 0.004, 0.05), (0, 0.002, 0), b=0.001); [R.box("alu", (0.1, 0.08, 0.002), (0, 0.042, s * 0.018), b=0.0008) for s in (-1, 1)]; R.box("paper", (0.11, 0.1, 0.03), (0, 0.055, 0), b=0.002); item(R, "кружки на столе", g, 0, 0.75, 0, col=False); mug(R, 0.5, 0, 0.2, 0.7); mug(R, -0.42, 0, -0.18, 2.6); item(R, "сахарница", g, 0.16, 0.75, -0.04, col=False); R.lathe("glass_ware", [(0, 0), (0.04, 0), (0.045, 0.01), (0.045, 0.08), (0, 0.08)], seg=26); R.cyl("steel_pot", (0, 0.08, 0), (0, 0.1, 0), 0.046, 26)
    item(R, "шкафчики для одежды", A.st(r, "+z", 9.05, 0.24)); LK = "n1" in L.SG; _lockers(R, 5); bench(R, Fr(9.05, F, z1 - 0.95, S_), 1.2) if False else None
    tvset(R, A.wl(r, "+x", -7.12, 1.78), "tv", 0, 0, 0, 0.9); A.ws(R, r, "+x", -5.75, "po_med", 1.6, w=0.4 if "po_med" in L.SG else None); f = A.wl(r, "+x", -6.22, 1.45); item(R, "аптечка настенная", f, kind="wall", col=False); R.box("plastic_white", (0.3, 0.36, 0.14), (0, 0, 0.07), b=0.01); R.box("plastic_red", (0.1, 0.03, 0.002), (0, 0.04, 0.1408), b=0.0004); R.box("plastic_red", (0.03, 0.1, 0.002), (0, 0.04, 0.1409), b=0.0004)
    A.ws(R, r, "-z", 10.1, "eat_rules", 1.6); clock(R, S, A.wl(r, "+z", 9.9, 2.15), 0, 0, 0); planter(R, S, Fr(10.22, F, z0 + 0.42), "an", 0, 0, 0.6, 1.0, 0.95, 0.45); item(R, "урна кухни", A.st(r, "-x", -6.36 + 0.0, 0.0).f(0, 0, 0)) if False else None; f = Fr(7.72, F, -8.6, 0); item(R, "урна кухни", f, 0, 0, 0); bin_(R, 0, 0, 0, 0.13, 0.42); A.exting(R, r, "+z", 8.05, "комнаты приёма пищи"); hooks(R, A.wl(r, "+x", -7.95 - 0.1, 1.68), 0, 0, 0, w=0.4, n=3)
def _lockers(R, n, w=0.3, h=1.86, d=0.48):
    """Шкафчики одежды без номеров из чужого атласа: бирка-бумажка."""
    for i in range(n):
        a = -n * w / 2 + i * w; R.e(GR, a + 0.0008, a + w - 0.0008, 0.1, h, -d / 2, d / 2 - 0.018, 0.0015); R.e("paint_blue2", a + 0.004, a + w - 0.004, 0.106, h - 0.006, d / 2 - 0.0175, d / 2, 0.002)
        for yy in (h - 0.14, 0.24):
            for k in range(5): R.box(BK, (0.12, 0.004, 0.0012), (a + w / 2, yy + k * 0.016, d / 2 + 0.0004), b=0.0003)
        R.e("chrome", a + w - 0.05, a + w - 0.028, 1.0, 1.1, d / 2, d / 2 + 0.008, 0.002); R.cyl("steel", (a + w - 0.039, 1.025, d / 2 + 0.007), (a + w - 0.039, 1.025, d / 2 + 0.014), 0.008, 14); R.box("paper", (0.1, 0.035, 0.0008), (a + w / 2, h - 0.2, d / 2 + 0.0004), b=0.0002)
    for x in np.linspace(-n * w / 2 + 0.03, n * w / 2 - 0.03, 4):
        for z in (-d / 2 + 0.03, d / 2 - 0.05): R.cyl(BK, (x, 0, z), (x, 0.1, z), 0.018, 12)
def room_e(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; R.item("выключатели: " + r.n, "wall", False); A.sw(R, r, "-x", -5.42, 1, 0.95, True)
    for z in (-5.85, -5.1): basin(R, Fr(x1, F, z, E_))
    R.item("зеркало", "wall", False); R.e("mirror", x1 - 0.008, x1 - 0.004, F + 1.1, F + 1.75, -6.15, -4.8, 0.0015); R.e("alu", x1 - 0.0045, x1, F + 1.12, F + 1.73, -6.13, -4.82)
    R.item("дозатор пасты для рук", "wall", False); [(R.box(m, (0.1, 0.24, 0.11), (x1 - 0.052, F + 1.02 - 0.0, z), b=0.012), R.box(BK, (0.05, 0.02, 0.06), (x1 - 0.085, F + 0.895, z), b=0.004)) for z, m in ((-5.475, "plastic_white"),)]
    R.item("сушилка для рук", "wall", False); R.box("steel_pot", (0.28, 0.32, 0.16), (12.05, F + 1.28, z1 - 0.08), b=0.03); R.box(BK, (0.14, 0.006, 0.09), (12.05, F + 1.118, z1 - 0.08), b=0.002); R.item("полотенца бумажные", "wall", False); R.box("plastic_white", (0.26, 0.34, 0.12), (12.5, F + 1.35, z1 - 0.06), b=0.022); R.box("paper", (0.2, 0.05, 0.004), (12.5, F + 1.16, z1 - 0.07), b=0.001)
    R.item("урна умывальной"); bin_(R, 12.5, F, z1 - 0.17, 0.13, 0.42); A.ws(R, r, "+z", 11.62, "hands", 1.55, frame=None)
    f = A.wl(r, "-z", 12.35, 1.75); item(R, "водонагреватель", f, kind="wall"); R.lathe("powder_white", [(0, -0.3), (0.16, -0.3), (0.2, -0.27), (0.205, -0.2), (0.205, 0.2), (0.2, 0.27), (0.16, 0.3), (0, 0.3)], (0, 0.15, 0.222), 44); R.box("steel", (0.24, 0.05, 0.02), (0, 0.28, 0.01), b=0.002); R.cyl("plastic_grey", (0, -0.152, 0.222), (0, -0.165, 0.222), 0.05, 26); [R.tube(m, [(q, -0.15, 0.222), (q, -0.36, 0.222), (q, -0.36, 0.03), (q, -1.42, 0.03)], 0.009, 10, bend=0.03) for q, m in ((-0.07, "steel"), (0.07, "steel"))]
    f = Fr(12.52, F, z0 + 0.22, 0.0); item(R, "ведро уборочное", f); R.lathe("plastic_blue", [(0, 0), (0.105, 0), (0.11, 0.006), (0.14, 0.25), (0.146, 0.25), (0.146, 0.262), (0.136, 0.262), (0.106, 0.012), (0, 0.01)], seg=34); f = A.wl(r, "-z", 12.05, 0.0); item(R, "швабра", f, kind="wall", col=False); R.cyl("alu", (0, 0.06, 0.11), (0, 1.3, 0.02), 0.012, 14); R.box("fabric_grey", (0.3, 0.05, 0.12), (0, 0.027, 0.115), b=0.02); A.ws(R, r, "-z", 12.05, "clean", 1.52, frame=None, w=0.24) if False else None
def room_f(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; R.item("выключатели: " + r.n, "wall", False); A.sw(R, r, "+z", 11.95, 1, 0.95, True); toilet(R, Fr(x1 - 0.002, F, -7.45, E_)); urinal(R, Fr(x0 + 0.0005, F, -7.95, W_))
    R.item("держатель бумаги", "wall", False); X = 12.28; Z = SHAFT[3]; R.cyl("paper", (X - 0.05, F + 0.72, Z + 0.084), (X + 0.05, F + 0.72, Z + 0.084), 0.05, 24); R.box("chrome", (0.12, 0.006, 0.13), (X, F + 0.776, Z + 0.074), b=0.002); R.cyl("chrome", (X - 0.06, F + 0.72, Z + 0.084), (X + 0.06, F + 0.72, Z + 0.084), 0.009, 12)
    R.item("ёршик", "furn", False); X = x1 - 0.1; Z = -7.02; R.lathe("steel_pot", [(0, 0), (0.045, 0), (0.047, 0.005), (0.045, 0.12), (0.03, 0.125), (0, 0.125)], (X, F, Z), 24); R.cyl("chrome", (X, F + 0.12, Z), (X, F + 0.36, Z), 0.007, 12); R.item("урна кабинки"); bin_(R, x1 - 0.13, F, -8.08, 0.1, 0.26); R.item("крючок", "wall", False); R.box("chrome", (0.05, 0.05, 0.008), (12.25, F + 1.65, z1 - 0.004), b=0.002); R.tube("chrome", [(12.25, F + 1.65, z1 - 0.008), (12.25, F + 1.64, z1 - 0.05), (12.25, F + 1.67, z1 - 0.06)], 0.006, 8, bend=0.015)
def room_g(R, S, r, rnd):
    F = r.F; x0, x1, z0, z1 = r.b; R.item("потолок щитовой", "arch"); R.e("paint_grey", x0 - T1, x1 + T1, CL, CL + 0.01, z0 - T1, z1 + T1, 0); R.item("светильник щитовой", "ceil", False); R.e("powder_white", 5.0, 5.4, CL - 0.05, CL, 8.37, 8.49, 0.004); R.e("lamp", 5.01, 5.39, CL - 0.056, CL - 0.0495, 8.38, 8.48, 0.002); LAMPS.append((5.2, CL - 0.07, 8.43))
    for i, (z, w, y0, y1, k) in enumerate(((8.2, 0.42, 0.45, 1.95, 1), (8.63, 0.34, 0.75, 1.65, 0))):
        f = Fr(x1, F, z, E_); item(R, "щит силовой %d" % (i + 1), f, kind="wall"); R.e(GR, -w / 2, w / 2, y0, y1, 0, 0.2, 0.003); R.e(GR, -w / 2 + 0.006, w / 2 - 0.006, y0 + 0.006, y1 - 0.006, 0.2005, 0.215, 0.003); R.box(BK, (0.022, 0.09, 0.016), (w / 2 - 0.035, (y0 + y1) / 2, 0.222), b=0.003); sign(R, "volt", (0, y1 - 0.35, 0.2155), 0, None, t=0.0008, w=0.14); [R.cyl(m, (-0.07 + j * 0.07, y1 - 0.13, 0.215), (-0.07 + j * 0.07, y1 - 0.13, 0.226), 0.011, 16) for j, m in enumerate(("led_red", "led_green", "led_amber"))]
        R.item("кабельные вводы", "wall", False); [R.tube("rubber", [(x1 - 0.06, F + y1 - 0.002, z - 0.1 + j * 0.05), (x1 - 0.06, CL + 0.001, z - 0.1 + j * 0.05)], 0.011, 10) for j in range(5)]
    R.item("ковёр диэлектрический", "furn", False); R.box("rubber_mat", (0.6, 0.006, 0.8), (5.15, F + 0.003, 8.43), b=0.001); A.ws(R, r, "+z", 5.05, "loto", 1.55, w=0.36)
FURN = {"A": room_a, "B": room_b, "C": room_c, "D": room_d, "E": room_e, "F": room_f, "G": room_g}
PLATES = (("p_mm", 4.55, 5.05 + 0.27, E_), ("p_eng", 6.75, 3.45 - 0.45 - 0.45 - 0.27 + 0.0, E_), ("p_tool", 6.75, -2.35 - 0.27, E_), ("p_eat", 6.75, -5.35 - 0.27, E_), ("p_el", 4.55, 8.08 - 0.24, E_))
def build(ph, sg):
    L.SG = sg; L.SM = SM; L.rnd = random.Random(5); LAMPS.clear(); A.FIT.clear(); S = scan_load(ph, sorted(set(SCANS))); R = Room()
    for r in ROOMS:
        shell(R, r)
        if r.lamps[0]: A.ceil(R, r, *r.lamps, r.extra)
        n0 = len(R.items); L.FL = r.F; FURN[r.key](R, S, r, random.Random(sum(map(ord, r.n)))); A.FIT.append((n0, len(R.items), r))
    R.item("табличка: умывальная", "wall", False); sign(R, "p_wash", (10.64, FL + 1.6, -5.2 - 0.27), E_, "alu"); R.item("табличка: санузел", "wall", False); sign(R, "p_wc", (11.75 + 0.27, FL + 1.6, -6.34), N_, "alu")
    R.done(); A.fit(R); return R, Room(), list(LAMPS)
def leafs(K):
    """Закрытые двери (стеклянная часть полотен открыта для света)."""
    def leaf(ax, c, d, glaz=True): u0, u1 = d; K.wall("hpl_grey", ax, c - 0.02, c + 0.02, u0, u1, FL, FL + HD, [(u0 + 0.2, u1 - 0.2, FL + 1.2, FL + 1.85)] if glaz else [])
    leaf("z", 4.60, D_["A"]); leaf("z", 6.80, D_["B"]); leaf("z", 6.80, D_["C"], False); leaf("z", 6.80, D_["D"]); leaf("z", 10.70, D_["E"], False); leaf("x", -6.40, D_["F"], False); leaf("z", 4.60, D_["G"], False)
def hall(K, light=True):
    """Цех вокруг блока: пол, стены, кровля, ворота, светильники — для расчёта отражённого света в остеклении."""
    K.item("цех"); K.e("concrete_int", -13, 13, 0.0, 0.2, -9, 9, 0); K.e("powder_grey", -13.1, 13.1, 10.0, 10.12, -9.1, 9.1, 0); K.e("powder_grey", -13.1, -12.95, 0, 10, -9.1, 9.1, 0); K.e("powder_grey", -13.1, 13.1, 0, 10, 8.94, 9.1, 0); K.wall("powder_grey", "z", 12.94, 13.06, -9.1, 9.1, 0, 10, [EA[0], EB[0]]); K.wall("powder_grey", "x", -9.06, -8.94, -13.1, 13.1, 0, 10, [(-12.0, -6.3, 0.2, 8.6), (-5.7, -0.3, 0.2, 8.6), (0.3, 5.7, 0.2, 8.6), FD[0], FF[0]])
    K.e("ground_", -40, 40, -0.4, -0.001, -40, 40, 0)
    if light: [K.e("lamp_hi", x - 0.6, x + 0.6, g_.HBY, g_.HBY + 0.02, z - 0.16, z + 0.16, 0) for x, z in g_.HB]
def partitions(K, skipA=()):
    """Тело перегородок и кровля блока."""
    P = "powder_white"; dz = lambda k: (*D_[k], FL, FL + HD); K.item("перегородки блока"); K.wall(P, "z", 4.55, 4.65, 3.75, 9.0, FL, HT, [dz("A"), dz("G"), WA[0]]); K.wall(P, "x", 3.75, 3.85, 4.65, 13.0, FL, HT, [WAN[0]]); K.wall(P, "z", 6.75, 6.85, -9.0, 3.75, FL, HT, [dz("B"), dz("C"), dz("D"), WB[0], ISS]); K.e(P, 4.65, 13, FL, HT, 7.84, 7.94, 0); K.e(P, 6.85, 13, FL, HT, -1.25, -1.15, 0); K.e(P, 6.85, 13, FL, HT, -4.25, -4.15, 0); K.wall(P, "z", 10.65, 10.75, -9.0, -4.25, FL, HT, [dz("E")]); K.wall(P, "x", -6.45, -6.35, 10.75, 13.0, FL, HT, [dz("F")]); K.e(P, 5.79, 5.89, FL, HT, 7.94, 9.0, 0)
    K.e(P, 4.55, 13, HT, HT + 0.06, 3.75, 9.0, 0); K.e(P, 6.75, 13, HT, HT + 0.06, -9.0, 3.75, 0)
def blockers():
    K = Room(); hall(K); partitions(K); leafs(K); K.item("стеллаж старшего механика"); [K.e("wood_raw", 8.55, 9.45, FL + y, FL + y + 0.03, 7.4, 7.81, 0) for y in (0.08, 0.7, 1.35, 1.97)]; K.e("wood_raw", 8.55, 9.45, FL, FL + 2.0, 7.795, 7.815, 0); [K.e("wood_raw", x, x + 0.02, FL, FL + 2.0, 7.4, 7.81, 0) for x in (8.55, 9.43)]; return K.done()
PORTALS = []
for r in ROOMS:
    for sd, o in r.wins: ax, n, oo, a, b = A.side(r, sd); c = n + oo * 0.045; PORTALS.append((((o[0] + o[1]) / 2, (o[2] + o[3]) / 2, c) if ax == "x" else (c, (o[2] + o[3]) / 2, (o[0] + o[1]) / 2), (0, 0, -oo) if ax == "x" else (-oo, 0, 0), o[1] - o[0], o[3] - o[2]))
BX = np.array([[r.b[0], r.F, r.b[2], r.b[1], r.C, r.b[3]] for r in ROOMS]); _m = 0.0095
def inside(p): p = np.asarray(p); return bool(np.any((p > BX[:, :3] - (_m, 0.002, _m)).all(1) & (p < BX[:, 3:] + (_m, 0.002, _m)).all(1)))
def zonev(p): c = (BX[:, :3] + BX[:, 3:]) / 2; h = (BX[:, 3:] - BX[:, :3]) / 2; return np.maximum(np.abs(p[:, None] - c[None]) - h[None], 0).sum(2).argmin(1)
def zone(p): return int(zonev(np.asarray(p)[None])[0])
ZONES = [dict(name=r.n, closed=not r.glz and not r.wins, box=[float(v) for v in (r.b[0], r.F, r.b[2], r.b[1], r.C, r.b[3])]) for r in ROOMS]
AVG_MATS = ("floor_esd", "floor_kit", "floor_lino"); COLBOX = ("стул", "кресло", "растение", "унитаз", "писсуар", "стеллаж образцов")
def retouch(n, a): return __import__("rm_canteen").retouch(n, a)
_pt = dict(вход=(3.6, 4.6), старший_механик_стеллаж=(8.4, 6.5), механик_кресло=(12.45, 4.4), механик_гость=(9.3, 5.6), механик_образцы=(6.2, 6.9), инженер_вход=(7.2, 3.0), инженер_стол=(10.75, 0.5), инженер_шкафы=(10.8, 2.9), кладовая_вход=(7.2, -1.9), кладовая_стеллажи=(10.0, -2.7), кладовая_верстак=(11.9, -2.7), кладовая_окно=(7.85, -3.0), еда_вход=(7.2, -4.9), еда_кухня=(7.8, -7.4), еда_шкафчики=(9.0, -5.2), умывальная=(11.7, -5.3), санузел=(11.4, -7.2))
LEVELS = [("кабинеты РМУ", FL, (3.2, g_.A[1], g_.D[2], g_.A[3]), _pt, [("стеллаж старшего механика", 8.55, 9.45, 7.39, 7.81)])]
