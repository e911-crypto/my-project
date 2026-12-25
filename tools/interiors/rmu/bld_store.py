"""Склад ТМЦ: фронтоны, обрамление ворот, окно и кабинет кладовщика с остеклением, окном выдачи и дверью на петлях."""
from blib import *
from store_geo import *
def store_in(Q, C_):
    P = MT; pn = P["panel"]; fm = P["alu_dark"]; bl = P["panel_blue"]; T = 0.10
    for s in (-1, 1): Q.slab("gable", pn, [(s * 16.0, 6.98, -8.06), (s * 16.0, 6.98, 8.06), (s * 16.0, 7.0 + 0.02, 8.06), (s * 16.0, RI - 0.01, 0.0), (s * 16.0, 7.02, -8.06)], 0.12)
    # ворота: направляющие, перемычка
    for x in GX:
        for s in (-1, 1): Q.e("gate_frame", bl, min(x + s * GW / 2, x + s * (GW / 2 + 0.12)), max(x + s * GW / 2, x + s * (GW / 2 + 0.12)), 0.0, GH + 0.12, -8.085, -7.96); Q.e("gate_guard", P["yellow"], min(x + s * (GW / 2 - 0.004), x + s * (GW / 2 + 0.10)), max(x + s * (GW / 2 - 0.004), x + s * (GW / 2 + 0.10)), 0.0, 1.2, -8.10, -8.085, 0.002)
        Q.e("gate_frame", bl, x - GW / 2, x + GW / 2, GH, GH + 0.12, -8.085, -7.96); Q.e("gate_sill", P["steel"], x - GW / 2, x + GW / 2, 0.17, 0.2045, -8.02, -7.99); Q.e("front_lintel", pn, x - GW / 2 - 0.12, x + GW / 2 + 0.12, GH + 0.12, 5.52, -8.06, -7.96)
    for a, b in ((-6.02, GX[0] - GW / 2 - 0.12), (GX[1] + GW / 2 + 0.12, 6.02)): Q.e("front_jamb", pn, a, b, 0.0, 5.52, -8.06, -7.96)
    Q.e("front_jamb", pn, GX[0] + GW / 2 + 0.12, GX[1] - GW / 2 - 0.12, 0.0, 5.52, -8.05, -7.96)
    window(Q, 'x', -8.06, -1, *WE, mull=2, fm=fm, name="window_front")
    # кабинет кладовщика
    Q.wall("wall_part", pn, 'z', KX, -1, T, -7.94, KZ, 0.2, HT, [(*KD, FL, FL + HD), ISS]); Q.wall("wall_part", pn, 'x', KZ, 1, T, KX + T, 15.94, 0.2, HT, [WN])
    window(Q, 'x', KZ, 1, *WN, mull=3, sill=False, fm=fm, name="window_part")
    u0, u1, v0, v1 = ISS
    for a, b, c, d in ((u0, u0 + 0.04, v0, v1), (u1 - 0.04, u1, v0, v1), (u0, u1, v1 - 0.04, v1)): Q.e("hatch_frame", fm, KX - 0.005, KX + 0.115, c, d, a, b, 0.002)
    Q.e("hatch_counter", P["stainless"], KX - 0.30, KX + 0.37, v0 - 0.035, v0, u0 - 0.04, u1 + 0.04, 0.004); [Q.beam("hatch_bracket", P["steel"], (KX - 0.01, v0 - 0.30, z), (KX - 0.25, v0 - 0.04, z), 0.03, 0.03) for z in (u0 + 0.12, u1 - 0.12)]
    Q.e("hatch_box", P["galv"], KX - 0.19, KX, v1, v1 + 0.19, u0 - 0.05, u1 + 0.05, 0.006); [Q.e("hatch_guide", P["galv"], KX - 0.05, KX, v0, v1, z - 0.03, z + 0.03) for z in (u0 - 0.02, u1 + 0.02)]; [Q.e("hatch_slat", P["galv"], KX - 0.035, KX - 0.018, v1 - 0.055 * (i + 1) + 0.003, v1 - 0.055 * i, u0, u1, 0.003) for i in range(3)]
    for ax, c, sg, a0, a1, gaps in (('z', KX, -1, -7.94, KZ, (KD,)), ('x', KZ, 1, KX, 15.94, ())):
        us = [a0] + sorted(x for q in gaps for x in q) + [a1]; n0, n1 = sorted((c, c + sg * 0.012)); m0, m1 = sorted((c, c + sg * 0.016))
        for a, b in zip(us[::2], us[1::2]): Q.w("wall_base", P["steel"], ax, n0, n1, a, b, 0.2, 0.32)
        Q.w("wall_cap", bl, ax, m0, m1, a0 - (0.016 if ax == 'x' else 0), a1, HT - 0.16, HT + 0.07)
    Q.e("roof_block", pn, KX, 15.94, HT, HT + 0.06, -7.94, KZ); [Q.e("roof_block_rib", P["galv"], KX + 0.05, 15.94, HT + 0.06, HT + 0.085, z - 0.03, z + 0.03) for z in (-7.5, -6.65, -5.8, -4.95)]
    door(Q, 'z', KX - 0.025, -1, *KD, FL, FL + HD, P["white"], name="door_room", fm=fm, glaz='top', hside=1)
