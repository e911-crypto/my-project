"""Форма тела Нияры с модели Antonia Polygon (CC-BY 3.0, Olaf Delgado-Friedrichs и др.; сетка 36 тыс. вершин, морфы телосложения).
Скелет и пропорции Нияры не меняются: каждая вершина тела (сетка Reom) переносится в пространство Antonia смешением «костных»
преобразований (начало кости → начало, кратчайший поворот оси, вдоль кости — отношение длин, поперёк — общий масштаб),
проецируется на поверхность Antonia (поле смещений сглаживается), и смещение возвращается обратно. Голова, верх шеи, кисти и стопы — прежние.
MORPHS='{"Hourglass":0.5}' GK=1.0 python body_from.py -- src.blend dst.blend      (GK — множитель обхватов)"""
import bpy, sys, os, json, re, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
RA = "/home/user/ext/CharMorph-db/characters/antonia/"
a = sys.argv[sys.argv.index("--") + 1:]; M = json.loads(os.environ.get("MORPHS", "{}")); GK = float(os.environ.get("GK", 1.0)); GKZ = json.loads(os.environ.get("GKZ", "{}"))
M.setdefault("Nipples gone", 1.0); M.setdefault("Genital gone", 1.0)
def sm(x, a_, b_): t = np.clip((x - a_) / (b_ - a_), 0, 1); return t * t * (3 - 2 * t)
def nm_(z): return bytes(z["names"]).decode().split("\0")
# ---------------- Antonia: вершины с морфами, грани, суставы
fc = S + "reom/antonia_faces.npz"
if not os.path.exists(fc):
    bpy.ops.wm.open_mainfile(filepath=RA + "char.blend"); m_ = bpy.data.objects["cm_antonia"].data
    np.savez(fc, f=np.array([p.vertices[:] for p in m_.polygons]), m=np.array([p.material_index for p in m_.polygons]))
FA = np.load(fc); PA = np.load(RA + "morphs/L1/Default.npy").astype(np.float64); z = np.load(RA + "morphs/L2.npz"); k = 0; fi = 0; seen = set()
for nm, c in zip(nm_(z), z["cnt"].astype(int)):
    if c < 0:
        if nm in M: PA += z["full"][fi] * M[nm]; seen.add(nm)
        fi += 1; continue
    if nm in M: PA[z["idx"][k:k + c]] += z["delta"][k:k + c] * M[nm]; seen.add(nm)
    k += c
assert seen == set(M), "нет морфов: %s" % (set(M) - seen)
zj = np.load(RA + "joints/rigify.npz"); JA = {}; k = 0
for nm, c in zip(nm_(zj), zj["cnt"].astype(int)):
    i = zj["idx"][k:k + c]; w = zj["weights"][k:k + c]; JA[nm[6:]] = (PA[i] * w[:, None]).sum(0) / w.sum(); k += c
body_f = FA["f"][np.isin(FA["m"], (2, 3, 9, 10, 11, 12))]; bvA = BVHTree.FromPolygons(PA.tolist(), body_f.tolist())
SRC = os.environ.get("SRCNPZ")                              # другой источник формы тела (готовая сетка + суставы): reom/src_*.npz
if SRC:
    z_ = np.load(SRC, allow_pickle=True); PA = z_["P"].astype(np.float64); JA = {str(k_): np.array(v_, float) for k_, v_ in zip(z_["names"], z_["J"])}
    for sd_ in (".L", ".R"): JA.setdefault("shoulder" + sd_ + "_tail", JA["upper_arm" + sd_ + "_head"])
    body_f = [list(f_) for f_ in z_["F"]]; bvA = BVHTree.FromPolygons(PA.tolist(), body_f); M = {"источник": os.path.basename(SRC)}
# ---------------- Нияра (Reom)
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co); JR = RL.joints(co); W = RL.weights()
mat_of = np.zeros(n, int) - 1
for p in me.polygons:
    for vi in p.vertices: mat_of[vi] = max(mat_of[vi], p.material_index) if mat_of[vi] < 3 else mat_of[vi]
skin = (mat_of >= 3) & (mat_of <= 6)
def upper_head(J, sd): return J.get("upper_arm" + sd + "_head", J["shoulder" + sd + "_tail"])
def bone_ends(J, b):
    """Опорные отрезки заданы анатомически (а не по соглашениям ригов): туловище — от середины тазобедренных суставов до основания шеи."""
    sd = b[-2:] if b.endswith((".L", ".R")) else ""; base = b[:-2] if sd else b
    hipc = 0.5 * (J["thigh.L_head"] + J["thigh.R_head"]); nk = J["spine.003_tail"]
    if base == "torso": return hipc, nk
    if base == "neck": return nk, nk + (nk - hipc)
    if base == "sh": h = upper_head(J, sd); return h, h + (nk - hipc)
    if base == "upper_arm": return upper_head(J, sd), J["upper_arm" + sd + "_tail"]
    if base == "forearm": return J["upper_arm" + sd + "_tail"], J["forearm" + sd + "_tail"]
    if base == "thigh": return J["thigh" + sd + "_head"], J["thigh" + sd + "_tail"]
    if base == "shin": return J["thigh" + sd + "_tail"], J["shin" + sd + "_tail"]
    raise KeyError(b)
def side_of(b): return re.search(r"\.([LR])", b).group(1)
def frame_of(def_name):
    b = def_name[4:]
    m_ = re.match(r"(thigh|shin|upper_arm|forearm)\.([LR])(\.001)?$", b)
    if m_: return "%s.%s" % (m_.group(1), m_.group(2))
    if re.match(r"spine(\.00[1-3])?$", b) or b.startswith(("pelvis", "breast")): return "torso"
    if b.startswith("shoulder"): return "sh." + side_of(b)
    if re.match(r"(hand|palm|f_|thumb)", b): return "forearm." + side_of(b)
    if re.match(r"(foot|toe|heel)", b): return "shin." + side_of(b)
    return "neck"                                            # шея, голова, кости лица
FR = sorted({frame_of(nm) for nm in W if nm.startswith("DEF-")}); fidx = {b: i for i, b in enumerate(FR)}; Wf = np.zeros((n, len(FR)))
keep = np.zeros(n); khand = np.zeros(n); kfoot = np.zeros(n); kneck = np.zeros(n)
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    Wf[idx, fidx[frame_of(nm)]] += w; b = nm[4:]
    if re.match(r"(hand|palm|f_|thumb)", b): khand[idx] += w
    elif re.match(r"(foot|toe|heel)", b): kfoot[idx] += w
    elif b == "spine.004": kneck[idx] += w
    elif frame_of(nm) == "neck": keep[idx] += w
tot = np.maximum(Wf.sum(1), 1e-9); Wf /= tot[:, None]; keep /= tot; khand /= tot; kfoot /= tot; kneck /= tot
# общий масштаб: отношение роста (обхваты Antonia при равном росте); GK — множитель обхватов, SHW/HIPW — ширина плеч и таза по суставам
ground_R = co[:, 2].min(); statR = co[mat_of == 3][:, 2].max() - ground_R; statA = PA[:, 2].max() - PA[:, 2].min(); s0 = statA / statR
SHW = float(os.environ.get("SHW", 1.0)); HIPW = float(os.environ.get("HIPW", 1.0))
print("рост Antonia / Нияра = %.3f; множитель обхватов GK = %.2f" % (s0, GK))
def rot_to(u, v):                                             # кратчайший поворот u → v
    c = float(u @ v); ax = np.cross(u, v); s_ = np.linalg.norm(ax)
    if s_ < 1e-9: return np.eye(3)
    ax /= s_; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + s_ * K + (1 - c) * K @ K
L = np.zeros((len(FR), 3, 3)); Li = np.zeros_like(L); HR = np.zeros((len(FR), 3)); HA = np.zeros((len(FR), 3)); DH = np.zeros((len(FR), 3))
dx_arm = upper_head(JA, ".L")[0] / s0 * SHW - upper_head(JR, ".L")[0]; dx_leg = JA["thigh.L_head"][0] / s0 * HIPW - JR["thigh.L_head"][0]
print("суставы по ширине: плечевой %.0f → %.0f мм от оси, тазобедренный %.0f → %.0f мм" % (upper_head(JR, ".L")[0] * 1e3, (upper_head(JR, ".L")[0] + dx_arm) * 1e3, JR["thigh.L_head"][0] * 1e3, (JR["thigh.L_head"][0] + dx_leg) * 1e3))
for b, i in fidx.items():
    hr, tr = bone_ends(JR, b); ha, ta = bone_ends(JA, b); ar = (tr - hr) / np.linalg.norm(tr - hr); aa = (ta - ha) / np.linalg.norm(ta - ha); kb = np.linalg.norm(ta - ha) / np.linalg.norm(tr - hr)
    base = b.split(".")[0]; gk = GK * float(GKZ.get(base, 1.0)); s = s0 / gk
    Sc = s * np.eye(3) + (kb - s) * np.outer(ar, ar); L[i] = rot_to(ar, aa) @ Sc; Li[i] = np.linalg.inv(L[i]); HR[i] = hr; HA[i] = ha
    sx = 1.0 if b.endswith(".L") else -1.0
    if base in ("upper_arm", "forearm", "sh"): DH[i] = (sx * dx_arm, 0, 0)
    if base in ("thigh", "shin"): DH[i] = (sx * dx_leg, 0, 0)
T = np.einsum("nb,nbi->ni", Wf, HA[None] + np.einsum("bij,nbj->nbi", L, co[:, None, :] - HR[None]))
alpha = (1 - sm(keep + 0.6 * kneck, 0.05, 0.6)) * (1 - sm(khand, 0.1, 0.7)) * (1 - sm(kfoot, 0.1, 0.7)) * skin
nb = [[] for _ in range(n)]
for e in me.edges: i, j = e.vertices; nb[i].append(j); nb[j].append(i)
def smooth(F, it, lam, act):
    for _ in range(it):
        G = F.copy()
        for i in np.nonzero(act)[0]:
            q = [j for j in nb[i] if act[j]]
            if q: G[i] = (1 - lam) * F[i] + lam * F[q].mean(0)
        F = G
    return F
alpha = smooth(alpha[:, None], 3, 0.5, skin)[:, 0]; alpha[(keep > 0.5) | ~skin] = 0.0; act = alpha > 1e-4
def nearest(P):
    out = P.copy()
    for i in np.nonzero(act)[0]:
        r = bvA.find_nearest(Vector(P[i]))
        if r[0] is not None: out[i] = r[0]
    return out
d = nearest(T) - T; d = smooth(d, 6, 0.5, act); d = nearest(T + d) - T; d = smooth(d, 1, 0.3, act)
back = np.einsum("nb,bij,nj->ni", Wf, Li, d); tr_w = 1 - sm(keep + 0.6 * kneck, 0.05, 0.6); tr_w[keep > 0.5] = 0.0; new = co + alpha[:, None] * back + (Wf @ DH) * tr_w[:, None]
wleg = {sd: Wf[:, [fidx["thigh." + sd], fidx["shin." + sd]]].sum(1) for sd in ("L", "R")}; nclamp = 0
for sd, sx in (("L", 1.0), ("R", -1.0)):                    # ноги не заходят за срединную плоскость (бёдра соприкасаются, но не пересекаются)
    m_ = (wleg[sd] > 0.5) & (new[:, 0] * sx < 0.0015) & (new[:, 2] < JR["thigh.L_head"][2]); nclamp += int(m_.sum()); new[m_, 0] = sx * 0.0015
print("бёдра у срединной плоскости: поправлено вершин %d" % nclamp)
print("перенос формы: вершин тела %d из %d; смещение среднее %.1f мм, наибольшее %.1f мм; голова (вес сохранения > 0,5): сдвиг %.4f мм" % (act.sum(), n, np.linalg.norm(new - co, axis=1)[act].mean() * 1e3, np.linalg.norm(new - co, axis=1).max() * 1e3, np.linalg.norm(new - co, axis=1)[keep > 0.5].max() * 1e3))
for v, c in zip(me.vertices, new): v.co = c
me.update()
# ---------------- замеры (как в reom_body.py), с пересчётом на рост 170 см
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh(); E = np.array([v.co[:] for v in ev.vertices]); em = np.zeros(len(E), int) - 1
for p in ev.polygons:
    for vi in p.vertices: em[vi] = p.material_index
def hull_perim(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def half(pts):
        h = []
        for p in pts:
            while len(h) >= 2 and ((h[-1] - h[-2])[0] * (p - h[-2])[1] - (h[-1] - h[-2])[1] * (p - h[-2])[0]) <= 0: h.pop()
            h.append(p)
        return h
    H = np.array(half(P)[:-1] + half(P[::-1])[:-1]); return float(np.linalg.norm(H - np.roll(H, 1, 0), axis=1).sum())
ground = E[:, 2].min(); top = E[em == 3][:, 2].max(); stat = top - ground; tors = E[(em == 4) | (em == 6)]; k170 = 1.70 / stat
def girth(z, d_=0.006): b = tors[np.abs(tors[:, 2] - z) < d_]; return hull_perim(b[:, :2]) if len(b) > 8 else 0.0
zr = lambda f: ground + f * stat; zs = np.arange(zr(0.44), zr(0.80), 0.005)
gb = max(girth(z) for z in zs if zr(0.66) < z < zr(0.78)); gw = min(girth(z) for z in zs if zr(0.58) < z < zr(0.68) and girth(z) > 0); gh = max(girth(z) for z in zs if zr(0.46) < z < zr(0.56))
legs = E[(em == 6) & (E[:, 0] > 0)]; th = max(hull_perim(legs[np.abs(legs[:, 2] - z) < 0.006][:, :2]) for z in np.arange(zr(0.40), zr(0.46), 0.005))
J2 = RL.joints(new); shw = E[(em == 4) | (em == 5)]; shz = J2["upper_arm.L_head"][2]; bi = shw[np.abs(shw[:, 2] - shz) < 0.01]
res = {"грудь": gb * k170 * 100, "талия": gw * k170 * 100, "бёдра": gh * k170 * 100, "бедро": th * k170 * 100, "плечи (ширина по дельтам)": (bi[:, 0].max() - bi[:, 0].min()) * k170 * 100}
print("ЗАМЕРЫ при росте 170 см: " + "; ".join("%s %.1f" % kv for kv in res.items()) + "; талия/бёдра %.2f" % (gw / gh))
if not os.environ.get("NOSAVE"): json.dump({"morphs": M, "GK": GK, "GKZ": GKZ, "meas170": res, "stat": stat}, open(os.path.splitext(a[1])[0] + "_fig.json", "w"), ensure_ascii=False)
if not os.environ.get("NOSAVE"): bpy.ops.wm.save_as_mainfile(filepath=a[1])
