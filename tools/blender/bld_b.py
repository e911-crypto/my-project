"""Здания промплощадки, часть Б: ангар РМУ и склад ТМЦ и ГСМ."""
import math, random
from blib import *
PI = math.pi

def gable_roof(G, X, Z, EV, RG, ov=0.35, m=None, rib=1.0):
    """Двускатная кровля, конёк вдоль x: скаты, рёбра, конёк, желоба."""
    m = m or MT["roof_grey"]
    sl = (RG - EV) / Z
    for sz in (-1, 1):
        ze = sz * (Z + ov); ye = EV - sl * ov + 0.14
        G.slab("roof_slope", m, [(-X - ov, ye, ze), (X + ov, ye, ze), (X + ov, RG + 0.14, 0), (-X - ov, RG + 0.14, 0)], 0.08)
        n = int(2 * (X + ov) / rib)
        for i in range(n + 1):
            x = -X - ov + 0.05 + i * (2 * (X + ov) - 0.1) / n
            G.beam("roof_ribs", m, (x, ye + 0.06, ze), (x, RG + 0.2, 0), 0.07, 0.05)
        G.beam("roof_gutter", MT["galv"], (-X - ov, ye - 0.1, ze + sz * 0.06), (X + ov, ye - 0.1, ze + sz * 0.06), 0.14, 0.1)
    G.e("roof_ridge", m, -X - ov, X + ov, RG + 0.16, RG + 0.26, -0.3, 0.3)

def poster(G, ax, c, sg, u, v, col, w=1.0, h=1.4, name="poster"):
    G.w(name, MT["white"], ax, c, c + sg * 0.02, u - w / 2, u + w / 2, v - h / 2, v + h / 2)
    G.w(name, col, ax, c, c + sg * 0.024, u - w / 2 + 0.04, u + w / 2 - 0.04, v + h / 2 - 0.3, v + h / 2 - 0.04)
    G.w(name, col, ax, c, c + sg * 0.024, u - w / 2 + 0.08, u - 0.04, v - h / 2 + 0.3, v + h / 2 - 0.4)
    for i in range(4): G.w(name, MT["seam"], ax, c, c + sg * 0.024, u + 0.02, u + w / 2 - 0.08, v + h / 2 - 0.5 - i * 0.12, v + h / 2 - 0.46 - i * 0.12)
    for i in range(3): G.w(name, MT["seam"], ax, c, c + sg * 0.024, u - w / 2 + 0.08, u + w / 2 - 0.08, v - h / 2 + 0.2 - i * 0.07, v - h / 2 + 0.23 - i * 0.07)

# =============================================================== РМУ 26×18×10
def rmu(G, C):
    P = MT; X, Z, EV, RG, FL = 13.0, 9.0, 9.0, 10.0, 0.12
    GX = (-8.25, 0.0, 8.25); GH = 8.0
    SH = P["panel"]; FR = P["frame"]
    slope = lambda z: EV + (RG - EV) * (1 - abs(z) / Z)
    # пол (с проёмом смотровой ямы), въездные пандусы
    px0, px1, pz0, pz1 = -8.8, -7.7, -5.5, 4.5
    G.e("floor_slab", P["floor"], -X, px0, 0, FL, -Z, Z); G.e("floor_slab", P["floor"], px1, X, 0, FL, -Z, Z)
    G.e("floor_slab", P["floor"], px0, px1, 0, FL, -Z, pz0); G.e("floor_slab", P["floor"], px0, px1, 0, FL, pz1, Z)
    G.prism("ramp_apron", P["concrete"], [(-12.3, 0, -Z), (-12.3, FL, -Z), (-12.3, 0, -Z - 1.4)], [(12.3, 0, -Z), (12.3, FL, -Z), (12.3, 0, -Z - 1.4)])
    # стены: цоколь + профлист
    gops = [(g - 3.5, g + 3.5, 0, GH) for g in GX]
    sd = [(-6.5, -5.5, 0, 2.25)]
    G.wall("wall_plinth", P["concrete"], 'x', -Z, -1, 0.2, -X, X, 0, 0.8, gops); G.wall("wall_plinth", P["concrete"], 'x', Z, 1, 0.2, -X, X, 0, 0.8)
    G.wall("wall_plinth", P["concrete"], 'z', -X, -1, 0.2, -Z + 0.2, Z - 0.2, 0, 0.8, sd); G.wall("wall_plinth", P["concrete"], 'z', X, 1, 0.2, -Z + 0.2, Z - 0.2, 0, 0.8)
    band = [(-12.0, 12.0, 6.6, 7.6)]
    G.corr("wall_front", SH, 'x', -Z + 0.05, -1, 0.1, -X, X, 0.8, EV, gops)
    G.corr("wall_back", SH, 'x', Z - 0.05, 1, 0.1, -X, X, 0.8, EV, band)
    G.w("window_band_glass", P["poly"], 'x', Z - 0.08, Z - 0.1, -12.0, 12.0, 6.6, 7.6)
    for i in range(13): G.w("window_band_frame", P["galv"], 'x', Z - 0.05, Z - 0.13, -12.0 + i * 2 - 0.03, -12.0 + i * 2 + 0.03, 6.6, 7.6)
    G.corr("wall_end_l", SH, 'z', -X + 0.05, -1, 0.1, -Z + 0.1, Z - 0.1, 0.8, EV, sd)
    G.corr("wall_end_r", SH, 'z', X - 0.05, 1, 0.1, -Z + 0.1, Z - 0.1, 0.8, EV)
    for sx in (-1, 1):
        G.prism("wall_gable", SH, [(sx * (X - 0.15), EV, -Z), (sx * (X - 0.15), EV, Z), (sx * (X - 0.15), RG, 0)], [(sx * (X - 0.03), EV, -Z), (sx * (X - 0.03), EV, Z), (sx * (X - 0.03), RG, 0)])
        for sz in (-1, 1): G.e("wall_corner_trim", P["panel_blue"], sx * (X - 0.1), sx * (X + 0.02), 0.8, EV, sz * (Z - 0.1), sz * (Z + 0.02))
    G.e("wall_band_top", P["panel_blue"], -X, X, EV - 0.5, EV, -Z - 0.0, -Z + 0.02)
    gable_roof(G, X, Z, EV, RG)
    for x in (-8, 0, 8):
        G.cyl("roof_vent", P["galv"], (x, RG + 0.2, 0), (x, RG + 0.7, 0), 0.35, 14); G.cyl("roof_vent", P["galv"], (x, RG + 0.7, 0), (x, RG + 1.1, 0), 0.5, 14, 0.25)
    # каркас
    CX = (-12.6, -4.125, 4.125, 12.6)
    for x in CX:
        for sz in (-1, 1):
            G.e("frame_column", FR, x - 0.15, x + 0.15, FL, EV - 0.15, sz * 8.6 - 0.15, sz * 8.6 + 0.15)
            G.beam("frame_rafter", FR, (x, EV - 0.3, sz * 8.6), (x, RG - 0.3, 0), 0.2, 0.36)
            G.e("crane_corbel", FR, x - 0.15, x + 0.15, 7.35, 7.7, sz * 8.45, sz * 8.15)
            G.e("frame_baseplate", P["steel"], x - 0.25, x + 0.25, FL, FL + 0.03, sz * 8.6 - 0.25, sz * 8.6 + 0.25)
    for sx in (-1, 1): G.e("frame_column", FR, sx * 12.6 - 0.12, sx * 12.6 + 0.12, FL, RG - 0.4, -0.12, 0.12)
    for sz in (-1, 1):
        for zz in (1.2, 3.0, 4.8, 6.6, 8.4):
            G.beam("frame_purlin", P["galv"], (-X + 0.15, slope(zz) - 0.02, sz * zz), (X - 0.15, slope(zz) - 0.02, sz * zz), 0.08, 0.16)
    for y in (3.0, 5.5, 8.2):
        G.e("frame_girt", P["galv"], -X + 0.15, X - 0.15, y - 0.07, y + 0.07, 8.72, 8.85)
        for sx in (-1, 1): G.e("frame_girt", P["galv"], sx * 12.72, sx * 12.85, y - 0.07, y + 0.07, -8.7, 8.7)
    for (xa, xb) in ((-12.6, -4.125), (4.125, 12.6)):
        G.cyl("frame_brace", FR, (xa, FL, 8.7), (xb, 6.5, 8.7), 0.03, 6); G.cyl("frame_brace", FR, (xb, FL, 8.7), (xa, 6.5, 8.7), 0.03, 6)
    # мостовой кран
    for sz in (-1, 1):
        G.e("crane_runway", P["yellow"], -12.75, 12.75, 7.7, 8.2, sz * 8.45, sz * 8.2)
        G.e("crane_rail", P["steel"], -12.75, 12.75, 8.2, 8.26, sz * 8.36, sz * 8.29)
    xb = 7.0
    for sz in (-1, 1):
        G.e("crane_endtruck", P["yellow"], xb - 1.5, xb + 1.5, 8.3, 8.6, sz * 8.5, sz * 8.15, 0.01)
        for dx in (-1.2, 1.2): G.cyl("crane_wheel", P["steel"], (xb + dx, 8.38, sz * 8.4), (xb + dx, 8.38, sz * 8.25), 0.12, 12)
    for dx in (-0.7, 0.7): G.e("crane_bridge", P["yellow"], xb + dx - 0.18, xb + dx + 0.18, 8.3, 8.85, -8.3, 8.3)
    T(C, "crane_text", "Q = 10 т", 0.3, (xb - 0.89, 8.57, 2.0), -PI / 2, P["black"], 0.01)
    hz = -1.5
    G.e("crane_trolley", P["steel"], xb - 0.95, xb + 0.95, 8.85, 8.98, hz - 0.5, hz + 0.5)
    G.e("crane_hoist", P["orange"], xb - 0.5, xb + 0.5, 7.75, 8.3, hz - 0.35, hz + 0.35, 0.02)
    G.cyl("crane_hoist", P["steel"], (xb - 0.75, 8.0, hz), (xb + 0.75, 8.0, hz), 0.22, 12)
    for dz in (-0.35, 0.35): G.e("crane_trolley", P["steel"], xb - 0.6, xb + 0.6, 8.3, 8.85, hz + dz - 0.03, hz + dz + 0.03)
    for dx in (-0.08, 0.08): G.cyl("crane_cable", P["steel"], (xb + dx, 5.3, hz), (xb + dx, 7.8, hz), 0.012, 5)
    G.e("crane_hook_block", P["yellow"], xb - 0.18, xb + 0.18, 4.95, 5.35, hz - 0.1, hz + 0.1, 0.02)
    tube(C, "crane_hook", [(xb, 4.95, hz), (xb, 4.75, hz), (xb + 0.1, 4.62, hz), (xb + 0.2, 4.68, hz), (xb + 0.22, 4.8, hz)], 0.03, P["steel"], seg=8)
    G.cyl("crane_pendant", P["black"], (xb + 0.45, 1.6, hz + 0.4), (xb + 0.45, 7.75, hz + 0.4), 0.012, 5)
    G.e("crane_pendant", P["yellow"], xb + 0.41, xb + 0.49, 1.3, 1.6, hz + 0.37, hz + 0.43, 0.008)
    # ворота: рамы, закрытые полотна, открытое полотно под кровлей
    for gi, g in enumerate(GX):
        for sx in (-1, 1): G.e("gate_frame", FR, g + sx * 3.5, g + sx * 3.64, 0, GH, -Z - 0.03, -Z + 0.22)
        G.e("gate_frame", FR, g - 3.64, g + 3.64, GH, GH + 0.16, -Z - 0.03, -Z + 0.22)
        for sx in (-1, 1):
            G.cyl("gate_bollard", P["yellow"], (g + sx * 3.9, 0, -Z - 0.5), (g + sx * 3.9, 1.2, -Z - 0.5), 0.11, 10)
            G.cyl("gate_bollard", P["black"], (g + sx * 3.9, 0.5, -Z - 0.5), (g + sx * 3.9, 0.75, -Z - 0.5), 0.113, 10)
            G.e("gate_track", P["galv"], g + sx * 3.44, g + sx * 3.5, FL, 8.4, -Z + 0.2, -Z + 0.3)
        if gi != 1:
            for i in range(16):
                y = FL + 0.02 + i * (GH - FL - 0.02) / 16; h = (GH - FL - 0.02) / 16
                G.e("gate_panel", P["panel_grey"], g - 3.5, g + 3.5, y, y + h - 0.012, -Z + 0.12, -Z + 0.19)
                G.e("gate_panel", P["panel_grey"], g - 3.5, g + 3.5, y + h * 0.45, y + h * 0.55, -Z + 0.11, -Z + 0.2)
            for k in range(6):
                u = g - 2.75 + k * 1.1
                G.e("gate_panel_window", P["black"], u - 0.36, u + 0.36, 1.58, 1.96, -Z + 0.105, -Z + 0.2)
                G.e("gate_panel_window", P["glass_dark"], u - 0.3, u + 0.3, 1.63, 1.91, -Z + 0.1, -Z + 0.205)
            G.e("gate_seal", P["rubber"], g - 3.5, g + 3.5, FL, FL + 0.03, -Z + 0.1, -Z + 0.2)
            sign(G, C, str(gi + 1), (g, 8.5, -Z - 0.0), 0.7, 0.7, PI, P["yellow"], P["black"], th=0.45, name="sign_post")
        else:
            for i in range(16):
                z = -8.55 + i * 0.5
                G.e("gate_panel_open", P["panel_grey"], g - 3.42, g + 3.42, 8.42, 8.49, z + 0.006, z + 0.494)
            for sx in (-1, 1):
                G.e("gate_track", P["galv"], g + sx * 3.44, g + sx * 3.5, 8.36, 8.44, -8.7, -0.4)
                for zz in (-6.6, -3.0, -0.5):
                    G.cyl("gate_track_hanger", P["galv"], (g + sx * 3.47, 8.44, zz), (g + sx * 3.47, slope(zz) - 0.1, zz), 0.012, 5)
            G.e("gate_motor", P["steel"], g - 0.25, g + 0.25, 8.5, 8.75, -0.5, 0.0, 0.01)
    # смотровая яма (ниже отметки грунта)
    G.e("pit_wall", P["concrete_l"], px0 - 0.15, px0, -1.3, 0, pz0 - 0.15, pz1 + 0.15); G.e("pit_wall", P["concrete_l"], px1, px1 + 0.15, -1.3, 0, pz0 - 0.15, pz1 + 0.15)
    G.e("pit_wall", P["concrete_l"], px0, px1, -1.3, 0, pz0 - 0.15, pz0); G.e("pit_wall", P["concrete_l"], px0, px1, -1.3, 0, pz1, pz1 + 0.15)
    G.e("pit_floor", P["concrete"], px0 - 0.15, px1 + 0.15, -1.45, -1.3, pz0 - 0.15, pz1 + 0.15)
    for i in range(6): G.e("pit_stairs", P["concrete"], px0, px1, -1.3, FL - (i + 1) * 0.22, pz1 - (i + 1) * 0.27, pz1 - i * 0.27)
    for (a, b, c_, d) in ((px0 - 0.1, px0, pz0 - 0.1, pz1 + 0.1), (px1, px1 + 0.1, pz0 - 0.1, pz1 + 0.1), (px0, px1, pz0 - 0.1, pz0), (px0, px1, pz1, pz1 + 0.1)):
        G.e("pit_edge", P["yellow"], a, b, FL, FL + 0.05, c_, d)
    grating(G, px0, px1, FL + 0.03, pz0, -2.5, name="pit_grating", pitch=0.1, along='x', t=0.04)
    for z in (-1.5, 0.5, 2.5):
        for sx, xw in ((1, px0), (-1, px1)): G.e("light_pit", P["lamp"], xw, xw + sx * 0.03, -0.5, -0.35, z - 0.25, z + 0.25)
    # разметка пола
    yl = FL + 0.006
    for g in GX:
        for sx in (-1, 1): G.e("marking_floor", P["yellow"], g + sx * 3.3 - 0.06, g + sx * 3.3 + 0.06, FL, yl, -8.3, 5.4)
        G.e("marking_floor", P["yellow"], g - 3.36, g + 3.36, FL, yl, 5.3, 5.42)
    G.e("marking_floor", P["yellow"], -12.5, 12.5, FL, yl, 6.0, 6.1)
    for i in range(9): G.box("marking_floor", P["yellow"], (0.1, 0.006, 1.4), (-12.2 + i * 0.25, FL + 0.003, -6.0), (0, 0.78, 0)) if i < 5 else None
    for g in (0.0, 8.25):
        for sx in (-1, 1):
            G.prism("equip_chock", P["yellow"], [(g + sx * 2.4, FL, 3.2), (g + sx * 2.4, FL, 3.7), (g + sx * 2.4, FL + 0.3, 3.7)], [(g + sx * 1.8, FL, 3.2), (g + sx * 1.8, FL, 3.7), (g + sx * 1.8, FL + 0.3, 3.7)])
    # верстаки с тисками и инструментальными щитами (у задней стены)
    zb = 8.72
    for x in (-3.4, -0.9, 1.6):
        G.e("interior_workbench", P["wood_l"], x - 1.0, x + 1.0, FL + 0.84, FL + 0.9, zb - 0.85, zb - 0.05, 0.006)
        G.e("interior_workbench", P["galv"], x - 1.01, x + 1.01, FL + 0.9, FL + 0.905, zb - 0.86, zb - 0.04)
        for sx in (-0.94, 0.94):
            for dz in (-0.8, -0.1): G.e("interior_workbench_frame", P["steel"], x + sx - 0.03, x + sx + 0.03, FL, FL + 0.84, zb + dz - 0.03, zb + dz + 0.03)
        G.e("interior_workbench_frame", P["steel"], x - 0.94, x + 0.94, FL + 0.15, FL + 0.19, zb - 0.8, zb - 0.1)
        G.e("interior_workbench_drawers", P["blue"], x + 0.3, x + 0.9, FL + 0.25, FL + 0.84, zb - 0.83, zb - 0.1, 0.008)
        for i in range(3): G.e("interior_workbench_drawers", P["galv"], x + 0.45, x + 0.75, FL + 0.36 + i * 0.18, FL + 0.38 + i * 0.18, zb - 0.845, zb - 0.83)
        G.e("interior_toolboard", P["panel_grey"], x - 1.0, x + 1.0, FL + 1.1, FL + 1.9, zb - 0.02, zb - 0.0)
        for i, col in enumerate((P["red"], P["steel"], P["yellow"], P["steel"], P["red"], P["blue"], P["steel"])):
            G.e("interior_tools", col, x - 0.85 + i * 0.26, x - 0.79 + i * 0.26, FL + 1.25 + (i % 3) * 0.06, FL + 1.75 - (i % 2) * 0.12, zb - 0.045, zb - 0.02)
        # тиски
        vx = x - 0.6; vz = zb - 0.72; vy = FL + 0.905
        G.e("equip_vise", P["blue"], vx - 0.09, vx + 0.09, vy, vy + 0.1, vz - 0.12, vz + 0.12, 0.008)
        G.e("equip_vise", P["blue"], vx - 0.08, vx + 0.08, vy + 0.1, vy + 0.24, vz + 0.02, vz + 0.1, 0.008)
        G.e("equip_vise", P["blue"], vx - 0.08, vx + 0.08, vy + 0.1, vy + 0.24, vz - 0.14, vz - 0.07, 0.008)
        G.cyl("equip_vise", P["stainless"], (vx, vy + 0.13, vz - 0.07), (vx, vy + 0.13, vz - 0.3), 0.015, 6)
        G.cyl("equip_vise", P["stainless"], (vx - 0.12, vy + 0.13, vz - 0.29), (vx + 0.12, vy + 0.13, vz - 0.29), 0.008, 5)
    # инструментальные шкафы, тележки
    for x in (3.6, 4.75):
        G.e("interior_cabinet", P["red"], x - 0.5, x + 0.5, FL, FL + 1.9, zb - 0.55, zb - 0.03, 0.01)
        G.e("interior_cabinet", P["steel"], x - 0.005, x + 0.005, FL + 0.05, FL + 1.85, zb - 0.556, zb - 0.55)
        for sx in (-0.08, 0.08): G.e("interior_cabinet", P["stainless"], x + sx - 0.01, x + sx + 0.01, FL + 0.95, FL + 1.1, zb - 0.575, zb - 0.55)
    def trolley(x, z):
        G.e("equip_trolley", P["red"], x - 0.35, x + 0.35, FL + 0.15, FL + 0.95, z - 0.23, z + 0.23, 0.01)
        for i in range(5): G.e("equip_trolley", P["stainless"], x - 0.3, x + 0.3, FL + 0.24 + i * 0.14, FL + 0.26 + i * 0.14, z - 0.24, z - 0.23)
        G.e("equip_trolley", P["black"], x - 0.36, x + 0.36, FL + 0.95, FL + 0.97, z - 0.24, z + 0.24)
        G.cyl("equip_trolley", P["stainless"], (x + 0.4, FL + 0.9, z - 0.2), (x + 0.4, FL + 0.9, z + 0.2), 0.012, 6)
        for sx in (-0.28, 0.28):
            for sz in (-0.17, 0.17): G.cyl("equip_trolley_wheel", P["rubber"], (x + sx - 0.02, FL + 0.07, z + sz), (x + sx + 0.02, FL + 0.07, z + sz), 0.07, 8)
        G.e("equip_trolley_tools", P["steel"], x - 0.2, x + 0.1, FL + 0.97, FL + 1.0, z - 0.1, z + 0.05)
    trolley(-4.1, 1.5); trolley(4.1, -2.5); trolley(3.9, 3.5)
    # стеллаж с запчастями и шинами
    rx0, rx1 = 5.9, 9.9
    for x in (rx0, (rx0 + rx1) / 2, rx1):
        for dz in (-0.85, -0.08): G.e("interior_rack", P["blue"], x - 0.04, x + 0.04, FL, FL + 3.2, zb + dz - 0.04, zb + dz + 0.04)
    rnd = random.Random(4)
    for i, y in enumerate((0.25, 1.15, 2.05, 2.95)):
        G.e("interior_rack_shelf", P["orange"], rx0, rx1, FL + y - 0.08, FL + y, zb - 0.88, zb - 0.84); G.e("interior_rack_shelf", P["orange"], rx0, rx1, FL + y - 0.08, FL + y, zb - 0.1, zb - 0.06)
        G.e("interior_rack_shelf", P["wood_l"], rx0 + 0.02, rx1 - 0.02, FL + y, FL + y + 0.025, zb - 0.87, zb - 0.07)
        x = rx0 + 0.15
        while x < rx1 - 0.6 and i < 3:
            w = rnd.choice((0.4, 0.6, 0.8)); h = rnd.choice((0.3, 0.45, 0.6))
            G.e("interior_rack_goods", rnd.choice((P["cork"], P["cork"], P["panel_grey"], P["blue"], P["wood_l"])), x, x + w, FL + y + 0.025, FL + y + 0.025 + h, zb - 0.8, zb - 0.2, 0.008)
            x += w + rnd.choice((0.08, 0.2))
    for x in (6.5, 7.6, 8.7): G.cyl("interior_rack_tire", P["rubber"], (x, FL + 3.45, zb - 0.7), (x, FL + 3.45, zb - 0.25), 0.45, 16)
    # сварочный пост с ширмой
    wx, wz = -11.2, 7.6
    G.e("weld_table", P["steel"], wx - 0.7, wx + 0.7, FL + 0.8, FL + 0.86, wz - 0.45, wz + 0.45)
    for sx in (-0.62, 0.62):
        for sz in (-0.38, 0.38): G.e("weld_table", P["steel"], wx + sx - 0.03, wx + sx + 0.03, FL, FL + 0.8, wz + sz - 0.03, wz + sz + 0.03)
    G.e("weld_table_part", P["galv"], wx - 0.3, wx + 0.2, FL + 0.86, FL + 0.94, wz - 0.15, wz + 0.1)
    G.e("weld_machine", P["blue"], wx + 1.3, wx + 1.8, FL + 0.12, FL + 0.8, wz - 0.4, wz + 0.35, 0.015)
    G.e("weld_machine", P["black"], wx + 1.35, wx + 1.75, FL + 0.5, FL + 0.72, wz - 0.41, wz - 0.4)
    for sx in (1.36, 1.74):
        for sz in (-0.32, 0.27): G.cyl("weld_machine_wheel", P["rubber"], (wx + sx - 0.02, FL + 0.07, wz + sz), (wx + sx + 0.02, FL + 0.07, wz + sz), 0.07, 8)
    tube(C, "weld_cable", [(wx + 1.3, FL + 0.3, wz - 0.2), (wx + 1.0, FL + 0.03, wz - 0.5), (wx + 0.3, FL + 0.03, wz - 0.7), (wx + 0.2, FL + 0.5, wz - 0.48), (wx + 0.1, FL + 0.9, wz - 0.3)], 0.012, P["black"], seg=6)
    for i, col in enumerate((P["sky"], P["black"])):
        cx_ = -12.5; cz_ = 6.3 + i * 0.35
        G.cyl("weld_gas_cylinder", col, (cx_, FL, cz_), (cx_, FL + 1.35, cz_), 0.11, 12); G.cyl("weld_gas_cylinder", col, (cx_, FL + 1.35, cz_), (cx_, FL + 1.48, cz_), 0.11, 12, 0.04)
        G.cyl("weld_gas_cylinder", P["stainless"], (cx_, FL + 1.48, cz_), (cx_, FL + 1.58, cz_), 0.035, 6)
    G.e("weld_gas_rack", P["steel"], -12.7, -12.3, FL + 0.9, FL + 0.94, 6.1, 6.9)
    scr = [(-12.4, 5.5), (-11.2, 5.2), (-10.0, 5.5), (-8.9, 5.2)]
    for (a, b) in zip(scr[:-1], scr[1:]):
        for p in (a, b): G.cyl("weld_screen_frame", P["steel"], (p[0], FL, p[1]), (p[0], FL + 1.95, p[1]), 0.02, 6)
        G.beam("weld_screen_frame", P["steel"], (a[0], FL + 1.93, a[1]), (b[0], FL + 1.93, b[1]), 0.03, 0.03)
        G.beam("weld_screen", P["orange"], (a[0], FL + 1.05, a[1]), (b[0], FL + 1.05, b[1]), 0.012, 1.7)
    G.cyl("weld_exhaust", P["galv"], (wx, FL + 2.3, wz + 0.9), (wx, FL + 4.5, wz + 0.9), 0.12, 10); G.cyl("weld_exhaust", P["galv"], (wx, FL + 1.9, wz), (wx, FL + 2.35, wz + 0.9), 0.12, 10)
    G.cyl("weld_exhaust", P["galv"], (wx, FL + 1.75, wz), (wx, FL + 1.95, wz), 0.3, 12, 0.12)
    # токарный станок (у правого торца), сверлильный станок
    lx, lz0, lz1 = 11.8, 1.6, 4.4; GRN = P["green"]
    G.e("equip_lathe", GRN, lx - 0.35, lx + 0.35, FL, FL + 0.75, lz0, lz0 + 0.8, 0.01); G.e("equip_lathe", GRN, lx - 0.3, lx + 0.3, FL, FL + 0.75, lz1 - 0.5, lz1, 0.01)
    G.e("equip_lathe", P["steel"], lx - 0.35, lx + 0.35, FL + 0.3, FL + 0.36, lz0 + 0.8, lz1 - 0.5)
    G.e("equip_lathe", GRN, lx - 0.22, lx + 0.22, FL + 0.75, FL + 0.95, lz0, lz1, 0.008)
    G.e("equip_lathe", GRN, lx - 0.35, lx + 0.35, FL + 0.95, FL + 1.5, lz0, lz0 + 0.85, 0.015)
    G.cyl("equip_lathe_chuck", P["stainless"], (lx, FL + 1.2, lz0 + 0.85), (lx, FL + 1.2, lz0 + 1.02), 0.16, 14)
    G.cyl("equip_lathe_chuck", P["stainless"], (lx, FL + 1.2, lz0 + 1.02), (lx, FL + 1.2, lz1 - 0.6), 0.03, 8)
    G.e("equip_lathe", GRN, lx - 0.15, lx + 0.15, FL + 0.95, FL + 1.32, lz1 - 0.6, lz1 - 0.2, 0.01)
    G.e("equip_lathe_carriage", P["steel"], lx - 0.4, lx + 0.25, FL + 0.95, FL + 1.08, lz0 + 1.5, lz0 + 1.9, 0.008)
    G.cyl("equip_lathe_carriage", P["stainless"], (lx - 0.4, FL + 0.9, lz0 + 1.7), (lx - 0.47, FL + 0.9, lz0 + 1.7), 0.08, 10)
    for i in range(3): G.e("equip_lathe_panel", (P["red"], P["black"], P["lcd"])[i], lx - 0.36, lx - 0.35, FL + 1.2, FL + 1.3, lz0 + 0.15 + i * 0.2, lz0 + 0.25 + i * 0.2)
    dx_, dz_ = 11.9, 6.2
    G.e("equip_drill", GRN, dx_ - 0.25, dx_ + 0.25, FL, FL + 0.08, dz_ - 0.35, dz_ + 0.2, 0.01)
    G.cyl("equip_drill", P["stainless"], (dx_, FL, dz_), (dx_, FL + 1.75, dz_), 0.05, 10)
    G.e("equip_drill", GRN, dx_ - 0.15, dx_ + 0.15, FL + 1.45, FL + 1.85, dz_ - 0.45, dz_ + 0.25, 0.015)
    G.cyl("equip_drill", P["steel"], (dx_, FL + 1.25, dz_ - 0.3), (dx_, FL + 1.45, dz_ - 0.3), 0.03, 8); G.cyl("equip_drill", P["stainless"], (dx_, FL + 1.1, dz_ - 0.3), (dx_, FL + 1.25, dz_ - 0.3), 0.008, 5)
    G.cyl("equip_drill", P["steel"], (dx_, FL + 0.95, dz_ - 0.3), (dx_, FL + 1.0, dz_ - 0.3), 0.18, 12)
    G.cyl("equip_drill", GRN, (dx_, FL + 1.85, dz_ + 0.1), (dx_, FL + 2.1, dz_ + 0.1), 0.1, 10)
    # огнетушители, пожарный щит, ящик с песком (у правого торца)
    for (x, z) in ((-4.5, -8.35), (-3.75, -8.35), (3.75, -8.35), (4.5, -8.35), (-12.3, -4.6), (12.3, -5.7)): extinguisher(G, (x, FL, z))
    fire_shield(G, C, (12.84, 1.7, -3.2), -PI / 2); sand_box(G, C, (12.4, FL, -4.6), -PI / 2)
    # плакаты по охране труда
    T(C, "poster_title", "ОХРАНА ТРУДА", 0.26, (-6.6, 3.45, 8.82), PI, P["blue"], 0.012)
    for x, col in ((-8.2, P["blue"]), (-7.0, P["green"]), (-5.8, P["yellow"]), (-4.9 + 0.0, P["red"])):
        if x > -5.0: continue
        poster(G, 'x', 8.85, -1, x, 2.1, col)
    for x, col in ((10.6, P["red"]), (11.8, P["green"])): poster(G, 'x', 8.85, -1, x, 2.2, col)
    for z, col in ((-2.0, P["yellow"]), (-0.8, P["blue"]), (0.4, P["red"])): poster(G, 'z', -12.85, 1, z, 2.2, col)
    # светильники
    for x in (-8.25, 0, 8.25):
        for z in (-4.5, 4.5):
            G.cyl("light_highbay", P["steel"], (x, slope(z) - 0.2, z), (x, 8.75, z), 0.01, 4)
            G.cyl("light_highbay", P["galv"], (x, 8.75, z), (x, 8.55, z), 0.1, 12, 0.28); G.cyl("light_highbay_lens", P["lamp"], (x, 8.55, z), (x, 8.53, z), 0.26, 12)
    # боковая дверь, наружный свет, вывеска
    door(G, 'z', -X, -1, -6.5, -5.5, FL, 2.25, P["door"], name="door_side")
    G.e("door_side_step", P["concrete"], -X - 0.8, -X, 0, FL, -6.8, -5.2)
    G.e("canopy_side", P["panel_blue"], -X - 0.9, -X, 2.4, 2.46, -6.8, -5.2); G.e("light_side", P["lamp"], -X - 0.14, -X - 0.02, 2.28, 2.36, -6.15, -5.85)
    for x in (-12.4, -4.125, 4.125, 12.4): flood(G, (x, 8.55, -Z - 0.25), PI, 0.7, 1.4)
    for sx, ry in ((-1, -PI / 2), (1, PI / 2)): flood(G, (sx * (X + 0.25), 8.3, 0), ry, 0.7, 1.4)
    sign(G, C, "РМУ", (0, 8.56, -Z - 0.0), 3.0, 0.74, PI, P["blue"], P["white"], th=0.5, name="sign_main")
    for sz, sg in ((-Z, -1), (Z, 1)):
        for u in (-12.8, 12.8): downpipe(G, 'x', sz, sg, u, 8.9)

# =============================================================== Склад ТМЦ и ГСМ 32×16×7
def warehouse(G, C):
    P = MT; X, Z, EV, RG, FL = 16.0, 8.0, 5.8, 7.0, 0.2
    SH = P["panel"]; FR = P["frame"]
    slope = lambda z: EV + (RG - EV) * (1 - abs(z) / Z)
    G.e("floor_slab", P["floor"], -X, X, 0, FL, -Z, Z)
    G.prism("ramp_gate", P["concrete"], [(-6.6, 0, -Z), (-6.6, FL, -Z), (-6.6, 0, -Z - 2.4)], [(6.6, 0, -Z), (6.6, FL, -Z), (6.6, 0, -Z - 2.4)])
    for sx in (-1, 1): G.e("ramp_curb", P["yellow"], sx * 6.6, sx * 6.8, 0, FL + 0.12, -Z - 2.4, -Z)
    gate = [(-6.0, 6.0, 0, 4.6)]; sd = [(-0.5, 0.5, 0, 2.3)]
    G.wall("wall_plinth", P["concrete"], 'x', -Z, -1, 0.2, -X, X, 0, 0.7, gate); G.wall("wall_plinth", P["concrete"], 'x', Z, 1, 0.2, -X, X, 0, 0.7)
    G.wall("wall_plinth", P["concrete"], 'z', -X, -1, 0.2, -Z + 0.2, Z - 0.2, 0, 0.7); G.wall("wall_plinth", P["concrete"], 'z', X, 1, 0.2, -Z + 0.2, Z - 0.2, 0, 0.7, sd)
    band = [(-14.0, 14.0, 4.5, 5.2)]
    G.corr("wall_front", SH, 'x', -Z + 0.05, -1, 0.1, -X, X, 0.7, EV, gate)
    G.corr("wall_back", SH, 'x', Z - 0.05, 1, 0.1, -X, X, 0.7, EV, band)
    G.w("window_band_glass", P["poly"], 'x', Z - 0.08, Z - 0.1, -14.0, 14.0, 4.5, 5.2)
    for i in range(15): G.w("window_band_frame", P["galv"], 'x', Z - 0.05, Z - 0.13, -14.0 + i * 2 - 0.03, -14.0 + i * 2 + 0.03, 4.5, 5.2)
    G.corr("wall_end_l", SH, 'z', -X + 0.05, -1, 0.1, -Z + 0.1, Z - 0.1, 0.7, EV)
    G.corr("wall_end_r", SH, 'z', X - 0.05, 1, 0.1, -Z + 0.1, Z - 0.1, 0.7, EV, sd)
    for sx in (-1, 1):
        G.prism("wall_gable", SH, [(sx * (X - 0.15), EV, -Z), (sx * (X - 0.15), EV, Z), (sx * (X - 0.15), RG, 0)], [(sx * (X - 0.03), EV, -Z), (sx * (X - 0.03), EV, Z), (sx * (X - 0.03), RG, 0)])
        for sz in (-1, 1): G.e("wall_corner_trim", P["green"], sx * (X - 0.1), sx * (X + 0.02), 0.7, EV, sz * (Z - 0.1), sz * (Z + 0.02))
    G.e("wall_band_top", P["green"], -X, X, EV - 0.3, EV, -Z - 0.0, -Z + 0.02)
    gable_roof(G, X, Z, EV, RG)
    # каркас: колонны в стенах и фермы
    CX = (-15.7, -11.0, -6.3, 6.3, 11.0, 15.7)
    for x in CX + (-2.1, 2.1):
        for sz in (-1, 1):
            if sz < 0 and abs(x) < 6: continue
            G.e("frame_column", FR, x - 0.12, x + 0.12, FL, EV - 0.1, sz * 7.72 - 0.12, sz * 7.72 + 0.12)
    for x in CX:
        G.beam("frame_truss", FR, (x, 5.5, -7.6), (x, 5.5, 7.6), 0.1, 0.12)
        for sz in (-1, 1):
            G.beam("frame_truss", FR, (x, EV - 0.2, sz * 7.6), (x, RG - 0.2, 0), 0.1, 0.14)
            for k in range(4):
                za, zb_ = sz * (7.6 - k * 1.9), sz * (7.6 - (k + 1) * 1.9)
                G.beam("frame_truss", FR, (x, 5.5, za), (x, slope(zb_) - 0.2, zb_), 0.05, 0.05)
                G.beam("frame_truss", FR, (x, 5.5, zb_), (x, slope(zb_) - 0.2, zb_), 0.05, 0.05)
    G.beam("frame_lintel", FR, (-6.3, 4.75, -7.72), (6.3, 4.75, -7.72), 0.2, 0.3)
    for sz in (-1, 1):
        for zz in (1.5, 3.5, 5.5, 7.5): G.beam("frame_purlin", P["galv"], (-X + 0.15, slope(zz) - 0.02, sz * zz), (X - 0.15, slope(zz) - 0.02, sz * zz), 0.06, 0.14)
    for x in (-13.3, -8.6, -3.1, 3.1, 8.6, 13.3):
        for z in (-3.5, 3.5):
            G.cyl("light_highbay", P["galv"], (x, 5.6, z), (x, 5.42, z), 0.1, 12, 0.26); G.cyl("light_highbay_lens", P["lamp"], (x, 5.42, z), (x, 5.4, z), 0.24, 12)
            G.cyl("light_highbay", P["steel"], (x, 5.6, z), (x, slope(z) - 0.1, z), 0.01, 4)
    # откатные ворота (открыты): створки, рельс, ролики
    G.e("gate_rail", P["steel"], -12.6, 12.6, 4.78, 4.92, -8.24, -8.1)
    for x in (-12, -9, -6.2, -3, 0, 3, 6.2, 9, 12): G.e("gate_rail_bracket", P["steel"], x - 0.04, x + 0.04, 4.82, 4.9, -8.1, -7.95)
    for sx in (-1, 1):
        a, b = sx * 6.05, sx * 12.2; a, b = min(a, b), max(a, b)
        G.corr("gate_leaf", P["green"], 'x', -8.15, -1, 0.04, a + 0.08, b - 0.08, 0.32, 4.68, pitch=0.25, depth=0.025)
        for (p, q, r_, s_) in ((a, a + 0.1, 0.24, 4.76), (b - 0.1, b, 0.24, 4.76), (a, b, 0.24, 0.34), (a, b, 4.66, 4.76), (a, b, 2.4, 2.5)):
            G.e("gate_leaf_frame", P["steel"], p, q, r_, s_, -8.2, -8.1)
        for u in (a + 0.8, b - 0.8):
            G.e("gate_roller", P["steel"], u - 0.03, u + 0.03, 4.76, 4.9, -8.19, -8.15); G.cyl("gate_roller", P["galv"], (u, 4.96, -8.22), (u, 4.96, -8.12), 0.06, 10)
        G.e("gate_handle", P["stainless"], (a if sx > 0 else b) - 0.04 + sx * 0.2, (a if sx > 0 else b) + 0.04 + sx * 0.2, 1.1, 1.5, -8.26, -8.2)
        G.e("gate_guide", P["steel"], sx * 9.0 - 0.1, sx * 9.0 + 0.1, 0, 0.3, -8.3, -8.05)
        G.e("gate_jamb", FR, sx * 6.0, sx * 6.14, FL, 4.6, -Z - 0.02, -Z + 0.22)
        G.cyl("gate_bollard", P["yellow"], (sx * 6.35, 0, -Z - 0.75), (sx * 6.35, 1.1, -Z - 0.75), 0.1, 10)
    G.e("gate_jamb", FR, -6.14, 6.14, 4.6, 4.74, -Z - 0.02, -Z + 0.22)
    # офис кладовщика (остеклённая будка у ворот)
    ox0, ox1, oz0, oz1, oh = 6.6, 9.6, -7.8, -5.2, FL + 2.6
    G.e("office_floor", P["tile"], ox0, ox1, FL, FL + 0.03, oz0, oz1)
    wf = [(6.9, 8.25, FL + 1.0, FL + 2.3)]; dr = (8.55, 9.4, FL + 0.03, FL + 2.15)
    G.wall("office_wall", P["white"], 'x', oz1, 1, 0.1, ox0, ox1, FL, oh, wf + [dr])
    window(G, 'x', oz1, 1, *wf[0], mull=1, name="office_window", sill=False)
    door(G, 'x', oz1, 1, *dr, P["white"], glaz='full', name="office_door")
    wl = [(-7.5, -5.5, FL + 1.0, FL + 2.3)]
    G.wall("office_wall", P["white"], 'z', ox0, -1, 0.1, oz0, oz1 - 0.1, FL, oh, wl)
    window(G, 'z', ox0, -1, *wl[0], mull=1, name="office_window", sill=False)
    G.wall("office_wall", P["white"], 'z', ox1, 1, 0.1, oz0, oz1 - 0.1, FL, oh)
    G.e("office_roof", P["panel_grey"], ox0 - 0.05, ox1 + 0.05, oh, oh + 0.1, oz0, oz1 + 0.05)
    G.e("office_band", P["green"], ox0 - 0.01, ox1 + 0.01, FL + 0.03, FL + 0.9, oz1 - 0.0, oz1 + 0.01)
    sign(G, C, "КЛАДОВЩИК", (7.6, FL + 2.45, oz1), 1.3, 0.16, 0, P["green"], P["white"], th=0.09, name="office_sign")
    G.e("office_light", P["lamp"], 7.6, 8.6, oh - 0.04, oh, -6.8, -6.5)
    G.e("office_desk", P["wood_l"], 6.75, 7.5, FL + 0.75, FL + 0.79, -7.4, -5.6, 0.005)
    for z in (-7.35, -5.65): G.e("office_desk", P["panel_grey"], 6.78, 7.47, FL + 0.03, FL + 0.75, z - 0.02, z + 0.02)
    G.box("office_monitor", P["black"], (0.04, 0.34, 0.52), (6.95, FL + 1.1, -6.5), bv=0.005); G.box("office_monitor_screen", P["sky"], (0.01, 0.29, 0.47), (6.975, FL + 1.1, -6.5))
    G.cyl("office_monitor", P["black"], (6.95, FL + 0.79, -6.5), (6.95, FL + 0.95, -6.5), 0.03, 6)
    G.e("office_papers", P["white"], 7.1, 7.4, FL + 0.79, FL + 0.83, -6.1, -5.8)
    G.cyl("office_chair", P["black"], (7.9, FL + 0.03, -6.5), (7.9, FL + 0.45, -6.5), 0.04, 8); G.cyl("office_chair", P["black"], (7.9, FL + 0.03, -6.5), (7.9, FL + 0.07, -6.5), 0.27, 10)
    G.e("office_chair", P["black"], 7.65, 8.15, FL + 0.45, FL + 0.55, -6.75, -6.25, 0.02); G.e("office_chair", P["black"], 8.1, 8.18, FL + 0.55, FL + 1.1, -6.74, -6.26, 0.02)
    G.e("office_shelf", P["panel_grey"], 9.1, 9.48, FL + 0.03, FL + 2.0, -7.6, -6.2, 0.006)
    rnd = random.Random(2)
    for sh in range(4):
        z = -7.55
        while z < -6.3:
            w = rnd.choice((0.06, 0.08, 0.1))
            G.e("office_folders", rnd.choice((P["blue"], P["red"], P["green"], P["black"], P["white"])), 9.07, 9.1, FL + 0.2 + sh * 0.45, FL + 0.5 + sh * 0.45, z, z + w - 0.01); z += w
    # снаружи: вывеска, знаки, пожарный щит, ящик с песком, свет
    sign(G, C, "СКЛАД ТМЦ И ГСМ", (0, 5.36, -Z - 0.0), 7.0, 0.62, PI, P["white"], P["green"], th=0.42, name="sign_main", border=P["green"])
    wz = -Z + 0.012
    no_smoking(G, (13.3, 2.5, wz), PI, 0.35)
    sign(G, C, "КУРИТЬ\nЗАПРЕЩЕНО", (14.7, 2.5, wz), 1.3, 0.6, PI, P["white"], P["red"], th=0.17, name="sign_nosmoking_text", border=P["red"])
    sign(G, C, "ОГНЕОПАСНО", (14.0, 3.45, wz), 2.4, 0.5, PI, P["red"], P["white"], th=0.28, name="sign_flammable")
    f = frame_at((14.0, 1.55, wz), PI)
    G.slab("sign_flammable_tri", P["black"], [f(-0.42, -0.36, 0.02), f(0.42, -0.36, 0.02), f(0, 0.37, 0.02)], 0.03)
    G.slab("sign_flammable_tri", P["yellow"], [f(-0.33, -0.31, 0.025), f(0.33, -0.31, 0.025), f(0, 0.27, 0.025)], 0.03)
    G.slab("sign_flammable_tri", P["black"], [f(-0.1, -0.24, 0.03), f(0.1, -0.24, 0.03), f(0, 0.1, 0.03)], 0.03)
    fire_shield(G, C, (-14.2, 1.8, wz), PI); sand_box(G, C, (-14.2, 0.0, -Z - 0.5), PI)
    for dx in (-0.5, 0.0): extinguisher(G, (-13.0 + dx * 0.5, 0.0, -Z - 0.2), s=1.2)
    for x in (-13.5, 13.5): flood(G, (x, 5.5, -Z - 0.25), PI, 0.7, 1.3)
    for x in (-4, 4): flood(G, (x, 5.0, -Z - 0.35), PI, 1.0, 1.0)
    door(G, 'z', X, 1, -0.5, 0.5, FL, 2.3, P["door"], name="door_side")
    G.e("door_side_step", P["concrete"], X, X + 0.9, 0, FL, -0.8, 0.8); G.e("light_side", P["lamp"], X + 0.02, X + 0.14, 2.4, 2.48, -0.15, 0.15)
    for sz, sg in ((-Z, -1), (Z, 1)):
        for u in (-15.8, 15.8): downpipe(G, 'x', sz, sg, u, 5.7)
