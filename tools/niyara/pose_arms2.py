"""Поза «руки вдоль тела»: руки поворачиваются в плечевых суставах к телу (по весам костей руки), рукава жакета — вместе
с ближайшими вершинами тела. Угол подбирается так, чтобы кисть не доходила до бедра/жакета; зазор печатается.
python pose_arms.py -- src.blend dst.blend [угол от вертикали, град]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; TGT = math.radians(float(a[2]) if len(a) > 2 else 12.0)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
W = RL.weights(); J = RL.joints(co); tot = np.zeros(n); arm = {"L": np.zeros(n), "R": np.zeros(n)}
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += w
    for sd in ("L", "R"):
        if nm.endswith("." + sd) or ("." + sd + ".") in nm:
            if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): arm[sd][idx] += w
kd = KDTree(n)
for i, c in enumerate(co): kd.insert(c, i)
kd.balance(); new = co.copy(); T = {}
for sd, sx in (("L", 1.0), ("R", -1.0)):
    wa = arm[sd] / np.maximum(tot, 1e-9); p = J["upper_arm.%s_head" % sd]; wr = J["forearm.%s_tail" % sd]; d = wr - p; a0 = math.atan2(abs(d[0]), -d[2]); th = sx * (a0 - TGT)
    c_, s_ = math.cos(th), math.sin(th); R = np.array([[c_, 0, s_], [0, 1, 0], [-s_, 0, c_]])
    if abs((R @ d)[0]) > abs(d[0]): R = R.T
    new += wa[:, None] * ((co - p) @ R.T + p - co); T[sd] = (wa, p, R)
    print("рука %s: угол от вертикали %.1f° → %.1f°" % (sd, math.degrees(a0), math.degrees(math.atan2(abs((R @ d)[0]), -(R @ d)[2]))))
for v, c in zip(me.vertices, new): v.co = c
for nm in ("jacket", "top"):
    if nm not in bpy.data.objects: continue
    g = bpy.data.objects[nm].data
    for v in g.vertices:
        c = np.array(v.co[:]); nn = kd.find_n(Vector(c), 4); ws = np.array([1.0 / (d_ + 1e-4) for _, _, d_ in nn]); ids = [j for _, j, _ in nn]; dv = np.zeros(3)
        for sd in ("L", "R"):
            wa, p, R = T[sd]; w_ = float((wa[ids] * ws).sum() / ws.sum()); dv += w_ * (R @ (c - p) + p - c)
        v.co = Vector(c + dv)
    g.update()
if 'leggings' in bpy.data.objects or 'jeans' in bpy.data.objects:
    # контроль: кисти и предплечья не касаются бёдер, джинсов и жакета (кроме собственного рукава)
    dg = bpy.context.evaluated_depsgraph_get()
    def layer(ob):
        m = ob.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); return np.array([v.co[:] for v in m.vertices]), np.array([t.vertices[:] for t in m.loop_triangles])
    Vj, Tj = layer(bpy.data.objects["leggings" if "leggings" in bpy.data.objects else "jeans"]); bj = BVHTree.FromPolygons(Vj.tolist(), Tj.tolist())
    for sd in ("L", "R"):
        wa = T[sd][0]; hand = np.nonzero((wa > 0.9) & (new[:, 2] < J["upper_arm.%s_tail" % sd][2] - 0.12))[0]; dmin = 1e9
        for i in hand:
            r = bj.find_nearest(Vector(new[i]))
            if r[0] is not None: dmin = min(dmin, r[3])
        print("КОНТРОЛЬ рука %s — бедро: минимальное расстояние кисти/предплечья до одежды на бёдрах %.1f мм" % (sd, dmin * 1e3))
bpy.ops.wm.save_as_mainfile(filepath=a[1])
