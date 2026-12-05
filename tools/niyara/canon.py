"""Пропорции тела по схеме «7,5 голов» (присланная заказчиком): уровни груди, паха, колен, лодыжек и стоп от макушки в высотах
головы; ширина плеч, талии и бёдер в высотах головы. Голова не меняется; тело ниже основания шеи перестраивается по высоте и ширине.
python canon.py -- src.blend dst.blend   (переменные: SHW, WAW, HIW — ширины в головах; по умолчанию 1.97, 1.31, 1.95)"""
import bpy, sys, os, json, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; SHW = float(os.environ.get("SHW", 1.97)); WAW = float(os.environ.get("WAW", 1.31)); HIW = float(os.environ.get("HIW", 1.95))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); W = RL.weights()
sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
mat = np.zeros(n, int) - 1
for p in me.polygons:
    for v in p.vertices: mat[v] = max(mat[v], p.material_index)
tot = np.zeros(n); wa = np.zeros(n)
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    tot[idx] += w
    if any(k in nm for k in ("upper_arm", "forearm", "hand", "palm", "f_", "thumb")): wa[idx] += w
wa /= np.maximum(tot, 1e-9); skin = mat >= 3
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); chin = float(Qc[np.abs(Qc[:, 0]) < 0.012][:, 2].min()) - 0.004; top = float(co[mat == 3][:, 2].max()); h = top - chin
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def half_width(bv, z, y0):
    best = 0.0
    for dy in np.arange(-0.07, 0.071, 0.01):
        h_ = bv.ray_cast(Vector((0.0005, y0 + dy, z)), Vector((1, 0, 0)), 0.6)
        if h_[0] is not None and h_[1].x > 0.2: best = max(best, h_[0].x)          # только выход луча из тела наружу (вход в руку не считается)
    return best
def levels(co):
    for v_, c_ in zip(me.vertices, co): v_.co = c_
    me.update(); dg_ = bpy.context.evaluated_depsgraph_get(); dg_.update(); ev_ = o.evaluated_get(dg_).to_mesh(); ev_.calc_loop_triangles()
    bv = BVHTree.FromPolygons([v_.co[:] for v_ in ev_.vertices], [t_.vertices[:] for t_ in ev_.loop_triangles if t_.material_index >= 3]); o.evaluated_get(dg_).to_mesh_clear()
    J = RL.joints(co); fl = co[:, 2].min(); mid = skin & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] < J["spine_tail"][2]) & (co[:, 2] > J["thigh.L_tail"][2]); cr = co[mid][:, 2].min(); nb = J["spine.003_tail"][2]
    tor = (mat == 4) & (wa < 0.2) & (co[:, 2] > cr + 0.22) & (co[:, 2] < nb - 0.04); bust = co[tor][np.argmin(co[tor][:, 1]), 2]
    y0 = float(J["spine_tail"][1]); zs = np.arange(cr + 0.01, cr + 0.15, 0.005); ws = np.array([2 * half_width(bv, z, y0) for z in zs]); ih = int(np.argmax(ws))
    zw = np.arange(zs[ih] + 0.07, bust - 0.08, 0.005); ww = np.array([2 * half_width(bv, z, y0) for z in zw]); iw = int(np.argmin(ww))
    shz = J["upper_arm.L_head"][2]; sh = 2 * half_width(bv, shz - 0.02, y0)
    return dict(J=J, fl=fl, cr=cr, nb=nb, bust=bust, knee=J["thigh.L_tail"][2], ank=J["shin.L_tail"][2], hipz=zs[ih], hipw=ws[ih], waz=zw[iw], waw=ww[iw], shz=shz, shw=sh)
def show(L, tag):
    f = lambda z: (top - z) / h
    print("%s: голова %.1f см; рост %.2f голов; грудь %.2f, талия %.2f, пах %.2f, колено %.2f, лодыжка %.2f, пол %.2f (от макушки, в головах); ширина в головах: плечи %.2f, талия %.2f, бёдра %.2f" % (tag, h * 100, f(L["fl"]), f(L["bust"]), f(L["waz"]), f(L["cr"]), f(L["knee"]), f(L["ank"]), f(L["fl"]), L["shw"] / h, L["waw"] / h, L["hipw"] / h))
L = levels(co); show(L, "БЫЛО"); print("СХЕМА: рост 7.50 голов; грудь 2.00, талия ~2.9, пах 4.00, колено 5.50, лодыжка 7.05, пол 7.50; ширина: плечи %.2f, талия %.2f, бёдра %.2f" % (SHW, WAW, HIW))
if len(a) > 1:
    # 1) уровни по высоте: кусочно-линейная перестройка ниже основания шеи
    src = np.array([L["fl"], L["ank"], L["knee"], L["cr"], L["bust"], L["nb"]]); dst = np.array([top - 7.5 * h, top - 7.05 * h, top - 5.5 * h, top - 4.0 * h, top - 2.0 * h, L["nb"]])
    z = co[:, 2]; z2 = np.where(z < L["nb"], np.interp(z, src, dst, left=None), z); z2 = np.where(z < src[0], dst[0] + (z - src[0]), z2); co[:, 2] = z2
    # 2) ширина: плечи, талия, бёдра (тело — масштаб по x от средней линии, руки — сдвигаются вместе с плечом); глубина меняется вполовину
    for it in range(3):
        L2 = levels(co); ks, kw, kh = SHW * h / L2["shw"], WAW * h / L2["waw"], HIW * h / L2["hipw"]
        zc = np.array([L2["ank"], L2["knee"], L2["hipz"], L2["waz"], L2["shz"] - 0.03, L2["nb"] + 0.03]); sc = np.array([1.0, 1 + 0.35 * (kh - 1), kh, kw, ks, 1.0]); s = np.interp(co[:, 2], zc, sc)
        from scipy import ndimage as ndi
        xsh = abs(L2["J"]["upper_arm.L_head"][0]); y0 = float(L2["J"]["spine_tail"][1]); sgn = np.sign(co[:, 0]); body_w = (1 - wa) * skin
        xb = co[:, 0] * s; xa = co[:, 0] + sgn * (ks - 1) * xsh; co[:, 0] = np.where(skin, xb * (1 - wa) + xa * wa, co[:, 0]); co[:, 1] = np.where(skin, y0 + (co[:, 1] - y0) * (1 + 0.15 * (s - 1) * (1 - wa)), co[:, 1])
    L3 = levels(co); show(L3, "СТАЛО")
    for v, c in zip(me.vertices, co): v.co = c
    me.update(); json.dump({"floor": float(L3["fl"]), "floor_before": float(L["fl"]), "h": h}, open(os.path.splitext(a[1])[0] + "_canon.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=a[1])
