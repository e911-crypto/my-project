"""Таблица кинематики для ролика из модулей модели: kin_table.py <kin.npz>. Клапанный привод решается по настоящим профилям (hd785_valvetrain.solve),
остальные размеры берутся из модулей поршня, коленвала и зубчатой передачи. Оси eng.blend, метры."""
import bpy  # noqa: F401
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import hd785_block as HB  # noqa: E402
import hd785_camshaft as HC  # noqa: E402
import hd785_crank as HCR  # noqa: E402
import hd785_geartrain as HG  # noqa: E402
import hd785_piston as HP  # noqa: E402
import hd785_valvetrain as VT  # noqa: E402

N = 720; out = {}; bl = lambda p: np.array([p[0], -p[2], p[1]]) / 1e3
for kind in VT.KINDS:                                                       # угол A кулачка относительно ролика — единственная переменная solve()
    a0 = HC.lobe_angle(1, 0, kind, 0.0) - HB.ALPHA; q = np.zeros((N, 9))
    for k in range(N):                                                      # поворот коленвала k градусов от вершины подъёма
        th, ps, B, Tp, lift = VT.solve(1, 0, kind, math.degrees(2 * (2 * math.pi * k / N - a0))); q[k] = [th, ps, *bl(B), *bl(Tp), lift / 1e3]
    out["cam_" + kind] = q
C = [(s, i) for s in (-1, 1) for i in range(6)]
out["cyl"] = np.array(C); out["deck"] = np.array([np.array(HB.deck_matrix(*c)) for c in C]); out["bank_x"] = np.array([HB.bank_x(i, s) for s, i in C])
out["lobe0"] = np.array([[s * HC.lobe_angle(s, i, k) - HB.ALPHA for k in ("in", "ex")] for s, i in C])           # A при turn = 0; дальше + turn/2
out["fire"] = np.array([(s * HB.V_DEG / 2 + 120.0 * (HC.ORDER.index((s, i)) // 2)) % 720 for s, i in C])
out["pin"] = np.array([HCR.PIN_ANG[i] for s, i in C]); out["alpha"] = HB.ALPHA; out["R"] = HP.R_CRANK; out["L"] = HP.L_ROD; out["hcomp"] = HP.H_COMP; out["ldeck"] = HB.L_DECK
out["lever_p"] = bl((0, *VT.P)); out["rock_o"] = bl(VT.O); out["rock_ax"] = np.array([VT.CP, -VT.SP, 0.0]); out["rod_b0"] = np.stack([bl((VT.DX[k], *VT.B0)) for k in ("in", "ex")])
ax = {k: (y, z) for k, (y, z) in dict(idl_R=HG.idler_c(-1), idl_L=HG.idler_c(1), g5=HG.idler5_c(), wp=HG.wpump_c(), op=HG.opump_c(), fuel_R=HG.fph_c(), fuel_L=HG.fpl_c(), cam_R=HG.cam_c(-1), cam_L=HG.cam_c(1)).items()}
r = {"idl": -HG.N_CR / HG.N_BIG}; g5 = -r["idl"] * HG.N_SM / HG.N_I5
rate = dict(idl_R=r["idl"], idl_L=r["idl"], g5=g5, cam_R=-g5 * HG.N_I5 / HG.N_CAM, cam_L=-r["idl"] * HG.N_SM / HG.N_CAM, fuel_R=-r["idl"] * HG.N_SM / HG.N_FH, fuel_L=-r["idl"] * HG.N_SM / HG.N_FL, wp=-r["idl"] * HG.N_BIG / HG.N_WP, op=-r["idl"] * HG.N_BIG / HG.N_OP)
out["gear_names"] = np.array(list(ax)); out["gear_axis"] = np.array([(-ax[k][1], ax[k][0]) for k in ax]); out["gear_rate"] = np.array([rate[k] for k in ax])
np.savez(sys.argv[-1], **out)
print("подъём клапана макс: впуск %.2f, выпуск %.2f мм" % (out["cam_in"][:, 8].max() * 1e3, out["cam_ex"][:, 8].max() * 1e3)); print("передаточные", {k: round(v, 4) for k, v in rate.items()}); print("вспышки", dict(zip(["%s%d" % ("RL"[s > 0], i + 1) for s, i in C], out["fire"])))
for s, i in C:                                                              # проверка: в угле вспышки поршень в ВМТ
    f = out["fire"][C.index((s, i))]; e = math.degrees(math.remainder(HCR.PIN_ANG[i] + math.radians(f) - s * HB.ALPHA, 2 * math.pi)); assert abs(e) < 1e-6, (s, i, e)
