"""Тело по образцу через штатные анатомические морфы модели (гладко, без бугров): сначала тело сглаживается (снимаются прежние
наслоения), затем подбираются веса морфов под силуэты 7 ракурсов образца. Голова и шея (выше ~1,42 м), кисти и стопы не меняются.
python fit_body_morph.py -- in.blend out.blend"""
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw
from scipy import ndimage as ndi, optimize
from scipy.sparse import coo_matrix
S = "/tmp/claude-0/s/704453742176/scratchpad/"; E = lambda k, d: float(os.environ.get(k, d)); a = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, S + "work"); import reomlib as RL
AL = json.load(open(S + "ref_body/align.json")); RW, RH = 300, 350; SC = RW / 600
bpy.ops.wm.open_mainfile(filepath=S + a[0]); sc = bpy.context.scene; o = bpy.data.objects["cm_reom"]; me = o.data; n = len(me.vertices)
sc.render.resolution_x, sc.render.resolution_y = 600, 700
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
c0 = np.array([v.co[:] for v in me.vertices])
W = RL.weights(); fix = np.zeros(n)
for nm, (i, w) in W.items():
    if any(nm.startswith(p) for p in ("DEF-hand", "DEF-f_", "DEF-thumb", "DEF-palm", "DEF-foot", "DEF-toe")): fix[i] += w
sm = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
wb = (1 - sm(c0[:, 2], 1.42, 1.48)) * np.clip(1 - 1.5 * fix, 0, 1)                                    # где можно менять
# 1) сглаживание тела (Taubin, без усадки): прежние бугры, кольца, «накладки» уходят; соски и пупок защищены
ed = np.array([e.vertices[:] for e in me.edges]); A = coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), (n, n)).tocsr(); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
prot = np.zeros(n); z_ = np.load(RL.R + "morphs/L2/Chest_Nipple_Protrusion.npz"); prot[z_["idx"]] = 1
prot = np.maximum(prot, (np.linalg.norm(c0 - c0[6184], axis=1) < 0.022).astype(float))
for _ in range(2): prot = np.maximum(prot, (A @ prot) / dg)
sw = wb * (1 - prot) * sm(c0[:, 2], 0.10, 0.16); X = c0.copy(); L = lambda p: (A @ p) / dg[:, None] - p
for _ in range(int(E("TIT", 25))): X = X + 0.5 * sw[:, None] * L(X); X = X - 0.53 * sw[:, None] * L(X)
print("сглаживание тела: сред %.1f мм, макс %.1f мм" % (np.linalg.norm(X - c0, axis=1)[sw > 0.5].mean() * 1e3, np.linalg.norm(X - c0, axis=1).max() * 1e3), flush=True)
NM = ["Chest_Breast Size", "Waist_GluteSize", "Waist_HipWidth", "Torso_RibsWidth", "Legs_ThighSize", "Legs_QuadsSize", "Legs_HamstringSize", "Legs_CalvesSize", "Body_ReomFat", "Body_ReomMuscle", "Shoulders_ShoulderWidth", "Arms_BicepSize", "Arms_TricepSize", "Arms_ForearmGirth"]
Dm = np.stack([RL.delta(nm, n) * wb[:, None] for nm in NM])
T = {}
for p, al in AL.items():
    R = np.asarray(Image.open(S + "ref_body/%s.png" % p).convert("L")) > 90; s = al["s"]
    Rt = ndi.affine_transform(R.astype(np.float32), [1 / s, 1 / s], offset=[350 - (350 + al["ty"]) / s, 300 - (300 + al["tx"]) / s], order=1) > 0.5
    T[al["ang"]] = np.asarray(Image.fromarray(Rt.astype(np.uint8) * 255).resize((RW, RH), Image.BILINEAR)) > 127
PM = {}
for ang in T:
    tgt = Vector((0, 0.05, 0.95)); t = math.radians(ang); pos = tgt + Vector((math.sin(t) * 3.4, -math.cos(t) * 3.4, 0)); cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    PM[ang] = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=600, y=700)) @ np.array(cam.matrix_world.inverted())
tris = [p.vertices[:] for p in me.polygons]
def sil(P, Y):
    h = np.c_[Y, np.ones(len(Y))] @ P.T; ndc = h[:, :2] / h[:, 3:4]; uv = np.c_[(ndc[:, 0] + 1) / 2 * RW, (1 - ndc[:, 1]) / 2 * RH]
    im = Image.new("L", (RW, RH), 0); dr = ImageDraw.Draw(im)
    for t in tris: dr.polygon([tuple(uv[i]) for i in t], fill=255)
    return np.asarray(im) > 127
def score(w, verbose=False):
    Y = X + np.tensordot(w, Dm, 1); r = []
    for ang, Rt in T.items(): M = sil(PM[ang], Y); r.append((M & Rt).sum() / (M | Rt).sum())
    if verbose: print("   " + " ".join("%d°:%.3f" % (a_, v) for a_, v in zip(T, r)))
    return 1 - np.mean(r) + E("REG", 0.002) * np.sum(w ** 2)
w0 = np.zeros(len(NM)); print("до подбора (после сглаживания): среднее совпадение %.3f" % (1 - score(w0, True)), flush=True)
res = optimize.minimize(score, w0, method="Powell", bounds=[(-1, 1.5)] * len(NM), options={"maxfev": int(E("MAXF", 500)), "xtol": 0.02, "ftol": 1e-4})
w = res.x; print("после подбора: среднее совпадение %.3f" % (1 - score(w, True)))
for nm, v in zip(NM, w): print("   %-26s %+.2f" % (nm, v))
Y = X + np.tensordot(w, Dm, 1); d = Y - c0
me.vertices.foreach_set("co", Y.astype(np.float32).ravel())
rc = me.attributes.get("rest_co")
if rc is not None:
    R_ = np.zeros(n * 3, np.float32); rc.data.foreach_get("vector", R_); R_ = R_.reshape(-1, 3) + d; rc.data.foreach_set("vector", R_.astype(np.float32).ravel())
o.modifiers["glute_ring"].show_viewport = False; o.modifiers["glute_ring"].show_render = False                     # прежние наслоения (кольца, линии) — выключены
me.update(); bpy.data.objects.remove(cam); bpy.ops.wm.save_as_mainfile(filepath=S + a[1]); json.dump(dict(zip(NM, map(float, w))), open(S + "ref_body/morph_w.json", "w"))
