"""Санитарно-бытовые модули городка (6,06 × 2,44 м): туалеты wc_m / wc_f, душевые sh_m / sh_f, прачечная lau. Модули rm_camp_<x>.py вызывают setup(x).
Оси — модели room_*: дверь в торце −x, окно в торце +x, y = 0 — земля, пол 0,36. Кабины и рабочие места — там, куда ходят люди в игре
(sim/shower_service.gd): кабины душа x = 0,2 / 1,26 / 2,32, z = 0,65; скамья — у стены −z; стиральные машины — у стены +z, гладильная доска и стеллаж — у −z."""
import math, random
import numpy as np
from rlib import *
import rlib, rm_lib as L
from rm_lib import win, radiator, casing, skirt, at, detector, sign, sheet, socket, tub, tap
from rm_office import *
import rm_abk
from rm_abk_rooms import toilet, basin, urinal
from rm_living import X0, X1, Z0, Z1, F, C, DR, slippers, towel
PI = math.pi; TH = 2.30; WH_ = (-0.55, 0.55, 1.62, 2.22); WO = (-0.6, 0.6, 1.05, 2.05); LAMPS = []; HP = {"wc_m": "hpl_navy2", "wc_f": "hpl_sage"}
CAB_X = (0.2, 1.26, 2.32); SW = 0.53; ZF = 0.17; ZD = 0.185        # душ: центры кабин, полуширина, плоскость фасада кабин
DOORS = {"sh": [(x - 0.27, x + 0.35) for x in CAB_X]}              # распашные матовые створки душа: x0 (петля) … x1
B = lambda x, d=0.0: Fr(x, F, Z0 + d + 0.012, 0.0); D = lambda x, d=0.0: Fr(x, F, Z1 - d - 0.012, PI); BW = lambda x, y: Fr(x, F + y, Z0, 0.0); DW = lambda x, y: Fr(x, F + y, Z1, PI); E = lambda z, y: Fr(X1, F + y, z, -PI / 2); W = lambda z, y: Fr(X0, F + y, z, PI / 2)

def lamp(R, x, z, w=0.595, d=0.595):
    R.item("светильник %.1f %.1f" % (x, z), "ceil", False); h, g = w / 2, d / 2; y = C; sheet(R, "powder_white", x - h, x + h, z - g, z + g, y - 0.032, y, [(x - h + 0.018, x + h - 0.018, z - g + 0.018, z + g - 0.018)]); R.e("lamp", x - h + 0.018, x + h - 0.018, y - 0.027, y - 0.02, z - g + 0.018, z + g - 0.018, 0); LAMPS.append((x, y - 0.05, z))
def vent(R, x, z): R.item("решётка вентиляции", "ceil", False); sheet(R, "powder_white", x - 0.1, x + 0.1, z - 0.1, z + 0.1, C - 0.008, C, [(x - 0.08, x + 0.08, z - 0.08, z + 0.08)]); R.e(BK, x - 0.08, x + 0.08, C - 0.0015, C, z - 0.08, z + 0.08, 0); [R.box("powder_white", (0.158, 0.0015, 0.014), (x, C - 0.006, z - 0.066 + k * 0.022), (0.6, 0, 0), 0.0005) for k in range(7)]
def drain(R, x, z): R.item("трап", "arch"); R.box("steel_pot", (0.15, 0.004, 0.15), (x, F + 0.002, z), b=0.001); [R.box(BK, (0.11, 0.0006, 0.006), (x, F + 0.0042, z - 0.045 + i * 0.018), b=0.0001) for i in range(6)]
def shell(R, kind):
    wo = WO if kind == "lau" else WH_; fl = "floor_kit"; R.item("пол", "arch"); R.e(fl, X0, X1, F - 0.02, F, Z0, Z1, 0); up = {"wc_m": "paint_white", "wc_f": "paint_white"}.get(kind, "paint_white")
    for ax, n, sg, a, b, ops in (("z", X0, -1, Z0, Z1, [DR]), ("z", X1, 1, Z0, Z1, [wo]), ("x", Z0, -1, X0, X1, []), ("x", Z1, 1, X0, X1, [])):
        R.item("стены", "arch"); q = sorted((n, n + sg * 0.01)); R.wall("tile_white", ax, *q, a, b, F, TH, ops); R.wall(up, ax, *q, a, b, TH, C, ops)
        q = sorted((n, n - sg * 0.004)); band = {"wc_m": "hpl_navy2", "wc_f": "hpl_sage", "lau": "hpl_sage"}.get(kind, "hpl_navy2")
        for u0, u1 in ([(a, b)] if ax == "x" else [(a, ops[0][0] - 0.065), (ops[0][1] + 0.065, b)]): R.e(band, *(q if ax == "z" else (u0 + 0.004, u1 - 0.004)), TH - 0.03, TH, *((u0 + 0.004, u1 - 0.004) if ax == "z" else q), 0.001)
    R.item("потолок", "arch"); R.e("paint_ceil", X0, X1, C, C + 0.015, Z0, Z1, 0); casing(R, "z", [(X0, 1)], *DR)
    win(R, "z", X1, -1, wo, 0.06 if kind != "lau" else 0.11, None)
def cabin_wc(R, a, b, m, female):
    """Кабина: перегородки HPL на ножках, коробка двери (створка — в модели здания), унитаз, бумага, ёршик, крючок."""
    y0, y1 = F + 0.15, F + 2.0; R.item("кабинка туалета", "wall")
    for x in (a, b):
        if x < X1 - 0.02: R.e(m, x - 0.009, x + 0.009, y0, y1, -0.10, Z1, 0.0015); [(R.cyl("steel", (x, F, z), (x, y0 + 0.01, z), 0.012, 14), R.cyl("steel", (x, F, z), (x, F + 0.008, z), 0.03, 18)) for z in (0.05, 0.85)]
    for u0, u1 in ((a + 0.0095, a + 0.08), (b - 0.08, b - 0.0095)): R.e("alu", u0, u1, y0, y1, -0.04, 0.07, 0.002)
    R.e("alu", a + 0.08, b - 0.08, y1 - 0.06, y1, -0.04, 0.07, 0.002); c = (a + b) / 2; toilet(R, Fr(c, F, Z1 - 0.002, PI))
    x = b - (0.0095 if b < X1 - 0.02 else 0.0); R.item("держатель бумаги", "wall", False); z = 0.62; R.cyl("paper", (x - 0.075, F + 0.72, z - 0.05), (x - 0.075, F + 0.72, z + 0.05), 0.05, 24); R.box("chrome", (0.13, 0.006, 0.12), (x - 0.066, F + 0.776, z), b=0.002); R.cyl("chrome", (x - 0.075, F + 0.72, z - 0.06), (x - 0.075, F + 0.72, z + 0.06), 0.009, 12); R.box("chrome", (0.006, 0.05, 0.08), (x - 0.003, F + 0.76, z), b=0.001)
    R.item("ёршик", "furn", False); X, Z = a + 0.09, Z1 - 0.09; R.lathe("steel_pot", [(0, 0), (0.045, 0), (0.047, 0.005), (0.045, 0.12), (0.03, 0.125), (0, 0.125)], (X, F, Z), 24); R.cyl("chrome", (X, F + 0.12, Z), (X, F + 0.36, Z), 0.007, 12); R.item("урна кабинки"); bin_(R, a + 0.13, F, 0.62, 0.095, 0.24)
    if female: R.item("полка в кабинке", "wall", False); R.box("steel_pot", (0.24, 0.006, 0.1), (c, F + 1.12, Z1 - 0.051), b=0.002); R.box("steel_pot", (0.24, 0.05, 0.003), (c, F + 1.147, Z1 - 0.002), b=0.001)
def mirror(R, x0, x1, y0=1.02, y1=1.72): R.item("зеркало", "wall", False); R.e("mirror", x0, x1, F + y0, F + y1, Z0 + 0.0045, Z0 + 0.0085, 0.0015); R.e("alu", x0 + 0.02, x1 - 0.02, F + y0 + 0.02, F + y1 - 0.02, Z0, Z0 + 0.0045); R.item("полка под зеркалом", "wall", False); R.box("steel_pot", (x1 - x0, 0.006, 0.09), ((x0 + x1) / 2, F + y0 - 0.02, Z0 + 0.0455), b=0.002)
def soap(R, f, name="дозатор мыла"): R.item(name, "wall", False, at=f.p(0, 0, 0), ry=f.a); R.box("plastic_white", (0.1, 0.22, 0.1), (0, 0, 0.05), b=0.014); R.box("glass_dark", (0.018, 0.1, 0.002), (0, 0.01, 0.1), b=0.0005); R.box("plastic_grey", (0.07, 0.035, 0.03), (0, -0.09, 0.098), b=0.006)
def dryer(R, f): R.item("сушилка для рук", "wall", False, at=f.p(0, 0, 0), ry=f.a); R.box("steel_pot", (0.27, 0.3, 0.16), (0, 0, 0.08), b=0.028); R.box(BK, (0.14, 0.006, 0.08), (0, -0.151, 0.085), b=0.002); R.cyl("led_blue", (0.1, 0.1, 0.159), (0.1, 0.1, 0.1615), 0.004, 10)
def ptowels(R, f): R.item("полотенца бумажные", "wall", False, at=f.p(0, 0, 0), ry=f.a); R.box("plastic_white", (0.27, 0.36, 0.12), (0, 0, 0.06), b=0.022); R.box("paper", (0.2, 0.05, 0.004), (0, -0.2, 0.06), b=0.001); R.box("glass_dark", (0.02, 0.14, 0.002), (0, 0.02, 0.12), b=0.0005)
def freshener(R, f): R.item("освежитель воздуха", "wall", False, at=f.p(0, 0, 0), ry=f.a); R.box("plastic_white", (0.075, 0.2, 0.07), (0, 0, 0.035), b=0.02); R.cyl("led_green", (0.02, 0.07, 0.069), (0.02, 0.07, 0.0715), 0.003, 8)
def switch(R, n=1): R.item("выключатель", "wall", False); socket(R, (X0, F + 1.0, 0.72), PI / 2, n, True)

def wc(R, S, male, rnd):
    m = HP["wc_m" if male else "wc_f"]; n = 3 if male else 4; xs = X1 - n * 0.95
    for i in range(n): cabin_wc(R, xs + i * 0.95, xs + (i + 1) * 0.95, m, not male); wsign(R, Fr(xs + (i + 0.5) * 0.95, F + 1.971, -0.04, PI), "c_num%d" % (i + 1), 0, 0, 0, frame=None, t=0.001, w=0.048, name="номер кабинки")
    bx = (-2.35, -1.6) if male else (-2.42, -1.84)
    for x in bx: basin(R, Fr(x, F, Z0, 0.0), w=0.5)
    mirror(R, bx[0] - 0.27, bx[-1] + 0.27); mx = bx[-1] + 0.45
    [soap(R, BW((a + b) / 2, 1.19)) if False else None for a, b in zip(bx, bx[1:])]
    for a, b in zip(bx, bx[1:]): R.item("мыло жидкое", "wall", False); R.lathe("plastic_white", [(0, 0), (0.03, 0), (0.032, 0.004), (0.032, 0.12), (0.014, 0.145), (0.012, 0.165), (0, 0.166)], ((a + b) / 2, F + 1.0035, Z0 + 0.046), 20)
    ptowels(R, BW(mx + 0.12, 1.32) if male else DW(-1.35, 1.36)); dryer(R, W(-0.84, 1.2)); item(R, "урна", Fr(mx + 0.12, F, Z0 + 0.14, 0) if male else Fr(-0.975, F, Z1 - 0.13, 0)); bin_(R, 0, 0, 0, 0.115 if male else 0.105, 0.4); switch(R)
    wsign(R, BW(mx + 0.75, 1.42), "c_wc", 0, 0, 0, frame="alu", name="правила пользования"); wsign(R, BW((bx[0] + bx[-1]) / 2, 1.86), "hands", 0, 0, 0, frame=None, w=0.3, t=0.001, name="табличка о мытье рук"); wsign(R, BW(mx + 1.3, 1.42), "c_clean", 0, 0, 0, frame="alu", w=0.26, name="график уборки")
    freshener(R, BW(mx + 1.75, 1.7)); drain(R, -0.2 if male else -1.0, 0.0 if male else 0.35); L.FL = F
    if male:
        for x in (-2.4, -1.7): urinal(R, Fr(x, F, Z1 - 0.0005, PI))
        R.item("перегородка писсуаров", "wall"); R.e(m, -2.059, -2.041, F + 0.45, F + 1.35, Z1 - 0.42, Z1, 0.002); radiator(R, "x", Z1, -1, -0.72, 8, 0.44)
        item(R, "знак «мокрый пол»", Fr(-1.18, F, Z1 - 0.2, PI), a=0.12, col=False); R.scan(S, "WetFloorSign_01", (0, 0, 0), 0, 0.95)
    else:
        radiator(R, "x", Z1, -1, -1.42, 8, 0.44); item(R, "столик", Fr(-2.42, F, Z1 - 0.2, PI)); R.e("hpl_white", -0.36, 0.36, 0.80, 0.826, -0.18, 0.18, 0.004); [R.e(PB, s * 0.33 - 0.012, s * 0.33 + 0.012, 0.0, 0.80, -0.17, -0.146, 0.002) for s in (-1, 1)]; [R.e(PB, s * 0.33 - 0.012, s * 0.33 + 0.012, 0.0, 0.80, 0.146, 0.17, 0.002) for s in (-1, 1)]
        R.item("зеркало в рост", "wall", False); R.e("mirror", -2.72, -2.12, F + 0.95, F + 1.85, Z1 - 0.0085, Z1 - 0.0045, 0.0015); R.e("alu", -2.70, -2.14, F + 0.97, F + 1.83, Z1 - 0.0045, Z1); item(R, "ветка в вазе", Fr(-2.6, F + 0.8265, Z1 - 0.2, 0), col=False); flower(R, S, 0, 0, 0, 0.6)
        item(R, "салфетки", Fr(-2.25, F + 0.8265, Z1 - 0.18, PI), a=0.1, col=False); R.box("hpl_sage", (0.23, 0.08, 0.12), (0, 0.04, 0), b=0.004); R.box("paper", (0.12, 0.045, 0.02), (0, 0.1, 0), (0.25, 0, 0.1), 0.004)
    lamp(R, -1.6, 0.0); [lamp(R, x, 0.28, 0.595, 0.295) for x in ((0.6, 2.05) if male else (-0.1, 1.1, 2.3))]; vent(R, -0.35 if male else -0.95, 0.75); detector(R, -0.45, -0.2, C)
def shower_set(R, x):
    """Лейка на штанге, смеситель, полка с флаконами — на стене z = Z1."""
    f = Fr(x, F + 0.08, Z1, PI); item(R, "душевой гарнитур", f, kind="wall", col=False); [R.cyl("chrome", (-0.24, y, 0), (-0.24, y, 0.055), 0.011, 14) for y in (1.0, 1.72)]; R.cyl("chrome", (-0.24, 0.97, 0.055), (-0.24, 1.75, 0.055), 0.0105, 16); R.box("chrome", (0.03, 0.05, 0.035), (-0.24, 1.66, 0.065), b=0.006)
    with at(R, (-0.24, 1.7, 0.09), rot(0.55)): R.cyl("chrome", (0, -0.13, 0), (0, 0.03, 0), 0.0125, 16); R.lathe("chrome", [(0, 0), (0.02, 0.002), (0.052, 0.018), (0.055, 0.028), (0.05, 0.031)], (0, 0.045, -0.0), 32, (PI / 2, 0, 0)); R.lathe("plastic_grey", [(0.05, 0.0305), (0, 0.0305)], (0, 0.045, 0), 28, (PI / 2, 0, 0))
    R.tube("chrome", [(-0.24, 1.57, 0.10), (-0.235, 1.3, 0.13), (-0.15, 0.72, 0.13), (-0.02, 0.62, 0.10), (0.0, 0.9, 0.06), (0.0, 0.965, 0.055)], 0.0065, 10, bend=0.12); R.cyl("chrome", (0.0, 0.955, 0.055), (0.0, 0.984, 0.055), 0.0095, 14); R.cyl("chrome", (-0.1, 1.0, 0.055), (0.1, 1.0, 0.055), 0.019, 20); [(R.cyl("chrome", (s * 0.075, 1.0, 0), (s * 0.075, 1.0, 0.05), 0.013, 14), R.lathe("chrome", [(0, 0.008), (0.03, 0.006), (0.032, 0)][::-1], (s * 0.075, 1.0, 0.0), 24, (PI / 2, 0, 0))) for s in (-1, 1)]; R.lathe("chrome", [(0.018, 0), (0.022, 0.004), (0.022, 0.026), (0.016, 0.03), (0, 0.03)], (0, 1.012, 0.06), 20, (0.35, 0, 0)); R.box("chrome", (0.016, 0.01, 0.09), (0, 1.044, 0.1), (0.25, 0, 0), 0.004)
    R.item("полка с флаконами", "wall", False, at=f.p(0.24, 1.18, 0), ry=f.a); R.box("steel_pot", (0.26, 0.004, 0.11), (0, 0, 0.055), b=0.001); [R.cyl("chrome", (-0.13, y, 0.108), (0.13, y, 0.108), 0.003, 8) for y in (0.03,)]; [R.cyl("chrome", (s * 0.129, 0.03, 0), (s * 0.129, 0.03, 0.108), 0.003, 8) for s in (-1, 1)]
    for i, (m, h, r) in enumerate((("plastic_blue", 0.19, 0.03), ("plastic_white", 0.16, 0.027), ("plastic_green", 0.2, 0.026))): q = -0.08 + i * 0.075; R.lathe(m, [(0, 0.0022), (r - 0.003, 0.0022), (r, 0.006), (r, h * 0.8), (r * 0.5, h * 0.9), (r * 0.5, h * 0.92)], (q, 0, 0.055), 20); R.lathe("plastic_white" if i != 1 else "plastic_blue", [(r * 0.55, h * 0.9), (r * 0.55, h), (0, h + 0.002)], (q, 0, 0.055), 16)
def shower(R, S, male, rnd):
    q = "hpl_navy2" if male else "hpl_sage"; tw = ("towel_blue", "towel_white") if male else ("towel_rose", "towel_white"); L.FL = F
    # кабины: перегородки, поддоны, фасад — матовое стекло в алюминиевой раме, створка — в модели здания
    R.item("кабины душа", "wall"); dv = [CAB_X[0] - SW, (CAB_X[0] + CAB_X[1]) / 2, (CAB_X[1] + CAB_X[2]) / 2, CAB_X[2] + SW]
    for x in dv: R.e("tile_white", x - 0.02, x + 0.02, F, F + 2.0, ZF, Z1, 0.0); R.e("alu", x - 0.024, x + 0.024, F, F + 2.0, ZF - 0.02, ZF + 0.02, 0.003); R.e("alu", x - 0.022, x + 0.022, F + 2.0, F + 2.012, ZF - 0.02, Z1, 0.002)
    for i, x in enumerate(CAB_X):
        a, b = dv[i] + 0.0205, dv[i + 1] - 0.0205; h0, h1 = DOORS["sh"][i]; R.item("поддон %d" % (i + 1)); tub(R, "ceramic", a, b, F, F + 0.08, ZF + 0.0205, Z1 - 0.0005, 0.03); R.item("слив %d" % (i + 1), "furn", False); R.lathe("chrome", [(0.045, 0.0), (0.045, 0.003), (0.035, 0.004), (0, 0.0025)], (x, F + 0.03, 0.72), 28)
        R.item("фасад кабины %d" % (i + 1), "wall"); R.e("alu", a - 0.0, b, F + 1.975, F + 2.012, ZF - 0.014, ZF + 0.014, 0.002); R.e("alu", a, b, F + 0.0, F + 0.105, ZF - 0.014, ZF + 0.02, 0.002)
        for u0, u1 in ((a + 0.004, h0 - 0.029), (h1 + 0.022, b - 0.004)):
            if u1 - u0 > 0.03: R.e("frost", u0, u1, F + 0.105, F + 1.975, ZF - 0.003, ZF + 0.003, 0.0)
        for u in (h0 - 0.025, h1 + 0.018): R.e("alu", u - 0.009, u + 0.009, F + 0.105, F + 1.975, ZF - 0.012, ZF + 0.012, 0.002)
        shower_set(R, x); wsign(R, Fr(h1 + 0.11, F + 1.75, ZF - 0.0031, PI), "c_num%d" % (i + 1), 0, 0, 0, frame=None, t=0.0008, name="номер кабины")
        item(R, "крючок и полотенце", Fr(h0 - 0.115, F + 1.66, ZF - 0.0031, PI), kind="wall", col=False); R.box("chrome", (0.03, 0.05, 0.005), (0, 0, 0.0025), b=0.001); R.tube("chrome", [(0, 0, 0.004), (0, -0.01, 0.035), (0, 0.022, 0.045)], 0.0045, 8, bend=0.01)
        if i != 1: towel(R, Fr(h0 - 0.115, F + 1.655, ZF - 0.0031, PI), 0, 0, 0.055, tw[i // 2], 0.2, 0.6, rnd)
    # раздевалка: скамья с крючками вдоль стены −z
    f = B(-1.76, 0.17); item(R, "скамья раздевалки", f); [R.box("oak_x", (1.8, 0.026, 0.082), (0, 0.442, -0.125 + i * 0.0925), b=0.005) for i in range(4)]; [(R.tube(PB, [(x, 0.0, 0.15), (x, 0.428, 0.15), (x, 0.428, -0.15), (x, 0.0, -0.15)], 0.0145, 12, bend=0.03), R.cyl(BK, (x, 0, 0.15), (x, 0.014, 0.15), 0.019, 12), R.cyl(BK, (x, 0, -0.15), (x, 0.014, -0.15), 0.019, 12), R.cyl(PB, (x, 0.14, -0.15), (x, 0.14, 0.15), 0.008, 10)) for x in (-0.77, 0.0, 0.77)]; [R.cyl(PB, (-0.77, 0.14, z), (0.77, 0.14, z), 0.007, 10) for z in (-0.09, -0.03, 0.03, 0.09)]
    g = BW(-1.7, 1.45); hooks(R, g, 0, 0, 0, w=1.9, n=10, name="вешалка раздевалки"); hx = lambda i: -0.95 + (i + 0.5) * 0.19
    item(R, "полка раздевалки", g, 0, 0.32, 0, kind="wall", col=False); R.box("oak_x", (1.9, 0.02, 0.24), (0, 0, 0.1205), b=0.003); [R.box("powder_black", (0.02, 0.10, 0.012), (s, -0.06, 0.0065), b=0.002) for s in (-0.8, 0.0, 0.8)]; [R.box("powder_black", (0.02, 0.01, 0.2), (s, -0.015, 0.105), b=0.002) for s in (-0.8, 0.0, 0.8)]
    towel(R, g, hx(1), 0.055, 0.06, tw[0], 0.3, 0.62, rnd); towel(R, g, hx(6), 0.055, 0.06, tw[1], 0.28, 0.58, rnd)
    for j, (x, n) in enumerate(((-0.62, 4), (-0.2, 3), (0.55, 4))):
        for k in range(n): item(R, "стопка полотенец", g, x, 0.3305 + 0.0405 * k, 0.12, rnd.uniform(-0.04, 0.04), col=False); L.folded(R, tw[(j + k // 4) % 2], 0.33, 0.21, 0.04, 0.0002, 0, 2, j * 7 + k)
    slippers(R, f, -0.45, 0.02, PI + 0.05, "rubber", rnd); slippers(R, f, 0.5, 0.05, PI - 0.08, "plastic_blue" if male else "duvet_rose", rnd)
    item(R, "коврик резиновый", Fr(-1.45, F, -0.28, 0), col=False); matgrid_(R, 2.4, 0.7)
    # умывальник, зеркало, фен, водонагреватель, полотенцесушитель — стена +z
    basin(R, Fr(-1.95, F, Z1, PI), w=0.5); R.item("зеркало", "wall", False); R.e("mirror", -2.2, -1.7, F + 1.06, F + 1.76, Z1 - 0.0085, Z1 - 0.0045, 0.0015); R.e("alu", -2.18, -1.72, F + 1.08, F + 1.74, Z1 - 0.0045, Z1); soap(R, DW(-1.6, 1.12))
    f = DW(-1.42, 1.42); item(R, "фен настенный", f, kind="wall", col=False); R.box("plastic_white", (0.1, 0.17, 0.05), (0, 0, 0.025), b=0.01); R.cyl("plastic_white", (0, 0.03, 0.05), (0, 0.03, 0.14), 0.034, 24, 0.028); R.box("plastic_white", (0.03, 0.11, 0.034), (0, -0.035, 0.085), b=0.008); R.tube(BK, [(0.0, -0.09, 0.085), (0.02, -0.17, 0.08), (0.06, -0.1, 0.045)], 0.004, 8, bend=0.03)
    f = Fr(-2.66, F, Z1, PI); item(R, "водонагреватель", f, kind="wall"); R.lathe("powder_white", [(0, 1.42), (0.15, 1.425), (0.205, 1.45), (0.22, 1.49), (0.22, 2.06), (0.205, 2.10), (0.15, 2.125), (0, 2.13)], (0, 0, 0.232), 44); [R.box("steel", (0.3, 0.05, 0.012), (0, y, 0.006), b=0.002) for y in (1.6, 1.95)]; R.box("plastic_grey", (0.1, 0.04, 0.012), (0, 1.55, 0.451), b=0.003); R.box("led_green", (0.03, 0.012, 0.002), (0.02, 1.552, 0.4575), b=0.0004)
    [(R.tube("steel_pot", [(s * 0.07, 1.43, 0.2), (s * 0.07, 1.25, 0.2), (s * 0.07, 1.25, 0.0)], 0.011, 12, bend=0.03), R.cyl("chrome", (s * 0.07, 1.34, 0.2), (s * 0.07, 1.39, 0.2), 0.016, 14), R.box(m, (0.045, 0.008, 0.014), (s * 0.07 + 0.02, 1.37, 0.222), b=0.002)) for s, m in ((-1, "plastic_blue"), (1, "plastic_red"))]; wsign(R, Fr(-2.66, F + 1.78, Z1 - 0.4525, PI), "c_hot", 0, 0, 0, frame=None, w=0.07, t=0.0006, name="наклейка «Горячая вода»")
    item(R, "корзина для полотенец", Fr(-2.66, F, Z1 - 0.23, 0)); R.scan(S, "wicker_basket_01", (0, 0.001, 0), 0.3, 1.0)
    f = Fr(-0.93, F, Z1, PI); item(R, "полотенцесушитель", f, kind="wall"); [R.cyl("chrome", (s * 0.24, 0.55, 0.075), (s * 0.24, 1.3, 0.075), 0.014, 16) for s in (-1, 1)]; [R.cyl("chrome", (-0.24, 0.6 + i * 0.105, 0.075), (0.24, 0.6 + i * 0.105, 0.075), 0.0095, 14) for i in range(7)]; [R.cyl("chrome", (s * 0.24, y, 0.0), (s * 0.24, y, 0.075), 0.01, 12) for s in (-1, 1) for y in (0.62, 1.22)]; item(R, "полотенце на сушителе", f, 0.0, 1.245, 0.075, col=False, kind="wall"); drape_bar(R, tw[1], 0.34, 0.42, 0.3)
    wsign(R, DW(-0.62, 1.56), "c_shower", 0, 0, 0, frame="alu", w=0.27, name="правила пользования"); wsign(R, W(-0.80, 1.5), "c_slip", 0, 0, 0, frame=None, t=0.0015, name="знак «скользко»"); wsign(R, W(-0.80, 1.18), "clean", 0, 0, 0, frame=None, t=0.0015, name="табличка")
    radiator(R, "z", X1, -1, -0.58, 8, 0.44); switch(R); drain(R, 1.26, -0.35); R.item("розетка", "wall", False); socket(R, tuple(DW(-1.42, 1.22).o), PI, 1)
    lamp(R, -1.7, -0.1); lamp(R, 1.26, -0.5); [lamp(R, x, 0.62, 0.2, 0.2) for x in CAB_X]; vent(R, 0.2, -0.6); vent(R, -2.4, 0.3)
def drape_bar(R, m, w, a, b):
    """Полотенце, перекинутое через перекладину (y = 0): спереди свисает на a, сзади на b."""
    r = 0.0125; q = [(-b, -r)] + [(-b + (b) * t, -r) for t in (0.33, 0.66)] + [(0 + r * math.sin(t), -r * math.cos(t)) for t in np.linspace(0, PI, 7)] + [(-a * t, r) for t in (0.33, 0.66, 1.0)]; n = 15; X = np.linspace(-w / 2, w / 2, n); P = np.array([[(x, y, z + 0.004 * math.sin(x * 40 + 1) * min(1, abs(y) * 8) * (1 if z > 0 else 0.3)) for y, z in q] for x in X]).reshape(-1, 3); k = len(q); i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij"); e = (i * k + j).ravel(); Fc = np.concatenate([np.stack([e, e + 1, e + k], 1), np.stack([e + 1, e + k + 1, e + k], 1)]); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); N = np.zeros_like(P); [np.add.at(N, Fc[:, c], g) for c in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True); mid = N[(n // 2) * k + 6]; o = 1 if mid[1] > 0 else -1; U = np.stack([P[:, 0] * 2, P[:, 1] * 2], -1); Fo = Fc if o > 0 else Fc[:, ::-1]; R.add(m, P + N * o * 0.003, N * o, Fo, U); R.add(m, P, -N * o, Fo[:, ::-1], U)
def matgrid_(R, w, d): R.box("rubber_mat", (w, 0.006, d), (0, 0.003, 0), b=0.002); [R.box("rubber_mat", (w - 0.02, 0.003, 0.008), (0, 0.0072, -d / 2 + 0.03 + i * 0.03), b=0.001) for i in range(int((d - 0.04) / 0.03))]

def washer(R, f, dry=False, y=0.0, run=False):
    """Стиральная (сушильная) машина 0,6 × 0,85 × 0,58: люк, панель, лоток, табло; лицом к +z."""
    item(R, "сушильная машина" if dry else "стиральная машина", f, 0, y, 0); w, h, d = 0.596, 0.85, 0.56; R.box("powder_white", (w, h - 0.015, d - 0.02), (0, (h + 0.015) / 2, -0.01), b=0.008); [R.cyl(BK, (a * 0.25, 0, b * 0.22), (a * 0.25, 0.016, b * 0.22), 0.02, 14) for a in (-1, 1) for b in (-1, 1)]; z = d / 2 - 0.02
    R.box("powder_white", (w - 0.004, 0.64, 0.02), (0, 0.4, z + 0.01), b=0.006); R.box("powder_white", (w - 0.004, 0.118, 0.022), (0, 0.783, z + 0.011), b=0.006); z += 0.02; c = 0.42; rr = 0.2
    R.lathe("chrome" if not dry else "plastic_grey", [(rr, 0.0), (rr + 0.004, 0.008), (rr - 0.006, 0.03), (rr - 0.035, 0.036), (rr - 0.045, 0.03)], (0, c, z), 56, (PI / 2, 0, 0)); R.lathe("glass_dark", [(rr - 0.045, 0.03), (0.13, 0.012), (0.10, -0.02), (0, -0.03)], (0, c, z), 44, (PI / 2, 0, 0)); R.box("plastic_grey", (0.03, 0.09, 0.02), (rr - 0.018, c, z + 0.04), b=0.006)
    R.lathe("plastic_white", [(0.03, 0), (0.031, 0.004), (0.027, 0.024), (0, 0.025)], (0.02, 0.785, z + 0.002), 30, (PI / 2, 0, 0)); R.box("alu", (0.003, 0.02, 0.002), (0.02, 0.797, z + 0.0275), b=0.0005); R.box("glass_dark", (0.11, 0.042, 0.002), (0.14, 0.785, z + 0.002), b=0.0005); [R.box("plastic_grey", (0.02, 0.008, 0.004), (0.225 + 0.026 * i, 0.785, z + 0.003), b=0.001) for i in range(3)]
    if run: R.box("led_green", (0.05, 0.018, 0.0008), (0.13, 0.785, z + 0.0032), b=0.0002)
    if not dry: R.box("plastic_white", (0.17, 0.085, 0.004), (-0.19, 0.785, z + 0.002), b=0.002); R.box("plastic_grey", (0.07, 0.012, 0.006), (-0.19, 0.76, z + 0.004), b=0.002); R.lathe("plastic_grey", [(0.03, 0), (0.031, 0.002), (0, 0.003)], (0.23, 0.12, z), 24, (PI / 2, 0, 0))
def linen(R, f, x, y, z, w, d, n, rnd, mats, h=0.042):
    for k in range(n): item(R, "стопка белья", f, x, y + 0.0005 + (h + 0.0006) * k, z, rnd.uniform(-0.03, 0.03), col=False); L.folded(R, mats[k % len(mats)], w - rnd.uniform(0, 0.02), d - rnd.uniform(0, 0.015), h, 0.0, 0, 3, k)
def cart(R, f, m, key, full, rnd):
    """Тележка для белья: рама, мешок, колёса, табличка."""
    item(R, "тележка для белья", f); w, d, h = 0.62, 0.46, 0.82; [R.tube(PB, [(s * w / 2, 0.075, -d / 2), (s * w / 2, h, -d / 2), (s * w / 2, h, d / 2), (s * w / 2, 0.075, d / 2)], 0.012, 12, bend=0.04) for s in (-1, 1)]; [R.cyl(PB, (-w / 2, y, q * d / 2), (w / 2, y, q * d / 2), 0.011, 12) for y in (0.1, h) for q in (-1, 1)]
    for s in (-1, 1):
        for q in (-1, 1): R.cyl("rubber", (s * w / 2 - 0.012, 0.035, q * d / 2), (s * w / 2 + 0.012, 0.035, q * d / 2), 0.035, 20); R.cyl("steel", (s * w / 2, 0.06, q * d / 2), (s * w / 2, 0.09, q * d / 2), 0.012, 12)
    a, b = w / 2 - 0.016, d / 2 - 0.016; top, bot = h - 0.02, 0.16; t = 0.004
    for x0, x1, z0, z1 in ((-a, a, -b, -b + t), (-a, a, b - t, b), (-a, -a + t, -b, b), (a - t, a, -b, b)): R.e(m, x0, x1, bot, top, z0, z1, 0.0015)
    R.e(m, -a, a, bot - 0.004, bot, -b, b, 0.001); wsign(R, f, key, 0, 0.5, b + 0.0005, frame=None, w=0.46, t=0.0015, name="табличка тележки")
    for k in range(full): item(R, "бельё в тележке", f, rnd.uniform(-0.09, 0.09), top - 0.27 + 0.112 * k, rnd.uniform(-0.04, 0.04), rnd.uniform(-0.3, 0.3), col=False); pad(R, ("linen_white", "duvet_grey", "towel_blue", "duvet_blue")[k % 4], 0.36, 0.26, 0.10, lambda a_, bb, e: np.stack([a_, e + 0.016 * np.sin(a_ * 24 + k) * np.cos(bb * 20), bb], -1), 20)
def laundry(R, S, rnd):
    L.FL = F
    for i, x in enumerate((-1.62, -1.0, -0.38, 0.24)): washer(R, D(x, 0.34), run=i in (0, 2)); (washer(R, D(x, 0.34), True, 0.8505, i == 3) if i in (2, 3) else None)
    for x in (-1.62, -1.0, -0.38, 0.24): R.item("подводка воды", "wall", False); [R.tube("rubber", [(x + s * 0.05, F + 1.0, Z1), (x + s * 0.05, F + 1.0, Z1 - 0.036), (x + s * 0.05, F + 0.62, Z1 - 0.036), (x + s * 0.05, F + 0.62, Z1 - 0.075)], 0.009, 8, bend=0.02) for s in (-1, 1)] if x < -0.5 else None
    f = D(-1.31, 0.34); [item(R, "порошок", f, 0.18 - 0.2 * k, 0.8505, -0.05, rnd.uniform(-0.15, 0.15), col=False) or powder(R) for k in range(2)]; item(R, "кондиционер для белья", f, -0.28, 0.8505, -0.02, col=False); bottle(R, "plastic_blue", 0.25); item(R, "отбеливатель", f, -0.42, 0.8505, -0.06, col=False); bottle(R, "plastic_white", 0.27)
    # стол для складывания и мойка — у стены +z ближе к окну
    f = D(1.72, 0.3); w = 2.0; item(R, "стол для складывания белья", f); R.e("hpl_white", -w / 2 - 0.2, w / 2 - 0.0, 0.872, 0.9, -0.3, 0.3, 0.004); legs(R, -w / 2 - 0.17, w / 2 - 0.03, -0.27, 0.27, 0, 0.872, 0.036, PB); R.e(PB, -w / 2 - 0.13, w / 2 - 0.07, 0.17, 0.185, -0.25, 0.25, 0.002); [R.e(PB, -w / 2 - 0.132, w / 2 - 0.068, 0.83, 0.86, q * 0.25 - 0.012, q * 0.25 + 0.012, 0.002) for q in (-1, 1)]
    linen(R, f, 0.62, 0.9, 0.0, 0.42, 0.34, 5, rnd, ("duvet_grey", "linen_white")); linen(R, f, 0.12, 0.9, 0.02, 0.36, 0.28, 6, rnd, ("towel_white", "towel_blue")); linen(R, f, -0.45, 0.9, 0.05, 0.5, 0.4, 1, rnd, ("duvet_blue",), 0.03); item(R, "корзина под столом", f, -0.75, 0.186, 0, col=False); R.scan(S, "wicker_basket_01", (0, 0.001, 0), 0.2, 1.05); item(R, "корзина под столом", f, 0.2, 0.186, 0, col=False); R.scan(S, "wicker_basket_01", (0, 0.001, 0), 1.2, 1.05)
    f = DW(1.62, 1.45); item(R, "полка настенная", f, kind="wall"); [R.box("powder_grey", (1.9, 0.018, 0.3), (0, y, 0.1505), b=0.002) for y in (0.0, 0.38)]; [R.box("powder_black", (0.02, 0.5, 0.012), (s, 0.15, 0.0065), b=0.002) for s in (-0.8, 0.0, 0.8)]; [R.box("powder_black", (0.02, 0.012, 0.26), (s, y - 0.016, 0.135), b=0.002) for s in (-0.8, 0.0, 0.8) for y in (0.0, 0.38)]
    for j, y in enumerate((0.0095, 0.3895)): [linen(R, f, -0.7 + i * 0.47, y, 0.15, 0.4, 0.27, (5, 4, 6, 3)[(i + j) % 4], rnd, (("linen_white",), ("duvet_grey", "linen_white"), ("towel_white",), ("duvet_blue", "duvet_grey"))[(i + j * 2) % 4], 0.04) for i in range(4)]
    wsign(R, DW(1.62, 1.375), "c_linen", 0, 0, 0, frame=None, t=0.0015, name="табличка «Чистое бельё»")
    # стена −z: гладильная доска, вешало с выстиранным, стеллаж
    f = B(-1.95, 0.27); item(R, "гладильная доска", f); t = np.linspace(-0.62, 0.62, 25); hw = 0.17 * np.where(t > 0.3, np.sqrt(np.clip(1 - ((t - 0.3) / 0.335) ** 2, 0.02, 1)), 1.0); pad(R, "duvet_blue", 1.24, 0.34, 0.03, lambda a_, b, e: np.stack([a_, 0.885 + e, b * np.interp(a_, t, hw / 0.17)], -1), 40); R.box("steel", (1.0, 0.012, 0.22), (-0.06, 0.864, 0), b=0.004); [(R.cyl("powder_white", (-0.42, 0.012, s * 0.15), (0.30, 0.86, s * 0.07), 0.0115, 12), R.cyl("powder_white", (0.36, 0.012, s * 0.17), (-0.36, 0.86, s * 0.09), 0.0115, 12)) for s in (-1, 1)]; [R.cyl("powder_white", (x, 0.014, -0.19), (x, 0.014, 0.19), 0.0135, 12) for x in (-0.42, 0.36)]
    item(R, "утюг", f, -0.40, 0.9015, 0.0, 0.1, col=False); iron(R); item(R, "наволочка на доске", f, 0.12, 0.9005, 0.0, col=False); pad(R, "linen_white", 0.5, 0.3, 0.006, lambda a_, b, e: np.stack([a_, 0.0035 + e, b], -1), 16); R.item("розетка для утюга", "wall", False); socket(R, tuple(BW(-2.45, 1.15).o), 0.0, 2); wsign(R, BW(-1.75, 1.5), "c_laundry", 0, 0, 0, frame="alu", name="правила стирки")
    f = BW(-0.05, 1.74); item(R, "вешало для белья", f, kind="wall"); R.cyl("chrome", (-1.0, 0, 0.29), (1.0, 0, 0.29), 0.0135, 18); [(R.box("powder_black", (0.03, 0.12, 0.008), (s, 0, 0.004), b=0.002), R.box("powder_black", (0.014, 0.03, 0.292), (s, 0.0, 0.150), b=0.002)) for s in (-0.97, 0.0, 0.97)]
    for i, (x, m, k) in enumerate(((-0.8, "fabric_orange", 0.86), (-0.52, "fabric_navy", 0.86), (0.42, "fabric_navy", 0.84), (0.72, "fabric_orange", 0.86))): R.item("куртка на вешалке", "wall", False); L.rnd = random.Random(20 + i); L.jacket(R, *f.p(x, 0.035, 0.29), PI / 2 - 0.25 + 0.06 * i, m, m == "fabric_orange", k) if True else None
    f = B(2.1, 0.225); w = 1.55; item(R, "стеллаж", f); [R.box("galv", (0.035, 1.9, 0.035), (s * (w / 2 - 0.018), 0.95, q * 0.18), b=0.002) for s in (-1, 1) for q in (-1, 1)]; ys = (0.14, 0.58, 1.02, 1.46, 1.88); [R.box("galv", (w - 0.072, 0.022, 0.392), (0, y - 0.011, 0), b=0.002) for y in ys]
    for i in range(3): item(R, "коробка с порошком", f, -0.5 + i * 0.2, ys[2], 0.03, rnd.uniform(-0.1, 0.1), col=False); powder(R)
    for i in range(5): item(R, "флакон", f, 0.12 + i * 0.12, ys[2], 0.02, col=False); bottle(R, ("plastic_blue", "plastic_green", "plastic_white", "plastic_orange", "plastic_blue")[i], 0.24 + 0.02 * (i % 2))
    [linen(R, f, -0.5 + i * 0.5, ys[3], 0.0, 0.42, 0.32, 6 - i, rnd, (("duvet_grey",), ("linen_white",), ("towel_white", "towel_blue"))[i]) for i in range(3)]; [linen(R, f, -0.5 + i * 0.5, ys[1], 0.0, 0.44, 0.34, 5 + i % 2, rnd, (("duvet_blue", "duvet_grey"), ("linen_white",), ("linen_white", "duvet_grey"))[i]) for i in range(3)]
    for i in range(3): item(R, "канистра", f, -0.5 + i * 0.42, ys[0], 0.0, 0.1 * i, col=False); R.scan(S, "multi_cleaner_5_litre", (0, 0, 0), 0, 1.0)
    cart(R, D(-2.45, 0.25), "fabric_grey", "c_dirty", 3, rnd); radiator(R, "z", X1, -1, -0.35, 9, 0.44); switch(R)
    lamp(R, -1.6, -0.1); lamp(R, 0.4, -0.1); lamp(R, 2.1, -0.1); vent(R, 1.3, 0.75); detector(R, -0.5, -0.4, C); drain(R, -0.7, 0.1)
def powder(R): _, _, _, _, a, b = L.SG["c_powder"]; h = 0.23; w = a * h / b; R.box("box_kraft", (w, h, 0.075), (0, h / 2, 0), b=0.0015); pic(R, "c_powder", (-w / 2 + 0.001, 0.001, 0.0379), (w / 2 - 0.001, 0.001, 0.0379), (w / 2 - 0.001, h - 0.001, 0.0379), (-w / 2 + 0.001, h - 0.001, 0.0379), "")
def bottle(R, m, h): r = 0.042; R.lathe(m, [(0, 0), (r - 0.004, 0), (r, 0.005), (r, h * 0.62), (r * 0.8, h * 0.72), (0.017, h * 0.82), (0.016, h * 0.86)], (0, 0, 0), 26); R.lathe("plastic_white" if m != "plastic_white" else "plastic_blue", [(0.021, h * 0.84), (0.021, h * 0.98), (0.018, h), (0, h)], (0, 0, 0), 20); R.lathe("paper", [(r + 0.0006, h * 0.12), (r + 0.0006, h * 0.52)], (0, 0, 0), 26)
def iron(R):
    n = 15; t = np.linspace(-1, 1, n); s = np.linspace(0, 1, 12); T, S_ = np.meshgrid(t, s, indexing="ij"); W_ = 0.06 * np.sqrt(np.clip(1 - S_ ** 2.4, 0, 1)) * (0.92 + 0.08 * (S_ < 0.7)); top = 0.015 + 0.055 * (1 - S_ ** 1.6); z = -0.13 + 0.25 * S_
    for m, y0, y1, k in (("steel_pot", 0.0, 0.008, 1.0), ("plastic_white", 0.008, None, 0.94)):
        H = (np.full_like(T, y1) if y1 else top + 0.012 * np.sqrt(np.clip(1 - T ** 2, 0, 1))); P = np.stack([T * W_ * k, H, z], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n - 1), np.arange(11), indexing="ij"); q = (i * 12 + j).ravel(); Fc = np.concatenate([np.stack([q, q + 1, q + 12], 1), np.stack([q + 1, q + 13, q + 12], 1)]); g = np.cross(P[Fc[:, 1]] - P[Fc[:, 0]], P[Fc[:, 2]] - P[Fc[:, 0]]); o = 1 if g[:, 1].sum() > 0 else -1; N = np.zeros_like(P); [np.add.at(N, Fc[:, c], g * o) for c in range(3)]; R.add(m, P, N, Fc if o > 0 else Fc[:, ::-1])
        for sg, col in ((-1, 0), (1, n - 1)): e = np.arange(col * 12, col * 12 + 12); a = P[e]; b = a * V(1, 0, 1) + V(0, y0, 0); Q = np.vstack([a, b]); f_ = np.concatenate([[(i, i + 1, i + 12), (i + 1, i + 13, i + 12)] for i in range(11)]); g = np.cross(Q[f_[0, 1]] - Q[f_[0, 0]], Q[f_[0, 2]] - Q[f_[0, 0]]); f_ = f_ if g[0] * sg > 0 else f_[:, ::-1]; R.add(m, Q, np.repeat([[sg, 0, 0.25]], 24, 0), f_)
        R.box(m, (0.118 * k, (y1 or 0.07) - y0, 0.002), (0, ((y1 or 0.07) + y0) / 2, -0.13), b=0.0005)
    R.tube("plastic_blue", [(0, 0.07, -0.105), (0, 0.125, -0.115), (0, 0.13, 0.03), (0, 0.065, 0.06)], 0.013, 14, bend=0.03); R.tube(BK, [(0, 0.12, -0.12), (0.02, 0.1, -0.2), (0.1, 0.004, -0.22), (0.18, 0.004, -0.12)], 0.0035, 8, bend=0.05)

FN = {"wc_m": lambda R, S, r: wc(R, S, True, r), "wc_f": lambda R, S, r: wc(R, S, False, r), "sh_m": lambda R, S, r: shower(R, S, True, r), "sh_f": lambda R, S, r: shower(R, S, False, r), "lau": laundry}
SCANS = {"wc_m": ["WetFloorSign_01"], "wc_f": ["potted_plant_02"], "sh_m": ["wicker_basket_01"], "sh_f": ["wicker_basket_01"], "lau": ["wicker_basket_01", "multi_cleaner_5_litre"]}
PTS = {"wc_m": {"дверь": (-2.6, 0.1), "умывальник": (-1.95, -0.25), "кабинка": (1.5, -0.6)}, "wc_f": {"дверь": (-2.6, 0.1), "умывальник": (-1.7, -0.25), "кабинка": (1.5, -0.6)}, "sh_m": {"дверь": (-2.55, 0.0), "скамья": (-1.6, -0.45), "кабина 3": (2.3, -0.4)}, "lau": {"дверь": (-2.5, -0.05), "машины": (-0.9, 0.0), "глажка": (-2.0, -0.1), "стеллаж": (2.0, 0.0)}}; PTS["sh_f"] = PTS["sh_m"]
def setup(v):
    wo = WO if v == "lau" else WH_
    def build(ph, sg): L.SG = sg; L.SM = "signc"; L.FL = F; LAMPS.clear(); L.rnd = random.Random(7); S = rlib.scan_load(ph, SCANS[v]); R = Room(); shell(R, v); FN[v](R, S, random.Random(31)); R.done(); return R, Room(), list(LAMPS)
    def blockers():
        K = Room(); K.item("дверь и земля"); K.e("ground_", -40, 40, -0.4, 0.0, -30, 30, 0); K.wall("hpl_white", "z", X0 - 0.06, X0 - 0.03, DR[0], DR[1], F, DR[3]); K.wall("hpl_white", "z", X1 + 0.012, X1 + 0.07, -1.22, 1.22, F, 2.8, [wo])
        if v in ("wc_m", "wc_f"):
            n = 3 if v == "wc_m" else 4; [K.e(HP[v], X1 - (n - i) * 0.95 + 0.085, X1 - (n - i - 1) * 0.95 - 0.085, F + 0.17, F + 1.93, 0.0, 0.05, 0) for i in range(n)]
        if v in ("sh_m", "sh_f"): [K.e("frost", a, b, F + 0.11, F + 1.97, ZF - 0.003, ZF + 0.003, 0) for a, b in DOORS["sh"]]
        return K.done()
    m = 0.02; z0 = [("дверца", 0, 0, 0, 0)]
    return dict(build=build, blockers=blockers, PORTALS=[((X1 + 0.045, (wo[2] + wo[3]) / 2, 0.0), (-1, 0, 0), wo[1] - wo[0], wo[3] - wo[2])], inside=lambda p: bool(X0 - m < p[0] < X1 + m and F - 0.002 < p[1] < C + 0.002 and Z0 - m < p[2] < Z1 + m), zonev=lambda p: np.zeros(len(p), int), zone=lambda p: 0,
        ZONES=[dict(name="помещение", closed=True, box=[X0, F, Z0, X1, C, Z1])], AVG_MATS=("floor_kit",), COLBOX=("стул", "урна", "корзина", "тележка"), LEVELS=[("помещение", F, (X0, X1, Z0, Z1), PTS[v], [])], retouch=__import__("rm_canteen").retouch, LAMPS=LAMPS)
