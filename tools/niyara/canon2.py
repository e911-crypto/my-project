"""Тело по чертежу пропорций заказчика (7,5 голов): уровни по высоте, ширина (вид спереди) и глубина (вид сбоку) туловища и ног
по таблицам, снятым с чертежа; подгонка проходами «измерил по сглаженной поверхности → поправил». Голова не меняется.
python canon2.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); W = RL.weights()
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
mat = np.zeros(n, int) - 1
for p in me.polygons:
    for v in p.vertices: mat[v] = max(mat[v], p.material_index)
tot = np.zeros(n); wa = np.zeros(n); wl = np.zeros(n)
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += w
    if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[idx] += w
    if any(k in nm for k in ("thigh", "shin", "foot", "toe", "heel", "knee")): wl[idx] += w
wa /= np.maximum(tot, 1e-9); wl /= np.maximum(tot, 1e-9); skin = mat >= 3
Qc = np.load(S + "reom/Qc.npy"); chin = float(Qc[np.abs(Qc[:, 0]) < 0.012][:, 2].min()) - 0.004; top = float(co[mat == 3][:, 2].max()); h = top - chin; Z = lambda k: top - k * h
# таблицы с чертежа (уровень от макушки в головах → размер в головах)
T_W = np.array([[1.62, 1.95], [2.35, 1.26], [2.53, 1.15], [2.80, 1.05], [2.99, 1.20], [3.44, 1.48], [3.80, 1.67], [4.05, 1.64]])           # ширина: плечи … таз
T_D = np.array([[2.00, 1.09], [2.35, 0.95], [2.80, 0.82], [3.44, 0.92], [3.80, 0.97]])                                         # глубина туловища
T_L = np.array([[4.35, .80, .80, .00], [4.70, .61, .76, .045], [5.00, .51, .66, .045], [5.35, .39, .52, .06], [5.62, .43, .48, .09], [6.00, .53, .47, .06], [6.35, .41, .42, .11], [6.70, .27, .33, .12]])   # нога: ширина, глубина, просвет до средней линии
def surf():
    for v_, c_ in zip(me.vertices, co): v_.co = c_
    me.update(); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
    E = np.array([v_.co[:] for v_ in ev.vertices]); bv = BVHTree.FromPolygons(E.tolist(), [t_.vertices[:] for t_ in ev.loop_triangles if t_.material_index >= 3]); o.evaluated_get(dg).to_mesh_clear(); return E, bv
def torso_w(bv, z, y0):
    best = 0.0
    for dy in np.arange(-0.07, 0.071, 0.01):
        h_ = bv.ray_cast(Vector((0.0005, y0 + dy, z)), Vector((1, 0, 0)), 0.6)
        if h_[0] is not None and h_[1].x > 0.2: best = max(best, h_[0].x)
    return 2 * best
def torso_d(bv, z, y0):
    f_, b_ = [], []
    for x in (0.0005, 0.03, 0.06, 0.085):
        hf = bv.ray_cast(Vector((x, y0, z)), Vector((0, -1, 0)), 0.5); hb = bv.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)), 0.5)
        if hf[0] is not None and hb[0] is not None: f_.append(hf[0].y); b_.append(hb[0].y)
    return (max(b_) - min(f_), 0.5 * (max(b_) + min(f_))) if f_ else (0.0, y0)
def leg(E, z, xmax):
    m = (np.abs(E[:, 2] - z) < 0.006) & (E[:, 0] > 0.001) & (E[:, 0] < xmax)
    if m.sum() < 8: return None
    q = E[m]; return np.ptp(q[:, 0]), np.ptp(q[:, 1]), 0.5 * (q[:, 0].min() + q[:, 0].max()), 0.5 * (q[:, 1].min() + q[:, 1].max()), q[:, 0].min()
J = RL.joints(co)
# 1) уровни по высоте
fl = co[:, 2].min(); mid = skin & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] < J["spine_tail"][2]) & (co[:, 2] > J["thigh.L_tail"][2]); cr = co[mid][:, 2].min(); nb = J["spine.003_tail"][2]
tor = (mat == 4) & (wa < 0.2) & (co[:, 2] > cr + 0.22) & (co[:, 2] < nb - 0.04); bust = co[tor][np.argmin(co[tor][:, 1]), 2]
src = np.array([fl, J["shin.L_tail"][2], J["thigh.L_tail"][2], cr, bust, nb]); dst = np.array([Z(7.5), Z(7.05), Z(5.5), Z(4.0), Z(2.0), nb])
print("уровни от макушки, головы — было: пол %.2f, лодыжка %.2f, колено %.2f, пах %.2f, грудь %.2f; по чертежу: 7.50, 7.05, 5.50, 4.00, 2.00" % tuple((top - s_) / h for s_ in src[:5]))
z = co[:, 2]; co[:, 2] = np.where(z < nb, np.interp(z, src, dst), z); co[:, 2] = np.where(z < src[0], dst[0] + (z - src[0]), co[:, 2]); floor0 = float(fl)
# 2) подгонка ширины и глубины проходами
for it in range(5):
    E, bv = surf(); J = RL.joints(co); xsh = abs(J["upper_arm.L_head"][0])
    sp = np.array([J[k_] for k_ in ("spine_head", "spine_tail", "spine.001_tail", "spine.002_tail", "spine.003_tail")]); sp = sp[np.argsort(sp[:, 2])]; y0f = lambda zq: float(np.interp(zq, sp[:, 2], sp[:, 1]))      # ось туловища по позвоночнику
    cw = np.array([max(torso_w(bv, Z(k), torso_d(bv, Z(k), y0f(Z(k)) - 0.02)[1] + d_) for d_ in (-0.03, 0.0, 0.03)) for k in T_W[:, 0]]); cd = np.array([torso_d(bv, Z(k), y0f(Z(k)) - 0.02) for k in T_D[:, 0]]); cw = np.where(cw < 0.05, T_W[:, 1] * h, cw); cd[:, 0] = np.where(cd[:, 0] < 0.05, T_D[:, 1] * h, cd[:, 0]); xmax = 0.29
    cl = [leg(E, Z(k), xmax) or (t[1] * h, t[2] * h, t[3] * h + 0.5 * t[1] * h, 0.0, 0.0) for k, t in zip(T_L[:, 0], T_L)]
    ew = cw / h - T_W[:, 1]; ed = cd[:, 0] / h - T_D[:, 1]; elw = np.array([c[0] / h - t[1] for c, t in zip(cl, T_L)]); eld = np.array([c[1] / h - t[2] for c, t in zip(cl, T_L)])
    print("проход %d: отклонение от чертежа, см — ширина туловища: средн. |%.1f|, макс %.1f; глубина туловища: |%.1f|, макс %.1f; ноги ширина: |%.1f|, макс %.1f; ноги глубина: |%.1f|, макс %.1f" % (it, np.abs(ew).mean() * h * 100, np.abs(ew).max() * h * 100, np.abs(ed).mean() * h * 100, np.abs(ed).max() * h * 100, np.abs(elw).mean() * h * 100, np.abs(elw).max() * h * 100, np.abs(eld).mean() * h * 100, np.abs(eld).max() * h * 100))
    print('   ширина по уровням (головы): ' + '; '.join('%.2f: %.2f→%.2f' % (k_, c_ / h, t_) for k_, c_, t_ in zip(T_W[:, 0], cw, T_W[:, 1])))
    if it == 4: break
    zz = co[:, 2]; g = 0.85
    # туловище: ширина от средней линии, глубина от середины сечения; руки сдвигаются вместе с плечом
    zw = Z(T_W[:, 0])[::-1]; sx = np.interp(zz, zw, (1 + g * (T_W[:, 1] * h / cw - 1))[::-1]); ks = 1 + g * (T_W[0, 1] * h / cw[0] - 1)
    zd = Z(T_D[:, 0])[::-1]; sy = np.interp(zz, zd, (1 + g * (T_D[:, 1] * h / cd[:, 0] - 1))[::-1]); yc = np.interp(zz, zd, cd[:, 1][::-1])
    wt = skin * (1 - wa) * sm(zz, Z(4.30), Z(4.02)) * (1 - sm(zz, nb, nb + 0.03)); sgn = np.sign(co[:, 0])
    co[:, 0] = co[:, 0] * (1 + (sx - 1) * wt) + sgn * (ks - 1) * xsh * wa * skin; co[:, 1] = co[:, 1] + (yc + (co[:, 1] - yc) * sy - co[:, 1]) * wt
    # ноги: каждая — ширина и глубина от своей оси, положение — по просвету до средней линии
    zl = Z(T_L[:, 0])[::-1]; f = lambda arr: np.interp(zz, zl, np.array(arr)[::-1])
    lx = f([1 + g * (t[1] * h / c[0] - 1) for c, t in zip(cl, T_L)]); ly = f([1 + g * (t[2] * h / c[1] - 1) for c, t in zip(cl, T_L)]); xc = f([c[2] for c in cl]); ycl = f([c[3] for c in cl])
    xt = f([t[3] * h + 0.5 * t[1] * h for t in T_L]); wleg = skin * sm(wl, 0.3, 0.9) * (1 - sm(zz, Z(4.30), Z(4.02)))
    nx = sgn * (xc + g * (xt - xc) + (np.abs(co[:, 0]) - xc) * lx); ny = ycl + (co[:, 1] - ycl) * ly
    co[:, 0] += (nx - co[:, 0]) * wleg; co[:, 1] += (ny - co[:, 1]) * wleg
for v, c in zip(me.vertices, co): v.co = c
me.update(); json.dump({"floor": float(co[:, 2].min()), "floor_before": floor0, "h": h}, open(os.path.splitext(a[1])[0] + "_canon.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
