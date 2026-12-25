"""КПП 4,6 × 3,2 м: сэндвич-панели, окна на дорогу и в торцы, дверь с крыльцом в +x, рабочее место охранника. Фасад к дороге — в −z."""
import math
from blib import *
import blib
PI = math.pi

def kpp(G, C):
    P = MT; X, Z, F, H = 2.3, 1.6, 0.35, 2.95
    fm = P["alu_dark"]
    # плита, цоколь, отмостка
    G.e("floor_slab", P["concrete"], -X - 0.03, X + 0.03, 0.0, F - 0.02, -Z - 0.03, Z + 0.03, 0.01)
    G.e("floor_finish", P["int_lino"], -X + 0.1, X - 0.1, F - 0.02, F, -Z + 0.1, Z - 0.1)
    # стены: наружная панель 0,1 м и внутренняя отделка
    fr = [(-1.85, 1.85, F + 0.95, F + 2.15)]; bk = [(-0.35, 0.55, F + 1.35, F + 2.05)]
    wl = [(-1.15, 1.15, F + 0.95, F + 2.15)]; er = [(-1.25, -0.25, F + 0.95, F + 2.15)]; dr = (0.15, 1.05, F, F + 2.1)
    facade(G, "wall_front", 'x', -Z, -1, -X, X, F, H, fr, seam=1.0, joint=0, mull=2, blinds=False, fm=fm)
    facade(G, "wall_back", 'x', Z, 1, -X, X, F, H, bk, seam=1.0, joint=0, mull=0, blinds=False, fm=fm)
    facade(G, "wall_left", 'z', -X, -1, -Z + 0.15, Z - 0.15, F, H, wl, seam=1.0, joint=0, mull=1, blinds=False, fm=fm)
    facade(G, "wall_right", 'z', X, 1, -Z + 0.15, Z - 0.15, F, H, er, [dr], seam=0, joint=0, mull=0, blinds=False, fm=fm)
    for (ax, c, sg, a, ops) in (('x', -Z + 0.15, -1, X - 0.15, fr), ('x', Z - 0.15, 1, X - 0.15, bk), ('z', -X + 0.15, -1, Z - 0.15, wl), ('z', X - 0.15, 1, Z - 0.15, er + [dr])):
        G.wall("wall_inner", P["int_plaster_paint"], ax, c, sg, 0.012, -a, a, F, H - 0.12, ops)
        for (u0, u1, v0, v1) in ops:
            if v0 > F: G.w("window_sill_in", P["pvc"], ax, c + sg * 0.05, c - sg * 0.16, u0 - 0.03, u1 + 0.03, v0 - 0.03, v0)
    door(G, 'z', X, 1, *dr, m=P["door"], glaz='top', hside=1)
    # углы, пояс, фартук цоколя — фирменный синий
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.e("wall_corner_trim", P["panel_blue"], sx * (X - 0.07), sx * (X + 0.012), F, H, sz * (Z - 0.0), sz * (Z + 0.012)); G.e("wall_corner_trim", P["panel_blue"], sx * (X), sx * (X + 0.012), F, H, sz * (Z - 0.07), sz * (Z + 0.012))
    for (x0, x1, z0, z1) in ((-X, X, -Z - 0.03, -Z), (-X, X, Z, Z + 0.03), (-X - 0.03, -X, -Z, Z), (X, X + 0.03, -Z, 0.13), (X, X + 0.03, 1.07, Z)): G.e("wall_drip", P["galv"], x0, x1, F - 0.05, F + 0.02, z0, z1)
    # кровля односкатная, уклон назад: профлист, лобовая доска, жёлоб, труба
    ov = 0.32; ya, yb = H + 0.30, H + 0.06
    G.slab("roof_slope", P["panel_blue"], [(-X - ov, ya, -Z - ov), (X + ov, ya, -Z - ov), (X + ov, yb, Z + ov), (-X - ov, yb, Z + ov)], 0.035)
    n = int((2 * (X + ov)) / 0.2)
    for i in range(n + 1): x = -X - ov + 0.02 + i * (2 * (X + ov) - 0.04) / n; G.beam("roof_ribs", P["panel_blue"], (x, ya + 0.028, -Z - ov), (x, yb + 0.028, Z + ov), 0.045, 0.028)
    G.prism("wall_gable", P["panel"], [(-X, H, -Z), (-X, ya - 0.05, -Z), (-X, yb - 0.0, Z), (-X, H, Z)], [(-X + 0.12, H, -Z), (-X + 0.12, ya - 0.05, -Z), (-X + 0.12, yb - 0.0, Z), (-X + 0.12, H, Z)])
    G.prism("wall_gable", P["panel"], [(X - 0.12, H, -Z), (X - 0.12, ya - 0.05, -Z), (X - 0.12, yb, Z), (X - 0.12, H, Z)], [(X, H, -Z), (X, ya - 0.05, -Z), (X, yb, Z), (X, H, Z)])
    G.e("wall_front_top", P["panel"], -X, X, H - 0.001, ya - 0.05, -Z, -Z + 0.12)
    G.e("roof_fascia", P["panel_blue"], -X - ov, X + ov, ya - 0.17, ya + 0.0, -Z - ov - 0.02, -Z - ov + 0.0)
    for sx in (-1, 1): G.slab("roof_fascia", P["panel_blue"], [(sx * (X + ov), ya, -Z - ov), (sx * (X + ov), ya - 0.15, -Z - ov), (sx * (X + ov), yb - 0.15, Z + ov), (sx * (X + ov), yb, Z + ov)], 0.02)
    G.e("roof_soffit", P["pvc"], -X - ov + 0.02, X + ov - 0.02, H + 0.115, H + 0.13, -Z - ov + 0.01, -Z)
    G.cyl("roof_gutter", P["galv"], (-X - ov, yb - 0.09, Z + ov + 0.05), (X + ov, yb - 0.09, Z + ov + 0.05), 0.055, 12)
    G.cyl("pipe_downspout", P["galv"], (-X + 0.1, yb - 0.1, Z + ov + 0.05), (-X + 0.1, yb - 0.35, Z + 0.07), 0.04, 10); G.cyl("pipe_downspout", P["galv"], (-X + 0.1, yb - 0.35, Z + 0.07), (-X + 0.1, 0.25, Z + 0.07), 0.04, 10); G.cyl("pipe_downspout", P["galv"], (-X + 0.1, 0.25, Z + 0.07), (-X + 0.1, 0.12, Z + 0.25), 0.04, 10)
    for y in (0.8, 1.8, 2.6): G.e("pipe_clip", P["steel"], -X + 0.05, -X + 0.15, y, y + 0.03, Z, Z + 0.12)
    # крыльцо: площадка и ступень с противоскользящей кромкой, поручни из нержавейки, козырёк на тягах
    G.e("stairs_porch", P["concrete"], X + 0.03, X + 1.25, 0, F - 0.03, -0.2, 1.4, 0.012); G.e("stairs_porch", P["concrete"], X + 1.25, X + 1.57, 0, F / 2 - 0.01, -0.2, 1.4, 0.012)
    for (x, y) in ((X + 1.21, F - 0.03), (X + 1.53, F / 2 - 0.01)): G.e("stairs_nosing", P["yellow"], x - 0.03, x + 0.035, y - 0.004, y + 0.006, -0.18, 1.38)
    G.e("stairs_grate", P["steel"], X + 0.12, X + 0.72, F - 0.03, F - 0.018, 0.2, 1.0)
    for z in (-0.12, 1.32): railing(G, [(X + 0.1, F - 0.03, z), (X + 1.18, F - 0.03, z)], 1.05, P["stainless"], post=1.1, mid=2); G.cyl("rails", P["stainless"], (X + 1.18, F + 1.02, z), (X + 1.5, F / 2 + 0.95, z), 0.022, 8); G.cyl("rails", P["stainless"], (X + 1.5, 0.16, z), (X + 1.5, F / 2 + 0.95, z), 0.02, 8)
    G.slab("roof_canopy", P["panel_blue"], [(X, F + 2.38, -0.15), (X + 1.15, F + 2.26, -0.15), (X + 1.15, F + 2.26, 1.35), (X, F + 2.38, 1.35)], 0.05)
    for z in (-0.05, 1.25): G.cyl("roof_canopy_rod", P["stainless"], (X + 0.02, F + 2.55, z), (X + 0.95, F + 2.30, z), 0.01, 8)
    # оборудование снаружи
    ac_unit(G, (-1.2, 2.25, Z), 0.0)
    flood(G, (-X + 0.25, H - 0.02, -Z - 0.25), PI, 0.5); flood(G, (X - 0.25, H - 0.02, -Z - 0.25), PI, 0.5)
    G.beam("equip_cam", P["white"], (-X - 0.02, H - 0.25, -Z - 0.02), (-X - 0.18, H - 0.25, -Z - 0.18), 0.04, 0.04); G.cyl("equip_cam", P["white"], (-X - 0.18, H - 0.29, -Z - 0.05), (-X - 0.18, H - 0.33, -Z - 0.36), 0.045, 14); G.cyl("equip_cam", P["black"], (-X - 0.18, H - 0.328, -Z - 0.35), (-X - 0.18, H - 0.332, -Z - 0.366), 0.036, 14)
    G.cyl("equip_antenna", P["galv"], (X - 0.35, H, Z + 0.06), (X - 0.35, H + 2.6, Z + 0.06), 0.02, 8); G.cyl("equip_antenna", P["white"], (X - 0.35, H + 2.6, Z + 0.06), (X - 0.35, H + 3.5, Z + 0.06), 0.012, 8)
    for y in (H - 0.6, H - 0.1): G.e("equip_antenna", P["steel"], X - 0.39, X - 0.31, y, y + 0.03, Z, Z + 0.09)
    sign(G, C, "КПП", (0, H + 0.10 - 0.18, -Z - ov - 0.0), 0.9, 0.0001, PI, P["panel_blue"], P["white"], th=0.0001) if False else None
    sign(G, C, "КПП  ·  ПРОЕКТ «ЁШЛИК-1»", (0, F + 2.39, -Z), 2.5, 0.26, PI, P["panel_blue"], P["white"], th=0.13)
    sign(G, C, "ПРЕДЪЯВИ ПРОПУСК", (1.18, F + 0.58, -Z), 1.15, 0.26, PI, P["white"], P["red"], th=0.105)
    sign(G, C, "ВЕДЁТСЯ ВИДЕОНАБЛЮДЕНИЕ", (-1.1, F + 0.58, -Z), 1.3, 0.22, PI, P["yellow"], P["black"], th=0.075)
    # внутри: стол вдоль окна, пульт шлагбаума, монитор, телефон, журнал, кресло, шкаф ключей, обогреватель, огнетушитель, светильник
    G.e("furn_desk", P["int_wood_light"], -1.9, 1.5, F + 0.74, F + 0.77, -Z + 0.17, -Z + 0.80, 0.004)
    for x in (-1.86, -0.3, 1.44): G.e("furn_desk", P["int_wood_light"], x, x + 0.025, F, F + 0.74, -Z + 0.2, -Z + 0.76)
    for x in (-0.75, -0.12): G.box("furn_monitor", P["black"], (0.54, 0.32, 0.025), (x, F + 1.05, -Z + 0.36), (0.0, 0.0, 0), 0.006); G.box("furn_monitor_scr", P["dark"], (0.51, 0.29, 0.004), (x, F + 1.05, -Z + 0.375), (0, 0, 0)); G.cyl("furn_monitor", P["black"], (x, F + 0.77, -Z + 0.34), (x, F + 0.92, -Z + 0.34), 0.018, 8); G.e("furn_monitor", P["black"], x - 0.11, x + 0.11, F + 0.77, F + 0.78, -Z + 0.27, -Z + 0.43)
    G.e("furn_keyboard", P["black"], -0.68, -0.24, F + 0.77, F + 0.785, -Z + 0.55, -Z + 0.70, 0.004); G.e("furn_mouse", P["black"], -0.12, -0.06, F + 0.77, F + 0.795, -Z + 0.58, -Z + 0.68, 0.01)
    G.box("equip_panel", P["panel_grey"], (0.30, 0.09, 0.20), (0.45, F + 0.82, -Z + 0.52), (0.25, 0, 0), 0.006)
    for i, m in enumerate(("green", "red", "yellow")): G.cyl("equip_button", P[m], (0.36 + i * 0.09, F + 0.85, -Z + 0.53), (0.36 + i * 0.09, F + 0.885, -Z + 0.54), 0.018, 12)
    G.box("furn_phone", P["black"], (0.17, 0.06, 0.20), (0.85, F + 0.80, -Z + 0.50), (0.1, 0.2, 0), 0.01); G.beam("furn_phone", P["black"], (0.80, F + 0.86, -Z + 0.42), (0.80, F + 0.86, -Z + 0.60), 0.045, 0.03)
    G.box("furn_journal", P["blue"], (0.30, 0.03, 0.21), (1.22, F + 0.785, -Z + 0.50), (0, -0.15, 0)); G.box("furn_journal", P["white"], (0.21, 0.004, 0.30), (-1.15, F + 0.773, -Z + 0.52), (0, 0.12, 0)); G.cyl("furn_mug", P["white"], (-1.5, F + 0.77, -Z + 0.45), (-1.5, F + 0.865, -Z + 0.45), 0.04, 16)
    cx, cz = -0.45, -0.25
    G.box("furn_chair", P["int_fabric"], (0.48, 0.08, 0.46), (cx, F + 0.48, cz), (0, 0.3, 0), 0.025); G.box("furn_chair", P["int_fabric"], (0.46, 0.58, 0.07), (cx + 0.07, F + 0.86, cz + 0.24), (0.12, 0.3, 0), 0.025); G.cyl("furn_chair", P["steel"], (cx, F + 0.1, cz), (cx, F + 0.44, cz), 0.025, 10)
    for i in range(5): a = i * math.tau / 5; G.beam("furn_chair", P["black"], (cx, F + 0.10, cz), (cx + 0.29 * math.cos(a), F + 0.07, cz + 0.29 * math.sin(a)), 0.04, 0.03); G.cyl("furn_chair", P["black"], (cx + 0.29 * math.cos(a) - 0.015, F + 0.03, cz + 0.29 * math.sin(a)), (cx + 0.29 * math.cos(a) + 0.015, F + 0.03, cz + 0.29 * math.sin(a)), 0.03, 10)
    G.e("furn_locker", P["panel_grey"], -2.1, -1.55, F, F + 1.85, 0.98, 1.42, 0.008); G.e("furn_locker_gap", P["seam"], -1.828, -1.822, F + 0.06, F + 1.80, 0.975, 0.98)
    G.e("equip_keybox", P["panel_grey"], 1.0, 1.4, F + 1.25, F + 1.75, 1.36, 1.44, 0.006); G.e("furn_sofa", P["int_leather"], -1.3, 0.35, F + 0.12, F + 0.46, 0.9, 1.42, 0.03); G.e("furn_sofa", P["int_leather"], -1.3, 0.35, F + 0.46, F + 0.82, 1.28, 1.42, 0.03)
    G.e("equip_heater", P["white"], -2.13, -2.06, F + 0.15, F + 0.62, -0.7, 0.5, 0.01)
    extinguisher(G, (1.95, F, 1.25)); G.cyl("furn_hook", P["steel"], (1.7, F + 1.7, 1.44), (1.7, F + 1.7, 1.36), 0.01, 6)
    G.e("wall_ceiling", P["pvc"], -X + 0.12, X - 0.12, H - 0.12, H - 0.10, -Z + 0.12, Z - 0.12)
    for x in (-0.9, 0.9): G.e("light_panel", P["lamp"], x - 0.3, x + 0.3, H - 0.128, H - 0.119, -0.3, 0.3); blib.LIGHTS.append((x, H - 0.25, 0.0))
