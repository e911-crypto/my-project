"""Передняя стена цеха РМУ: простенки между воротами, обрамление проёмов, перемычка, водосток, козырёк вытяжки."""
from blib import *
GX = (-9.0, -3.0, 3.0); GW, GH = 5.36, 8.35
def rmu_shop(Q, C_):
    P = MT; pn = P["panel"]; bl = P["panel_blue"]; xs = [-13.06] + [x + s * GW / 2 for x in GX for s in (-1, 1)] + [5.80]
    for i, (a, b) in enumerate(zip(xs[::2], xs[1::2])):
        Q.e("front_wall", pn, a, b, 0.0, 8.62, -9.06, -8.856); Q.e("front_plinth", P["concrete"], a, b, 0.0, 0.5, -9.10, -9.06, 0.006)
        for x, s in ((a, 1), (b, -1)):
            if x in (xs[0], xs[-1]): continue
            Q.e("gate_frame", bl, min(x, x + s * 0.12), max(x, x + s * 0.12), 0.0, GH + 0.12, -9.085, -9.06); Q.e("gate_guard", P.get("yellow", P["steel"]), min(x - s * 0.006, x + s * 0.09), max(x - s * 0.006, x + s * 0.09), 0.0, 1.2, -9.10, -9.085, 0.002)
    for x in GX: Q.e("front_lintel", pn, x - GW / 2, x + GW / 2, GH, 8.62, -9.06, -8.856); Q.e("gate_frame", bl, x - GW / 2, x + GW / 2, GH, GH + 0.12, -9.085, -9.06); Q.e("gate_sill", P["steel"], x - GW / 2, x + GW / 2, 0.17, 0.2045, -9.02, -8.99)
    # козырёк вытяжки сварочного поста на северной стене
    Q.e("vent_hood", P["galv"], 2.28, 2.72, 4.50, 4.94, 9.06, 9.30, 0.01); Q.e("vent_flange", P["galv"], 2.22, 2.78, 4.44, 5.0, 9.058, 9.064)
