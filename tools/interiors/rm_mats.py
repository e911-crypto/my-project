"""Материалы помещений: ключ → свойства для игры (scripts/world/room_set.gd) и средний цвет для расчёта света.
c — цвет (sRGB 0…1), r — шероховатость, m — металл; d/n/q — текстуры цвета, рельефа, шероховатости (множитель); s — размер текстуры, м; nk — сила рельефа;
g — вдоль какой оси идёт волокно (0 x, 1 y, 2 z); tile — [ширина, высота, шов, фаска, сдвиг x, сдвиг z]; gc — цвет шва; tv — разброс тона плиток; pv — разброс тона кусочков; e — свечение; uv — по развёртке."""
T = "res://assets/rooms/tex/"; X = "res://assets/textures/"
def M(c, r=0.5, m=0.0, **k): return dict(c=list(c), r=r, m=m, **k)
PL = dict(n=T + "peel_n.png", s=0.12, nk=0.10, q=T + "smudge.png")
MATS = {
    "floor_hall": M((0.97, 0.96, 0.93), 0.30, d=T + "speckle.png", s=0.6, tile=[0.6, 0.6, 0.0025, 0.0012, 0.2, 0.1], gc=[0.42, 0.41, 0.40], tv=0.035, q=T + "smudge.png"),
    "skirt": M((0.93, 0.92, 0.89), 0.32, d=T + "speckle.png", s=0.6, tile=[0.6, 9.0, 0.0025, 0.0012, 0.2, 0.1], gc=[0.42, 0.41, 0.40], tv=0.035),
    "floor_kit": M((0.78, 0.765, 0.735), 0.52, d=T + "speckle.png", s=0.6, tile=[0.3, 0.3, 0.004, 0.0015, 0.05, 0.02], gc=[0.30, 0.30, 0.30], tv=0.05, n=T + "peel_n.png", nk=0.16, q=T + "smudge.png"),
    "skirt_kit": M((0.78, 0.765, 0.735), 0.5, d=T + "speckle.png", s=0.6, tile=[0.3, 9.0, 0.004, 0.0015, 0.05, 0.02], gc=[0.30, 0.30, 0.30], tv=0.05),
    "tile_white": M((0.90, 0.905, 0.90), 0.09, tile=[0.3, 0.2, 0.0025, 0.0018, 0.0, -0.085], gc=[0.72, 0.72, 0.71], tv=0.02, tt=0.006, n=T + "peel_n.png", s=0.25, nk=0.05),
    "paint_white": M((0.90, 0.885, 0.85), 0.62, n=T + "roller_n.png", s=0.3, nk=0.22), "paint_kit": M((0.90, 0.90, 0.88), 0.55, n=T + "roller_n.png", s=0.3, nk=0.2), "paint_sage": M((0.55, 0.60, 0.545), 0.60, n=T + "roller_n.png", s=0.3, nk=0.22),
    "ceil_tile": M((0.99, 0.99, 0.98), 0.95, d=T + "ceil.png", n=T + "ceil_n.png", s=0.6, nk=1.0, tv=0.012, ceil=1), "tbar": M((0.90, 0.90, 0.89), 0.45),
    "oak_x": M((0.97, 0.985, 0.90), 0.45, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=1.2, nk=0.5, g=0, q=T + "smudge.png"), "oak_z": M((0.97, 0.985, 0.90), 0.45, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=1.2, nk=0.5, g=1, q=T + "smudge.png", tile=[9.0, 0.595, 0.002, 0.001, 0, 0.0], gc=[0.05, 0.05, 0.05], tv=0.06),
    "hpl_grey": M((0.42, 0.43, 0.44), 0.45, **PL), "stone_white": M((0.91, 0.905, 0.89), 0.22, q=T + "smudge.png", s=0.8),
    "steel": M((0.79, 0.785, 0.77), 0.36, 1.0, n=T + "brush_n.png", q=T + "brush_q.png", s=0.5, nk=0.35, g=0), "steel_pot": M((0.80, 0.795, 0.78), 0.24, 1.0, q=T + "smudge.png", n=T + "peel_n.png", s=0.4, nk=0.015), "steel_dark": M((0.30, 0.29, 0.28), 0.5, 0.8, **PL), "chrome": M((0.86, 0.865, 0.87), 0.08, 1.0), "alu": M((0.80, 0.81, 0.82), 0.34, 1.0, q=T + "brush_q.png", s=0.3), "alu_dark": M((0.16, 0.17, 0.185), 0.42, 0.3, **PL),
    "galv": M((0.68, 0.70, 0.71), 0.42, 0.9, q=T + "smudge.png", s=0.3), "cast_iron": M((0.10, 0.098, 0.095), 0.62, 0.5, n=T + "roller_n.png", s=0.1, nk=0.5),
    "powder_white": M((0.90, 0.90, 0.885), 0.42, **PL), "powder_grey": M((0.62, 0.635, 0.64), 0.45, **PL), "powder_black": M((0.055, 0.057, 0.06), 0.46, **PL), "paint_red": M((0.72, 0.045, 0.035), 0.24, **PL), "pvc": M((0.92, 0.92, 0.905), 0.32, **PL),
    "plastic_white": M((0.90, 0.90, 0.88), 0.36, **PL), "plastic_black": M((0.045, 0.045, 0.047), 0.45, **PL), "plastic_grey": M((0.42, 0.43, 0.44), 0.45, **PL), "plastic_red": M((0.70, 0.07, 0.05), 0.38, **PL), "plastic_orange": M((0.93, 0.36, 0.04), 0.33, **PL), "plastic_blue": M((0.05, 0.25, 0.62), 0.38, **PL), "plastic_green": M((0.08, 0.45, 0.17), 0.40, **PL), "plastic_yellow": M((0.92, 0.70, 0.05), 0.38, **PL),
    "plastic_tray": M((0.50, 0.235, 0.115), 0.44, n=T + "roller_n.png", s=0.06, nk=0.3, q=T + "smudge.png"), "plastic_tray2": M((0.44, 0.20, 0.10), 0.48, n=T + "roller_n.png", s=0.06, nk=0.3, q=T + "smudge.png"),
    "ceramic": M((0.93, 0.93, 0.915), 0.10, q=T + "smudge.png", s=0.4), "mirror": M((0.90, 0.91, 0.91), 0.015, 1.0), "planter": M((0.70, 0.69, 0.665), 0.75, n=T + "roller_n.png", s=0.3, nk=0.6), "soil": M((0.17, 0.12, 0.085), 0.95, n=T + "roller_n.png", s=0.06, nk=2.0),
    "rubber": M((0.12, 0.12, 0.12), 0.85), "rubber_mat": M((0.17, 0.17, 0.175), 0.9, n=T + "roller_n.png", s=0.05, nk=1.5), "carpet": M((0.235, 0.24, 0.255), 0.97, n=T + "roller_n.png", s=0.03, nk=2.0), "bin_bag": M((0.62, 0.66, 0.70), 0.35, n=T + "roller_n.png", s=0.25, nk=2.0),
    "blind": M((0.86, 0.855, 0.83), 0.85, trans=0.45, n=X + "fabric_pattern_05/nor.jpg", s=0.12, nk=0.3), "paper": M((0.93, 0.93, 0.915), 0.85), "reflective": M((0.80, 0.82, 0.80), 0.35, n=T + "peel_n.png", s=0.02, nk=0.6),
    "ice": M((0.86, 0.92, 0.95), 0.22, n=T + "roller_n.png", s=0.12, nk=2.0), "can": M((0.72, 0.52, 0.26), 0.35, 0.85, q=T + "smudge.png", s=0.2), "sack": M((0.86, 0.845, 0.80), 0.7, n=X + "fabric_pattern_05/nor.jpg", s=0.1, nk=0.8), "paper_bag": M((0.70, 0.56, 0.39), 0.85, n=T + "roller_n.png", s=0.2, nk=1.2), "oven_dark": M((0.02, 0.018, 0.016), 0.6),
    "lamp": M((1.0, 0.99, 0.96), 0.5, e=1.0), "lamp_warm": M((1.0, 0.90, 0.74), 0.5, e=0.9), "lamp_uv": M((0.55, 0.62, 1.0), 0.4, e=0.25), "led_red": M((1.0, 0.08, 0.04), 0.3, e=0.35), "led_green": M((0.15, 1.0, 0.35), 0.3, e=0.3),
    "sign": M((1, 1, 1), 0.38, uv=1, d=T + "signs.png"), "sign_lit": M((1, 1, 1), 0.3, uv=1, d=T + "signs.png", el=0.045), "sign_tv": M((1, 1, 1), 0.12, uv=1, d=T + "signs.png", el=0.05, dk=0.06),
    "glass_pane": M((0.93, 0.97, 0.955), 0.02, glass=1), "glass_edge": M((0.20, 0.50, 0.41), 0.10, glass=2), "glass_ware": M((0.96, 0.98, 0.975), 0.02, glass=1), "water_bottle": M((0.50, 0.72, 0.90), 0.05, glass=3),
}
for k, c in dict(navy=(0.085, 0.115, 0.20), orange=(0.90, 0.33, 0.05), green=(0.16, 0.23, 0.14), grey=(0.33, 0.34, 0.36)).items(): MATS["fabric_" + k] = M(c, 0.92, n=X + "denim_twill/nor.jpg", s=0.25, nk=0.9, uv=1, uvs=1.3)
F = lambda c, r=0.45, **k: M(c, r, n=T + "roller_n.png", s=0.045, nk=k.pop("nk", 0.6), pv=k.pop("pv", 0.12), **k)
MATS.update({"food_rice": F((0.90, 0.875, 0.80), 0.35), "food_buck": F((0.36, 0.22, 0.13), 0.5, pv=0.3), "food_pea": F((0.42, 0.56, 0.16), 0.3), "food_puree": F((0.90, 0.80, 0.52), 0.42), "food_pasta": F((0.90, 0.77, 0.47), 0.28, nk=0.2), "food_cutlet": F((0.42, 0.215, 0.095), 0.38, nk=1.6, pv=0.18), "food_chicken": F((0.66, 0.38, 0.14), 0.27, nk=1.3, pv=0.18), "food_sauce": F((0.38, 0.17, 0.06), 0.14),
    "food_tomato": F((0.74, 0.115, 0.05), 0.16, nk=0.2), "food_cucumber": F((0.55, 0.68, 0.32), 0.22, nk=0.3, pv=0.16), "food_leaf": F((0.30, 0.47, 0.13), 0.4, pv=0.3), "food_onionw": F((0.86, 0.82, 0.80), 0.3), "food_beet": F((0.36, 0.03, 0.10), 0.24, pv=0.2), "food_potato": F((0.86, 0.77, 0.50), 0.35), "food_carrot": F((0.89, 0.40, 0.07), 0.3), "food_cabbage": F((0.84, 0.88, 0.66), 0.32, pv=0.14), "food_herb": F((0.15, 0.32, 0.08), 0.5, pv=0.3),
    "food_borsch": M((0.52, 0.095, 0.045), 0.05, n=T + "peel_n.png", s=0.12, nk=0.05), "food_pea_soup": M((0.72, 0.56, 0.24), 0.08, n=T + "peel_n.png", s=0.12, nk=0.05), "food_bread": F((0.89, 0.79, 0.58), 0.9, nk=1.5), "food_rye": F((0.39, 0.25, 0.145), 0.9, nk=1.5), "food_crust": F((0.44, 0.24, 0.10), 0.7), "food_dough": F((0.90, 0.85, 0.73), 0.6, nk=0.3), "food_flour": F((0.93, 0.92, 0.885), 0.97), "food_bun": F((0.71, 0.41, 0.15), 0.28, nk=0.4, pv=0.14),
    "food_salt": F((0.93, 0.93, 0.92), 0.8, nk=1.5), "food_pepper": F((0.20, 0.165, 0.13), 0.9, nk=2.0), "drink_kompot": M((0.50, 0.17, 0.06), 0.04), "drink_tea": M((0.40, 0.155, 0.03), 0.04)})
AVG = {T + "speckle.png": 0.604, T + "ceil.png": 0.85, X + "oak_veneer_01/diff.jpg": (0.36, 0.21, 0.096), T + "signs.png": 0.10}   # средний цвет текстуры, линейный
SCAN = {"SchoolChair_01_0": dict(avg=(0.06, 0.09, 0.16)), "SchoolChair_01_0@b": dict(avg=(0.06, 0.09, 0.16), c=[0.93, 0.97, 1.0]), "SchoolChair_01_0@c": dict(avg=(0.06, 0.09, 0.16), c=[1.0, 0.96, 0.93]), "sweet_potato_0@p": dict(avg=(0.42, 0.29, 0.15), c=[1.25, 1.45, 1.15], ds=0.75)}
# --- диспетчерская
MATS.update({
    "carpet_tile": M((0.255, 0.275, 0.305), 0.96, n=T + "roller_n.png", s=0.03, nk=2.0, tile=[0.5, 0.5, 0.0010, 0.0012, 0.07, 0.07], gc=[0.12, 0.125, 0.135], tv=0.07),
    "floor_lam": M((1.0, 1.0, 1.0), 0.42, d=X + "laminate_floor_02/diff.jpg", n=X + "laminate_floor_02/nor.jpg", s=1.7, nk=0.6, q=T + "smudge.png"),
    "floor_esd": M((0.80, 0.82, 0.83), 0.34, d=T + "speckle.png", s=0.6, tile=[0.6, 0.6, 0.0016, 0.0006, 0.05, 0.12], gc=[0.30, 0.31, 0.32], tv=0.03, q=T + "smudge.png"),
    "paint_blue": M((0.43, 0.50, 0.565), 0.60, n=T + "roller_n.png", s=0.3, nk=0.22),
    "hpl_white": M((0.88, 0.88, 0.87), 0.40, **PL), "hpl_dark": M((0.165, 0.17, 0.18), 0.48, n=T + "peel_n.png", s=0.06, nk=0.3, q=T + "smudge.png"), "hpl_sage": M((0.52, 0.565, 0.515), 0.42, **PL), "hpl_navy": M((0.10, 0.145, 0.25), 0.5, n=T + "roller_n.png", s=0.05, nk=0.4),
    "leather_dark": M((0.115, 0.11, 0.105), 0.5, n=X + "pebbled_leather/nor.jpg", s=0.35, nk=0.3, uv=1, uvs=2.5), "key": M((0.085, 0.087, 0.09), 0.55, n=T + "peel_n.png", s=0.02, nk=0.2),
    "lcd_off": M((0.012, 0.013, 0.016), 0.14), "lcd_grey": M((0.40, 0.45, 0.40), 0.2), "glass_dark": M((0.018, 0.019, 0.021), 0.06), "water": M((0.62, 0.70, 0.71), 0.03), "led_amber": M((1.0, 0.62, 0.08), 0.3, e=0.3),
    "signd": M((1, 1, 1), 0.38, uv=1, d=T + "signs_dispatch.png"), "signd_lit": M((1, 1, 1), 0.3, uv=1, d=T + "signs_dispatch.png", el=0.045), "signd_tv": M((1, 1, 1), 0.12, uv=1, d=T + "signs_dispatch.png", el=0.05, dk=0.06)})
AVG.update({X + "laminate_floor_02/diff.jpg": 0.3, T + "signs_dispatch.png": 0.35})
# --- АБК
MATS.update({
    "floor_lino": M((0.80, 0.80, 0.775), 0.36, d=T + "speckle.png", s=0.4, tile=[2.0, 60.0, 0.0018, 0.0003, 0.0, 0.0], gc=[0.36, 0.36, 0.35], tv=0.015, q=T + "smudge.png"),
    "paint_sand": M((0.80, 0.755, 0.67), 0.60, n=T + "roller_n.png", s=0.3, nk=0.22), "paint_grey": M((0.68, 0.69, 0.69), 0.58, n=T + "roller_n.png", s=0.3, nk=0.22), "concrete_int": M((0.60, 0.595, 0.58), 0.85, n=T + "roller_n.png", s=0.4, nk=0.8),
    "walnut_x": M((0.56, 0.435, 0.345), 0.42, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=1.2, nk=0.5, g=0, q=T + "smudge.png"), "walnut_z": M((0.56, 0.435, 0.345), 0.42, d=X + "oak_veneer_01/diff.jpg", n=X + "oak_veneer_01/nor.jpg", s=1.2, nk=0.5, g=2, q=T + "smudge.png"),
    "hpl_navy2": M((0.20, 0.27, 0.38), 0.42, **PL), "chair_sand": M((0.80, 0.72, 0.58), 0.40, **PL), "leather_white": M((0.86, 0.86, 0.845), 0.42, n=X + "pebbled_leather/nor.jpg", s=0.35, nk=0.3, uv=1, uvs=2.5), "curtain": M((0.60, 0.72, 0.74), 0.85, trans=0.3, n=X + "fabric_pattern_05/nor.jpg", s=0.12, nk=0.3),
    "box_kraft": M((0.63, 0.49, 0.345), 0.82, n=T + "roller_n.png", s=0.08, nk=0.4), "box_med1": M((0.86, 0.60, 0.55), 0.55), "box_med2": M((0.55, 0.74, 0.66), 0.55), "bottle_brown": M((0.17, 0.075, 0.025), 0.12), "bottle_water": M((0.72, 0.85, 0.93), 0.05, glass=3),
    "rubber_yellow": M((0.90, 0.66, 0.06), 0.8), "glove": M((0.26, 0.24, 0.20), 0.8), "brush": M((0.055, 0.052, 0.05), 0.95, n=T + "roller_n.png", s=0.01, nk=2.5), "paint_motor": M((0.13, 0.28, 0.42), 0.45, **PL), "tube_glass": M((0.90, 0.91, 0.94), 0.15), "led_blue": M((0.35, 0.68, 1.0), 0.2, e=0.12), "led_white": M((1.0, 0.98, 0.94), 0.4, e=0.45),
    "signa": M((1, 1, 1), 0.38, uv=1, d=T + "signs_abk.png"), "signa_lit": M((1, 1, 1), 0.3, uv=1, d=T + "signs_abk.png", el=0.045), "signa_tv": M((1, 1, 1), 0.12, uv=1, d=T + "signs_abk.png", el=0.05, dk=0.06)})
AVG[T + "signs_abk.png"] = 0.42
# --- вахтовый городок
FB = lambda c, d=None, uvs=0.5, nk=0.35, **k: M(c, 0.93, n=X + "fabric_pattern_05/nor.jpg", nk=nk, uv=1, uvs=uvs, **(dict(d=T + d) if d else {}), **k)
MATS.update({
    "linen_white": FB((0.90, 0.90, 0.885), uvs=0.22, nk=0.22), "duvet_blue": FB((0.36, 0.45, 0.57), "stripe.png", 0.40), "duvet_grey": FB((0.62, 0.635, 0.64), "stripe.png", 0.26), "duvet_check": FB((0.50, 0.56, 0.50), "check.png", 0.24), "duvet_rose": FB((0.76, 0.58, 0.575), uvs=0.25), "duvet_sand": FB((0.80, 0.745, 0.65), "check.png", 0.12),
    "towel_white": M((0.90, 0.90, 0.88), 0.97, n=T + "roller_n.png", s=0.02, nk=2.2), "towel_blue": M((0.23, 0.38, 0.56), 0.97, n=T + "roller_n.png", s=0.02, nk=2.2), "towel_rose": M((0.74, 0.47, 0.49), 0.97, n=T + "roller_n.png", s=0.02, nk=2.2),
    "curtain_grey": M((0.61, 0.615, 0.60), 0.88, trans=0.22, n=X + "fabric_pattern_05/nor.jpg", s=0.12, nk=0.3), "curtain_rose": M((0.80, 0.69, 0.64), 0.88, trans=0.3, n=X + "fabric_pattern_05/nor.jpg", s=0.12, nk=0.3),
    "rug_grey": M((0.34, 0.345, 0.35), 0.97, n=T + "roller_n.png", s=0.03, nk=2.2), "rug_navy": M((0.13, 0.17, 0.25), 0.97, n=T + "roller_n.png", s=0.03, nk=2.2), "rug_sand": M((0.61, 0.54, 0.44), 0.97, n=T + "roller_n.png", s=0.03, nk=2.2),
    "paint_ceil": M((0.93, 0.93, 0.915), 0.75, n=T + "roller_n.png", s=0.3, nk=0.2), "opal": M((0.93, 0.92, 0.89), 0.3), "acryl": M((0.93, 0.94, 0.95), 0.08), "leaf_green": M((0.22, 0.36, 0.16), 0.55, n=T + "roller_n.png", s=0.02, nk=1.0),
    "signc": M((1, 1, 1), 0.38, uv=1, d=T + "signs_camp.png"), "signc_lit": M((1, 1, 1), 0.3, uv=1, d=T + "signs_camp.png", el=0.045), "signc_tv": M((1, 1, 1), 0.12, uv=1, d=T + "signs_camp.png", el=0.05, dk=0.06)})
AVG[T + "signs_camp.png"] = 0.42; AVG[T + "stripe.png"] = 0.765; AVG[T + "check.png"] = 0.536
MATS["frost"] = M((0.86, 0.90, 0.90), 0.55, n=T + "peel_n.png", s=0.10, nk=0.25, frost=0.86)      # матовое стекло душевых (shaders/interior_frost.gdshader)
MATS["ground_"] = M((0.58, 0.54, 0.47), 0.95)      # земля за окнами (только «преграды» расчёта света)
