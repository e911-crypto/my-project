"""Форма черепа по лысым кадрам ИИ (ref3, камеры cams.json): затылок, макушка, бока и шея/челюсть — плавные масштабы
относительно центра черепа (лицо спереди не трогается). Силуэт модели в каждой камере — растеризация треугольников,
сравнение с маской человека на кадре в области головы; покоординатный подбор по средней доле совпадения (IoU).
python skull_param.py -- in.blend out.blend"""
import bpy, sys, os, json, numpy as np
from PIL import Image, ImageDraw
S = "/tmp/claude-0/s/704453742176/scratchpad/"; a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
CB = json.load(open(S + "ref3/cams.json")); VIEWS = os.environ.get("VIEWS", "b4panelA_0,bprofR,bprofL,b34L,b4panelB_3,bbelow1").split(",")
bpy.ops.wm.open_mainfile(filepath=S + a[0], load_ui=False); bo = bpy.data.objects["body_hunter"]; me = bo.data
C0 = np.array([v.co[:] for v in me.vertices]); tris = np.array([t.vertices[:] for t in me.loop_triangles]) if me.loop_triangles else None
me.calc_loop_triangles(); tris = np.array([t.vertices[:] for t in me.loop_triangles])
hv = C0[:, 2] > 1.40; th = tris[hv[tris].all(1)]
H = C0[C0[:, 2] > 1.60]; c = np.array([0.5 * (H[:, 0].max() + H[:, 0].min()), 0.5 * (H[:, 1].max() + H[:, 1].min()), 1.70])
print("центр черепа", np.round(c, 3))
masks = {}
for bn in VIEWS:
    cb = CB[bn]; pr = np.load(S + "ref3/seg_%s_prob.npy" % bn).astype(np.float32)[0] < 0.5; masks[bn] = (cb, pr)
DS = 2
def sil(P, cb, shape):
    X, Y = np.array(cb["X"]), np.array(cb["Y"]); u = (P @ X * cb["s"] + cb["tx"]) / DS; v = (-(P @ Y) * cb["s"] + cb["ty"]) / DS
    im = Image.new("L", (shape[1] // DS, shape[0] // DS), 0); d = ImageDraw.Draw(im)
    for t in th: d.polygon([(u[t[0]], v[t[0]]), (u[t[1]], v[t[1]]), (u[t[2]], v[t[2]])], fill=255)
    return np.asarray(im) > 127, u, v
def deform(p):
    P = C0.copy(); d = P - c
    wz = np.clip((P[:, 2] - E("Z0", 1.62)) / 0.06, 0, 1); wz = wz * wz * (3 - 2 * wz)                  # выше уровня ушей
    face = np.clip((c[1] - 0.04 - P[:, 1]) / 0.03, 0, 1)                                                 # лицо спереди — без изменений
    wcr = wz * (1 - face)
    back = np.clip(d[:, 1] / 0.06, 0, 1); top = np.clip(d[:, 2] / 0.06, 0, 1)
    P[:, 1] += d[:, 1] * p["BK"] * back * wcr; P[:, 2] += d[:, 2] * p["TP"] * top * wz * (1 - face * 0.7); P[:, 0] += d[:, 0] * p["SD"] * wcr
    # шея и низ челюсти (ниже подбородка): толщина
    wn = np.clip((1.62 - P[:, 2]) / 0.04, 0, 1) * np.clip((P[:, 2] - 1.45) / 0.04, 0, 1)
    cn = np.array([0, c[1] + 0.01, 0]); P[:, 0] += (P[:, 0] - cn[0]) * p["NK"] * wn; P[:, 1] += (P[:, 1] - cn[1]) * p["NK"] * wn
    return P
def score(p, verbose=False):
    P = deform(p); out = []
    for bn, (cb, pr) in masks.items():
        m, u, v = sil(P, cb, pr.shape); prs = pr[::DS, ::DS][: m.shape[0], : m.shape[1]]
        vneck = np.percentile(v[(P[:, 2] > 1.53) & (P[:, 2] < 1.56)], 50) if ((P[:, 2] > 1.53) & (P[:, 2] < 1.56)).any() else m.shape[0]
        roi = np.zeros_like(m); roi[: int(vneck)] = True
        iou = (m & prs & roi).sum() / max(1, ((m | prs) & roi).sum()); out.append(iou)
        if verbose: print("  %-12s совпадение %.3f" % (bn, iou))
    return float(np.mean(out))
p = dict(BK=0.0, TP=0.0, SD=0.0, NK=0.0); best = score(p, True); print("до: %.4f" % best)
steps = dict(BK=0.04, TP=0.03, SD=0.03, NK=0.04)
for rnd in range(3):
    for k, st in steps.items():
        for sg in (1, -1):
            while True:
                t = dict(p); t[k] += sg * st; v_ = score(t)
                if v_ > best + 1e-4: p, best = t, v_
                else: break
    steps = {k: v * 0.5 for k, v in steps.items()}
print("после: %.4f  %s" % (best, {k: round(v, 3) for k, v in p.items()})); score(p, True)
P = deform(p); me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update(); bpy.ops.wm.save_as_mainfile(filepath=S + a[1])
