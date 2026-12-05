"""Нижний контур лица (челюсть и подбородок) по силуэту кадра 0: край «челюсть → шея» на изображении (перепад яркости, гладкая
кривая) сравнивается с силуэтом модели из камеры кадра (скачок глубины); разница гасится сдвигом низа лица. Опорные точки
текстуры (Qc) не меняются: вершины получают пиксели изображения по своему новому месту.
python jaw_fit.py -- src.blend dst.blend [проходов=3]"""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; NIT = int(a[2]) if len(a) > 2 else 3; VI = int(a[3]) if len(a) > 3 else 0; XL, XR = (float(a[4]), float(a[5])) if len(a) > 5 else (-58.0, 58.0)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data
Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy")); LM = json.load(open(S + "ref/landmarks.json")); G = np.load(S + "nw/views_G.npy")
tb = lambda v: np.array([v[0], -v[2], v[1]]); sm = lambda x, a_, b_: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
D = LM["face%d.png" % VI]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]; pp = lm[qi]
wsel = np.ones(len(qi), bool)
if VI == 3:
    P478 = np.load(S + "reom/P478.npy"); left = P478[qi, 0] < P478[1, 0]; wl = np.abs(pp[left, 0] - lm[1, 0]).mean(); wr = np.abs(pp[~left, 0] - lm[1, 0]).mean(); wsel = left if wl > wr else ~left
A, *_ = np.linalg.lstsq(np.c_[Qc[wsel], np.ones(wsel.sum())], pp[wsel], rcond=None); X, Y, Z = tb(G[VI][0]), tb(G[VI][1]), tb(G[VI][2])
mm = 1e3 / float(np.linalg.norm(A[:3, 0]))                    # мм на пиксель изображения (по привязке камеры кадра)
img = np.asarray(Image.open(S + "ref/face%d.png" % VI + "").convert("RGB")).astype(float) / 255; lum = ndi.gaussian_filter(img @ [0.3, 0.59, 0.11], 1.2)
skin = np.load(S + "ref/seg%d_skin.npy" % VI + ""); f = skin.shape[0] // img.shape[0]; skin = skin[::f, ::f]; hair = np.load(S + "ref/seg%d_hair.npy" % VI + "")[::f, ::f]
u152, v152 = lm[152]; c0 = Qc.mean(0); M = np.array([[np.r_[X, 0] @ A[:, 0], np.r_[Y, 0] @ A[:, 0]], [np.r_[X, 0] @ A[:, 1], np.r_[Y, 0] @ A[:, 1]]]); r0 = np.r_[c0, 1] @ A
us = np.arange(u152 + XL / mm, u152 + XR / mm + 0.01, 1.0); vs = np.arange(v152 - 42 / mm, v152 + 22 / mm, 0.5)
# ---- изображение: кривая «челюсть → тень шеи» (динамическое программирование: сильный спад яркости вниз + гладкость)
gy = np.gradient(lum, axis=0); cost = np.zeros((len(vs), len(us)))
for j, u in enumerate(us):
    col = np.interp(vs, np.arange(lum.shape[0]), gy[:, int(round(u))]); cost[:, j] = col                 # отрицательное = спад яркости
    sk = np.interp(vs, np.arange(skin.shape[0]), skin[:, int(round(u))].astype(float)); cost[sk < 0.5, j] = 0.02       # вне кожи края нет
acc = cost.copy(); back = np.zeros(cost.shape, int); K = 3
for j in range(1, len(us)):
    for i in range(len(vs)):
        lo, hi = max(0, i - K), min(len(vs), i + K + 1); k = lo + int(np.argmin(acc[lo:hi, j - 1] + 0.004 * np.abs(np.arange(lo, hi) - i))); back[i, j] = k; acc[i, j] = cost[i, j] + acc[k, j - 1] + 0.004 * abs(k - i)
i = int(np.argmin(acc[:, -1])); path = np.zeros(len(us), int)
for j in range(len(us) - 1, -1, -1): path[j] = i; i = back[i, j]
v_img = ndi.gaussian_filter1d(vs[path], 2.0); strength = -cost[path, np.arange(len(us))]
valid_img = (strength > 0.004) & np.array([not hair[int(round(v)), int(round(u))] for u, v in zip(us, v_img)])
def silhouette():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
    co = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t.vertices[:] for t in ev.loop_triangles]); tm = np.array([t.material_index for t in ev.loop_triangles]); bvh = BVHTree.FromPolygons(co.tolist(), tri[tm >= 3].tolist())
    out = np.full(len(us), np.nan)
    for j, u in enumerate(us):
        prev = None
        for v in vs:
            ab = np.linalg.solve(M, np.array([u, v]) - r0); p = c0 + ab[0] * X + ab[1] * Y; h = bvh.ray_cast(Vector(p + Z * 0.6), Vector(-Z), 1.2)
            d = None if h[0] is None else float((np.array(h[0]) - c0) @ Z)
            if prev is not None and d is not None and prev - d > 0.004: out[j] = v; break                 # шаг глубины назад > 4 мм на 0,5 пикс. — край челюсти
            if d is not None: prev = d
    o.evaluated_get(dg).to_mesh_clear(); return out
co = np.array([v.co[:] for v in me.vertices]); uvp = np.c_[co, np.ones(len(co))] @ A; dep = (co - c0) @ Z
for it in range(NIT):
    v_mod = silhouette(); x_mm = (us - u152) * mm; ok = valid_img & ~np.isnan(v_mod) & (x_mm > XL + 8) & (x_mm < XR - 8); d = np.where(ok, (v_mod - v_img) * mm, 0.0)       # плюс — модель ниже изображения
    ok &= np.abs(d) < 12; d = np.where(ok, d, 0.0)                                   # грубые промахи поиска края не учитываются
    tab = lambda: "  " + "; ".join("%+d: %s" % (xm, ("%.1f" % d[np.argmin(np.abs(x_mm - xm))]) if ok[np.argmin(np.abs(x_mm - xm))] else "—") for xm in np.linspace(XL + 9, XR - 9, 11).round().astype(int))
    if it == 0:
        print("мм/пикс %.3f. Край челюсти: столбец (мм от подбородка) → модель ниже изображения на, мм" % mm)
        print(tab())
    print("проход %d: расхождение края челюсти — среднее |%.2f| мм, макс %.2f мм (по %d столбцам)" % (it, np.abs(d[ok]).mean(), np.abs(d[ok]).max(), ok.sum()))
    if it == NIT - 1: print(tab()); break
    # заполнить пропуски, сгладить, свести к нулю на краях
    dd = np.interp(np.arange(len(us)), np.nonzero(ok)[0], d[ok]); dd = ndi.gaussian_filter1d(dd, 4.0 / mm) * sm(np.minimum(x_mm - XL, XR - x_mm), 4, 14); vm_f = np.interp(np.arange(len(us)), np.nonzero(~np.isnan(v_mod))[0], v_mod[~np.isnan(v_mod)])
    du = np.interp(uvp[:, 0], us, dd, left=0, right=0); vsil = np.interp(uvp[:, 0], us, vm_f); t = (uvp[:, 1] - vsil) * mm                 # мм ниже (плюс) или выше (минус) края челюсти
    w = np.where(t < 0, sm(t, -30, -4), 1 - sm(t, 6, 40)) * sm(dep, -0.10, -0.06)                                                   # низ лица и подчелюстная область; затылок и губы не трогаются
    co = co + (0.7 * du * w * 1e-3)[:, None] * Y[None]; uvp = np.c_[co, np.ones(len(co))] @ A
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
bpy.ops.wm.save_as_mainfile(filepath=a[1])
