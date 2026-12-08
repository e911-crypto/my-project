"""Запекание текстуры кожи головы (UVMap материала ny_face) со снимков ref11 по их позам (подготовка — mv_prep.py).
Вес снимка в точке = (обращённость к камере снимка)^PW × маска кожи × видимость (по карте глубины) × (не ухо).
Пишет reom/mv_head.png (цвет) и reom/mv_head_cov.png (покрытие). python mv_bake.py -- model.blend   env: RES, PW, EPS, SPP"""
import bpy, bmesh, sys, os, json, numpy as np
from PIL import Image
from scipy.spatial import cKDTree, ConvexHull
from scipy import ndimage as ndi
from matplotlib.path import Path as _Path
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
M = json.load(open(S + "reom/mv/meta.json")); HC = np.array(M["HC"]); DCAM = M["DCAM"]; DS = M["DS"]
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); sc = bpy.context.scene; bo = bpy.data.objects["body_hunter"]
# копия только с гранями ny_face
me2 = bo.data.copy(); ob = bpy.data.objects.new("mv_head", me2); sc.collection.objects.link(ob)
fi = [i for i, m in enumerate(me2.materials) if m and m.name.split(".")[0] == "ny_face"][0]
bm = bmesh.new(); bm.from_mesh(me2); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != fi], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(me2); bm.free()
md = ob.modifiers.new("sub", "SUBSURF"); md.levels = md.render_levels = bo.modifiers["sub"].render_levels; md.uv_smooth = bo.modifiers["sub"].uv_smooth
# уши: вес 0 у ушей (форма ушей на фото и модели различается — без проекции)
PW_, PH_ = Image.open(S + "nw/photo.jpg").size; A_ = np.array(json.load(open(S + "reom/cam_photo.json"))["A"]); a1, a2 = A_[:3, 0], A_[:3, 1]
s = 0.5 * (np.linalg.norm(a1) + np.linalg.norm(a2)); rgt = a1 / np.linalg.norm(a1); dn = a2 - rgt * (a2 @ rgt); dn /= np.linalg.norm(dn); fwd = np.cross(-dn, rgt); fwd /= np.linalg.norm(fwd)
Xc = np.array(json.load(open(S + "reom/cam_fixed.json"))["Xc"]); Vb = np.array([v.co[:] for v in bo.data.vertices])
def ear_points(V):
    uV = PW_ / 2 + ((V - Xc) @ rgt) * s; vV = PH_ / 2 + ((V - Xc) @ dn) * s; fV = -((V - Xc) @ fwd) * s; out = []
    for side_, sg in (("L", 1), ("R", -1)):
        Zm = np.load(S + "reom/ear_mask_%s.npz" % side_); fs, vs, rim, bgD = Zm["fs"], Zm["vs"], Zm["ear"], Zm["bg"]
        ry, rx = np.where(rim); pts = np.c_[rx, ry].astype(float); hull = ConvexHull(pts); gy, gx = np.mgrid[0:rim.shape[0], 0:rim.shape[1]]
        foot = _Path(pts[hull.vertices]).contains_points(np.c_[gx.ravel(), gy.ravel()]).reshape(rim.shape) | rim
        fi_ = np.clip(np.interp(fV, fs, np.arange(len(fs))), 0, len(fs) - 1); vi = np.clip(np.interp(vV, vs, np.arange(len(vs))), 0, len(vs) - 1)
        ing = (fV >= fs[0]) & (fV <= fs[-1]) & (vV >= vs[0]) & (vV <= vs[-1]); ft = ndi.map_coordinates(foot.astype(float), [vi, fi_], order=0); bgv = ndi.map_coordinates(bgD, [vi, fi_], order=1)
        ev = ing & (ft > 0.5) & (sg * (uV - PW_ / 2) - bgv > -8) & (sg * (uV - PW_ / 2) > 0); out.append(V[ev])
    return np.concatenate(out)
kde = cKDTree(ear_points(Vb)); V2 = np.array([v.co[:] for v in me2.vertices]); de, _ = kde.query(V2)
ew = np.clip((de - E("EAR0", 0.004)) / E("EARW", 0.006), 0, 1); at = me2.attributes.new("mv_ear", "FLOAT", "POINT"); at.data.foreach_set("value", ew.astype(np.float32))
# материал запекания
mat = bpy.data.materials.new("mvbake"); mat.use_nodes = True; nt = mat.node_tree; N_ = nt.nodes; L_ = nt.links; N_.clear()
def nd(t, **kw):
    n = N_.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def mth(op, x, y=0.0):
    n = nd("ShaderNodeMath", operation=op)
    for i, z in enumerate((x, y)):
        if isinstance(z, (int, float)): n.inputs[i].default_value = z
        else: L_.new(z, n.inputs[i])
    return n.outputs[0]
def dot(vs, c):
    n = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L_.new(vs, n.inputs[0]); n.inputs[1].default_value = list(c); return n.outputs["Value"]
geo = nd("ShaderNodeNewGeometry"); sb = nd("ShaderNodeVectorMath", operation="SUBTRACT"); L_.new(geo.outputs["Position"], sb.inputs[0]); sb.inputs[1].default_value = HC.tolist(); Pc = sb.outputs["Vector"]
ear = nd("ShaderNodeAttribute", attribute_name="mv_ear").outputs["Fac"]
sumC = None; sumW = None; PWR = E("PW", 6); EPS = E("EPS", 0.004)
for nm, R in M["refs"].items():
    pz = R["pose"]; r2, u2, f2 = np.array(R["r2"]), np.array(R["u2"]), np.array(R["f2"]); c, s_ = np.cos(pz["phi"]), np.sin(pz["phi"]); k = pz["k"]
    d = dot(Pc, f2); fac = mth("DIVIDE", DCAM, mth("ADD", d, DCAM))
    X = mth("ADD", mth("MULTIPLY", dot(Pc, r2), fac), float(HC @ r2)); Y = mth("MULTIPLY", mth("ADD", mth("MULTIPLY", dot(Pc, u2), fac), float(HC @ u2)), -1.0)
    u = mth("ADD", mth("MULTIPLY", mth("SUBTRACT", mth("MULTIPLY", X, c), mth("MULTIPLY", Y, s_)), k), pz["tx"])
    v = mth("ADD", mth("MULTIPLY", mth("ADD", mth("MULTIPLY", X, s_), mth("MULTIPLY", Y, c)), k), pz["ty"])
    U = mth("DIVIDE", u, float(R["w2"])); Vv = mth("SUBTRACT", 1.0, mth("DIVIDE", v, float(R["h2"])))
    cx = nd("ShaderNodeCombineXYZ"); L_.new(U, cx.inputs[0]); L_.new(Vv, cx.inputs[1])
    im = bpy.data.images.load(S + "reom/mv/%s.png" % nm); im.alpha_mode = "STRAIGHT"
    tx = nd("ShaderNodeTexImage", image=im, interpolation="Linear", extension="CLIP"); L_.new(cx.outputs[0], tx.inputs[0])
    Dm = np.load(S + "reom/mv/%s_d.npy" % nm); h2, w2 = Dm.shape; di = bpy.data.images.new(nm + "_d", w2, h2, float_buffer=True, is_data=True)
    px = np.zeros((h2, w2, 4), np.float32); px[..., 0] = Dm[::-1]; px[..., 3] = 1; di.pixels.foreach_set(px.ravel()); di.colorspace_settings.name = "Non-Color"
    td = nd("ShaderNodeTexImage", image=di, interpolation="Closest", extension="EXTEND"); L_.new(cx.outputs[0], td.inputs[0])
    vis = mth("LESS_THAN", mth("SUBTRACT", d, td.outputs["Color"]), EPS)
    dn_ = nd("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L_.new(geo.outputs["Normal"], dn_.inputs[0]); dn_.inputs[1].default_value = (-f2).tolist()
    fc = mth("POWER", mth("MAXIMUM", dn_.outputs["Value"], 0.0), PWR)
    w = mth("MULTIPLY", mth("MULTIPLY", mth("MULTIPLY", fc, tx.outputs["Alpha"]), vis), ear)
    sc_ = nd("ShaderNodeVectorMath", operation="SCALE"); L_.new(tx.outputs["Color"], sc_.inputs[0]); L_.new(w, sc_.inputs["Scale"])
    if sumC is None: sumC, sumW = sc_.outputs["Vector"], w
    else:
        ad = nd("ShaderNodeVectorMath", operation="ADD"); L_.new(sumC, ad.inputs[0]); L_.new(sc_.outputs["Vector"], ad.inputs[1]); sumC = ad.outputs["Vector"]; sumW = mth("ADD", sumW, w)
dv = nd("ShaderNodeVectorMath", operation="DIVIDE"); L_.new(sumC, dv.inputs[0]); cw = nd("ShaderNodeCombineXYZ"); mw = mth("MAXIMUM", sumW, 1e-5)
for i in range(3): L_.new(mw, cw.inputs[i])
L_.new(cw.outputs[0], dv.inputs[1])
em_ = nd("ShaderNodeEmission"); out = nd("ShaderNodeOutputMaterial"); L_.new(em_.outputs[0], out.inputs["Surface"])
RES = int(E("RES", 4096)); img = bpy.data.images.new("mv_head", RES, RES, alpha=False); cov = bpy.data.images.new("mv_cov", RES, RES, alpha=False, is_data=True)
tgt = nd("ShaderNodeTexImage", image=img); N_.active = tgt
me2.materials.clear(); me2.materials.append(mat)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(E("SPP", 2)); sc.render.bake.margin = 8; sc.render.bake.use_clear = True
for o in sc.objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
import time; t0 = time.time()
L_.new(dv.outputs["Vector"], em_.inputs["Color"]); bpy.ops.object.bake(type="EMIT"); img.filepath_raw = S + "reom/mv_head.png"; img.file_format = "PNG"; img.save()
print("цвет запечён: %.0f с" % (time.time() - t0), flush=True)
cl = nd("ShaderNodeCombineXYZ"); sw = mth("MINIMUM", sumW, 1.0)
for i in range(3): L_.new(sw, cl.inputs[i])
L_.new(cl.outputs[0], em_.inputs["Color"]); tgt.image = cov; bpy.ops.object.bake(type="EMIT"); cov.filepath_raw = S + "reom/mv_head_cov.png"; cov.file_format = "PNG"; cov.save()
print("покрытие запечено: %.0f с; снимков %d, узлов %d" % (time.time() - t0, len(M["refs"]), len(N_)), flush=True)
