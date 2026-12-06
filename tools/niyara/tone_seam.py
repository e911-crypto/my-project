"""Шов шея–тело: текстура головы/шеи (с изображения) и текстура тела сводятся без видимой границы.
1) тело — общий множитель на половину разницы по стыку; 2) остаток снимается плавным градиентом с обеих сторон стыка (до TW м),
отдельно для каждой точки стыка (спереди и сзади тон разный): атрибут углов граней «tone» умножается на цвет в материалах кожи.
python tone_seam.py -- src.blend dst.blend"""
import bpy, sys, os, numpy as np
from scipy.spatial import cKDTree
a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; uv = me.uv_layers["UVMap"].data
TW = float(os.environ.get("TW", 0.08)); GPOW = float(os.environ.get("GPOW", 0.5))
def img_of(mi):
    for nd in me.materials[mi].node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and "albedo" in nd.image.name: return nd.image
def px(im): w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4), w, h
Pf, wf, hf = px(img_of(3)); Pt, wt, ht = px(img_of(4))
vf, vt = {}, {}
for p in me.polygons:
    if p.material_index not in (3, 4): continue
    for li in p.loop_indices: (vf if p.material_index == 3 else vt).setdefault(me.loops[li].vertex_index, []).append(tuple(uv[li].uv))
seam = np.array([v for v in vf if v in vt])
def samp(P, w, h, u, v, r=6):
    x, y = int(u * w) % w, int(v * h) % h; return P[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1, :3].reshape(-1, 3).mean(0)
cf = np.array([samp(Pf, wf, hf, *vf[v][0]) for v in seam]); ct = np.array([samp(Pt, wt, ht, *vt[v][0]) for v in seam])
g = (np.median(cf, 0) / np.maximum(np.median(ct, 0), 1e-3)) ** GPOW
print("стык шея–тело: вершин %d; цвет шеи %s, тела %s (медианы, sRGB 0–255 в линейной записи ×255); общий множитель тела ×%s" % (len(seam), (np.median(cf, 0) * 255).round(), (np.median(ct, 0) * 255).round(), g.round(3)))
for mi in (4, 5, 6):
    im = img_of(mi); P, w, h = px(im); P[..., :3] = np.clip(P[..., :3] * g, 0, 1); im.pixels.foreach_set(P.ravel()); im.pack()
ct = ct * g; co = np.array([v.co[:] for v in me.vertices]); sp = co[seam]; yc = float(sp[:, 1].mean())
ang = lambda P: np.arctan2(P[:, 0], -(P[:, 1] - yc)); o_ = np.argsort(ang(sp)); As = ang(sp)[o_]
def per(vals, A):                                            # периодическая интерполяция по углу вокруг шеи
    Ax = np.r_[As - 2 * np.pi, As, As + 2 * np.pi]; V_ = np.r_[vals[o_], vals[o_], vals[o_]]
    return np.stack([np.interp(A, Ax, V_[:, k]) for k in range(V_.shape[1])], 1) if V_.ndim == 2 else np.interp(A, Ax, V_)
kb_s = np.clip((sp[:, 1] - 0.06) / 0.05, 0, 1)[:, None]; T0 = np.sqrt(cf * ct) * (1 - kb_s) + ct * kb_s          # цель на стыке: спереди — встреча посередине, сзади (шея не с изображения) — тон тела
vf1 = {}
for p in me.polygons:
    if p.material_index == 3:
        for li in p.loop_indices: vf1.setdefault(me.loops[li].vertex_index, tuple(uv[li].uv))
eyes = np.unique([v for p in me.polygons if p.material_index <= 2 for v in p.vertices]); z_ch = co[eyes, 2].mean() - 0.125          # уровень подбородка
Mn = np.ones((len(co), 3)); Mb = np.ones((len(co), 3)); R_ = int(0.006 * wf)
for v, (u_, w_) in vf1.items():
    P_ = co[v:v + 1]; A_ = ang(P_); zs = float(per(sp[:, 2], A_)[0]); tg = per(T0, A_)[0]
    if P_[0, 2] > z_ch: continue
    cfv = samp(Pf, wf, hf, u_, w_, R_); full = tg / np.maximum(cfv, 1e-3)
    t_ = np.clip((P_[0, 2] - zs) / max(z_ch - zs, 0.02), 0, 1); wv = 1 - t_ * t_ * (3 - 2 * t_)          # спереди: от стыка (1) до подбородка (0)
    kbv = float(np.clip((P_[0, 1] - 0.03) / 0.05, 0, 1)); wv = wv * (1 - kbv) + kbv * (1 - float(np.clip((P_[0, 2] - z_ch + 0.02) / 0.02, 0, 1)))          # сзади — тон тела до уровня подбородка (выше — под волосами)
    Mn[v] = 1 + (np.clip(full, 0.6, 1.8) - 1) * wv
fb_s = T0 / np.maximum(ct, 1e-3); tr = cKDTree(sp); d, idx = tr.query(co, k=1); Fb = per(fb_s, ang(co)); t2 = np.clip(1 - d / TW, 0, 1); Mb = 1 + (Fb - 1) * (t2 * t2 * (3 - 2 * t2))[:, None]
# остальные стыки текстур кожи (туловище–ноги, туловище–руки, шея–руки): с обеих сторон плавно к среднему тону стыка
MM = {3: Mn.copy(), 4: Mb.copy(), 5: np.ones((len(co), 3)), 6: np.ones((len(co), 3))}
IMG = {mi: px(img_of(mi)) for mi in (3, 4, 5, 6)}
vm = {}
for p in me.polygons:
    if p.material_index in (3, 4, 5, 6):
        for li in p.loop_indices: vm.setdefault(p.material_index, {}).setdefault(me.loops[li].vertex_index, tuple(uv[li].uv))
for A_, B_ in ((4, 6), (4, 5), (3, 5)):
    sv = np.array([v for v in vm.get(A_, {}) if v in vm.get(B_, {})])
    if len(sv) < 3: continue
    PA, wA, hA = IMG[A_]; PB, wB, hB = IMG[B_]
    cA = np.array([samp(PA, wA, hA, *vm[A_][v], R_) for v in sv]); cB = np.array([samp(PB, wB, hB, *vm[B_][v], R_) for v in sv])
    if A_ == 3: cA = cA * Mn[sv]
    if A_ == 4 and B_ == 6: pass
    tg2 = np.sqrt(cA * cB); fA = tg2 / np.maximum(cA, 1e-3); fB = tg2 / np.maximum(cB, 1e-3); tr2 = cKDTree(co[sv]); k_ = min(4, len(sv))
    nb2 = tr2.query(co[sv], k=k_)[1]; fA = fA[nb2].mean(1); fB = fB[nb2].mean(1)
    d2, i2 = tr2.query(co, k=k_); d2 = d2.reshape(len(co), -1); i2 = i2.reshape(len(co), -1); wk2 = np.exp(-(d2 / 0.02) ** 2) + 1e-9
    FA = (fA[i2] * wk2[..., None]).sum(1) / wk2.sum(1)[:, None]; FB = (fB[i2] * wk2[..., None]).sum(1) / wk2.sum(1)[:, None]; tt2 = np.clip(1 - d2[:, 0] / TW, 0, 1); ww2 = (tt2 * tt2 * (3 - 2 * tt2))[:, None]
    MM[A_] *= 1 + (FA - 1) * ww2; MM[B_] *= 1 + (FB - 1) * ww2
    print("стык %d–%d: вершин %d; разница тона по стыку %s (медиана, B/A); множители A %s…%s, B %s…%s" % (A_, B_, len(sv), np.median(cB / np.maximum(cA, 1e-3), 0).round(3), fA.min(0).round(2), fA.max(0).round(2), fB.min(0).round(2), fB.max(0).round(2)))
Mn = MM[3]; Mb = MM[4]
at = me.color_attributes.get("tone") or me.color_attributes.new("tone", 'FLOAT_COLOR', 'CORNER')
for p in me.polygons:
    M_ = MM.get(p.material_index)
    for li in p.loop_indices:
        v = me.loops[li].vertex_index; c_ = M_[v] if M_ is not None else np.ones(3); at.data[li].color = (float(c_[0]), float(c_[1]), float(c_[2]), 1.0)
m_ = np.abs(Mn - 1).max(1) > 0.005; print("шея: выравнивание на %d вершинах, множитель %s…%s; тело у стыка ×%s…%s" % (int(m_.sum()), Mn[m_].min(0).round(2), Mn[m_].max(0).round(2), Fb.min(0).round(2), Fb.max(0).round(2)))
for mi in (3, 4, 5, 6):                                       # множитель «tone» сразу после текстуры кожи (на все её выходы)
    nt = me.materials[mi].node_tree
    if any(nd.type == 'ATTRIBUTE' and nd.attribute_name == "tone" for nd in nt.nodes): continue
    tx = [nd for nd in nt.nodes if nd.type == 'TEX_IMAGE' and nd.image and "albedo" in nd.image.name][0]
    outs = [l.to_socket for l in tx.outputs["Color"].links]; at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = "tone"; mt = nt.nodes.new("ShaderNodeMixRGB"); mt.blend_type = 'MULTIPLY'; mt.inputs[0].default_value = 1.0
    nt.links.new(tx.outputs["Color"], mt.inputs[1]); nt.links.new(at_.outputs["Color"], mt.inputs[2])
    for s_ in outs: nt.links.new(mt.outputs[0], s_)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
