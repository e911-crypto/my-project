p='bld_a.py'; s=open(p).read()
def R(a,b):
    global s
    assert s.count(a)==1, a[:60]; s=s.replace(a,b)
R('''    G.e("interior_floor", P["tile"], -9.86, 9.86, 0.29, 0.315, -5.86, 5.86)''',
  '''    G.e("interior_floor", P["int_tile_int"], -9.86, 2.0, 0.29, 0.315, -5.86, 5.86)            # зал — керамическая плитка
    G.e("interior_floor", P["int_tile_antiskid"], 2.0, 9.86, 0.29, 0.315, -5.86, 5.86)         # кухня — противоскользящая плитка''')
R('''    G.wall("interior_partition", P["white"], 'z', 2.0, -1, 0.12, -5.85, 5.85, FLr, 3.8, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    G.e("interior_kitchen_core", P["dark"], 2.5, 9.8, FLr, 3.78, -5.8, 5.8)''',
  '''    G.wall("interior_partition", P["int_plaster_paint"], 'z', 2.0, -1, 0.12, -5.85, 5.85, FLr, 3.8, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    canteen_interior(G, C, P, FLr, vf, kf, ve, wb, kb, ke)''')
s=s.replace('''# =============================================================== Столовая 20×12
def canteen(G, C):''','''# =============================================================== Столовая: внутренняя отделка и кухня
def lining(G, P, ax, c, sg, a0, a1, y0, y1, ops, m, t=0.012, inset=0.15):
    """Внутренняя отделка стены (штукатурка, кафель) — тонкий слой по внутренней грани с теми же проёмами."""
    G.wall("interior_lining", m, ax, c - sg * inset, sg, t, a0, a1, y0, y1, ops)

def canteen_interior(G, C, P, FLr, vf, kf, ve, wb, kb, ke):
    ST = P["stainless"]; BK = P["black"]
    ent = [(-0.9, 0.9, 0.3, 2.5)]
    # стены зала (x < 2): светлая окрашенная штукатурка; кухня: белый кафель до 2,1 м, выше — штукатурка
    lining(G, P, 'x', -6, -1, -9.85, 1.88, FLr, 3.78, vf + ent, P["int_plaster_paint"])
    lining(G, P, 'x', 6, 1, -9.85, 1.88, FLr, 3.78, wb, P["int_plaster_paint"])
    lining(G, P, 'z', -10, -1, -5.85, 5.85, FLr, 3.78, ve, P["int_plaster_paint"])
    G.wall("interior_lining", P["int_plaster_paint"], 'z', 1.88, -1, 0.012, -5.85, 5.85, FLr, 3.78, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    for (ax, c, sg, a0, a1, ops) in (('x', -6, -1, 2.13, 9.85, kf), ('x', 6, 1, 2.13, 9.85, kb + [(5.4, 6.6, 0.3, 2.4)]), ('z', 10, 1, -5.85, 5.85, ke)):
        lining(G, P, ax, c, sg, a0, a1, FLr, 2.1, ops, P["int_tile_wall"])
        lining(G, P, ax, c, sg, a0, a1, 2.1, 3.78, ops, P["int_plaster_paint"])
    G.wall("interior_lining", P["int_tile_wall"], 'z', 2.12, 1, 0.012, -5.85, 5.85, FLr, 2.1, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    G.e("interior_ceiling", P["int_plaster"], -9.85, 9.85, 3.765, 3.78, -5.85, 5.85)
    # плинтус зала
    for (x0, x1, z0, z1) in ((-9.85, 1.88, -5.85, -5.83), (-9.85, 1.88, 5.83, 5.85), (-9.85, -9.83, -5.85, 5.85)):
        G.e("interior_skirting", P["wood"], x0, x1, FLr, FLr + 0.07, z0, z1)
    # ---------------- кухня
    k0, k1 = 2.14, 9.84
    def counter(x0, x1, z0, z1, h=0.86):        # производственный стол из нержавейки: столешница, полка, ножки
        G.e("kitchen_table", ST, x0, x1, FLr + h - 0.04, FLr + h, z0, z1, 0.004)
        G.e("kitchen_table", ST, x0 + 0.03, x1 - 0.03, FLr + 0.18, FLr + 0.2, z0 + 0.03, z1 - 0.03)
        for (x, z) in ((x0 + 0.04, z0 + 0.04), (x1 - 0.04, z0 + 0.04), (x0 + 0.04, z1 - 0.04), (x1 - 0.04, z1 - 0.04)):
            G.cyl("kitchen_table_leg", ST, (x, FLr, z), (x, FLr + h - 0.04, z), 0.02, 8)
    # вдоль фасада (z = −5,85): разделочные столы под окнами, доски, ножи, миски
    counter(2.6, 4.6, -5.84, -5.14); counter(4.7, 6.7, -5.84, -5.14); counter(6.8, 8.8, -5.84, -5.14)
    for x in (3.0, 5.2, 7.4):
        G.e("kitchen_board", P["int_wood_light"], x - 0.25, x + 0.25, FLr + 0.86, FLr + 0.885, -5.6, -5.3, 0.004)
        G.e("kitchen_knife", ST, x + 0.3, x + 0.5, FLr + 0.865, FLr + 0.872, -5.42, -5.4)
        G.cyl("kitchen_bowl", ST, (x + 0.55, FLr + 0.86, -5.55), (x + 0.55, FLr + 0.95, -5.55), 0.13, 14, r2=0.16)
    # остров горячего цеха под вытяжками: две электроплиты, жарочный шкаф, сковорода, пищеварочный котёл
    zc = -2.5
    for (x, kind) in ((3.3, "plate"), (4.2, "plate"), (5.1, "oven"), (6.0, "skillet"), (7.0, "kettle")):
        G.e("kitchen_cook_body", ST, x - 0.44, x + 0.44, FLr, FLr + 0.85, zc - 0.45, zc + 0.45, 0.01)
        G.e("kitchen_cook_plinth", BK, x - 0.42, x + 0.42, FLr, FLr + 0.1, zc - 0.43, zc + 0.43)
        for sz in (-1, 1):
            for i in range(3): G.cyl("kitchen_knob", BK, (x - 0.25 + i * 0.25, FLr + 0.72, zc + sz * 0.45), (x - 0.25 + i * 0.25, FLr + 0.72, zc + sz * 0.48), 0.022, 10)
        if kind == "plate":
            G.e("kitchen_cooktop", BK, x - 0.42, x + 0.42, FLr + 0.85, FLr + 0.87, zc - 0.43, zc + 0.43)
            for (dx, dz) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
                G.cyl("kitchen_hotplate", P["dark"], (x + dx, FLr + 0.87, zc + dz), (x + dx, FLr + 0.885, zc + dz), 0.13, 20)
            G.cyl("kitchen_pot", ST, (x - 0.2, FLr + 0.885, zc - 0.2), (x - 0.2, FLr + 1.15, zc - 0.2), 0.16, 18)
            G.cyl("kitchen_pot", ST, (x + 0.2, FLr + 0.885, zc + 0.2), (x + 0.2, FLr + 1.05, zc + 0.2), 0.14, 18)
        elif kind == "oven":
            G.e("kitchen_cook_body", ST, x - 0.44, x + 0.44, FLr + 0.85, FLr + 1.55, zc - 0.45, zc + 0.45, 0.01)
            for sz in (-1, 1):
                G.e("kitchen_oven_door", P["glass_dark"], x - 0.32, x + 0.32, FLr + 0.35, FLr + 1.35, zc + sz * 0.452, zc + sz * 0.46)
                G.cyl("kitchen_oven_handle", ST, (x - 0.3, FLr + 1.4, zc + sz * 0.5), (x + 0.3, FLr + 1.4, zc + sz * 0.5), 0.015, 8)
                G.e("kitchen_oven_panel", BK, x - 0.4, x + 0.4, FLr + 1.42, FLr + 1.52, zc + sz * 0.452, zc + sz * 0.458)
        elif kind == "skillet":
            G.e("kitchen_skillet", ST, x - 0.4, x + 0.4, FLr + 0.85, FLr + 1.0, zc - 0.4, zc + 0.4, 0.01)
            G.e("kitchen_skillet_in", P["dark"], x - 0.36, x + 0.36, FLr + 0.9, FLr + 1.0, zc - 0.36, zc + 0.36)
            G.e("kitchen_skillet_lid", ST, x - 0.4, x + 0.4, FLr + 1.0, FLr + 1.03, zc + 0.36, zc + 0.4)
        else:
            G.cyl("kitchen_kettle", ST, (x, FLr + 0.85, zc), (x, FLr + 1.2, zc), 0.36, 24)
            G.cyl("kitchen_kettle_lid", ST, (x, FLr + 1.2, zc), (x, FLr + 1.24, zc), 0.38, 24)
            G.cyl("kitchen_kettle_tap", ST, (x, FLr + 0.55, zc - 0.45), (x, FLr + 0.55, zc - 0.6), 0.025, 8)
    # островная вытяжка (короб из нержавейки с фильтрами) — над плитами, к вентшахтам на крыше
    G.e("kitchen_hood", ST, 2.7, 7.6, 2.35, 2.75, zc - 0.75, zc + 0.75, 0.01)
    G.e("kitchen_hood_filter", P["galv"], 2.75, 7.55, 2.33, 2.35, zc - 0.7, zc + 0.7)
    for x in (4.0, 6.5): G.e("kitchen_hood_duct", ST, x - 0.25, x + 0.25, 2.75, 3.77, zc - 0.25, zc + 0.25)
    # вдоль дворового фасада (z = +5,85): две двухсекционные мойки, посудомоечная машина, стеллаж сушки, холодильники
    for x0 in (2.6, 3.8):
        G.e("kitchen_sink", ST, x0, x0 + 1.1, FLr + 0.84, FLr + 0.88, 5.14, 5.84, 0.004)
        for k in range(2): G.e("kitchen_sink_bowl", P["dark"], x0 + 0.08 + k * 0.5, x0 + 0.5 + k * 0.5, FLr + 0.7, FLr + 0.86, 5.24, 5.74)
        G.cyl("kitchen_tap", ST, (x0 + 0.55, FLr + 0.88, 5.78), (x0 + 0.55, FLr + 1.25, 5.78), 0.015, 8)
        G.cyl("kitchen_tap", ST, (x0 + 0.55, FLr + 1.25, 5.78), (x0 + 0.55, FLr + 1.25, 5.5), 0.012, 8)
        for (x, z) in ((x0 + 0.05, 5.2), (x0 + 1.05, 5.2), (x0 + 0.05, 5.8), (x0 + 1.05, 5.8)): G.cyl("kitchen_table_leg", ST, (x, FLr, z), (x, FLr + 0.84, z), 0.02, 8)
    G.e("kitchen_dishwasher", ST, 7.0, 7.7, FLr, FLr + 1.5, 5.1, 5.84, 0.01)
    G.e("kitchen_dishwasher_hood", ST, 7.02, 7.68, FLr + 1.5, FLr + 1.95, 5.12, 5.82, 0.01)
    G.e("kitchen_dishwasher_panel", BK, 7.1, 7.6, FLr + 1.55, FLr + 1.7, 5.08, 5.1)
    # стеллаж для сушки посуды и запасов
    for x0 in (8.0,):
        for y in (0.35, 0.8, 1.25, 1.7): G.e("kitchen_rack", ST, x0, x0 + 1.6, FLr + y, FLr + y + 0.02, 5.4, 5.84)
        for (x, z) in ((x0, 5.42), (x0 + 1.6, 5.42), (x0, 5.82), (x0 + 1.6, 5.82)): G.cyl("kitchen_rack_post", ST, (x, FLr, z), (x, FLr + 1.75, z), 0.015, 6)
        for i in range(10): G.cyl("kitchen_plate_stack", P["white"], (x0 + 0.15 + i * 0.14, FLr + 0.82, 5.62), (x0 + 0.15 + i * 0.14, FLr + 0.97, 5.62), 0.11, 14)
    # холодильные шкафы у торца (x = 9,85)
    for z in (-1.6, -0.85, -0.1):
        G.e("kitchen_fridge", ST, 9.1, 9.84, FLr, FLr + 2.05, z - 0.36, z + 0.36, 0.01)
        G.e("kitchen_fridge_seal", BK, 9.09, 9.1, FLr + 0.1, FLr + 1.95, z - 0.34, z + 0.34)
        G.cyl("kitchen_fridge_handle", ST, (9.06, FLr + 0.9, z + 0.28), (9.06, FLr + 1.4, z + 0.28), 0.014, 8)
        G.e("kitchen_fridge_display", P["lcd"], 9.09, 9.095, FLr + 1.85, FLr + 1.92, z - 0.12, z + 0.0)
    # стеллаж кладовой с ящиками и мешками
    for y in (0.3, 0.75, 1.2, 1.65): G.e("kitchen_rack", P["galv"], 9.3, 9.84, FLr + y, FLr + y + 0.02, 1.2, 3.2)
    for (x, z) in ((9.3, 1.2), (9.84, 1.2), (9.3, 3.2), (9.84, 3.2)): G.cyl("kitchen_rack_post", P["galv"], (x - 0.01 if x > 9.5 else x, FLr, z), (x - 0.01 if x > 9.5 else x, FLr + 1.7, z), 0.015, 6)
    rnd = random.Random(3)
    for y in (0.32, 0.77, 1.22):
        for i in range(4):
            z = 1.4 + i * 0.47
            G.e("kitchen_crate", (P["orange"], P["blue"], P["white"], P["wood_l"])[rnd.randrange(4)], 9.35, 9.8, FLr + y, FLr + y + rnd.uniform(0.18, 0.3), z - 0.2, z + 0.2, 0.01)
    for i in range(3): G.box("kitchen_sack", P["white"], (0.45, 0.25, 0.65), (9.5, FLr + 0.13 + i * 0.25, 4.3), (0, 0.1 * i, 0), bv=0.05)
    # освещение кухни
    for (x, z) in ((4.0, 0.8), (6.5, 0.8), (8.5, -3.5), (4.0, 4.3), (7.0, 4.3)):
        G.e("light_ceiling", P["lamp"], x - 0.3, x + 0.3, 3.74, 3.765, z - 0.6, z + 0.6)
    # ---------------- зал: детали
    # часы, телевизор с меню, кулер, вешалка у входа, стенд «Уголок потребителя», шторы-жалюзи
    G.cyl("hall_clock", P["white"], (-2.5, 3.0, 5.83), (-2.5, 3.0, 5.79), 0.17, 24); G.cyl("hall_clock_rim", BK, (-2.5, 3.0, 5.835), (-2.5, 3.0, 5.825), 0.18, 24)
    G.box("hall_clock_hand", BK, (0.012, 0.12, 0.006), (-2.5, 3.05, 5.785), (0, 0, 0.6)); G.box("hall_clock_hand", BK, (0.012, 0.09, 0.006), (-2.47, 3.0, 5.785), (0, 0, -1.4))
    G.e("hall_tv", BK, 1.75, 1.86, 2.4, 3.0, -1.2, -0.1, 0.01); G.e("hall_tv_screen", P["lcd"], 1.745, 1.75, 2.44, 2.96, -1.16, -0.14)
    G.e("hall_cooler", P["white"], -9.8, -9.45, FLr, FLr + 1.0, -4.9, -4.55, 0.02)
    G.cyl("hall_cooler_bottle", P["poly"], (-9.625, FLr + 1.0, -4.725), (-9.625, FLr + 1.45, -4.725), 0.14, 16)
    for i in range(6): G.cyl("hall_coat_hook", ST, (-9.83, 1.75, 2.3 + i * 0.25), (-9.75, 1.8, 2.3 + i * 0.25), 0.008, 6)
    G.e("hall_coat_rail", P["int_wood_pine"], -9.85, -9.82, 1.7, 1.82, 2.1, 3.85)
    for i, col in enumerate((P["blue"], P["orange"], P["green"])):
        G.box("hall_coat", col, (0.06, 0.75, 0.4), (-9.72, 1.36, 2.55 + i * 0.5), bv=0.03)
    G.e("hall_stand", P["int_wood_pine"], -0.2, 1.2, 1.3, 2.3, 5.8, 5.83); G.e("hall_stand_sheet", P["white"], -0.1, 0.5, 1.45, 2.2, 5.78, 5.8); G.e("hall_stand_sheet", P["white"], 0.55, 1.1, 1.45, 2.2, 5.78, 5.8)
    # умывальники: зеркала, дозаторы мыла, бумажные полотенца, корзина
    for z in (4.2, 5.0):
        G.e("hall_mirror", P["glass"], -9.85, -9.83, 1.35, 1.95, z - 0.25, z + 0.25)
        G.e("hall_soap", P["white"], -9.84, -9.76, 1.4, 1.58, z + 0.3, z + 0.38, 0.01)
    G.e("hall_towel", P["white"], -9.84, -9.72, 1.2, 1.6, 3.4, 3.72, 0.01)
    G.cyl("hall_bin", P["galv"], (-9.6, FLr, 3.6), (-9.6, FLr + 0.45, 3.6), 0.15, 14)

# =============================================================== Столовая 20×12
def canteen(G, C):''')
R('''            G.e("interior_table", P["wood_l"], tx - 0.6''','''            G.e("interior_table", P["int_wood_light"], tx - 0.6''')
open(p,'w').write(s); print("OK")
