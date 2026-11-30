"""Здания промплощадки, часть А: АБК, диспетчерская, столовая, модули-контейнеры."""
import math, random
from blib import *
from bld_int import abk_interior
PI = math.pi

# =============================================================== АБК 30×12
def abk(G, C):
    P = MT; rnd = random.Random(3)
    G.e("ground_apron", P["concrete_l"], -15.8, 15.8, 0, 0.06, -6.8, 6.8)
    G.e("wall_plinth", P["concrete"], -15.03, 15.03, 0, 0.4, -6.03, 6.03)
    abk_interior(G, C, P)                     # 2 этажа: коридор, 22 помещения, лестница (tools/blender/bld_int.py)
    mods = [-13.75 + 2.5 * i for i in range(12)]
    F1, F2 = (1.3, 2.7), (4.3, 5.7)
    wf = [(x - 0.7, x + 0.7, *F2) for x in mods] + [(x - 0.7, x + 0.7, *F1) for i, x in enumerate(mods) if i not in (5, 6, 10)]
    facade(G, "wall_front", 'x', -6, -1, -15, 15, 0.4, 6.4, wf, [(-0.9, 0.9, 0.4, 2.6), (10.75, 11.75, 0.4, 2.5)], rnd=rnd)
    wb = [(x - 0.7, x + 0.7, *F2) for x in mods] + [(x - 0.7, x + 0.7, *F1) for x in mods]
    facade(G, "wall_back", 'x', 6, 1, -15, 15, 0.4, 6.4, wb, rnd=rnd)
    facade(G, "wall_end_r", 'z', 15, 1, -5.85, 5.85, 0.4, 6.4, [(-3.7, -2.3, *F1), (2.3, 3.7, *F1), (-3.7, -2.3, *F2), (2.3, 3.7, *F2)], rnd=rnd, joint=0)
    facade(G, "wall_end_l", 'z', -15, -1, -5.85, 5.85, 0.4, 6.4, [(2.6, 4.0, *F1), (2.6, 4.0, *F2)], [(-0.5, 0.5, 3.4, 5.5)], rnd=rnd, joint=0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.e("wall_corner_trim", P["panel_grey"], sx * 14.93, sx * 15.02, 0.4, 6.4, sz * 5.93, sz * 6.02)
    # кровля, парапет-фасция
    G.e("roof_slab", P["roof"], -15.1, 15.1, 6.4, 6.55, -6.1, 6.1)
    for sz in (-1, 1): G.e("roof_fascia", P["panel_blue"], -15.16, 15.16, 6.3, 6.65, sz * 6.04, sz * 6.16)
    for sx in (-1, 1): G.e("roof_fascia", P["panel_blue"], sx * 15.04, sx * 15.16, 6.3, 6.65, -6.04, 6.04)
    for (x, z) in ((-10, 2), (-3, -2), (4, 2), (11, -1)): vent_cap(G, (x, 6.55, z), 0.14, 0.45)
    G.e("roof_hatch", P["galv"], -7.5, -6.6, 6.55, 6.85, 3.0, 3.9, 0.01)
    for sz, sg in ((-6, -1), (6, 1)):
        for u in (-14.6, -5.0, 5.0, 14.6): downpipe(G, 'x', sz, sg, u, 6.3)
    # главный вход: крыльцо, ступени, перила, козырёк
    G.e("porch_slab", P["concrete"], -2.4, 2.4, 0, 0.4, -8.0, -6.0)
    G.e("porch_tile", P["tile"], -2.42, 2.42, 0.4, 0.42, -8.02, -6.0)
    G.e("stairs_porch", P["concrete"], -2.4, 2.4, 0, 0.28, -8.32, -8.0)
    G.e("stairs_porch", P["concrete"], -2.4, 2.4, 0, 0.14, -8.64, -8.32)
    for sx in (-1, 1):
        railing(G, [(sx * 2.34, 0.42, -6.1), (sx * 2.34, 0.42, -7.96), (sx * 2.34, 0.06, -8.7)], 1.0, P["stainless"], name="rails_porch", post=0.95, mid=2)
        G.cyl("canopy_post", P["steel"], (sx * 2.3, 0.42, -8.15), (sx * 2.3, 3.0, -8.15), 0.05, 10)
        G.e("canopy_fascia", P["panel_blue"], sx * 2.56, sx * 2.64, 2.95, 3.2, -8.44, -6.0)
    G.e("canopy_slab", P["panel_grey"], -2.6, 2.6, 3.0, 3.12, -8.4, -6.0)
    G.e("canopy_fascia", P["panel_blue"], -2.64, 2.64, 2.95, 3.2, -8.46, -8.38)
    G.e("light_canopy", P["lamp"], -0.4, 0.4, 2.96, 3.0, -7.3, -7.1)
    door(G, 'x', -6, -1, -0.9, 0.9, 0.4, 2.6, P["door"], leaves=2, glaz='top')
    sign(G, C, "ТОО «Горно-рудные технологии» · Проект «Ёшлик-1»", (0, 3.75, -6.0), 15.6, 0.62, PI, P["white"], P["blue"], th=0.42, name="sign_main", border=P["panel_blue"])
    sign(G, C, "АБК", (-1.55, 1.85, -6.0), 0.6, 0.4, PI, P["brown"], P["yellow"], th=0.2, name="sign_plaque")
    # доска объявлений
    f = frame_at((1.75, 1.95, -6.0), PI)
    G.box("board_notice", P["galv"], (1.1, 1.0, 0.04), f(0, 0, 0.02), (0, PI, 0))
    G.box("board_notice", P["cork"], (1.0, 0.9, 0.045), f(0, 0, 0.0225), (0, PI, 0))
    for (lx, ly, w, h) in ((-0.3, 0.15, 0.21, 0.3), (0.0, 0.18, 0.21, 0.3), (0.3, 0.12, 0.21, 0.3), (-0.25, -0.22, 0.3, 0.21), (0.2, -0.2, 0.21, 0.3)):
        G.box("board_notice_paper", P["white"], (w, h, 0.004), f(lx, ly - 0.05, 0.047), (0, PI, 0))
    T(C, "board_notice_text", "ИНФОРМАЦИЯ", 0.07, f(0, 0.4, 0.05), PI, P["white"], 0.008)
    for sx in (-1, 1): urn(G, (sx * 1.95, 0.42, -6.35))
    bench(G, (-5.5, 0.06, -6.7), PI, 2.0); bench(G, (5.0, 0.06, -6.7), PI, 2.0)
    # медпункт
    G.e("porch_med", P["concrete"], 10.4, 12.1, 0, 0.4, -7.2, -6.0)
    G.e("stairs_med", P["concrete"], 10.4, 12.1, 0, 0.2, -7.5, -7.2)
    railing(G, [(12.05, 0.4, -6.1), (12.05, 0.4, -7.15)], 1.0, P["stainless"], name="rails_porch", mid=2)
    door(G, 'x', -6, -1, 10.75, 11.75, 0.4, 2.5, P["white"], glaz='top', name="door_med")
    G.e("canopy_med", P["panel_grey"], 10.4, 12.1, 2.62, 2.7, -7.1, -6.0)
    for x in (10.5, 12.0): G.cyl("canopy_med", P["steel"], (x, 2.62, -7.0), (x, 2.2, -6.0), 0.015, 6)
    G.e("light_med", P["lamp"], 11.05, 11.45, 2.58, 2.62, -6.5, -6.3)
    sign(G, C, "Медпункт", (12.42, 1.75, -6.0), 1.0, 0.3, PI, P["white"], P["red"], th=0.16, name="sign_med")
    f = frame_at((12.42, 2.35, -6.0), PI)
    G.box("sign_med_cross", P["white"], (0.6, 0.6, 0.04), f(0, 0, 0.02), (0, PI, 0))
    G.box("sign_med_cross", P["red"], (0.44, 0.15, 0.05), f(0, 0, 0.025), (0, PI, 0))
    G.box("sign_med_cross", P["red"], (0.15, 0.145, 0.05), f(0, 0.2175, 0.025), (0, PI, 0)); G.box("sign_med_cross", P["red"], (0.15, 0.145, 0.05), f(0, -0.2175, 0.025), (0, PI, 0))
    # торцевой вход на 2-й этаж: площадка, лестница
    grating(G, -16.3, -15.0, 3.4, -1.0, 1.0, name="stairs_landing")
    for z in (-0.95, 0.95):
        G.cyl("stairs_landing_post", P["steel"], (-16.25, 0.06, z), (-16.25, 3.37, z), 0.04, 8)
        G.beam("stairs_landing_post", P["steel"], (-16.3, 3.3, z), (-15.0, 3.3, z), 0.06, 0.12)
    G.beam("stairs_landing_post", P["steel"], (-16.25, 3.3, -1.0), (-16.25, 3.3, 1.0), 0.06, 0.12)
    stairs(G, (-15.65, 0.06, -5.32), (0, 1), 1.0, 3.34, 17, name="stairs_end")
    railing(G, [(-16.27, 3.4, -1.0), (-16.27, 3.4, 0.98), (-15.05, 3.4, 0.98)], 1.1, P["yellow"], name="rails_landing", mid=2)
    door(G, 'z', -15, -1, -0.5, 0.5, 3.4, 5.5, P["door"], glaz='top', name="door_end")
    G.e("canopy_end", P["panel_grey"], -16.2, -15.0, 5.7, 5.76, -0.9, 0.9)
    G.e("light_end", P["lamp"], -15.3, -15.1, 5.62, 5.7, -0.15, 0.15)
    # кондиционеры
    for i in (1, 4, 7, 10): ac_unit(G, (mods[i], 3.55, 6.0), 0.0)
    for i in (2, 8): ac_unit(G, (mods[i] + 1.25, 4.95, -6.0), PI)
    for z in (-0.6, 0.6): ac_unit(G, (15.0, 3.6, z * 1.5), PI / 2)
    # флагштоки
    for (x, m2, k) in ((7.0, P["sky"], 0), (9.4, P["white"], 1)):
        G.e("flagpole_base", P["concrete"], x - 0.25, x + 0.25, 0, 0.25, -9.75, -9.25, 0.02)
        G.cyl("flagpole", P["stainless"], (x, 0.25, -9.5), (x, 8.2, -9.5), 0.045, 10, 0.03)
        G.cyl("flagpole", P["yellow"], (x, 8.2, -9.5), (x, 8.3, -9.5), 0.05, 8, 0.0)
        G.e("flag", m2, x + 0.05, x + 1.65, 7.2, 8.1, -9.508, -9.492)
        if k == 0:
            for s_ in (-1, 1): G.cyl("flag", P["yellow"], (x + 0.85, 7.65, -9.5), (x + 0.85, 7.65, -9.5 + s_ * 0.012), 0.2, 16)
        else:
            G.e("flag", P["blue"], x + 0.05, x + 1.65, 7.5, 7.8, -9.511, -9.489)
    return None

# =============================================================== Диспетчерская 8×7
def dispatch(G, C):
    P = MT; rnd = random.Random(5)
    G.e("ground_apron", P["concrete_l"], -4.7, 4.7, 0, 0.06, -4.2, 4.2)
    G.e("wall_plinth", P["concrete"], -4.03, 4.03, 0, 0.3, -3.53, 3.53)
    G.e("interior_core", P["dark"], -3.78, 3.78, 0.3, 3.2, -3.28, 3.28)
    facade(G, "wall_front", 'x', -3.5, -1, -4, 4, 0.3, 3.2, [(0.4, 2.8, 1.2, 2.5)], [(-2.9, -1.9, 0.3, 2.4)], rnd=rnd, seam=1.0, joint=0, mull=2)
    facade(G, "wall_back", 'x', 3.5, 1, -4, 4, 0.3, 3.2, [(-2.8, -0.8, 1.2, 2.5), (0.8, 2.8, 1.2, 2.5)], rnd=rnd, seam=1.0, joint=0)
    facade(G, "wall_side_l", 'z', -4, -1, -3.35, 3.35, 0.3, 3.2, [(-1.0, 1.0, 1.2, 2.5)], rnd=rnd, seam=1.0, joint=0)
    facade(G, "wall_side_r", 'z', 4, 1, -3.35, 3.35, 0.3, 3.2, [], rnd=rnd, seam=1.0, joint=0)
    G.e("stairs_step", P["concrete"], -3.2, -1.6, 0, 0.3, -3.95, -3.5); G.e("stairs_step", P["concrete"], -3.2, -1.6, 0, 0.15, -4.3, -3.95)
    door(G, 'x', -3.5, -1, -2.9, -1.9, 0.3, 2.4, P["door"], glaz='top')
    G.e("light_door", P["lamp"], -2.6, -2.2, 2.5, 2.58, -3.62, -3.5)
    # балкон
    G.e("balcony_slab", P["concrete_l"], -4.9, 4.9, 3.2, 3.4, -4.4, 4.4)
    G.e("balcony_edge", P["panel_blue"], -4.93, 4.93, 3.15, 3.42, -4.43, -4.37); G.e("balcony_edge", P["panel_blue"], -4.93, 4.93, 3.15, 3.42, 4.37, 4.43)
    G.e("balcony_edge", P["panel_blue"], -4.93, -4.87, 3.15, 3.42, -4.37, 4.37); G.e("balcony_edge", P["panel_blue"], 4.87, 4.93, 3.15, 3.42, -4.37, 4.37)
    for x in (-3.0, 0.0, 3.0):
        for sz in (-1, 1): G.beam("balcony_bracket", P["steel"], (x, 2.4, sz * 3.5), (x, 3.2, sz * 4.3), 0.08, 0.08)
    for z in (-2.2, 2.2):
        for sx in (-1, 1): G.beam("balcony_bracket", P["steel"], (sx * 4.0, 2.4, z), (sx * 4.8, 3.2, z), 0.08, 0.08)
    railing(G, [(4.84, 3.4, 0.6), (4.84, 3.4, -4.34), (-4.84, 3.4, -4.34), (-4.84, 3.4, 4.34), (4.84, 3.4, 4.34), (4.84, 3.4, 1.8)], 1.1, P["yellow"], name="rails_balcony", mid=2, kick=True)
    # наружная лестница
    stairs(G, (5.5, 0.0, 0.6 - 4.32), (0, 1), 1.0, 3.4, 17, name="stairs_main")
    grating(G, 4.9, 6.05, 3.4, 0.6, 1.8, name="stairs_landing")
    for z in (0.65, 1.75): G.cyl("stairs_landing_post", P["steel"], (6.0, 0, z), (6.0, 3.37, z), 0.04, 8)
    G.beam("stairs_landing_post", P["steel"], (6.0, 3.31, 0.6), (6.0, 3.31, 1.8), 0.06, 0.12)
    for z in (0.63, 1.77): G.beam("stairs_landing_post", P["steel"], (4.9, 3.31, z), (6.0, 3.31, z), 0.06, 0.12)
    railing(G, [(6.02, 3.4, 0.62), (6.02, 3.4, 1.78), (4.9, 3.4, 1.78)], 1.1, P["yellow"], name="rails_landing", mid=2)
    # операторский зал с наклонным остеклением
    hx, hz, k, Y0, Y1, Y2 = 3.7, 3.2, 0.42, 3.4, 4.2, 6.0
    G.wall("wall_hall", P["panel"], 'x', -hz, -1, 0.12, -hx, hx, Y0, Y1); G.wall("wall_hall", P["panel"], 'x', hz, 1, 0.12, -hx, hx, Y0, Y1, [(1.95, 2.95, Y0, Y1)])
    G.wall("wall_hall", P["panel"], 'z', -hx, -1, 0.12, -hz + 0.12, hz - 0.12, Y0, Y1); G.wall("wall_hall", P["panel"], 'z', hx, 1, 0.12, -hz + 0.12, hz - 0.12, Y0, Y1)
    G.e("wall_hall_band", P["panel_blue"], -hx - 0.02, hx + 0.02, Y1 - 0.12, Y1 + 0.03, -hz - 0.02, -hz + 0.1)
    G.e("wall_hall_band", P["panel_blue"], -hx - 0.02, hx + 0.02, Y1 - 0.12, Y1 + 0.03, hz - 0.1, hz + 0.02)
    G.e("wall_hall_band", P["panel_blue"], -hx - 0.02, -hx + 0.1, Y1 - 0.12, Y1 + 0.03, -hz, hz); G.e("wall_hall_band", P["panel_blue"], hx - 0.1, hx + 0.02, Y1 - 0.12, Y1 + 0.03, -hz, hz)
    G.e("interior_floor", P["floor"], -hx + 0.1, hx - 0.1, 3.4, 3.43, -hz + 0.1, hz - 0.1)
    faces = [((-hx, -hz), (hx, -hz), (0, -1), 4), ((hx, -hz), (hx, hz), (1, 0), 3), ((hx, hz), (-hx, hz), (0, 1), 4), ((-hx, hz), (-hx, -hz), (-1, 0), 3)]
    for fi, (A, Bp, n, N) in enumerate(faces):
        L = math.hypot(Bp[0] - A[0], Bp[1] - A[1]); t = ((Bp[0] - A[0]) / L, (Bp[1] - A[1]) / L)
        def Pf(u, v, A=A, Bp=Bp, n=n, t=t):
            bx_ = A[0] + (Bp[0] - A[0]) * u; bz_ = A[1] + (Bp[1] - A[1]) * u; wdn = (2 * u - 1) * k * v
            return (bx_ + t[0] * wdn + n[0] * k * v, Y1 + (Y2 - Y1) * v, bz_ + t[1] * wdn + n[1] * k * v)
        for i in range(N + 1):
            if fi == 2 and i == 0: continue
            G.beam("window_hall_frame", P["steel"], Pf(i / N, 0), Pf(i / N, 1), 0.07, 0.07)
        G.beam("window_hall_frame", P["steel"], Pf(0, 1), Pf(1, 1), 0.08, 0.08)
        for i in range(N):
            if fi == 2 and i == 0: continue
            G.slab("window_hall_glass", P["glass"], [Pf(i / N, 0.0), Pf((i + 1) / N, 0.0), Pf((i + 1) / N, 1.0), Pf(i / N, 1.0)], 0.014)
    # дверной блок с балкона (вертикальная панель в крайнем пролёте задней грани)
    G.wall("wall_hall_doorbay", P["panel"], 'x', hz, 1, 0.1, 1.85, hx, Y1, Y2, [(1.95, 2.95, Y1, 5.5)])
    G.e("wall_hall_doorbay", P["panel"], 1.85, 1.95, Y0, Y1, hz - 0.1, hz); G.e("wall_hall_doorbay", P["panel"], 2.95, hx, Y0, Y1, hz - 0.1, hz)
    G.slab("wall_hall_doorbay", P["panel"], [(hx, Y1, hz), (hx + k, Y2, hz + k), (hx, Y2, hz)], 0.05)
    G.slab("wall_hall_doorbay", P["panel"], [(1.85, Y1, hz), (1.85 + 0.5 * k, Y2, hz + k), (1.85, Y2, hz)], 0.05)
    door(G, 'x', hz, 1, 1.95, 2.95, Y0, 5.5, P["door"], glaz='top', name="door_hall")
    G.e("roof_hall", P["roof"], -4.5, 4.5, 6.0, 6.2, -4.0, 4.0)
    G.e("roof_hall_fascia", P["white"], -4.53, 4.53, 5.97, 6.24, -4.03, -3.97); G.e("roof_hall_fascia", P["white"], -4.53, 4.53, 5.97, 6.24, 3.97, 4.03)
    G.e("roof_hall_fascia", P["white"], -4.53, -4.47, 5.97, 6.24, -3.97, 3.97); G.e("roof_hall_fascia", P["white"], 4.47, 4.53, 5.97, 6.24, -3.97, 3.97)
    # интерьер: пульт, мониторы, кресла, стойка связи
    G.e("interior_console", P["panel_grey"], -3.0, 3.0, 3.43, 4.15, -2.95, -2.25, 0.01)
    G.e("interior_console", P["black"], -3.0, 3.0, 4.15, 4.18, -2.95, -2.1)
    for x in (-2.2, -1.1, 0.0, 1.1, 2.2):
        G.box("interior_monitor", P["black"], (0.6, 0.38, 0.04), (x, 4.48, -2.6), (-0.15, 0, 0), 0.005)
        G.box("interior_monitor_screen", P["lcd"] if x in (-1.1, 1.1) else P["sky"], (0.54, 0.32, 0.01), (x, 4.48, -2.575), (-0.15, 0, 0))
        G.cyl("interior_monitor", P["black"], (x, 4.18, -2.62), (x, 4.32, -2.62), 0.025, 6)
    for x in (-1.2, 1.2):
        G.cyl("interior_chair", P["black"], (x, 3.43, -1.5), (x, 3.85, -1.5), 0.04, 8); G.cyl("interior_chair", P["black"], (x, 3.43, -1.5), (x, 3.47, -1.5), 0.28, 10)
        G.e("interior_chair", P["black"], x - 0.25, x + 0.25, 3.85, 3.95, -1.75, -1.25, 0.02); G.e("interior_chair", P["black"], x - 0.24, x + 0.24, 3.95, 4.55, -1.3, -1.22, 0.02)
    G.e("interior_rack", P["steel"], -3.4, -2.7, 3.43, 5.3, 2.2, 2.9, 0.01)
    for i in range(6): G.e("interior_rack", P["lcd"] if i % 2 else P["galv"], -2.72, -2.69, 3.6 + i * 0.27, 3.8 + i * 0.27, 2.3, 2.8)
    # кровля: мачта связи, антенны, прожекторы, сирена
    mx, mz, mb, mh = -2.6, 2.2, 6.2, 7.0
    legs = []
    for a in (90, 210, 330):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        legs.append(((mx + 0.4 * ca, mb, mz + 0.4 * sa), (mx + 0.1 * ca, mb + mh, mz + 0.1 * sa)))
        G.cyl("mast_radio", P["red"], legs[-1][0], legs[-1][1], 0.025, 6)
    def lp(i, f): a, b = legs[i]; return tuple(a[j] + (b[j] - a[j]) * f for j in range(3))
    for s_ in range(7):
        f0, f1 = s_ / 7, (s_ + 1) / 7
        for i in range(3):
            G.cyl("mast_radio", P["white"] if s_ % 2 else P["red"], lp(i, f1), lp((i + 1) % 3, f1), 0.012, 5)
            G.cyl("mast_radio", P["white"] if s_ % 2 else P["red"], lp(i, f0), lp((i + 1) % 3, f1), 0.01, 5)
    top = (mx, mb + mh, mz)
    G.cyl("antenna_whip", P["white"], top, (mx, mb + mh + 2.2, mz), 0.015, 6, 0.006)
    G.cyl("light_mast_beacon", P["lamp_red"], (mx + 0.12, mb + mh, mz), (mx + 0.12, mb + mh + 0.15, mz), 0.05, 8)
    for (hy, dx_, dz_) in ((5.6, 1, 0), (4.6, -0.5, 0.86), (3.6, -0.5, -0.86)):
        a = (mx + 0.15 * dx_, mb + hy, mz + 0.15 * dz_); b = (mx + 0.75 * dx_, mb + hy, mz + 0.75 * dz_)
        G.cyl("antenna_dipole", P["galv"], a, b, 0.012, 5)
        G.cyl("antenna_dipole", P["galv"], (b[0], b[1] - 0.7, b[2]), (b[0], b[1] + 0.7, b[2]), 0.018, 6)
    G.cyl("antenna_dish", P["white"], (mx - 0.3, mb + 2.6, mz), (mx - 0.42, mb + 2.6, mz), 0.12, 16, 0.45)
    G.cyl("antenna_dish", P["galv"], (mx - 0.42, mb + 2.6, mz), (mx - 0.62, mb + 2.6, mz), 0.012, 5)
    G.e("antenna_panel", P["white"], mx + 0.2, mx + 0.3, mb + 2.0, mb + 3.1, mz + 0.25, mz + 0.5, 0.01)
    for (sx, sz, ry) in ((1, -1, 3 * PI / 4), (-1, -1, -3 * PI / 4), (1, 1, PI / 4), (-1, 1, -PI / 4)):
        G.cyl("light_flood_post", P["steel"], (sx * 4.2, 6.2, sz * 3.7), (sx * 4.2, 6.7, sz * 3.7), 0.03, 6)
        flood(G, (sx * 4.25, 6.8, sz * 3.75), ry, 0.6, 1.2)
    sx_, sz_ = 2.8, 2.4
    G.cyl("siren_post", P["steel"], (sx_, 6.2, sz_), (sx_, 7.3, sz_), 0.04, 8)
    G.e("siren_body", P["yellow"], sx_ - 0.18, sx_ + 0.18, 7.2, 7.56, sz_ - 0.18, sz_ + 0.18, 0.02)
    for s_ in (-1, 1):
        G.cyl("siren_horn", P["red"], (sx_ + s_ * 0.18, 7.38, sz_), (sx_ + s_ * 0.75, 7.38, sz_), 0.07, 14, 0.3)
        G.cyl("siren_horn", P["red"], (sx_, 7.38, sz_ + s_ * 0.18), (sx_, 7.38, sz_ + s_ * 0.75), 0.07, 14, 0.3)
    G.cyl("light_siren_beacon", P["lamp_amber"], (sx_, 7.56, sz_), (sx_, 7.72, sz_), 0.07, 10)
    sign(G, C, "ДИСПЕТЧЕРСКАЯ", (0, 6.62, -3.96), 6.2, 0.74, PI, P["blue"], P["white"], th=0.46, name="sign_main")
    for x in (-2.5, 0, 2.5): G.beam("sign_main_strut", P["steel"], (x, 6.9, -3.94), (x, 6.2, -3.3), 0.04, 0.04)

# =============================================================== Столовая: внутренняя отделка и кухня
def lining(G, P, ax, c, sg, a0, a1, y0, y1, ops, m, t=0.012, inset=0.15):
    """Внутренняя отделка стены (штукатурка, кафель) — тонкий слой по внутренней грани с теми же проёмами."""
    G.wall("interior_lining", m, ax, c - sg * inset, sg, t, a0, a1, y0, y1, ops)

def canteen_interior(G, C, P, FLr, vf, kf, ve, wb, kb, ke):
    ST = P["stainless"]; BK = P["black"]
    ent = [(-0.9, 0.9, 0.3, 2.5)]
    # стены зала (x < 2): светлая окрашенная штукатурка; кухня: белый кафель до 2,1 м, выше — штукатурка
    lining(G, P, 'x', -6, -1, -9.85, 1.988, FLr, 3.78, vf + ent, P["int_plaster_paint"])
    lining(G, P, 'x', 6, 1, -9.85, 1.988, FLr, 3.78, wb, P["int_plaster_paint"])
    lining(G, P, 'z', -10, -1, -5.85, 5.85, FLr, 3.78, ve, P["int_plaster_paint"])
    G.wall("interior_lining", P["int_plaster_paint"], 'z', 1.988, -1, 0.012, -5.85, 5.85, FLr, 3.78, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    for (ax, c, sg, a0, a1, ops) in (('x', -6, -1, 2.13, 9.85, kf), ('x', 6, 1, 2.13, 9.85, kb + [(5.4, 6.6, 0.3, 2.4)]), ('z', 10, 1, -5.85, 5.85, ke)):
        lining(G, P, ax, c, sg, a0, a1, FLr, 2.1, ops, P["int_tile_wall"])
        lining(G, P, ax, c, sg, a0, a1, 2.1, 3.78, ops, P["int_plaster_paint"])
    G.wall("interior_lining", P["int_tile_wall"], 'z', 2.132, 1, 0.012, -5.85, 5.85, FLr, 2.1, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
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
        G.e("light_ceiling", P["lamp"], x - 0.3, x + 0.3, 3.74, 3.765, z - 0.6, z + 0.6); LIGHTS.append((x, 3.68, z))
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
def canteen(G, C):
    P = MT; rnd = random.Random(8); FL = 0.3; AL = P["steel"]
    G.e("ground_apron", P["concrete_l"], -10.8, 10.8, 0, 0.06, -6.8, 6.8)
    G.e("wall_plinth", P["concrete"], -10.03, 10.03, 0, 0.3, -6.03, 6.03)
    G.e("interior_floor", P["int_tile_int"], -9.86, 2.0, 0.29, 0.315, -5.86, 5.86)            # зал — керамическая плитка
    G.e("interior_floor", P["int_tile_antiskid"], 2.0, 9.86, 0.29, 0.315, -5.86, 5.86)         # кухня — противоскользящая плитка
    FLr = 0.315
    vf = [(-9.4, -5.8, 0.7, 3.3), (-5.4, -1.8, 0.7, 3.3)]
    kf = [(3.2, 4.8, 1.4, 2.8), (6.2, 7.8, 1.4, 2.8)]
    G.wall("wall_front", P["panel"], 'x', -6, -1, 0.15, -10, 10, 0.3, 3.8, vf + kf + [(-0.9, 0.9, 0.3, 2.5)])
    for o in vf: window(G, 'x', -6, -1, *o, mull=3, trans=2.6, fm=AL, name="window_hall")
    for o in kf: window(G, 'x', -6, -1, *o, mull=1, glass=P["glass_dark"], blind=1.0)
    ve = [(-4.8, -0.6, 0.7, 3.3), (0.6, 4.8, 0.7, 3.3)]
    G.wall("wall_end_l", P["panel"], 'z', -10, -1, 0.15, -5.85, 5.85, 0.3, 3.8, ve)
    for o in ve: window(G, 'z', -10, -1, *o, mull=3, trans=2.6, fm=AL, name="window_hall")
    wb = [(-8.5, -6.5, 1.2, 2.8), (-4.5, -2.5, 1.2, 2.8)]; kb = [(7.8, 9.0, 1.6, 2.6)]
    G.wall("wall_back", P["panel"], 'x', 6, 1, 0.15, -10, 10, 0.3, 3.8, wb + kb + [(5.4, 6.6, 0.3, 2.4)])
    for o in wb: window(G, 'x', 6, 1, *o, mull=1)
    for o in kb: window(G, 'x', 6, 1, *o, mull=0, glass=P["glass_dark"], blind=1.0)
    ke = [(-3.5, -2.0, 1.4, 2.8), (1.0, 2.5, 1.4, 2.8)]
    G.wall("wall_end_r", P["panel"], 'z', 10, 1, 0.15, -5.85, 5.85, 0.3, 3.8, ke)
    for o in ke: window(G, 'z', 10, 1, *o, mull=1, glass=P["glass_dark"], blind=1.0)
    # швы панелей (между проёмами), угловые нащельники
    for ax, c, sg, a0, a1, ops in (('x', -6, -1, -10, 10, vf + kf + [(-1.6, 1.6, 0.3, 3.1)]), ('x', 6, 1, -10, 10, wb + kb + [(5.4, 6.6, 0.3, 2.4)]), ('z', -10, -1, -6, 6, ve), ('z', 10, 1, -6, 6, ke)):
        u = a0 + 1.0
        while u < a1 - 0.05:
            for (v0, v1) in spans(u, 0.3, 3.8, ops): G.w("wall_seams", P["seam"], ax, c, c + sg * 0.004, u - 0.007, u + 0.007, v0, v1)
            u += 1.0
    for sx in (-1, 1):
        for sz in (-1, 1): G.e("wall_corner_trim", P["panel_grey"], sx * 9.93, sx * 10.02, 0.3, 3.8, sz * 5.93, sz * 6.02)
    # кровля и фасция
    G.e("roof_slab", P["roof"], -10.0, 10.0, 3.8, 4.0, -6.0, 6.0)
    for sz in (-1, 1): G.e("roof_fascia", P["orange"], -10.06, 10.06, 3.8, 4.25, sz * 5.9, sz * 6.06)
    for sx in (-1, 1): G.e("roof_fascia", P["orange"], sx * 9.9, sx * 10.06, 3.8, 4.25, -5.9, 5.9)
    for (x, z) in ((-7, -3), (-3.5, -3), (-7, 1.5), (-3.5, 1.5), (-0.5, -3), (-0.5, 1.5), (-5, 4.5), (0, 4.5)):
        G.e("light_ceiling", P["lamp"], x - 0.3, x + 0.3, 3.76, 3.8, z - 0.6, z + 0.6); LIGHTS.append((x, 3.7, z))
    # перегородка зал/кухня с окном раздачи
    G.wall("interior_partition", P["int_plaster_paint"], 'z', 2.0, -1, 0.12, -5.85, 5.85, FLr, 3.8, [(-3.6, 2.6, 1.25, 2.3), (4.0, 5.0, FLr, 2.4)])
    canteen_interior(G, C, P, FLr, vf, kf, ve, wb, kb, ke)
    door(G, 'z', 2.0, -1, 4.0, 5.0, FLr, 2.4, P["white"], name="interior_door")
    G.e("interior_kitchen_shelf", P["stainless"], 2.12, 2.5, 1.2, 1.25, -3.6, 2.6)
    for z in (-3.0, -1.6, -0.2, 1.2):
        G.cyl("interior_kitchen_pot", P["stainless"], (2.32, 1.25, z), (2.32, 1.55, z), 0.17, 12)
    sign(G, C, "МЕНЮ", (1.99, 2.75, -0.5), 2.4, 0.5, -PI / 2, P["green"], P["white"], th=0.28, name="interior_menu")
    # линия раздачи
    G.e("interior_serving", P["stainless"], 0.95, 1.7, FLr, 1.2, -3.8, 2.8, 0.01)
    G.e("interior_serving", P["panel_grey"], 0.93, 0.95, FLr + 0.1, 1.1, -3.8, 2.8)
    for xr in (0.62, 0.74, 0.86): G.cyl("interior_serving_rail", P["stainless"], (xr, 1.1, -3.8), (xr, 1.1, 2.8), 0.015, 8)
    for z in (-3.7, -2.0, -0.5, 1.0, 2.7): G.e("interior_serving_rail", P["stainless"], 0.6, 0.95, 1.06, 1.085, z - 0.02, z + 0.02)
    G.slab("interior_serving_glass", P["glass"], [(1.0, 1.32, -3.6), (1.0, 1.32, 1.6), (1.25, 1.72, 1.6), (1.25, 1.72, -3.6)], 0.01)
    for z in (-3.6, -1.0, 1.6): G.cyl("interior_serving_rail", P["stainless"], (1.3, 1.2, z), (1.3, 1.75, z), 0.015, 6)
    G.e("interior_serving_rail", P["stainless"], 1.2, 1.5, 1.72, 1.75, -3.6, 1.6)
    cols = [P["red"], P["yellow"], P["green"], P["wood_l"], P["white"], P["orange"]]
    for i in range(8):
        z = -3.3 + i * 0.6
        G.e("interior_food", P["stainless"], 1.08, 1.6, 1.2, 1.24, z - 0.26, z + 0.26)
        G.e("interior_food", cols[i % 6], 1.11, 1.57, 1.2, 1.25, z - 0.23, z + 0.23)
    G.e("interior_cash", P["black"], 1.1, 1.5, 1.2, 1.38, 2.05, 2.5, 0.01); G.box("interior_cash", P["lcd"], (0.3, 0.2, 0.02), (1.2, 1.55, 2.3), (0, PI / 2, 0.3))
    for i in range(3): G.e("interior_trays", (P["orange"], P["wood"], P["orange"])[i], 1.05, 1.5, 1.2 + i * 0.03, 1.225 + i * 0.03, -3.75, -3.45)
    # столы и стулья: 8 столов (4×2)
    TX, TZ = (-8.3, -6.0, -3.7, -1.4), (-3.5, 0.9)
    yt = FLr + 0.75
    for tx in TX:
        for tz in TZ:
            G.e("interior_table", P["int_wood_light"], tx - 0.6, tx + 0.6, yt - 0.04, yt, tz - 0.4, tz + 0.4, 0.006)
            for sx in (-0.52, 0.52):
                for sz in (-0.32, 0.32): G.e("interior_table_legs", P["steel"], tx + sx - 0.02, tx + sx + 0.02, FLr, yt - 0.04, tz + sz - 0.02, tz + sz + 0.02)
            G.e("interior_table_set", P["white"], tx - 0.06, tx + 0.06, yt, yt + 0.1, tz - 0.04, tz + 0.04)
            G.cyl("interior_table_set", P["red"], (tx + 0.15, yt, tz), (tx + 0.15, yt + 0.09, tz), 0.025, 6)
            for cx in (-0.3, 0.3):
                for cs in (-1, 1):
                    x, z = tx + cx, tz + cs * 0.62; ys = FLr + 0.45
                    G.e("interior_chair", P["blue"], x - 0.2, x + 0.2, ys - 0.03, ys, z - 0.2, z + 0.2, 0.006)
                    G.e("interior_chair", P["blue"], x - 0.2, x + 0.2, ys + 0.15, ys + 0.42, z + cs * 0.18, z + cs * 0.21, 0.006)
                    for lx in (-0.17, 0.17):
                        G.e("interior_chair_legs", P["steel"], x + lx - 0.012, x + lx + 0.012, FLr, ys - 0.03, z - cs * 0.17 - 0.012, z - cs * 0.17 + 0.012)
                        G.e("interior_chair_legs", P["steel"], x + lx - 0.012, x + lx + 0.012, FLr, ys + 0.42, z + cs * 0.195 - 0.012, z + cs * 0.195 + 0.012)
    # умывальники у входа, вешалка
    for z in (4.2, 5.0):
        G.e("interior_sink", P["white"], -9.8, -9.35, 1.05, 1.2, z - 0.25, z + 0.25, 0.02); G.cyl("interior_sink", P["stainless"], (-9.7, 1.2, z), (-9.6, 1.4, z), 0.012, 6)
    # тамбур
    G.e("porch_slab", P["concrete"], -1.6, 1.6, 0, 0.3, -8.0, -6.0)
    G.e("stairs_porch", P["concrete"], -1.9, 1.9, 0, 0.15, -8.5, -8.0)
    sv = [(-7.75, -6.25, 0.9, 2.6)]
    for sx in (-1, 1):
        G.wall("wall_tambour", P["panel"], 'z', sx * 1.6, sx, 0.12, -8.0, -6.0, 0.3, 2.9, sv)
        window(G, 'z', sx * 1.6, sx, *sv[0], mull=1, fm=AL, name="window_tambour")
    G.wall("wall_tambour", P["panel"], 'x', -8.0, -1, 0.12, -1.48, 1.48, 0.3, 2.9, [(-0.9, 0.9, 0.3, 2.5)])
    door(G, 'x', -8.0, -1, -0.9, 0.9, 0.3, 2.5, AL, leaves=2, glaz='full', name="door_main", fm=AL)
    door(G, 'x', -6.0, -1, -0.9, 0.9, 0.3, 2.5, AL, leaves=2, glaz='full', name="door_inner", fm=AL)
    G.e("roof_tambour", P["roof"], -1.75, 1.75, 2.9, 3.05, -8.2, -6.0)
    G.e("roof_tambour_fascia", P["orange"], -1.78, 1.78, 2.86, 3.1, -8.24, -8.18)
    G.e("light_tambour", P["lamp"], -0.3, 0.3, 2.86, 2.9, -7.2, -6.9)
    sign(G, C, "СТОЛОВАЯ", (-5.6, 3.74, -6.07), 5.2, 0.66, PI, P["white"], P["red"], th=0.46, name="sign_main")
    urn(G, (2.2, 0.06, -6.4)); bench(G, (4.5, 0.06, -6.6), PI, 1.8)
    # вытяжные зонты и вентиляция кухни на крыше
    for (x, z) in ((4.0, -2.5), (6.5, -2.5), (8.2, 1.5)):
        G.e("roof_hood", P["galv"], x - 0.5, x + 0.5, 4.0, 4.6, z - 0.5, z + 0.5, 0.01)
        G.cyl("roof_hood", P["galv"], (x, 4.6, z), (x, 5.3, z), 0.25, 14)
        G.cyl("roof_hood", P["galv"], (x, 5.36, z), (x, 5.66, z), 0.48, 14, 0.05)
        for a in range(4):
            ca, sa = math.cos(a * PI / 2 + 0.78), math.sin(a * PI / 2 + 0.78)
            G.cyl("roof_hood", P["galv"], (x + 0.24 * ca, 5.25, z + 0.24 * sa), (x + 0.36 * ca, 5.4, z + 0.36 * sa), 0.012, 4)
    G.e("roof_fan_unit", P["galv"], 4.8, 6.4, 4.0, 4.9, 2.2, 3.4, 0.015)
    for i in range(6): G.e("roof_fan_unit", P["steel"], 4.78, 4.8, 4.15 + i * 0.11, 4.2 + i * 0.11, 2.35, 3.25)
    G.cyl("roof_fan_unit", P["galv"], (6.4, 4.45, 2.8), (7.2, 4.45, 2.8), 0.3, 14); G.cyl("roof_fan_unit", P["galv"], (7.2, 4.0, 2.8), (7.2, 4.75, 2.8), 0.3, 14)
    for (x, z) in ((-6, 3), (-2, -3)): vent_cap(G, (x, 4.0, z), 0.12, 0.4)
    for sz, sg in ((-6, -1), (6, 1)):
        for u in (-9.7, 9.7): downpipe(G, 'x', sz, sg, u, 3.8)
    # служебный вход: площадка, пандус, перила, контейнеры
    G.e("ramp_landing", P["concrete"], 5.2, 6.8, 0, 0.3, 6.0, 7.4)
    G.prism("ramp_service", P["concrete"], [(5.2, 0, 6.05), (5.2, 0.3, 6.05), (2.2, 0.03, 6.05), (2.2, 0, 6.05)], [(5.2, 0, 7.4), (5.2, 0.3, 7.4), (2.2, 0.03, 7.4), (2.2, 0, 7.4)])
    railing(G, [(6.74, 0.3, 6.1), (6.74, 0.3, 7.34), (5.2, 0.3, 7.34), (2.25, 0.04, 7.34)], 1.0, P["yellow"], name="rails_ramp", mid=1)
    door(G, 'x', 6, 1, 5.4, 6.6, 0.3, 2.4, P["door"], name="door_service")
    G.e("canopy_service", P["panel_grey"], 5.1, 6.9, 2.6, 2.68, 6.0, 7.2); G.e("light_service", P["lamp"], 5.85, 6.15, 2.5, 2.6, 6.0, 6.12)
    G.e("ground_bin_pad", P["concrete_l"], 7.5, 10.5, 0, 0.08, 6.9, 8.7)
    for x in (8.25, 9.65):
        G.box("equip_bin", P["green"], (1.15, 0.85, 0.8), (x, 0.68, 7.8), bv=0.02)
        G.box("equip_bin_lid", P["steel"], (1.2, 0.06, 0.86), (x, 1.14, 7.8), (-0.08, 0, 0), 0.01)
        for sx in (-0.45, 0.45):
            for sz in (-0.3, 0.3): G.cyl("equip_bin_wheel", P["rubber"], (x + sx - 0.03, 0.17, 7.8 + sz), (x + sx + 0.03, 0.17, 7.8 + sz), 0.09, 8)
    G.corr("fence_bins", P["panel_grey"], 'x', 8.7, 1, 0.03, 7.5, 10.5, 0.15, 1.8, pitch=0.2, depth=0.02)
    G.corr("fence_bins", P["panel_grey"], 'z', 10.5, 1, 0.03, 6.9, 8.67, 0.15, 1.8, pitch=0.2, depth=0.02)
    for (x, z) in ((7.5, 8.68), (10.48, 8.68), (10.48, 6.9), (9.0, 8.68)): G.e("fence_bins_post", P["steel"], x - 0.03, x + 0.03, 0.08, 1.85, z - 0.03, z + 0.03)

# =============================================================== Модули-контейнеры 6,06×2,44×2,6
def module(G, C, kind):
    P = MT; L, W, Y0, Y1 = 3.03, 1.22, 0.2, 2.8
    body = P["panel"] if kind == "living" else P["blue"]
    FLy = Y0 + 0.16
    for x in (-2.75, 0.0, 2.75):
        for sz in (-1, 1): G.e("support_block", P["concrete"], x - 0.2, x + 0.2, 0, Y0, sz * 0.95 - 0.2, sz * 0.95 + 0.2, 0.01)
    # рама
    for sz in (-1, 1):
        G.e("frame_rail", body, -L, L, Y0, FLy, sz * (W - 0.1), sz * W); G.e("frame_rail", body, -L, L, Y1 - 0.12, Y1, sz * (W - 0.1), sz * W)
    for sx in (-1, 1):
        G.e("frame_rail", body, sx * (L - 0.1), sx * L, Y0, FLy, -W + 0.1, W - 0.1); G.e("frame_rail", body, sx * (L - 0.1), sx * L, Y1 - 0.12, Y1, -W + 0.1, W - 0.1)
        for sz in (-1, 1):
            G.e("frame_post", body, sx * (L - 0.14), sx * L, FLy, Y1 - 0.12, sz * (W - 0.14), sz * W)
            for (ya, yb) in ((Y0 - 0.005, Y0 + 0.17), (Y1 - 0.125, Y1 + 0.005)):
                G.e("frame_fitting", P["steel"], sx * (L - 0.18), sx * (L + 0.006), ya, yb, sz * (W - 0.16), sz * (W + 0.006), 0.008)
                ym = (ya + yb) / 2
                G.e("frame_fitting_hole", P["black"], sx * (L - 0.13), sx * (L - 0.05), ym - 0.035, ym + 0.035, sz * (W + 0.004), sz * (W + 0.009))
                G.e("frame_fitting_hole", P["black"], sx * (L + 0.004), sx * (L + 0.009), ym - 0.035, ym + 0.035, sz * (W - 0.12), sz * (W - 0.05))
    G.e("floor_under", P["steel"], -L + 0.1, L - 0.1, Y0 + 0.03, Y0 + 0.14, -W + 0.1, W - 0.1)
    G.e("interior_core", P["dark"], -L + 0.25, L - 0.25, FLy, Y1 - 0.13, -W + 0.25, W - 0.25)
    cf = W - 0.045
    if kind == "living":
        dr = (-2.35, -1.45, FLy, 2.4); wins = [(0.4, 1.6, 1.25, 2.2)]; wb = [(-1.9, -0.9, 1.25, 2.2)]
    else:
        dr = (1.7, 2.55, FLy, 2.4); wins = [(-2.5, -1.9, 2.0, 2.4), (-1.3, -0.7, 2.0, 2.4), (-0.1, 0.5, 2.0, 2.4)]; wb = [(-2.2, -1.6, 2.0, 2.4), (-0.3, 0.3, 2.0, 2.4), (1.6, 2.2, 2.0, 2.4)]
    G.corr("wall_front", body, 'x', -cf, -1, 0.06, -L + 0.14, L - 0.14, FLy, Y1 - 0.12, wins + [dr], pitch=0.28)
    G.corr("wall_back", body, 'x', cf, 1, 0.06, -L + 0.14, L - 0.14, FLy, Y1 - 0.12, wb, pitch=0.28)
    for sx in (-1, 1): G.corr("wall_end", body, 'z', sx * (L - 0.045), sx, 0.06, -W + 0.14, W - 0.14, FLy, Y1 - 0.12, pitch=0.28)
    def trim(ax, c, sg, u0, u1, v0, v1, name):
        for (a, b, d, e_) in ((u0 - 0.05, u0, v0 - 0.05, v1 + 0.05), (u1, u1 + 0.05, v0 - 0.05, v1 + 0.05), (u0, u1, v1, v1 + 0.05), (u0, u1, v0 - 0.05, v0)):
            G.w(name, P["white"] if kind == "living" else P["panel"], ax, c + sg * 0.045, c - sg * 0.06, a, b, d, e_)
    for (c, sg, ws) in ((-cf, -1, wins), (cf, 1, wb)):
        for o in ws:
            trim('x', c, sg, *o, "window_trim")
            window(G, 'x', c, sg, *o, mull=1 if kind == "living" else 0, blind=0.6 if kind == "living" else 0.0, glass=P["glass"] if kind == "living" else P["glass_dark"], sill=False)
            if kind != "living": G.w("window_blinds", P["blind"], 'x', c - sg * 0.135, c - sg * 0.145, o[0], o[1], o[2], o[3])
            if kind == "living":   # решётка
                n_ = c + sg * 0.07
                nb = int((o[1] - o[0]) / 0.13)
                for i in range(nb + 1):
                    u = o[0] + (o[1] - o[0]) * i / nb
                    G.cyl("window_grille", P["steel"], WP('x', u, n_, o[2] - 0.04), WP('x', u, n_, o[3] + 0.04), 0.008, 5)
                for v in (o[2] - 0.04, (o[2] + o[3]) / 2, o[3] + 0.04):
                    G.cyl("window_grille", P["steel"], WP('x', o[0] - 0.02, n_, v), WP('x', o[1] + 0.02, n_, v), 0.01, 5)
                for u in (o[0], o[1]):
                    for v in (o[2], o[3]): G.cyl("window_grille", P["steel"], WP('x', u, n_, v), WP('x', u, c, v), 0.01, 5)
    trim('x', -cf, -1, *dr, "door_trim")
    door(G, 'x', -cf, -1, *dr, P["door"] if kind == "living" else P["white"], name="door", hside=-1)
    dc = (dr[0] + dr[1]) / 2
    G.w("sign_number_plate", P["white"], 'x', -cf + 0.06, -cf + 0.048, dc - 0.15, dc + 0.15, 1.85, 2.03)
    G.e("light_door_body", P["steel"], dc - 0.12, dc + 0.12, 2.5, 2.6, -W - 0.1, -W + 0.02, 0.01)
    G.e("light_door", P["lamp"], dc - 0.1, dc + 0.1, 2.47, 2.5, -W - 0.09, -W)
    # крыша с рёбрами
    G.e("roof_sheet", body, -L + 0.02, L - 0.02, Y1 - 0.04, Y1 - 0.005, -W + 0.02, W - 0.02)
    for i in range(20):
        x = -L + 0.2 + i * (2 * L - 0.4) / 19
        G.e("roof_ribs", body, x - 0.05, x + 0.05, Y1 - 0.01, Y1 + 0.015, -W + 0.12, W - 0.12)
    # крыльцо-решётка, ступень, поручень
    px0, px1 = dc - 0.7, dc + 0.7
    grating(G, px0, px1, FLy, -2.2, -W - 0.01, name="stairs_porch", pitch=0.05)
    grating(G, px0 + 0.1, px1 - 0.1, FLy / 2, -2.52, -2.22, name="stairs_porch", pitch=0.05)
    for x in (px0 + 0.03, px1 - 0.03):
        G.e("stairs_porch_legs", P["steel"], x - 0.02, x + 0.02, 0, FLy - 0.03, -2.2, -2.16); G.e("stairs_porch_legs", P["steel"], x - 0.02, x + 0.02, 0, FLy - 0.03, -W - 0.06, -W - 0.02)
        G.beam("stairs_porch_legs", P["steel"], (x + (0.1 if x < dc else -0.1), 0.0, -2.52), (x + (0.1 if x < dc else -0.1), FLy / 2 - 0.03, -2.52), 0.03, 0.03)
        G.beam("stairs_porch_legs", P["steel"], (x + (0.1 if x < dc else -0.1), FLy / 2 - 0.05, -2.52), (x + (0.1 if x < dc else -0.1), FLy / 2 - 0.05, -2.2), 0.03, 0.04)
    rx = px1 - 0.03 if kind == "living" else px0 + 0.03
    railing(G, [(rx, FLy, -W - 0.06), (rx, FLy, -2.17)], 0.95, P["yellow"], name="rails_porch", post=0.9, mid=1, r=0.016)
    if kind == "living":
        ac_unit(G, (L - 0.01, 1.95, 0.25), PI / 2)
        # кабельный ввод: стойка-«гусак», коробка, кабель
        zc = -0.6; xm = -L - 0.06
        G.cyl("cable_mast", P["galv"], (xm, 1.6, zc), (xm, 3.5, zc), 0.025, 8)
        tube(C, "cable_mast_gooseneck", [(xm, 3.5, zc), (xm - 0.03, 3.62, zc), (xm - 0.12, 3.66, zc), (xm - 0.2, 3.6, zc), (xm - 0.22, 3.5, zc)], 0.025, P["galv"], seg=8)
        for y in (1.8, 2.6): G.e("cable_mast", P["steel"], -L - 0.1, -L, y, y + 0.04, zc - 0.05, zc + 0.05)
        G.e("cable_box", P["panel_grey"], -L - 0.13, -L, 1.2, 1.6, zc - 0.15, zc + 0.15, 0.01)
        G.cyl("cable_wire", P["black"], (xm, 0.0, zc + 0.08), (xm, 1.2, zc + 0.08), 0.012, 6)
        G.cyl("cable_ground", P["galv"], (-L - 0.03, 0.0, 0.9), (-L - 0.03, 0.4, 0.9), 0.01, 5)
        return dict(door=(dc, 0, -3.0))
    else:
        for x in (-2.0, -0.5, 1.0): vent_cap(G, (x, Y1, 0.4), 0.09, 0.28)
        sign(G, C, "САНИТАРНО-БЫТОВОЙ\nМОДУЛЬ", (-0.9, 1.35, -(W - 0.008)), 1.9, 0.5, PI, P["white"], P["blue"], th=0.13, name="sign_main")
        # ввод воды и канализация сзади
        G.cyl("pipe_water", P["sky"], (-2.4, 0.0, W + 0.06), (-2.4, 0.9, W + 0.06), 0.025, 8); G.cyl("pipe_water", P["sky"], (-2.4, 0.9, W + 0.06), (-2.4, 0.9, W - 0.02), 0.025, 8)
        G.cyl("pipe_sewer", P["steel"], (0.8, 0.0, W + 0.1), (0.8, 0.45, W + 0.1), 0.055, 8); G.cyl("pipe_sewer", P["steel"], (0.8, 0.45, W + 0.1), (0.8, 0.45, W - 0.05), 0.055, 8)
        G.cyl("pipe_sewer", P["steel"], (0.8, 0.45, W + 0.1), (0.8, 3.1, W + 0.1), 0.03, 6)
        G.e("equip_heater_box", P["panel_grey"], 2.2, 2.8, 0.8, 1.6, W, W + 0.2, 0.01)

def module_living(G, C): return module(G, C, "living")
def module_sanitary(G, C): return module(G, C, "sanitary")
