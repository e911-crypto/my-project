"""Склад ТМЦ и ГСМ (32×16 м): отделка, стеллажи с запчастями Komatsu, участок масел, приёмка с шиной 27.00R49, комплектация и кабинет кладовщика.
Оси — от центра склада (178, 100), y = 0 — земля. Ячейки игры (коробки фильтров x −13/−9/−5/−1, бочки на поддонах-уловителях) оставлены пустыми: их наполняет warehouse.gd по остаткам;
свободны проходы между рядами, путь от стола комплектации к рядам (x 2,2…5,2) и правые ворота."""
import math, random, sys
import numpy as np
from rlib import *
import rlib, rm_lib as L, rm_abk as A, rmu_geo
from rm_lib import helmet, jacket, ext, at, sign, sheet, socket, glass
from rm_office import *
from rm_abk_rooms import W_, E_, N_, S_
from rm_dispatch import cab, binders, handset, mug, book, pen, paper, table, bin_, phone, keyboard, mouse, pic
import rm_tools as T, rm_shop_parts as P, rm_store_parts as Q, rm_rmu_off as O
from store_geo import *
PI = math.pi; F = FL; LAMPS = A.LAMPS; SM = "signst"; TOPR = lambda z: roof(z)
SCANS = ["cardboard_box_01", "plastic_crate_02", "wooden_crate_01", "plastic_broom", "dustpan", "multi_cleaner_5_litre", "wall_clock", "potted_plant_02", "hand_truck", "metal_tool_chest", "clipboard", "medical_box", "desk_lamp_arm_01", "steel_frame_shelves_02"]
OF = O.Rm("кладовщик", "K", K, "floor_lino", "paint_white", [("-x", *KD)], [("-z", WE)], [("-x", ISS), ("+z", WN)], accent={"+x": "paint_sand"}, blind=(0.3,), rad=11, lamps=(3, 1), extra=(("v", 13.9, -6.2), ("d", 11.4, -6.2)))
def line(R, x0, x1, z0, z1, m="line_y"): R.e(m, x0, x1, F - 0.0005, F + 0.0012, z0, z1, 0)
def poly(R, m, pts, n):
    """Плоский выпуклый многоугольник с нормалью n."""
    p = np.array(pts, float); k = len(p); f = np.array([(0, i, i + 1) for i in range(1, k - 1)]); g = np.cross(p[f[0, 1]] - p[f[0, 0]], p[f[0, 2]] - p[f[0, 0]]); f = f if np.dot(g, n) > 0 else f[:, ::-1]; R.add(m, p, np.tile(np.array(n, float), (k, 1)), f)
def shell(R, ghost=False):
    R.item("пол склада", "arch"); R.e("floor_shop", X0, X1, F - 0.02, F, KZ, Z1, 0); R.e("floor_shop", X0, KX, F - 0.02, F, -8.0, KZ, 0); H = 1.30; pl, pn = "plinth_shop", "panel_in"; e0 = TOPR(Z1) + 0.01
    R.item("стены склада", "arch"); R.e(pl, X0, X1, F, H, Z1 - 0.06, Z1, 0.003); R.e(pn, X0, X1, H - 0.05, e0, Z1, Z1 + 0.01, 0); R.e("galv", X0, X1, H, H + 0.012, Z1 - 0.075, Z1, 0.002)
    R.e(pl, X0, X0 + 0.06, F, H, Z0, Z1 - 0.06, 0.003); R.e("galv", X0, X0 + 0.075, H, H + 0.012, Z0, Z1 - 0.075, 0.002); R.e(pl, X1 - 0.06, X1, F, H, KZ + 0.02, Z1 - 0.06, 0.003); R.e("galv", X1 - 0.075, X1, H, H + 0.012, KZ + 0.02, Z1 - 0.075, 0.002)
    for x, n in ((X0, (1, 0, 0)), (X1, (-1, 0, 0))): poly(R, pn, [(x, H - 0.05, Z0), (x, e0, Z0), (x, RI + 0.01, 0), (x, e0, Z1), (x, H - 0.05, Z1)], n) if x < 0 else poly(R, pn, [(x, H - 0.05, KZ), (x, HT, KZ), (x, HT, Z0), (x, e0, Z0), (x, RI + 0.01, 0), (x, e0, Z1), (x, H - 0.05, Z1)], n) if False else [poly(R, pn, q, n) for q in (([(x, H - 0.05, KZ), (x, RI + SL * KZ + 0.01, KZ), (x, RI + 0.01, 0), (x, e0, Z1), (x, H - 0.05, Z1)]), ([(x, HT, Z0), (x, e0, Z0), (x, RI + SL * KZ + 0.01, KZ), (x, HT, KZ)]))]
    xs = [X0, GX[0] - GW / 2, GX[0] + GW / 2, GX[1] - GW / 2, GX[1] + GW / 2, KX]; [(R.e(pl, a + (0.06 if a == X0 else 0), b, F, H, Z0, Z0 + 0.06, 0.003), R.e(pn, a, b, H - 0.05, GH, Z0 - 0.01, Z0, 0)) for a, b in zip(xs[::2], xs[1::2])]; R.e(pn, X0, KX, GH, e0, Z0 - 0.01, Z0, 0); R.e(pn, KX, X1, HT, e0, Z0 - 0.01, Z0, 0); R.e("galv", X0, GX[0] - GW / 2 - 0.12, H, H + 0.012, Z0, Z0 + 0.075, 0.002); R.e("galv", GX[1] + GW / 2 + 0.12, KX, H, H + 0.012, Z0, Z0 + 0.075, 0.002)
    R.item("кровля склада", "arch"); [R.box("deck", (X1 - X0, 0.02, 7.94 / math.cos(0.15) + 0.02), (0, (RI + TOPR(7.94)) / 2 + 0.0102, s * 3.97), (s * 0.15, 0, 0), 0) for s in (-1, 1)]
    R.item("стены кабинета со стороны склада", "arch"); B = "panel_in"; R.wall(B, "z", KX - 0.004, KX, Z0 + 0.06, KZ + 0.004, F, HT - 0.16, [(*KD, F, F + HD), ISS]); R.wall(B, "x", KZ, KZ + 0.004, KX, X1 - 0.06, F, HT - 0.16, [WN]); R.e(B, KX - 0.02, X1, HT + 0.055, HT + 0.07, Z0, KZ + 0.02, 0)
    if ghost: return
    R.item("обвязка кабинета", "wall"); bl = "paint_blue2"
    for ax, c, s, a0, a1, gaps in (("z", KX, -1, Z0 + 0.06, KZ + 0.018, (KD,)), ("x", KZ, 1, KX - 0.0035, X1 - 0.06, ())):
        us = [a0] + sorted(x for q in gaps for x in q) + [a1]; W = lambda m, u0, u1, y0, y1, n0, n1, b=0.001: (R.e(m, u0, u1, y0, y1, min(c + s * n0, c + s * n1), max(c + s * n0, c + s * n1), b) if ax == "x" else R.e(m, min(c + s * n0, c + s * n1), max(c + s * n0, c + s * n1), y0, y1, u0, u1, b)); W(bl, a0, a1, HT - 0.165, HT + 0.075, 0.0035, 0.018); [W("steel_dark", a, b, F, 0.33, 0.003, 0.014) for a, b in zip(us[::2], us[1::2])]
    for ax, c, s, o in (("z", KX - 0.004, -1, (*KD, F, F + HD)), ("x", KZ + 0.004, 1, WN)):
        u0, u1, v0, v1 = o; t = 0.05; W = lambda a, b, y0, y1: (R.e("alu_dark", a, b, y0, y1, c, c + 0.014, 0.002) if ax == "x" else R.e("alu_dark", c - 0.014, c, y0, y1, a, b, 0.002)); W(u0 - t, u0, v0, v1 + t); W(u1, u1 + t, v0, v1 + t); W(u0, u1, v1, v1 + t); W(u0 - t, u1 + t, v0 - t, v0) if v0 > 1 else None
    R.item("бумаги и прочее", "wall") if False else None
def structure(R):
    m = "steel_frame"; R.item("рамы каркаса", "wall")
    for x in (-15.74, -8.0, 0.0, 8.0, 15.74):
        for s in (-1, 1):
            if s < 0 and x > 9: continue
            P.ibeam(R, m, (x, F, s * 7.72), (x, TOPR(7.72) - 0.18, s * 7.72), 0.36, 0.2, 0.01, 0.014); R.box("steel_dark", (0.30, 0.016, 0.30), (x, F + 0.008, s * 7.72), b=0.002); [R.cyl("steel", (x + a * 0.12, F + 0.016, s * 7.72 + b * 0.12), (x + a * 0.12, F + 0.05, s * 7.72 + b * 0.12), 0.011, 6) for a in (-1, 1) for b in (-1, 1)] if False else None
        for s in (-1, 1):
            z0, z1 = 0.0, s * 7.9; c = (x, (TOPR(0) + TOPR(7.9)) / 2 - 0.255, (z0 + z1) / 2); Lg = 7.9 / math.cos(0.15); [R.box(m, sz, tuple(V(*c) + rot(s * 0.15, 0, 0) @ V(0, dy, 0)), (s * 0.15, 0, 0), 0.001) for sz, dy in (((0.01, 0.30, Lg), 0.0), ((0.16, 0.012, Lg), 0.156), ((0.16, 0.012, Lg), -0.156))]
        R.box(m, (0.16, 0.5, 0.02), (x, TOPR(0) - 0.27, 0), b=0.001)
    R.item("прогоны склада", "wall")
    for s in (-1, 1):
        for i in range(6): z = s * (0.5 + i * 1.42); R.box(m, (X1 - X0 - 0.02, 0.085, 0.05), (0, TOPR(z) - 0.0425 - 0.006, z), (s * 0.15, 0, 0), 0.001)
    R.item("связи склада", "wall"); [R.tube(m, [(x0, a, 7.903), (x1, b, 7.903)], 0.016, 8) for x0, x1 in ((-15.7, -8.05), (8.05, 15.7)) for a, b in ((1.5, 6.4), (6.4, 1.5))]
    for i, x in enumerate(GX):
        R.item("ворота склада %d" % (i + 1), "wall", False)
        with at(R, (x, F, Z0), 0.0): P.gate(R, GW, GH - F, 0)
    for x, z in HB: P.highbay(R, x, HBY, z, TOPR(z) - 0.002, LAMPS, rec=None if x > 9 and z < -4.5 else (4.7, 6.0, 1.1))
    R.item("лоток кабельный склада", "ceil", False); P.tray_line(R, (X0 + 0.2, 6.0), (X1 - 0.05, 6.0), 6.3, 5, rnd=random.Random(2), w=0.2); [R.cyl("steel", (x, 6.27, 6.0 + s * 0.1), (x, TOPR(6.0) - 0.02, 6.0 + s * 0.1), 0.004, 6) for x in np.arange(-15, 15.6, 3.0) for s in (-1, 1)]
    for i, (p, a) in enumerate((((-11.5, 4.9, Z1), PI), ((4.0, 4.9, Z1), PI), ((X1, 4.9, 4.0), -PI / 2))): R.item("отопительный агрегат склада %d" % (i + 1), "wall", False, at=p, ry=a); P.heater(R)
def marks(R):
    R.item("разметка склада", "furn", False)
    for z in (4.75, 2.25, 0.75, -1.75): line(R, -14.6, 2.4, z - 0.05, z + 0.05)
    line(R, 2.45, 2.55, -3.6, 6.4); line(R, 5.1, 5.2, -3.0, 6.9); line(R, -6.1, 6.1, -4.15, -4.05); [line(R, x, x + 0.1, -7.85, -4.15) for x in (-6.1, 6.0)]
    x0, x1, z0, z1 = -15.0, -6.7, -7.7, -4.0; [line(R, *q, "line_g") for q in ((x0, x1, z1 - 0.1, z1), (x0, x0 + 0.1, z0, z1 - 0.1), (x1 - 0.1, x1, z0, z1 - 0.1))]
# ------------------------------------------------ стеллажи
def fill_box(R, x0, x1, hmax, rnd, d=0.92, k0=0):
    """Ряд коробок с деталями между x0 и x1: разные размеры, местами в два яруса, лицом к проходу (+z)."""
    x = x0; k = k0
    while x < x1 - 0.16:
        w = min(rnd.choice((0.22, 0.28, 0.32, 0.38, 0.46)), x1 - x - 0.01); h = min(rnd.uniform(0.16, 0.36), hmax); dd = rnd.uniform(0.36, 0.44) if d > 0.5 else d - 0.03; zf = d / 2 - dd / 2 - rnd.uniform(0.02, 0.07) if d > 0.5 else 0.0; y = 0
        for j in range(rnd.choice((1, 1, 2, 2, 3))):
            if y + h > hmax: break
            with at(R, (x + w / 2 + rnd.uniform(-.004, .004), y, zf), rnd.uniform(-.03, .03)): Q.kpart(R, w - 0.012, h, dd, k % 18, rnd)
            y += h + 0.001
        bd = d - 0.52
        if rnd.random() < 0.7 and bd > 0.2:
            with at(R, (x + w / 2, 0, -d / 2 + bd / 2 + 0.01), PI + rnd.uniform(-.03, .03)): Q.kpart(R, w - 0.012, min(hmax, rnd.uniform(0.24, 0.42)), bd, (k + 7) % 18, rnd)
        x += w + rnd.choice((0.0, 0.005, 0.03)); k += 1
def cell(R, kind, w, hm, rnd, S):
    """Содержимое свободной части пролёта шириной w (середина x = 0), лицом к +z."""
    a, b = -w / 2, w / 2
    if kind == "box": fill_box(R, a, b, hm, rnd, k0=rnd.randrange(18))
    elif kind == "start":
        for i in range(3):
            with at(R, (a + 0.32 + i * 0.6, 0, 0.18), rnd.uniform(-.06, .06)): R.box("wood_raw", (0.5, 0.03, 0.28), (0, 0.015, 0), b=0.003); R.box("wood_raw", (0.06, 0.03, 0.2), (-0.12, 0.04, 0), b=0.003); Rx = at(R, (0, 0.028, 0)); Rx.__enter__(); (Q.starter if i < 2 else Q.alternator)(R); Rx.__exit__(None, None, None)
            with at(R, (a + 0.32 + i * 0.6, 0, -0.26), PI): Q.kpart(R, 0.5, 0.3, 0.34, 3 if i < 2 else 2, rnd)
    elif kind == "turbo":
        for i in range(3):
            with at(R, (a + 0.32 + i * 0.6, 0, 0.16), 0.3 - 0.25 * i): T.turbo(R, 1.05)
            with at(R, (a + 0.32 + i * 0.6, 0, -0.27), 0.0): Q.kpart(R, 0.48, 0.42, 0.36, 1, rnd)
    elif kind == "pump":
        for i in range(4):
            with at(R, (a + 0.26 + i * 0.46, 0, 0.18), 1.2 * i): Q.wpump(R)
        for i in range(3):
            with at(R, (a + 0.3 + i * 0.6, 0, -0.26), 0.0): Q.kpart(R, 0.44, 0.34, 0.36, 4, rnd)
    elif kind == "accum":
        for i in range(5):
            with at(R, (a + 0.2 + i * 0.36, 0, 0.12 + 0.1 * (i % 2)), 0.1 * i): Q.accum(R, 0.58)
    elif kind == "filter":
        for i in range(7):
            for j in range(2):
                with at(R, (a + 0.15 + i * 0.26, 0, 0.3 - j * 0.2), 0.7 * i + j): T.spin_filter(R, 0.068, 0.27, ("powder_white", "plastic_yellow", "powder_white", "powder_black")[(i + j) % 4])
        fill = at(R, (0, 0, -0.28)); fill.__enter__(); [Q.kpart(R, 0.4, 0.34, 0.3, (i * 5) % 18, rnd) if False else None for i in range(4)]; fill.__exit__(None, None, None)
    elif kind == "bins":
        for z, n, h in ((0.36, 9, 0.12), (0.18, 9, 0.12), (0.0, 7, 0.16)):
            with at(R, (0, 0, z)): T.bin_row(R, w - 0.05, n, ("plastic_blue", "plastic_blue", "plastic_yellow", "plastic_red"), d=0.17, h=h, rnd=rnd)
        for i in range(3):
            with at(R, (a + 0.32 + i * 0.6, 0, -0.32), PI): Q.kpart(R, 0.5, 0.36, 0.3, (i * 4 + 5) % 18, rnd)
    elif kind == "piston":
        for i in range(6):
            with at(R, (a + 0.2 + i * 0.31, 0, 0.3 - (i % 2) * 0.17), i): T.piston(R)
        for i in range(4):
            with at(R, (a + 0.25 + i * 0.47, 0, -0.24), 0.0): Q.kpart(R, 0.34, 0.3, 0.34, 6 + i % 3, rnd)
    elif kind == "coil":
        for i in range(4):
            with at(R, (a + 0.28 + i * 0.47, 0.0, 0.02), i): T.hose_coil(R, 0.21, 6, 0.024)
    elif kind == "lamp":
        for i in range(4):
            with at(R, (a + 0.26 + i * 0.47, 0, 0.24), rnd.uniform(-.05, .05)): Q.kpart(R, 0.4, 0.3, 0.36, (13, 12, 16, 13)[i], rnd)
            with at(R, (a + 0.26 + i * 0.47, 0.301, 0.24), rnd.uniform(-.05, .05)): Q.kpart(R, 0.36, 0.22, 0.32, (14, 13, 14, 16)[i], rnd) if i != 2 else None
    elif kind == "gear":
        for i in range(4):
            with at(R, (a + 0.3 + i * 0.46, 0, 0.2), i): T.gear(R, (0.19, 0.16, 0.13, 0.17)[i], 0.07, (38, 32, 26, 34)[i])
        with at(R, (a + 0.3, 0.07, 0.2)): T.bearing(R, 0.11, 0.045)
        for i in range(3):
            with at(R, (a + 0.32 + i * 0.6, 0, -0.25), 0.0): Q.kpart(R, 0.5, 0.36, 0.38, (17, 9, 8)[i], rnd)
    elif kind == "crate":
        with at(R, (a + 0.5, 0, 0), 0.0): Q.crate(R, 0.92, min(hm, 0.6), 0.8, rnd, "kl%d" % rnd.randrange(18))
        with at(R, (b - 0.42, 0, 0.0), 0.0): Q.crate(R, 0.76, min(hm, 0.48), 0.8, rnd, "kl%d" % rnd.randrange(18))
PLAN = [  # [ряд][пролёт][ярус]: свободная от игровых ячеек часть
    [["crate", "box", "bins", "box"], ["filter", "bins", "box", "lamp"], ["box", "filter", "box", "bins"], ["crate", "box", "lamp", "box"]],
    [["piston", "box", "bins", "box"], ["pump", "box", "box", "bins"], ["box", "piston", "lamp", "box"], ["crate", "bins", "box", "box"]],
    [["crate", "turbo", "box", "coil"], ["accum", "start", "bins", "box"], ["gear", "pump", "box", "lamp"], ["crate", "gear", "coil", "box"]]]
def racks(R, S, rnd):
    names = "АБВ"
    for r, z in enumerate(RZ):
        R.item("стеллаж %s" % names[r], at=(0, F, z), ry=PI); P.prack(R, tuple(sorted(-x for x in RX)), RD, 3.95, tuple(y - F for y in RY), bh=0.075); R.item("таблички стеллажа %s" % names[r], "wall", False)
        for b in range(4):
            for l, y in enumerate(RY): sign(R, "tg%d%d%d" % (r, b, l), (RX[b] + 2.55, y - 0.052, z - RD / 2 + 0.0055), PI, None, t=0.0008, w=0.15); sign(R, "w_load", (RX[b] + 3.6, y - 0.052, z - RD / 2 + 0.0055), PI, None, t=0.0008, w=0.14) if l in (1, 3) else None
        sign(R, ("s_ra", "s_rb", "s_rc")[r], (RX[-1] + 0.052, 3.1, z), PI / 2, "alu", w=0.82); sign(R, ("s_ra", "s_rb", "s_rc")[r], (RX[0] - 0.052, 3.1, z), -PI / 2, "alu", w=0.82)
        for b in range(4):
            for l, y in enumerate(RY[:4]):
                full = r == 2 or (r == 1 and l * 4 + b >= 11)                                # здесь игровых ячеек нет — пролёт целиком
                x0, x1 = (RX[b] + 0.08, RX[b + 1] - 0.08) if full else (RX[b] + 1.86, RX[b + 1] - 0.08); w = (x1 - x0)
                parts = [(x0, x1)] if not full else [(x0, (x0 + x1) / 2 - 0.03), ((x0 + x1) / 2 + 0.03, x1)]
                for j, (a, c) in enumerate(parts):
                    kd = PLAN[r][b][l] if j == 0 else ("box", "box", "bins", "box", "lamp")[(b + l * 2) % 5]; R.item("запчасти %s-%d-%d%s" % (names[r], b + 1, l + 1, "аб"[j]), at=((a + c) / 2, y, z), ry=PI); cell(R, kd, c - a, 0.62, rnd, S)
        for b in range(4):                                                              # верхний ярус: ящики, поддоны под плёнкой, легкие короба
            R.item("верхний ярус %s-%d" % (names[r], b + 1), at=(RX[b] + 2.0, RY[4], z), ry=PI); k = (r * 2 + b) % 4
            if k == 0:
                with at(R, (-1.1, 0, 0)): Q.crate(R, 1.5, 0.8, 0.86, rnd, "kl15")
                with at(R, (0.9, 0, 0)): Q.wrapped(R, 1.2, 0.95, 0.86, rnd)
            elif k == 1:
                with at(R, (-0.95, 0, 0)): Q.wrapped(R, 1.2, 1.15, 0.86, rnd)
                with at(R, (1.0, 0, 0)): fill_box(R, -0.7, 0.7, 0.8, rnd, k0=4)
            elif k == 2:
                with at(R, (-1.2, 0, 0)): Q.crate(R, 1.0, 0.65, 0.8, rnd, "kl7")
                with at(R, (0.0, 0, 0)): Q.crate(R, 1.0, 0.85, 0.8, rnd, "kl4")
            else:
                with at(R, (0.95, 0, 0)): Q.wrapped(R, 1.2, 0.85, 0.86, rnd)
                with at(R, (-0.9, 0, 0)): fill_box(R, -0.75, 0.75, 0.7, rnd, k0=9)
# ------------------------------------------------ север: рукава, ремни, шины легковых машин
def north(R, S, rnd):
    f = Fr(-11.9, F, Z1 - 0.06, PI); item(R, "стенд рукавов", f, kind="furn"); Q.hose_wall(R, 6.6, 26, rnd, 2.15); [R.box("steel_frame", (0.05, 2.2, 0.05), (x, 1.1, 0.03), b=0.002) for x in (-3.2, 0, 3.2)]; R.item("табличка рукавов", "wall", False); sign(R, "s_hose", (-11.9, F + 2.75, Z1), PI, "alu"); 
    f = Fr(-5.6, F, Z1 - 0.06, PI); item(R, "ремни и прокладки", f.f(0, 2.1, -0.06), kind="wall"); Q.belt_wall(R, 3.2, 15, rnd); item(R, "шкаф метизов", f.f(0, 0, 0.24)); w, h = 2.8, 0.98; R.e("paint_blue2", -w / 2, w / 2, 0.05, h, -0.22, 0.2, 0.004); R.e(BK, -w / 2 + 0.02, w / 2 - 0.02, 0, 0.05, -0.2, 0.17, 0)
    for i in range(14):
        for j in range(6): x = -w / 2 + 0.1 + i * 0.2; y = 0.13 + j * 0.145; R.box("plastic_blue" if (i // 7 + j) % 3 else "powder_grey", (0.186, 0.132, 0.012), (x, y, 0.206), b=0.004); R.box("steel", (0.06, 0.012, 0.018), (x, y - 0.02, 0.218), b=0.003); R.box("paper", (0.07, 0.03, 0.0006), (x, y + 0.03, 0.2124), b=0)
    R.item("коробки на шкафу метизов", col=False, at=tuple(f.f(0, h, 0.24).o), ry=PI); fill_box(R, -1.3, 1.2, 0.5, rnd, d=0.40, k0=2)
    f = Fr(-1.9, F, Z1 - 0.06, PI); item(R, "стеллаж шин", f.f(0, 0, 0.36)); w = 3.2; [R.box("paint_blue2", (0.05, 2.2, 0.05), (x, 1.1, z), b=0.003) for x in (-w / 2, 0, w / 2) for z in (-0.28, 0.28)]; [R.box("steel_frame", (w, 0.05, 0.03), (0, y, z), b=0.002) for y in (0.32, 1.32) for z in (-0.16, 0.16)]; [R.box("steel_frame", (0.03, 0.04, 0.6), (x, y - 0.04, 0), b=0.002) for y in (0.32, 1.32) for x in (-w / 2, 0, w / 2)]
    for j, y in enumerate((0.32, 1.32)):
        x = -w / 2 + 0.2
        for i in range(11):
            if x > w / 2 - 0.15 or (j == 1 and i > 7): break
            if abs(x) < 0.17: x = 0.18
            with at(R, (x + 0.12, y + 0.025 + math.sqrt(0.37 ** 2 - 0.16 ** 2) , 0), rot(0, 0, PI / 2)): T.tyre(R, 0.37, 0.24, 0.21)
            x += 0.255
    R.item("табличка шин", "wall", False); sign(R, "s_tyre", (-1.9, F + 2.75, Z1), PI, "alu"); L.FL = F; ext(R, 1.1, Z1 - 0.2, PI, "огнетушитель склада, север"); R.item("знак огнетушителя, север", "wall", False); sign(R, "f04", (1.1, F + 1.35, Z1), PI, None)
    R.item("лестница-помост склада", at=(3.75, F, 7.05), ry=-PI / 2); P.step_platform(R, 1.75)
# ------------------------------------------------ участок масел
def oils(R, S, rnd):
    for i, (x, z) in enumerate(OIL): R.item("поддон-уловитель масел %d" % (i + 1), at=(x, F, z)); P.spill_pallet(R, 2.7, 2.1, OH)
    R.item("табличка ГСМ", "wall", False); sign(R, "s_gsm", (X1, 3.35, 1.2), -PI / 2, "alu"); sign(R, "p_gsm", (X1 - 0.06, F + 1.0, -1.35), -PI / 2, "alu") if False else None
    f = Fr(X1 - 0.06, F, 3.6, -PI / 2); item(R, "стеллаж канистр", f.f(0, 0, 0.28)); T.rack(R, 2.6, 2.0, 0.5, (0.14, 0.72, 1.30, 1.88), n=2)
    for j, y in enumerate((0.14, 0.72, 1.30)):
        item(R, "канистры, полка %d" % (j + 1), f.f(0, y, 0.28), col=False)
        for i in range(7 if j < 2 else 5):
            with at(R, (-1.08 + i * 0.35, 0, rnd.uniform(-.03, .03)), rnd.uniform(-.06, .06)): T.canister(R, ("plastic_blue", "plastic_yellow", "powder_white")[(j + i // 3) % 3], 1.0)
    item(R, "насосы на верхней полке", f.f(0, 1.88, 0.28), col=False)
    for i in range(3):
        with at(R, (-0.8 + i * 0.75, 0, 0), 0.2 * i): T.kbox(R, 0.4, 0.26, 0.32, rnd)
    f = Fr(X1 - 0.06, F, 1.15, -PI / 2); item(R, "шкаф огнеопасных материалов", f.f(0, 0, 0.26)); P.cabinet(R, 1.0, 1.75, 0.5, "crane_y"); R.item("знак на шкафу", "wall", False); sign(R, "volt", (0, 0, 0), 0, None, w=0.1) if False else None
    f = Fr(X1 - 0.06, F, -0.25, -PI / 2); item(R, "бочка с сорбентом", f.f(0, 0, 0.33)); T.drum(R, "crane_y", None, 0.4); item(R, "совок и щётка", f.f(0.62, 0, 0.0), col=False) if False else None; item(R, "бак для ветоши склада", f.f(-0.78, 0, 0.3)); P.waste_bin(R, "paint_green2")
    R.item("тележка для бочек", at=(14.55, F, -2.1), ry=-2.0); Q.drum_trolley(R); L.FL = F; ext(R, X1 - 0.24, 5.55, -PI / 2, "огнетушитель масел 1"); ext(R, X1 - 0.24, 5.95, -PI / 2, "огнетушитель масел 2"); R.item("знак огнетушителя, масла", "wall", False); sign(R, "f04", (X1 - 0.06, F + 1.0, 5.75), -PI / 2, None)
    R.item("щит электрический", "wall", at=(X1, F, 6.95), ry=-PI / 2); R.box("powder_grey", (0.6, 0.9, 0.2), (0, 1.65, 0.1), b=0.006); R.box("powder_grey", (0.56, 0.86, 0.01), (0, 1.65, 0.206), b=0.003); sign(R, "volt", (0, 1.85, 0.2116), 0, None, t=0.0006, w=0.16); R.box(BK, (0.02, 0.1, 0.02), (0.24, 1.62, 0.22), b=0.004); [R.tube("rubber", [(-0.15 + i * 0.1, 2.1, 0.08), (-0.15 + i * 0.1, 5.2, 0.08)], 0.012, 8) for i in range(4)]
# ------------------------------------------------ приёмка, комплектация
def front(R, S, rnd):
    R.item("шина 27.00R49", at=(-12.75, F + 0.12, -5.95), ry=0.3); Q.big_tyre(R); R.item("бруски под шиной", at=(-12.75, F, -5.95), ry=0.0); [R.box("wood_raw", (2.5, 0.12, 0.14), (0, 0.06, z), b=0.004) for z in (-0.8, 0, 0.8)]; R.item("бирка шины", "wall", False); R.box("box_kraft", (0.012, 0.21, 0.30), (-12.75 + 1.350, F + 0.5, -5.95), b=0.001); sign(R, "tyre_l", (-12.75 + 1.3562, F + 0.5, -5.95), PI / 2, None, t=0.0006, w=0.26)
    R.item("поддон приёмки 1", at=(-9.95, F, -6.75), ry=0.03); Q.wrapped(R, 1.2, 1.25, 0.8, rnd); R.item("поддон приёмки 2", at=(-8.45, F, -6.72), ry=-0.04); P.pallet(R, 1.2, 0.8)
    with at(R, (0, 0.145, 0)): fill_box(R, -0.56, 0.56, 0.7, rnd, d=0.78, k0=11)
    R.item("ящик с радиатором", at=(-9.3, F, -4.85), ry=0.0); Q.crate(R, 2.1, 1.15, 0.55, rnd, "s_recv" if False else "kl15"); R.item("штабелёр", at=(-7.1, F, -5.05), ry=PI + 0.06); Q.stacker(R); R.item("табличка приёмки", "wall", False); sign(R, "s_recv", (-10.8, 3.0, Z0), 0, "alu"); sign(R, "s_rules", (-14.9, F + 1.65, Z0 + 0.06), 0, "alu"); sign(R, "s_gate", (-6.55, F + 2.2, Z0 + 0.0), 0, "alu")
    R.item("пожарный щит склада", "wall", at=(X0 + 0.06, F, -2.0 + 0.0), ry=W_); P.fire_shield(R); L.FL = F; ext(R, X0 + 0.24, -3.15, W_, "огнетушитель приёмки 1"); ext(R, X0 + 0.24, -3.5, W_, "огнетушитель приёмки 2")
    # стол комплектации (игровая точка — перед ним, со стороны ворот)
    x, z = TB; R.item("стол комплектации", at=(x, F, z)); w, d = 3.0, 1.1; R.e("wood_raw", -w / 2, w / 2, 0.84, 0.88, -d / 2, d / 2, 0.004); R.e("rubber_mat", -0.6, 0.75, 0.8795, 0.8825, -0.4, 0.4, 0.0008); [R.box("steel_frame", (0.06, 0.84, 0.06), (a * (w / 2 - 0.06), 0.42, b * (d / 2 - 0.06)), b=0.003) for a in (-1, 0, 1) for b in (-1, 1)]; [R.box("steel_frame", (w - 0.1, 0.05, 0.04), (0, 0.80, b * (d / 2 - 0.06)), b=0.002) for b in (-1, 1)]; R.e("galv", -w / 2 + 0.05, w / 2 - 0.05, 0.22, 0.24, -d / 2 + 0.05, d / 2 - 0.05, 0.002)
    [R.box("steel_frame", (0.05, 1.15, 0.05), (a * (w / 2 - 0.05), 1.455, d / 2 - 0.05), b=0.003) for a in (-1, 1)]; R.e("galv", -w / 2 + 0.03, w / 2 - 0.03, 1.5, 1.52, d / 2 - 0.36, d / 2 - 0.01, 0.002); R.box("steel_frame", (w - 0.05, 0.05, 0.04), (0, 2.0, d / 2 - 0.05), b=0.002)
    R.item("табличка комплектации", "wall", False); [sign(R, "s_pick", (x, F + 2.20, z + d / 2 - 0.05 + s * 0.004), 0 if s > 0 else PI, "alu", w=1.2) for s in (-1, 1)]; [R.box("steel", (0.02, 0.26, 0.004), (x + q, F + 2.14, z + d / 2 - 0.05), b=0) for q in (-0.45, 0.45)]
    R.item("вещи на столе комплектации", col=False, at=(x, F + 0.88, z)); 
    with at(R, (-1.15, 0, 0.02), PI + 0.15): Q.kpart(R, 0.38, 0.26, 0.32, 0, rnd)
    with at(R, (-1.15, 0.262, 0.03), PI - 0.1): Q.kpart(R, 0.28, 0.16, 0.24, 5, rnd)
    R.cyl("film", (1.05, 0.06, -0.25), (1.05, 0.06, 0.25), 0.06, 30); R.cyl("box_kraft", (1.05, 0.06, -0.29), (1.05, 0.06, 0.29), 0.028, 22); R.lathe("paper_tape", [(0.036, 0), (0.05, 0), (0.05, 0.05), (0.036, 0.05), (0.036, 0)], (0.82, 0, -0.3), 28); R.lathe("paper_tape", [(0.036, 0), (0.05, 0), (0.05, 0.05), (0.036, 0.05), (0.036, 0)], (0.82, 0, -0.18), 28); paper(R, -0.72, 0.0, -0.3, PI + 0.2, "s_inv", 2); R.box("plastic_yellow", (0.07, 0.035, 0.12), (0.35, 0.02, -0.42), (0, 0.5, 0), 0.01); R.box(BK, (0.05, 0.05, 0.13), (0.38, 0.035, -0.32), (0, 0.5, 0), 0.01)
    R.item("полка над столом", col=False, at=(x, F + 1.52, z + d / 2 - 0.185)); [T.kbox(R, 0, 0, 0, rnd) if False else None]; 
    for i in range(5):
        with at(R, (-1.2 + i * 0.52, 0, 0), PI): Q.kpart(R, 0.3 if i % 2 else 0.36, 0.2, 0.26, (i * 3 + 2) % 18, rnd) if i != 2 else T.bin_row(R, 0.44, 3, "plastic_blue", d=0.2, h=0.12, rnd=rnd)
    R.item("под столом комплектации", col=False, at=(x, F + 0.24, z)); 
    for i in range(4):
        with at(R, (-1.1 + i * 0.72, 0, 0.0), PI): Q.kpart(R, 0.5, 0.36, 0.42, (i * 5 + 1) % 18, rnd)
    # весы, тележки, поддоны под отправку
    R.item("весы платформенные", at=(7.5, F, -6.6), ry=0.0); R.box("checker", (1.25, 0.06, 1.25), (0, 0.035, 0), b=0.004); R.e("line_y", -0.63, 0.63, 0.0, 0.03, -0.63, -0.61, 0); R.cyl("steel", (0.55, 0.05, 0.70), (0.55, 1.05, 0.70), 0.025, 18); R.box("steel_dark", (0.2, 0.02, 0.2), (0.55, 0.01, 0.70), b=0.002); R.box("powder_grey", (0.3, 0.2, 0.06), (0.55, 1.14, 0.69), (0.35, 0, 0), 0.01); R.box("lcd_grey", (0.2, 0.07, 0.004), (0.55, 1.165, 0.658), (0.35, 0, 0), 0.001); R.item("табличка весов", "wall", False); sign(R, "s_weigh", (7.6, F + 1.75, Z0 + 0.06 - 0.0605), 0, "alu")
    R.item("поддон к отправке 1", at=(-4.75, F, -5.15), ry=0.05); Q.wrapped(R, 1.2, 0.85, 0.8, rnd); R.item("поддон к отправке 2", at=(-3.15, F, -5.2), ry=-0.03); P.pallet(R, 1.2, 0.8)
    with at(R, (0, 0.145, 0)): fill_box(R, -0.5, 0.5, 0.4, rnd, d=0.76, k0=3)
    R.item("рохля", at=(-1.35, F, -4.95), ry=0.12); P.pallet_truck(R, "paint_red"); f = Fr(8.35, F, -4.75, PI); R.item("тележка двухколёсная", at=(8.55, F, -7.3), ry=0.0); R.scan(S, "hand_truck", (0, 0, 0), 0.0)
    R.item("метла склада", col=False, at=(-6.5, F, Z0 + 0.13), ry=0.0); R.scan(S, "plastic_broom", (0, 0, 0), 0.0)
    R.item("таблички кабинета", "wall", False); sign(R, "s_issue", (KX - 0.004, F + 2.45, -6.7), W_ + PI, "alu", w=1.5); sign(R, "p_store", (KX - 0.004, F + 1.62, -5.80), W_ + PI, "alu", w=0.30); L.FL = F; ext(R, KX - 0.13, -7.70, W_ + PI, "огнетушитель кладовщика") if False else None
# ------------------------------------------------ кабинет кладовщика
def office(R, S, rnd):
    r = OF; F = r.F; x0, x1, z0, z1 = r.b; O.wsw(R, r, "-x", -5.72, ("-z", 10.1, 0.32, 2), ("+z", 15.1, 0.32, 2), ("+x", -5.0, 0.32, 1))
    f = Fr(x0 + 0.42, F, -6.7, W_); desk(R, f, 1.5, 0.75, "oak_x", 1, WH); monitor(R, f, "sc_stock", 0.36, -0.12, -0.35); item(R, "клавиатура и мышь кладовщика", f, 0, 0.75, 0, col=False); keyboard(R, 0.3, 0, 0.16, -0.25); mouse(R, 0.62, 0, 0.16, 0); phone(R, 0.62, 0, -0.15, -0.3); mug(R, -0.62, 0, 0.18, 0.5); u = L.SG["s_jour"]; R.box("paper", (u[4], 0.008, u[5]), (-0.32, 0.004, 0.1), b=0.001); pic(R, "s_jour", (-0.32 - u[4] / 2 + 0.004, 0.0084, 0.1 + u[5] / 2 - 0.004), (-0.32 + u[4] / 2 - 0.004, 0.0084, 0.1 + u[5] / 2 - 0.004), (-0.32 + u[4] / 2 - 0.004, 0.0084, 0.1 - u[5] / 2 + 0.004), (-0.32 - u[4] / 2 + 0.004, 0.0084, 0.1 - u[5] / 2 + 0.004), ""); pen(R, -0.05, 0, 0.2, 0.7); exec_chair(R, f, 0.0, 0.85, PI + 0.25); item(R, "корзина для бумаг", f, 0.95, 0, 0.1); bin_(R, 0, 0, 0, 0.115, 0.27)
    item(R, "накладные у окна выдачи", Fr(KX + 0.12, FL + 0.90, -6.35, W_), 0, 0.0, 0.0, 0.0, col=False); paper(R, 0, 0, 0.05, 0.1, "s_inv", 5)
    g = Fr(13.2, F, -6.25, 0.0); item(R, "стол сверки накладных", g); table(R, 1.4, 0.7, 0.75, "oak_x", PB); vchair(R, g, "fabric_navy", -0.3, -0.62, 0.1); vchair(R, g, "fabric_navy", 0.35, 0.62, PI - 0.15); item(R, "бумаги сверки", g, 0, 0.75, 0, col=False); paper(R, -0.3, 0, -0.08, PI + 0.1, "s_inv", 4); paper(R, 0.1, 0, 0.1, 0.2, "form", 3); [book(R, 0.5, 0.024 * k, 0.0, rnd.uniform(-.12, .12), m, t=0.024) for k, m in enumerate(("plastic_yellow", "hpl_navy", "plastic_yellow"))]
    [bookcase(R, A.st(r, "+x", z, 0.2), 0.9, 2.05, rnd, body="oak_x") for z in (-7.42, -6.48)]; safe(R, A.st(r, "+x", -5.62, 0.225), 0.5, 0.95, 0.45); item(R, "коробка на сейфе", A.st(r, "+x", -5.62, 0.225), 0, 0.95, 0, col=False); T.kbox(R, 0.32, 0.2, 0.28, rnd)
    wardrobe(R, A.st(r, "-z", 10.63, 0.28), 0.8, 2.05, "oak_x"); mfp(R, A.st(r, "+z", 15.35, 0.32)) if False else filing(R, A.st(r, "+z", 15.0, 0.3), 4)
    f = A.st(r, "+z", 11.4, 0.2); item(R, "тумба под остеклением", f); cab(R, 1.8, 0.72, 0.4, 4, WH, "oak_x", "oak_x"); kettle(R, f.f(0, 0.72, 0), 0.6, 0, 0, 0.4); item(R, "образцы на тумбе", f, 0, 0.72, 0, col=False)
    with at(R, (-0.55, 0, 0), 0.2): T.spin_filter(R, 0.06, 0.24, "powder_white")
    with at(R, (-0.2, 0, 0.02), -0.1): T.kbox(R, 0.24, 0.16, 0.24, rnd)
    A.ws(R, r, "+x", -4.95, "cal", 1.6, frame=None); clock(R, S, A.wl(r, "-x", -7.65 + 0.0, 2.2), 0, 0, 0); split(R, A.wl(r, "+x", -6.9, 2.42), 0, 0, 0); hooks(R, A.wl(r, "-z", 15.05, 1.7), 0, 0, 0, w=0.7) if False else None; A.ws(R, r, "-z", 10.62, "s_rules", 1.6, w=0.38) if False else None; A.exting(R, r, "-x", -4.62 + 0.0, "кабинета") if False else None
def build(ph, sg):
    L.SG = sg; L.SM = SM; L.rnd = random.Random(9); LAMPS.clear(); S = scan_load(ph, sorted(set(SCANS + O.SCANS))); rnd = random.Random(21); R = Room(); L.FL = F
    shell(R); structure(R); marks(R); racks(R, S, rnd); north(R, S, rnd); oils(R, S, rnd); front(R, S, rnd); O.shell(R, OF); L.FL = F; ceiling(R, OF); office(R, S, rnd); R.done(); return R, Room(), list(LAMPS)
def ceiling(R, r): A.ceil(R, r, *r.lamps, r.extra)
def blockers():
    Kk = Room(); Kk.item("склад снаружи"); Kk.e("concrete_int", -16, 16, 0.0, 0.18, -8, 8, 0); [Kk.box("powder_grey", (32.6, 0.05, 8.3), (0, (RI + roof(7.94)) / 2 + 0.09, s * 3.97), (s * 0.15, 0, 0), 0) for s in (-1, 1)]
    for x0, x1 in ((-16.1, X0 - 0.02), (X1 + 0.02, 16.1)): Kk.e("powder_grey", x0, x1, 0, 8.2, -8.1, 8.1, 0)
    Kk.e("powder_grey", -16.1, 16.1, 0, 7.0, Z1 + 0.02, 8.1, 0); Kk.wall("powder_grey", "x", -8.1, Z0 - 0.02, -16.1, 16.1, 0, 7.0, [(x - GW / 2, x + GW / 2, 0.19, GH) for x in GX] + [WE]); Kk.e("ground_", -45, 45, -0.4, -0.001, -45, 45, 0)
    T_ = 0.1; Kk.wall("powder_white", "z", KX + 0.012, KX + 0.09, Z0, KZ - 0.012, F, HT, [(*KD, F, F + HD), ISS]); Kk.wall("powder_white", "x", KZ - 0.09, KZ - 0.012, KX + 0.012, X1, F, HT, [WN]); Kk.e("powder_white", KX, X1, HT + 0.01, HT + 0.05, Z0, KZ, 0); Kk.e("powder_white", KX + 0.03, KX + 0.07, F + 0.02, F + HD, KD[0], KD[1], 0)
    return Kk.done()
PORTALS = [((x, (F + GH) / 2, Z0 - 0.03), (0, 0, 1), GW, GH - F) for x in GX] + [(((WE[0] + WE[1]) / 2, (WE[2] + WE[3]) / 2, Z0 - 0.02), (0, 0, 1), WE[1] - WE[0], WE[3] - WE[2])]
def inside(p):
    x, y, z = p; m = 0.0095
    if x > KX + 0.012 and z < KZ - 0.012: return y < HT - 0.05 and K[0] - 0.0102 < x < X1 + m and Z0 - m < z < K[3] + 0.0102 and y > F - 0.002 or y > HT + 0.054 and x < X1 + m and z > Z0 - 0.02 and y < roof(z) + 0.02
    if not (X0 - m < x < X1 + m and F - 0.002 < y < roof(z) + 0.02 and -8.001 < z < Z1 + m): return False
    if y < HT + 0.05 and x > KX + 0.0005 and z < KZ - 0.0005: return False
    return True
ZB = [(X0, F, Z0, -6.0, 6.9, Z1), (-6.0, F, Z0, 3.9, 6.9, Z1), (3.9, F, KZ, X1, 6.9, Z1), (3.9, F, Z0, KX, 6.9, KZ), (K[0], F, K[2], K[1], CL, K[3])]; ZONES = [dict(name=n, closed=n == "кабинет кладовщика", box=[float(v) for v in b], **(dict(eye=list(e)) if e else {})) for n, b, e in zip(("приёмка", "стеллажи", "масла", "комплектация", "кабинет кладовщика"), ZB, ((-9.0, 1.9, 0.3), (2.9, 1.9, 0.3), (7.6, 1.9, 0.5), (5.6, 1.9, -6.2), None))]      # eye — снимок отражений из прохода, а не изнутри стеллажа
_bx = np.array(ZB)
def zonev(p): c = (_bx[:, :3] + _bx[:, 3:]) / 2; h = (_bx[:, 3:] - _bx[:, :3]) / 2; d = np.maximum(np.abs(p[:, None] - c[None]) - h[None], 0).sum(2); d[:, 4] -= 1e-4; return d.argmin(1)
def zone(p): return int(zonev(np.asarray(p)[None])[0])
LM_MIN = 0.16; AVG_MATS = ("floor_shop",); COLBOX = ("поддон", "лестница", "шина", "тележка", "рохля", "штабелёр", "стенд рукавов", "весы", "бочка", "бак", "ящик", "стеллаж шин", "запчасти", "верхний ярус")
def retouch(n, a): return __import__("rm_canteen").retouch(n, a)
def grime(p, n):
    """Следы тележек, пятна масла на участке ГСМ, затёртость у стен."""
    k = np.ones(len(p), "f4"); fl = (n[:, 1] > 0.9) & (np.abs(p[:, 1] - F) < 0.02) & ~((p[:, 0] > KX) & (p[:, 2] < KZ)); x, z = p[:, 0], p[:, 2]; rs = np.random.RandomState(3)
    def ns(sc, seed):
        g = np.random.RandomState(seed).rand(64, 64).astype("f4"); u, v = (x / sc) % 64, (z / sc) % 64; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); G = lambda q, w: g[q % 64, w % 64]; return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b
    q = 0.55 * ns(1.9, 1) + 0.3 * ns(0.55, 2) + 0.15 * ns(0.17, 3); k *= np.where(fl, 0.88 + 0.20 * q, 1.0); w1 = 0.6 * ns(0.35, 4) + 0.4 * ns(0.11, 5)
    for a, b, r, s in [(8.4, 4.0, 0.5, 0.4), (9.3, 2.0, 0.45, 0.45), (10.0, -0.9, 0.5, 0.35), (13.6, 2.6, 0.5, 0.3)] + [(rs.uniform(-15, 14), rs.uniform(-7, 7), rs.uniform(0.05, 0.22), rs.uniform(0.15, 0.4)) for _ in range(40)]: d = np.hypot(x - a, z - b) / r + (w1 - 0.5) * 1.1; k *= np.where(fl, 1 - s * np.clip((1.0 - d) / 0.22, 0, 1), 1.0)
    for zc in (3.4, -0.6, -3.7):                                                       # колеи тележек в проходах
        for s in (-0.27, 0.27): t = np.abs(z - zc - s - 0.10 * np.sin(x * 0.7 + zc)); k *= np.where(fl & (x < 4.5), 1 - 0.12 * np.clip((0.07 - t) / 0.03, 0, 1) * (0.5 + w1), 1.0)
    for xc in GX:
        for s in (-0.8, 0.8): t = np.abs(x - xc - s - 0.05 * np.sin(z * 1.3 + xc)); k *= np.where(fl & (z < -4.0), 1 - 0.16 * np.clip((0.15 - t) / 0.05, 0, 1) * np.clip((-4.0 - z) / 1.5, 0, 1) * (0.5 + w1), 1.0)
    e = np.minimum(np.minimum(x - X0, X1 - x), Z1 - z); k *= np.where(fl, 1 - 0.20 * np.exp(-np.clip(e - 0.06, 0, 9) / 0.15), 1.0); w = (np.abs(n[:, 1]) < 0.2); y = p[:, 1] - F; k *= np.where(w, 1 - 0.14 * np.exp(-np.clip(y, 0, 9) / 0.2), 1.0); return np.clip(k, 0.2, 1.1)
_pt = dict(вход=(3.0, -7.6), комплектация=(4.0, -6.5), ряд_А=(-13.0, 4.3), ряд_Б=(-13.0, 0.3), ряд_В=(-13.0, -3.7), ряд_А2=(-1.0, 4.3), масла1=(7.0, 3.9), масла2=(11.5, 3.9), масла3=(7.0, 0.5), масла4=(11.5, 0.5), масла5=(7.0, -2.9), дверь_кабинета=(8.75, -5.1), окно_выдачи=(8.75, -6.6), кабинет=(11.0, -5.6), рукава=(-11.9, 6.9), приёмка=(-11.0, -4.3))
LEVELS = [("склад", F, (X0, X1, Z0, Z1), _pt, [])]
