"""Ухо по кадру в повороте: контур ушной раковины модели (в камере кадра 3) сравнивается с краем кожи на изображении (точная маска),
затем ухо подгоняется преобразованием подобия в плоскости кадра (сдвиг, поворот, масштаб; глубина не меняется), плавно по весам костей уха.
python ear_fit.py -- src.blend dst.blend [проходов=3]   (проходов=0 — только замер)"""
import bpy, sys, os, json, numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from PIL import Image, ImageDraw
from mathutils.kdtree import KDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; NIT = int(a[2]) if len(a) > 2 else 3
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); P478 = np.load(S + "reom/P478.npy"); LM = json.load(open(S + "ref/landmarks.json")); GV = np.load(S + "nw/views_G.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]]); D = LM["face3.png"]; F = 4; lm = np.array(D["lm"])[:, :2] * [D["w"] * F, D["h"] * F]; pp = lm[qi]
left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); w = (left if wl > wr else ~left).astype(float)
Xg, Yg = tb(GV[3][0]), tb(GV[3][1]); rp_ = np.c_[Qc @ Xg, -(Qc @ Yg)]; Mg, *_ = np.linalg.lstsq(np.c_[rp_, np.ones(len(rp_))] * w[:, None], pp * w[:, None], rcond=None)
A = np.vstack([np.c_[Xg, -Yg] @ Mg[:2], Mg[2]]); proj = lambda P: np.c_[P, np.ones(len(P))] @ A; mm = 1e3 / np.linalg.norm(A[:3, 0])           # мм на пиксель (×4)
ew = np.zeros(n)
for nm_, (i_, w_) in RL.weights().items():
    if nm_.startswith("DEF-ear"): ew[i_] += w_
side = -1.0 if Qc[w > 0, 0].mean() < 0 else 1.0; ew = ew * (co[:, 0] * side > 0)             # ухо ближней стороны
sk = np.load(S + "ref/seg3_skin.npy"); lab, nl = ndi.label(sk); nose = lm[1].astype(int); sk = lab == lab[nose[1], nose[0]]; H_, W_ = sk.shape
sdf = (ndi.distance_transform_edt(~sk) - ndi.distance_transform_edt(sk)).astype(np.float32)           # плюс — вне кожи изображения
kd = KDTree(n)
for i, c in enumerate(co): kd.insert(c, i)
kd.balance()
def rim():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles(); E = np.array([v.co[:] for v in ev.vertices]); T = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles])
    o.evaluated_get(dg).to_mesh_clear(); uv = proj(E); we = np.array([ew[kd.find(c)[1]] for c in E])
    ms = Image.new("L", (W_, H_), 0); de = ImageDraw.Draw(ms); mE = Image.new("L", (W_, H_), 0); dE = ImageDraw.Draw(mE)
    for t in T[tm >= 3]:
        poly = [tuple(uv[i]) for i in t]; de.polygon(poly, fill=255)
        if we[t].min() > 0.3: dE.polygon(poly, fill=255)
    Em = np.asarray(mE) > 0; ys, xs = np.nonzero(Em); y0, y1 = ys.min(), ys.max()          # задний край раковины: самая левая точка уха в каждой строке (без верхних и нижних 6 %)
    pts = [(xs[ys == y].min(), y) for y in range(y0, y1 + 1) if y0 + 0.06 * (y1 - y0) < y < y1 - 0.06 * (y1 - y0) and (ys == y).any()]
    return np.array(pts, float), Em
def stats(pts, tag):
    d = ndi.map_coordinates(sdf, [pts[:, 1], pts[:, 0]], order=1) * mm; c = pts.mean(0); top = pts[:, 1] < c[1] - 0.25 * np.ptp(pts[:, 1]); bot = pts[:, 1] > c[1] + 0.25 * np.ptp(pts[:, 1])
    print("%s: контур уха, модель − изображение (плюс — ухо модели выступает за ухо изображения), мм: среднее %+.2f, |%.2f|, p95 %.1f, макс %.1f; верх %+.1f, середина (задний край) %+.1f, мочка %+.1f; точек %d" % (
        tag, d.mean(), np.abs(d).mean(), np.percentile(np.abs(d), 95), np.abs(d).max(), d[top].mean(), d[~top & ~bot].mean(), d[bot].mean(), len(d))); return d
def debug(path):
    pts, Em = rim(); im = Image.open(S + "ref/face3.png").convert("RGB"); im = im.resize((im.width * F, im.height * F), Image.LANCZOS); arr = np.asarray(im).copy()
    eb = Em & ~ndi.binary_erosion(Em); arr[eb] = (255, 0, 0); se = sk & ~ndi.binary_erosion(sk); arr[se] = (0, 255, 255)
    for x, y in pts.astype(int): arr[y, x] = (255, 255, 0)
    c = pts.mean(0).astype(int); x0, y0 = max(0, c[0] - 150), max(0, c[1] - 170); Image.fromarray(arr[y0:y0 + 340, x0:x0 + 300]).resize((900, 1020), Image.NEAREST).save(path)
if os.environ.get("DEBUG"): debug(os.environ["DEBUG"])
pts, Em = rim(); stats(pts, "до подгонки")
ev_ear = co[ew > 0.3]; cen3 = ev_ear.mean(0); cuv = proj(cen3[None])[0]; Xn = A[:3, 0] / np.linalg.norm(A[:3, 0]) ** 2; Yn = A[:3, 1] / np.linalg.norm(A[:3, 1]) ** 2         # сдвиг модели на 1 пиксель по u, v
for it in range(NIT):
    def T2(p, q): s_, th, tx, ty = q; c_, s2 = np.cos(th), np.sin(th); d = p - cuv; return cuv + np.c_[(c_ * d[:, 0] - s2 * d[:, 1]) * s_ + tx, (s2 * d[:, 0] + c_ * d[:, 1]) * s_ + ty]
    def fun(q): t = T2(pts, q); return np.r_[ndi.map_coordinates(sdf, [np.clip(t[:, 1], 0, H_ - 1), np.clip(t[:, 0], 0, W_ - 1)], order=1), (q[0] - 1) * 40, q[1] * 60]
    r = least_squares(fun, [1.0, 0.0, 0.0, 0.0], x_scale=[0.02, 0.02, 2, 2], loss='soft_l1', f_scale=6.0); q = r.x
    print("   проход %d: масштаб ×%.3f, поворот %+.1f°, сдвиг %+.1f, %+.1f мм (вправо, вниз)" % (it, q[0], np.degrees(q[1]), q[2] * mm, q[3] * mm))
    uv = proj(co); t = T2(uv, q); duv = t - uv; wv = np.clip(ew / 0.6, 0, 1); wv = wv * wv * (3 - 2 * wv); co = co + wv[:, None] * (duv[:, :1] * Xn[None] + duv[:, 1:] * Yn[None])
    for v, c in zip(me.vertices, co): v.co = c
    me.update(); pts, Em = rim(); stats(pts, "   после прохода %d" % it)
if NIT > 0:
    bpy.ops.wm.save_as_mainfile(filepath=a[1]); print("сохранено")
    if os.environ.get("DEBUG"): debug(os.environ["DEBUG"] + ".after.png")
