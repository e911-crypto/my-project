"""Перенос «портновского манекена» MakeHuman на тело модели: базовая сетка MakeHuman (с опорными оболочками для одежды)
приводится к скелету и поверхности тела модели. После этого любая вещь MakeHuman (.mhclo) садится на модель так же, как
на родную фигуру: каждая вершина вещи = Σ вес · опорная вершина + смещение.
python cloth_reg.py -- model.blend out.npy"""
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"
sys.path.insert(0, "/home/user/my-project/tools/blender"); sys.path.insert(0, S + "work")
import body_mh as BM, reomlib as RL
BM.MH = S + "mhT"
a = sys.argv[sys.argv.index("--") + 1:]
# ---------------- MakeHuman: женская фигура, полнее
V, VT, F = BM.load_obj()
for nm, w in (("asian-female-young", 0.5), ("caucasian-female-young", 0.5), ("universal-female-young-averagemuscle-maxweight", 0.5)):
    for i, d in BM.load_target(nm).items(): V[i][0] += d[0] * w; V[i][1] += d[1] * w; V[i][2] += d[2] * w
P = np.array([[x * 0.1, -z * 0.1, y * 0.1] for x, y, z in V]); N = len(P)
groups = {}
for g, cs in F:
    s_ = groups.setdefault(g, set())
    for vi, _ in cs: s_.add(vi)
J = {g[6:]: P[sorted(ids)].mean(0) for g, ids in groups.items() if g.startswith("joint-")}
W = BM.game_weights()
body = np.array(sorted(groups["body"])); isbody = np.zeros(N, bool); isbody[body] = True
def mh_bone(b):
    sd = "l" if b.endswith(".L") else "r"
    T = {"pelvis": ("pelvis", "spine-3"), "spine": ("spine-3", "spine-2"), "chest": ("spine-2", "neck"), "neck": ("neck", "head"), "head": ("head", None),
         "upperarm": ("%s-shoulder", "%s-elbow"), "forearm": ("%s-elbow", "%s-hand"), "hand": ("%s-hand", "%s-finger-3-1"),
         "thigh": ("%s-upper-leg", "%s-knee"), "shin": ("%s-knee", "%s-ankle"), "foot": ("%s-ankle", "%s-toe-2-4")}[b.split(".")[0]]
    h = J[T[0] % sd if "%" in T[0] else T[0]]
    if b.startswith("foot"):
        sg = 1 if sd == "l" else -1; m = (P[body][:, 0] * sg > 0) & (P[body][:, 2] < h[2]); return h, P[body][m][np.argmin(P[body][m][:, 1])]
    t = h + [0, 0, 0.2] if T[1] is None else J[T[1] % sd if "%" in T[1] else T[1]]; return h, t
# ---------------- модель
bpy.ops.wm.open_mainfile(filepath=a[0])
o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); Jr = RL.joints(co); Wr = RL.weights()
def r_bone(b):
    sd = b[-1] if "." in b else ""
    T = {"pelvis": ("spine_head", "spine_tail"), "spine": ("spine_tail", "spine.001_tail"), "chest": ("spine.001_tail", "spine.003_tail"), "neck": ("spine.003_tail", "spine.005_tail"), "head": ("spine.005_tail", "spine.006_tail"),
         "upperarm": ("upper_arm.%s_head", "upper_arm.%s_tail"), "forearm": ("upper_arm.%s_tail", "forearm.%s_tail"), "hand": ("forearm.%s_tail", "hand.%s_tail"),
         "thigh": ("thigh.%s_head", "thigh.%s_tail"), "shin": ("thigh.%s_tail", "shin.%s_tail"), "foot": ("shin.%s_tail", None)}[b.split(".")[0]]
    if T[1] is None:                                       # кончик стопы — самая передняя точка стопы модели на этой стороне
        sg = 1 if sd == "L" else -1; m = (co[:, 0] * sg > 0) & (co[:, 2] < Jr["shin.%s_tail" % sd][2]); return Jr[T[0] % sd], co[m][np.argmin(co[m][:, 1])]
    return Jr[T[0] % sd if "%" in T[0] else T[0]], Jr[T[1] % sd if "%" in T[1] else T[1]]
MAIN = ["pelvis", "spine", "chest", "neck", "head"] + [b + s for s in (".L", ".R") for b in ("upperarm", "forearm", "hand", "thigh", "shin", "foot")]
def canon(b):                                                # кости MakeHuman → основные сегменты
    if b.startswith("toe"): return "foot" + b[-2:]
    if b in MAIN: return b
    if b.startswith("soft_chest"): return "chest"
    if b.startswith("soft_belly"): return "spine"
    if b.startswith("soft_glute"): return "pelvis"
    if b == "eyes": return "head"
    return "hand" + b[-2:]                                   # пальцы — вместе с кистью
Wm = np.zeros((N, len(MAIN)))
for vi, d in W.items():
    for b, w in d.items(): Wm[vi, MAIN.index(canon(b))] += w
Wm /= np.maximum(Wm.sum(1, keepdims=True), 1e-9)
# области модели по весам Rigify
def r_region(n):
    n = n[4:]
    for key, reg in (("spine.006", "head"), ("spine.005", "neck"), ("spine.004", "neck"), ("spine.003", "chest"), ("spine.002", "chest"), ("spine.001", "spine"), ("spine", "pelvis"), ("pelvis", "pelvis"), ("breast", "chest"), ("shoulder", "chest"),
                     ("upper_arm", "upperarm"), ("forearm", "forearm"), ("hand", "hand"), ("palm", "hand"), ("f_", "hand"), ("thumb", "hand"), ("thigh", "thigh"), ("shin", "shin"), ("foot", "foot"), ("toe", "foot")):
        if n.startswith(key): return reg
    return "head"
Wrm = np.zeros((len(co), len(MAIN)))
for n, (idx, w) in Wr.items():
    if not n.startswith("DEF-"): continue
    reg = r_region(n)
    if reg in ("upperarm", "forearm", "hand", "thigh", "shin", "foot"): reg += ".L" if ".L" in n else ".R"
    Wrm[idx, MAIN.index(reg)] += w
Wrm /= np.maximum(Wrm.sum(1, keepdims=True), 1e-9)
# ---------------- преобразования сегментов: начало в начало, ось в ось, длина и обхват — по модели
def rot_between(u, v):
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); c = float(np.dot(u, v)); ax = np.cross(u, v); s = np.linalg.norm(ax)
    if s < 1e-8: return np.eye(3)
    ax /= s; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def radius(Pts, w, h, t):
    ax = (t - h) / np.linalg.norm(t - h); m = w > 0.6
    if m.sum() < 8: return None
    d = Pts[m] - h; al = d @ ax; ok = (al > 0.2 * np.linalg.norm(t - h)) & (al < 0.8 * np.linalg.norm(t - h))
    if ok.sum() < 6: ok = np.ones(len(d), bool)
    r = d[ok] - np.outer(al[ok], ax); return float(np.median(np.linalg.norm(r, axis=1)))
out = np.zeros_like(P); info = []
for bi, b in enumerate(MAIN):
    h, t = mh_bone(b); h2, t2 = r_bone(b); L1, L2 = np.linalg.norm(t - h), np.linalg.norm(t2 - h2)
    Rm = rot_between(t - h, t2 - h2) if b not in ("pelvis", "spine", "chest", "neck", "head") else np.eye(3)
    r1 = radius(P[body], Wm[body, bi], h, t); r2 = radius(co, Wrm[:, bi], h2, t2); g = (r2 / r1) if (r1 and r2) else L2 / L1
    ax = (t - h) / L1; d = P - h; al = d @ ax; rad = d - np.outer(al, ax)
    if b in ("pelvis", "spine", "chest", "neck", "head"):
        X = h2 + np.outer(al * (L2 / L1), (t2 - h2) / L2) + rad * g
    else:
        X = h2 + (np.outer(al * (L2 / L1), ax) + rad * g) @ Rm.T
    out += X * Wm[:, bi:bi + 1]; info.append("%s длина ×%.2f обхват ×%.2f" % (b, L2 / L1, g))
print("сегменты: " + "; ".join(info[:12]))
# ---------------- притяжение к поверхности модели (тело, без головы, кистей и стоп), сглаженное по сетке
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); ev.calc_loop_triangles()
E = np.array([v.co[:] for v in ev.vertices]); tri = np.array([t_.vertices[:] for t_ in ev.loop_triangles]); tm = np.array([t_.material_index for t_ in ev.loop_triangles])
kd = KDTree(len(co))
for i, c in enumerate(co): kd.insert(c, i)
kd.balance()
REGS = {"torso": ["pelvis", "spine", "chest", "neck", "head"], "arm.L": ["upperarm.L", "forearm.L", "hand.L"], "arm.R": ["upperarm.R", "forearm.R", "hand.R"], "leg.L": ["thigh.L", "shin.L", "foot.L"], "leg.R": ["thigh.R", "shin.R", "foot.R"]}
def reg_of(wrow): return max(REGS, key=lambda r: sum(wrow[MAIN.index(b)] for b in REGS[r]))
elab = np.array([reg_of(Wrm[kd.find(e)[1]]) for e in E]); skin_t = tri[tm >= 3]
bvhs = {}
for r in REGS:
    ts = [t_ for t_ in skin_t if sum(elab[v] == r for v in t_) >= 2]; bvhs[r] = BVHTree.FromPolygons(E.tolist(), [list(t_) for t_ in ts])
full = BVHTree.FromPolygons(E.tolist(), skin_t.tolist())
mlab = np.array([reg_of(Wm[i]) for i in range(N)])
nb = [[] for _ in range(N)]
for g, cs in F:
    if g != "body": continue
    ids = [vi for vi, _ in cs]
    for x_, y_ in zip(ids, ids[1:] + ids[:1]): nb[x_].append(y_); nb[y_].append(x_)
snapw = 1 - np.clip(Wm[:, MAIN.index("head")] * 3, 0, 1)      # голова не нужна одежде
for it in range(4):
    D = np.zeros((N, 3))
    for i in body:
        hit = bvhs[mlab[i]].find_nearest(Vector(out[i]))
        if hit[0] is not None: D[i] = (np.array(hit[0]) - out[i]) * snapw[i]
    for _ in range(12 if it < 2 else 4):                       # сглаживание смещений по соседям
        D2 = D.copy()
        for i in body:
            if nb[i]: D2[i] = 0.5 * D[i] + 0.5 * np.mean(D[nb[i]], axis=0)
        D = D2
    out[body] += D[body]
    res = [abs((Vector(out[i]) - full.find_nearest(Vector(out[i]))[0]).length) for i in body if snapw[i] > 0.9]
    print("притяжение %d: расстояние тела манекена до тела модели — среднее %.2f мм, p95 %.2f мм" % (it + 1, np.mean(res) * 1e3, np.percentile(res, 95) * 1e3))
# ---------------- опорные оболочки (колготы, юбка и пр.): привязка к ближайшему треугольнику тела в исходной форме
btri = []
for g, cs in F:
    if g != "body": continue
    ids = [vi for vi, _ in cs]
    for k_ in range(1, len(ids) - 1): btri.append((ids[0], ids[k_], ids[k_ + 1]))
btri = np.array(btri); bv0 = BVHTree.FromPolygons(P.tolist(), btri.tolist())
def frame(Q, t):
    a_, b_, c_ = Q[t[0]], Q[t[1]], Q[t[2]]; e1 = b_ - a_; e2 = c_ - a_; n_ = np.cross(e1, e2); ar = np.linalg.norm(n_); n_ = n_ / max(ar, 1e-12) * np.sqrt(max(ar, 1e-12)); return a_, np.stack([e1, e2, n_], 1)
helpers = np.nonzero(~isbody)[0]; moved = []
for i in helpers:
    l_, n_, fi, d_ = bv0.find_nearest(Vector(P[i]))
    if fi is None: continue
    o0, M0 = frame(P, btri[fi]); o1, M1 = frame(out, btri[fi]); cc = np.linalg.solve(M0, P[i] - o0); out[i] = o1 + M1 @ cc; moved.append(d_)
print("опорные оболочки: перенесено вершин %d, среднее расстояние до тела в исходной форме %.1f мм" % (len(moved), np.mean(moved) * 1e3))
np.save(a[1], out); print("сохранено", a[1], "вершин", N)
