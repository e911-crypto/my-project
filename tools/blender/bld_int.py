"""Интерьеры зданий (Blender bpy): высокополигональная мебель и оборудование — скруглённые кромки (фаска с сегментами),
плавные изгибы, цилиндры 24–32 сегмента; отделка — материалы int_* (в игре — фототекстуры Poly Haven).
Координаты Godot: x, y — вверх, z; фасад со входом здания смотрит в −z. Все функции мебели: pos — точка на полу, ry — поворот
(0 — «лицом» к −z), размеры в метрах."""
import math, random
from blib import *
from mathutils import Vector, Matrix

PI = math.pi
SEG = 28            # сегментов на окружность у мелких деталей
BV = 0.008          # стандартная фаска кромок мебели


def _f(pos, ry):
    """Перевод локальных координат предмета (x вправо, z назад от «лица») в координаты здания."""
    c, s = math.cos(ry), math.sin(ry)
    return lambda x, y, z: (pos[0] + x * c + z * s, pos[1] + y, pos[2] - x * s + z * c)


def bx(G, name, m, f, ry, size, p, bv=BV, rot=(0, 0, 0)):
    G.box(name, m, size, f(*p), (rot[0], rot[1] + ry, rot[2]), bv=bv)


def cy(G, name, m, f, a, b, r, seg=SEG, r2=None):
    G.cyl(name, m, f(*a), f(*b), r, seg, r2=r2)


# ---------------------------------------------------------------- отделка помещений
def room_shell(G, P, x0, x1, z0, z1, y_floor, y_ceil, floor_m, wall_m=None, ceil="grid", skirting=True, lights=True, light_step=2.5):
    """Пол, подвесной потолок «Армстронг» (сетка профилей) или гладкий, светильники 600×600, плинтус."""
    G.e("int_floor", floor_m, x0, x1, y_floor, y_floor + 0.012, z0, z1)
    yc = y_ceil
    if ceil == "grid":
        G.e("int_ceiling", P["int_plaster"], x0, x1, yc, yc + 0.015, z0, z1)
        u = x0 + 0.6
        while u < x1 - 0.05:
            G.e("int_ceiling_grid", P["white"], u - 0.012, u + 0.012, yc - 0.012, yc, z0, z1); u += 0.6
        v = z0 + 0.6
        while v < z1 - 0.05:
            G.e("int_ceiling_grid", P["white"], x0, x1, yc - 0.012, yc, v - 0.012, v + 0.012); v += 0.6
    elif ceil != "none":
        G.e("int_ceiling", P["int_plaster"], x0, x1, yc, yc + 0.015, z0, z1)
    if lights:
        nx = max(1, int(round((x1 - x0) / light_step))); nz = max(1, int(round((z1 - z0) / light_step)))
        for i in range(nx):
            for k in range(nz):
                x = x0 + (x1 - x0) * (i + 0.5) / nx; z = z0 + (z1 - z0) * (k + 0.5) / nz
                G.e("light_ceiling", P["lamp"], x - 0.29, x + 0.29, yc - 0.035, yc - 0.005, z - 0.29, z + 0.29, 0.004)
                LIGHTS.append((x, yc - 0.06, z))
                G.e("light_ceiling_frame", P["white"], x - 0.3, x + 0.3, yc - 0.03, yc, z - 0.3, z + 0.3, 0.004)
    if skirting:
        sk = P["wood"]
        for (a0, a1, b0, b1) in ((x0, x1, z0, z0 + 0.018), (x0, x1, z1 - 0.018, z1), (x0, x0 + 0.018, z0, z1), (x1 - 0.018, x1, z0, z1)):
            G.e("int_skirting", sk, a0, a1, y_floor, y_floor + 0.07, b0, b1, 0.003)


def partition(G, P, ax, c, a0, a1, y0, y1, doors=(), m=None, m2=None, t=0.1, door_h=2.1, door_m=None, signs=None, C=None):
    """Перегородка (гипсокартон, обе стороны окрашены) с дверными проёмами; двери — створки на петлях (открываются в игре)."""
    m = m or P["int_plaster_paint"]
    ops = [(u0, u1, y0, y0 + door_h) for (u0, u1) in doors]
    G.wall("int_partition", m, ax, c + t / 2, 1, t, a0, a1, y0, y1, ops)
    for k, (u0, u1) in enumerate(doors):
        door(G, ax, c + t / 2, 1, u0, u1, y0, y0 + door_h, door_m or P["int_wood_pine"], name="door_room", fm=P["white"], hside=1)
        # наличники с обеих сторон
        for sgn in (1, -1):
            n = c + sgn * (t / 2 + 0.008)
            G.w("door_casing", P["white"], ax, n - 0.008, n + 0.008, u0 - 0.07, u0, y0, y0 + door_h + 0.07)
            G.w("door_casing", P["white"], ax, n - 0.008, n + 0.008, u1, u1 + 0.07, y0, y0 + door_h + 0.07)
            G.w("door_casing", P["white"], ax, n - 0.008, n + 0.008, u0 - 0.07, u1 + 0.07, y0 + door_h, y0 + door_h + 0.07)
        if signs and C is not None and k < len(signs) and signs[k]:
            uc = (u0 + u1) / 2 + (u1 - u0) / 2 + 0.35
            ry = 0.0 if ax == 'x' else -PI / 2
            pos = (uc, y0 + 1.6, c - t / 2 - 0.012) if ax == 'x' else (c - t / 2 - 0.012, y0 + 1.6, uc)
            sign(G, C, signs[k], pos, 0.42, 0.16, PI + ry if ax == 'x' else ry + PI, P["white"], P["blue"], th=0.035, name="sign_room")


# ---------------------------------------------------------------- мебель (высокополигональная)
def office_chair(G, P, pos, ry, col=None):
    """Офисное кресло: пятилучевая крестовина с роликами, газлифт, сиденье и спинка со скруглениями, подлокотники."""
    f = _f(pos, ry); col = col or P["black"]; ST = P["steel"]
    for i in range(5):
        a = 2 * PI * i / 5
        e = (0.3 * math.sin(a), 0.07, 0.3 * math.cos(a))
        cy(G, "furn_chair_base", ST, f, (0, 0.08, 0), e, 0.018, 12)
        cy(G, "furn_chair_wheel", P["black"], f, (e[0] - 0.02, 0.03, e[2]), (e[0] + 0.02, 0.03, e[2]), 0.03, 16)
    cy(G, "furn_chair_gas", P["stainless"], f, (0, 0.08, 0), (0, 0.42, 0), 0.025, 20)
    bx(G, "furn_chair_seat", col, f, ry, (0.48, 0.08, 0.46), (0, 0.46, 0.0), bv=0.03)
    bx(G, "furn_chair_back", col, f, ry, (0.44, 0.52, 0.07), (0, 0.8, 0.24), bv=0.03, rot=(-0.12, 0, 0))
    bx(G, "furn_chair_back", ST, f, ry, (0.05, 0.3, 0.03), (0, 0.55, 0.25), bv=0.01, rot=(-0.3, 0, 0))
    for sx in (-1, 1):
        bx(G, "furn_chair_arm", P["black"], f, ry, (0.05, 0.03, 0.26), (sx * 0.25, 0.66, 0.02), bv=0.012)
        cy(G, "furn_chair_arm", P["black"], f, (sx * 0.25, 0.5, 0.08), (sx * 0.25, 0.65, 0.08), 0.014, 12)


def desk(G, P, pos, ry, w=1.4, d=0.7, top=None, pc=True, papers=True, rnd=None):
    """Письменный стол: столешница с закруглёнными кромками, тумба с ящиками и ручками, царга; монитор, клавиатура, мышь, телефон."""
    f = _f(pos, ry); top = top or P["int_wood_light"]; rnd = rnd or random.Random(1)
    h = 0.75
    bx(G, "furn_desk_top", top, f, ry, (w, 0.028, d), (0, h - 0.014, 0), bv=0.01)
    bx(G, "furn_desk_side", P["white"], f, ry, (0.025, h - 0.03, d - 0.04), (-w / 2 + 0.03, (h - 0.03) / 2, 0), bv=0.004)
    bx(G, "furn_desk_side", P["white"], f, ry, (0.42, h - 0.03, d - 0.04), (w / 2 - 0.23, (h - 0.03) / 2, 0), bv=0.004)
    bx(G, "furn_desk_modesty", P["white"], f, ry, (w - 0.48, 0.35, 0.018), (-0.21, h - 0.25, d / 2 - 0.04), bv=0.003)
    for k in range(3):
        y = 0.12 + k * 0.21
        bx(G, "furn_desk_drawer", P["white"], f, ry, (0.4, 0.19, 0.012), (w / 2 - 0.23, y, -d / 2 + 0.017), bv=0.004)
        cy(G, "furn_desk_handle", P["stainless"], f, (w / 2 - 0.3, y + 0.05, -d / 2 + 0.004), (w / 2 - 0.16, y + 0.05, -d / 2 + 0.004), 0.007, 10)
    if pc:
        # монитор 24": тонкая рамка, экран, ножка, основание
        bx(G, "furn_monitor", P["black"], f, ry, (0.56, 0.34, 0.03), (-0.1, h + 0.35, 0.18), bv=0.006)
        bx(G, "furn_monitor_screen", P["lcd"], f, ry, (0.53, 0.31, 0.004), (-0.1, h + 0.355, 0.163), bv=0.0)
        bx(G, "furn_monitor_stand", P["steel"], f, ry, (0.05, 0.16, 0.03), (-0.1, h + 0.1, 0.21), bv=0.006)
        bx(G, "furn_monitor_stand", P["steel"], f, ry, (0.24, 0.012, 0.18), (-0.1, h + 0.006, 0.19), bv=0.005)
        # клавиатура с клавишами
        bx(G, "furn_keyboard", P["black"], f, ry, (0.44, 0.018, 0.14), (-0.1, h + 0.009, -0.12), bv=0.004)
        for r in range(5):
            for k in range(14):
                bx(G, "furn_keys", P["steel"], f, ry, (0.022, 0.008, 0.02), (-0.1 - 0.19 + k * 0.029, h + 0.021, -0.17 + r * 0.025), bv=0.002)
        bx(G, "furn_mouse", P["black"], f, ry, (0.06, 0.03, 0.1), (0.22, h + 0.015, -0.1), bv=0.014)
        bx(G, "furn_pc", P["black"], f, ry, (0.18, 0.42, 0.4), (-w / 2 + 0.2, 0.22, 0.05), bv=0.008)
        bx(G, "furn_pc_led", P["lcd"], f, ry, (0.01, 0.01, 0.004), (-w / 2 + 0.2, 0.38, -0.152), bv=0.0)
    if papers:
        for i in range(rnd.randint(1, 3)):
            bx(G, "furn_paper", P["white"], f, ry, (0.21, 0.004 + 0.002 * i, 0.297), (0.42 - i * 0.02, h + 0.003 + 0.004 * i, 0.02 + i * 0.01), bv=0.0, rot=(0, rnd.uniform(-0.2, 0.2), 0))
        bx(G, "furn_phone", P["black"], f, ry, (0.18, 0.06, 0.2), (0.5, h + 0.03, 0.2), bv=0.02)
        cy(G, "furn_mug", P["white"], f, (0.3, h, 0.12), (0.3, h + 0.1, 0.12), 0.04, SEG)


def cabinet(G, P, pos, ry, w=0.8, h=1.9, d=0.4, glass=True, m=None):
    """Шкаф для документов: корпус, две створки (верх — стекло), ручки, папки на полках."""
    f = _f(pos, ry); m = m or P["int_wood_light"]
    bx(G, "furn_cabinet", m, f, ry, (w, h, d), (0, h / 2, 0), bv=0.006)
    for sx in (-1, 1):
        bx(G, "furn_cabinet_door", m, f, ry, (w / 2 - 0.01, h / 2 - 0.03, 0.018), (sx * w / 4, h / 4 + 0.01, -d / 2 - 0.005), bv=0.004)
        if glass:
            bx(G, "furn_cabinet_glass", P["glass"], f, ry, (w / 2 - 0.05, h / 2 - 0.08, 0.006), (sx * w / 4, 3 * h / 4, -d / 2 - 0.005), bv=0.0)
        cy(G, "furn_cabinet_handle", P["stainless"], f, (sx * 0.04, h / 2 - 0.25, -d / 2 - 0.03), (sx * 0.04, h / 2 - 0.1, -d / 2 - 0.03), 0.008, 10)
    if glass:
        cols = [P["blue"], P["red"], P["green"], P["yellow"], P["white"], P["sky"]]
        for r in range(2):
            y = h / 2 + 0.06 + r * (h / 4)
            for i in range(int((w - 0.1) / 0.075)):
                bx(G, "furn_folder", cols[(i + r) % 6], f, ry, (0.065, 0.3, 0.28), (-w / 2 + 0.08 + i * 0.075, y + 0.15, 0.0), bv=0.004)


def sofa(G, P, pos, ry, w=1.8, m=None):
    f = _f(pos, ry); m = m or P["int_leather"]
    bx(G, "furn_sofa_base", m, f, ry, (w, 0.22, 0.8), (0, 0.24, 0), bv=0.04)
    for i in range(2):
        bx(G, "furn_sofa_cushion", m, f, ry, (w / 2 - 0.2, 0.14, 0.62), ((i * 2 - 1) * (w / 4 - 0.1), 0.42, -0.04), bv=0.05)
        bx(G, "furn_sofa_back", m, f, ry, (w / 2 - 0.2, 0.46, 0.2), ((i * 2 - 1) * (w / 4 - 0.1), 0.62, 0.3), bv=0.06, rot=(-0.12, 0, 0))
    for sx in (-1, 1):
        bx(G, "furn_sofa_arm", m, f, ry, (0.18, 0.5, 0.8), (sx * (w / 2 - 0.09), 0.38, 0), bv=0.06)
        for sz in (-1, 1): cy(G, "furn_sofa_leg", P["steel"], f, (sx * (w / 2 - 0.1), 0.0, sz * 0.32), (sx * (w / 2 - 0.1), 0.13, sz * 0.32), 0.02, 14)


def table(G, P, pos, ry, w=1.2, d=0.8, h=0.75, top=None, legs="metal"):
    f = _f(pos, ry); top = top or P["int_wood_light"]
    bx(G, "furn_table_top", top, f, ry, (w, 0.03, d), (0, h - 0.015, 0), bv=0.012)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cy(G, "furn_table_leg", P["steel"], f, (sx * (w / 2 - 0.06), 0, sz * (d / 2 - 0.06)), (sx * (w / 2 - 0.06), h - 0.03, sz * (d / 2 - 0.06)), 0.022, 18)
            cy(G, "furn_table_foot", P["rubber"], f, (sx * (w / 2 - 0.06), 0, sz * (d / 2 - 0.06)), (sx * (w / 2 - 0.06), 0.012, sz * (d / 2 - 0.06)), 0.026, 18)


def chair(G, P, pos, ry, col=None):
    """Стул «Изо»: гнутый каркас, мягкие сиденье и спинка."""
    f = _f(pos, ry); col = col or P["int_fabric"]
    bx(G, "furn_chair_seat", col, f, ry, (0.44, 0.06, 0.42), (0, 0.46, 0), bv=0.02)
    bx(G, "furn_chair_back", col, f, ry, (0.42, 0.3, 0.05), (0, 0.78, 0.22), bv=0.02, rot=(-0.1, 0, 0))
    for sx in (-1, 1):
        cy(G, "furn_chair_frame", P["black"], f, (sx * 0.2, 0, -0.2), (sx * 0.2, 0.44, -0.2), 0.011, 12)
        cy(G, "furn_chair_frame", P["black"], f, (sx * 0.2, 0, 0.18), (sx * 0.2, 0.92, 0.26), 0.011, 12)
        cy(G, "furn_chair_frame", P["black"], f, (sx * 0.2, 0.43, -0.2), (sx * 0.2, 0.43, 0.2), 0.01, 12)


def plant(G, P, pos, h=1.1):
    """Комнатное растение в кашпо: кашпо — тело вращения, листья — изогнутые лепестки."""
    f = _f(pos, 0.0); rnd = random.Random(int(pos[0] * 10 + pos[2] * 7))
    cy(G, "furn_pot", P["white"], f, (0, 0, 0), (0, 0.32, 0), 0.14, SEG, r2=0.17)
    cy(G, "furn_soil", P["wood"], f, (0, 0.3, 0), (0, 0.31, 0), 0.16, SEG)
    for i in range(14):
        a = 2 * PI * i / 14 + rnd.uniform(-0.2, 0.2); L = h * rnd.uniform(0.45, 0.75)
        p1 = (0.08 * math.sin(a), 0.3 + L * 0.6, 0.08 * math.cos(a)); p2 = (0.3 * math.sin(a), 0.3 + L, 0.3 * math.cos(a))
        cy(G, "furn_leaf_stem", P["green"], f, (0, 0.31, 0), p1, 0.008, 8)
        G.box("furn_leaf", P["green"], (0.09, 0.012, 0.32), f(*p2), (0.5 * math.cos(a), a, 0.3 * math.sin(a)), bv=0.004)


def radiator(G, P, pos, ry, w=1.2):
    """Секционный радиатор под окном: секции со скруглениями, подводка труб."""
    f = _f(pos, ry); n = int(w / 0.08)
    for i in range(n):
        bx(G, "furn_radiator", P["white"], f, ry, (0.06, 0.55, 0.08), (-w / 2 + 0.04 + i * 0.08, 0.42, 0), bv=0.012)
    for y in (0.2, 0.64): cy(G, "furn_radiator_pipe", P["white"], f, (-w / 2 - 0.1, y, 0.02), (w / 2, y, 0.02), 0.012, 12)


def whiteboard(G, P, pos, ry, w=1.8, h=1.1, text_lines=4):
    f = _f(pos, ry)
    bx(G, "furn_board", P["white"], f, ry, (w, h, 0.02), (0, 1.5, 0), bv=0.004)
    bx(G, "furn_board_frame", P["stainless"], f, ry, (w + 0.03, 0.03, 0.03), (0, 1.5 + h / 2, 0), bv=0.006)
    bx(G, "furn_board_frame", P["stainless"], f, ry, (w + 0.03, 0.03, 0.03), (0, 1.5 - h / 2, 0), bv=0.006)
    bx(G, "furn_board_tray", P["stainless"], f, ry, (w * 0.6, 0.02, 0.06), (0, 1.5 - h / 2 - 0.03, -0.03), bv=0.004)
    for i in range(text_lines):
        bx(G, "furn_board_marks", P["blue"], f, ry, (w * 0.6 - 0.15 * i, 0.012, 0.002), (-0.1, 1.85 - i * 0.16, -0.011), bv=0.0)


def poster(G, P, pos, ry, w=0.6, h=0.85, col=None):
    f = _f(pos, ry)
    bx(G, "furn_poster", P["white"], f, ry, (w, h, 0.006), (0, 1.55, 0), bv=0.0)
    bx(G, "furn_poster_band", col or P["blue"], f, ry, (w - 0.04, h * 0.18, 0.007), (0, 1.55 + h * 0.36, 0), bv=0.0)
    for i in range(5):
        bx(G, "furn_poster_lines", P["steel"], f, ry, (w * 0.75, 0.012, 0.008), (0, 1.55 + h * 0.15 - i * 0.08, 0), bv=0.0)


def wall_clock(G, P, pos, ry):
    f = _f(pos, ry)
    cy(G, "furn_clock", P["white"], f, (0, 2.3, 0), (0, 2.3, -0.04), 0.16, 40)
    cy(G, "furn_clock_rim", P["black"], f, (0, 2.3, 0.0), (0, 2.3, -0.045), 0.17, 40)
    bx(G, "furn_clock_hands", P["black"], f, ry, (0.01, 0.11, 0.004), (0.02, 2.34, -0.048), bv=0.0, rot=(0, 0, -0.5))
    bx(G, "furn_clock_hands", P["black"], f, ry, (0.008, 0.08, 0.004), (-0.03, 2.3, -0.05), bv=0.0, rot=(0, 0, 1.2))


def toilet(G, P, pos, ry):
    """Унитаз с бачком: чаша — тело вращения со сплюснутым профилем, сиденье, крышка, кнопка слива."""
    f = _f(pos, ry); W = P["white"]
    cy(G, "san_toilet", W, f, (0, 0, 0.05), (0, 0.3, 0.05), 0.12, 32, r2=0.18)
    G.box("san_toilet_bowl", W, (0.36, 0.1, 0.46), f(0, 0.36, 0.0), (0, ry, 0), bv=0.05)
    G.box("san_toilet_seat", W, (0.37, 0.025, 0.45), f(0, 0.425, -0.01), (0, ry, 0), bv=0.012)
    bx(G, "san_toilet_tank", W, f, ry, (0.38, 0.36, 0.17), (0, 0.6, 0.24), bv=0.03)
    cy(G, "san_toilet_button", P["stainless"], f, (0, 0.785, 0.24), (0, 0.795, 0.24), 0.025, 20)


def washbasin(G, P, pos, ry, mirror=True):
    """Раковина с полупьедесталом, смеситель (изогнутый излив), зеркало, дозатор мыла."""
    f = _f(pos, ry); W = P["white"]
    bx(G, "san_basin", W, f, ry, (0.55, 0.14, 0.42), (0, 0.8, -0.1), bv=0.05)
    bx(G, "san_basin_in", P["int_tile_wall"], f, ry, (0.44, 0.02, 0.3), (0, 0.866, -0.12), bv=0.02)
    cy(G, "san_basin_ped", W, f, (0, 0.45, 0.1), (0, 0.73, 0.1), 0.09, 24, r2=0.11)
    cy(G, "san_tap", P["stainless"], f, (0, 0.87, 0.1), (0, 1.0, 0.1), 0.02, 20)
    tube_pts = [f(0, 1.0, 0.1), f(0, 1.04, 0.05), f(0, 1.02, -0.02), f(0, 0.97, -0.05)]
    for a, b in zip(tube_pts, tube_pts[1:]): G.cyl("san_tap", P["stainless"], a, b, 0.012, 16)
    bx(G, "san_tap_lever", P["stainless"], f, ry, (0.02, 0.015, 0.08), (0, 1.04, 0.13), bv=0.005)
    if mirror:
        bx(G, "san_mirror", P["glass"], f, ry, (0.5, 0.7, 0.006), (0, 1.5, 0.2), bv=0.0)
        bx(G, "san_mirror_frame", P["stainless"], f, ry, (0.52, 0.72, 0.004), (0, 1.5, 0.205), bv=0.0)
        bx(G, "san_soap", W, f, ry, (0.09, 0.18, 0.08), (0.36, 1.25, 0.17), bv=0.02)


def shower(G, P, pos, ry, w=0.95, d=0.95, door_m=None):
    """Душевая кабина: поддон, кафельные стенки, матовые дверцы (не прозрачные), лейка на штанге, смеситель, полка, крючок."""
    f = _f(pos, ry)
    bx(G, "san_shower_tray", P["white"], f, ry, (w, 0.08, d), (0, 0.04, 0), bv=0.02)
    bx(G, "san_shower_drain", P["stainless"], f, ry, (0.1, 0.004, 0.1), (0, 0.082, 0.1), bv=0.0)
    for sx in (-1, 1):
        bx(G, "san_shower_wall", P["int_tile_wall"], f, ry, (0.04, 2.05, d), (sx * (w / 2 + 0.02), 1.06, 0), bv=0.004)
    bx(G, "san_shower_wall", P["int_tile_wall"], f, ry, (w + 0.08, 2.05, 0.04), (0, 1.06, d / 2 + 0.02), bv=0.004)
    cy(G, "san_shower_bar", P["stainless"], f, (w / 2 - 0.15, 1.0, d / 2 - 0.04), (w / 2 - 0.15, 2.0, d / 2 - 0.04), 0.012, 16)
    cy(G, "san_shower_head", P["stainless"], f, (w / 2 - 0.15, 1.85, d / 2 - 0.09), (w / 2 - 0.15, 1.85, d / 2 - 0.12), 0.06, 28)
    cy(G, "san_shower_hose", P["stainless"], f, (w / 2 - 0.15, 1.85, d / 2 - 0.1), (w / 2 - 0.25, 1.05, d / 2 - 0.05), 0.008, 10)
    bx(G, "san_shower_mixer", P["stainless"], f, ry, (0.2, 0.06, 0.05), (0, 1.1, d / 2 - 0.02), bv=0.015)
    bx(G, "san_shower_shelf", P["stainless"], f, ry, (0.3, 0.015, 0.12), (-w / 4, 1.3, d / 2 - 0.06), bv=0.004)
    for i, col in enumerate((P["blue"], P["white"], P["green"])):
        cy(G, "san_shower_bottle", col, f, (-w / 4 - 0.08 + i * 0.08, 1.31, d / 2 - 0.06), (-w / 4 - 0.08 + i * 0.08, 1.5, d / 2 - 0.06), 0.028, 20)
    # матовые раздвижные дверцы (с алюминиевым профилем)
    dm = door_m or P["poly"]
    for sx in (-1, 1):
        bx(G, "san_shower_door", dm, f, ry, (w / 2 + 0.02, 1.9, 0.008), (sx * w / 4, 1.03, -d / 2 + (0.0 if sx < 0 else 0.025)), bv=0.0)
    for y in (0.09, 1.98):
        bx(G, "san_shower_profile", P["stainless"], f, ry, (w + 0.08, 0.03, 0.05), (0, y, -d / 2 + 0.012), bv=0.004)
    cy(G, "san_shower_handle", P["stainless"], f, (0.05, 0.9, -d / 2 - 0.02), (0.05, 1.25, -d / 2 - 0.02), 0.01, 14)


def urinal(G, P, pos, ry):
    f = _f(pos, ry)
    G.box("san_urinal", P["white"], (0.36, 0.6, 0.32), f(0, 0.85, 0.12), (0, ry, 0), bv=0.08)
    bx(G, "san_urinal_in", P["int_tile_wall"], f, ry, (0.26, 0.45, 0.04), (0, 0.85, -0.03), bv=0.03)
    cy(G, "san_urinal_flush", P["stainless"], f, (0, 1.2, 0.25), (0, 1.35, 0.25), 0.02, 16)


def bench_locker(G, P, pos, ry, w=1.5):
    """Скамья раздевалки на металлокаркасе с крючками над ней."""
    f = _f(pos, ry)
    bx(G, "san_bench", P["int_wood_light"], f, ry, (w, 0.04, 0.35), (0, 0.45, 0), bv=0.01)
    for sx in (-1, 1):
        for sz in (-1, 1): cy(G, "san_bench_leg", P["steel"], f, (sx * (w / 2 - 0.08), 0, sz * 0.13), (sx * (w / 2 - 0.08), 0.43, sz * 0.13), 0.016, 14)
    bx(G, "san_hook_rail", P["int_wood_light"], f, ry, (w, 0.1, 0.02), (0, 1.65, 0.2), bv=0.006)
    for i in range(int(w / 0.25)):
        cy(G, "san_hook", P["stainless"], f, (-w / 2 + 0.15 + i * 0.25, 1.65, 0.19), (-w / 2 + 0.15 + i * 0.25, 1.7, 0.1), 0.008, 10)


def toilet_cabin(G, P, x0, x1, z0, z1, y0, door_side_z, h=2.0):
    """Кабина санузла из HPL-панелей: боковые стенки, дверца на петлях (в игре открывается), ножки из нержавейки."""
    m = P["sky"]
    for x in (x0, x1):
        G.e("san_cabin_wall", m, x - 0.013, x + 0.013, y0 + 0.15, y0 + h, z0, z1, 0.004)
        for z in (z0 + 0.1, door_side_z): cy(G, "san_cabin_leg", P["stainless"], _f((0, 0, 0), 0), (x, y0, z), (x, y0 + 0.15, z), 0.02, 16)
    door(G, 'x', door_side_z + 0.06, -1, x0 + 0.02, x1 - 0.02, y0 + 0.15, y0 + h, m, name="door_cabin", fm=P["stainless"], hside=1)


# ================================================================ наполнение помещений
def r_office(G, P, x0, x1, z0, z1, y, n=2, boss=False, rnd=None, win_side=-1):
    """Кабинет: столы с ПК у окон, кресла, шкафы у перегородки, стулья для посетителей, растение, часы, плакат."""
    rnd = rnd or random.Random(int(x0 * 13 + z0 * 7 + y))
    W = x1 - x0; zc = (z0 + z1) / 2
    zw = z0 + 0.55 if win_side < 0 else z1 - 0.55          # стол у стены с окнами
    if boss:
        xm = (x0 + x1) / 2
        desk(G, P, (xm, y, zw + (0.4 if win_side < 0 else -0.4)), 0.0 if win_side < 0 else PI, w=1.8, d=0.85, top=P["int_wood_pine"], rnd=rnd)
        office_chair(G, P, (xm, y, zw + (1.15 if win_side < 0 else -1.15)) if False else (xm, y, zw), PI if win_side < 0 else 0.0, P["int_leather"])
        table(G, P, (xm, y, zc + 0.6 * -win_side), PI / 2, w=1.8, d=0.8, top=P["int_wood_pine"])
        for sx in (-1, 1):
            for k in range(2): chair(G, P, (xm + sx * 0.65, y, zc + 0.6 * -win_side + (k - 0.5) * 0.8), -sx * PI / 2)
        cabinet(G, P, (x0 + 0.25, y, zc - 0.5), PI / 2, w=0.9); cabinet(G, P, (x0 + 0.25, y, zc + 0.5), PI / 2, w=0.9)
        G.e("furn_flag_pole", P["stainless"], x1 - 0.4, x1 - 0.38, y, y + 2.1, zw - 0.01, zw + 0.01)
        G.e("furn_flag", P["sky"], x1 - 0.38, x1 - 0.37, y + 1.3, y + 2.05, zw, zw + 0.5)
    else:
        for i in range(n):
            xc = x0 + W * (i + 0.5) / n
            desk(G, P, (xc, y, zw + (0.38 if win_side < 0 else -0.38)), 0.0 if win_side < 0 else PI, w=min(1.4, W / n - 0.2), rnd=rnd)
            office_chair(G, P, (xc - 0.1, y, zw + (0.95 if win_side < 0 else -0.95)), PI if win_side < 0 else 0.0)
        far = z1 - 0.25 if win_side < 0 else z0 + 0.25
        for k in range(max(1, int(W / 1.0)) - 1):
            cabinet(G, P, (x0 + 0.5 + k * 0.9, y, far), 0.0 if win_side > 0 else PI, w=0.85, glass=bool(k % 2 == 0))
    chair(G, P, (x1 - 0.35, y, zc), -PI / 2); plant(G, P, (x1 - 0.35, y, zw + (0.3 if win_side < 0 else -0.3)))
    wall_clock(G, P, ((x0 + x1) / 2, y + 0.0, (z1 - 0.012) if win_side < 0 else (z0 + 0.012)), 0.0 if win_side < 0 else PI)
    poster(G, P, (x0 + 0.012, y, zc), -PI / 2, col=rnd.choice((P["blue"], P["green"], P["red"])))


def r_briefing(G, P, C, x0, x1, z0, z1, y):
    """Нарядная: ряды стульев лицом к столу мастера и экрану, доска нарядов, табло, стенды ОТ."""
    zc = (z0 + z1) / 2
    table(G, P, (x0 + 1.1, y, zc), PI / 2, w=1.6, d=0.7, top=P["int_wood_pine"]); office_chair(G, P, (x0 + 0.5, y, zc), -PI / 2)
    whiteboard(G, P, (x0 + 0.015, y, zc), -PI / 2, w=2.6, h=1.2)
    G.e("furn_tv", P["black"], x0 + 0.02, x0 + 0.08, y + 2.0, y + 2.75, z0 + 0.6, z0 + 1.9, 0.01); G.e("furn_tv_screen", P["lcd"], x0 + 0.08, x0 + 0.085, y + 2.04, y + 2.71, z0 + 0.64, z0 + 1.86)
    for r in range(4):
        for k in range(int((z1 - z0 - 1.0) / 0.55)):
            chair(G, P, (x0 + 2.6 + r * 1.05, y, z0 + 0.7 + k * 0.55), -PI / 2, P["blue"])
    for i in range(3): poster(G, P, (x0 + 3.0 + i * 2.0, y, z1 - 0.012), 0.0, col=(P["red"], P["yellow"], P["green"])[i])
    sign(G, C, "НАРЯДНАЯ · ПЛАН РАБОТ НА СМЕНУ", (x0 + 0.02, y + 2.95, zc + 1.4), 2.4, 0.22, -PI / 2, P["blue"], P["white"], th=0.09, name="sign_room")


def r_toilet(G, P, C, x0, x1, z0, z1, y, male=True):
    """Санузел: кафель пол и стены, кабины с дверцами, раковины с зеркалами, писсуар (муж.), сушилка, урна."""
    for (ax, c, sg, a0, a1) in (('z', x0, -1, z0, z1), ('z', x1, 1, z0, z1)):
        G.wall("int_lining", P["int_tile_wall"], ax, c, -sg, 0.012, a0, a1, y, y + 2.1)
    G.e("int_lining", P["int_tile_wall"], x0, x1, y, y + 2.1, z1 - 0.012, z1)
    n = 2
    for i in range(n):
        cx0 = x0 + 0.05 + i * ((x1 - x0 - 0.1) / n); cx1 = cx0 + (x1 - x0 - 0.1) / n
        toilet(G, P, ((cx0 + cx1) / 2, y, z1 - 0.45), 0.0)
        toilet_cabin(G, P, cx0, cx1, z1 - 1.3, z1 - 0.02, y, z1 - 1.3)
    xs = [x0 + 0.45, x0 + 1.15] if (x1 - x0) > 1.8 else [x0 + 0.45]
    for x in xs: washbasin(G, P, (x, y, z0 + 0.3), PI)
    if male: urinal(G, P, (x1 - 0.3, y, z0 + 0.25), PI)
    bx(G, "san_dryer", P["white"], _f((x1 - 0.02, y, (z0 + z1) / 2), -PI / 2), -PI / 2, (0.28, 0.24, 0.16), (0, 1.25, 0), bv=0.03)
    cy(G, "san_bin", P["stainless"], _f((x0 + 1.6, y, z0 + 0.25), 0), (0, 0, 0), (0, 0.45, 0), 0.13, 24)


def r_kitchenette(G, P, x0, x1, z0, z1, y):
    """Комната приёма пищи и отдыха: стол, стулья, диван, холодильник, микроволновка, чайник, кулер, телевизор."""
    zc = (z0 + z1) / 2
    table(G, P, (x0 + 1.6, y, zc), 0.0, w=1.6, d=0.9)
    for sx in (-1, 1):
        for k in (-1, 1): chair(G, P, (x0 + 1.6 + k * 0.45, y, zc + sx * 0.7), 0.0 if sx > 0 else PI)
    sofa(G, P, (x1 - 1.3, y, z1 - 0.5), PI, w=2.0)
    table(G, P, (x1 - 1.3, y, z1 - 1.4), 0.0, w=1.0, d=0.55, h=0.45)
    G.e("furn_counter", P["white"], x0 + 0.02, x0 + 0.62, y, y + 0.88, z0 + 0.6, z0 + 2.6, 0.006)
    G.e("furn_counter_top", P["int_granite"], x0 + 0.02, x0 + 0.65, y + 0.88, y + 0.92, z0 + 0.58, z0 + 2.62, 0.006)
    bx(G, "furn_microwave", P["black"], _f((x0 + 0.33, y + 0.92, z0 + 1.1), -PI / 2), -PI / 2, (0.48, 0.28, 0.36), (0, 0.14, 0), bv=0.015)
    cy(G, "furn_kettle", P["white"], _f((x0 + 0.33, y + 0.92, z0 + 1.7), 0), (0, 0, 0), (0, 0.22, 0), 0.08, 28, r2=0.07)
    bx(G, "furn_fridge", P["white"], _f((x0 + 0.35, y, z0 + 3.1), -PI / 2), -PI / 2, (0.6, 1.8, 0.62), (0, 0.9, 0), bv=0.03)
    G.e("furn_tv", P["black"], x1 - 0.06, x1 - 0.02, y + 1.3, y + 1.9, zc - 0.55, zc + 0.55, 0.01)
    G.e("furn_tv_screen", P["lcd"], x1 - 0.065, x1 - 0.06, y + 1.33, y + 1.87, zc - 0.52, zc + 0.52)
    plant(G, P, (x1 - 0.3, y, z0 + 0.4))


def r_archive(G, P, x0, x1, z0, z1, y):
    """Архив: металлические стеллажи с архивными коробками."""
    rnd = random.Random(5)
    for k in range(int((x1 - x0 - 1.0) / 1.2)):
        x = x0 + 0.8 + k * 1.2
        for lev in range(5):
            G.e("furn_rack_shelf", P["galv"], x - 0.25, x + 0.25, y + 0.1 + lev * 0.42, y + 0.12 + lev * 0.42, z0 + 0.3, z1 - 0.8, 0.003)
            zz = z0 + 0.35
            while zz < z1 - 1.0:
                wd = rnd.uniform(0.1, 0.14)
                bx(G, "furn_archive_box", P["panel_beige"], _f((x, y + 0.12 + lev * 0.42, zz + wd / 2), 0), 0, (0.32, 0.3, wd - 0.006), (0, 0.15, 0), bv=0.006)
                zz += wd
        for (dx, z) in ((-0.25, z0 + 0.3), (0.25, z0 + 0.3), (-0.25, z1 - 0.8), (0.25, z1 - 0.8)):
            G.e("furn_rack_post", P["steel"], x + dx - 0.015, x + dx + 0.015, y, y + 2.2, z - 0.015, z + 0.015)


def r_electrical(G, P, x0, x1, z0, z1, y):
    """Электрощитовая / серверная: шкафы с дверцами, индикаторы, кабельные лотки, коврик диэлектрический."""
    for k in range(int((x1 - x0 - 0.4) / 0.85)):
        x = x0 + 0.6 + k * 0.85
        bx(G, "furn_el_cabinet", P["panel_grey"], _f((x, y, z1 - 0.35), PI), PI, (0.8, 2.0, 0.5), (0, 1.0, 0), bv=0.008)
        for i in range(6):
            cy(G, "furn_el_led", (P["lcd"], P["lamp_red"], P["lamp_amber"])[i % 3], _f((x, y, z1 - 0.6), 0), (-0.25 + i * 0.1, 1.7, 0), (-0.25 + i * 0.1, 1.7, -0.012), 0.012, 16)
        cy(G, "furn_el_handle", P["black"], _f((x, y, z1 - 0.6), 0), (0.3, 1.0, 0), (0.3, 1.0, -0.03), 0.015, 16)
    G.e("furn_cable_tray", P["galv"], x0, x1, y + 2.6, y + 2.65, z1 - 0.5, z1 - 0.2, 0.004)
    G.e("furn_mat", P["rubber"], x0 + 0.3, x1 - 0.3, y, y + 0.012, z1 - 1.6, z1 - 0.7, 0.004)


def r_medical(G, P, C, x0, x1, z0, z1, y):
    """Медпункт (предсменный осмотр): кушетка, ширма, шкаф с лекарствами, стол медика с ПК, тонометр, алкотестер, весы, раковина."""
    zc = (z0 + z1) / 2
    bx(G, "furn_couch", P["int_leather"], _f((x1 - 0.45, y, zc + 0.5), PI / 2), PI / 2, (1.9, 0.12, 0.65), (0, 0.6, 0), bv=0.03)
    for dz in (-0.85, 0.85):
        for dx in (-0.25, 0.25): cy(G, "furn_couch_leg", P["stainless"], _f((x1 - 0.45 + dx, y, zc + 0.5 + dz), 0), (0, 0, 0), (0, 0.55, 0), 0.02, 16)
    for i in range(3):
        G.e("furn_screen", P["white"], x1 - 1.0 - i * 0.02, x1 - 0.98 - i * 0.02, y + 0.15, y + 1.8, zc - 0.9 + i * 0.55, zc - 0.4 + i * 0.55, 0.004)
    cabinet(G, P, (x0 + 0.25, y, zc), -PI / 2, w=0.9, m=P["white"])
    desk(G, P, ((x0 + x1) / 2 - 0.6, y, z0 + 0.95), 0.0, w=1.3)
    office_chair(G, P, ((x0 + x1) / 2 - 0.7, y, z0 + 1.6), PI)
    chair(G, P, ((x0 + x1) / 2 + 0.4, y, z0 + 1.1), -PI / 2)
    bx(G, "furn_tonometer", P["white"], _f(((x0 + x1) / 2 - 0.3, y + 0.75, z0 + 0.8), 0), 0, (0.14, 0.08, 0.12), (0, 0.04, 0), bv=0.02)
    bx(G, "furn_breathalyzer", P["yellow"], _f(((x0 + x1) / 2 - 0.1, y + 0.75, z0 + 0.8), 0), 0, (0.06, 0.16, 0.04), (0, 0.08, 0), bv=0.015)
    bx(G, "furn_scales", P["white"], _f((x0 + 0.6, y, z1 - 0.5), 0), 0, (0.32, 0.04, 0.32), (0, 0.02, 0), bv=0.012)
    washbasin(G, P, (x1 - 0.4, y, z0 + 0.3), PI)
    sign(G, C, "МЕДПУНКТ · ПРЕДСМЕННЫЙ ОСМОТР", (x0 + 0.02, y + 2.3, zc), 2.0, 0.2, -PI / 2, P["white"], P["red"], th=0.08, name="sign_room")


def r_conference(G, P, x0, x1, z0, z1, y):
    zc = (z0 + z1) / 2; L = x1 - x0 - 2.0
    bx(G, "furn_conf_table", P["int_wood_pine"], _f(((x0 + x1) / 2, y, zc), 0), 0, (L, 0.04, 1.2), (0, 0.74, 0), bv=0.015)
    for k in range(3): bx(G, "furn_conf_leg", P["steel"], _f((x0 + 1.0 + L * (k + 0.5) / 3, y, zc), 0), 0, (0.08, 0.72, 0.8), (0, 0.36, 0), bv=0.01)
    n = int(L / 0.75)
    for i in range(n):
        x = x0 + 1.0 + L * (i + 0.5) / n
        for sz in (-1, 1): office_chair(G, P, (x, y, zc + sz * 0.95), 0.0 if sz < 0 else PI)
    G.e("furn_tv", P["black"], x0 + 0.02, x0 + 0.08, y + 1.1, y + 2.1, zc - 0.9, zc + 0.9, 0.01)
    G.e("furn_tv_screen", P["lcd"], x0 + 0.08, x0 + 0.085, y + 1.14, y + 2.06, zc - 0.86, zc + 0.86)
    plant(G, P, (x1 - 0.35, y, z0 + 0.35)); plant(G, P, (x1 - 0.35, y, z1 - 0.35))


def r_lobby(G, P, C, x0, x1, z0, z1, y):
    """Вестибюль: стойка вахтёра, стенды, план эвакуации, огнетушители, диван для посетителей, растения."""
    G.e("furn_reception", P["int_wood_pine"], x1 - 1.6, x1 - 0.2, y, y + 1.05, z0 + 0.4, z0 + 1.0, 0.01)
    G.e("furn_reception_top", P["int_granite"], x1 - 1.65, x1 - 0.15, y + 1.05, y + 1.09, z0 + 0.35, z0 + 1.05, 0.006)
    office_chair(G, P, (x1 - 0.9, y, z0 + 0.25), 0.0)
    bx(G, "furn_monitor", P["black"], _f((x1 - 0.9, y + 0.75, z0 + 0.6), PI), PI, (0.5, 0.3, 0.03), (0, 0.3, 0), bv=0.006)
    sofa(G, P, (x0 + 1.2, y, z0 + 0.5), 0.0, w=1.8)
    plant(G, P, (x0 + 0.3, y, z0 + 0.3)); plant(G, P, (x1 - 0.3, y, -1.2))
    for i in range(2): poster(G, P, (x0 + 0.6 + i * 1.6, y, z0 + 0.012), PI, w=1.2, h=0.9, col=(P["green"], P["red"])[i])
    extinguisher(G, (x0 + 0.15, y, -1.1))


def abk_interior(G, C, P):
    """АБК: 2 этажа, коридор вдоль здания, 22 помещения, внутренняя двухмаршевая лестница."""
    Y1, Y2 = 0.4, 3.4; H = 2.84
    LIN = P["int_lino_old"]; LAM = P["int_laminate"]
    # перекрытие между этажами с проёмом над лестницей
    G.e("int_slab", P["concrete"], -14.85, -2.45, 3.25, 3.4, -5.85, 5.85); G.e("int_slab", P["concrete"], 2.45, 14.85, 3.25, 3.4, -5.85, 5.85)
    G.e("int_slab", P["concrete"], -2.45, 2.45, 3.25, 3.4, -5.85, 1.3)
    # внутренняя отделка наружных стен (оба этажа)
    for y0, y1 in ((Y1, 3.25), (Y2, 6.25)):
        for (ax, c, sg, a0, a1) in (('x', -5.85, -1, -14.85, 14.85), ('x', 5.85, 1, -14.85, 14.85), ('z', -14.85, -1, -5.85, 5.85), ('z', 14.85, 1, -5.85, 5.85)):
            G.wall("int_lining", P["int_plaster_paint"], ax, c, -sg, 0.01, a0, a1, y0, y1)
    # ---------------- 1 этаж
    rooms1_front = [(-14.85, -5.0, "brief"), (-5.0, -2.5, "office1"), (-2.5, 2.5, "lobby"), (2.5, 7.5, "office2"), (7.5, 10.0, "office1b"), (10.0, 14.85, "med")]
    rooms1_back = [(-14.85, -7.5, "archive"), (-7.5, -5.0, "wc_m"), (-5.0, -2.5, "wc_f"), (-2.5, 2.5, "stair"), (2.5, 10.0, "rest"), (10.0, 14.85, "elec")]
    rooms2_front = [(-14.85, -10.0, "boss"), (-10.0, -7.5, "office1"), (-7.5, -2.5, "office3"), (-2.5, 2.5, "office2"), (2.5, 7.5, "office2"), (7.5, 14.85, "office3")]
    rooms2_back = [(-14.85, -7.5, "conf"), (-7.5, -2.5, "office2"), (-2.5, 2.5, "stair2"), (2.5, 10.0, "office3"), (10.0, 12.5, "wc_m"), (12.5, 14.85, "elec")]
    names = {1: {"brief": "Нарядная", "office1": "Горный мастер", "office2": "Отдел кадров", "office1b": "Механик", "med": "Медпункт",
                 "archive": "Архив", "wc_m": "Санузел М", "wc_f": "Санузел Ж", "rest": "Комната приёма пищи", "elec": "Электрощитовая"},
             2: {"boss": "Начальник участка", "office1": "Приёмная", "office3": "Технический отдел", "office2": "Бухгалтерия", "conf": "Конференц-зал",
                 "wc_m": "Санузел", "elec": "Серверная"}}
    names2_extra = {(2.5, 7.5): "Отдел ОТ и ПБ", (7.5, 14.85): "Маркшейдерский отдел", (-7.5, -2.5, "b"): "Отдел снабжения", (2.5, 10.0, "b"): "Энергомеханическая служба"}
    for fl, Y, front, back in ((1, Y1, rooms1_front, rooms1_back), (2, Y2, rooms2_front, rooms2_back)):
        yc = Y + H
        # коридор
        room_shell(G, P, -14.85, 14.85, -0.9, 0.9, Y, yc, LIN, light_step=3.0)
        for side, rooms in ((-1, front), (1, back)):
            z0, z1 = (-5.85, -0.95) if side < 0 else (0.95, 5.85)
            doors = []; signs = []
            for (a, b, kind) in rooms:
                if kind in ("lobby", "stair", "stair2"): continue
                du = (b - 1.15, b - 0.25) if side < 0 else (a + 0.25, a + 1.15)
                doors.append(du)
                nm = names[fl].get(kind, kind)
                if fl == 2 and (a, b) in names2_extra and side < 0: nm = names2_extra[(a, b)]
                if fl == 2 and (a, b, "b") in names2_extra and side > 0: nm = names2_extra[(a, b, "b")]
                signs.append(nm)
            # стена коридора: проёмы — двери; у вестибюля и лестницы — открытые проёмы
            opens = [(a, b) for (a, b, k) in rooms if k in ("lobby", "stair", "stair2")]
            ops = [(u0, u1, Y, Y + 2.1) for (u0, u1) in doors] + [(a + 0.05, b - 0.05, Y, yc) for (a, b) in opens]
            c = -0.9 if side < 0 else 0.9
            G.wall("int_partition", P["int_plaster_paint"], 'x', c + 0.05, 1, 0.1, -14.85, 14.85, Y, yc, ops)
            for k, (u0, u1) in enumerate(doors):
                door(G, 'x', c + 0.05, 1, u0, u1, Y, Y + 2.1, P["int_wood_pine"], name="door_room", fm=P["white"], hside=1 if side < 0 else -1)
                for sgn in (1, -1):
                    n = c + sgn * 0.058
                    G.w("door_casing", P["white"], 'x', n - 0.008, n + 0.008, u0 - 0.07, u0, Y, Y + 2.17)
                    G.w("door_casing", P["white"], 'x', n - 0.008, n + 0.008, u1, u1 + 0.07, Y, Y + 2.17)
                    G.w("door_casing", P["white"], 'x', n - 0.008, n + 0.008, u0 - 0.07, u1 + 0.07, Y + 2.1, Y + 2.17)
                up = u1 + 0.35 if side < 0 else u0 - 0.35
                sign(G, C, signs[k], (up, Y + 1.65, c - side * 0.062), 0.5, 0.16, 0.0 if side > 0 else PI, P["white"], P["blue"], th=0.032, name="sign_room")
            # перегородки между помещениями
            for (a, b, kind) in rooms[:-1]:
                G.wall("int_partition", P["int_plaster_paint"], 'z', b + 0.05, 1, 0.1, z0, z1, Y, yc)
            for (a, b, kind) in rooms:
                x0, x1 = a + (0.05 if a > -14.8 else 0.0), b - (0.05 if b < 14.8 else 0.0)
                fm = {"wc_m": P["int_tile_floor"], "wc_f": P["int_tile_floor"], "lobby": P["int_granite"], "stair": P["int_granite"], "stair2": P["int_lino_old"],
                      "elec": P["int_concrete_paint"], "archive": P["int_lino_old"], "med": P["int_lino"], "rest": P["int_lino"], "brief": P["int_lino"]}.get(kind, LAM)
                if kind == "stair2":
                    room_shell(G, P, x0, x1, z0, 1.3, Y, yc, fm, lights=False)
                    G.e("int_ceiling", P["int_plaster"], x0, x1, yc, yc + 0.015, 1.3, z1)
                    continue
                if kind == "stair":      # над лестницей — проём в перекрытии: потолок только над полосой у коридора
                    room_shell(G, P, x0, x1, z0, z1, Y, yc, fm, ceil="none", lights=False)
                    G.e("int_ceiling", P["int_plaster"], x0, x1, yc, yc + 0.015, z0, 1.3)
                    continue
                room_shell(G, P, x0, x1, z0, z1, Y, yc, fm, ceil="flat" if kind in ("wc_m", "wc_f", "elec") else "grid")
                ws = -1 if side < 0 else 1
                if kind in ("office1", "office1b"): r_office(G, P, x0, x1, z0, z1, Y, n=1, win_side=ws)
                elif kind == "office2": r_office(G, P, x0, x1, z0, z1, Y, n=2, win_side=ws)
                elif kind == "office3": r_office(G, P, x0, x1, z0, z1, Y, n=3, win_side=ws)
                elif kind == "boss": r_office(G, P, x0, x1, z0, z1, Y, boss=True, win_side=ws)
                elif kind == "brief": r_briefing(G, P, C, x0, x1, z0, z1, Y)
                elif kind == "wc_m": r_toilet(G, P, C, x0, x1, z0, z1, Y, male=True)
                elif kind == "wc_f": r_toilet(G, P, C, x0, x1, z0, z1, Y, male=False)
                elif kind == "rest": r_kitchenette(G, P, x0, x1, z0, z1, Y)
                elif kind == "archive": r_archive(G, P, x0, x1, z0, z1, Y)
                elif kind == "elec": r_electrical(G, P, x0, x1, z0, z1, Y)
                elif kind == "med": r_medical(G, P, C, x0, x1, z0, z1, Y)
                elif kind == "conf": r_conference(G, P, x0, x1, z0, z1, Y)
                elif kind == "lobby": r_lobby(G, P, C, x0, x1, z0, z1, Y)
                # радиаторы под окнами (фасадные модули по 2,5 м, окна по центру модуля)
                if kind not in ("stair", "lobby"):
                    zr = (z0 + 0.06) if side < 0 else (z1 - 0.06)
                    xm = -13.75
                    while xm < 14.0:
                        if x0 + 0.3 < xm < x1 - 0.3 and not (fl == 1 and side < 0 and abs(xm - 11.25) < 0.1):
                            radiator(G, P, (xm, Y, zr), 0.0 if side < 0 else PI, w=1.0)
                        xm += 2.5
    # двухмаршевая лестница: 1-й марш вдоль +z у левой стены, площадка, 2-й марш вдоль −z
    stairs(G, (-1.8, Y1, 1.3), (0, 1), 1.1, 1.5, 9, m=P["steel"], name="stairs_int", rails=(1, 0), rm=P["stainless"])
    G.e("int_stair_landing", P["concrete"], -2.45, 2.45, 1.75, 1.9, 3.5, 5.85); G.e("int_floor", P["int_granite"], -2.45, 2.45, 1.9, 1.912, 3.5, 5.85)
    stairs(G, (1.8, 1.9, 3.5), (0, -1), 1.1, 1.5, 9, m=P["steel"], name="stairs_int", rails=(0, 1), rm=P["stainless"])
    railing(G, [(-2.4, Y2, 1.32), (1.2, Y2, 1.32)], 1.0, P["stainless"], name="rails_stairwell", post=1.0, mid=2)


def dispatch_interior(G, C, P):
    """Диспетчерская. 1-й этаж: вход и комната отдыха диспетчеров (кухонный уголок, диван, стол), радиорубка с серверной
    стойкой и ИБП, санузел. Операторский зал: отделка, кресла операторов, клавиатуры и рации на пульте, большой экран схемы
    карьера, принтер, метеостанция, кулер, часы, растение."""
    Y = 0.3; YC = 3.18
    for (ax, c, sg, a0, a1) in (('x', -3.35, -1, -3.85, 3.85), ('x', 3.35, 1, -3.85, 3.85), ('z', -3.85, -1, -3.35, 3.35), ('z', 3.85, 1, -3.35, 3.35)):
        G.wall("int_lining", P["int_plaster_paint"], ax, c, -sg, 0.01, a0, a1, Y, YC)
    # перегородки: x = 0,6 (с двумя дверями), z = 0,4 (между радиорубкой и санузлом)
    partition(G, P, 'z', 0.6, -3.35, 3.35, Y, YC, doors=[(-2.1, -1.2), (1.7, 2.55)])
    G.wall("int_partition", P["int_plaster_paint"], 'x', 0.45, 1, 0.1, 0.65, 3.85, Y, YC)
    room_shell(G, P, -3.85, 0.55, -3.35, 3.35, Y, YC, P["int_lino"], light_step=2.5)
    room_shell(G, P, 0.65, 3.85, -3.35, 0.35, Y, YC, P["int_concrete_paint"], ceil="flat", light_step=3.0)
    room_shell(G, P, 0.65, 3.85, 0.45, 3.35, Y, YC, P["int_tile_floor"], ceil="flat", light_step=3.0)
    # комната отдыха
    sofa(G, P, (-3.3, Y, 0.6), -PI / 2, w=1.8)
    table(G, P, (-1.6, Y, 1.3), 0.0, w=1.1, d=0.7)
    for sx in (-1, 1): chair(G, P, (-1.6 + sx * 0.75, Y, 1.3), sx * PI / 2)
    G.e("furn_counter", P["white"], -1.5, 0.5, Y, Y + 0.88, 2.7, 3.33, 0.006); G.e("furn_counter_top", P["int_granite"], -1.52, 0.52, Y + 0.88, Y + 0.92, 2.67, 3.34, 0.006)
    bx(G, "furn_microwave", P["black"], _f((-1.0, Y + 0.92, 3.0), PI), PI, (0.48, 0.28, 0.36), (0, 0.14, 0), bv=0.015)
    cy(G, "furn_kettle", P["white"], _f((-0.3, Y + 0.92, 3.0), 0), (0, 0, 0), (0, 0.22, 0), 0.08, 28, r2=0.07)
    bx(G, "furn_fridge", P["white"], _f((0.15, Y, 2.95), PI), PI, (0.6, 1.8, 0.62), (0, 0.9, 0), bv=0.03)
    for i in range(4): cy(G, "furn_coat_hook", P["stainless"], _f((-3.83, Y, -2.2 + i * 0.25), 0), (0, 1.7, 0), (0.07, 1.75, 0), 0.008, 10)
    plant(G, P, (-3.5, Y, -1.0))
    # радиорубка: серверная стойка, базовая радиостанция, ИБП, стол с журналом связи
    for k in range(2):
        x = 1.2 + k * 0.75
        bx(G, "furn_server_rack", P["black"], _f((x, Y, -3.0), PI), PI, (0.6, 2.0, 0.8), (0, 1.0, 0), bv=0.008)
        for i in range(10):
            cy(G, "furn_el_led", (P["lcd"], P["lamp_amber"])[i % 2], _f((x, Y, -2.6), 0), (-0.2 + (i % 5) * 0.1, 0.6 + (i // 5) * 0.8, 0), (-0.2 + (i % 5) * 0.1, 0.6 + (i // 5) * 0.8, -0.01), 0.01, 12)
    desk(G, P, (2.9, Y, -0.6), PI / 2, w=1.2, pc=True)
    office_chair(G, P, (2.25, Y, -0.6), PI / 2)
    bx(G, "furn_radio_base", P["black"], _f((3.4, Y + 0.75, -1.0), -PI / 2), -PI / 2, (0.35, 0.12, 0.25), (0, 0.06, 0), bv=0.015)
    cy(G, "furn_radio_mic", P["black"], _f((3.2, Y + 0.75, -1.15), 0), (0, 0, 0), (0, 0.18, 0), 0.012, 12)
    bx(G, "furn_ups", P["black"], _f((3.4, Y, -2.9), -PI / 2), -PI / 2, (0.45, 0.7, 0.6), (0, 0.35, 0), bv=0.01)
    # санузел
    toilet(G, P, (3.3, Y, 2.9), PI / 2 + PI / 2 * 0)
    washbasin(G, P, (1.1, Y, 3.05), 0.0)
    G.wall("int_lining", P["int_tile_wall"], 'x', 3.33, -1, 0.012, 0.65, 3.85, Y, Y + 2.0)
    # ---------------- операторский зал (пол 3,43)
    YH = 3.43
    for (ax, c, sg, a0, a1, ops) in (('x', -3.08, -1, -3.58, 3.58, []), ('x', 3.08, 1, -3.58, 3.58, [(1.95, 2.95, YH, 4.2)]), ('z', -3.58, -1, -3.08, 3.08, []), ('z', 3.58, 1, -3.08, 3.08, [])):
        G.wall("int_lining", P["int_plaster_paint"], ax, c, -sg, 0.01, a0, a1, YH, 4.2, ops)
    office_chair(G, P, (-1.2, YH, -1.55), 0.0)           # спинкой от пульта, оператор лицом к мониторам
    # кресло второго АРМ (x = 1,2) ставит игра: models/props/dispatch_chair_liza.glb — оно подогнано под сидящую фигуру Лизы
    for x in (-2.2, -1.1, 0.0, 1.1, 2.2):
        bx(G, "furn_keyboard", P["black"], _f((x, YH + 0.72, -2.3), 0), 0, (0.44, 0.018, 0.14), (0, 0.009, 0), bv=0.004)
    for i in range(4):
        x = -2.6 + i * 0.18
        bx(G, "furn_radio_charger", P["black"], _f((x, YH + 0.75, -2.75), 0), 0, (0.1, 0.05, 0.1), (0, 0.025, 0), bv=0.01)
        bx(G, "furn_radio", P["black"], _f((x, YH + 0.8, -2.75), 0), 0, (0.06, 0.17, 0.04), (0, 0.085, 0), bv=0.012)
        cy(G, "furn_radio_antenna", P["black"], _f((x + 0.02, YH + 0.97, -2.75), 0), (0, 0, 0), (0, 0.1, 0), 0.006, 10)
    bx(G, "furn_phone", P["black"], _f((2.7, YH + 0.75, -2.5), 0), 0, (0.18, 0.06, 0.2), (0, 0.03, 0), bv=0.02)
    # большой экран схемы карьера на стойке у правой стены
    f = _f((3.2, YH, 0.3), -PI / 2)
    bx(G, "furn_bigscreen", P["black"], f, -PI / 2, (1.9, 1.1, 0.06), (0, 1.75, 0), bv=0.012)
    bx(G, "furn_bigscreen_img", P["lcd"], f, -PI / 2, (1.82, 1.02, 0.004), (0, 1.75, -0.032), bv=0.0)
    for (lx, ly, w) in ((-0.5, 1.9, 0.6), (0.2, 1.6, 0.8), (0.5, 2.0, 0.3)):
        bx(G, "furn_bigscreen_route", P["yellow"], f, -PI / 2, (w, 0.02, 0.002), (lx, ly, -0.035), bv=0.0, rot=(0, 0, 0.4))
    cy(G, "furn_bigscreen_stand", P["steel"], f, (0, 0, 0.1), (0, 1.2, 0.1), 0.04, 20)
    bx(G, "furn_bigscreen_stand", P["steel"], f, -PI / 2, (0.7, 0.03, 0.5), (0, 0.015, 0.1), bv=0.01)
    bx(G, "furn_printer", P["white"], _f((-1.5, YH + 0.75, 2.7), PI), PI, (0.45, 0.3, 0.4), (0, 0.15, 0), bv=0.02)
    table(G, P, (-1.5, YH, 2.7), 0.0, w=0.9, d=0.55)
    bx(G, "furn_weather", P["white"], _f((-3.55, YH, -0.5), -PI / 2 * -1), PI / 2, (0.3, 0.2, 0.04), (0, 1.6, 0), bv=0.01)
    bx(G, "furn_weather_lcd", P["lcd"], _f((-3.53, YH, -0.5), PI / 2), PI / 2, (0.26, 0.15, 0.004), (0, 1.6, 0), bv=0.0)
    G.e("hall_cooler", P["white"], 0.4, 0.75, YH, YH + 1.0, 2.7, 3.05, 0.02)
    cy(G, "hall_cooler_bottle", P["poly"], _f((0.575, YH + 1.0, 2.875), 0), (0, 0, 0), (0, 0.45, 0), 0.14, 28)
    plant(G, P, (3.2, YH, 2.7))
    wall_clock(G, P, (-0.5, YH - 0.55, 3.07), 0.0)
