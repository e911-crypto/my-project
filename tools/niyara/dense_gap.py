"""Просвет между бёдрами на плотной поверхности тела: по высотам — наименьшее расстояние между левым и правым бедром
(спереди, от колена до паха); отрицательное — бёдра проходят друг сквозь друга. python dense_gap.py -- f.blend"""
import bpy, sys, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, "/tmp/claude-0/s/704453742176/scratchpad/work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]
dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in em.vertices]); N = np.array([v.normal[:] for v in em.vertices])
co = np.array([v.co[:] for v in o.data.vertices]); J = RL.joints(co); zk = float(J["thigh.L_tail"][2]); zh = float(J["thigh.L_head"][2])
m = (V[:, 2] > zk - 0.05) & (V[:, 2] < zh - 0.20) & (np.abs(V[:, 0]) < 0.06)
L = m & (V[:, 0] > 0); R = m & (V[:, 0] < 0); t = cKDTree(V[R]); d, j = t.query(V[L]); vv = V[R][j] - V[L]; sgn = np.sign((vv * N[L]).sum(1)) * -1      # внутри другого бедра — минус
for z0 in np.arange(zk - 0.05, zh - 0.20, 0.03):
    s_ = np.abs(V[L][:, 2] - z0) < 0.015
    if s_.any(): print("  z %.2f: просвет между бёдрами %.1f мм" % (z0, (d[s_] * np.where(sgn[s_] < 0, -1, 1)).min() * 1e3))
