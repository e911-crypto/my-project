"""Замер: нижний контур лица (подбородок/челюсть) и ширина шеи модели против изображения, кадр 0. python chin_meas.py -- model.blend"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]
for md in o.modifiers:
    if md.type == 'MASK': md.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles]); bvh = BVHTree.FromPolygons(co.tolist(), tri[tm >= 3].tolist())
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); LM = json.load(open(S + "ref/landmarks.json")); G = np.load(S + "nw/views_G.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]])
vi = int(a[1]) if len(a) > 1 else 0
D = LM["face%d.png" % vi]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
A, *_ = np.linalg.lstsq(np.c_[Qc, np.ones(len(Qc))], pp, rcond=None); X, Y, Z = tb(G[vi][0]), tb(G[vi][1]), tb(G[vi][2])
mm = np.linalg.norm(Qc[qi.index(263)] - Qc[qi.index(33)]) / np.linalg.norm(lm[263] - lm[33]) * 1e3          # мм на пиксель изображения
img = np.asarray(Image.open(S + "ref/face%d.png" % vi).convert("RGB")).astype(float) / 255; lum = ndi.gaussian_filter(img @ [0.3, 0.59, 0.11], 1.0)
skin = np.load(S + "ref/seg%d_skin.npy" % vi); f = skin.shape[0] // img.shape[0]; skin = skin[::f, ::f]
c0 = Qc.mean(0)
def model_at(u, v):                                          # луч из камеры кадра через пиксель (u, v): точка и глубина
    # решаем положение на плоскости через c0 ⟂ Z: p = c0 + a*X + b*Y, проекция = (u, v)
    M = np.array([[np.r_[X, 0] @ A[:, 0], np.r_[Y, 0] @ A[:, 0]], [np.r_[X, 0] @ A[:, 1], np.r_[Y, 0] @ A[:, 1]]]); r0 = np.r_[c0, 1] @ A
    ab = np.linalg.solve(M, np.array([u, v]) - r0); p = c0 + ab[0] * X + ab[1] * Y
    h = bvh.ray_cast(Vector(p + Z * 0.6), Vector(-Z), 1.2)
    return (None, None) if h[0] is None else (np.array(h[0]), float((np.array(h[0]) - c0) @ Z))
u152, v152 = lm[152]; print("мм/пикс %.3f; подбородок (точка 152) на изображении: u=%.1f v=%.1f" % (mm, u152, v152))
print("столбец(мм от центра) | изобр.: край подбородка v | модель: край (скачок глубины) v | разница, мм (плюс — модель ниже)")
res = []
for dx in (-30, -20, -10, 0, 10, 20, 30):
    u = u152 + dx / mm; vs = np.arange(v152 - 25, v152 + 45, 0.25)
    # модель: первый скачок глубины назад > 8 мм при движении вниз от губ
    dep = [model_at(u, v)[1] for v in vs]; vm = None
    for k in range(1, len(vs)):
        if dep[k] is None or dep[k - 1] is None: continue
        if dep[k - 4 if k >= 4 else 0] is not None and dep[k - 4 if k >= 4 else 0] - dep[k] > 0.008: vm = vs[k]; break
    # изображение: самый сильный спад яркости (кожа подбородка → тень) в окне
    col = lum[np.clip(np.round(vs).astype(int), 0, lum.shape[0] - 1), int(round(u))]; g = np.gradient(ndi.gaussian_filter1d(col, 3)); vp = vs[int(np.argmin(g))]
    res.append((dx, vp, vm)); print("%+4d | %.1f | %s | %s" % (dx, vp, "%.1f" % vm if vm else "—", "%.1f" % ((vm - vp) * mm) if vm else "—"))
# шея: ширина кожи по строкам ниже подбородка — изображение и модель
print("строка (мм ниже точки 152) | ширина шеи на изображении, мм | на модели, мм")
for dz in (12, 18, 24, 30, 36):
    v = v152 + dz / mm; row = skin[int(round(v))]; cs = np.nonzero(row)[0]
    if len(cs) == 0: continue
    # сплошной участок кожи, содержащий центр
    uc = int(round(u152)); l = uc; r = uc
    while l > 0 and row[l - 1]: l -= 1
    while r < len(row) - 1 and row[r + 1]: r += 1
    us = np.arange(u152 - 110 / mm, u152 + 110 / mm, 0.5); hit = [model_at(u, v) for u in us]
    # модель: участок шеи = попадания, где глубина не дальше 70 мм от подбородка (плечи/спина дальше не считаются)
    d0 = model_at(u152, v)[1]; ok = np.array([h[1] is not None and d0 is not None and abs(h[1] - d0) < 0.07 for h in hit]); ic = len(us) // 2; l2 = ic; r2 = ic
    while l2 > 0 and ok[l2 - 1]: l2 -= 1
    while r2 < len(us) - 1 and ok[r2 + 1]: r2 += 1
    print("%d | %.1f (от %.0f до %.0f) | %.1f (от %.0f до %.0f)" % (dz, (r - l) * mm, (l - u152) * mm, (r - u152) * mm, (us[r2] - us[l2]) * mm, (us[l2] - u152) * mm, (us[r2] - u152) * mm))
