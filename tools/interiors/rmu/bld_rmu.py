"""Блок кабинетов и бытовых помещений РМУ: перегородки 0,1 м, остекление, кровля блока, заполнение крайнего проёма ворот, двери на петлях."""
import math
from blib import *
import blib
from rmu_geo import *
import rmu_geo as g
PI = math.pi

def rmu_off(Q, C_):
    P = MT; fm = P["alu_dark"]; pn = P["panel"]; T = 0.10
    dz = {k: (*v, FL, FL + HD) for k, v in DOOR.items()}
    # перегородки, выходящие в цех (наружная плоскость — к цеху)
    Q.wall("wall_part", pn, 'z', 4.55, -1, T, 3.75, 8.94, 0.2, HT, [dz["A"], dz["G"]] + WA)
    Q.wall("wall_part", pn, 'x', 3.75, -1, T, 4.65, 6.75, 0.2, HT, WAN)
    Q.wall("wall_part", pn, 'z', 6.75, -1, T, -8.85, 3.75, 0.2, HT, [dz["B"], dz["C"], dz["D"], ISS] + WB)
    # внутренние
    Q.e("wall_part", pn, 6.75, 12.94, 0.2, HT, 3.75, 3.85); Q.e("wall_part", pn, 6.85, 12.94, 0.2, HT, -1.25, -1.15); Q.e("wall_part", pn, 6.85, 12.94, 0.2, HT, -4.25, -4.15)
    Q.wall("wall_part", pn, 'z', 10.65, -1, T, -8.85, -4.25, 0.2, HT, [dz["E"]]); Q.wall("wall_part", pn, 'x', -6.35, 1, T, 10.75, 12.94, 0.2, HT, [dz["F"]])
    Q.e("wall_part", pn, 4.65, 12.94, 0.2, HT, 7.84, 7.94); Q.e("wall_part", pn, 5.79, 5.82, 0.2, HT, 7.94, 8.94)
    # остекление перегородок: рама у внутренней грани, снаружи — штапик
    for ax, c, sg, ops, mu in (('z', 4.55, -1, WA, 2), ('x', 3.75, -1, WAN, 1), ('z', 6.75, -1, WB, 2)):
        for o in ops: window(Q, ax, c - sg * -0.0, sg, *o, mull=mu, sill=False, fm=fm, name="window_part")
    # окно выдачи кладовой: рама, прилавок в цех, короб рольставни
    u0, u1, v0, v1 = ISS
    for a, b, c, d in ((u0, u0 + 0.04, v0, v1), (u1 - 0.04, u1, v0, v1), (u0, u1, v1 - 0.04, v1)): Q.e("hatch_frame", fm, 6.745, 6.865, c, d, a, b, 0.002)
    Q.e("hatch_counter", P["stainless"], 6.45, 7.12, v0 - 0.035, v0, u0 - 0.04, u1 + 0.04, 0.004); [Q.beam("hatch_bracket", P["steel"], (6.74, v0 - 0.30, z), (6.50, v0 - 0.04, z), 0.03, 0.03) for z in (u0 + 0.12, u1 - 0.12)]
    Q.e("hatch_box", P["galv"], 6.56, 6.75, v1, v1 + 0.19, u0 - 0.05, u1 + 0.05, 0.006); [Q.e("hatch_guide", P["galv"], 6.70, 6.75, v0, v1, z - 0.03, z + 0.03) for z in (u0 - 0.02, u1 + 0.02)]
    for i in range(3): Q.e("hatch_slat", P["galv"], 6.715, 6.732, v1 - 0.055 * (i + 1) + 0.003, v1 - 0.055 * i, u0, u1, 0.003)
    # низ: стальной швеллер у пола, верх — обвязка синяя
    for ax, c, a0, a1, gaps in (('z', 4.55, 3.75, 8.94, (DOOR["A"], DOOR["G"])), ('x', 3.75, 4.55, 6.75, ()), ('z', 6.75, -8.85, 3.75, (DOOR["B"], DOOR["C"], DOOR["D"]))):
        us = [a0] + sorted(x for q in gaps for x in q) + [a1]
        for a, b in zip(us[::2], us[1::2]): Q.w("wall_base", P["steel"], ax, c - 0.012, c, a, b, 0.2, 0.32)
        Q.w("wall_cap", P["panel_blue"], ax, c - 0.016, c, a0 - (0.016 if ax == 'x' else 0), a1, HT - 0.16, HT + 0.07)
        # стыки панелей
        n = int((a1 - a0) / 1.2)
        for k in range(1, n + 1):
            u = a0 + k * (a1 - a0) / (n + 1)
            if any(p - 0.04 < u < q + 0.04 for p, q in gaps): continue
            ops = {'x': WAN}.get(ax, WA if c < 5 else WB + [ISS])
            for lo, hi in spans(u, 0.33, HT - 0.17, ops): Q.w("wall_seam", P["seam"], ax, c - 0.003, c, u - 0.006, u + 0.006, lo, hi)
    for x, z in ((4.55, 3.75), (6.75, 3.75)): Q.e("wall_corner_trim", P["panel_blue"], x - 0.014, x + 0.05, 0.32, HT - 0.16, z - 0.014, z + 0.05) if x < 5 else None
    # кровля блока: панели, рёбра
    Q.e("roof_block", P["panel"], 4.55, 12.94, HT, HT + 0.06, 3.75, 8.94); Q.e("roof_block", P["panel"], 6.75, 12.94, HT, HT + 0.06, -8.85, 3.75)
    for i in range(21):
        z = 8.6 - i * 0.85
        Q.e("roof_block_rib", P["galv"], 4.6 if z > 3.9 else 6.8, 12.94, HT + 0.06, HT + 0.085, z - 0.03, z + 0.03)
    # крайний проём ворот закрыт стеной: сэндвич-панели, окна комнаты приёма пищи и санузла
    facade(Q, "wall_infill", 'x', -9.0, -1, 5.86, XE, 0.0, 8.62, FD + FF, seam=1.2, joint=2.0, mull=1, blinds=False, fm=fm)
    Q.e("wall_infill_trim", P["panel_blue"], 5.80, 5.90, 0.0, 8.62, -9.02, -8.84); Q.e("wall_infill_plinth", P["concrete"], 5.86, XE, 0.0, 0.42, -9.04, -9.0, 0.006); Q.e("wall_infill_drip", P["galv"], 5.86, XE, 0.42, 0.45, -9.055, -9.0)
    # окна восточной стены (проёмы в стене цеха делает игра)
    for o in EA + EB: window(Q, 'z', XE, 1, *o, mull=1, fm=fm, name="window_east")
    # двери: полотно белое, верх остеклён; петли — у ближней стены
    W = P["white"]; D_ = lambda ax, c, sg, k, hs, gl='top', m=W, nm="door_room": door(Q, ax, c + sg * 0.025, sg, *DOOR[k], FL, FL + HD, m, name=nm, fm=fm, glaz=gl, hside=hs)
    D_('z', 4.55, -1, "A", 1); D_('z', 6.75, -1, "B", -1); D_('z', 6.75, -1, "C", -1, None, P["door"]); D_('z', 6.75, -1, "D", -1); D_('z', 10.65, -1, "E", -1, None); D_('x', -6.35, 1, "F", 1, None); D_('z', 4.55, -1, "G", -1, None, P["door"])
