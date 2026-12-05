"""Веки по изображению: положение края верхнего и нижнего века над/под зрачком (в кадре изображения, мм) измеряется на
изображении (разметка) и на модели (маска видимого глазного яблока из той же камеры); веса морфов «моргание» и «прищур»
каждого глаза подбираются так, чтобы совпало. Опорные точки век (для текстуры и ресниц) едут вместе с веками.
python eyes_fit.py -- src.blend dst.blend"""
import bpy, sys, os, json, numpy as np
from mathutils import Matrix, Vector
from PIL import Image
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data; co0 = np.array([v.co[:] for v in me.vertices]); n = len(co0)
for ob in list(bpy.data.objects):
    if ob is not o: bpy.data.objects.remove(ob)
G = np.load(S + "nw/views_G.npy")[0]; RES = 1024; OS = 0.40; MM = OS / RES * 1e3
tb = lambda v: np.array([v[0], -v[2], v[1]]); ctr = np.array([0.0, 0.05, 1.70]); X, Y, Z = tb(G[0]), tb(G[1]), tb(G[2])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = RES; sc.render.resolution_y = RES
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
def emit(col):
    m = bpy.data.materials.new("e"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); nt.links.new(e.outputs[0], o_.inputs[0]); return m
orig_m = [m for m in me.materials]; we, bk = emit((1, 1, 1)), emit((0, 0, 0))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = OS
M = Matrix((Vector(X), Vector(Y), Vector(Z))).transposed().to_4x4(); M.translation = Vector(ctr) + Vector(Z) * 1.0; cam.matrix_world = M
def px(p): d = np.asarray(p) - ctr; return RES / 2 + (d @ X) / OS * RES, RES / 2 - (d @ Y) / OS * RES
P = np.load(S + "reom/P478.npy"); Qc = np.load(S + "reom/Qc.npy"); qi = list(np.load(S + "reom/Qidx.npy"))
D = json.load(open(S + "ref/landmarks.json"))["face0.png"]; lm = np.array(D["lm"])[:, :2] * [D["w"], D["h"]]
rp = np.stack(px(Qc), 1); Aff, *_ = np.linalg.lstsq(np.c_[lm[qi], np.ones(len(qi))], rp, rcond=None)                   # изображение → кадр модели
ph = np.c_[lm, np.ones(len(lm))] @ Aff
EYES = {"R(на кадре слева)": dict(sg=-1, pup=468, up=159, lo=145, blink="eyeBlinkRight", squint="eyeSquintRight"), "L(на кадре справа)": dict(sg=1, pup=473, up=386, lo=374, blink="eyeBlinkLeft", squint="eyeSquintLeft")}
for k, e in EYES.items():
    e["t_up"] = (ph[e["pup"], 1] - ph[e["up"], 1]) * MM; e["t_lo"] = (ph[e["lo"], 1] - ph[e["pup"], 1]) * MM
    e["db"] = RL.delta(e["blink"], n); e["dq"] = RL.delta(e["squint"], n)
    # знак стороны морфа: проверка по положению затронутых вершин
    mv = np.linalg.norm(e["db"], axis=1) > 1e-5
    if np.sign(co0[mv][:, 0].mean()) != e["sg"]: e["db"], e["dq"] = RL.delta(e["blink"].replace("Right", "X").replace("Left", "Right").replace("X", "Left"), n), RL.delta(e["squint"].replace("Right", "X").replace("Left", "Right").replace("X", "Left"), n)
    print("глаз %s — на изображении: верхнее веко на %.2f мм выше центра зрачка, нижнее на %.2f мм ниже" % (k, e["t_up"], e["t_lo"]))
def shape(wts):
    co = co0.copy()
    for k, e in EYES.items(): co += e["db"] * wts[k][0] + e["dq"] * wts[k][1]
    return co
def measure(wts, tag):
    co = shape(wts)
    for v, c in zip(me.vertices, co): v.co = c
    me.update()
    for i in range(len(me.materials)): me.materials[i] = we if i <= 2 else bk
    sc.render.filepath = S + "reom/_eyemask.png"; bpy.ops.render.render(write_still=True)
    r = np.asarray(Image.open(sc.render.filepath).convert("L")) > 127; out = {}
    for k, e in EYES.items():
        u, v = px(P[e["pup"]]); u = int(round(u)); cols = r[:, u - 2:u + 3].any(1); ys = np.nonzero(cols)[0]; ys = ys[np.abs(ys - v) < 60]
        out[k] = ((v - ys.min()) * MM, (ys.max() - v) * MM) if len(ys) else (0.0, 0.0)
    return out
wts = {k: [0.0, 0.0] for k in EYES}
m0 = measure(wts, "0"); mb = measure({k: [0.4, 0.0] for k in EYES}, "b"); mq = measure({k: [0.0, 0.6] for k in EYES}, "q")
for k, e in EYES.items():
    print("глаз %s — модель до правки: верхнее веко +%.2f мм, нижнее −%.2f мм (цель +%.2f / −%.2f)" % (k, m0[k][0], m0[k][1], e["t_up"], e["t_lo"]))
    Jm = np.array([[(mb[k][0] - m0[k][0]) / 0.4, (mq[k][0] - m0[k][0]) / 0.6], [(mb[k][1] - m0[k][1]) / 0.4, (mq[k][1] - m0[k][1]) / 0.6]])
    try: sol = np.linalg.solve(Jm, np.array([e["t_up"] - m0[k][0], e["t_lo"] - m0[k][1]]))
    except np.linalg.LinAlgError: sol = np.zeros(2)
    wts[k] = [float(np.clip(sol[0], -0.3, 0.8)), float(np.clip(sol[1], -0.5, 1.5))]; e["J"] = Jm
for it in range(3):
    m1 = measure(wts, "it%d" % it); done = True
    for k, e in EYES.items():
        err = np.array([e["t_up"] - m1[k][0], e["t_lo"] - m1[k][1]])
        if np.abs(err).max() > 0.15:
            done = False
            try: d = np.linalg.solve(e["J"], err)
            except np.linalg.LinAlgError: d = np.zeros(2)
            wts[k] = [float(np.clip(wts[k][0] + 0.8 * d[0], -0.3, 0.9)), float(np.clip(wts[k][1] + 0.8 * d[1], -0.5, 1.8))]
    if done: break
m1 = measure(wts, "fin")
for k, e in EYES.items(): print("глаз %s — после правки: верхнее веко +%.2f мм, нижнее −%.2f мм (цель +%.2f / −%.2f); веса: моргание %.2f, прищур %.2f" % (k, m1[k][0], m1[k][1], e["t_up"], e["t_lo"], wts[k][0], wts[k][1]))
co = shape(wts)
for v, c in zip(me.vertices, co): v.co = c
for i, m in enumerate(orig_m): me.materials[i] = m
# опорные точки рядом с веками смещаются вместе с ближайшей вершиной
from mathutils.kdtree import KDTree
kd = KDTree(n)
for i, c in enumerate(co0): kd.insert(c, i)
kd.balance(); dQ = np.zeros_like(Qc)
for i in range(len(Qc)):
    nn = kd.find_n(Vector(Qc[i]), 4); ws = np.array([1.0 / (d_ + 1e-4) for _, _, d_ in nn]); ids = [j for _, j, _ in nn]; dQ[i] = ((co[ids] - co0[ids]) * ws[:, None]).sum(0) / ws.sum()
np.save(S + "reom/Qc.npy", Qc + dQ); print("опорных точек сдвинуто вместе с веками: %d (макс. %.2f мм)" % (int((np.linalg.norm(dQ, axis=1) > 1e-5).sum()), np.linalg.norm(dQ, axis=1).max() * 1e3))
json.dump(wts, open(S + "reom/eye_weights.json", "w"))
bpy.data.objects.remove(cam); bpy.ops.wm.save_as_mainfile(filepath=a[1])
