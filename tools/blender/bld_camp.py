"""Комнаты вахтового городка «Ш» (Blender bpy): 20-футовые модули 6,06 × 2,44 × 2,8 м, вход — с торца из общего коридора (−x),
окно — в наружном торце (+x). Оболочка — одна модель (в игре — MultiMesh на весь городок), обстановка — отдельная модель
<имя>_int.glb (в игре показывается только вблизи). Мужские и женские туалеты и душевые — разные модули.
Координаты Godot: x вдоль модуля, y — вверх, z поперёк; y = 0 — грунт."""
import math, random
import bpy
from blib import *
from bld_int import (room_shell, bx, cy, _f, office_chair, chair, table, cabinet, plant, radiator, wall_clock, poster,
                     toilet, washbasin, shower, urinal, bench_locker, toilet_cabin)

PI = math.pi
L, W, Y0, Y1 = 3.03, 1.22, 0.2, 2.8
FLy = Y0 + 0.16
CEIL = 2.55
XI0, XI1, ZI0, ZI1 = -L + 0.07, L - 0.07, -W + 0.07, W - 0.07     # внутренние грани стен


def shell(G, C, P, kind, label, win="room"):
    """Оболочка модуля: опоры, пол, стены из профлиста снаружи и панелей внутри, дверь в торце (−x), окно в торце (+x), кровля."""
    body = P["panel"]
    for x in (-2.75, 0.0, 2.75):
        for sz in (-1, 1): G.e("support_block", P["concrete"], x - 0.2, x + 0.2, 0, Y0, sz * 0.95 - 0.2, sz * 0.95 + 0.2, 0.01)
    G.e("floor_under", P["steel"], -L, L, Y0, FLy, -W, W)
    dr = (-0.45, 0.45, FLy, 2.4)
    wo = (-0.6, 0.6, 1.05, 2.05) if win == "room" else (-0.35, 0.35, 1.9, 2.35)
    G.wall("wall_end", body, 'z', -L, -1, 0.07, -W, W, FLy, Y1, [dr])
    G.wall("wall_end", body, 'z', L, 1, 0.07, -W, W, FLy, Y1, [wo])
    for sz in (-1, 1): G.wall("wall_side", body, 'x', sz * W, sz, 0.07, -L, L, FLy, Y1)
    G.e("roof_sheet", body, -L, L, Y1 - 0.06, Y1, -W, W)
    # внутренняя отделка
    for (ax, c, sg, a0, a1, ops) in (('z', XI0, -1, ZI0, ZI1, [dr]), ('z', XI1, 1, ZI0, ZI1, [wo]), ('x', ZI0, -1, XI0, XI1, []), ('x', ZI1, 1, XI0, XI1, [])):
        lin = P["int_tile_wall"] if kind != "living" else P["int_plaster_paint"]
        G.wall("int_lining", lin, ax, c, -sg, 0.01, a0, a1, FLy, CEIL if kind == "living" else 2.0, ops)
        if kind != "living": G.wall("int_lining", P["int_plaster_paint"], ax, c, -sg, 0.01, a0, a1, 2.0, CEIL, ops)
    window(G, 'z', L, 1, *wo, mull=1 if win == "room" else 0, glass=P["glass"] if win == "room" else P["poly"], blind=0.0)
    door(G, 'z', -L, -1, *dr, P["int_wood_pine"] if kind == "living" else P["white"], name="door", hside=1)
    sign(G, C, label, (-L - 0.008, 2.2, 0.0), 0.9, 0.2, -PI / 2, P["white"], P["blue"] if kind in ("living", "laundry") else P["sky"], th=0.07, name="sign_room")
    return dr


def bed(G, P, pos, ry, rnd):
    """Кровать 2,0 × 0,8 м: деревянная рама со спинками, матрас со скруглениями, простыня, подушка, одеяло с отворотом."""
    f = _f(pos, ry); WD = P["int_wood_pine"]
    bx(G, "furn_bed_frame", WD, f, ry, (0.82, 0.18, 2.0), (0, 0.32, 0), bv=0.012)
    for z, h in ((-1.0, 0.85), (1.0, 0.6)):
        bx(G, "furn_bed_head", WD, f, ry, (0.86, h, 0.04), (0, h / 2, z), bv=0.015)
    for sx in (-1, 1):
        for sz in (-1, 1): cy(G, "furn_bed_leg", WD, f, (sx * 0.37, 0, sz * 0.95), (sx * 0.37, 0.25, sz * 0.95), 0.03, 20)
    bx(G, "furn_mattress", P["white"], f, ry, (0.78, 0.16, 1.94), (0, 0.49, 0), bv=0.05)
    bx(G, "furn_pillow", P["white"], f, ry, (0.6, 0.12, 0.38), (0, 0.62, -0.72), bv=0.055, rot=(0.15, 0, 0))
    bx(G, "furn_blanket", P["int_fabric"], f, ry, (0.82, 0.07, 1.4), (0, 0.6, 0.25), bv=0.03)
    bx(G, "furn_blanket_fold", P["white"], f, ry, (0.82, 0.075, 0.22), (0, 0.61, -0.42), bv=0.03)
    # тапочки у кровати
    for sx in (-0.08, 0.08):
        bx(G, "furn_slipper", rnd.choice((P["blue"], P["brown"], P["black"])), f, ry, (0.1, 0.05, 0.27), (0.5 + sx, 0.025, -0.2), bv=0.02)


def wardrobe(G, P, pos, ry, w=0.6):
    f = _f(pos, ry); WD = P["int_wood_light"]
    bx(G, "furn_wardrobe", WD, f, ry, (w, 2.0, 0.55), (0, 1.0, 0), bv=0.008)
    bx(G, "furn_wardrobe_door", WD, f, ry, (w - 0.02, 1.9, 0.02), (0, 1.0, -0.285), bv=0.006)
    cy(G, "furn_wardrobe_handle", P["stainless"], f, (w / 2 - 0.08, 0.9, -0.31), (w / 2 - 0.08, 1.2, -0.31), 0.009, 14)
    bx(G, "furn_wardrobe_mirror", P["glass"], f, ry, (w - 0.2, 1.2, 0.004), (0, 1.15, -0.297), bv=0.0)


def nightstand(G, P, pos, ry):
    f = _f(pos, ry); WD = P["int_wood_light"]
    bx(G, "furn_nightstand", WD, f, ry, (0.4, 0.55, 0.4), (0, 0.275, 0), bv=0.008)
    bx(G, "furn_nightstand_drawer", WD, f, ry, (0.36, 0.14, 0.02), (0, 0.44, -0.205), bv=0.005)
    cy(G, "furn_nightstand_knob", P["stainless"], f, (0, 0.44, -0.22), (0, 0.44, -0.235), 0.012, 16)
    cy(G, "furn_lamp_base", P["white"], f, (0.08, 0.55, 0.05), (0.08, 0.6, 0.05), 0.06, 28)
    cy(G, "furn_lamp_stem", P["stainless"], f, (0.08, 0.6, 0.05), (0.08, 0.85, 0.05), 0.008, 12)
    cy(G, "furn_lamp_shade", P["panel_beige"], f, (0.08, 0.82, 0.05), (0.08, 0.98, 0.05), 0.11, 32, r2=0.08)


def curtains(G, P, z0, z1, y0, y1, x):
    for k, (a, b) in enumerate(((z0, z0 + 0.35), (z1 - 0.35, z1))):
        n = 7
        for i in range(n):
            z = a + (b - a) * (i + 0.5) / n
            G.cyl("furn_curtain", P["int_fabric"], (x + (0.012 if i % 2 else -0.012), y0, z), (x + (0.012 if i % 2 else -0.012), y1, z), (b - a) / n * 0.62, 12)
    G.cyl("furn_curtain_rod", P["stainless"], (x, y1 + 0.04, z0 - 0.08), (x, y1 + 0.04, z1 + 0.08), 0.012, 14)


def room_living(G, C, P):
    """Жилая комната на двоих: две кровати вдоль длинных стен, шкафы у двери, тумбочки, стол у окна, стулья, холодильник,
    телевизор, кондиционер, шторы, коврик, полка, вешалка."""
    shell(G, C, P, "living", "Комната")
    I = collection("room_living_int"); H = Geo(I); rnd = random.Random(12)
    room_shell(H, P, XI0, XI1, ZI0, ZI1, FLy, CEIL, P["int_lino"], ceil="flat", light_step=4.0)
    for sz in (-1, 1):
        bed(H, P, (0.15, FLy, sz * 0.74), PI / 2, rnd)
        wardrobe(H, P, (-2.62, FLy, sz * 0.82), (PI / 2 if sz > 0 else -PI / 2) + PI, w=0.6)   # лицом в проход
        nightstand(H, P, (1.45, FLy, sz * 0.88), PI / 2)
        H.e("furn_shelf", P["int_wood_light"], -0.6, 0.8, FLy + 1.55, FLy + 1.57, sz * 0.95, sz * 1.15, 0.004)
        for i in range(4): H.box("furn_book", (P["red"], P["blue"], P["green"], P["yellow"])[i], (0.03, 0.22, 0.16), (-0.4 + i * 0.05 + (0.6 if sz > 0 else 0), FLy + 1.68, sz * 1.05), bv=0.003)
    table(H, P, (2.5, FLy, 0.0), PI / 2, w=0.9, d=0.6)
    for sz in (-1, 1): chair(H, P, (2.15, FLy, sz * 0.32), -PI / 2)
    cy(H, "furn_mug", P["white"], _f((2.6, FLy + 0.75, 0.2), 0), (0, 0, 0), (0, 0.1, 0), 0.04, 28)
    bx(H, "furn_fridge_small", P["white"], _f((-1.95, FLy, -0.85), 0.0), 0.0, (0.5, 0.85, 0.55), (0, 0.425, 0), bv=0.02)
    bx(H, "furn_tv", P["black"], _f((XI1 - 0.04, FLy, 0.82), -PI / 2), -PI / 2, (0.62, 0.38, 0.04), (0, 1.75, 0), bv=0.008)
    bx(H, "furn_tv_screen", P["lcd"], _f((XI1 - 0.062, FLy, 0.82), -PI / 2), -PI / 2, (0.58, 0.34, 0.004), (0, 1.75, 0), bv=0.0)
    bx(H, "furn_ac_indoor", P["white"], _f((XI1 - 0.12, FLy, 0.0), -PI / 2), -PI / 2, (0.8, 0.28, 0.22), (0, 2.0, 0), bv=0.04)
    curtains(H, P, -0.75, 0.75, 1.0, 2.1, XI1 - 0.07)
    radiator(H, P, (XI1 - 0.06, FLy, 0.0), -PI / 2, w=0.8)
    H.e("furn_rug", P["int_fabric"], -1.0, 1.4, FLy + 0.012, FLy + 0.02, -0.3, 0.3, 0.004)
    for i in range(3): cy(H, "furn_coat_hook", P["stainless"], _f((-2.95, FLy, -0.6 + i * 0.2), 0), (0, 1.7, 0), (0.06, 1.75, 0), 0.008, 10)
    bx(H, "furn_jacket", P["orange"], _f((-2.88, FLy, -0.4), -PI / 2), -PI / 2, (0.4, 0.7, 0.08), (0, 1.35, 0), bv=0.035)
    wall_clock(H, P, (0.15, FLy - 0.4, ZI1 - 0.01), 0.0)
    H.done()
    return dict(parts={"room_living_int": (I, (0, 0, 0))})


def room_wc(G, C, P, male):
    """Туалет: кабины из HPL с дверцами, раковины с зеркалами, писсуары с перегородками (муж.), сушилка, урна, вентиляция."""
    shell(G, C, P, "wc", "Туалет · М" if male else "Туалет · Ж", win="high")
    I = collection(("room_wc_m" if male else "room_wc_f") + "_int"); H = Geo(I)
    room_shell(H, P, XI0, XI1, ZI0, ZI1, FLy, CEIL, P["int_tile_floor"], ceil="flat", light_step=3.0)
    n = 3 if male else 4
    x0 = XI1 - n * 0.95
    for i in range(n):
        a = x0 + i * 0.95; b = a + 0.95
        toilet(H, P, ((a + b) / 2, FLy, ZI1 - 0.42), 0.0)
        toilet_cabin(H, P, a, b, -0.12, ZI1, FLy, -0.12)
        H.e("san_paper", P["white"], b - 0.09, b - 0.05, FLy + 0.72, FLy + 0.84, ZI1 - 0.9, ZI1 - 0.78, 0.01)
    for i, x in enumerate((-2.35, -1.6) if male else (-2.35, -1.6, -0.85)):
        washbasin(H, P, (x, FLy, ZI0 + 0.25), PI)
    if male:
        for x in (-2.4, -1.7):
            urinal(H, P, (x, FLy, ZI1 - 0.2), 0.0)
        H.e("san_urinal_screen", P["sky"], -2.06, -2.04, FLy + 0.55, FLy + 1.45, ZI1 - 0.45, ZI1, 0.004)
    bx(H, "san_dryer", P["white"], _f((XI0 + 0.02, FLy, -0.6), PI / 2), PI / 2, (0.28, 0.24, 0.16), (0, 1.25, 0), bv=0.03)
    cy(H, "san_bin", P["stainless"], _f((-2.7, FLy, -0.2), 0), (0, 0, 0), (0, 0.45, 0), 0.13, 28)
    H.done()
    return dict(parts={(("room_wc_m" if male else "room_wc_f") + "_int"): (I, (0, 0, 0))})


def room_shower(G, C, P, male):
    """Душевая: у входа раздевалка (скамья, крючки, зеркало, фен), три душевые кабины с матовыми дверцами, водонагреватель."""
    shell(G, C, P, "shower", "Душевая · М" if male else "Душевая · Ж", win="high")
    nm = ("room_shower_m" if male else "room_shower_f") + "_int"
    I = collection(nm); H = Geo(I)
    room_shell(H, P, XI0, XI1, ZI0, ZI1, FLy, CEIL, P["int_tile_antiskid"], ceil="flat", light_step=3.0)
    bench_locker(H, P, (-1.6, FLy, ZI0 + 0.25), PI, w=1.9)
    washbasin(H, P, (-2.5, FLy, ZI1 - 0.25), 0.0)
    H.e("san_partition", P["int_tile_wall"], -0.42, -0.35, FLy, FLy + 2.0, ZI0, ZI0 + 0.9, 0.004)
    for i in range(3):
        x = -0.3 + 1.0 * (i + 0.5) + 0.06 * i
        shower(H, P, (x, FLy, ZI1 - 0.5), 0.0, w=0.95, d=0.95)
    H.e("san_mat", P["rubber"], -2.7, -0.5, FLy + 0.012, FLy + 0.02, -0.35, 0.35, 0.004)
    cy(H, "san_heater", P["white"], _f((-2.8, FLy, 0.75), 0), (0, 1.9, 0), (0, 2.4, 0), 0.22, 32)
    cy(H, "san_heater_pipe", P["stainless"], _f((-2.8, FLy, 0.75), 0), (0, 1.5, 0), (0, 1.9, 0), 0.012, 12)
    for i, col in enumerate((P["blue"], P["white"], P["orange"])):
        bx(H, "san_towel", col, _f((-1.0 - i * 0.45, FLy, ZI0 + 0.04), PI), PI, (0.3, 0.55, 0.03), (0, 1.35, 0), bv=0.012)
    H.done()
    return dict(parts={nm: (I, (0, 0, 0))})


def room_laundry(G, C, P):
    """Прачечная: стиральные машины, сушильная машина, гладильная доска с утюгом, стеллаж с порошком, корзины."""
    shell(G, C, P, "laundry", "Прачечная", win="high")
    I = collection("room_laundry_int"); H = Geo(I)
    room_shell(H, P, XI0, XI1, ZI0, ZI1, FLy, CEIL, P["int_tile_floor"], ceil="flat", light_step=3.0)
    for i in range(4):
        x = -1.6 + i * 0.66
        f = _f((x, FLy, ZI1 - 0.33), 0.0)
        bx(H, "furn_washer", P["white"], f, 0.0, (0.6, 0.85, 0.6), (0, 0.425, 0), bv=0.02)
        cy(H, "furn_washer_door", P["stainless"], f, (0, 0.45, -0.3), (0, 0.45, -0.32), 0.19, 32)
        cy(H, "furn_washer_glass", P["glass_dark"], f, (0, 0.45, -0.321), (0, 0.45, -0.325), 0.15, 32)
        bx(H, "furn_washer_panel", P["panel_grey"], f, 0.0, (0.56, 0.08, 0.02), (0, 0.78, -0.305), bv=0.004)
        cy(H, "furn_washer_knob", P["steel"], f, (0.18, 0.78, -0.31), (0.18, 0.78, -0.33), 0.025, 20)
    for y in (0.4, 0.9, 1.4, 1.9): H.e("furn_rack_shelf", P["galv"], 1.3, 2.9, FLy + y, FLy + y + 0.02, ZI0 + 0.05, ZI0 + 0.45, 0.003)
    for i in range(5):
        bx(H, "furn_detergent", (P["orange"], P["blue"], P["green"], P["white"], P["red"])[i], _f((1.5 + i * 0.3, FLy + 0.92, ZI0 + 0.25), 0), 0, (0.2, 0.3, 0.14), (0, 0.15, 0), bv=0.02)
    H.e("furn_ironing", P["int_fabric"], -2.6, -1.4, FLy + 0.88, FLy + 0.9, ZI0 + 0.2, ZI0 + 0.55, 0.01)
    for x in (-2.4, -1.6): H.cyl("furn_ironing_leg", P["steel"], (x, FLy, ZI0 + 0.25), (x + 0.3, FLy + 0.88, ZI0 + 0.45), 0.012, 12)
    bx(H, "furn_iron", P["sky"], _f((-1.7, FLy + 0.9, ZI0 + 0.37), PI / 2), PI / 2, (0.12, 0.12, 0.26), (0, 0.06, 0), bv=0.03)
    for x in (-2.6, -2.1): cy(H, "furn_basket", P["panel_beige"], _f((x, FLy, 0.6), 0), (0, 0, 0), (0, 0.45, 0), 0.2, 28, r2=0.22)
    H.done()
    return dict(parts={"room_laundry_int": (I, (0, 0, 0))})


def room_wc_m(G, C): return room_wc(G, C, MT, True)
def room_wc_f(G, C): return room_wc(G, C, MT, False)
def room_shower_m(G, C): return room_shower(G, C, MT, True)
def room_shower_f(G, C): return room_shower(G, C, MT, False)
def room_living_fn(G, C): return room_living(G, C, MT)
def room_laundry_fn(G, C): return room_laundry(G, C, MT)
