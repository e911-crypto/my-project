"""Спинка носа без горбинки: профиль по средней линии между переносицей (точка 168) и надкончиком (точка 5) приводится
к прямой (CONC мм — лёгкая вогнутость); вершины, выступающие вперёд за линию, отходят назад, с плавным спадом в стороны.
Замер горбинки — по плотной поверхности. python nose_straight.py -- figure.blend dst.blend"""
import bpy, sys, os, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); t = np.array([0.0, 0.0, E("DZ", -0.0033)])
P1 = Qc[qi.index(168)] + t; P2 = Qc[qi.index(5 if 5 in qi else 195)] + t
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices])
def dense():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); em = o.evaluated_get(dg).to_mesh(); V = np.array([v.co[:] for v in em.vertices]); o.evaluated_get(dg).to_mesh_clear(); return V
def line(z): tt = np.clip((z - P2[2]) / (P1[2] - P2[2]), 0, 1); return P2[1] + (P1[1] - P2[1]) * tt + E("CONC", 0.5) * 1e-3 * 4 * tt * (1 - tt), tt
def hump(V):
    m = (np.abs(V[:, 0]) < 0.003) & (V[:, 2] > P2[2]) & (V[:, 2] < P1[2]) & (V[:, 1] < P1[1] + 0.02); zs = np.linspace(P2[2], P1[2], 25)[1:-1]; out = []
    for z in zs:
        s = m & (np.abs(V[:, 2] - z) < 0.0015)
        if s.any(): out.append(line(np.array([z]))[0][0] - V[s, 1].min())
    return max(out) * 1e3 if out else 0.0
# опорные точки привязать к самой поверхности (переносица и надкончик — по средней линии плотной сетки)
V = dense()
for P in (P1, P2):
    s = (np.abs(V[:, 0]) < 0.003) & (np.abs(V[:, 2] - P[2]) < 0.002) & (V[:, 1] < P[1] + 0.02)
    if s.any(): P[1] = V[s, 1].min()
print("горбинка (выступ спинки носа вперёд за прямую «переносица — надкончик»): было %.1f мм" % hump(V))
for it in range(4):
    yl, tt = line(co[:, 2]); inz = (co[:, 2] > P2[2] - 0.002) & (co[:, 2] < P1[2] + 0.002); wz = np.clip(tt * (1 - tt) * 8, 0, 1)
    ex = np.clip(yl - co[:, 1], 0, None) * inz * (co[:, 1] < P1[1] + 0.02)        # насколько вершина впереди линии
    co[:, 1] += ex * np.exp(-(co[:, 0] / E("NW", 0.008)) ** 2) * wz * 0.9
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
print("стало %.1f мм" % hump(dense())); bpy.ops.wm.save_as_mainfile(filepath=a[1])
