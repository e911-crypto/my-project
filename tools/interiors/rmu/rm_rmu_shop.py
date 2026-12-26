"""Ремонтный цех РМУ (26×18×10 м): отделка, кран-балка, посты, верстаки, сварочный пост, маслораздача, компрессор, стеллаж выданных комплектов.
Оси — от центра цеха (140, 98), y = 0 — земля. Игровые места: стеллаж комплектов x −11,1…−2,9, z 7,9 (warehouse.gd rmu_pos), канистры масел на поддоне-уловителе у западной стены;
свободны проезд x −4,4…−1,6 от ворот до z 2, путь к стеллажу комплектов и подходы ко всем дверям служебного блока."""
import math, random, sys
import numpy as np
from rlib import *
import rlib, rm_lib as L, rmu_geo as g_, rm_abk as A
from rm_lib import helmet, jacket, ext, at, sign, sheet, tub, socket
from rm_office import *
from rm_abk_rooms import W_, E_, N_, S_
from rm_dispatch import pic, bin_
import rm_tools as T, rm_shop_parts as P
from rmu_geo import HT, HD, WV, WA, WAN, WB, ISS, EA, EB, FD, FF, DOOR, HB, HBY
PI = math.pi; F = 0.205; X0, X1, Z0, Z1 = -12.94, 12.94, -8.94, 8.94; TOP = 10.07; LAMPS = A.LAMPS; SM = "signar"
GX = (-9.0, -3.0, 3.0); GW, GH = 5.36, 8.35                                          # ворота: середины, ширина, высота проёма
PIT = (-9.05, -7.95, -6.9, 0.4)                                                    # канава: x0, x1, z0, z1
KIT = (-11.05, -7.0, -2.95); KZ = 7.9; KLV = (0.29, 1.09, 1.89)                       # стеллаж комплектов: рамы, ось, ярусы (под rmu_pos)
OILP = (-11.67, 2.5, 2.3, 2.4)                                                      # поддон канистр: середина x, z, размеры
SCANS = ["metal_tool_chest", "cardboard_box_01", "plastic_crate_02", "wooden_crate_01", "plastic_broom", "dustpan", "multi_cleaner_5_litre", "rubber_boots", "wall_clock", "steel_frame_shelves_02"]
CX = 1.35; CZ = -2.7                                                                # крюк кран-балки — над двигателем
def line(R, x0, x1, z0, z1, m="line_y"): R.e(m, x0, x1, F - 0.0005, F + 0.0012, z0, z1, 0)
def frame_(R, x0, x1, z0, z1, w=0.1, m="line_y"): line(R, x0, x1, z0, z0 + w, m); line(R, x0, x1, z1 - w, z1, m); line(R, x0, x0 + w, z0 + w, z1 - w, m); line(R, x1 - w, x1, z0 + w, z1 - w, m)
# ------------------------------------------------ коробка цеха
def shell(R, ghost=False):
    R.item("пол цеха", "arch"); R.e("floor_shop", X0, 6.75, F - 0.02, F, -9.0, 3.75, 0); R.e("floor_shop", X0, 4.55, F - 0.02, F, 3.75, Z1, 0)
    R.item("стены цеха", "arch"); H = 1.45; pl = "plinth_shop"; pn = "panel_in"; R.e(pl, X0, X0 + 0.10, F, H, Z0, Z1, 0.004); R.e(pn, X0 - 0.01, X0, H - 0.1, TOP, Z0, Z1, 0); R.e(pl, X0, 3.6, F, H, Z1 - 0.10, Z1, 0.004); R.e(pl, 3.6, 4.53, F, H, Z1 - 0.015, Z1, 0.004); R.e(pn, X0, X1, H - 0.1, TOP, Z1, Z1 + 0.01, 0); R.e(pn, X1, X1 + 0.01, HT, TOP, Z0, Z1, 0)
    R.e("galv", X0, X0 + 0.115, H, H + 0.012, Z0, Z1, 0.002); R.e("galv", X0, 3.6, H, H + 0.012, Z1 - 0.115, Z1, 0.002); zf = -8.845; [R.e(pn, a, b, H - 0.1, TOP, zf - 0.01, zf, 0) for a, b in ((X0, GX[0] - GW / 2), (GX[0] + GW / 2, GX[1] - GW / 2), (GX[1] + GW / 2, GX[2] - GW / 2))]; [R.e(pl, a, b, F, H, zf - 0.01, zf + 0.02, 0.004) for a, b in ((X0 + 0.1, GX[0] - GW / 2), (GX[0] + GW / 2, GX[1] - GW / 2), (GX[1] + GW / 2, GX[2] - GW / 2), (GX[2] + GW / 2, 6.72))]; [R.e(pn, x - GW / 2, x + GW / 2, GH, TOP, zf - 0.01, zf, 0) for x in GX]; R.e(pn, GX[2] + GW / 2, 6.0, H - 0.1, TOP, zf - 0.01, zf, 0); R.e(pn, 6.0, X1, HT, TOP, zf - 0.01, zf, 0); [R.e(pn, x + s * GW / 2 - 0.004, x + s * GW / 2 + 0.004, F, GH, -9.0, zf, 0) for x in GX for s in (-1, 1)]; [R.e(pn, x - GW / 2, x + GW / 2, GH - 0.004, GH + 0.004, -9.0, zf, 0) for x in GX]; R.e("line_y", X0 + 0.10, X0 + 0.1012, H - 0.22, H - 0.12, Z0, Z1, 0); R.e("line_y", X0, 3.6, H - 0.22, H - 0.12, Z1 - 0.1012, Z1 - 0.10, 0)
    R.item("кровля цеха", "arch"); R.e("deck", X0, X1, TOP, TOP + 0.02, Z0, Z1, 0)
    # стены служебного блока со стороны цеха
    R.item("стены служебного блока", "arch"); dz = lambda k: (*DOOR[k], F, F + HD); B = "panel_in"
    R.wall(B, "z", 4.546, 4.55, 3.746, Z1, F, HT - 0.16, [dz("A"), dz("G"), WA[0]]); R.wall(B, "x", 3.746, 3.75, 4.55, 6.75, F, HT - 0.16, [WAN[0]]); R.wall(B, "z", 6.746, 6.75, Z0 + 0.09, 3.746, F, HT - 0.16, [dz("B"), dz("C"), dz("D"), WB[0], ISS])
    R.e("panel_in", 4.53, X1, HT + 0.055, HT + 0.07, 3.73, Z1, 0); R.e("panel_in", 6.73, X1, HT + 0.055, HT + 0.07, Z0 + 0.09, 3.73, 0)
    if ghost: return
    R.item("обвязка служебного блока", "wall"); bl = "paint_blue2"
    for ax, c, a0, a1, gaps in (("z", 4.55, 3.73, Z1 - 0.016, (DOOR["A"], DOOR["G"])), ("x", 3.75, 4.532, 6.732, ()), ("z", 6.75, Z0 + 0.09, 3.732, (DOOR["B"], DOOR["C"], DOOR["D"]))):
        us = [a0] + sorted(x for q in gaps for x in q) + [a1]; W = lambda m, u0, u1, y0, y1, n0, n1, b=0.001: (R.e(m, u0, u1, y0, y1, n0, n1, b) if ax == "x" else R.e(m, n0, n1, y0, y1, u0, u1, b)); W(bl, a0, a1, HT - 0.165, HT + 0.075, c - 0.018, c - 0.0035)
        for a, b in zip(us[::2], us[1::2]): W("steel_dark", a, b, F, 0.33, c - 0.014, c - 0.003)
    ops_ = lambda k: (*DOOR[k], F, F + HD)
    for ax, c, o in [("z", 4.546, ops_(k)) for k in "AG"] + [("z", 6.746, ops_(k)) for k in "BCD"] + [("z", 4.546, WA[0]), ("x", 3.746, WAN[0]), ("z", 6.746, WB[0])]:      # обрамление проёмов
        u0, u1, v0, v1 = o; t = 0.05; W = lambda a, b, y0, y1: (R.e("alu_dark", a, b, y0, y1, c - 0.014, c, 0.002) if ax == "x" else R.e("alu_dark", c - 0.014, c, y0, y1, a, b, 0.002)); W(u0 - t, u0, v0, v1 + t); W(u1, u1 + t, v0, v1 + t); W(u0, u1, v1, v1 + t); W(u0 - t, u1 + t, v0 - t, v0) if v0 > 1 else None
def structure(R):
    m = "steel_frame"; R.item("колонны", "wall"); yt = 9.55
    for x in (-12.0, -6.0, 0.0, 6.0, 12.0):
        for z in (-8.5, 8.5):
            y0 = F if (x < 5 or (z < 0 and x < 7)) else HT + 0.071
            if z < 0 and x > 7: continue
            P.ibeam(R, m, (x, y0, z), (x, yt, z), 0.35, 0.3, 0.012, 0.02)
            if y0 == F: R.box("steel_dark", (0.40, 0.02, 0.36), (x, F + 0.01, z), b=0.003); [R.cyl("steel", (x + a * 0.176, F + 0.02, z + b * 0.10), (x + a * 0.176, F + 0.06, z + b * 0.10), 0.012, 8) for a in (-1, 1) for b in (-1, 1)]; R.box("line_y", (0.304, 0.9, 0.356), (x, F + 0.75, z), b=0.002) if False else None
            s = 1 if z < 0 else -1; R.box(m, (0.2, 0.22, 0.75), (x, 7.12, z + s * 0.52), b=0.003)      # консоль подкрановой балки
        P.ibeam(R, m, (x, 9.80, -8.72), (x, 9.80, 8.72), 0.5, 0.22, 0.012, 0.018)
    [P.ibeam(R, m, (X0, 9.80 + 0.17, z), (X1, 9.80 + 0.17, z), 0.16, 0.08, 0.006, 0.008) for z in ()]
    R.item("прогоны кровли", "wall"); [R.box(m, (X1 - X0, 0.03, 0.09), (0, TOP - 0.016, z), b=0.002) for z in np.arange(-8.2, 8.3, 1.365)]
    R.item("подкрановые балки", "wall"); [P.ibeam(R, "crane_y", (X0 + 0.02, 7.40, z), (X1 - 0.02, 7.40, z), 0.36, 0.2, 0.012, 0.018) for z in (-7.6, 7.6)]; [R.box("steel_dark", (X1 - X0 - 0.04, 0.04, 0.05), (0, 7.60, z), b=0.003) for z in (-7.6, 7.6)]
    R.item("связи каркаса", "wall"); [R.tube(m, [(-12.0, a, 8.72), (-6.0, b, 8.72)], 0.022, 10) for a, b in ((1.9, 7.0), (7.0, 1.9))]
    R.item("кран-балка", "wall", False); P.bridge_crane(R, CX, -7.6, 7.6, 7.62, CZ, 3.9); R.item("табличка кран-балки", "wall", False); [sign(R, "w_crane", (CX + s * 0.1702, 7.96, 3.4), s * PI / 2, None, t=0.0008) for s in (-1, 1)]
    for i, x in enumerate(GX):
        R.item("ворота %d" % (i + 1), "wall", False)
        with at(R, (x, F, Z0 + 0.0), 0.0): P.gate(R, GW, GH - F, 0)
def services(R, S, rnd):
    """Лотки, трубы, отопление, щитки на колоннах."""
    R.item("кабельные лотки", "ceil", False); P.tray_line(R, (X0 + 0.02, Z1 - 0.135), (X1 - 0.05, Z1 - 0.135), 5.3, 7, rnd=rnd, w=0.2); P.tray_line(R, (X0 + 0.135, Z0 + 0.6), (X0 + 0.135, Z1 - 0.25), 5.3, 6, rnd=rnd, w=0.2)
    for x in np.arange(-11.5, 12.5, 2.4): R.tube("galv", [(x, 5.27, Z1 - 0.20), (x, 5.05, Z1 - 0.004), (x, 5.27, Z1 - 0.004)], 0.008, 6)
    R.box("galv", (0.2, 0.004, 0.003), (0, 5.3, 0), b=0) if False else None
    R.item("вытяжной вентилятор", "wall", False); R.tube("galv", [(0.9, 4.506, Z1 - 0.13), (0.9, 4.72, Z1 - 0.13), (2.25, 4.72, Z1 - 0.13)], 0.08, 24, bend=0.12); R.box("paint_blue2", (0.62, 0.6, 0.5), (2.5, 4.72, Z1 - 0.29), b=0.03); [R.box(BK, (0.5, 0.006, 0.004), (2.5, 4.55 + i * 0.035, Z1 - 0.5415), b=0) for i in range(10)]; [R.box("steel", (0.05, 0.05, 0.56), (2.5 + s * 0.24, 4.394, Z1 - 0.28), b=0.003) for s in (-1, 1)]; [R.tube("steel", [(2.5 + s * 0.24, 4.37, Z1 - 0.5), (2.5 + s * 0.24, 4.0, Z1 - 0.012)], 0.014, 8) for s in (-1, 1)]; R.cyl("galv", (2.5, 4.72, Z1 - 0.05), (2.5, 4.72, Z1), 0.17, 28)
    R.item("воздухопровод сжатого воздуха", "wall", False); y = 3.35; R.tube("paint_blue2", [(X0 + 0.07, 1.9, 6.0), (X0 + 0.07, y, 6.0), (X0 + 0.07, y, -7.0)], 0.017, 14, bend=0.06); [R.box("steel", (0.07, 0.02, 0.03), (X0 + 0.035, y, z), b=0.001) for z in np.arange(-6.6, 5.9, 1.55)]
    for z in (-6.35, -3.75, 0.95): R.tube("paint_blue2", [(X0 + 0.07, y, z), (X0 + 0.07, 1.78, z)], 0.0125, 12); R.box("steel_pot", (0.05, 0.1, 0.05), (X0 + 0.07, 1.74, z), b=0.01); R.cyl("oil_glass", (X0 + 0.07, 1.6, z), (X0 + 0.07, 1.69, z), 0.024, 18); R.cyl("steel_pot", (X0 + 0.095, 1.75, z), (X0 + 0.112, 1.75, z), 0.022, 22); R.cyl("brass", (X0 + 0.07, 1.55, z), (X0 + 0.07, 1.6, z), 0.01, 12); R.box("plastic_red", (0.014, 0.012, 0.06), (X0 + 0.1, 1.83, z), b=0.003)
    for i, (p, a) in enumerate((((-9.0, 6.3, Z1), PI), ((-3.0, 6.3, Z1), PI), ((X0, 6.1, -3.0), PI / 2))): R.item("отопительный агрегат %d" % (i + 1), "wall", False, at=p, ry=a); P.heater(R)
    R.item("регистр отопления", "wall", at=(-7.0, F, Z1 - 0.10), ry=PI); P.register(R, 7.6); R.item("регистр отопления 2", "wall", at=(X0 + 0.10, F, -8.33 + 0.0), ry=PI / 2) if False else None
    for i, (x, zc, ry) in enumerate(((0.0, 8.5 - 0.175, PI), (0.0, -8.5 + 0.175, 0.0))):         # щитки и розетки 380 В на колоннах
        R.item("щиток на колонне %d" % (i + 1), "wall", at=(x, F, zc), ry=ry); R.box("powder_grey", (0.28, 0.55, 0.16), (0, 1.75, 0.082), b=0.006); R.box("powder_grey", (0.25, 0.52, 0.01), (0, 1.75, 0.166), b=0.003); sign(R, "volt", (0, 1.83, 0.1712), 0, None, t=0.0006, w=0.12); [(R.box(m, (0.08, 0.12, 0.08), (-0.095 + j * 0.095, 1.32, 0.04), b=0.008), R.cyl(m, (-0.095 + j * 0.095, 1.31, 0.08), (-0.095 + j * 0.095, 1.29, 0.115), 0.032, 20)) for j, m in enumerate(("plastic_red", "plastic_red", "plastic_blue"))]; R.tube("rubber", [(0.0, 2.02, 0.06), (0.0, 6.6, 0.025)], 0.014, 10, bend=0.05)
    R.item("часы цеха", "wall", False, at=(X0, 3.9, -4.6), ry=PI / 2); R.scan(S, "wall_clock", (0, 0, 0.0005), 0, 1.7)
def pit(R):
    """Осмотровая канава закрыта щитами из рифлёного листа, край — полосатый."""
    x0, x1, z0, z1 = PIT; R.item("канава: щиты", "furn", False); n = 9
    for i in range(n): a = z0 + (z1 - z0) * i / n + 0.004; b = z0 + (z1 - z0) * (i + 1) / n - 0.004; R.e("checker", x0 + 0.004, x1 - 0.004, F - 0.001, F + 0.008, a, b, 0.002); [R.cyl(BK, ((x0 + x1) / 2 + s * 0.35, F + 0.0078, (a + b) / 2), ((x0 + x1) / 2 + s * 0.35, F + 0.0086, (a + b) / 2), 0.02, 18) for s in (-1, 1)]
    R.item("канава: обвязка", "furn", False); w = 0.09; [R.e("steel_dark", a, b, F - 0.001, F + 0.009, c, d, 0.002) for a, b, c, d in ((x0 - 0.05, x0, z0 - 0.05, z1 + 0.05), (x1, x1 + 0.05, z0 - 0.05, z1 + 0.05), (x0, x1, z0 - 0.05, z0), (x0, x1, z1, z1 + 0.05))]; line(R, x0 - 0.05 - w, x0 - 0.05, z0 - 0.05 - w, z1 + 0.05 + w); line(R, x1 + 0.05, x1 + 0.05 + w, z0 - 0.05 - w, z1 + 0.05 + w); line(R, x0 - 0.05, x1 + 0.05, z0 - 0.05 - w, z0 - 0.05); line(R, x0 - 0.05, x1 + 0.05, z1 + 0.05, z1 + 0.05 + w)
    k = int((z1 - z0 + 0.28) / 0.3)
    for i in range(k): z = z0 - 0.05 - w + 0.1 + i * 0.3; [R.e("line_b", a, a + w, F + 0.0011, F + 0.0016, z, z + 0.13, 0) for a in (x0 - 0.05 - w, x1 + 0.05)]
def marks(R):
    R.item("разметка цеха", "furn", False); w = 0.1
    [line(R, x, x + w, -8.8, 2.0) for x in (-4.5, -1.6)]; frame_(R, -11.2, -5.7, -7.9, 1.25) if False else None; line(R, -10.9, -5.55, 1.15, 1.25); line(R, -10.9, -10.8, -8.0, 1.15); line(R, -5.65, -5.55, -8.0, 1.15)
    frame_(R, -0.95, 4.75, -8.0, 1.25); line(R, 5.25, 5.35, -8.8, 2.3); line(R, 0.0, 5.25, 2.2, 2.3) if False else None
    for i in range(8): z = -8.4 + i * 1.3; R.e("line_y", -3.05, -2.95, F - 0.0005, F + 0.0012, z, z + 0.6, 0) if z < 1.2 else None
    for i, x in enumerate((-8.5, 1.9)):
        u = L.SG["w_post%d" % (1 if i == 0 else 3)]
    R.item("таблички постов", "wall", False); [(R.cyl("steel", (x + s * 0.36, 6.05, -7.6), (x + s * 0.36, 7.221, -7.6), 0.003, 6), ) for x in (-8.5, 1.9) for s in (-1, 1)]; [sign(R, "w_post%d" % n, (x, 5.95, -7.6), 0, "alu", t=0.008) for n, x in ((1, -8.5), (2, 1.9))]
# ------------------------------------------------ западная стена
def west(R, S, rnd):
    q = lambda z, d=0.0: Fr(X0 + 0.10 + d, F, z, W_)
    R.item("пожарный щит", "wall", at=(X0 + 0.10, F, -8.05), ry=W_); 
    with at(R, (0, 0, 0)): P.fire_shield(R)
    for i, z in enumerate((-5.95, -3.35)):
        w = 2.4; f = q(z, 0.37); item(R, "верстак %d" % (i + 1), f); P.workbench(R, w, 0.7); g = Fr(X0, F, z, W_); item(R, "щит инструмента %d" % (i + 1), g.f(0, 2.05, 0), kind="wall"); T.pegboard(R, 2.3, 1.1)
        if i == 0:
            for j, n in enumerate((55, 50, 46, 41, 36, 32, 30, 27, 24, 22, 19, 17)):
                with T.hang(R, -1.05 + j * 0.082, 0.26 if n < 45 else 0.2): T.wrench(R, n)
            for j in range(4):
                with T.hang(R, 0.1 + j * 0.13, 0.27): T.hammer(R, (1.05, 0.95, 0.85, 0.7)[j], j % 2 == 0)
            for j in range(3):
                with T.hang(R, 0.72 + j * 0.11, 0.16 - 0.04 * j): T.torque(R, (0.72, 0.6, 0.5)[j])
            for j in range(7): xx = -1.0 + j * 0.055; R.cyl(("plastic_red", "plastic_yellow")[j % 2], (xx, -0.22, 0.045), (xx, -0.33, 0.045), 0.0135, 14); R.cyl("chrome", (xx, -0.33, 0.045), (xx, -0.49, 0.045), 0.0035, 10)
            for j in range(4): xx = -0.4 + j * 0.15; [R.tube("plastic_red" if j % 2 else "plastic_blue", [(xx + s * 0.022, -0.5, 0.04), (xx + s * 0.03, -0.38, 0.04), (xx, -0.29, 0.04)], 0.0085, 10, bend=0.03) for s in (-1, 1)]; R.box("steel_dark", (0.03, 0.08, 0.012), (xx, -0.25, 0.04), b=0.004)
            for j in range(3):
                with at(R, (0.32 + j * 0.27, -0.42, 0.06), rot(0, 0, 0)): T.sockets(R, 5, 0.022 + j * 0.006, 0.004, "steel_dark" if j == 1 else "chrome"); R.box("powder_black", (0.25, 0.006, 0.07), (0, -0.003, 0), b=0.001)
        else:                                                                     # рукава РВД: бухты и заготовки на крюках
            for j in range(6):
                xx = -0.98 + j * 0.39; R.tube("steel", [(xx, 0.42, 0.024), (xx, 0.42, 0.16), (xx, 0.46, 0.17)], 0.009, 8, bend=0.02); d = (0.034, 0.03, 0.026, 0.038, 0.022, 0.03)[j]; hh = (0.92, 0.8, 0.7, 0.88, 0.62, 0.78)[j]
                for k in range(3): zz = 0.055 + k * (d + 0.004); R.tube("rubber", [(xx - 0.075, 0.42 - hh, zz), (xx - 0.085, 0.36, zz), (xx, 0.448, zz), (xx + 0.085, 0.36, zz), (xx + 0.075, 0.42 - hh * 0.94, zz)], d / 2, 12, bend=0.08); [(R.cyl("steel", (xx + s * 0.075 * 1, 0.42 - hh * k_, zz), (xx + s * 0.075, 0.42 - hh * k_ - 0.045, zz), d * 0.64, 14), R.cyl("steel", (xx + s * 0.075, 0.42 - hh * k_ - 0.045, zz), (xx + s * 0.075, 0.42 - hh * k_ - 0.07, zz), d * 0.76, 6)) for s, k_ in ((-1, 1.0), (1, 0.94))]
            sign(R, "w_hose", (0, 0.72, 0.0), 0, "alu")
        item(R, "светильник верстака", g.f(0, 2.85, 0), kind="wall", col=False); [R.box("steel", (0.02, 0.02, 0.42), (s * 0.5, 0.05, 0.21), b=0.001) for s in (-1, 1)]; R.box("powder_white", (1.24, 0.05, 0.11), (0, 0.045, 0.4), b=0.01); R.e("lamp", -0.6, 0.6, 0.012, 0.0205, 0.355, 0.445, 0.002); LAMPS.append(tuple(g.p(0, 2.82, 0.4)))
    f = q(-5.95, 0.37); y = 0.88; item(R, "тиски большие", f, 0.75, y, 0.17); T.vise(R, 1.35); item(R, "гайковёрт на верстаке", f, -0.75, y, -0.05, 0.5); T.impact(R, 1.1, "paint_orange"); item(R, "УШМ на верстаке", f, -0.2, y, 0.05, -0.2); T.grinder(R, "paint_blue2")
    item(R, "ветошь", f, 0.25, y, -0.12, 0.4, col=False); R.lathe("rag", [(0, 0), (0.12, 0), (0.13, 0.02), (0.08, 0.06), (0.03, 0.075), (0, 0.07)], seg=9, sharp=80); item(R, "ящик инструмента", f, -1.0 + 0.62, y, -0.16, 0.0) if False else None
    f = q(-3.35, 0.37); item(R, "станок обжима РВД", f, -0.55, y, 0.0); R.box("paint_blue2", (0.5, 0.12, 0.42), (0, 0.06, 0), b=0.01); R.lathe("paint_blue2", [(0.075, -0.13), (0.2, -0.13), (0.21, -0.11), (0.21, 0.11), (0.2, 0.13), (0.075, 0.13), (0.075, -0.13)], (0, 0.33, 0), 44, (PI / 2, 0, 0)); [R.box("steel", (0.03, 0.055, 0.12), (math.cos(a) * 0.055, 0.33 + math.sin(a) * 0.055, 0.03), (0, 0, a + PI / 2), 0.004) for a in np.linspace(0, 2 * PI, 9)[:-1]]; R.box("plastic_grey", (0.12, 0.2, 0.1), (0.31, 0.22, 0.12), b=0.01); [R.cyl(m, (0.31, 0.28 - j * 0.05, 0.17), (0.31, 0.28 - j * 0.05, 0.182), 0.014, 16) for j, m in enumerate(("plastic_green", "plastic_red"))]
    item(R, "фитинги", f, 0.1, y, -0.14, col=False); T.bin_row(R, 0.75, 6, ("plastic_blue", "plastic_red", "plastic_yellow"), rnd=rnd); item(R, "рукав в работе", f, 0.34, y, 0.16, 0.12, col=False); T.hose_piece(R, 0.46, 0.034); item(R, "отрезной станок", f, 0.82, y, 0.0); R.box("paint_dark", (0.3, 0.05, 0.34), (0, 0.025, 0), b=0.004); R.cyl("steel", (0.02, 0.2, 0), (0.03, 0.2, 0), 0.125, 40); R.box("paint_orange", (0.06, 0.16, 0.27), (0.03, 0.25, -0.02), b=0.03); R.cyl("paint_dark", (0.05, 0.2, 0), (0.2, 0.2, 0), 0.06, 26); R.cyl(BK, (0.03, 0.3, 0.1), (0.03, 0.42, 0.22), 0.016, 14)
    f = q(-1.52, 0.27); item(R, "шкаф инструментальный", f); P.cabinet(R, 1.0, 1.95, 0.5, "paint_blue2"); f = q(-0.35, 0.36); item(R, "ванна для мойки деталей", f); P.washer(R); R.item("табличка мойки", "wall", False); sign(R, "w_wash", (X0, 2.75, -0.35), W_, "alu", w=0.8)
    f = q(0.72, 0.28); item(R, "бак для ветоши", f); P.waste_bin(R, "paint_green2", "w_waste"); R.item("плакат СИЗ", "wall", False); sign(R, "siz", (X0, 2.35, -1.52 + 0.0), W_, "alu", w=0.5) if False else None
    # масла: поддон под канистры (их ставит игра), бочки с насосами, катушки раздачи
    x, z, w, d = OILP; R.item("поддон-уловитель канистр", at=(x, F, z)); P.spill_pallet(R, w, d); R.item("поддон-уловитель бочек", at=(X0 + 0.10 + 0.72, F, 4.55)); P.spill_pallet(R, 1.4, 1.4)
    for i, (dx, dz, m, k) in enumerate(((-0.33, -0.33, "crane_y", "l_oil"), (0.33, -0.33, "paint_blue2", "l_tr"), (-0.33, 0.33, "paint_blue2", "l_hy"), (0.33, 0.33, "paint_green2", "l_af"))):
        R.item("бочка с насосом %d" % (i + 1), at=(X0 + 0.82 + dx, F + 0.15, 4.55 + dz), ry=0.0)
        with at(R, (0, 0, 0), W_ + rnd.uniform(-.25, .25)): T.drum(R, m, k)
        P.drum_pump(R)
    for i, z in enumerate((1.75, 2.45, 3.15, 3.85)):
        R.item("катушка раздачи %d" % (i + 1), "wall", at=(X0, F + 3.0 - 0.0, z + 0.3), ry=W_)
        P.reel(R, ("crane_y", "paint_blue2", "paint_blue2", "paint_green2")[i], drop=1.0)
        with at(R, (0, -1.06, 0.36)): P.oil_gun(R)
    R.item("табличка масел", "wall", False); sign(R, "w_oil", (X0, 3.95, 3.1), W_, "alu"); R.item("трубы маслораздачи", "wall", False); [R.tube("steel", [(X0 + 0.0115, 3.52 + i * 0.035, 1.9 + i * 0.7), (X0 + 0.0115, 3.52 + i * 0.035, 4.2 + i * 0.12), (X0 + 0.0115, 1.62, 4.2 + i * 0.12), (X0 + 0.3 + 0.0, 1.55, 4.2 + i * 0.12)], 0.0095, 8, bend=0.05) for i in range(4)]
    # компрессор
    f = Fr(X0 + 0.10 + 0.55, F, 6.6, W_); item(R, "компрессор", f); P.compressor(R); R.item("табличка компрессора", "wall", False); sign(R, "w_comp", (X0, 2.75, 6.6), W_, "alu"); R.item("рукав компрессора", "wall", False); R.tube("rubber", [(X0 + 0.65, F + 1.05, 6.6 - 0.62), (X0 + 0.55, F + 1.45, 5.95), (X0 + 0.2, 1.88, 5.98), (X0 + 0.07, 1.9, 6.0)], 0.014, 10, bend=0.15)
    R.item("огнетушители цеха", "furn", False) if False else None; L.FL = F; ext(R, X0 + 0.22, 1.2 + 0.0, W_, "огнетушитель у маслораздачи") if False else None; ext(R, X0 + 0.24, 5.45, W_, "огнетушитель у маслораздачи")
def north(R, S, rnd):
    """Стеллаж выданных комплектов (наполняет игра), пресс, сварочный пост."""
    R.item("стеллаж комплектов", at=(0, F, KZ), ry=PI); P.prack(R, tuple(sorted(-x for x in KIT)), 0.84, 2.35, tuple(y - F for y in KLV), bh=0.055); R.item("стеллаж комплектов: сетка", "wall", False); [R.cyl("galv", (x, F + 0.1, KZ + 0.425), (x, F + 2.3, KZ + 0.425), 0.0018, 5) for x in np.arange(KIT[0] + 0.1, KIT[2], 0.1)]; [R.cyl("galv", (KIT[0], y, KZ + 0.4275), (KIT[2], y, KZ + 0.4275), 0.0018, 5) for y in np.arange(F + 0.15, F + 2.3, 0.1)]
    R.item("табличка стеллажа", "wall", False); sign(R, "w_rack", (-7.0, F + 2.62, KZ - 0.4245), PI, "alu"); R.box("steel", (0.05, 0.62, 0.008), (-7.0, F + 2.5, KZ - 0.42), b=0.001); R.item("табличка нагрузки", "wall", False); [sign(R, "w_load", (x, KLV[2] - 0.065, KZ - 0.4145), PI, None, t=0.0008, w=0.2) for x in (-9.0, -5.0)]
    # верх стеллажа: длинномер и короба
    R.item("короба на верху стеллажа", col=False, at=(0, 0, 0)) if False else None
    f = Fr(-2.05, F, 8.35, PI); item(R, "пресс гидравлический", f); P.hpress(R)
    # сварочный пост x −0,95…3,3; z 5,7…8,84
    x0, x1, z0 = -0.95, 3.25, 5.75; R.item("стойки штор сварочного поста", "wall"); [R.cyl("steel_frame", (x, F, z), (x, F + 2.3, z), 0.024, 16) for x, z in ((x0, z0), (x0, 8.75), (1.35, z0))]; [R.cyl("steel_dark", (x, F, z), (x, F + 0.01, z), 0.09, 24) for x, z in ((x0, z0), (x0, 8.75), (1.35, z0))]; R.cyl("steel_frame", (x0, F + 2.26, z0), (x0, F + 2.26, 8.75), 0.02, 14); R.cyl("steel_frame", (x0, F + 2.26, z0), (x1, F + 2.26, z0), 0.02, 14); R.cyl("steel_frame", (x1, F + 2.26, z0), (x1, F + 2.26, Z1), 0.02, 14)
    R.item("штора сварочного поста, бок", "wall", at=(x0, F, 8.68), ry=W_); P.curtain(R, 2.85, 2.22, pipe=False); R.item("штора сварочного поста, перед", "wall", at=(x0 + 0.08, F, z0)); P.curtain(R, 2.1, 2.22, pipe=False)
    f = Fr(0.72, F, 8.02, PI); item(R, "стол сварщика", f); w, d, h = 1.7, 0.9, 0.86; R.box("steel_dark", (w, 0.025, d), (0, h - 0.0125, 0), b=0.003); [R.box("steel_dark", (0.07, h - 0.025, 0.07), (a * (w / 2 - 0.06), (h - 0.025) / 2, b * (d / 2 - 0.06)), b=0.003) for a in (-1, 1) for b in (-1, 1)]; R.box("steel_dark", (w - 0.1, 0.02, d - 0.1), (0, 0.22, 0), b=0.002); [R.box("firebrick", (0.25, 0.065, 0.12), (-0.6 + i * 0.26, h + 0.0325, -0.32), b=0.004) for i in range(3)]
    item(R, "деталь на столе", f, 0.25, h, 0.05, 0.3); R.box("rust", (0.32, 0.016, 0.24), (0, 0.008, 0), b=0.001); R.box("rust", (0.32, 0.18, 0.014), (0, 0.106, 0), b=0.001); [R.box("rust", (0.012, 0.12, 0.1), (s * 0.1, 0.076, 0.055), b=0.001) for s in (-1, 1)]; R.tube("steel", [(-0.15, 0.018, 0.008), (0.15, 0.018, 0.008)], 0.004, 8); item(R, "струбцина", f, -0.3, h - 0.006, 0.15, 0.7, col=False); R.box("steel_dark", (0.3, 0.012, 0.024), (0, 0.012, 0), b=0.002); [R.box("steel_dark", (0.02, 0.012, 0.1), (q, 0.012, 0.05), b=0.002) for q in (-0.14, 0.05)]; R.cyl("steel", (0.05, 0.012, 0.09), (0.15, 0.012, 0.09), 0.006, 10)
    item(R, "тиски сварщика", f, -0.68, h, 0.22, 0.0); T.vise(R, 0.9, "steel_dark"); item(R, "маска сварщика", f, 0.66, h, -0.1, -0.5, col=False); R.lathe("powder_black", [(0, 0.24), (0.06, 0.235), (0.11, 0.2), (0.13, 0.12), (0.12, 0.03), (0.10, 0.0), (0.095, 0.0), (0.115, 0.03), (0.125, 0.12), (0.105, 0.195), (0, 0.232)], seg=32); R.box("glass_dark", (0.1, 0.06, 0.006), (0, 0.13, 0.128), b=0.002)
    f = Fr(2.25, F, 8.1, PI); item(R, "сварочный полуавтомат", f); P.welder(R); R.item("рукав горелки", "wall", False); R.tube("rubber", [(2.25, F + 0.86, 7.78), (2.2, F + 0.75, 7.4), (1.7, F + 0.02, 7.2), (1.2, F + 0.02, 7.15), (0.95, F + 0.55, 7.40), (0.93, F + 0.96, 7.53), (0.86, F + 0.876, 7.70), (0.75, F + 0.876, 7.78)], 0.014, 12, bend=0.2); R.cyl("copper", (0.75, F + 0.876, 7.78), (0.62, F + 0.876, 7.83), 0.012, 14); R.tube("rubber", [(2.12, F + 0.52, 7.66), (2.1, F + 0.3, 7.5), (1.9, F + 0.016, 7.45), (1.62, F + 0.016, 7.4), (1.56, F + 0.6, 7.52), (1.55, F + 0.8, 7.56)], 0.011, 10, bend=0.12)
    R.item("баллоны в клети", at=(2.95, F, 8.55), ry=PI); [R.box("crane_y", (0.03, 1.55, 0.03), (x, 0.79, z), b=0.002) for x in (-0.33, 0.33) for z in (-0.16, 0.19)]; [R.box("crane_y", (0.66, 0.03, 0.03), (0, y, z), b=0.002) for y in (0.5, 1.1, 1.55) for z in (-0.16, 0.19)]; R.box("crane_y", (0.66, 0.02, 0.38), (0, 0.02, 0.015), b=0.002)
    for i, (x, m, m2, c) in enumerate(((-0.165, "paint_blue2", None, False), (0.165, "powder_grey", "paint_green2", False))): R.item("баллон %d" % (i + 1), at=(2.95 - x, F + 0.03, 8.55), ry=PI); P.bottle(R, m, cap=c, m2=m2)
    R.item("вытяжка сварочного поста", "wall", False, at=(0.9, F, Z1), ry=PI); P.fume_arm(R, 3.4); R.item("табличка сварочного поста", "wall", False); [R.box("steel", (0.03, 0.42, 0.005), (1.1 + q, F + 2.46, z0 - 0.0225), b=0.001) for q in (-0.45, 0.45)]; sign(R, "w_weld", (1.1, F + 2.56, z0 - 0.026), PI, "alu", w=1.3); L.FL = F; ext(R, -1.25, 5.62 + 0.0, PI, "огнетушитель сварочного поста 1"); R.item("ящик электродов", at=(2.2, F, 6.6), ry=-0.2) if False else None
    R.item("светильник сварочного поста", "wall", False); R.box("powder_white", (1.24, 0.05, 0.11), (0.72, F + 2.95, Z1 - 0.3), b=0.01); [R.box("steel", (0.02, 0.02, 0.3), (0.72 + s * 0.45, F + 2.985, Z1 - 0.15), b=0.001) for s in (-1, 1)]; R.e("lamp", 0.12, 1.32, F + 2.917, F + 2.9255, Z1 - 0.345, Z1 - 0.255, 0.002); LAMPS.append((0.72, F + 2.85, Z1 - 0.3))
def posts(R, S, rnd):
    """Пост 1 — канава; пост 2 — агрегатный ремонт под кран-балкой."""
    pit(R); R.item("двигатель на стенде", at=(CX, F, CZ), ry=0.0); P.engine(R); R.item("поддон под двигателем", "furn", False, at=(CX, F, CZ)); tub(R, "galv", -0.75, 0.75, 0.0, 0.07, -0.36, 0.36, 0.003); R.e("oilpool", -0.4, 0.45, 0.004, 0.006, -0.25, 0.22, 0)
    R.item("тележка инструментальная 1", at=(-0.35, F, -0.85), ry=W_ + 0.15); P.trolley(R, "paint_red", rnd); R.item("тележка инструментальная 2", at=(3.05, F, -0.6), ry=PI - 0.2); P.trolley(R, "paint_blue2", rnd); R.item("лестница-помост", at=(2.1, F, -4.55), ry=PI + 0.0) if False else None
    R.item("помост у двигателя", at=(1.5, F, -4.35), ry=PI); P.step_platform(R, 0.75)
    R.item("гидроцилиндр подъёма кузова", at=(3.35, F, -6.95), ry=0.0); P.big_cyl(R, 2.0, 0.15); R.item("поддон с подвеской", at=(0.55, F, -6.95), ry=0.04); P.pallet(R, 1.6, 0.9); R.item("цилиндр передней подвески", at=(0.55, F + 0.144, -6.95), ry=0.04); P.big_cyl(R, 1.1, 0.13, "crane_y", 1)
    R.item("стеллаж деталей двигателя", at=(4.25, F, -4.0), ry=E_); T.rack(R, 1.8, 1.7, 0.5, (0.18, 0.72, 1.26), n=2)
    for i, y in enumerate((0.18, 0.72, 1.26)):
        R.item("детали двигателя, полка %d" % (i + 1), col=False, at=(4.25, F + y, -4.0), ry=E_)
        if i == 0:
            for j in range(3):
                with at(R, (-0.6 + j * 0.6, 0, 0), 0.1 * j): R.box("cast", (0.27, 0.13, 0.33), (0, 0.065, 0), b=0.008); R.box("eng", (0.236, 0.115, 0.225), (0, 0.187, 0), b=0.028)
        elif i == 1:
            for j in range(6):
                with at(R, (-0.75 + j * 0.29, 0, (j % 2) * 0.12 - 0.06), j * 0.7): T.piston(R)
        else:
            for j in range(6):
                with at(R, (-0.62 + (j % 2) * 0.32, 0, -0.16 + (j // 2) * 0.08), 0.0): T.injector(R)
            with at(R, (0.18, 0, 0), 0.4): T.turbo(R, 0.9)
            with at(R, (0.66, 0, 0.0), 0.1): T.kbox(R, 0.3, 0.22, 0.34, rnd)
    # пост 1: домкрат, подставки, упоры, лежак
    R.item("домкрат подкатной", at=(-6.45, F, -1.0), ry=0.25); P.floor_jack(R)
    for i, (x, z) in enumerate(((-6.2, -5.4), (-6.2, -4.9), (-6.65, -5.15), (-6.6, -4.6))): R.item("подставка страховочная %d" % (i + 1), at=(x, F, z), ry=0.3 * i); P.jack_stand(R, 0.55 if i % 2 else 0.62)
    for i, (x, z) in enumerate(((-6.25, -3.3), (-6.3, -2.85))): R.item("упор противооткатный %d" % (i + 1), at=(x, F, z), ry=0.1 - 0.3 * i); R.add("crane_y", *wedge(0.22, 0.2, 0.36)); R.tube("steel", [(0.0, 0.12, 0.05), (0, 0.24, 0.02), (0, 0.2, -0.1)], 0.007, 8, bend=0.03)
    R.item("лежак слесаря", at=(-10.35, F, -6.6), ry=0.06); R.box("plastic_red", (0.44, 0.03, 1.05), (0, 0.085, 0), b=0.012); R.box("leather_dark", (0.36, 0.045, 0.24), (0, 0.12, -0.38), (0.15, 0, 0), 0.015); [R.cyl("rubber", (a * 0.19 - 0.012, 0.035, b * 0.42), (a * 0.19 + 0.012, 0.035, b * 0.42), 0.035, 18) for a in (-1, 1) for b in (-1, 1)]
    R.item("тележка гидравлическая", at=(-2.45, F, 5.6), ry=PI + 0.12); P.pallet_truck(R); R.item("переносной прожектор", at=(3.3, F, -1.55), ry=2.6) if False else None
    R.item("ящик металлолома", at=(5.0 - 0.75, F, 0.6)); tub(R, "paint_dark", -0.4, 0.4, 0.05, 0.6, -0.4, 0.4, 0.006); [R.box("steel_dark", (0.08, 0.05, 0.8), (s * 0.3, 0.025, 0), b=0.002) for s in (-1, 1)]
    for i in range(16):
        with at(R, (rnd.uniform(-.25, .25), 0.35 + rnd.uniform(0, .15), rnd.uniform(-.25, .25)), rot(rnd.uniform(-1, 1), rnd.uniform(0, 3), rnd.uniform(-1, 1))): (T.gear(R, rnd.uniform(.05, .1), .03, 18, "rust") if i % 4 == 0 else R.cyl(rnd.choice(("rust", "steel_dark")), (-0.18, 0, 0), (0.18, 0, 0), rnd.uniform(.01, .03), 14) if i % 4 == 1 else R.box("rust", (0.3, 0.01, 0.12), (0, 0, 0), b=0.001) if i % 4 == 2 else R.tube("rubber", [(-0.2, 0, 0), (0, 0.05, 0.05), (0.2, 0, 0)], 0.014, 10, bend=0.08))
    f = Fr(6.72, F, -7.3, E_); R.item("метла и совок цеха", col=False, at=(6.4, F, -8.2), ry=0.3) if False else None
def wedge(w, h, d):
    """Клин: высокая сторона −z."""
    a, b = w / 2, d / 2; V8 = [((-a, 0, -b), (-a, h, -b), (a, h, -b), (a, 0, -b)), ((-a, 0, b), (a, 0, b), (a, h, -b), (-a, h, -b)), ((-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b))]; Pp, Nn, Ff = [], [], []
    for q in V8: n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); i = len(Pp); Pp += list(q); Nn += [n] * 4; Ff += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    for s in (-1, 1): t = [(s * a, 0, -b), (s * a, 0, b), (s * a, h, -b)]; t = t if s > 0 else t[::-1]; n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); (t.reverse(), None) if n[0] * s < 0 else None; i = len(Pp); Pp += t; Nn += [(s, 0, 0)] * 3; Ff += [(i, i + 1, i + 2)]
    Pp, Nn, Ff = np.array(Pp, float), np.array(Nn, float), np.array(Ff); g = np.cross(Pp[Ff[:, 1]] - Pp[Ff[:, 0]], Pp[Ff[:, 2]] - Pp[Ff[:, 0]]); bad = np.einsum('ij,ij->i', g, Nn[Ff[:, 0]]) < 0; Ff[bad] = Ff[bad][:, ::-1]; c = Pp.mean(0); fl = np.einsum('ij,ij->i', Pp[Ff].mean(1) - np.array([0, h * 0.35, -d * 0.1]), Nn[Ff[:, 0]]) < 0
    for k in np.where(fl)[0]: Ff[k] = Ff[k][::-1]; Nn[Ff[k]] *= -1
    return Pp, Nn, Ff
def block_side(R, S, rnd):
    """Служебный блок со стороны цеха: таблички, доска объявлений, скамья у окна выдачи, плакаты."""
    R.item("таблички дверей", "wall", False); [sign(R, k, (x, F + 1.62, z), E_, "alu") for k, x, z in (("p_mm", 4.546, 5.05 + 0.29), ("p_el", 4.546, 8.08 - 0.27), ("p_eng", 6.746, 3.45 - 1.2), ("p_tool", 6.746, -1.45 + 0.28 - 0.0), ("p_eat", 6.746, -5.35 - 0.28))] if False else None
    for k, x, z in (("p_mm", 4.546, 5.275), ("p_el", 4.546, 7.80), ("p_eng", 6.746, 2.30), ("p_tool", 6.746, -1.16), ("p_eat", 6.746, -5.64)): sign(R, k, (x, F + 1.62 if k not in ("p_eng",) else F + 2.24, z if k != "p_eng" else 3.0), E_, "alu", w=0.32) if k in ("p_mm", "p_el", "p_tool", "p_eat", "p_eng") else None
    R.item("плакаты у блока", "wall", False); sign(R, "loto", (6.746, F + 1.6, -7.05), E_, "alu"); sign(R, "siz", (6.746, F + 1.6, -6.4), E_, "alu"); sign(R, "torque", (6.746, F + 1.6, -7.75), E_, "alu"); sign(R, "exit", (6.746, F + 2.38, -8.2), E_, None) if False else None
    R.item("табличка кран-балка", "wall", False); sign(R, "w_head", (6.746, F + 2.42, -7.05), E_, "alu", w=1.0)
    f = Fr(6.735, F, -7.05, E_); item(R, "скамья слесарей", f.f(0, 0, 0.24)); R.box("oak_x", (1.7, 0.035, 0.36), (0, 0.44, 0), b=0.005); [R.tube("powder_black", [(s * 0.7, 0, -0.15), (s * 0.7, 0.42, -0.15), (s * 0.7, 0.42, 0.15), (s * 0.7, 0, 0.15)], 0.014, 10, bend=0.03) for s in (-1, 1)]; item(R, "каска на скамье", f.f(0.55, 0.4575, 0.24), col=False); helmet(R, 0, 0, 0, "plastic_orange", 0.6); L.FL = F; ext(R, 6.62, -8.35, E_, "огнетушитель у ворот")
    f = Fr(6.746, F, -0.95 + 0.0, E_)
def build(ph, sg):
    L.SG = sg; L.SM = SM; L.rnd = random.Random(5); LAMPS.clear(); S = scan_load(ph, sorted(set(SCANS))); rnd = random.Random(12); R = Room(); L.FL = F
    shell(R); structure(R); [P.highbay(R, x, HBY, z, TOP - 0.001, LAMPS, rec=None if x > 9 else (5.6, 6.6, 1.5)) for x, z in HB]; services(R, S, rnd); marks(R); west(R, S, rnd); north(R, S, rnd); posts(R, S, rnd); block_side(R, S, rnd); R.done(); return R, Room(), list(LAMPS)
def blockers():
    """Стены, кровля и пол снаружи, перегородки и двери блока, светящиеся потолки кабинетов, земля перед воротами."""
    import rm_rmu_off as O
    K = Room(); K.item("цех снаружи"); K.e("concrete_int", -13, 13, 0.0, 0.18, -9, 9, 0); K.e("powder_grey", -13.1, 13.1, TOP + 0.03, 10.3, -9.1, 9.1, 0); K.e("powder_grey", -13.1, X0 - 0.02, 0, 10.1, -9.1, 9.1, 0); K.e("powder_grey", -13.1, 13.1, 0, 10.1, Z1 + 0.02, 9.1, 0); K.wall("powder_grey", "z", X1 + 0.02, 13.1, -9.1, 9.1, 0, 10.1, [EA[0], EB[0]]); K.e("powder_grey", -13.1, 13.1, 8.63, 10.1, -9.1, Z0 - 0.02, 0); K.wall("powder_grey", "x", -9.06, -8.86, 5.86, 13.1, 0, 8.63, [FD[0], FF[0]]); K.e("ground_", -45, 45, -0.4, -0.001, -45, 45, 0); O.partitions(K); O.leafs(K)
    for r in O.ROOMS: x0, x1, z0, z1 = r.b; K.e("lamp", x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2, 2.9, 2.93, z0 + (z1 - z0) * 0.3, z1 - (z1 - z0) * 0.3, 0) if r.key in "ABD" else None
    return K.done()
PORTALS = [((x, (F + GH) / 2, Z0 - 0.03), (0, 0, 1), GW, GH - F) for x in GX]
def inside(p):
    x, y, z = p; m = 0.0095
    if not (X0 - m < x < X1 + m and F - 0.002 < y < TOP + 0.002 and -9.001 < z < Z1 + m): return False
    if y < HT + 0.05 and ((x > 4.5505 and z > 3.7505) or (x > 6.7505)): return False
    return True
ZB = [(X0, F, Z0, -4.5, 9.9, Z1), (-4.5, F, Z0, 6.75, 9.9, 3.75), (-4.5, F, 3.75, 4.55, 9.9, Z1)]; EYES = ((-6.4, 1.9, 2.2), (-2.7, 1.9, -1.2), (-2.7, 1.9, 4.7)); ZONES = [dict(name=n, closed=False, box=[float(v) for v in b], eye=list(e)) for n, b, e in zip(("пост 1", "пост 2", "сварочный пост"), ZB, EYES)]      # eye — откуда снимаются отражения: не внутри штор и не внутри двигателя
_bx = np.array(ZB)
def zonev(p): c = (_bx[:, :3] + _bx[:, 3:]) / 2; h = (_bx[:, 3:] - _bx[:, :3]) / 2; return np.maximum(np.abs(p[:, None] - c[None]) - h[None], 0).sum(2).argmin(1)
def zone(p): return int(zonev(np.asarray(p)[None])[0])
AVG_MATS = ("floor_shop",); COLBOX = ("тележка", "помост", "подставка", "домкрат", "упор", "баллон", "бочка", "двигатель", "цилиндр", "гидроцилиндр", "бак", "штора", "компрессор", "пресс")
def retouch(n, a): return __import__("rm_canteen").retouch(n, a)
def grime(p, n):
    """Грязь поверх расчёта: множитель света (масляные пятна, следы шин, затёртость у стен). p, n — точки и нормали (N×3)."""
    k = np.ones(len(p), "f4"); fl = (n[:, 1] > 0.9) & (np.abs(p[:, 1] - F) < 0.02); x, z = p[:, 0], p[:, 2]; rs = np.random.RandomState(7)
    def ns(sc, seed):                                                               # плавный шум по полу
        r = np.random.RandomState(seed); g = r.rand(64, 64).astype("f4"); u, v = (x / sc) % 64, (z / sc) % 64; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); G = lambda q, w: g[q % 64, w % 64]; return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b
    q = 0.55 * ns(1.9, 1) + 0.3 * ns(0.55, 2) + 0.15 * ns(0.17, 3); k *= np.where(fl, 0.86 + 0.24 * q, 1.0); w1 = 0.6 * ns(0.35, 4) + 0.4 * ns(0.11, 5)
    sp = [(CX - 0.2, CZ + 0.5, 0.75, 0.55), (CX + 0.6, CZ - 0.4, 0.6, 0.45), (-8.5, 0.9, 0.6, 0.5), (-7.4, -3.2, 0.45, 0.45), (-9.9, -4.6, 0.5, 0.4), (-10.6, 4.2, 0.7, 0.5), (-10.4, 2.6, 0.5, 0.4), (-11.9, 6.6, 0.8, 0.35), (-2.0, 7.5, 0.5, 0.35), (3.3, -6.3, 0.7, 0.4), (-11.4, -0.3, 0.6, 0.4)] + [(rs.uniform(-11.5, 4.5), rs.uniform(-8.5, 5.5), rs.uniform(0.06, 0.3), rs.uniform(0.2, 0.5)) for _ in range(46)]
    for a, b, r, s in sp: d = np.hypot(x - a, z - b) / r + (w1 - 0.5) * 1.1; k *= np.where(fl, 1 - s * np.clip((1.0 - d) / 0.22, 0, 1), 1.0)
    for xc in (-9.0, -3.0, 3.0):                                                       # следы шин от ворот
        for s in (-0.82, 0.82): t = np.abs(x - xc - s - 0.06 * np.sin(z * 0.9 + xc)) ; k *= np.where(fl & (z < 1.8), 1 - 0.20 * np.clip((0.17 - t) / 0.05, 0, 1) * np.clip((1.8 - z) / 3.0, 0, 1) * (0.55 + 0.9 * (w1 - 0.3)), 1.0)
    e = np.minimum(np.minimum(x - X0 - 0.1, Z1 - 0.1 - z), 9.0); k *= np.where(fl, 1 - 0.22 * np.exp(-np.clip(e, 0, 9) / 0.16), 1.0)
    w = (np.abs(n[:, 1]) < 0.2); y = p[:, 1] - F; k *= np.where(w, 1 - 0.20 * np.exp(-np.clip(y, 0, 9) / 0.22), 1.0); return np.clip(k, 0.18, 1.12)
_pt = dict(вход=(-3.0, -8.6), проезд=(-3.0, 2.0), комплекты=(-7.0, 6.2), кабинет_ст_механика=(3.4, 4.6), дверь_инженера=(6.1, 3.0), окно_выдачи=(5.9, -3.35), дверь_кладовой=(6.1, -1.9), комната_приёма=(6.1, -4.9), щитовая=(3.95, 8.45), верстак1=(-11.55, -6.6), верстак2=(-11.55, -3.35), мойка=(-11.55, -0.35), масла=(-10.2, 2.5), компрессор=(-11.3, 5.95), сварка=(0.9, 7.1), пресс=(-1.6, 7.3), двигатель=(1.35, -1.5), канава=(-8.5, -3.0))
LEVELS = [("цех РМУ", F, (X0, 6.75, Z0, Z1), _pt, [])]
