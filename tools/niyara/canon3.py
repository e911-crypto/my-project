"""Пропорции тела по чертежу заказчика без послойной подгонки: естественная форма исходной модели сохраняется, меняются только
(1) уровни по высоте (плавная перестройка), (2) ширина и глубина туловища — плавный профиль по трём опорам (плечи/грудь, талия, таз),
(3) общая толщина бедра и голени (по одному коэффициенту на сегмент, ось ноги не трогается). python canon3.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; AMT = float(os.environ.get("AMT", 1.0))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); W = RL.weights()
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
mat = np.zeros(n, int) - 1
for p in me.polygons:
    for v in p.vertices: mat[v] = max(mat[v], p.material_index)
tot = np.zeros(n); wa = np.zeros(n); wl = {"L": np.zeros(n), "R": np.zeros(n)}
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += w
    if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[idx] += w
    for sd in "LR":
        if any(k in nm for k in ("thigh", "shin", "foot", "toe", "heel", "knee")) and ("." + sd) in nm: wl[sd][idx] += w
wa /= np.maximum(tot, 1e-9); skin = mat >= 3
for sd in "LR": wl[sd] /= np.maximum(tot, 1e-9)
Qc = np.load(S + "reom/Qc.npy"); chin = float(Qc[np.abs(Qc[:, 0]) < 0.012][:, 2].min()) - 0.004; top = float(co[mat == 3][:, 2].max()); h = top - chin; Z = lambda k: top - k * h
def surf():
    for v_, c_ in zip(me.vertices, co): v_.co = c_
    me.update(); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
    E = np.array([v_.co[:] for v_ in ev.vertices]); bv = BVHTree.FromPolygons(E.tolist(), [t_.vertices[:] for t_ in ev.loop_triangles if t_.material_index >= 3]); o.evaluated_get(dg).to_mesh_clear(); return E, bv
def torso(bv, z, yg0):
    f_, b_ = [], []
    for yg in (yg0, yg0 + 0.03, yg0 - 0.03, yg0 + 0.06):
        for x in (0.0005, 0.03, 0.06, 0.085):
            hf = bv.ray_cast(Vector((x, yg, z)), Vector((0, -1, 0)), 0.5); hb = bv.ray_cast(Vector((x, yg, z)), Vector((0, 1, 0)), 0.5)
            if hf[0] is not None and hb[0] is not None and hf[1].y < 0 and hb[1].y > 0: f_.append(hf[0].y); b_.append(hb[0].y)
        if f_: break
    if not f_: return 0.0, 0.0, yg0
    yc = 0.5 * (max(b_) + min(f_)); best = 0.0
    for dy in np.arange(-0.05, 0.051, 0.0125):
        h_ = bv.ray_cast(Vector((0.0005, yc + dy, z)), Vector((1, 0, 0)), 0.6)
        if h_[0] is not None and h_[1].x > 0.2: best = max(best, h_[0].x)
    return 2 * best, max(b_) - min(f_), yc
def legsec(E, z):
    m = (np.abs(E[:, 2] - z) < 0.006) & (E[:, 0] > 0.001) & (E[:, 0] < 0.29); q = E[m]; return (np.ptp(q[:, 0]), np.ptp(q[:, 1])) if m.sum() > 8 else (0.0, 0.0)
J = RL.joints(co)
# ---- 1) уровни по высоте (как на чертеже): пол 7.5, лодыжка 7.05, колено 5.5, пах 4.0, грудь 2.0 голов от макушки
fl = co[:, 2].min(); mid = skin & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] < J["spine_tail"][2]) & (co[:, 2] > J["thigh.L_tail"][2]); cr = co[mid][:, 2].min(); nb = J["spine.003_tail"][2]
tor = (mat == 4) & (wa < 0.2) & (co[:, 2] > cr + 0.22) & (co[:, 2] < nb - 0.04); bust = co[tor][np.argmin(co[tor][:, 1]), 2]
src = np.array([fl, J["shin.L_tail"][2], J["thigh.L_tail"][2], cr, bust, nb]); dst0 = np.array([Z(7.5), Z(7.05), Z(5.5), Z(4.0), Z(2.0), nb]); dst = src + AMT * (dst0 - src)
from scipy.interpolate import PchipInterpolator
fz = PchipInterpolator(src, dst); z = co[:, 2]; co[:, 2] = np.where(z < nb, fz(np.clip(z, src[0], nb)) + np.minimum(z - src[0], 0), z); floor0 = float(fl)
print("уровни от макушки (головы), было → стало: пол %.2f→%.2f, колено %.2f→%.2f, пах %.2f→%.2f, грудь %.2f→%.2f" % ((top - src[0]) / h, (top - dst[0]) / h, (top - src[2]) / h, (top - dst[2]) / h, (top - src[3]) / h, (top - dst[3]) / h, (top - src[4]) / h, (top - dst[4]) / h))
# ---- 2) туловище: три опоры (грудная клетка 2.45, талия 2.8, таз 3.8) — ширина и глубина; плечи 1.62 — ширина
TW = {2.45: 1.20, 2.80: 1.05, 3.80: 1.67}; TD = {2.35: 0.95, 2.80: 0.82, 3.80: 0.97}; SH = 1.95
# ---- 3) ноги: толщина бедра (уровень 4.7: 0.61×0.76) и голени (6.0: 0.53×0.47) — по одному коэффициенту
for it in range(3):
    E, bv = surf(); J = RL.joints(co); yg = float(J["spine.001_tail"][1]) - 0.02; zz = co[:, 2]
    m = {k: torso(bv, Z(k), yg) for k in sorted(set(TW) | set(TD) | {1.62})}
    kx = {k: 1 + AMT * (TW[k] * h / m[k][0] - 1) for k in TW}; ky = {k: 1 + AMT * (TD[k] * h / m[k][1] - 1) for k in TD}; ks = 1 + AMT * (SH * h / m[1.62][0] - 1)
    lv = [nb + 0.03, Z(1.62), Z(2.45), Z(2.80), Z(3.80), Z(4.6)]; fx = PchipInterpolator(lv[::-1], [1 + 0.5 * (kx[3.80] - 1), kx[3.80], kx[2.80], kx[2.45], ks, 1.0][::1]); 
    fy = PchipInterpolator([Z(4.6), Z(3.80), Z(2.80), Z(2.35), Z(1.62), nb + 0.03], [1 + 0.5 * (ky[3.80] - 1), ky[3.80], ky[2.80], ky[2.35], 1.0, 1.0])
    zc = np.clip(zz, Z(4.6), nb + 0.03); sx = fx(zc); sy = fy(zc); wt = skin * (1 - wa) * sm(zz, Z(5.2), Z(4.5)) * (1 - sm(zz, nb, nb + 0.03)); sgn = np.sign(co[:, 0]); xsh = abs(J["upper_arm.L_head"][0])
    yc = np.interp(zz, [Z(k) for k in sorted(m, reverse=True)], [m[k][2] for k in sorted(m, reverse=True)])
    co[:, 0] = co[:, 0] * (1 + (sx - 1) * wt) + sgn * (ks - 1) * xsh * wa * skin; co[:, 1] += (yc + (co[:, 1] - yc) * sy - co[:, 1]) * wt
    lt = legsec(E, Z(4.7)); lc = legsec(E, Z(6.0)); kt = (1 + AMT * (0.61 * h / lt[0] - 1), 1 + AMT * (0.76 * h / lt[1] - 1)); kc = (1 + AMT * (0.53 * h / lc[0] - 1), 1 + AMT * (0.47 * h / lc[1] - 1))
    kt = tuple(np.clip(kt, 0.85, 1.25)); kc = tuple(np.clip(kc, 0.85, 1.25))
    for sd, sg in (("L", 1.0), ("R", -1.0)):                 # масштаб вокруг оси ноги (бедро→колено→лодыжка), ось не меняется
        hp, kn, an = J["thigh.%s_head" % sd], J["thigh.%s_tail" % sd], J["shin.%s_tail" % sd]
        ax = np.where(zz[:, None] > kn[2], hp + (kn - hp) * ((zz[:, None] - hp[2]) / (kn[2] - hp[2])), kn + (an - kn) * ((zz[:, None] - kn[2]) / (an[2] - kn[2])))
        t = sm(zz, kn[2] - 0.06, kn[2] + 0.06); fxl = kc[0] + (kt[0] - kc[0]) * t; fyl = kc[1] + (kt[1] - kc[1]) * t; fade = sm(zz, an[2] - 0.01, an[2] + 0.08) * (1 - sm(zz, Z(4.45), Z(4.0)))
        w_ = skin * sm(wl[sd], 0.3, 0.9) * fade; co[:, 0] += (ax[:, 0] + (co[:, 0] - ax[:, 0]) * fxl - co[:, 0]) * w_; co[:, 1] += (ax[:, 1] + (co[:, 1] - ax[:, 1]) * fyl - co[:, 1]) * w_
    print("проход %d: туловище ширина/глубина в головах — плечи %.2f (цель %.2f); 2.45: %.2f/%.2f; талия %.2f/%.2f (цель 1.05/0.82); таз %.2f/%.2f (цель 1.67/0.97); бедро %.2f×%.2f (0.61×0.76); голень %.2f×%.2f (0.53×0.47)" % (it, m[1.62][0] / h, SH, m[2.45][0] / h, m[2.35][1] / h, m[2.80][0] / h, m[2.80][1] / h, m[3.80][0] / h, m[3.80][1] / h, lt[0] / h, lt[1] / h, lc[0] / h, lc[1] / h))
for v, c in zip(me.vertices, co): v.co = c
me.update(); json.dump({"floor": float(co[:, 2].min()), "floor_before": floor0, "h": h}, open(os.path.splitext(a[1])[0] + "_canon.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
