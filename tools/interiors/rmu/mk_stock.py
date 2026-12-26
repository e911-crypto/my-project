"""Коробки фильтров, бочки и канистры склада (предметы игры) → bld/stock.glb: box_<i> (по порядку cats.json), drum_<k>, can_<k>; начало координат — середина предмета."""
import json, sys, math, os, numpy as np, cv2
S = '/tmp/claude-0/s/718508550657/scratchpad/m48/rmu'; D = S + '/rmu48/room/signs_stock'; import bpy
from rlib import *
import rm_mats, rm_lib as L, rm_tools as T
sg = {k: tuple(v) for k, v in json.load(open(D + '/signs.json')).items()}; A0 = cv2.imread(D + '/signs.png'); H0, W0 = A0.shape[:2]; cats = json.load(open(D + '/cats.json')); n = len(cats); cut = lambda k: A0[int(sg[k][1] * H0):int(sg[k][3] * H0), int(sg[k][0] * W0):int(sg[k][2] * W0)]
CW, CH, NX = 584, 692, 7; NY = math.ceil((n + 8) / NX); at_ = np.zeros((NY * CH, 4096, 3), 'u1'); rs = np.random.RandomState(4)
def carton(w, h, seed, flute=True):
    r = np.random.RandomState(seed); b = np.array([116, 158, 189], 'f4'); a = np.ones((h, w, 3), 'f4') * b; f = cv2.GaussianBlur(r.randn(h, w).astype('f4'), (0, 0), 1.2) * 7 + cv2.resize(cv2.GaussianBlur(r.randn(h // 8, w // 8).astype('f4'), (0, 0), 2), (w, h)) * 14; f += (cv2.GaussianBlur(r.randn(h, w).astype('f4'), (0, 0), sigmaX=9, sigmaY=0.6)) * 9
    if flute: f += np.sin(np.arange(w) / 9.2)[None] * 1.4
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)); a += f[..., None]; a *= (0.90 + 0.10 * np.clip(e / 26.0, 0, 1))[..., None]; a += (e < 4)[..., None] * 10; return np.clip(a, 0, 255)
def u8(f):                            # рисование OpenCV по 8 битам
    def g(a, *k, **q): b = np.ascontiguousarray(np.clip(a, 0, 255).astype('u1')); f(b, *k, **q); d = b != np.clip(a, 0, 255).astype('u1'); a[d] = b[d]
    return g
_pt, _al, _ln, _el = (u8(f) for f in (cv2.putText, cv2.arrowedLine, cv2.line, cv2.ellipse))
def text(a, s, x, y, sc, col=(110, 48, 32), th=5): _pt(a, s, (x, y), cv2.FONT_HERSHEY_DUPLEX, sc, col, th, cv2.LINE_AA)
def cell(i, img): r, c = divmod(i, NX); at_[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW] = np.clip(img, 0, 255).astype('u1'); return ((c * CW + 1.5) / 4096, (r * CH + 1.5) / (NY * CH), ((c + 1) * CW - 1.5) / 4096, ((r + 1) * CH - 1.5) / (NY * CH))
UV = {}
for i in range(n):
    a = carton(CW, CH, i); l = cut("bx%d" % i); k = 0.16 / 0.22 * CW / l.shape[1]; l = cv2.resize(l, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); x0 = (CW - l.shape[1]) // 2 + rs.randint(-26, 26); y0 = 210 + rs.randint(-14, 14); a[y0 + 3:y0 + l.shape[0] + 5, x0 + 3:x0 + l.shape[1] + 4] *= 0.86; a[y0:y0 + l.shape[0], x0:x0 + l.shape[1]] = l; text(a, "KOMATSU", 118, 120, 2.35); a[590:604, 60:-60] = a[590:604, 60:-60] * 0.35 + np.array([110, 48, 32]) * 0.65; UV["bx%d" % i] = cell(i, a)
a = carton(CW, CH, 91); text(a, "KOMATSU", 118, 150, 2.35); text(a, "GENUINE PARTS", 120, 205, 1.45, th=3)
for j, x in enumerate((170, 300)): _al(a, (x, 520), (x, 400), (90, 90, 96), 10, cv2.LINE_AA, tipLength=0.35)
_ln(a, (140, 545), (330, 545), (90, 90, 96), 8); _ln(a, (430, 420), (430, 500), (90, 90, 96), 6); _el(a, (430, 420), (42, 40), 0, 180, 360, (90, 90, 96), 8, cv2.LINE_AA); UV["side"] = cell(n, a)
a = carton(CW, CH, 92, False); a[:, CW // 2 - 3:CW // 2 + 3] *= 0.55; a[:, CW // 2 - 62:CW // 2 + 62] = a[:, CW // 2 - 62:CW // 2 + 62] * 0.72 + np.array([150, 186, 206]) * 0.34; UV["top"] = cell(n + 1, a); UV["bot"] = cell(n + 2, carton(CW, CH, 93))
for j, k in enumerate(("l_oil", "l_hy", "l_tr", "l_af", "l_gr")): c = np.ones((CH, CW, 3), 'f4') * 235; l = cut(k); q = CW / l.shape[1]; l = cv2.resize(l, (CW, int(l.shape[0] * q)), interpolation=cv2.INTER_AREA); c[:l.shape[0]] = l; u = cell(n + 3 + j, c); UV[k] = (u[0], u[1], u[2], u[1] + (l.shape[0] - 3) / (NY * CH)); sg[k] = (*UV[k], sg[k][4], sg[k][5])
os.makedirs(S + '/rmu48/bld/tex', exist_ok=True); tex = S + '/rmu48/bld/tex/stock.jpg'; cv2.imwrite(tex, at_, [cv2.IMWRITE_JPEG_QUALITY, 91]); print("атлас", at_.shape)
rm_mats.MATS["stock"] = rm_mats.M((1, 1, 1), 0.8, uv=1, d="x"); L.SG = sg; L.SM = "stock"
OILC = (("15W40", (0.80, 0.55, 0.07)), ("TO4 10W", (0.07, 0.20, 0.50)), ("TO4 30", (0.05, 0.30, 0.55)), ("SNF", (0.08, 0.42, 0.17)), ("Смазка EP", (0.52, 0.07, 0.06))); KEY = ("l_oil", "l_hy", "l_tr", "l_af", "l_gr")
for i, (_, c) in enumerate(OILC): rm_mats.MATS["oil_%d" % i] = rm_mats.M(c, 0.42, m=0.25)
obs = []
def grab(name, f, dy):
    R = Room(); R.item(name); f(R); R.done(); c = R.items[0]; P = np.array(c["P"], 'f8'); P[:, 1] += dy; obs.append((name, P, np.array(c["N"]), np.array(c["UV"]), np.array(c["F"]).astype(int), np.array(c["M"]).astype(int), list(R.mats)))
def boxf(i):
    def f(R):
        x, y, z = 0.109, 0.129, 0.109; q = lambda k, a, b, c, d: R.quad("stock", a, b, c, d, ((UV[k][0], UV[k][3]), (UV[k][2], UV[k][3]), (UV[k][2], UV[k][1]), (UV[k][0], UV[k][1])))
        q("bx%d" % i, (x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)); q("side", (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)); q("side", (x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)); q("side", (-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)); q("top", (-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)); q("bot", (-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z))
    return f
for i in range(n): grab("box_%d" % i, boxf(i), 0.0)
for i in range(5):
    grab("drum_%d" % i, lambda R: T.drum(R, "oil_%d" % i, KEY[i], math.pi), -0.44)
    def can(R):
        with at(R, (0, 0, 0), math.pi): T.canister(R, "oil_%d" % i, 1.0); u = L.SG[KEY[i]]; R.quad("stock", (-0.085, 0.12, 0.1190), (0.085, 0.12, 0.1190), (0.085, 0.23, 0.1190), (-0.085, 0.23, 0.1190), ((u[0], u[3]), (u[2], u[3]), (u[2], u[1]), (u[0], u[1])))
    from rm_lib import at
    grab("can_%d" % i, can, -0.19)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; img = bpy.data.images.load(tex); mats = {}; B = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
def mat(k):
    if k in mats: return mats[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; M = rm_mats.MATS[k]; p.inputs["Roughness"].default_value = M.get("r", 0.6); p.inputs["Metallic"].default_value = M.get("m", 0.0); p.inputs["Base Color"].default_value = (*[float(q) if k.startswith("oil_") else float(q) ** 2.2 for q in M["c"]], 1)
    if k == "stock": t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = img; m.node_tree.links.new(t.outputs[0], p.inputs["Base Color"])
    mats[k] = m; return m
for name, P, N, U, Fc, M, names in obs:
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", B(P).astype('f4').ravel()); me.loops.add(len(Fc) * 3); me.loops.foreach_set("vertex_index", Fc.astype('i4').ravel()); me.polygons.add(len(Fc)); me.polygons.foreach_set("loop_start", np.arange(0, len(Fc) * 3, 3, dtype='i4')); us = sorted(set(M.tolist())); [me.materials.append(mat(names[i])) for i in us]; me.polygons.foreach_set("material_index", np.searchsorted(us, M).astype('i4')); l = me.uv_layers.new(name="u"); uv = U[Fc.ravel()].copy(); uv[:, 1] = 1 - uv[:, 1]; l.data.foreach_set("uv", uv.astype('f4').ravel()); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(Fc), bool)); me.normals_split_custom_set_from_vertices(B(N).astype('f4').tolist()); sc.collection.objects.link(bpy.data.objects.new(name, me)); print(name, len(Fc), P.min(0).round(3), P.max(0).round(3)) if name.endswith(("_0",)) else None
bpy.ops.export_scene.gltf(filepath=S + "/rmu48/bld/stock.glb", export_format="GLB", export_image_format="JPEG", export_jpeg_quality=91, export_yup=True, export_apply=False); json.dump({"cats": cats, "oils": [o[0] for o in OILC]}, open(S + "/rmu48/bld/stock.json", "w"), ensure_ascii=False); print("ок", os.path.getsize(S + "/rmu48/bld/stock.glb"))
