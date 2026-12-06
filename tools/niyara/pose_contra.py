"""Поза «упор на левую ногу» (контрапост): левая нога прямая, опорная — таз смещён к ней (поворот вокруг левой щиколотки
на THETA), таз наклонён (правое бедро ниже, PHI), корпус выше талии — обратный наклон (PSI = доля), правая нога
расслаблена — колено согнуто (двухзвенная ИК: правая стопа остаётся на месте). Вершины — по весам костей Rigify.
python pose_contra.py -- src dst  (env THETA, PHI, PSIK — град / доля)"""
import bpy, sys, os, math, numpy as np
S = "/tmp/claude-0/s/704453742176/scratchpad/"; sys.path.insert(0, S + "work"); import reomlib as RL
a = sys.argv[sys.argv.index("--") + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a[0]); o = bpy.data.objects["cm_reom"]; me = o.data; co = np.array([v.co[:] for v in me.vertices]); n = len(co)
J = RL.joints(co); W = RL.weights()
def rot(axis, ang):
    ax = np.asarray(axis, float); ax /= np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
def rmin(u, v):
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); c = np.cross(u, v); s_ = np.linalg.norm(c)
    return np.eye(3) if s_ < 1e-9 else rot(c, math.atan2(s_, float(u @ v)))
HL, HR = J["thigh.L_head"], J["thigh.R_head"]; KL, KR = J["thigh.L_tail"], J["thigh.R_tail"]; AL, AR = J["shin.L_tail"], J["shin.R_tail"]; SW = J["spine.001_tail"]
th, ph = math.radians(E("THETA", 3.0)), math.radians(E("PHI", 6.0)); Y = np.array([0, 1.0, 0])
Rr = rot(Y, th);  Rr = Rr if (Rr @ (HL - AL))[0] > (HL - AL)[0] else rot(Y, -th)           # таз — к левой (опорной) ноге
Rp = rot(Y, ph);  Rp = Rp if (Rp @ (HR - HL))[2] < 0 else rot(Y, -ph)                        # правое бедро ниже
Rpel = Rr @ Rp; HL2 = Rr @ (HL - AL) + AL; Tpel = lambda x: (x - HL) @ Rpel.T + HL2
Rs = rot(Y, -E("PSIK", 0.85) * math.atan2(*(Rpel @ np.array([0, 0, 1.0]))[[0, 2]])) @ Rpel; SW2 = Tpel(SW[None])[0]
AR0 = AR.copy(); AR = AR + np.array([-E("FOOTX", 0.03), -E("FOOTF", 0.05), 0.0]); HR2 = Tpel(HR[None])[0]; l1, l2 = np.linalg.norm(KR - HR), np.linalg.norm(AR0 - KR); dv = AR - HR2; d = min(np.linalg.norm(dv), l1 + l2 - 1e-4); u = dv / np.linalg.norm(dv)
f = np.array([0, -1.0, 0]); f = f - (f @ u) * u; f /= np.linalg.norm(f); ah = math.acos(np.clip((l1 ** 2 + d ** 2 - l2 ** 2) / (2 * l1 * d), -1, 1)); KR2 = HR2 + l1 * (math.cos(ah) * u + math.sin(ah) * f)
RT = rmin(Rpel @ (KR - HR), KR2 - HR2) @ Rpel; RS = rmin(RT @ (AR0 - KR), AR - KR2) @ RT
knee0 = math.degrees(math.acos(np.clip(((KR - HR) @ (AR0 - KR)) / (l1 * l2), -1, 1))); knee1 = math.degrees(math.acos(np.clip(((KR2 - HR2) @ (AR - KR2)) / (l1 * l2), -1, 1)))
G = {"LF": (np.eye(3), AL, AL), "RF": (np.eye(3), AR0, AR), "LL": (Rr, AL, AL), "PEL": (Rpel, HL, HL2), "UP": (Rs, SW, SW2), "RT": (RT, HR, HR2), "RS": (RS, KR, KR2)}
def grp(nm):
    b = nm[4:]
    if b.startswith(("foot.L", "toe.L", "heel.L")): return "LF"
    if b.startswith(("foot.R", "toe.R", "heel.R")): return "RF"
    if b.startswith(("thigh.L", "shin.L")): return "LL"
    if b.startswith("thigh.R"): return "RT"
    if b.startswith("shin.R"): return "RS"
    if b in ("spine", "spine.001", "pelvis.L", "pelvis.R"): return "PEL"
    return "UP"
acc = np.zeros((n, 3)); tot = np.zeros(n)
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    R, p, p2 = G[grp(nm)]; acc[idx] += w[:, None] * ((co[idx] - p) @ R.T + p2); tot[idx] += w
R, p, p2 = G["PEL"]; z0 = tot < 1e-6; acc[z0] = (co[z0] - p) @ R.T + p2; tot[z0] = 1
new = acc / tot[:, None]
# преобразование каждой вершины тела как аффинное (смесь жёстких): x' = Mv x + tv — для одежды по ближайшим вершинам тела
Mv = np.zeros((n, 3, 3)); tv = np.zeros((n, 3)); tw = np.zeros(n)
for nm, (idx, w) in W.items():
    if not nm.startswith("DEF-"): continue
    R, p, p2 = G[grp(nm)]; Mv[idx] += w[:, None, None] * R; tv[idx] += w[:, None] * (p2 - R @ p); tw[idx] += w
R, p, p2 = G["PEL"]; z0 = tw < 1e-6; Mv[z0] = R; tv[z0] = p2 - R @ p; tw[z0] = 1; Mv /= tw[:, None, None]; tv /= tw[:, None]
from scipy.spatial import cKDTree
idxL = np.nonzero(co[:, 0] > -0.004)[0]; idxR = np.nonzero(co[:, 0] < 0.004)[0]; kdL, kdR = cKDTree(co[idxL]), cKDTree(co[idxR])     # ткань — только к телу своей стороны (бёдра соприкасаются)
def dense():
    dg = bpy.context.evaluated_depsgraph_get(); em = o.evaluated_get(dg).to_mesh(); V_ = np.empty(len(em.vertices) * 3); em.vertices.foreach_get("co", V_); o.evaluated_get(dg).to_mesh_clear(); return V_.reshape(-1, 3)
D0 = dense()
for v, c in zip(me.vertices, new): v.co = c
me.update(); D1 = dense(); _dg = bpy.context.evaluated_depsgraph_get(); _em = o.evaluated_get(_dg).to_mesh(); PL = [tuple(p_.vertices) for p_ in _em.polygons]; o.evaluated_get(_dg).to_mesh_clear()
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BV = BVHTree.FromPolygons(D1.tolist(), PL)
def push_out(Y, gap=0.0004):
    n_in = 0
    for i, y in enumerate(Y):
        r = BV.find_nearest(Vector(y), 0.01)
        if r[0] is None: continue
        sd = (Vector(y) - r[0]).dot(r[1])
        if sd < gap: Y[i] = np.array(r[0] + r[1] * gap); n_in += 1
    return Y, n_in
dD = D1 - D0; print("плотная сетка тела: %d вершин, сдвиг до %.0f мм" % (len(D0), np.linalg.norm(dD, axis=1).max() * 1e3))
iL = np.nonzero(D0[:, 0] > -0.002)[0]; iR = np.nonzero(D0[:, 0] < 0.002)[0]; tL, tR = cKDTree(D0[iL]), cKDTree(D0[iR])
def warp(X):
    """Сдвиг ткани = сдвиг ближайших точек плотной поверхности тела своей стороны (гауссовы веса, σ = 3 мм); у средней линии — смесь сторон."""
    out = {}
    for sd, kd_, ix_ in (("L", tL, iL), ("R", tR, iR)):
        d, j = kd_.query(X, k=8); wq = np.exp(-(d / 0.003) ** 2) + 1e-9 * (d == d.min(1, keepdims=True)); wq /= wq.sum(1, keepdims=True); out[sd] = X + np.einsum('nk,nki->ni', wq, dD[ix_[j]])
    t = np.clip((X[:, 0] + 0.003) / 0.006, 0, 1); t = t * t * (3 - 2 * t); return out["L"] * t[:, None] + out["R"] * (1 - t[:, None])
RU, pU, pU2 = G["UP"]
for ob in bpy.data.objects:
    if ob == o: continue
    if ob.type == 'MESH':
        X = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3)
        Y = (X - pU) @ RU.T + pU2 if ob.name.startswith("hair") else warp(X)
        for md in ob.modifiers:
            if md.type == "SOLIDIFY": md.use_even_offset = False      # без «игл» на сжатых гранях
        if ob.name in ("leggings", "top"): Y, nin_ = push_out(Y); print("  %s: ткань ближе 0,4 мм к коже после позы — %d вершин, выведены наружу" % (ob.name, nin_))
        ob.data.vertices.foreach_set("co", Y.ravel()); ob.data.update(); print("  %s: %d вершин, сдвиг до %.0f мм" % (ob.name, len(X), np.linalg.norm(Y - X, axis=1).max() * 1e3))
    elif ob.type == 'CURVES':
        pa = ob.data.attributes["position"]; X = np.empty(len(pa.data) * 3); pa.data.foreach_get("vector", X); X = X.reshape(-1, 3); Y = (X - pU) @ RU.T + pU2; pa.data.foreach_set("vector", Y.ravel()); ob.data.update_tag()
me.update(); bpy.ops.wm.save_as_mainfile(filepath=a[1])
print("поза: таз к левой ноге на %.0f мм, правое бедро ниже левого на %.0f мм; правое колено %.0f° → %.0f°; низ стоп: левая %.1f мм, правая %.1f мм (было %.1f / %.1f)" % (
    (HL2 - HL)[0] * 1e3, (Tpel(HL[None])[0] - HR2)[2] * 1e3, knee0, knee1, new[co[:, 0] > 0.02][:, 2].min() * 1e3, new[co[:, 0] < -0.02][:, 2].min() * 1e3, co[co[:, 0] > 0.02][:, 2].min() * 1e3, co[co[:, 0] < -0.02][:, 2].min() * 1e3))
