"""Реалистичные пропорции без изменения формы тела: (1) тело ниже основания шеи равномерно увеличивается относительно головы
(рост = HEADS голов), (2) уровни паха, колена и лодыжки плавно приводятся к обычным для женщины долям роста. Сечения тела
(ширина, глубина, форма) не редактируются. python canon4.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from scipy.interpolate import PchipInterpolator
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; HEADS = float(os.environ.get("HEADS", 7.5))
CR, KN, AN = float(os.environ.get("HIPJ", 0.525)), float(os.environ.get("KNEE", 0.285)), float(os.environ.get("ANKLE", 0.042))      # высота паха, колена, лодыжки в долях роста
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
mat = np.zeros(n, int) - 1
for p in me.polygons:
    for v in p.vertices: mat[v] = max(mat[v], p.material_index)
skin = mat >= 3; Qc = np.load(S + "reom/Qc.npy"); chin = float(Qc[np.abs(Qc[:, 0]) < 0.012][:, 2].min()) - 0.004; top = float(co[mat == 3][:, 2].max()); h = top - chin
J = RL.joints(co); nb = J["spine.003_tail"]; fl = float(co[:, 2].min()); H1 = HEADS * h
k = (top - nb[2] - H1) / (fl - nb[2]) ; k = (H1 - (top - nb[2])) / (nb[2] - fl)
w = skin * (1 - sm(co[:, 2], nb[2], nb[2] + 0.035)); piv = np.array([0.0, nb[1], nb[2]]); co = co + ((piv + (co - piv) * k) - co) * w[:, None]
J = RL.joints(co); fl2 = float(co[:, 2].min()); cr = float(J["thigh.L_head"][2])
src = np.array([fl2, J["shin.L_tail"][2], J["thigh.L_tail"][2], cr, J["spine.001_tail"][2], nb[2]]); dst = np.array([fl2, fl2 + AN * H1, fl2 + KN * H1, fl2 + CR * H1, 0, nb[2]])
dst[4] = dst[3] + (src[4] - src[3]) * (nb[2] - dst[3]) / (nb[2] - src[3])
print("тело относительно головы ×%.3f (равномерно); рост %.2f → %.2f голов" % (k, (top - fl) / h, (top - fl2) / h))
print("уровни в долях роста, было → стало: лодыжка %.3f→%.3f, колено %.3f→%.3f, тазобедренный сустав %.3f→%.3f" % ((src[1] - fl2) / H1, AN, (src[2] - fl2) / H1, KN, (src[3] - fl2) / H1, CR))
f = PchipInterpolator(src, dst); z = co[:, 2]; co[:, 2] = np.where(skin & (z < nb[2]), f(np.clip(z, src[0], nb[2])), z)
for v, c in zip(me.vertices, co): v.co = c
me.update(); json.dump({"floor": float(co[:, 2].min()), "floor_before": fl, "h": h, "k": k}, open(os.path.splitext(a[1])[0] + "_canon.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
# замеры при росте 170 (обхваты — выпуклая оболочка сечения туловища без рук)
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v_.co[:] for v_ in ev.vertices]); em = np.zeros(len(E), int) - 1
for p in ev.polygons:
    for vi in p.vertices: em[vi] = p.material_index
def hull(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def half(pts):
        hh = []
        for q in pts:
            while len(hh) >= 2 and ((hh[-1] - hh[-2])[0] * (q - hh[-2])[1] - (hh[-1] - hh[-2])[1] * (q - hh[-2])[0]) <= 0: hh.pop()
            hh.append(q)
        return hh
    Hh = np.array(half(P)[:-1] + half(P[::-1])[:-1]); return float(np.linalg.norm(Hh - np.roll(Hh, 1, 0), axis=1).sum())
g0 = E[:, 2].min(); st = top - g0; k170 = 1.70 / st; tors = E[(em == 4) | (em == 6)]; gir = lambda zf: (lambda b: hull(b[:, :2]) if len(b) > 8 else 0)(tors[np.abs(tors[:, 2] - (g0 + zf * st)) < 0.006])
zs = np.arange(0.45, 0.80, 0.004); bustg = max(gir(z_) for z_ in zs if 0.68 < z_ < 0.78); waist = min(gir(z_) for z_ in zs if 0.59 < z_ < 0.68 and gir(z_) > 0); hipg = max(gir(z_) for z_ in zs if 0.47 < z_ < 0.57)
J2 = RL.joints(co); print("ЗАМЕРЫ при росте 170: грудь %.0f, талия %.0f, бёдра %.0f см; плечевые суставы %.0f см; тазобедренный сустав на %.0f см (%.1f %% роста), колено на %.0f см" % (bustg * k170 * 100, waist * k170 * 100, hipg * k170 * 100, 2 * abs(J2["upper_arm.L_head"][0]) * k170 * 100, CR * 170, CR * 100, KN * 170))
